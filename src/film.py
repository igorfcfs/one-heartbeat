import sys,subprocess,os,math,time,numpy as np,cv2,eng,scenes
from scenes import *; from PIL import Image,ImageDraw,ImageFont
FPS=30; DIR=os.path.dirname(os.path.abspath(__file__))
SC=[('ext',0,6.5),('cap',6.5,13.7),('mit',13.7,23.7),('ao',23.7,32.2),('cut',32.2,43.0)]
FT={k:DIR+'/f/'+v+'.ttf' for k,v in dict(l='i3',m='i5',g='g5',gi='g5i').items()}; _f={}
def font(k,s): return _f.setdefault((k,s),ImageFont.truetype(FT[k],s))
class Lay:                                                   # text layer: premultiplied white with soft shadow
    def __init__(s): s.im=Image.new('L',(W,H),0); s.d=ImageDraw.Draw(s.im); s.sh=None
    def text(s,x,y,t,k='l',sz=30,a=1.,tr=0,anc='l'):
        if a<=0: return
        f=font(k,sz); w=sum(f.getlength(c)+tr for c in t)-tr if tr else f.getlength(t); x0=x-(w/2 if anc=='c' else w if anc=='r' else 0); v=int(255*a)
        if tr:
            for c in t: s.d.text((x0,y),c,font=f,fill=v,anchor='ls'); x0+=f.getlength(c)+tr
        else: s.d.text((x0,y),t,font=f,fill=v,anchor='ls')
        return w
    def line(s,p,w=2,a=1.): s.d.line([tuple(q) for q in p],fill=int(255*a),width=w,joint='curve')
    def dot(s,x,y,r,a=1.): s.d.ellipse((x-r,y-r,x+r,y+r),fill=int(255*a))
    def comp(s,im,col=(255,244,232)):
        a=np.asarray(s.im); 
        if a.max()==0: return im
        m=cv2.GaussianBlur(cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),5); m=cv2.resize(m,(W,H)).astype(np.float32)[...,None]/255; A=a.astype(np.float32)[...,None]/255; o=im.astype(np.float32)*(1-np.clip(m*1.25,0,.62)); return (o*(1-A)+np.float32(col)*A).astype(np.uint8)
def fade(t,a,b,i=.5,o=.5): return float(sm(a,a+i,t)*(1-sm(b-o,b,t)))
def ecg(x):                                                  # lead II, phase locked to the valve events
    x=x%1; g=lambda c,w,a:a*math.exp(-((x-c)/w)**2); return g(.07,.022,.13)+g(.183,.006,-.12)+g(.200,.0085,1.0)+g(.219,.008,-.26)+g(.50,.045,.26)
def ecgdraw(l,ph,span,a,x0=120,x1=640,y=980,h=74):           # newest sample at the right
    n=520; P=[(x0+(x1-x0)*k/(n-1),y-h*ecg(ph-span*(1-k/(n-1)))) for k in range(n)]
    for k in range(0,n-1,13): q=P[k:k+14]; l.line(q,2,a*(.12+.88*(k/n)**1.4))
    l.dot(*P[-1],5,a)
def scalebar(l,cmpx,mm,label,a): w=mm*cmpx; x=W-120; l.line([(x-w,980),(x,980)],2,a); l.line([(x-w,973),(x-w,987)],2,a); l.line([(x,973),(x,987)],2,a); l.text(x-w/2,960,label,'l',24,a,0,'c')
def cap(l,t,rows,x=120,y=128):
    for (a,b,head,body) in rows:
        k=fade(t,a,b)
        if k>0: l.text(x,y,head,'m',24,k*.95,5); [l.text(x,y+58+46*i,q,'g',44,k) for i,q in enumerate(body)]
