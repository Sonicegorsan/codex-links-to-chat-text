/* Only this module's links; runtime UI is outside the transcript. */
function installFragmentClicks(bindingName, origin) {
  const key=Symbol.for('codex.fragment-links.clicks.v1');
  const existing=globalThis[key],source=installFragmentClicks.toString();
  const history=typeof fragmentReturnHistory==='function'?fragmentReturnHistory():null;
  if(existing?.origin===origin&&existing.source===source&&existing.history===history){existing.deadline=Date.now()+15000;return {installed:true};}
  existing?.dispose();
  const state={origin,source,history,deadline:Date.now()+15000,count:0,sequence:0,operation:null,lastOutcome:null,timer:null,banner:null,lastUrl:null};
  if(typeof installFragmentPreviewFilter==='function')state.previews=installFragmentPreviewFilter(origin);
  function show(message,retry,offerBack=Boolean(retry)) {
    state.banner?.remove();
    const box=document.createElement('div');box.setAttribute('role','status');
    box.setAttribute('data-fragment-links-status','');
    Object.assign(box.style,{position:'fixed',bottom:'24px',right:'24px',zIndex:'2147483647',
      padding:'12px',borderRadius:'10px',background:'#252525',color:'#fff',maxWidth:'360px',boxShadow:'0 2px 16px #0008',font:'14px sans-serif'});
    const label=document.createElement('span');label.textContent=message;box.append(label);
    if(retry){
      const b=document.createElement('button');b.textContent='Повторить';b.style.marginLeft='10px';b.onclick=()=>submit(retry);box.append(b);
    }
    if(offerBack&&history?.canBack()){
      const backButton=document.createElement('button');backButton.textContent='К месту открытия';
      backButton.style.marginLeft='10px';backButton.onclick=requestBack;box.append(backButton);
    }
    const close=document.createElement('button');close.textContent='×';close.setAttribute('aria-label','Закрыть уведомление');
    close.style.marginLeft='10px';close.onclick=()=>box.remove();box.append(close);
    document.body.append(box);state.banner=box;
  }
  function begin(kind) {
    clearTimeout(state.timer);clearTimeout(state.backTimer);state.backPending=false;
    const requestId=String(++state.sequence);state.operation={kind,requestId};return requestId;
  }
  state.settle=(url,outcome,requestId)=>{
    if(url!==state.lastUrl||state.operation?.kind!=='link'||requestId!==state.operation.requestId)return;
    if(state.lastOutcome==='navigated')return;
    clearTimeout(state.timer);state.lastOutcome=outcome;
    if(state.operation.backQueued&&history?.canBack()&&outcome!=='navigation_cancelled') {
      requestBack();
      return;
    }
    if(outcome==='navigated'){state.banner?.remove();state.banner=null;}
    else if(outcome==='navigation_cancelled'){state.banner?.remove();state.banner=null;}
    else if(outcome==='quote_highlighted') {
      show('Фрагмент подсвечен.',null,true);
      const banner=state.banner;
      state.timer=setTimeout(()=>{if(state.banner===banner){banner.remove();state.banner=null;}},3500);
    }
    else show('Не удалось подтвердить переход ('+outcome+'). Ссылка сохранена.',url);
  };
  function submit(url,sourceEntry=null) {
    const requestId=begin('link');state.lastUrl=url;state.count++;state.lastOutcome='pending';clearTimeout(state.timer);
    state.operation.sourceEntry=sourceEntry;
    show('Открываю исходный фрагмент…');
    state.timer=setTimeout(()=>state.settle(url,'timeout',requestId),65000);
    try {globalThis[bindingName](JSON.stringify({url,requestId}));}catch {state.settle(url,'disconnected',requestId);}
  }
  const handler=event=>{
    if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey
       ||Date.now()>state.deadline||typeof globalThis[bindingName]!=='function')return;
    const anchor=event.composedPath().find(e=>e instanceof HTMLAnchorElement);if(!anchor)return;
    const url=new URL(anchor.href,location.href);
    if(url.origin!==origin||!/^\/r\/[a-f0-9]{32}$/.test(url.pathname)||url.search||url.hash)return;
    event.preventDefault();event.stopImmediatePropagation();submit(url.href,history?.capture(anchor,url.href));
  };
  state.settleBack=(outcome,requestId)=>{
    if(state.operation?.kind!=='back'||requestId!==state.operation.requestId)return;
    if(state.backOutcome==='source_restored')return;
    state.backPending=false;state.backOutcome=outcome;clearTimeout(state.backTimer);
    if(outcome==='source_restored'){state.banner?.remove();state.banner=null;}
    else show('Не удалось восстановить исходную позицию. История возврата сохранена.');
  };
  const backEvents=['pointerdown','mousedown','pointerup','mouseup','auxclick','keydown'];
  let mouseBackGesture=false;
  const back=event=>{
    const mouse=event.button===3&&backEvents.includes(event.type)&&event.type!=='keydown';
    // A fast return can pop our stack before this same button press finishes.
    // Keep consuming its remaining phases, but never claim the next press.
    if(mouse&&event.type==='pointerdown')mouseBackGesture=false;
    if(mouse&&mouseBackGesture){
      event.preventDefault();event.stopImmediatePropagation();
      if(event.type==='auxclick')mouseBackGesture=false;
      return;
    }
    if(mouse&&!['pointerdown','mousedown'].includes(event.type))return;
    const keyboard=event.type==='keydown'&&event.altKey&&event.key==='ArrowLeft'&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey;
    const pending=state.operation?.kind==='link'&&state.lastOutcome==='pending'&&state.operation.sourceEntry;
    if((!mouse&&!keyboard)||event.defaultPrevented||Date.now()>state.deadline||(!pending&&!history?.canBack())
       ||typeof globalThis[bindingName]!=='function')return;
    if(mouse)mouseBackGesture=true;
    event.preventDefault();event.stopImmediatePropagation();
    if(pending){state.operation.backQueued=true;show('Вернусь к месту открытия после перехода…');return;}
    requestBack();
  };
  function requestBack() {
    if(state.backPending||Date.now()>state.deadline||!history?.canBack()||
       typeof globalThis[bindingName]!=='function')return;
    const requestId=begin('back');state.backOutcome='pending';state.backPending=true;show('Возвращаю к исходной позиции…');
    state.backTimer=setTimeout(()=>state.settleBack('timeout',requestId),55000);
    try{globalThis[bindingName](JSON.stringify({url:'fragment-links:back',requestId}));}catch{state.settleBack('disconnected',requestId);}
  }
  state.dispose=()=>{clearTimeout(state.timer);clearTimeout(state.backTimer);state.banner?.remove();state.previews?.dispose();document.removeEventListener('click',handler,true);
    for(const type of backEvents)document.removeEventListener(type,back,true);
    delete globalThis[key];};
  globalThis[key]=state;document.addEventListener('click',handler,true);
  for(const type of backEvents)document.addEventListener(type,back,true);
  return {installed:true};
}

