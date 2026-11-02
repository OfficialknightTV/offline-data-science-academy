const app = document.querySelector('#app');
const routeAnnouncement = document.querySelector('#route-announcement');
if (app) { app.setAttribute('aria-busy', 'false'); }
const academyRuntimeError = () => document.documentElement?.dataset.runtime === 'ios' ? 'Close and reopen MBANI Academy, then try again. Your saved work remains on this device.' : document.documentElement?.dataset.runtime === 'cloud' ? 'Your Academy could not be reached. Check your connection and retry.' : 'The local Academy server is unavailable. Start it with python -m backend.app, then reload this page.';
const showRuntimeError = () => { if (app) app.innerHTML = '<section class="card"><h1>Academy temporarily unavailable</h1><p>' + academyRuntimeError() + '</p></section>'; };
window.addEventListener('error', showRuntimeError);
window.addEventListener('unhandledrejection', showRuntimeError);
const api = async (path, options={}) => {
 try {
  const cloud=document.documentElement.dataset.runtime==='cloud';
  if(cloud&&AcademyAccount.isGuest())return {error:'Owner sign-in is required.',authentication_required:true};
  const request=cloud?{...options,redirect:'manual',headers:{...options.headers,'X-Requested-With':'XMLHttpRequest'}}:options;
  const response=await fetch(`/api${path}`,request);
  if(cloud&&(response.status===401||response.type==='opaqueredirect')){AcademyAccount.expired();setTimeout(route,0);return {error:'Your cloud session has ended. Sign in to continue.',authentication_required:true};}
  const payload=await response.json();return response.ok?payload:{...(document.documentElement.dataset.runtime==='ios'?payload:{}),error:payload.error||`Request failed (${response.status}).`};
 }catch{return {error:academyRuntimeError()};}
};

