import numpy as np,math,cv2,eng
from eng import *
from scipy.ndimage import map_coordinates,gaussian_filter1d as g1
def sm(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def lerp(a,b,t): return np.array(a,float)*(1-t)+np.array(b,float)*t
def sysk(x): x=x%1; return float(sm(.20,.36,x)*(1-sm(.58,.74,x)))
def atk(x): x=x%1; return float(sm(.02,.10,x)*(1-sm(.14,.24,x)))
def mats():
    mat(0,bump=.30,bscale=9,rough=.20,coat=1.,sss=1,env=1,fib=7); mat(1,bump=.08,bscale=1,rough=.24,coat=.7,sss=.6,trans=1.9,env=.6,fib=6); mat(2,bump=.06,bscale=6,rough=.18,coat=.9,sss=1.3,trans=.12,env=.8,fib=9)
    mat(9,bump=.10,bscale=3,rough=.22,coat=1,sss=1,trans=1e-4,env=1,fib=4); mat(10,bump=.13,bscale=1.6,rough=.34,coat=.55,sss=1,trans=1e-4,env=.6,fib=6)
    mat(3,bump=.15,bscale=2.4,rough=.24,coat=.9,sss=.9,env=1,fib=5); mat(4,bump=.07,bscale=2.2,rough=.26,coat=.8,sss=1,env=.9,fib=4)      # heart, vessel wall
    mat(5,bump=.05,bscale=.8,rough=.24,coat=.8,sss=1.3,trans=.0,env=.9,fib=.5); mat(6,bump=.10,bscale=.5,rough=.20,coat=1.3,sss=.6,trans=.9,env=1.2,fib=.6); mat(7,bump=.0,rough=.3,coat=.5,sss=1.5,trans=0,env=.3,fib=5)
    mat(8,bump=.12,bscale=.35,rough=.30,coat=.6,sss=1,trans=.5,env=.7,fib=.3)
sph=None
def specks(C,r,c,m=7):
    global sph
    if sph is None: v=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float); t=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]); sph=(v,t)
    v,t=sph; n=len(C); V=(C[:,None]+np.asarray(r).reshape(-1,1,1)*v[None]).reshape(-1,3); T=(t[None]+6*np.arange(n)[:,None,None]).reshape(-1,3); return M(V,T,c,None,mat=m,n=np.tile(v,(n,1)))
