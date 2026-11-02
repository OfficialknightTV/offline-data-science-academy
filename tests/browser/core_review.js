async page=>{
 const base='http://127.0.0.1:8001',checks=[];
 const check=(v,n)=>{if(!v)throw Error(n);checks.push(n);};
 const guard=await page.request.get(base+'/api/runtime');check(guard.headers()['x-mbani-preview']==='synthetic','Isolated review guard');
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 const go=async route=>{await page.goto(base+'/?coreReview='+Date.now()+'#'+route);await ready();};
 await page.setViewportSize({width:1440,height:1000});
 await go('lesson/analytics-decision-contract?path=data-analytics');
 await page.locator('#lesson-notes-open').click();
 await page.locator('#lesson-note-new').click();
 const body='Agent draft recovery check: do not treat activity rows as customers or section markers as analytical quality.';
 const title='Agent pending draft '+Date.now();
 await page.locator('#lesson-note-title').fill(title);await page.locator('#lesson-note-body').fill(body);
 await page.route('**/api/notes',route=>route.request().method()==='POST'?route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Simulated temporary failure'})}):route.continue());
 await page.locator('#lesson-note-save').click();await page.waitForFunction(()=>document.querySelector('#lesson-note-feedback')?.textContent.includes('Simulated'));
 await page.reload();await ready();await page.locator('#lesson-notes-open').click();
 check(await page.locator('#lesson-note-body').inputValue()===body,'Failed note save recovers browser draft after reload');
 await page.unroute('**/api/notes');await page.locator('#lesson-note-save').click();
 await page.waitForFunction(async title=>{const notes=await(await fetch('/api/notes')).json();return notes.some(n=>n.title===title);},title);
 check(true,'Recovered draft can be saved after connection recovers');await page.locator('#lesson-notes-close').click();
 for(const theme of ['light','dark']){
  await page.request.post(base+'/api/settings',{data:{theme}});
  for(const width of [1440,1024,390,320]){
   await page.setViewportSize({width,height:900});await go('lesson/viz-honest-chart-choice?path=data-analytics');
   await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
   if(width<768)await page.locator('#lesson-outline-toggle').click();
   await page.locator('[data-section]').filter({hasText:'Inspect and construct an actual chart'}).click();
   const image=page.locator('.lesson-pane:not([hidden]) img.lesson-diagram');await image.waitFor();
   await page.waitForFunction(()=>{const i=document.querySelector('.lesson-pane:not([hidden]) img.lesson-diagram');return i?.complete&&i.naturalWidth>0;});
   check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),theme+' chart and narrative fit '+width);
   check((await page.locator('.lesson-pane:not([hidden])').innerText()).includes('South 60'),'Exact-value misleading-chart critique remains readable');
  }
 }
 await page.setViewportSize({width:1440,height:1000});await go('lesson/ml-frame-a-learning-problem?path=data-science');
 await page.locator('[data-section]').filter({hasText:'Follow a complete external experiment'}).click();
 check(await page.locator('.lesson-diagram').count()===1,'Accessible technical lesson includes original local evidence diagram');
 await go('lesson/ai-ml-workflows?path=ai-masterclass');
 check(await page.getByText('Preparation needed',{exact:true}).isVisible(),'Advanced AI retains its relevant foundation gates');
 check(await page.locator('iframe').count()===0,'AI technical page still contains no video');
 const state=await(await page.request.get(base+'/api/paths/data-analytics')).json();
 check(state.lessons_completed===36&&!state.eligible&&state.missing_capstones.includes('analytics-independent-brief'),'All lessons and submitted capstone still require recorded review');
 await go('project/analytics-guided-sales');check((await page.locator('#app').innerText()).includes('review'),'Project keeps structural evidence and recorded review visible');
 await page.screenshot({path:'output/playwright/core-project-review.png',fullPage:true});
 return {passed:checks.length,checks,reviewer:'automated browser agent',manual_accessibility:'deferred',human_beginner_trial:'pending'};
}
