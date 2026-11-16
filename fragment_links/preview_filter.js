/* Presentation only: never remove resources, edit transcripts, or invoke links. */
function installFragmentPreviewFilter(origin) {
  const key=Symbol.for('codex.fragment-links.previews.v1');
  globalThis[key]?.dispose();
  const hidden=new Map();
  const rowSelector='[class~="group/resource-card"]';
  function own(resource) {
    if(resource?.type!=='website'||typeof resource.target!=='string')return false;
    try {
      const url=new URL(resource.target);
      return url.origin===origin&&!url.username&&!url.password&&!url.search&&!url.hash
        &&/^\/r\/[a-f0-9]{32}$/.test(url.pathname);
    } catch{return false;}
  }
  function resourceOf(row) {
    const key=Object.keys(row).find(k=>k.startsWith('__reactFiber$'));
    for(let fiber=row[key],n=0;fiber&&n<8;fiber=fiber.return,n++) {
      const resource=fiber.memoizedProps?.resource;
      if(resource)return resource;
    }
    return null;
  }
  function restore(element) {
    const previous=hidden.get(element);if(!previous)return;
    if(element.style.getPropertyValue('display')==='none'&&element.style.getPropertyPriority('display')==='important') {
      if(previous.value)element.style.setProperty('display',previous.value,previous.priority);
      else element.style.removeProperty('display');
    }
    hidden.delete(element);
  }
  function hide(element) {
    if(!hidden.has(element))hidden.set(element,{value:element.style.getPropertyValue('display'),
                                               priority:element.style.getPropertyPriority('display')});
    element.style.setProperty('display','none','important');
  }
  function refresh() {
    const rows=[...document.querySelectorAll(rowSelector)],wanted=new Set(),groups=new Set();
    for(const row of rows) {
      // Inline answer cards only; summary/sidebar resources remain available.
      if(!row.closest('[data-response-annotation-conversation]')||!own(resourceOf(row)))continue;
      wanted.add(row);if(row.parentElement)groups.add(row.parentElement);
    }
    for(const group of groups) {
      const children=[...group.children];
      if(children.length&&children.every(child=>child.matches(rowSelector)&&wanted.has(child)))wanted.add(group);
    }
    for(const element of [...hidden.keys()])if(!wanted.has(element))restore(element);
    for(const element of wanted)hide(element);
  }
  let queued=false,disposed=false;
  const observer=new MutationObserver(()=>{
    if(queued||disposed)return;queued=true;
    queueMicrotask(()=>{queued=false;if(!disposed)refresh();});
  });
  observer.observe(document.body,{childList:true,subtree:true,characterData:true});
  const state={refresh,get hiddenCount(){return hidden.size;},dispose(){
    disposed=true;observer.disconnect();for(const element of [...hidden.keys()])restore(element);
    if(globalThis[key]===state)delete globalThis[key];
  }};
  globalThis[key]=state;refresh();return state;
}
