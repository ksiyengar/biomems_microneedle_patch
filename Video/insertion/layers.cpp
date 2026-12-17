// Orthographic cutaway. Units are micrometers. Local z increases into the skin.
// Roots are attached to the backing underside. The front half of the tissue
// is removed at the three needle centers to reveal tip contact.
#include <algorithm>
#include <cmath>
#include <cstdio>
using namespace std;
struct Col{
 float r,g,b;
 Col operator+(Col v)const{return {r+v.r,g+v.g,b+v.b};}
 Col operator*(float k)const{return {k*r,k*g,k*b};}
};
inline float clamp01(float v){return max(0.f,min(v,1.f));}
inline float sq(float x){return x*x;}
inline float gauss(float x){return expf(-x*x);}
inline Col mix(Col a, Col b,float v){return a*(1-v)+b*v;}
const Col white={255,255,255},dry={224,245,245},wet={0,105,112},black={9,45,59},sensor={21,40,63};
inline float rnd(int x,int y){
 unsigned u=unsigned(x)*0x1f1f1f1fu+unsigned(y)*0x6754f91bu;
 u=((u>>16)^u)*0x45d9f3b;u=((u>>16)^u)*0x45d9f3b;u=(u>>16)^u;return (u%1024)/1024.f;
}
inline Col tissue(float x,float d,bool side) {
 const float ripple=9.f*sinf(.023f*x)+4.5f*sinf(.045f*x+.2f);
 const float z=d-ripple*min(1.f,d/90);
 Col color;
 if (z<19.f){
  color=mix({254,218,180},{221,156,122},z/19);
 }else if (z<105.f){
  float h=(z-19.f)/86.f;
  color=mix({243,181,143},{221,135,117},h);
  float u=x+.4*ripple, v=(z-19.f)*.041f;
  int j=floor(v); float f=v-j;
  float q=u/42.+.5*(j%2),g=q-floor(q);
  float dz=3.f*(sq(f-.5f)+sq(g-.5f));
  color=mix(color,{255,233,195},.35f*clamp01(dz));
  color=mix(color,{169,80,96},.32f*gauss(dz/.16f));
 } else {
  float depth=(z-105.f)/420.f;
  color=mix({250,187,166},{253,215,195},depth);
  float t=(d+5.f*sinf(x*.02f)+4.f*sinf(x*.044f))/28;
  int j=floor(t);
  float q=x/99.f+2*rnd(j,25);
  int l=floor(q);
  float dx=q-l-.5f,dy=t-j-.5f;
  float shape=3.f*sq(dx)+7.f*sq(dy-.34f*dx);
  color=mix(color,{255,239,227},.36f*gauss(shape/.56f));
  color=mix(color,{165,87,99},.18f*gauss(shape/.105f));
  if(z<108)color={222,132,122};
 }
 return side?color*.81f:color;
}
inline Col gel(float h){
 return mix(dry,wet,clamp01(h));
}
extern "C" void frame(unsigned char *out,float s,float rootZ, float *water){
 constexpr int xmin=72, xmax=1382, ymin=192, ymax=982;
 constexpr float scale=.559f,X=712,Y=683;
 float a=.32f-.20f*s,e=.13f-.06f*s;
 float ca=cosf(a),sa=sinf(a),ce=cosf(e),se=sinf(e),m=se/ce;
 float an=1.-sq(.38f*m);
 const float plateFront=212.f,skinF=0,edge=1050;
 for(int j=ymin;j<ymax;j++)for(int i=xmin;i<xmax;i++) {
  Col result={0,0,0};
  for(int aa=0;aa<4;aa++){
   float y=(j+.25f+.5f*(aa>>1)-Y)/scale, x=(i+.25f+.5f*(aa&1)-X)/scale;
   Col color=white;
   // Intersection with the front face of the cut tissue section and the backing.
   for(int k=0;k<2;k++){
    const float front=k?plateFront:skinF, zmin=k?rootZ-131.f:0.f, zmax=k?rootZ:470.f;
    const float f=(x*sa+front)/ca,r=(edge-x*ca)/sa;
    const float t=min(f,r);
    const float z=(y-t*se)/ce;
    if(z>zmax)continue;
    const float tu=(y-zmin*ce)/se;
    const float tview=min(t,tu);
    const float xx=ca*x+sa*tview,yy=-sa*x+ca*tview;
    if(xx< -edge || yy< -365) continue;
    const bool top=tu<t,sd=r<f;
    if(k==0){
      color=top?Col{252,211,178}:tissue(sd?xx+yy:xx,z,sd);
      if(top)color=mix(color,{193,133,117},.24f*clamp01((yy+365.f)/365.f));
      if(!sd || top) {
       float xnear=xx-700.f*clamp(roundf(xx/700.f),-1.f,1.f);
       float dz=top?-rootZ:z-rootZ;
       float width=200.f-.38f*min(500.f,dz);
       float dist=hypotf(xnear,yy)-width;
       float occlusion=gauss(max(0.f,dist)/34.f)*gauss(max(0.f,dz-500.f)/24.f);
       color=mix(color,{113,47,51},.41f*occlusion);
       if(top)color=mix(color,{91,47,44},.21f*gauss(max(0.f,dist)/100.f)*clamp01((rootZ+604.f)/380.f));
      }
    } else {
      int ix=clamp(int(floorf((xx+1050.f)/700.f)),0,2);
      if(top) {
       color=mix({41,62,84},{104,126,143},.71f*gauss((xx+445)/630));
       float bound=min(edge-abs(xx),min(plateFront-yy,yy+365.f));
       if(bound<9)color={42,60,76};
       else if(bound<18)color={123,157,177};
      }else if(z<rootZ-104.f){
       color=sd?Col{8,26,43}:mix(sensor,{44,75,98},gauss((xx+352.f)/616));
      }else if(z<rootZ-100.f){
       color={209,149,65};
      }else{
       float d=z-rootZ;
       color=gel(water[601*ix+clamp(int(d+100.5f),0,99)]);
       if(sd)color=mix(color,black,.30f);
       else color=mix(color,{7,104,111},.068f+.088f*clamp01((xx+900.f)/1500));
       if(d>-6) color=mix(color,black,.58f);
       if(d>-12&&d<=-6)color=mix(color,white,.66f);
      }
    }
   }
   float center=roundf(x/(700.f*ca)),xrel=x-700.f*ca*center;
   if(abs(center)<=1.f && abs(xrel)<=201.f){
    // Solve for front side of exact truncated cone along viewing ray.
    float a0=(y-700.f*sa*se*center-rootZ*ce)/ce;
    float r=200.f-.38f*a0,b=r*.38f*m;
    float q=sq(b)-an*(sq(xrel)-sq(r));
    if(q>=0){
     float t=(b+sqrtf(q))/an;
     float d=a0-m*t;
     if(d>=0&&d<=500.f){
      float R=200.f-.38f*d;
      float nx=xrel/R,ny=t/R;
      float h=water[int(center+1)*601+clamp(int(d+100.5f),100,600)];
      color=gel(h);
      float lam=clamp01(.5f-.43f*nx+.235f*ny);
      float diff=.041f+.37f*(1-lam)+.31f*gauss(d/21.f);
      color=mix(color,{1,60,75},diff);
      float hi=.47f*gauss((nx+.53f)/.147f)+.11f*gauss((nx+.34f)/.39f);
      float rim=.34f*gauss((nx-.895f)/.067f);
      float edge=.52f*gauss((1-abs(nx))/.03f);
      color=mix(color,{167,253,249},hi+rim);
      color=mix(color,{0,70,78},edge);
     }
    }
   }
   result=result+color;
  }
  int k=3*(j*1920+i);out[k]=min(255.f,result.r*.25f+.5f);out[k+1]=min(255.f,result.g*.25f+.5f);out[k+2]=min(255.f,result.b*.25f+.5f);
 }
}
