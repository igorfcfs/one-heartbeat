import ctypes as ct,numpy as np,cv2,os,subprocess
D=os.path.dirname(os.path.abspath(__file__)); lib=ct.CDLL(D+'/rend.so'); f32=lambda a:np.ascontiguousarray(a,np.float32); P=lambda a:a.ctypes.data_as(ct.c_void_p)
W,H=1920,1080
def normals(v,t):
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; n=np.cross(b-a,c-a); o=np.zeros_like(v)
    for k in range(3):
        for j in range(3): o[:,j]+=np.bincount(t[:,k],n[:,j],len(v))
    return o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-12)
class M:
    def __init__(s,v,t,c,ao=None,q=None,mat=0,n=None,alpha=None):
        s.v=f32(v); s.t=np.ascontiguousarray(t,np.int32); s.n=f32(normals(s.v,s.t) if n is None else n); c=np.broadcast_to(np.asarray(c,np.float32),(len(v),3)); ao=np.ones(len(v)) if ao is None else np.broadcast_to(ao,(len(v),))
        s.c=f32(np.column_stack([c,ao])); q=s.v if q is None else q; s.q=f32(np.column_stack([q,np.ones(len(v)) if alpha is None else np.broadcast_to(alpha,(len(v),))])); s.mat=mat
    def move(s,v,nn=True): s.v=f32(v); s.n=f32(normals(s.v,s.t)) if nn else s.n; return s
def init(w=1920,h=1080): global W,H; W,H=w,h; lib.r_init(w,h)
# bump,bump scale,rough,coat,sss,trans,env,fine wet scale
def mat(i,bump=0,bscale=8,rough=.25,coat=1,sss=1,trans=0,env=1,fib=20): lib.r_mat(i,P(f32([bump,bscale,rough,coat,sss,trans,env,fib])))
def look(pos,to,up=(0,0,1),roll=0):
    pos,to=np.array(pos,float),np.array(to,float); f=to-pos; f/=np.linalg.norm(f); r=np.cross(f,up); r/=np.linalg.norm(r); u=np.cross(r,f); c,s=np.cos(roll),np.sin(roll); return pos,np.stack([c*r+s*u,c*u-s*r,f])
rs=np.random.default_rng(0)
def render(meshes,pos,to,hfov,lights,amb=(.03,.012,.012),env=1.,fog=(0,0,0),fogd=0.,fog0=0.,lens=0.,focus=None,ns=8,shadow=(),up=(0,0,1),roll=0):
    lib.r_clear(); [lib.r_mesh(P(m.v),P(m.n),P(m.c),P(m.q),P(m.t),len(m.t),m.mat) for m in meshes]
    p,R=look(pos,to,up,roll); lib.r_cam(P(f32(p)),P(f32(R)),ct.c_float(W/2/np.tan(np.radians(hfov)/2)))
    lp,lc,lr=f32([l[0] for l in lights]),f32([np.array(l[1])*l[2] for l in lights]),f32([l[3] for l in lights]); lib.r_lights(len(lights),P(lp),P(lc),P(lr))
    for k in range(4): lib.r_noshadow(k)
    for k,(t,fv) in shadow: lib.r_shadow(k,P(f32(t)),ct.c_float(np.radians(fv)))
    acc=np.zeros((H,W,3),np.float32); A=f32([*amb,env,fogd,fog0]); G=f32(fog); fo=np.linalg.norm(np.array(to)-p) if focus is None else focus
    for s in range(ns):
        jx,jy=((s*.7548777)%1)-.5,((s*.5698403)%1)-.5; r=np.sqrt((s+.5)/ns)*lens; a=s*2.39996; lib.r_frame(s,ns,ct.c_float(jx),ct.c_float(jy),ct.c_float(r*np.cos(a)),ct.c_float(r*np.sin(a)),ct.c_float(fo),P(A),P(G),P(acc))
    return acc
def tone(x,exp=1.,bloom=.12,sat=1.06,tint=(1,1,1)):
    x=x*exp; s=cv2.resize(x,(W//4,H//4),interpolation=cv2.INTER_AREA); b=np.maximum(s-.55,0); b=np.minimum(b,4); g=cv2.GaussianBlur(b,(0,0),5)*.6+cv2.resize(cv2.GaussianBlur(cv2.resize(b,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),6),(W//4,H//4))*.9
    x=x+cv2.resize(g,(W,H))*bloom*np.float32([1,.72,.5]); x=x*np.float32(tint)
    x=x@np.float32([[.88,.05,.04],[.09,.90,.10],[.03,.05,.86]]); x=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)
    l=x.mean(2,keepdims=True); x=np.clip(l+(x-l)*sat,0,1)**(1/2.2); return x
_v=None
def finish(x,seed=0,grain=.012,vig=.35):
    global _v
    if _v is None or _v.shape[:2]!=(H,W): y,xx=np.mgrid[0:H,0:W].astype(np.float32); d=((xx/W-.5)**2*1.1+(y/H-.5)**2*1.2); _v=np.clip(1-1.0*d,0,1)[...,None]
    r=np.random.default_rng(seed); g=r.standard_normal((H//2,W//2)).astype(np.float32); g=cv2.resize(g,(W,H))[...,None]
    return np.clip((x*(1-vig+vig*_v**1.6*1.0)+g*grain)*255,0,255).astype(np.uint8)
def save(fn,im): cv2.imwrite(fn,im[...,::-1])
