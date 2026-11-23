/* Read-only history APIs and runtime navigation; no submitted turns or app patches. */
// Explicitly supported private-module aliases. Never require an absent factory:
// webpack otherwise throws an opaque "undefined.call" error (and can cache it).
function fragmentModules(raw) {
  const aliases = {Oj9r:['Oj9r','tSEg'], Rfr9:['Rfr9','Rr0w']};
  function resolve(id) {
    const candidates=aliases[id]??[id];
    const actual=candidates.find(key=>typeof raw.m?.[key]==='function');
    if(!actual)throw new Error('unsupported_adapter_module:'+id);
    const value=raw(actual);
    if(id==='Oj9r' && (!value?.GD || typeof value.GD!=='object'))
      throw new Error('unsupported_adapter_export:'+actual+'.GD');
    if(id==='Rfr9' && typeof value?.cN!=='function')
      throw new Error('unsupported_adapter_export:'+actual+'.cN');
    return value;
  }
  return resolve;
}
async function fragmentContext(thread, activate = false) {
  if (location.protocol !== 'app:' || !globalThis.__codexRoot?._internalRoot?.current)
    throw new Error('unsupported_renderer');
  let req;
  for (const script of [...document.scripts].reverse()) {
    if (!script.src.startsWith('app://-/assets/')) continue;
    const mod = await import(script.src);
    if (typeof mod.__webpack_require__ === 'function') { req=mod.__webpack_require__; break; }
  }
  if (!req) throw new Error('unsupported_module_loader');
  req=fragmentModules(req);
  const token=req('Oj9r').GD;
  function scan() {
    const stack=[__codexRoot._internalRoot.current], seen=new Set(), scopes=new Map(), routers=new Set();
    function examine(v,d=0) {
      if (!v || typeof v!=='object' || d>2) return;
      if(v.node&&v.chain&&typeof v.get==='function'&&v.scope===token) scopes.set(v.node,v);
      else if(Array.isArray(v)) {for(const x of v.slice(0,100)) examine(x,d+1);}
      else if('current' in v) examine(v.current,d+1);
    }
    while(stack.length&&seen.size<50000) {
      const f=stack.pop(); if(!f||seen.has(f))continue; seen.add(f);
      if(f.child)stack.push(f.child); if(f.sibling)stack.push(f.sibling);
      const router=f.memoizedProps?.value?.router; if(typeof router?.navigate==='function')routers.add(router);
      for(let h=f.memoizedState,n=0;h&&n<400;h=h.next,n++) examine(h.memoizedState);
    }
    const active=[];
    for(const scope of scopes.values()) for(const [family,bindings] of scope.node.familyBindings) {
      const id=scope.value?.conversationId;
      if(family.kind!=='signal-family'||!bindings.has(id))continue;
      const controller=scope.get(family,id);
      if(typeof controller?.revealResponseTextAnnotation==='function')active.push({scope,controller,id});
    }
    return {active,routers};
  }
  if(activate) {
    const {routers}=scan(); if(routers.size!==1)throw new Error('ambiguous_router');
    const router=[...routers][0],path='/local/'+thread;
    if(router.state.location.pathname!==path)await router.navigate(path);
  }
  const until=Date.now()+4000;
  do {
    const {active}=scan(), candidates=activate?active.filter(x=>x.id===thread):active;
    if(candidates.length===1) {
      const match=candidates[0]; return {...match,req,client:req('Dgwo').V(match.scope,'local')};
    }
    if(candidates.length>1)throw new Error('ambiguous_scope');
    await new Promise(r=>setTimeout(r,75));
  } while(Date.now()<until);
  throw new Error('chat_not_mounted');
}
function fragmentItem(item,turn,cursor,parseUser) {
  const role=item.type==='agentMessage'?'assistant':item.type==='userMessage'?'user':null;
  if(!role)return null;
  const text=role==='assistant'?item.text??'':parseUser({input:item.content,sentAtMs:null}).item?.message??'';
  return {message_id:item.id,turn_id:turn.id,turn_cursor:cursor,role,phase:item.phase??null,text};
}
async function fragmentColdNavigation(target, operation, wait=ms=>new Promise(r=>setTimeout(r,ms))) {
  const deadline=Math.min(target.deadline??Infinity,Date.now()+12000);
  let result={status:'chat_not_ready'};
  for(let attempt=0;attempt<6&&Date.now()<deadline;attempt++) {
    try { result=await operation(attempt); }
    catch(error) {
      const reason=String(error);
      if(!/chat_not_mounted|Conversation disappeared while hydrating|search match could not be placed/i.test(reason))throw error;
      result={status:'chat_not_ready',stage:'history_hydration'};
    }
    if(!['chat_not_ready','message_not_rendered'].includes(result.status))return {...result,attempts:attempt+1};
    if(attempt<5)await wait(Math.min(1000,150*2**attempt));
  }
  return {...result,status:'chat_not_ready',retryable:true};
}
async function fragmentCdpInner(command,target) {
  if(target?.deadline && Date.now()>target.deadline) return {status:'request_expired'};
  if(command==='status') {
    const clicks=globalThis[Symbol.for('codex.fragment-links.clicks.v1')];
    try {
      const {req}=await fragmentContext(null);
      for(const [id,key] of [['GCrV','ut'],['GCrV','k3'],['bhRo','A'],['m5Sp','xQ'],['Dgwo','V'],['Rfr9','cN']])
        if(typeof req(id)[key]!=='function')throw new Error('unsupported_adapter');
      return {status:'connected',transport:'cdp',adapter:'0.5.1',visibility:document.visibilityState,
        inline_clicks:{active:!!clicks&&Date.now()<clicks.deadline,count:clicks?.count,last_outcome:clicks?.lastOutcome,back_outcome:clicks?.backOutcome}};
    } catch(error) {return {status:'bridge_unavailable',reason:String(error),visibility:document.visibilityState};}
  }
  if(command==='history') {
    const {client,req}=await fragmentContext(target.thread_id);
    let cursor=target.cursor??null,done=false,pages=0;
    const matches=[],locations=[],until=Date.now()+8000;
    do {
      const page=await client.listThreadTurns(target.thread_id,{cursor,limit:4,sortDirection:'asc',itemsView:'full'});
      const data=page.response.data;
      if(data.some(t=>t.itemsView!=='full'||page.itemsPaginationByTurnId?.[t.id]?.hasLoadedOldest===false))
        throw new Error('incomplete_turn_items');
      for(const turn of data) for(const item of turn.items) {
        const entry=fragmentItem(item,turn,page.response.backwardsCursor,req('Rfr9').cN); if(!entry)continue;
        const {text,...locator}=entry; locations.push(locator);
        const at=text.toLocaleLowerCase().indexOf((target.query??'').toLocaleLowerCase());
        if((!target.role||target.role===entry.role)&&
          (target.message_id?entry.message_id===target.message_id:at>=0))
          matches.push({...locator,snippet:text.slice(Math.max(0,at-180),Math.max(0,at)+Math.max(1,(target.query??'').length)+450)});
      }
      const next=page.response.nextCursor??null;
      if(next!==null&&next===cursor)throw new Error('history_cursor_did_not_advance');
      cursor=next; done=cursor===null; pages++;
    } while(!done&&pages<12&&Date.now()<until&&!(target.message_id&&matches.length));
    return {status:'history_page',matches,locations,cursor,complete:done,pages};
  }
  if(command==='back') {
    const history=fragmentReturnHistory(),entry=history.stack.at(-1);
    if(!history.canBack())return {status:'back_history_unavailable'};
    const result=await fragmentColdNavigation({deadline:Date.now()+12000},
      ()=>fragmentRestoreSource(entry,fragmentContext,fragmentRenderer));
    if(result.status==='source_restored'&&history.stack.at(-1)===entry)history.stack.pop();
    return result;
  }
  if(command!=='navigate')return {status:'unsupported_command'};
  if(document.visibilityState!=='visible')return {status:'window_hidden'};
  const history=fragmentReturnHistory(),origin=target._return_origin;
  const sourceViewport=origin?.inline===false?history.viewport():null;
  let activated=false;
  return fragmentColdNavigation(target,async()=>{
    if(document.visibilityState!=='visible')return {status:'window_hidden'};
    const context=await fragmentContext(target.thread_id,!activated);activated=true;
    // A retry must not pull the user back after they deliberately leave this chat.
    if(context.id!==target.thread_id)return {status:'navigation_cancelled'};
    if(target.turn_id&&target.turn_cursor) await context.client.hydrateConversationSearchMatch({
      conversationId:target.thread_id,itemId:target.message_id,turnId:target.turn_id,turnCursor:target.turn_cursor});
    const fresh=await fragmentContext(target.thread_id);
    if(fresh.id!==target.thread_id)return {status:'navigation_cancelled'};
    if(Date.now()>target.deadline)return {status:'request_expired'};
    const api=fragmentRenderer(fresh.req),unregister=api.register(fresh.scope,target.thread_id,fresh.controller);
    try {
      const result=await api.navigate(target);
      history.confirmArrival(target,result,sourceViewport);
      return result;
    } finally { unregister(); }
  });
}
async function fragmentCdp(command,target) {
  const key=Symbol.for('codex.fragment-links.queue.v1');
  const operation=Promise.resolve(globalThis[key]).catch(()=>{}).then(()=>fragmentCdpInner(command,target));
  globalThis[key]=operation.catch(()=>{});
  return operation;
}

