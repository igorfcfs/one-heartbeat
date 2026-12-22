import numpy as np,math,eng
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates,gaussian_filter,zoom
from scipy.sparse import coo_matrix
rng=np.random.default_rng(2); h=.064
gx=np.arange(-5.2,5.6,h,dtype=np.float32); gy=np.arange(-5.2,4.4,h,dtype=np.float32); gz=np.arange(-6.4,8.4,h,dtype=np.float32); X,Y,Z=np.meshgrid(gx,gy,gz,indexing='ij',sparse=True)
def smin(a,b,k): q=np.clip(k-np.abs(a-b),0,None)/k; return np.minimum(a,b)-q*q*k*.25
def seg(P,R,k=.35):                         # chain of round cones
    P=np.array(P,float); n=8; from_=[]; t=np.linspace(0,len(P)-1,(len(P)-1)*n+1); from scipy.interpolate import CubicSpline; Q=CubicSpline(np.arange(len(P)),P)(t) if len(P)>2 else P[0]+(P[1]-P[0])*t[:,None]; Rr=np.interp(t,np.arange(len(P)),R); D=None
    for a,b,r0,r1 in zip(Q,Q[1:],Rr,Rr[1:]):
        d=b-a; T=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1); e=np.sqrt((X-a[0]-T*d[0])**2+(Y-a[1]-T*d[1])**2+(Z-a[2]-T*d[2])**2)-(r0+(r1-r0)*T); D=e if D is None else np.minimum(D,e)
    return D.astype(np.float32)
def ell(c,ax,ra,rb,rc=None,up=(0,1,0)):     # ellipsoid along axis ax
    a=np.array(ax,float); a/=np.linalg.norm(a); u=np.array(up,float); u-=a*(u@a); u/=np.linalg.norm(u); w=np.cross(a,u); rc=rc or rb; x,y,z=X-c[0],Y-c[1],Z-c[2]
    l=(x*a[0]+y*a[1]+z*a[2])/ra; m=(x*u[0]+y*u[1]+z*u[2])/rb; n=(x*w[0]+y*w[1]+z*w[2])/rc; k0=np.sqrt(l*l+m*m+n*n); k1=np.sqrt((l/ra)**2+(m/rb)**2+(n/rc)**2)+1e-6; return (k0*(k0-1)/k1).astype(np.float32)
APEX=np.array([3.15,1.05,-4.9]); LVB=np.array([.65,-.85,1.0]); ax=APEX-LVB; ax/=np.linalg.norm(ax)
LVc=LVB+ax*2.35
LV=ell(LVc,ax,4.15,2.75); LVi=ell(LVB+ax*2.25,ax,3.15,1.62)
RVc=np.array([-.55,1.25,-1.45]); RVa=np.array([.50,.10,-1.0]); RV=ell(RVc,RVa,3.75,2.0,2.75); RVi=ell(RVc,RVa,3.4,1.65,2.40)
RA=smin(ell((-3.0,.0,1.1),(0,0,1),2.35,1.85,1.75),ell((-1.9,1.35,2.0),(1,.25,.3),1.15,.62),.5); RAi=ell((-3.0,.0,1.1),(0,0,1),2.12,1.62,1.52)
LA=smin(ell((.55,-2.45,2.05),(1,0,0),2.35,1.6,1.7),ell((2.65,-.35,2.45),(.6,1,-.1),1.25,.58),.6); LAi=ell((.55,-2.45,2.05),(1,0,0),2.12,1.38,1.48)
AO=([(.15,-.30,.9),(-.25,.05,2.2),(-.65,.25,3.7),(-.55,.05,5.2),(.35,-.65,6.35),(1.45,-1.65,6.3),(1.95,-2.55,5.1),(1.95,-3.0,3.2)],[1.25,1.62,1.42,1.40,1.32,1.2,1.12,1.05])
PT=([(.55,1.85,.6),(.95,1.75,2.0),(1.2,1.15,3.3),(1.35,.05,4.35)],[1.25,1.35,1.28,1.2]); PL=([(1.35,.05,4.35),(2.4,-.75,4.75),(4.0,-1.3,4.7)],[1.1,.95,.8]); PR=([(1.35,-.1,4.3),(.2,-1.35,4.35),(-1.8,-1.75,4.25),(-3.6,-1.7,4.1)],[1.05,.95,.92,.8])
SVC=([(-2.9,-.1,2.3),(-2.75,-.2,4.2),(-2.5,-.2,7.0)],[1.05,.95,.95]); IVC=([(-3.0,-.4,-.3),(-2.9,-.7,-2.0),(-2.8,-.8,-3.6)],[1.05,1.1,1.1])
PV=[([(1.9,-2.7,2.7),(3.9,-3.0,3.1)],[.72,.6]),([(1.9,-2.7,1.6),(3.8,-3.1,1.3)],[.72,.6]),([(-.9,-2.8,2.7),(-3.4,-3.3,3.0)],[.72,.6]),([(-.9,-2.8,1.6),(-3.3,-3.4,1.3)],[.72,.6])]
BR=[([(-.35,-.15,6.3),(-.9,.1,8.0)],[.66,.55]),([(.5,-.75,7.2),(.55,-.7,8.4)],[.42,.38]),([(1.25,-1.4,7.1),(1.65,-1.45,8.4)],[.48,.42])]
ves=[AO,PT,PL,PR,SVC,IVC]+PV+BR
def vessels(sh): 
    D=None
    for n,(P,R) in enumerate(ves): e=seg(P,[r-sh for r in R]); D=e if D is None else smin(D,e,.18)
    return D
