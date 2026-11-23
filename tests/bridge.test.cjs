/* Contract fixtures, not evidence of navigation in a real Codex window. */
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const test = require('node:test');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const root = require('node:path').join(__dirname, '../fragment_links/');
const thread = '00000000-0000-4000-8000-000000000001';

test('module aliases support old and current builds without evaluating missing factories',()=>{
  const resolve=vm.runInNewContext(readFileSync(root+'cdp_renderer.js','utf8')+';fragmentModules');
  for(const [scopeId,parserId] of [['Oj9r','Rfr9'],['tSEg','Rr0w']]) {
    const modules={[scopeId]:{GD:{}},[parserId]:{cN:()=>{}},Dgwo:{V:()=>{}}};
    const calls=[];const raw=id=>{calls.push(id);assert.ok(modules[id]);return modules[id];};
    raw.m=Object.fromEntries(Object.keys(modules).map(id=>[id,()=>{}]));
    const req=resolve(raw);
    assert.equal(req('Oj9r'),modules[scopeId]);assert.equal(req('Rfr9'),modules[parserId]);
    assert.equal(req('Dgwo'),modules.Dgwo);
    assert.throws(()=>req('missing'),/unsupported_adapter_module:missing/);
    assert.deepEqual(calls,[scopeId,parserId,'Dgwo']);
  }
});

test('module resolver fails closed for incompatible exports',()=>{
  const resolve=vm.runInNewContext(readFileSync(root+'cdp_renderer.js','utf8')+';fragmentModules');
  const raw=()=>({});raw.m={tSEg:()=>{},Rr0w:()=>{}};
  assert.throws(()=>resolve(raw)('Oj9r'),/unsupported_adapter_export:tSEg.GD/);
  assert.throws(()=>resolve(raw)('Rfr9'),/unsupported_adapter_export:Rr0w.cN/);
});

function fixture(rendered, highlights = true, transfersFocus = true) {
  const calls = [], parent = {getBoundingClientRect: () => ({top: 100, bottom: 160, width: 400})};
  const styles=new Map(),marks=new Map(),timers=[];
  const document = {activeElement: null, head:{append(style){styles.set(style.id,style);}},getElementById:id=>styles.get(id),createElement:()=>({}),querySelector: () => ({querySelector: () => element}),
    createRange: () => ({selectNodeContents() {}})};
  parent.focus=()=>{document.activeElement=parent;};parent.scrollIntoView=()=>{};
  parent.ownerDocument=document;
  const element = {ownerDocument: document, querySelector: () => null,
    getAnimations: () => highlights && calls.length ? [{id:'response-annotation-pulse',cancel(){}}] : []};
  const modules = {
    GCrV: {ut: () => 'native-selector', k3: (el, source) => ({...source, getClientRects:()=>[{top:100,bottom:120,left:10,right:100,width:90}],startContainer: {parentElement: parent}})},
    bhRo: {A: async (scope, id, annotation) => {calls.push(annotation); if(transfersFocus) document.activeElement = parent;}},
    m5Sp: {xQ: range => range.startOffset == null ? rendered : rendered.slice(range.startOffset, range.endOffset)},
    ajVv: {X: '.native-markdown'}
  };
  const context = vm.createContext({document, innerHeight: 900,innerWidth:1200,
    CSS:highlights?{highlights:marks}:{},Highlight:class {constructor(range){this.range=range;}},
    setTimeout:(fn,delay)=>{if(delay===75){fn();return 0;}timers.push(fn);return timers.length;},clearTimeout(){}});
  const factory = vm.runInContext('('+readFileSync(root+'renderer.js', 'utf8')+')', context);
  const api = factory(id => modules[id]);
  const revealed=[];
  const unregister = api.register({}, thread, {revealResponseTextAnnotation: async () => {},revealItem:async x=>revealed.push(x)});
  return {api, context, calls, unregister,revealed,marks,timers,styles};
}

