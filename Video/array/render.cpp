// Orthographic CAD renderer for the final nominal hydrogel design, in millimetres.
// The .step file is tooling. The 37 centers have been rescaled by read_centers.py.
// Palette and lighting are illustrative, no physical fields encoded.
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <vector>
#include <fstream>
#include <utility>
#include <thread>
using namespace std;
constexpr int W=1920,H=1080,AA=2;
constexpr int Xoff=728,top=90,ww=1164,hh=904;
constexpr double span=3.3,base=.20,taper=.38,height=.50,tip=.010,slab=.10;
constexpr double pi=3.141592653589793;
using UC=unsigned char;
struct RGB{
 float r,g,b;
 RGB operator+(RGB a)const{return {r+a.r,g+a.g,b+a.b};}
 RGB operator*(float k)const{return {r*k,g*k,b*k};}
};
inline float sat(float x){return std::max(0.f,std::min(1.f,x));}
inline float sq(float x){return x*x;}
inline float g(float x){return expf(-x*x);}
const RGB white={255,255,255},dark={4,81,92},pale={169,232,225},aqua={15,166,156};
inline RGB mix(RGB a,RGB b,float t){return a*(1-t)+b*t;}
inline UC clip(float x){return (UC)max(0.f,min(255.f,x+.5f));}
vector<pair<double,double>> coords;
void render(int n, vector<UC>& buf) {
 const double p=n/240.,a=pi*(.128+.5*p),e=pi/180*(36.5-11.5*cos(2*pi*p-.3)),c=cos(a),s=sin(a),u=sin(e),v=cos(e);
 const double zoom=116.25+.75*cos(2*pi*p),scale=zoom*AA;
 const double xc=(1310-Xoff)*AA,yc=(529-top)*AA;
 int nx=ww*AA,ny=hh*AA;
 vector<RGB> img(nx*ny,white);
 auto row=[&](int j){return (j+.5-yc)/scale;};
 auto col=[&](int i){return (i+.5-xc)/scale;};
 // A square backing has an orthographic top face and two visible side faces.
 for(int j=0;j<ny;j++) {
  double y=row(j),t=y/u;
  for(int i=0;i<nx;i++) {
   double x=col(i);
   double xx=c*x+s*t,yy=-s*x+c*t;
   double dst=max(abs(xx),abs(yy));
   RGB &pix=img[j*nx+i];
   if(dst<span) {
    float border=span-dst;
    float bright=.43f-.042f*x-.025f*t+.24f*g((x+t*.65f+1.35f)/1.35f);
    pix=mix({29,161,160},{213,252,244},sat(bright));
    pix=mix(pix,{20,153,157},.33f*sat(1.-border/.055f));
    pix=mix(pix,{235,255,254},.94f*g((border-.023f)/.013f));
    pix=mix(pix,{195,239,237},.36f*g((border-.068f)/.011f));
   } else {
    double d1=(xx-copysign(span,s))/(s+.000000001),d2=(yy-copysign(span,c))/(c+.000000001);
    double tmax=max(d1,d2);
    double tx=xx-s*tmax,ty=yy-c*tmax;
    double z=tmax*u/v;
    if(z>=0 && z<=slab && max(abs(tx),abs(ty))<=span+.00001) {
     float lam=d1>d2?s*(-.72)+c*.58:c*(-.72)-s*.58;
     float lev=.44+.355*lam+.12*g((x+.6)/1.5);
     pix=mix({7,67,78},{75,201,195},sat(lev));
     pix=mix(pix,{173,236,230},.26f*g((z-.02f)/.017f));
     pix=mix(pix,{19,105,114},.51f*g((z-.090f)/.011f));
     pix=mix(pix,{211,251,245},.36f*g((z-.075f)/.006f));
    } else {
      double dist1=max(abs(c*x+s*((y-.16*v)/u)),abs(-s*x+c*((y-.16*v)/u)))-span;
      double dist2=max(abs(c*x+s*((y-.30*v)/u)),abs(-s*x+c*((y-.30*v)/u)))-span;
      float shad=.113f*g(max(0.,dist1)/.175f)+.07f*g(max(0.,dist2)/.39f);
      float fade=sat((min(i,nx-1-i)*.5f-24.f)/31.f)*sat((min(j,ny-1-j)*.5f-20.f)/35.f); pix=mix(white,{26,85,90},shad*fade);
    }
   }
  }
 }
 vector<pair<double,double>> proj;
 for(auto pt:coords)proj.emplace_back(s*pt.first+c*pt.second,c*pt.first-s*pt.second);
 sort(proj.begin(),proj.end());
 // Soft contact and key shadows in the backing plane.
 for(auto [t0,x0]:proj) {
   int cutL=xc+(x0-.5)*scale,cutR=xc+(x0+.67)*scale;
   for(int j=yc+((t0-.68)*u)*scale;j<yc+(t0+.54)*u*scale;j++) {
    float y=row(j)/u-t0;
    for(int i=cutL;i<cutR;i++) {
      float x=col(i)-x0;
      float rad=sqrtf(x*x+y*y);
      float along=.845*x-.535*y, across=.535*x+.845*y;
      float occ=.48f*g((rad-.172f)/.071f)+.165f*g(rad/.30f);
      float shade=.34f*g((along-.212f)/.223f)*g(across/.14f);
      RGB& pix=img[j*nx+i];
      pix=mix(pix,{3,80,89},sat(occ+shade));
    }
   }
 }
 // Analytic finite frustum intersections, sorted by increasing camera depth.
 const double m=v/u,A=m*m-taper*taper;
 for(auto [t0,x0]:proj){
   const double y0=t0*u;
   for(int j=floor(yc+scale*(y0-v*height-u*tip))-1;j<yc+scale*(y0+base*u)+1;j++) {
    const double yt=(row(j)-y0)/u;
    const double B=yt*m+base*taper;
    for(int i=xc+scale*(x0-base)-1;i<xc+scale*(x0+base)+1;i++) {
     double x=col(i)-x0;
     double C=x*x+yt*yt-base*base,q=B*B-A*C;
     if(q<0)continue;
     double z=(-B+sqrt(q))/A;
     if(z<0)continue;
     RGB &pix=img[j*nx+i];
     if(z>height){
       if(x*x+sq(yt+m*height)<=tip*tip)pix={230,255,251};
       continue;
     }
     double r=base-taper*z;
     float nx1=x/r,ny1=(yt+m*z)/r;
     float lam=.5f+.5f*(-nx1*.83f+ny1*.56f),f=z/height;
     RGB color=mix(dark,aqua,lam);
     color=mix(color,pale,lam*lam*.79f);
     color=mix(color,{0,60,76},.51f*g(f/.14f));
     color=mix(color,{141,231,223},.34f*f);
     // Twin broad studio softboxes and a slim cyan rim.
     float key=g((nx1+.563f)/.139f)*sat(ny1*3.f);
     float rim=g((nx1-.925f)/.049f);
     float fringe=g((nx1+.933f)/.05f);
     float light=.67f*key+.37f*rim+.36f*fringe;
     color=mix(color,{244,255,252},sat(light*(.66f+.34f*f)));
     color=mix(color,{201,249,244},.28f*g(f/.022f));
     pix=color;
    }
   }
 }
 buf.assign(W*H*3,255);
 for(int y=0;y<hh;y++) for(int x=0;x<ww;x++){
  int off=(y*nx+x)*AA;
  RGB a=(img[off]+img[off+1]+img[off+nx]+img[off+nx+1])*.25f;
  size_t k=3*((top+y)*W+Xoff+x);
  buf[k]=clip(a.r);buf[k+1]=clip(a.g);buf[k+2]=clip(a.b);
 }
}
int main(int argc,char**argv){
 ifstream in("xy_mm.txt");double x,y;while(in>>x>>y)coords.emplace_back(x,y);
 if(coords.size()!=37)return 2;
 int start=argc>1?atoi(argv[1]):0,end=argc>1?start+1:240;
 constexpr int nt=5; vector<UC> outputs[nt];
 for(int i=start;i<end;i+=nt){
  vector<thread> jobs;
  for(int j=i;j<min(end,i+nt);j++)jobs.emplace_back(render,j,ref(outputs[j-i]));
  for(int j=0;j<jobs.size();j++){
   jobs[j].join();auto &buf=outputs[j];fwrite(buf.data(),1,buf.size(),stdout);
  }
 }
}
