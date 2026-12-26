from bl import *
import bl
from skimage.measure import marching_cubes
for k,v in {'p_skin':('skin',0,.7,.8),'p_shirt':('cloth',0,.95,.5),'p_pants':('cloth',0,.95,.5),'p_hat':('thatch',0,1,.35),'p_hair':('fur',0,.9,.3),'p_boots':('skin',0,.8,.5),'p_pack':('cloth',0,.95,.6)}.items(): MATS[k]=v
S=math.sin; PI2=2*math.pi
def sdf_mesh(parts,m,res=.022,k=.05,ratio=.35,skinning=None,dy=1.):
    """parts: (a,b,ra,rb,color,bone[,flat]) – Kapseln, weich verschmolzen. flat=(sx,sy,sz) staucht."""
    A=np.array([p[0] for p in parts],float);B=np.array([p[1] for p in parts],float); rm=max(max(p[2],p[3]) for p in parts)*1.25+res*3
    lo=np.minimum(A.min(0),B.min(0))-rm; hi=np.maximum(A.max(0),B.max(0))+rm; ax=[np.arange(lo[i],hi[i],res) for i in range(3)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32)
    def dist(P,p):
        a,b=np.array(p[0],np.float32),np.array(p[1],np.float32); f=np.array(p[6] if len(p)>6 else (1,1,1),np.float32); q=(P-a)/f; d=(b-a)/f; t=np.clip((q@d)/max(d@d,1e-9),0,1); return (np.linalg.norm(q-t[...,None]*d,axis=-1)-(p[2]+(p[3]-p[2])*t))*f.min()
    D=None
    for p in parts:
        d=dist(P,p)
        if D is None: D=d
        else: h=np.clip(.5+.5*(D-d)/k,0,1); D=D*(1-h)+d*h-k*h*(1-h)
    v,f,_,_=marching_cubes(D,0); v=v*res+lo; o=mk(v.tolist(),[tuple(int(i) for i in t[::-1]) for t in f],m,None,(1,1,1)); 
    bpy.context.view_layer.objects.active=o; o.select_set(True); sm=o.modifiers.new('s','SMOOTH'); sm.iterations=3; sm.factor=.5; bpy.ops.object.modifier_apply(modifier='s'); decimate(o,ratio); boxuv(o,MATS[m][3])
    V=np.array([w.co[:] for w in o.data.vertices],np.float32); DD=np.stack([dist(V,p) for p in parts],1); near=DD.argmin(1); a,c=cols(o); w=np.exp(-np.clip(DD-DD.min(1,keepdims=True),0,9)/.02); w/=w.sum(1,keepdims=True); c[:,:3]=w@np.array([p[4] for p in parts],np.float32); a.data.foreach_set('color',c.ravel()); o['near']=[int(i) for i in near]; return o,[parts[i][5] for i in near]
def skin(o,near,bones,sharp=5):
    """Gewichte: naechster Bereich + Eltern/Kinder, nach Abstand zum Knochen"""
    kids={b:[k for k,v in bones.items() if v[2]==b] for b in bones}; gr={b:o.vertex_groups.new(name=b) for b in bones}
    for i,v in enumerate(o.data.vertices):
        b=near[i]; al=[b]+([bones[b][2]] if bones[b][2] else [])+kids[b]; W=[]
        for q in al:
            h,t=Vector(bones[q][0]),Vector(bones[q][1]); d=t-h; s=max(0,min(1,(v.co-h).dot(d)/d.length_squared)); W.append(1/((v.co-h-d*s).length+.012)**sharp)
        s=sum(W)
        for q,w in zip(al,W):
            if w/s>.02: gr[q].add([i],w/s,'REPLACE')
def rig(bones,meshes,name='rig'):
    ar=bpy.data.armatures.new(name); a=bpy.data.objects.new(name,ar); bpy.context.scene.collection.objects.link(a); bpy.context.view_layer.objects.active=a; bpy.ops.object.select_all(action='DESELECT'); a.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for b,(h,t,p) in bones.items(): e=ar.edit_bones.new(b); e.head=h; e.tail=t; e.parent=ar.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in meshes: o.parent=a; m=o.modifiers.new('a','ARMATURE'); m.object=a
    for pb in a.pose.bones: pb.rotation_mode='QUATERNION'
    return a
