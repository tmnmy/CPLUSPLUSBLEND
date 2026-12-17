#define main guide_main
#include "film.hpp"
#undef main
#include "bridge.hpp"

constexpr C glow=0x1000000, gold=0xffbd22;
void chest(Scene& s){
    s.group=PROP;
    Frame f{{1.25,.04,.05},ry(-.32)};
    bridge::base(bridge::Chest,f);
    bridge::part(s,bridge::Chest);
    s.box(f,{0,.32,0},{1.64,.62,.92},0x572330);
    for(int i=0;i<4;i++)s.box(f,{0,.10+i*.15,0},{1.66,.135,.94},i%2?0xb14b29:0x9e3b24);
    Frame lid=f.at({0,.63,-.46},rx(-1.32));
    s.box(lid,{0,0,.46},{1.66,.13,.92},0x682536);
    s.box(lid,{0,-.074,.46},{1.46,.03,.73},0x902d47);
    for(int k:{-1,1}){
        s.box(lid,{k*.79,0,.46},{.09,.18,.96},gold);
        s.box(f,{k*.59,.33,0},{.105,.65,.99},gold);
        for(int j=0;j<3;j++)s.ball(f,{k*.59,.14+.17*j,.5},{.03,.03,.02},0xffed86);
    }
    for(double z:{.02,.91})s.box(lid,{0,0,z},{1.68,.17,.074},gold);
    for(double y:{.05,.61})s.box(f,{0,y,0},{1.72,.076,1},gold);
    s.box(f,{0,.48,.51},{.29,.29,.07},gold);
    s.ball(f,{0,.5,.55},{.048,.05,.01},0x321926);
    s.box(f,{0,.45,.55},{.043,.08,.02},0x321926);
    bridge::part(s,bridge::Coins);
    s.ball(f,{0,.61,0},{.8,.22,.46},0xf69a11);
    for(int i=0;i<165;i++){
        double x=noise(i+1)*1.46-.73,z=.8*noise(i+300)-.4;
        double y=.675+.17*max(0.,1-x*x*1.6-z*z*5)+.055*noise(i+420);
        if(i>130){x=noise(i+500)*2.1-1.05;z=.62+.52*noise(i+620);y=.012;}
        Frame c=f.at({x,y,z},rz(i>130?0:.65*sin(i))*rx(i>130?0:.5*cos(i)));
        s.beam(c,O,Y*.033,.077,.077,i%3?gold:0xffe252,12);
        s.beam(c,Y*.033,Y*.035,.056,.056,0xffdb45,10);
    }
    bridge::part(s,bridge::Gems);
    C gems[]={0x08facc,0xff2158,0x55ccff,0xd66aff};
    for(int i=0;i<12;i++){
        Frame g=f.at({-.66+.17*(i%9),i<9?.87-.012*abs(i-4):.11,i<9?.14+.2*sin(i*4.):.82},rz(.55*sin(i*2.))*rx(.24));
        s.beam(g,Y*(-.14),O,0,.132,gems[i%4],6);
        s.beam(g,O,Y*.085,.132,.071,gems[i%4],6);
        s.ball(g,{-.045,.07,.07},{.019,.025,.02},glow|0xffffff);
    }
}

C silk(V c){
    return glow|(int(clamp(c.x,0.,255.))<<16)|(int(clamp(c.y,0.,255.))<<8)|int(clamp(c.z,0.,255.));
}

