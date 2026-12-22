import numpy as np,math,cv2
from scipy.ndimage import gaussian_filter1d as g1, map_coordinates
import eng; from eng import M
raw=open('sim.bin','rb').read(); NT,NS,NP,F=np.frombuffer(raw[:16],np.int32); P=np.frombuffer(raw[16:],np.float32).reshape(-1,NP,3)
T=[l.split() for l in open('chord.txt')]; kids={}
for t in T:
    if t[0]=='I': kids.setdefault(int(t[1]),[]).append(int(t[2]))
col=cv2.imread('collagen.png',0)[::-1].astype(np.float32)/255
def grid(NT,NS):
    i,j=np.meshgrid(np.arange(NT),np.arange(NS-1),indexing='ij'); i2=(i+1)%NT; a,b,c,d=[x.ravel() for x in(i*NS+j,i2*NS+j,i2*NS+j+1,i*NS+j+1)]; return np.concatenate([np.stack([a,b,c],1),np.stack([a,c,d],1)])
UP=2
def refine(L):                                     # periodic cubic upsample in theta, cubic in s
    n,m,_=L.shape; pad=6; E=np.concatenate([L[-pad:],L,L[:pad]]); u=(np.arange(n*UP)/UP)+pad; s=np.linspace(0,m-1,(m-1)*UP+1); U,S=np.meshgrid(u,s,indexing='ij'); return np.stack([map_coordinates(E[...,k],[U,S],order=3,mode='nearest') for k in range(3)],-1)
def tubes(st,sides=7):
    V,Tq,off=[],[],0; ca=np.cos(np.arange(sides)*2*np.pi/sides); sa=np.sin(np.arange(sides)*2*np.pi/sides)
    for Q,R in st:
        Q=np.asarray(Q,float);R=np.asarray(R,float); d=np.gradient(Q,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; a=np.cross(d,[.31,.93,.17]); a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9; b=np.cross(d,a)
        V.append((Q[:,None]+R[:,None,None]*(ca[None,:,None]*a[:,None]+sa[None,:,None]*b[:,None])).reshape(-1,3)); n=len(Q); i,j=np.meshgrid(np.arange(n-1),np.arange(sides),indexing='ij'); j2=(j+1)%sides; w,x,y,z=[(off+k).ravel() for k in(i*sides+j,i*sides+j2,(i+1)*sides+j2,(i+1)*sides+j)]; Tq+= [np.stack([w,x,y],1),np.stack([w,y,z],1)]; off+=n*sides
    return np.concatenate(V),np.concatenate(Tq)
CH=open('chordae_strands.py').read()
def frame(x):
    x=x%1*F; k=int(x); w=x-k; p=((1-w)*P[k]+w*P[(k+1)%F]).astype(float); L=p[:NT*NS].reshape(NT,NS,3); L=g1(g1(L,.8,axis=0,mode='wrap'),.8,axis=1,mode='nearest'); st=[]
    ns=dict(np=np,math=math,rng=np.random.default_rng(4),T=T,kids=kids,L=L,p=p,NT=NT,NS=NS,strand=lambda Q,R:st.append((np.array(Q),R))); exec(CH,ns)
    R=np.vstack([L[:,-1],L[:2,-1]]); st.append((R,[.021+.006*math.sin(a*.31)+.004*math.sin(a*.127) for a in range(len(R))])); return p,refine(L),st
n1,s1=NT*UP,(NS-1)*UP+1; LT=grid(n1,s1); u,v=np.meshgrid(np.arange(n1)/n1,np.linspace(0,1,s1),indexing='ij'); DEN=map_coordinates(cv2.GaussianBlur(col,(0,0),1.6),[v*(col.shape[0]-1),u*(col.shape[1]-1)],order=1).ravel()
LC=np.float32([.62,.37,.27])*(1-DEN[:,None])+np.float32([.92,.80,.66])*DEN[:,None]; AL=np.clip(.72+.55*DEN,0,1)
def meshes(x):
    p,L,st=frame(x); V=L.reshape(-1,3); q=np.column_stack([u.ravel()*40,v.ravel()*7,0*u.ravel()]); lm=M(V,LT,LC,None,q=q,mat=1,alpha=AL)
    n=lm.n; h=(DEN-.4)*.02; lm.v=eng.f32(V+n*h[:,None]); lm.n=eng.f32(eng.normals(lm.v,LT)); 
    tv,tt=tubes(st); al=np.concatenate([np.repeat([1,1,.62,.25,0.] if len(Q)==5 else np.ones(len(Q)),7) for Q,_ in st]); cc=np.float32([.90,.76,.62])*np.ones((len(tv),1)); return p,lm,M(tv,tt,cc,None,mat=2,alpha=al)
Z=np.load('lv.npz'); v0,lt,fco,tip,hw,ao,side=[Z[k] for k in('v','t','fco','tip','hw','ao','side')]
from eng import f32
blo=eng.rs.random(1)
base=np.float32([.30,.026,.024])*(1-tip[:,None])+np.float32([.78,.55,.42])*tip[:,None]; wz=np.clip((-v0[:,2]-.3)/2.5,0,1); wz=wz*wz*(3-2*wz)
wallM=M(v0,lt,base,ao,q=fco,mat=0,n=Z['n'])
H0=P[0]; hid=sorted({int(t[1]) for t in T if t[0] in'TS'}); 
def wall(k,p):
    d=v0*np.float32([-.13,-.13,0])*(k*wz)[:,None]; d[:,2]+=.18*k*wz; hd=[(p[[h for h in hid if P[0][h,0]*s>0]]-P[0][[h for h in hid if P[0][h,0]*s>0]]).mean(0) for s in(-1,1)]; hdv=np.where(side[:,None]<0,hd[0],hd[1]); v=v0+d*(1-hw[:,None])+hdv*hw[:,None]; wallM.v=f32(v); return wallM
def sm(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def sysk(x): x=x%1; return float(sm(.20,.34,x)*(1-sm(.62,.70,x)))
