"""GT-only finite real browser actions. Captures facts; never returns a verdict."""
from __future__ import annotations

import hashlib
import io
import json
import math
import time
from pathlib import Path

from PIL import Image

from ..acquisition_rehearsal import Recorder as BaseRecorder, SNAPSHOT, run_scenario as original_scenario

ROOT = Path(__file__).resolve().parents[4]

OBSERVE = """(groups) => {
 const snap = (""" + SNAPSHOT + """)(groups);
 for (const [key, members] of Object.entries(groups)) {
   const observations=snap.targets[key];
   for (let i=0;i<members.length;i++) {
     const el=document.querySelector(members[i].selector), o=observations[i];
     if(!el || o.status!=='CAPTURED') continue;
     o.layout={offset_width:el.offsetWidth,offset_height:el.offsetHeight,client_width:el.clientWidth,client_height:el.clientHeight};
     o.scroll={left:el.scrollLeft,top:el.scrollTop,width:el.scrollWidth,height:el.scrollHeight};
     o.control.checked='checked' in el?el.checked:null;
     if(members.length>64) {
       const keys=['content','display','visibility','opacity','backgroundColor','color','transform','fontSize'];
       o.computed_style=Object.fromEntries(keys.map(k=>[k,o.computed_style[k]]));
       for(const p of ['before','after'])o.pseudo[p]=Object.fromEntries(keys.map(k=>[k,o.pseudo[p][k]]));
       o.ancestry=o.ancestry.filter((a,j)=>j===0||a.opacity!=='1'||a.display==='none'||a.visibility!=='visible');
       o.capture_projection='full member inventory; compact cell/group style vector; viewport/owner image supplies visual context';
     }
   }
 }
 return snap;
}"""


class Recorder(BaseRecorder):
    def action(self, name, **observed):
        super().action(name, **observed)
        print("ACTION", name, len(self.samples), flush=True)

    def record(self, templates, keys, iteration=None, supplemental=False):
        if getattr(self,"stable_untimed",False) and not any(self.plan["state_templates"][state].get("timing") for state in templates):
            return super().record(templates,keys,iteration,supplemental)
        print("CAPTURE_BEGIN", len(self.samples), templates, flush=True)
        groups = {key: self.certificate["targets"][key]["members"] for key in keys}
        start = time.monotonic()
        # A JSON string avoids Playwright recursively treating millions of
        # cell fact fields as potential protocol object references.
        dom_started = time.monotonic()*1000
        snap = json.loads(self.page.evaluate("g=>JSON.stringify(("+OBSERVE+")(g))", groups))
        dom_finished = time.monotonic()*1000
        hit_config=self.plan["sampling"].get("hit_test")
        if hit_config and hit_config["target"] in groups:
            loc=self.page.locator(groups[hit_config["target"]][0]["selector"])
            snap["hit_test_grid"]=loc.evaluate("""(el,points)=>{const b=el.getBoundingClientRect();return points.map(p=>{
              const x=b.x+b.width*p[0],y=b.y+b.height*p[1],hit=document.elementFromPoint(x,y),link=hit?.closest('a');
              return {relative_point:p,x,y,hit_tag:hit?.tagName,link_href:link?.getAttribute('href'),
                owner_link:link===el||el.contains(link),target_contains_hit:!!hit&&(hit===el||el.contains(hit))};});}""",hit_config["relative_card_points"])
        sample_id = f"s{len(self.samples):04d}"
        image_started = time.monotonic()*1000
        png = self.page.screenshot(scale="css", animations="allow")
        image_finished = time.monotonic()*1000
        assets = [self.asset(png, sample_id + "-viewport.png", "viewport", sample_id=sample_id)]
        margin = self.plan["sampling"].get("context_margin_px", 16)
        candidates = {}
        for key, observations in snap["targets"].items():
            # All facts are retained. Large matrices use their complete board
            # image rather than thousands of redundant tiny image crops.
            if len(observations) > 64:
                continue
            for item in observations:
                if item["status"] != "CAPTURED" or item["is_native_option"] or not item["has_box"] or not item["intersects_viewport"]:
                    continue
                candidates.setdefault(item["candidate_id"], {"item": item, "keys": []})["keys"].append(key)
        with Image.open(io.BytesIO(png)) as full:
            for cid, value in candidates.items():
                b = value["item"]["box_viewport"]
                box = (max(0, math.floor(b["x"]-margin)), max(0, math.floor(b["y"]-margin)),
                       min(full.width, math.ceil(b["x"]+b["width"]+margin)), min(full.height, math.ceil(b["y"]+b["height"]+margin)))
                if box[2] <= box[0] or box[3] <= box[1]:
                    continue
                buf = io.BytesIO()
                full.crop(box).save(buf, format="PNG")
                assets.append(self.asset(buf.getvalue(), sample_id+"-"+hashlib.sha256(cid.encode()).hexdigest()[:16]+".png",
                                         "target_context", sample_id=sample_id, candidate_id=cid,
                                         logical_targets=value["keys"], pixel_box_viewport=list(box),
                                         target_fully_in_viewport=b["x"]>=0 and b["y"]>=0 and b["x"]+b["width"]<=full.width and b["y"]+b["height"]<=full.height))
        errors = [o for rows in snap["targets"].values() for o in rows if o["status"] != "CAPTURED"]
        sample = {"sample_id": sample_id, "state_templates": templates, "iteration": iteration or {},
                  "supplemental_view": supplemental, "snapshot": snap,
                  "stability": {"status": "OBSERVED_AT_ACTUAL_TIME", "elapsed_capture_ms": round((time.monotonic()-start)*1000, 3),
                                "boundary": "moving/timed states are not certified stable; image/fact timing is retained"},
                  "capture_status": "INCOMPLETE" if errors else "CAPTURED", "asset_ids": assets,
                  "action_log": list(self.actions), "acquisition_errors": errors}
        timed_states=[state for state in templates if self.plan['state_templates'][state].get('timing')]
        if len(timed_states)==1:
            state=timed_states[0];declaration=self.plan['state_templates'][state]['timing']
            origins=[(i,a) for i,a in enumerate(self.actions) if a.get('action')==declaration.get('origin_action') and a.get('observed_interval_ms')]
            if origins:
                index,trigger=origins[-1]
                sample['timed_observation']={'contract_version':'timed-observation/1.0','clock':'driver_monotonic_ms',
                    'state':state,'declaration':declaration,'trigger_action_index':index,
                    'trigger_interval_ms':trigger['observed_interval_ms'],
                    'dom_interval_ms':[dom_started,dom_finished],'image_interval_ms':[image_started,image_finished]}
        self.samples.append(sample)
        print("CAPTURE_END", sample_id, flush=True)
        return sample, png


