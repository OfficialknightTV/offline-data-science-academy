// Run only against the isolated fixture described in tests/browser/README.md.
async page=>{
 const root='http://127.0.0.1:8001',id='fnd-files-and-directories',checks=[];
 const fixture=await page.request.get(root+'/api/runtime');if(fixture.headers()['x-mbani-preview']!=='synthetic')throw Error('Start scripts/studio_preview.py; refusing a non-fixture learner server.');
 const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('main h1'));
 for(const endpoint of ['/api/paths','/api/lessons/'+id]){
  await page.unrouteAll();await page.goto(root+'/?navigation='+Date.now()+'#dashboard');await ready();let release,started,delayed=false;const gate=new Promise(r=>release=r),begin=new Promise(r=>started=r);
  await page.route('**'+endpoint,async route=>{if(!delayed){delayed=true;const response=await route.fetch();started();await gate;await route.fulfill({response});}else await route.continue();});
  await page.evaluate(id=>location.hash='#lesson/'+id+'?path=data-analytics',id);await Promise.race([begin,new Promise((_,reject)=>setTimeout(()=>reject(Error('Did not reach delayed navigation '+endpoint)),10000))]);await page.evaluate(()=>location.hash='#courses');release();await page.waitForFunction(()=>location.hash==='#courses'&&document.querySelectorAll('.studio-course-card').length===3&&document.querySelector('#app').getAttribute('aria-busy')==='false');await page.waitForTimeout(600);
  if(!page.url().endsWith('#courses')||await page.locator('.studio-lesson').count())throw Error('Stale lesson replaced requested course navigation');checks.push('Navigation survives delayed '+endpoint);
 }
 await page.unrouteAll();return{passed:checks.length,checks,isolated:true};
}
