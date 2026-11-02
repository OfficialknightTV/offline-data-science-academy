/* MBANI shell: native navigation and static licensed SVG icons, with no runtime package. */
(() => {
  const known=new Set(['home','book-open','code','folder-open','award','more','search','arrow-right','arrow-left','chevron-right','chevron-down','check-circle','clock','play','panel-left','notes','settings','sync','close','chart','layers','list','download','menu']);
  const icon=name=>`<svg class="studio-icon" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="/assets/studio-icons.svg#${known.has(name)?name:'arrow-right'}"></use></svg>`;
  const sections={dashboard:'dashboard',courses:'courses',subjects:'courses',path:'courses',course:'courses',lesson:'courses',practice:'practice',exercise:'practice',case:'practice',projects:'projects',project:'projects',capstone:'projects',certificates:'certificates',certificate:'certificates'};
  let invoker=null,dialog=null,lastRoute='',restoreAfterClose=true;
  const menuButtons=()=>document.querySelectorAll('[data-studio-more]');
  const restoreFocus=()=>{if(invoker?.isConnected&&invoker.getClientRects().length)invoker.focus();};
  function closeMenu(restore=true){
    restoreAfterClose=restore;
    if(dialog?.open)dialog.close();
    menuButtons().forEach(button=>button.setAttribute('aria-expanded','false'));
  }
  function setRoute(page='dashboard',id=''){
    const group=sections[page]||'more',key=page+'/'+(id||'');
    document.body.dataset.view=page==='lesson'?'lesson':page;
    document.body.classList.toggle('studio-lesson-view',page==='lesson');
    document.querySelectorAll('.studio-primary-nav [data-page],.studio-bottom-nav [data-page]').forEach(link=>{
      const current=link.dataset.page===group;
      link.classList.toggle('active',current);
      if(current)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');
    });
    document.querySelectorAll('.studio-more-links [data-page]').forEach(link=>{
      const current=link.dataset.page===(page==='note'?'notes':page==='project'||page==='capstone'?'projects':page==='certificate'?'certificates':page);
      link.classList.toggle('active',current);
      if(current)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');
    });
    menuButtons().forEach(button=>{const current=button.closest('.studio-bottom-nav')?!['dashboard','courses','practice'].includes(group):group==='more';button.classList.toggle('active',current);if(current)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');});
    if(key!==lastRoute){closeMenu(false);lastRoute=key;}
  }
  window.MbaniStudio={icon,setRoute,closeMenu};
  document.addEventListener('DOMContentLoaded',()=>{
    dialog=document.querySelector('#studio-more-dialog');
    document.querySelectorAll('[data-studio-icon]').forEach(node=>{node.innerHTML=icon(node.dataset.studioIcon);});
    menuButtons().forEach(button=>button.addEventListener('click',()=>{
      invoker=button;
      if(!dialog)return;
      if(dialog.open){closeMenu();return;}
      restoreAfterClose=true;dialog.showModal();menuButtons().forEach(b=>b.setAttribute('aria-expanded','true'));
      dialog.querySelector('[data-studio-close]')?.focus();
    }));
    dialog?.querySelector('[data-studio-close]')?.addEventListener('click',()=>closeMenu());
    dialog?.addEventListener('close',()=>{menuButtons().forEach(button=>button.setAttribute('aria-expanded','false'));if(restoreAfterClose)restoreFocus();restoreAfterClose=true;});
    dialog?.addEventListener('keydown',event=>{
      if(event.key!=='Tab'||event.altKey||event.ctrlKey||event.metaKey)return;
      const controls=[...dialog.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex="0"]')].filter(node=>node.getClientRects().length&&!node.closest('[hidden]'));
      const first=controls[0],last=controls[controls.length-1];
      if(!first){event.preventDefault();return;}
      if(event.shiftKey&&(document.activeElement===first||document.activeElement===dialog)){event.preventDefault();last.focus();}
      else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
    });
    dialog?.addEventListener('click',event=>{
      if(event.target!==dialog)return;
      const r=dialog.getBoundingClientRect();
      if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)closeMenu();
    });
    dialog?.querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>closeMenu(link.hash===location.hash)));
    document.querySelector('.skip-link')?.addEventListener('click',event=>{event.preventDefault();document.querySelector('#app')?.focus();});
    const route=(location.hash.slice(1)||'dashboard').split('?')[0].split('/');
    setRoute(route[0],route[1]);
  });
})();
