/* Apply the cached choice before paint; the learner database is the synced source. */
(() => {
  const valid = value => ['system', 'light', 'dark'].includes(value);
  let choice = 'system', changed = 0, saving = Promise.resolve();
  const media = matchMedia('(prefers-color-scheme: dark)');
  try { const cached = localStorage.getItem('mbani-appearance'); if (valid(cached)) choice = cached; } catch {}
  const apply = value => {
    choice = value;
    document.documentElement.dataset.theme = value === 'system' ? (media.matches ? 'dark' : 'light') : value;
    try { localStorage.setItem('mbani-appearance', value); } catch {}
    const selector = document.querySelector('#theme-choice');
    if (selector) selector.value = value;
  };
  apply(choice);
  const applyReading = settings => {
    const size = settings.reading_size === 'large' ? 'large' : 'standard';
    const motion = settings.motion === 'reduce' ? 'reduce' : 'system';
    document.documentElement.dataset.readingSize = size;
    document.documentElement.dataset.motion = motion;
    try { localStorage.setItem('mbani-reading', JSON.stringify({reading_size: size, motion})); } catch {}
  };
  try { applyReading(JSON.parse(localStorage.getItem('mbani-reading') || '{}')); } catch {}
  window.addEventListener('academy:preferences', event => applyReading(event.detail));
  media.addEventListener('change', () => apply(choice));
  document.addEventListener('DOMContentLoaded', async () => {
    const selector = document.querySelector('#theme-choice');
    const status = document.querySelector('#theme-status');
    const privateAccess=()=>document.documentElement.dataset.runtime!=='cloud'||window.AcademyAccount?.isGuest?.()===false;
    selector.value = choice;
    selector.addEventListener('change', () => {
      const value = selector.value;
      ++changed;
      apply(value);
      if(!privateAccess()){status.textContent='Saved in this browser';return;}
      status.textContent = 'Saving…';
      // Serialize rapid choices so the final selected value is the one stored.
      saving = saving.then(async () => {
        if(!privateAccess()){status.textContent='Saved in this browser';return;}
        try {
          const response = await fetch('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json','X-Requested-With':'XMLHttpRequest'}, body: JSON.stringify({theme: value})});
          if (!response.ok) throw Error();
          status.textContent = 'Saved';
        } catch { status.textContent = 'Cached here; select again to sync'; }
      });
    });
    const refresh = async () => {
      if(!privateAccess())return;
      await saving;
      if(!privateAccess())return;
      const version = changed;
      try {
        const response = await fetch('/api/settings', {cache: 'no-store',redirect:'manual',headers:{'X-Requested-With':'XMLHttpRequest'}});
        const result = await response.json();
        if (response.ok && version === changed) {
          if (valid(result.theme)) apply(result.theme);
          applyReading(result);
        }
      } catch { /* The cached appearance remains available offline. */ }
    };
    window.addEventListener('academy:account',event=>{if(event.detail.role==='owner')refresh();});
    await refresh();
    setInterval(refresh, 15000);
  });
})();
