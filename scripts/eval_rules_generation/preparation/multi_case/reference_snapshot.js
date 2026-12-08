/* Preparation-only GT snapshot. Selectors come from an explicit reference manifest.
 * No sentence splitting, expected-value filtering, model assignment or scoring.
 */
async (specs) => {
  await document.fonts.ready;
  const animations = document.getAnimations();
  for (const a of animations) { if(a.timeline===document.timeline) { a.pause(); a.currentTime = 0; } }
  window.scrollTo(0, 0);
  if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();
  const elements = [document.documentElement, document.body, ...document.body.querySelectorAll('*')];
  const documentOrder=new Map();
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_ALL);
  documentOrder.set(document.body,0);
  let walked; while((walked=walker.nextNode())) documentOrder.set(walked,documentOrder.size);
  const ids = new Map(elements.map((el, i) => [el, `e${String(i).padStart(5, '0')}`]));
  const features = [], byId = new Map(), runs = new Map(), projections = new Map();
  const round = n => Math.round(n * 10000) / 10000;
  const rect = r => ({x:round(r.x + scrollX), y:round(r.y + scrollY),
    width:round(r.width), height:round(r.height)});
  const norm = t => t.normalize('NFKC').replace(/\s+/gu, ' ').trim();
  const intersects = b => b.x+b.width>0 && b.y+b.height>0 && b.x<innerWidth && b.y<innerHeight;
  const styleNames = ['display','visibility','opacity','position','fontFamily','fontSize',
    'fontWeight','lineHeight','color','backgroundColor','backgroundImage','borderTopWidth',
    'borderRightWidth','borderBottomWidth','borderLeftWidth','borderTopColor','borderRightColor',
    'borderBottomColor','borderLeftColor','borderTopStyle','borderRightStyle','borderBottomStyle',
    'borderLeftStyle','borderRadius','paddingTop','paddingRight','paddingBottom','paddingLeft',
    'marginTop','marginBottom','gap','justifyContent','alignItems','gridTemplateColumns',
    'gridTemplateRows','overflowX','overflowY','textOverflow','whiteSpace','boxShadow','outlineColor','outlineWidth'];
  const style = (el,pseudo=null) => {
    const cs = getComputedStyle(el,pseudo); return Object.fromEntries(styleNames.map(k=>[k,cs[k]]));
  };
  const painted = (el,b) => {
    if (!b.width || !b.height || el.closest('option,optgroup')) return false;
    for(let p=el; p; p=p.parentElement) {
      const c=getComputedStyle(p);
      if(c.display==='none' || c.visibility!=='visible' || Number(c.opacity)===0) return false;
    }
    return true;
  };
  const path = el => {
    if(el===document.documentElement) return 'html';
    const parts=[];
    for(let p=el;p && p!==document.documentElement;p=p.parentElement) {
      const siblings=[...p.parentElement.children].filter(x=>x.tagName===p.tagName);
      parts.unshift(`${p.tagName.toLowerCase()}:nth-of-type(${siblings.indexOf(p)+1})`);
    }
    return 'html > '+parts.join(' > ');
  };
  const add = f => {features.push(f); byId.set(f.ref,f); return f.ref;};
  for (const el of elements) {
    const b=rect(el.getBoundingClientRect()), rendered=painted(el,b);
    const attrs=Object.fromEntries(['role','aria-label','aria-labelledby','aria-describedby','title',
      'type','placeholder','alt','href','name'].filter(k=>el.hasAttribute(k)).map(k=>[k,el.getAttribute(k)]));
    const raw=el instanceof HTMLSelectElement ? el.selectedOptions[0]?.textContent||'' :
      el instanceof HTMLOptionElement ? el.textContent||'' : el.innerText||'';
    const f={ref:ids.get(el),kind:'element',owner_ref:null,parent_ref:ids.get(el.parentElement)||null,
      child_refs:[...el.children].map(c=>ids.get(c)),gt_selector:path(el),tag:el.tagName.toLowerCase(),
      text_raw:raw,text_normalized:norm(raw),dom_inner_text:el.innerText||'',
      document_order:documentOrder.get(el),attributes:attrs,box_document:b,
      rendered,in_viewport:rendered && intersects(b),
      computed_style:style(el),pseudo:{before: {content:getComputedStyle(el,'::before').content},
        after:{content:getComputedStyle(el,'::after').content}},
      native_option:el instanceof HTMLOptionElement,
      state:{selected:el instanceof HTMLOptionElement?el.selected:null,
        value:el instanceof HTMLSelectElement||el instanceof HTMLInputElement||el instanceof HTMLOptionElement?el.value:null,
        selected_index:el instanceof HTMLSelectElement?el.selectedIndex:null,
        disabled:'disabled' in el?el.disabled:null},
      asset:el instanceof HTMLImageElement?{source_kind:el.getAttribute('src')?.startsWith('data:')?'data_uri':'other',
        complete:el.complete,natural_width:el.naturalWidth,natural_height:el.naturalHeight}:null};
    add(f);
    const rr=[];
    for(const [i,node] of [...el.childNodes].entries()) {
      if(node.nodeType!==Node.TEXT_NODE || !node.textContent.trim() || el.closest('option,optgroup')) continue;
      const range=document.createRange(); range.selectNodeContents(node);
      const tb=rect(range.getBoundingClientRect()), tr=painted(el,tb);
      const ref=add({...f,ref:`${f.ref}:text:${i}`,kind:'text_run',owner_ref:f.ref,parent_ref:f.ref,
        child_refs:[],text_raw:node.textContent,text_normalized:norm(node.textContent),box_document:tb,
        rendered:tr,in_viewport:tr&&intersects(tb),document_order:documentOrder.get(node),
        text_node_index:i,asset:null});
      rr.push(ref);
    }
    runs.set(el,rr);
    for(const mode of ['selected_text','placeholder']) {
      if(mode==='selected_text' && !(el instanceof HTMLSelectElement)) continue;
      if(mode==='placeholder' && !(el instanceof HTMLInputElement && el.placeholder)) continue;
      const text=mode==='selected_text'?el.selectedOptions[0]?.textContent||'':el.placeholder;
      const ref=add({...f,ref:`${f.ref}:${mode}`,kind:mode,owner_ref:f.ref,parent_ref:f.ref,
        child_refs:[],text_raw:text,text_normalized:norm(text),
        computed_style:style(el,mode==='placeholder'?'::placeholder':null),
        document_order:documentOrder.get(el)+0.1,
        geometry_basis:'control box; glyph bounds NOT_MEASURED',asset:null});
      projections.set(`${f.ref}:${mode}`,ref);
    }
  }
  // Some browsers expose every native option in an ancestor's innerText even
  // when the popup is closed. Keep that raw DOM observation, but use actual
  // rendered runs/closed labels for cross-page text identity hints.
  for(const el of elements) {
    const f=byId.get(ids.get(el)); if(!f.rendered) continue;
    const contributors=features.filter(x=>x.rendered&&['text_run','selected_text','placeholder'].includes(x.kind)
      &&el.contains(elements.find(e=>ids.get(e)===x.owner_ref)))
      .sort((a,b)=>a.document_order-b.document_order);
    f.text_raw=contributors.map(x=>x.text_raw.trim()).join(' ');
    f.text_normalized=norm(f.text_raw);
    f.text_hint_basis='rendered text runs and closed control projections; hidden option labels excluded';
  }
  function segment(el,wanted) {
    const pieces=[];
    for(const [i,node] of [...el.childNodes].entries()) {
      if(node.nodeType!==Node.TEXT_NODE) continue;
      for(let start=node.textContent.indexOf(wanted);start>=0;start=node.textContent.indexOf(wanted,start+1))
        pieces.push({node,i,start});
    }
    if(pieces.length!==1) throw Error(`segment must be unique (${pieces.length}): ${wanted}`);
    const {node,i,start}=pieces[0], end=start+wanted.length;
    const base=byId.get(ids.get(el)), ref=`${base.ref}:segment:${i}:${start}:${end}`;
    if(!byId.has(ref)) {
      const range=document.createRange();range.setStart(node,start);range.setEnd(node,end);
      const b=rect(range.getBoundingClientRect());
      add({...base,ref,kind:'text_segment',owner_ref:base.ref,parent_ref:base.ref,child_refs:[],
        text_raw:wanted,text_normalized:norm(wanted),box_document:b,asset:null,
        rendered:painted(el,b),in_viewport:painted(el,b)&&intersects(b),
        document_order:documentOrder.get(node)+start/Math.max(1,node.textContent.length),
        segment:{text_node_index:i,start_utf16:start,end_utf16:end,source_text:node.textContent}});
    }
    return ref;
  }
  function get(part,root=document) {
    const found=[...root.querySelectorAll(part.selector)];
    if(part.unique && found.length!==1) throw Error(`selector must be unique (${found.length}): ${part.selector}`);
    const refs=[];
    for(const el of found) {
      if(part.projection==='text_runs') {
        for(const f of features) if(f.kind==='text_run'&&f.rendered&&el.contains(elements.find(x=>ids.get(x)===f.owner_ref))) refs.push(f.ref);
      } else if(part.projection==='selected_text'||part.projection==='placeholder') {
        const ref=projections.get(`${ids.get(el)}:${part.projection}`);
        if(!ref) throw Error(`projection missing: ${part.selector}/${part.projection}`);
        refs.push(ref);
      } else if(part.segment_text) refs.push(segment(el,part.segment_text));
      else refs.push(ids.get(el));
    }
    return refs;
  }
  const bindings={}, errors=[];
  for(const [key,spec] of Object.entries(specs)) {
    try {
      let members=[];
      if(spec.kind==='per_parent') {
        const parents=bindings[spec.parent_target];
        if(!parents || parents.status!=='BOUND') throw Error('parent target not bound');
        for(const member of parents.members) {
          const parent=elements.find(x=>ids.get(x)===member.ref);
          const refs=get({...spec,unique:true},parent);
          members.push({ref:refs[0],parent_member_ref:member.ref});
        }
      } else if(spec.kind==='inventory') {
        const scope=document.querySelectorAll(spec.selector);
        if(scope.length!==1) throw Error('inventory scope must be unique');
        members=features.filter(f=>f.rendered&&['text_run','selected_text','placeholder'].includes(f.kind)
          &&scope[0].contains(elements.find(x=>ids.get(x)===f.owner_ref))).map(f=>({ref:f.ref}));
      } else {
        const refs=(spec.parts||[spec]).flatMap(p=>get({...p,unique:spec.kind==='single'||p.unique}));
        members=refs.map(ref=>({ref}));
      }
      if(!members.length) throw Error('empty target group');
      const duplicate=members.map(m=>m.ref).filter((x,i,a)=>a.indexOf(x)!==i);
      if(duplicate.length) throw Error('duplicate reference members: '+duplicate.join(','));
      if(spec.kind==='single' && members.length!==1) throw Error('single target has multiple references');
      if(spec.expected_count!==undefined && members.length!==spec.expected_count)
        errors.push({target:key,reason:'GT_BINDING_COUNT_MISMATCH',observed:members.length,expected:spec.expected_count});
      bindings[key]={status:'BOUND',members:members.map((m,i)=>({...m,observed_index:i})),
        enumeration:spec.kind==='union'?'declared semantic parts; DOM order within each part':'DOM enumeration; not expected order',
        observed_count:members.length};
    } catch(e) {
      bindings[key]={status:'UNRESOLVED',members:[],reason:String(e)};
      errors.push({target:key,reason:'GT_BINDING_FAIL',detail:String(e)});
    }
  }
  return {features,bindings,errors,
    state:{name:'static_initial_no_hover_no_focus',scroll:{x:scrollX,y:scrollY},
      active_tag:document.activeElement?.tagName.toLowerCase(),selected_indices:[...document.querySelectorAll('select')].map(x=>x.selectedIndex),
      animation_count:animations.length,animations_paused_at_zero:true,fonts_status:document.fonts.status},
    document:{width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,
      root_font_px:parseFloat(getComputedStyle(document.documentElement).fontSize),
      viewport:{width:innerWidth,height:innerHeight},dpr:devicePixelRatio}};
}
