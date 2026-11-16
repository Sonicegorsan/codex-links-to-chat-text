/* Only this module's links; runtime UI is outside the transcript. */
function installFragmentClicks(bindingName, origin) {
  const key=Symbol.for('codex.fragment-links.clicks.v1');
  const existing=globalThis[key],source=installFragmentClicks.toString();
  if(existing?.origin===origin&&existing.source===source){existing.deadline=Date.now()+15000;return {installed:true};}
  existing?.dispose();
  const state={origin,source,deadline:Date.now()+15000,count:0,lastOutcome:null,timer:null,banner:null,lastUrl:null};
  if(typeof installFragmentPreviewFilter==='function')state.previews=installFragmentPreviewFilter(origin);
  const history=typeof fragmentReturnHistory==='function'?fragmentReturnHistory():null;
  function show(message,retry) {
    state.banner?.remove();
    const box=document.createElement('div');box.setAttribute('role','status');
    box.setAttribute('data-fragment-links-status','');
    Object.assign(box.style,{position:'fixed',bottom:'24px',right:'24px',zIndex:'2147483647',
      padding:'12px',borderRadius:'10px',background:'#252525',color:'#fff',maxWidth:'360px',boxShadow:'0 2px 16px #0008',font:'14px sans-serif'});
    const label=document.createElement('span');label.textContent=message;box.append(label);
    if(retry){const b=document.createElement('button');b.textContent='Повторить';b.style.marginLeft='10px';b.onclick=()=>submit(retry);box.append(b);}
    const close=document.createElement('button');close.textContent='×';close.setAttribute('aria-label','Закрыть уведомление');
    close.style.marginLeft='10px';close.onclick=()=>box.remove();box.append(close);
    document.body.append(box);state.banner=box;
  }
  state.settle=(url,outcome)=>{
    if(url!==state.lastUrl)return;
    clearTimeout(state.timer);state.lastOutcome=outcome;
    if(outcome==='navigated'){state.banner?.remove();state.banner=null;}
    else show('Возврат не открылся. Ссылка сохранена; проверь подключение модуля.',url);
  };
  function submit(url) {
    state.lastUrl=url;state.count++;state.lastOutcome='pending';clearTimeout(state.timer);
    show('Открываю исходный фрагмент…');
    state.timer=setTimeout(()=>state.settle(url,'timeout'),65000);
    try {globalThis[bindingName](url);}catch {state.settle(url,'disconnected');}
  }
  const handler=event=>{
    if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey
       ||Date.now()>state.deadline||typeof globalThis[bindingName]!=='function')return;
    const anchor=event.composedPath().find(e=>e instanceof HTMLAnchorElement);if(!anchor)return;
    const url=new URL(anchor.href,location.href);
    if(url.origin!==origin||!/^\/r\/[a-f0-9]{32}$/.test(url.pathname)||url.search||url.hash)return;
    event.preventDefault();event.stopImmediatePropagation();history?.capture(anchor,url.href);submit(url.href);
  };
  state.settleBack=outcome=>{
    state.backPending=false;state.backOutcome=outcome;clearTimeout(state.backTimer);
    if(outcome==='source_restored'){state.banner?.remove();state.banner=null;}
    else show('Не удалось восстановить исходную позицию. История возврата сохранена.');
  };
  const back=event=>{
    const mouse=event.button===3&&['pointerdown','mousedown','auxclick'].includes(event.type);
    const keyboard=event.type==='keydown'&&event.altKey&&event.key==='ArrowLeft'&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey;
    if((!mouse&&!keyboard)||event.defaultPrevented||Date.now()>state.deadline||!history?.canBack()
       ||typeof globalThis[bindingName]!=='function')return;
    event.preventDefault();event.stopImmediatePropagation();
    if(state.backPending||event.type==='auxclick')return;
    state.backPending=true;show('Возвращаю к исходной позиции…');
    state.backTimer=setTimeout(()=>state.settleBack('timeout'),55000);
    try{globalThis[bindingName]('fragment-links:back');}catch{state.settleBack('disconnected');}
  };
  state.dispose=()=>{clearTimeout(state.timer);clearTimeout(state.backTimer);state.banner?.remove();state.previews?.dispose();document.removeEventListener('click',handler,true);
    for(const type of ['pointerdown','mousedown','auxclick','keydown'])document.removeEventListener(type,back,true);
    delete globalThis[key];};
  globalThis[key]=state;document.addEventListener('click',handler,true);
  for(const type of ['pointerdown','mousedown','auxclick','keydown'])document.addEventListener(type,back,true);
  return {installed:true};
}