def action(a,name,dur,fn,step=2,fps=24):
    """fn(t 0..1)->{knochen:(rx,ry,rz) in Modellachsen, '_loc':(x,y,z)}; +X = nach vorn beugen, Beine/Arme: -X = nach vorn schwingen"""
    a.animation_data_create(); ac=bpy.data.actions.new(name); a.animation_data.action=ac; n=max(2,round(dur*fps/step)); root=[b for b in a.pose.bones if not b.parent][0]
    for i in range(n+1):
        P=fn(i/n); fr=1+i*step
        for pb in a.pose.bones:
            r=P.get(pb.name,(0,0,0)); B=pb.bone.matrix_local.to_3x3(); M=B.inverted()@Euler(r).to_matrix()@B; pb.rotation_quaternion=M.to_quaternion(); pb.keyframe_insert('rotation_quaternion',frame=fr)
        l=Vector(P.get('_loc',(0,0,0))); root.location=root.bone.matrix_local.to_3x3().inverted()@l; root.keyframe_insert('location',frame=fr)
    ac.use_fake_user=True; return ac
def sheet_anim(a,objs,names,path,az=60,size=260):
    from PIL import Image
    W=Image.new('RGB',(size*len(names),size),(120,120,120))
    for i,(n,t) in enumerate(names):
        ac=bpy.data.actions[n]; a.animation_data.action=ac; 
        try: a.animation_data.action_slot=ac.slots[0]
        except Exception: pass
        f0,f1=ac.frame_range; bpy.context.scene.frame_set(int(f0+(f1-f0)*t)); dg=bpy.context.evaluated_depsgraph_get(); tmp=[]
        for o in objs:
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(q); tmp.append(q)
        render('/tmp/an.png',tmp,size,az,18,10); W.paste(Image.open('/tmp/an.png').convert('RGB'),(i*size,0))
        for q in tmp: bpy.data.objects.remove(q)
    W.save(path)
def lerp(a,b,t): return a+(b-a)*t
def keys(t,ks):
    """weiche Interpolation zwischen Posen [(t,{..})]"""
    for (t0,p0),(t1,p1) in zip(ks,ks[1:]):
        if t<=t1: 
            u=(t-t0)/max(1e-6,t1-t0); u=u*u*(3-2*u); r={}
            for b in set(p0)|set(p1): x,y=p0.get(b,(0,0,0)),p1.get(b,(0,0,0)); r[b]=tuple(lerp(x[i],y[i],u) for i in range(3))
            return r
    return ks[-1][1]
