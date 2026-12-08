"""Conservative, opt-in facts over certified subject projections.

This module does not resolve identities, infer requirements, or assign severity.
Rendered text and platform fonts are observations, not full visibility proofs.
New-tab checks use real clicks in isolated contexts after static collection.
"""
from __future__ import annotations
import json
import re
import time


TEXT_FACTS = r'''p => {
 const matches=document.querySelectorAll(p.selector);
 if(matches.length!==1) return {status:'UNRESOLVED',reason:'PROJECTION_NOT_UNIQUE'};
 const el=matches[0],s=getComputedStyle(el),range=document.createRange();
 let raw=el.textContent||'',rendered=el.innerText;
 if(p.kind==='text_run'||p.kind==='text_segment') {
  const node=el.childNodes[p.text_node_index];
  if(!node||node.nodeType!==Node.TEXT_NODE)return {status:'UNRESOLVED',reason:'TEXT_NODE_STALE'};
  const start=p.kind==='text_segment'?p.start_utf16:0,end=p.kind==='text_segment'?p.end_utf16:node.length;
  if(start<0||end>node.length||end<=start)return {status:'UNRESOLVED',reason:'TEXT_RANGE_STALE'};
  range.setStart(node,start);range.setEnd(node,end);raw=node.data.slice(start,end);
  rendered=null; // innerText cannot certify a particular text-node subrange.
 } else range.selectNodeContents(el);
 const ancestry=[];
 for(let a=el;a;a=a.parentElement){const c=getComputedStyle(a);ancestry.push({tag:a.tagName,
  display:c.display,visibility:c.visibility,opacity:c.opacity,filter:c.filter,clip_path:c.clipPath,
  mask_image:c.maskImage,transform:c.transform,overflow_x:c.overflowX,overflow_y:c.overflowY,
  mix_blend_mode:c.mixBlendMode,content_visibility:c.contentVisibility});}
 const pseudo=['::before','::after'].map(x=>({pseudo:x,content:getComputedStyle(el,x).content}));
 return {status:'CAPTURED',text_content:raw,inner_text:typeof rendered==='string'?rendered:null,
  direct_text:[...el.childNodes].filter(n=>n.nodeType===Node.TEXT_NODE).map(n=>n.data).join(''),
  direct_text_nodes:[...el.childNodes].map((n,index)=>({node:n,index})).filter(x=>x.node.nodeType===Node.TEXT_NODE).map(x=>({text_node_index:x.index,text:x.node.data})),
  child_element_text:[...el.children].map(n=>n.textContent||''),
  link:{tag:el.tagName,href_attribute:el.getAttribute('href'),resolved_href:el.href||null,target:el.getAttribute('target')},
  range_text:range.toString(),range_rects:[...range.getClientRects()].map(r=>({x:r.x,y:r.y,width:r.width,height:r.height})),
  fonts_status:document.fonts.status,computed_font_family:s.fontFamily,font_size:s.fontSize,
  font_weight:s.fontWeight,text_transform:s.textTransform,white_space:s.whiteSpace,pseudo,ancestry,
  full_visibility_certified:false,
  boundary:'Range and innerText capture character content; clipping, occlusion and glyph legibility need separate proof.'};
}'''