# ---------------- whole heart
def bigparts(nv,t,mn):                             # drop loose crumbs left outside the section plane
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e=np.concatenate([t[:,[0,1]],t[:,[1,2]]]); _,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(nv,nv)),False); c=np.bincount(l); return t[c[l[t[:,0]]]>mn]
class Heart:
    def __init__(s):
        s.e=np.load('hext.npz'); s.k=np.load('hcut.npz'); s.m=np.load('hmeta.npz'); s.ext=s.mk(s.e); s.k=dict(s.k); s.k['t']=bigparts(len(s.k['v']),s.k['t'][(s.k['pd'][s.k['t']]<.006).any(1)],4000); s.cut=s.mk(s.k,s.k['pd']); c=dict(np.load('hcap.npz')); c['t']=bigparts(len(c['v']),c['t'],5000); s.cap=M(s.fx(c['v']),c['t'][:,::-1],c['c'],.92,q=c['q'],mat=10,alpha=c['al'],n=np.tile(np.float32(s.m['pn']*[-1,1,1]),(len(c['v']),1))); s.cap.v0=c['v'].copy(); ce=s.m['LVB']+s.m['ax']*2.25; dv=c['v']-ce; la=dv@s.m['ax']; ra=np.linalg.norm(dv-np.outer(la,s.m['ax']),axis=1); isl=np.hypot(la/3.15,ra/1.62)<.80; s.cap.c[isl,:3]=(.34,.05,.045); s.ax=s.m['ax']; s.B=s.m['LVB']; s.pn,s.p0=s.m['pn'],s.m['p0']; s.parts()
    def mk(s,z,pd=None):
        m=M(s.fx(z['v']),z['t'][:,::-1],z['c'],z['ao'],q=z['q']*1.6,mat=3 if pd is None else 9,n=z['n']*np.float32([-1,1,1]),alpha=None if pd is None else np.clip(.5-pd/.012,-40,40)); m.v0=z['v'].copy(); return m
    fx=staticmethod(lambda v:np.asarray(v)*np.array([-1,1,1]))       # model space has x to the patient's left; mirror to a right-handed world
    def beat(s,v,k,a):
        # ventricles shorten and narrow toward their long axis, atria kick just before
        l=(v-s.B)@s.ax; ctr=s.B+np.outer(l,s.ax); w=sm(-.6,1.6,l)[:,None]; o=v+(ctr-v)*w*.115*k-np.outer(np.clip(l,0,9)*.055*k,s.ax)
        wa=(1-sm(-1.2,.6,l))*sm(5.2,2.6,v[:,2]); c=np.array([-.8,-.9,1.7]); o=o+(c-o)*(wa*.045*a)[:,None]; wb=sm(-.2,-2.0,l)[:,None]*sm(-6,-2,l)[:,None]; n=np.array([.0,.0,-.22]); return o+wb*n*k
    def pose(s,m,x,nn=True): v=s.beat(m.v0,sysk(x),atk(x)); m.v=eng.f32(s.fx(v)); m.n=eng.f32(eng.normals(m.v,m.t)) if nn else m.n; return m
    def parts(s):                                    # leaflets + chordae for the cutaway
        s.fl=[]
        for nm,(a,b),R,hd in (('mit',s.m['mit'],1.42,[(1.75,-.65,-1.35),(1.05,-1.05,-1.45)]),('tri',s.m['tri'],1.50,[(-.65,.9,-2.0),(-1.7,.45,-1.6)])):
            d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,[0,1,0.]); u/=np.linalg.norm(u); w=np.cross(u,d); c=a+d*(.95 if nm=='mit' else .75); s.fl.append((c,d,u,w,R,np.array(hd,float)))
    def valves(s,op,x):
        out=[]; V,Tr,off,st=[],[],0,[]
        for c,d,u,w,R,hd in s.fl:
            nt,ns=72,16; th=np.linspace(0,2*np.pi,nt); q=np.linspace(0,1,ns); TH,Q=np.meshgrid(th,q,indexing='ij'); ln=1.55*(1+.22*np.cos(2*TH)+.05*np.cos(9*TH))
            ang=np.radians(20+58*op); r=R-ln*Q*np.cos(ang); mn=.10+.26*np.abs(np.sin(TH)); r=np.maximum(r,mn)+.05*np.sin(9*TH)*Q**2; dz=ln*Q*np.sin(ang)+.25*np.sin(np.pi*Q)*(1-op)*-1+np.clip(mn-(R-ln*Q*np.cos(ang)),0,.55)*.9
            P=c+r[...,None]*(np.cos(TH)[...,None]*u+np.sin(TH)[...,None]*w)+dz[...,None]*d; P=s.beat(P.reshape(-1,3),sysk(x),atk(x)); i,j=np.meshgrid(np.arange(nt-1),np.arange(ns-1),indexing='ij'); A=(i*ns+j).ravel(); t=np.concatenate([np.stack([A,A+ns,A+ns+1],1),np.stack([A,A+ns+1,A+1],1)])
            ok=((P-s.p0)@s.pn)<.03; t=t[ok[t].all(1)]; V.append(P); Tr.append(t+off); off+=len(P); E=P.reshape(nt,ns,3)
            for k in range(0,nt-1,3):
                e=E[k,-1]
                if (e-s.p0)@s.pn>.02: continue
                h=s.beat(hd,sysk(x),atk(x)); h=h[(k//3)%2]+np.array([.05*math.sin(k*1.7),0,.05*math.cos(k*2.3)]); tt=np.linspace(0,1,7)[:,None]; Qq=h*(1-tt)+e*tt; Qq[1:-1]+=np.sin(np.pi*tt[1:-1])*np.array([0,-.04,0]); st.append((Qq,[.034,.024,.020,.018,.017,.017,.024]))
        import valve; tv,tt=valve.tubes(st,6); return [M(s.fx(np.concatenate(V)),np.concatenate(Tr),(.60,.44,.34),None,mat=4),M(s.fx(tv),tt,(.90,.78,.64),None,mat=2)]
# ---------------- aortic valve
class Aortic:
    def __init__(s):
        b=open('ao.bin','rb').read(); s.N,s.Mm,s.NV,s.F=np.frombuffer(b[:16],np.int32); s.P=np.frombuffer(b[16:],np.float32).reshape(-1,3,s.N,s.Mm,3)
        nt,nz=360,260; th=np.linspace(0,2*np.pi,nt,endpoint=False); z=np.concatenate([np.linspace(-3.6,0,50,endpoint=False),np.linspace(0,1.95,110,endpoint=False),np.linspace(1.95,6.5,100)]); TH,ZZ=np.meshgrid(th,z,indexing='ij'); z1=np.clip(ZZ/1.75,0,1); lob=np.clip(np.cos(1.5*((TH+np.pi/3)%(2*np.pi/3)-np.pi/3)),0,1)**.75
        r=1.15+.15*z1+.36*np.sin(np.pi*z1)*lob+.05*np.exp(-((ZZ-1.86)/.10)**2)+.10*sm(1.9,3.2,ZZ)+.05*np.sin(TH*2+ZZ)*sm(2,4,ZZ)+(.05*np.sin(3*TH+1)-.03)*sm(-.05,-.6,ZZ)+1.6*sm(-.5,-2.4,ZZ)
        ost=np.zeros_like(r)
        for k in(0,1): dth=(TH-k*2*np.pi/3+np.pi)%(2*np.pi)-np.pi; e=np.exp(-(((dth*1.45)/.17)**2+((ZZ-1.32)/.17)**2)**2); ost=np.maximum(ost,e); r=r+.55*e
        P=np.stack([r*np.cos(TH),r*np.sin(TH),ZZ],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(nt),np.arange(nz-1),indexing='ij'); i2=(i+1)%nt; a,b_,c,d=[q.ravel() for q in(i*nz+j,i2*nz+j,i2*nz+j+1,i*nz+j+1)]; t=np.concatenate([np.stack([a,b_,c],1),np.stack([a,c,d],1)])
        col=np.float32([.66,.30,.23])*(1-sm(0,-.5,ZZ).reshape(-1,1))+np.float32([.34,.04,.035])*sm(0,-.5,ZZ).reshape(-1,1); st=.5+.5*np.sin(ZZ*34+2*np.sin(TH*3)).reshape(-1,1)*0; col=col*(1-.92*ost.reshape(-1,1)); ao=np.clip(.55+.45*sm(-.6,2.2,ZZ),0,1)*(1-.35*np.sin(np.pi*z1)*lob); q=np.stack([TH*3.2,ZZ*1.1,0*ZZ],-1).reshape(-1,3); s.w=M(P,t,col,ao.ravel(),q=q*2.2,mat=4); s.w.n=-s.w.n if (s.w.n[:,:2]*P[:,:2]).sum()>0 else s.w.n; s.w.v0=P
        import valve; s.tub=valve.tubes; UP=2; n,m=(s.N-1)*UP+1,(s.Mm-1)*UP+1; s.uv=np.meshgrid(np.linspace(0,s.N-1,n),np.linspace(0,s.Mm-1,m),indexing='ij'); s.nm=(n,m); i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); A=(i*m+j).ravel(); s.t=np.concatenate([np.stack([A,A+m,A+m+1],1),np.stack([A,A+m+1,A+1],1)])
        # cusp fibre map: circumferential collagen bundles
        rg=np.random.default_rng(8); H_,W_=512,1024; im=np.zeros((H_,W_),np.float32)
        for k in range(900):
            y=rg.uniform(0,H_); a=rg.normal(0,.05); x0=rg.uniform(-200,W_); L=rg.uniform(200,900); sag=rg.uniform(10,70); xs=np.linspace(0,1,24); pts=np.stack([x0+L*xs,y+a*L*xs+sag*np.sin(np.pi*xs)],1).astype(np.int32); lay=np.zeros_like(im) if False else im; cv2.polylines(im,[pts],False,float(min(1,im[int(min(max(y,0),H_-1)),int(min(max(x0,0),W_-1))]+rg.uniform(.15,.6))),int(rg.integers(1,3)),cv2.LINE_AA)
        im=cv2.GaussianBlur(im,(0,0),1.4); u,v=s.uv; s.d=np.clip(map_coordinates(im,[v/(s.Mm-1)*(H_-1),u/(s.N-1)*(W_-1)],order=1)*.8+.18+.35*sm(.86,1,v/(s.Mm-1))+.5*np.exp(-(((u/(s.N-1)-.5)/.05)**2+((v/(s.Mm-1)-1)/.07)**2)),0,1).ravel()
    def meshes(s,x):
        f=(x%1)*s.F; k=int(f); w=f-k; P=(1-w)*s.P[k]+w*s.P[(k+1)%s.F]; out=[s.w]; st=[]; d=s.d
        for c in range(3):
            L=g1(P[c].astype(float),.7,axis=0,mode='nearest'); V=np.stack([map_coordinates(L[...,q],s.uv,order=3,mode='nearest') for q in range(3)],-1).reshape(-1,3)
            col=np.float32([.70,.42,.29])*(1-d[:,None])+np.float32([.95,.84,.68])*d[:,None]; m=M(V,s.t,col,.85,q=np.column_stack([s.uv[0].ravel()*.10,s.uv[1].ravel()*.6,0*d]),mat=1,alpha=np.clip(.80+.4*d,0,1)); m.v=eng.f32(V+m.n*((d-.4)*.02)[:,None]); m.n=eng.f32(eng.normals(m.v,s.t)); out.append(m)
            e=L[:,-1]; u=np.linspace(-1,1,len(e)); st.append((e,.012+.022*np.exp(-(u/.07)**2)+.006*np.abs(u)))
        tv,tt=s.tub(st,8); out.append(M(tv,tt,(.93,.82,.67),None,mat=2)); return out

# ---------------- pulmonary capillary (units: micrometres / 10)
class Capillary:
    def __init__(s):
        from scipy.interpolate import CubicSpline
        rg=np.random.default_rng(4); k=np.arange(9); P=np.array([[-9,-.5,-.6],[-6,.2,.1],[-3.2,.35,.35],[-.8,-.25,.1],[1.6,-.35,-.15],[4,.3,.15],[7,.7,.55],[10.5,.1,.3],[15,.5,.8]],float); s.cs=CubicSpline(k,P); t=np.linspace(0,8,2000); Q=s.cs(t); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); s.L=L[-1]; s.t_of=lambda l,L=L,t=t:np.interp(l,L,t)
        s.R=.36; s.u=np.linspace(0,s.L,420); s.th=np.linspace(0,2*np.pi,72,endpoint=False); s.C,s.A,s.B,s.D=s.fr(s.u); s.n=s.u.size
        s.nuc=[(rg.uniform(0,s.L),rg.uniform(0,6.28)) for _ in range(16)]; U,TH=np.meshgrid(s.u,s.th,indexing='ij'); b=np.zeros_like(U)
        for l,a in s.nuc: d=(TH-a+np.pi)%(2*np.pi)-np.pi; b=np.maximum(b,np.exp(-((U-l)/.42)**2-((d*.36)/.13)**2))
        s.b=b; r=s.R+.05+.085*b+.012*np.sin(U*2.1+np.sin(TH*2)); s.WV=(s.C[:,None]+r[...,None]*(np.cos(TH)[...,None]*s.A[:,None]+np.sin(TH)[...,None]*s.B[:,None])).reshape(-1,3); m=len(s.th); i,j=np.meshgrid(np.arange(s.n-1),np.arange(m),indexing='ij'); j2=(j+1)%m; a,b_,c,d=[q.ravel() for q in(i*m+j,i*m+j2,(i+1)*m+j2,(i+1)*m+j)]; s.WT=np.concatenate([np.stack([a,b_,c],1),np.stack([a,c,d],1)]); s.WC=np.float32([.66,.40,.38])*(1-b.reshape(-1,1))+np.float32([.34,.20,.40])*b.reshape(-1,1); s.WQ=np.stack([U*2,TH*3,0*U],-1).reshape(-1,3)
        # unit red cell: biconcave rest shape morphs into the axisymmetric parachute it takes in a 7 um tube
        ph=np.linspace(0,np.pi,40); az=np.linspace(0,2*np.pi,48,endpoint=False); s.ph,s.az=ph,az; n,m2=40,48; i,j=np.meshgrid(np.arange(n-1),np.arange(m2),indexing='ij'); j2=(j+1)%m2; a,b_,c,d=[q.ravel() for q in(i*m2+j,i*m2+j2,(i+1)*m2+j2,(i+1)*m2+j)]; s.RT=np.concatenate([np.stack([a,c,b_],1),np.stack([a,d,c],1)])
        # alveolar walls: large thin sheets and a capillary network lying in them
        g=np.linspace(-1,1,150); GX,GY=np.meshgrid(g*22,g*13,indexing='ij'); s.sheet=[]
        for y0,zc,cv in((3.4,1.2,.030),(9.0,-2.5,.022)):
            Y=y0+cv*(GX**2+1.3*(GY-zc)**2)*.55+.35*np.sin(GX*.35+1)*np.cos(GY*.42); s.sheet.append(np.stack([GX,Y,GY],-1).reshape(-1,3))
        i,j=np.meshgrid(np.arange(149),np.arange(149),indexing='ij'); A=(i*150+j).ravel(); s.ST=np.concatenate([np.stack([A,A+150,A+151],1),np.stack([A,A+151,A+1],1)])
        from scipy.spatial import Voronoi
        s.net=[]
        for si,(y0,zc,cv) in enumerate(((3.4,1.2,.030),(9.0,-2.5,.022))):
            pt=np.stack([rg.uniform(-24,24,330),rg.uniform(-14,14,330)],1); 
            for _ in range(2): vo=Voronoi(pt); pt=np.array([vo.vertices[[q for q in vo.regions[vo.point_region[k]] if q>=0]].mean(0) if len([q for q in vo.regions[vo.point_region[k]] if q>=0]) else pt[k] for k in range(len(pt))]); pt=np.clip(pt,[-24,-14],[24,14])
            vo=Voronoi(pt)
            for a,b in vo.ridge_vertices:
                if a<0: continue
                p,q=vo.vertices[a],vo.vertices[b]
                if max(abs(p[0]),abs(q[0]))>24 or max(abs(p[1]),abs(q[1]))>14: continue
                w=np.linspace(0,1,7)[:,None]; e=p*(1-w)+q*w; Y=y0+cv*(e[:,0]**2+1.3*(e[:,1]-zc)**2)*.55+.35*np.sin(e[:,0]*.35+1)*np.cos(e[:,1]*.42); s.net.append((np.stack([e[:,0],Y-.12,e[:,1]],1),np.full(7,rg.uniform(.30,.42))))
        import valve; s.tub=valve.tubes; v,t=s.tub(s.net,10); s.NM=M(v,t,np.float32([.50,.05,.045])*(1-sm(-6,8,v[:,:1])*0)+np.float32([.12,.02,.01])*sm(-9,9,v[:,:1]),.8,q=v*4,mat=5); s.SM=[M(v,s.ST,(.60,.42,.42),1.,q=v*3,mat=8,alpha=a) for v,a in zip(s.sheet[1:],(1.,))]
        s.sp=.80; s.jit=rg.uniform(-.10,.10,200); s.tl=rg.normal(0,.10,(200,2)); s.sz=rg.uniform(.95,1.04,200)
    def fr(s,l):
        t=s.t_of(l); C=s.cs(t); D=s.cs(t,1); D/=np.linalg.norm(D,axis=-1,keepdims=True); A=np.cross(D,[0,1,0.]); A/=np.linalg.norm(A,axis=-1,keepdims=True); return C,A,np.cross(D,A),D
    def cell(s,l,k,tm):
        C,A,B,D=s.fr(np.array([l])); C,A,B,D=C[0],A[0],B[0],D[0]; R=.315*s.sz[k%200]; w=sm(0,3,l); PH,AZ=np.meshgrid(s.ph,s.az,indexing='ij'); rr=np.sin(PH)**.82; front=PH<np.pi/2
        para=np.where(front,.36*np.sqrt(np.clip(1-(rr*.985)**2,0,1)),.36*np.sqrt(np.clip(1-(rr*.985)**2,0,1))*.62-.13*(1-rr**5)-.02)-.10; rad=R*rr; z=para+.02*np.sin(2*AZ+k)*rr**2
        tl=s.tl[k%200]*(1+.4*np.sin(tm*1.3+k)); x,y=rad*np.cos(AZ),rad*np.sin(AZ); z=z+tl[0]*x*1.6+tl[1]*y*1.6; l2=l+z; Cc,Aa,Bb,_=s.fr(np.clip(l2.ravel(),0,s.L)); return Cc+Aa*x.ravel()[:,None]+Bb*y.ravel()[:,None]
    def meshes(s,tm,cam,speed=.62):
        V,T,K,off=[],[],[],0; n0=int(np.floor(-speed*tm/s.sp))
        for k in range(n0,n0+int(s.L/s.sp)+1):
            l=k*s.sp+speed*tm+s.jit[k%200]*.8
            if not .3<l<s.L-.5: continue
            v=s.cell(l,k,tm); o=sm(.26,.62,l/s.L); V.append(v); T.append(s.RT+off); off+=len(v); K.append(np.tile(np.float32([.15,.010,.024])*(1-o)+np.float32([.70,.050,.026])*o,(len(v),1)))
        V=np.concatenate(V); rb=M(V,np.concatenate(T),np.concatenate(K),.9,q=V*6,mat=5); w=M(s.WV,s.WT,s.WC,None,q=s.WQ,mat=6); vd=np.array(cam)-w.v; vd/=np.linalg.norm(vd,axis=1,keepdims=True); nv=np.abs((vd*w.n).sum(1)); w.q[:,3]=np.clip(.035+.75*(1-nv)**2.6+.34*s.b.ravel(),0,1); return [rb,w,s.NM]+s.SM
