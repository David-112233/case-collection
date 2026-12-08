"""Finite physical pointer search on an already identified target.

Geometry selects a hit point, never object identity or correctness. No forced
state or DOM/CSS mutation. Failure is an evaluator gap, not a model verdict.
"""
import json
from .multi_capture import guarded_locator, _point

POINT_JS=r'''el=>{
 const labels=[...(el.labels||[])];
 const owners=[el,...labels];
 const rects=owners.flatMap(n=>[...n.getClientRects(),...[...n.querySelectorAll('*')].flatMap(c=>[...c.getClientRects()])]);
 let tested=0;
 for(const r of rects){
  const l=Math.max(0,r.left),t=Math.max(0,r.top),rr=Math.min(innerWidth,r.right),bb=Math.min(innerHeight,r.bottom);
  if(rr<=l||bb<=t)continue;
  for(const fy of [.5,.2,.8,.05,.95])for(const fx of [.5,.2,.8,.05,.95]){
   const x=l+(rr-l)*fx,y=t+(bb-t)*fy,h=document.elementFromPoint(x,y);tested++;
   const label=h?.closest('label');
   const associated=!!label&&label.control===el;
   // A label's interactive descendant does not activate its labelled control.
   const nestedInteractive=associated&&h.closest('a,button,input,select,textarea')&&h!==el;
   if(h&&!nestedInteractive&&(h===el||el.contains(h)||el.control===h||h.control===el||associated))return {x,y,target_hit:true,
    hit_tag:h.tagName,hit_id:h.id,target_tag:el.tagName,checked:el.checked??null,tested_points:tested,
    associated_label_hit:associated,label_for:associated?label.htmlFor:null,
    method:'actual own/descendant or native associated-label rects and elementFromPoint; no CSS/DOM mutation'};
  }
 }
 return {target_hit:false,tested_points:tested,reason:'No physical hit found in finite own/descendant/associated-label rect grid; not proof of model failure'};
}'''

def point(rec,step):
    if step.get('position'):
        result=_point(rec,step)
        if not result[3]['target_hit']:
            raise ValueError('EVAL-PHYSICAL-EXPLICIT-POINT-UNREACHED: '+step['target'])
        return result
    loc,cid=guarded_locator(rec,step)
    hit=loc.evaluate(POINT_JS)
    if not hit['target_hit']:
        raise ValueError('EVAL-PHYSICAL-TARGET-UNREACHED: '+step['target']+' '+json.dumps(hit))
    return hit['x'],hit['y'],cid,hit
