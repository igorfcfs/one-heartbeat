// aortic valve: 3 cusps, XPBD membrane. cm. annulus 23, STJ 26, geometric height 14.7, free margin 32.6, commissure 17.3 mm
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define N 97
#define M 45
#define NV (3*N*M)
typedef struct{float x,y,z;}V;static V p[NV],q[NV],v[NV];static float w[NV];typedef struct{int a,b;float L,c;}C;static C cs[200000];static float lam[200000];int nc;
#define ID(k,i,j) (((k)*N+(i))*M+(j))
static V sub(V a,V b){return(V){a.x-b.x,a.y-b.y,a.z-b.z};}static V add(V a,V b){return(V){a.x+b.x,a.y+b.y,a.z+b.z};}static V mul(V a,float s){return(V){a.x*s,a.y*s,a.z*s};}static float len(V a){return sqrtf(a.x*a.x+a.y*a.y+a.z*a.z);}
static V crs(V a,V b){return(V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float sm(float a,float b,float x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
void con(int a,int b,float c){cs[nc++]=(C){a,b,len(sub(p[a],p[b])),c};}
int main(int ac,char**av){int fr=atoi(av[1]),sb=atoi(av[2]);
 for(int k=0;k<3;k++)for(int i=0;i<N;i++){float u=2.f*i/(N-1)-1,th=k*2.0944f+u*1.0472f;float za=1.73f*powf(fabsf(u),1.75f);float ra=1.15f+.15f*za/1.73f;V A={ra*cosf(th),ra*sinf(th),za};
  float ce=k*2.0944f;float au=fabsf(u);float side=u<0?-1:1;float tc=ce+side*1.0472f;float g=.03f+1.27f*powf(au,1.06f);V E={g*cosf(tc)+.035f*cosf(ce),g*sinf(tc)+.035f*sinf(ce),.90f+.83f*powf(au,1.5f)};
  for(int j=0;j<M;j++){float s=j/(float)(M-1);V P=add(mul(A,1-s),mul(E,s));float b=sinf(M_PI*s)*(1-au*au);P.z-=.17f*b;P.x+=.05f*b*cosf(ce);P.y+=.05f*b*sinf(ce);p[ID(k,i,j)]=P;w[ID(k,i,j)]=(j==0||i==0||i==N-1)?0:1;}}
 for(int k=0;k<3;k++)for(int i=0;i<N;i++)for(int j=0;j<M;j++){int a=ID(k,i,j);if(i<N-1)con(a,ID(k,i+1,j),2e-7);if(j<M-1)con(a,ID(k,i,j+1),6e-7);if(i<N-1&&j<M-1){con(a,ID(k,i+1,j+1),4e-6);con(ID(k,i+1,j),ID(k,i,j+1),4e-6);}if(i<N-4)con(a,ID(k,i+4,j),5e-4);if(j<M-4)con(a,ID(k,i,j+4),5e-4);}
 FILE*o=fopen("ao.bin","wb");int h[4]={N,M,NV,fr};fwrite(h,4,4,o);float dt=.8f/fr/sb;
 for(int f=-fr/3;f<fr;f++){for(int s=0;s<sb;s++){float x=f<0?0:(f+s/(float)sb)/fr;float op=sm(.355f,.40f,x)*(1-sm(.565f,.635f,x));float t=(f+s/(float)sb)*.8f/fr;
   float Pp=op*420.f-(1-op)*(1+3.2f*sm(.57f,.60f,x)*(1-sm(.68f,.76f,x)))*(f<0?700.f*(1+f*3.f/fr*.0f):700.f);static V fc[NV];memset(fc,0,sizeof fc);
   for(int k=0;k<3;k++)for(int i=0;i<N-1;i++)for(int j=0;j<M-1;j++){int a=ID(k,i,j),b=ID(k,i+1,j),c=ID(k,i+1,j+1),d=ID(k,i,j+1);V n=crs(sub(p[c],p[a]),sub(p[d],p[b]));float A=len(n)+1e-12f;V F=mul(n,Pp*.4f/A);fc[a]=add(fc[a],F);fc[b]=add(fc[b],F);fc[c]=add(fc[c],F);fc[d]=add(fc[d],F);}
   for(int i=0;i<NV;i++){q[i]=p[i];if(!w[i])continue;int j=i%M,ii=(i/M)%N,k=i/M/N;float u=j/(M-1.f);V F=fc[i];float th=atan2f(p[i].y,p[i].x);float r=sqrtf(p[i].x*p[i].x+p[i].y*p[i].y);float fl=op*u*u*(260*sinf(150*t+2*k+ii*.06f)+160*sinf(97*t+k*1.7f-ii*.09f));F.x+=fl*cosf(th);F.y+=fl*sinf(th);F.z+=op*120*u;
     v[i]=mul(add(v[i],mul(F,dt)),expf(-dt*42));float sp=len(v[i]);if(sp>140)v[i]=mul(v[i],140/sp);p[i]=add(p[i],mul(v[i],dt));}
   memset(lam,0,4*nc);for(int it=0;it<4;it++)for(int m=0;m<nc;m++){C*c=&cs[it&1?nc-1-m:m];float W=w[c->a]+w[c->b];if(!W)continue;V d=sub(p[c->a],p[c->b]);float l=len(d)+1e-9f,al=c->c/(dt*dt)*.1f;int id=c-cs;float dl=(-(l-c->L)-al*lam[id])/(W+al);lam[id]+=dl;V g=mul(d,dl/l);p[c->a]=add(p[c->a],mul(g,w[c->a]));p[c->b]=sub(p[c->b],mul(g,w[c->b]));}
   for(int i=0;i<NV;i++)if(w[i]){int k=i/M/N;float ce=k*2.0944f;for(int e=-1;e<=1;e+=2){float a=ce+e*1.0472f;V n={-sinf(a)*-e,cosf(a)*-e,0};float d=n.x*p[i].x+n.y*p[i].y-.018f;if(d<0){p[i].x-=n.x*d;p[i].y-=n.y*d;}}
      float th=atan2f(p[i].y,p[i].x)-ce;float r=sqrtf(p[i].x*p[i].x+p[i].y*p[i].y),z=p[i].z;float z1=z/1.75f;z1=z1<0?0:z1>1?1:z1;float mx=1.15f+.15f*z1+.36f*sinf(M_PI*z1)*fmaxf(cosf(1.5f*th),0)-.16f;if(r>mx){p[i].x*=mx/r;p[i].y*=mx/r;}
      v[i]=mul(sub(p[i],q[i]),1/dt);}else v[i]=(V){0,0,0};}
  if(f>=0)fwrite(p,12,NV,o);if(f%40==0){V a=p[ID(0,N/2,M-1)];printf("f%d centre edge r %.2f z %.2f\n",f,hypotf(a.x,a.y),a.z);}}
 fclose(o);}
