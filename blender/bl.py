"""Gestrandet – Blender-Werkzeugkasten (bpy als Python-Modul).
Einheit = Meter, Z oben, Vorderseite = -Y (wird in glTF zu +Z). Ursprung = Bodenmitte.
Workflow:  p=[box(...), tube(...), ...]; o=join(p,'name'); ao(o); export('name',[o]) ; render(...)"""
import bpy, bmesh, math, os, random, numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion, noise
from mathutils.bvhtree import BVHTree
TEX='/home/claude/game/assets/tex/'; OUT='/home/claude/blend/out/'; ICON='/home/claude/game/assets/icons/'
os.makedirs(OUT,exist_ok=True); os.makedirs(ICON,exist_ok=True)
# Material -> (Textur oder None, Metall, Rauheit, Kachelgroesse in Metern). Farbe kommt aus Textur * Vertexfarbe.
MATS={'bark_palm':('bark_palm',0,.95,1.2),'bark':('bark',0,.95,1.6),'wood':('wood',0,.85,1.0),'rust':('rust',.35,.75,1.8),
 'alu':('alu',.55,.5,2.4),'cloth':('cloth',0,.95,.8),'thatch':('thatch',0,1,1.0),'fur':('fur',0,.95,.6),'scales':('scales',0,.6,.5),
 'skin':('skin',0,.75,.8),'rock':('rock',0,.92,2.4),'leaves':('leaves',0,.8,1),'plain':(None,0,.8,1),'metal':(None,.85,.42,1),'glass':(None,0,.15,1),'glow':(None,0,1,1)}
def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(seed); np.random.seed(seed)
def mat(name):
    m=bpy.data.materials.get(name)
    if m: return m
    tx,me,ro,_=MATS[name]; m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Metallic'].default_value=me; b.inputs['Roughness'].default_value=ro
    vc=nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Color'; src=vc.outputs['Color']
    if tx:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load('/home/claude/blend/leaves.png' if tx=='leaves' else TEX+tx+'.jpg',check_existing=True)
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; nt.links.new(t.outputs['Color'],mx.inputs[6]); nt.links.new(src,mx.inputs[7]); src=mx.outputs[2]
        if tx=='leaves': nt.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
        else:
            n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(TEX+tx+'_n.jpg',check_existing=True); n.image.colorspace_settings.name='Non-Color'; nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
    nt.links.new(src,b.inputs['Base Color'])
    if name=='glow': nt.links.new(src,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=2
    return m
def mk(verts,faces,m,uvs=None,col=(1,1,1),smooth=True,name='p',bevel=0):
    """Mesh aus Listen. uvs: je Ecke (flache Liste) oder None = Box-Projektion in Kachelgroesse. col: RGB linear oder Liste je Vertex."""
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat(m))
    if bevel: 
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES'); bm.to_mesh(me); bm.free()
    if uvs is None: boxuv(o,MATS[m][3])
    else:
        l=me.uv_layers.new(name='UVMap'); 
        for i,u in enumerate(uvs): l.data[i].uv=u
    a=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); n=len(me.vertices)
    c=np.ones((n,4),np.float32); c[:,:3]=np.array(col,np.float32) if not bevel or np.ndim(col)==1 else col[0]; a.data.foreach_set('color',c.ravel())
    for p in me.polygons: p.use_smooth=smooth
    return o
def boxuv(o,s=1.,off=None):
    """Triplanare Box-Projektion (Weltmasse), s = Meter je Kachel"""
    me=o.data; l=me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); ox,oy=off or (random.random(),random.random())
    for p in me.polygons:
        n=p.normal; ax=max(range(3),key=lambda i:abs(n[i]))
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index].co; u=(v.y,v.z) if ax==0 else (v.x,v.z) if ax==1 else (v.x,v.y); l.data[li].uv=(u[0]/s+ox,u[1]/s+oy)
def xf(o,loc=(0,0,0),rot=(0,0,0),scale=1):
    """Transformation direkt in die Geometrie backen. rot in Radiant (Euler XYZ)."""
    s=(scale,)*3 if not hasattr(scale,'__len__') else scale
    o.data.transform(Matrix.LocRotScale(Vector(loc),Euler(rot),Vector(s))); o.data.update(); return o
def box(size,loc=(0,0,0),m='wood',col=(1,1,1),rot=(0,0,0),bevel=.012,grain=None):
    """Quader (Mitte bei loc). grain='x'|'y'|'z': Faserrichtung der Holz-/Tuchtextur (Standard: laengste Achse)."""
    x,y,z=[a/2 for a in size]; V=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    F=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]; o=mk(V,F,m,None,col,False,bevel=min(bevel,min(size)*.3)); g=grain or 'xyz'[max(range(3),key=lambda i:size[i])]; _grain(o,'xyz'.index(g),MATS[m][3]); return xf(o,loc,rot)
