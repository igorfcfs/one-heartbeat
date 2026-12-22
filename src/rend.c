// visibility-buffer software renderer for wet tissue. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef struct{const float*v,*n,*c,*q;const int*t;int nt,mat;}Mesh;   // c: rgb + ao ; q: noise coords xyz + alpha/thickness
typedef struct{float bump,bscale,rough,coat,sss,trans,env,fib;}Mat;    // material constants
static int W,H;static float*Z;static int*T;static uint8_t*Mi;static float*B0,*B1;
static Mesh ms[64];static int nm;static Mat mt[16];
static float C[3],R[9],F,ox,oy,lx,ly,zf;
#define SM 1400
static float*Sh[4];static float Lp[8][3],Lc[8][3],Lr[8];static int nl;static float SR[4][9],SF[4];
void r_init(int w,int h){W=w;H=h;Z=malloc(4*w*h);T=malloc(4*w*h);Mi=malloc(w*h);B0=malloc(4*w*h);B1=malloc(4*w*h);for(int i=0;i<4;i++)Sh[i]=malloc(4*SM*SM);}
void r_mat(int i,const float*p){memcpy(&mt[i],p,sizeof(Mat));}
void r_clear(){nm=0;}
void r_mesh(const float*v,const float*n,const float*c,const float*q,const int*t,int nt,int mat){ms[nm++]=(Mesh){v,n,c,q,t,nt,mat};}
void r_cam(const float*c,const float*r,float f){memcpy(C,c,12);memcpy(R,r,36);F=f;}
void r_lights(int n,const float*p,const float*c,const float*r){nl=n;memcpy(Lp,p,12*n);memcpy(Lc,c,12*n);memcpy(Lr,r,4*n);}
static inline uint32_t hs(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
static inline float h01(uint32_t a,uint32_t b){return (hs(a*0x9e3779b1u^hs(b))>>8)*(1.f/16777216.f);}
static void raster(const Mesh*m,int id,const float*c,const float*r,float f,int w,int h,float cx,float cy,float*z,int full,uint32_t seed){
  for(int k=0;k<m->nt;k++){const int*t=m->t+3*k;float X[3],Y[3],D[3];int bad=0;
    for(int a=0;a<3;a++){const float*p=m->v+3*t[a];float dx=p[0]-c[0],dy=p[1]-c[1],dz=p[2]-c[2];float vx=r[0]*dx+r[1]*dy+r[2]*dz,vy=r[3]*dx+r[4]*dy+r[5]*dz,vz=r[6]*dx+r[7]*dy+r[8]*dz;
      if(vz<(full?.30f:.02f)){bad=1;break;}float iz=1/vz;D[a]=iz;X[a]=cx+f*vx*iz;Y[a]=cy-f*vy*iz;if(full){float s=f*(iz-1/zf);X[a]-=lx*s;Y[a]+=ly*s;}}
    if(bad)continue;float ar=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(fabsf(ar)<1e-7f)continue;
    float mnx=fminf(X[0],fminf(X[1],X[2])),mxx=fmaxf(X[0],fmaxf(X[1],X[2])),mny=fminf(Y[0],fminf(Y[1],Y[2])),mxy=fmaxf(Y[0],fmaxf(Y[1],Y[2]));
    if(mxx<0||mxy<0||mnx>w||mny>h)continue;int x0=(int)ceilf(fmaxf(mnx-.5f,0)),x1=(int)floorf(fminf(mxx-.5f,w-1)),y0=(int)ceilf(fmaxf(mny-.5f,0)),y1=(int)floorf(fminf(mxy-.5f,h-1));if(x0>x1||y0>y1)continue;
    float ia=1/ar;float a1x=(Y[2]-Y[0])*ia,a1y=-(X[2]-X[0])*ia,a2x=-(Y[1]-Y[0])*ia,a2y=(X[1]-X[0])*ia;
    float al0=1,al1=1,al2=1;int st=m->q&&mt[m->mat].trans>0;if(st){al0=m->q[4*t[0]+3];al1=m->q[4*t[1]+3];al2=m->q[4*t[2]+3];}
    for(int y=y0;y<=y1;y++){float py=y+.5f-Y[0];for(int x=x0;x<=x1;x++){float px=x+.5f-X[0];float b1=px*a1x+py*a1y,b2=px*a2x+py*a2y,b0=1-b1-b2;if(b0<0||b1<0||b2<0)continue;
      float d=b0*D[0]+b1*D[1]+b2*D[2];int i=y*w+x;if(d<=z[i])continue;
      if(st){float a=b0*al0+b1*al1+b2*al2;float hh=h01(i,id*7u+3u)+seed*(.6180340f+.1173f*(id&3));hh-=floorf(hh);if(hh>a)continue;}
      z[i]=d;if(full){T[i]=k;Mi[i]=id;B0[i]=b1*D[1]/d;B1[i]=b2*D[2]/d;}}}}}
void r_shadow(int l,const float*to,float fov){ // perspective depth map from light l
  float d[3]={to[0]-Lp[l][0],to[1]-Lp[l][1],to[2]-Lp[l][2]};float n=1/sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);for(int i=0;i<3;i++)d[i]*=n;float u[3]={0,0,1};if(fabsf(d[2])>.9f){u[0]=1;u[2]=0;}
  float a[3]={d[1]*u[2]-d[2]*u[1],d[2]*u[0]-d[0]*u[2],d[0]*u[1]-d[1]*u[0]};n=1/sqrtf(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]);for(int i=0;i<3;i++)a[i]*=n;
  float b[3]={a[1]*d[2]-a[2]*d[1],a[2]*d[0]-a[0]*d[2],a[0]*d[1]-a[1]*d[0]};memcpy(SR[l],a,12);memcpy(SR[l]+3,b,12);memcpy(SR[l]+6,d,12);SF[l]=SM*.5f/tanf(fov*.5f);
  memset(Sh[l],0,4*SM*SM);for(int i=0;i<nm;i++)if(ms[i].mat!=6&&ms[i].mat!=8)raster(&ms[i],i,Lp[l],SR[l],SF[l],SM,SM,SM*.5f,SM*.5f,Sh[l],0,977+l);}
