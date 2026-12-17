"""Run in an isolated Blender 5.2 process with factory startup and MG_TEST set to the workspace test folder."""
import platform,bpy,sys,os,time,uuid,traceback,shutil,json
from pathlib import Path
base=Path(__file__).resolve().parent
tmp=Path(os.environ['MG_TEST'])
assert Path(bpy.utils.user_resource('SCRIPTS')).resolve().is_relative_to(tmp.resolve())
log=tmp/'result.log'
def record(*args):
    with log.open('a',encoding='utf8') as f:print(*args,file=f)
ctx=bpy.context
sys.path.insert(0,str(base))
import etoile
sys.path.remove(str(base))
name='sync_'+uuid.uuid4().hex[:8]
repo=base.parent/'cpp-motion-guide'
film=repo/'films'/name
shutil.copytree(repo/'films/aquarium_v2',film)
src=film/'film.cpp'
edits=film/'edits.hpp'
# Neutralize saved offsets and props only inside this disposable test copy.
edits.write_text('const vector<Key> edits[Count]={};\nconstexpr char assetData[]=R"MG2(0\n)MG2";\n',encoding="ascii")
record(name)
def test():
    assert bpy.ops.preferences.addon_install(filepath=str(base/'CPLUSPLUSBLEND-2.3.0.zip'),overwrite=False)=={'FINISHED'}
    assert bpy.ops.preferences.addon_enable(module='motion_guide_v2')=={'FINISHED'}
    from motion_guide_v2 import live,core,meshes,bl_info
    assert bl_info['version']==(2,3,0)
    record('runtime', sys.platform, platform.machine(), bpy.app.version_string, core.runtime()[0])
    record('addon',core.__file__)
    assert Path(core.__file__).resolve().is_relative_to(tmp.resolve())
    ctx.scene.mg2.source=str(src)
    assert bpy.ops.mg2.sync(action='PULL')=={'FINISHED'}
    sc=ctx.scene
    record('import',sc.name,len(sc.objects))
    assert bpy.ops.mg2.toggle()=={'FINISHED'}
    assert bpy.app.timers.is_registered(live.timer)
    def wait(cond):
        limit=time.monotonic()+240
        last=''
        while not cond():
            current=live.status(ctx.scene)
            if current!=last:record(current);last=current
            assert time.monotonic()<limit,'timeout'
            assert not live.state.get('error'),live.state
            yield .3
    before=edits.read_bytes()
    for i in [3,65,112]:
        sc.frame_set(i)
        assert meshes.fingerprint(sc)==sc['sync_state'],'scrub dirtied scene'
    yield 2.2
    assert edits.read_bytes()==before
    star=etoile.add(sc)
    obs=core.objects(sc)
    obs['Chest'].location.x=1.07
    sc.camera.data.lens=17
    uid=lambda:star.get('bridge_uid')
    yield from wait(lambda:uid() and uid() in edits.read_text() and not live.busy())
    record('push',len(edits.read_bytes()),uid())
    sc.frame_set(60)
    xyz=star.matrix_world.copy()
    star.data.calc_loop_triangles()
    polys=len(star.data.loop_triangles)
    record('star',polys)
    assert polys>100
    for o in ctx.selected_objects:o.select_set(False)
    star.select_set(True)
    ctx.view_layer.objects.active=star
    star['test_marker']=123
    count=len(bpy.data.scenes)
    ids={o.name:o.as_pointer() for o in sc.objects}
    action=star.animation_data.action.as_pointer()
    cam=sc.camera
    star_data=star.data.as_pointer()
    layer=ctx.view_layer
    def same_scene():
        assert ctx.scene==sc and len(bpy.data.scenes)==count
        assert sc.camera==cam and ctx.view_layer==layer and sc.frame_current==60
        assert star.select_get() and ctx.view_layer.objects.active==star
        assert star.data.as_pointer()==star_data and star.animation_data.action.as_pointer()==action
        assert star['test_marker']==123
        assert ids=={o.name:o.as_pointer() for o in sc.objects}
    src.write_text(src.read_text().replace('target,14);','target,16);').replace('1.25,.04,.05','1.45,.04,.05'))
    yield from wait(lambda:sc['mg_sig']==core.signature(film) and not live.busy())
    same_scene()
    record('first update preserved scene, objects, active selection and keys')
    new=ctx.scene
    new.frame_set(60)
    obs=core.objects(new)
    obj=meshes.extras(new)[0]
    record('pull',new.camera.data.lens,obs['Chest'].location.x,obj.name,len(obj.data.polygons))
    assert abs(new.camera.data.lens-19)<1e-4 and abs(obs['Chest'].location.x-1.27)<.00001
    obj.data.calc_loop_triangles()
    assert obj['bridge_uid']==uid() and len(obj.data.loop_triangles)==polys and len(obj.data.polygons)==3660
    assert max(abs(x-y) for x,y in zip(core.numbers(xyz),core.numbers(obj.matrix_world)))<1.e-5
    assert len(obj.data.materials)==5
    assert {meshes.color(obj,i) for i in range(5)}=={0xd52b43,0xff6457,0xffcf67,0x23152d,0xffffff}
    prior=obs['Glasses'].data.as_pointer()
    src.write_text(src.read_text().replace('target,16);','target,18);').replace('0xff7c81','0x32ff66').replace('-.39-.66*u*u','-.21-.66*u*u'))
    yield from wait(lambda:sc['mg_sig']==core.signature(film) and not live.busy())
    same_scene()
    assert abs(sc.camera.data.lens-21)<.00001
    assert prior!=obs['Glasses'].data.as_pointer()
    assert abs(obs['Fish'].matrix_world.translation.x-(-.21-.66*(59/119)**2))<.00001
    record('second update preserved scene + updated geometry and path')
    src.write_text(src.read_text().replace('target,18);','target,16);'))
    assert bpy.ops.mg2.sync(action='PULL')=={'FINISHED'}
    same_scene()
    assert abs(sc.camera.data.lens-19)<1e-4
    record('manual update ok')
    yield 2.0
    assert live.enabled(new) and not live.busy()
    v=edits.read_bytes()
    obj.data.vertices[0].co.x+=.035
    obj.data.update()
    yield from wait(lambda:edits.read_bytes()!=v and not live.busy())
    record('vertex edit ok')
    new.mg2_output=str(tmp/'Rendus aquarium')
    assert bpy.ops.mg2.sync(action='RENDER')=={'FINISHED'}
    video=Path(new.mg2.movie)
    meta=json.loads(video.with_suffix('.json').read_text())
    assert int(meta['video']['nb_read_frames'])==120
    assert core.last_dir(new).resolve()==(tmp/'Rendus aquarium').resolve()
    assert abs(float(meta['video']['duration'])-5)<1.e-5
    record('render',meta['adapter'],video)
    removed_uid=uid()
    bpy.data.objects.remove(obj,do_unlink=True)
    yield from wait(lambda:removed_uid not in edits.read_text() and not live.busy())
    record('delete ok')
    prev=edits.read_bytes()
    obs['Chest'].location.x+=.3
    src.write_text(src.read_text()+'\n// concurrent\n')
    yield from wait(lambda:not live.enabled(ctx.scene))
    assert 'Conflit' in live.state['error'] and edits.read_bytes()==prev
    record('conflict ok')
    assert bpy.ops.preferences.addon_disable(module='motion_guide_v2')=={'FINISHED'}
    assert not bpy.app.timers.is_registered(live.timer) and not hasattr(bpy.types.Scene,'mg2')
    report=dict(platform=sys.platform,arch=platform.machine(),background=bpy.app.background,
                renderer=meta.get('renderer','d3d11'),adapter=meta['adapter'],automatic_in_place=2,manual_in_place=1,scene_count_delta=len(bpy.data.scenes)-count,object_ids_preserved=True,selection_frame_camera_preserved=True,star_action_preserved=True,blender=bpy.app.version_string,auto_push=True,auto_pull=True,triangles=polys,
                materials=5,animated_pose_frame60=True,cpp_lens=16,blender_offset=3,reloaded_lens=19,
                chest_x=1.27,vertex_update=True,delete=True,conflict=True,scrub=True,unregister=True,
                video=meta['video'],sha256=meta['mp4_sha256'])
    (tmp/'tests.json').write_text(json.dumps(report,indent=2))
    record('SUCCESS',report)
    for path in (film,base/'Cache'/name,base/'Historique'/name,video.parent):
        if path.name==name and path.exists() and not path.is_symlink():shutil.rmtree(path)
it=test()
def step():
    try:return next(it)
    except StopIteration:pass
    except Exception:record(traceback.format_exc())
    bpy.ops.wm.quit_blender()
    return None
if bpy.app.background:
    # Blender's UI event loop is stopped in background mode. Drive the same
    # timer callback synchronously on the main thread, keeping real subprocesses.
    next_tick=0
    for delay in it:
        from motion_guide_v2 import live
        until=time.monotonic()+delay
        while time.monotonic()<until:
            if time.monotonic()>=next_tick and bpy.app.timers.is_registered(live.timer):
                interval=live.timer()
                next_tick=time.monotonic()+(interval or .45)
            time.sleep(.05)
else:
    bpy.app.timers.register(step,first_interval=.6)
