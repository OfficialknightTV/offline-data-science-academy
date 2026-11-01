async page=>{
 const results=[];
 for(const [mode,port] of [['published',8003],['candidate',8001]]){
  if((await page.request.get('http://127.0.0.1:'+port+'/')).headers()['x-mbani-preview']!=='synthetic')throw Error('Isolated fixture required');
  for(let n=0;n<5;n++){
   await page.goto('http://127.0.0.1:'+port+'/?loadcheck='+Date.now()+'#path/data-analytics');
   await page.waitForFunction(()=>document.querySelector('#app')?.getAttribute('aria-busy')==='false'&&document.querySelector('.module-summary'));
   results.push({mode,...await page.evaluate(()=>({ready_ms:performance.now(),resource_bytes:performance.getEntriesByType('resource').reduce((a,x)=>a+x.decodedBodySize,0),requests:performance.getEntriesByType('resource').length}))});
  }
 }
 const mean=mode=>{const xs=results.filter(x=>x.mode===mode);return {ready_ms:xs.reduce((a,x)=>a+x.ready_ms,0)/xs.length,resource_bytes:xs.reduce((a,x)=>a+x.resource_bytes,0)/xs.length,requests:xs.reduce((a,x)=>a+x.requests,0)/xs.length};};
 return {published:mean('published'),candidate:mean('candidate'),samples:results,boundary:'Same local browser and lesson overview; synthetic candidate progress differs. Not a Cloudflare/network benchmark.'};
}