void fish(Scene& s,Frame f,double t){
    bridge::part(s,bridge::Fish);
    s.group=LEAD;
    // Tapered body, with a warm reflected light on the belly.
    auto skin=[](double a,double b){
        double z=sin(a),r=cos(a)*(1+.18*z);
        return V{.383*r*sin(b),.438*r*cos(b)+.049*z,.754*z};
    };
    for(int j=0;j<76;j++)for(int i=0;i<112;i++){
        double a=pi*(j/76.-.5),b=i*pi/56,h=pi/76,w=pi/56;
        V p=skin(a,b),q=skin(a+h,b),r=skin(a+h,b+w),v=skin(a,b+w);
        V n=(q-p).cross(v-p).unit();
        if(n.dot(p)<0)n=-n;
        double l=max(0.,n.dot(V{-.45,.79,.43}));
        V base=mix(rgb(0xfa4506),rgb(0xff9822),smooth(.1,.77,n.y));
        base=mix(base,rgb(0xffcd6c),smooth(.02,.24,-p.y+.15*p.z));
        V c=base*(.73+.37*l+.047*noise(j*112+i))+rgb(0xffe6aa)*(.32*pow(l,12));
        s.quad(f(p),f(q),f(r),f(v),silk(c));
    }
    // Fin membranes with individual rays and ivory tips.
    auto fin=[&](auto point,int rays){
        for(int i=0;i<24;i++)for(int j=0;j<rays*4;j++){
            double u=i/24.,v=j/(4.*rays),a=u+1./24,b=v+1./(4*rays);
            V c=mix(rgb(0xfa4809),rgb(0xffbe47),smooth(0,.71,u));
            c=mix(c,rgb(0xfff9eb),smooth(.52+.08*cos(v*31),.96,u));
            if(j%4==0)c=mix(c,rgb(0xfff9cc),.38);
            else c=c*(.83+.14*sin(v*8+t*.6));
            s.quad(f(point(u,v)),f(point(a,v)),f(point(a,b)),f(point(u,b)),silk(c));
        }
    };
    bridge::part(s,bridge::Fins);
    fin([&](double u,double v){
        return V{.046*u*sin(t*3-5*v),.31-.26*v+.52*u*pow(1-v,1.16),.17-.8*v-.33*u};
    },13);
    for(int k:{-1,1}){
        bridge::part(s,bridge::Tail);
    fin([&](double u,double v){
            double sweep=.28*u*sin(4.4*t-u*2.7);
            return V{sweep,k*(.045+.107*v+u*(.064+.46*v+.048*sin(pi*v))),-.55-u*(.53+.49*v+.157*sin(pi*v))};
        },10);
        bridge::part(s,bridge::Fins);
    fin([&](double u,double v){
            return V{k*(.23+.14*v+u*(.17+.115*sin(4*t-u*2))),-.155-.07*v-u*(.59-.32*v),.24-.24*v-u*(.37+.21*v)};
        },7);
        fin([&](double u,double v){
            return V{k*(.068+u*.094),-.28-.055*v-u*(.51-.22*v),-.09-.19*v-u*(.32+.12*sin(3*t))};
        },6);
        bridge::part(s,bridge::Eyes);
    // Gold iris, dark limbal ring and pupil.
        Frame eye=f.at({k*.177,.098,.652},ry(k*.28));
        s.ball(eye,O,{.093,.099,.042},0x9b3710,{},28);
        s.ball(eye,Z*.019,{.082,.088,.04},0xffbd3d,{},30);
        s.ball(eye,Z*.034,{.066,.071,.032},0xffed94,{},28);
        s.ball(eye,{-.022*k,0,.056},{.046,.052,.02},0x100e17,{},28);
        s.ball(eye,{-.022*k-.013,.021,.075},{.007,.008,.003},glow|0xe6ffff);
        bridge::part(s,bridge::Glasses);
    // Rounded upswept coral frame. Each control point is in the lens plane.
        V outline[]={{.038,.154},{.061,.255},{.287,.284},{.398,.221},
                     {.367,.198},{.385,-.082},{.212,-.077},
                     {.066,-.074},{.063,.052},{.038,.154}};
        auto rim=[&](int i,double u){
            V* p=outline+3*i;double a=1-u;
            V m=p[0]*(a*a*a)+p[1]*(3*a*a*u)+p[2]*(3*a*u*u)+p[3]*(u*u*u);
            return V{m.x*k,m.y,.874-.36*m.x};
        };
        for(int i=0;i<3;i++)for(int j=0;j<32;j++){
            V a=rim(i,j/32.),b=rim(i,(j+1)/32.);
            double r=.012+.010*smooth(.06,.23,a.y);
            s.beam(f,a,b,r,r,0xff7c81,12);
            if(i==0)s.beam(f,a+V{0,.017,.016},b+V{0,.017,.016},.003,.003,glow|0xffc7c9);
        }
        s.beam(f,rim(0,1),{k*.407,.155,.31},.022,.018,0xff7c81);
        s.ball(f,rim(0,.954)+Z*.025,{.008,.009,.006},0xffefcf);
    }
    s.beam(f,{-.048,.165,.857},{.048,.165,.857},.032,.032,0xff8087,16);
    bridge::part(s,bridge::Fish);
    // Projecting muzzle and gently downturned double lip.
    s.ball(f,{0,.029,.729},{.121,.081,.099},0xff8b1e,{},32);
    for(int i=0;i<40;i++){
        auto lip=[](double u){return V{u*.114,-.008-.042*u*u,.818-.081*u*u};};
        V a=lip(i*.05-1),b=lip((i+1)*.05-1);
        s.beam(f,a,b,.018,.018,0xffab5e,12);
        s.beam(f,a-Y*.022,b-Y*.022,.015,.015,0xffc16e,12);
        s.beam(f,a+V{0,-.012,.013},b+V{0,-.012,.013},.003,.003,0x9a3e23);
    }
    bridge::part(s,bridge::Hair);
    // Swept crown, separate spirals and suspended side curls.
    for(int j=0;j<34;j++){
        double a=((j%12)-5.5)*.258;
        V p{.356*sin(a),.109+.316*cos(a)+noise(j+44)*.041,.513-.117*(j/12)+.045*sin(j*8.)};
        Frame root=f.at(p,ry(.51*a)*rz(-a));
        s.ball(root,O,{.102,.089,.111},j%3?0x46241f:0x321c1b,{},16);
        for(int m=0;m<5;m++){
            auto tuft=[&](double u){
                double v=8*u+m*1.25+.13*sin(t*3+j),r=.091-.052*u;
                return V{r*cos(v),r*sin(v),.047+.067*u+.019*sin(m*3+j)};
            };
            for(int i=0;i<24;i++)
                s.beam(root,tuft(i/24.),tuft((i+1)/24.),.011,.010,m%3?0x402120:0x673c2e,5);
        }
    }
    for(int k:{-1,1})for(int j=0;j<39;j++){
        double phase=noise(52+j)*6.28, length=.69+.46*noise(108+j+4*k);
        auto lock=[&](double u){
            double a=phase+u*(19+13*noise(j+81))+.37*sin(t*2.7-u*4);
            double r=.026+.021*noise(j+7);
            return V{k*(.309+.094*sin(u*2.7)+.081*noise(j+49)+r*cos(a)+.045*u*sin(2*t-4*u)),
                     .263-length*u+.017*sin(a*1.2),.27+.233*noise(j+8)+r*sin(a)-u*u*(.154+.086*sin(t*2.3-3*u))};
        };
        C col=j%6==0?0x784736:j%3?0x341e1c:0x502e24;
        for(int i=0;i<64;i++){
            double u=i/64.,r=(j%6?.017:.006)*(1-.91*pow(u,2));
            s.beam(f,lock(u),lock(u+1./64),r,r*.98,col,5);
        }
    }
}

