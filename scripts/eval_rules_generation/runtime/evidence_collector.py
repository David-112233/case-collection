"""Program-only independent collection on immutable HTML, using frozen plans."""
from __future__ import annotations
import copy
import hashlib
import io
import json
import math
from pathlib import Path
from PIL import Image
from ..preparation.acquisition_rehearsal import Recorder, run_scenario, snapshot_stable
from ..preparation.evidence_packet import link_conditions, validate_packet, validate_resolution
from .common import sha, write, error_record
from .native_actions import run_selection, run_popup

ENRICH = r"""(groups) => {
 const out={};
 const describe=el=>{const s=getComputedStyle(el); return {
   tag:el.tagName, background_image:s.backgroundImage, filter:s.filter,
   backdrop_filter:s.backdropFilter, mix_blend_mode:s.mixBlendMode,
   background_clip:s.backgroundClip, opacity:s.opacity, overflow_x:s.overflowX,
   overflow_y:s.overflowY, clip_path:s.clipPath, mask_image:s.maskImage,
   visibility:s.visibility, display:s.display, color:s.color,
   background_color:s.backgroundColor, text_fill_color:s.webkitTextFillColor,
   text_shadow:s.textShadow, transform:s.transform
 }};
 for(const [key,probes] of Object.entries(groups)) {
  out[key]=probes.map(p=>{
   const found=document.querySelectorAll(p.selector);
   if(found.length!==1)return {candidate_id:p.candidate_id,status:'UNRESOLVED'};
   const el=found[0],r=el.getBoundingClientRect(),chain=[];
   let documentSurface={};
   if(p.document_surface){
     if(el!==document.body)return {candidate_id:p.candidate_id,status:'UNRESOLVED',document_surface_binding_valid:false};
     const html=describe(document.documentElement),body=describe(document.body);
     const transparent=c=>c==='transparent'||c==='rgba(0, 0, 0, 0)';
     const uncertain=transparent(body.background_color)||body.background_color.startsWith('rgba(')
       ||!transparent(html.background_color)||[html,body].some(s=>s.background_image!=='none'||s.opacity!=='1'
          ||s.filter!=='none'||s.backdrop_filter!=='none'||s.mix_blend_mode!=='normal'||s.mask_image!=='none'
          ||s.clip_path!=='none'||s.background_clip!=='border-box');
     if(uncertain)documentSurface={document_surface:{status:'CAPTURED',semantic_role:'document painting surface',
       bound_element:'body',html,body,viewport:{width:innerWidth,height:innerHeight},
       boundary:'These are separate html/body CSS observations, not a final painted color. Transparent body is not evidence of an absent page background; inspect the supplied page image and root/body layers.'}};
   }
   for(let a=el;a;a=a.parentElement)chain.push(describe(a));
   const points=[[.1,.1],[.5,.5],[.9,.1],[.1,.9],[.9,.9]].map(([u,v])=>{
     const x=r.x+u*r.width,y=r.y+v*r.height,hit=document.elementFromPoint(x,y);
     return {x,y,in_viewport:x>=0&&y>=0&&x<innerWidth&&y<innerHeight,
       hit_self_or_descendant:!!hit&&(hit===el||el.contains(hit)),hit_tag:hit?.tagName||null};
   });
   return {candidate_id:p.candidate_id,status:'CAPTURED',...documentSurface,effective_disabled:el.matches(':disabled'),
     read_only:!!el.readOnly,paint_ancestry:chain,hit_test:points,
     paint_validation:{direct_style_reliable:false,reason:'Finite hit tests and CSS observations do not certify every painted pixel.'},
     options:el.tagName==='SELECT'?[...el.options].map((o,index)=>({index,text:o.textContent,
       disabled:o.matches(':disabled'),hidden:o.hidden,display:getComputedStyle(o).display,
       visibility:getComputedStyle(o).visibility,group_disabled:!!o.closest('optgroup')?.disabled})):null};
  });
 }
 return out;
}"""

