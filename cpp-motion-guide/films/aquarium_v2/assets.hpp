#pragma once
// Authored meshes are embedded as indexed triangles in the compiled film.
// The immutable decoded list is shared by the renderer's sampling threads.
struct Asset {
    vector<V> verts;
    vector<array<unsigned,4>> faces;
    vector<Frame> motion;
};
const vector<Asset>& assets(){
    static const auto decoded=[]{
        vector<Asset> result;
        istringstream in(assetData);
        in.imbue(locale::classic());
        in.exceptions(ios::failbit|ios::badbit);
        size_t count;in>>count;
        if(count>2000)throw runtime_error("Asset limit");
        auto vec=[&](V& v){in>>v.x>>v.y>>v.z;};
        for(size_t i=0;i<count;i++){
            string uid,name;size_t nv,nf,nk;
            in>>uid>>name>>nv>>nf>>nk;
            if(!nv||!nf||!nk||nv>1000000||nf>1000000||nk>100000)
                throw runtime_error("Invalid asset counts");
            Asset a;
            a.verts.resize(nv);a.faces.resize(nf);a.motion.resize(nk);
            for(auto& v:a.verts)vec(v);
            for(auto& q:a.faces){
                in>>q[0]>>q[1]>>q[2]>>q[3];
                if(max({q[0],q[1],q[2]})>=nv||q[3]>0xffffff)
                    throw runtime_error("Invalid asset triangle");
            }
            for(auto& f:a.motion){vec(f.o);vec(f.b.x);vec(f.b.y);vec(f.b.z);}
            result.push_back(std::move(a));
        }
        return result;
    }();
    return decoded;
}
void drawAssets(Scene& s,int frame){
    s.group=PROP;
    vector<V> verts;
    for(const auto& item:assets()){
        auto& transform=item.motion[min(size_t(frame),item.motion.size()-1)];
        verts.clear();verts.reserve(item.verts.size());
        for(V p:item.verts)verts.push_back(transform(p));
        for(auto& q:item.faces)s.tri(verts[q[0]],verts[q[1]],verts[q[2]],q[3]);
    }
}
