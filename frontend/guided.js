/* Guided reading is presentation and a saved place; evidence actions stay explicit. */
const AcademyGuided = (() => {
  let active = null;
  const read = (key, fallback) => {try{return JSON.parse(localStorage.getItem(key)||'null')||fallback;}catch{return fallback;}};
  const remember = (key, value) => {try{localStorage.setItem(key,JSON.stringify(value));return true;}catch{return false;}};
  const forget = key => {try{localStorage.removeItem(key);}catch{}};
  let generation = 0;
  const cursors = new Map(), noteStores = new Map();
  const unique = () => globalThis.crypto?.randomUUID?.() || Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
  const time = value => {const result=Date.parse(value||'');return Number.isFinite(result)?result:0;};
  function bound(map, current){
    if(map.size<=64)return;
    for(const [key,value] of map){if(key!==current&&value.releasable()){map.delete(key);if(map.size<=64)break;}}
  }
  function cursorFor(id){
    if(cursors.has(id))return cursors.get(id);
    const key='mbani-reading-position/'+id,listeners=new Set();
    let desired=null,saved=null,savedAt=null,uncertain=false,running=null,timer=null,cacheToken=null,cacheOk=false,rerun=false;
    const dirty=()=>uncertain||desired!==saved;
    const tell=phase=>listeners.forEach(fn=>fn({phase,durable:cacheOk}));
    const cache=()=>{cacheToken=unique();cacheOk=remember(key,{section_id:desired,pending:true,token:cacheToken});};
    const clear=()=>{const value=read(key,null);if(value?.token===cacheToken)forget(key);};
    function flush(){
      clearTimeout(timer);
      if(running){rerun=true;return running;}
      if(desired===null||!dirty())return Promise.resolve();
      running=(async()=>{
        while(dirty()){
          const target=desired;tell('saving');
          const result=await api('/lessons/'+encodeURIComponent(id)+'/reading-position',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({section_id:target})});
          if(result.error){uncertain=true;cache();tell('error');return;}
          saved=target;savedAt=result.updated_at||savedAt;uncertain=false;
          if(!dirty()){clear();tell('saved');}
        }
      })().finally(()=>{running=null;if(rerun){rerun=false;if(dirty())void flush();}});
      return running;
    }
    const controller={
      observe(position,valid){
        if(saved===null){saved=valid(position.section_id)?position.section_id:'overview';desired=saved;savedAt=position.updated_at||null;}
        else if(!running&&!dirty()&&!position.error&&time(position.updated_at)>=time(savedAt)){
          saved=valid(position.section_id)?position.section_id:'overview';desired=saved;savedAt=position.updated_at||null;
        }
      },
      current(){return desired;},pending(){return dirty();},
      choose(section){desired=section;clearTimeout(timer);if(dirty()||running){cache();tell('pending');timer=setTimeout(flush,500);}else{clear();tell('saved');}},
      flush,subscribe(fn){listeners.add(fn);return()=>listeners.delete(fn);},
      releasable(){return !running&&!dirty()&&!listeners.size;}
    };
    cursors.set(id,controller);bound(cursors,id);return controller;
  }
  window.addEventListener('online',()=>cursors.forEach(cursor=>{if(cursor.pending())void cursor.flush();}));

  function noteStoreFor(id,title){
    if(noteStores.has(id))return noteStores.get(id);
    const key='mbani-lesson-notes/'+id,raw=read(key,{selected:'new',records:{}}),listeners=new Set();
    const store={id,key,title,selected:null,selectedAt:0,clock:Date.now(),records:{},remote:[],pending:new Map(),durable:true};
    const stamp=()=>{store.clock=Math.max(Date.now(),store.clock+1);return store.clock;};
    function normalize(record,recordKey){
      const noteId=Number(record?.noteId||(recordKey.startsWith('note:')?recordKey.slice(5):/^\d+$/.test(recordKey)?recordKey:0))||null;
      const revision=typeof record?.revision==='string'?record.revision:unique();
      return {title:typeof record?.title==='string'?record.title:'Notes — '+title,body:typeof record?.body==='string'?record.body:'',noteId,
        revision,savedRevision:record?.savedRevision??(record?.dirty===false?revision:null),editedAt:Number(record?.editedAt)||0,metaAt:Number(record?.metaAt)||0,serverAt:Number(record?.serverAt)||0,
        recovered:Boolean(record?.recovered),lastAttempt:record?.lastAttempt||null,tags:Array.isArray(record?.tags)?record.tags:[]};
    }
    const source=raw&&typeof raw==='object'&&raw.records&&typeof raw.records==='object'?raw:{selected:'new',records:{}};
    const aliases={};
    for(const [oldKey,value] of Object.entries(source.records)){
      if(!value||typeof value!=='object')continue;
      const nextKey=oldKey==='new'?'draft:'+unique():/^\d+$/.test(oldKey)?'note:'+oldKey:oldKey;
      aliases[oldKey]=nextKey;store.records[nextKey]=normalize(value,nextKey);
    }
    store.selected=aliases[source.selected]||source.selected||'new';store.selectedAt=Number(source.selectedAt)||0;
    function mergeDisk(){
      const disk=read(key,null);if(disk?.version!==2||!disk.records||typeof disk.records!=='object')return;
      for(const [recordKey,value] of Object.entries(disk.records)){
        if(!value||typeof value!=='object')continue;
        const incoming=normalize(value,recordKey),current=store.records[recordKey];
        if(!current){store.records[recordKey]=incoming;continue;}
        const body=incoming.editedAt>current.editedAt?incoming:current;
        const metadata=incoming.metaAt>current.metaAt||incoming.metaAt===current.metaAt&&incoming.editedAt>current.editedAt?incoming:current;
        store.records[recordKey]={...body,noteId:metadata.noteId,recovered:metadata.recovered,lastAttempt:metadata.lastAttempt,tags:metadata.tags,
          savedRevision:metadata.savedRevision,metaAt:metadata.metaAt,serverAt:metadata.serverAt};
        store.clock=Math.max(store.clock,incoming.editedAt,incoming.metaAt);
      }
      if(Number(disk.selectedAt)>store.selectedAt){store.selected=disk.selected;store.selectedAt=Number(disk.selectedAt);}
    }
    function persist(){mergeDisk();store.durable=remember(key,{version:2,selected:store.selected,selectedAt:store.selectedAt,records:store.records});return store.durable;}
    const dirty=record=>record.revision!==record.savedRevision;
    const emit=event=>listeners.forEach(fn=>fn(event||{type:'state'}));
    function newDraft(){
      const current=store.records[store.selected];
      if(current&&!current.noteId&&!current.body&&current.title==='Notes — '+title)return store.selected;
      const draftKey='draft:'+unique(),revision=unique();store.records[draftKey]={title:'Notes — '+title,body:'',noteId:null,revision,savedRevision:null,editedAt:stamp(),metaAt:0,serverAt:0,recovered:false,lastAttempt:null,tags:[]};return draftKey;
    }
    function ensure(recordKey){
      if(store.records[recordKey])return store.records[recordKey];
      const noteId=Number(recordKey.startsWith('note:')?recordKey.slice(5):/^\d+$/.test(recordKey)?recordKey:0)||null;
      const saved=store.remote.find(note=>note.id===noteId),revision=unique();
      return store.records[recordKey]={title:saved?.title||'Notes — '+title,body:saved?.body||'',noteId,revision,savedRevision:saved?revision:null,
        editedAt:0,metaAt:0,serverAt:time(saved?.updated_at),recovered:false,lastAttempt:null,tags:saved?.tags||[]};
    }
    function savedKey(noteId){return Object.keys(store.records).find(recordKey=>store.records[recordKey].noteId===noteId)||'note:'+noteId;}
    if(store.selected==='new')store.selected=newDraft();else ensure(store.selected);
    const controller={
      state:store,dirty,stamp,merge:mergeDisk,
      select(recordKey){mergeDisk();store.selected=recordKey==='new'?newDraft():recordKey;ensure(store.selected);store.selectedAt=stamp();persist();return store.selected;},
      edit(recordKey,nextTitle,nextBody){mergeDisk();const record=ensure(recordKey);record.title=nextTitle;record.body=nextBody;record.revision=unique();record.editedAt=stamp();persist();},
      record(recordKey){mergeDisk();return ensure(recordKey);},
      persist,create(){return controller.select(newDraft());},
      savedKey,
      accept(items,startedAt){
        mergeDisk();store.remote=items.filter(note=>note.target_type==='lesson'&&note.target_id===id);
        for(const note of store.remote){
          const record=ensure(savedKey(note.id));
          if(!dirty(record)&&!store.pending.has(savedKey(note.id))&&time(note.updated_at)>=record.serverAt){const revision=unique();record.title=note.title;record.body=note.body;record.revision=revision;record.savedRevision=revision;record.editedAt=stamp();record.metaAt=stamp();record.serverAt=time(note.updated_at);}
          record.noteId=note.id;record.tags=note.tags||record.tags;
        }
        const present=new Set(store.remote.map(note=>note.id));
        for(const [recordKey,record] of Object.entries(store.records)){
          if(record.noteId&&!present.has(record.noteId)&&!store.pending.has(recordKey)&&record.metaAt<=startedAt){
            if(record.body){record.noteId=null;record.recovered=true;record.savedRevision=null;record.metaAt=stamp();}
          }
        }
        persist();emit({type:'loaded'});
      },
      subscribe(fn){listeners.add(fn);return()=>listeners.delete(fn);},
      save(recordKey){
        mergeDisk();if(store.pending.has(recordKey))return store.pending.get(recordKey).promise;
        const record=ensure(recordKey),ticket={id:unique(),revision:record.revision,title:record.title,body:record.body};
        if(!ticket.title.trim()||!ticket.body.trim())return Promise.resolve({error:'Enter a title and note before saving.'});
        const promise=(async()=>{
          const latest=await api('/notes');mergeDisk();let current=ensure(recordKey),noteId=current.noteId;
          const relevant=Array.isArray(latest)?latest.filter(note=>note.target_type==='lesson'&&note.target_id===id):null;
          if(relevant){
            if(noteId&&!relevant.some(note=>note.id===noteId)){noteId=null;current.noteId=null;current.recovered=true;current.metaAt=stamp();}
            if(!noteId){const attempt=current.lastAttempt;const same=relevant.find(note=>attempt&&note.title===attempt.title&&note.body===attempt.body)||relevant.find(note=>note.title===ticket.title.trim()&&note.body===ticket.body.trim());if(same){noteId=same.id;current.noteId=noteId;current.metaAt=stamp();}}
          }else if(!noteId&&current.lastAttempt){return {error:'The previous save could not be confirmed. Your draft is retained; retry when Notes can be reached.'};}
          const existing=relevant?.find(note=>note.id===noteId)||store.remote.find(note=>note.id===noteId);
          if(!noteId){current.lastAttempt={title:ticket.title.trim(),body:ticket.body.trim(),ticketId:ticket.id};current.metaAt=stamp();persist();}
          const result=await api('/notes'+(noteId?'/'+noteId:''),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:ticket.title,body:ticket.body,target_type:'lesson',target_id:id,tags:existing?.tags||current.tags||['lesson-notes']})});
          mergeDisk();current=ensure(recordKey);
          if(result.error){persist();return result;}
          current.noteId=result.id;current.recovered=false;current.lastAttempt=null;current.metaAt=stamp();current.serverAt=time(result.updated_at);current.tags=result.tags||current.tags;current.savedRevision=ticket.revision;
          if(current.revision===ticket.revision){current.title=result.title;current.body=result.body;}
          store.remote=store.remote.filter(note=>note.id!==result.id);store.remote.unshift(result);persist();emit({type:'saved',key:recordKey,revision:ticket.revision});return result;
        })().finally(()=>{if(store.pending.get(recordKey)?.id===ticket.id)store.pending.delete(recordKey);emit({type:'state'});});
        store.pending.set(recordKey,{id:ticket.id,promise});emit({type:'saving',key:recordKey});return promise;
      },
      releasable(){return !listeners.size&&!store.pending.size&&store.durable;}
    };
    persist();noteStores.set(id,controller);bound(noteStores,id);return controller;
  }
  function dispose(){generation++;const previous=active;active=null;previous?.dispose();}
  async function mount(id){
    dispose();const ownGeneration=generation;let disposed=false,cleanup=()=>{};
    const live=()=>!disposed&&generation===ownGeneration;
    active={id,dispose(){disposed=true;cleanup();}};nav('courses');
    const lesson=await api('/lessons/'+encodeURIComponent(id));if(!live())return;
    if(lesson.error){app.innerHTML=`<section class="card"><h1>Lesson unavailable</h1><p>${esc(lesson.error)}</p><a href="#courses">Return to courses</a></section>`;return;}
    const course=activeLearningPath();
    if(lesson.locked){app.innerHTML=`<a class="back" href="#path/${course}">Back to course</a><section class="card section-gap"><div class="eyebrow">Preparation needed</div><h1>${esc(lesson.title)}</h1><p>${esc(lesson.message)}</p><ul>${(lesson.missing_prerequisites||[]).map(p=>`<li><a href="#lesson/${p}?path=${course}">${esc(p.replaceAll('-',' '))}</a></li>`).join('')}</ul></section>`;return;}
    const [taskResult,position,list]=await Promise.all([api('/exercises?path='+course),api('/lessons/'+encodeURIComponent(id)+'/reading-position'),api('/lessons?path='+course)]);if(!live())return;
    const tasks=Array.isArray(taskResult)?taskResult.filter(t=>t.lesson_id===id):[];
    const sections=Array.isArray(lesson.sections)?lesson.sections:[{id:'overview',title:'Overview',kind:'overview',body:lesson.body},{id:'practice',title:'Practice',kind:'practice',body:''},{id:'review',title:'Review and complete',kind:'review',body:''}];
    const pendingKey='mbani-reading-position/'+id, noteKey='mbani-lesson-notes/'+id;
    const pending=read(pendingKey,null), query=new URLSearchParams(location.hash.split('?')[1]||'');
    const valid=section=>sections.some(s=>s.id===section);
    if(pending&&!valid(pending.section_id))forget(pendingKey);
    const cursor=cursorFor(id);cursor.observe(position,valid);
    let initial=query.has('section')?(valid(query.get('section'))?query.get('section'):'overview'):
      (cursor.pending()&&valid(cursor.current())?cursor.current():valid(pending?.section_id)?pending.section_id:valid(cursor.current())?cursor.current():'overview');
    let selected=initial;
    const initialSave=Boolean(pending&&valid(pending.section_id)&&pending.section_id===initial||query.has('section')&&valid(query.get('section'))&&initial!==(position.section_id||'overview')||cursor.pending()&&cursor.current()===initial);
    const taskLink=t=>`<article class="lesson practice-task" data-task="${t.id}"><div><span class="tag">${t.optional?'Optional practice':'Required practice'}</span><span class="label" data-task-state>${t.ever_correct?'Passed':'Ready to try'}</span><h3><a href="#exercise/${t.id}">${esc(t.title)}</a></h3><p>${esc((t.guidance_level||'independent').replaceAll('_',' '))}</p></div><a class="button secondary" href="#exercise/${t.id}">Open task</a></article>`;
    const pane=s=>{
      let body='';
      if(s.kind==='overview')body=`<p class="studio-lead">${esc(lesson.summary||'')}</p>${markdown(s.body||'')}<h3>What you will learn</h3><ul>${(lesson.objectives||[]).map(x=>`<li>${esc(x)}</li>`).join('')}</ul><div class="lesson-intro-note"><strong>Learn at your pace</strong><p>Use the sections to read, predict the examples and try the practice. Your place is saved separately from completion.</p></div>`;
      else if(s.kind==='practice')body=`<p>Try a task independently, then use its hints and feedback. Required practice is checked when you choose to complete the lesson.</p><div id="lesson-quick-practice"></div><div id="lesson-practice">${tasks.map(taskLink).join('')||`<p>${taskResult.error?esc(taskResult.error):'No linked tasks are required for this lesson.'}</p><a href="#practice">Open the practice library</a>`}</div>`;
      else if(s.kind==='review')body=`<p>Explain the main idea in your own words, then review the examples and your practice evidence.</p><ul>${(lesson.objectives||[]).map(x=>`<li>${esc(x)}</li>`).join('')}</ul><div class="lesson-completion"><span class="tag" id="lesson-completion-state">${lesson.completed?'Lesson completed':'Completion is your next explicit action'}</span><p>Reading through the sections does not mark a lesson complete. Existing required practice and prerequisite checks still apply.</p><button id="complete" class="button" ${lesson.completed?'disabled':''}>${lesson.completed?'Completed':'Mark lesson complete'}</button><p id="lesson-completion-feedback" role="status"></p><a id="lesson-next" class="button secondary" hidden>Continue learning</a></div>`;
      else body=markdown(s.body||'');
      return `<section class="lesson-pane" data-pane="${s.id}" ${s.id===selected?'':'hidden'} aria-labelledby="heading-${s.id}"><div class="eyebrow">${s.kind==='content'?'Learn':s.kind==='practice'?'Try and explain':s.kind==='review'?'Reflect and finish':'Begin here'}</div><h2 id="heading-${s.id}" tabindex="-1">${esc(s.title)}</h2>${body}</section>`;
    };
    app.innerHTML=`<div class="studio-lesson" data-outline-open="false"><header class="lesson-heading"><div><a class="back" href="#path/${course}">Back to ${esc(pathNames[course])}</a><div class="eyebrow">Guided lesson${lesson.estimated_minutes?' · estimated '+lesson.estimated_minutes+' min':''}</div><h1>${esc(lesson.title)}</h1></div><div class="lesson-tools"><button class="button secondary" id="lesson-outline-toggle" aria-controls="lesson-outline" aria-expanded="false">Contents</button><button class="button secondary" id="lesson-notes-open" aria-haspopup="dialog">Notes</button></div></header><div class="lesson-layout"><nav id="lesson-outline" class="lesson-outline" aria-label="Lesson sections"><p class="eyebrow">In this lesson</p>${sections.map((s,i)=>`<button type="button" data-section="${s.id}" ${s.id===selected?'aria-current="step"':''}><span aria-hidden="true">${String(i+1).padStart(2,'0')}</span>${esc(s.title)}</button>`).join('')}</nav><div class="lesson-reader lesson-body">${sections.map(pane).join('')}<div class="lesson-actions" aria-label="Reading section controls"><button class="button secondary" id="section-prev">Previous</button><span id="section-location" role="status" aria-live="polite"></span><button class="button" id="section-next">Next section</button></div><div class="reading-save-state"><span id="reading-save-message" role="status">${position.error?'Reading place is temporarily unavailable. You can continue learning.':'Your reading place is ready.'}</span><button class="button secondary" id="reading-retry" hidden>Retry saving</button></div></div></div>${course==='ai-masterclass'?'':'<section class="lesson-support"><details><summary>Optional video support</summary><div id="lesson-video-slot"></div></details></section>'}<dialog id="lesson-notes-drawer" aria-labelledby="lesson-notes-title"><header><div><p class="eyebrow">Your working notes</p><h2 id="lesson-notes-title">Lesson notes</h2></div><button class="button secondary" id="lesson-notes-close" aria-label="Close notes">Close</button></header><p>Keep your reasoning, questions and observations with this lesson.</p><label for="lesson-note-select">Saved note</label><select id="lesson-note-select"><option value="new">New note</option></select><label for="lesson-note-title">Title</label><input id="lesson-note-title" maxlength="200"><label for="lesson-note-body">Your notes</label><textarea id="lesson-note-body" rows="10" maxlength="20000"></textarea><div class="journey"><button class="button" id="lesson-note-save">Save note</button><button class="button secondary" id="lesson-note-new">New note</button><button class="button secondary" id="lesson-note-download">Download draft</button></div><p id="lesson-note-feedback" role="status"></p></dialog></div>`;
    const host=app.querySelector('.studio-lesson'), status=host.querySelector('#reading-save-message'),retry=host.querySelector('#reading-retry');
    const message=(text,failed=false)=>{if(!disposed){status.textContent=text;retry.hidden=!failed;}};
    const unsubscribeCursor=cursor.subscribe(state=>{if(!live())return;if(state.phase==='error')message(state.durable?'Saved on this device. Waiting to save to the Academy.':'Your place could not be saved yet. Keep this lesson open and retry.',true);else message(state.phase==='saved'?'Reading place saved.':state.phase==='saving'?'Saving your place…':'Saving your reading place…');});
    const outlineToggle=host.querySelector('#lesson-outline-toggle');
    function outline(open){host.dataset.outlineOpen=String(open);outlineToggle.setAttribute('aria-expanded',String(open));}
    outlineToggle.onclick=()=>{const open=host.dataset.outlineOpen!=='true';outline(open);if(open)host.querySelector('[data-section][aria-current="step"]')?.focus();};
    host.addEventListener('keydown',event=>{if(event.key==='Escape'&&host.dataset.outlineOpen==='true'){outline(false);outlineToggle.focus();}});
    function choose(section,{save=true,focus=true}={}){
      if(!live())return;if(!valid(section))section='overview';
      const changed=section!==selected;selected=section;
      host.querySelectorAll('[data-pane]').forEach(p=>p.hidden=p.dataset.pane!==section);
      host.querySelectorAll('[data-section]').forEach(b=>{if(b.dataset.section===section)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});
      const index=sections.findIndex(s=>s.id===selected);host.querySelector('#section-prev').disabled=index===0;
      host.querySelector('#section-next').textContent=index===sections.length-1?'Back to course':'Next section';
      host.querySelector('#section-location').textContent=`Section ${index+1} of ${sections.length}`;
      const params=new URLSearchParams({path:course,section:selected});history.replaceState(history.state,'','#lesson/'+encodeURIComponent(id)+'?'+params);
      outline(false);if(save&&changed)cursor.choose(section);
      if(focus){host.querySelector('#heading-'+CSS.escape(selected))?.focus();host.querySelector('.lesson-reader')?.scrollIntoView({block:'start',behavior:'instant'});}
    }
    host.querySelectorAll('[data-section]').forEach(b=>b.onclick=()=>choose(b.dataset.section));
    host.querySelector('#section-prev').onclick=()=>choose(sections[Math.max(0,sections.findIndex(s=>s.id===selected)-1)].id);
    host.querySelector('#section-next').onclick=()=>{const index=sections.findIndex(s=>s.id===selected);if(index===sections.length-1)location.hash='#path/'+course;else choose(sections[index+1].id);};
    retry.onclick=()=>void cursor.flush();
    const nextLink=host.querySelector('#lesson-next');
    function showNext(candidate){if(candidate){nextLink.href='#lesson/'+candidate.id+'?path='+course;nextLink.textContent='Next: '+candidate.title;}else{nextLink.href='#path/'+course;nextLink.textContent='Return to course';}nextLink.hidden=false;}
    if(lesson.completed&&Array.isArray(list)){const index=list.findIndex(l=>l.id===id);showNext(list.slice(index+1).find(l=>!l.completed&&!l.missing_prerequisites?.length));}
    host.querySelector('#complete').onclick=async event=>{
      const button=event.currentTarget;if(lesson.completed)return;button.disabled=true;
      const result=await api('/lessons/'+encodeURIComponent(id)+'/complete',{method:'POST'});if(!live())return;
      if(!result.completed){host.querySelector('#lesson-completion-feedback').textContent='Complete the required practice correctly before marking this lesson complete.';button.disabled=false;return;}
      lesson.completed=true;button.textContent='Completed';host.querySelector('#lesson-completion-state').textContent='Lesson completed';host.querySelector('#lesson-completion-feedback').textContent='Your completed lesson is recorded. You can revisit every section.';
      const path=await api('/paths/'+course);if(live())showNext(path.next_lesson);
    };
    const quick=tasks.find(t=>t.type==='multiple_choice'&&!t.locked);
    const loadQuick=async()=>{if(quick){const detail=await api('/exercises/'+encodeURIComponent(quick.id));if(!live())return;if(!detail.error&&detail.metadata?.options&&host.isConnected){const block=host.querySelector('#lesson-quick-practice');block.innerHTML=`<section class="lesson-quick-check"><p class="eyebrow">Quick practice</p><h3>${esc(detail.title)}</h3><p>${esc(detail.prompt)}</p>${detail.metadata.options.map(o=>`<button class="choice" type="button" data-quick-answer="${o.id}" aria-pressed="false">${esc(o.text)}</button>`).join('')}<p class="feedback" role="status"></p></section>`;block.querySelectorAll('[data-quick-answer]').forEach(button=>button.onclick=async()=>{const answer=button.dataset.quickAnswer;block.querySelectorAll('button').forEach(b=>{b.disabled=true;b.setAttribute('aria-pressed',String(b===button));});const r=await api('/exercises/'+quick.id+'/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer})});if(!live())return;block.querySelectorAll('button').forEach(b=>b.disabled=false);block.querySelector('.feedback').textContent=r.error||`${r.correct?'✓ Correct.':'↻ Try another approach.'} ${r.feedback||''} ${r.explanation||''}`;if(r.correct){const tile=host.querySelector('[data-task="'+quick.id+'"] [data-task-state]');if(tile)tile.textContent='Passed';}});}}};
    const dialog=host.querySelector('#lesson-notes-drawer'),noteSelect=host.querySelector('#lesson-note-select'),noteTitle=host.querySelector('#lesson-note-title'),noteBody=host.querySelector('#lesson-note-body'),noteFeedback=host.querySelector('#lesson-note-feedback');
    const notesController=noteStoreFor(id,lesson.title),notesState=notesController.state;
    let noteCurrent=notesState.selected;
    function selectedRecord(){return notesController.record(noteCurrent);}
    function refreshNoteOptions(){
      const options=[],seen=new Set();
      for(const note of notesState.remote){const key=notesController.savedKey(note.id),record=notesController.record(key);seen.add(key);options.push(`<option value="${note.id}">${esc(record.title)}${notesController.dirty(record)?' · browser draft':''}</option>`);}
      for(const [key,record] of Object.entries(notesState.records)){if(seen.has(key))continue;if(record.noteId){options.push(`<option value="${record.noteId}">${esc(record.title)}${notesController.dirty(record)?' · browser draft':''}</option>`);}else if(key===noteCurrent||record.body){options.push(`<option value="${esc(key)}">${record.recovered?'Recovered draft':'Draft'} — ${esc(record.title)}</option>`);}}
      noteSelect.innerHTML='<option value="new">New note</option>'+options.join('');const record=selectedRecord();noteSelect.value=record.noteId?String(record.noteId):noteCurrent;
      host.querySelector('#lesson-note-save').disabled=notesState.pending.has(noteCurrent);
    }
    function showNote(key,{focus=false}={}){noteCurrent=notesController.select(key);const record=selectedRecord();noteTitle.value=record.title;noteBody.value=record.body;refreshNoteOptions();noteFeedback.textContent=record.recovered?'Recovered browser draft. The original saved note is unavailable; save to create a new note.':notesController.dirty(record)?'Browser draft restored.':'Notes stay with this lesson when saved.';if(focus)noteTitle.focus();}
    function cacheNote(){if(!live())return;const record=selectedRecord();if(noteTitle.value!==record.title||noteBody.value!==record.body)notesController.edit(noteCurrent,noteTitle.value,noteBody.value);}
    const unsubscribeNotes=notesController.subscribe(event=>{if(!live())return;refreshNoteOptions();if(event.type==='saved'&&event.key===noteCurrent){const record=selectedRecord();if(!notesController.dirty(record)){noteTitle.value=record.title;noteBody.value=record.body;noteFeedback.textContent='Note saved. It syncs with your learner records.';}else noteFeedback.textContent='Earlier revision saved. Your latest changes are kept as a browser draft.';}});
    host.querySelector('#lesson-notes-open').onclick=async()=>{
      if(!live())return;outline(false);showNote(noteCurrent);dialog.showModal();noteTitle.focus();const startedAt=notesController.stamp(),result=await api('/notes');if(!live()||!dialog.open)return;
      if(Array.isArray(result)){notesController.accept(result,startedAt);showNote(noteCurrent);}else{noteFeedback.textContent='Saved notes could not be loaded. Your browser draft is still available.';}
    };
    host.querySelector('#lesson-notes-close').onclick=()=>dialog.close();
    dialog.addEventListener('close',()=>{cacheNote();if(live())host.querySelector('#lesson-notes-open')?.focus();});dialog.addEventListener('cancel',cacheNote);
    dialog.addEventListener('keydown',event=>{if(event.key!=='Tab')return;const controls=Array.from(dialog.querySelectorAll('button:not(:disabled),input:not(:disabled),textarea:not(:disabled),select:not(:disabled),a[href],[tabindex="0"]')).filter(node=>node.getClientRects().length);if(!controls.length)return;const first=controls[0],last=controls[controls.length-1];if(event.shiftKey&&(document.activeElement===first||!dialog.contains(document.activeElement))){event.preventDefault();last.focus();}else if(!event.shiftKey&&(document.activeElement===last||!dialog.contains(document.activeElement))){event.preventDefault();first.focus();}});
    noteTitle.oninput=noteBody.oninput=()=>{notesController.edit(noteCurrent,noteTitle.value,noteBody.value);noteFeedback.textContent=notesState.durable?'Unsaved browser draft.':'Browser storage is unavailable. Keep this page open or download your draft.';};
    noteSelect.onchange=()=>{cacheNote();const value=noteSelect.value;showNote(value==='new'?'new':/^\d+$/.test(value)?notesController.savedKey(Number(value)):value);};
    host.querySelector('#lesson-note-new').onclick=()=>{cacheNote();showNote(notesController.create(),{focus:true});};
    host.querySelector('#lesson-note-download').onclick=()=>{cacheNote();const text=noteTitle.value+'\n\n'+noteBody.value,url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'})),anchor=document.createElement('a');anchor.href=url;anchor.download='mbani-lesson-notes.txt';anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
    host.querySelector('#lesson-note-save').onclick=async()=>{cacheNote();const key=noteCurrent;noteFeedback.textContent='Saving your note…';const result=await notesController.save(key);if(!live())return;if(result.error&&noteCurrent===key)noteFeedback.textContent='Your draft is retained. '+result.error;};
    cleanup=()=>{unsubscribeCursor();unsubscribeNotes();if(dialog.open)dialog.close();void cursor.flush();};
    choose(initial,{save:false,focus:false});if(initialSave)cursor.choose(initial);
    void loadQuick();
    wrapResponsiveTables();
  }
  window.addEventListener('pagehide',()=>dispose());
  return {mount,dispose};
})();
async function studioLesson(id){return AcademyGuided.mount(id);}
