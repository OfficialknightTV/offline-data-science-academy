// Run only against the isolated fixture described in tests/browser/README.md.
async page=>{
 const root='http://127.0.0.1:8001',checks=[],errors=[],external=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(!r.url().startsWith(root)&&!r.url().startsWith('data:'))external.push(r.url());});
 const fixture=await page.request.get(root+'/api/runtime');if(fixture.headers()['x-mbani-preview']!=='synthetic')throw Error('Start scripts/studio_preview.py; refusing a non-fixture learner server.');
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 const routes=['dashboard','courses','path/data-analytics','lesson/fnd-files-and-directories?path=data-analytics','practice','project/analytics-guided-sales?path=data-analytics'];
 await page.unrouteAll();
 for(const theme of ['light','dark']){
  await page.request.post(root+'/api/settings',{data:{theme,reading_size:'standard'}});
  for(const width of [1440,1024,390,320]){
   await page.setViewportSize({width,height:900});
   for(const route of routes){
    await page.goto(root+'/?matrix='+Date.now()+'#'+route);await ready();await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
    const state=await page.evaluate(()=>({theme:document.documentElement.dataset.theme,overflow:document.documentElement.scrollWidth>innerWidth,h1:getComputedStyle(document.querySelector('main h1')).fontSize,small:[...document.querySelectorAll('main button:not(:disabled),main select,main input:not([type=checkbox])')].filter(x=>x.getClientRects().length&&x.getBoundingClientRect().height<43.8).map(x=>x.id||x.textContent.trim().slice(0,35))}));
    if(state.theme!==theme||state.overflow||state.small.length||state.h1!==(width<768?'32px':'40px'))throw Error(JSON.stringify({theme,width,route,...state}));
    checks.push({theme,width,route,fit:true,targets:true});
    if((width===1440&&theme==='light')||(width===390&&theme==='dark')){await page.evaluate(()=>{document.activeElement?.blur();window.scrollTo(0,0);});await page.screenshot({path:'output/playwright/studio-'+route.split('/')[0]+'-'+theme+'-'+width+'.png',fullPage:true});}
   }
  }
 }
 await page.setViewportSize({width:720,height:450});await page.request.post(root+'/api/settings',{data:{theme:'light',reading_size:'large'}});await page.goto(root+'/?matrix=large#lesson/fnd-files-and-directories?path=data-analytics');await ready();
 const large=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.lesson-pane')).fontSize,overflow:document.documentElement.scrollWidth>innerWidth}));if(large.font!=='19px'||large.overflow)throw Error('Large text or reflow failed');checks.push({reflow:'720 CSS pixels, equivalent layout width to 1440 at 200% zoom',large});
 if(errors.length||external.length)throw Error(JSON.stringify({errors,external}));return{passed:checks.length,checks,pageErrors:errors,externalRequests:external,isolated:true};
}