def _grain(o,g,s):
    me=o.data; l=me.uv_layers['UVMap']; ox,oy=random.random(),random.random()
    for p in me.polygons:
        n=p.normal; ax=max(range(3),key=lambda i:abs(n[i])); r=[i for i in range(3) if i!=ax]
        v_ax=g if g in r else r[1]; u_ax=r[0] if r[1]==v_ax else r[1]
        for li in p.loop_indices: c=me.vertices[me.loops[li].vertex_index].co; l.data[li].uv=(c[u_ax]/s+ox,c[v_ax]/s+oy)
def tube(path,rad,m='wood',seg=8,col=(1,1,1),cap=True,jitter=0,vs=None,us=None,smooth=True):
    """Rohr/Ast/Seil entlang path=[(x,y,z)..]; rad = Zahl oder Liste. col darf Liste je Pfadpunkt sein."""
    P=[Vector(p) for p in path]; n=len(P); R=[rad]*n if not hasattr(rad,'__len__') else list(rad); s=MATS[m][3]; V=[];C=[];F=[];U=[]; up=Vector((0,0,1)); t0=(P[1]-P[0]).normalized(); N=t0.orthogonal().normalized(); L=0; Ls=[]
    cl=[col]*n if np.ndim(col)==1 else col; cu=us or max(1,round(2*math.pi*max(R)/s)); 
    for i in range(n):
        t=((P[min(i+1,n-1)]-P[max(i-1,0)])).normalized(); N=(N-t*N.dot(t)).normalized(); B=t.cross(N)
        if i: L+=(P[i]-P[i-1]).length
        Ls.append(L/(vs or s))
        for k in range(seg): a=2*math.pi*k/seg; r=R[i]*(1+random.uniform(-jitter,jitter)); V.append(P[i]+(N*math.cos(a)+B*math.sin(a))*r); C.append(cl[i])
    for i in range(n-1):
        for k in range(seg): k2=(k+1)%seg; F.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k)); U+=[(k/seg*cu,Ls[i]),((k+1)/seg*cu,Ls[i]),((k+1)/seg*cu,Ls[i+1]),(k/seg*cu,Ls[i+1])]
    if cap:
        for i,rv in((0,True),(n-1,False)):
            idx=[i*seg+k for k in range(seg)]; idx=idx[::-1] if rv else idx; F.append(tuple(idx)); U+=[(.5+.08*math.cos(j),.5+.08*math.sin(j)) for j in range(seg)]
    return mk(V,F,m,U,C,smooth)
def cyl(r,h,loc=(0,0,0),m='wood',seg=12,col=(1,1,1),rot=(0,0,0),r2=None): # Unterkante bei loc
    return xf(tube([(0,0,0),(0,0,h)],[r,r if r2 is None else r2],m,seg,col),loc,rot)
def lathe(prof,m='plain',seg=16,col=(1,1,1),loc=(0,0,0),rot=(0,0,0)):
    """Drehkoerper aus [(r,z)..]"""
    V=[];F=[];U=[];s=MATS[m][3];n=len(prof)
    for r,z in prof:
        for k in range(seg): a=2*math.pi*k/seg; V.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n-1):
        for k in range(seg): k2=(k+1)%seg; F.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k)); U+=[(k/seg*2,i/n),((k+1)/seg*2,i/n),((k+1)/seg*2,(i+1)/n),(k/seg*2,(i+1)/n)]
    return xf(mk(V,F,m,U,col),loc,rot)
def ball(r,loc=(0,0,0),m='plain',sub=2,col=(1,1,1),scale=(1,1,1),rot=(0,0,0),noise_amt=0,nscale=1.5,flat=False,seed=None):
    """Icosphere, optional mit Rauschverformung (Steine, Lehm, Fruechte)"""
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); V=[v.co.copy() for v in bm.verts]; F=[[v.index for v in f.verts] for f in bm.faces]; bm.free(); o0=Vector([random.uniform(-50,50) for _ in range(3)]) if seed is None else Vector((seed*7.3,seed*3.1,seed))
    if noise_amt: V=[v*(1+noise_amt*(noise.fractal(v*nscale+o0,1,2,4)+.5*noise.noise(v*nscale*.6+o0))) for v in V]
    V=[Vector((v.x*scale[0]*r,v.y*scale[1]*r,v.z*scale[2]*r)) for v in V]; return xf(mk(V,F,m,None,col,not flat),loc,rot)
