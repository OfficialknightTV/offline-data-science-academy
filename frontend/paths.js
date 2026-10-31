/* Courses share canonical lessons; choosing a course is an ordinary synced preference. */
let selectedLearningPath='data-science', pathReady=null, courseSavePending=false, courseChoiceVersion=0, courseSaveQueue=Promise.resolve();
const pathNames={'data-science':'Data Science','data-analytics':'Data Analytics','ai-masterclass':'AI Masterclass'};
function activeLearningPath(){return selectedLearningPath;}
function courseIcon(name){return window.MbaniStudio?.icon(name)||'<span aria-hidden="true">→</span>';}
function courseLessonUrl(id,path,section){return '#lesson/'+encodeURIComponent(id)+'?path='+encodeURIComponent(path)+(section?'&section='+encodeURIComponent(section):'');}
function courseCover(id){return 'assets/course-'+id+'.svg';}
function courseNumber(value){return Math.max(0,Number(value)||0);}
function courseProgress(p){
  if(!p.lessons_total)return '<p class="label">Lesson release pending</p>';
  const value=Math.min(100,courseNumber(p.progress_percent));
  return `<div class="progress studio-progress" role="progressbar" aria-label="${esc(p.title)} lessons completed" aria-valuemin="0" aria-valuemax="${p.lessons_total}" aria-valuenow="${p.lessons_completed}"><i style="width:${value}%"></i></div>`;
}
async function initializeLearningPath(){
  if(!pathReady)pathReady=(async()=>{
    const settings=await api('/settings');selectedLearningPath=pathNames[settings.learning_path]?settings.learning_path:'data-science';
    const control=document.querySelector('#path-choice');
    if(control){control.value=selectedLearningPath;control.onchange=async()=>{await chooseLearningPath(control.value);location.hash='#path/'+selectedLearningPath;};}
  })();
  return pathReady;
}
async function chooseLearningPath(id){
  if(!pathNames[id])return {error:'Choose an available course.'};
  const changed=selectedLearningPath!==id;selectedLearningPath=id;
  const control=document.querySelector('#path-choice');if(control)control.value=id;
  if(!changed&&!courseSavePending)return {learning_path:id};
  const version=++courseChoiceVersion;
  const save=()=>api('/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({learning_path:id})});
  courseSaveQueue=courseSaveQueue.then(save,save);
  const result=await courseSaveQueue;
  if(version===courseChoiceVersion){
    courseSavePending=Boolean(result.error);
    const status=document.querySelector('#path-status');
    if(status){status.textContent=result.error?'Course selected here; saving is pending.':'Course saved.';status.title=result.error||'';status.classList.toggle('sr-only',!result.error);}
  }
  return result;
}
async function ensureLearningPathForLesson(id,explicit){
  const all=await api('/paths');if(!all.paths)return;
  const includes=p=>p.modules.some(m=>m.lesson_ids.includes(id));
  const desired=all.paths.find(p=>p.id===explicit&&includes(p))||all.paths.find(p=>p.id===selectedLearningPath&&includes(p))||all.paths.find(includes);
  if(desired&&desired.id!==selectedLearningPath)await chooseLearningPath(desired.id);
}
async function courseResume(p,lessons){
  if(p.status!=='available')return {lesson:null,position:null};
  const list=Array.isArray(lessons)?lessons:[];
  const fallback=p.next_lesson?(list.find(l=>l.id===p.next_lesson.id)||p.next_lesson):null;
  const candidates=list.filter(l=>!l.completed&&!(l.missing_prerequisites||[]).length&&l.last_opened_at)
    .sort((a,b)=>(Date.parse(b.last_opened_at)||0)-(Date.parse(a.last_opened_at)||0));
  const latest=candidates[0];
  if(!latest)return {lesson:fallback,position:null};
  const position=await api('/lessons/'+encodeURIComponent(latest.id)+'/reading-position');
  if(!position.error&&position.updated_at&&position.section_id)return {lesson:latest,position};
  return {lesson:fallback,position:null,positionUnavailable:Boolean(position.error)};
}
function pathCard(p){
  const available=p.status==='available';
  return `<article class="studio-course-card"><a class="course-cover" href="#path/${p.id}" tabindex="-1" aria-hidden="true"><img src="${courseCover(p.id)}" alt="" width="480" height="216" loading="lazy"></a><div class="studio-course-summary"><div class="studio-course-meta"><span class="tag">${available?'Available':'Planned'}</span><span>${p.modules.length} modules</span></div><h2><a href="#path/${p.id}">${esc(p.title)}</a></h2><p>${esc(p.summary)}</p>${courseProgress(p)}<p class="label">${p.lessons_completed} of ${p.lessons_total} lessons completed</p><div class="studio-course-footer"><a class="button secondary" href="#path/${p.id}">${available?'Open course':'View course plan'} ${courseIcon('arrow-right')}</a></div></div></article>`;
}
function courseFailure(title,error){app.innerHTML=`<section class="studio-empty"><div class="eyebrow">MBANI Learning Studio</div><h1>${esc(title)}</h1><p>${esc(error)}</p><a class="button secondary" href="#courses">Return to courses</a></section>`;}
async function pathsPage(){
  nav('courses');const data=await api('/paths');if(data.error){courseFailure('Courses unavailable',data.error);return;}
  app.innerHTML=`<section class="studio-catalogue"><header class="studio-page-heading"><div><div class="eyebrow">MBANI / Learning Studio</div><h1>Make room for your next skill.</h1><p>Choose a course, follow its foundations and build work you can explain.</p></div><a class="back" href="#subjects">Browse subject courses ${courseIcon('arrow-right')}</a></header><section class="studio-course-grid" aria-label="Academy courses">${data.paths.map(pathCard).join('')}</section><section class="studio-evidence section-gap"><h2>Your work stays connected.</h2><p>Shared lessons keep one completion record across courses. Each completed course has its own certificate; the whole-Academy award is separate.</p><a href="#certificates">Explore certificate requirements ${courseIcon('arrow-right')}</a></section></section>`;
}
function courseModule(m,index,p,nextId){
  const done=m.lessons_completed===m.lesson_ids.length,passed=m.checkpoint_score>=80;
  const recommended=m.lesson_ids.includes(nextId);
  return `<details class="module-row" ${recommended?'open':''}><summary class="module-summary"><span class="studio-module-number">${String(index+1).padStart(2,'0')}</span><span class="studio-module-copy"><strong>${esc(m.title)}</strong><span class="label">${m.lessons_completed}/${m.lesson_ids.length} lessons completed · ${passed?'Checkpoint passed':done?'Checkpoint remaining':'Learning in progress'}</span></span>${courseIcon('chevron-right')}</summary><div class="module-lessons">${m.summary?`<p>${esc(m.summary)}</p>`:''}${m.lessons.map(l=>`<div class="lesson"><a href="${courseLessonUrl(l.id,p.id)}">${l.completed?courseIcon('check-circle'):courseIcon('book-open')}<span>${esc(l.title)}</span></a><span class="label">${l.completed?'Completed':l.missing_prerequisites.length?'Foundations required':'Ready to learn'}</span></div>`).join('')}${m.assessment_id?`<a class="button secondary" href="#assessment/${m.assessment_id}?path=${p.id}">${passed?'Review module checkpoint':'Start module checkpoint'} ${courseIcon('arrow-right')}</a><p class="label">${passed?`Best passed score: ${m.checkpoint_score}%.`:'Pass at 80% or above.'} Opening the module does not start an attempt.</p>`:''}</div></details>`;
}
function courseEvidence(p){
  const state=(remaining)=>remaining?'Still required':'Requirements met';
  return `<section class="studio-evidence section-gap"><div class="eyebrow">Make your learning inspectable</div><h2>Practice, review and final evidence.</h2><p>Course completion combines lessons, required practice, assessments and reviewed work.</p><dl class="studio-metrics"><div><dt>Required exercises</dt><dd>${p.exercises_completed}/${p.exercises_total}</dd></div><div><dt>Required assessments</dt><dd>${p.missing_assessments.length} remaining</dd></div><div><dt>Project submissions</dt><dd>${state(p.missing_projects.length)}</dd></div><div><dt>Capstone review</dt><dd>${state(p.missing_capstones.length)}</dd></div></dl><div class="journey">${p.final_assessment_id?`<a class="button secondary" href="#assessment/${p.final_assessment_id}?path=${p.id}">Start final assessment ${courseIcon('arrow-right')}</a>`:''}${(p.project_ids||[]).map((id,i)=>`<a href="#project/${id}?path=${p.id}">Course project${p.project_ids.length>1?' '+(i+1):''}</a>`).join('')}${p.capstone_ids.map((id,i)=>`<a href="#capstone/${id}?path=${p.id}">Capstone${p.capstone_ids.length>1?' '+(i+1):''} and review</a>`).join('')}</div><p class="label">Required module checkpoints and the final pass at 80% or above. Written work needs a recorded rubric review; self-review remains labelled self-attested.</p><a href="#certificates">See your ${esc(p.title)} certificate requirements ${courseIcon('arrow-right')}</a></section>`;
}
async function pathPage(id){
  nav('courses');
  const [p,lessons]=await Promise.all([api('/paths/'+encodeURIComponent(id)),api('/lessons?path='+encodeURIComponent(id))]);
  if(p.error){courseFailure('Course unavailable',p.error);return;}
  await chooseLearningPath(id);
  const resume=await courseResume(p,lessons),next=resume.lesson;
  const indices=[0,Math.floor(p.modules.length/3),Math.floor(p.modules.length*2/3),p.modules.length-1];
  const highlights=[...new Set(indices)].map(i=>p.modules[i]).filter(Boolean);
  const first=p.modules[0]?.lessons[0];
  const firstData=Array.isArray(lessons)?lessons.find(l=>l.id===first?.id):null;
  const prerequisites=firstData?.prerequisites||first?.missing_prerequisites||[];
  const titleFor=id=>(Array.isArray(lessons)?lessons.find(l=>l.id===id)?.title:null)||id;
  app.innerHTML=`<section class="studio-course-home"><a class="back" href="#courses">← All courses</a><header class="studio-course-intro"><div><div class="eyebrow">MBANI Learning Studio / ${p.status==='available'?'Course overview':'Course plan'}</div><h1>${esc(p.title)}</h1><p>${esc(p.summary)}</p><div class="studio-course-meta"><span>${p.modules.length} modules</span><span>${p.lessons_total} lessons</span><span>${p.video_enabled?'Optional video support':'Written learning'}</span></div><div class="journey">${next?`<a class="button" href="${courseLessonUrl(next.id,p.id,resume.position?.section_id)}">${resume.position?'Resume your saved place':'Continue learning'} ${courseIcon('arrow-right')}</a>`:`<a class="button secondary" href="#certificates">Review completion requirements</a>`}</div>${resume.position?`<p class="label">Saved reading place in ${esc(next.title)}.</p>`:''}</div><div class="course-cover"><img src="${courseCover(p.id)}" alt="" width="480" height="216" aria-hidden="true"></div></header><div class="studio-dashboard-grid"><section class="studio-outcomes"><div class="eyebrow">The work ahead</div><h2>What you’ll work on</h2><ul>${highlights.map(m=>`<li>${esc(m.summary||m.title)}</li>`).join('')||'<li>Detailed course material is in preparation.</li>'}</ul><h3>Where to begin</h3>${prerequisites.length?`<p>Complete these foundations before the first lesson:</p><ul>${prerequisites.map(id=>`<li><a href="${courseLessonUrl(id,p.id)}">${esc(titleFor(id))}</a></li>`).join('')}</ul>`:`<p>${first?`Begin with <strong>${esc(first.title)}</strong>. Its foundations are included in this course.`:'Course release is pending.'}</p>`}</section><section class="studio-course-summary"><div class="eyebrow">Your recorded progress</div><h2>${p.lessons_completed}<span class="label"> / ${p.lessons_total} lessons</span></h2>${courseProgress(p)}<p>${p.modules.filter(m=>m.checkpoint_score>=80).length}/${p.modules.length} module checkpoints passed</p><p class="label">Reading position and completed learning requirements are recorded separately.</p></section></div>${p.status==='planned'?'<section class="studio-empty section-gap"><h2>Release pending</h2><p>This course is planned. Its certificate stays disabled until its required material is released.</p></section>':`<section class="section-gap"><header class="studio-page-heading"><div><div class="eyebrow">Your course roadmap</div><h2>One module at a time.</h2></div><p>Open a module to see its lessons and checkpoint.</p></header><div class="module-list">${p.modules.map((m,i)=>courseModule(m,i,p,next?.id)).join('')}</div></section>${courseEvidence(p)}`}</section>`;
}
function courseActivity(items,paths,preferred){
  return items.map(item=>{
    const pathForLesson=paths.find(p=>p.id===preferred&&p.modules.some(m=>m.lesson_ids.includes(item.target)))||paths.find(p=>p.modules.some(m=>m.lesson_ids.includes(item.target)));
    const href=item.kind==='lesson'&&pathForLesson?courseLessonUrl(item.target,pathForLesson.id):'#'+encodeURIComponent(item.kind)+'/'+encodeURIComponent(item.target)+'?path='+encodeURIComponent(preferred);
    const date=new Date(item.happened_at);const dateText=Number.isNaN(date.getTime())?'':date.toLocaleDateString();
    const kind={lesson:'Lesson completed',exercise:'Practice attempt',assessment:'Assessment submitted'}[item.kind]||'Learning activity';
    return `<li><a href="${href}">${esc(item.title)}</a><span class="label">${kind}${dateText?' · '+esc(dateText):''}</span></li>`;
  }).join('');
}
async function pathDashboard(){
  nav('dashboard');
  const [all,activity,lessons]=await Promise.all([api('/paths'),api('/activity'),api('/lessons?path='+selectedLearningPath)]);
  if(all.error){courseFailure('Dashboard unavailable',all.error);return;}
  const p=all.paths.find(item=>item.id===selectedLearningPath)||all.paths[0];
  if(!p){courseFailure('Courses unavailable','No course definitions are available.');return;}
  const resume=await courseResume(p,lessons),next=resume.lesson;
  const destination=next?courseLessonUrl(next.id,p.id,resume.position?.section_id):'#path/'+p.id;
  const title=next?next.title:p.status==='planned'?'This course awaits release':p.eligible?'Your course evidence is complete':'Bring your completed lessons together.';
  app.innerHTML=`<section class="studio-dashboard"><header class="studio-page-heading"><div><div class="eyebrow">MBANI / Learning Studio</div><h1>A little further, every day.</h1><p>Your work, your pace. Pick up where you left off.</p></div><a class="back" href="#courses">Explore courses ${courseIcon('arrow-right')}</a></header><section class="studio-continue" aria-labelledby="continue-heading"><div class="studio-continue-copy"><div class="eyebrow">${esc(p.title)} / ${resume.position?'Your saved reading place':'Continue learning'}</div><h2 id="continue-heading">${esc(title)}</h2><p>${next?esc(next.summary||'Open your next accessible lesson, then work through the explanation and practice.'):'Review practice, checkpoints and project evidence in your course overview.'}</p><a class="button" href="${destination}">${next?(resume.position?'Resume lesson':'Continue lesson'):'Open course overview'} ${courseIcon('arrow-right')}</a>${resume.position?'<p class="label">Your saved section opens automatically. Reading position does not award completion.</p>':resume.positionUnavailable?'<p class="label">Your saved place could not be checked; the lesson will open normally.</p>':''}</div><div class="course-cover"><img src="${courseCover(p.id)}" alt="" width="480" height="216" aria-hidden="true"></div></section><dl class="studio-metrics"><div><dt>Lessons completed</dt><dd>${p.lessons_completed}<span> / ${p.lessons_total}</span></dd></div><div><dt>Required exercises</dt><dd>${p.exercises_completed}<span> / ${p.exercises_total}</span></dd></div><div><dt>Module checkpoints</dt><dd>${p.modules.filter(m=>m.checkpoint_score>=80).length}<span> / ${p.modules.length}</span></dd></div><div><dt>Capstone reviews</dt><dd>${p.capstone_ids.length-p.missing_capstones.length}<span> / ${p.capstone_ids.length}</span></dd></div></dl><header class="studio-page-heading section-gap"><div><div class="eyebrow">Build the skills that matter to you</div><h2>Your courses</h2></div><p>Shared lessons keep one completion record.</p></header><section class="studio-course-grid" aria-label="Your courses">${all.paths.map(pathCard).join('')}</section><section class="studio-activity section-gap"><header class="studio-page-heading"><div><div class="eyebrow">Evidence of your work</div><h2>Recent activity</h2></div><a href="#progress">Review learning evidence ${courseIcon('arrow-right')}</a></header>${activity.error?'<p>Recent activity could not be loaded. Your saved work is retained.</p>':activity.recent?.length?`<ul>${courseActivity(activity.recent.slice(0,5),all.paths,p.id)}</ul>`:'<p>Your completed lessons, practice attempts and submitted assessments will appear here.</p>'}</section></section>`;
}
async function workshopPage(){nav('notes');app.innerHTML='<section class="studio-empty"><h1>Prompt workshop unavailable</h1><p>The workshop could not be loaded. Your existing Notes remain available.</p><a class="button secondary" href="#notes">Open Notes</a></section>';}