def direct_text_fonts(session, member, text):
    """Get Chromium's actual glyph fonts for original Text nodes, without mutation."""
    observations=[]
    nodes=text.get('direct_text_nodes',[])
    if member.get('kind') in {'text_run','text_segment'}:
        nodes=[n for n in nodes if n['text_node_index']==member.get('text_node_index')]
    for item in nodes:
        if not item['text'].strip():continue
        expression=('(() => {const e=document.querySelectorAll('+json.dumps(member['selector'])+');'
                    'return e.length===1?e[0].childNodes['+str(item['text_node_index'])+']:null;})()')
        remote=session.send('Runtime.evaluate',{'expression':expression})['result']
        object_id=remote.get('objectId')
        if not object_id:raise ValueError('text-node projection missing')
        try:
            node_id=session.send('DOM.requestNode',{'objectId':object_id})['nodeId']
            before=session.send('DOM.describeNode',{'nodeId':node_id,'depth':0})['node']
            if before['nodeType']!=3 or before['nodeValue']!=item['text']:
                raise ValueError('text-node source changed during font sampling')
            fonts=session.send('CSS.getPlatformFontsForNode',{'nodeId':node_id})['fonts']
            after=session.send('DOM.describeNode',{'nodeId':node_id,'depth':0})['node']
            if (before['backendNodeId'],before['nodeValue'])!=(after['backendNodeId'],after['nodeValue']):
                raise ValueError('text-node source changed during font sampling')
            observations.append({**item,'node_type':3,'backend_node_id':before['backendNodeId'],'fonts':fonts,
                                 'actual_glyphs_observed':any(f.get('glyphCount',0)>0 for f in fonts)})
        finally:
            session.send('Runtime.releaseObject',{'objectId':object_id})
    all_fonts=[font for node in observations for font in node['fonts']]
    complete=bool(observations) and all(n['actual_glyphs_observed'] for n in observations)
    return {'status':'CAPTURED' if complete else 'UNRESOLVED','fonts':all_fonts,'nodes':observations,
            'actual_glyphs_observed':complete,'scope':'Original nonempty direct Text nodes only; no descendant element text.',
            'method':'CSS.getPlatformFontsForNode on verified nodeType=3; source text checked before and after; no DOM mutation',
            'subrange_attribution':False}


def capture_member(page, member):
    result = {'candidate_id': member['candidate_id']}
    try:
        result['text'] = page.evaluate(TEXT_FACTS, member)
    except Exception as exc:
        result['text'] = {'status': 'UNRESOLVED', 'reason': 'TEXT_CAPTURE_FAILED',
                          'error_type': type(exc).__name__}
    session = None
    try:
        if result['text']['status'] != 'CAPTURED':
            raise ValueError('projection unavailable')
        session = page.context.new_cdp_session(page)
        session.send('DOM.enable'); session.send('CSS.enable')
        root = session.send('DOM.getDocument', {'depth': 0})['root']['nodeId']
        nodes = session.send('DOM.querySelectorAll', {'nodeId': root, 'selector': member['selector']})['nodeIds']
        if len(nodes) != 1:
            raise ValueError('projection no longer unique')
        fonts = session.send('CSS.getPlatformFontsForNode', {'nodeId': nodes[0]})['fonts']
        result['platform_fonts'] = {'status': 'CAPTURED', 'fonts': fonts,
            'scope': 'Resolved element and its text descendants; not a per-character font attribution.',
            'actual_glyphs_observed': any(f.get('glyphCount', 0) > 0 for f in fonts)}
        try:
            result['direct_platform_fonts']=direct_text_fonts(session,member,result['text'])
            if member.get('kind')=='text_run':
                result['platform_fonts']=result['direct_platform_fonts']
        except Exception as exc:
            result['direct_platform_fonts']={'status':'UNRESOLVED','reason':'DIRECT_TEXT_FONT_CAPTURE_FAILED','error_type':type(exc).__name__}
    except Exception as exc:
        result['platform_fonts'] = {'status': 'UNRESOLVED', 'reason': 'PLATFORM_FONT_CAPTURE_FAILED',
                                    'error_type': type(exc).__name__}
    finally:
        if session is not None:
            session.detach()
    return result


SCOPED_TEXT_NODES = r'''p => {
 const one=s=>{const a=document.querySelectorAll(s);if(a.length!==1)throw Error('SCOPE_NOT_UNIQUE');return a[0]};
 const root=one(p.root.selector),excluded=p.exclusions.map(x=>one(x.selector));
 if(p.root.kind&&p.root.kind!=='element')throw Error('ELEMENT_SCOPE_REQUIRED');
 if(excluded.some(e=>e===root||!root.contains(e)))throw Error('EXCLUSION_NOT_STRICT_DESCENDANT');
 if(excluded.some((e,i)=>excluded.some((f,j)=>i!==j&&(e===f||e.contains(f)))))throw Error('EXCLUSION_SCOPES_OVERLAP');
 const path=n=>{const a=[];for(let q=n;q!==root;q=q.parentNode){if(!q.parentNode)throw Error('NODE_DETACHED');a.unshift([...q.parentNode.childNodes].indexOf(q))}return a};
 const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[];
 for(let n=walker.nextNode();n;n=walker.nextNode()){
   if(excluded.some(e=>e.contains(n)))continue;
   const r=document.createRange();r.selectNodeContents(n);
   const ancestry=[];for(let a=n.parentElement;a;a=a.parentElement){const s=getComputedStyle(a);ancestry.push({display:s.display,visibility:s.visibility,opacity:s.opacity});if(a===root)break}
   nodes.push({child_node_path:path(n),text:n.data,whitespace_only:!n.data.trim(),
     range_rects:[...r.getClientRects()].map(x=>({x:x.x,y:x.y,width:x.width,height:x.height})),ancestry,
     computed_font_family:getComputedStyle(n.parentElement).fontFamily});
 }
 return {nodes,excluded_paths:excluded.map(path)};
}'''


