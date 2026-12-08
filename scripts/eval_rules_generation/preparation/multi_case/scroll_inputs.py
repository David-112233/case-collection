"""Finite physical scroll inputs for GT preparation; no CSS or scrollTo edits.

Wheel/drag coordinates and sample windows are acquisition configuration. They
are never model acceptance thresholds or inferred frame/animation boundaries.
"""
from __future__ import annotations

import time
import asyncio


def _target(rec, key, member_index=0):
    members = rec.certificate["targets"][key]["members"]
    if not isinstance(member_index, int) or not 0 <= member_index < len(members):
        raise ValueError("EVAL-INPUT-TARGET-GAP: member outside actual inventory")
    member = members[member_index]
    loc = rec.page.locator(member["selector"])
    if loc.count() != 1:
        raise ValueError("EVAL-INPUT-TARGET-GAP: target is not unique")
    box = loc.bounding_box()
    if not box or box["width"] <= 0 or box["height"] <= 0:
        raise ValueError("EVAL-INPUT-TARGET-GAP: target has no pointer area")
    return loc, member["candidate_id"], box


def _scroll(loc, axis):
    return loc.evaluate("""(el,axis)=>{
      const s=el===document.body||el===document.documentElement?document.scrollingElement:el;
      const extent=axis==='x'?s.scrollWidth-s.clientWidth:s.scrollHeight-s.clientHeight;
      return {left:s.scrollLeft,top:s.scrollTop,extent,client_width:s.clientWidth,
        client_height:s.clientHeight,scroll_width:s.scrollWidth,scroll_height:s.scrollHeight,
        browser_time_ms:performance.now(),axis,
        position:axis==='x'?s.scrollLeft:s.scrollTop};
    }""", axis)


def _keys(rec, step):
    keys = step.get("capture_targets", list(rec.certificate["targets"]))
    if isinstance(keys, str):
        keys = list(rec.certificate["targets"])
    keys = set(keys)
    for condition in rec.plan["conditions"]:
        if set(step.get("capture_states", [])).intersection(condition["required_states"]):
            keys.update(condition["targets"])
            keys.update(condition["context_targets"])
    return sorted(keys)


def _capture(rec, step, loc, cid, axis, origin, index, label, states=None):
    before = _scroll(loc, axis)
    templates = list(states if states is not None else step.get("capture_states", []))
    iteration = {"input_action": step["action"], "input_target": step["target"],
                 "input_candidate_id": cid, "input_sample_index": index,
                 "input_phase": label,
                 "elapsed_input_ms": round((time.monotonic()-origin)*1000, 3),
                 "actual_scroll_before_capture": before}
    if templates:
        sample, _ = rec.record(templates, _keys(rec, step), iteration)
        after = _scroll(loc, axis)
        sample["input_observation"] = {"before_capture": before, "after_capture": after,
                                       "motion_during_capture": before["position"] != after["position"],
                                       "boundary": "facts/image may occur during motion; retained actual times are not a same-frame certificate"}
    return before


def _windows(value):
    if (not isinstance(value, list) or not value or
            any(isinstance(x, bool) or not isinstance(x, (int, float)) or x < 0 for x in value)
            or value != sorted(set(value))):
        raise ValueError("EVAL-INPUT-PLAN-GAP: sorted distinct nonnegative sample windows required")
    return value


def _drag_segment(page, start, end, move_steps, dwell_ms):
    """Physical CDP events, with release queued before waiting on move replies.

    Windows native scrollbar capture can postpone mouse-move acknowledgments
    until release. Sync mouse.move therefore deadlocks while holding that thumb.
    The pinned Playwright sync/async bridge is confined to this adapter. No DOM
    mutation occurs; every sampled destination is genuinely dragged and released.
    """
    session = page.context.new_cdp_session(page)

    async def dispatch():
        pending = []
        try:
            await session._impl_obj.send("Input.dispatchMouseEvent", {
                "type":"mousePressed", "x":start[0], "y":start[1],
                "button":"left", "buttons":1, "clickCount":1, "pointerType":"mouse"})
            for index in range(1,move_steps+1):
                fraction = index/move_steps
                x, y = start[0]+(end[0]-start[0])*fraction, start[1]+(end[1]-start[1])*fraction
                pending.append(asyncio.create_task(session._impl_obj.send("Input.dispatchMouseEvent", {
                    "type":"mouseMoved", "x":x, "y":y, "button":"left",
                    "buttons":1, "pointerType":"mouse"})))
                await asyncio.sleep(max(1,dwell_ms/move_steps)/1000)
        finally:
            pending.append(asyncio.create_task(session._impl_obj.send("Input.dispatchMouseEvent", {
                "type":"mouseReleased", "x":end[0], "y":end[1],
                "button":"left", "buttons":0, "clickCount":1, "pointerType":"mouse"})))
        await asyncio.wait_for(asyncio.gather(*pending),timeout=5)
    try:
        page._sync(asyncio.wait_for(dispatch(),timeout=8))
    finally:
        session.detach()


