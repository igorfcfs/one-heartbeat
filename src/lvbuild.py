# builds the left ventricle (wall, trabeculae, papillary muscles) as a signed distance field -> lv.npz
import numpy as np,math
from scipy.ndimage import map_coordinates
import eng
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter,zoom,gaussian_filter1d as g1
raw=open('sim.bin','rb').read(); NT,NS,NP,F=np.frombuffer(raw[:16],np.int32); P=np.frombuffer(raw[16:],np.float32).reshape(-1,NP,3)
rng=np.random.default_rng(11); p=P[int(.29*F)].astype(float); L=P[int(.1*F)][:NT*NS].reshape(NT,NS,3).astype(float)
T=[l.split() for l in open('chord.txt')]; heads=sorted({int(t[1]) for t in T if t[0] in'TS'}); p=P[0].astype(float)
# ---- left ventricle: signed distance field
h=.036; gx=np.arange(-3.2,3.2,h,dtype=np.float32); gy=gx.copy(); gz=np.arange(-7.4,3.4,h,dtype=np.float32); X,Y,Z=np.meshgrid(gx,gy,gz,indexing='ij',sparse=True)
def ell(cx,cy,cz,a,b,c): return (np.sqrt(((X-cx)/a)**2+((Y-cy)/b)**2+((Z-cz)/c)**2)-1)*min(a,b,c)
def smin(a,b,k): q=np.clip(k-np.abs(a-b),0,None)/k; return np.minimum(a,b)-q*q*k*.25
AN=L[:,0]; th=np.arctan2(Y/1.46,X/1.69); 
zs=np.where(Y>0,-.29+.79*np.sin(th)**2,-.29+.44*np.sin(th)**2)*.9          # saddle-shaped annular plane
cav=ell(0,0,-3.0,2.62,2.62,4.0); roof=Z-zs-.10; cav=-smin(-cav,-roof,.6)
rx,ry=np.ptp(AN[:,0])/2-.05,np.ptp(AN[:,1])/2-.05; cy=(AN[:,1].max()+AN[:,1].min())/2
hole=np.maximum((np.sqrt((X/rx)**2+((Y-cy)/ry)**2)-1)*ry,zs-Z-.5); atr=ell(0,0,1.95,2.5,2.4,1.55)
D=-smin(smin(cav,hole,.10),atr,.25)
fd=[];                                                  # (start,dir,a,b,r) for fibre direction
def cap(a,b,r0,r1,k,fib=True):
    a=np.array(a,float);b=np.array(b,float);m=max(r0,r1)+k+.08;lo=np.minimum(a,b)-m;hi=np.maximum(a,b)+m;sl=[slice(max(0,np.searchsorted(g,lo[n])),np.searchsorted(g,hi[n])) for n,g in enumerate((gx,gy,gz))]
    if any(s.stop<=s.start for s in sl):return
    x=gx[sl[0]][:,None,None]-a[0];y=gy[sl[1]][None,:,None]-a[1];z=gz[sl[2]][None,None,:]-a[2];d=b-a;t=np.clip((x*d[0]+y*d[1]+z*d[2])/(d@d+1e-9),0,1)
    D[tuple(sl)]=smin(D[tuple(sl)],(np.sqrt((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2)-(r0+(r1-r0)*t)).astype(np.float32),k); fd.append((a,b))
def wp(ph,z,off): r=2.62*math.sqrt(max(.02,1-((z+3.)/4.)**2))-off; return np.array([r*math.cos(ph),r*math.sin(ph),z])
CAM=np.array([.55,2.2,-3.55]); AIM=np.array([.02,-.22,-1.78])
def clear(q,r=.8): return np.linalg.norm(q-CAM)>r and not(q[1]>.55 and abs(q[0]-CAM[0])<1.5 and q[2]<-1.2)
for n in range(300):                                    # trabeculae: branching net, partly bridging free of the wall
    ph=rng.uniform(0,2*np.pi); z=rng.uniform(-6.4,-1.9); r=rng.choice([.045,.075,.125],p=[.4,.38,.22])*rng.uniform(.8,1.25); off=0; pts=[]; K=rng.integers(5,10); FO=rng.uniform(.0,.75)*(rng.random()<.7); dph=rng.normal(0,.10)
    for q in range(K):
        pts.append(wp(ph,z,FO*math.sin(math.pi*q/(K-1))+.02)); dph+=rng.normal(0,.045); ph+=dph; z+=.33
        if z>-1.0: break
    if all(clear(q) for q in pts):
        for q,(a,b) in enumerate(zip(pts,pts[1:])):
            cap(a,b,r*(1.35 if q==0 else 1),r*(1.35 if q==len(pts)-2 else 1),.19)
            if rng.random()<.26: cap(b,wp(math.atan2(b[1],b[0])+rng.normal(0,.35),b[2]+rng.uniform(-.7,.3),0),r*.5,r*.8,.18)
hp=np.array([p[k] for k in heads])
for sx in(-1,1):                                        # papillary muscles: broad base, several heads
    hs=hp[hp[:,0]*sx>0]; hi=hs[hs[:,2]>-2.6]; lo=hs[hs[:,2]<=-2.6]; c=hs.mean(0); base=np.array([sx*1.78,-.75,-5.35]); mid=np.array([sx*1.30,-.42,-4.05])
    cap(base,mid,.62,.40,.45); cap(mid,c-[0,0,.62],.40,.27,.35)
    for q in hs: b=q-np.array([0,0,.05]); cap(c-[0,0,.70],b,.19,.075,.16)
    for q in range(8): a=q*.79+rng.uniform(0,.4); o=np.array([math.cos(a),math.sin(a),0]); cap(base+o*.60,mid+o*.33,.13,.09,.16); cap(mid+o*.33,c-[0,0,.6]+o*.14,.09,.05,.14)
    for q in range(6): a=q*1.05+rng.uniform(0,.5); st=base+np.array([math.cos(a)*.5,math.sin(a)*.5,rng.uniform(.2,1.1)]); cap(st,wp(math.atan2(st[1],st[0])+rng.normal(0,.35),st[2]+rng.uniform(-.8,.3),0),.13,.17,.32)
nz=gaussian_filter(rng.standard_normal([q//3+2 for q in D.shape]).astype(np.float32),(3,3,4)); nz=zoom(nz/nz.std(),3,order=1)[:D.shape[0],:D.shape[1],:D.shape[2]]; D+=.012*nz
v,f,_,_=marching_cubes(D,0.,spacing=(h,h,h)); v+=[gx[0],gy[0],gz[0]]
from scipy.spatial import cKDTree
A=np.array([a for a,b in fd]); B=np.array([b for a,b in fd]); d=B-A; ln=np.linalg.norm(d,axis=1); d=d/ln[:,None]; d*=np.sign(d[:,2:]+1e-6)
sm=np.concatenate([A+(B-A)*t for t in(.1,.5,.9)]); dd=np.tile(d,(3,1)); ds,ix=cKDTree(sm).query(v,k=6); wgt=np.exp(-(ds/.25)**2)+1e-6; w0=(wgt[...,None]*dd[ix]).sum(1)+np.array([0,0,1.])*.25*wgt.sum(1)[:,None]; w0/=np.linalg.norm(w0,axis=1,keepdims=True)
fco=v-(v*w0).sum(1)[:,None]*w0*.88                       # squeeze coordinates along the local fibre direction
dt,_=cKDTree(hp).query(v); tip=np.clip(1-dt/.42,0,1)**1.3; an=np.clip(1-cKDTree(AN).query(v)[0]/.22,0,1)*.6
f=f[:,::-1]
def samp(q): return map_coordinates(D,[(q[:,0]-gx[0])/h,(q[:,1]-gy[0])/h,(q[:,2]-gz[0])/h],order=1,mode='nearest')
v=v.astype(np.float32); t=f.astype(np.int32)
# light smoothing
from scipy.sparse import coo_matrix
e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); A_=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2).tocsr(); A_=A_+A_.T; dg=np.asarray(A_.sum(1)).ravel()
for _ in range(3): v=.5*v+.5*(A_@v)/dg[:,None]
n=eng.normals(v,t)
if np.mean([samp(v+n*.05).mean()])<0: t=t[:,::-1].copy(); n=-n
ao=np.zeros(len(v)); 
for d_,w_ in((.05,.8),(.12,.55),(.28,.35),(.6,.2),(1.1,.12)): ao+=w_*np.clip(d_-samp(v+n*d_),0,d_)/d_
ao=np.exp(-1.55*ao); tipw=np.maximum(tip,an)
hw=np.exp(-(dt/.55)**2)
keep=(v[t].mean(1)[:,2]<1.2)
np.savez('lv.npz',v=v,t=t[keep],n=n,ao=ao.astype(np.float32),fco=fco.astype(np.float32),tip=tipw.astype(np.float32),hw=hw.astype(np.float32),side=np.sign(v[:,0]))
print(len(v),keep.sum(),ao.min(),ao.mean())
