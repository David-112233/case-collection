"""Projection check for C268 / case-482: page x,y (before scrolling) of every plane at a given viewport width."""
import sys, json
import numpy as np
r=np.radians
def T(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=x,y,z; return m
def RX(a): c,s=np.cos(r(a)),np.sin(r(a)); m=np.eye(4); m[1:3,1:3]=[[c,-s],[s,c]]; return m
def RY(a): c,s=np.cos(r(a)),np.sin(r(a)); m=np.eye(4); m[0,0]=c;m[0,2]=s;m[2,0]=-s;m[2,2]=c; return m
def RZ(a): c,s=np.cos(r(a)),np.sin(r(a)); m=np.eye(4); m[0,0]=c;m[0,1]=-s;m[1,0]=s;m[1,1]=c; return m
def box(x,y,w,h,*t):
    m=np.eye(4)
    for k in t: m=m@k
    return T(x,y)@T(w/2,h/2)@m@T(-w/2,-h/2)
S=350; B=900
def scene(vw):
    W=max(1400,vw); ox,oy=8,8            # body margin 8, body width 100vw
    d=47*16; px,py=ox+.26*W, oy+.2*B
    base=box(ox+(W-B)/2,oy,B,B,RX(90),RZ(-10),T(-.15*B))
    out={}
    def q(n,m,x,y,w,h):
        P=m@np.array([[x,x+w,x+w,x],[y,y,y+h,y+h],[0]*4,[1]*4],float)
        k=1-P[2]/d
        out[n]=[None if a<=0 else (round(px+(X-px)/a),round(py+(Y-py)/a)) for X,Y,a in zip(P[0],P[1],k)]
    q('floor',base,0,0,B,B)
    lw=base@box(0,0,S,B,RY(90),T(0,0,-165),T(-175)); q('leftwall',lw,0,0,S,B)
    ls=base@box(0,.4*B,450,S,RX(-90),RY(10),T(0,-175)); q('partition',ls,0,0,450,S)
    iw,ih=60+34,60+34+4                    # inline img: about 4px descender gap
    x0=(450-3*(iw+32))/2
    for i in range(3): q(f'photoL{i+1}',ls,x0+i*(iw+32)+16+17,(S-ih)/2+17,60,60); q(f'frameL{i+1}',ls,x0+i*(iw+32)+16,(S-ih)/2,iw,ih)
    rs=base@box(B-S,0,S,B,T(0,0,175),T(175),RY(90)); q('rightwall',rs,0,0,S,B)
    fw,fh=134,138
    for i in range(6):
        m=rs@box((S-fw)/2,i*150+(150-fh)/2,fw,fh,RZ(-90)); q(f'photoR{i+1}',m,17,17,100,100); q(f'frameR{i+1}',m,0,0,fw,fh)
    q('ceiling',base@box(0,0,B,B,T(0,0,S)),0,0,B,B)
    g=base@box(0,.4*B,450,S,T(30,175),RZ(-10)); q('partition reflection',g,0,0,450,S)
    return out
if __name__=='__main__':
    for w in map(int,sys.argv[1:] or ['1280']):
        print('viewport width',w)
        for k,v in scene(w).items(): print(' ',k,v)