def rock(r,loc=(0,0,0),seed=1,scale=(1,1,.7),sub=4,cuts=9,col=(1,1,1),rot=(0,0,0),m='rock'):
    """Kantiger Fels: Kugel mit Schnittebenen + Rauschen"""
    rr=random.Random(seed); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); F=[[v.index for v in f.verts] for f in bm.faces]; pl=[(Vector((rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,.8))).normalized(),rr.uniform(.55,.85)) for _ in range(cuts)]; V=[]
    for v in bm.verts:
        c=v.co.copy()
        for n,d in pl:
            k=c.dot(n)-d
            if k>0: c-=n*k*.93
        c*=1+.10*noise.fractal(c*2.2+Vector((seed*3.7,seed,0)),1,2,5); V.append(Vector((c.x*scale[0]*r,c.y*scale[1]*r,c.z*scale[2]*r)))
    bm.free(); return xf(mk(V,F,m,None,col,True),loc,rot)
def sheet(fn,nu,nv,m='cloth',col=(1,1,1),us=None,vs=None,both=False):
    """Parametrische Flaeche fn(u,v)->(x,y,z), u,v 0..1 (Tuch, Segel, Rumpf, Dach). Material ist im Spiel beidseitig fuer cloth/thatch/leaves."""
    V=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]; F=[];U=[]; us=us or 1; vs=vs or 1
    for j in range(nv):
        for i in range(nu): a=j*(nu+1)+i; F.append((a,a+1,a+nu+2,a+nu+1)); U+=[(i/nu*us,j/nv*vs),((i+1)/nu*us,j/nv*vs),((i+1)/nu*us,(j+1)/nv*vs),(i/nu*us,(j+1)/nv*vs)]
    return mk(V,F,m,U,col)
def rope(path,r=.018,col=(.8,.68,.45)): return tube(path,r,'cloth',5,col)
def lash(c,r,axis='z',n=3,t=.016): 
    """Seilwicklung um einen Balken"""
    P=[]; 
    for i in range(n*8+1): a=i/8*2*math.pi; h=(i/(n*8)-.5)*n*t*1.9; q=(math.cos(a)*r,math.sin(a)*r,h); q={'z':q,'x':(q[2],q[0],q[1]),'y':(q[0],q[2],q[1])}[axis]; P.append((c[0]+q[0],c[1]+q[1],c[2]+q[2]))
    return tube(P,t,'cloth',4,(.75,.62,.4))
CARD={'frond':(0,0,256,1024),'banana':(256,0,448,640),'clusterA':(448,0,736,288),'clusterB':(736,0,1024,288),'fern':(448,288,736,576),'bush':(736,288,1024,576),'grassA':(256,640,512,1024),'grassB':(512,576,768,832),'reed':(768,576,1024,1024),'herb':(512,832,768,1024)}
def card(kind,fn,nu=1,nv=1,col=(1,1,1)):
    """Blattkarte aus dem Atlas auf Flaeche fn(u,v) (v=0 unten/Stiel, 1 oben/Spitze)"""
    x0,y0,x1,y1=[k/1024 for k in CARD[kind]]; o=sheet(fn,nu,nv,'leaves',col); l=o.data.uv_layers['UVMap']
    for d in l.data: u,v=d.uv; d.uv=(x0+(x1-x0)*u,1-(y1+(y0-y1)*v))
    return o
def quad(kind,c,w,h,rot=(0,0,0),col=(1,1,1),bend=0):
    M=Euler(rot).to_matrix(); return card(kind,lambda u,v:Vector(c)+M@Vector(((u-.5)*w,bend*v*v,v*h)),1,2 if bend else 1,col)
def join(objs,name='obj'):
    objs=[o for o in objs if o]; bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=name; o.data.name=name; return o
def cols(o):
    a=o.data.color_attributes['Color']; c=np.empty(len(o.data.vertices)*4,np.float32); a.data.foreach_get('color',c); return a,c.reshape(-1,4)
def tint(o,fn):
    """fn(pos Vector, rgb np)->rgb : Vertexfarbe nachbearbeiten"""
    a,c=cols(o)
    for i,v in enumerate(o.data.vertices): c[i,:3]=fn(v.co,c[i,:3])
    a.data.foreach_set('color',c.ravel()); return o
