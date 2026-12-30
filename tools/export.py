"""Exports the original film's geometry and motion for the browser viewer.

Run inside a built copy of one-heartbeat/src (needs sim.bin, ao.bin, *.npz, collagen.png):
    python export.py <built src dir> <web/data dir> [mit|ao|cap|heart ...]
Vertices, triangles, colours and noise coordinates are written as produced by the original code (float32).
Nothing is decimated. The mitral leaflet grid is stored as int16 over its bounding box.
"""
import sys,os,json,numpy as np
SRC,OUT=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); which=sys.argv[3:] or ['mit','ao','cap','heart']
sys.path.insert(0,SRC); os.chdir(SRC)
import eng,scenes
from scipy.ndimage import spline_filter1d,gaussian_filter1d as g1

class Pack:
    def __init__(s,name): s.name,s.b,s.man,s.off=name,[],{'arrays':{}},0
    def add(s,k,a,dt=None):
        a=np.ascontiguousarray(a,dt or a.dtype); raw=a.tobytes(); raw+=b'\0'*(-len(raw)%4)
        s.man['arrays'][k]=dict(off=s.off,shape=list(a.shape),type=a.dtype.name); s.b.append(raw); s.off+=len(raw)
    def mesh(s,k,m,n=None,v=None,**extra):
        s.add(k+'.v',m.v if v is None else v,np.float32); s.add(k+'.n',m.n if n is None else n,np.float32); s.add(k+'.c',m.c,np.float32); s.add(k+'.q',m.q,np.float32); s.add(k+'.t',m.t,np.uint32)
        s.man.setdefault('meshes',{})[k]=dict(mat=m.mat,verts=len(m.v),tris=len(m.t))
        for e,a in extra.items(): s.add(k+'.'+e,a,np.float32)
    def save(s):
        open(f'{OUT}/{s.name}.bin','wb').write(b''.join(s.b)); json.dump(s.man,open(f'{OUT}/{s.name}.json','w')); print(s.name,round(s.off/1e6,1),'MB',s.man.get('meshes'))

pt=np.random.default_rng(3).random((420,5))
def coef(L,axis,periodic):
    """Cubic B-spline coefficients with a 2 texel border, matching scipy map_coordinates(order=3) on the padded grid."""
    pad=16; w=[(0,0)]*L.ndim; w[axis]=(pad,pad); E=np.pad(L,w,mode='wrap' if periodic else 'edge')
    C=spline_filter1d(E,3,axis=axis,mode='mirror'); sl=[slice(None)]*L.ndim; sl[axis]=slice(pad-2,C.shape[axis]-pad+2); return C[tuple(sl)]

if 'mit' in which:
    import valve as v; p=Pack('mit'); p.add('pt',pt,np.float32); NT,NS,F=int(v.NT),int(v.NS),int(v.F)
    Ls,Qs,lens,R=[],[],None,None
    for k in range(F):
        P=v.P[k].astype(float); L=P[:NT*NS].reshape(NT,NS,3); L=g1(g1(L,.8,axis=0,mode='wrap'),.8,axis=1,mode='nearest'); Ls.append(L)
        _,_,st=v.frame(k/F+1e-9); l=[len(q) for q,_ in st]; assert lens is None or l==lens; lens=l; R=np.concatenate([np.asarray(r,float) for _,r in st]); Qs.append(np.concatenate([q for q,_ in st]))
    C=coef(coef(np.array(Ls),1,True),2,False); lo,hi=C.min((0,1,2)),C.max((0,1,2)); p.add('coef',np.round((C-lo)/(hi-lo)*65535),np.uint16)
    p.add('strandQ',np.array(Qs),np.float32); p.add('strandR',R,np.float32); p.add('strandLen',np.array(lens),np.uint32)
    p.add('den',v.DEN.reshape(v.n1,v.s1),np.float32)
    hid=v.hid; H=v.P[:,hid]; neg=np.array([v.P[0][h,0]<0 for h in hid]); hd=np.stack([(H[:,neg]-H[:1,neg]).mean(1),(H[:,~neg]-H[:1,~neg]).mean(1)],1); p.add('hd',hd,np.float32)
    p.mesh('wall',v.wallM,v=v.v0,aux=np.column_stack([v.hw,v.side,v.wz]))
    p.man.update(NT=NT,NS=NS,F=F,lo=lo.tolist(),hi=hi.tolist()); p.save()
