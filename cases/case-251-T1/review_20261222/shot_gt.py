import json, sys, pathlib
from playwright.sync_api import sync_playwright
gt = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
vps = [(1920,1080),(1280,900),(1280,640),(768,1024),(640,900),(600,900),(500,800),(375,667),(320,568),(230,500)]
args = ["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=args)
    for w,h in vps:
        pg = b.new_page(viewport={"width":w,"height":h}, device_scale_factor=1)
        reqs=[]; errs=[]
        pg.on("requestfinished", lambda r: reqs.append((r.url[:90], r.resource_type)))
        pg.on("requestfailed", lambda r: reqs.append(("FAILED "+r.url[:90], r.resource_type)))
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(gt.as_uri(), wait_until="networkidle")
        pg.wait_for_timeout(800)
        info = pg.evaluate("""() => {
          const arts=[...document.querySelectorAll('article')].map(a=>{const r=a.getBoundingClientRect();
            const cs=getComputedStyle(a); const bc=getComputedStyle(a,'::before'); const h3=a.querySelector('h3').getBoundingClientRect();
            const h4=a.querySelector('h4').getBoundingClientRect(); const p=a.querySelector('p').getBoundingClientRect();
            return {x:r.x,y:r.y,w:r.width,h:r.height,radius:cs.borderRadius,beforeTransform:bc.transform,h3:[h3.x,h3.y,h3.width,h3.height],h4:[h4.x,h4.y,h4.width,h4.height],p:[p.x,p.y,p.width,p.height]}});
          return {scrollW:document.documentElement.scrollWidth, scrollH:document.documentElement.scrollHeight,
            fontKoho: document.fonts.check('16px koho'), fontsLoaded:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight),
            anims: document.getAnimations().length, arts}
        }""")
        info["reqs"]=reqs; info["errs"]=errs
        res[f"{w}x{h}"]=info
        pg.screenshot(path=str(out/f"gt_{w}x{h}.png"), full_page=False)
        pg.screenshot(path=str(out/f"gt_{w}x{h}_full.png"), full_page=True)
        pg.close()
    b.close()
(out/"measurements.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
for k,v in res.items():
    print(k, "scroll",v["scrollW"],v["scrollH"],"koho",v["fontKoho"],"anims",v["anims"],"errs",v["errs"])
    for a in v["arts"]: print("  ", round(a["x"]),round(a["y"]),round(a["w"]),round(a["h"]), a["radius"])
print(res["1280x900"]["reqs"]); print(res["1280x900"]["fontsLoaded"])