test('user UUID messages use native item reveal and highlight their original range',async()=>{
  const f=fixture('Мой 😀 вопрос');
  const target={thread_id:thread,message_id:'00000000-0000-4000-8000-000000000002',turn_id:thread,role:'user',quote:'вопрос'};
  const result=await f.api.navigate(target);
  assert.equal(result.status,'navigated');assert.equal(result.source.startOffset,7);
  assert.equal(f.revealed[0].itemId,target.message_id);assert.equal(f.calls.length,0);
  const mark=f.marks.get('codex-fragment-links-exact');
  assert.equal(mark.range.startOffset,7);assert.equal(mark.range.endOffset,13);
  assert.equal(result.highlight_mode,'exact_range');
});

test('exact highlight excludes the previous sentence, replaces the previous mark and expires',async()=>{
  const f=fixture('Первое предложение. Последнее предложение.');
  const target={thread_id:thread,message_id:'msg_test',quote:'Последнее предложение.'};
  await f.api.navigate(target);const first=f.marks.get('codex-fragment-links-exact');
  assert.equal(first.range.startOffset,20);assert.equal(first.range.endOffset,42);
  await f.api.navigate({...target,quote:'Первое'});
  assert.notEqual(f.marks.get('codex-fragment-links-exact'),first);
  assert.equal(f.styles.size,1);f.timers.at(-1)();assert.equal(f.marks.size,0);
});

test('quote visibility accounts for collapsed clipping and aligns the quote instead of its long paragraph',async()=>{
  const f=fixture('First sentence. Long prompt.');
  const outer={clientHeight:300,scrollHeight:2000,scrollTop:600,clientTop:0,parentElement:null,
    getBoundingClientRect:()=>({top:50,bottom:350,left:0,right:700}),overflow:'auto'};
  let innerY=100;
  const inner={clientHeight:100,scrollHeight:500,clientTop:0,parentElement:outer,overflow:'hidden',
    get scrollTop(){return innerY;},set scrollTop(v){innerY=Math.max(0,Math.min(400,v));},
    getBoundingClientRect:()=>({top:400-outer.scrollTop,bottom:500-outer.scrollTop,left:100,right:600})};
  const range={startContainer:{parentElement:inner},getClientRects:()=>[{
    top:400-outer.scrollTop-innerY,bottom:420-outer.scrollTop-innerY,height:20,left:100,right:300,width:200}]};
  f.context.getComputedStyle=e=>({overflowY:e.overflow,overflowX:'visible'});
  f.context.requestAnimationFrame=callback=>callback();
  assert.equal(f.api.visibleRange(range),false);
  await f.api.alignRange(range);
  assert.equal(f.api.visibleRange(range),true);assert.equal(inner.scrollTop,0);
  assert.ok(outer.scrollTop<600);
});

test('UTF-16 offsets are derived from rendered text, without an input message', async () => {
  const f=fixture('😀 Начало. Нужный **видимый** текст');
  const result=await f.api.navigate({thread_id:thread,message_id:'msg_test',quote:'Начало'});
  assert.equal(result.status, 'navigated');
  assert.equal(result.source.startOffset, 3);
  assert.equal(f.calls.length, 1);
  f.unregister(); assert.equal(f.api.has(thread), false);
});

test('repeated phrases require an occurrence; the second match uses its own range', async () => {
  const f=fixture('один и один');
  const target={thread_id:thread,message_id:'msg_test',quote:'один'};
  assert.equal((await f.api.navigate(target)).status, 'ambiguous_quote');
  assert.equal(f.calls.length, 0);
  assert.equal((await f.api.navigate({...target,occurrence:2})).source.startOffset, 7);
});

test('missing quote and missing highlight are never reported as navigation success', async () => {
  const f=fixture('visible', false);
  assert.equal((await f.api.navigate({thread_id:thread,message_id:'msg_test',quote:'absent'})).status, 'quote_not_found');
  assert.equal((await f.api.navigate({thread_id:thread,message_id:'msg_test',quote:'visible'})).status, 'navigation_unconfirmed');
});

test('side panel may retain keyboard focus when the exact quote is visible and highlighted', async () => {
  const f=fixture('visible', true, false);
  const target={thread_id:thread,message_id:'msg_test',quote:'visible'};
  const result=await f.api.navigate(target);
  assert.equal(result.focused,false);
  assert.equal(result.status,'navigated');
  f.context.innerHeight=50;
  assert.equal((await f.api.navigate(target)).status,'navigation_unconfirmed');
});