def human():
    reset(1); B={'hips':((0,0,.95),(0,0,1.08),None),'spine':((0,0,1.08),(0,0,1.27),'hips'),'chest':((0,0,1.27),(0,.01,1.47),'spine'),'neck':((0,.01,1.47),(0,0,1.57),'chest'),'head':((0,0,1.57),(0,-.01,1.8),'neck')}
    for s,x in(('L',1),('R',-1)):
        B['uarm.'+s]=((x*.18,.01,1.42),(x*.37,.02,1.22),'chest'); B['farm.'+s]=((x*.37,.02,1.22),(x*.55,-.01,1.03),'uarm.'+s); B['hand.'+s]=((x*.55,-.01,1.03),(x*.62,-.03,.94),'farm.'+s)
        B['thigh.'+s]=((x*.10,0,.93),(x*.115,-.015,.50),'hips'); B['shin.'+s]=((x*.115,-.015,.50),(x*.12,.025,.09),'thigh.'+s); B['foot.'+s]=((x*.12,.025,.09),(x*.125,-.15,.03),'shin.'+s)
    sk=(.95,.95,.95); parts=[((0,.0,1.45),(0,-.005,1.60),.055,.052,sk,'neck'),((0,-.005,1.67),(0,-.012,1.71),.092,.098,sk,'head',(.92,1.06,1)),((0,-.05,1.60),(0,-.06,1.625),.045,.05,(.8,.72,.68),'head'),((0,-.115,1.665),(0,-.10,1.70),.018,.012,(1.05,.9,.85),'head')]
    for s,x in(('L',1),('R',-1)): 
        parts+=[((x*.28,.015,1.315),(x*.37,.02,1.22),.043,.04,sk,'uarm.'+s),((x*.37,.02,1.22),(x*.54,-.008,1.04),.041,.028,sk,'farm.'+s),((x*.55,-.01,1.03),(x*.60,-.025,.965),.034,.03,(.9,.88,.86),'hand.'+s,(1,.8,1)),((x*.60,-.025,.965),(x*.635,-.045,.92),.026,.018,(.88,.85,.83),'hand.'+s),((x*.56,-.03,1.02),(x*.575,-.075,.98),.015,.012,(.9,.86,.84),'hand.'+s)]
        parts+=[((x*.097,-.09,1.70),(x*.097,-.0,1.69),.012,.02,sk,'head')]
    body=sdf_mesh(parts,'p_skin',.014,.03,.30); eyes=None
    c=(1,1,1); d=(.72,.70,.68); sh=[((0,0,1.0),(0,.0,1.12),.128,.118,d,'hips',(1.12,.8,1)),((0,0,1.15),(0,.0,1.30),.125,.145,c,'spine',(1.12,.78,1)),((-.10,.01,1.37),(.10,.01,1.37),.105,.105,c,'chest',(1,.88,1)),((-.13,.01,1.43),(.13,.01,1.43),.055,.055,c,'chest'),((0,.015,1.45),(0,.01,1.49),.075,.066,d,'neck')]
    for s,x in(('L',1),('R',-1)): sh+=[((x*.17,.01,1.42),(x*.30,.018,1.295),.066,.062,c,'uarm.'+s),((x*.30,.018,1.295),(x*.315,.018,1.28),.066,.064,d,'uarm.'+s)]
    shirt=sdf_mesh(sh,'p_shirt',.015,.045,.30); pn=[((0,0,.93),(0,0,1.0),.13,.125,c,'hips',(1.12,.85,1)),((-.07,.02,.91),(.07,.02,.91),.085,.085,c,'hips')]
    for s,x in(('L',1),('R',-1)): pn+=[((x*.095,.0,.88),(x*.115,-.015,.50),.088,.063,c,'thigh.'+s),((x*.115,-.015,.50),(x*.12,.02,.24),.063,.053,(.75,.72,.68),'shin.'+s)]
    pants=sdf_mesh(pn,'p_pants',.016,.035,.28); bt=[]
    for s,x in(('L',1),('R',-1)): bt+=[((x*.12,.022,.25),(x*.12,.025,.09),.052,.052,c,'shin.'+s),((x*.12,.03,.055),(x*.125,-.13,.04),.055,.042,d,'foot.'+s,(1,1,.85))]
    boots=sdf_mesh(bt,'p_boots',.014,.025,.30); hr=[((0,.02,1.73),(0,.01,1.755),.103,.095,c,'head',(.95,1.03,1)),((0,.065,1.68),(0,.06,1.60),.07,.05,c,'head'),((-.05,-.06,1.61),(.05,-.06,1.61),.042,.042,(.8,.8,.8),'head'),((0,-.07,1.585),(0,-.06,1.57),.04,.03,(.8,.8,.8),'head')]
    hair=sdf_mesh(hr,'p_hair',.013,.02,.28); hat=[lathe([(.255,1.745),(.25,1.755),(.12,1.775),(.112,1.85),(.09,1.885),(.0,1.895)],'p_hat',18,(1,1,1)),lathe([(.0,1.77),(.118,1.77),(.25,1.742)],'p_hat',18,(.4,.4,.4)),lathe([(.121,1.772),(.12,1.80),(.115,1.80)],'p_pants',18,(.4,.35,.3))]
    ht=join(hat,'hat'); tint(ht,lambda p,q:q); 
    for v in ht.data.vertices: r=math.hypot(v.co.x,v.co.y); v.co.z+=(.02*S(3*math.atan2(v.co.y,v.co.x))+.015*S(5*math.atan2(v.co.y,v.co.x)+1)-.02*(v.co.x*4)**2*.3)*(r>.15)
    pk=[box((.30,.15,.36),(0,.20,1.27),'p_pack',(1,1,1),bevel=.045),box((.22,.07,.18),(0,.30,1.20),'p_pack',(.8,.8,.8),bevel=.03),tube([(-.20,.19,1.48),(.20,.19,1.48)],.055,'p_pack',8,(.7,.75,.65))]+[tube([(x*.11,.13,1.44),(x*.12,.02,1.505),(x*.12,-.10,1.42),(x*.13,-.10,1.28),(x*.15,.08,1.12)],.014,'p_pack',4,(.5,.45,.4)) for x in(-1,1)]
    pack=join(pk,'pack'); ey=join([ball(.013,(x*.036,-.105,1.70),'plain',1,(.01,.01,.01)) for x in(-1,1)],'eyes')
    M=[]
    for nm,(o,near) in {'skinm':body,'shirt':shirt,'pants':pants,'boots':boots,'hair':hair}.items(): o.name=nm; ao(o,20,.35,.6,False); skin(o,near,B); M.append(o)
    for o,b in((ht,'head'),(pack,'chest'),(ey,'head')): 
        g=o.vertex_groups.new(name=b); g.add(range(len(o.data.vertices)),1,'REPLACE'); M.append(o)
    ao(pack,16,.3,.6,False); a=rig(B,M); AR=.62 # Arme aus A-Pose herunter: Drehung um Y
    def base(**k):
        p={'uarm.L':(0,AR,0),'uarm.R':(0,-AR,0),'farm.L':(-.22,0,0),'farm.R':(-.22,0,0)}
        for b,v in k.items():
            b=b.replace('_L','.L').replace('_R','.R') if b!='_loc' else b; q=p.get(b,(0,0,0)); p[b]=tuple(q[i]+v[i] for i in range(3))
        return p
    action(a,'idle',3.2,lambda t:base(spine=(.03+.015*S(t*PI2),0,0),chest=(.02*S(t*PI2),0,0),head=(.02,0,.08*S(t*PI2)),uarm_L=(.03*S(t*PI2),0,0),uarm_R=(-.03*S(t*PI2),0,0),thigh_L=(-.03,-.05,0),thigh_R=(.03,.05,0),_loc=(0,0,-.006+.006*S(t*PI2))),4)
    def gait(t,A,K,lean,arm,bob,el):
        s=S(t*PI2); c_=math.cos(t*PI2); kn=lambda q:K*max(0,S(q*PI2+.35*math.pi*0+math.pi*.5))**1.3+.08
        return base(_loc=(0,0,-bob+bob*abs(c_)*1.6-.01),hips=(0,.05*c_,.10*s),spine=(lean*.6,0,-.10*s),chest=(lean*.4,-.04*c_,-.14*s),head=(-lean*.7,0,.12*s),thigh_L=(-A*s-A*.25,0,0),thigh_R=(A*s-A*.25,0,0),shin_L=(kn(t),0,0),shin_R=(kn(t+.5),0,0),foot_L=(.25*A*s,0,0),foot_R=(-.25*A*s,0,0),uarm_L=(arm*s,0,0),uarm_R=(-arm*s,0,0),farm_L=(-el-.25*arm*max(0,-s),0,0),farm_R=(-el-.25*arm*max(0,s),0,0))
    action(a,'walk',1.0,lambda t:gait(t,.48,.85,.06,.42,.025,.12)); action(a,'run',.68,lambda t:gait(t,.85,1.55,.24,.85,.05,1.05),1)
    wind=dict(spine=(-.05,0,-.35),chest=(-.1,0,-.45),uarm_R=(-2.35,0,.2),farm_R=(-.9,0,0),uarm_L=(-1.7,0,-.35),farm_L=(-1.0,0,0),thigh_L=(-.25,-.1,0),thigh_R=(.25,.1,0),shin_L=(.2,0,0),shin_R=(.15,0,0),head=(.1,0,.4)); hit=dict(spine=(.38,0,.2),chest=(.3,0,.25),uarm_R=(-1.0,0,-.25),farm_R=(-.25,0,0),uarm_L=(-1.0,0,.1),farm_L=(-.4,0,0),thigh_L=(-.5,-.1,0),thigh_R=(.35,.1,0),shin_L=(.55,0,0),shin_R=(.2,0,0),_loc=(0,-.05,-.07),head=(-.1,0,-.2))
    action(a,'chop',.95,lambda t:keys(t,[(0,base(**wind)),(.42,base(**wind)),(.56,base(**hit)),(.7,base(**hit)),(1,base(**wind))]),1)
    kn=dict(_loc=(0,.02,-.42),spine=(.42,0,0),chest=(.25,0,0),head=(-.15,0,0),thigh_L=(-1.45,-.12,0),shin_L=(1.6,0,0),thigh_R=(-.35,.1,0),shin_R=(1.75,0,0),foot_R=(.5,0,0))
    action(a,'gather',1.1,lambda t:base(**kn,uarm_L=(-.95+.22*S(t*PI2),0,-.1),uarm_R=(-.95-.22*S(t*PI2),0,.1),farm_L=(-.35+.2*S(t*PI2+1),0,0),farm_R=(-.35-.2*S(t*PI2+1),0,0)))
    st=dict(spine=(.1,0,0),thigh_L=(-.35,-.1,0),shin_L=(.45,0,0),thigh_R=(.25,.1,0),shin_R=(.25,0,0),_loc=(0,0,-.05))
    action(a,'swing',.5,lambda t:keys(t,[(0,base(**st)),(.3,base(**{**st,'chest':(-.05,0,-.6),'spine':(0,0,-.35),'uarm_R':(.5,0,-.2),'farm_R':(-1.3,0,0),'uarm_L':(-.7,0,0)})),(.5,base(**{**st,'chest':(.2,0,.6),'spine':(.25,0,.35),'uarm_R':(-1.45,0,.1),'farm_R':(.1,0,0),'uarm_L':(.4,0,0),'_loc':(0,-.14,-.10),'thigh_L':(-.75,-.1,0),'shin_L':(.75,0,0),'thigh_R':(.55,.1,0)})),(.65,base(**{**st,'chest':(.2,0,.5),'spine':(.2,0,.3),'uarm_R':(-1.3,0,.1),'_loc':(0,-.1,-.08)})),(1,base(**st))]),1)
    action(a,'throw',.7,lambda t:keys(t,[(0,base(**st)),(.4,base(**{**st,'chest':(-.25,0,-.75),'spine':(-.15,0,-.3),'uarm_R':(-1.5,-1.0,-1.1),'farm_R':(-1.2,0,0),'uarm_L':(-1.4,0,.1)})),(.58,base(**{**st,'chest':(.35,0,.55),'spine':(.3,0,.35),'uarm_R':(-1.9,0,.2),'farm_R':(0,0,0),'uarm_L':(.3,0,0),'_loc':(0,-.12,-.08)})),(.75,base(**{**st,'chest':(.35,0,.5),'spine':(.3,0,.3),'uarm_R':(-.7,0,.3)})),(1,base(**st))]),1)
    tk=dict(spine=(.6,0,0),chest=(.6,0,0),head=(.6,0,0),thigh_L=(-1.9,0,0),thigh_R=(-1.8,0,0),shin_L=(2.0,0,0),shin_R=(1.9,0,0),uarm_L=(-1.1,0,0),uarm_R=(-1.1,0,0),farm_L=(-1.4,0,0),farm_R=(-1.4,0,0))
    def dodge(t):
        p=keys(t,[(0,base(**st)),(.2,base(**tk)),(.75,base(**tk)),(1,base(**st))]); u=min(1,max(0,(t-.08)/.8)); u=u*u*(3-2*u); an=u*PI2; r=.45*min(1,min(t/.2,(1-t)/.2)); p['hips']=(an,0,0); p['_loc']=(0,0,-r-.02); return p
    action(a,'dodge',.55,dodge,1)
    action(a,'hurt',.4,lambda t:keys(t,[(0,base(**st)),(.3,base(**{**st,'spine':(-.3,.1,.2),'chest':(-.25,0,.2),'head':(-.3,0,0),'uarm_L':(-.6,.5,0),'uarm_R':(-.5,-.5,0)})),(1,base(**st))]),1)
    action(a,'die',1.5,lambda t:keys(t,[(0,base(**st)),(.35,base(**{**kn,'spine':(.6,0,.1)})),(.8,{**base(uarm_L=(-.6,.4,0),uarm_R=(.3,-.5,0),thigh_L=(-.3,-.1,0),shin_L=(.5,0,0),shin_R=(.2,0,0)),'hips':(1.45,.1,.15),'_loc':(0,-.35,-.80)}),(1,{**base(uarm_L=(-.6,.4,0),uarm_R=(.3,-.5,0),thigh_L=(-.3,-.1,0),shin_L=(.5,0,0),shin_R=(.2,0,0)),'hips':(1.48,.1,.15),'_loc':(0,-.35,-.82)})]),1)
    sit=dict(_loc=(0,.05,-.74),spine=(.25,0,0),chest=(.15,0,0),thigh_L=(-1.75,-.25,0),thigh_R=(-1.75,.25,0),shin_L=(1.35,0,0),shin_R=(1.3,0,0),uarm_L=(-.9,-.1,0),uarm_R=(-.9,.1,0),farm_L=(-.75,0,0),farm_R=(-.75,0,0))
    action(a,'sit',3,lambda t:base(**{**sit,'head':(.05+.03*S(t*PI2),0,.1*S(t*PI2))}),4)
    export('player',[a]+M,True); sheet_anim(a,M,[('idle',0),('walk',.25),('run',.25),('run',.5),('chop',.2),('chop',.6),('gather',.3),('swing',.5),('throw',.4),('dodge',.45),('die',1),('sit',0)],'/tmp/human.png',40)
