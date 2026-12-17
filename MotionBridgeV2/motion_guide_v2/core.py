"""Motion Guide V2. Only user-triggered operations compile trusted local C++."""
from pathlib import Path
import datetime, hashlib, math, os, re, shutil, subprocess, sys, uuid
import bpy
import numpy as np
from mathutils import Matrix

AX=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
INV=AX.transposed()
NAMES=dict(Fish='Poisson',Camera='Caméra',Chest='Coffre',Coins='Pièces',Gems='Joyaux',
           Fins='Nageoires',Tail='Queue',Glasses='Lunettes',Hair='Boucles',Eyes='Yeux',
           Plants='Algues',Tank='Aquarium',Stones='Galets',Bubbles='Bulles')
def project(file):
    src=Path(bpy.path.abspath(file)).resolve()
    folder=src.parent
    if src.name!='film.cpp' or folder.parent.name!='films' or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,49}',folder.name):
        raise ValueError('Choisir films/<nom>/film.cpp')
    root=folder.parents[2]
    for p in (src,folder/'bridge.hpp',folder/'edits.hpp',folder/'assets.hpp',root/'motion.py'):
        if not p.is_file() or p.is_symlink(): raise ValueError('Projet V2 incomplet : '+str(p))
    return root,folder

def signature(folder):
    h=hashlib.sha256()
    for path in sorted(folder.rglob('*')):
        if path.suffix.lower() in ('.cpp','.h','.hpp','.inc','.inl') and path.is_file():
            h.update(path.relative_to(folder).as_posix().encode()+b'\0'+path.read_bytes())
    return h.hexdigest()

def runtime():
    """Use a system interpreter, even when Blender starts outside a terminal."""
    env = os.environ.copy()
    for key in ('PYTHONHOME', 'PYTHONPATH'):
        env.pop(key, None)
    env['PYTHONIOENCODING'] = 'utf-8'
    paths = env.get('PATH', os.defpath).split(os.pathsep)
    names = ('python.exe', 'python3.exe')
    if sys.platform == 'darwin':
        # Finder does not inherit the user's shell configuration.
        paths += ['/opt/homebrew/bin', '/usr/local/bin',
                  '/Library/Frameworks/Python.framework/Versions/Current/bin',
                  '/usr/bin', '/bin']
        names = ('python3',)
    env['PATH'] = os.pathsep.join(dict.fromkeys(d for d in paths if d))
    override = env.get('CPLUSPLUSBLEND_PYTHON')
    for name in ((override,) if override else names):
        python = shutil.which(name, path=env['PATH'])
        if python:
            return python, env
    raise RuntimeError('Python système introuvable. Vérifier CPLUSPLUSBLEND_PYTHON et le PATH.')

def run(root,*args):
    python,env=runtime()
    ret=subprocess.run([python,str(root/'motion.py'),*map(str,args)],cwd=root,env=env,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=600)
    print(ret.stdout)
    if ret.returncode:
        log=root/'bridge-error.log'
        log.write_text(ret.stdout,encoding='utf8')
        raise RuntimeError('Compilation ou rendu en échec. Voir '+str(log))

def pose(row):
    m=Matrix.Identity(4)
    for i in range(4): m.col[(i+3)%4].xyz=row[3*i:3*i+3]
    return AX@m@INV

