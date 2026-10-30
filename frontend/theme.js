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
    selector.value = choice;
    selector.addEventListener('change', () => {
      const value = selector.value;
      ++changed;
      apply(value);
      status.textContent = 'Saving…';
      // Serialize rapid choices so the final selected value is the one stored.
      saving = saving.then(async () => {
        try {
          const response = await fetch('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({theme: value})});
          if (!response.ok) throw Error();
          status.textContent = 'Saved';
        } catch { status.textContent = 'Cached here; select again to sync'; }
      });
    });
    const refresh = async () => {
      await saving;
      const version = changed;
      try {
        const response = await fetch('/api/settings', {cache: 'no-store'});
        const result = await response.json();
        if (response.ok && version === changed) {
          if (valid(result.theme)) apply(result.theme);
          applyReading(result);
        }
      } catch { /* The cached appearance remains available offline. */ }
    };
    await refresh();
    setInterval(refresh, 15000);
  });
})();
