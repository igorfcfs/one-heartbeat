/* The film was simulated on Linux. The chordae layout comes from rand(), whose sequence differs on Windows,
   so this reproduces glibc's srand()/rand(). Use: gcc -include glibc_rand.h ... */
#include <stdlib.h>
#undef RAND_MAX
#define RAND_MAX 2147483647
static unsigned gl_r[34]; static int gl_i;
static int gl_rand(void){ unsigned *a=&gl_r[gl_i%31],b=gl_r[(gl_i+28)%31]; *a+=b; gl_i++; return (int)(*a>>1); }
static void gl_srand(unsigned s){ int w=s?s:1; gl_r[0]=w; for(int i=1;i<31;i++){ long hi=w/127773,lo=w%127773; w=16807*lo-2836*hi; if(w<0)w+=2147483647; gl_r[i]=w; } gl_i=3; for(int k=0;k<310;k++) gl_rand(); }
#define rand gl_rand
#define srand gl_srand