def quadruped(name,G,m,parts,B,anims,ratio=.3,res=.02,k=.05,extra=None,sheet=(),decor=None):
    o,near=sdf_mesh(parts,m,res,k,ratio); o.name='body'; ao(o,18,.4,.65,False); skin(o,near,B); M=[o]
    for d,b in (decor or []): g=d.vertex_groups.new(name=b); g.add(range(len(d.data.vertices)),1,'REPLACE'); M.append(d)
    a=rig(B,M)
    for n,(dur,fn,st) in anims.items(): action(a,n,dur,fn,st)
    export(name,[a]+M,True); sheet_anim(a,M,sheet,'/tmp/%s.png'%name,60)
def boar():
    reset(2); L=[('FL',.13,-.36),('FR',-.13,-.36),('BL',.12,.36),('BR',-.12,.36)]; B={'hips':((0,.42,.56),(0,.1,.58),None),'chest':((0,.1,.58),(0,-.36,.60),'hips'),'neck':((0,-.36,.60),(0,-.55,.60),'chest'),'head':((0,-.55,.60),(0,-.95,.46),'neck'),'tail':((0,.52,.60),(0,.64,.42),'hips')}
    d=(.20,.15,.12); e=(.30,.225,.17); P=[((0,.38,.54),(0,.05,.55),.205,.225,e,'hips',(.95,1,1.1)),((0,.0,.56),(0,-.32,.60),.225,.225,d,'chest',(.92,1,1.18)),((0,-.38,.60),(0,-.55,.585),.185,.15,d,'neck',(.9,1,1.1)),((0,-.60,.57),(0,-.84,.475),.125,.068,d,'head'),((0,-.86,.465),(0,-.93,.445),.058,.052,(.42,.27,.23),'head'),((0,.52,.60),(0,.62,.42),.018,.012,d,'tail')]
    for s in(-1,1): P.append(((s*.085,-.56,.67),(s*.13,-.54,.79),.035,.012,(.16,.10,.09),'head',(1,.6,1)))
    for n,x,y in L:
        f=n[0]=='F'; p='chest' if f else 'hips'; ky=y+(.03 if f else -.05); B['u'+n]=((x,y,.48),(x,ky,.27),p); B['l'+n]=((x,ky,.27),(x,y+(.0 if f else .03),.03),'u'+n); P+=[((x,y,.46),(x,ky,.27),.105 if not f else .095,.05,d,'u'+n),((x,ky,.27),(x,y+(.0 if f else .03),.04),.042,.036,(.12,.09,.075),'l'+n)]
    tusk=join([tube([(s*.05,-.80,.44),(s*.095,-.85,.46),(s*.10,-.87,.53)],[.014,.011,.003],'plain',5,(.6,.55,.42)) for s in(-1,1)]+[ball(.015,(s*.088,-.68,.60),'plain',1,(.02,.01,.01)) for s in(-1,1)],'tusk')
    mane=join([quad('grassB',(R.gauss(0,.02),-.50+i*.045,.70+.09*S(min(1,i/9)*3)),.22,.17,(0,0,1.57+R.gauss(0,.4)),(.45,.32,.24)) for i in range(17)],'mane')
    def run(t,A,b,lean=0): s=S(t*PI2);c=math.cos(t*PI2); return {'_loc':(0,0,b*abs(s)),'hips':(b*1.2*c,0,0),'chest':(-b*1.5*c,0,0),'head':(lean+.05*s,0,0),'uFL':(-A*s,0,0),'uFR':(A*s if A<.6 else -A*S(t*PI2+.6),0,0),'uBL':(A*s,0,0),'uBR':(-A*s if A<.6 else A*S(t*PI2+.6),0,0),'lFL':(-A*max(0,c),0,0),'lFR':(-A*max(0,-c),0,0),'lBL':(A*.8*max(0,-c),0,0),'lBR':(A*.8*max(0,c),0,0),'tail':(.2*s,.3*s,0)}
    side={'hips':(0,1.5,0),'_loc':(0,0,-.36),'uFL':(-.5,0,0),'uFR':(-.3,0,0),'uBL':(.4,0,0),'uBR':(.2,0,0),'head':(.2,0,.2)}
    an={'idle':(3,lambda t:{'neck':(.35+.15*S(t*PI2),0,0),'head':(.25+.12*S(t*PI2*3),0,.1*S(t*PI2)),'tail':(0,.5*S(t*PI2*4),0)},4),'walk':(.9,lambda t:run(t,.42,.02),2),'run':(.42,lambda t:run(t,.95,.07,.1),1),'warn':(1.1,lambda t:{'neck':(.35,0,0),'head':(.2+.1*S(t*PI2*2),0,0),'uFR':(-.8*max(0,S(t*PI2*2)),0,0),'lFR':(-.9*max(0,S(t*PI2*2)),0,0),'_loc':(0,.05,-.03)},1),'hurt':(.35,lambda t:{'chest':(-.3*S(t*math.pi),0,.3*S(t*math.pi)),'head':(-.5*S(t*math.pi),0,0)},1),'die':(.8,lambda t:keys(t,[(0,{}),(.6,side),(1,side)]),1)}
    quadruped('boar',0,'fur',P,B,an,.32,.021,.05,sheet=[('idle',.2),('walk',.25),('run',.25),('warn',.12),('die',1)],decor=[(tusk,'head'),(mane,'chest')])