static inline float gh(int x,int y,int z,float fx,float fy,float fz,float*g){uint32_t h=hs(x*73856093u^y*19349663u^z*83492791u);float a=((h&1023)-511.5f)/512,b=(((h>>10)&1023)-511.5f)/512,c=(((h>>20)&1023)-511.5f)/512;g[0]=a;g[1]=b;g[2]=c;return a*fx+b*fy+c*fz;}
static float gn(float x,float y,float z,float*G){ // gradient noise + analytic-ish gradient
  int X=floorf(x),Y=floorf(y),Zz=floorf(z);x-=X;y-=Y;z-=Zz;float u=x*x*x*(x*(x*6-15)+10),v=y*y*y*(y*(y*6-15)+10),w=z*z*z*(z*(z*6-15)+10);float du=30*x*x*(x*(x-2)+1),dv=30*y*y*(y*(y-2)+1),dw=30*z*z*(z*(z-2)+1);
  float s=0;G[0]=G[1]=G[2]=0;for(int i=0;i<8;i++){int a=i&1,b=(i>>1)&1,c=i>>2;float g[3];float d=gh(X+a,Y+b,Zz+c,x-a,y-b,z-c,g);float wa=a?u:1-u,wb=b?v:1-v,wc=c?w:1-w;float k=wa*wb*wc;s+=k*d;for(int j=0;j<3;j++)G[j]+=k*g[j];G[0]+=(a?du:-du)*wb*wc*d;G[1]+=(b?dv:-dv)*wa*wc*d;G[2]+=(c?dw:-dw)*wa*wb*d;}return s;}
