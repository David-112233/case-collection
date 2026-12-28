"""case-270 GT 瑕疵修法试样：不改 GT，只在内存里替换样式并出对比图。2026-12-28 起 GT 已按右列改好，重跑时两列会相同；要重看对比请传入改前的 GT（提交 4c78de6f）。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
G=Path(sys.argv[1]); out=Path(sys.argv[2])
A=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
CSS="""
.label{color:rgba(255,255,255,.75)} .input.wireframe:checked+.wireframe{color:#000}
.base_panel.o-top::before{background:rgba(0,0,0,.45)}
@media (max-width:559px),(max-height:799px){
 body{perspective:calc(1000px * min(100vw / 560px, 100vh / 800px, 1))}
 .diorama{transform:scale3d(min(100vw / 560px, 100vh / 800px, 1),min(100vw / 560px, 100vh / 800px, 1),min(100vw / 560px, 100vh / 800px, 1)) rotateX(60deg) translateZ(140px)}
}"""
with sync_playwright() as p:
    b=p.chromium.launch(args=A)
    for w,h in [(1280,800),(1280,640),(1366,650),(375,667)]:
        ims=[]
        for css in ("",CSS):
            for click in (0,1):
                pg=b.new_page(viewport={"width":w,"height":h}); pg.mouse.move(w-3,h-3)
                pg.goto(G.as_uri(),wait_until="networkidle")
                if css: pg.add_style_tag(content=css)
                if click: pg.click("label"); pg.mouse.move(w-3,h-3)
                f=out/f"_t.png"; pg.screenshot(path=str(f)); ims.append(Image.open(f).convert("RGB")); f.unlink(); pg.close()
        s=Image.new("RGB",(2*w+10,2*h+10),"white")
        for i,im in enumerate(ims): s.paste(im,((i//2)*(w+10),(i%2)*(h+10)))
        s.save(out/f"gt_fix_options_{w}x{h}.png")
    b.close()