def capture_font_scope(page, certificate, target_key, member, specification):
    """Fonts over a declared semantic remainder, independent of wrapper elements.

    Every original Text node is retained in the inventory. Nonempty failed or
    hidden nodes make the scope unresolved; successful subsets never certify it.
    """
    session=None
    excluded_keys=specification.get('exclude_targets',[])
    scope={'target':target_key,'root_candidate_id':member['candidate_id'],
           'excluded_targets':list(excluded_keys),'excluded_members':[]}
    try:
        if not isinstance(excluded_keys,list) or len(excluded_keys)!=len(set(excluded_keys)):
            raise ValueError('invalid excluded target declaration')
        exclusions=[]
        for key in excluded_keys:
            target=certificate['targets'].get(key,{})
            if (target.get('status')!='RESOLVED' or target.get('scope_complete') is not True
                    or not target.get('members')):
                raise ValueError('excluded target scope unresolved')
            for excluded in target['members']:
                if excluded.get('kind','element')!='element':
                    raise ValueError('excluded text subranges unsupported')
                exclusions.append(excluded)
                scope['excluded_members'].append({'target':key,'candidate_id':excluded['candidate_id']})
        arguments={'root':member,'exclusions':exclusions}
        before=page.evaluate(SCOPED_TEXT_NODES,arguments)
        session=page.context.new_cdp_session(page)
        session.send('DOM.enable');session.send('CSS.enable');session.send('DOM.getDocument',{'depth':0})
        observations=[]
        for item in before['nodes']:
            observed={**item,'status':'UNRESOLVED','fonts':[],'actual_glyphs_observed':False}
            observations.append(observed)
            if item['whitespace_only']:
                observed.update(status='NOT_APPLICABLE_WHITESPACE',reason='Whitespace retained in complete node inventory')
                continue
            object_id=None
            try:
                expression=('(() => {const a=document.querySelectorAll('+json.dumps(member['selector'])+');'
                    'if(a.length!==1)return null;let n=a[0];for(const i of '+json.dumps(item['child_node_path'])+')'
                    '{n=n&&n.childNodes[i]}return n;})()')
                remote=session.send('Runtime.evaluate',{'expression':expression})['result']
                object_id=remote.get('objectId')
                if not object_id:raise ValueError('text node missing')
                node_id=session.send('DOM.requestNode',{'objectId':object_id})['nodeId']
                node_before=session.send('DOM.describeNode',{'nodeId':node_id,'depth':0})['node']
                if node_before['nodeType']!=3 or node_before['nodeValue']!=item['text']:
                    raise ValueError('original text node changed')
                fonts=session.send('CSS.getPlatformFontsForNode',{'nodeId':node_id})['fonts']
                node_after=session.send('DOM.describeNode',{'nodeId':node_id,'depth':0})['node']
                if (node_before['backendNodeId'],node_before['nodeValue'])!=(node_after['backendNodeId'],node_after['nodeValue']):
                    raise ValueError('original text node changed')
                visible=any(r['width']>0 and r['height']>0 for r in item['range_rects']) and all(
                    a['display']!='none' and a['visibility'] not in {'hidden','collapse'} and float(a['opacity'])>0
                    for a in item['ancestry'])
                glyphs=any(f.get('glyphCount',0)>0 for f in fonts)
                observed.update(status='CAPTURED' if visible and glyphs else 'UNRESOLVED',fonts=fonts,
                    backend_node_id=node_before['backendNodeId'],node_type=3,actual_glyphs_observed=glyphs,
                    visible_style_and_range=visible,reason='ORIGINAL_TEXT_NODE_FONT_OBSERVED' if visible and glyphs else 'TEXT_NODE_RENDERING_UNVERIFIED')
            except Exception as exc:
                observed.update(reason='TEXT_NODE_FONT_CAPTURE_FAILED',error_type=type(exc).__name__)
            finally:
                if object_id:session.send('Runtime.releaseObject',{'objectId':object_id})
        unchanged=before==page.evaluate(SCOPED_TEXT_NODES,arguments)
        required=[n for n in observations if not n['whitespace_only']]
        complete=unchanged and bool(required) and all(n['status']=='CAPTURED' for n in required)
        return {'status':'CAPTURED' if complete else 'UNRESOLVED','scope':scope,'coverage_complete':complete,
                'nodes':observations,'fonts':[f for n in required for f in n['fonts']],
                'actual_glyphs_observed':complete,'node_inventory_unchanged':unchanged,
                'method':'semantic-text-node-fonts/1.0; original Text nodes in resolved root minus resolved excluded subtrees; no content/style filtering or DOM mutation',
                'boundary':'Fonts describe this complete semantic remainder; wrappers are unrestricted. Unknown, hidden or unmeasured nonempty text nodes remain unresolved.'}
    except Exception as exc:
        return {'status':'UNRESOLVED','scope':scope,'coverage_complete':False,
                'reason':'SEMANTIC_FONT_SCOPE_UNVERIFIED','error_type':type(exc).__name__}
    finally:
        if session is not None:session.detach()