void tank(Scene& s,double t){
    bridge::part(s,bridge::Tank);
    s.group=SET;
    // Back panel graded from deep blue to sunlit cyan.
    for(int i=0;i<160;i++){
        double y=i*.021;
        V c=mix(rgb(0x064979),rgb(0x54f1ed),i/160.);
        C ink=glow|(int(c.x)<<16)|(int(c.y)<<8)|int(c.z);
        s.quad({-3.2,y,-1},{3.2,y,-1},{3.2,y+.021,-1},{-3.2,y+.021,-1},ink);
        for(int k:{-1,1}){
            double x=k*3.2;
            s.quad({x,y,-1},{x,y,1.5},{x,y+.021,1.5},{x,y+.021,-1},ink);
        }
    }
    s.box({},{0,-.07,.25},{6.4,.14,2.5},0xffda92);
    s.box({},{0,3.2,.25},{6.4,.012,2.5},glow|0x249eb3);
    for(int i=0;i<160;i++){
        double x=6.1*noise(i+180)-3.05,z=2.24*noise(i+750)-.87;
        double w=.04+.19*noise(i+91);
        double y=3.186-.003*sin(i+t);
        x+=.068*sin(t*1.6+z*6);
        s.quad({x-w,y,z},{x,y,z-.029},{x+w,y,z},{x+.031,y,z+.023},glow|(i%3?0x47c4cc:0x9aecec));
    }
    bridge::part(s,bridge::Chest);
    s.ball({},{1.25,.003,.05},{1.07,.009,.64},0xbd7958,ry(-.32),30);
    bridge::part(s,bridge::Tank);
    for(double z:{-1.,1.5}){
        s.box({},{0,3.19,z},{6.4,.025,.02},glow|0xc3ffff);
        for(int k:{-1,1})s.box({},{k*3.2,1.64,z},{.045,3.39,.05},glow|0x9eeeef);
    }
    for(double y:{-.15,3.36}){
        s.box({},{0,y,.25},{6.56,.158,2.64},0x102943);
        s.box({},{0,y+.031,1.576},{6.53,.014,.01},0x5987a0);
    }
    for(int k:{-1,1})for(int i=0;i<2;i++){
        double x=k*(3.11-i*.099);
        s.tube({x,2.96,1.505},{x-k*.31,2.34,1.505},i?.011:.022,i?.011:.022,glow|0xb3fbff);
    }
    bridge::part(s,bridge::Stones);
    C stones[]={0x994e61,0x765490,0x315e80,0xe79071,0xffbb75};
    for(int i=0;i<360;i++){
        double x=noise(i+250)*6.26-3.13,z=noise(i+900)*2.34-.93;
        double r=.024+.061*noise(i+55);
        if(abs(x)>2.36||z<-.5)r*=2.6;
        s.ball({},{x,.006,z},{r*1.23,r*.76,r},stones[i%5],{},8);
    }
    bridge::part(s,bridge::Plants);
    for(int i=0;i<28;i++){
        double x=i<18?6*noise(i+15)-3:(i%2?1:-1)*(2.57+.41*noise(i));
        double z=i<18?-.76:.12+.99*noise(i+222);
        for(int j=-3;j<=3;j++){
            double h=(.3+1.94*noise(i*8+j+9))*(abs(x)<2?.43:1);
            auto blade=[&](double u,int side){
                double w=.064*pow(max(0.,sin(pi*u)),.63);
                return V{x+j*.115*u+.143*u*sin(t*1.76+x*2-4*u)+side*w,h*u,z+.07*j+.111*u*cos(t+u*5+i)+.034*abs(side)};
            };
            for(int n=0;n<12;n++)for(int k:{-1,1}){
                double u=n/12.,v=(n+1)/12.;
                s.quad(blade(u,0),blade(u,k),blade(v,k),blade(v,0),k>0?0x43de94:0x068875);
            }
        }
    }
    bridge::part(s,bridge::Bubbles);
    s.group=FX;
    for(int i=0;i<57;i++){
        double y=fmod(noise(i+12)*3.1+t*(.42+.37*noise(i+40)),3.1);
        V p{(i%3==0?-2.07:i%3==1?2.16:.42)+.23*sin(i*31.)+.083*sin(4*y+i),y,.08+.26*sin(i*3.)};
        double r=(.019+.049*noise(i+100))*smooth(0,.15,y)*smooth(3.1,2.98,y);
        for(int j=0;j<20;j++){
            auto rim=[&](double a){return p+V{cos(a),sin(a),0}*r;};
            s.tube(rim(j*pi/10),rim((j+1)*pi/10),r*.053,r*.053,glow|(j<9?0xcbffff:0x65dcef),4);
        }
        s.ball({},p+V{-.41,.52,.1}*r,V{.22,.114,.1}*r,glow|0xffffff,rz(.61),8);
    }
}
void stage(Scene& s,Beat& b){
    double t=b.seconds,u=b.u,d=smooth(0,1,u);
    double turn=smooth(.02,.73,u);
    Frame f{{-.39-.66*u*u,1.79+.076*sin(t*2.35),-.18+.84*u},ry(-1.10*turn+.052*sin(5*t)*turn)*rz(.04*sin(3*t))};
    V focus=f({0,.073,.739});
    V target=mix(focus,V{0,1.59,0},d);
    double distance=.491*pow(9.45,d);
    s.camera(target+Z*distance,target,14);
    s.sun={-.36,.84,.71};s.low={21,48,74};s.high={40,89,113};s.farFog=39;
    b.shadows=false;
    bridge::begin();
    bridge::base(bridge::Fish,f);
    tank(s,t);chest(s);
    if(!s.empty)fish(s,f,t);
    bridge::finish(s,b);
}
const Film film{24,{{"Aquarium",120,stage}}};