def locator(rec, step):
    members = rec.certificate["targets"][step["target"]]["members"]
    index = step.get("member_index", 0)
    if not isinstance(index, int) or index < 0 or index >= len(members):
        raise ValueError("action member is not in the actual bound inventory")
    selected = members[index]
    loc = rec.page.locator(selected["selector"])
    if loc.count() != 1:
        raise ValueError("action target probe is not unique")
    return loc, selected["candidate_id"]


def point(rec, step):
    loc, cid = locator(rec, step)
    box = loc.bounding_box()
    if not box or not box["width"] or not box["height"]:
        raise ValueError("action target has no physical pointer area")
    pos = step.get("position") or {}
    if isinstance(pos, dict) and "locator_script" in pos:
        # Opt-in, case-frozen point locator (a JS arrow function file inside the
        # repository, hashed into the release via execution_support_paths). It
        # sees only the subject page and returns {x, y} in viewport CSS px, or
        # null; null is an evaluator-side gap, never a model failure.
        script = (ROOT / pos["locator_script"]).resolve()
        if not script.is_relative_to(ROOT) or script.suffix != ".js":
            raise ValueError("locator_script must be a repository .js file")
        found = rec.page.evaluate(script.read_text(encoding="utf-8"))
        if not isinstance(found, dict) or not isinstance(found.get("x"), (int, float)) or not isinstance(found.get("y"), (int, float)):
            raise ValueError("EVAL-LOCATOR-GAP: case point locator found no unique point")
        x, y = found["x"], found["y"]
        hit = rec.page.evaluate("p=>{const h=document.elementFromPoint(p.x,p.y);return {target_hit:!!h,hit_tag:h?.tagName,hit_id:h?.id,locator_audit:p.audit??null}}",
                                {"x": x, "y": y, "audit": found.get("audit")})
        return x, y, cid, hit
    if isinstance(pos, dict) and "x_fraction" in pos:
        x, y = box["x"]+box["width"]*pos["x_fraction"], box["y"]+box["height"]*pos.get("y_fraction", 0.5)
    elif isinstance(pos, dict) and "x" in pos and "y" in pos:
        x, y = pos["x"], pos["y"]
    else:
        x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
    hit = loc.evaluate("""(el,p)=>{const hit=document.elementFromPoint(p.x,p.y);return {
       target_hit:!!hit&&(el===hit||el.contains(hit)||el.control===hit||hit.control===el),
       hit_tag:hit?.tagName,hit_id:hit?.id,target_tag:el.tagName,checked:el.checked??null};}""", {"x":x,"y":y})
    return x, y, cid, hit