test('late native scrolling confirms the visible quote without revealing it again', async () => {
  const f=fixture('visible');
  f.context.innerHeight=50;
  const schedule=f.context.setTimeout;
  let checks=0;
  f.context.setTimeout=(fn,delay)=>schedule(()=>{
    if(delay===75&&++checks===2)f.context.innerHeight=900;
    fn();
  },delay);
  const result=await f.api.navigate({thread_id:thread,message_id:'msg_test',quote:'visible'});
  assert.equal(result.status,'navigated');
  assert.equal(checks,2);
  assert.equal(f.calls.length,1);
});


function clickFixture(history=null) {
  let handler, added=0, removed=0;
  class Anchor {constructor(href){this.href=href;}}
  const elements=[];
  const listeners=new Map();
  const calls=[], document={body:{append(){}},createElement(tag){const e={tag,style:{},setAttribute(){},append(){},remove(){this.removed=true;}};elements.push(e);return e;},addEventListener(type,fn){listeners.set(type,fn);if(type==='click'){handler=fn;added++;}},removeEventListener(type){listeners.delete(type);if(type==='click')removed++;}};
  const context=vm.createContext({document,HTMLAnchorElement:Anchor,URL,Date,setTimeout:()=>1,clearTimeout(){},
    location:{href:'app://-/index.html'},testBinding: payload=>calls.push(JSON.parse(payload)),
    ...(history?{fragmentReturnHistory:()=>history}:{})});
  const install=vm.runInContext('('+readFileSync(root+'click_handler.js','utf8')+')',context);
  const origin='http://127.0.0.1:18765',url=origin+'/r/'+'a'.repeat(32);
  install('testBinding',origin);
  const state=vm.runInContext('globalThis[Symbol.for("codex.fragment-links.clicks.v1")]',context);
  function click(href=url,extra={}){let prevented=false,stopped=false;
    const event={button:0,composedPath:()=>[new Anchor(href)],preventDefault(){prevented=true;},
      stopImmediatePropagation(){stopped=true;},...extra};handler(event);return{prevented,stopped};}
  return{click,state,calls,install,origin,url,elements,listeners,counts:()=>({added,removed})};
}

test('mouse back is handled only for return history and duplicate mouse phases do not navigate twice',()=>{
  let available=true,captures=0;
  const f=clickFixture({canBack:()=>available,capture(){captures++;}});
  f.click();assert.equal(captures,1);
  let prevented=0;
  for(const type of ['pointerdown','mousedown','auxclick'])f.listeners.get(type)({type,button:3,
    preventDefault(){prevented++;},stopImmediatePropagation(){}});
  assert.equal(prevented,3);assert.equal(f.calls.filter(x=>x.url==='fragment-links:back').length,1);
  f.state.settleBack('source_restored',f.calls.at(-1).requestId);available=false;
  f.listeners.get('mousedown')({type:'mousedown',button:3,preventDefault(){throw Error('ordinary back intercepted');}});
});

test('fast same-chat Back consumes the entire mouse gesture after the return stack is popped',()=>{
  let available=true;
  const f=clickFixture({canBack:()=>available,capture(){}});
  let prevented=0;
  const fire=type=>f.listeners.get(type)?.({type,button:3,
    preventDefault(){prevented++;},stopImmediatePropagation(){}});
  fire('pointerdown');
  available=false;f.state.settleBack('source_restored',f.calls.at(-1).requestId);
  for(const type of ['mousedown','pointerup','mouseup','auxclick'])fire(type);
  assert.equal(prevented,5,'release phases must not fall through to native tab history');
  assert.equal(f.calls.length,1);
  fire('pointerdown');fire('mousedown');fire('pointerup');fire('mouseup');fire('auxclick');
  assert.equal(prevented,5,'a subsequent ordinary Back must remain available');
});