def read(cache):
    tracks={}
    with (cache/'poses.txt').open() as f:
        frames,fps=map(int,next(f).split())
        for line in f:
            j,id,parent,moving,count,*values=line.split()
            tr=tracks.setdefault(id,dict(parent=parent,moving=int(moving),count=int(count),rows=[]))
            if len(values)!=38 or int(j)!=len(tr['rows']): raise ValueError('Données de pose invalides')
            tr['rows'].append(list(map(float,values)))
    if any(not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',key) for key in tracks):raise ValueError('Identifiant invalide')
    if 'Camera' not in tracks or not all(len(v['rows'])==frames for v in tracks.values()):
        raise ValueError('Capture incomplète')
    return frames,fps,tracks

def geometry(cache,id,count):
    data=np.fromfile(cache/(id+'.bin'),dtype=[('verts','<f4',(9,)),('color','<u4')])
    if len(data)!=count or not count: raise ValueError('Maillage incomplet '+id)
    me=bpy.data.meshes.new(NAMES.get(id,id))
    me.vertices.add(count*3)
    me.vertices.foreach_set('co',data['verts'].flatten())
    me.loops.add(count*3)
    me.loops.foreach_set('vertex_index',np.arange(count*3,dtype=np.int32))
    me.polygons.add(count)
    me.polygons.foreach_set('loop_start',np.arange(count,dtype=np.int32)*3)
    me.update(calc_edges=True)
    colors=me.color_attributes.new(name='Guide',type='BYTE_COLOR',domain='CORNER')
    rgba=data['color'].copy().view(np.uint8).reshape(-1,4)[:,[2,1,0,3]]
    rgba[:,3]=255
    colors.data.foreach_set('color_srgb',(rgba.repeat(3,axis=0).flatten().astype(np.float32)/255))
    me.color_attributes.active_color=colors
    return me

def animate(obj,mats):
    prev=None
    for i,m in enumerate(mats):
        obj.location=m.translation
        obj.scale=m.to_scale()
        obj.rotation_euler=m.to_euler('XYZ',prev) if prev else m.to_euler('XYZ')
        prev=obj.rotation_euler.copy()
        if len(mats)>1:
            for field in ('location','scale','rotation_euler'): obj.keyframe_insert(field,frame=i+1)

def compact(mats):
    return mats[:1] if all(m==mats[0] for m in mats) else mats

def display(sh):
    sh.light='FLAT'
    sh.color_type='VERTEX'
    sh.show_specular_highlight=False
    sh.show_cavity=False
    sh.background_type='WORLD'

def reuse_meshes(folder):
    # A new edit changes the poses. Keep identical, immutable mesh files only once on NTFS or APFS.
    existing=sorted((p.parent for p in folder.parent.glob('*/ready')),
                    key=lambda p:p.stat().st_mtime,reverse=True)
    if not existing:return
    def digest(p):
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').digest()
    for path in folder.iterdir():
        if path.suffix not in ('.mdd','.bin'):continue
        other=existing[0]/path.name
        try:
            if other.stat().st_size==path.stat().st_size and digest(other)==digest(path):
                link=path.with_suffix('.shared')
                os.link(other,link)
                os.replace(link,path)
        except OSError:
            pass

def pull(ctx,file,refresh=False):
    root,folder=project(file)
    sig=signature(folder)
    cache=root/'MotionBridgeV2'/'Cache'/folder.name/sig[:20]
    if not (cache/'ready').is_file():
        temp=cache.with_name(uuid.uuid4().hex)
        run(root,'--bridge',folder.name,temp)
        read(temp)
        if sig!=signature(folder): raise ValueError('Sources modifiées pendant la lecture')
        reuse_meshes(temp)
        (temp/'ready').write_text(sig)
        temp.rename(cache)
    frames,fps,tracks=read(cache)
    if refresh:
        from . import refresh as reconcile
        return reconcile.apply(ctx,folder,cache,sig,frames,fps,tracks)
    sc=bpy.data.scenes.new('Guide · '+folder.name)
    sc.mg2.source=str(folder/'film.cpp')
    sc['mg_sig']=sig
    sc['mg_folder']=str(folder)
    sc['mg_cache']=str(cache)
    sc.frame_start=1
    sc.frame_end=frames
    sc.render.fps=fps
    sc.render.resolution_x=1920
    sc.render.resolution_y=1080
    sc.render.resolution_percentage=100
    sc.render.engine='BLENDER_WORKBENCH'
    sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new('Eau')
    sc.world.color=(.012,.037,.058)
    display(sc.display.shading)
    objects={}
    for id,tr in tracks.items():
        name=NAMES.get(id,id)
        parent=objects.get(tr['parent'])
        if parent is None:
            collection=bpy.data.collections.new('MG • '+name)
            sc.collection.children.link(collection)
        else: collection=parent.users_collection[0]
        rows=tr['rows']
        base=compact([pose(r) for r in rows])
        if len(base)>1:
            rig=bpy.data.objects.new('Trajectoire · '+name,None)
            collection.objects.link(rig)
            rig.parent=parent
            rig.empty_display_size=.08
            rig.hide_select=True
            animate(rig,base)
            parent=rig
            base=[Matrix.Identity(4)]
        cam=id=='Camera'
        data=bpy.data.cameras.new(name) if cam else geometry(cache,id,tr['count'])
        obj=bpy.data.objects.new(name,data)
        collection.objects.link(obj)
        objects[id]=obj
        obj.parent=parent
        obj['mg_id']=id
        if cam:
            sc.camera=obj
            data.sensor_fit='HORIZONTAL'
            data.sensor_width=36
            data.clip_start=.035
            data.display_size=.16
            lenses=compact([r[36]+r[37] for r in rows])
            for i,lens in enumerate(lenses):
                data.lens=lens
                if len(lenses)>1:data.keyframe_insert('lens',frame=i+1)
        elif tr['moving']:
            mod=obj.modifiers.new('Mouvement C++','MESH_CACHE')
            mod.filepath=str(cache/(id+'.mdd'))
            mod.cache_format='MDD'
            mod.frame_start=1
        animate(obj,compact([base[0]@pose(r[12:24])@(AX if cam else Matrix.Identity(4)) for r in rows]))
    from . import meshes
    meshes.load(sc,cache)
    from .refresh import remember
    remember(sc,(folder/'edits.hpp').read_text())
    ctx.window.scene=sc
    sc.frame_set(max(1,round(frames*.57)))
    for area in ctx.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.camera=sc.camera
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=10
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            display(space.shading)
    sc["sync_state"]=meshes.fingerprint(sc)
    return sc

def objects(sc):
    obs=[o for o in sc.objects if 'mg_id' in o]
    result={o['mg_id']:o for o in obs}
    if len(result)!=len(obs): raise ValueError('Identifiants dupliqués dans la scène')
    return result

def numbers(m):
    return [float(v) for i in (3,0,1,2) for v in m.col[i].xyz]

def capture(ctx,sc):
    frames,fps,tracks=read(Path(sc['mg_cache']))
    if (sc.render.resolution_x,sc.render.resolution_y)!=(1920,1080) or sc.render.pixel_aspect_x!=sc.render.pixel_aspect_y:raise ValueError('Le moteur attend une image 1920 × 1080 à pixels carrés')
    if (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)!=(1,frames,fps,1):
        raise ValueError('Modifier la durée et les FPS dans film.cpp, puis réimporter')
    obs=objects(sc)
    if set(obs)!=set(tracks) or sc.camera!=obs['Camera']:raise ValueError('Objet ou caméra de référence manquant')
    cam=sc.camera.data
    if cam.type!='PERSP' or abs(cam.sensor_width-36)>.0001 or cam.sensor_fit!='HORIZONTAL' or cam.shift_x or cam.shift_y:
        raise ValueError('Caméra perspective horizontale 36 mm sans décentrement requise')
    from . import meshes
    original=sc.frame_current
    added=meshes.extras(sc)
    frames_extra={o:[] for o in added}
    mods=[m for o in obs.values() for m in o.modifiers if m.type=='MESH_CACHE' and m.show_viewport]
    for m in mods:m.show_viewport=False
    keys={id:[] for id in tracks}
    try:
        for i in range(frames):
            sc.frame_set(i+1)
            for o in added:
                m=o.matrix_world
                if m.determinant()<=1.e-9:raise ValueError("Échelle positive requise : "+o.name)
                mat=INV@m@AX
                loc,rot,scale=mat.decompose()
                clean=Matrix.LocRotScale(loc,rot,scale)
                if max(abs(x-y) for x,y in zip(numbers(mat),numbers(clean)))>1.e-4:raise ValueError("Cisaillement non pris en charge : "+o.name)
                frames_extra[o].append(numbers(mat))
            world={id:o.matrix_world.copy() for id,o in obs.items()}
            for id,tr in tracks.items():
                if min(obs[id].scale)<=0:raise ValueError('Échelle positive requise : '+id)
                m=world[id]
                if tr['parent']!='-':m=world[tr['parent']].inverted()@m
                lens=0.
                if id=='Camera':
                    m=m@INV
                    lens=cam.lens-tr['rows'][i][36]
                    if abs(m.col[1].z)>.999999:raise ValueError('Caméra verticale non prise en charge')
                delta=INV@pose(tr['rows'][i]).inverted()@m@AX
                vals=numbers(delta)+[lens]
                if not all(map(math.isfinite,vals)) or min(delta.to_scale())<1.e-5 or delta.determinant()<=0:
                    raise ValueError('Échelle nulle ou négative : '+id)
                if id=='Camera' and max(abs(x-1) for x in delta.to_scale())>.0001:raise ValueError('Conserver la caméra à échelle 1')
                ident=numbers(Matrix.Identity(4))+[0.]
                vals=[ref if abs(val-ref)<2.e-6 else val for val,ref in zip(vals,ident)]
                keys[id].append(vals)
    finally:
        for m in mods:m.show_viewport=True
        sc.frame_set(original)
    return header(keys)+meshes.export(ctx,added,frames_extra)

def header(keys):
    lines=['// Motion Guide Bridge V2 - generated offsets, one sample per film frame.',
           'const vector<Key> edits[Count]={']
    ident=numbers(Matrix.Identity(4))+[0.]
    for id,rows in keys.items():
        lines.append('  { // '+id)
        if not all(row==ident for row in rows):
            if all(max(abs(a-b) for a,b in zip(row,rows[0]))<2.e-6 for row in rows):rows=rows[:1]
            for i,row in enumerate(rows):
                v=[format(x,'.9g') for x in row]
                p=['{'+','.join(v[j:j+3])+'}' for j in range(0,12,3)]
                lines.append('    {%d,{%s,{%s}},%s},'%(i,p[0],','.join(p[1:]),v[-1]))
        lines.append('  },')
    return '\n'.join(lines+['};',''])

def check(sc):
    root,folder=project(sc.mg2.source)
    if str(folder)!=sc.get('mg_folder'):raise ValueError('Importer ce projet avant de publier')
    if signature(folder)!=sc.get('mg_sig'):raise ValueError('Le C++ a changé. Réimporter avant de publier.')
    return root,folder

def publish(sc,content):
    root,folder=check(sc)
    target=folder/'edits.hpp'
    if target.read_text()==content:return
    backups=root/'MotionBridgeV2'/'Historique'/folder.name
    backups.mkdir(parents=True,exist_ok=True)
    backup=backups/(stamp()+'.hpp')
    shutil.copyfile(target,backup)
    tmp=target.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        tmp.write_text(content,encoding='ascii')
        check(sc)
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    sc['mg_sig']=signature(folder)
    from .refresh import remember
    remember(sc,content)

def push(ctx):
    from . import meshes
    sc=ctx.scene
    root,folder=check(sc)
    content=capture(ctx,sc)
    if (folder/'edits.hpp').read_text()!=content:
        import tempfile
        with tempfile.TemporaryDirectory(dir=folder.parent,prefix='check_') as td:
            stage=Path(td)
            shutil.copytree(folder,stage,dirs_exist_ok=True)
            (stage/'edits.hpp').write_text(content,encoding='ascii')
            run(root,stage.name,'--info')
        publish(sc,content)
    sc['sync_state']=meshes.fingerprint(sc)

def stamp():
    return datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')

def default_dir(sc):
    folder=Path(sc['mg_folder'])
    return folder.parents[1]/'renders'/folder.name

def destination(sc):
    raw=sc.mg2_output.strip()
    if not raw:return default_dir(sc)
    if raw.startswith('//') and not bpy.data.filepath:
        raise ValueError('Enregistrer le .blend ou choisir un chemin absolu')
    path=Path(bpy.path.abspath(raw)).expanduser()
    if not path.is_absolute():raise ValueError('Choisir un dossier absolu ou un chemin Blender //')
    if path.suffix.lower()=='.mp4' and not path.is_dir():raise ValueError('Choisir un dossier, pas un fichier MP4')
    return path.resolve()

def ensure_dir(path):
    if path.exists() and not path.is_dir():raise ValueError('La destination est un fichier : '+str(path))
    path.mkdir(parents=True,exist_ok=True)
    return path

def last_dir(sc):
    if sc.mg2.movie:
        path=Path(bpy.path.abspath(sc.mg2.movie)).parent
    else:
        path=default_dir(sc)
    if not path.is_dir():raise ValueError('Dossier du dernier rendu introuvable : '+str(path))
    return path

def render(ctx):
    import tempfile
    sc=ctx.scene
    check(sc)
    out=ensure_dir(destination(sc))
    with tempfile.TemporaryFile(dir=out):pass
    push(ctx)
    root,folder=check(sc)
    name=folder.name
    dst=out/(name+'-'+sc.mg2.layer+'-'+stamp()+'.mp4')
    run(root,name,'--pass',sc.mg2.layer,'--out',dst)
    if not dst.is_file() or not dst.stat().st_size:raise RuntimeError('MP4 introuvable ou vide')
    sc.mg2.movie=str(dst)
    return dst
