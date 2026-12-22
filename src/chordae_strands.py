# executed by valve.py once per frame; expects L, p, T, kids, rng and strand() in scope
def herm(a,b,ta,tb,n=11):
    t=np.linspace(0,1,n)[:,None]; return (2*t**3-3*t**2+1)*a+(t**3-2*t**2+t)*ta+(-2*t**3+3*t**2)*b+(t**3-t**2)*tb
T=[l.split() for l in open('chord.txt')]; kids={}; 
for t in T:
    if t[0]=='I': kids.setdefault(int(t[1]),[]).append(int(t[2]))
heads=sorted({int(t[1]) for t in T if t[0] in'TS'}); 
def lv(e): return L[e//NS,e%NS]
def tangent(e): a=e//NS; s=e%NS; d=L[a,s]-L[a,max(s-5,0)]; return d/np.linalg.norm(d)
def land(e,frm,r):                                       # chord melts into the leaflet as a fan
    a,s=e//NS,e%NS; E=lv(e)
    for k in(0,):
        Q=[frm+(E-frm)*.90]
        for g in(0,.33,.66,1): Q.append(L[int(round(a+k*g))%NT,max(int(s-8*g),1)])
        strand(Q,[r*1.15,r*1.2,r*1.1,r*.9,r*.6])
for t in T:
    if t[0]=='T':
        h,f=int(t[1]),int(t[2]); A=p[h]; B=p[f]; d=B-A; n=len(kids[f]); r=.010+.0032*n
        c=np.mean([lv(e) for e in kids[f]],0)-B; root=A-np.array([math.copysign(.02,-A[0]),0,.20])
        strand(np.vstack([root,herm(A,B,d*.8,c/np.linalg.norm(c)*np.linalg.norm(d)*.8)]),np.concatenate([[r*2.6,r*1.9,r*1.4],np.linspace(r*1.2,r,9)]))
        for e in kids[f]:
            E=lv(e); de=E-B; q=r*rng.uniform(.52,.70); H_=herm(B-d*.05,E,d*.35+de*.35,de*.9); Rr=np.linspace(r*.9,q*.8,11); Rr[1:4]=[r*.75,q*1.05,q]; Rr[-2:]*=[1.15,1.5]; strand(H_,Rr); land(e,B,q)
            if rng.random()<.5:                          # fine secondary branch
                e2=min(max(e//NS+int(rng.choice([-2,2])),0),NT-1)*NS+e%NS; M=H_[6]; de2=lv(e2)-M; strand(herm(M-de*.03,lv(e2),de*.4,de2,8),[q*.9,q*.7]+[q*.55]*5+[q*.9]); land(e2,M,q*.6)
    if t[0]=='S':
        A,E=p[int(t[1])],lv(int(t[2])); d=E-A; strand(np.vstack([A-[0,0,.2],herm(A,E,d*.9,d*.9)]),[.050,.038,.030]+[.023]*7+[.028,.034]); 
        for _ in range(2): land(int(t[2])+int(rng.integers(-1,2))*NS,A,.020)
