from pathlib import Path
import bpy
from motion_guide_v2 import live
base=Path(__file__).resolve().parent
project=base.parent/'cpp-motion-guide'/'films'/'aquarium_v2'/'film.cpp'
bpy.context.scene.mg2.source=str(project)
if bpy.ops.mg2.sync(action='PULL')!={'FINISHED'}:
    raise RuntimeError('Import impossible, vérifier les prérequis du README.')
def panel():
    ctx=bpy.context
    for a in ctx.screen.areas:
        if a.type!='VIEW_3D':continue
        a.spaces.active.show_region_ui=True
        for r in a.regions:
            if r.type=='UI':
                try:
                    with ctx.temp_override(area=a,region=r):
                        r.active_panel_category='C++BLEND'
                except (RuntimeError,AttributeError,TypeError):
                    pass
        a.tag_redraw()
    sc=ctx.scene
    expected=base.parent/'cpp-motion-guide'/'films'/'aquarium_v2'/'film.cpp'
    if Path(bpy.path.abspath(sc.mg2.source)).resolve()==expected:
        live.start(sc)
    return None
if not bpy.app.background:bpy.app.timers.register(panel,first_interval=.6)