def act(rec, step):
    action = step["action"]
    info = {"declaration": step}
    if action in {"wheel", "scrollbar_drag"}:
        from .scroll_inputs import run_input
        result = run_input(rec, step)
        if result["status"] == "UNRESOLVED":
            raise ValueError("EVAL-PHYSICAL-INPUT-GAP: " + result["acquisition_gap"])
        return
    if action in {"hover", "click"}:
        x, y, cid, hit = point(rec, step)
        rec.page.mouse.move(x, y)
        if action == "click":
            click_started = time.monotonic()*1000
            rec.page.mouse.click(x, y)
            info["observed_interval_ms"]=[click_started,time.monotonic()*1000]
        info.update(candidate_id=cid, x=x, y=y, actual_hit_test=hit)
    elif action == "press":
        value = step.get("value")
        if value == "Tab" and step.get("target"):
            loc,cid=locator(rec,step)
            for attempt in range(step.get("max_tabs",30)):
                rec.page.keyboard.press("Tab")
                if loc.evaluate("el=>document.activeElement===el"):
                    info.update(candidate_id=cid,actual_focus_verified=True,tabs=attempt+1)
                    rec.action(action,**info)
                    return
            raise ValueError("EVAL-FOCUS-GAP: real Tab did not reach the declared target")
        if step.get("target") and value != "pointer_up":
            x, y, cid, hit = point(rec, step)
            rec.page.mouse.move(x, y)
            info.update(candidate_id=cid, actual_hit_test=hit)
        if value == "pointer_down":
            rec.page.mouse.down()
            rec.held_link = info.get("actual_hit_test", {}).get("target_tag") == "A"
        elif value == "pointer_up":
            rec.page.mouse.up()
            rec.held_link = False
        else:
            rec.page.keyboard.press(str(value))
    elif action == "pointer_outside":
        if getattr(rec,"held_link",False):
            from .scroll_inputs import release_link_outside
            release_link_outside(rec.page)
            rec.held_link=False
            info["physical_release_outside"] = True
        else:
            rec.page.mouse.move(-10, -10)
    elif action == "wait":
        rec.page.wait_for_timeout(step.get("ms", step.get("value", 0)))
    elif action == "viewport":
        rec.page.set_viewport_size(step["value"])
    elif action == "reset_page":
        rec.page.reload(wait_until="load")
        rec.page.evaluate("async()=>{await document.fonts.ready}")
    elif action == "scroll_into_view":
        loc, cid = locator(rec, step)
        loc.scroll_into_view_if_needed()
        info.update(candidate_id=cid, actual_box=loc.bounding_box())
    elif action == "scroll":
        loc, cid = locator(rec, step)
        axis, fraction = step.get("axis", "y"), step.get("position", 0)
        pixels = step.get("position_px")
        if pixels is not None and (not isinstance(pixels, (int, float)) or pixels < 0):
            raise ValueError("scroll position_px must be nonnegative")
        if not isinstance(fraction, (int, float)) or not 0 <= fraction <= 1:
            raise ValueError("scroll fraction must be explicitly between zero and one")
        observed = loc.evaluate("""(el,p)=>{const root=el===document.body||el===document.documentElement;
          const sc=root?document.scrollingElement:el;
          const extent=p.axis==='x'?sc.scrollWidth-sc.clientWidth:sc.scrollHeight-sc.clientHeight;
          const offset=p.pixels===null?extent*p.f:p.pixels;
          sc.scrollTo({left:p.axis==='x'?offset:sc.scrollLeft,top:p.axis==='y'?offset:sc.scrollTop,behavior:'instant'});
          return {extent,left:sc.scrollLeft,top:sc.scrollTop,method:'browser scrollTo; actual scroll-driven styles, not CSS override'};
        }""", {"axis":axis,"f":fraction,"pixels":pixels})
        info.update(candidate_id=cid, actual_scroll=observed)
    elif action == "unsupported":
        raise ValueError("EVAL-ADAPTER-GAP: "+step.get("reason", "declared route needs another supported environment/adapter"))
    elif action != "capture":
        raise ValueError("EVAL-ADAPTER-GAP: unknown action")
    rec.action(action, **info)