def ao(o,rays=28,dist=1.2,strength=.85,ground=True,extra=()):
    """Umgebungsverdeckung in die Vertexfarben backen"""
    dg=[o,*extra]; V=[];F=[]
    for q in dg: b=len(V); V+=[v.co.copy() for v in q.data.vertices]; F+=[[b+i for i in p.vertices] for p in q.data.polygons]
    if ground: b=len(V); V+=[Vector(p) for p in((-50,-50,-.01),(50,-50,-.01),(50,50,-.01),(-50,50,-.01))]; F.append([b,b+1,b+2,b+3])
    t=BVHTree.FromPolygons(V,F); g=math.pi*(3-5**.5); D=[]
    for i in range(rays*2): z=1-(i+.5)/rays; r=math.sqrt(max(0,1-z*z)); D.append(Vector((r*math.cos(g*i),r*math.sin(g*i),z)))
    a,c=cols(o)
    for i,v in enumerate(o.data.vertices):
        n=v.normal; h=0;w=0; p=v.co+n*.012
        for d in D:
            k=d.dot(n)
            if k<=.05: continue
            w+=k; q=t.ray_cast(p,d,dist)
            if q[0] is not None: h+=k*(1-q[3]/dist)**.6
        c[i,:3]*=max(.12,1-strength*h/max(w,1e-3)*1.25)
    a.data.foreach_set('color',c.ravel()); return o
def decimate(o,ratio):
    bpy.context.view_layer.objects.active=o; m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; bpy.ops.object.modifier_apply(modifier='d'); return o
def puff(o,center,up=.35):
    """Blattnormalen vom Kronenzentrum weg – weiche Beleuchtung"""
    me=o.data; c=Vector(center); me.normals_split_custom_set_from_vertices([((v.co-c).normalized()+Vector((0,0,up))).normalized() for v in me.vertices]); return o
def tris(objs): return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs if o.type=='MESH')
def export(name,objs,anim=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        if o.type=='MESH': o.data.color_attributes.active_color=o.data.color_attributes['Color']
    bpy.ops.export_scene.gltf(filepath=OUT+name+'.glb',export_format='GLB',use_selection=True,export_image_format='NONE',export_yup=True,export_animations=anim,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_active_vertex_color_when_no_material=True,
      **(dict(export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_step=2,export_optimize_animation_size=True,export_def_bones=True) if anim else {}))
    print('EXPORT',name,tris(objs),'tris',os.path.getsize(OUT+name+'.glb')//1024,'KB')
def render(path,objs=None,size=512,az=35,el=28,samples=24,transparent=False,zoom=1.0,light=1.0,sun=(50,0,60)):
    """Kontrollbild oder Icon (transparent=True). Rahmt alle Meshes automatisch."""
    S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=samples; S.cycles.use_denoising=True; S.render.resolution_x=S.render.resolution_y=size; S.render.film_transparent=transparent; S.view_settings.view_transform='AgX'
    objs=[o for o in (objs or S.objects) if o.type=='MESH']; vis={o:o.hide_render for o in S.objects}
    for o in S.objects:
        if o.type=='MESH': o.hide_render=o not in objs
    P=[]; bpy.context.view_layer.update()
    for o in objs: P+=[o.matrix_world@Vector(b) for b in o.bound_box]
    lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); c=(lo+hi)/2
    a,e=math.radians(az-90),math.radians(el); d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
    cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); S.collection.objects.link(cam); cd.type='ORTHO'; q=(-d).to_track_quat('-Z','Y'); cam.rotation_euler=q.to_euler(); M=q.to_matrix(); X=M.col[0]; Y=M.col[1]
    xs=[(p-c).dot(X) for p in P]; ys=[(p-c).dot(Y) for p in P]; c+=X*(max(xs)+min(xs))/2+Y*(max(ys)+min(ys))/2; w=max(max(xs)-min(xs),max(ys)-min(ys)); cd.ortho_scale=w*1.08/zoom; cam.location=c+d*(w*4+10); cd.clip_end=w*20+100; S.camera=cam
    L=[]
    for en,rt,cl in((4.2*light,sun,(1,.93,.82)),(1.1*light,(60,0,-120),(.6,.75,1))): ld=bpy.data.lights.new('l','SUN'); ld.energy=en; ld.color=cl; ld.angle=.1; lo_=bpy.data.objects.new('l',ld); lo_.rotation_euler=[math.radians(k) for k in rt]; S.collection.objects.link(lo_); L.append(lo_)
    wd=bpy.data.worlds.new('w'); wd.use_nodes=True; bg=wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value=(.42,.47,.52,1); bg.inputs[1].default_value=.75*light; S.world=wd
    S.render.filepath=path; S.render.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)
    for o in [cam]+L: bpy.data.objects.remove(o)
    for o,h in vis.items(): o.hide_render=h
def icon(name,objs=None,**k):
    from PIL import Image
    render('/tmp/ic_%s.png'%name,objs,256,transparent=True,samples=k.pop('samples',32),light=k.pop('light',1.25),**k); Image.open('/tmp/ic_%s.png'%name).resize((112,112),Image.LANCZOS).save(ICON+name+'.webp',quality=86)