def waran():
    reset(3); B={'hips':((0,.35,.30),(0,.05,.31),None),'chest':((0,.05,.31),(0,-.45,.32),'hips'),'neck':((0,-.45,.32),(0,-.72,.38),'chest'),'head':((0,-.72,.38),(0,-1.05,.36),'neck'),'jaw':((0,-.76,.35),(0,-1.02,.315),'head')}
    y=.35; z=.30
    for i,L in enumerate((.42,.42,.42,.40)): z2=max(.05,z-.085); B['t%d'%(i+1)]=((0,y,z),(0,y+L,z2),'hips' if i==0 else 't%d'%i); y+=L; z=z2
    d=(.24,.225,.17); e=(.36,.33,.24); P=[((0,.32,.30),(0,.0,.30),.135,.165,d,'hips',(1.15,1,.9)),((0,.0,.30),(0,-.42,.32),.165,.13,d,'chest',(1.15,1,.9)),((0,-.45,.32),(0,-.70,.375),.095,.08,e,'neck'),((0,-.74,.385),(0,-1.02,.365),.078,.042,e,'head',(1.1,1,.75)),((0,-.76,.345),(0,-1.0,.325),.05,.03,(.45,.40,.30),'jaw',(1.1,1,.6))]; y=.35;z=.30;r=.12
    for i,L in enumerate((.42,.42,.42,.40)): z2=max(.05,z-.085); P.append(((0,y,z),(0,y+L,z2),r,r*.68 if i<3 else .012,d if i%2 else e,'t%d'%(i+1),(.8,1,1))); y+=L;z=z2;r*=.68
    for n,sx,y0 in(('FL',1,-.36),('FR',-1,-.36),('BL',1,.26),('BR',-1,.26)):
        f=n[0]=='F'; p='chest' if f else 'hips'; k=(sx*.30,y0+(.08 if f else -.08),.24); q=(sx*.36,y0-.06,.03); B['u'+n]=((sx*.11,y0,.27),k,p); B['l'+n]=(k,q,'u'+n); P+=[((sx*.11,y0,.27),k,.068,.048,d,'u'+n),(k,q,.045,.034,d,'l'+n),(q,(sx*.39,y0-.17,.02),.034,.02,(.16,.15,.12),'l'+n,(1,1,.7))]
    ey=join([ball(.014,(s*.068,-.86,.405),'plain',1,(.5,.30,.04)) for s in(-1,1)],'eyes'); tg=join([tube([(0,-.95,.34),(0,-1.12,.335),(s*.03,-1.22,.34)],[.008,.006,.002],'plain',4,(.35,.04,.06)) for s in(-1,1)],'tongue')
    def go(t,A,w): s=S(t*PI2);c=math.cos(t*PI2); return {'hips':(0,0,w*s),'chest':(0,0,-1.6*w*s),'neck':(0,0,.5*w*s),'head':(0,0,.5*w*s),'t1':(0,0,-1.2*w*S(t*PI2-.5)),'t2':(0,0,-1.5*w*S(t*PI2-1.1)),'t3':(0,0,-1.7*w*S(t*PI2-1.8)),'t4':(0,0,-1.8*w*S(t*PI2-2.4)),'uFL':(0,.3*max(0,c)*-1,-A*s),'uFR':(0,.3*max(0,-c),-A*s),'uBL':(0,-.3*max(0,-c),A*s),'uBR':(0,.3*max(0,c),A*s)}
    side={'hips':(0,2.7,0),'_loc':(0,0,-.14),'t1':(0,0,.4),'t2':(0,0,.4),'neck':(.2,0,.4),'jaw':(.4,0,0)}
    an={'idle':(3.4,lambda t:{'neck':(-.25+.05*S(t*PI2),0,.25*S(t*PI2)),'head':(.15,0,.1*S(t*PI2)),'t2':(0,0,.15*S(t*PI2)),'t3':(0,0,.25*S(t*PI2-1))},4),'walk':(1.1,lambda t:go(t,.5,.16),2),'run':(.5,lambda t:go(t,.75,.2),1),'warn':(1.2,lambda t:{'chest':(-.18,0,0),'neck':(-.45,0,0),'head':(.35,0,0),'jaw':(.45+.1*S(t*PI2*3),0,0),'t1':(0,0,.5*S(t*PI2)),'t2':(0,0,.6*S(t*PI2-.6)),'t3':(0,0,.6*S(t*PI2-1.2))},1),'attack':(.55,lambda t:keys(t,[(0,{}),(.35,{'neck':(-.5,0,.3),'jaw':(.7,0,0),'chest':(-.2,0,.2)}),(.55,{'_loc':(0,-.25,.02),'neck':(.2,0,-.2),'jaw':(.6,0,0)}),(.7,{'_loc':(0,-.22,0),'neck':(.15,0,.3),'jaw':(0,0,0)}),(1,{})]),1),'hurt':(.35,lambda t:{'chest':(0,0,.5*S(t*math.pi)),'t1':(0,0,-.6*S(t*math.pi))},1),'die':(1,lambda t:keys(t,[(0,{}),(.7,side),(1,side)]),1)}
    quadruped('waran',0,'scales',P,B,an,.32,.02,.045,sheet=[('idle',.2),('walk',.25),('run',.5),('warn',.12),('attack',.55),('die',1)],decor=[(ey,'head'),(tg,'jaw')])
