/* Applied case packs use bundled artifacts; no external AI or spreadsheet runtime. */
const AcademyCases=(()=>{
 let catalogue;
 const noteSessions=new Map();
 const active=hash=>location.hash===hash;
 async function packs(){if(!catalogue)catalogue=api('/case-packs').then(x=>Array.isArray(x)?x:[]);return catalogue;}
 async function enhance(page,id){
  if(!['practice','path','lesson'].includes(page))return;
  const hash=location.hash,items=(await packs()).filter(p=>p.course_ids.includes(activeLearningPath())&&(page!=='lesson'||p.lesson_ids.includes(id)));
  if(!active(hash)||!items.length||app.querySelector('#applied-case-links'))return;
  const block=document.createElement('section');block.id='applied-case-links';block.className='card section-gap';
  block.innerHTML='<p class="eyebrow">Applied investigations</p><h2>Work with a complete case</h2><p>Use bundled raw data and your local tools. Knowledge checks, submitted files and substantive review are separate.</p>'+items.map(p=>`<article class="lesson"><h3>${esc(p.title)}</h3><p>${esc(p.summary)}</p><a class="button secondary" href="#case/${p.id}">Open case pack</a></article>`).join('');
  const heading=page==='lesson'?app.querySelector('.lesson-heading'):app.querySelector('.hero,.studio-page-heading');if(heading)heading.insertAdjacentElement('afterend',block);else app.prepend(block);
 }
 async function page(id){
  nav('practice');const hash=location.hash,p=await api('/case-packs/'+encodeURIComponent(id));if(!active(hash))return;
  if(p.error){app.innerHTML='<h1>Case unavailable</h1><p>'+esc(p.error)+'</p><a href="#practice">Back to practice</a>';return;}
  app.innerHTML=`<a class="back" href="#practice">Back to practice</a><header class="hero"><div><p class="eyebrow">Original MBANI case · ${esc(p.version)}</p><h1>${esc(p.title)}</h1><p>${esc(p.summary)}</p></div></header><section class="card"><h2>Your investigation</h2><p>${esc(p.question)}</p><p>${esc(p.boundary)}</p><div class="journey"><a class="button" href="/api/case-packs/${p.id}/bundle" download>Download starter files</a><button class="button secondary" id="case-show-answers" aria-expanded="false">Open answer resources</button></div><div id="case-answer-resources" hidden><p>Compare after an independent attempt. These worked answers explain decisions; matching a total does not demonstrate tool or analytical competence.</p><a class="button secondary" href="/api/case-packs/${p.id}/bundle?solutions=1" download>Download worked files and answer keys</a></div><p class="label">${esc(p.offline_instructions)}</p><p class="label">Fictional educational records. ${esc(p.licence_note||'See the bundled provenance and licence.')}</p></section><section class="section-gap" aria-labelledby="case-workflow-title"><h2 id="case-workflow-title">From example to independent work</h2>${p.stages.map((s,i)=>`<details class="card section-gap" ${i===0?'open':''}><summary><strong>${i+1}. ${esc(s.title)}</strong></summary><div class="case-reading">${markdown(s.task)}<h3>Produce</h3><ul>${s.deliverables.map(d=>'<li>'+esc(d)+'</li>').join('')}</ul><h3>Bounded checks</h3><ul>${(s.checks||[]).map(c=>`<li><a href="#exercise/${c.id}">${esc(c.title)}</a></li>`).join('')}</ul><h3>Diagnose and repair</h3><p>${esc(s.flawed_attempt)}</p><p>${esc(s.repair_prompt)}</p><button class="button secondary" data-case-hint="${s.id}">Reveal hint 1 of ${s.hints.length}</button><ol data-case-hints="${s.id}" aria-live="polite"></ol><p><strong>Recall later:</strong> ${esc(s.recall)}</p></div></details>`).join('')}</section><section class="card section-gap"><h2>Review the evidence</h2><p>File-presence checks inspect structure. A recorded self-attested rubric review documents a person's judgement about the exact submission.</p><ul>${p.review_rubric.map(r=>`<li><strong>${esc(r.criterion)}</strong>: ${esc(r.evidence)}</li>`).join('')}</ul>${p.project_ids.map(project=>`<a class="button secondary" href="#project/${project}?path=${p.course_ids[0]}">Open evidence workspace</a>`).join('')}<p class="label">${esc(p.completion_policy)}</p></section><section class="card section-gap"><h2>Working decision log</h2><p>Record a row identifier, issue, decision, reason and reconciliation. Save useful observations to your existing Notes.</p><label for="case-working-log">Your reasoning</label><textarea id="case-working-log" rows="8" maxlength="20000"></textarea><div class="journey"><button class="button" id="case-save-note">Save to Notes</button><a class="button secondary" href="#notes">Open Notes</a></div><p id="case-note-feedback" role="status"></p></section><section class="card section-gap"><h2>Supporting lessons</h2><ul>${p.lesson_ids.map(lesson=>`<li><a href="#lesson/${lesson}?path=${p.course_ids[0]}">${esc(lesson.replaceAll('-',' '))}</a></li>`).join('')}</ul><h3>Bundled starter files</h3><ul>${p.files.filter(f=>f.kind==='starter').map(f=>`<li><code>${esc(f.path)}</code> · ${f.bytes} bytes</li>`).join('')}</ul></section>`;
  const host=app.querySelector('#case-working-log').closest('section'),editor=host.querySelector('textarea'),feedback=host.querySelector('[role=status]'),save=host.querySelector('button'),key='mbani-case-notes/'+p.id;
  let session=noteSessions.get(p.id);if(!session){let draft={};try{draft=JSON.parse(localStorage.getItem(key)||'{}');}catch{}session={draft,busy:false,listeners:new Set()};noteSessions.set(p.id,session);}const draft=session.draft;editor.value=typeof draft.body==='string'?draft.body:'';save.disabled=session.busy;
  const tell=message=>{for(const listener of session.listeners)if(!listener(message))session.listeners.delete(listener);};session.listeners.add(message=>{if(!host.isConnected)return false;save.disabled=session.busy;if(message)feedback.textContent=message;return true;});
  function cache(){try{localStorage.setItem(key,JSON.stringify(draft));return true;}catch{return false;}}
  editor.oninput=()=>{draft.body=editor.value;draft.revision=(draft.revision||0)+1;feedback.textContent=cache()?'Unsaved browser draft.':'Browser storage unavailable. Keep this page open or copy your work.';};
  save.onclick=async()=>{
   if(session.busy)return;const body=editor.value;if(!body.trim()){feedback.textContent='Write an observation before saving.';return;}
   session.busy=true;tell('Saving…');const revision=draft.revision;
   // Resolve a possible prior create whose response was lost before creating again.
   const items=await api('/notes');let existing=Array.isArray(items)?items.find(n=>n.id===draft.note_id)||items.find(n=>n.title===p.title+' — decision log'&&n.body===(draft.last_attempt||body)):null;
   if(draft.last_attempt&&!Array.isArray(items)){session.busy=false;tell('Previous save could not be confirmed. Your browser draft is retained; retry when Notes is available.');return;}
   draft.last_attempt=body;cache();
   const result=await api('/notes'+(existing?'/'+existing.id:''),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:p.title+' — decision log',body,target_type:'general',target_id:p.id,tags:['case-pack',p.id]})});
   if(!result.error){draft.note_id=result.id;draft.last_attempt=null;}cache();
   session.busy=false;tell(result.error?'Your browser draft is retained. '+result.error:draft.revision===revision?'Note saved with your learner records.':'Earlier revision saved. Your latest edit remains a browser draft.');
  };
  app.querySelector('#case-show-answers').onclick=event=>{const panel=app.querySelector('#case-answer-resources');panel.hidden=!panel.hidden;event.currentTarget.setAttribute('aria-expanded',String(!panel.hidden));};
  app.querySelectorAll('[data-case-hint]').forEach(button=>{const s=p.stages.find(x=>x.id===button.dataset.caseHint),list=app.querySelector('[data-case-hints="'+s.id+'"]');let shown=0;button.onclick=()=>{const li=document.createElement('li');li.textContent=s.hints[shown++];list.append(li);button.disabled=shown===s.hints.length;button.textContent=shown===s.hints.length?'All hints shown':'Reveal hint '+(shown+1)+' of '+s.hints.length;};});
  wrapResponsiveTables();
 }
 return {enhance,page};
})();
async function casePage(id){return AcademyCases.page(id);}