test('back restores the source anchor at its saved viewport offset, not a stale absolute scrollTop',async()=>{
  const scroll={scrollTop:100,getBoundingClientRect:()=>({top:50})},rootNode={closest:()=>scroll};
  const context=vm.createContext({document:{querySelector:()=>rootNode},Date});
  vm.runInContext(readFileSync(root+'return_history.js','utf8'),context);
  const entry={thread_id:thread,message_id:'msg_source',quote:'source',top:120};
  const source={startOffset:0,endOffset:6};let unregistered=false;
  const ctx={scope:{},controller:{},req:()=>({ut:()=>'',k3:()=>({getBoundingClientRect:()=>({top:350})})})};
  const api={register:()=>()=>{unregistered=true;},navigate:async t=>{assert.equal(t.quote,'source');return{status:'navigated',source};}};
  const result=await context.fragmentRestoreSource(entry,async()=>ctx,()=>api);
  assert.equal(result.status,'source_restored');assert.equal(scroll.scrollTop,280);assert.equal(unregistered,true);
});

test('source history is bounded, captures viewport offset and permits back only in the destination chat',()=>{
  let active=thread;
  const scroll={scrollTop:700,getBoundingClientRect:()=>({top:40})};
  const message={closest:()=>scroll,querySelector:()=>({}),getAttribute:key=>key.endsWith('conversation')?thread:'msg_source'};
  scroll.getClientRects=()=>[{}];
  scroll.querySelectorAll=()=>[{getAttribute:()=>active}];
  const hiddenScroll={getClientRects:()=>[],querySelectorAll:()=>[{getAttribute:()=> 'retained-chat'}]};
  const anchor={closest:()=>message,textContent:'Return',getBoundingClientRect:()=>({top:240})};
  const document={createRange:()=>({selectNodeContents(){},setEndBefore(){},toString:()=>''}),
    querySelectorAll:()=>[hiddenScroll,scroll]};
  const context=vm.createContext({document,Symbol});vm.runInContext(readFileSync(root+'return_history.js','utf8'),context);
  const history=context.fragmentReturnHistory();
  for(let i=0;i<35;i++)history.capture(anchor,'link'+i);
  assert.equal(history.stack.length,32);assert.equal(history.stack.at(-1).top,200);
  history.destination('link34',thread);assert.equal(history.canBack(),true);
  active='another-chat';assert.equal(history.canBack(),false);
  history.clear();assert.equal(history.stack.length,0);
});

test('same-chat Back reuses the mounted link without asking the host to reveal its message again',async()=>{
  const scroll={scrollTop:300,getBoundingClientRect:()=>({top:40})};
  const anchor={isConnected:true,closest:()=>scroll,getBoundingClientRect:()=>({top:140})};
  const context=vm.createContext({});
  vm.runInContext(readFileSync(root+'return_history.js','utf8'),context);
  const result=await context.fragmentRestoreSource(
    {thread_id:thread,anchor:new WeakRef(anchor),top:250},async()=>({}),()=>{throw Error('unnecessary reveal');});
  assert.equal(result.status,'source_restored');
  assert.equal(scroll.scrollTop,150);
});

test('an external jump remembers the transcript viewport before switching chats',async()=>{
  let active=thread;
  const scroll={scrollTop:690,scrollHeight:1000,clientHeight:300};
  const message={closest:()=>scroll,getAttribute:()=>active};
  scroll.getClientRects=()=>[{}];
  scroll.querySelectorAll=()=>[message];
  const context=vm.createContext({document:{querySelectorAll:()=>[scroll]}});
  vm.runInContext(readFileSync(root+'return_history.js','utf8'),context);
  const history=context.fragmentReturnHistory(),source=history.viewport();
  active='destination';scroll.scrollTop=50;
  const target={thread_id:active,message_id:'msg_destination',quote:'exact',_return_origin:{inline:false}};
  const incomplete={status:'navigation_unconfirmed',highlighted:true,message_id:target.message_id,quote:'wrong'};
  history.confirmArrival(target,incomplete,source);
  assert.equal(history.canBack(),false);
  history.confirmArrival(target,{...incomplete,quote:target.quote},source);
  assert.equal(history.canBack(),true);
  const result=await context.fragmentRestoreSource(history.stack.at(-1),async()=>{active=thread;},()=>{throw Error('no source quote');});
  assert.equal(result.status,'source_restored');
  assert.equal(scroll.scrollTop,690);
});

