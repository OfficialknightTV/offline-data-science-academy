/* iOS-only compatibility view for advanced tools. Never served by the website. */
(() => {
  'use strict';
  const style = document.createElement('style');
  style.textContent = `
    :root { --accent:#d5d8de; --accent-ink:#101215; }
    html,body { width:100%; min-width:0!important; margin:0; }
    body { font-family:-apple-system,BlinkMacSystemFont,sans-serif!important; }
    .studio-sidebar,.topbar,.studio-mobile-nav,.studio-bottom-nav { display:none!important; }
    .workspace { margin:0!important; padding:0!important; width:100%!important; min-width:0!important; }
    main,#app { box-sizing:border-box; width:100%!important; max-width:100%!important; padding:16px!important; margin:0!important; }
    h1 { font-size:1.8rem!important; overflow-wrap:anywhere; }
    h2,h3,p,label,.card { overflow-wrap:anywhere; min-width:0; }
    pre { max-width:100%; overflow-x:auto; white-space:pre; }
    input,select,textarea { font-size:16px!important; max-width:100%; box-sizing:border-box; }
    button,.button { min-height:44px; }
    .lab-layout,.coding-layout,.practice-layout { grid-template-columns:minmax(0,1fr)!important; }
  `;
  document.head.append(style);
  const update = () => {
    for (const card of document.querySelectorAll('.video-card')) {
      const load = card.querySelector('[data-video-load]');
      if (load) {
        load.hidden = true; load.disabled = true;
        if (load.textContent !== 'Open on YouTube') load.textContent = 'Open on YouTube';
      }
      const slot = card.querySelector('.video-player-slot');
      if (slot && !slot.dataset.iosSettled) {
        slot.dataset.iosSettled = 'true';
        slot.textContent = 'Watch using Open on YouTube. Return here to save a bookmark or mark it watched.';
      }
      const status = card.querySelector('.video-status');
      const copy = 'YouTube needs internet. This lesson stays available offline on this iPhone or iPad. Playback opens separately; bookmarks are saved manually.';
      if (status && status.textContent !== copy) status.textContent = copy;
    }
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) {
      if (walker.currentNode.nodeValue.includes('Your lesson stays available offline on this PC')) nodes.push(walker.currentNode);
    }
    for (const node of nodes) node.nodeValue = node.nodeValue.replace('Your lesson stays available offline on this PC', 'Your lesson stays available offline on this iPhone or iPad');
  };
  const observer = new MutationObserver(update);
  observer.observe(document.body, {childList:true, subtree:true});
  update();
})();