class RuntimeRecorder(Recorder):
    def __init__(self, page, plan, certificate, out, document_context=None, supplemental_facts=None):
        super().__init__(page,plan,certificate,out)
        self.document_context = copy.deepcopy(document_context or {})
        self._document_context_attempted = False
        self.supplemental_facts = copy.deepcopy(supplemental_facts or {})

    def record(self, templates, keys, iteration=None, supplemental=False):
        sample, png = super().record(templates, keys, iteration, supplemental)
        context_scenarios=self.document_context.get('scenarios',[self.document_context.get('scenario')])
        initial_context = (self.document_context.get('enabled') is True and not supplemental
            and not self._document_context_attempted
            and any(self.plan['state_templates'].get(t,{}).get('scenario') in context_scenarios
                    and self.plan['scenarios'].get(self.plan['state_templates'].get(t,{}).get('scenario'),{}).get('driver') == 'capture_initial'
                    for t in templates))
        original_snapshot = copy.deepcopy(sample['snapshot']) if initial_context else None
        groups = {key:[{**m,'document_surface':self.certificate['targets'][key].get('identity_mode')=='document_surface'}
                       for m in self.certificate['targets'][key]['members']] for key in keys}
        extra = self.page.evaluate(ENRICH, groups)
        for key, observations in sample['snapshot']['targets'].items():
            by_id = {x['candidate_id']:x for x in extra[key]}
            for observation in observations:
                details = by_id[observation['candidate_id']]
                observation['runtime_observation'] = details
                observation['paint_validation'] = details.get('paint_validation', {})
                if details.get('document_surface'):
                    observation['document_surface']=details['document_surface']
                if details.get('document_surface_binding_valid') is False:
                    sample.setdefault('target_capture_gaps',{})[key]={'reason':'DOCUMENT_SURFACE_NOT_BODY'}
                if observation.get('control') is not None:
                    observation['control']['effective_disabled'] = details.get('effective_disabled')
                    observation['control']['read_only'] = details.get('read_only')
                    for option in observation['control'].get('options') or []:
                        index = option.get('actual_index', option.get('index'))
                        candidate = next((o for o in details.get('options') or [] if o['index']==index), None)
                        if candidate:
                            option['effective_disabled'] = candidate['disabled']
                            option['hidden'] = candidate['hidden'] or candidate['display']=='none' or candidate['visibility']=='hidden'
        if initial_context:
            self._document_context_attempted = True
            self.capture_document_context(sample,keys,original_snapshot)
        if self.supplemental_facts.get('enabled') is True:
            from .supplemental_facts import capture
            sample['supplemental_facts'] = capture(self.page,self.certificate,keys,self.supplemental_facts)
        from .supplemental_facts import validate_visual_order, visual_identity_gaps
        positional = validate_visual_order(self.page,self.certificate)
        if positional:
            sample['visual_identity_validation'] = positional
            gaps = visual_identity_gaps(self.certificate,positional)
            if gaps:
                sample.setdefault('target_capture_gaps',{}).update(gaps)
        return sample, png

    def capture_document_context(self, sample, keys, linked_snapshot):
        """Append one full-document image without changing the rendering viewport.

        Chromium's pinned Playwright full_page path uses captureBeyondViewport,
        not a taller viewport. Before/after browser facts and PNG dimensions are
        still checked; exceeding a capability limit is never a model failure.
        Original viewport/target images and sample observations are retained.
        """
        settings = self.document_context
        record = {'status':'UNRESOLVED','asset_id':None,
                  'capability_limits':{k:settings.get(k) for k in ('max_width_css_px','max_height_css_px','max_pixels','max_png_bytes')},
                  'boundary':'Supplemental static document context, not a native-popup or dynamic-state substitute.'}
        sample['document_context_capture'] = record
        asset = None
        try:
            limits = record['capability_limits']
            if any(not isinstance(v,int) or isinstance(v,bool) or v<=0 for v in limits.values()):
                record['reason']='DOCUMENT_CONTEXT_LIMIT_CONFIG_INVALID'
                return
            groups = {key:self.certificate['targets'][key]['members'] for key in keys}
            before, before_stability = snapshot_stable(self.page,groups,self.plan['sampling']['layout_stability'])
            dimensions_before = self._document_dimensions()
            width, height = math.ceil(dimensions_before['width']), math.ceil(dimensions_before['height'])
            bounds = {'x':0,'y':0,'width':width,'height':height}
            record['document_bounds'] = bounds
            if width<=0 or height<=0:
                record['reason']='DOCUMENT_CONTEXT_EXTENT_INVALID'
                return
            if width>limits['max_width_css_px'] or height>limits['max_height_css_px'] or width*height>limits['max_pixels']:
                record['reason']='DOCUMENT_CONTEXT_CAPABILITY_LIMIT'
                return
            # Do not alter viewport, scroll, CSS, focus or animation state.
            data = self.page.screenshot(full_page=True,scale='css',caret='initial')
            with Image.open(io.BytesIO(data)) as png:
                pixel_width,pixel_height = png.size
            member_bounds = [{'target':key,'candidate_id':node['candidate_id'],
                'box_document':copy.deepcopy(node.get('box_document')),'has_box':node.get('has_box',False),
                'is_native_option':node.get('is_native_option',False),'observation_status':node.get('status')}
                for key,nodes in before['targets'].items() for node in nodes]
            aid = self.asset(data,sample['sample_id']+'-document-context.png','document_context',
                sample_id=sample['sample_id'],logical_targets=list(keys),coordinate_space='document_css_pixels',
                document_bounds=bounds,pixel_size={'width':pixel_width,'height':pixel_height},
                css_to_image_scale={'x':pixel_width/width,'y':pixel_height/height},members=member_bounds,
                capture_method='pinned_chromium_playwright_full_page_captureBeyondViewport',
                state_before=copy.deepcopy(before['state']),state_after=None,
                capture_validity={'status':'UNRESOLVED','reason':'POST_CAPTURE_VALIDATION_PENDING'})
            sample['asset_ids'].append(aid)
            record['asset_id']=aid
            asset = next(item for item in self.assets if item['asset_id']==aid)
            after, after_stability = snapshot_stable(self.page,groups,self.plan['sampling']['layout_stability'])
            dimensions_after = self._document_dimensions()
            state_before,state_after = before['state'],after['state']
            validity = {
                'viewport_unchanged':state_before['viewport']==state_after['viewport'],
                'scroll_unchanged':state_before['scroll']==state_after['scroll'],
                'document_extent_unchanged':dimensions_before==dimensions_after and state_before['document']==state_after['document'],
                'target_snapshot_unchanged':before['targets']==after['targets'],
                'matches_linked_sample':self._snapshot_signature(linked_snapshot)==self._snapshot_signature(before),
                'png_size_matches_bounds':pixel_width==width and pixel_height==height,
                'within_png_byte_limit':len(data)<=limits['max_png_bytes'],
                'fonts_ready':state_before.get('fonts_status')=='loaded' and state_after.get('fonts_status')=='loaded',
                'source_sample_captured':sample['capture_status']=='CAPTURED' and sample.get('stability',{}).get('status')=='PASS',
                'state_snapshot_unchanged':self._state_signature(state_before)==self._state_signature(state_after)}
            valid = all(validity.values())
            validity.update(status='PASS' if valid else 'UNRESOLVED',
                            is_truncated=pixel_width!=width or pixel_height!=height)
            if not valid:
                validity['reason']='DOCUMENT_CONTEXT_STATE_OR_SIZE_UNVERIFIED'
            asset.update(capture_validity=validity,state_after=copy.deepcopy(state_after),
                document_metrics_before=dimensions_before,document_metrics_after=dimensions_after,
                layout_snapshot_sha256_before=self._snapshot_signature(before),
                layout_snapshot_sha256_after=self._snapshot_signature(after),
                linked_sample_snapshot_sha256=self._snapshot_signature(linked_snapshot),
                stability_before=before_stability,stability_after=after_stability,
                member_bounds_after=[{'target':key,'candidate_id':node['candidate_id'],
                    'box_document':copy.deepcopy(node.get('box_document'))} for key,nodes in after['targets'].items() for node in nodes],
                png_bytes=len(data))
            record.update(status=validity['status'],reason='Validated complete static document context.' if valid else validity['reason'])
        except Exception as exc:
            # Keep any already captured image for auditing but never certify it.
            record.update(status='UNRESOLVED',reason='DOCUMENT_CONTEXT_CAPTURE_FAILED',error=error_record(exc))
            if asset is not None:
                asset['capture_validity']={'status':'UNRESOLVED','reason':'DOCUMENT_CONTEXT_CAPTURE_FAILED'}

    def _document_dimensions(self):
        return self.page.evaluate('''()=>{const b=document.body,d=document.documentElement;return {
          width:Math.max(b?.scrollWidth||0,d.scrollWidth,b?.offsetWidth||0,d.offsetWidth,b?.clientWidth||0,d.clientWidth),
          height:Math.max(b?.scrollHeight||0,d.scrollHeight,b?.offsetHeight||0,d.offsetHeight,b?.clientHeight||0,d.clientHeight)};}''')

    @staticmethod
    def _state_signature(state):
        return {key:value for key,value in state.items() if key!='timestamp_performance_ms'}

    @classmethod
    def _snapshot_signature(cls,snapshot):
        normalized={'targets':snapshot['targets'],'state':cls._state_signature(snapshot['state'])}
        return hashlib.sha256(json.dumps(normalized,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()

def browser_context(browser, policy):
    from ..preparation.browser_policy import javascript_enabled
    env = policy['environment']
    context = browser.new_context(viewport=env['viewport'], device_scale_factor=env['device_scale_factor'],
        locale=env['locale'], timezone_id=env['timezone_id'], reduced_motion=env['reduced_motion'], java_script_enabled=javascript_enabled(policy))
    context.set_default_timeout(5000)
    context.set_default_navigation_timeout(15000)
    return context

def collect(browser, html_path, subject, plan, certificate, policy, environment, input_data, out, plan_sha, collector_config=None):
    """One attempt; caller creates a new directory. Partial evidence remains usable."""
    validate_resolution(plan,certificate,subject,formal=subject['subject_kind']=='model_output')
    if sha(html_path)!=subject['output_sha256']:
        raise ValueError('subject changed before collection')
    samples, assets, outcomes, requests = [], [], [], []
    context = browser_context(browser,policy)
    from ..preparation.browser_policy import install_resource_observer
    install_resource_observer(context, html_path, policy, requests)
    try:
        for name, scenario in plan['scenarios'].items():
            request_start, sample_start = len(requests), len(samples)
            page=context.new_page()
            try:
                page.goto(Path(html_path).resolve().as_uri(),wait_until='load')
                page.evaluate('async()=>{await document.fonts.ready;}')
                if scenario.get('viewport'):
                    page.set_viewport_size(scenario['viewport'])
                # Materialize platform fallback fonts before recording geometry.
                doc_config=(collector_config or {}).get('document_context',{})
                doc_scenarios=doc_config.get('scenarios',[doc_config.get('scenario')])
                page.screenshot(scale='css',full_page=(doc_config.get('enabled') is True and name in doc_scenarios and scenario['driver']=='capture_initial'))
                recorder=RuntimeRecorder(page,plan,certificate,Path(out),
                    document_context=(collector_config or {}).get('document_context'),
                    supplemental_facts=(collector_config or {}).get('supplemental_facts'))
                recorder.samples,recorder.assets=samples,assets
                if scenario['driver']=='capture_initial' and scenario.get('capture_targets'):
                    recorder.plan={**plan,'resolved_target_keys':list(scenario['capture_targets'])}
                if scenario.get('viewport'):
                    page.set_viewport_size(scenario['viewport'])
                if scenario['driver']=='action_sequence':
                    from ..preparation.multi_case.driver import Recorder as ActionRecorder, run_scenario as run_actions
                    action_recorder=recorder if scenario.get("stable_capture") is True else ActionRecorder(page,plan,certificate,Path(out))
                    action_recorder.stable_untimed=True
                    action_recorder.samples,action_recorder.assets=samples,assets
                    outcomes.append(run_actions(action_recorder,name))
                elif scenario['driver']=='hover_then_leave_each' and 'settle_ms' in scenario:
                    from ..preparation.multi_case.driver import run_scenario as run_actions
                    outcomes.append(run_actions(recorder,name))
                elif scenario['driver']=='select_each_source_choice_and_close':
                    outcomes.append(run_selection(recorder,name))
                elif scenario['driver']=='open_dropdown_and_walk_actual_options':
                    outcomes.append(run_popup(recorder,name))
                else:
                    outcomes.append(run_scenario(recorder,name))
            except Exception as exc:
                outcomes.append({'scenario':name,'restore':'UNRESOLVED','acquisition_error':error_record(exc)})
            finally:
                page.close()
                failed = [r for r in requests[request_start:] if r.get('request_failed') and not r.get('blocked')]
                if failed:
                    # A failed transport does not establish model responsibility.
                    for sample in samples[sample_start:]:
                        sample['capture_status']='INCOMPLETE'
                        sample['resource_capture_gap']={'reason':'REMOTE_RESOURCE_LOAD_UNRESOLVED','urls':[r['url'] for r in failed]}
                    outcomes.append({'scenario':name,'restore':'UNRESOLVED','acquisition_error':{'type':'RemoteResourceLoad','reason':'Network or resource failure; model responsibility unconfirmed.'}})
    finally:
        context.close()
    conditions=link_conditions(plan,samples,certificate)
    from .supplemental_facts import collect_new_tabs
    supplemental_new_tabs=collect_new_tabs(browser,Path(html_path),policy,plan,certificate,
        (collector_config or {}).get('supplemental_facts',{}))
    packet={'contract_version':'independent-evidence-packet/1.0','case_id':plan['case_id'],
        'subject':subject,'input_fields':input_data,'plan_sha256':plan_sha,'plan_sources':plan['sources'],
        'resolution':certificate,'environment_check':environment,'samples':samples,'assets':assets,
        'conditions':conditions,'scenario_outcomes':outcomes,
        'collector_status':'CAPTURE_COMPLETED' if all(x['capture_status']=='CAPTURED' for x in conditions) and all(x['restore']=='PASS' for x in outcomes) else 'INCOMPLETE',
        'measurement_boundary':'Raw observations; truth and visual sufficiency are separate evaluator/Judge decisions.',
        'dependency_policy_boundary':'DEC-029 only after explicit causal confirmation; collection errors are not model failures.',
        'formal_final_score':None,'resource_requests':requests,
        'supplemental_new_tabs':supplemental_new_tabs}
    validate_packet(packet,Path(out))
    if sha(html_path)!=subject['output_sha256']:
        raise ValueError('subject changed during collection')
    write(Path(out)/'evidence_package.json',packet)
    return packet
