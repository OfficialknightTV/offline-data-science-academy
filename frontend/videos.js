/* Curated YouTube support. Video files stay on YouTube; bookmarks stay in Academy data. */
const AcademyVideos = (() => {
  const queueKey='mbani-video-save-queue-v1';
  let active=[],flushing=null,apiPromise=null;
  let pending={};
  try { pending=JSON.parse(localStorage.getItem(queueKey)||'{}'); if(!pending||Array.isArray(pending)||typeof pending!=='object')pending={}; } catch {}
  const remember=()=>{try{localStorage.setItem(queueKey,JSON.stringify(pending));return true;}catch{return false;}};
  const time=seconds=>{seconds=Math.max(0,Math.floor(seconds));return [Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60].filter((x,i)=>i||x).map((x,i)=>i?String(x).padStart(2,'0'):String(x)).join(':');};
  const parseTime=value=>{
    if(!/^\d{1,5}(:[0-5]\d){0,2}$/.test(value.trim()))throw new Error('Use seconds, mm:ss or hh:mm:ss for the bookmark.');
    return value.trim().split(':').reduce((total,part)=>total*60+Number(part),0);
  };
  async function flush() {
    if(document.documentElement.dataset.runtime==='cloud'&&window.AcademyAccount?.isGuest?.()!==false)return;
    if(flushing)return flushing;
    flushing=(async()=>{
      for(const [key,item] of Object.entries(pending)){
        if(document.documentElement.dataset.runtime==='cloud'&&window.AcademyAccount?.isGuest?.()!==false)break;
        if(!/^[a-z0-9-]+$/.test(item.lesson_id||'')||!item.payload){delete pending[key];remember();continue;}
        const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),6000);
        try {
          const response=await fetch('/api/lessons/'+item.lesson_id+'/videos/progress',{method:'POST',headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},body:JSON.stringify(item.payload),redirect:'manual',signal:controller.signal,keepalive:true});
          if(!response.ok)continue;
          if(pending[key]===item){delete pending[key];remember();}
        } catch {} finally {clearTimeout(timeout);}
      }
    })().finally(()=>{flushing=null;});
    return flushing;
  }
  function loadPlayerAPI() {
    if(window.YT?.Player)return Promise.resolve();
    if(apiPromise)return apiPromise;
    apiPromise=new Promise((resolve,reject)=>{
      const previous=window.onYouTubeIframeAPIReady;
      const timeout=setTimeout(()=>reject(new Error('Playback can still be opened on YouTube. Automatic bookmarks are unavailable until its player connects.')),12000);
      window.onYouTubeIframeAPIReady=()=>{clearTimeout(timeout);previous?.();resolve();};
      const script=document.createElement('script');script.src='https://www.youtube.com/iframe_api';script.async=true;
      script.onerror=()=>{clearTimeout(timeout);script.remove();apiPromise=null;reject(new Error('The YouTube player could not load. Use Open on YouTube or continue with the lesson.'));};
      document.head.append(script);
    });
    apiPromise.catch(()=>{apiPromise=null;});
    return apiPromise;
  }
  function cleanup() {
    const old=active;active=[];
    old.forEach(controller=>controller.dispose());
    void flush();
  }
  async function mount(page,lessonId) {
    const slot=document.querySelector('#lesson-video-slot');
    if(page!=='lesson'||!slot||activeLearningPath()==='ai-masterclass')return;
    await flush();
    let data;
    try {const response=await fetch('/api/lessons/'+encodeURIComponent(lessonId)+'/videos?path='+activeLearningPath(),{redirect:'manual',headers:{'X-Requested-With':'XMLHttpRequest'}});if(!response.ok)throw new Error();data=await response.json();}
    catch{slot.innerHTML='<p class="label">Video references are temporarily unavailable. Continue with the written lesson and practice.</p>';return;}
    if(location.hash.split('?')[0]!=='#lesson/'+lessonId||!slot.isConnected||!data.videos?.length)return;
    slot.dataset.lessonId=lessonId;
    slot.innerHTML='<section class="lesson-videos section-gap" aria-labelledby="lesson-videos-heading"><div class="eyebrow">Watch · understand · practise</div><h2 id="lesson-videos-heading">Watch this explanation</h2><p>Focused video support for this lesson. Use the practice below to apply what you learn.</p><div class="video-cards"></div><p class="label">Videos need internet. Written lessons and exercises work in your installed PC copy offline. Watched markers are personal study notes; certificates use your learning evidence.</p></section>';
    for(const video of data.videos){
      const key=lessonId+'/'+video.id;
      const saved=pending[key]?.payload||video.progress;
      let position=Math.max(video.start_seconds,Math.min(video.end_seconds||86400,saved.position_seconds)),watched=Boolean(saved.watched);
      let player=null,ready=false,disposed=false,timer=null,connectionTimer=null,lastCaptured=position;
      const card=document.createElement('article');card.className='video-card';
      const segment=time(video.start_seconds)+(video.end_seconds?'–'+time(video.end_seconds):' onward');
      card.innerHTML=`<div class="video-heading"><span class="tag">${esc(video.creator)}</span><span class="label">${esc(segment)}</span></div><h3>${esc(video.title)}</h3><p>${esc(video.focus)}</p><div class="video-player-slot"><div class="video-placeholder"><span class="video-play-symbol" aria-hidden="true">▶</span><span>YouTube · loads when you choose to watch</span></div></div><div class="journey video-actions"><button class="button" data-video-load>Watch here</button><a class="button secondary" data-video-external href="${esc(video.watch_url)}" target="_blank" rel="noopener">Open on YouTube</a><button class="button secondary" data-video-watched aria-pressed="${watched}">${watched?'Watched ✓':'Mark watched'}</button></div><div class="video-bookmark"><label>Bookmark time <input data-video-time type="text" inputmode="text" value="${esc(time(position))}" aria-label="Bookmark time for ${esc(video.title)}"></label><button class="button secondary" data-video-bookmark>Save bookmark</button><span class="label" data-video-saved>${video.progress.updated_at?'Saved at '+time(position):'Suggested start '+time(video.start_seconds)}</span></div><p class="video-status label" role="status" aria-live="polite"></p><div class="video-guidance"><p><strong>Apply it:</strong> ${esc(video.practice_prompt)}</p><p class="label">${esc(video.compatibility_note)}</p></div>`;
      slot.querySelector('.video-cards').append(card);
      const status=card.querySelector('.video-status'),input=card.querySelector('[data-video-time]'),savedLabel=card.querySelector('[data-video-saved]'),loadButton=card.querySelector('[data-video-load]');
      const external=card.querySelector('[data-video-external]');
      const refreshLink=()=>{external.href='https://www.youtube.com/watch?v='+video.video_id+'&t='+position;};refreshLink();
      function capture(){
        if(!ready||!player)return false;
        try{const current=player.getCurrentTime();if(!Number.isFinite(current)||current<video.start_seconds)return false;position=Math.floor(Math.min(video.end_seconds||86400,current));input.value=time(position);refreshLink();return true;}catch{return false;}
      }
      async function save(){
        const item={lesson_id:lessonId,payload:{reference_id:video.id,position_seconds:position,watched}};
        pending[key]=item;const durable=remember();
        status.textContent=durable?'Saving your video bookmark…':'Saving your video bookmark; browser storage is unavailable.';
        await flush();
        if(disposed)return;
        const waiting=Boolean(pending[key]);
        savedLabel.textContent=(waiting?'On this browser at ':'Saved at ')+time(position);
        status.textContent=waiting?(durable?'Saved in this browser. It will save to the Academy when the connection returns.':'Unable to save yet. Keep this page open and retry when connected.'):'Saved in the Academy. Video notes sync with your learner data.';
      }
      card.querySelector('[data-video-bookmark]').onclick=()=>{
        try{const entered=parseTime(input.value);if(entered<video.start_seconds||entered>(video.end_seconds||86400))throw new Error('Choose a time within the suggested video segment.');position=entered;lastCaptured=position;refreshLink();if(ready)player.seekTo(position,true);void save();}catch(error){status.textContent=error.message;}
      };
      card.querySelector('[data-video-watched]').onclick=event=>{
        capture();watched=!watched;event.currentTarget.setAttribute('aria-pressed',String(watched));event.currentTarget.textContent=watched?'Watched ✓':'Mark watched';void save();
      };
      const connectivity=()=>{
        const offline=navigator.onLine===false;
        loadButton.disabled=offline;
        if(offline)status.textContent='You are offline. Continue reading and practising; connect to watch the video.';
        else if(!ready)status.textContent='Internet is needed for YouTube playback. Your lesson stays available offline on this PC.';
      };
      connectivity();
      const reconnect=()=>{connectivity();void flush();};
      window.addEventListener('academy:account',event=>{if(event.detail.role==='owner')void flush();});
  window.addEventListener('online',reconnect);window.addEventListener('offline',connectivity);
      loadButton.onclick=async()=>{
        if(navigator.onLine===false){connectivity();return;}
        loadButton.disabled=true;loadButton.textContent='Loading player…';
        const iframe=document.createElement('iframe');
        clearTimeout(connectionTimer);try{player?.destroy();}catch{}player=null;ready=false;
        const params=new URLSearchParams({enablejsapi:'1',origin:location.origin,start:String(position),autoplay:'0',controls:'1',playsinline:'1',rel:'0'});
        if(video.end_seconds)params.set('end',String(video.end_seconds));
        iframe.src='https://www.youtube-nocookie.com/embed/'+video.video_id+'?'+params;
        iframe.title=video.title+' — '+video.creator;iframe.referrerPolicy='strict-origin-when-cross-origin';iframe.allow='accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen';
        card.querySelector('.video-player-slot').replaceChildren(iframe);
        status.textContent='Choose Play in the YouTube player. Automatic bookmarks become available when it connects.';
        try{
          await loadPlayerAPI();if(disposed)return;
          connectionTimer=setTimeout(()=>{if(!disposed&&!ready){status.textContent='The player is taking too long to connect. Try Open on YouTube or enter a bookmark manually.';loadButton.textContent='Retry player';loadButton.disabled=false;}},15000);
          player=new YT.Player(iframe,{events:{onReady:()=>{
            if(disposed)return;ready=true;loadButton.textContent='Restart segment';loadButton.disabled=false;
            clearTimeout(connectionTimer);
            loadButton.onclick=()=>{player.seekTo(video.start_seconds,true);player.pauseVideo();};
            status.textContent='Playback position saves while you watch. You can also enter a bookmark time.';
            timer=setInterval(()=>{if(capture()&&Math.abs(position-lastCaptured)>=5){lastCaptured=position;void save();}},10000);
          },onStateChange:event=>{if([0,2].includes(event.data)&&capture()&&position!==lastCaptured){lastCaptured=position;void save();}},onAutoplayBlocked:()=>{status.textContent='Press Play inside the YouTube player to begin. Your saved bookmark is ready.';},onError:()=>{clearTimeout(connectionTimer);status.textContent='YouTube could not play this video here. Try Open on YouTube; the lesson and practice remain available.';}}});
        }catch(error){if(!disposed){status.textContent=error.message;loadButton.textContent='Retry player';loadButton.disabled=false;}}
      };
      const onHide=()=>{if(document.visibilityState==='hidden'&&capture()&&position!==lastCaptured){lastCaptured=position;void save();}};
      document.addEventListener('visibilitychange',onHide);
      active.push({dispose(){capture();if(position!==lastCaptured){lastCaptured=position;void save();}disposed=true;clearInterval(timer);clearTimeout(connectionTimer);window.removeEventListener('online',reconnect);window.removeEventListener('offline',connectivity);document.removeEventListener('visibilitychange',onHide);try{player?.destroy();}catch{}}});
    }
  }
  window.addEventListener('academy:account',event=>{if(event.detail.role==='owner')void flush();});
  window.addEventListener('online',()=>void flush());
  window.addEventListener('pagehide',cleanup);
  return {mount,cleanup};
})();
