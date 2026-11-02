/* Learning views reuse the existing curriculum, grading and evidence services. */
const courseBand = number => number <= 3 ? 'beginner' : number <= 9 ? 'intermediate' : 'advanced';
const courseCard = (level, lessons) => {
  const items = lessons.filter(item => item.level_id === level.id);
  const done = items.filter(item => item.completed).length;
  const next = items.find(item => !item.completed && !item.missing_prerequisites.length);
  const percent = items.length ? Math.round(done / items.length * 100) : 0;
  return `<article class="card course-card"><div class="course-icon" aria-hidden="true">${String(level.number).padStart(2,'0')}</div><span class="tag">${courseBand(level.number)}</span><h2><a href="#course/${level.id}">${esc(level.title)}</a></h2><p>${esc(level.description)}</p><div class="label">${done}/${items.length} lessons completed</div><div class="progress" role="progressbar" aria-label="${esc(level.title)} lesson completion" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${percent}"><i style="width:${percent}%"></i></div><a class="button secondary" href="${next ? '#lesson/'+next.id : '#course/'+level.id}">${done ? next ? 'Continue course' : 'Review course' : 'Explore course'}</a></article>`;
};

async function catalogPage() {
  nav('courses');
  const [dashboard, lessons] = await Promise.all([api('/dashboard'), api('/lessons')]);
  app.innerHTML = `<div class="hero"><div><div class="eyebrow">19 subject courses</div><h1>Find your next skill</h1><p>Start with foundations. Build toward independent data science work.</p></div></div><div class="filters"><label>Search courses<input id="course-search" type="search" placeholder="Python, statistics, SQL…"></label><label>Stage<select id="course-stage"><option value="all">All stages</option><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label><label>Progress<select id="course-progress"><option value="all">All courses</option><option value="started">Started</option><option value="new">Not started</option><option value="complete">Completed</option></select></label></div><p id="course-count" class="label" role="status"></p><section id="course-grid" class="course-grid" aria-label="Course catalogue"></section>`;
  const render = () => {
    const query = document.querySelector('#course-search').value.toLowerCase().trim();
    const stage = document.querySelector('#course-stage').value;
    const progress = document.querySelector('#course-progress').value;
    const items = dashboard.levels.filter(level => !["data-analytics","ai-masterclass"].includes(level.id)).filter(level => {
      const count = level.completed_count || 0;
      return `${level.title} ${level.description}`.toLowerCase().includes(query) && (stage === 'all' || courseBand(level.number) === stage) && (progress === 'all' || progress === 'started' && count > 0 && count < level.lesson_count || progress === 'new' && !count || progress === 'complete' && level.lesson_count > 0 && count === level.lesson_count);
    });
    document.querySelector('#course-count').textContent = `${items.length} course${items.length===1?'':'s'}`;
    document.querySelector('#course-grid').innerHTML = items.map(item => courseCard(item,lessons)).join('') || '<section class="card"><h2>No matching courses</h2><p>Try another search or clear the filters.</p></section>';
  };
  document.querySelectorAll('.filters input,.filters select').forEach(input => input.addEventListener('input',render));
  render();
}

async function coursePage(id) {
  if(["data-analytics","ai-masterclass"].includes(id)){await pathPage(id);return;}
  nav('courses');
  const [dashboard, lessons] = await Promise.all([api('/dashboard'), api('/lessons')]);
  const level = dashboard.levels.find(item => item.id === id);
  if (!level) { app.innerHTML = '<h1>Course not found</h1><a href="#courses">Browse courses</a>'; return; }
  const items = lessons.filter(item => item.level_id === id);
  const titles = new Map(lessons.map(item=>[item.id,item.title]));
  app.innerHTML = `<a class="back" href="#courses">← All courses</a><div class="hero"><div><div class="eyebrow">${courseBand(level.number)} · Level ${level.number}</div><h1>${esc(level.title)}</h1><p>${esc(level.description)}</p></div></div><section class="card"><h2>Your course path</h2><p>${level.completed_count || 0} of ${items.length} lessons completed. Read the example, practise, then check your understanding.</p>${items.map((item,i)=>`<div class="lesson course-lesson"><span class="level-number">${item.completed?'✓':i+1}</span><div><a href="#lesson/${item.id}">${esc(item.title)}</a><div class="label">${item.estimated_minutes} min · ${item.completed?'Completed':item.missing_prerequisites.length?'Prerequisites needed':'Ready to learn'}</div>${item.missing_prerequisites.length?`<p class="label">Complete first: ${item.missing_prerequisites.map(required=>`<a href="#lesson/${required}">${esc(titles.get(required)||required)}</a>`).join(', ')}</p>`:''}</div></div>`).join('')}</section>`;
}

