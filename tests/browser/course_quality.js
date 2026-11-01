async page=>{
 const root='http://127.0.0.1:8001',checks=[];
 const check=(condition,label)=>{if(!condition)throw Error(label);checks.push(label);};
 const fixture=await page.request.get(root+'/api/runtime');check(fixture.headers()['x-mbani-preview']==='synthetic','Isolated learner fixture');
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 const go=async hash=>{await page.goto(root+'/?quality='+Date.now()+'#'+hash);await ready();};
 let external=[];page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url());});
 await go('path/data-analytics');check(await page.locator('.module-row').count()===8,'Eight Analytics modules preserved');
 await go('exercise/analytics-decision-contract-calculation');
 await page.locator('#answer').fill('40.0');await page.locator('#submit').click();await page.locator('#feedback').getByText('Correct — skill practised',{exact:true}).waitFor();check(true,'Equivalent decimal factual answer accepted');
 await go('exercise/python-conditional-basic');check((await page.locator('.practice-prompt pre').innerText()).includes("else:\n    print"),'Conditional renders as valid multiline code');
 await go('exercise/python-net-sales');await page.locator('#answer').fill('print(12070)');await page.locator('#submit').click();await page.locator('#feedback').getByText('Keep investigating',{exact:true}).waitFor();check(true,'Printing fixed sample fails in the UI');
 const source='def solve(sales,refunds):\n    return sales-refunds';
 await page.locator('#answer').fill(source);await page.locator('#submit').click();await page.locator('#feedback').getByText('Correct — skill practised',{exact:true}).waitFor();check((await page.locator('#feedback').innerText()).includes('3 different input checks'),'Variable-input function passes with bounded explanation');
 await page.reload();await ready();check(await page.locator('#answer').inputValue()===source,'Function draft survives reload');
 await go('assessment/ds-python-checkpoint');
 check(await page.locator('textarea[data-answer="application"]').count()===1,'Assessment uses a labelled multiline function field');
 await page.locator('textarea[data-answer="application"]').fill(source);
 await page.locator('input[name="q2"][value="b"]').check();
 await page.locator('#submit-assessment').click();await page.locator('#assessment-feedback').getByText('Passed · 100%',{exact:true}).waitFor();
 check(await page.locator('#assessment-feedback details').count()===2,'Per-question explanatory review displayed');
 const history=await(await page.request.get(root+'/api/assessments/ds-python-checkpoint/history')).json();
 check(history[0].bank_version===2&&history[0].score===100,'Private attempt history records Bank 2');
 await go('assessment/ds-python-checkpoint');await page.locator('.assessment-history summary').click();check((await page.locator('.assessment-history').innerText()).includes('Bank 2: 100%'),'Prior attempt visible without regrading');
 for(const theme of ['light','dark']){
  await page.request.post(root+'/api/settings',{data:{theme}});
  for(const width of [1440,1024,390,320]){
   await page.setViewportSize({width,height:900});await go('lesson/analytics-powerbi-walkthrough?path=data-analytics');
   await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
   if(width<768){await page.locator('#lesson-outline-toggle').click();}
   const section=page.locator('[data-section]').filter({hasText:'Complete all three measures'});
   await section.click();
   check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),theme+' dashboard measure section fits '+width);
   check((await page.locator('.lesson-pane:not([hidden]) pre').innerText()).includes('Total Units = SUM'),'Complete measures remain in lesson');
  }
 }
 await go('lesson/ai-capabilities?path=ai-masterclass');check(await page.locator('iframe').count()===0,'AI learning starts no video player');
 check(external.length===0,'No video or external model request initiated');
 await page.setViewportSize({width:390,height:844});await go('exercise/python-conditional-basic');await page.screenshot({path:'output/playwright/course-quality-practice-mobile.png',fullPage:true});
 return {passed:checks.length,checks,isolatedLearner:true};
}
