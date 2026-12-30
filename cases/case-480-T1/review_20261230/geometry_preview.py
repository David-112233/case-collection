"""按样式数值推算画面（numpy + PIL，不是浏览器截图）。用法：geometry_preview.py gt.html out.png W H"""
import sys,re,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops
f,out,W,H=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); S=2
h=open(f,encoding='utf-8').read()
A=lambda *a:np.array(a,float)
hx=lambda c:tuple(int(c[i:i+2],16) for i in(1,3,5))
def lerp(a,b,t): t=np.clip(t,0,1)[...,None]; return A(*a)*(1-t)+A(*b)*t
yy,xx=np.mgrid[0:H*S,0:W*S]; yy=(yy+.5)/S; xx=(xx+.5)/S
img=Image.fromarray(lerp(hx('#010040'),hx('#002699'),yy/H).astype('uint8'))
d=ImageDraw.Draw(img); cx,cy=W/2,H/2
def proj(p,o=(cx,cy)): k=400/(400-p[2]); return ((o[0]+(p[0]-o[0])*k),(o[1]+(p[1]-o[1])*k))
def clip(P,zn=399):
    r=[]
    for i,p in enumerate(P):
        q=P[i-1]
        if (p[2]<zn)!=(q[2]<zn):
            t=(zn-q[2])/(p[2]-q[2]); r.append(tuple(q[j]+(p[j]-q[j])*t for j in range(3)))
        if p[2]<zn: r.append(p)
    return r
nl=0;big=[]
for x,y,z in re.findall(r'class="star" style="left: ([\d.]+)%; top: ([\d.]+)%; transform: translateZ\((-?[\d.]+)px',h):
    x,y,z=float(x)*W/100,float(y)*H/100,float(z); c=proj((x+1,y+1,z)); r=400/(400-z)
    d.ellipse([(c[0]-r)*S,(c[1]-r)*S,(c[0]+r)*S,(c[1]+r)*S],fill=hx('#ffffdb'))
for x,y,z in re.findall(r'class="line" style="left: ([\d.]+)%; top: ([\d.]+)%; transform: translateZ\((-?[\d.]+)px',h):
    x,y,z=float(x)*W/100,float(y)*H/100+15,float(z)
    P=clip([(x,y,z-15),(x+4,y,z-15),(x+4,y,z+15),(x,y,z+15)])
    if len(P)<3: continue
    Q=[proj(p) for p in P]
    if min(q[0] for q in Q)<W and max(q[0] for q in Q)>0 and min(q[1] for q in Q)<H and max(q[1] for q in Q)>0:
        nl+=1
        if z>300: big.append((x,y,z))
    d.polygon([(a*S,b*S) for a,b in Q],fill=hx('#ffffdb'))
# 玻璃反光
def over(img,col,al): # al 0..1 array
    a=np.asarray(img,float); return Image.fromarray((a*(1-al[...,None])+A(*col)*al[...,None]).round().astype('uint8'))
for w,hh,r in((100,.5,100),(50,.2,180)):
    hh*=H; x0=W-r-w; X=xx+math.tan(math.radians(30))*(yy-hh/2)
    p=np.clip(yy/hh,1e-6,1)**(math.log(.5)/math.log(.3))
    img=over(img,(255,255,255),np.where((X>=x0)&(X<x0+w)&(yy<hh),.2*(1-p),0))
d=ImageDraw.Draw(img)
for left,a in((80,-6),(W-100,6)):
    ox,oy=left+10,H-10; t=math.radians(a)
    P=[(left,-10),(left+20,-10),(left+20,H-10),(left,H-10)]
    d.polygon([((ox+(x-ox)*math.cos(t)-(y-oy)*math.sin(t))*S,(oy+(x-ox)*math.sin(t)+(y-oy)*math.cos(t))*S) for x,y in P],fill=hx('#01b2b2'))