def capture(page, certificate, keys, config):
    output = {}
    if config.get('enabled') is not True:
        return output
    selected = set(config.get('targets', keys)) & set(keys)
    for key in sorted(selected):
        target = certificate['targets'].get(key, {})
        if target.get('status') != 'RESOLVED' or target.get('scope_complete') is not True:
            output[key] = {'status': 'UNRESOLVED', 'reason': 'TARGET_IDENTITY_OR_SCOPE_UNRESOLVED'}
            continue
        members=[]
        for member in target['members']:
            observation=capture_member(page,member)
            if key in config.get('font_scopes',{}):
                observation['semantic_platform_fonts']=capture_font_scope(page,certificate,key,member,config['font_scopes'][key])
            members.append(observation)
        output[key] = {'status': 'CAPTURED', 'members': members}
    return output


def validate_visual_order(page, certificate):
    """Recheck positional identities in the actual state, including narrow CSS."""
    from .target_resolver import visual_order
    results = {}
    cache = {}
    for key, target in certificate.get('targets', {}).items():
        positional=(target.get('identity_mode')=='visual_member' or target.get('method')=='visual_member'
                    or target.get('visual_order_axis')=='top' and 'visual_order_index' in target)
        if not positional or target.get('status') != 'RESOLVED':
            continue
        try:
            if target.get('visual_order_scope'):
                parent=certificate['targets'].get(target['visual_order_scope'],{})
                if parent.get('status')!='RESOLVED' or parent.get('scope_complete') is not True:
                    raise ValueError('VISUAL_PARENT_SCOPE_UNRESOLVED')
                group=parent['members']
            else:
                group = target['visual_order_group']
            index = target['visual_order_index']
            tolerance = target.get('visual_order_tolerance_px', 1)
            cache_key = (json.dumps(group, sort_keys=True), tolerance)
            if cache_key not in cache:
                observations = []
                for member in group:
                    locator = page.locator(member['selector'])
                    if locator.count() != 1:
                        raise ValueError('VISUAL_ORDER_PROJECTION_NOT_UNIQUE')
                    box = locator.bounding_box()
                    if not box:
                        raise ValueError('VISUAL_ORDER_MEMBER_NOT_RENDERED')
                    observations.append({'candidate_id': member['candidate_id'], 'box_document': box})
                cache[cache_key] = visual_order(observations, tolerance)
            ordered = cache[cache_key]
            chosen = target['members']
            matches = (len(chosen) == 1 and 0 <= index < len(ordered)
                       and ordered[index]['candidate_id'] == chosen[0]['candidate_id'])
            results[key] = {'status': 'PASS' if matches else 'UNRESOLVED',
                            'reason': 'STATE_VISUAL_IDENTITY_CONFIRMED' if matches else 'STATE_VISUAL_ORDER_CHANGED',
                            'observed_order': [m['candidate_id'] for m in ordered],
                            'expected_index': index, 'bound_candidate_id': chosen[0]['candidate_id'] if chosen else None}
        except Exception as exc:
            results[key] = {'status': 'UNRESOLVED', 'reason': 'STATE_VISUAL_ORDER_UNVERIFIED',
                            'error_type': type(exc).__name__}
    return results


