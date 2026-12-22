import numpy as np,math
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000; T=43.0; n=int(T*SR); t=np.arange(n)/SR; rg=np.random.default_rng(1); mix=np.zeros((n,2)); wet=np.zeros((n,2))
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,fs=SR,output='sos'),x)
def add(at,s,g=1,pan=0,w=.3):
    i=int(at*SR); 
    if i>=n or i<0: return
    s=s[:n-i]; L,R=math.cos((pan+1)*math.pi/4)*1.414,math.sin((pan+1)*math.pi/4)*1.414; mix[i:i+len(s)]+=np.stack([s*L,s*R],1)*g; wet[i:i+len(s)]+=np.stack([s*L,s*R],1)*g*w
# valve closure sounds: S1 longer and lower (mitral+tricuspid), S2 shorter and higher (aortic+pulmonary, slightly split)
def thump(f,dur,dec,click=.25,seed=0):
    k=int(dur*SR); u=np.arange(k)/SR; r=np.random.default_rng(seed); f_=f*(1+.55*np.exp(-u*38)); s=np.sin(2*np.pi*np.cumsum(f_)/SR)*np.exp(-u*dec)+.5*np.sin(2*np.pi*np.cumsum(f_*1.93)/SR+.6)*np.exp(-u*dec*1.7)+.32*np.sin(2*np.pi*np.cumsum(f_*3.1)/SR)*np.exp(-u*dec*2.6); s+=click*lp(r.standard_normal(k),420)*3*np.exp(-u*dec*2.2); s*=np.minimum(1,u/.004); return np.tanh(s*1.3)*np.minimum(1,(dur-u)/.03)
def lub(at,g=1,slow=1): add(at,thump(46/slow**.35,.55*slow**.5,11/slow**.6,.30,1),g*.95,0,.25); add(at+.022*slow,thump(63/slow**.35,.4,15/slow**.5,.2,2),g*.5,.12,.25)
def dub(at,g=1,slow=1): add(at,thump(66/slow**.35,.34*slow**.5,19/slow**.6,.42,3),g*.75,0,.3); add(at+.030*slow,thump(84/slow**.35,.26,25/slow**.5,.3,4),g*.34,-.12,.3)
XL,XD=.315,.655
def inv(f,x,a,b): g=np.linspace(a,b,6000); v=np.array([f(q) for q in g]); return float(np.interp(x,v,g))
import re; src=open('film.py').read(); ns=dict(np=np,math=math); exec('\n'.join(l for l in src.split('\n') if l.startswith('def ph_')),ns)
S0=dict(ext=0,cap=6.5,mit=13.7,ao=23.7,cut=32.2); ev=[]
for nm,Tn in(('ext',6.5),('cut',10.8)):
    for k in range(0,12):
        for x,fn in((XL,lub),(XD,dub)):
            q=(k+x-.90)*1.55
            if .15<q<Tn-.35: g=min(1,q/1.2)*(1-max(0,(q-Tn+1.6)/1.6)*.7 if nm=='cut' else 1); fn(S0[nm]+q,.85*g); ev.append((round(S0[nm]+q,2),fn.__name__))
for k in range(5): q=6.5+(k*1.55+.5); lub(q,.20); dub(q+.527,.16)                     # heard from far away, inside the lung
tl,td=19.05,29.66          # leaflet contact, read off the rendered frames
lub(tl,1.25,2.6); dub(td,1.25,2.4); ev+= [(round(tl,2),'LUB'),(round(td,2),'DUB')]; print(ev)
# turbulence: filling, ejection, capillary rush
def swell(a,b,pk,lo,hi,g,pan=0):
    k=int((b-a)*SR); u=np.linspace(0,1,k); e=np.where(u<pk,(u/pk)**1.6,((1-u)/(1-pk))**1.4); x=bp(np.random.default_rng(int(a*10)).standard_normal(k),lo,hi); x/=np.abs(x).max(); wob=1+.25*np.sin(2*np.pi*2.3*u*(b-a)+1); add(a,x*e*wob,g,pan,.5)