print('vessels'); VO=seg(*AO); VO=smin(VO,smin(smin(seg(*BR[0]),seg(*BR[1]),.1),seg(*BR[2]),.1),.3); VP=smin(smin(seg(*PT),seg(*PL),.35),seg(*PR),.35); VV=np.minimum(seg(*SVC),seg(*IVC)); VPV=np.minimum(np.minimum(seg(*PV[0]),seg(*PV[1])),np.minimum(seg(*PV[2]),seg(*PV[3])))
vent=smin(LV,RV,.55); D=smin(vent,RA,.30); D=smin(D,smin(LA,VPV,.5),.25); D=smin(D,VV,.30); D=smin(D,smin(VO,1e3*np.ones_like(VO),.1),.22); D=smin(D,VP,.45)
Ds=gaussian_filter(D,1.0)
def smp(G,q,o=1): return map_coordinates(G,[(q[:,0]-gx[0])/h,(q[:,1]-gy[0])/h,(q[:,2]-gz[0])/h],order=o,mode='nearest')
def grad(q,e=.12): I=np.eye(3)*e; g=np.stack([smp(Ds,q+I[k])-smp(Ds,q-I[k]) for k in range(3)],1); return g/(np.linalg.norm(g,axis=1,keepdims=True)+1e-9)
OFF=0.
def proj(q):
    q=np.atleast_2d(np.array(q,float))
    for _ in range(12): q=q-grad(q)*(smp(Ds,q)-.13)[:,None]*.8
    return q
cor=[]                                      # coronary arteries walked over the epicardium
def walk(p,d,L,r,wob=.10,sub=0,to=None):
    p=proj(p)[0]; d=np.array(d,float); pts=[p]; n=int(L/.14)
    for k in range(n):
        g=grad(p[None])[0]; 
        if to is not None: tt=np.array(to[min(int(k/n*len(to)),len(to)-1)],float)-p; d=.80*d+.20*tt/np.linalg.norm(tt)
        d=d+rng.normal(0,wob,3); d-=g*(d@g); d/=np.linalg.norm(d); p=proj(p+d*.14)[0]; pts.append(p)
        if sub and k>3 and rng.random()<.17: s=rng.choice([-1,1]); b=np.cross(g,d)*s*.8+d*.65; walk(p,b,L*rng.uniform(.25,.5),r*(1-.6*k/n)*.62,wob*1.3,sub-1)
    cor.append((np.array(pts),np.linspace(r,r*.38,len(pts)))); return pts
