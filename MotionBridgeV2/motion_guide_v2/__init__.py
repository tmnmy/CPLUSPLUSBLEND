bl_info = {"name":"C++BLEND", "author":"Codex", "version":(2,3,0),
           "blender":(5,2,0), "location":"Vue 3D > N > C++BLEND", "category":"Animation",
           "description":"Importer, corriger et rendre un film C++BLEND instrumenté"}
import bpy
import traceback
from . import core, live, meshes
from bpy.props import StringProperty, EnumProperty, PointerProperty

class MG2Settings(bpy.types.PropertyGroup):
    source:StringProperty(name="Film C++",subtype='FILE_PATH')
    movie:StringProperty(name="Dernière vidéo",subtype='FILE_PATH')
    layer:EnumProperty(name="Passe",items=[('guide','Couleur',''),('wire','Fil de fer',''),('depth','Profondeur',''),('ids','Identifiants','')])

class MG2_OT_operation(bpy.types.Operator):
    bl_idname="mg2.sync"
    bl_label="C++BLEND"
    action:EnumProperty(items=[('PULL','Importer ou actualiser',''),('COPY','Copie séparée',''),('PUSH','Publier',''),('RENDER','Rendre','')])
    @classmethod
    def poll(cls,ctx):return ctx.mode=='OBJECT'
    def invoke(self,ctx,event):
        return ctx.window_manager.invoke_confirm(self,event,title="Projet local de confiance uniquement",
            message=("Compiler et importer ou actualiser le film ?" if self.action in {'PULL','COPY'} else
                     "Écrire edits.hpp et compiler le projet C++ ?"),confirm_text="Continuer")
    def execute(self,ctx):
        if live.busy():
            self.report({'WARNING'},'Attendre la synchronisation en cours')
            return {'CANCELLED'}
        ctx.window.cursor_set('WAIT')
        try:
            if self.action in {'PULL','COPY'}:
                sc=ctx.scene
                _,folder=core.project(sc.mg2.source)
                refresh=self.action=='PULL' and sc.get('mg_folder')==str(folder) and 'sync_state' in sc
                if not refresh:live.stop()
                core.pull(ctx,sc.mg2.source,refresh=refresh)
                msg='Scène actualisée' if refresh else 'Film importé dans une scène séparée'
            elif self.action=='PUSH':
                core.push(ctx)
                msg='Corrections C++ validées'
            else:
                msg=str(core.render(ctx))
            if live.enabled(ctx.scene):live.reset(ctx.scene,msg[:32])
            self.report({'INFO'},msg)
            return {'FINISHED'}
        except Exception as e:
            traceback.print_exc()
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        finally:ctx.window.cursor_set('DEFAULT')

class MG2_OT_select(bpy.types.Operator):
    bl_idname="mg2.select"
    bl_label="Sélectionner dans la scène"
    item:StringProperty()
    def execute(self,ctx):
        obj=core.objects(ctx.scene).get(self.item)
        if not obj:return {'CANCELLED'}
        for o in ctx.selected_objects:o.select_set(False)
        obj.select_set(True)
        ctx.view_layer.objects.active=obj
        return {'FINISHED'}

def output_property():
    bpy.types.Scene.mg2_output=StringProperty(name="Dossier de sortie",subtype='DIR_PATH',
        description="Dossier des prochains MP4 et rapports JSON. Vide pour utiliser le dossier du film",
        maxlen=4096,options={'PATH_SUPPORTS_BLEND_RELATIVE'})

class MG2_OT_folder(bpy.types.Operator):
    bl_idname="mg2.folder"
    bl_label="Dossier des rendus"
    action:EnumProperty(items=[('LAST','Ouvrir le dossier du dernier rendu','Conserve le dernier emplacement après un changement de destination'),
                               ('NEXT','Ouvrir la destination','Crée le dossier au besoin'),
                               ('RESET','Rétablir le dossier du film','Ne déplace pas les vidéos existantes')])
    @classmethod
    def description(cls,ctx,properties):
        return {'LAST':'Ouvrir le dossier du dernier MP4 dans le Finder ou l’Explorateur',
                'NEXT':'Créer si nécessaire et ouvrir le dossier du prochain rendu',
                'RESET':'Revenir à renders/<film> sans déplacer les vidéos'}.get(properties.action,'Dossier de sortie')
    def execute(self,ctx):
        sc=ctx.scene
        try:
            if self.action=='RESET':
                sc.mg2_output=''
                return {'FINISHED'}
            path=core.last_dir(sc) if self.action=='LAST' else core.ensure_dir(core.destination(sc))
            return bpy.ops.wm.path_open(filepath=str(path))
        except Exception as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}

