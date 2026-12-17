"""Motion Guide 2.1: reconcile compiled data with existing Blender IDs."""
import bpy, hashlib, json, math, filecmp
from pathlib import Path
from mathutils import Matrix
from . import core, meshes

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def assets(text):
    rows=text.strip().splitlines()
    pos=1
    result={}
    for _ in range(int(rows[0])):
        uid,label,nv,nf,nk=rows[pos].split()
        end=pos+1+int(nv)+int(nf)+int(nk)
        if uid in result or end>len(rows): raise ValueError('Objet C++ invalide')
        result[uid]=digest('\n'.join(rows[pos:end]))
        pos=end
    return result

def remember(sc,content):
    prefix,sep,raw=content.partition('constexpr char assetData[]')
    sc['mg_keys']=digest(prefix)
    if sep and 'R"MG2(' in raw:
        sc['mg_assets']=json.dumps(assets(raw.split('R"MG2(',1)[1].split(')MG2"',1)[0]))

def same(a,b):
    return a.exists() and (a.samefile(b) or filecmp.cmp(a,b,shallow=False))

def prepare_assets(sc,cache):
    before=json.loads(sc['mg_assets']) if 'mg_assets' in sc else assets((Path(sc['mg_cache'])/'assets.txt').read_text())
    after=assets((cache/'assets.txt').read_text())
    current={o.get('bridge_uid'):o for o in meshes.extras(sc)}
    if len(current)!=len(meshes.extras(sc)) or None in current:
        raise ValueError('Identifiants Blender manquants ou dupliqués')
    if set(current)-set(after):
        raise ValueError('Objet retiré côté C++ · vérifier dans une copie')
    changed={k for k in after if k not in current or before.get(k)!=after[k]}
    for key in changed & current.keys():
        obj=current[key]
        if obj.parent or obj.modifiers or obj.constraints or obj.data.shape_keys:
            raise ValueError('Maillage personnalisé modifié des deux côtés · ouvrir une copie')
    return current,changed,after

