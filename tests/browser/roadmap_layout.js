async page=>{
 const root='http://127.0.0.1:8001',checks=[],errors=[],external=[];
 const check=(value,name)=>{if(!value)throw Error(name);checks.push(name);};
 if((await page.request.get(root+'/api/runtime')).headers()['x-mbani-preview']!=='synthetic')throw Error('Synthetic fixture required.');
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url());});
 const progress=async()=>((await(await page.request.get(root+'/api/paths')).json()).paths).map(p=>({id:p.id,lessons:p.lessons_completed,exercises:p.exercises_completed,eligible:p.eligible}));
 const before=await progress(),assessments=await(await page.request.get(root+'/api/assessments')).json();
 for(const course of ['data-analytics','data-science','ai-masterclass']){
  for(const theme of ['light','dark']){
   await page.request.post(root+'/api/settings',{data:{theme}});
   for(const width of [1920,1440,1024,390,320]){
    await page.setViewportSize({width,height:1000});await page.goto(root+'/?roadmapqa='+Date.now()+'#path/'+course);
    await page.waitForFunction(t=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('.module-summary')&&document.documentElement.dataset.theme===t,theme);
    const issues=await page.locator('.module-summary').evaluateAll(rows=>rows.flatMap((row,i)=>{
     const title=row.querySelector('strong'),meta=row.querySelector('.label'),number=row.querySelector('.studio-module-number'),icons=row.querySelectorAll(':scope > svg');
     if(!title||!meta||!number||icons.length!==1)return [i+': content or indicator'];
     const t=title.getBoundingClientRect(),m=meta.getBoundingClientRect(),n=number.getBoundingClientRect(),icon=icons[0].getBoundingClientRect(),r=row.getBoundingClientRect(),after=getComputedStyle(row,'::after').content;
     return m.top<t.bottom+3||t.left<n.right+8||t.right>icon.left-6||r.height<44||!['none','normal','""'].includes(after)?[i+': spacing or duplicate indicator']:[];
    }));
    check(issues.length===0,course+' '+theme+' '+width+'px: separate left-aligned title/progress and one indicator');
    check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),course+' '+theme+' '+width+'px: no horizontal overflow');
    if(width===1920&&theme==='dark'&&course!=='ai-masterclass'){
     const second=page.locator('.module-row').nth(1);if(!await second.evaluate(x=>x.open))await second.locator('summary').click();
     await page.locator('.module-list').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/roadmap-fixed-'+course+'-1920.png'});
    }
    if(width===390&&theme==='light'&&course==='ai-masterclass'){await page.locator('.module-list').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/roadmap-fixed-ai-mobile.png'});}
   }
  }
 }
 const first=page.locator('.module-row').first(),summary=first.locator('summary'),was=await first.evaluate(x=>x.open);await summary.focus();await page.keyboard.press('Enter');await page.waitForFunction(expected=>document.querySelector('.module-row').open===expected,!was);
 check(await summary.evaluate(x=>x===document.activeElement),'Keyboard expands/collapses and retains focus');
 check(JSON.stringify(await progress())===JSON.stringify(before),'Roadmap navigation preserves completion and eligibility');
 check(JSON.stringify(await(await page.request.get(root+'/api/assessments')).json())===JSON.stringify(assessments),'Expanding modules does not start an assessment');
 check(!errors.length,'No browser runtime errors');check(!external.length,'No external calls or playback');
 return {passed:checks.length,checks,isolated:true,errors,external};
}