def run_scenario(rec, name):
    scenario = rec.plan["scenarios"][name]
    if scenario.get("viewport"):
        rec.page.set_viewport_size(scenario["viewport"])
    if scenario.get("requires_environment") and scenario.get("unavailable_reason"):
        raise ValueError("EVAL-ENVIRONMENT-BRANCH-NOT-TESTED: " + scenario["unavailable_reason"])
    if scenario["driver"] == "capture_initial":
        rec.clean()
        rec.page.evaluate("()=>{scrollTo(0,0);for(const a of document.getAnimations()){if(a.timeline===document.timeline){a.pause();a.currentTime=0;}}}")
        templates=[key for key,value in rec.plan["state_templates"].items() if value["scenario"]==name]
        keys=scenario.get("capture_targets",list(rec.certificate["targets"]))
        sample,_=rec.record(templates,keys)
        dimensions=rec.page.evaluate("()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,vw:innerWidth,vh:innerHeight})")
        positions={(max(0,min(x,dimensions["width"]-dimensions["vw"])),max(0,min(y,dimensions["height"]-dimensions["vh"])))
            for x in range(0,max(dimensions["width"],dimensions["vw"]),dimensions["vw"])
            for y in range(0,max(dimensions["height"],dimensions["vh"]),dimensions["vh"])}-{(0,0)}
        if len(positions)>100:raise ValueError("EVAL-CAPTURE-LIMIT: document needs more than 100 tiles")
        for x,y in sorted(positions):
            rec.page.evaluate("p=>scrollTo(p.x,p.y)",{"x":x,"y":y})
            rec.action("supplemental_scroll_view",x=x,y=y)
            rec.record(templates,keys,supplemental=True)
        rec.page.evaluate("()=>scrollTo(0,0)")
        rec.clean()
        return {"scenario":name,"restore":"PASS","viewport_tiles":len(positions)+1,
                "boundary":"document-time animations paused only for static sampling; progress timelines observed at actual scroll"}
    if scenario["driver"] == "hover_then_leave_each" and "settle_ms" in scenario:
        keys = scenario["capture_targets"]
        phases = {v["phase"]:k for k,v in rec.plan["state_templates"].items() if v["scenario"] == name}
        for member in rec.certificate["targets"][scenario["group"]]["members"]:
            loc = rec.page.locator(member["selector"])
            alignment=scenario.get('scroll_alignment')
            if alignment is None:loc.scroll_into_view_if_needed()
            elif alignment=='center':loc.evaluate("el=>el.scrollIntoView({block:'center',inline:'center',behavior:'instant'})")
            else:raise ValueError('Unsupported declared hover scroll alignment')
            rec.clean()
            rec.page.wait_for_timeout(scenario["settle_ms"])
            iteration = {"member_id":member["candidate_id"],"cycle_id":member["candidate_id"]}
            rec.action("pointer_outside_before",member_id=member["candidate_id"])
            rec.record([phases["before"]],keys,iteration)
            loc.hover()
            rec.action("hover",member_id=member["candidate_id"],actual_hover=loc.evaluate("el=>el.matches(':hover')"))
            rec.page.wait_for_timeout(scenario["settle_ms"])
            rec.record([phases["entered"]],keys,iteration)
            rec.clean()
            rec.page.wait_for_timeout(scenario["settle_ms"])
            rec.action("leave",member_id=member["candidate_id"],actual_hover=loc.evaluate("el=>el.matches(':hover')"))
            rec.record([phases["left"]],keys,iteration)
        return {"scenario":name,"restore":"PASS","actual_members":len(rec.certificate["targets"][scenario["group"]]["members"])}
    if scenario["driver"] != "action_sequence":
        return original_scenario(rec, name)
    keys = scenario.get("capture_targets", list(rec.certificate["targets"]))
    if isinstance(keys, str):
        keys = list(rec.certificate["targets"])
    current_member = None
    for index, step in enumerate(scenario["steps"]):
        act(rec, step)
        if step.get("target") and "member_index" in step:
            current_member = rec.certificate["targets"][step["target"]]["members"][step["member_index"]]["candidate_id"]
        states = step.get("capture_states", [])
        if states and step["action"] not in {"wheel", "scrollbar_drag"}:
            needed=set(keys)
            for condition in rec.plan["conditions"]:
                if set(states).intersection(condition["required_states"]):
                    needed.update(condition["targets"])
                    needed.update(condition["context_targets"])
            rec.record(states, sorted(needed), {"step_index":index, "member_id":current_member, "cycle_id":current_member,
                                     "observation_label":step.get("observation_label")})
    rec.page.mouse.up()
    rec.clean()
    return {"scenario":name, "restore":"PASS", "restore_method":"dispose isolated page after retaining actual reset observations",
            "steps_executed":len(scenario["steps"]), "capture_boundary":"actual facts and finite stated paths only; no semantic sufficiency verdict"}
