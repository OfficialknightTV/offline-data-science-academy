/* Paths share canonical lesson records; selection is an ordinary synced preference. */
let selectedLearningPath='data-science', pathReady=null;
const pathNames={'data-science':'Data Science','data-analytics':'Data Analytics','ai-masterclass':'AI Masterclass'};
function activeLearningPath(){return selectedLearningPath;}
async function initializeLearningPath(){
  if(!pathReady)pathReady=(async()=>{const s=await api('/settings');selectedLearningPath=pathNames[s.learning_path]?s.learning_path:'data-science';
    const control=document.querySelector('#path-choice');if(control){control.value=selectedLearningPath;control.onchange=async()=>{await chooseLearningPath(control.value);location.hash='#path/'+selectedLearningPath;};}})();
  return pathReady;
}
async function chooseLearningPath(id){
  if(!pathNames[id])return;
  selectedLearningPath=id;const control=document.querySelector('#path-choice');if(control)control.value=id;
  const result=await api('/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({learning_path:id})});
  const status=document.querySelector('#path-status');if(status)status.textContent=result.error||'Learning path saved.';
}
async function ensureLearningPathForLesson(id,explicit){
  const all=await api('/paths');if(!all.paths)return;
  const includes=p=>p.modules.some(m=>m.lesson_ids.includes(id));
  const desired=all.paths.find(p=>p.id===explicit&&includes(p))||all.paths.find(p=>p.id===selectedLearningPath&&includes(p))||all.paths.find(includes);
  if(desired&&desired.id!==selectedLearningPath)await chooseLearningPath(desired.id);
}
function pathCard(p){return `<article class="card course-card"><span class="tag">${p.status==='available'?'Available':'Planned'}</span><h2>${esc(p.title)}</h2><p>${esc(p.summary)}</p><p>${p.lessons_completed}/${p.lessons_total} lessons · ${p.modules.length} modules</p><div class="progress"><i style="width:${p.progress_percent}%"></i></div><a class="button secondary" href="#path/${p.id}">${p.status==='available'?'Open roadmap':'View plan'}</a></article>`;}
async function pathsPage(){
  nav('courses');const data=await api('/paths');if(data.error){app.innerHTML=`<h1>Learning paths</h1><p>${esc(data.error)}</p>`;return;}
  app.innerHTML=`<div class="hero"><div><div class="eyebrow">MBANI / Learning paths</div><h1>Choose what to learn</h1><p>Start Analytics independently, or build from practical AI use through technical foundations. Shared lessons keep one completion record.</p></div><a class="back" href="#subjects">Browse subject courses</a></div><section class="course-grid">${data.paths.map(pathCard).join('')}</section>`;
}
async function pathPage(id){
  nav('courses');const p=await api('/paths/'+encodeURIComponent(id));if(p.error){app.innerHTML=`<h1>Path unavailable</h1><p>${esc(p.error)}</p>`;return;}
  await chooseLearningPath(id);
  app.innerHTML=`<a class="back" href="#courses">← Learning paths</a><div class="hero"><div><div class="eyebrow">${p.status==='available'?'Your roadmap':'In preparation'}</div><h1>${esc(p.title)}</h1><p>${esc(p.summary)}</p></div>${p.next_lesson?`<a class="button" href="#lesson/${p.next_lesson.id}?path=${p.id}">Continue learning</a>`:''}</div><section class="card"><h2>Your progress</h2><p>${p.lessons_completed}/${p.lessons_total} lessons complete · ${p.progress_percent}%</p><div class="progress"><i style="width:${p.progress_percent}%"></i></div><p>Earn a completion certificate through required practice, module checkpoints and a final assessment at 80% or above, plus a submitted capstone and recorded rubric review.</p><a href="#certificates">See certificate requirements</a></section>${p.status==='planned'?'<section class="card section-gap"><h2>Being authored</h2><p>This path is planned. Its certificate remains disabled until all required modules are released.</p></section>':p.modules.map((m,n)=>`<section class="card section-gap"><div class="eyebrow">Module ${n+1} · ${m.lessons_completed}/${m.lesson_ids.length} lessons</div><h2>${esc(m.title)}</h2>${m.lessons.map(l=>`<div class="lesson"><a href="#lesson/${l.id}?path=${p.id}">${l.completed?'✓ ':''}${esc(l.title)}</a><div class="label">${l.completed?'Completed':l.missing_prerequisites.length?'Complete foundations first':'Ready to learn'}</div></div>`).join('')}<a class="button secondary" href="#assessment/${m.assessment_id}">Module checkpoint · ${m.checkpoint_score}%</a></section>`).join('')}<section class="card section-gap"><h2>Final evidence</h2>${p.final_assessment_id?`<p><a href="#assessment/${p.final_assessment_id}">Final assessment · pass at 80%</a></p>`:''}${p.capstone_ids.map(c=>`<p><a href="#capstone/${c}">${esc(c.replaceAll('-',' '))}</a></p>`).join('')}<p>Written work uses a recorded rubric review. Self-review is labelled; quiz results alone do not establish professional competence.</p></section>`;
}
async function pathDashboard(){
  nav('dashboard');const [p,all,activity]=await Promise.all([api('/paths/'+selectedLearningPath),api('/paths'),api('/activity')]);
  if(p.error){app.innerHTML=`<h1>Dashboard</h1><p>${esc(p.error)}</p>`;return;}
  const next=p.next_lesson;
  app.innerHTML=`<div class="hero"><div><div class="eyebrow">MBANI / Your learning dashboard</div><h1>${esc(p.title)}</h1><p>Read, practise, review and build evidence at your own pace.</p></div><a class="button secondary" href="#courses">Choose a path</a></div><div class="grid"><section class="card"><div class="eyebrow">Continue learning</div><h2>${next?esc(next.title):p.status==='planned'?'This path is in preparation':'Review your completion evidence'}</h2><p>${next?'Your next accessible lesson is ready. Written lessons work offline in the installed PC copy.':'Use your roadmap to review practice, checkpoints and capstone requirements.'}</p><a class="button" href="${next?'#lesson/'+next.id+'?path='+p.id:'#path/'+p.id}">${next?'Continue lesson':'Open roadmap'}</a></section><section class="card"><div class="metric">${p.progress_percent}%</div><p>${p.lessons_completed} of ${p.lessons_total} lessons in this path</p><div class="progress"><i style="width:${p.progress_percent}%"></i></div><p>${p.modules.filter(m=>m.checkpoint_score>=80).length}/${p.modules.length} module checkpoints passed</p></section></div><section class="study-grid section-gap"><article class="card"><h2>01 / Learn</h2><p>Predict the worked example before reading its answer.</p><a href="#path/${p.id}">Your roadmap</a></article><article class="card"><h2>02 / Practise</h2><p>Explain your reasoning, solve a small task, then inspect feedback.</p><a href="#practice">Practice library</a></article><article class="card"><h2>03 / Apply</h2><p>Use an external tool for substantial work. Keep evidence and review its limitations.</p><a href="#projects">Projects and capstones</a></article></section><div class="hero section-gap"><div><h2>Your learning paths</h2><p>Switch paths without duplicating shared progress.</p></div></div><section class="course-grid">${(all.paths||[]).map(pathCard).join('')}</section><section class="card section-gap"><h2>Recent activity</h2>${(activity.recent||[]).slice(0,5).map(i=>`<div class="lesson"><a href="#${i.kind}/${i.target}">${esc(i.title)}</a></div>`).join('')||'<p>Completed lessons and submitted practice appear here.</p>'}<a href="#progress">Review your learning evidence</a></section>`;
}
async function workshopPage(){nav('notes');app.innerHTML='<h1>Prompt workshop</h1><section class="card"><p>The workshop will open with the AI Masterclass release. Your existing Notes remain available.</p><a href="#notes">Open Notes</a></section>';}
