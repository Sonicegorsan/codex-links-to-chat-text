import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const [portFile,origin]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin))throw new Error('Loopback resolver required');
const binding='__codexFragmentReturnLinkV1';
const source=(await fs.readFile(new URL('preview_filter.js',import.meta.url),'utf8'))+'\n'+
  (await fs.readFile(new URL('return_history.js',import.meta.url),'utf8'))+'\n'+
  (await fs.readFile(new URL('click_handler.js',import.meta.url),'utf8'));
const {spawn}=await import('node:child_process');
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let stopping=false,current;
// The owning Python resolver keeps stdin open. Its exit ends this child too.
process.stdin.resume();process.stdin.on('end',()=>{stopping=true;current?.close();process.exit(0);});
while(!stopping){
  let ws,heartbeat;
  const pending=new Map();let seq=0;
  try{
    const port=(await fs.readFile(portFile,'utf8')).split(/\r?\n/)[0];
    if(!/^\d+$/.test(port)||Number(port)<1||Number(port)>65535)throw new Error('Invalid CDP port');
    const response=await fetch(`http://127.0.0.1:${Number(port)}/json/list`,{signal:AbortSignal.timeout(2500),redirect:'error'});
    const targets=(await response.json()).filter(t=>t.type==='page'&&t.url==='app://-/index.html');
    if(targets.length!==1)throw new Error('Main renderer unavailable');
    const address=new URL(targets[0].webSocketDebuggerUrl);
    if(address.protocol!=='ws:'||address.hostname!=='127.0.0.1'||address.port!==String(Number(port))
       ||!address.pathname.startsWith('/devtools/page/'))throw new Error('Unexpected CDP address');
    ws=new WebSocket(address);current=ws;
    await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});setTimeout(()=>reject(new Error('CDP timeout')),3000).unref();});
    const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;
      const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP request timeout'));},5000);
      pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    let queue=Promise.resolve(),mainContext=null;const contexts=new Map();
    ws.addEventListener('message',event=>{
      const data=JSON.parse(event.data),p=pending.get(data.id);
      if(p){clearTimeout(p.timer);pending.delete(data.id);data.error?p.reject(new Error(data.error.message)):p.resolve(data.result);return;}
      if(data.method==='Runtime.executionContextsCleared'){ws.close();return;}
      if(data.method==='Runtime.executionContextCreated'){contexts.set(data.params.context.id,data.params.context);return;}
      if(data.method!=='Runtime.bindingCalled'||data.params.name!==binding||data.params.executionContextId!==mainContext)return;
      let message;try{message=JSON.parse(data.params.payload);}catch{return;}
      if(!message||typeof message!=='object'||typeof message.requestId!=='string'||!/^\d{1,16}$/.test(message.requestId))return;
      const {url,requestId}=message;
      if(url==='fragment-links:back') {
        queue=queue.catch(()=>{}).then(async()=>{
          const result=await new Promise(resolve=>{
            const child=spawn(process.execPath,[fileURLToPath(new URL('cdp.mjs',import.meta.url))],{windowsHide:true,stdio:['pipe','pipe','ignore']});
            let output='';child.stdout.setEncoding('utf8');child.stdout.on('data',x=>output+=x);
            const timer=setTimeout(()=>child.kill(),55000);
            child.on('error',()=>resolve({status:'back_failed'}));
            child.on('close',()=>{clearTimeout(timer);try{resolve(JSON.parse(output));}catch{resolve({status:'back_failed'});}});
            child.stdin.end(JSON.stringify({command:'back',port_file:portFile}));
          });
          await send('Runtime.evaluate',{contextId:mainContext,expression:`(()=>{const s=globalThis[Symbol.for('codex.fragment-links.clicks.v1')];s?.settleBack?.(${JSON.stringify(result.status)},${JSON.stringify(requestId)});})()`});
        }).catch(()=>{});return;
      }
      if(typeof url!=='string'||!url.startsWith(origin+'/r/')||!/^[a-f0-9]{32}$/.test(url.slice((origin+'/r/').length)))return;
      queue=queue.catch(()=>{}).then(async()=>{
        let outcome='failed';
        try{const r=await fetch(url,{headers:{'X-Codex-Fragment-Inline':'1'},signal:AbortSignal.timeout(60000),redirect:'error'});await r.text();const status=r.headers.get('X-Codex-Fragment-Status');outcome=status&&/^[a-z_]{1,64}$/.test(status)?status:(r.ok?'navigated':'failed');}catch{}
        await send('Runtime.evaluate',{contextId:mainContext,expression:`(()=>{const s=globalThis[Symbol.for('codex.fragment-links.clicks.v1')];if(s?.settle)s.settle(${JSON.stringify(url)},${JSON.stringify(outcome)},${JSON.stringify(requestId)});})()`});
      }).catch(()=>{});
    });
    await send('Runtime.enable');
    const tree=await send('Page.getFrameTree'),frame=tree.frameTree.frame.id;
    mainContext=[...contexts.values()].find(c=>c.auxData?.isDefault&&c.auxData?.frameId===frame)?.id;
    if(mainContext==null)throw new Error('Main execution context unavailable');
    await send('Runtime.addBinding',{name:binding,executionContextId:mainContext});
    const installed=await send('Runtime.evaluate',{contextId:mainContext,expression:source+`\ninstallFragmentClicks(${JSON.stringify(binding)},${JSON.stringify(origin)})`,returnByValue:true});
    if(installed.exceptionDetails||!installed.result?.value?.installed)throw new Error('Click handler unavailable');
    heartbeat=setInterval(()=>{send('Runtime.evaluate',{contextId:mainContext,expression:"(()=>{const s=globalThis[Symbol.for('codex.fragment-links.clicks.v1')];if(s){s.deadline=Date.now()+15000;s.previews?.refresh();}})()"}).catch(()=>ws.close());},5000);
    await new Promise(resolve=>{ws.addEventListener('close',resolve,{once:true});ws.addEventListener('error',resolve,{once:true});});
  }catch{}finally{
    clearInterval(heartbeat);
    for(const p of pending.values()){clearTimeout(p.timer);p.reject(new Error('CDP disconnected'));}
    ws?.close();current=null;
  }
  if(!stopping)await sleep(3000);
}
