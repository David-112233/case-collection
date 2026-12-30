"""case-486 近似画面：用 Pillow 按样式计算（不是浏览器截图）。
用法: python sim.py <照片文件> <输出.png> <宽> <高> [fit]    fit = 边长取 min(80vh, 80vw)，即 GT 的做法"""
import re,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageDraw
photo,out,W,H=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);fit='fit' in sys.argv
F=next(p for p in(Path(__file__).resolve().parents[1]/'source.html',Path('/mnt/project-files/case-screening/rescued/C408/source.html')) if p.exists())
t=F.read_text(encoding='utf-8');css=re.search(r'<style>(.*?)</style>',t,re.S)[1]
rules=[([s.strip() for s in a.split(',')],dict((k.strip(),v.strip()) for k,v in(d.split(':',1) for d in b.split(';') if ':' in d))) for a,b in re.findall(r'([^{}]+)\{([^{}]*)\}',css)]
P=Image.open(photo).convert('RGB')
def cover(w,h):
    s=max(w/P.width,h/P.height);r=P.resize((round(P.width*s),round(P.height*s)),Image.LANCZOS);x=(r.width-w)//2;y=(r.height-h)//2;return r.crop((x,y,x+w,y+h))
def hue(a,d):
    c,s=math.cos(math.radians(d)),math.sin(math.radians(d))
    M=np.array([[.213+c*.787-s*.213,.715-c*.715-s*.715,.072-c*.072+s*.928],[.213-c*.213+s*.143,.715+c*.285+s*.140,.072-c*.072-s*.283],[.213-c*.213-s*.787,.715-c*.715+s*.715,.072+c*.928+s*.072]]);return np.clip(a@M.T,0,1)
def sat(a,s):
    M=np.array([[.213+.787*s,.715-.715*s,.072-.072*s],[.213-.213*s,.715+.285*s,.072-.072*s],[.213-.213*s,.715-.715*s,.072+.928*s]]);return np.clip(a@M.T,0,1)
S=round(min(.8*H,.8*W) if fit else .8*H);y0=round((H-S)/2);x0=max(8,round((W-S)/2))
page=np.asarray(cover(W,H),float)/255;cw=max(W,x0+S);big=np.zeros((H,cw+40,3));big[:,:W]=page;big[:,W:]=.5;page=big
g=[(144,83,100,.7),(32,58,67,.4),(15,32,39,.7)]
u=(np.arange(S)+.5)/S;pm=np.array([[r*a/255,gg*a/255,b*a/255,a] for r,gg,b,a in g]);col=np.stack([np.interp(u,[0,.5,1],pm[:,k]) for k in range(4)],1)
ys,xs=slice(y0,y0+S),slice(x0,x0+S)
page[ys,xs]=page[ys,xs]*(1-col[:,None,3:])+col[:,None,:3]
B=S+40;o=np.full((H+40,max(cw,W)+80,3),.5);o[20:20+H,20:20+W]=np.asarray(cover(W,H),float)/255  # 照片固定在窗口上，每块玻璃透出原位的那一部分
ph=Image.fromarray((o[y0:y0+B,x0:x0+B]*255).round().astype('uint8'))
def val(e):
    e=e.strip();n=sum(float(q)*(B/100 if z=='%' else 1)*(-1 if sg=='-' else 1) for sg,q,z in re.findall(r'([+-]?)\s*([\d.]+)(px|%)',e.replace('calc','')));return n
def pts(p):
    i=p[p.index('(')+1:p.rindex(')')];r=[]
    for q in i.split(','):
        a=re.findall(r'calc\([^)]*\)|[\d.]+(?:px|%)?',q.strip());r.append((val(a[0]),val(a[1])))
    return r
cache={}
for cl in re.findall(r'<div class="content ([^"]+)"',t):
    c={'content',*cl.split()};best={}
    for i,(ss,d) in enumerate(rules):
        for s in ss:
            q=s.split('.')
            if q[0]=='' and set(q[1:])<=c:
                for k,v in d.items():
                    if (len(q),i)>=best.get(k,((0,0),))[0]: best[k]=((len(q),i),v)
    f=best['filter'][1]
    if f not in cache:
        a=None;im=ph
        for n,v in re.findall(r'([\w-]+)\(([-\d.]+)',f):
            v=float(v)
            if n=='blur': im=im.filter(ImageFilter.GaussianBlur(v));a=np.asarray(im,float)/255
            elif n=='hue-rotate': a=hue(a,v)
            elif n=='saturate': a=sat(a,v/100)
            elif n=='contrast': a=np.clip((a-.5)*v/100+.5,0,1)
        cache[f]=a
    m=Image.new('L',(B*4,B*4));ImageDraw.Draw(m).polygon([(x*4,y*4) for x,y in pts(best['clip-path'][1])],fill=255)
    m=np.asarray(m.resize((B,B),Image.BOX),float)[20:20+S,20:20+S,None]/255
    page[ys,xs]=page[ys,xs]*(1-m)+cache[f][20:20+S,20:20+S]*m
Image.fromarray((page[:,:W]*255).round().astype('uint8')).save(out)
if cw>W: print('页面横向溢出',x0+S-W,'px')
