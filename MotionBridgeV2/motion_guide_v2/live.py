"""Session-only synchronisation. Blender data is accessed only on the main thread."""
import bpy, os, subprocess, shutil, tempfile, time, traceback, uuid
from pathlib import Path
from bpy.app.handlers import persistent
from . import core, meshes
state={}
def busy():return 'job' in state
def enabled(sc):return sc is not None and state.get('scene')==sc.as_pointer()
def status(sc):
    if enabled(sc):return state.get('msg','En attente')
    return 'Synchronisation suspendue' if state.get('error') else 'Mode manuel'

def show(msg):
    if msg==state.get('msg'):return
    state['msg']=msg
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type=='VIEW_3D':a.tag_redraw()

def cleanup(job):
    if not job:return
    if job['proc'].poll() is None:
        # Never publish a pending write after explicit suspension.
        job['proc'].wait(timeout=120)
    job['log'].close()
    job['tmp'].cleanup()

def stop(error=''):
    job=state.get('job')
    state.clear()
    if error:state['error']=str(error)
    show('Pause')
    if job:cleanup(job)

def reset(sc,msg):
    state.update(scene=sc.as_pointer(),file=sc.mg2.source,token=None)
    state.pop('error',None)
    show(msg)

def start(sc):
    stop()
    root,folder=core.project(sc.mg2.source)
    if str(folder)!=sc.get('mg_folder') or not sc.get('sync_state'):
        raise ValueError('Importer la scène V2 avant activation')
    reset(sc,'Surveillance active')
    if not bpy.app.timers.is_registered(timer):bpy.app.timers.register(timer,first_interval=.3)

def spawn(ctx,sc,root,folder,direction,token):
    python=shutil.which('python.exe') or shutil.which('python')
    if not python:raise RuntimeError('Python système absent')
    tmp=tempfile.TemporaryDirectory(dir=folder.parent,prefix='verify_')
    stage=Path(tmp.name)
    content=None
    if direction=='push':
        show('Lecture des objets…')
        content=core.capture(ctx,sc)
        if meshes.fingerprint(sc)!=token[0]:raise ValueError('Scène modifiée pendant la capture')
        if (folder/'edits.hpp').read_text()==content:
            sc['sync_state']=token[0]
            reset(sc,'À jour')
            tmp.cleanup()
            return
        shutil.copytree(folder,stage,dirs_exist_ok=True)
        (stage/'edits.hpp').write_text(content,encoding='ascii')
        args=['push',stage.name,'-']
        show('Blender → C++ · compilation')
    else:
        args=['pull',folder.name,str(stage/'capture')]
        show('C++ → Blender · calcul')
    env=os.environ.copy()
    for key in ('PYTHONHOME','PYTHONPATH'):env.pop(key,None)
    log=tempfile.TemporaryFile()
    proc=subprocess.Popen([python,str(Path(__file__).with_name('compile_job.py')),str(root/'motion.py'),*args],cwd=root,env=env,stdout=log,
                          stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    state['job']=dict(proc=proc,log=log,tmp=tmp,token=token,content=content,direction=direction,start=time.monotonic())

def finish(ctx,sc,root,folder,job,token):
    try:
        if job['proc'].returncode:
            job['log'].seek(0)
            (root/'MotionBridgeV2'/'erreur.log').write_bytes(job['log'].read())
            raise RuntimeError('Compilation en échec · voir erreur.log')
        if token!=job['token']:
            state['token']=None
            show('Nouveau changement en attente')
            return
        if job['direction']=='push':
            core.publish(sc,job['content'])
            sc['sync_state']=token[0]
            reset(sc,'Blender → C++  ✓')
        else:
            tmp=Path(job['tmp'].name)/'capture'
            core.read(tmp)
            cache=root/'MotionBridgeV2'/'Cache'/folder.name/token[1][:20]
            if not (cache/'ready').is_file():
                cache.parent.mkdir(parents=True,exist_ok=True)
                # Reuse the identical geometry from the previous immutable capture.
                tmp.rename(cache)

                (cache/'ready').write_text(token[1])
            if core.signature(folder)!=token[1]:raise ValueError('Le projet a changé pendant le calcul')
            core.pull(ctx,sc.mg2.source,refresh=True)
            reset(sc,'Scène actualisée  ✓')
    finally:
        cleanup(job)

def update(ctx):
    sc=ctx.scene
    if not enabled(sc) or sc.mg2.source!=state['file']:
        stop()
        return
    if ctx.mode!='OBJECT' or ctx.screen.is_animation_playing or bpy.app.is_job_running('RENDER'):return
    if any(op.bl_idname.startswith('TRANSFORM_OT') for op in getattr(ctx.window,'modal_operators',[])):return
    if busy() and state['job']['proc'].poll() is None:return
    root,folder=core.project(sc.mg2.source)
    if sc.get('mg_folder')!=str(folder):raise ValueError('Dossier du film modifié')
    token=(meshes.fingerprint(sc),core.signature(folder))
    if busy():
        finish(ctx,sc,root,folder,state.pop('job'),token)
        return
    local=token[0]!=sc.get('sync_state')
    remote=token[1]!=sc.get('mg_sig')
    if not local and not remote:
        if state.get('token'):show('À jour')
        state['token']=None
        return
    if token!=state.get('token'):
        state.update(token=token,since=time.monotonic())
        show('Changement détecté…')
        return
    if time.monotonic()-state['since']<1.1:return
    if local and remote:raise ValueError('Conflit · changements locaux et C++')
    spawn(ctx,sc,root,folder,'push' if local else 'pull',token)

def timer():
    if 'scene' not in state:return None
    try:update(bpy.context)
    except Exception as e:
        traceback.print_exc()
        stop(str(e))
    return .45 if 'scene' in state else None

@persistent
def loaded(_):
    stop()

def hook():
    bpy.app.handlers.load_pre.append(loaded)

def unhook():
    if loaded in bpy.app.handlers.load_pre:bpy.app.handlers.load_pre.remove(loaded)
    if bpy.app.timers.is_registered(timer):bpy.app.timers.unregister(timer)