# 控制台平面：宽 1.5W，高 350，另留 60 余量
K=3; M=60; SW,SH=int(1.5*W)+2*M,350+2*M; OX,OY=M+.25*W,M   # stage 坐标 -> 图层坐标
L=Image.new('RGBA',(SW*K,SH*K),(0,0,0,0))
def mask(fn): m=Image.new('L',L.size,0); fn(ImageDraw.Draw(m)); return m
P=lambda x,y:((x+OX)*K,(y+OY)*K)
def fill(m,col,op=1):
    global L
    if op<1: m=m.point(lambda v:int(v*op))
    if isinstance(col,Image.Image): lay=col.convert('RGBA')
    else: lay=Image.new('RGBA',L.size,tuple(col)+(255,))
    lay.putalpha(m); L=Image.alpha_composite(L,lay)
def glow(m,col,blur,op=1): fill(ImageChops.subtract(m.filter(ImageFilter.GaussianBlur(blur/2*K)),m),col,op)
ly,lx=np.mgrid[0:SH*K,0:SW*K]; sx=(lx+.5)/K-OX; sy=(ly+.5)/K-OY
grad=lambda a:Image.fromarray(a.astype('uint8'))
def ell(x0,y0,w,h,rx,ry):
    m=(sx>=x0)&(sx<x0+w)&(sy>=y0)&(sy<y0+h); dx=np.maximum(np.maximum(x0+rx-sx,sx-(x0+w-rx)),0)/rx; dy=np.maximum(y0+ry-sy,0)/ry
    return Image.fromarray(((m&(dx*dx+dy*dy<=1))*255).astype('uint8'))
BW=1.5*W; bx=-.25*W; r=np.hypot((sx-W/2)/(BW/2),(sy-150)/150)/math.sqrt(2)
fill(ell(bx,0,BW,300,BW/2,150),grad(lerp(hx('#03fdfd'),hx('#42b7f9'),r)))
fill(ell(bx,270,BW,100,BW/2,50),hx('#2094c7'))
C=hx('#03fdfd'); m0=W/2-300
mon=mask(lambda q:(q.rounded_rectangle([*P(m0,0),*P(m0+600,150)],20*K,fill=255,corners=(True,True,False,False))))
glow(mon,C,10); fill(mon,C)
inn=mask(lambda q:q.rounded_rectangle([*P(m0+10,10),*P(m0+590,150)],10*K,fill=255,corners=(True,True,False,False)))
fill(inn,grad(lerp(hx('#011D43'),hx('#000B27'),(sy-10)/140)))
def tilt(x0,y0,w,hh,ox,oy): # rotateX(-40)，父元素 perspective 400，原点 ox,oy
    q=[]
    for x,y in((x0,0),(x0+w,0),(x0+w,hh),(x0,hh)):
        c,s=math.cos(math.radians(-40)),math.sin(math.radians(-40)); X=(x,y0+y*c,y*s); k=400/(400-X[2]); q.append(P(ox+(x-ox)*k,oy+(X[1]-oy)*k))
    return mask(lambda dd:dd.polygon(q,fill=255))
t=tilt(m0,150,600,50,W/2,75)
px,py=m0+10,10 # padding 盒原点
# 右侧细框
rf=mask(lambda q:(q.arc([*P(px+580-10-41+21,py+20),*P(px+570,py+40)],270,0,fill=255,width=K),q.line([*P(px+529,py+20.5),*P(px+560,py+20.5)],fill=255,width=K),q.line([*P(px+569.5,py+30),*P(px+569.5,py+20+113)],fill=255,width=K)))
sp=float(re.search(r'0 0 10px ([\d.]+)px #03fdfd',h)[1]); a,b=px+529,py+21
fill(rf,C)
dot=lambda e:mask(lambda q:q.ellipse([*P(a-2.5-e,b-2.5-e),*P(a+2.5+e,b+2.5+e)],fill=255))
fill(dot(sp).filter(ImageFilter.GaussianBlur(5*K)),C); fill(dot(0),C)
fill(mask(lambda q:q.rectangle([*P(px+568,py+20+93),*P(px+572,py+20+113)],fill=255)),C)
for n in range(1,31):
    x=px+10+(30-n)*6; m=mask(lambda q:q.rectangle([*P(x,py+10),*P(x+4,py+26)],fill=255)); glow(m,C,8,n/30); fill(m,C,n/30)
