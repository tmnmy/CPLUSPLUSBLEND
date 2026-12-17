"""One editable mesh created natively in Blender, in metres and Z-up."""
import math,bpy
from math import sin,cos,pi
def add(sc):
    verts=[];faces=[];slots=[]
    def face(f,m):
        faces.append(f);slots.append(m)
    def bead(x,y,z,r,slot):
        start=len(verts)
        for j in range(7):
            a=pi*(j/6-.5)
            for i in range(10):
                b=2*pi*i/10
                verts.append((x+r*cos(a)*sin(b),y+r*cos(a)*cos(b),z+r*sin(a)))
        for j in range(6):
            for i in range(10):
                a=start+j*10+i;b=start+j*10+(i+1)%10
                if j:face((a,b,b+10),slot)
                if j!=5:face((a,b+10,a+10),slot)
    for d,depth in [(1,0),(.86,-.079),(.52,-.126)]:
        for i in range(40):
            a=i*pi/20
            r=d*[.48,.384,.26,.198,.184,.198,.26,.384][i%8]
            verts.append((sin(a)*r,depth,cos(a)*r))
    verts.extend([(0,-.153,0),(0,.074,0)])
    for i in range(40):
        j=(i+1)%40
        face((i,j,121),0)
        for k in (0,40):face((i+k,i+k+40,j+k+40,j+k),1 if k else 0)
        face((i+80,120,j+80),1)
    for arm in range(5):
        a=arm*2*pi/5
        for t in range(4):
            r=.175+.065*t
            bead(r*sin(a),-.13+.013*t,r*cos(a),.026-.003*t,2)
    for k in (-1,1):
        bead(k*.068,-.142,.022,.027,3)
        bead(k*.068-.008,-.166,.032,.008,4)
    for j in range(-5,6):bead(.008*j,-.153,-.049+.00083*j*j,.006,3)
    me=bpy.data.meshes.new('Étoile de mer')
    me.from_pydata(verts,[],faces)
    me.update()
    colors=[0xd52b43,0xff6457,0xffcf67,0x23152d,0xffffff]
    rgba=[]
    for paint in colors:
        mat=bpy.data.materials.new('Corail %06X'%paint)
        rgb=[((paint>>n)&255)/255 for n in (16,8,0)]
        mat.diffuse_color=(*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb),1)
        me.materials.append(mat)
    for p,s in zip(me.polygons,slots):
        p.material_index=s
        rgba.extend(([((colors[s]>>n)&255)/255 for n in (16,8,0)]+[1.0])*len(p.vertices))
    attr=me.color_attributes.new(name='Guide',type='BYTE_COLOR',domain='CORNER')
    attr.data.foreach_set('color_srgb',rgba)
    me.color_attributes.active_color=attr
    obj=bpy.data.objects.new('Étoile de mer',me)
    sc.collection.objects.link(obj)
    obj.location=(-1.33,-.80,.425)
    obj.rotation_euler.x=-.19
    for frame,angle in [(1,-.15),(60,.16),(120,-.15)]:
        obj.rotation_euler.y=angle
        obj.keyframe_insert('rotation_euler',frame=frame,index=1)
    sc.frame_set(sc.frame_current)
    return obj