def visual_identity_gaps(certificate, positional):
    """Propagate only actual resolver identity dependencies, not DOM containers."""
    gaps = {key: {'reason': row['reason'], 'origin_targets': [key]}
            for key, row in positional.items() if row['status'] != 'PASS'}
    original_failed_members = {m['candidate_id']: key for key in gaps
                               for m in certificate['targets'][key].get('members', [])}
    while True:
        added = {}
        for key, target in certificate.get('targets', {}).items():
            if key in gaps:
                continue
            dependencies = set(target.get('identity_dependencies', []))
            if 'identity_dependencies' not in target:
                dependencies.update(original_failed_members[m['parent_member_id']]
                                    for m in target.get('members', [])
                                    if m.get('parent_member_id') in original_failed_members)
            affected = dependencies & gaps.keys()
            if affected:
                origins = sorted({origin for dep in affected for origin in gaps[dep]['origin_targets']})
                added[key] = {'reason': 'DEPENDENT_TARGET_IDENTITY_UNVERIFIED',
                              'identity_dependencies': sorted(affected), 'origin_targets': origins}
        if not added:
            return gaps
        gaps.update(added)


def compare_text(observation, expected):
    """Return exact content facts without pretending to certify painted glyphs."""
    text = observation.get('text', {})
    actual = text.get('inner_text')
    if text.get('status') != 'CAPTURED' or actual is None:
        return {'verdict': 'UNRESOLVED', 'reason': 'RENDERED_ELEMENT_TEXT_UNAVAILABLE'}
    normalize = lambda value: re.sub(r'\s+', ' ', value).strip()
    return {'exact_character_sequence_after_whitespace_folding': normalize(actual) == normalize(expected),
            'expected': expected, 'observed': actual, 'verdict': 'UNRESOLVED',
            'reason': 'Content comparison is a fact; full rendered visibility requires independent proof.'}


def font_fact(observation, expected_family):
    fonts = observation.get('platform_fonts', {})
    used = [f for f in fonts.get('fonts', []) if f.get('glyphCount', 0) > 0]
    if fonts.get('status') != 'CAPTURED' or not used:
        return {'verdict': 'UNRESOLVED', 'reason': 'ACTUAL_PLATFORM_FONTS_UNAVAILABLE'}
    return {'used_families': sorted({f['familyName'] for f in used}),
            'all_observed_fonts_match_family': all(f['familyName'].casefold() == expected_family.casefold() for f in used),
            'verdict': 'UNRESOLVED',
            'reason': 'Actual fonts observed for element subtree; condition-specific glyph coverage must be checked.'}