async function laboratoryPage() {
  nav('practice');
  const exercises = await api('/exercises?path='+activeLearningPath());
  app.innerHTML = `<div class="hero"><div><div class="eyebrow">Coding & knowledge practice</div><h1>Coding laboratory</h1><p>Run Python and SQL tasks locally. Predict the result, run your answer and investigate the feedback.</p></div></div><div class="filters"><label>Find a task<input id="lab-search" type="search" placeholder="Search titles or skills"></label><label>Environment<select id="lab-type"><option value="all">All practice</option><option value="python_code">Python</option><option value="sql">SQL</option><option value="knowledge">Knowledge checks</option></select></label><label>Difficulty<select id="lab-difficulty"><option value="all">All levels</option><option>beginner</option><option>intermediate</option><option>advanced</option></select></label></div><p class="label" id="lab-count" role="status"></p><section class="card" id="lab-tasks"></section>`;
  const render = () => {
    const query=document.querySelector('#lab-search').value.toLowerCase().trim(), type=document.querySelector('#lab-type').value, difficulty=document.querySelector('#lab-difficulty').value;
    const items=exercises.filter(item=>`${item.title} ${item.skill_id}`.toLowerCase().includes(query)&&(type==='all'||type==='knowledge'&&!['python_code','sql'].includes(item.type)||item.type===type)&&(difficulty==='all'||item.difficulty===difficulty));
    document.querySelector('#lab-count').textContent=`${items.length} practice tasks`;
    document.querySelector('#lab-tasks').innerHTML=items.map(item=>`<div class="lesson"><span class="tag">${esc(item.type.replaceAll('_',' '))}</span> <span class="tag">${esc(item.guidance_level.replaceAll('_',' '))}${item.optional?' · optional':''}</span><h2><a href="#exercise/${item.id}">${item.ever_correct?'✓ ':''}${esc(item.title)}</a></h2><div class="label">${esc(item.skill_id)} · ${item.attempts} attempt${item.attempts===1?'':'s'}${item.locked?' · Prerequisites needed':''}</div></div>`).join('')||'<p>No tasks match. Clear a filter and try again.</p>';
  };
  document.querySelectorAll('.filters input,.filters select').forEach(input=>input.addEventListener('input',render)); render();
}