test('new renderer code replaces a previously cached adapter without a restart',()=>{
  const context=vm.createContext({clearTimeout(){}});const source=readFileSync(root+'renderer.js','utf8');
  const first=vm.runInContext('('+source+')',context)(()=>{});
  const second=vm.runInContext('('+source.replace('version: "0.5.1"','version: "test-new"')+')',context)(()=>{});
  assert.notEqual(first,second);assert.equal(second.version,'test-new');
});

test('failed inline navigation shows a visible retry and successful navigation removes it',()=>{
  const f=clickFixture();f.click();f.state.settle(f.url,'failed',f.calls.at(-1).requestId);
  assert.ok(f.elements.some(e=>e.textContent==='Повторить'));
  const banner=f.state.banner;f.state.settle(f.url,'navigated',f.calls.at(-1).requestId);assert.equal(banner.removed,true);
});

test('renderer queue serializes simultaneous independent callers',async()=>{
  const context=vm.createContext({setTimeout,Promise,Symbol});
  vm.runInContext(readFileSync(root+'cdp_renderer.js','utf8'),context);
  const order=[];context.fragmentCdpInner=async(c,t)=>{order.push('start'+t);await new Promise(r=>setTimeout(r,5));order.push('end'+t);return t;};
  await Promise.all([context.fragmentCdp('navigate',1),context.fragmentCdp('navigate',2)]);
  assert.deepEqual(order,['start1','end1','start2','end2']);
});

test('cold chat retries hydration placement and delayed rendering within the same click',async()=>{
  const context=vm.createContext({setTimeout,Promise,Symbol});
  vm.runInContext(readFileSync(root+'cdp_renderer.js','utf8'),context);
  let calls=0;const waits=[];
  const result=await context.fragmentColdNavigation({},async()=>{
    calls++;if(calls===1)throw new Error('Persisted conversation search match could not be placed');
    return {status:calls===2?'message_not_rendered':'navigated'};
  },async ms=>waits.push(ms));
  assert.equal(result.status,'navigated');assert.equal(result.attempts,3);assert.equal(waits.length,2);
});

test('cold chat retries are bounded; invalid quotes and user cancellation are not retried',async()=>{
  const context=vm.createContext({setTimeout,Promise,Symbol});
  vm.runInContext(readFileSync(root+'cdp_renderer.js','utf8'),context);
  let calls=0;
  const stuck=await context.fragmentColdNavigation({},async()=>{calls++;return{status:'message_not_rendered'};},async()=>{});
  assert.equal(calls,6);assert.equal(stuck.status,'chat_not_ready');
  for(const status of ['quote_not_found','navigation_cancelled']){
    calls=0;const result=await context.fragmentColdNavigation({},async()=>{calls++;return{status};},async()=>{});
    assert.equal(result.status,status);assert.equal(calls,1);
  }
});

test('own return links relay directly and prevent browser-tab navigation',()=>{
  const f=clickFixture();assert.deepEqual(f.click(),{prevented:true,stopped:true});
  assert.equal(f.calls[0].url,f.url);assert.equal(f.calls[0].requestId,"1");assert.equal(f.state.count,1);
});

test('unrelated, malformed and modified links keep their normal behavior',()=>{
  const f=clickFixture();for(const href of ['https://example.com',f.url+'?extra=1',f.url+'#x',
    f.url.replace('18765','18766'),f.origin+'/r/not-a-capability'])assert.equal(f.click(href).prevented,false);
  assert.equal(f.click(f.url,{ctrlKey:true}).prevented,false);
  assert.equal(f.calls.length,0);
});

test('expired relay fails open and reinstallation does not add duplicate handlers',()=>{
  const f=clickFixture();f.state.deadline=0;assert.equal(f.click().prevented,false);
  f.install('testBinding',f.origin);assert.deepEqual(f.counts(),{added:1,removed:0});
  assert.equal(f.click().prevented,true);f.state.dispose();assert.equal(f.counts().removed,1);
});

