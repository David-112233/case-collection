"""Case-266: where the switches, their names, the card and the burger are, and the real pointer operations on them.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the detail
renders (detail_render.py), identical for GT and every model output. Names are found by the eight texts the input gives,
everything else from screenshot pixels (case_scene.py); no class, id or DOM structure is used.
Every operation always finishes, so each state is captured: a switch that cannot be found is clicked where it should be
(left of its name), a name that is not on the page is skipped; the points used are logged.
all_on / all_off read the present side of every knob first, so a page with other defaults still ends all on or all off.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:" runs the
named operation; every other step goes to the shared driver unchanged (interface as in the other R02 cases).
Written 2026-12-28 before any case-266 model output existed.
"""
import case_scene

VERSION = "case266-actions/1.0"
NAMES = ["Patty", "Onion", "Ketchup", "Lettuce", "Cheese", "Mustard", "Tomato", "Pickles"]
DEFAULT_ON = {"Patty", "Lettuce", "Cheese", "Tomato", "Pickles"}
CORNER_GAP = 4
_INSTALLED = False
USED = []                        # (what, point, source) of the operations run in this process

# Visible text runs whose text is one of the names (any case), with their style. Reads text and style only.
TEXTS = r"""(names)=>{const want=new Map(names.map(n=>[n.toLowerCase(),n]));const out=[];
 const roots=[document];for(let i=0;i<roots.length;i++)for(const e of roots[i].querySelectorAll('*'))if(e.shadowRoot)roots.push(e.shadowRoot);
 for(const root of roots){const walk=document.createTreeWalker(root===document?document.documentElement:root,NodeFilter.SHOW_TEXT);
  while(walk.nextNode()){const t=walk.currentNode,raw=t.data.replace(/\s+/g,' ').trim(),name=want.get(raw.toLowerCase());
   if(!name||!t.parentElement||['SCRIPT','STYLE','TITLE'].includes(t.parentElement.tagName))continue;
   const r=document.createRange();r.selectNodeContents(t);const b=r.getBoundingClientRect(),s=getComputedStyle(t.parentElement);
   if(b.width<2||b.height<2||s.visibility!=='visible')continue;
   let o=1;for(let e=t.parentElement;e;e=e.parentElement)o*=Number(getComputedStyle(e).opacity);
   if(o<0.05)continue;
   out.push({name,text:raw,box:[b.left,b.top,b.right,b.bottom],colour:s.color,weight:Number(s.fontWeight),size:parseFloat(s.fontSize)*(t.parentElement.currentCSSZoom||1),
             transform:s.textTransform,opacity:o,family:s.fontFamily});}}
 return out;}"""


def outside(page):
    size = page.viewport_size
    page.mouse.move(size["width"] - CORNER_GAP, size["height"] - CORNER_GAP)


def shot(page):
    return case_scene.load(page.screenshot())


def look(page):
    """Everything located in the present picture; the pointer should already be away."""
    return case_scene.scene(shot(page), page.evaluate(TEXTS, NAMES), NAMES)


def switch_point(facts, name):
    row = facts["rows"].get(name)
    if not row:
        return None, "no_name"
    if row.get("track"):
        x1, y1, x2, y2 = row["track"]["box"]
        return [(x1 + x2) / 2, (y1 + y2) / 2], "track"
    x1, y1, x2, y2 = row["text"]["box"]
    return [max(2, x1 - 1.5 * (y2 - y1)), (y1 + y2) / 2], "left_of_name"


def name_point(facts, name):
    row = facts["rows"].get(name)
    if not row:
        return None, "no_name"
    x1, y1, x2, y2 = row["text"]["box"]
    return [(x1 + x2) / 2, (y1 + y2) / 2], "name"


def burger_point(facts):
    box = facts.get("burger") or facts.get("card") or facts["right_part"]
    return [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2], "burger" if facts.get("burger") else "beside_list"


def press(page, name, on="switch", wait=500, leave=True):
    point, source = (switch_point if on == "switch" else name_point)(look(page), name)
    USED.append((on + ":" + name, point, source))
    if point:
        page.mouse.click(*point)
    page.wait_for_timeout(wait)
    if leave:
        outside(page); page.wait_for_timeout(200)
    return source


def side(facts, name):
    """True on, False off, None unknown."""
    row = facts["rows"].get(name) or {}
    return (row.get("track") or {}).get("on")


def set_all(page, wanted):
    facts = look(page)
    for name in NAMES:
        now = side(facts, name)
        if (name in DEFAULT_ON if now is None else now) != wanted:
            press(page, name, wait=150)
    page.wait_for_timeout(1000)


def run(page, operation):
    """leave | fresh | all_on | all_off | hover_switch | hover_name | hover_burger | click_<Name> | name_<Name> | quick_<Name>"""
    verb, _, name = operation.partition("_")
    if operation == "leave":
        outside(page); page.wait_for_timeout(400)
    elif operation == "fresh":
        page.reload(wait_until="load"); page.evaluate("async()=>{await document.fonts.ready}")
        outside(page); page.wait_for_timeout(500)
    elif operation in ("all_on", "all_off"):
        set_all(page, operation == "all_on")
    elif verb == "hover":
        facts = look(page)
        point, source = burger_point(facts) if name == "burger" else (switch_point if name == "switch" else name_point)(facts, "Patty")
        USED.append((operation, point, source))
        if point:
            page.mouse.move(*point)
        page.wait_for_timeout(500)
        return source
    elif verb == "click" and name in NAMES:
        press(page, name, wait=600)
    elif verb == "name" and name in NAMES:
        press(page, name, "name", wait=600)
    elif verb == "quick" and name in NAMES:
        press(page, name, wait=100, leave=False)
    else:
        raise ValueError("Unknown case-266 operation: " + operation)


def install():
    global _INSTALLED
    if _INSTALLED:
        return True
    from scripts.eval_rules_generation.preparation.multi_case import driver
    original = driver.act

    def act(rec, step):
        value = step.get("value")
        if step.get("action") == "press" and isinstance(value, str) and value.startswith("case:"):
            before = len(USED)
            run(rec.page, value[5:])
            rec.action("press", declaration=step, case_action={"operation": value[5:], "implementation": VERSION,
                                                               "points": [list(u) for u in USED[before:]]})
            return
        return original(rec, step)
    act.__wrapped__ = original
    driver.act = act
    _INSTALLED = True
    return True
