// Synthetic Studio fixture only.
async page=>{
 const root='http://127.0.0.1:8001',checks=[];if((await page.request.get(root+'/api/runtime')).headers()['x-mbani-preview']!=='synthetic')throw Error('Fixture required');
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 for(const theme of ['light','dark']){
  await page.request.post(root+'/api/settings',{data:{theme}});await page.setViewportSize({width:320,height:844});await page.goto(root+'/?narrow='+Date.now()+'#lesson/fnd-files-and-directories?path=data-analytics&section=content-practical-example');await ready();await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
  if(!await page.locator('.lesson-pane:not([hidden]) pre').count()||await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Code overflow');checks.push(theme+' code fits 320px');
  await page.locator('.lesson-support summary').click();await page.locator('.video-card').waitFor();if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Expanded video overflow');checks.push(theme+' optional video controls fit 320px without playback');
  await page.goto(root+'/?narrow='+Date.now()+'#dataset/starter-sales');await ready();const table=await page.locator('.table-scroll').count();if(!table||await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Dataset table overflow');checks.push(theme+' dataset table scrolls within 320px');
 }
 return{passed:checks.length,checks,isolated:true};
}
