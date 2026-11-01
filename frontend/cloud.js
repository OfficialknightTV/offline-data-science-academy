/* Local/cloud presentation; the existing learning routes stay shared. */
let cloudSyncViewState;
async function cloudSyncPage() {
  nav('sync');
  const info = await api('/runtime');
  cloudSyncViewState = info.state;
  app.innerHTML = `<article class="card"><div class="eyebrow">PC + Cloudflare</div><h1>Cloud sync</h1><p id="sync-message">${esc(info.message || info.error || 'Checking your saved progress.')}</p>${info.last_synced ? `<p>Last sync: ${esc(new Date(info.last_synced).toLocaleString())}</p>` : ''}${info.mode === 'local' && info.configured && info.state !== 'upgrade' ? `<a class="button" href="${esc(info.url)}" target="_blank" rel="noopener">Open online Academy</a> <button class="button" id="sync-now">Sync now</button>` : ''}${info.state === 'conflict' ? '<h2>Choose the progress to continue with</h2><p>Both copies have changed since the last sync. Backups of both are saved on your PC. Your choice replaces the other active copy; the backups remain available.</p><button class="button" data-sync-choice="local">Continue with PC progress</button> <button class="button" data-sync-choice="cloud">Continue with cloud progress</button>' : ''}<h2>How it works</h2><p>Use the Academy on your PC without internet. While the PC Academy is running, it checks Cloudflare every 15 seconds and syncs when connected. Close and reopen the PC Academy after installing an update.</p><p>Your notebook, project, and capstone evidence files sync alongside learner progress. On Cloudflare, upload evidence files in the project or capstone page. Jupyter runs on your PC; notebook templates can be downloaded online.</p><p>Simultaneous changes are kept as a conflict for you to resolve. Sync does not silently merge assessment attempts or overwrite either copy.</p></article>`;
  async function requestSync(choice) {
    const result = await api('/sync/run', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({choice})});
    document.querySelector('#sync-message').textContent = result.message || result.error;
    setTimeout(() => { if (location.hash === '#sync') cloudSyncPage(); }, 2500);
  }
  document.querySelector('#sync-now')?.addEventListener('click', () => requestSync(null));
  document.querySelectorAll('[data-sync-choice]').forEach(button => button.onclick = () => requestSync(button.dataset.syncChoice));
}

async function enhanceCloudPage() {
  if(window.AcademyAccount?.isGuest())return;
  const info = await api('/runtime');
  const footer = document.querySelector('.side-foot');
  let status = document.querySelector('#cloud-sync-status');
  if (!status && footer) {
    status = document.createElement('p'); status.id = 'cloud-sync-status';
    const link = document.createElement('a'); link.href = '#sync';
    status.append(link); footer.append(status);
  }
  if (status) status.firstChild.textContent = info.mode === 'cloud' ? 'Cloudflare · progress saved' : info.state === 'synced' ? 'Cloud sync · synced' : info.state === 'conflict' ? 'Cloud sync · choose progress' : info.state === 'upgrade' ? 'Cloud sync · upgrade paused' : info.state === 'offline' ? 'Cloud sync · offline, saved on PC' : 'Cloud sync · ' + (info.configured ? 'checking' : 'not configured');
  if (info.mode !== 'cloud') return;
  document.documentElement.dataset.runtime = 'cloud';
  const label = document.querySelector('.offline');
  if (label) label.textContent = '● Cloudflare Academy';
  const routeParts = location.hash.slice(1).split('?')[0].split('/');
  if (routeParts[0] === 'resources') {
    const section = document.createElement('section'); section.className = 'card'; section.style.marginTop = '20px';
    section.innerHTML = '<h2>Notebook download</h2><p>Download this notebook and run it with Jupyter on your PC.</p><a class="button" href="/api/notebook-template">Download starter notebook</a>';
    app.append(section);
  }
  if (!['project', 'capstone'].includes(routeParts[0]) || !routeParts[1]) return;
  const folder = (routeParts[0] === 'project' ? 'projects/' : 'capstones/') + routeParts[1] + '/';
  const section = document.createElement('section'); section.className = 'card'; section.style.marginTop = '20px';
  section.innerHTML = '<h2>Upload evidence</h2><p>Choose your analysis, report, or notebook files, up to 1 MB each. Existing files are preserved; rename a revised file before uploading it.</p><label>Evidence files <input id="cloud-evidence" type="file" multiple></label><div id="cloud-upload-results" role="status" aria-live="polite"></div>';
  app.append(section);
  section.querySelector('#cloud-evidence').onchange = async event => {
    const output = section.querySelector('#cloud-upload-results');
    for (const file of event.target.files) {
      if (file.size > 1_000_000) { output.insertAdjacentHTML('beforeend', `<p>${esc(file.name)} exceeds 1 MB.</p>`); continue; }
      const bytes = new Uint8Array(await file.arrayBuffer()); let binary = '';
      for (let offset = 0; offset < bytes.length; offset += 4096) binary += String.fromCharCode(...bytes.subarray(offset, offset + 4096));
      const result = await api('/workspace', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({path:folder + file.name, data:btoa(binary)})});
      output.insertAdjacentHTML('beforeend', `<p>${esc(file.name)}: ${esc(result.message || result.error)}</p>`);
    }
  };
}

setInterval(async () => {
  if(window.AcademyAccount?.isGuest())return;
  const info = await api('/runtime');
  if (!info.state) return;
  const link = document.querySelector('#cloud-sync-status a');
  if (link) link.textContent = info.mode === 'cloud' ? 'Cloudflare · progress saved' : info.state === 'synced' ? 'Cloud sync · synced' : info.state === 'conflict' ? 'Cloud sync · choose progress' : info.state === 'upgrade' ? 'Cloud sync · upgrade paused' : info.state === 'offline' ? 'Cloud sync · offline, saved on PC' : info.configured ? 'Cloud sync · checking' : 'Cloud sync · not configured';
  if (location.hash === '#sync') {
    if (cloudSyncViewState !== info.state) await cloudSyncPage();
    else { const message = document.querySelector('#sync-message'); if (message) message.textContent = info.message || info.error || ''; }
  }
}, 10000);