walk((1.55,1.9,1.1),(.3,.5,-1),7.0,.20,.05,2,to=[(1.75,2.6,-.6),(2.2,2.6,-2.4),(2.9,2.0,-4.2),(3.3,1.1,-5.0)])           # LAD
walk((-1.0,2.2,1.6),(-1,.2,-.6),6.2,.19,.05,2,to=[(-2.4,2.0,.5),(-3.1,1.4,-1.0),(-2.4,.4,-2.9),(-.6,-1.0,-3.6)])        # RCA
walk((2.2,.6,1.4),(1,-.3,-.3),4.5,.17,.05,2,to=[(3.4,-.3,.9),(3.6,-1.6,.6),(2.4,-3.0,.4)])                               # circumflex
walk((2.9,.5,.6),(.3,.3,-1),4.6,.14,.07,2); walk((-1.3,2.6,.3),(.1,.3,-1),4.0,.13,.08,2); walk((3.4,-.6,.2),(.1,0,-1),4.4,.14,.08,2)
print('coronaries',len(cor)); E=np.concatenate([c for c,_ in cor]); ER=np.concatenate([r for _,r in cor])
C=D.copy()
for (Q,R) in cor:
    for q,r in zip(Q,R):
        m=r+.35; s=[slice(max(0,int((q[k]-m-g[0])/h)),int((q[k]+m-g[0])/h)+2) for k,g in enumerate((gx,gy,gz))]; x=np.sqrt((gx[s[0]][:,None,None]-q[0])**2+(gy[s[1]][None,:,None]-q[1])**2+(gz[s[2]][None,None,:]-q[2])**2)-r; C[tuple(s)]=smin(C[tuple(s)],x.astype(np.float32),.10)