# phase of the heart as a function of film time inside each scene
def ph_ext(t): return .90+t/1.55
def ph_mit(t): return float(np.interp(t,[0,2.6,6.4,8.3,10.0],[.03,.185,.395,.64,.90]))
def ph_ao(t): return float(np.interp(t,[0,1.7,2.6,4.9,6.5,8.5],[.315,.36,.43,.60,.658,.70]))
def ph_cut(t): return .90+t/1.55
def ease(t,T): return .5-.5*math.cos(math.pi*min(max(t/T,0),1))
def proj(p,cam,to,hf,up=(0,0,1)): c,R=look(cam,to,up); q=R@(np.array(p,float)-c); f=W/2/np.tan(np.radians(hf)/2); return W/2+f*q[0]/q[2],H/2-f*q[1]/q[2]
HL=[((7,9,9),(1,.93,.86),215,1.5),((-10,5,2),(.62,.78,1),130,1.2),((8,-7,3),(1,.55,.40),260,1.),((-3,8,-9),(1,.7,.6),36,1.5)]
class S:
    def __init__(s,n): s.n=n; mats(); s.o={'ext':Heart,'cut':Heart,'cap':Capillary,'ao':Aortic,'mit':lambda:__import__('valve')}[n](); r=np.random.default_rng(3); s.pt=r.random((420,5))
    def frame(s,t,T,ns=None):
        n=s.n; l=Lay()
        if n=='ext':
            x=ph_ext(t); e=ease(t,T*1.1); az=math.radians(-24+34*e); d=23.5-1.6*e; bx=-4.6*math.cos(az); by=4.6*math.sin(az); cam=(d*math.sin(az)+bx,d*math.cos(az)+by,2.6-.6*e); to=(bx,-.6+by,1.25); a=render([s.o.pose(s.o.ext,x)],cam,to,64,HL,amb=(.13,.10,.11),env=.65,ns=ns or 7,lens=.10,focus=d-1.2,shadow=[(0,((0,0,0),62)),(1,((0,0,0),75)),(2,((0,0,0),75))]); im=finish(tone(a,1.05),int(t*30))
            k=fade(t,1.0,6.1,.9,.6); l.text(W-120,470,'ONE HEARTBEAT','l',58,k,13,'r'); k2=fade(t,2.2,6.1,.9,.6); l.text(W-120,540,'Nothing here was filmed.','g',46,k2,0,'r'); l.text(W-120,592,'Every frame is computed.','g',46,k2,0,'r'); ecgdraw(l,x,2.4,.75*fade(t,.5,9,.8),1280,1800)
        if n=='cap':
            e=ease(t,T); cam=np.array(lerp((-4.4,-2.05,1.25),(-1.2,-2.5,.95),e)); to=np.array(lerp((-.9,.25,.12),(2.3,.15,.02),e)); L=[((3,6.5,4.0),(1,.86,.72),120,2.0),((-4,-5,4),(1,.92,.88),24,1.),((-6,1.2,-3),(.60,.74,1),14,.8),((9,-2,3),(1,.78,.66),48,1.2)]
            a=render(s.o.meshes(t+3,cam),cam,to,58,L,amb=(.085,.050,.058),env=.8,fog=(.050,.013,.016),fogd=.035,fog0=3.0,ns=ns or 12,lens=.055,focus=np.linalg.norm(to-cam)*.86,shadow=[(1,((0,0,0),100)),(3,((0,0,0),110))]); im=finish(tone(a,1.15),int(t*30))
            cap(l,t,[(.5,3.7,'LUNG CAPILLARY',['Narrower than the cells inside it,','so they fold and pass in single file.']),(3.8,6.9,'0.75 SECONDS',['Enough to load oxygen.','Dark blood turns bright.'])]); f=W/2/np.tan(np.radians(58)/2)/np.linalg.norm(to-cam); scalebar(l,f*.1,5,'5 µm',.75*fade(t,.6,6.9))
        if n=='mit':
            v=s.o; x=ph_mit(t); p,lf,ch=v.meshes(x); w=v.wall(sysk(x),p); e=ease(t,T); cam=np.array(lerp((.80,1.88,-3.80),(-.30,1.72,-3.42),e)); to=np.array(lerp((.55,-.25,-1.72),(.38,-.3,-1.38),e)); k=sysk(x)
            L=[((-.3,-.2,1.6),(1,.80,.55),46,.40),((-1.9,1.5,-2.2),(1,.95,.9),5.0,.22),((1.9,1.0,-3.6),(1,.85,.76),5.5,.22),((.2,1.6,-5.6),(1,.72,.62),9,.35),((0,-1.7,-2.0),(1,.70,.5),4,.3)]
            U=s.pt; fl=np.interp(x,[0,.2,.3,.64,.74,1],[0,1.5,1.75,1.8,2.6,4.0]); zz=(U[:,2]*7-fl*2.2)%7; z=1.4-(7-zz)*1.0+0; z=1.4-((U[:,2]*7+fl*2.2)%7); rr=.75*np.sqrt(U[:,0])*(1+.55*np.clip(-z-1.6,0,3)); th=U[:,1]*6.283+.5*np.clip(-z-1,0,4)*(U[:,3]-.5); C=np.stack([rr*np.cos(th)*1.1,rr*np.sin(th)*.8-.25,z],1); 
            if k>.5: C=C[(z<-1.6)|(z>-.2)]; U=U[(z<-1.6)|(z>-.2)]
            ok=np.linalg.norm(C-cam,axis=1)>1.2; sp=specks(C[ok],.0045+.0075*U[ok,4],(.75,.20,.13))
            a=render([w,lf,ch,sp],cam,to,88,L,amb=(.085,.036,.036),env=.45,fog=(.030,.006,.005),fogd=.11,fog0=2.4,ns=ns or 7,lens=.018,focus=np.linalg.norm(to-cam)*.97,shadow=[(0,((0,0,-2),100)),(1,((.3,-.4,-2.6),110)),(2,((-.4,-.8,-3),110))]); im=finish(tone(a,1.0),int(t*30))
            cap(l,t,[(.6,4.2,'MITRAL VALVE',['Not animated. Solved as a','membrane under blood pressure.']),(4.4,7.4,'PRESSURE RISES',['The cords pull taut.','The valve seals. Lub.']),(7.7,9.8,'FILLING',['Pressure falls. It opens again.'])]); f=W/2/np.tan(np.radians(88)/2)/np.linalg.norm(to-cam); scalebar(l,f*.1,10,'10 mm',.75*fade(t,.6,9.8)); ecgdraw(l,x,.55,.75*fade(t,.4,9.8))
        if n=='ao':
            x=ph_ao(t); e=ease(t,T); cam=np.array(lerp((.95,-1.0,4.15),(-.30,-.80,3.75),e)); cam=cam+np.array([-.42,.40,-.15])*(1-float(sm(0,4.0,t))); to=np.array((.0,.02,.80)); L=[((.35,.2,4.6),(1,.90,.80),15,.45),((-.2,.1,-1.6),(1,.68,.42),13,.5),((-.8,.7,3.0),(1,.8,.7),2.2,.2)]; ms=s.o.meshes(x)
            op=float(sm(.355,.41,x)*(1-sm(.565,.64,x))); go=np.interp(x,[0,.36,.41,.56,.64,1],[0,0,.35,2.6,3.0,3.0]); U=s.pt; z=-1.8+((U[:,2]*5.4+go*4.2)%5.4); r_=.70*np.sqrt(U[:,0]); th=U[:,1]*6.283+.3*z; C=np.stack([r_*np.cos(th),r_*np.sin(th),z],1); q=(z>1.0)|(z<.2)|(op>.5); q&=np.linalg.norm(C-cam,axis=1)>1.3; ms.append(specks(C[q],.004+.007*U[q,4],(.80,.16,.10)))
            a=render(ms,cam,to,82,L,amb=(.085,.046,.042),env=.45,fog=(.045,.007,.005),fogd=.05,fog0=3.3,ns=ns or 8,lens=.018,focus=np.linalg.norm(to-cam)*.93,shadow=[(0,((0,0,0),95)),(1,((0,0,2),120))],up=(0,1,0)); im=finish(tone(a,1.0),int(t*30))
            cap(l,t,[(.5,2.3,'AORTIC VALVE',['Three cusps.','A 23 mm ring.']),(2.5,5.3,'EJECTION',['The ventricle fires.','Blood leaves for the body.']),(5.5,8.2,'PRESSURE REVERSES',['Three edges meet as one.','Dub.'])]); f=W/2/np.tan(np.radians(82)/2)/np.linalg.norm(to-cam); scalebar(l,f*.1,10,'10 mm',.75*fade(t,.6,8.3)); ecgdraw(l,x,.55,.75*fade(t,.4,8.3))
        if n=='cut':
            x=ph_cut(t); o=s.o; e=ease(t,T*1.05); az=math.radians(-16+20*e); d=17.6-1.0*e; d+=5.2; bx=-3.0*math.cos(az); by=3.0*math.sin(az); cam=np.array((d*math.sin(az)+bx,d*math.cos(az)+by,5.6-.8*e)); to=np.array((bx,-.5+by,.35)); hf=58; ms=[o.pose(o.cut,x),o.pose(o.cap,x,False)]+o.valves(1-sysk(x),x)
            a=render(ms,cam,to,hf,HL,amb=(.12,.095,.10),env=.5,ns=ns or 8,lens=.06,focus=d-.8,shadow=[(0,((0,0,0),62)),(1,((0,0,0),75))]); im=finish(tone(a,.92),int(t*30))
            fx=lambda p:np.array(p)*[-1,1,1]; Lb=[('Right atrium',(-3.0,-.2,1.2),-1,.6),('Tricuspid valve',(-1.55,.6,-.55),-1,1.1),('Right ventricle',(-1.0,1.2,-2.6),-1,1.6),('Left atrium',(.9,-1.6,2.2),1,.9),('Mitral valve',(1.35,-.95,-.4),1,1.4),('Left ventricle',(2.1,-.2,-2.4),1,1.9)]
            an=lambda q,sg:(lambda c,dd,u,w,R:o.beat((c+u*sg*(1 if u[0]>0 else -1)*R*.72+dd*.30)[None],sysk(x),atk(x))[0])(*o.fl[q][:5]); Lb[1]=(Lb[1][0],an(1,-1),-1,Lb[1][3]); Lb[4]=(Lb[4][0],an(0,1),1,Lb[4][3])
            sl={-1:[330,520,730],1:[330,520,730]}; ct={-1:0,1:0}
            for (nm,p,sd,t0) in Lb:
                X,Y=proj(fx(p),cam,to,hf); k=fade(t,t0,T-.2,.6,.5); y=sl[sd][ct[sd]]; ct[sd]+=1; xe=(318 if sd<0 else 1130); l.dot(X,Y,5,k); xx=X+(xe-X)*float(sm(t0,t0+.6,t)); l.line([(X,Y),(X+(xe-X)*.35 if abs(xx-X)>abs((xe-X)*.35) else xx,y if abs(xx-X)>abs((xe-X)*.35) else Y+(y-Y)*(abs(xx-X)/abs((xe-X)*.35+1e-6))),(xx,y if abs(xx-X)>abs((xe-X)*.35) else Y+(y-Y)*(abs(xx-X)/abs((xe-X)*.35+1e-6)))],2,k*.6); l.text(xe+(-14 if sd<0 else 14),y+11,nm,'gi',38,k,0,'r' if sd<0 else 'l')
            k=fade(t,3.6,T-.2,.8,.5); l.text(W-120,470,'100,000 TIMES A DAY','m',24,k,5,'r'); k=fade(t,5.2,T-.2,.9,.5); l.text(W-120,540,'Modelled, simulated','g',46,k,0,'r'); l.text(W-120,592,'and rendered in code','g',46,k,0,'r'); k=fade(t,6.4,T-.2,.9,.5); l.text(W-120,660,'CLAUDE OPUS 5.6','l',34,k,8,'r'); ecgdraw(l,x,2.4,.75*fade(t,.4,T-.2),1280,1800)
        im=l.comp(im); g=float(sm(0,.35 if n!='ext' else .9,t)*(1-sm(T-(.35 if n!='cut' else 1.1),T-.03,t))); return (im*g).astype(np.uint8) if g<1 else im
def job(n,a,b,out):
    s=S(n); T=[q[2]-q[1] for q in SC if q[0]==n][0]; N=round(T*FPS); i0,i1=round(a*N),round(b*N); tmp=out+'.tmp.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE); t0=time.time()
    for i in range(i0,i1): p.stdin.write(s.frame((i+.5)/FPS,T).tobytes()); (i%10==0) and print(n,i,i1,round((time.time()-t0)/(i-i0+1),2),flush=True)
    p.stdin.close(); p.wait()==0 and os.rename(tmp,out)
if __name__=='__main__':
    eng.init(); W,H=1920,1080
    if sys.argv[1]=='still': n=sys.argv[2]; s=S(n); T=[q[2]-q[1] for q in SC if q[0]==n][0]; [save(f'st_{n}_{q}.png',s.frame(float(q),T)) for q in sys.argv[3:]]
    else: job(sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5])
