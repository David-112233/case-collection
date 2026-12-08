/* Read-only inventory. Paths identify this subject DOM; GT selectors are never used.
 * Visibility means a rendered box, not proof of unoccluded painted content. */
() => {
  const norm = s => s.replace(/\s+/gu, ' ').trim();
  const all = [document.body, ...document.body.querySelectorAll('*')];
  const ids = new Map(all.map((el, i) => [el, `m${String(i).padStart(5,'0')}`]));
  const path = el => {
    const parts=[];
    for (let a=el; a && a!==document.documentElement; a=a.parentElement) {
      const siblings=[...a.parentElement.children].filter(b=>b.tagName===a.tagName);
      parts.unshift(`${a.tagName.toLowerCase()}:nth-of-type(${siblings.indexOf(a)+1})`);
    }
    return 'html > '+parts.join(' > ');
  };
  const box = r => ({x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height});
  const rendered = el => {
    const r=el.getBoundingClientRect();
    for(let a=el;a;a=a.parentElement){const s=getComputedStyle(a);if(s.display==='none'||s.visibility==='hidden'||Number(s.opacity)===0)return false;}
    return r.width>0 && r.height>0;
  };
  const visibleText = el => {
    if(el instanceof HTMLSelectElement) return el.selectedOptions[0]?.textContent||'';
    if(el instanceof HTMLInputElement) return el.value || el.placeholder || '';
    if(el instanceof HTMLOptionElement)return el.textContent||'';
    return [...el.childNodes].map(n=>n.nodeType===Node.TEXT_NODE?n.textContent:n.nodeType===Node.ELEMENT_NODE&&(rendered(n)||getComputedStyle(n).display==='contents')?visibleText(n):'').join(' ');
  };
  const out=[];
  for(const el of all){
    const nativeOption=el instanceof HTMLOptionElement;
    if(!rendered(el)&&!nativeOption&&getComputedStyle(el).display!=='contents')continue;
    const s=getComputedStyle(el), id=ids.get(el), selector=path(el);
    const base={candidate_id:id,kind:'element',selector,tag:el.tagName.toLowerCase(),
      parent_id:ids.get(el.parentElement)||null,child_ids:[...el.children].map(c=>ids.get(c)),
      document_order:all.indexOf(el),text_normalized:norm(visibleText(el)),text_raw:visibleText(el),
      attributes:Object.fromEntries(['role','aria-label','title','type','alt','placeholder','href'].filter(k=>el.hasAttribute(k)).map(k=>[k,el.getAttribute(k)])),
      box_document:box(el.getBoundingClientRect()),rendered:rendered(el),native_option:nativeOption,
      display:s.display,background_image:s.backgroundImage,has_direct_text:[...el.childNodes].some(n=>n.nodeType===Node.TEXT_NODE&&norm(n.textContent)),
      control_type:el instanceof HTMLSelectElement?'native_select':el instanceof HTMLInputElement?'input':el instanceof HTMLButtonElement?'button':null};
    out.push(base);
    if(!nativeOption&&rendered(el)){
      if(el instanceof HTMLSelectElement)out.push({...base,candidate_id:id+':selected_text',kind:'selected_text',owner_id:id});
      else if(el instanceof HTMLInputElement && el.placeholder)out.push({...base,candidate_id:id+':placeholder',kind:'placeholder',owner_id:id,text_raw:el.placeholder,text_normalized:norm(el.placeholder)});
      else [...el.childNodes].forEach((node,index)=>{
        if(node.nodeType!==Node.TEXT_NODE||!norm(node.textContent))return;
        const range=document.createRange();range.selectNodeContents(node);const b=box(range.getBoundingClientRect());
        if(!b.width||!b.height)return;
        out.push({...base,candidate_id:id+':text:'+index,kind:'text_run',owner_id:id,text_node_index:index,text_raw:node.textContent,text_normalized:norm(node.textContent),box_document:b});
        // Explicit glyph/lexical projection, never sentence-based Evidence splitting.
        const spans=[]; let current=null;
        for(const seg of new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(node.textContent)){
          const type=/[\p{Extended_Pictographic}\u2630]/u.test(seg.segment)?'glyph':'lexical';
          if(!current||current.type!==type){current={type,start:seg.index,end:seg.index+seg.segment.length};spans.push(current);}else current.end=seg.index+seg.segment.length;
        }
        for(const span of spans){
          let start=span.start,end=span.end;
          while(start<end&&/\s/u.test(node.textContent[start]))start++;
          while(end>start&&/\s/u.test(node.textContent[end-1]))end--;
          if(start===end)continue;
          range.setStart(node,start);range.setEnd(node,end);
          out.push({...base,candidate_id:id+`:segment:${index}:${start}:${end}`,kind:'text_segment',owner_id:id,text_node_index:index,start_utf16:start,end_utf16:end,segment_class:span.type,text_raw:node.textContent.slice(start,end),text_normalized:norm(node.textContent.slice(start,end)),box_document:box(range.getBoundingClientRect())});
        }
      });
    }
  }
  return {contract_version:'candidate-inventory/1.0',candidates:out,document:{width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight},viewport:{width:innerWidth,height:innerHeight},limitations:['No shadow-root or iframe traversal','Visibility does not certify occlusion','CSS generated text remains a Judge route'],truncated:false};
}
