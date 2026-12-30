// WebGL2 port of one-heartbeat/src/rend.c and the tone/finish stages of eng.py.
// Same formulas, same constants, same sampling pattern. Nothing in the shading is approximated further.
const SM = 1400, NEAR = 0.30, SNEAR = 0.02;

const HASH = `
uint hs(uint x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
float h01(uint a,uint b){return float(hs(a*0x9e3779b1u^hs(b))>>8)*(1./16777216.);}`;

const VS = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in vec3 aV; layout(location=1) in vec3 aN; layout(location=2) in vec4 aC; layout(location=3) in vec4 aQ; layout(location=4) in vec3 aX;
uniform int uMode;                 // 0 static, 1 heart beat(), 2 ventricle wall, 3 simulated leaflet grid, 4 capillary wall
uniform bool uFixN;                // section cap: normal is not recomputed
uniform float uK,uA; uniform vec3 uAx,uB; uniform vec3 uHd0,uHd1; uniform vec3 uEye;
uniform sampler2D tPos,tNrm; uniform int uGridW;
uniform vec3 uC; uniform mat3 uR; uniform float uF; uniform vec2 uCtr,uSize,uLens; uniform float uZf; uniform bool uShadow;
out vec3 vP,vN; out vec4 vK,vQ;
invariant gl_Position;
float sm(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
vec3 beat(vec3 v){                 // scenes.Heart.beat
  float l=dot(v-uB,uAx); vec3 ctr=uB+l*uAx; float w=sm(-.6,1.6,l); vec3 o=v+(ctr-v)*w*.115*uK-uAx*(clamp(l,0.,9.)*.055*uK);
  float wa=(1.-sm(-1.2,.6,l))*sm(5.2,2.6,v.z); o+=(vec3(-.8,-.9,1.7)-o)*(wa*.045*uA);
  float wb=sm(-.2,-2.,l)*sm(-6.,-2.,l); return o+vec3(0,0,-.22)*wb*uK;}
void main(){
  vec3 v=aV,n=aN; vK=aC; vQ=aQ;
  if(uMode==1){
    v=beat(aV);
    if(!uFixN){ vec3 h=abs(aN.z)<.9?vec3(0,0,1):vec3(1,0,0); vec3 a=normalize(cross(h,aN)),b=cross(aN,a); const float e=.02;
      n=normalize(cross(beat(aV+a*e)-beat(aV-a*e),beat(aV+b*e)-beat(aV-b*e))); }
    v.x=-v.x; n.x=-n.x;
  } else if(uMode==2){             // valve.wall
    vec3 d=aV*vec3(-.13,-.13,0.)*(uK*aX.z); d.z+=.18*uK*aX.z; v=aV+d*(1.-aX.x)+(aX.y<0.?uHd0:uHd1)*aX.x;
  } else if(uMode==3){ ivec2 p=ivec2(gl_VertexID%uGridW,gl_VertexID/uGridW); v=texelFetch(tPos,p,0).xyz; n=texelFetch(tNrm,p,0).xyz; }
  else if(uMode==4){ float nv=abs(dot(normalize(uEye-aV),aN)); vQ.w=clamp(.035+.75*pow(1.-nv,2.6)+.34*aX.x,0.,1.); }
  vP=v; vN=n;
  vec3 c=uR*(v-uC); float z=c.z;
  if(uShadow){ gl_Position=vec4(uF*c.x*2./uSize.x,-uF*c.y*2./uSize.y,z-2.*${SNEAR.toFixed(2)},z); }
  else { float s=uF*(1.-z/uZf); float X=uCtr.x*z+uF*c.x-uLens.x*s,Y=uCtr.y*z-uF*c.y+uLens.y*s; gl_Position=vec4(2.*X/uSize.x-z,z-2.*Y/uSize.y,z-2.*${NEAR.toFixed(2)},z); }
}`;

const FS_DEPTH = `#version 300 es
precision highp float; precision highp int;
in vec3 vP,vN; in vec4 vK,vQ; uniform bool uStoch,uShadow; uniform int uId,uSeed; uniform vec2 uSize;
${HASH}
void main(){ if(uStoch){ int y=int(gl_FragCoord.y); if(!uShadow)y=int(uSize.y)-1-y; int i=y*int(uSize.x)+int(gl_FragCoord.x);
  float h=h01(uint(i),uint(uId)*7u+3u)+float(uSeed)*(.6180340+.1173*float(uId&3)); h-=floor(h); if(h>vQ.w)discard; } }`;

const FS_SHADE = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray;
in vec3 vP,vN; in vec4 vK,vQ; out vec4 o;
uniform vec3 uC; uniform vec2 uSize; uniform int uSub;
uniform float mBump,mBscale,mRough,mCoat,mSss,mTrans,mEnv,mFib;
uniform vec3 uAmb,uFog; uniform float uEnv,uFogd,uFog0;
uniform int uNl; uniform vec3 uLp[5],uLc[5]; uniform float uLr[5]; uniform mat3 uSR[4]; uniform float uSF[4]; uniform sampler2DArray tSh;
${HASH}
float sat(float x){return clamp(x,0.,1.);}
float gn(vec3 p,out vec3 G){
  vec3 f=floor(p); ivec3 I=ivec3(f); p-=f; vec3 u=p*p*p*(p*(p*6.-15.)+10.),du=30.*p*p*(p*(p-2.)+1.); float s=0.; G=vec3(0);
  for(int i=0;i<8;i++){ ivec3 c=ivec3(i&1,(i>>1)&1,i>>2); ivec3 q=I+c; uint h=hs(uint(q.x)*73856093u^uint(q.y)*19349663u^uint(q.z)*83492791u);
    vec3 g=(vec3(float(h&1023u),float((h>>10)&1023u),float((h>>20)&1023u))-511.5)/512.; vec3 cf=vec3(c); float d=dot(g,p-cf); vec3 w=mix(1.-u,u,cf),dw=mix(-du,du,cf);
    float k=w.x*w.y*w.z; s+=k*d; G+=k*g+vec3(dw.x*w.y*w.z,dw.y*w.x*w.z,dw.z*w.x*w.y)*d; }
  return s; }
void main(){
  int i=(int(uSize.y)-1-int(gl_FragCoord.y))*int(uSize.x)+int(gl_FragCoord.x);
  vec3 P=vP,V=uC-P; float dist=length(V); V/=dist; vec3 N=vN/(length(vN)+1e-9); if(dot(N,V)<0.&&mTrans>0.)N=-N;
  vec3 Nd=N,Nc=N; float cav=0.;
  if(mBump>0.){ vec3 g,g2,g3; vec3 Q=vQ.xyz*mBscale; float a=gn(Q,g),b=gn(Q*2.7+vec3(5,0,0),g2); cav=a*.7+b*.4; gn(P*mFib,g3);
    Nd=normalize(Nd-mBump*(g+.6*g2)); Nc=normalize(Nc-(mBump*(.45*g+.25*g2)+mBump*.55*g3)); }
  float ao=vK.w; vec3 al=vK.rgb*(1.+.75*cav);
  vec3 c=al*uAmb*pow(vec3(ao),1.-.45*al)*(.75+.25*Nd.z);
  float nv=max(dot(Nc,V),.02),fr=.028+.972*pow(1.-nv,5.); vec3 Rf=2.*dot(Nc,V)*Nc-V; vec3 spc=vec3(0);
  for(int l=0;l<uNl;l++){
    vec3 D=uLp[l]-P; float r2=dot(D,D),rl=inversesqrt(r2),at=1./(r2+uLr[l]*uLr[l]); vec3 L=D*rl; float vis=1.;
    if(l<4&&uSF[l]>0.){ vec3 e=uSR[l]*(-D); if(e.z>.02){ float iz=1./e.z; uint sd=uint(i)*3u+uint(l); float an=6.2832*h01(sd,uint(uSub)*17u+3u),rr=sqrt(h01(sd,uint(uSub)*29u+11u)),blk=0.;
        float ker=min(uLr[l]*uSF[l]*iz*.22,26.); vec2 s=vec2(${SM/2}.)+uSF[l]*vec2(e.x,-e.y)*iz;
        for(int q=0;q<3;q++){ float aa=an+float(q)*2.094,r3=ker*(q==0?rr:q==1?abs(rr-.4):.6*rr); ivec2 u=ivec2(s+vec2(cos(aa),sin(aa))*r3); if(u.x<0||u.y<0||u.x>=${SM}||u.y>=${SM})continue;
          float d=texelFetch(tSh,ivec3(u,l),0).r; if(d<1.&&${SNEAR.toFixed(2)}/(1.-d)<e.z-.02-.012*e.z)blk+=1.; }
        vis=1.-blk/3.; } }
    float nl=dot(Nd,L),gl=dot(N,L);
    vec3 w=mSss*vec3(.55,.16,.10),mx=vec3(.5*(nl+gl),nl,nl),df=clamp((mx+w)/(1.+w),0.,1.); vec3 v2=vec3(vis+(1.-vis)*.10*mSss,vis,vis);
    c+=al*uLc[l]*at*df*v2*.32*(.35+.65*ao);
    if(mTrans>0.){ float bt=sat(-gl*.8+.2),vv=vis>.3?1.:.35+vis; c+=mTrans*uLc[l]*at*bt*exp(-vQ.w*vec3(1.1,2.3,3.6))*vv*.32*(.5+.5*vK.rgb); }
    vec3 H=L+V; float hn=1./sqrt(dot(H,H)+1e-9),nh=sat(dot(Nc,H)*hn),nlc=sat(dot(Nc,L));
    if(nlc>0.&&vis>0.){ float ro=mRough+uLr[l]*rl*.30,a2=ro*ro*ro*ro,dn=nh*nh*(a2-1.)+1.,Dg=a2/(3.1416*dn*dn),g=1./(4.*max(nlc,.1)*max(nv,.12)),hv=sat(dot(H,V)*hn),fs=.03+.97*pow(1.-hv,5.);
      spc+=min(Dg*g*fs*nlc*vis*mCoat,14.)*uLc[l]*at; }
  }
  float e1=sat(Rf.z*.6+.25),e2=sat(-Rf.y*.5+Rf.x*.4),ee=(e1*e1*.9+e2*e2*e2*.6)*mEnv*uEnv*ao*ao;
  c+=spc*(.25+.75*ao)+fr*ee*vec3(1.,.86,.80)*mCoat;
  float fg=1.-exp(-max(dist-uFog0,0.)*uFogd); o=vec4(c*(1.-fg)+uFog*fg,1.);
}`;

const VS_Q = `#version 300 es
void main(){ vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.); gl_Position=vec4(p,0,1); }`;
const H_Q = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; out vec4 o;`;
const FS_COPY = H_Q + `uniform sampler2D t0; uniform float uW; void main(){o=texelFetch(t0,ivec2(gl_FragCoord.xy),0)*uW;}`;
// box downsample by 4 (cv2 INTER_AREA); optional bloom threshold
const FS_AREA = H_Q + `uniform sampler2D t0; uniform float uScale; uniform bool uThr;
void main(){ ivec2 b=ivec2(gl_FragCoord.xy)*4; vec3 s=vec3(0); for(int y=0;y<4;y++)for(int x=0;x<4;x++)s+=texelFetch(t0,b+ivec2(x,y),0).rgb; s*=uScale/16.; if(uThr)s=min(max(s-.55,0.),4.); o=vec4(s,1);}`;
const FS_BLUR = H_Q + `uniform sampler2D t0; uniform ivec2 uDir; uniform float uSig;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1; int r=int(ceil(uSig*4.)); vec3 s=vec3(0); float w=0.; for(int k=-r;k<=r;k++){ float g=exp(-.5*float(k*k)/(uSig*uSig)); ivec2 q=p+uDir*k; q=abs(q); q=m-abs(m-q); s+=g*texelFetch(t0,q,0).rgb; w+=g; } o=vec4(s/w,1);}`;
const FS_BLOOM = H_Q + `uniform sampler2D t0,t1; uniform vec2 uSize; void main(){ vec2 u=gl_FragCoord.xy/uSize; o=vec4(texelFetch(t0,ivec2(gl_FragCoord.xy),0).rgb*.6+texture(t1,u).rgb*.9,1);}`;
const FS_FINISH = H_Q + `uniform sampler2D t0,t1,tG; uniform vec2 uSize,uGo; uniform float uExp,uGrain,uGain,uGs;
void main(){ vec2 u=gl_FragCoord.xy/uSize; vec3 x=texelFetch(t0,ivec2(gl_FragCoord.xy),0).rgb*uExp; x+=texture(t1,u).rgb*.12*vec3(1.,.72,.5);
  x=vec3(dot(x,vec3(.88,.09,.03)),dot(x,vec3(.05,.90,.05)),dot(x,vec3(.04,.10,.86)));
  x=clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); float l=(x.r+x.g+x.b)/3.; x=pow(clamp(l+(x-l)*1.06,0.,1.),vec3(1./2.2));
  vec2 p=u-.5; float v=clamp(1.-(p.x*p.x*1.1+p.y*p.y*1.2),0.,1.); x=x*(.65+.35*pow(v,1.6))+(texture(tG,gl_FragCoord.xy*uGs/1024.+uGo).r)*uGrain;
  o=vec4(floor(floor(clamp(x,0.,1.)*255.)*uGain)/255.,1); }`;
// leaflet grid: cubic B-spline refinement x2, then normals, fibre relief, normals (valve.refine / valve.meshes)
const FS_REFINE = H_Q + `uniform sampler2D t0; vec4 wt(int i){return (i&1)==0?vec4(1.,4.,1.,0.)/6.:vec4(1.,23.,23.,1.)/48.;}
void main(){ ivec2 p=ivec2(gl_FragCoord.xy),b=p/2+1; vec4 wx=wt(p.x),wy=wt(p.y); vec3 s=vec3(0); for(int y=0;y<4;y++)for(int x=0;x<4;x++)s+=wx[x]*wy[y]*texelFetch(t0,min(b+ivec2(x,y),textureSize(t0,0)-1),0).xyz; o=vec4(s,1);}`;
const FS_GNRM = H_Q + `uniform sampler2D t0; uniform bool uWrap; ivec2 Z; // x: along s (j), y: around (i)
vec3 P(int i,int j){ if(uWrap)i=(i+Z.y)%Z.y; return texelFetch(t0,ivec2(j,i),0).xyz; } bool ok(int i,int j){return j>=0&&j<Z.x-1&&(uWrap||(i>=0&&i<Z.y-1));}
vec3 T(vec3 a,vec3 b,vec3 c){return cross(b-a,c-a);}
void main(){ Z=textureSize(t0,0); int j=int(gl_FragCoord.x),i=int(gl_FragCoord.y); vec3 n=vec3(0),v=P(i,j);
  if(ok(i,j)){ vec3 c=P(i+1,j+1); n+=T(v,P(i+1,j),c)+T(v,c,P(i,j+1)); }
  if(ok(i-1,j)) n+=T(P(i-1,j),v,P(i,j+1));
  if(ok(i-1,j-1)){ vec3 a=P(i-1,j-1); n+=T(a,P(i,j-1),v)+T(a,v,P(i-1,j)); }
  if(ok(i,j-1)) n+=T(P(i,j-1),P(i+1,j),v);
  o=vec4(n/(length(n)+1e-12),1); }`;
const FS_GDISP = H_Q + `uniform sampler2D t0,t1,t2; void main(){ ivec2 p=ivec2(gl_FragCoord.xy); o=vec4(texelFetch(t0,p,0).xyz+texelFetch(t1,p,0).xyz*((texelFetch(t2,p,0).r-.4)*.02),1);}`;

// bump, bump scale, rough, coat, sss, trans, env, fib   (scenes.mats)
const D = (o) => Object.assign({ bump: 0, bscale: 8, rough: .25, coat: 1, sss: 1, trans: 0, env: 1, fib: 20 }, o);
export const MATS = {
  0: D({ bump: .30, bscale: 9, rough: .20, coat: 1, sss: 1, env: 1, fib: 7 }), 1: D({ bump: .08, bscale: 1, rough: .24, coat: .7, sss: .6, trans: 1.9, env: .6, fib: 6 }), 2: D({ bump: .06, bscale: 6, rough: .18, coat: .9, sss: 1.3, trans: .12, env: .8, fib: 9 }),
  3: D({ bump: .15, bscale: 2.4, rough: .24, coat: .9, sss: .9, env: 1, fib: 5 }), 4: D({ bump: .07, bscale: 2.2, rough: .26, coat: .8, sss: 1, env: .9, fib: 4 }), 5: D({ bump: .05, bscale: .8, rough: .24, coat: .8, sss: 1.3, env: .9, fib: .5 }),
  6: D({ bump: .10, bscale: .5, rough: .20, coat: 1.3, sss: .6, trans: .9, env: 1.2, fib: .6 }), 7: D({ bump: 0, rough: .3, coat: .5, sss: 1.5, env: .3, fib: 5 }), 8: D({ bump: .12, bscale: .35, rough: .30, coat: .6, sss: 1, trans: .5, env: .7, fib: .3 }),
  9: D({ bump: .10, bscale: 3, rough: .22, coat: 1, sss: 1, trans: 1e-4, env: 1, fib: 4 }), 10: D({ bump: .13, bscale: 1.6, rough: .34, coat: .55, sss: 1, trans: 1e-4, env: .6, fib: 6 }),
};

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a) => Math.hypot(...a), norm = (a) => { const l = len(a); return a.map((q) => q / l); };
export const vec = { sub, cross, len, norm };
export function look(pos, to, up = [0, 0, 1]) { const f = norm(sub(to, pos)), r = norm(cross(f, up)), u = cross(r, f); return [r, u, f]; }

export class Engine {
  constructor(canvas) {
    const gl = this.gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    if (!gl) throw new Error('webgl2'); if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('float');
    gl.getExtension('EXT_float_blend'); this.canvas = canvas;
    this.p = { depth: this.prog(VS, FS_DEPTH), shade: this.prog(VS, FS_SHADE), copy: this.prog(VS_Q, FS_COPY), area: this.prog(VS_Q, FS_AREA), blur: this.prog(VS_Q, FS_BLUR), bloom: this.prog(VS_Q, FS_BLOOM), fin: this.prog(VS_Q, FS_FINISH), refine: this.prog(VS_Q, FS_REFINE), gnrm: this.prog(VS_Q, FS_GNRM), gdisp: this.prog(VS_Q, FS_GDISP) };
    this.empty = gl.createVertexArray();
    this.sh = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.sh); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.DEPTH_COMPONENT32F, SM, SM, 4); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, k, gl.NEAREST);
    this.shf = [0, 1, 2, 3].map((l) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, this.sh, 0, l); gl.drawBuffers([gl.NONE]); return f; });
    const g = new Float32Array(1024 * 1024); for (let i = 0; i < g.length; i++) g[i] = Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(6.2831853 * Math.random());
    this.grain = this.tex(1024, 1024, gl.R16F, gl.RED, gl.FLOAT, g, gl.LINEAR, gl.REPEAT);
    this.W = 0; this.H = 0;
  }
  prog(vs, fs) {
    const gl = this.gl, p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), k = a.name.replace('[0]', ''); u[k] = gl.getUniformLocation(p, a.name); } return { p, u };
  }
  tex(w, h, int, fmt, type, data = null, filt = this.gl.NEAREST, wrap = this.gl.CLAMP_TO_EDGE) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, int, w, h, 0, fmt, type, data); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap); return t; }
  target(w, h, int = this.gl.RGBA16F, depth = false, filt) { const gl = this.gl, t = this.tex(w, h, int, gl.RGBA, gl.FLOAT, null, filt), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); let d; if (depth) { d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT32F, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); } return { t, f, w, h, d }; }
  free(o) { if (!o) return; const gl = this.gl; gl.deleteTexture(o.t); gl.deleteFramebuffer(o.f); o.d && gl.deleteRenderbuffer(o.d); }
  resize(w, h) {
    w = Math.max(64, Math.round(w / 16) * 16); h = Math.max(64, Math.floor(h / 8) * 8); if (w === this.W && h === this.H) return false; const gl = this.gl;
    for (const k of ['sub', 'acc', 'q0', 'q1', 'q2', 's0', 's1']) this.free(this[k]);
    this.W = w; this.H = h; this.canvas.width = w; this.canvas.height = h; const w4 = w >> 2, h4 = h >> 2, w16 = w4 >> 2, h16 = Math.max(1, h4 >> 2);
    this.sub = this.target(w, h, gl.RGBA16F, true); this.acc = this.target(w, h, gl.RGBA32F); for (const k of ['q0', 'q1', 'q2']) this[k] = this.target(w4, h4, gl.RGBA16F, false, gl.LINEAR); this.s0 = this.target(w16, h16, gl.RGBA16F, false, gl.LINEAR); this.s1 = this.target(w16, h16, gl.RGBA16F, false, gl.LINEAR); return true;
  }
  quad(pr, dst, texs, set) { const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.f : null); gl.viewport(0, 0, dst ? dst.w : this.W, dst ? dst.h : this.H); gl.disable(gl.DEPTH_TEST); gl.useProgram(pr.p); let i = 0; for (const [k, t] of Object.entries(texs)) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(pr.u[k], i++); } set && set(pr.u); gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3); }

  // ---- geometry
  mesh({ v, n, c, q, t, aux, mat, mode = 0, dynamic = false, fixN = false, grid = null }) {
    const gl = this.gl, m = { mat, mode, fixN, grid, count: t.length, vao: gl.createVertexArray(), b: {} }; gl.bindVertexArray(m.vao);
    const at = (loc, name, d, size) => { if (!d) return; const b = m.b[name] = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, dynamic ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); };
    at(0, 'v', v, 3); at(1, 'n', n, 3); at(2, 'c', c, 4); at(3, 'q', q, 4); at(4, 'x', aux, 3); m.ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, t, dynamic ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); gl.bindVertexArray(null); return m;
  }
  update(m, o) { const gl = this.gl; gl.bindVertexArray(null); for (const k in o) { if (k === 't') { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, o.t, gl.DYNAMIC_DRAW); m.count = o.t.length; } else { gl.bindBuffer(gl.ARRAY_BUFFER, m.b[k]); gl.bufferData(gl.ARRAY_BUFFER, o[k], gl.DYNAMIC_DRAW); } } }
  drop(m) { const gl = this.gl; Object.values(m.b).forEach((b) => gl.deleteBuffer(b)); gl.deleteBuffer(m.ib); gl.deleteVertexArray(m.vao); }
  // coefficient grid (h rows around, w columns along) refined to H x W on the GPU
  grid(cw, ch, W, H, wrap, den) { const gl = this.gl, T = () => this.target(W, H, gl.RGBA32F); return { cw, ch, W, H, wrap, coef: this.tex(cw, ch, gl.RGB32F, gl.RGB, gl.FLOAT), den: this.tex(W, H, gl.R32F, gl.RED, gl.FLOAT, den), a: T(), an: T(), pos: T(), nrm: T() }; }
  gridUpdate(g, data) {
    const gl = this.gl; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, g.coef); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, g.cw, g.ch, gl.RGB, gl.FLOAT, data); gl.disable(gl.BLEND);
    this.quad(this.p.refine, g.a, { t0: g.coef }); const w = (u) => gl.uniform1i(u.uWrap, g.wrap ? 1 : 0); this.quad(this.p.gnrm, g.an, { t0: g.a.t }, w); this.quad(this.p.gdisp, g.pos, { t0: g.a.t, t1: g.an.t, t2: g.den }); this.quad(this.p.gnrm, g.nrm, { t0: g.pos.t }, w);
  }
  gridFree(g) { for (const k of ['a', 'an', 'pos', 'nrm']) this.free(g[k]); this.gl.deleteTexture(g.coef); this.gl.deleteTexture(g.den); }

  drawAll(pr, sc, shade, shadow) {
    const gl = this.gl, u = pr.u;
    sc.meshes.forEach((m, id) => {
      if (!m.count || (shadow && (m.mat === 6 || m.mat === 8))) return; const M = MATS[m.mat];
      gl.uniform1i(u.uMode, m.mode); gl.uniform1i(u.uFixN, m.fixN ? 1 : 0); if (u.uK) gl.uniform1f(u.uK, m.k ?? sc.k ?? 0); if (u.uA) gl.uniform1f(u.uA, sc.a ?? 0);
      if (sc.ax) { gl.uniform3fv(u.uAx, sc.ax); gl.uniform3fv(u.uB, sc.B); } if (sc.hd) { gl.uniform3fv(u.uHd0, sc.hd[0]); gl.uniform3fv(u.uHd1, sc.hd[1]); } gl.uniform3fv(u.uEye, sc.cam);
      if (m.grid) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, m.grid.pos.t); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, m.grid.nrm.t); gl.uniform1i(u.uGridW, m.grid.W); }
      if (shade) { gl.uniform1f(u.mBump, M.bump); gl.uniform1f(u.mBscale, M.bscale); gl.uniform1f(u.mRough, M.rough); gl.uniform1f(u.mCoat, M.coat); gl.uniform1f(u.mSss, M.sss); gl.uniform1f(u.mTrans, M.trans); gl.uniform1f(u.mEnv, M.env); gl.uniform1f(u.mFib, M.fib); }
      else { gl.uniform1i(u.uStoch, M.trans > 0 ? 1 : 0); gl.uniform1i(u.uId, id); }
      gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.count, gl.UNSIGNED_INT, 0);
    });
  }
  use(pr) { const gl = this.gl; gl.useProgram(pr.p); gl.uniform1i(pr.u.tPos, 1); gl.uniform1i(pr.u.tNrm, 2); }
  shadows(sc) {
    const gl = this.gl, pr = this.p.depth; this.SR = new Float32Array(36); this.SF = new Float32Array(4); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(true);
    for (const [l, [to, fov]] of sc.shadow) {
      const Lp = sc.lights[l][0]; let d = norm(sub(to, Lp)); const up = Math.abs(d[2]) > .9 ? [1, 0, 0] : [0, 0, 1], a = norm(cross(d, up)), b = cross(a, d), F = SM * .5 / Math.tan(fov * Math.PI / 360);
      this.SR.set([a[0], b[0], d[0], a[1], b[1], d[1], a[2], b[2], d[2]], l * 9); this.SF[l] = F;
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.shf[l]); gl.viewport(0, 0, SM, SM); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); this.use(pr); const u = pr.u;
      gl.uniform1i(u.uShadow, 1); gl.uniform2f(u.uSize, SM, SM); gl.uniform3fv(u.uC, Lp); gl.uniformMatrix3fv(u.uR, false, this.SR.subarray(l * 9, l * 9 + 9)); gl.uniform1f(u.uF, F); gl.uniform1i(u.uSeed, 977 + l); this.drawAll(pr, sc, false, true);
    }
  }
  // one stratified sub-frame: jittered pixel, lens position, shadow rotation. weight is added to the accumulator
  subframe(sc, s, jx, jy, lx, ly, weight, clear) {
    const gl = this.gl, { W, H } = this, R = look(sc.cam, sc.to, sc.up), Rm = [R[0][0], R[1][0], R[2][0], R[0][1], R[1][1], R[2][1], R[0][2], R[1][2], R[2][2]], F = this.focal(sc.hfov);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.sub.f); gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearColor(...sc.fog, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const cam = (pr) => { this.use(pr); const u = pr.u; gl.uniform1i(u.uShadow, 0); gl.uniform2f(u.uSize, W, H); gl.uniform3fv(u.uC, sc.cam); gl.uniformMatrix3fv(u.uR, false, Rm); gl.uniform1f(u.uF, F); gl.uniform2f(u.uCtr, W * .5 + jx, H * .5 + jy); gl.uniform2f(u.uLens, lx, ly); gl.uniform1f(u.uZf, sc.focus); return u; };
    let u = cam(this.p.depth); gl.uniform1i(u.uSeed, s + 1); gl.depthFunc(gl.LESS); gl.colorMask(false, false, false, false); this.drawAll(this.p.depth, sc, false, false); gl.colorMask(true, true, true, true);
    u = cam(this.p.shade); gl.depthFunc(gl.EQUAL); gl.depthMask(false); gl.uniform1i(u.uSub, s); gl.uniform3fv(u.uAmb, sc.amb); gl.uniform3fv(u.uFog, sc.fog); gl.uniform1f(u.uEnv, sc.env); gl.uniform1f(u.uFogd, sc.fogd || 0); gl.uniform1f(u.uFog0, sc.fog0 || 0);
    const L = sc.lights; gl.uniform1i(u.uNl, L.length); gl.uniform3fv(u.uLp, L.flatMap((l) => l[0])); gl.uniform3fv(u.uLc, L.flatMap((l) => l[1].map((q) => q * l[2]))); gl.uniform1fv(u.uLr, L.map((l) => l[3])); gl.uniformMatrix3fv(u.uSR, false, this.SR); gl.uniform1fv(u.uSF, this.SF);
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.sh); gl.uniform1i(u.tSh, 3); this.drawAll(this.p.shade, sc, true, false); gl.depthMask(true);
    if (clear) { gl.bindFramebuffer(gl.FRAMEBUFFER, this.acc.f); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); this.quad(this.p.copy, this.acc, { t0: this.sub.t }, (q) => gl.uniform1f(q.uW, weight)); gl.disable(gl.BLEND);
  }
  // film framing always fits inside the window
  focal(hfov) { return Math.min(this.W, this.H * 16 / 9) / 2 / Math.tan(hfov * Math.PI / 360); }
  // eng.render sampling pattern: sample s of ns
  static pattern(s, ns, lens) { const r = Math.sqrt((s + .5) / ns) * lens, a = s * 2.39996; return [((s * .7548777) % 1) - .5, ((s * .5698403) % 1) - .5, r * Math.cos(a), r * Math.sin(a)]; }
  present(exp, scale, gain = 1, grain = .012, seed = 0) {
    const gl = this.gl, S = this.H / 1080, bl = (src, dst, x, y, sig) => this.quad(this.p.blur, dst, { t0: src.t }, (u) => { gl.uniform2i(u.uDir, x, y); gl.uniform1f(u.uSig, sig); }); gl.disable(gl.BLEND);
    this.quad(this.p.area, this.q0, { t0: this.acc.t }, (u) => { gl.uniform1f(u.uScale, exp * scale); gl.uniform1i(u.uThr, 1); }); this.quad(this.p.area, this.s0, { t0: this.q0.t }, (u) => { gl.uniform1f(u.uScale, 1); gl.uniform1i(u.uThr, 0); });
    bl(this.q0, this.q1, 1, 0, 5 * S); bl(this.q1, this.q2, 0, 1, 5 * S); bl(this.s0, this.s1, 1, 0, 6 * S); bl(this.s1, this.s0, 0, 1, 6 * S);
    this.quad(this.p.bloom, this.q1, { t0: this.q2.t, t1: this.s0.t }, (u) => gl.uniform2f(u.uSize, this.q1.w, this.q1.h));
    this.quad(this.p.fin, null, { t0: this.acc.t, t1: this.q1.t, tG: this.grain }, (u) => { gl.uniform2f(u.uSize, this.W, this.H); gl.uniform1f(u.uExp, exp * scale); gl.uniform1f(u.uGrain, grain); gl.uniform1f(u.uGain, gain); gl.uniform1f(u.uGs, .5 / Math.max(S, .5)); gl.uniform2f(u.uGo, (seed * .7548777) % 1, (seed * .5698403) % 1); });
  }
  // live frame: ns of the film's n samples, continuing the sequence; mix<1 keeps part of the previous frame
  accumulate(sc, ns, first, n, mix) {
    const gl = this.gl; if (mix < 1) { gl.enable(gl.BLEND); gl.blendColor(0, 0, 0, 1 - mix); gl.blendFunc(gl.ZERO, gl.CONSTANT_ALPHA); this.quad(this.p.copy, this.acc, { t0: this.sub.t }, (u) => gl.uniform1f(u.uW, 0)); gl.disable(gl.BLEND); }
    for (let i = 0; i < ns; i++) { const s = (first + i) % (n * 97); this.subframe(sc, s, ...Engine.pattern(s % n, n, sc.lens), mix / ns, i === 0 && mix >= 1); }
  }
  film(sc, ns, grain = .012, seed = 0, gain = 1) { this.shadows(sc); for (let s = 0; s < ns; s++) this.subframe(sc, s, ...Engine.pattern(s, ns, sc.lens), 1 / ns, s === 0); this.present(sc.exp, 1, gain, grain, seed); }
}
