/* In-memory back stack for explicit return-link clicks. No persistence or transcript edits. */
function fragmentVisibleConversation() {
  const visible = [...document.querySelectorAll('.thread-scroll-container')]
    .filter(scroll => scroll.getClientRects().length > 0);
  if (visible.length !== 1) return null;
  const scroll = visible[0];
  const ids = new Set([...scroll.querySelectorAll('[data-response-annotation-conversation]')]
    .map(message => message.getAttribute('data-response-annotation-conversation')).filter(Boolean));
  if (ids.size !== 1) return null;
  return {scroll, thread_id: [...ids][0]};
}

function fragmentReturnHistory() {
  const key=Symbol.for('codex.fragment-links.return-history.v4');
  if(globalThis[key])return globalThis[key];
  const stack=globalThis[Symbol.for('codex.fragment-links.return-history.v3')]?.stack??[];
  function record(entry) {
    stack.push(entry);
    if(stack.length>32)stack.shift();
    return entry;
  }
  const api={stack,
    viewport() {
      const view=fragmentVisibleConversation();
      if(!view)return null;
      const {thread_id,scroll}=view;
      return {thread_id,scroll_top:scroll.scrollTop,scroll_bottom:scroll.scrollHeight-scroll.clientHeight-scroll.scrollTop};
    },
    recordViewport(entry,destination) {
      if(entry)record({...entry,destination});
    },
    confirmArrival(target,result,sourceViewport) {
      // Even an offscreen exact highlight can follow a real scroll or route change.
      // Back must remain available independently of the final visibility check.
      const reachedQuote=result.status==='navigated'||(result.status==='navigation_unconfirmed'
        &&result.highlighted===true&&result.message_id===target.message_id&&result.quote===target.quote);
      if(!reachedQuote)return;
      const origin=target._return_origin;
      if(origin?.inline===true)api.destination(origin.url,target.thread_id);
      else api.recordViewport(sourceViewport,target.thread_id);
    },
    capture(anchor,url) {
      const message=anchor?.closest('[data-response-annotation-conversation][data-response-annotation-target]');
      const scroll=message?.closest('.thread-scroll-container');
      const quote=anchor?.textContent?.trim();
      const fallback=()=>{
        const entry=api.viewport();
        return entry?record({...entry,url,destination:null}):null;
      };
      if(!message||!scroll||!quote||quote.length>16000)return fallback();
      const root=message.querySelector('[class*="markdown"]')??message;
      const prefix=document.createRange();prefix.selectNodeContents(root);
      try{prefix.setEndBefore(anchor);}catch{return fallback();}
      const before=prefix.toString(),occurrence=before.split(quote).length;
      const entry={thread_id:message.getAttribute('data-response-annotation-conversation'),
        message_id:message.getAttribute('data-response-annotation-target'),quote,occurrence,
        top:anchor.getBoundingClientRect().top-scroll.getBoundingClientRect().top,
        anchor:new WeakRef(anchor),url,destination:null};
      return record(entry);
    },
    canBack() {
      const entry=stack.at(-1);if(!entry?.destination)return false;
      return fragmentVisibleConversation()?.thread_id===entry.destination;
    },
    destination(url,thread) {const entry=stack.at(-1);if(entry?.url===url)entry.destination=thread;},
    clear(){stack.length=0;}
  };
  globalThis[key]=api;return api;
}

async function fragmentRestoreSource(entry, context, renderer) {
  if(!entry)return {status:'back_history_empty'};
  const current=await context(entry.thread_id,true);
  const anchor=entry.anchor?.deref();
  if(anchor?.isConnected) {
    const scroll=anchor.closest('.thread-scroll-container');
    if(scroll) {
      scroll.scrollTop+=anchor.getBoundingClientRect().top-scroll.getBoundingClientRect().top-entry.top;
      return {status:'source_restored',message_id:entry.message_id};
    }
  }
  if(!entry.quote) {
    const view=fragmentVisibleConversation();
    if(view?.thread_id!==entry.thread_id)
      return {status:'chat_not_ready'};
    const {scroll}=view;
    scroll.scrollTop=entry.scroll_bottom<=2?scroll.scrollHeight-scroll.clientHeight:entry.scroll_top;
    return {status:'source_restored'};
  }
  const api=renderer(current.req),unregister=api.register(current.scope,entry.thread_id,current.controller);
  let result;
  try{result=await api.navigate({...entry,deadline:Date.now()+10000});}finally{unregister();}
  if(result.status!=='navigated'&&!(result.status==='navigation_unconfirmed'&&result.source))return result;
  const selector=current.req('GCrV').ut(entry.thread_id,entry.message_id);
  const message=document.querySelector(selector),scroll=message?.closest('.thread-scroll-container');
  const root=message?.querySelector?.(current.req('ajVv').X)??message;
  if(!root||!scroll)return {status:'source_position_unavailable'};
  const range=current.req('GCrV').k3(root,result.source,{contentOffsets:result.source.contentOffsets,quote:entry.quote,exact:true});
  const rect=range?.getBoundingClientRect();if(!rect)return {status:'source_position_unavailable'};
  // Adjust relative to the same scroll viewport, not the window or a stale absolute scrollTop.
  scroll.scrollTop+=rect.top-scroll.getBoundingClientRect().top-entry.top;
  return {status:'source_restored',message_id:entry.message_id};
}
