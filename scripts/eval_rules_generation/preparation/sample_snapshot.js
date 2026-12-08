/* Pure observation of already resolved probes. Never resets state or binds by
 * expected text; a runtime resolver must supply current-page projections. */
(groups) => {
  const styleKeys=['display','visibility','opacity','position','fontFamily','fontSize','fontWeight','lineHeight',
    'color','backgroundColor','backgroundImage','borderRadius','borderTopWidth','borderRightWidth',
    'borderBottomWidth','borderLeftWidth','borderTopColor','borderRightColor','borderBottomColor','borderLeftColor',
    'borderTopStyle','borderRightStyle','borderBottomStyle','borderLeftStyle','outlineWidth','outlineColor',
    'outlineStyle','boxShadow','paddingTop','paddingRight','paddingBottom','paddingLeft','gap',
    'overflowX','overflowY','textOverflow','whiteSpace','transform',
    'letterSpacing','textTransform','textAlign','fontStyle','textShadow','gridTemplateColumns',
    'justifyContent','alignItems','transitionProperty','transitionDuration','transitionDelay','transitionTimingFunction'];
  const style=(el,pseudo=null)=> {
    const c=getComputedStyle(el,pseudo);
    return Object.fromEntries(['content',...styleKeys].map(k=>[k,c[k]]));
  };
  const box=r=>({x:r.x,y:r.y,width:r.width,height:r.height});
  const results={};
  for(const [target,members] of Object.entries(groups)) {
    results[target]=members.map(p=>{
      try {
        const elements=document.querySelectorAll(p.selector);
        if(elements.length!==1) throw Error('resolved probe no longer unique: '+elements.length);
        const el=elements[0],b=box(el.getBoundingClientRect());
        let text=el.innerText||'',tb=null;
        if(el instanceof HTMLOptionElement) text=el.textContent||'';
        if(el instanceof HTMLSelectElement) text=el.selectedOptions[0]?.textContent||'';
        if(p.kind==='placeholder') text=el.getAttribute('placeholder')||'';
        if(p.kind==='selected_text') text=el.selectedOptions?.[0]?.textContent||'';
        if(p.kind==='text_run'||p.kind==='text_segment') {
          const node=el.childNodes[p.text_node_index];
          if(!node || node.nodeType!==Node.TEXT_NODE) throw Error('text-node projection invalid');
          const range=document.createRange();
          if(p.kind==='text_segment') {
            if(p.start_utf16<0||p.end_utf16>node.textContent.length||p.start_utf16>=p.end_utf16) throw Error('text range invalid');
            range.setStart(node,p.start_utf16);range.setEnd(node,p.end_utf16);
            text=node.textContent.slice(p.start_utf16,p.end_utf16);
          } else {range.selectNodeContents(node);text=node.textContent;}
          tb=box(range.getBoundingClientRect());
        }
        const ancestors=[];
        for(let a=el;a;a=a.parentElement){const s=getComputedStyle(a);ancestors.push({tag:a.tagName.toLowerCase(),opacity:s.opacity,display:s.display,visibility:s.visibility,backgroundColor:s.backgroundColor});}
        const actual=tb||b;
        return {candidate_id:p.candidate_id,parent_member_id:p.parent_member_id||null,kind:p.kind,
          status:'CAPTURED',tag:el.tagName.toLowerCase(),text_raw:text,text_normalized:text.replace(/\s+/gu,' ').trim(),
          attributes:Object.fromEntries(['role','aria-label','title','type','alt','placeholder','href'].filter(k=>el.hasAttribute(k)).map(k=>[k,el.getAttribute(k)])),
          box_viewport:actual,box_document:{...actual,x:actual.x+scrollX,y:actual.y+scrollY},owner_box_viewport:b,
          computed_style:style(el,p.kind==='placeholder'?'::placeholder':null),pseudo:{before:style(el,'::before'),after:style(el,'::after')},
          ancestry:ancestors,has_box:actual.width>0&&actual.height>0,
          intersects_viewport:actual.x<innerWidth&&actual.y<innerHeight&&actual.x+actual.width>0&&actual.y+actual.height>0,
          is_native_option:el instanceof HTMLOptionElement,
          geometry_basis:['placeholder','selected_text'].includes(p.kind)?'control bounds; glyph bounds not measured':'element or explicit text range',
          control:{selected_index:el instanceof HTMLSelectElement?el.selectedIndex:null,
            checked:'checked' in el?el.checked:null,
            associated_labels:[...(el.labels||[])].map(label=>({
              association:'native HTML label.control',control_id:label.control?.id||null,
              label_for:label.htmlFor,text_raw:label.innerText||label.textContent||'',
              box_viewport:box(label.getBoundingClientRect()),computed_style:style(label),
              pseudo:{before:style(label,'::before'),after:style(label,'::after')},
              descendants:[...label.querySelectorAll('*')].map(child=>({tag:child.tagName.toLowerCase(),
                text_raw:child.innerText||child.textContent||'',box_viewport:box(child.getBoundingClientRect()),
                computed_style:style(child),pseudo:{before:style(child,'::before'),after:style(child,'::after')}}))
            })),
            selected_text:el instanceof HTMLSelectElement?el.selectedOptions[0]?.textContent||'':null,
            value:'value' in el?el.value:null,selected:el instanceof HTMLOptionElement?el.selected:null,
            disabled:'disabled' in el?el.disabled:null,
            options:el instanceof HTMLSelectElement?[...el.options].map((o,i)=>({actual_index:i,text_raw:o.textContent,value:o.value,selected:o.selected,disabled:o.disabled,hidden:o.hidden})):null}};
      } catch(e) {return {candidate_id:p.candidate_id,status:'UNRESOLVED',reason:'EVAL-PROBE-STALE',detail:String(e)};}
    });
  }
  return {targets:results,state:{scroll:{x:scrollX,y:scrollY},viewport:{width:innerWidth,height:innerHeight},
    dpr:devicePixelRatio,root_font_px:parseFloat(getComputedStyle(document.documentElement).fontSize),
    focus:{tag:document.activeElement?.tagName.toLowerCase(),aria_label:document.activeElement?.getAttribute('aria-label')},
    document:{width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight},
    timestamp_performance_ms:performance.now(),fonts_status:document.fonts.status}};
}