def click_new_tab(page, member, timeout_ms=5000):
    """A missing event is an evaluator gap, never a FAIL from a timeout."""
    record = {'candidate_id': member['candidate_id'], 'status': 'UNRESOLVED', 'verdict': 'UNRESOLVED'}
    popups, created, navigation_requests = [], [], []
    browser_session = None
    before = page.url
    source_target_id = None
    destroyed = set()
    def page_opened(popup):
        popups.append(popup)
    def request_started(request):
        if request.is_navigation_request():
            navigation_requests.append({'url': request.url, 'resource_type': request.resource_type})
    def target_created(event):
        info = event['targetInfo']
        if info.get('type') == 'page' and info.get('openerId') == source_target_id:
            created.append(dict(info))
    def target_changed(event):
        info = event['targetInfo']
        for existing in created:
            if existing['targetId'] == info['targetId']:
                existing.update(info)
    page.context.on('page', page_opened)
    page.context.on('request', request_started)
    try:
        locator = page.locator(member['selector'])
        if locator.count() != 1:
            raise ValueError('projection not unique')
        details = locator.evaluate("e=>({tag:e.tagName,href:e.href||null,target:e.getAttribute('target')})")
        record['link_declaration'] = details
        # The Playwright popup/page event may await the destination's first
        # response. Chromium Target events identify the new browsing context
        # before any remote response, so network failure cannot erase this fact.
        target_session = page.context.new_cdp_session(page)
        try:
            source_target_id = target_session.send('Target.getTargetInfo')['targetInfo']['targetId']
        finally:
            target_session.detach()
        browser_session = page.context.browser.new_browser_cdp_session()
        browser_session.on('Target.targetCreated', target_created)
        browser_session.on('Target.targetInfoChanged', target_changed)
        browser_session.on('Target.targetDestroyed', lambda event: destroyed.add(event['targetId']))
        browser_session.send('Target.setDiscoverTargets', {'discover': True})
        locator.click(timeout=timeout_ms, no_wait_after=True)
        deadline = time.monotonic() + timeout_ms / 1000
        while not created and time.monotonic() < deadline:
            page.wait_for_timeout(25)
        # Process pending navigation events without waiting for a remote server.
        page.wait_for_timeout(25)
        live = [info for info in created if info['targetId'] not in destroyed]
        popup = next((p for p in popups if not p.is_closed() and p.opener() == page), None)
        opener_matches = bool(live) or popup is not None
        popup_url = popup.url if popup is not None else (live[0].get('url', '') if live else '')
        record.update(popup_observed=True, opener_matches=opener_matches,
                      source_url_before=before, source_url_after=page.url,
                      popup_url=popup_url, expected_destination=details['href'],
                      chromium_source_target_id=source_target_id, chromium_created_targets=created,
                      navigation_requests=navigation_requests,
                      popup_page_event_observed=popup is not None,
                      proof_method='Chromium Target.targetCreated openerId + real click; independent of destination response')
        # This proves the separate new-context condition. Destination identity is
        # recorded for a URL condition, and never inferred from target=_blank.
        record['popup_observed'] = opener_matches
        record['declared_destination_matches_popup'] = bool(details['href']) and popup_url == details['href']
        if opener_matches and page.url == before:
            record.update(status='CAPTURED', verdict='PASS', reason='REAL_CLICK_OPENED_NEW_PAGE_AND_PRESERVED_SOURCE')
        else:
            record['reason'] = 'NEW_PAGE_DESTINATION_OR_SOURCE_STATE_UNVERIFIED'
    except Exception as exc:
        record.update(reason='NEW_TAB_CAPTURE_INCOMPLETE', error_type=type(exc).__name__)
    finally:
        page.context.remove_listener('page', page_opened)
        page.context.remove_listener('request', request_started)
        if browser_session is not None:
            # Close only new targets whose recorded opener is the clicked page.
            for info in created:
                if info['targetId'] not in destroyed:
                    try:
                        browser_session.send('Target.closeTarget', {'targetId': info['targetId']})
                    except Exception:
                        pass
            browser_session.detach()
    return record


def collect_new_tabs(browser, html_path, policy, plan, certificate, config):
    """Isolated contexts keep external destination failures out of static samples."""
    if config.get('enabled') is not True or not config.get('new_tab_targets'):
        return []
    from .evidence_collector import browser_context
    from ..preparation.browser_policy import install_resource_observer
    records = []
    scenarios = config.get('scenarios', [])
    for name in scenarios:
        scenario = plan['scenarios'][name]
        for key in config['new_tab_targets']:
            target = certificate['targets'].get(key, {})
            if target.get('status') != 'RESOLVED' or target.get('scope_complete') is not True:
                records.append({'scenario': name, 'target': key, 'verdict': 'UNRESOLVED', 'reason': 'IDENTITY_UNRESOLVED'})
                continue
            for member in target['members']:
                context = browser_context(browser, policy)
                requests = []
                install_resource_observer(context, html_path, policy, requests)
                try:
                    page = context.new_page()
                    if scenario.get('viewport'):
                        page.set_viewport_size(scenario['viewport'])
                    page.goto(html_path.resolve().as_uri(), wait_until='load')
                    page.evaluate('async()=>{await document.fonts.ready}')
                    record = click_new_tab(page, member, config.get('new_tab_timeout_ms', 5000))
                    record.update(scenario=name, target=key, viewport=page.viewport_size,
                                  resource_requests=requests,
                                  boundary='Real click in a separate context; tests new browsing context, not destination content availability.')
                    records.append(record)
                except Exception as exc:
                    records.append({'scenario': name, 'target': key, 'candidate_id': member['candidate_id'],
                                    'verdict': 'UNRESOLVED', 'reason': 'ISOLATED_CLICK_CAPTURE_FAILED',
                                    'error_type': type(exc).__name__})
                finally:
                    context.close()
    return records