def apply(ctx,folder,cache,sig,frames,fps,tracks):
    sc=ctx.scene
    if str(folder)!=sc.get('mg_folder') or not sc.get('sync_state'):
        raise ValueError('Le film ne correspond pas à la scène')
    if sc['sync_state']!=meshes.fingerprint(sc):
        raise ValueError('Modifications locales non publiées · synchronisation suspendue')
    if sig==sc['mg_sig']:return sc
    old=Path(sc['mg_cache'])
    _,_,prior=core.read(old)
    obs=core.objects(sc)
    if set(obs)!=set(tracks) or set(prior)!=set(tracks) or sc.camera!=obs['Camera']:
        raise ValueError('Structure du film incompatible · importer une copie')
    if not (frames>=1 and fps>=1):raise ValueError('Durée incorrecte')
    content=(folder/'edits.hpp').read_text()
    keys_same=sc.get('mg_keys')==digest(content.partition('constexpr char assetData[]')[0])
    current,changed,hashes=prepare_assets(sc,cache)
    plans=[]; anim=[]; lens=None
    # Prepare the complete update before mutating anything in the active scene.
    for id,tr in tracks.items():
        prev=prior[id]
        ob=obs[id]
        if tr['parent']!=prev['parent'] or tr['moving']!=prev['moving'] or not ob.is_editable:
            raise ValueError('Structure incompatible : '+id)
        parent=obs.get(tr['parent'])
        rig=ob.parent if ob.parent!=parent else None
        if rig and (rig.type!='EMPTY' or rig.parent!=parent):raise ValueError('Parent modifié : '+id)
        rows=tr['rows']
        if not all(math.isfinite(x) for r in rows for x in r):raise ValueError('Pose non finie')
        base=core.compact([core.pose(r) for r in rows])
        if rig:
            if [r[:12] for r in rows]!=[r[:12] for r in prev['rows']]:anim.append((rig,base))
            base=[Matrix.Identity(4)]
        elif len(base)>1:
            raise ValueError('Nouvelle trajectoire sans parent · importer une copie')
        changed_keys=not keys_same and [r[12:24] for r in rows]!=[r[12:24] for r in prev['rows']]
        changed_base=not rig and rows[0][:12]!=prev['rows'][0][:12]
        if changed_keys or changed_base or len(rows)!=len(prev['rows']):
            end=core.AX if id=='Camera' else Matrix.Identity(4)
            anim.append((ob,core.compact([base[0]@core.pose(r[12:24])@end for r in rows])))
        if id=='Camera':
            lens=core.compact([r[36]+r[37] for r in rows])
            if min(lens)<1 or max(lens)>5000:raise ValueError('Focale hors limites')
            if len(lens)==1 and not ob.data.animation_data and abs(ob.data.lens-lens[0])<1e-6:lens=None
            continue
        path=cache/(id+'.bin')
        if path.stat().st_size!=40*tr['count'] or not tr['count']:raise ValueError('Maillage incomplet '+id)
        mod=None
        if tr['moving']:
            mod=next((m for m in ob.modifiers if m.type=='MESH_CACHE'),None)
            if not mod or (cache/(id+'.mdd')).stat().st_size!=8+frames*(4+36*tr['count']):
                raise ValueError('Cache incomplet : '+id)
        plans.append((ob,id,mod,None if same(old/path.name,path) else core.geometry(cache,id,tr['count'])))
    if core.signature(folder)!=sig:raise ValueError('Les sources ont changé pendant la préparation')
    # No staging Scene. Only new/changed external assets use a detached collection.
    temp=None
    undo=[]
    old_data=[]
    def assign(obj,key,value):
        original=getattr(obj,key)
        if hasattr(original,'copy') and not isinstance(original,bpy.types.ID):original=original.copy()
        undo.append(lambda:setattr(obj,key,original))
        setattr(obj,key,value)
    def replace_action(obj):
        ad=obj.animation_data
        if ad and ad.action:
            original=ad.action
            slot=ad.action_slot
            def restore():
                ad.action=original
                if slot:ad.action_slot=slot
            undo.append(restore)
            ad.action=None
        elif not ad:undo.append(obj.animation_data_clear)
        else:undo.append(lambda:setattr(ad,'action',None))
    original_frame=sc.frame_current
    sub=sc.frame_subframe
    try:
        if changed:
            temp=bpy.data.collections.new('MG2 · Mise à jour')
            meshes.load(sc,cache,stage=temp,include=changed)
        for obj,id,mod,data in plans:
            if data:
                old_data.append(obj.data)
                assign(obj,'data',data)
            if mod:assign(mod,'filepath',str(cache/(id+'.mdd')))
        for ob,mats in anim:
            replace_action(ob)
            for key in ('location','scale','rotation_euler'):assign(ob,key,getattr(ob,key))
            core.animate(ob,mats)
        if lens:
            cam=sc.camera.data
            replace_action(cam)
            assign(cam,'lens',lens[0])
            if len(lens)>1:
                for i,x in enumerate(lens):
                    cam.lens=x
                    cam.keyframe_insert('lens',frame=i+1)
        if temp:
            for new in list(temp.objects):
                obj=current.get(new['bridge_uid'])
                if obj is None:
                    sc.collection.objects.link(new)
                    undo.append(lambda o=new:sc.collection.objects.unlink(o))
                else:
                    old_data.append(obj.data)
                    assign(obj,'data',new.data)
                    replace_action(obj)
                    for key in ('location','scale','rotation_euler'):assign(obj,key,getattr(new,key))
                    if new.animation_data and new.animation_data.action:
                        ad=obj.animation_data_create()
                        ad.action=new.animation_data.action
                        ad.action_slot=new.animation_data.action_slot
        if frames!=sc.frame_end:assign(sc,'frame_end',frames)
        if fps!=sc.render.fps:assign(sc.render,'fps',fps)
        sc.frame_set(min(original_frame,frames),subframe=sub)
        fingerprint=meshes.fingerprint(sc)
    except Exception:
        for restore in reversed(undo):restore()
        sc.frame_set(original_frame,subframe=sub)
        raise
    finally:
        if temp:
            for item in list(temp.objects):
                if len(item.users_collection)==1:bpy.data.objects.remove(item,do_unlink=True)
            bpy.data.collections.remove(temp)
    sc['mg_cache']=str(cache)
    sc['mg_sig']=sig
    sc['sync_state']=fingerprint
    sc['mg_assets']=json.dumps(hashes)
    sc['mg_keys']=digest(content.partition('constexpr char assetData[]')[0])
    for data in old_data:
        if data.users==0:bpy.data.meshes.remove(data)
    return sc
