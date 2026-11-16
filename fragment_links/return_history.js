/* In-memory back stack for explicit return-link clicks. No persistence or transcript edits. */
function fragmentReturnHistory() {
  const key=Symbol.for('codex.fragment-links.return-history.v1');
  if(globalThis[key])return globalThis[key];
  const stack=[];
  const api={stack,
    capture(anchor,url) {
      const message=anchor?.closest('[data-response-annotation-conversation][data-response-annotation-target]');
      const scroll=message?.closest('.thread-scroll-container');
      const quote=anchor?.textContent?.trim();
      if(!message||!scroll||!quote||quote.length>16000)return null;
      const root=message.querySelector('[class*="markdown"]')??message;
      const prefix=document.createRange();prefix.selectNodeContents(root);
      try{prefix.setEndBefore(anchor);}catch{return null;}
      const before=prefix.toString(),occurrence=before.split(quote).length;
      const entry={thread_id:message.getAttribute('data-response-annotation-conversation'),
        message_id:message.getAttribute('data-response-annotation-target'),quote,occurrence,
        top:anchor.getBoundingClientRect().top-scroll.getBoundingClientRect().top,
        scroll_top:scroll.scrollTop,url,destination:null};
      stack.push(entry);if(stack.length>32)stack.shift();return entry;
    },
    canBack() {
      const entry=stack.at(-1);if(!entry?.destination)return false;
      const current=document.querySelector('[data-thread-find-target="conversation"] [data-response-annotation-conversation]');
      return current?.getAttribute('data-response-annotation-conversation')===entry.destination;
    },
    destination(url,thread) {const entry=stack.at(-1);if(entry?.url===url)entry.destination=thread;},
    clear(){stack.length=0;}
  };
  globalThis[key]=api;return api;
}

async function fragmentRestoreSource(entry, context, renderer) {
  if(!entry)return {status:'back_history_empty'};
  const current=await context(entry.thread_id,true);
  const api=renderer(current.req),unregister=api.register(current.scope,entry.thread_id,current.controller);
  let result;
  try{result=await api.navigate({...entry,deadline:Date.now()+10000});}finally{unregister();}
  if(result.status!=='navigated')return result;
  const selector=current.req('GCrV').ut(entry.thread_id,entry.message_id);
  const root=document.querySelector(selector),scroll=root?.closest('.thread-scroll-container');
  if(!root||!scroll)return {status:'source_position_unavailable'};
  const range=current.req('GCrV').k3(root,result.source,{contentOffsets:result.source.contentOffsets,quote:entry.quote,exact:true});
  const rect=range?.getBoundingClientRect();if(!rect)return {status:'source_position_unavailable'};
  // Adjust relative to the same scroll viewport, not the window or a stale absolute scrollTop.
  scroll.scrollTop+=rect.top-scroll.getBoundingClientRect().top-entry.top;
  return {status:'source_restored',message_id:entry.message_id};
}
