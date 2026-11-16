import fs from 'node:fs/promises';

// This is a stdio helper, not an arbitrary-evaluation HTTP service.
const input = JSON.parse(await new Promise((resolve,reject)=>{
  let data=''; process.stdin.setEncoding('utf8');
  process.stdin.on('data',chunk=>{data+=chunk;if(data.length>100000)reject(new Error('Request too large'));});
  process.stdin.on('end',()=>resolve(data)); process.stdin.on('error',reject);
}));
input.target = input.target && typeof input.target==='object' ? {...input.target, deadline:Date.now()+40000} : input.target;
if(!['status','history','navigate','back','close-return-tab'].includes(input.command)) throw new Error('Unsupported request');
const raw=(await fs.readFile(input.port_file,'utf8')).split(/\r?\n/)[0];
if(!/^\d+$/.test(raw)||Number(raw)<1||Number(raw)>65535)throw new Error('Invalid CDP port');
const origin=`http://127.0.0.1:${Number(raw)}`;
const response=await fetch(origin+'/json/list',{signal:AbortSignal.timeout(2500),redirect:'error'});
if(!response.ok)throw new Error('CDP discovery failed');
const allTargets=await response.json();
if(input.command==='close-return-tab'){
  if(typeof input.target!=='string'||!/^http:\/\/127\.0\.0\.1:\d+\/r\/[a-f0-9]{32}$/.test(input.target))
    throw new Error('Only an exact local return-link tab can be closed');
  const matches=allTargets.filter(t=>t.type==='page'&&t.url===input.target);
  for(const target of matches){
    if(!/^[A-Fa-f0-9]{16,64}$/.test(target.id))throw new Error('Unexpected target ID');
    const closed=await fetch(origin+'/json/close/'+target.id,{signal:AbortSignal.timeout(2500),redirect:'error'});
    if(!closed.ok)throw new Error('Return tab did not close');
  }
  console.log(JSON.stringify({status:'return_tab_close_requested',count:matches.length}));
  process.exit(0);
}
const targets=allTargets.filter(t=>t.type==='page'&&t.url==='app://-/index.html');
if(targets.length!==1)throw new Error('Expected one main Codex renderer');
const address=new URL(targets[0].webSocketDebuggerUrl);
if(address.protocol!=='ws:'||address.hostname!=='127.0.0.1'||address.port!==String(Number(raw))
   ||!address.pathname.startsWith('/devtools/page/'))throw new Error('Unexpected CDP address');
const ws=new WebSocket(address);
await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});setTimeout(()=>reject(new Error('CDP connection timeout')),2500).unref();});
let seq=0;const pending=new Map();
ws.addEventListener('message',e=>{const data=JSON.parse(e.data),p=pending.get(data.id);if(!p)return;clearTimeout(p.timer);pending.delete(data.id);data.error?p.reject(new Error(data.error.message)):p.resolve(data.result);});
function send(method,params){return new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP request timed out'));},45000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});}
try{
  const renderer=await fs.readFile(new URL('renderer.js',import.meta.url),'utf8');
  const adapter=await fs.readFile(new URL('cdp_renderer.js',import.meta.url),'utf8');
  const history=await fs.readFile(new URL('return_history.js',import.meta.url),'utf8');
  const expression=`${renderer}\n${history}\n${adapter}\nfragmentCdp(${JSON.stringify(input.command)},${JSON.stringify(input.target)})`;
  const result=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails)throw new Error(result.exceptionDetails.text+': '+(result.exceptionDetails.exception?.description??''));
  console.log(JSON.stringify(result.result.value));
}catch(error){console.log(JSON.stringify({status:'bridge_unavailable',reason:String(error)}));}
finally{ws.close();}
