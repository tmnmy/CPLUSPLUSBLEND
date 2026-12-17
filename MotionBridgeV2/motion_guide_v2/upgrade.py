"""Reload just this add-on after a local C++BLEND 2.3.0 upgrade in a running Blender."""
def activate():
    import bpy,importlib,sys
    package=sys.modules[__package__]
    if package.bl_info['version']>=(2,3,0):return 'C++BLEND actif'
    scene=bpy.context.scene
    live=package.live
    if live.busy() or bpy.context.mode!='OBJECT':raise RuntimeError('Attendre la fin du calcul et repasser en mode Objet')
    active=live.enabled(scene)
    source=scene.mg2.source
    current=scene.as_pointer()
    old=package.classes
    # Keep PropertyGroup and the Scene pointer attached to preserve all unsaved settings.
    live.stop()
    live.unhook()
    for cls in reversed(old[1:]):bpy.utils.unregister_class(cls)
    for module in (package.core,package.meshes,package.live):importlib.reload(module)
    importlib.reload(package)
    package.MG2Settings=old[0]
    package.classes=(old[0],*package.classes[1:])
    for cls in package.classes[1:]:bpy.utils.register_class(cls)
    if not hasattr(bpy.types.Scene,'mg2_output'):package.output_property()
    package.live.hook()
    assert scene.as_pointer()==current and scene.mg2.source==source
    if active:package.live.start(scene)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            for region in area.regions:
                if region.type=='UI':
                    try:
                        with bpy.context.temp_override(area=area,region=region):
                            region.active_panel_category='C++BLEND'
                    except (RuntimeError,AttributeError,TypeError):pass
        area.tag_redraw()
    return 'C++BLEND actif · '+scene.name