hs=[float(v) for v in re.findall(r'nth-child\(\d\) \{\n  height: ([\d.]+)px',h)]; assert len(hs)==7
for i,v in enumerate(hs):
    x=px+580-28-100+i*(100-8)/6; y1=py+130; p=np.clip((sy-(y1-v))/v,1e-6,1)**(math.log(.5)/math.log(.3))
    fill(mask(lambda q:q.rectangle([*P(x,y1-v),*P(x+8,y1)],fill=255)),grad(lerp(hx('#f2b141'),hx('#27b6a8'),p)))
ux,uy=px+40+27,py+140-24-27
def ring(R,w,dash,rot,col,o=(ux,uy),per=None):
    m=np.zeros(sx.shape,bool); rr=np.hypot(sx-o[0],sy-o[1]); an=(np.degrees(np.arctan2(sy-o[1],sx-o[0]))-rot)%360
    s=np.radians(an)*R; m=(abs(rr-R)<=w/2)&dash(s); im=Image.fromarray((m*255).astype('uint8'))
    glow(im,C,20,.5); fill(im,col)
o1=float(re.search(r'\.circle1 \{[^}]*rotateZ\((-?[\d.]+)deg',h)[1]); o2=float(re.search(r'\.circle2 \{[^}]*rotateZ\((-?[\d.]+)deg',h)[1])
ring(26,2,lambda s:s>=0,0,hx('#016666'),(ux,uy)); fill(mask(lambda q:q.ellipse([*P(ux-5,uy-5),*P(ux+5,uy+5)],fill=255)),C)
dd=lambda s:(s%72)<36
ring(36,6,dd,o1,C); ring(20,4,dd,o2,hx('#019999'))
gx,gy=px+290-150,py+70-76.5; t2=math.radians(20); gc=(gx+150-20*math.sin(t2),gy+75+20*math.cos(t2))
u=((sx-gc[0])*math.cos(t2)+(sy-gc[1])*math.sin(t2)+64)/128
ring(64,10,lambda s:s>=.64*237.17,20,grad(lerp(hx('#77ff01'),hx('#fd0f13'),u)),gc)
nd=mask(lambda q:q.rectangle([*P(gx+146.5-50,gy+98.5),*P(gx+146.5,gy+101.5)],fill=255)); glow(nd,C,10); fill(nd,C)
glow(t,C,10); fill(t,C)
q0=400/397; sxy=lambda x,y:(W/2+(x-W/2)*q0,175+(y-175)*q0)
sl=(W/2-150,350-102-30); sr=lambda x,y,w,hh:mask(lambda q:q.rectangle([*P(*sxy(x,y)),*P(*sxy(x+w,y+hh))],fill=255))
fill(sr(*sl,300,30),C); th=sr(sl[0]+14,sl[1],20,30)
glow(th,hx('#f93664'),16,.6); fill(th,hx('#f93664'))
t3=tilt(sl[0],sl[1]+30,300,10,W/2,sl[1]+15); glow(t3,C,10); fill(t3,hx('#02eaea'))
# rotateX(40) + perspective 投影
c40,s40=math.cos(math.radians(40)),math.sin(math.radians(40)); y0=H-175
def st(x,y): y-=175; return proj((x,y0+y*c40,y*s40))
src=[(-.25*W-M,-M),(1.25*W+M,-M),(1.25*W+M,350+M),(-.25*W-M,350+M)]
dst=[st(*p) for p in src]; ss=[((x+OX)*K,(y+OY)*K) for x,y in src]
MA=[];B=[]
for (X,Y),(x,y) in zip([(a*S,b*S) for a,b in dst],ss):
    MA+= [[X,Y,1,0,0,0,-x*X,-x*Y],[0,0,0,X,Y,1,-y*X,-y*Y]]; B+=[x,y]
co=np.linalg.solve(np.array(MA),np.array(B))
L=L.transform((W*S,H*S),Image.PERSPECTIVE,tuple(co),Image.BICUBIC)
img=Image.alpha_composite(img.convert('RGBA'),L).convert('RGB').resize((W,H),Image.LANCZOS); img.save(out)
print(W,H,'streaks touching window',nl,'near camera',[(round(a/W,3),round(b/H,3),c) for a,b,c in big])
for n,p in(('monitor',[(m0,0),(m0+600,150)]),('slider',[sl,(sl[0]+300,sl[1]+40)]),('console top',[(W/2,0)]),('bottom',[(W/2,350)])): print(n,[tuple(round(v) for v in st(*q)) for q in p])
