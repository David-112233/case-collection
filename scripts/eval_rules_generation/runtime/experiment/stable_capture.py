"""Observed static stability, with raw before/after snapshots retained."""
from __future__ import annotations
import hashlib,json,time
from ...preparation.acquisition_rehearsal import SNAPSHOT,snapshot_stable
from ...preparation.multi_case.driver import Recorder
from ...preparation.multi_case.storage import save_json
from ...preparation.compiler import digest

STATIC_STATES={'static_initial_no_hover_no_focus','unsupported_initial'}

def wait_fonts(page,timeout_ms=5000,spacing_ms=50):
    start=time.monotonic()
    while (time.monotonic()-start)*1000<timeout_ms:
        if page.evaluate('document.fonts.status')=='loaded':return True
        page.wait_for_timeout(spacing_ms)
    return False

def comparable(snapshot):
    return {'targets':snapshot['targets'],'state':{k:v for k,v in snapshot['state'].items() if k!='timestamp_performance_ms'}}

def record_stable(recorder,templates,keys,iteration=None,supplemental=False,*,capture):
    """Pause document-time animation; observe stability before and after capture.

    Scroll-time animations are left at actual scroll progress. Existing evidence
    is never changed; failures produce UNRESOLVED with original observations.
    ``capture`` is the ordinary recorder method, so image/fact behavior stays the
    same except for this explicit static-state stabilization.
    """
    page=recorder.page
    paused=page.evaluate("""()=>{let n=0;for(const a of document.getAnimations()){if(a.timeline===document.timeline){a.pause();a.currentTime=0;n++;}}return n;}""")
    fonts_loaded=wait_fonts(page)
    groups={key:recorder.certificate['targets'][key]['members'] for key in keys}
    requested_settings=recorder.plan['sampling']['layout_stability']
    settings=dict(requested_settings)
    # The 3750-probe drawing page cannot always serialize three complete
    # snapshots within five seconds. Extend only the acquisition time budget;
    # retain the same observations, spacing and equality requirement.
    probe_count=sum(len(members) for members in groups.values())
    if probe_count>1000:
        settings['timeout_ms']=max(settings['timeout_ms'],30000)
    first_window_error=None
    try:
        before,observed=snapshot_stable(page,groups,settings)
        stable_error=None
    except Exception as exc:
        first_window_error=str(exc)
        # A heavily loaded capture host may exhaust the short observation
        # window even for fewer probes. Retry once with a bounded 30 s window;
        # no tolerances or equality checks are weakened.
        if settings['timeout_ms']<30000:
            settings={**settings,'timeout_ms':30000}
            try:
                before,observed=snapshot_stable(page,groups,settings);stable_error=None
            except Exception as retry_exc:
                before=page.evaluate(SNAPSHOT,groups);observed={'status':'UNRESOLVED'};stable_error=str(retry_exc)
        else:
            before=page.evaluate(SNAPSHOT,groups);observed={'status':'UNRESOLVED'};stable_error=str(exc)
    sample,png=capture(templates,keys,iteration,supplemental)
    after=page.evaluate(SNAPSHOT,groups)
    folder=recorder.out/'stability';folder.mkdir(parents=True,exist_ok=True)
    before_path=folder/(sample['sample_id']+'-before.json');after_path=folder/(sample['sample_id']+'-after.json')
    save_json(before_path,before);save_json(after_path,after)
    same=comparable(before)==comparable(after)
    sample['stability']={**observed,'status':'PASS' if observed.get('status')=='PASS' and same and fonts_loaded else 'UNRESOLVED',
        'method':'consecutive full snapshots + screenshot bracket comparison','policy':settings,
        'requested_policy':requested_settings,'probe_count':probe_count,'first_window_error':first_window_error,
        'document_time_animations_paused_at_ms':0,'paused_animation_count':paused,
        'same_before_after_capture':same,'fonts_loaded':fonts_loaded,'error':stable_error,
        'raw_observations':[{'path':str(p.relative_to(recorder.out)).replace('\\','/'),'sha256':digest(p)} for p in (before_path,after_path)]}
    return sample,png

class StableRecorder(Recorder):
    def record(self,templates,keys,iteration=None,supplemental=False):
        if STATIC_STATES.intersection(templates):
            return record_stable(self,templates,keys,iteration,supplemental,capture=super().record)
        return super().record(templates,keys,iteration,supplemental)