async function settingsPage() {
  nav('settings');
  const [settings, storage, runtime] = await Promise.all([api('/settings'),api('/storage'),api('/runtime')]);
  const megabytes = size => ((size||0)/1024/1024).toFixed(2);
  app.innerHTML = `<div class="hero"><div><div class="eyebrow">Your workspace</div><h1>Settings</h1><p>Keep reading comfortable and your work recoverable.</p></div></div><section class="card"><h2>Reading & accessibility</h2><p><a href="#account">Profile, account access and course progress</a></p><p>Use Appearance above to choose light, dark or system. Preferences are saved with your learner data.</p><div class="filters"><label>Lesson text<select id="reading-size"><option value="standard">Standard</option><option value="large">Larger</option></select></label><label>Motion<select id="motion-choice"><option value="system">Follow system</option><option value="reduce">Reduce motion</option></select></label></div><p id="accessibility-status" role="status"></p></section><div class="grid section-gap"><section class="card"><h2>Saved learning data</h2><p>Database: ${megabytes(storage.database_bytes)} MB<br>Workspace: ${storage.workspace_files||0} files · ${megabytes(storage.workspace_bytes)} MB<br>Notes: ${storage.notes||0}</p><p>Progress, attempts and human reviews are retained. Review your project files and Notes before removing anything from this ${runtime.mode==='ios'?'device':'PC'}.</p><a class="button secondary" href="#notes">Manage notes</a></section><section class="card"><h2>Offline & cloud</h2><p>${esc(runtime.mode==='ios'?'Core lessons, datasets, beginner Python, SQL and assessments work on this device without internet.':runtime.mode==='cloud'?'You are using the Cloudflare copy. Use the installed PC copy for offline learning.':'Core lessons, datasets, Python, SQL and assessments run on this PC without internet.')}</p><p>${esc(runtime.message||'Cloud progress is saved independently of the PC.')}</p><a class="button secondary" href="#sync">${runtime.mode==='ios'?'Saved progress & transfer':'Cloud sync settings'}</a></section></div><section class="card section-gap"><h2>Backup & restore</h2><p>Download a portable backup containing your learner database and evidence files. Keep it somewhere separate from this ${runtime.mode==='ios'?'device':'computer'}.</p><a class="button" href="/api/backup" download="mbani-academy-backup.zip">Download backup</a><details class="lesson"><summary>Restore a backup on your PC</summary><p>Close the Academy first. In the Academy folder, use the existing restore tool. It validates the archive and preserves a copy of current data before replacing it.</p><pre><code>python scripts/restore_learner_data.py "C:/path/to/backup.zip"</code></pre><p>Restart the Academy after restoring. If cloud progress differs, the Cloud sync page will retain both copies and ask which to continue with.</p></details></section>`;
  if(runtime.mode==='ios') wireMobileBackupRestore(runtime);
  document.querySelector('#reading-size').value=settings.reading_size||'standard';
  document.querySelector('#motion-choice').value=settings.motion||'system';
  const save=async()=>{
    const value={reading_size:document.querySelector('#reading-size').value,motion:document.querySelector('#motion-choice').value};
    const result=await api('/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)});
    document.querySelector('#accessibility-status').textContent=result.error||'Preferences saved.';
    if(!result.error) window.dispatchEvent(new CustomEvent('academy:preferences',{detail:result}));
  };
  document.querySelector('#reading-size').onchange=save;document.querySelector('#motion-choice').onchange=save;
}

function wireMobileBackupRestore(runtime) {
  const backup = document.querySelector('a[href="/api/backup"]')?.closest('section');
  if(!backup)return;
  backup.querySelector('details')?.remove();
  backup.insertAdjacentHTML('beforeend','<details class="lesson"><summary>Restore a backup from Files</summary><p>Choose a portable Academy backup of up to 12 MB. Restoring replaces the current learner records and evidence on this device. The app validates the archive and saves a recovery copy first.</p><label for="ios-backup-file">Academy backup ZIP</label><input id="ios-backup-file" type="file" accept=".zip,application/zip"><button class="button secondary" id="ios-restore-backup" type="button" disabled>Restore selected backup</button><p id="ios-restore-status" role="status" aria-live="polite"></p></details><p><a class="button secondary" href="/api/backup/recovery" download="mbani-academy-before-restore.zip">Export the copy saved before the last restore</a></p><p class="label">Save a backup outside the app before deleting it. Desktop lab files can be moved in the same backup.</p>');
  if(!runtime.recovery_available)backup.querySelector('a[href="/api/backup/recovery"]')?.closest('p')?.remove();
  const input=document.querySelector('#ios-backup-file'),button=document.querySelector('#ios-restore-backup'),feedback=document.querySelector('#ios-restore-status');
  input.onchange=()=>{button.disabled=!input.files?.length;feedback.textContent='';};
  button.onclick=async()=>{
    const file=input.files?.[0];if(!file)return;
    if(file.size>12*1024*1024){feedback.textContent='Choose an Academy backup of 12 MB or less.';return;}
    if(!confirm('Replace the Academy records and evidence on this device with this backup? A recovery copy will be saved first.'))return;
    button.disabled=true;input.disabled=true;feedback.textContent='Validating and restoring your backup…';
    try{
      const bytes=new Uint8Array(await file.arrayBuffer());let binary='';
      for(let offset=0;offset<bytes.length;offset+=4096)binary+=String.fromCharCode(...bytes.subarray(offset,offset+4096));
      const result=await api('/backup/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data:btoa(binary),confirm:true})});
      feedback.textContent=result.error||result.message;
      if(result.restored){location.reload();return;}
    }catch{feedback.textContent='The backup could not be read. Your current saved work is retained.';}
    button.disabled=false;input.disabled=false;
  };
}

async function enhanceLearningPage(page, id) {
  if(['dashboard','courses','path','workshop','ai-library'].includes(page)||!page)return;
  if (page==='dashboard' || !page) {
    const [d,lessons,activity,runtime] = await Promise.all([api('/dashboard'),api('/lessons'),api('/activity'),api('/runtime')]);
    const current=d.levels.filter(level=>level.lesson_count&&level.completed_count>0).slice(0,4);
    const cards=current.length?current:d.levels.filter(level=>level.lesson_count).slice(0,3);
    app.querySelector('.hero .eyebrow').textContent='MBANI / Your learning dashboard';
    app.querySelector('.hero p').textContent='Welcome back. Build practical skill, one deliberate step at a time.';
    const curriculum=[...app.querySelectorAll('h2')].find(heading=>heading.textContent==='Curriculum map')?.closest('section');
    curriculum?.remove();
    app.insertAdjacentHTML('beforeend',`<div class="hero section-gap"><div><div class="eyebrow">Keep moving</div><h2>Your courses</h2></div><a class="back" href="#courses">Explore all 19 paths →</a></div><section class="course-grid">${cards.map(level=>courseCard(level,lessons)).join('')}</section><section class="stats-strip section-gap" aria-label="Learning summary"><div><strong>${d.completed_lessons}</strong><span>Lessons completed</span></div><div><strong>${activity.practised_exercises||0}</strong><span>Exercises solved</span></div><div><strong>${activity.submitted_projects||0}</strong><span>Projects submitted</span></div><div><strong>${(activity.mastery||[]).filter(skill=>skill.qualified).length}</strong><span>Skills with strong evidence</span></div></section><div class="grid section-gap"><section class="card"><h2>Recent activity</h2>${(activity.recent||[]).map(item=>`<div class="lesson"><a href="#${item.kind}/${item.target}">${esc(item.title)}</a><div class="label">${esc(item.kind)} · ${esc(new Date(item.happened_at).toLocaleDateString())}</div></div>`).join('')||'<p>Your completed lessons and submitted practice will appear here.</p>'}</section><section class="card"><h2>Mastery & revision</h2><p>Lesson completion and demonstrated mastery are tracked separately.</p>${(activity.mastery||[]).slice(0,3).map(skill=>`<div class="lesson"><strong>${esc(skill.skill_id)}</strong><div class="label">${skill.score}% evidence score · ${esc(skill.band)}</div></div>`).join('')||'<p>Complete a graded task to begin recording evidence.</p>'}<a class="button secondary" href="#progress">Review learning analytics</a><p class="label">${runtime.mode==='cloud'?'Cloudflare copy · online connection required':'Installed PC copy · core learning works offline'}</p></section></div>`);
  }
  if(page==='lesson'&&id&&!app.querySelector('.studio-lesson')&&!app.textContent.includes('is locked')) {
    const lessons=await api('/lessons?path='+activeLearningPath()), index=lessons.findIndex(item=>item.id===id);
    const current=lessons[index]; if(!current)return;
    app.insertAdjacentHTML('afterbegin',`<div class="journey"><a class="back" href="#course/${current.level_id}">Course overview</a><span aria-hidden="true">/</span><span class="label">Lesson ${index+1} of ${lessons.length}</span></div>`);
    app.insertAdjacentHTML('beforeend',`<nav class="lesson-navigation section-gap" aria-label="Lesson navigation">${index>0?`<a class="button secondary" href="#lesson/${lessons[index-1].id}">← Previous lesson</a>`:''}${index+1<lessons.length?`<a class="button secondary" href="#lesson/${lessons[index+1].id}">Next lesson →</a>`:''}</nav>`);
    const tasks=await api('/exercises'), first=tasks.find(item=>item.lesson_id===id&&item.type==='multiple_choice'&&!item.locked);
    if(first){
      const check=await api('/exercises/'+first.id);
      const section=document.createElement('section');section.className='card section-gap';
      section.innerHTML=`<div class="eyebrow">Quick check</div><h2>${esc(check.title)}</h2><p>${esc(check.prompt)}</p>${check.metadata.options.map(option=>`<button class="choice" data-check-answer="${esc(option.id)}" aria-pressed="false">${esc(option.text)}</button>`).join('')}<p class="feedback" role="status"></p>`;
      app.querySelector('#lesson-practice')?.before(section);
      section.querySelectorAll('[data-check-answer]').forEach(button=>button.onclick=async()=>{
        section.querySelectorAll('button').forEach(item=>item.setAttribute('aria-pressed',String(item===button)));
        const result=await api('/exercises/'+first.id+'/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer:button.dataset.checkAnswer})});
        section.querySelector('.feedback').textContent=result.error||`${result.correct?'Correct.':'Try again.'} ${result.feedback} ${result.explanation||''}`;
      });
    }
    // A small, local interactive illustration for the first lesson.
    if(id==='fnd-files-and-directories'){
      const panel=document.createElement('section');panel.className='card section-gap';
      panel.innerHTML='<h2>Follow a project path</h2><p>Choose a part to see what it contributes.</p><div class="journey"><button class="button secondary" data-path-part="data">data</button><span>/</span><button class="button secondary" data-path-part="raw">raw</button><span>/</span><button class="button secondary" data-path-part="sales.csv">sales.csv</button></div><p id="path-detail" role="status">Start at the project root.</p>';
      const explanations={data:'data is the folder holding project datasets.',raw:'raw holds the unchanged source data, so corrections can be reproduced.','sales.csv':'sales.csv is the file: inspect its rows and columns before analysing it.'};
      panel.querySelectorAll('[data-path-part]').forEach(button=>button.onclick=()=>panel.querySelector('#path-detail').textContent=explanations[button.dataset.pathPart]);
      app.querySelector('#lesson-practice')?.before(panel);
    }
  }
  if(page==='exercise') {
    const editor=app.querySelector('#answer');
    if(editor){
      editor.setAttribute('aria-label','Your practice answer or code');
      const key='mbani-practice-draft/'+id;
      try { const draft=localStorage.getItem(key);if(draft!==null)editor.value=draft; } catch {}
      const saveDraft=()=>{try{localStorage.setItem(key,editor.value);}catch{}};
      editor.addEventListener('input',saveDraft);
      editor.addEventListener('keydown',event=>{if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)){event.preventDefault();app.querySelector('#submit')?.click();}});
      editor.insertAdjacentHTML('afterend','<p class="label">Ctrl+Enter submits. Tab moves to the next control. Draft answers are cached in this browser; submitted attempts sync with your learner data.</p>');
    }
    const history=await api('/exercises/'+id+'/history');
    if(Array.isArray(history)&&history.length) app.insertAdjacentHTML('beforeend',`<section class="card section-gap"><h2>Recent attempts</h2>${history.map(item=>`<div class="lesson"><strong>${item.correct?'Correct':'Needs another try'}</strong><p>${esc(item.feedback)}</p><div class="label">${esc(new Date(item.attempted_at).toLocaleString())}</div></div>`).join('')}</section>`);
    if(app.querySelector('#answer')||app.querySelector('[data-answer]')) {
      const panel=document.createElement('section');panel.className='card section-gap';
      panel.innerHTML='<h2>Compare your reasoning</h2><p>After two attempts, you can compare a worked solution. Try again independently afterward.</p><button class="button secondary">View worked solution</button><div role="status"></div>';
      panel.querySelector('button').onclick=async()=>{const result=await api('/exercises/'+id+'/solution');panel.querySelector('[role="status"]').innerHTML=result.error?`<p>${esc(result.error)}</p>`:`<pre><code>${esc(result.solution)}</code></pre><p>${esc(result.explanation)}</p>`;};
      app.append(panel);
    }
  }
}
