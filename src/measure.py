import numpy as np
from simio import load
from scipy.spatial import cKDTree
NT,NS,NP,F,P=load(); L=P[:,:NT*NS].reshape(F,NT,NS,3)
sys_=int(.5*F); dia=int(.1*F)
def ann(f): return L[f,:,0]
def area(a): x,y=a[:,0],a[:,1]; return .5*abs(np.sum(x*np.roll(y,-1)-y*np.roll(x,-1)))
A=ann(dia);B=ann(sys_)
print('annulus AP %.1f  commissural %.1f mm (diastole)'%(10*np.ptp(A[:,1]),10*np.ptp(A[:,0])))
print('circumference %.0f mm, area change %.0f%%, saddle (systole) %.1f mm'%(10*np.linalg.norm(np.roll(A,-1,0)-A,axis=1).sum(),100*(1-area(B)/area(A)),10*np.ptp(B[:,2])))
le=np.linalg.norm(np.diff(L[dia],axis=1),axis=-1).sum(1)*10
print('leaflet A2 %.1f  P2 %.1f  commissures %.1f / %.1f mm'%(le[NT//4],le[3*NT//4],le[0],le[NT//2]))
q=np.radians(np.arange(NT)*360/NT); ant=np.sin(q)>.12; po=np.sin(q)<-.12
# coaptation at x~0
S=L[sys_]; a=S[ant].reshape(-1,3); p=S[po].reshape(-1,3); d,k=cKDTree(p).query(a); c=a[d<.10]
mid=c[np.abs(c[:,0])<.15]; plane=B[:,2].mean()
print('contact points',len(c),' coaptation depth (tenting) %.1f mm, coaptation height %.1f mm'%(10*(plane-mid[:,2].max()),10*np.ptp(mid[:,2])) if len(mid) else 'NO CENTRAL CONTACT')
# orifice: seen from atrium, uncovered area inside annulus
import cv2
def orifice(f):
    im=np.zeros((700,700),np.uint8); T=lambda v:np.round(v[...,:2]*180+350).astype(np.int32)
    Q=T(L[f]); 
    for i in range(NT):
        i2=(i+1)%NT
        quads=np.stack([Q[i,:-1],Q[i2,:-1],Q[i2,1:],Q[i,1:]],1); cv2.fillPoly(im,list(quads),255) if False else [cv2.fillConvexPoly(im,x,255) for x in quads]
    m=np.zeros_like(im); cv2.fillPoly(m,[T(ann(f))],255); return ((m>0)&(im==0)).sum()/180**2
print('open orifice cm2 by phase',[round(orifice(int(x*F)),2) for x in(.05,.15,.24,.30,.36,.5,.62,.70,.76,.85,.95)])
T=[l.split() for l in open('chord.txt')]; tr={}
for t in T:
    if t[0]=='T': h=int(t[1]);fk=int(t[2]); ln=np.linalg.norm(P[sys_,h]-P[sys_,fk])
    if t[0]=='I':
        e=int(t[2]); 
        if e%NS==NS-1: tr.setdefault(e//NS,ln+np.linalg.norm(P[sys_,fk]-P[sys_,e]))
def cl(lo,hi): v=[10*l for i,l in tr.items() if lo<=360*i/NT<hi]; return '%.1f mm (n=%d)'%(np.mean(v),len(v)) if v else '-'
print('marginal chordae A2',cl(65,115),' A1/A3',cl(25,65),' P2',cl(240,300),' commissure',cl(0,20),'| total',len(tr))
H=np.array([P[dia,int(t[1])] for t in T if t[0]=='T']); print('papillary inner distance %.1f mm; head-annulus %.1f mm'%(10*(H[H[:,0]>0][:,0].min()-H[H[:,0]<0][:,0].max()),10*np.mean(cKDTree(A).query(H)[0])))
