"""V2 indexed mesh interface. No Blender names are interpolated as C++ identifiers."""
import bpy, hashlib, uuid, math
import numpy as np
from mathutils import Matrix
from . import core

def extras(sc):
    return [o for o in sc.objects if o.type=='MESH' and 'mg_id' not in o and not o.hide_render]

def color(o,idx):
    m=o.material_slots[idx].material if idx<len(o.material_slots) else None
    c=m.diffuse_color if m else o.color
    if m and m.node_tree:
        shader=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
        if shader:
            base=shader.inputs['Base Color'].default_value
            if any(abs(x-.8)>1.e-5 for x in base[:3]):c=base
    def srgb(x):
        return round(255*min(1,max(0,12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)))
    return sum(srgb(v)<<i for v,i in zip(c,(16,8,0)))

def fmt(values):
    if not all(map(math.isfinite,values)):raise ValueError('Coordonnées non finies')
    return ' '.join(format(v,'.9g') for v in values)

def export(ctx,obs,frames):
    dg=ctx.evaluated_depsgraph_get()
    seen=set()
    lines=[str(len(obs))]
    total=0
    for o in obs:
        uid=o.get('bridge_uid','')
        if not isinstance(uid,str) or len(uid)!=32 or not all(c in '0123456789abcdef' for c in uid) or uid in seen:
            uid=uuid.uuid4().hex
            o['bridge_uid']=uid
        seen.add(uid)
        ob=o.evaluated_get(dg)
        me=ob.data
        me.calc_loop_triangles()
        nv,nf=len(me.vertices),len(me.loop_triangles)
        if not nf:raise ValueError('Maillage vide : '+o.name)
        total+=nf
        if total>500000:raise ValueError('Plus de 500 000 triangles ajoutés. Décimer les maillages.')
        poses=frames[o]
        if all(r==poses[0] for r in poses):poses=poses[:1]
        name=o.get('bridge_label') if o.get('bridge_actual')==o.name else o.name
        lines.append(f'{uid} {name.encode().hex()} {nv} {nf} {len(poses)}')
        vertices=np.empty(nv*3,dtype=np.float32)
        me.vertices.foreach_get('co',vertices)
        lines.extend(fmt((x,z,-y)) for x,y,z in vertices.reshape(-1,3))
        colors={i:color(ob,i) for i in range(max(1,len(ob.material_slots)))}
        for tri in me.loop_triangles:
            a,b,c=tri.vertices
            lines.append(f'{a} {b} {c} {colors.get(tri.material_index,colors[0])}')
        lines.extend(fmt(row) for row in poses)
    return 'constexpr char assetData[]=R"MG2('+'\n'.join(lines)+'\n)MG2";\n'

def load(sc,cache,stage=None,include=None):
    data=iter((cache/'assets.txt').read_text(encoding='ascii').splitlines())
    count=int(next(data))
    col=stage
    if col is None:
        col=bpy.data.collections.new('MG2 • Objets Blender')
        sc.collection.children.link(col)
    for _ in range(count):
        uid,name,nv,nf,nk=next(data).split()
        if include is not None and uid not in include:
            for i in range(int(nv)+int(nf)+int(nk)):next(data)
            continue
        label=bytes.fromhex(name).decode()
        verts=[]
        for i in range(int(nv)):
            x,y,z=map(float,next(data).split())
            verts.append((x,-z,y))
        faces=[];colors=[]
        for i in range(int(nf)):
            a,b,c,paint=map(int,next(data).split())
            faces.append((a,b,c));colors.append(paint)
        me=bpy.data.meshes.new(label)
        me.from_pydata(verts,[],faces)
        me.update()
        ob=bpy.data.objects.new(label,me)
        col.objects.link(ob)
        ob['bridge_uid']=uid
        ob['bridge_label']=label
        ob['bridge_actual']=ob.name
        palette={}
        rgba=[]
        for i,paint in enumerate(colors):
            if paint not in palette:
                if len(palette)>=30000:raise ValueError('Trop de matériaux')
                rgb=[((paint>>n)&255)/255 for n in (16,8,0)]
                lin=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
                mat=bpy.data.materials.new('MG2 · %06X'%paint)
                mat.diffuse_color=(*lin,1)
                palette[paint]=(len(me.materials),[*rgb,1])
                me.materials.append(mat)
            index,c=palette[paint]
            me.polygons[i].material_index=index
            rgba.extend(c*3)
        attr=me.color_attributes.new(name='Guide',type='BYTE_COLOR',domain='CORNER')
        attr.data.foreach_set('color_srgb',np.array(rgba,dtype=np.float32))
        me.color_attributes.active_color=attr
        core.animate(ob,[core.pose(list(map(float,next(data).split()))) for i in range(int(nk))])

def animation(o,feed):
    ad=o.animation_data
    keys=set()
    if not ad or not ad.action:return keys
    for layer in ad.action.layers:
        for st in layer.strips:
            for bag in st.channelbags:
                if ad.action_slot and bag.slot_handle!=ad.action_slot.handle:continue
                for curve in bag.fcurves:
                    keys.add((curve.data_path,curve.array_index))
                    feed((curve.data_path,curve.array_index,curve.mute))
                    for p in curve.keyframe_points:
                        feed((tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation))
    return keys

def fingerprint(sc):
    # Animation curves are hashed instead of evaluated poses, so scrubbing is read-only.
    h=hashlib.sha256()
    def feed(x):h.update(repr(x).encode()+b'\0')
    feed((sc.frame_start,sc.frame_end,sc.render.fps,sc.camera.name if sc.camera else ''))
    for o in sorted(sc.objects,key=lambda o:o.name):
        if o.type not in ('CAMERA','MESH','EMPTY'):continue
        feed((o.name,o.get('mg_id'),o.hide_render,o.parent.name if o.parent else None))
        keyed=animation(o,feed)
        for prop in ('location','scale','rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler'):
            feed(tuple(x for j,x in enumerate(getattr(o,prop)) if (prop,j) not in keyed))
        if o.type=='CAMERA':
            if ('lens',0) not in animation(o.data,feed):feed(o.data.lens)
        if o.type=='MESH' and 'mg_id' not in o and not o.hide_render:
            me=o.data
            for seq,field,n,typ in [(me.vertices,'co',3,np.float32),(me.loops,'vertex_index',1,np.int32),
                                    (me.polygons,'loop_start',1,np.int32),(me.polygons,'material_index',1,np.int32)]:
                buf=np.empty(len(seq)*n,dtype=typ)
                if len(buf):seq.foreach_get(field,buf)
                h.update(buf)
            feed([color(o,i) for i in range(max(1,len(o.material_slots)))])
            for m in o.modifiers:
                feed((m.name,m.type))
                for p in m.bl_rna.properties:
                    if not p.is_readonly and p.type in ('FLOAT','INT','BOOLEAN','ENUM','STRING'):
                        v=getattr(m,p.identifier)
                        feed(tuple(v) if getattr(p,'is_array',False) else v)
    return h.hexdigest()
