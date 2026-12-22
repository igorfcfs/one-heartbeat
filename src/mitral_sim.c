// Mitral valve: XPBD membrane + chordal trees + pressure load + self contact. Units: cm, s
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define NT 420
#define NS 60
#define NV (NT*NS)
#define MAXP (NV+4000)
typedef struct{float x,y,z;}V;
static V p[MAXP],q[MAXP],v[MAXP],r0[NV]; static float w[MAXP]; int np=NV;
typedef struct{int a,b;float L,c;int uni;}C; static C cs[600000]; int nc=0;
static float lam[600000];
#define ID(i,j) ((((i)+NT)%NT)*NS+(j))
static inline V sub(V a,V b){return(V){a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V add(V a,V b){return(V){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V mul(V a,float s){return(V){a.x*s,a.y*s,a.z*s};}
static inline V crs(V a,V b){return(V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V a){return sqrtf(a.x*a.x+a.y*a.y+a.z*a.z);}
float rnd(){return rand()/(float)RAND_MAX;}
void con(int a,int b,float c,int uni,float L){cs[nc++]=(C){a,b,L<0?len(sub(p[a],p[b])):L,c,uni};}
float sm(float a,float b,float x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
V annulus(float t,float k){float c=cosf(t),s=sinf(t);          // 33.8 x 29.3 mm; saddle 7.9 mm at end systole; area -23% in systole
  float y=(s<0?1.56f:1.37f)*s*(1-.15f*k); float hz=-.29f+(s>0?.79f:.44f)*s*s; return(V){1.69f*c*(1-.09f*k),y,hz*(.88f+.12f*k)};}
int main(int ac,char**av){
  int frames=atoi(av[1]),sub_=atoi(av[2]); srand(5);
  // leaflet lengths: A2 23 mm, P2 12.5 mm, commissures 8 mm, clefts between posterior scallops
  static float Lh[NT];
  for(int i=0;i<NT;i++){float t=2*M_PI*i/NT,s=sinf(t);
    float a=.95f+1.35f*powf(fmaxf(s,0),.75f);
    float po=.98f+.42f*powf(fmaxf(-s,0),.5f);
    float d1=(t-4.18f)/.055f,d2=(t-5.25f)/.055f; po-=.30f*(expf(-d1*d1)+expf(-d2*d2));
    Lh[i]=s>0?a:po; Lh[i]*=1+.025f*sinf(11*t)+.018f*sinf(23*t+1);}
  for(int i=0;i<NT;i++){float t=2*M_PI*i/NT;V A=annulus(t,0);
    for(int j=0;j<NS;j++){float u=j/(float)(NS-1),l=u*Lh[i];
      float in=.30f*l, dn=.94f*l; float ruf=(.055f*sinf(14*t+.7f)+.035f*sinf(25*t+2))*u*u;
      float cx=cosf(t),sy=sinf(t); V P={A.x-(in-ruf)*cx,A.y-(in-ruf)*sy,A.z-dn};
      p[ID(i,j)]=P;w[ID(i,j)]=j==0?0:1;}}
  memcpy(r0,p,sizeof r0);
  float cs1=2e-7f,csh=3e-6f,cb=6e-4f;                              // compliances
  for(int i=0;i<NT;i++)for(int j=0;j<NS;j++){
    con(ID(i,j),ID(i+1,j),cs1*2.2f,0,-1); if(j<NS-1){con(ID(i,j),ID(i,j+1),cs1,0,-1);con(ID(i,j),ID(i+1,j+1),csh,0,-1);con(ID(i+1,j),ID(i,j+1),csh,0,-1);}
    if(j<NS-3)con(ID(i,j),ID(i,j+3),cb,0,-1); con(ID(i,j),ID(i+4,j),cb*1.5f,0,-1);}
  int nm=nc;
  // chordae: heads (kinematic) -> fork -> insertions. topology is written out for rendering
  FILE*ft=fopen("chord.txt","w"); static V head0[64]; static int hid[64]; int nh=0;
  for(int sx=-1;sx<=1;sx+=2)for(int k=0;k<6;k++){V h={sx*(1.00f+.12f*cosf(k*1.05f)),-.20f+.17f*sinf(k*1.05f),-2.80f+(k>=3?.44f:0)+.10f*(rnd()-.5f)};
    head0[nh]=h;p[np]=h;w[np]=0;hid[nh++]=np++;}
  for(int sx=-1;sx<=1;sx+=2)for(int ant=1;ant>=0;ant--){
    int base=sx<0?0:6; int lst[200],n=0;
    for(float t=-M_PI;t<M_PI;t+=.128f+.03f*rnd()){float s=sinf(t),c=cosf(t);if((s>=0)!=ant||c*sx<=0.02f)continue;lst[n++]=(int)lroundf((t<0?t+2*M_PI:t)/(2*M_PI)*NT)%NT;}
    for(int a=0;a<n;){int g=2+rand()%3;if(a+g>n)g=n-a;
      float mt=0;V tg[8];V ct={0,0,0};
      for(int k=0;k<g;k++){float t=2*M_PI*lst[a+k]/NT,c=cosf(t);float ex=1.38f*(c<0?-1:1)*powf(fabsf(c),.85f);
        float uu=ex/1.38f; tg[k]=(V){ex,-.62f+.50f*uu*uu+(ant?-.10f:.10f),-1.00f-.08f*(1-uu*uu)};ct=add(ct,tg[k]);}
      ct=mul(ct,1.f/g);int hh=base+(ant?rand()%3:3+rand()%3);V H=head0[hh];
      float f=.38f+.24f*rnd();V F=add(H,mul(sub(ct,H),f));int fi=np;p[np]=F;w[np]=2.f;np++;
      con(hid[hh],fi,1e-8f,1,len(sub(F,H))); fprintf(ft,"T %d %d %d\n",hid[hh],fi,g);
      for(int k=0;k<g;k++){int e=ID(lst[a+k],NS-1);con(fi,e,1e-8f,1,len(sub(tg[k],F))*1.0f);fprintf(ft,"I %d %d\n",fi,e);
        if(rnd()<.6f){int e2=ID(lst[a+k]+(rand()%2?3:-3),NS-1-6-rand()%7);V t2=add(tg[k],(V){0,0,.24f});con(fi,e2,2e-8f,1,len(sub(t2,F))*1.02f);fprintf(ft,"I %d %d\n",fi,e2);}}
      a+=g;}
    if(ant)for(int k=0;k<2;k++){float t=sx>0?.72f+.33f*k:M_PI-.72f-.33f*k;int e=ID((int)(t/(2*M_PI)*NT),(int)(NS*.55f));con(hid[base+k],e,2e-8f,1,2.02f+.10f*k);fprintf(ft,"S %d %d\n",hid[base+k],e);}}
  fclose(ft);
  // graph colouring is skipped: Gauss-Seidel in stored order, sweeping both ways
  FILE*fo=fopen("sim.bin","wb");int hdr[4]={NT,NS,np,frames};fwrite(hdr,4,4,fo);
  float dtF=.80f/frames,dt=dtF/sub_; int warm=frames/2;
  #define HS 65536
  static int hd[HS],nx[NV];
  static int pairA[400000],pairB[400000];int npair=0;const float D=.075f;
  for(int f=-warm;f<frames;f++){float ph=f<0?0.0f:f/(float)frames;
    for(int s=0;s<sub_;s++){float x=f<0?0:ph+s/(float)sub_/frames;
      // cardiac cycle: 0-.22 filling, .22-.36 closure, .36-.66 systole, .66-.85 opening, back to filling
      float sys=sm(.20f,.34f,x)*(1-sm(.62f,.70f,x));float k=sys;
      float atrk=.35f+.65f*(1-sm(0,.16f,fabsf(x-.08f)));
      for(int i=0;i<NT;i++){V A=annulus(2*M_PI*i/NT,k);p[ID(i,0)]=q[ID(i,0)]=A;}
      for(int h=0;h<nh;h++){V H=head0[h];H.x*=1-.05f*k;H.z-=.05f*k;p[hid[h]]=q[hid[h]]=H;}
      float P=sys*1100.f-(1-sys)*(46.f*atrk+330.f*sm(.66f,.74f,x)*(1-sm(.86f,.97f,x)));                           // accel per unit area density (scaled)
      static V fc[MAXP];memset(fc,0,sizeof fc);
      for(int i=0;i<NT;i++)for(int j=0;j<NS-1;j++){int a=ID(i,j),b=ID(i+1,j),c=ID(i+1,j+1),d=ID(i,j+1);
        V n=crs(sub(p[c],p[a]),sub(p[d],p[b]));float A=len(n)+1e-12f;n=mul(n,1/A);      // points to ventricular side or not: fixed below
        float g=P*4e-1f; V F=mul(n,g); fc[a]=add(fc[a],F);fc[b]=add(fc[b],F);fc[c]=add(fc[c],F);fc[d]=add(fc[d],F);}
      float tt=(f+s/(float)sub_)*dtF;
      for(int i=0;i<np;i++){q[i]=p[i];if(w[i]==0)continue;
        V F=fc[i]; if(i<NV){float u=(i%NS)/(float)(NS-1);float th=2*M_PI*(i/NS)/NT; F.z-=(1-sys)*70*u;                       // inflow drags the edge downstream
            float fl=(1-sys)*55*u*u*(sinf(95*tt+3*th)+.7f*sinf(61*tt-5*th+1));F.x+=fl*cosf(th);F.y+=fl*sinf(th);} else F.z-=20;
        float dmp=expf(-dt*(38+30*sys));v[i]=mul(add(v[i],mul(F,dt)),dmp);float sp=len(v[i]);if(sp>160)v[i]=mul(v[i],160/sp);p[i]=add(p[i],mul(v[i],dt));}
      memset(lam,0,sizeof(float)*nc);
      for(int it=0;it<3;it++){
        for(int m=0;m<nc;m++){int ci=(it&1)?nc-1-m:m;C*c=&cs[ci];float W=w[c->a]+w[c->b];if(W==0)continue;V d=sub(p[c->a],p[c->b]);float l=len(d)+1e-9f;float e=l-c->L;if(c->uni&&e<=0)continue;
          float al=c->c/(dt*dt)*1e-1f;float dl=(-e-al*lam[ci])/(W+al);lam[ci]+=dl;V g=mul(d,dl/l);p[c->a]=add(p[c->a],mul(g,w[c->a]));p[c->b]=sub(p[c->b],mul(g,w[c->b]));}
      }
      if(s%4==0){npair=0;for(int i=0;i<HS;i++)hd[i]=-1;const float cl=.10f;
        #define HK(a,b,c) (((unsigned)((a)*73856093)^(unsigned)((b)*19349663)^(unsigned)((c)*83492791))&(HS-1))
        for(int i=0;i<NV;i++){if(i%NS<8)continue;int a=floorf(p[i].x/cl),b=floorf(p[i].y/cl),c=floorf(p[i].z/cl);unsigned h=HK(a,b,c);nx[i]=hd[h];hd[h]=i;}
        for(int i=0;i<NV;i++){if(i%NS<8)continue;int a=floorf(p[i].x/cl),b=floorf(p[i].y/cl),c=floorf(p[i].z/cl);int ti=i/NS,ji=i%NS;
          for(int A=a-1;A<=a+1;A++)for(int B=b-1;B<=b+1;B++)for(int Cc=c-1;Cc<=c+1;Cc++)for(int k2=hd[HK(A,B,Cc)];k2>=0;k2=nx[k2]){if(k2<=i)continue;int dt_=abs(k2/NS-ti);if(dt_>NT/2)dt_=NT-dt_;if(dt_<9&&abs(k2%NS-ji)<7)continue;
            V d=sub(p[i],p[k2]);if(d.x*d.x+d.y*d.y+d.z*d.z<.0100f&&npair<400000){pairA[npair]=i;pairB[npair++]=k2;}}}}
      for(int m=0;m<npair;m++){int a=pairA[m],b=pairB[m];V r=sub(r0[a],r0[b]);float R=len(r);float mn=R<D?R:D;V d=sub(p[a],p[b]);float l=len(d)+1e-9f;if(l<mn){V g=mul(d,.5f*(mn-l)/l*.6f);p[a]=add(p[a],g);p[b]=sub(p[b],g);}}
      for(int i=0;i<np;i++)if(w[i]>0)v[i]=mul(sub(p[i],q[i]),1/dt);
    }
    if(f>=0)fwrite(p,sizeof(V),np,fo);
    if(f%12==0){float mz=0,me=0;for(int i=0;i<NV;i++)if(p[i].z>mz)mz=p[i].z;for(int m=0;m<nm;m++){float e=fabsf(len(sub(p[cs[m].a],p[cs[m].b]))/cs[m].L-1);me+=e;}
      V a=p[ID(NT/4,NS-1)],b=p[ID(3*NT/4,NS-1)];printf("f%4d A2 edge (%.2f %.2f %.2f) P2 edge (%.2f %.2f %.2f) topz %.2f strain %.3f pairs %d\n",f,a.x,a.y,a.z,b.x,b.y,b.z,mz,me/nm,npair);fflush(stdout);}
  }
  fclose(fo);}
