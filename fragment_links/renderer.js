/* Host adapter only. No network, synthetic messages, input simulation or transcript writes. */
function fragmentRenderer(requireModule) {
  const key = Symbol.for("codex.fragment-links.renderer.v1");
  if (globalThis[key]?.source === fragmentRenderer.toString()) return globalThis[key];
  globalThis[key]?.dispose?.();
  const scopes = new Map();
  function quoteRects(range) {
    return typeof range.getClientRects==='function'?[...range.getClientRects()].filter(r=>r.width>0&&r.height!==0):[];
  }
  function viewport(element) {
    const rect=element.getBoundingClientRect();
    return {top:rect.top+(element.clientTop??0),bottom:rect.top+(element.clientTop??0)+element.clientHeight,
            left:rect.left,right:rect.right};
  }
  function visibleRange(range) {
    let top=0,bottom=innerHeight,left=0,right=innerWidth;
    if(typeof getComputedStyle==='function')for(let e=range.startContainer.parentElement;e;e=e.parentElement) {
      const style=getComputedStyle(e);
      if(/hidden|clip|auto|scroll/.test(style.overflowY)) {
        const box=viewport(e);top=Math.max(top,box.top);bottom=Math.min(bottom,box.bottom);
      }
      if(/hidden|clip|auto|scroll/.test(style.overflowX)) {
        const box=viewport(e);left=Math.max(left,box.left);right=Math.min(right,box.right);
      }
    }
    return quoteRects(range).some(r=>r.bottom>top&&r.top<bottom&&r.right>left&&r.left<right);
  }
  async function alignRange(range) {
    // A pre-wrap div can contain the entire long prompt. Centering that div clips its first line.
    // Scroll the actual quote through each clipping viewport, from the innermost to outermost.
    if(typeof getComputedStyle!=='function')return;
    for(let pass=0;pass<4;pass++) {
      let moved=false;
      for(let e=range.startContainer.parentElement;e;e=e.parentElement) {
        if(e.clientHeight<=0||e.scrollHeight<=e.clientHeight+1||
           !/hidden|auto|scroll/.test(getComputedStyle(e).overflowY))continue;
        const rect=quoteRects(range)[0];if(!rect)continue;
        const box=viewport(e),padding=Math.min(12,e.clientHeight/4);
        if(rect.top<box.top+padding||rect.bottom>box.bottom-padding) {
          const previous=e.scrollTop;
          e.scrollTop+=rect.top-box.top-Math.max(padding,(e.clientHeight-rect.height)/2);
          moved=moved||Math.abs(e.scrollTop-previous)>.5;
        }
      }
      if(typeof requestAnimationFrame==='function')await new Promise(requestAnimationFrame);
      // Two layout passes handle virtualization height corrections after revealItem.
      if(pass>=1&&!moved&&visibleRange(range))break;
    }
  }
  const highlightName='codex-fragment-links-exact';
  let highlightTimer=null,activeHighlight=null;
  function clearHighlight() {
    clearTimeout(highlightTimer);highlightTimer=null;
    if(globalThis.CSS?.highlights?.get(highlightName)===activeHighlight)
      CSS.highlights.delete(highlightName);
    activeHighlight=null;
  }
  function markRange(range) {
    clearHighlight();
    if(!globalThis.CSS?.highlights||typeof globalThis.Highlight!=='function')return false;
    const document=range.startContainer.ownerDocument??range.startContainer.parentElement.ownerDocument;
    let style=document.getElementById('codex-fragment-links-highlight-style');
    if(!style) {
      style=document.createElement('style');style.id='codex-fragment-links-highlight-style';
      style.textContent='::highlight('+highlightName+'){background-color:#93701e;color:#fff;}';
      document.head.append(style);
    }
    activeHighlight=new Highlight(range);
    CSS.highlights.set(highlightName,activeHighlight);
    highlightTimer=setTimeout(clearHighlight,2200);
    return CSS.highlights.get(highlightName)===activeHighlight;
  }
  const api = {
    version: "0.5.1",
    source: fragmentRenderer.toString(),
    dispose:clearHighlight,
    alignRange,visibleRange,
    has(thread) { return (scopes.get(thread)?.size ?? 0) > 0; },
    register(scope, thread, controller) {
      const entry = {scope, controller};
      const entries = scopes.get(thread) ?? new Set();
      entries.add(entry); scopes.set(thread, entries);
      return () => { entries.delete(entry); if (!entries.size) scopes.delete(thread); };
    },
    async navigate(target) {
      const {thread_id: thread, message_id: message, quote, occurrence} = target;
      if (!/^[0-9a-f-]{36}$/.test(thread) || !/^(?:msg_[A-Za-z0-9_-]{1,160}|item-[1-9][0-9]{0,15}|[0-9a-f-]{36})$/.test(message)
          || typeof quote !== "string" || !quote.trim() || quote.length > 16000
          || (occurrence != null && (!Number.isInteger(occurrence) || occurrence < 1))) {
        return {status: "invalid_target"};
      }
      const entries = [...(scopes.get(thread) ?? [])];
      if (entries.length !== 1) return {status: entries.length ? "ambiguous_scope" : "chat_not_mounted"};
      const {scope, controller} = entries[0];
      const selectors = requireModule("GCrV");
      const native = requireModule("bhRo");
      const text = requireModule("m5Sp");
      const markdownSelector = requireModule("ajVv").X;
      const selector = target.role==='user'
        ? '[data-content-search-unit-key="'+target.turn_id+':'+message+'"]'
        : selectors.ut(thread, message);
      const controls = "[data-code-block-controls]";
      const getRoot = () => {
        const element=document.querySelector(selector);
        return target.role==='user'?element?.querySelector('[data-search-result-target]')??element
          :element?.querySelector(markdownSelector)??null;
      };
      if(target.role==='user')await controller.revealItem({conversationId:thread,itemId:message,turnKey:target.turn_id});
      else await controller.revealResponseTextAnnotation(selector, getRoot);
      const root = getRoot();
      if (!root) return {status: "message_not_rendered", message_id: message};
      const whole = root.ownerDocument.createRange(); whole.selectNodeContents(root);
      const rendered = text.xQ(whole, controls);
      const matches = [];
      for (let p = 0; (p = rendered.indexOf(quote, p)) >= 0; p += 1) matches.push(p);
      if (!matches.length) return {status: "quote_not_found", message_id: message};
      if (occurrence == null && matches.length !== 1) return {status: "ambiguous_quote", occurrences: matches.length};
      const index = (occurrence ?? 1) - 1;
      if (index >= matches.length) return {status: "occurrence_out_of_range", occurrences: matches.length};
      // JS string indices are UTF-16. Native contentOffsets exclude code-block controls.
      const offsets = {startOffset: matches[index], endOffset: matches[index] + quote.length};
      const source = {messageId: message, ...offsets,
        ...(root.querySelector(controls) ? {contentOffsets: offsets} : {})};
      const range = selectors.k3(root, source, {contentOffsets: source.contentOffsets, quote, exact: true});
      if (!range || text.xQ(range, controls) !== quote) return {status: "range_mismatch"};
      const element = range.startContainer.parentElement;
      if(target.role==='user') {
        element.tabIndex=-1; element.focus({preventScroll:true});
      } else await native.A(scope, thread, {text: quote, source});
      await alignRange(range);
      // Keep the native reveal/focus, replacing its block-wide pulse with one exact Range.
      for(const animation of root.getAnimations({subtree:true}))
        if(animation.id==='response-annotation-pulse')animation.cancel();
      const highlighted=markRange(range);
      const focused = document.activeElement === element;
      let visible=visibleRange(range);
      // Native smooth scrolling can still be moving after alignRange's layout passes.
      // Observe that same range without scrolling again or reverting the user's navigation.
      for(let attempt=0;highlighted&&!visible&&attempt<8;attempt++) {
        await new Promise(resolve=>setTimeout(resolve,75));
        if(getRoot()!==root||range.startContainer.isConnected===false)break;
        visible=visibleRange(range);
      }
      // The side panel can retain keyboard focus while the transcript shows the exact range.
      return {status: highlighted && visible ? "navigated" : "navigation_unconfirmed",
        message_id: message, quote, source, focused, highlighted, visible,highlight_mode:'exact_range'};
    }
  };
  globalThis[key] = api;
  return api;
}

