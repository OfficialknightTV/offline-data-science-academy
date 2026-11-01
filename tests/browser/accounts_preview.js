async page=>{
 const local='http://127.0.0.1:8001',cloud='http://127.0.0.1:8002',checks=[],errors=[],requests=[];
 const check=(v,n)=>{if(!v)throw Error(n);checks.push(n);};
 for(const root of [local,cloud])check((await page.request.get(root+'/')).headers()['x-mbani-preview']==='synthetic','isolated fixture '+root);
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>requests.push({url:r.url(),method:r.method()}));
 const settled=()=>page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&!document.querySelector('#app .loading'));
 await page.goto(local+'/?preview=1#account');await settled();
 check(await page.getByText('Local owner profile · Full access on this PC',{exact:true}).isVisible(),'local retains full account even with preview query');
 check(await page.locator('#owner-logout').count()===0,'local requires no sign-in or sign-out');
 check(await page.locator('.account-progress article').count()===3,'all course progress on local profile');
 await page.getByLabel('Display name',{exact:true}).fill('Synthetic Merveille É QA');await page.getByRole('button',{name:'Save display name',exact:true}).click();await page.waitForFunction(()=>document.querySelector('#profile-feedback')?.textContent==='Display name saved.');
 await page.reload();await settled();check(await page.locator('#profile-heading').textContent()==='Synthetic Merveille É QA','profile persists Unicode display name');
 for(const theme of ['light','dark'])for(const width of [1440,1024,390,320]){
  await page.setViewportSize({width,height:1000});await page.locator('#theme-choice').selectOption(theme);await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
  check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'local profile fits '+theme+' '+width);
  if(width===1440&&theme==='dark')await page.screenshot({path:'output/playwright/profile-local-dark.png',fullPage:true});
 }
 await page.context().clearCookies();requests.length=0;await page.goto(cloud+'/#dashboard');await settled();
 check(await page.getByRole('heading',{name:'A practical place to begin.'}).isVisible(),'cloud guest dashboard');
 check(await page.locator('.guest-course-card').count()===3,'three public course previews');
 check(await page.locator('#path-preference').isHidden(),'guest does not write selected owner course');
 const data=await(await page.request.get(cloud+'/preview/catalog')).json();
 for(const p of data.courses){
  await page.goto(cloud+'/#path/'+p.id);await settled();check(await page.locator('.module-summary').count()===p.modules_total,'public course outline '+p.id);
  for(const id of p.preview_ids){await page.goto(cloud+'/#lesson/'+id+'?path='+p.id);await settled();check(await page.locator('#sample-body').count()===1,'allowed written sample '+id);check(await page.locator('[data-sample-section]').count()<=2,'bounded sections '+id);check(await page.locator('iframe').count()===0,'no player in public sample '+id);if(await page.locator('#sample-next').isEnabled()){await page.locator('#sample-next').click();check((await page.locator('#sample-location').textContent()).startsWith('Sample section 2'),'sample navigation '+id);}}
 }
 await page.goto(cloud+'/#lesson/ai-services?path=ai-masterclass');await settled();check(await page.getByRole('heading',{name:'Full lesson access'}).isVisible(),'unselected full lesson locked');
 for(const route of ['notes','projects','certificates','workshop','progress']){await page.goto(cloud+'/#'+route);await settled();check(await page.getByRole('heading',{name:'Your private workspace'}).isVisible(),'guest private route locked '+route);}
 for(const path of ['/api/notes','/api/backup','/api/paths','/api/lessons/ai-services'])check((await page.request.get(cloud+path)).status()===401,'backend private boundary '+path);
 await page.goto(cloud+'/#practice');await settled();await page.locator('[data-sample-answer="2"]').click();check((await page.locator('#sample-feedback').textContent()).startsWith('Try again.'),'preview flawed answer labelled');await page.locator('[data-sample-answer="1"]').click();check((await page.locator('#sample-feedback').textContent()).startsWith('Correct.'),'preview feedback correct');
 check(!requests.some(r=>r.method!=='GET'&&r.method!=='HEAD'),'guest navigation and practice make no writes');
 check(!requests.some(r=>r.url.includes('youtube')||r.url.includes('googlevideo')),'guest starts no video requests');
 await page.goto(cloud+'/#account');await settled();check(await page.getByRole('heading',{name:"You're viewing as a guest."}).isVisible(),'guest account sign-in page');
 check(await page.getByRole('link',{name:/Sign in as owner/}).getAttribute('href')==='/api/owner/login','login uses existing protected Access route');
 for(const theme of ['light','dark'])for(const width of [1440,1024,390,320]){await page.setViewportSize({width,height:1000});await page.locator('#theme-choice').selectOption(theme);await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'guest account fits '+theme+' '+width);}
 await page.goto(cloud+'/#courses');await settled();await page.setViewportSize({width:1440,height:1000});await page.screenshot({path:'output/playwright/profile-guest-courses.png',fullPage:true});
 await page.getByRole('link',{name:/Sign in as owner/}).first().click();await page.getByRole('link',{name:'Use synthetic owner'}).click();await settled();check(await page.getByText('Cloud owner profile · Verified owner sign-in',{exact:true}).isVisible(),'mock owner obtains full cloud profile');
 check(await page.getByText(/Signing out ends your other Cloudflare Access sessions/).isVisible(),'logout scope explained');
 check(await page.locator('#profile-name').inputValue()==='Synthetic cloud learner','cloud profile uses own fixture settings');
 await page.evaluate(()=>localStorage.setItem('mbani-video-save-queue-v1',JSON.stringify({test:{lesson_id:'fnd-files-and-directories',payload:{source_id:'test',position_seconds:1}}})));requests.length=0;
 await page.goto(cloud+'/?preview=1#dashboard');await settled();await page.evaluate(()=>dispatchEvent(new Event('online')));
 await page.goto(cloud+'/?preview=1#practice');await settled();await page.locator('#theme-choice').selectOption('light');
 check(!requests.some(r=>r.method==='POST'||r.method==='DELETE'),'forced preview never flushes owner video saves or theme settings');
 check(await page.evaluate(()=>Boolean(JSON.parse(localStorage.getItem('mbani-video-save-queue-v1')||'{}').test)),'pending owner video draft retained');
 await page.evaluate(()=>localStorage.removeItem('mbani-video-save-queue-v1'));
 await page.goto(cloud+'/#account');await settled();await page.locator('#owner-logout').click();await page.waitForURL('**/#account');await page.waitForFunction(()=>document.querySelector('#app h1')?.textContent==="You're viewing as a guest.");check(await page.locator('#profile-name').count()===0,'sign-out clears private profile view');
 check(errors.length===0,'no browser errors: '+errors.join('; '));
 return {checks:checks.length,passed:checks,errors};
}
