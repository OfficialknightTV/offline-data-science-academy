async page=>{
 const root='http://127.0.0.1:8001',id='sql-join-v1',checks=[],errors=[],external=[];
 const check=(value,name)=>{if(!value)throw Error(name);checks.push(name);};
 if((await page.request.get(root+'/api/runtime')).headers()['x-mbani-preview']!=='synthetic')throw Error('Synthetic fixture required.');
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url());});
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 const visit=async route=>{await page.goto(root+'/?sqlqa='+Date.now()+'#'+route);await ready();};
 await page.setViewportSize({width:1440,height:1000});await page.request.post(root+'/api/settings',{data:{learning_path:'data-analytics',theme:'light'}});
 const before=await(await page.request.get(root+'/api/dashboard')).json(),assessBefore=await(await page.request.get(root+'/api/assessments')).json();
 await visit('practice');check(await page.locator('#applied-case-links a[href="#case/'+id+'"]').count()===1,'Analytics practice links the SQL investigation');
 await page.locator('#applied-case-links a[href="#case/'+id+'"]').click();await page.locator('#case-show-answers').waitFor();await ready();
 check((await page.locator('main h1').innerText()).includes('100 order lines'),'The SQL case has its distinct identity');
 check(await page.locator('main details').count()===4,'All four taught stages are available');
 check(await page.locator('main details a[href^="#exercise/sql-case-"]').count()===8,'Eight bounded checks link to their taught cases');
 check(await page.locator('#case-answer-resources').isHidden(),'Independent keys start behind explicit answer access');
 const event=page.waitForEvent('download');await page.getByRole('link',{name:'Download starter files',exact:true}).click();const download=await event;
 check(download.suggestedFilename()==='sql-join-v1-starter.zip','Browser receives the SQL archive filename');
 const response=await page.request.get(root+'/api/case-packs/'+id+'/bundle'),body=await response.body();check(response.ok()&&body[0]===80&&body[1]===75&&body.length<100000,'Starter is a complete lightweight ZIP response');
 await page.locator('#case-show-answers').click();check(await page.locator('#case-answer-resources').isVisible()&&!(await page.locator('#case-answer-resources').innerText()).includes('workbook'),'The reusable answer panel describes SQL files accurately');
 await page.locator('details').nth(2).locator('summary').click();await page.locator('[data-case-hint=independent]').click();check(await page.locator('[data-case-hints=independent] li').count()===1,'Changed-data guidance reveals one hint at a time');
 await page.locator('#case-working-log').fill('Synthetic SQL reasoning: currency, période, source line and unresolved interval.');await page.locator('#case-save-note').click();await page.locator('#case-note-feedback').filter({hasText:'Note saved'}).waitFor();await page.reload();await ready();check((await page.locator('#case-working-log').inputValue()).includes('période'),'SQL reasoning and Unicode draft survive reload');
 for(const lesson of ['sql-join-relational-tables','sql-ctes-and-query-stages','sql-window-functions']){
  const data=await(await page.request.get(root+'/api/lessons/'+lesson)).json(),section=data.sections.find(s=>s.title.startsWith('SQL case:'));
  check(!!section,lesson+' exposes the original case section');
  await visit('lesson/'+lesson+'?path=data-analytics&section='+section.id);
  check(await page.locator('#applied-case-links a[href="#case/'+id+'"]').count()===1&&await page.getByRole('heading',{name:section.title,exact:true}).count()>=1,lesson+' connects guided reading and case work');
 }
 await visit('exercise/sql-case-overlap');await page.locator('[data-answer="1"]').click();await page.locator('#feedback').filter({hasText:'conceals'}).waitFor();check(true,'Wrong overlap answer explains the concealed candidate');await page.locator('[data-answer="4"]').click();await page.locator('#feedback').filter({hasText:'Correct'}).waitFor();check(true,'The correct checkpoint is graded as a bounded check');
 await visit('project/analytics-sql-cardinality-v1?path=data-analytics');await page.locator('#artifact-paths').fill('analysis.sql, decision-log.csv, brief.md');await page.locator('#submission-reflection').fill('Synthetic interface fixture. Finding: relationships need date and currency. Recommendation: preserve unresolved source lines and inspect the query. Limitation: these structural files are not learner competence or a human review.');await page.locator('#submit-project').click();await page.locator('.human-review-panel').waitFor();
 check((await page.locator('#project-feedback').innerText()).includes('Automatic evidence checks'),'SQL project reports structural evidence checks');await page.locator('#project-review-status').filter({hasText:'Awaiting a recorded review'}).waitFor();check(true,'Submitting SQL files does not invent substantive review');
 for(const theme of ['light','dark']){
  await page.request.post(root+'/api/settings',{data:{theme}});
  for(const width of [1440,1024,390,320]){
   await page.setViewportSize({width,height:900});await visit('case/'+id);await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
   check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),theme+' SQL case fits '+width+'px');
   check((await page.locator('main button,main input').evaluateAll(xs=>xs.filter(x=>x.getClientRects().length&&x.getBoundingClientRect().height<43.8).length))===0,theme+' SQL targets at '+width+'px');
   if(width===1440&&theme==='light'||width===390&&theme==='dark')await page.screenshot({path:'output/playwright/sql-case-'+theme+'-'+width+'.png'});
  }
 }
 check((await(await page.request.get(root+'/api/dashboard')).json()).completed_lessons===before.completed_lessons,'SQL case reading and checkpoints do not complete lessons');check(JSON.stringify(await(await page.request.get(root+'/api/assessments')).json())===JSON.stringify(assessBefore),'SQL case work does not start assessments');
 check(!errors.length,'No browser runtime errors');check(!external.length,'No external calls or playback initiated');
 return{passed:checks.length,checks,isolated:true,errors,external};
}