def release_link_outside(page):
    """Cancel a held link by real outside move/release, without native-drag deadlock."""
    session=page.context.new_cdp_session(page)
    async def dispatch():
        moved=asyncio.create_task(session._impl_obj.send('Input.dispatchMouseEvent',
            {'type':'mouseMoved','x':-10,'y':-10,'button':'left','buttons':1,'pointerType':'mouse'}))
        await asyncio.sleep(.01)
        released=asyncio.create_task(session._impl_obj.send('Input.dispatchMouseEvent',
            {'type':'mouseReleased','x':-10,'y':-10,'button':'left','buttons':0,'clickCount':1,'pointerType':'mouse'}))
        await asyncio.wait_for(asyncio.gather(moved,released),timeout=5)
    try:page._sync(asyncio.wait_for(dispatch(),timeout=8))
    finally:session.detach()


def run_input(rec, step):
    """Execute wheel or physical pointer drag and return acquisition diagnostics.

    Callers must retain an UNRESOLVED result as an acquisition gap. It is not a
    model verdict; successful finite input also does not prove semantic effect.
    """
    loc, cid, box = _target(rec, step["target"], step.get("member_index", 0))
    axis = step.get("axis", "y")
    if axis not in {"x", "y"}:
        raise ValueError("EVAL-INPUT-PLAN-GAP: axis must be x or y")
    initial = _scroll(loc, axis)
    if initial["extent"] <= 0:
        return {"status": "UNRESOLVED", "action": step["action"],
                "acquisition_gap": "bound target has no observable scroll range",
                "actual_initial_scroll": initial, "no_model_verdict": True}
    origin, observed = time.monotonic(), []
    first_sample = len(rec.samples)
    rec.action("physical_input_begin", declaration=step, candidate_id=cid,
               actual_initial_scroll=initial)
    if step["action"] == "wheel":
        fraction = step.get("delta_fraction")
        if (not isinstance(fraction, (int, float)) or isinstance(fraction, bool)
                or fraction == 0 or abs(fraction) > 1):
            raise ValueError("EVAL-INPUT-PLAN-GAP: wheel delta_fraction must be nonzero in [-1,1]")
        x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        rec.page.mouse.move(x, y)
        hit = loc.evaluate("""(el,p)=>{const h=document.elementFromPoint(p.x,p.y);
          return {target_hit:!!h&&(h===el||el.contains(h)),hit_tag:h?.tagName};}""", {"x":x,"y":y})
        if not hit["target_hit"]:
            return {"status":"UNRESOLVED", "action":"wheel", "acquisition_gap":"pointer does not hit bound scroll scope", "actual_hit_test":hit, "no_model_verdict":True}
        delta = initial["extent"]*fraction
        rec.page.mouse.wheel(delta if axis=="x" else 0, delta if axis=="y" else 0)
        rec.action("physical_wheel", candidate_id=cid, x=x, y=y, delta_pixels=delta,
                   axis=axis, actual_hit_test=hit, actual_scroll=_scroll(loc,axis))
        windows = _windows(step.get("sample_windows_ms", [0, 32, 64, 128, 256, 600]))
        for index, due in enumerate(windows):
            remaining = due-(time.monotonic()-origin)*1000
            if remaining > 0:
                rec.page.wait_for_timeout(remaining)
            states = list(step.get("capture_states", []))
            if index == 0:
                states.extend(step.get("before_capture_states", []))
            if index == len(windows)-1:
                states.extend(step.get("after_capture_states", []))
            observed.append(_capture(rec,step,loc,cid,axis,origin,index,"wheel_trajectory",states))
    elif step["action"] == "scrollbar_drag":
        positions = step.get("positions", [0, .25, .5, .75, 1])
        if (not isinstance(positions,list) or len(positions)<2 or
                any(isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<=v<=1 for v in positions)):
            raise ValueError("EVAL-INPUT-PLAN-GAP: explicit drag positions in [0,1] required")
        thumb_key = step.get("thumb_target")
        if thumb_key:
            _, _, thumb = _target(rec,thumb_key,step.get("member_index",0))
            start_x, start_y = thumb["x"]+thumb["width"]/2, thumb["y"]+thumb["height"]/2
            thumb_length = thumb["width"] if axis=="x" else thumb["height"]
            coordinate_basis = "bound visible thumb projection; actual physical movement must still be observed"
        else:
            client = initial["client_width"] if axis=="x" else initial["client_height"]
            full = initial["scroll_width"] if axis=="x" else initial["scroll_height"]
            track = box["width"] if axis=="x" else box["height"]
            thumb_length = track*client/full
            current = initial["position"]/initial["extent"]
            start_x = box["x"]+(track-thumb_length)*current+thumb_length/2 if axis=="x" else box["x"]+box["width"]/2
            start_y = box["y"]+(track-thumb_length)*current+thumb_length/2 if axis=="y" else box["y"]+box["height"]/2
            coordinate_basis = "physical track estimate from observed geometry; no thumb certification from estimate alone"
        track_length = box["width"] if axis=="x" else box["height"]
        travel = max(0,track_length-thumb_length)
        anchor = (start_x if axis=="x" else start_y)-travel*(initial["position"]/initial["extent"])
        for index,fraction in enumerate(positions):
            if thumb_key:
                _, _, actual_thumb = _target(rec,thumb_key,step.get("member_index",0))
                current_x = actual_thumb["x"]+actual_thumb["width"]/2
                current_y = actual_thumb["y"]+actual_thumb["height"]/2
            else:
                now = _scroll(loc,axis)
                current_x = anchor+travel*(now["position"]/now["extent"]) if axis=="x" else start_x
                current_y = anchor+travel*(now["position"]/now["extent"]) if axis=="y" else start_y
            x = anchor+travel*fraction if axis=="x" else start_x
            y = anchor+travel*fraction if axis=="y" else start_y
            rec.page.mouse.move(current_x,current_y)
            rec.action("physical_drag_segment_begin",candidate_id=cid,x=current_x,y=current_y,
                       destination_x=x,destination_y=y,coordinate_basis=coordinate_basis,
                       actual_scroll=_scroll(loc,axis))
            _drag_segment(rec.page,(current_x,current_y),(x,y),step.get("move_steps",4),
                          step.get("held_sample_wait_ms",40))
            rec.action("physical_drag_segment_released",candidate_id=cid,x=x,y=y,
                       requested_track_fraction=fraction,actual_scroll=_scroll(loc,axis),
                       boundary="actual destination sampled after physical release; not a held-thumb image")
            observed.append(_capture(rec,step,loc,cid,axis,origin,index,"drag_destination_after_release"))
        release_origin = time.monotonic()
        for index,due in enumerate(_windows(step.get("release_windows_ms",[0,100,400]))):
            remaining = due-(time.monotonic()-release_origin)*1000
            if remaining > 0:
                rec.page.wait_for_timeout(remaining)
            observed.append(_capture(rec,step,loc,cid,axis,origin,len(positions)+index,
                                     "released",step.get("release_capture_states",step.get("capture_states",[]))))
    else:
        raise ValueError("EVAL-INPUT-PLAN-GAP: supported actions are wheel and scrollbar_drag")
    final = _scroll(loc,axis)
    positions_observed = sorted({initial["position"], final["position"], *(x["position"] for x in observed)})
    moved = len(positions_observed)>1
    result = {"status":"OBSERVED" if moved else "UNRESOLVED", "action":step["action"],
              "target":step["target"], "axis":axis, "actual_initial_scroll":initial,
              "actual_final_scroll":final, "actual_positions":positions_observed,
              "no_model_verdict":True, "boundary":"finite physical input; target effect, complete phases and sample sufficiency are not certified"}
    if not moved:
        result["acquisition_gap"] = "physical input produced no observed scroll movement; input/handle/environment cause is not resolved"
        for sample in rec.samples[first_sample:]:
            sample["capture_status"] = "INCOMPLETE"
            sample.setdefault("acquisition_errors", []).append({
                "adapter":step["action"], "target":step["target"],
                "reason":"PHYSICAL_INPUT_RESPONSE_NOT_ESTABLISHED",
                "cause_status":"UNRESOLVED; not a model verdict"})
    rec.action("physical_input_result", result=result)
    return result