class MG2_PT_bridge(bpy.types.Panel):
    bl_idname='MG2_PT_bridge'
    bl_label='C++BLEND'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='C++BLEND'
    def draw(self,ctx):
        l=self.layout
        sc=ctx.scene
        mg2=sc.mg2
        l.prop(mg2,'source',text='')
        linked='sync_state' in sc and core.Path(bpy.path.abspath(mg2.source)).parent==core.Path(sc.get('mg_folder',''))
        l.operator('mg2.sync',text='C++ → Actualiser ici' if linked else 'Importer le film',icon='IMPORT').action='PULL'
        if linked:l.operator('mg2.sync',text='Importer une copie séparée',icon='DUPLICATE').action='COPY'
        if 'mg_sig' not in sc:return
        box=l.box()
        box.operator('mg2.toggle',text='Suspendre la synchro' if live.enabled(sc) else 'Activer la synchro',icon='PAUSE' if live.enabled(sc) else 'PLAY')
        box.label(text=live.status(sc),icon='FILE_REFRESH')
        box.label(text=f'{len(meshes.extras(sc))} maillage(s) ajouté(s)')
        if live.state.get('error'):
            box.label(text=live.state['error'][:48],icon='ERROR')
        l.separator()
        l.label(text='Décalages locaux et images clés',icon='KEY_HLT')
        l.label(text=f'{sc.frame_end} images    /    {sc.render.fps} i/s')
        grid=l.grid_flow(columns=2,align=True)
        for id in ('Camera','Fish','Glasses','Hair','Eyes','Tail','Fins','Chest','Coins','Gems','Plants','Bubbles','Tank','Stones'):
            grid.operator('mg2.select',text=core.NAMES[id]).item=id
        o=ctx.active_object
        if o and ('mg_id' in o or o.type=='MESH'):
            box=l.box()
            box.label(text=o.name,icon='OBJECT_DATA')
            box.prop(o,'location',text='Position')
            box.prop(o,'rotation_euler',text='Rotation')
            if o.type=='CAMERA':box.prop(o.data,'lens',text='Focale')
            else:box.prop(o,'scale',text='Échelle')
        l.separator()
        l.operator('mg2.sync',text='Blender → C++',icon='EXPORT').action='PUSH'
        l.prop(mg2,'layer')
        box=l.box()
        box.label(text='Destination du MP4',icon='FILE_MOVIE')
        row=box.row(align=True)
        row.prop(sc,'mg2_output',text='',placeholder='renders / '+core.Path(sc['mg_folder']).name)
        if sc.mg2_output:row.operator('mg2.folder',text='',icon='LOOP_BACK').action='RESET'
        box.operator('mg2.folder',text='Ouvrir la destination',icon='FOLDER_REDIRECT').action='NEXT'
        row=l.row()
        row.scale_y=1.45
        row.operator('mg2.sync',text='Publier et rendre le MP4',icon='RENDER_ANIMATION').action='RENDER'
        l.operator('mg2.folder',text='Dossier du dernier rendu',icon='FILE_FOLDER').action='LAST'
        if mg2.movie:
            l.operator('wm.path_open',text='Ouvrir la vidéo',icon='PLAY').filepath=mg2.movie

class MG2_OT_toggle(bpy.types.Operator):
    bl_idname="mg2.toggle"
    bl_label="Synchronisation automatique"
    def invoke(self,ctx,event):
        if live.enabled(ctx.scene):return self.execute(ctx)
        return ctx.window_manager.invoke_confirm(self,event,title="Projet local de confiance uniquement",
            message="Compiler automatiquement les changements C++ et publier les maillages visibles au rendu ?",confirm_text="Activer")
    def execute(self,ctx):
        if live.enabled(ctx.scene):live.stop()
        else:live.start(ctx.scene)
        return {'FINISHED'}

classes=(MG2Settings,MG2_OT_folder,MG2_OT_toggle,MG2_OT_operation,MG2_OT_select,MG2_PT_bridge)
def register():
    for cls in classes:bpy.utils.register_class(cls)
    output_property()
    live.hook()
    bpy.types.Scene.mg2=PointerProperty(type=MG2Settings)
def unregister():
    live.stop()
    live.unhook()
    del bpy.types.Scene.mg2_output
    del bpy.types.Scene.mg2
    for cls in reversed(classes):bpy.utils.unregister_class(cls)
