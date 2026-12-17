#pragma once
#include <iomanip>
#include <sstream>
#include <algorithm>
namespace bridge {
enum Part {Camera, Fish, Fins, Tail, Eyes, Glasses, Hair, Chest, Coins, Gems, Tank, Stones, Plants, Bubbles, Count};
// Parent, pivot in parent space, animated vertices. Names are persistent IDs.
struct Node {const char* id; int parent; V pivot; bool dynamic;};
constexpr Node nodes[]={
 {"Camera",-1,{},false},{"Fish",-1,{},false},{"Fins",Fish,{},true},
 {"Tail",Fish,{0,0,-.55},true},{"Eyes",Fish,{0,.1,.65},false},
 {"Glasses",Fish,{0,.15,.78},false},{"Hair",Fish,{0,.26,.38},true},
 {"Chest",-1,{},false},{"Coins",Chest,{0,.65,0},false},{"Gems",Chest,{0,.79,0},false},
 {"Tank",-1,{},true},{"Stones",Tank,{},false},{"Plants",Tank,{},true},{"Bubbles",Tank,{},true}
};
struct Key {int frame; Frame delta; double lens;};
#include "edits.hpp"
#include "assets.hpp"
Frame compose(Frame a, Frame b){return a.at(b.o,b.b);}
V local(Frame a,V p){V d=p-a.o;return {a.b.x.dot(d),a.b.y.dot(d),a.b.z.dot(d)};}
struct Track {
    vector<pair<size_t,int>> starts;
    Frame base[Count], world[Count], delta[Count];
    double lens=0, lensDelta=0;
};
thread_local Track tr;
void begin(){tr=Track{};}
void part(const Scene& s,int id){tr.starts.emplace_back(s.triangles.size(),id);}
void base(int id,Frame f){tr.base[id]=f;}
struct Writer{
    ofstream data;
    int frames=0,index=0,fps=0;
    ofstream mdd[Count];
    size_t sizes[Count]{};
    void be(ostream& o,uint32_t n){
        char b[4]={char(n>>24),char(n>>16),char(n>>8),char(n)};
        o.write(b,4);
    }
    void real(ostream& o,float f){uint32_t x;memcpy(&x,&f,4);be(o,x);}
    void matrix(Frame f){
        for(V v:{f.o,f.b.x,f.b.y,f.b.z})data<<' '<<v.x<<' '<<v.y<<' '<<v.z;
    }
    void emit(int i,const vector<const Face*>& faces){
        const auto& n=nodes[i];
        string name=n.id;
        ofstream mesh;
        if(!index){
            sizes[i]=faces.size();
            if(i!=Camera)mesh.open(name+".bin",ios::binary);
            if(n.dynamic){
                auto& out=mdd[i];
                out.open(name+".mdd",ios::binary);
                be(out,frames);be(out,faces.size()*3);
                for(int j=0;j<frames;j++)real(out,float(j)/fps);
            }
        }
        if(sizes[i]!=faces.size())throw runtime_error("Topology changed: "+name);
        Frame raw=tr.base[i];
        if(n.parent>=0)raw=compose(tr.base[n.parent],raw);
        data<<index<<' '<<name<<' '<<(n.parent<0?"-":nodes[n.parent].id)<<' '<<n.dynamic<<' '<<faces.size();
        matrix(tr.base[i]); matrix(tr.delta[i]);matrix(tr.world[i]);
        data<<' '<<tr.lens<<' '<<tr.lensDelta<<'\n';
        if(i==Camera||(!n.dynamic&&index))return;
        vector<uint32_t> buf;
        if(n.dynamic)buf.reserve(faces.size()*9);
        for(auto q:faces){
            for(V p:{q->a,q->b,q->c}){
                V a=local(raw,p);
                float xyz[3]={float(a.x),float(-a.z),float(a.y)};
                if(!index)mesh.write((char*)xyz,12);
                if(n.dynamic)for(float x:xyz){
                    uint32_t v;memcpy(&v,&x,4);
                    buf.push_back((v>>24)|((v>>8)&0xff00)|((v<<8)&0xff0000)|(v<<24));
                }
            }
            if(!index)mesh.write((char*)&q->col,4);
        }
        if(!index&&!mesh)throw runtime_error("Mesh write failed");
        if(n.dynamic&&!mdd[i].write((char*)buf.data(),buf.size()*4))throw runtime_error("Cache write failed");
    }
};
thread_local Writer* writer=nullptr;
void finish(Scene& s,const Beat& b){
    V forward=(s.look-s.cam).unit(),right=forward.cross(Y).unit(),up=right.cross(forward);
    right=right*cos(s.roll)+up*sin(s.roll);
    tr.base[Camera]={s.cam,{right,right.cross(forward),-forward}};
    tr.lens=s.lens;
    for(int i=0;i<Count;i++){
        auto& n=nodes[i];
        if(n.parent>=0)tr.base[i].o=n.pivot;
        auto& keys=edits[i];
        if(!keys.empty()){
            const Key& k=keys[min(size_t(b.frame),keys.size()-1)];
            tr.delta[i]=k.delta;
            if(i==Camera)tr.lensDelta=k.lens;
        }
        Frame pose=compose(tr.base[i],tr.delta[i]);
        tr.world[i]=n.parent<0?pose:compose(tr.world[n.parent],pose);
    }
    if(writer){
        vector<const Face*> groups[Count];
        for(size_t j=0;j<tr.starts.size();j++){
            auto [start,id]=tr.starts[j];
            size_t end=j+1<tr.starts.size()?tr.starts[j+1].first:s.triangles.size();
            for(size_t x=start;x<end;x++)groups[id].push_back(&s.triangles[x]);
        }
        for(int i=0;i<Count;i++)writer->emit(i,groups[i]);
    }
    if(!edits[Camera].empty()){
        Frame c=tr.world[Camera];double dist=(s.look-s.cam).len();
        V r=(-c.b.z).cross(Y).unit();
        s.camera(c.o,c.o-c.b.z*dist,tr.lens+tr.lensDelta,atan2(c.b.x.dot(r.cross(-c.b.z)),c.b.x.dot(r)));
    }
    for(size_t j=0;j<tr.starts.size();j++){
        auto [start,id]=tr.starts[j];
        int parent=nodes[id].parent;
        if(edits[id].empty()&&(parent<0||edits[parent].empty()))continue;
        Frame raw=parent<0?tr.base[id]:compose(tr.base[parent],tr.base[id]);
        size_t end=j+1<tr.starts.size()?tr.starts[j+1].first:s.triangles.size();
        for(size_t x=start;x<end;x++){
            auto& face=s.triangles[x];
            for(V* p:{&face.a,&face.b,&face.c})*p=tr.world[id](local(raw,*p));
        }
    }
    drawAssets(s,b.frame);
}
}
int main(int argc,char** argv){
    try{bridge::assets();}catch(const exception& e){fprintf(stderr,"%s",e.what());return 2;}
    if(argc!=2||string(argv[1])!="--bridge")return guide_main(argc,argv);
    using namespace bridge;
    try{
        ofstream("assets.txt")<<assetData; Writer w;writer=&w;
        w.fps=film.fps;for(auto& shot:film.shots)w.frames+=shot.length;
        w.data.open("poses.txt");w.data<<setprecision(16)<<w.frames<<" "<<w.fps<<"\n";
        for(int a=0;a<int(film.shots.size());a++){
            auto& shot=film.shots[a];
            for(int j=0;j<shot.length;j++,w.index++){
                Scene s;Beat b{w.index,a,j,shot.length,w.fps,double(w.index)/w.fps,double(j)/w.fps,double(j)/max(1,shot.length-1)};
                shot.stage(s,b);
            }
        }
        return w.data.flush()?0:1;
    }catch(const exception& e){fprintf(stderr,"%s\n",e.what());return 1;}
}