function esc(value) { const node = document.createElement('span'); node.textContent = value; return node.innerHTML; }
function markdown(text) {
  // Parse blocks before inline formatting so source code is never rewritten.
  const inline = value => value.split(/(`[^`]+`)/g).map(part =>
    part.startsWith('`') && part.endsWith('`')
      ? `<code>${esc(part.slice(1, -1))}</code>`
      : esc(part).replace(/!\[([^\]\n]+)\]\((\/assets\/learning\/[a-z0-9-]+\.svg)\)/g,(_,alt,src)=>'<img class="lesson-diagram" src="'+src+'" alt="'+alt.replaceAll(String.fromCharCode(34),'&quot;')+'" loading="lazy" style="display:block;max-width:100%;height:auto;margin:16px 0">').replace(/\[([^\]\n]+)\]\((\/api\/external-labs\/core-v1\/bundle(?:\?solutions=1)?)\)/g,(_,label,href)=>'<a href="'+href+'">'+label+'</a>').replace(/https?:\/\/[^\s<>]+/g, url=>`<a href="${url.replaceAll('"','&quot;')}" target="_blank" rel="noopener noreferrer">${url}</a>`).replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  ).join('');
  const output = [];
  let paragraph = [], list = null, code = null, fence = null;
  const flush = () => {
    if (paragraph.length) output.push(`<p>${inline(paragraph.join(' '))}</p>`);
    paragraph = [];
    if (list) output.push(`</${list}>`);
    list = null;
  };
  for (const line of String(text).replace(/\r\n?/g, '\n').split('\n')) {
    if (code !== null) {
      const closing = line.match(/^[ \t]*([`~]+)[ \t]*$/);
      if (closing && [...closing[1]].every(c=>c===fence[0]) && closing[1].length>=fence[1]) {
        output.push(`<pre><code>${esc(code.join('\n'))}</code></pre>`);
        code = null; fence = null;
      } else code.push(line);
      continue;
    }
    const opening = line.match(/^[ \t]*(`{3,}|~{3,})(.*)$/);
    if (opening && !(opening[1][0]==='`' && opening[2].includes('`'))) { flush(); code=[]; fence=[opening[1][0],opening[1].length]; continue; }
    const heading = line.match(/^(#{1,6})\s+(.+)$/);
    const item = line.match(/^\s*(?:([-*])|\d+\.)\s+(.+)$/);
    if (heading) {
      flush();
      output.push(`<h${heading[1].length}>${inline(heading[2])}</h${heading[1].length}>`);
    } else if (item) {
      const kind = item[1] ? 'ul' : 'ol';
      if (list !== kind) { flush(); output.push(`<${kind}>`); list = kind; }
      output.push(`<li>${inline(item[2])}</li>`);
    } else if (!line.trim()) flush();
    else { if (list) flush(); paragraph.push(line); }
  }
  if (code !== null) output.push(`<pre><code>${esc(code.join('\n'))}</code></pre>`);
  flush();
  return output.join('\n');
}
function nav(page) { if(window.MbaniStudio)return; document.querySelectorAll('[data-page]').forEach(x => x.classList.toggle('active', x.dataset.page === page)); }
async function dashboard() {
  nav('dashboard'); const [d, recommendations, reviews, exercises, projectItems] = await Promise.all([api('/dashboard'), api('/recommendations'), api('/reviews/due'), api('/exercises'), api('/projects')]);
  const reviewSkills = new Set(reviews.map(r => r.skill_id));
  const practiceTask = exercises.find(e => !e.locked && reviewSkills.has(e.skill_id)) || exercises.find(e => !e.locked && !e.ever_correct);
  const projectTask = projectItems.find(p => !p.locked && p.status !== 'completed' && p.status !== 'submitted');
  const next = d.current_lesson;
  app.innerHTML = `<div class="hero"><div><div class="eyebrow">Your learning workspace</div><h1>Your next step starts here</h1><p>Build practical skill, one deliberate step at a time.</p></div><a class="button" href="#courses">View curriculum</a></div>
  <div class="grid"><section class="card"><div class="eyebrow">Continue learning</div><h2>${next ? esc(next.title) : 'You have completed the available lessons!'}</h2><p>${next ? esc(next.summary) : 'More curriculum is being prepared.'}</p>${next ? `<a class="button" href="#lesson/${next.id}">Start lesson · ${next.estimated_minutes} min</a>` : ''}</section>
  <section class="card"><div class="metric">${d.progress_percent}%</div><div class="label">Curriculum progress · ${d.completed_lessons} of ${d.total_lessons} available lessons</div><div class="progress"><i style="width:${d.progress_percent}%"></i></div></section></div>
  <section aria-label="Today’s study plan" class="study-grid">
    <article class="card"><span class="study-step">01 / Learn · ${next ? next.estimated_minutes : 10} min</span><h2>${next ? esc(next.title) : 'Revisit a lesson'}</h2><p>Read, predict the worked example, then explain the idea in your own words.</p><a class="button secondary" href="${next ? '#lesson/'+next.id : '#courses'}">${next ? 'Continue lesson' : 'Open courses'}</a></article>
    <article class="card"><span class="study-step">02 / Recall · 5–10 min</span><h2>${reviews.length ? reviews.length + ' review' + (reviews.length === 1 ? '' : 's') + ' due' : 'Practise one skill'}</h2><p>${practiceTask ? esc(practiceTask.title) : 'Choose a completed skill and solve it again without hints.'}</p><a class="button secondary" href="${practiceTask ? '#exercise/'+practiceTask.id : '#practice'}">${reviews.length ? 'Start review' : 'Start practice'}</a></article>
    <article class="card"><span class="study-step">03 / Apply · 15 min</span><h2>${projectTask ? esc(projectTask.title) : 'Review your evidence'}</h2><p>Use the supplied practice data. Save one finding, its evidence, and a limitation.</p><a class="button secondary" href="${projectTask ? '#project/'+projectTask.id : '#projects'}">Open project</a></article>
  </section>
  <div class="grid" style="margin-top:20px"><section class="card"><div class="eyebrow">Available path</div><h2>Curriculum map</h2>${d.levels.filter(l=>l.lesson_count).map(l=>`<div class="lesson"><span class="tag">Level ${l.number}</span> <strong>${esc(l.title)}</strong><br><span class="label">${l.completed_count || 0}/${l.lesson_count} lessons complete</span></div>`).join('')}</section><section class="card"><div class="eyebrow">Recommended next</div><h2>Act on evidence</h2>${recommendations.map(r=>`<div class="lesson"><strong>${esc(r.title)}</strong><p>${esc(r.reason)}</p>${r.lesson_id?`<a class="button secondary" href="#lesson/${r.lesson_id}">Open lesson</a>`:r.exercise_id?`<a class="button secondary" href="#exercise/${r.exercise_id}">Practise</a>`:''}</div>`).join('') || '<p>Complete a lesson or practice task to generate a recommendation.</p>'}</section></div>`;
}
async function courses() {
  nav('courses'); const [d, lessons] = await Promise.all([api('/dashboard'), api('/lessons')]);
  app.innerHTML = `<div class="hero"><div><div class="eyebrow">Curriculum</div><h1>Your data science path</h1><p>Start with foundations, then build through professional practice.</p></div></div><section class="card">${d.levels.map(level => { const items = lessons.filter(x => x.level_id === level.id); return `<div class="level ${level.status === 'planned' ? 'planned' : ''}" style="padding:16px 0;border-bottom:1px solid var(--line)"><div class="level-number">${level.number}</div><div style="flex:1"><strong>${esc(level.title)}</strong><div class="label">${esc(level.description)}</div>${items.map(x=>`<div class="lesson"><a href="#lesson/${x.id}">${x.completed ? '✓ ' : ''}${esc(x.title)}</a><span class="label"> · ${x.estimated_minutes} min</span></div>`).join('')}</div><span class="tag">${level.status === 'available' ? 'Available' : 'Coming later'}</span></div>`; }).join('')}</section>`;
}
async function lesson(id) { return studioLesson(id); }

async function exercise(id) { nav('practice'); const e = await api(`/exercises/${id}`); if(e.error){app.innerHTML='<p>Exercise not found.</p>';return;} if(e.locked){app.innerHTML=`<a class="back" href="#practice">← Practice</a><article class="card" style="margin-top:18px"><div class="eyebrow">Practice prerequisite</div><h1>${esc(e.title)} is locked</h1><p>${esc(e.message)}</p><ul>${e.missing_prerequisites.map(item=>`<li>${esc(item)}</li>`).join('')}</ul></article>`;return;} const options = e.type==='multiple_choice' ? e.metadata.options.map(o=>`<button class="choice" aria-pressed="false" data-answer="${o.id}">${esc(o.text)}</button>`).join('') : e.type==='true_false' ? ['true','false'].map(value=>`<button class="choice" aria-pressed="false" data-answer="${value}">${value==='true'?'True':'False'}</button>`).join('') : e.type==='fill_blank' ? '<label for="answer">Your answer</label><input id="answer" type="text" autocomplete="off" style="display:block;width:100%;padding:12px;margin:12px 0">' : `<textarea id="answer" spellcheck="false" style="width:100%;min-height:190px;background:var(--code-bg);color:var(--code-ink);border:0;border-radius:8px;padding:14px;font:14px Consolas,monospace">${esc(e.metadata.starter_code || '')}</textarea>`; app.innerHTML = `<a class="back" href="#practice">← Practice</a><article class="card" style="margin-top:18px"><div class="eyebrow">${esc(e.guidance_level.replace('_',' '))} · ${esc(e.difficulty)}</div><h1>${esc(e.title)}</h1><div class="practice-prompt">${markdown(e.prompt)}</div>${options}<div id="hints"></div><button id="hint" class="button secondary">Reveal next hint</button> ${!['multiple_choice','true_false'].includes(e.type) ? `<button id="submit" class="button">${e.type==='fill_blank'?'Check answer':'Run & submit'}</button>` : ''}<div id="feedback" role="status" aria-live="polite"></div>${e.lesson_id ? `<p><a class="back" href="#lesson/${e.lesson_id}">Return to the lesson →</a></p>` : ''}</article>`; let hint=0; document.querySelector('#hint').onclick=()=>{if(hint<e.hints.length) document.querySelector('#hints').insertAdjacentHTML('beforeend',`<div style="background:var(--hint-bg);padding:10px;border-radius:7px;margin:8px 0;color:var(--ink)">Hint ${hint+1}: ${esc(e.hints[hint++])}</div>`);}; const submit=async answer=>{document.querySelectorAll('[data-answer]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.answer===answer))); const r=await api(`/exercises/${id}/submit`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer})}); const result = r.output && typeof r.output === 'object' ? `<p>${esc(r.output.message)}</p>${r.output.columns.length ? `<table><thead><tr>${r.output.columns.map(esc).map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${r.output.rows.map(row=>`<tr>${row.map(cell=>`<td>${esc(cell)}</td>`).join('')}</tr>`).join('')}</tbody></table>` : ''}` : r.output ? `<pre><code>${esc(r.output)}</code></pre>` : ''; document.querySelector('#feedback').innerHTML=`<div style="margin-top:16px;padding:14px;border-radius:8px;background:var(--soft)"><strong>${r.correct?'Correct — skill practised':'Keep investigating'}</strong><br>${esc(r.feedback || r.error)}${result}${r.explanation?`<p>${esc(r.explanation)}</p>`:''}</div>`;wrapResponsiveTables();}; document.querySelectorAll('[data-answer]').forEach(b=>b.onclick=()=>submit(b.dataset.answer)); const button=document.querySelector('#submit');if(button)button.onclick=()=>submit(document.querySelector('#answer').value); }
async function assessments() { nav('assessments'); const items=await api('/assessments?path='+activeLearningPath()); app.innerHTML=`<div class="hero"><div><div class="eyebrow">Independent check</div><h1>Assessments</h1><p>Work without solutions or outside help. Bank 2 uses new cases and changed-input code checks. Earlier attempts remain in history; current awards require a current-bank pass. Practical evidence still needs its recorded review.</p></div></div><section class="card">${items.map(a=>`<div class="lesson"><strong>${esc(a.title)}</strong><p>${esc(a.scope)}</p><span class="tag">Pass: ${a.passing_score}% · Bank ${a.bank_version || 1}</span> <span class="label">${a.attempts} attempt${a.attempts===1?'':'s'}${a.best_score===null?'':` · current-bank best ${a.best_score}%`}</span><br><a class="button secondary" style="margin-top:10px" href="#assessment/${a.id}">Start assessment</a></div>`).join('') || '<p>No assessments are available yet.</p>'}</section>`; }
async function assessment(id) { nav('assessments'); const started=await api(`/assessments/${id}/start`,{method:'POST'});if(started.error){app.innerHTML=`<p>${esc(started.error)}</p>`;return;}const attemptId=started.attempt_id;const a=started.assessment;const history=await api('/assessments/'+id+'/history');const input=q=>q.type==='multiple_choice'?q.options.map(o=>`<label style="display:block;margin:8px 0"><input type="radio" name="${esc(q.id)}" value="${esc(o.id)}"> ${esc(o.text)}</label>`).join(''):['python_code','sql_query'].includes(q.type)?`<label for="assessment-${esc(q.id)}">Your ${q.type==='sql_query'?'SQL query':'Python function'}</label><textarea id="assessment-${esc(q.id)}" data-answer="${esc(q.id)}" spellcheck="false" style="display:block;width:100%;min-height:150px;padding:10px;margin:8px 0;background:var(--code-bg);color:var(--code-ink);font:14px Consolas,monospace">${esc(q.metadata?.starter_code||'')}</textarea>`:`<label for="assessment-${esc(q.id)}">Your answer</label><input id="assessment-${esc(q.id)}" data-answer="${esc(q.id)}" style="display:block;width:100%;padding:10px;margin:8px 0" placeholder="Your answer">`;app.innerHTML=`<a class="back" href="#assessments">← Assessments</a><article class="card" style="margin-top:18px"><div class="eyebrow">Pass score: ${a.passing_score}% · ${a.duration_minutes} minute local limit</div><h1>${esc(a.title)}</h1><p>${esc(a.instructions)}</p><details class="assessment-history"><summary>Previous attempts</summary>${Array.isArray(history)&&history.length?history.map(item=>`<p>Bank ${item.bank_version}: ${item.score}% · ${item.passed?'Passed under that bank':'Not passed'} · ${esc(item.submitted_at)}</p>`).join(''):'<p>No submitted attempts yet.</p>'}</details><p id="assessment-timer" class="label"></p>${a.questions.map((q,i)=>`<section class="lesson"><h2>Question ${i+1}</h2><div class="assessment-prompt">${markdown(q.prompt)}</div>${input(q)}</section>`).join('')}<button id="submit-assessment" class="button">Submit independently</button><div id="assessment-feedback" style="margin-top:16px"></div></article>`;const timer=document.querySelector('#assessment-timer');const updateTimer=()=>{const seconds=Math.max(0,Math.ceil((Date.parse(started.expires_at)-Date.now())/1000));timer.textContent=`Time remaining: ${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}. Server submission enforces expiry.`;};updateTimer();const timerId=setInterval(updateTimer,1000);document.querySelector('#submit-assessment').onclick=async()=>{clearInterval(timerId);const answers={};a.questions.forEach(q=>{const selected=document.querySelector(`input[name="${CSS.escape(q.id)}"]:checked`);const typed=document.querySelector(`[data-answer="${CSS.escape(q.id)}"]`);answers[q.id]=selected?selected.value:(typed?typed.value:'');});const result=await api(`/assessments/${id}/submit`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({attempt_id:attemptId,answers})});document.querySelector('#assessment-feedback').innerHTML=result.error?`<p>${esc(result.error)}</p>`:`<div style="padding:14px;border-radius:8px;background:var(--soft)"><strong>${result.passed?'Passed':result.status==='expired'?'Expired':'Not passed yet'} · ${result.score}%</strong><p>${esc(result.message)}</p></div>${(result.question_results||[]).map(item=>`<details class="lesson"><summary>${item.correct?'Correct':'Review needed'} · ${esc(item.question_id)}</summary><p>${esc(item.feedback)}</p>${item.runtime_output?`<pre><code>${esc(item.runtime_output)}</code></pre>`:''}</details>`).join('')}`;}; }
async function projects() {
  nav('projects');
  const [items,path]=await Promise.all([api('/projects'),api('/paths/'+activeLearningPath())]);
  if(!Array.isArray(items)){app.innerHTML=`<h1>Projects</h1><p>${esc(items.error||'Projects are unavailable.')}</p>`;return;}
  const ids=new Set([...(path.project_ids||[]),...(path.applied_project_ids||[])]);
  app.innerHTML=`<div class="hero"><div><div class="eyebrow">Apply what you learn</div><h1>Your project workspace</h1><p>Bring together files, reasoning and review for an inspectable piece of work.</p></div></div><div class="journey" aria-label="Project filters"><button class="button" id="projects-current" aria-pressed="true">${esc(path.title||'Current course')}</button><button class="button secondary" id="projects-all" aria-pressed="false">All projects</button></div><section id="project-list" class="studio-project-list"></section><section class="card section-gap"><h2>Course capstones</h2><p>Capstones bring your independent work and recorded review together.</p>${(path.capstone_ids||[]).map(id=>`<p><a href="#capstone/${id}?path=${activeLearningPath()}">${esc(id.replaceAll('-',' '))}</a></p>`).join('')||'<p>Open a course roadmap for its final evidence requirements.</p>'}</section>`;
  const render=all=>{const visible=items.filter(p=>all||ids.has(p.id));document.querySelector('#project-list').innerHTML=visible.map(p=>`<article class="card studio-project-card"><div class="eyebrow">${esc(p.guidance_level.replaceAll('_',' '))}</div><h2><a href="#project/${p.id}?path=${activeLearningPath()}">${esc(p.title)}</a></h2><span class="tag">${p.locked?'Preparation needed':esc(p.status.replaceAll('_',' '))}</span><p class="label">Estimated ${p.estimated_hours} hours · ${esc(p.difficulty||'Applied practice')}</p><a class="button secondary" href="#project/${p.id}?path=${activeLearningPath()}">Open workspace</a></article>`).join('')||'<p>No projects are listed for this course.</p>';document.querySelector('#projects-current').setAttribute('aria-pressed',String(!all));document.querySelector('#projects-all').setAttribute('aria-pressed',String(all));};
  document.querySelector('#projects-current').onclick=()=>render(false);document.querySelector('#projects-all').onclick=()=>render(true);render(false);
}
async function project(id) {
  nav('projects');const p=await api('/projects/'+encodeURIComponent(id));
  if(p.error){app.innerHTML=`<h1>Project unavailable</h1><p>${esc(p.error)}</p>`;return;}
  app.projectRecord=p;
  const key='mbani-project-draft/'+id;let draft={};try{draft=JSON.parse(localStorage.getItem(key)||'{}');}catch{}
  const completed=p.checklist.filter(k=>p.checklist_progress[k]).length;
  app.innerHTML=`<a class="back" href="#projects">Back to projects</a><header class="hero section-gap"><div><div class="eyebrow">${esc(p.guidance_level.replaceAll('_',' '))} · estimated ${p.estimated_hours} hours</div><h1>${esc(p.title)}</h1><p>${esc(p.business_problem)}</p></div></header><section class="studio-project-status card" aria-label="Project evidence states"><div><span class="label">Working checklist</span><strong id="project-checklist-status">${completed}/${p.checklist.length} saved items</strong></div><div><span class="label">Evidence submission</span><strong id="project-submission-status">${p.latest_submission?esc(p.latest_submission.status.replaceAll('_',' ')):'Not submitted'}</strong></div><div><span class="label">Substantive review</span><strong id="project-review-status">${p.latest_submission?'Checking recorded review…':'Awaiting a submission'}</strong></div></section>${p.locked?`<section class="card section-gap"><h2>Prepare before submitting</h2><p>Complete these project prerequisites first.</p><ul>${p.missing_prerequisites.map(x=>`<li><a href="#project/${x}?path=${activeLearningPath()}">${esc(x.replaceAll('-',' '))}</a></li>`).join('')}</ul></section>`:''}<details class="card section-gap studio-review-guidance"><summary>Review rubric</summary><p>Use these criteria to inspect your work before submitting. A recorded self-attested review belongs to an exact evidence submission; automatic file checks do not judge these criteria.</p>${(p.human_review_rubric||[]).map(c=>`<h3>${esc(c.label)}</h3><p>${esc(c.reviewer_guidance)}</p>`).join('')}</details><div class="studio-project-workspace section-gap"><section class="card"><h2>Your brief</h2><h3>Requirements</h3><ul>${p.requirements.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h3>Deliverables</h3><ul>${p.deliverables.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h3>Working checklist</h3>${p.checklist.map((item,i)=>`<label class="studio-check"><input type="checkbox" data-check-index="${i}" ${p.checklist_progress[item]?'checked':''}> ${esc(item)}</label>`).join('')}<label for="project-notes">Working reflection</label><textarea id="project-notes" rows="7"></textarea><button id="save-project" class="button secondary" ${p.locked?'disabled':''}>Save working draft</button><p id="project-draft-state" role="status">${Object.keys(draft).length?'Browser draft restored.':'Your working notes stay separate from final submission.'}</p></section><section class="card"><h2>Submit evidence</h2><p>Use your external tool for substantial work. Save files in <code>workspace/projects/${esc(id)}</code>.</p><h3>Required files</h3><ul>${p.required_artifacts.map(a=>`<li><strong>${esc(a.name)}</strong> · ${esc(a.extensions.join(', '))}</li>`).join('')}</ul><label for="artifact-paths">Artifact filenames, separated by commas</label><input id="artifact-paths" placeholder="analysis.csv, decision-brief.md"><label for="submission-reflection">Final reflection</label><textarea id="submission-reflection" rows="8"></textarea><p class="label">Explain a finding, recommendation and limitation. Automatic checks inspect files and structure; substantive quality needs a recorded rubric review.</p><button id="submit-project" class="button" ${p.locked?'disabled':''}>Submit evidence</button><div id="project-feedback" role="status"></div></section></div>`;
  const projectHost=document.querySelector('.studio-project-workspace');
  const notesField=document.querySelector('#project-notes'),filesField=document.querySelector('#artifact-paths'),reflection=document.querySelector('#submission-reflection');
  notesField.value=draft.notes??p.submission_notes;filesField.value=draft.files||'';reflection.value=draft.reflection??p.submission_notes;
  if(draft.checklist)document.querySelectorAll('[data-check-index]').forEach(c=>c.checked=Boolean(draft.checklist[p.checklist[Number(c.dataset.checkIndex)]]));
  const values=()=>{const checklist={};document.querySelectorAll('[data-check-index]').forEach(c=>checklist[p.checklist[Number(c.dataset.checkIndex)]]=c.checked);return {checklist,notes:notesField.value,files:filesField.value,reflection:reflection.value};};
  const cache=()=>{try{localStorage.setItem(key,JSON.stringify(values()));document.querySelector('#project-draft-state').textContent='Unsaved browser draft.';}catch{document.querySelector('#project-draft-state').textContent='Keep this workspace open until your draft is saved.';}};
  [notesField,filesField,reflection,...document.querySelectorAll('[data-check-index]')].forEach(el=>el.addEventListener('input',cache));
  document.querySelector('#save-project').onclick=async()=>{const v=values();cache();const result=await api('/projects/'+id+'/progress',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({checklist:v.checklist,submission_notes:v.notes})});if(!projectHost.isConnected)return;if(!result.error)document.querySelector('#project-checklist-status').textContent=Object.values(v.checklist).filter(Boolean).length+'/'+p.checklist.length+' saved items';document.querySelector('#project-draft-state').textContent=result.error||'Working checklist and reflection saved. Final submission fields remain in this browser draft.';};
  document.querySelector('#submit-project').onclick=async()=>{cache();const result=await api('/projects/'+id+'/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({artifact_paths:filesField.value.split(',').map(x=>x.trim()).filter(Boolean),reflection:reflection.value})});if(!projectHost.isConnected)return;const feedback=document.querySelector('#project-feedback');feedback.innerHTML=result.error?`<p>${esc(result.error)}</p>`:`<section class="project-structure-result"><h3>Automatic evidence checks</h3><p><strong>${esc(result.status.replaceAll('_',' '))}</strong></p><ul>${(result.rubric||[]).map(r=>`<li>${esc(r.id==='analysis-quality'?'Analytical quality':r.id==='artifact'?'Required files':'Reflection structure')}: ${r.id==='analysis-quality'?'requires recorded review':r.result===100?'detected':'needs attention'}</li>`).join('')}</ul><p>These checks inspect required structure. Analytical quality is recorded separately in the review below.</p></section>`;if(!result.error){document.querySelector('.human-review-panel')?.remove();const updated=await api('/projects/'+id);if(!projectHost.isConnected)return;app.projectRecord=updated;if(updated.error){document.querySelector('#project-review-status').textContent='Review state unavailable; reload to check.';return;}document.querySelector('#project-submission-status').textContent=updated.latest_submission.status.replaceAll('_',' ');document.querySelector('#project-review-status').textContent='Checking recorded review…';attachHumanReviewPanel('project',id,updated.latest_submission,updated.human_review_rubric,feedback);}};
}
async function notes() { nav('notes'); const entries=await api('/notes'); if (!Array.isArray(entries)) { app.innerHTML=`<p>${esc(entries.error || 'Notes are unavailable.')}</p>`; return; } const tags=[...new Set(entries.flatMap(note=>note.tags))].sort(); const types=[...new Set(entries.map(note=>note.target_type))].sort(); const render=()=>{const tag=document.querySelector('#note-tag-filter').value;const type=document.querySelector('#note-type-filter').value;const filtered=entries.filter(note=>(!tag||note.tags.includes(tag))&&(!type||note.target_type===type));document.querySelector('#note-list').innerHTML=filtered.length?filtered.map(n=>`<div class="lesson"><a href="#note/${n.id}">${esc(n.title)}</a><div class="label">${esc(n.tags.join(', ') || 'no tags')} · ${esc(n.target_type)}</div></div>`).join(''):'<p>No notes match these filters.</p>';};app.innerHTML=`<div class="hero"><div><div class="eyebrow">Your local knowledge</div><h1>Notes</h1><p>Saved in your learner records and included in your Academy backup.</p></div><button id="new-note" class="button">New note</button></div><section class="card"><div class="grid" style="margin-bottom:14px"><label>Filter by tag<select id="note-tag-filter" style="display:block;width:100%;padding:10px;margin-top:6px"><option value="">All tags</option>${tags.map(tag=>`<option value="${esc(tag)}">${esc(tag)}</option>`).join('')}</select></label><label>Filter by attachment<select id="note-type-filter" style="display:block;width:100%;padding:10px;margin-top:6px"><option value="">All note types</option>${types.map(type=>`<option value="${esc(type)}">${esc(type)}</option>`).join('')}</select></label></div><div id="note-list"></div></section>`;document.querySelector('#new-note').onclick=()=>note();document.querySelector('#note-tag-filter').onchange=render;document.querySelector('#note-type-filter').onchange=render;render(); }
async function note(id) { nav('notes'); let n={title:'',body:'',target_type:'general',target_id:'',tags:[]};if(id){const all=await api('/notes');n=all.find(item=>String(item.id)===String(id));if(!n){app.innerHTML='<p>Note not found.</p>';return;}}app.innerHTML=`<a class="back" href="#notes">← Notes</a><article class="card" style="margin-top:18px"><label>Title<input id="note-title" value="${esc(n.title)}" style="display:block;width:100%;padding:10px;margin:6px 0 14px"></label><label>Note<textarea id="note-body" style="width:100%;min-height:180px">${esc(n.body)}</textarea></label><label>Tags (comma-separated)<input id="note-tags" value="${esc(n.tags.join(', '))}" style="display:block;width:100%;padding:10px;margin:6px 0 14px"></label><button id="save-note" class="button">Save note</button>${id?'<button id="delete-note" class="button secondary">Delete note</button>':''}<div id="note-feedback"></div></article>`;document.querySelector('#save-note').onclick=async()=>{const result=await api(id?`/notes/${id}`:'/notes',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:document.querySelector('#note-title').value,body:document.querySelector('#note-body').value,target_type:n.target_type,target_id:n.target_id,tags:document.querySelector('#note-tags').value.split(',')})});if(result.error){document.querySelector('#note-feedback').textContent=result.error;return;}location.hash='#notes';};const del=document.querySelector('#delete-note');if(del)del.onclick=async()=>{await api(`/notes/${id}`,{method:'DELETE'});location.hash='#notes';}; }
async function searchPage() { nav('search'); app.innerHTML=`<div class="hero"><div><div class="eyebrow">Local search</div><h1>Search the Academy</h1><p>Search lessons, exercises, projects, datasets, and your notes without internet.</p></div></div><section class="card"><label>Search terms<input id="search-query" style="display:block;width:100%;padding:10px;margin:6px 0 14px"></label><button id="run-search" class="button">Search</button><div id="search-results"></div></section>`;document.querySelector('#run-search').onclick=async()=>{const q=document.querySelector('#search-query').value;const results=await api(`/search?q=${encodeURIComponent(q)}`);const excerpt=value=>esc(value).replaceAll('&lt;mark&gt;','<mark>').replaceAll('&lt;/mark&gt;','</mark>');document.querySelector('#search-results').innerHTML=results.error?`<p>${esc(results.error)}</p>`:results.length?results.map(r=>`<div class="lesson"><strong>${esc(r.title)}</strong> <span class="tag">${esc(r.kind)}</span><p>${excerpt(r.snippet)}</p></div>`).join(''):'<p>No local results. Try a shorter or different term.</p>';}; }
async function progress() { nav('progress'); const skills=await api('/mastery'); app.innerHTML=`<div class="hero"><div><div class="eyebrow">Evidence, not clicks</div><h1>Mastery progress</h1><p>Evidence scores combine graded attempts. Strong status also requires two distinct independent tasks and a later successful review.</p></div></div><section class="card">${skills.length?skills.map(s=>`<div class="lesson"><strong>${esc(s.skill_id)}</strong><span class="tag">${esc(s.band)}</span><div class="progress"><i style="width:${s.score}%"></i></div><div class="label">Evidence score: ${s.score}% from ${s.evidence_count} item${s.evidence_count===1?'':'s'} · ${s.independent_tasks} independent task${s.independent_tasks===1?'':'s'} · later review ${s.review_recalled?'completed':'pending'}</div></div>`).join(''):'<p>Complete a graded exercise or assessment to create your first mastery evidence.</p>'}</section>`; }
async function resources() { nav('resources'); const [datasets, jupyter] = await Promise.all([api('/datasets'), api('/jupyter/status')]); app.innerHTML=`<div class="hero"><div><div class="eyebrow">Local learning assets</div><h1>Resources</h1><p>Datasets and notebook templates stay on this ${document.documentElement.dataset.runtime==='ios'?'device':'computer'}.</p></div></div><section class="card"><h2>Datasets</h2>${datasets.map(d=>`<div class="lesson"><strong>${esc(d.title)}</strong><p>${esc(d.description || '')}</p><span class="tag">${esc(d.format || 'local file')}</span></div>`).join('') || '<p>No datasets are available yet.</p>'}</section><section class="card" style="margin-top:20px"><h2>Jupyter notebook</h2><p>${esc(jupyter.message)}</p><button id="create-notebook" class="button">Create starter sales notebook</button><div id="notebook-feedback" style="margin-top:12px"></div><p class="label">${document.documentElement.dataset.runtime==='ios'?'Creating a notebook saves a learner copy on this device. Export it to Files or include it in your backup to use Jupyter on a computer.':'Creating a notebook saves a learner copy in workspace\\notebooks and never replaces an existing copy. Jupyter is optional and runs learner code directly on this computer; it is outside the Academy safe runner. Start it separately to open a notebook.'}</p></section>`;document.querySelector('#create-notebook').onclick=async()=>{const result=await api('/jupyter/notebooks/starter-sales-analysis',{method:'POST'});const feedback=document.querySelector('#notebook-feedback');feedback.textContent=result.error || result.message;if(result.download_url){const link=document.createElement('a');link.href=result.download_url;link.download=result.download_filename||'starter_sales_analysis.ipynb';link.className='button secondary';link.textContent=result.download_filename?'Export notebook and data to Files':'Export notebook to Files';feedback.append(document.createElement('br'),link);}}; }
const renderResourcesWithoutPracticeKit = resources;
resources = async () => { await renderResourcesWithoutPracticeKit(); app.insertAdjacentHTML('beforeend','<section class="card" style="margin-top:20px"><h2>Offline practice kit</h2><p>Extract the small kit and open START_HERE.md. It contains original Analytics, modelling, text/retrieval and simulated release workflows, changed cases, hints and review examples. Python work runs outside the Academy; no setup starts here.</p><p><a class="button secondary" href="/api/external-labs/core-v1/bundle">Download practice kit</a></p><details><summary>Check after your independent attempt</summary><p><a href="/api/external-labs/core-v1/bundle?solutions=1">Download kit with answer notes</a>. Keep your own attempt and record corrections.</p></details></section>'); };
const renderResources = resources;
resources = async () => { await renderResources(); const datasets = await api('/datasets'); document.querySelectorAll('#app .lesson').forEach((item, index) => { const dataset = datasets[index]; if (dataset) item.insertAdjacentHTML('beforeend', `<br><a class="button secondary" style="margin-top:10px" href="#dataset/${dataset.id}">Open dataset</a>`); }); };
const renderResourcesWithDatasets = resources;
resources = async () => { await renderResourcesWithDatasets(); const jupyter = await api('/jupyter/status'); if (!jupyter.available) return; const feedback = document.querySelector('#notebook-feedback'); if (!feedback || document.querySelector('#launch-jupyter')) return; feedback.insertAdjacentHTML('beforebegin', '<button id="launch-jupyter" class="button secondary">Launch local Jupyter</button>'); document.querySelector('#launch-jupyter').onclick = async () => { const result = await api('/jupyter/launch', {method: 'POST'}); feedback.textContent = result.error || result.message; }; };
async function wireCareerPracticeEvidence() {
  const career = await api('/career');
  if (!career.practice?.length || document.querySelector('#career-evidence')) return;
  const cards = career.practice.map(item => `<article class="lesson" data-career-evidence="${esc(item.id)}"><strong>${esc(item.title)}</strong><p>${esc(item.prompt)}</p><textarea data-career-response style="width:100%;min-height:110px" placeholder="Write your response or paste your outline here."></textarea><button type="button" class="button secondary" data-save-career>Save response locally</button> <span class="label" data-career-feedback></span></article>`).join('');
  document.querySelector('#app')?.insertAdjacentHTML('beforeend', `<section id="career-evidence" class="card" style="margin-top:20px"><h2>Career practice evidence</h2><p>Save a response locally, then revisit it from Notes. Saving records practice evidence; it is not a credential or reviewer decision.</p>${cards}</section>`);
  const notes = await api('/notes');
  document.querySelectorAll('[data-career-evidence]').forEach(card => {
    const id = card.dataset.careerEvidence; let existing = notes.find(note => note.target_type === 'career_practice' && note.target_id === id);
    const response = card.querySelector('[data-career-response]'); const feedback = card.querySelector('[data-career-feedback]');
    if (existing) response.value = existing.body;
    card.querySelector('[data-save-career]').onclick = async () => {
      const result = await api(existing ? `/notes/${existing.id}` : '/notes', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({title:`Career practice: ${card.querySelector('strong').textContent}`, body:response.value, target_type:'career_practice', target_id:id, tags:['career','evidence']})});
      if (!result.error) existing = result;
      feedback.textContent = result.error || 'Saved locally. Open Notes to continue.';
    };
  });
}
const renderResourcesWithCareer = resources;
window.addEventListener('hashchange', () => { if (location.hash === '#resources') setTimeout(wireCareerPracticeEvidence, 300); });
if (location.hash === '#resources') setTimeout(wireCareerPracticeEvidence, 300);
resources = async () => { await renderResourcesWithCareer(); const [career, capstones] = await Promise.all([api('/career'), api('/capstones')]); const assets = (career.assets || []).map(asset => `<details class="lesson"><summary><strong>${esc(asset.title)}</strong> <span class="tag">${esc(asset.kind)}</span></summary><pre><code>${esc(asset.body)}</code></pre></details>`).join(''); const practice = (career.practice || []).map(item => `<details class="lesson"><summary><strong>${esc(item.title)}</strong> <span class="tag">${esc(item.type)}</span></summary><p>${esc(item.prompt)}</p><p><strong>Skills practised:</strong> ${esc(item.skills.join('; '))}</p><p><strong>Deliverables:</strong> ${esc(item.deliverables.join('; '))}</p><p><strong>Evaluation criteria:</strong> ${esc(item.evaluation_criteria.join('; '))}</p></details>`).join(''); const capstoneItems = (capstones || []).map(item => `<div class="lesson"><a href="#capstone/${item.id}"><strong>${esc(item.title)}</strong></a><p>${esc(item.scope)}</p><span class="tag">${esc(item.status.replace('_', ' '))}</span>${item.locked ? `<p class="label">Complete project evidence: ${esc(item.missing_project_prerequisites.join(', ') || 'none')}; assessment: ${esc(item.missing_assessment_prerequisites.join(', ') || 'none')}.</p>` : `<p class="label">Open the capstone to submit evidence from workspace\\capstones\\${esc(item.id)}.</p>`}</div>`).join(''); document.querySelector('#app').insertAdjacentHTML('beforeend', `<section class="card" style="margin-top:20px"><h2>Professional practice</h2><p>These local templates and interview prompts help you communicate honest, reproducible work. They do not replace evidence or independent review.</p>${assets}${practice}</section><section class="card" style="margin-top:20px"><h2>Capstone</h2><p>Capstones simulate professional work and remain locked until their stated evidence gates are met.</p>${capstoneItems || '<p>No capstones are available yet.</p>'}</section>`); };
async function capstone(id) { nav('resources'); const item = await api(`/capstones/${id}`); if (item.error) { app.innerHTML = '<p>Capstone not found.</p>'; return; } if (item.locked) { app.innerHTML = `<a class="back" href="#resources">← Resources</a><article class="card" style="margin-top:18px"><div class="eyebrow">Capstone prerequisite</div><h1>${esc(item.title)} is locked</h1><p>${esc(item.message)}</p><h2>Required before opening</h2><p><strong>Project evidence:</strong> ${esc((item.missing_project_prerequisites || []).join(', ') || 'none')}</p><p><strong>Assessment:</strong> ${esc((item.missing_assessment_prerequisites || []).join(', ') || 'none')}</p></article>`; return; } const artifacts = item.evidence_requirements.map(requirement => `${requirement.name} (${requirement.extensions.join(', ')})`).join('; '); app.innerHTML = `<a class="back" href="#resources">← Resources</a><article class="card" style="margin-top:18px"><div class="eyebrow">${item.estimated_hours} hours · ${esc(item.status.replace('_', ' '))}</div><h1>${esc(item.title)}</h1><p>${esc(item.scope)}</p><h2>Requirements</h2><ul>${item.requirements.map(requirement => `<li>${esc(requirement)}</li>`).join('')}</ul><h2>Submit local evidence</h2><p>Save required files in <code>workspace\\capstones\\${esc(id)}</code>. Required: ${esc(artifacts)}.</p><label>Artifact filenames (comma-separated)<input id="capstone-artifacts" placeholder="analysis.md, stakeholder_brief.md" style="display:block;width:100%;padding:10px;margin:6px 0 14px"></label><label>Reflection (include a finding and a limitation)<textarea id="capstone-reflection" style="display:block;width:100%;min-height:120px;padding:10px;margin:6px 0 14px"></textarea></label><button id="submit-capstone" class="button">Submit local evidence</button><div id="capstone-feedback"></div></article>`; document.querySelector('#submit-capstone').onclick = async () => { const result = await api(`/capstones/${id}/submit`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({artifact_paths:document.querySelector('#capstone-artifacts').value.split(',').map(value => value.trim()).filter(Boolean), reflection:document.querySelector('#capstone-reflection').value})}); document.querySelector('#capstone-feedback').innerHTML = result.error ? `<p>${esc(result.error)}</p>` : `<p><strong>${esc(result.status)}</strong></p><p>${esc(result.message)}</p>`; }; }
async function dataset(id) { nav('resources'); const item = await api(`/datasets/${id}`); if (item.error) { app.innerHTML = '<p>Dataset not found.</p>'; return; } const headers = item.schema.map(column => `<th>${esc(column.name)}</th>`).join(''); const rows = item.preview.map(row => `<tr>${item.schema.map(column => `<td>${esc(row[column.name])}</td>`).join('')}</tr>`).join(''); app.innerHTML = `<a class="back" href="#resources">← Resources</a><article class="card" style="margin-top:18px"><div class="eyebrow">${esc(item.category)} · ${esc(item.license)}</div><h1>${esc(item.title)}</h1><p>${esc(item.description)}</p><h2>Data dictionary</h2><table><thead><tr><th>Column</th><th>Type</th><th>Description</th></tr></thead><tbody>${item.schema.map(column => `<tr><td>${esc(column.name)}</td><td>${esc(column.type)}</td><td>${esc(column.description)}</td></tr>`).join('')}</tbody></table><h2>Local preview</h2><table><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table><h2>Dataset notes</h2><pre><code>${esc(item.readme)}</code></pre></article>`; }
const renderCoursesWithReleaseBoundary = courses;
courses = async () => { await renderCoursesWithReleaseBoundary(); document.querySelectorAll('#app .level.planned .lesson').forEach(item => item.remove()); };
async function masteryProgressWithReviews() { nav('progress'); const [skills, due] = await Promise.all([api('/mastery'), api('/reviews/due')]); app.innerHTML = `<div class="hero"><div><div class="eyebrow">Evidence, not clicks</div><h1>Mastery progress</h1><p>Evidence scores combine graded attempts. Strong status also requires two distinct independent tasks and a later successful review.</p></div></div>${due.length ? `<section class="card" style="margin-bottom:20px"><h2>Reviews due</h2><p>Return to practice these skills to build durable recall.</p>${due.map(item => `<div class="lesson"><strong>${esc(item.skill_id)}</strong><br><a class="button secondary" href="#practice">Open practice</a></div>`).join('')}</section>` : ''}<section class="card">${skills.length ? skills.map(s => `<div class="lesson"><strong>${esc(s.skill_id)}</strong><span class="tag">${esc(s.band)}</span><div class="progress"><i style="width:${s.score}%"></i></div><div class="label">Evidence score: ${s.score}% from ${s.evidence_count} item${s.evidence_count === 1 ? '' : 's'} · ${s.independent_tasks} independent task${s.independent_tasks === 1 ? '' : 's'} · later review ${s.review_recalled ? 'completed' : 'pending'}</div></div>`).join('') : '<p>Complete a graded exercise or assessment to create your first mastery evidence.</p>'}</section>`; }
progress = masteryProgressWithReviews;
// Human-review records are deliberately attached to one immutable submission.
// They document a person's judgement; they do not change learner status or
// certify analytical correctness.
function humanReviewPanel(type, targetId, submission, criteria) {
  const label = type === 'project' ? 'project' : 'capstone';
  return `<section class="card human-review-panel" style="margin:18px 0" data-review-type="${esc(type)}" data-review-target="${esc(targetId)}" data-review-submission="${submission.id}">
    <div class="eyebrow">Human review record</div>
    <h2>Record a self-attested review</h2>
    <p>This record is attached only to evidence submission #${submission.id}. It is append-only, does not change submission status, and is not a certificate or approval of analytical correctness.</p>
    <div class="grid" style="margin-bottom:14px"><label>Reviewer name<input data-reviewer-name style="display:block;width:100%;padding:10px;margin-top:6px" autocomplete="name"></label><label>Role or relationship (optional)<input data-reviewer-role style="display:block;width:100%;padding:10px;margin-top:6px" placeholder="e.g. peer reviewer"></label></div>
    <label>Review decision<select data-review-decision style="display:block;width:100%;padding:10px;margin:6px 0 14px"><option value="needs_revision">Needs revision</option><option value="meets_rubric">Meets stated rubric — not certification</option><option value="unable_to_review">Unable to review</option></select></label>
    <h3 style="font-size:16px">Anchored rubric observations</h3>
    <p class="label">Rate every authored criterion using its local 0–3 anchors, then explain the evidence observed.</p>
    ${criteria.map((criterion, index) => `<section class="lesson"><strong>${esc(criterion.label)}</strong>${criterion.critical_boundary ? ' <span class="tag">critical boundary</span>' : ''}<p class="label">${esc(criterion.reviewer_guidance)}</p><label class="label" style="display:block;margin-top:7px">Rating<select data-review-rating="${index}" style="display:block;width:100%;padding:8px;margin-top:4px">${Object.entries(criterion.anchors).sort(([left], [right]) => Number(left) - Number(right)).map(([rating, anchor]) => `<option value="${rating}"${rating === '2' ? ' selected' : ''}>${rating} — ${esc(anchor)}</option>`).join('')}</select></label><label class="label" style="display:block;margin-top:7px">Comment<textarea data-review-comment="${index}" style="display:block;width:100%;min-height:70px;padding:8px;margin-top:4px" placeholder="State the evidence observed and any concern."></textarea></label></section>`).join('')}
    <label style="display:block;margin:14px 0"><input type="checkbox" data-review-attestation> I confirm this is my own human review of the exact local submission identified above.</label>
    <label>Overall notes<textarea data-review-notes style="display:block;width:100%;min-height:110px;padding:10px;margin:6px 0 14px" placeholder="Explain the decision, evidence seen, and any requested follow-up."></textarea></label>
    <button type="button" class="button" data-save-human-review>Record review</button><div data-human-review-feedback style="margin-top:12px"></div><div data-human-review-history></div>
  </section>`;
}
async function wireHumanReviewPanel(panel, criteria) {
  const type = panel.dataset.reviewType;
  const targetId = panel.dataset.reviewTarget;
  const submissionId = panel.dataset.reviewSubmission;
  const path = `/${type}s/${encodeURIComponent(targetId)}/submissions/${encodeURIComponent(submissionId)}/reviews`;
  const feedback = panel.querySelector('[data-human-review-feedback]');
  const history = panel.querySelector('[data-human-review-history]');
  const rubricLabel = Object.fromEntries(criteria.map(item => [item.id, item.label]));
  const renderHistory = records => {
    const reviewState=type==='project'?document.querySelector('#project-review-status'):null;
    if(reviewState)reviewState.textContent=Array.isArray(records)&&records.length?records[0].decision.replaceAll('_',' ')+' · recorded review':'Awaiting a recorded review';
    if (!Array.isArray(records)) { history.innerHTML = `<p class="label">${esc(records.error || 'Review history is unavailable.')}</p>`; return; }
    history.innerHTML = records.length ? `<h3 style="font-size:16px;margin-top:22px">Recorded reviews for this exact submission</h3>${records.map(record => `<details class="lesson"><summary><strong>${esc(record.decision.replace('_', ' '))}</strong> · ${esc(record.reviewer_name)} · ${esc(record.reviewed_at)}</summary><p>${esc(record.notes)}</p><ul>${record.rubric.map(item => `<li><strong>${esc(rubricLabel[item.criterion] || item.criterion)}</strong>: ${item.rating}/3 — ${esc(item.comment)}</li>`).join('')}</ul><p class="label">Manifest digest: ${esc(record.artifact_manifest_sha256)}</p></details>`).join('')}` : '<p class="label">No human review has been recorded for this exact submission yet.</p>';
  };
  renderHistory(await api(path));
  panel.querySelector('[data-save-human-review]').onclick = async () => {
    const rubric = criteria.map((criterion, index) => ({
      criterion: criterion.id,
      rating: Number(panel.querySelector(`[data-review-rating="${index}"]`).value),
      comment: panel.querySelector(`[data-review-comment="${index}"]`).value
    }));
    const result = await api(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
      reviewer_name: panel.querySelector('[data-reviewer-name]').value,
      reviewer_role: panel.querySelector('[data-reviewer-role]').value,
      self_attested: panel.querySelector('[data-review-attestation]').checked,
      decision: panel.querySelector('[data-review-decision]').value,
      rubric,
      notes: panel.querySelector('[data-review-notes]').value
    })});
    feedback.innerHTML = result.error ? `<p>${esc(result.error)}</p>` : `<p><strong>Review recorded.</strong> ${esc(result.message)}</p>`;
    if (!result.error) renderHistory(await api(path));
  };
}
function attachHumanReviewPanel(type, targetId, submission, criteria, anchor) {
  if (!submission || !Number.isInteger(submission.id) || !Array.isArray(criteria) || !criteria.length || document.querySelector('.human-review-panel')) return;
  anchor.insertAdjacentHTML('afterend', humanReviewPanel(type, targetId, submission, criteria));
  wireHumanReviewPanel(document.querySelector('.human-review-panel'), criteria);
}
const renderProjectWithHumanReview = project;
project = async id => {
  await renderProjectWithHumanReview(id);
  const current = app.projectRecord?.id===id?app.projectRecord:await api(`/projects/${id}`);
  const anchor = document.querySelector('#project-feedback');
  if (anchor && !current.error) attachHumanReviewPanel('project', id, current.latest_submission, current.human_review_rubric, anchor);
};
const renderCapstoneWithHumanReview = capstone;
capstone = async id => {
  await renderCapstoneWithHumanReview(id);
  const current = await api(`/capstones/${id}`);
  const anchor = document.querySelector('#capstone-feedback');
  if (anchor && !current.error) attachHumanReviewPanel('capstone', id, current.latest_submission, current.human_review_rubric, anchor);
};
function wrapResponsiveTables() {
  app?.querySelectorAll('table').forEach(table => {
    if (table.parentElement?.classList.contains('table-scroll')) return;
    const wrapper = document.createElement('div');
    wrapper.className = 'table-scroll';
    wrapper.tabIndex = 0;
    wrapper.setAttribute('role', 'region');
    wrapper.setAttribute('aria-label', 'Scrollable data table');
    table.before(wrapper); wrapper.append(table);
  });
}
function announceRoute() {
  const heading = app?.querySelector('h1');
  const title = heading?.textContent?.trim() || 'MBANI Data Academy';
  document.title = `${title} | MBANI Learning Studio`;
  if (routeAnnouncement) routeAnnouncement.textContent = `${title}. Page loaded.`;
  wrapResponsiveTables();
  if (location.hash === '#resources') wireCareerPracticeEvidence();
  if (heading) { heading.tabIndex = -1; heading.focus(); }
  else app?.focus();
}
async function renderRoute() {
  AcademyGuided.dispose();
  AcademyVideos.cleanup();
  const value = location.hash.slice(1) || 'dashboard'; const [page, id] = value.split('?')[0].split('/');
  const identity = raw => { const [base,query='']=raw.split('?');const params=new URLSearchParams(query);if(base.startsWith('lesson/'))params.delete('section');params.sort();return base+'?'+params; };
  const current = () => identity(location.hash.slice(1)||'dashboard')===identity(value);
  window.MbaniStudio?.setRoute(page,id);
  app?.setAttribute('aria-busy', 'true');
  try {
    await AcademyAccount.ready();
    if (!current()) return;
    if(AcademyAccount.isGuest()){
      await AcademyAccount.renderGuest(page,id,new URLSearchParams(value.split('?')[1]||''));
      if(current()){window.MbaniStudio?.setRoute(page,id);announceRoute();}return;
    }
    await initializeLearningPath();
    if (!current()) return;
    const requestedCourse=new URLSearchParams(value.split('?')[1]||'').get('path');
    if(['project','capstone','assessment'].includes(page)&&pathNames[requestedCourse]&&requestedCourse!==activeLearningPath())await chooseLearningPath(requestedCourse);
    if(page==='lesson'&&id) await ensureLearningPathForLesson(id,new URLSearchParams(value.split('?')[1]||'').get('path'));
    if (!current()) return;
    if (page === 'account'||page === 'profile') await AcademyAccount.profile(); else if (page === 'lesson' && id) await lesson(id); else if (page === 'exercise' && id) await exercise(id); else if (page === 'assessment' && id) await assessment(id); else if (page === 'project' && id) await project(id); else if (page === 'capstone' && id) await capstone(id); else if (page === 'dataset' && id) await dataset(id); else if (page === 'note') await note(id); else if (page === 'case' && id) await casePage(id); else if (page === 'courses') await pathsPage(); else if (page === 'path' && id) await pathPage(id); else if (page === 'subjects') await catalogPage(); else if (page === 'workshop') await workshopPage(); else if (page === 'ai-library') await (typeof aiLibraryPage==='function'?aiLibraryPage(id):workshopPage()); else if (page === 'course' && id) await coursePage(id); else if (page === 'settings') await settingsPage(); else if (page === 'certificates') await certificatesPage(); else if (page === 'certificate' && id) await certificatePage(id); else if (page === 'practice') await laboratoryPage(); else if (page === 'assessments') await assessments(); else if (page === 'projects') await projects(); else if (page === 'resources') await resources(); else if (page === 'notes') await notes(); else if (page === 'search') await searchPage(); else if (page === 'progress') await progress(); else if (page === 'sync') await cloudSyncPage(); else await pathDashboard();
    if (!current()) return;
    await enhanceLearningPage(page, id);
    if (!current()) return;
    await AcademyCases.enhance(page,id);
    if (!current()) return;
    await AcademyVideos.mount(page, id);
    if (!current()) return;
    await enhanceCloudPage();
    window.MbaniStudio?.setRoute(page,id);
    announceRoute();
  } catch(error) { if(AcademyAccount.isGuest()) await AcademyAccount.renderGuest(page,id,new URLSearchParams(value.split('?')[1]||'')); else throw error; } finally { app?.setAttribute('aria-busy', 'false'); }
}
let routeRunning = false, routeQueued = false;
async function route() {
  AcademyGuided.dispose();
  AcademyVideos.cleanup();
  routeQueued = true;
  if (routeRunning) return;
  routeRunning = true;
  try {
    while (routeQueued) { routeQueued = false; await renderRoute(); }
  } finally { routeRunning = false; }
}
window.addEventListener('hashchange', route); route();

window.addEventListener('pageshow',async event=>{if(event.persisted&&AcademyAccount.isCloud()){await AcademyAccount.ready(true);route();}});