static inline float sat(float x){return x<0?0:x>1?1:x;}
// amb[6]: ambient rgb, env warm strength, fog density, unused ; fog[3]; env light dirs
void r_frame(int sub,int nsub,float jx,float jy,float Lx,float Ly,float Zf,const float*amb,const float*fog,float*acc){
  lx=Lx;ly=Ly;zf=Zf;memset(Z,0,4*W*H);float cx=W*.5f+jx,cy=H*.5f+jy;for(int i=0;i<nm;i++)raster(&ms[i],i,C,R,F,W,H,cx,cy,Z,1,sub+1);
  float is=1.f/nsub;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;float*o=acc+3*i;if(Z[i]<=0){o[0]+=fog[0]*is;o[1]+=fog[1]*is;o[2]+=fog[2]*is;continue;}
    const Mesh*m=&ms[Mi[i]];const int*t=m->t+3*T[i];const Mat*M=&mt[m->mat];float b1=B0[i],b2=B1[i],b0=1-b1-b2;float P[3],N[3],K[4],Q[4]={0};
    for(int a=0;a<3;a++){P[a]=b0*m->v[3*t[0]+a]+b1*m->v[3*t[1]+a]+b2*m->v[3*t[2]+a];N[a]=b0*m->n[3*t[0]+a]+b1*m->n[3*t[1]+a]+b2*m->n[3*t[2]+a];}
    for(int a=0;a<4;a++){K[a]=b0*m->c[4*t[0]+a]+b1*m->c[4*t[1]+a]+b2*m->c[4*t[2]+a];if(m->q)Q[a]=b0*m->q[4*t[0]+a]+b1*m->q[4*t[1]+a]+b2*m->q[4*t[2]+a];}
    float V[3]={C[0]-P[0],C[1]-P[1],C[2]-P[2]};float dist=sqrtf(V[0]*V[0]+V[1]*V[1]+V[2]*V[2]);for(int a=0;a<3;a++)V[a]/=dist;
    float nn=1/(sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2])+1e-9f);for(int a=0;a<3;a++)N[a]*=nn;float NV=N[0]*V[0]+N[1]*V[1]+N[2]*V[2];if(NV<0&&M->trans>0){for(int a=0;a<3;a++)N[a]=-N[a];NV=-NV;}
    float Nd[3]={N[0],N[1],N[2]},Nc[3]={N[0],N[1],N[2]};float cav=0;
    if(M->bump>0){float g[3],s=M->bscale;float a=gn(Q[0]*s,Q[1]*s,Q[2]*s,g);float g2[3];float b=gn(Q[0]*s*2.7f+5,Q[1]*s*2.7f,Q[2]*s*2.7f,g2);cav=a*.7f+b*.4f;float g3[3];gn(P[0]*M->fib,P[1]*M->fib,P[2]*M->fib,g3);
      for(int k=0;k<3;k++){Nd[k]-=M->bump*(g[k]+.6f*g2[k]);Nc[k]-=M->bump*(.45f*g[k]+.25f*g2[k])+M->bump*.55f*g3[k];}
      float q1=1/sqrtf(Nd[0]*Nd[0]+Nd[1]*Nd[1]+Nd[2]*Nd[2]),q2=1/sqrtf(Nc[0]*Nc[0]+Nc[1]*Nc[1]+Nc[2]*Nc[2]);for(int k=0;k<3;k++){Nd[k]*=q1;Nc[k]*=q2;}}
    float ao=K[3];float al[3];for(int k=0;k<3;k++)al[k]=K[k]*(1+.75f*cav);
    float out[3];for(int k=0;k<3;k++){float A=powf(ao,1.f-.45f*al[k]);out[k]=al[k]*amb[k]*A*(.75f+.25f*Nd[2]);}
    float nv=fmaxf(Nc[0]*V[0]+Nc[1]*V[1]+Nc[2]*V[2],.02f);float fr=.028f+.972f*powf(1-nv,5);
    float Rf[3];float d2=2*(Nc[0]*V[0]+Nc[1]*V[1]+Nc[2]*V[2]);for(int k=0;k<3;k++)Rf[k]=d2*Nc[k]-V[k];
    float sp=0,spc[3]={0,0,0};
    for(int l=0;l<nl;l++){float D[3]={Lp[l][0]-P[0],Lp[l][1]-P[1],Lp[l][2]-P[2]};float r2=D[0]*D[0]+D[1]*D[1]+D[2]*D[2],rl=1/sqrtf(r2);float at=1/(r2+Lr[l]*Lr[l]);
      float L[3]={D[0]*rl,D[1]*rl,D[2]*rl};float vis=1;
      if(l<4&&SF[l]>0){float e[3]={-D[0],-D[1],-D[2]};float vz=SR[l][6]*e[0]+SR[l][7]*e[1]+SR[l][8]*e[2];if(vz>.02f){float iz=1/vz;uint32_t sd=i*3u+l;float an=6.2832f*h01(sd,sub*17u+3),rr=sqrtf(h01(sd,sub*29u+11));
          float blk=0;float ker=Lr[l]*SF[l]*iz*.22f;ker=ker>26?26:ker;float sx=SM*.5f+SF[l]*(SR[l][0]*e[0]+SR[l][1]*e[1]+SR[l][2]*e[2])*iz,sy=SM*.5f-SF[l]*(SR[l][3]*e[0]+SR[l][4]*e[1]+SR[l][5]*e[2])*iz;
          for(int q=0;q<3;q++){float aa=an+q*2.094f,r3=ker*(q==0?rr:q==1?fabsf(rr-.4f):.6f*rr);int ux=sx+cosf(aa)*r3,uy=sy+sinf(aa)*r3;if(ux<0||uy<0||ux>=SM||uy>=SM)continue;float zz=Sh[l][uy*SM+ux];if(zz>0&&1/zz<vz-.02f-.012f*vz)blk+=1;}
          vis=1-blk/3;}}
      float nl_=Nd[0]*L[0]+Nd[1]*L[1]+Nd[2]*L[2];float gl=N[0]*L[0]+N[1]*L[1]+N[2]*L[2];
      for(int k=0;k<3;k++){float w=M->sss*(k==0?.55f:k==1?.16f:.10f);float mixn=k==0?.5f*(nl_+gl):nl_;float df=sat((mixn+w)/(1+w));df*=df*(1-w)+w*1.f>0?1:1;float v2=k==0?vis+(1-vis)*.10f*M->sss:vis;out[k]+=al[k]*Lc[l][k]*at*df*v2*.32f*(.35f+.65f*ao);}
      if(M->trans>0){float bt=sat(-gl*.8f+.2f);float th=Q[3];float vv=vis>.3f?1:.35f+vis;for(int k=0;k<3;k++){float ab=expf(-th*(k==0?1.1f:k==1?2.3f:3.6f));out[k]+=M->trans*Lc[l][k]*at*bt*ab*vv*.32f*(.5f+.5f*K[k]);}}
      float Hh[3]={L[0]+V[0],L[1]+V[1],L[2]+V[2]};float hn=1/sqrtf(Hh[0]*Hh[0]+Hh[1]*Hh[1]+Hh[2]*Hh[2]+1e-9f);float nh=sat((Nc[0]*Hh[0]+Nc[1]*Hh[1]+Nc[2]*Hh[2])*hn),nlc=sat(Nc[0]*L[0]+Nc[1]*L[1]+Nc[2]*L[2]);
      if(nlc>0&&vis>0){float ro=M->rough+Lr[l]*rl*.30f;float a2=ro*ro*ro*ro;float dn=nh*nh*(a2-1)+1;float Dg=a2/(3.1416f*dn*dn);float g=1/(4*fmaxf(nlc,.1f)*fmaxf(nv,.12f));float hv=sat((Hh[0]*V[0]+Hh[1]*V[1]+Hh[2]*V[2])*hn);float fs=.03f+.97f*powf(1-hv,5);float s=Dg*g*fs*nlc*vis*M->coat;s=s>14?14:s;for(int k=0;k<3;k++)spc[k]+=s*Lc[l][k]*at;}}
    // soft procedural environment for wetness
    float e1=sat(Rf[2]*.6f+.25f),e2=sat(-Rf[1]*.5f+Rf[0]*.4f);float ee=(e1*e1*.9f+e2*e2*e2*.6f)*M->env*amb[3]*ao*ao;
    for(int k=0;k<3;k++)out[k]+=spc[k]*(.25f+.75f*ao)+fr*ee*(k==0?1.f:k==1?.86f:.80f)*M->coat;
    float fg=1-expf(-fmaxf(dist-amb[5],0)*amb[4]);for(int k=0;k<3;k++)o[k]+=(out[k]*(1-fg)+fog[k]*fg)*is;}}
void r_noshadow(int l){SF[l]=0;}
void r_depth(float*d){for(int i=0;i<W*H;i++)d[i]=Z[i]>0?1/Z[i]:1e3f;}