swell(13.9,tl,.55,70,420,.17,-.2); swell(tl-.9,tl+.05,.93,60,700,.12,.1); ta=S0['ao']; swell(ta+1.7,td,.38,90,900,.30,.1); swell(td-.5,td+.06,.9,120,1500,.12); swell(21.6,23.6,.5,70,380,.15,.2); swell(6.6,13.6,.4,180,1300,.055)
for q in np.arange(6.9,13.3,.43): add(q+rg.uniform(-.05,.05),np.sin(2*np.pi*rg.choice([587,659,880,988])*np.arange(9600)/SR)*np.exp(-np.arange(9600)/SR*16)*np.minimum(1,np.arange(9600)/300),.022,rg.uniform(-.7,.7),1.4)      # cells passing
for a in(6.42,13.62,23.62,32.1): swell(a-.7,a+.55,.6,120,2400,.10)
# score: slow D minor pads, bowed low string, sparse felt-piano
def note(m): return 440*2**((m-69)/12)
def pad(at,dur,ms,g,br=900):
    k=int(dur*SR); u=np.arange(k)/SR; e=np.minimum(1,u/2.2)*np.minimum(1,(dur-u)/2.6); e=e*e*(3-2*e)
    for m in ms:
        for d,p in((-.055,-.7),(.04,.6),(.0,.0)):
            f=note(m+d); ph=2*np.pi*f*u+rg.uniform(0,6)+.6*np.sin(2*np.pi*.17*u+m); s=sum(np.sin(h*ph)/h**1.7 for h in range(1,7)); s=lp(s,br*(1 if m>50 else .6)); add(at,s*e,g/len(ms)*(1.25 if m<50 else 1),p,.7)
def key(at,m,g,pan=0):
    k=int(4.2*SR); u=np.arange(k)/SR; f=note(m); s=sum(a*np.sin(2*np.pi*f*h*(1+.0004*h*h)*u)*np.exp(-u*(1.0+.75*h)) for h,a in((1,1),(2,.42),(3,.20),(4,.09),(5,.05)))*np.minimum(1,u/.006)+.05*lp(rg.standard_normal(k),900)*np.exp(-u*60); add(at,s,g,pan,.95)
for at,d,ms in((0,8.4,(38,50,57,62)),(6.3,9,(34,50,58,65,69)),(13.5,7.2,(43,50,58,62)),(18.6,6.6,(33,49,57,64)),(23.4,7,(34,53,58,65)),(28.6,5.2,(36,52,60,67)),(32.0,6.2,(38,53,57,65,69)),(36.6,6.4,(38,50,57,62,66,69))): pad(at,d,ms,.17)
for at,m,g in((1.0,69,.10),(2.2,74,.10),(3.8,77,.09),(5.2,76,.08),(7.0,74,.09),(8.6,77,.09),(10.2,81,.09),(11.8,79,.08),(14.3,74,.09),(16.0,70,.08),(20.2,73,.09),(21.8,76,.09),(24.2,77,.09),(26.2,82,.11),(27.4,81,.09),(30.9,79,.09),(32.5,81,.10),(34.1,77,.09),(35.8,74,.09),(37.4,78,.12),(38.9,81,.11),(40.4,86,.10)): key(at,m,g*.95,.25*math.sin(at*3))
ir_n=int(3.4*SR); e=np.exp(-np.arange(ir_n)/SR*2.0); ir=np.stack([lp(rg.standard_normal(ir_n),3600)*e,lp(rg.standard_normal(ir_n),3600)*e],1); ir[:int(.018*SR)]=0; ir/=np.sqrt((ir**2).sum(0)); rv=np.stack([fftconvolve(wet[:,c],ir[:,c])[:n] for c in(0,1)],1)
x=mix+.42*rv; x=np.stack([sosfilt(butter(2,28,'high',fs=SR,output='sos'),x[:,c]) for c in(0,1)],1); x*=np.minimum(1,t/.4)[:,None]*np.clip((T-t)/2.2,0,1)[:,None]**1.3; x/=np.abs(x).max()/1.6; x=np.tanh(x)*.93; print('rms',np.sqrt((x**2).mean()),'peak',np.abs(x).max()); wavfile.write('score.wav',SR,(x*32767).astype(np.int16))
