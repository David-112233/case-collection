"""case-481 几何推算：按 GT 的三维变换算出各面在画面里的位置（不是浏览器渲染）。python geo.py [W H]"""
import numpy as np, math, sys
def T(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=[x,y,z]; return m
def R(a,d):
    d=math.radians(d);c,s=math.cos(d),math.sin(d);m=np.eye(4)
    i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[a]; m[i,i]=m[j,j]=c;m[i,j]=-s;m[j,i]=s;return m
def about(M,ox,oy): return T(ox,oy)@M@T(-ox,-oy)
FACES={'top_surface(.front)':(100,700,T(35)@T(0,-350)@T(0,0,10)),
 'underside(.back)':(100,700,T(35)@T(0,-350)@T(0,0,-10)),
 'front_edge(.left)':(20,700,T(25)@T(0,-350)@R('y',-90)),
 'end(.top)':(20,100,T(75)@T(0,300)@R('x',90)@R('z',90)),
 'end(.bottom)':(20,100,T(75)@T(0,-400)@R('x',90)@R('z',90))}
PH=R('x',-90)@R('y',270)@T(0,-50)@T(0,0,25)
def scene(W,H,dy):
    persp=np.eye(4);persp[3,2]=-1/1000; P=T(W/2,H*.25)@persp@T(-W/2,-H*.25)
    out={}
    for i in range(3):
        S=P@T(W/2-325,H/2+200*i+dy)@about(R('y',90)@R('x',90)@T(199),335,10)
        def box(M,w,h):
            r=[]
            for x,y in((0,0),(w,0),(w,h),(0,h)):
                v=M@np.array([x,y,0,1.]); r.append((round(v[0]/v[3],1),round(v[1]/v[3],1)))
            return r
        for n,(w,h,M) in FACES.items(): out[i+1,n]=box(S@about(M,w/2,h/2),w,h)
        F=S@about(FACES['top_surface(.front)'][2],50,350)
        # relative + nth-child top：1n=75，2n=200，3n=325；三张按文档流各占 100px
        for k,t in enumerate((75,200,325)): out[i+1,f'photo{k+1}']=box(F@T(0,100*k+t)@about(PH,75,50),150,100)
    return out
if __name__=='__main__':
    W,H=map(int,sys.argv[1:3]) if len(sys.argv)>2 else (1280,900)
    for n,dy in(('Shelf 1',0),('Shelf 2（默认）',-200),('Shelf 3',-400)):
        print('==',n)
        for k,v in scene(W,H,dy).items():
            xs=[p[0] for p in v];ys=[p[1] for p in v];print(k,'x',min(xs),max(xs),'y',min(ys),max(ys))