fat=np.exp(-((LV-RV)/.30)**2)*(np.abs(vent)<.6)*np.clip(1.15-.13*(1.5-Z),.25,1)+np.exp(-((vent-np.minimum(RA,LA))/.32)**2); nz=lambda s:zoom((lambda a:a/a.std())(gaussian_filter(rng.standard_normal([q//s+2 for q in D.shape]).astype(np.float32),1.2)),s,order=1)[:D.shape[0],:D.shape[1],:D.shape[2]]
N4,N8=nz(3),nz(7); fat=np.clip(fat,0,1)*np.clip(.75+.45*N8,0,1.2); C=C-.10*fat-.030*N4*np.clip(fat,0,1)-.012*N8
def smoothmesh(v,t,k=3):
    e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2).tocsr(); A=A+A.T; d=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(k): v=.5*v+.5*(A@v)/d
    return v
def build(G,fn,cut=None):
    v,t,_,_=marching_cubes(np.pad(G,1,constant_values=9.).astype(np.float32),0,spacing=(h,h,h)); v+=[gx[0]-h,gy[0]-h,gz[0]-h]; t=t.astype(np.int32)
    if cut is not None: pd=(v-cut[1])@cut[0]; oncut=np.abs(pd)<h*.55
    else: oncut=np.zeros(len(v),bool)
    vs=smoothmesh(v,t); vs[oncut]=v[oncut]; v=vs; n=eng.normals(v,t)
    if smp(G,v+n*.06).mean()<smp(G,v-n*.06).mean(): t=t[:,::-1].copy(); n=-n
    ao=np.zeros(len(v))
    for d_,w_ in((.12,.6),(.3,.5),(.7,.35),(1.4,.22)): ao+=w_*np.clip(d_-smp(G,v+n*d_),0,d_)/d_
    ao=np.exp(-1.25*ao); s=lambda g:smp(g,v)
    dv,do,dp,dw,da,dpv=s(vent),s(VO),s(VP),s(VV),s(np.minimum(RA,LA)),s(VPV); m=np.stack([dv,do,dp,dw,da,dpv],1); w=np.exp(-np.clip(m-m.min(1,keepdims=True),0,None)/.05); w/=w.sum(1,keepdims=True)
    pal=np.float32([[.27,.026,.022],[.58,.33,.25],[.44,.20,.19],[.25,.12,.16],[.33,.055,.042],[.38,.14,.13]]); c=w@pal
    fv=np.clip(s(fat)*1.5-.40,0,.92)[:,None]*(m.min(1)<.7)[:,None]; c=c*(1-fv)+np.float32([.62,.42,.19])*fv
    from scipy.spatial import cKDTree; dd,ix=cKDTree(E).query(v); cw=np.clip(1-(dd-ER[ix]-.01)/.05,0,1)[:,None]*(~oncut)[:,None]; c=c*(1-cw)+np.float32([.50,.045,.035])*cw
    a_=np.array([.62,.31,-.72]); a_/=np.linalg.norm(a_); fd=np.cross(n,a_)*.85+a_*.5; fd-=n*(fd*n).sum(1,keepdims=True); fd/=np.linalg.norm(fd,axis=1,keepdims=True)+1e-6; q_=v-(v*fd).sum(1,keepdims=True)*fd*.82
    ex=dict(q=q_.astype(np.float32),pd=((v-p0)@pn).astype(np.float32) if 'pn' in globals() else np.zeros(len(v),np.float32),cut=oncut,dv=dv,vent=w[:,0]); 
    if cut is not None:
        inner=np.minimum(np.minimum(s(LVi),s(RVi)),np.minimum(s(RAi),s(LAi))); lin=(smp(D,v)<-.13)&~oncut; c[lin]=c[lin]*.25+np.float32([.40,.075,.065])*.75
        musc=np.float32([.50,.10,.085]); ed=np.exp(-np.clip(-smp(D,v),0,9)/.05)[:,None]; r_=musc*(1-ed)+np.float32([.72,.45,.22])*ed; ei=np.exp(-np.clip(inner,0,9)/.05)[:,None]; r_=r_*(1-ei)+np.float32([.78,.50,.42])*ei; vw=1-w[:,0:1]-w[:,4:5]; r_=r_*(1-np.clip(vw,0,1))+np.float32([.72,.46,.38])*np.clip(vw,0,1); c[oncut]=r_[oncut]
    np.savez(fn,v=v.astype(np.float32),t=t,n=n.astype(np.float32),ao=ao.astype(np.float32),c=c.astype(np.float32),**ex); print(fn,len(v),len(t))
build(C,'hext.npz')
# hollow heart, opened in the four-chamber plane
pn=np.array([.262,.881,.395]); pn/=np.linalg.norm(pn); p0=LVB+pn*.12
cav=np.minimum(np.minimum(LVi,RVi),np.minimum(RAi,LAi))
def trab(c,a,ra,rb,seed,n):                 # papillary muscles + trabeculae inside a ventricle
    r2=np.random.default_rng(seed); out=[]; return out
vi=np.minimum(np.minimum(seg(AO[0],[r-.22 for r in AO[1]]),seg(PT[0],[r-.2 for r in PT[1]])),np.minimum(np.minimum(seg(PL[0],[r-.18 for r in PL[1]]),seg(PR[0],[r-.18 for r in PR[1]])),np.minimum(seg(SVC[0],[r-.16 for r in SVC[1]]),seg(IVC[0],[r-.16 for r in IVC[1]]))))
for q in PV: vi=np.minimum(vi,seg(q[0],[r-.15 for r in q[1]]))
for q in BR: vi=np.minimum(vi,seg(q[0],[r-.12 for r in q[1]]))
# valve openings
mit=(LVB+np.array([-.05,-1.25,.75]),LVB+ax*1.1); tri=(np.array([-2.0,.55,.55]),np.array([-1.35,.95,-.6]))
cav=smin(np.minimum(cav,vi),np.minimum(seg(mit,[1.45,1.4]),seg(tri,[1.55,1.5])),.12)
sept=np.maximum(-(LV+.0),0)
Hh=np.maximum(C,-cav); 
# keep LV wall solid against RV cavity
rv_only=np.maximum(RVi,-(LV-.02)); cav2=np.minimum(np.minimum(LVi,rv_only),np.minimum(np.maximum(RAi,-(LV+.05)),np.maximum(LAi,-(vent+.2)))); cav2=smin(np.minimum(cav2,vi),np.minimum(seg(mit,[1.45,1.4]),np.maximum(seg(tri,[1.5,1.45]),-(LV-.05))),.12)
pap=[]
for (b,t_,r) in [((3.0,-.2,-3.2),(1.75,-.65,-1.35),.42),((1.55,-1.0,-3.3),(1.05,-1.05,-1.45),.40),((.3,1.0,-4.0),(-.65,.9,-2.0),.30),((-2.2,.2,-3.0),(-1.7,.45,-1.6),.28)]: pap.append(seg([b,t_],[r*1.35,r*.55]))
rr=np.random.default_rng(5)
for k in range(46):
    if k%2: cc,aa,ra,rb=LVB+ax*2.25,ax,3.15,1.62
    else: cc,aa,ra,rb=RVc,RVa/np.linalg.norm(RVa),3.4,2.0
    u=np.cross(aa,[0,1,0]); u/=np.linalg.norm(u); w_=np.cross(aa,u); ph=rr.uniform(0,6.28); l0=rr.uniform(-.1,.75); pts=[]
    for q in range(4): l=l0+q*.09; pr=rb*math.sqrt(max(.03,1-min(l,.98)**2))*(.97-.10*math.sin(q)); pts.append(cc+aa*ra*l+(u*math.cos(ph)+w_*math.sin(ph))*pr); ph+=rr.normal(0,.2)
    pap.append(seg(pts,[.12]*4))
S=pap[0]
for q in pap[1:]: S=np.minimum(S,q)
G=np.maximum(C,-cav2); G=smin(G,np.maximum(S,C+.1),.16)
build(G,'hcut.npz')
z=dict(np.load('hcut.npz')); v=z['v']; lin=(smp(D,v)<-.13); c=z['c']; vs=smp(vi,v)<.08; c[lin]=c[lin]*.15+np.float32([.36,.055,.048])*.85; c[lin&vs]=np.float32([.56,.27,.22]); z['c']=c; keep=z['pd'][z['t']].min(1)<.02; z['t']=z['t'][keep]; np.savez('hcut.npz',**z)
# cap: tissue seen in the section plane, sampled at 0.25 mm
eu=np.cross(pn,[0,0,1.]); eu/=np.linalg.norm(eu); ew=np.cross(eu,pn); st=.025; U,Wv=np.meshgrid(np.arange(-7,7,st),np.arange(-7,8.6,st),indexing='ij'); Q=p0+U[...,None]*eu+Wv[...,None]*ew; q=Q.reshape(-1,3); inside=(q[:,0]>gx[2])&(q[:,0]<gx[-3])&(q[:,1]>gy[2])&(q[:,1]<gy[-3])&(q[:,2]>gz[2])&(q[:,2]<gz[-3]); g=np.where(inside,smp(G,q),1.)
sD=smp(D,q); dv,da=smp(vent,q),smp(np.minimum(RA,LA),q); inn=np.minimum(smp(cav2,q),9); fr=np.random.default_rng(1)
mus=np.float32([.47,.085,.070]); col=np.tile(mus,(len(q),1)); wv=np.clip((np.minimum(dv,da)+.04)/.10,0,1)[:,None]; col=col*(1-wv)+np.float32([.70,.46,.38])*wv
ff=np.clip(smp(fat,q)*1.4-.35,0,1)*(sD>-.35); col=col*(1-ff[:,None])+np.float32([.68,.48,.23])*ff[:,None]
rim=np.exp(-np.clip(np.abs(sD),0,9)/.045)[:,None]*.8; col=col*(1-rim)+np.float32([.62,.40,.24])*rim; ri=np.exp(-np.clip(inn,0,9)/.045)[:,None]*.9; col=col*(1-ri)+np.float32([.80,.55,.46])*ri
al=.5-g/.03; nu,nw=U.shape; i,j=np.meshgrid(np.arange(nu-1),np.arange(nw-1),indexing='ij'); A=(i*nw+j).ravel(); t=np.concatenate([np.stack([A,A+nw,A+nw+1],1),np.stack([A,A+nw+1,A+1],1)]); t=t[(al[t]>0).any(1)]; us=np.unique(t); mp=np.zeros(len(q),int); mp[us]=np.arange(len(us)); 
ld=(q-LVB)@ax; ctr=LVB+np.outer(ld,ax); rad=np.linalg.norm(q-ctr,axis=1); ang=np.arctan2((q-ctr)@np.cross(ax,[0,1,0.]),(q-ctr)@np.array([0,1.,0])); qq=np.stack([rad*1.0,ld*4.5+rad*1.5,ang*0],1)
np.savez('hcap.npz',v=q[us].astype(np.float32),t=mp[t].astype(np.int32),c=col[us],al=np.clip(al[us],-20,20).astype(np.float32),q=qq[us].astype(np.float32)); print('cap',len(us))
np.savez('hmeta.npz',pn=pn,p0=p0,ax=ax,LVB=LVB,mit=np.array(mit),tri=np.array(tri))
