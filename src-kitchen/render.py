import bpy,json,sys,math,time
from mathutils import Vector
n,W,H,S,night=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),len(sys.argv)>5 and sys.argv[5]=='n'
J=json.load(open(f'/tmp/r/{n}.json'));B=lambda p:Vector((p[0],-p[2],p[1]))
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=f'/tmp/r/{n}.glb')
sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=S;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.max_bounces=7;c.diffuse_bounces=4;c.glossy_bounces=4;c.sample_clamp_indirect=6;c.caustics_reflective=False;c.caustics_refractive=False
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.resolution_percentage=100;sc.render.threads_mode='AUTO'
sc.view_settings.view_transform='AgX'
try: sc.view_settings.look='AgX - Medium High Contrast'
except Exception as e: print(e)
sc.view_settings.exposure=-.02 if not night else .25
# camera, kept level so walls stay upright
cd=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam
p=B(J['cam']['p'])+Vector((.12,-.15,-.1));t=B(J['cam']['t']);cam.location=p;d=Vector((t.x-p.x+.05,t.y-p.y,0));cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler();cd.sensor_fit='HORIZONTAL';cd.angle=math.radians(56 if W>H else 47);cd.shift_y=-.075 if W>H else -.05
cd.dof.use_dof=True;cd.dof.focus_distance=(p-B([.2,1,.5])).length;cd.dof.aperture_fstop=5.6
wp,ww,wh=J['win'];wx,wy=wp[0],wp[1]
def area(name,loc,to,sx,sy,e,col,vis=False):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=e;l.color=col;o=bpy.data.objects.new(name,l);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=vis;return o
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'] if 'Background' in w.node_tree.nodes else w.node_tree.nodes.new('ShaderNodeBackground')
if not w.node_tree.links:
    ou=w.node_tree.nodes.new('ShaderNodeOutputWorld');w.node_tree.links.new(bg.outputs[0],ou.inputs[0])
env=w.node_tree.nodes.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load('/home/claude/kit/tx/room.exr');w.node_tree.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.42 if not night else .03
if not night:
    area('sky',(wx,.03,wy),(wx,-3,wy-.7),ww,wh,95,(.9,.96,1))
    s=bpy.data.lights.new('sun','SUN');s.energy=9;s.angle=math.radians(1.2);s.color=(1,.88,.7);o=bpy.data.objects.new('sun',s);sc.collection.objects.link(o);o.rotation_euler=Vector((.62,-1.5,-1.95)).to_track_quat('-Z','Y').to_euler()
    area('bounce',(1.6,-5.4,2.5),(-.2,0,.8),3.4,1.6,95,(1,.95,.88))
else:
    area('amb',(1.2,-5,2.6),(0,0,.8),3,1.5,12,(1,.82,.6))
    for x in(-1,.1,1.2):
        l=bpy.data.lights.new('sp','SPOT');l.energy=75;l.color=(1,.78,.52);l.spot_size=1.35;l.spot_blend=.7;l.shadow_soft_size=.04;o=bpy.data.objects.new('sp',l);sc.collection.objects.link(o);o.location=(x,-1.05,2.7);o.rotation_euler=(.16,0,0)
hexr=lambda h:tuple(int(h[i:i+2],16)/255 for i in(1,3,5))
for m in bpy.data.materials:
    if not m.node_tree: continue
    P=next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
    if not P: print('no bsdf',m.name);continue
    N=m.node_tree.nodes;Lk=m.node_tree.links;ob=[o for o in bpy.data.objects if o.type=='MESH' and any(s.material==m for s in o.material_slots)]
    if not ob: continue
    em=P.inputs['Emission Color'];lit=em.is_linked;es=P.inputs['Emission Strength'].default_value
    if lit: # garden behind the glass
        P.inputs['Emission Strength'].default_value=1.5 if not night else .35
        for o in ob: o.visible_shadow=False;o.visible_diffuse=False
        continue
    if es<=0: pass
    elif max(em.default_value[:3])>.5 and P.inputs['Base Color'].default_value[0]<.05: P.inputs['Emission Strength'].default_value=26 if night else 1.5
    else: P.inputs['Emission Strength'].default_value=0
    bc=P.inputs['Base Color'];r=P.inputs['Roughness'].default_value;met=P.inputs['Metallic'].default_value
    # tiny unevenness: nothing in a real room is perfectly smooth
    ns=N.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=7;ns.inputs['Detail'].default_value=3;mr=N.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=max(.03,r*.82);mr.inputs['To Max'].default_value=min(1,r*1.22);geo=N.new('ShaderNodeNewGeometry');Lk.new(geo.outputs['Position'],ns.inputs['Vector']);Lk.new(ns.outputs[0],mr.inputs['Value'])
    if not P.inputs['Roughness'].is_linked: Lk.new(mr.outputs[0],P.inputs['Roughness'])
    if bc.is_linked and met<.5 and r>.25:
        bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.002;Lk.new(bc.links[0].from_socket,bp.inputs['Height'])
        if not P.inputs['Normal'].is_linked: Lk.new(bp.outputs[0],P.inputs['Normal'])
    elif bc.is_linked and r<.24 and r>.05: # tiles: edges sit lower than the glaze
        bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35 if J['o']['sp']!='stone' else 0;bp.inputs['Distance'].default_value=.0015;Lk.new(bc.links[0].from_socket,bp.inputs['Height'])
        if len(ob)<8 and not P.inputs['Normal'].is_linked: Lk.new(bp.outputs[0],P.inputs['Normal'])
for m in bpy.data.meshes: pass
t0=time.time();sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=93;sc.render.filepath=f"/tmp/r/{n}{'_n' if night else ''}.jpg";bpy.ops.render.render(write_still=True);print('RENDER',n,round(time.time()-t0),'s')