def snake():
    reset(4); n=9; L=.17; B={};P=[]; 
    for i in range(n): y=-.75+i*L; r=(.022,.030,.036,.038,.038,.035,.029,.020,.011)[i]; B['s%d'%i]=((0,y+L,.04),(0,y,.04),None) ; c=(.30,.22,.08) if i%2 else (.12,.09,.05); P+=[((0,y+k*L/3,.038),(0,y+(k+1)*L/3,.038),r,r,(.33,.25,.10) if (i*3+k)%2 else (.09,.07,.045),'s%d'%i,(1.1,1,.85)) for k in range(3)]
    for i in range(n): B['s%d'%i]=(B['s%d'%i][0],B['s%d'%i][1],'s%d'%(i+1) if i<n-1 else None)
    B=dict(sorted(B.items(),key=lambda q:-int(q[0][1:]))); P.append(((0,-.80,.042),(0,-.88,.04),.034,.022,(.28,.20,.08),'s0',(1.2,1,.7))); ey=join([ball(.006,(s*.03,-.85,.055),'plain',1,(.6,.4,.05)) for s in(-1,1)],'eyes')
    coil=lambda r:{**{'s%d'%i:(0,0,1.2) for i in range(4,9)},'s3':(-.45-r,0,.8),'s2':(-.55-r,0,.2),'s1':(.25,0,0),'s0':(.75+r,0,0)}
    an={'slither':(.9,lambda t:{'s%d'%i:(0,0,.55*S(t*PI2+i*.95)) for i in range(n)},2),'coil':(1.6,lambda t:coil(.06*S(t*PI2)),2),'attack':(.45,lambda t:keys(t,[(0,coil(0)),(.25,coil(.25)),(.45,{**{'s%d'%i:(0,0,.4) for i in range(5,9)},'s3':(-.1,0,0),'s0':(-.2,0,0)}),(1,coil(0))]),1),'die':(.6,lambda t:keys(t,[(0,coil(0)),(1,{'s%d'%i:(0,.35,.3*(-1)**(i//2)) for i in range(n)})]),1)}
    quadruped('schlange',0,'scales',P,B,an,.14,.0085,.012,sheet=[('slither',0),('coil',0),('attack',.45),('die',1)],decor=[(ey,'s0')])
def small():
    reset(5); c=(.42,.16,.09); P=[ball(.15,(0,0,.11),'plain',2,c,(1.35,1,.55),noise_amt=.06)]
    for s in(-1,1):
        P+=[tube([(s*.14,-.08,.11),(s*.25,-.16,.13),(s*.22,-.27,.12)],[.022,.028,.03],'plain',6,c),ball(.05,(s*.20,-.32,.12),'plain',1,(.5,.2,.1),(.8,1.4,.7)),tube([(s*.05,-.12,.15),(s*.055,-.14,.21)],.012,'plain',5,(.05,.04,.03))]
        for k in range(3): P.append(tube([(s*.13,-.03+k*.06,.10),(s*.27,-.05+k*.09,.17),(s*.36,-.06+k*.12,.0)],[.016,.013,.005],'plain',4,(.36,.14,.08)))
    o=join(P,'crab'); ao(o,16,.2); render('/tmp/crab.png',[o],300,40,30,10); export('krabbe',[o])
    reset(6); b=join([ball(.10,(0,0,0),'plain',2,(.62,.62,.60),(.8,2.4,.8)),ball(.055,(0,-.25,.05),'plain',2,(.68,.68,.66)),tube([(0,-.29,.045),(0,-.37,.03)],[.02,.004],'plain',5,(.55,.35,.05)),mk([(0,.18,.0),(-.09,.38,.01),(.09,.38,.01)],[(0,1,2)],'plain',None,(.35,.35,.35))],'body'); ws=[]
    for s in(-1,1): V=[(0,-.09,.02),(0,.10,.02),(s*.32,-.13,.05),(s*.32,.08,.05),(s*.72,.06,.0),(s*.70,.12,.0)]; ws.append(mk(V,[(0,1,3,2),(2,3,5,4)],'plain',None,[(.45,.46,.47)]*4+[(.05,.05,.05)]*2,name='wingL' if s>0 else 'wingR'))
    ws[0].name='wingL'; ws[1].name='wingR'; export('moewe',[b]+ws); render('/tmp/gull.png',[b]+ws,300,40,30,10)
    reset(7); f=join([ball(.12,(0,0,0),'plain',2,(.22,.27,.28),(.42,1.9,.85)),mk([(0,.2,0),(0,.36,.11),(0,.30,0),(0,.36,-.10)],[(0,1,2),(0,2,3)],'plain',None,(.14,.18,.18)),mk([(0,-.05,.09),(0,.08,.15),(0,.11,.07)],[(0,1,2)],'plain',None,(.14,.18,.18))],'fish'); tint(f,lambda p,q:q*(1.9 if p.z<-.02 else .8)); export('fisch',[f])
if __name__=='__main__':
    import sys; R=random
    for f in (sys.argv[1:] or ['human','boar','waran','snake','small']): globals()[f]()
