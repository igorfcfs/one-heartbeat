# collagen map: u=theta (10.2 cm), v=s (0 annulus .. 1 edge). R: tissue density, painted fibre by fibre
import cairocffi as C,numpy as np,cv2
from simio import load
NT,NS,*_=load(); W,H=6144,1536; rng=np.random.default_rng(3)
ins=sorted({int(l.split()[2])//NS for l in open('chord.txt') if l[0]=='I'})
sf=C.ImageSurface(C.FORMAT_A8,W,H); c=C.Context(sf); c.set_line_cap(C.LINE_CAP_ROUND)
def line(P,w,a):
    c.set_line_width(w); c.set_source_rgba(1,1,1,a)
    for off in(-W,0,W):
        c.move_to(P[0][0]+off,P[0][1]); c.curve_to(P[1][0]+off,P[1][1],P[2][0]+off,P[2][1],P[3][0]+off,P[3][1]); c.stroke()
for n in range(5200):                       # fans running from chordal insertions into the belly
    x=ins[rng.integers(len(ins))]/NT*W; sp=rng.normal(0,150); L=rng.uniform(.25,.95)**1.3*H
    line([(x+rng.normal(0,7),H),(x+sp*.25,H-L*.3),(x+sp*.8,H-L*.65),(x+sp*1.6+rng.normal(0,60),H-L)],rng.uniform(.8,2.6),rng.uniform(.05,.22))
for n in range(3600):                       # interwoven circumferential / oblique net
    x,y=rng.uniform(0,W),rng.uniform(0,H); a=rng.normal(0,.55); L=rng.uniform(120,620); b=rng.normal(0,60,2)
    line([(x,y),(x+L*.33*np.cos(a),y+L*.33*np.sin(a)+b[0]),(x+L*.66*np.cos(a),y+L*.66*np.sin(a)+b[1]),(x+L*np.cos(a),y+L*np.sin(a))],rng.uniform(.7,2.0),rng.uniform(.04,.17))
for x in ins:                               # thick roots of the chordae
    for k in range(9): line([(x/NT*W,H),(x/NT*W+rng.normal(0,10),H*.93),(x/NT*W+rng.normal(0,34),H*.85),(x/NT*W+rng.normal(0,75),H*rng.uniform(.6,.8))],rng.uniform(3,9),.13)
F=np.frombuffer(sf.get_data(),np.uint8).reshape(H,sf.get_stride())[:,:W].astype(np.float32)/255
v=np.linspace(0,1,H)[:,None]
base=.34*np.exp(-(v/.10)**2)+.10+.34*np.clip((v-.55)/.4,0,1)**1.5   # thick hinge, thin clear zone, rough zone
nz=cv2.resize(rng.standard_normal((24,96)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); nz2=cv2.resize(rng.standard_normal((120,480)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
D=np.clip(base+.62*F+.07*nz+.035*nz2*(.4+v),0,1); D[:, :60]=D[:, :60]*np.linspace(0,1,60)+D[:, -60:]*np.linspace(1,0,60)
cv2.imwrite('collagen.png',(D[::-1]*255).astype(np.uint8))