if 'ao' in which:
    a=scenes.Aortic(); p=Pack('ao'); p.add('pt',pt,np.float32); L=g1(a.P.astype(float),.7,axis=2,mode='nearest')
    p.add('coef',coef(coef(L,2,False),3,False),np.float32); p.add('edge',L[:,:,:,-1],np.float32); p.add('den',a.d.reshape(a.nm),np.float32); p.mesh('wall',a.w); p.man.update(NT=int(a.N),NS=int(a.Mm),F=int(a.F)); p.save()
if 'cap' in which:
    c=scenes.Capillary(); p=Pack('cap'); u=np.linspace(0,c.L,4096); C,A,B,D=c.fr(u); p.add('path',np.concatenate([C,A,B],1),np.float32)
    w=scenes.M(c.WV,c.WT,c.WC,None,q=c.WQ,mat=6,alpha=0.); p.mesh('wall',w,aux=np.column_stack([c.b.ravel()]*3)); p.mesh('net',c.NM); p.mesh('sheet',c.SM[0])
    p.add('RT',c.RT,np.uint32); p.add('jit',c.jit,np.float32); p.add('tl',c.tl,np.float32); p.add('sz',c.sz,np.float32); p.man.update(L=float(c.L),sp=c.sp); p.save()
if 'heart' in which:
    h=scenes.Heart(); mirror=np.float32([-1,1,1])
    p=Pack('ext'); hb=dict(ax=h.ax.tolist(),B=h.B.tolist(),pn=h.pn.tolist(),p0=h.p0.tolist())
    # rest pose, model space; the viewer applies beat() and then mirrors x
    rest=lambda m:eng.normals(h.fx(m.v0),m.t)*mirror
    p.mesh('ext',h.ext,v=h.ext.v0,n=rest(h.ext)); p.man.update(hb)
    from scipy.spatial import cKDTree
    A={'aorta':(-.2,1.0,4.4),'pulmonary_trunk':(1.1,3.0,2.4),'svc':(-2.9,.9,5.0),'ra':(-3.6,1.7,1.0),'rv':(-.7,3.6,-1.6),'lv':(3.4,1.9,-1.6),'lad':(2.2,2.6,-2.4),'rca':(-2.4,2.0,.5),'circumflex':(3.4,-.3,.9),'la':(.5,-4.1,2.0),'pulmonary_veins':(3.4,-3.2,2.9),'apex':(3.15,1.05,-5.0),'ivc':(-2.8,-.8,-3.4),'pulmonary_artery_l':(3.8,-1.0,5.4)}
    kt=cKDTree(h.ext.v0); nn=rest(h.ext)
    def vis(q):                                  # from which directions the label point is not hidden by the heart
        out=''
        for j in range(12):
            for i in range(36):
                z=(j+.5)/6-1; a=(i+.5)*np.pi/18; c=np.sqrt(1-z*z); d=np.array([c*np.cos(a),c*np.sin(a),z]); w=h.ext.v0-q; l=w@d; near=(np.linalg.norm(w-np.outer(l,d),axis=1)<.10)&(l>.35); out+='0' if near.any() else '1'
        return out
    p.man['anchors']={k:dict(p=h.ext.v0[i].tolist(),n=nn[i].tolist(),vis=vis(h.ext.v0[i])) for k,q in A.items() for i in [int(kt.query(q)[1])]}; p.save()
    p=Pack('cut'); p.man.update(hb); p.mesh('cut',h.cut,v=h.cut.v0,n=rest(h.cut)); p.mesh('cap',h.cap,v=h.cap.v0,n=h.cap.n*mirror)
    p.man['fl']=[dict(c=c.tolist(),d=d.tolist(),u=u.tolist(),w=w.tolist(),R=R,hd=hd.tolist()) for c,d,u,w,R,hd in h.fl]; p.save()