test('preview filter hides only own inline cards, handles reused rows and restores original styles',()=>{
  const origin='http://127.0.0.1:18765';
  const own={type:'website',target:origin+'/r/'+'a'.repeat(32)};
  function element(){const props=new Map();return {children:[],style:{getPropertyValue:k=>props.get(k)?.[0]??'',
    getPropertyPriority:k=>props.get(k)?.[1]??'',setProperty:(k,v,p)=>props.set(k,[v,p]),removeProperty:k=>props.delete(k)}};}
  function row(resource,inline=true){const e=element();e.closest=()=>inline?{}:null;e.matches=()=>true;
    e.__reactFiber$test={memoizedProps:{resource}};return e;}
  const a=row(own),b=row({type:'website',target:'https://example.com'}),c=row(own,false),
    d=row({type:'website',target:own.target+'?extra=1'}),e=row({type:'file',target:own.target});
  const mixed=element();mixed.children=[a,b];a.parentElement=mixed;b.parentElement=mixed;
  const rows=[a,b,c,d,e],single=element();single.children=[d];d.parentElement=single;
  a.style.setProperty('display','flex','');
  let callback,disconnected=false;
  const context=vm.createContext({URL,document:{body:{},querySelectorAll:()=>rows},queueMicrotask:fn=>fn(),
    MutationObserver:class{constructor(fn){callback=fn;}observe(){}disconnect(){disconnected=true;}}});
  const install=vm.runInContext('('+readFileSync(root+'preview_filter.js','utf8')+')',context);
  const state=install(origin);
  assert.equal(a.style.getPropertyValue('display'),'none');
  for(const node of [b,c,d,e,mixed])assert.equal(node.style.getPropertyValue('display'),'');
  a.__reactFiber$test.memoizedProps.resource={type:'website',target:'https://ordinary.example'};
  callback();assert.equal(a.style.getPropertyValue('display'),'flex');
  d.__reactFiber$test.memoizedProps.resource=own;callback();
  assert.equal(single.style.getPropertyValue('display'),'none');
  state.dispose();assert.equal(d.style.getPropertyValue('display'),'');
  assert.equal(single.style.getPropertyValue('display'),'');assert.equal(disconnected,true);
});


test('late link result after Back cannot replace return status',()=>{
  const f=clickFixture({canBack:()=>true,capture(){}});f.click();const link=f.calls.at(-1);
  f.listeners.get('mousedown')({type:'mousedown',button:3,preventDefault(){},stopImmediatePropagation(){}});
  const back=f.calls.at(-1),banner=f.state.banner;
  f.state.settle(f.url,'timeout',link.requestId);assert.equal(f.state.banner,banner);
  f.state.settleBack('source_restored',back.requestId);assert.equal(f.state.banner,null);
  f.state.settle(f.url,'failed',link.requestId);assert.equal(f.state.banner,null);
});

test('same URL retries and newer links ignore stale replies',()=>{
  const f=clickFixture();f.click();const first=f.calls.at(-1);f.click();const second=f.calls.at(-1);
  f.state.settle(f.url,'failed',first.requestId);assert.equal(f.state.lastOutcome,'pending');
  f.state.settle(f.url,'navigated',second.requestId);assert.equal(f.state.banner,null);
  f.state.settle(f.url,'timeout',second.requestId);assert.equal(f.state.lastOutcome,'navigated');
  f.click();f.state.settleBack('back_failed','1');assert.equal(f.state.lastOutcome,'pending');
  f.state.settle(f.url,'quote_not_found',f.calls.at(-1).requestId);
  assert.ok(f.elements.some(e=>e.textContent?.includes('quote_not_found')));
});

test('Back before the destination is ready waits for this link and runs once',()=>{
  let ready=false;
  const f=clickFixture({canBack:()=>ready,capture:()=>({})});
  f.click();const open=f.calls[0];
  let prevented=0;
  for(const type of ['pointerdown','mousedown','pointerup','mouseup','auxclick']) {
    f.listeners.get(type)({type,button:3,preventDefault(){prevented++;},stopImmediatePropagation(){}});
  }
  assert.equal(prevented,5);
  assert.equal(f.calls.length,1);
  ready=true;
  f.state.settle(f.url,'quote_highlighted',open.requestId);
  assert.equal(f.calls.length,2);
  assert.equal(f.calls[1].url,'fragment-links:back');
  f.state.settle(f.url,'navigated',open.requestId);
  assert.equal(f.calls.length,2);
});
