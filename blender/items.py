"""Gestrandet – Handmodelle (h_*), Bodengegenstaende (d_*) und Inventar-Icons.
python3 items.py            alles bauen + Kontaktblaetter
python3 items.py axt pilz   nur diese Icons (Kontaktblatt wird immer neu montiert)
python3 items.py models     nur Modelle"""
from bl import *
import sys, colorsys
from PIL import Image, ImageDraw
R=random; D=math.radians; sin,cos,pi=math.sin,math.cos,math.pi
ICO={}; os.makedirs('/tmp/items_work',exist_ok=True)
def ic(f): ICO[f.__name__.rstrip('_')]=f; return f
# ---------- Hilfen ----------
MATS['envglas']=(None,0,.05,1); MATS['lum']=(None,0,.6,1); MATS['wet']=(None,0,.28,1)
def specials():
    """Icon-Sondermaterialien (nur Render, nie Export)"""
    m=mat('envglas'); nt=m.node_tree; b=nt.nodes['Principled BSDF']; lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.10; mr.inputs[4].default_value=.85; nt.links.new(lw.outputs['Facing'],mr.inputs[0]); nt.links.new(mr.outputs[0],b.inputs['Alpha'])
    m=mat('lum'); nt=m.node_tree; b=nt.nodes['Principled BSDF']; nt.links.new(b.inputs['Base Color'].links[0].from_socket,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.55
def S(o,k):
    for d in o.data.uv_layers['UVMap'].data: d.uv=(d.uv[0]*k,d.uv[1]*k)
    return o
def fixn(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def blade(out,c,t,ins=.6,m='rock',col=(1,1,1),ecol=(1.4,1.4,1.4),rough=0,smooth=False,uv=5):
    """Klinge in der YZ-Ebene: scharfer Umriss out [(y,z)], verdickt um 2t zur Mitte c hin."""
    n=len(out); V=[(R.uniform(-1,1)*rough*.5,y,z) for y,z in out]; C=[ecol]*n
    for s in(-1,1):
        for y,z in out: k=ins+R.uniform(-1,1)*rough*6; V.append((s*t*(1+R.uniform(-1,1)*rough*25),c[0]+(y-c[0])*k,c[1]+(z-c[1])*k)); q=1+R.uniform(-1,1)*rough*18; C.append(tuple(a*q for a in col))
    F=[]
    for b in(n,2*n): F+=[(i,(i+1)%n,b+(i+1)%n,b+i) for i in range(n)]+[tuple(range(b,b+n))]
    return S(fixn(mk(V,F,m,None,C,smooth)),uv)
def wrap(c,r,n=4,t=.005,m='cloth',col=(.85,.7,.45),st=5,sd=3,pitch=1.7,ry=None,tilt=0):
    """Feine Wicklung um die Z-Achse"""
    P=[]; N=n*st
    for i in range(N+1): a=i/st*2*pi; P.append((c[0]+cos(a)*r,c[1]+sin(a)*(ry or r),c[2]+(i/N-.5)*n*t*pitch+sin(a)*tilt))
    return S(tube(P,t,m,sd,col),4)
def plate(out,rings,m='plain',smooth=True,uv=1):
    """Umriss out [(x,y)] als Koerper; rings=[(skala,z,farbe)..] von unten nach oben"""
    n=len(out); cx=sum(p[0] for p in out)/n; cy=sum(p[1] for p in out)/n; V=[];C=[];F=[]
    for s,z,c in rings:
        for x,y in out: V.append((cx+(x-cx)*s,cy+(y-cy)*s,z)); C.append(c)
    for j in range(len(rings)-1): F+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    F+=[tuple(range(n))[::-1],tuple(range((len(rings)-1)*n,len(rings)*n))]; return S(fixn(mk(V,F,m,None,C,smooth)),uv)
def loft(secs,m='plain',seg=12,col=(1,1,1),smooth=True,uv=1):
    """Ellipsenquerschnitte entlang X: (x,zc,ry,rz)"""
    V=[];F=[];n=len(secs)
    for x,z,ry,rz in secs: V+=[(x,cos(2*pi*k/seg)*ry,z+sin(2*pi*k/seg)*rz) for k in range(seg)]
    for i in range(n-1): F+=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for k in range(seg)]
    F+=[tuple(range(seg)),tuple(range((n-1)*seg,n*seg))]; return S(fixn(mk(V,F,m,None,col,smooth)),uv)
def torus(r,t,loc=(0,0,0),m='plain',col=(1,1,1),rot=(0,0,0),seg=28,sd=8,sc=(1,1,1)): 
    return xf(tube([(cos(2*pi*i/seg)*r,sin(2*pi*i/seg)*r,0) for i in range(seg+1)],t,m,sd,col,False),loc,rot,sc)
def strand(path,r,col=(1,1,1),tw=9,n=3,seg=6):
    """Gedrehtes Seil aus n Litzen"""
    P=[Vector(p) for p in path]; res=[]
    for k in range(n):
        Q=[]
        for i,p in enumerate(P):
            t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); N=t.cross(Vector((.05,.1,1))).normalized(); B=t.cross(N); a=2*pi*(k/n+i*tw/len(P)); Q.append(p+(N*cos(a)+B*sin(a))*r*.55)
        res.append(S(tube(Q,r*.56,'cloth',seg,col),2))
    return res
def noisy(o,amt,s=3,seed=0):
    for v in o.data.vertices: v.co+=v.normal*amt*noise.fractal(v.co*s+Vector((seed*5.1,seed,3)),1,2,4)
    o.data.update(); return o
def mott(o,amt=.3,s=4,seed=0): 
    return tint(o,lambda p,c:c*(1+amt*1.6*noise.fractal(p*s+Vector((seed*3.3,seed,1)),1,2,4)))
def aos(o,d=.12,st=.7): return ao(o,16,d,st,False)
def grade():
    """Nur Icons: untexturierte Farben vertiefen, sonst wirken sie unter AgX kreidig"""
    bpy.context.scene.view_settings.view_transform='AgX'; bpy.context.scene.view_settings.look='AgX - Medium High Contrast'
    for n,g,sa,va in(('plain',1.25,1.0,.74),('wet',1.25,.98,.62),('skin',1.4,.92,.55),('glass',1.3,1.0,.68),('lum',1.35,1.05,.85),('glow',1.25,1.05,1)):
        m=bpy.data.materials.get(n)
        if not m: continue
        nt=m.node_tree; b=nt.nodes['Principled BSDF']; l=b.inputs['Base Color'].links[0]; src=l.from_socket; G=nt.nodes.new('ShaderNodeGamma'); G.inputs[1].default_value=g; H=nt.nodes.new('ShaderNodeHueSaturation'); H.inputs['Saturation'].default_value=sa; H.inputs['Value'].default_value=va
        nt.links.new(src,G.inputs[0]); nt.links.new(G.outputs[0],H.inputs['Color']); nt.links.new(H.outputs[0],b.inputs['Base Color'])
        if n in('lum','glow'): nt.links.new(H.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.4 if n=='lum' else 1.0
        if n=='glow': nt.links.remove(b.inputs['Base Color'].links[0]); b.inputs['Base Color'].default_value=(0,0,0,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0
def shoot(name,objs,el=28,rz=0,tilt=0,sm=32,light=1.25,**k):
    """Einheitliche Icon-Aufnahme: Hauptlicht vorn rechts oben, kuehles Streiflicht hinten links; danach formatfuellend beschnitten."""
    grade(); bpy.context.view_layer.update()
    for o in objs:
        if tilt: xf(o,rot=(0,D(tilt),0))
        if rz: xf(o,rot=(0,0,D(rz)))
    icon(name,objs,az=0,el=el,samples=sm,light=light,sun=(48,0,38),**k)
    im=Image.open('/tmp/ic_%s.png'%name).convert('RGBA'); bb=im.getchannel('A').point(lambda a:255 if a>14 else 0).getbbox(); w,h=bb[2]-bb[0],bb[3]-bb[1]; s=int(max(w,h)*1.07)+1
    q=Image.new('RGBA',(s,s)); q.paste(im.crop(bb),((s-w)//2,(s-h)//2)); q.resize((112,112),Image.LANCZOS).save(ICON+name+'.webp',quality=88)
# ---------- Handmodelle ----------
def handle(z0,z1,r0,r1,bow=.012,n=6,seg=7,col=(1.15,1.05,.95)):
    P=[(R.uniform(-.002,.002),bow*sin(3.1*i/(n-1)*1.3),z0+(z1-z0)*i/(n-1)) for i in range(n)]
    return S(tube(P,[r0+(r1-r0)*i/(n-1) for i in range(n)],'wood',seg,[tuple(c*(.8 if i in(0,n-1) else 1) for c in col) for i in range(n)],jitter=.07),3)
def m_axt(z0=-.25):
    h=handle(z0,.50,.019,.016); zc=.415
    out=[(.075,zc-.025),(.08,zc+.02),(.03,zc+.043),(-.05,zc+.05),(-.11,zc+.075),(-.155,zc+.055),(-.172,zc),(-.158,zc-.055),(-.115,zc-.075),(-.05,zc-.045),(.03,zc-.04)]
    hd=blade(out,(-.045,zc),.026,.62,'rock',(1.0,1.02,1.05),(1.9,1.9,1.9),.0035)
    P=[h,hd,wrap((0,.004,zc+.056),.021,2,.006),wrap((0,.004,zc-.056),.022,3,.006)]
    for s in(-1,1): P.append(S(tube([(s*.021,.026,zc-.05),(s*.031,0,zc),(s*.021,-.024,zc+.05)],.006,'cloth',4,(.85,.7,.45)),4)); P.append(S(tube([(s*.021,-.024,zc-.05),(s*.033,0,zc),(s*.021,.026,zc+.05)],.006,'cloth',4,(.85,.7,.45)),4))
    return aos(join(P,'h_axt'))
def m_axt2(z0=-.27):
    h=handle(z0,.48,.018,.017,.02,7,8,(.95,.85,.75)); zc=.415
    out=[(.045,zc-.034),(.05,zc+.034),(0,zc+.038),(-.06,zc+.04),(-.115,zc+.075),(-.158,zc+.088),(-.175,zc+.03),(-.176,zc-.03),(-.16,zc-.095),(-.115,zc-.07),(-.06,zc-.036),(0,zc-.034)]
    hd=blade(out,(-.02,zc),.024,.72,'metal',(.20,.21,.22),(.30,.31,.32)); tint(hd,lambda p,c:np.array((.52,.54,.55)) if p.y<-.15 else c); mott(hd,.35,22)
    b=blade([(.052,zc-.032),(.052,zc+.032),(-.045,zc+.034),(-.045,zc-.032)],(0,zc),.029,.86,'rust',(.75,.75,.75),(.9,.9,.9),uv=6)
    P=[h,hd,b,wrap((0,.012,z0+.11),.021,5,.0055,col=(.45,.32,.22)),blade([(-.008,zc+.03),(.012,zc+.03),(.012,zc+.082),(-.008,zc+.082)],(.002,zc+.05),.006,.8,'metal',(.3,.3,.3),(.4,.4,.4))]
    return aos(join(P,'h_axt2'))
def m_hacke(z0=-.28):
    h=handle(z0,.50,.019,.018,.01,6,8,(1.05,.95,.85)); zc=.45; n=7; pth=[];rad=[];C=[]
    for i in range(n): t=i/(n-1)*2-1; pth.append((0,t*.27,zc+.03-.095*t*t)); rad.append(.024*(1-abs(t)**1.7)+.0035); C.append((.8,.8,.8) if abs(t)<.6 else (1.5,1.5,1.5))
    hd=S(tube(pth,rad,'rust',6,C,smooth=False),4); xf(hd,scale=(.8,1,1))
    tips=[S(tube([(0,s*.2,zc+.03-.095*.55),(0,s*.24,zc+.03-.095*.79),(0,s*.285,zc+.03-.095*1.11)],[.0135,.0105,.001],'metal',6,[(.35,.35,.35),(.55,.55,.56),(.8,.8,.8)],smooth=False),1) for s in(-1,1)]
    ey=box((.052,.07,.058),(0,0,zc+.024),'metal',(.13,.12,.115),bevel=.008)
    return aos(join([h,hd,ey,*tips,wrap((0,.004,zc-.025),.022,3,.006),box((.008,.03,.03),(0,0,zc+.062),'wood',(1.3,1.2,1),bevel=0)],'h_hacke'))
def m_speer(L=1.9,k=1,metal=False):
    a=L/2; n=9; tip=a-.22*k; P=[(sin(i*1.7)*.004*k,cos(i*1.3)*.005*k,-a+(tip+a)*i/(n-1)) for i in range(n)]
    sh=S(tube(P,[(.0145+.003*(i/(n-1)))*k for i in range(n)],'wood',7,[(1.2,1.08,.95)]*n,jitter=.06),3)
    if metal:
        z=tip-.02*k; out=[(.016*k,z-.02*k),(.02*k,z+.03*k),(.043*k,z+.075*k),(.03*k,z+.15*k),(0,z+.27*k),(-.03*k,z+.15*k),(-.043*k,z+.075*k),(-.02*k,z+.03*k),(-.016*k,z-.02*k)]
        b=blade(out,(0,z+.09*k),.009*k,.45,'metal',(.33,.34,.35),(.78,.8,.82)); mott(b,.3,20)
        q=[sh,b,wrap((0,0,tip-.045*k),.021*k,3,.008*k,col=(.7,.55,.35)),wrap((0,0,0),.0185*k,3,.006*k,col=(.4,.28,.2))]
    else:
        t=S(tube([(P[-1][0],P[-1][1],tip),(0,0,tip+.07*k),(0,0,tip+.15*k),(0,0,a)],[.0175*k,.0165*k,.011*k,.0008],'wood',7,[(1.3,1.15,1),(2.0,1.7,1.3),(1.7,1.4,1.05),(.5,.42,.35)],smooth=False),3)
        q=[sh,t,wrap((0,0,tip-.03*k),.0195*k,3,.006*k),wrap((0,0,0),.0185*k,3,.006*k,col=(.6,.45,.3))]
        if k>1: q.append(S(tube([(0,-.018*k,tip-.05*k),(.01*k,-.035*k,tip-.09*k),(0,-.03*k,tip-.15*k)],.005*k,'cloth',4,(.85,.7,.45)),4))
    return aos(join(q,'h_speer2' if metal else 'h_speer'))
def m_messer():
    out=[(.014,.055),(.015,.12),(.013,.18),(.004,.222),(-.008,.24),(-.018,.205),(-.023,.16),(-.022,.10),(-.017,.055)]
    b=blade(out,(.002,.12),.0032,.62,'metal',(.36,.37,.38),(.45,.46,.47),uv=1); tint(b,lambda p,c:np.array((.85,.87,.88)) if p.y<-.012 else c); mott(b,.25,40)
    g=S(loft([(-.062,0,.013,.010),(-.055,0,.018,.0125),(-.02,0,.0155,.0115),(.02,0,.017,.012),(.048,0,.0145,.011)],'wood',8,(.75,.6,.5)),6); xf(g,rot=(0,D(-90),0)); xf(g,rot=(0,0,0))
    gd=box((.017,.062,.010),(0,-.003,.053),'metal',(.30,.24,.13),bevel=.003)
    return aos(join([b,g,gd,wrap((0,0,.0),.0135,6,.0046,col=(.5,.34,.22),st=5,ry=.0172,pitch=1.75)],'h_messer'),.05,.6)
def m_fackel(z0=-.14):
    h=handle(z0,.42,.016,.019,.008,5,7,(1.0,.88,.75)); n=6
    hd=S(tube([(0,.004,.355),(0,.004,.375),(0,.004,.45),(0,.004,.515),(0,.004,.54)],[.022,.037,.044,.036,.014],'cloth',8,[(.6,.5,.4),(.55,.44,.34),(.34,.27,.21),(.16,.13,.11),(.10,.09,.08)],jitter=.1),4)
    w=[wrap((0,.004,.45),.041,4,.010,col=(.42,.33,.25),st=6,pitch=3.1,tilt=.012),wrap((0,.004,.355),.023,2,.0065)]
    return aos(join([h,hd,*w],'h_fackel'))
def m_leder(s=1,sub=1):
    n=40*sub; out=[]
    for i in range(n):
        a=2*pi*i/n; leg=sum(math.exp(-((a-b+pi)%(2*pi)-pi)**2/.028) for b in(.72,2.42,3.95,5.47)); nk=math.exp(-((a-pi/2+pi)%(2*pi)-pi)**2/.05); r=.42+.20*leg+.13*nk+.018*sin(a*11)+.012*sin(a*23+1); out.append((cos(a)*r*1.0*s,sin(a)*r*.92*s))
    th=.02*s; o=plate(out,[(.97,0,(.30,.17,.09)),(1,th*.6,(.40,.24,.13)),(.93,th,(.36,.18,.085)),(.62,th*1.5,(.29,.135,.06)),(.28,th*1.7,(.25,.11,.05))],'skin',True,1.6)
    for v in o.data.vertices: v.co.z+=.035*s*(noise.noise(v.co/s*3.2+Vector((3,1,0)))+.6*(v.co.length/s/.6)**3)
    o.data.update(); return o
def steak(raw=True,s=1,n=26,m='wet'):
    """Fleischstueck mit Fettrand und Knochen, liegt in XY"""
    out=[]
    for i in range(n): a=2*pi*i/n; r=.44+.07*sin(2*a+.6)+.045*sin(3*a+1)-.05*math.exp(-((a-4.3)/.4)**2); out.append((cos(a)*r*1.12*s,sin(a)*r*.86*s))
    fat,dk=((.52,.36,.24),(.20,.016,.014)) if raw else ((.42,.21,.08),(.20,.075,.03)); lt=(.28,.028,.022) if raw else (.27,.11,.045); h=.17*s
    o=plate(out,[(.93,0,dk),(1,h*.3,lt),(1,h*.7,fat),(.96,h*.96,fat),(.935,h*1.02,fat),(.89,h*1.0,dk),(.5,h*1.06,lt),(.2,h*1.06,dk)],m,True)
    P=[o]; b=(.58,.48,.34) if raw else (.62,.50,.34)
    P.append(xf(cyl(.085*s,.02*s,(0,0,0),'plain',10,b),(-.18*s,.08*s,h*1.0))); P.append(xf(cyl(.04*s,.024*s,(0,0,0),'plain',8,(.34,.06,.05) if raw else (.12,.05,.03)),(-.18*s,.08*s,h*1.0)))
    if raw:
        for q in([(-.02,.22),(.07,.17),(.15,.18),(.25,.12),(.33,.03)],[(-.12,-.20),(-.02,-.15),(.05,-.16),(.12,-.09),(.13,-.02)],[(.22,-.2),(.27,-.12),(.27,-.05)]): P.append(tube([(x*s,y*s,h*1.03) for x,y in q],[(.013-.010*i/(len(q)-1))*s for i in range(len(q))],m,4,(.46,.22,.16)))
    return P
def d_fleisch():
    P=steak(True,.36,20,'plain'); o=join(P,'d_fleisch'); tint(o,lambda p,c:c*.62); xf(o,rot=(D(3),0,0),loc=(0,0,.004)); return ao(o,20,.2,.6)
MODELS=dict(h_axt=m_axt,h_axt2=m_axt2,h_hacke=m_hacke,h_speer=m_speer,h_speer2=lambda:m_speer(metal=True),h_messer=m_messer,h_fackel=m_fackel,d_fleisch=d_fleisch,d_leder=lambda:tint(ao(m_leder(.62),20,.2,.5),lambda p,c:c*np.array((.55,.52,.50))))
def models():
    ims=[]
    for i,(n,f) in enumerate(MODELS.items()):
        reset(i+1); o=f(); o.name=n; o.data.name=n; export(n,[o]); c=[v.co for v in o.data.vertices]; print('   ',n,[round(min(p[k] for p in c),3) for k in range(3)],[round(max(p[k] for p in c),3) for k in range(3)])
        if n.startswith('h_sp'): xf(o,rot=(D(45),0,0))
        render('/tmp/items_work/m_%s.png'%n,[o],420,az=-68 if n[0]=='h' else 20,el=12 if n[0]=='h' else 42,samples=16,sun=(50,0,-30)); ims.append((n,'/tmp/items_work/m_%s.png'%n))
    w=Image.new('RGB',(5*330,2*345),(60,66,63)); d=ImageDraw.Draw(w)
    for i,(n,p) in enumerate(ims): w.paste(Image.open(p).convert('RGB').resize((330,330)),(i%5*330,i//5*345)); d.text((i%5*330+6,i//5*345+331),n,fill=(230,230,220))
    w.save('/tmp/items_work/items_models.png')
# ---------- Icons ----------
def tool(name,o,ang=45,yaw=12,**k): xf(o,rot=(D(ang),0,0)); xf(o,rot=(0,0,D(90-yaw))); shoot(name,[o],el=8,**k)
@ic
def axt(n): tool(n,xf(m_axt(-.02),scale=(1.5,1.35,1.15)),light=1.7)
@ic
def axt2(n): tool(n,xf(m_axt2(-.06),scale=(1.5,1.4,1.15)),light=1.7)
@ic
def hacke(n): tool(n,xf(m_hacke(-.02),scale=(1.7,1.15,1.35)),light=1.8)
@ic
def speer(n): tool(n,m_speer(1.25,3.0),yaw=5,light=1.8)
@ic
def speer2(n): tool(n,m_speer(1.25,2.8,True),yaw=20,light=1.7)
@ic
def messer(n): tool(n,m_messer(),yaw=18,light=1.6)
def flame(p,h,r):
    P=[]
    for (dx,dy,hh,rr,c0,c1,ph) in((0,.02,1,1,(1,.28,.03),(.75,.06,.005),0),(-.62*r,0,.66,.55,(1,.25,.02),(.7,.06,.005),2),(.6*r,0,.74,.55,(1,.25,.02),(.7,.06,.005),4),(.05*r,-r*1.05,.62,.62,(1,.62,.12),(1,.30,.02),1),(0,-r*1.6,.34,.4,(1,.92,.6),(1,.72,.2),3)):
        n=9; H=h*hh; pts=[(p[0]+dx+sin(ph+i*.75)*r*.22*i/n,p[1]+dy,p[2]+H*i/(n-1)) for i in range(n)]; rad=[r*rr*max(.02,(sin(pi*min(1,(i/(n-1))**.62*.93+.07)))**1.15) for i in range(n)]
        P.append(tube(pts,rad,'glow',12,[tuple(a+(b-a)*(i/(n-1))**1.3 for a,b in zip(c0,c1)) for i in range(n)]))
    return P
@ic
def fackel(n):
    o=m_fackel(.04); xf(o,scale=(1.5,1.5,1)); xf(o,rot=(0,D(28),0)); shoot(n,[o]+flame((sin(D(28))*.44,-.0,cos(D(28))*.44-.03),.40,.12),el=6,light=1.7)
def scheit(L,r,a0,a1,rot,loc):
    seg=7; A=[a0+(a1-a0)*i/seg for i in range(seg+1)]; pr=[(cos(a)*r*(1+R.uniform(-.04,.04)),sin(a)*r*(1+R.uniform(-.04,.04))) for a in A]; V=[(x,y,z) for x in(-L/2,L/2) for y,z in pr]; m=seg+1
    b=S(mk(V,[(i,i+1,m+i+1,m+i) for i in range(seg)],'bark',None,(1.75,1.6,1.4),True),2.2); xf(b,scale=(1,1,1))
    core=[(-.0,.0)]+pr; V=[(x,y*.985,z*.985) for x in(-L/2-.012,L/2+.012) for y,z in core]; k=len(core); C=[(2.6,2.1,1.5)]*len(V)
    F=[(0,1,k+1,k),(k-1,0,k,2*k-1)]; w=S(fixn(mk(V,F,'wood',None,(2.3,1.95,1.5),False)),.9); F2=[tuple(range(k)),tuple(range(k,2*k))]; e=S(mk(V,F2,'wood',None,(2.9,2.4,1.75),False),1.3)
    rg=[mk([(x+(.004 if x>0 else -.004),cos(a)*r*q+0,sin(a)*r*q) for x in(L/2+.012,) for q in(f,f+.05) for a in A],[(i,i+1,m+i+1,m+i) for i in range(seg)],'plain',None,(.22,.13,.07)) for f in(.35,.6,.8)]
    return [xf(o,loc,rot) for o in (b,w,e,*rg)]
@ic
def holz(n):
    P=scheit(1.05,.27,D(20),D(200),(D(-8),0,0),(0,-.24,.17))+scheit(1.0,.27,D(0),D(170),(D(4),0,D(5)),(.02,.27,.13))+scheit(1.05,.27,D(30),D(170),(D(8),0,D(-9)),(.03,0,.36))
    shoot(n,[aos(join(P,'h'),.3,.6)],el=26,rz=-52,light=1.7)
@ic
def stein(n):
    a=rock(.5,(0,0,.32),5,(1.15,.95,.8),4,11,(1.7,1.72,1.75)); b=rock(.2,(.48,-.42,.12),9,(1.1,1,.8),3,8,(1.5,1.5,1.55)); c=rock(.13,(-.42,-.5,.08),4,(1.2,1,.8),3,8,(1.6,1.6,1.6)); [S(o,1.6) for o in(a,b,c)]
    shoot(n,[ao(join([a,b,c],'s'),20,.5,.7)],el=24)
@ic
def faser(n):
    P=[]
    for i in range(110):
        a=R.random()*6.28; q=math.sqrt(R.random()); L=R.uniform(.52,.66); L2=R.uniform(.5,.62); sp=.21*q; bd=R.uniform(-.05,.05); f=R.uniform(.6,1.25); g=R.random(); c=tuple(f*(x+(y-x)*g) for x,y in zip((.30,.40,.11),(.55,.46,.18)))
        pt=lambda z,s:(cos(a)*s+bd*z*z*4,sin(a)*s,z); P.append(tube([pt(-L2,sp*1.05),pt(-.3,sp*.72),pt(-.05,.105*q),pt(.05,.105*q),pt(.3,sp*.85),pt(L,sp*1.7)],[.008,.012,.013,.013,.012,.004],'plain',4,[tuple(x*k for x in c) for k in(.7,.9,.7,.7,1,1.15)]))
    P+=[wrap((0,0,0),.118,4,.02,col=(.75,.52,.3),st=16,sd=6,pitch=1.8)]
    shoot(n,[join(P,'f')],el=10,tilt=40,light=1.4)
@ic
def palmzweig(n):
    o=card('frond',lambda u,v:((u-.5)*.62*(1+.0*v)-.20*sin(v*2.6),-.05*abs(u-.5),v*1.5),4,12,(2.3,2.35,1.9)); st=tube([(0,.01,-.16),(-.01,.01,.02),(-.14,.005,.45),(-.2,.0,.95)],[.03,.022,.014,.006],'plain',6,(.34,.30,.11))
    shoot(n,[o,st],el=5,tilt=52,light=1.7)
@ic
def ton(n):
    c=(.40,.17,.085); P=[ball(.42,(0,.05,.29),'wet',4,c,(1.15,1,.78),noise_amt=.20,nscale=1.3,seed=2),ball(.22,(.42,-.34,.15),'wet',4,c,(1.1,1,.8),noise_amt=.22,nscale=1.5,seed=5),ball(.17,(-.36,-.38,.12),'wet',3,c,(1.1,1,.8),noise_amt=.2,nscale=1.5,seed=8)]
    o=join(P,'t')
    for d in((.12,-.42,.42),(-.12,-.40,.40),(.33,-.22,.44)): # Fingerabdruecke
        for v in o.data.vertices: k=(v.co-Vector(d)).length/.13; v.co+=Vector((0,.07,-.045))*math.exp(-k*k*1.4)
    o.data.update(); mott(o,.25,3); shoot(n,[ao(o,20,.4,.6)],el=24)
@ic
def metall(n):
    sh=sheet(lambda u,v:((u-.5)*1.05+.05*sin(v*3),(v-.5)*.8,.16+.30*(u-.35)**2*2.2+.05*sin(v*5+u*3)+(.18*max(0,v-.72)/.28)),14,10,'alu',(1.25,1.25,1.25),.5,.4); 
    P=[sh]; so=sh.modifiers.new('s','SOLIDIFY'); so.thickness=.03; bpy.context.view_layer.objects.active=sh; bpy.ops.object.modifier_apply(modifier='s')
    P+=[ball(.026,((k-3.5)*.13,-.34,.19+.3*((k-3.5)*.124+.15)**2*2.2),'metal',2,(.6,.6,.6)) for k in range(8)]
    pp=lathe([(.075,-.5),(.105,-.5),(.105,.5),(.075,.5),(.075,-.5)],'rust',18,(1.3,1.3,1.3)); xf(pp,rot=(0,D(90),0)); xf(pp,(.05,-.40,.42),(0,D(-14),D(22))); P.append(S(pp,1))
    # Zahnrad
    N=9; out=[]
    for i in range(N*4): a=2*pi*i/(N*4); r=.27 if i%4 in(0,1) else .205; out.append((cos(a)*r,sin(a)*r))
    g=plate(out,[(1,0,(.35,.34,.33)),(1,.09,(.5,.49,.47)),(.6,.09,(.22,.15,.10)),(.58,.05,(.2,.12,.08))],'metal',False); g2=cyl(.075,.125,(0,0,0),'metal',12,(.05,.045,.04)); 
    for o in(g,g2): xf(o,(-.33,-.36,.40),(D(48),D(-12),0)); P.append(o)
    shoot(n,P,el=30,rz=-8,light=1.4)
@ic
def stoff(n):
    P=[]; col=(.95,1.15,1.35)
    for j in range(4):
        z=.05+.115*j; w=1.0-.02*j; d=.74-.02*j+R.uniform(-.015,.015); r=.054
        prof=[(-d/2,z-r)]+[(d/2,z-r)]+[(d/2+r*cos(a)*.9,z+r*sin(a)) for a in(-1,-.5,0,.5,1)]+[(d/2,z+r),(-d/2,z+r)]+[(-d/2-r*cos(a)*.9,z+r*sin(a)) for a in(1,.5,0,-.5,-1)]
        nx=14; V=[((i/nx-.5)*w,y,zz) for i in range(nx+1) for y,zz in prof]; k=len(prof); F=[(i*k+a,i*k+(a+1)%k,(i+1)*k+(a+1)%k,(i+1)*k+a) for i in range(nx) for a in range(k)]+[tuple(range(k)),tuple(range(nx*k,nx*k+k))]
        C=[tuple(c*(1.0+.05*j) for c in col)]*len(V); o=S(fixn(mk(V,F,'cloth',None,C)),1.5)
        for v in o.data.vertices: v.co.z+=.016*noise.noise(v.co*4+Vector((0,0,0)))*(j+1)*.7+.02*abs(v.co.x)*2*-(j*.3); v.co.y+=.012*sin(v.co.x*7+j)
        o.data.update(); P.append(o)
    # Streifen am Rand
    fl=sheet(lambda u,v:((u-.5)*.92,-.50+.0*u,0),1,1); bpy.data.objects.remove(fl); o=join(P,'c'); tint(o,lambda p,c:c*np.array((1.25,.55,.42)) if .27<abs(p.x)<.36 else c); shoot(n,[ao(o,20,.12,.8)],el=33,rz=-34,light=1.4)
@ic
def leder(n):
    o=m_leder(1,3); mott(o,.5,2.6,3); tint(o,lambda p,c:c*np.array((1.75,1.6,1.5))); shoot(n,[o],el=66,rz=14,light=1.3)
@ic
def seil(n):
    P=[]; path=[]; N=260; T=4.2
    for i in range(N): t=i/N*T; a=t*2*pi; r=.40+.035*sin(t*2.4+1); path.append((cos(a)*r,sin(a)*r,.07+.085*t+.012*sin(a*2)))
    P+=strand(path,.062,(1.75,1.4,.95),58); r0=path[-1]
    P+=strand([(.40+.03*sin(i*.2),-.02-i*.018,.40-.36*min(1,(i/14))**1.5+.0) for i in range(34)],.058,(1.75,1.4,.95),8)
    for a in(2.2,): 
        c=Vector((cos(a)*.41,sin(a)*.41,.24)); d=Vector((cos(a),sin(a),0)); P+=[S(tube([c+d*cos(q/10*2*pi)*.12+Vector((-d.y,d.x,0))*(k*.055)+Vector((0,0,sin(q/10*2*pi)*.27)) for q in range(11)],.032,'cloth',6,(1.2,.9,.6)),2) for k in(-1,0,1)]
    shoot(n,[ao(join(P,'r'),14,.2,.75)],el=42,rz=-15,light=1.3)
@ic
def kohle(n):
    P=[]; 
    for i,(x,y,z,r) in enumerate([(-.3,0,.22,.33),(.28,.05,.22,.32),(0,-.36,.17,.25),(.02,.05,.55,.29),(.46,-.33,.11,.16),(-.45,-.34,.10,.15)]):
        o=rock(r,(x,y,z),i*5+2,(1.1,1,.95),3,14,(.085,.088,.095),(R.random()*3,R.random()*3,0),'wet'); o=decimate(o,.16); 
        for p in o.data.polygons: p.use_smooth=False
        P.append(o)
    o=join(P,'k'); shoot(n,[ao(o,16,.3,.6)],el=24,light=2.4)
@ic
def draht(n):
    wd=(1.9,1.6,1.25); P=[]
    for z in(-.36,.30): P.append(S(lathe([(0.001,z),(.42,z),(.43,z+.03),(.42,z+.06),(.001,z+.06)],'wood',32,wd),2)); 
    P.append(lathe([(.10,.361),(.10,.38),(.05,.38),(.04,.33)],'plain',16,(.03,.025,.02)))
    for l in range(13): P.append(torus(.315+.012*(l%2),.026,(0,0,-.275+l*.0465),'metal',(.92,.36,.15),(R.uniform(-.02,.02),R.uniform(-.02,.02),0),36,7))
    P.append(tube([(.32,-.08,-.1),(.40,-.22,-.16),(.50,-.34,-.30),(.62,-.38,-.36),(.72,-.28,-.36),(.70,-.14,-.36)],.022,'metal',7,(.92,.36,.15)))
    shoot(n,P,el=24,tilt=-16,light=1.35)
@ic
def roehre(n):
    specials(); P=[lathe([(.001,.0),(.22,0),(.23,.02),(.23,.26),(.21,.30),(.001,.30)],'wet',28,(.10,.045,.03)),torus(.232,.014,(0,0,.06),'metal',(.5,.42,.25)),torus(.225,.014,(0,0,.27),'metal',(.5,.42,.25))]
    P+=[tube([(cos(k*pi/4)*.15,sin(k*pi/4)*.15,-.14),(cos(k*pi/4)*.15,sin(k*pi/4)*.15,.02)],.018,'metal',8,(.75,.68,.5)) for k in range(8)]
    P+=[lathe([(.16,.40),(.27,.52),(.29,.7),(.285,.95),(.22,1.12),(.08,1.21),(.035,1.28),(.001,1.30)],'envglas',32,(.75,.9,.95))]; P[-1].data.vertices[0].co.x+=0
    P+=[lathe([(.20,.30),(.17,.42),(.24,.52)],'envglas',28,(.75,.9,.95))]
    for x in(-.12,.12): P.append(box((.05,.17,.42),(x,0,.76),'metal',(.32,.33,.35),bevel=.01))
    for z in(.53,.99): P.append(cyl(.19,.018,(0,0,z),'plain',20,(.55,.53,.48)))
    P.append(torus(.10,.018,(0,0,1.06),'metal',(.4,.4,.4))); P+=[tube([(x,0,.33),(x,0,1.0)],.012,'metal',6,(.6,.6,.6)) for x in(-.17,.17)]
    P+=[tube([(s*.045,-.03,.54),(s*.045,-.03,.92),(0,-.03,.98)],.024,'glow',8,(1,.32,.04)) for s in(-1,1)]
    shoot(n,P,el=12,tilt=22,light=1.35)
@ic
def batterie(n):
    b=box((1.0,.56,.62),(0,0,.33),'wet',(.075,.085,.075),bevel=.03); lid=box((1.04,.60,.11),(0,0,.68),'wet',(.11,.12,.105),bevel=.025); P=[b,lid]
    P+=[box((.03,.02,.5),(x,-.285,.33),'wet',(.10,.11,.10),bevel=.008) for x in(-.46,-.40,.40,.46)]
    P+=[box((.60,.012,.30),(0,-.284,.34),'plain',(.62,.47,.20),bevel=.004),box((.60,.014,.07),(0,-.286,.44),'plain',(.38,.07,.04),bevel=.002)]
    P+=[xf(box((a,.012,c),(0,0,0),'plain',(.06,.05,.045),bevel=.001),(x,-.293,.31)) for x,a,c in((-.19,.10,.028),(-.19,.028,.10),(.19,.10,.028))]
    P+=[cyl(.05,.035,(x,.13,.73),'wet',10,(.03,.03,.03)) for x in(-.2,0,.2)]
    for x,c in((-.36,(.50,.05,.035)),(.36,(.10,.105,.12))):
        P+=[cyl(.075,.13,(x,-.06,.73),'metal',14,(.62,.60,.55)),box((.22,.19,.085),(x,-.06,.82),'wet',c,bevel=.02),cyl(.035,.07,(x,-.06,.85),'metal',6,(.7,.65,.5))]; s=-1 if x<0 else 1
        P.append(tube([(x,.02,.82),(x+s*.02,.16,.94),(x+s*.12,.24,.92),(x+s*.22,.2,.66),(x+s*.24,.1,.36),(x+s*.2,-.05,.1)],.04,'wet',8,c))
    P+=[ball(.05,(-.27,-.05,.76),'plain',2,(.35,.55,.45),(1.2,1.4,.5),noise_amt=.3)]
    o=join(P,'b'); mott(o,.35,5); shoot(n,[ao(o,16,.25,.5)],el=26,rz=-26,light=1.75)
@ic
def segel(n):
    L=1.45; c=(1.55,1.5,1.35)
    def f(u,v): a=u*2*pi*3.6; r=.045+.052*u*3.6; x=(v-.5)*L*(1+.03*sin(a*.5)); r*=1+.05*sin(v*9+a)-.16*(math.exp(-((v-.25)/.05)**2)+math.exp(-((v-.75)/.05)**2)); return (x,cos(a)*r,sin(a)*r)
    o=S(sheet(f,90,40,'cloth',c,3,1.4),1); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.018; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s')
    P=[o]; 
    for x in(-.25*L,.25*L):
        for k in(-1,0,1): P.append(S(torus(.205,.02,(x+k*.036,0,0),'cloth',(.75,.45,.25),(0,D(90),0)),3))
        P+=[ball(.045,(x,-.20,.07),'cloth',2,(.75,.45,.25))]+[S(tube([(x,-.21,.06),(x+s*.05,-.27,-.03),(x+s*.09,-.25,-.17)],.018,'cloth',6,(.75,.45,.25)),3) for s in(-1,1)]
    P+=[xf(torus(.03,.012,(0,0,0),'metal',(.8,.6,.25),seg=14),(x,-.235,-.07),(D(75),0,0)) for x in(-.1,.12)]
    shoot(n,[ao(join(P,'s'),16,.15,.7)],el=20,rz=-28,tilt=-26,light=1.3)
def leaf(L,W,loc,rot,c=(.16,.27,.06),bend=.25,m='wet'):
    n=7; o=sheet(lambda u,v:((u-.5)*2*W*.5*(sin(pi*min(1,v**.75))**.9+.02),L*v,-bend*v*v*L+.22*abs(u-.5)*W),4,n,m,[tuple(q*(1.25 if (i%5)==2 else 1-.15*((i//5)%2)) for q in c) for i in range(5*(n+1))]); return xf(o,loc,rot)
@ic
def beere(n):
    P=[]; pts=[(-.27,-.1,.0),(.0,-.2,-.05),(.27,-.08,.02),(-.14,-.16,.24),(.15,-.16,.25),(-.13,-.17,-.27),(.14,-.15,-.27),(0,.1,.1),(.0,-.1,-.47),(0,0,.42)]
    for i,(x,y,z) in enumerate(pts): c=[(.42,.025,.07),(.30,.02,.10),(.50,.04,.06)][i%3]; P+=[ball(.165,(x,y,z),'glass',3,c),ball(.03,(x+.02,y-.155,z-.05),'plain',1,(.07,.02,.03),(1,.5,1))]
    P+=[tube([(0,0,.3),(.02,.03,.6),(.12,.05,.82)],[.03,.025,.03],'plain',6,(.24,.16,.07)),leaf(.62,.38,(0,.0,.58),(D(25),D(0),D(-75)),(.17,.30,.07)),leaf(.56,.36,(0,.0,.58),(D(15),0,D(80)),(.20,.33,.08)),leaf(.4,.27,(.05,.02,.66),(D(50),0,D(195)),(.15,.26,.06))]
    shoot(n,P,el=14,light=1.3)
@ic
def kokos(n):
    w=ball(.42,(-.24,.22,.42),'bark',4,(2.0,1.55,1.15),(1,1,1.08),noise_amt=.03); S(w,2.4); P=[w]
    P+=[ball(.05,(-.24+dx,-.185+dy,.52+dz),'plain',2,(.05,.028,.015),(1,.5,1)) for dx,dy,dz in((-.08,.0,.06),(.08,.0,.06),(0,-.01,-.05))]
    n_=12; prof=[(.40*sin(pi/2*i/n_)+.001,.40-.40*cos(pi/2*i/n_)) for i in range(n_+1)]; sh=S(lathe(prof+[(.385,.41),(.365,.405)],'bark',32,(1.9,1.45,1.05)),3)
    fl=lathe([(.37,.408),(.355,.41),(.30,.405)]+[(.30*cos(pi/2*i/8)+.001,.40-.27*sin(pi/2*i/8)) for i in range(1,9)],'wet',32,(.92,.90,.82)); wt=lathe([(.001,.20),(.2245,.20)],'glass',28,(.62,.68,.66))
    for o in(sh,fl,wt): xf(fixn(o) if o is sh else o,(0,0,-.2)); xf(o,(.30,-.30,.27),(D(42),D(14),0)); P.append(o)
    shoot(n,P,el=22,light=1.3)
@ic
def banane(n):
    P=[]
    for k in range(4):
        t=k/3; A=D(-38+26*k); n_=14; pts=[];C=[];rad=[]
        for i in range(n_): s=i/(n_-1); a=-.15+1.75*s; q=.62; x=q*(1-cos(a)); z=-q*sin(a); pts.append((x*cos(A)*1.0+.06*(k-1.5)*s,-.10*k*0-(.36*(k-1.5)/1.5)*s*.55,z)); rad.append(.092*max(.12,min(1,s*5+.3,(1-s)*5+.18))); C.append((.16,.10,.04) if s>.94 else (.42,.40,.08) if s<.12 else (.85,.55,.055))
        o=tube(pts,rad,'wet',6,C,smooth=True); P.append(xf(o,rot=(0,D(24-15*k),0)))
    P+=[tube([(-.03,0,-.04),(-.02,0,.08),(-.05,.0,.20)],[.13,.075,.06],'wet',8,[(.38,.33,.08),(.32,.26,.07),(.12,.08,.04)])]
    o=join(P,'b'); mott(o,.18,9); shoot(n,[o],el=8,tilt=30,light=1.25)
@ic
def pilz(n):
    specials(); P=[]
    for x,y,h,r,t in((0,.05,.78,.36,.05),(-.36,-.10,.42,.23,-.22),(.36,-.14,.50,.25,.2),(.12,-.32,.20,.13,.05)):
        top=(x+t*h,y,h); P.append(tube([(x,y,0),(x+t*h*.25,y,h*.4),top],[r*.27,r*.18,r*.17],'lum',10,[(.18,.30,.24),(.36,.55,.42),(.40,.75,.55)]))
        n_=8; prof=[(r*sin(pi/2*i/n_)+.001,h+r*.78*cos(pi/2*i/n_)) for i in range(n_+1)]; cap=lathe(prof+[(r*.97,h-.05*r),(r*.82,h+.03*r),(r*.15,h+.12*r)],'lum',28,[(1,1,1)]*0 or (.33,.72,.47),(t*h,0,0)); 
        xf(cap,(x,y,0)); tint(cap,lambda p,c,h=h,r=r:c*(1.25-.62*max(0,min(1,(p.z-h)/(r*.78))))) ; P.append(xf(cap))
        P+=[ball(r*.09,(x+t*h+r*.62*cos(a)*q,y+r*.62*sin(a)*q,h+r*.78*math.sqrt(max(0,1-(.62*q)**2))-.005),'glow',2,(.42,1,.68),(1,1,.5)) for a,q in((-1.9,.75),(-1.0,1),(-2.6,1.1),(-.3,.8),(-1.5,1.35))]
    P.append(rock(.42,(0,-.05,-.03),4,(1.35,.9,.28),3,6,(1.1,1.25,1.1)))
    shoot(n,P,el=12,light=.75)
def fish(ck=False):
    x=[-.62,-.58,-.48,-.33,-.12,.1,.3,.45,.56,.62]; rz=[.02,.07,.14,.20,.235,.215,.155,.10,.065,.055]; ry=[.015,.045,.08,.105,.115,.10,.07,.045,.028,.02]; B=loft([(a,0,b,c) for a,b,c in zip(x,ry,rz)],'scales',20,(1,1,1),uv=1.7 if 1 else 1)
    if ck: f=lambda p,c:np.array((.62,.27,.075))*(1.15+.6*p.z/.2*-.4)*(.25 if (abs(((p.x+.8*p.z)%.2)-.1)<.022 and abs(p.x)<.42) else 1)
    else: f=lambda p,c:(np.array((.20,.33,.40)) if p.z>.09 else np.array((.55,.72,.78)) if p.z>-.02 else np.array((1.25,1.25,1.15)))*(1.45)
    fc=(.33,.13,.04) if ck else (.30,.42,.46); P=[]
    bm=bmesh.new(); bm.from_mesh(B.data); bmesh.ops.subdivide_edges(bm,edges=bm.edges,cuts=2 if ck else 1,use_grid_fill=True); bm.to_mesh(B.data); bm.free(); tint(B,f); P.append(B)
    def fin(out): # XZ
        n=len(out); V=[(a,-.008,b) for a,b in out]+[(a,.008,b) for a,b in out]; return fixn(mk(V,[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],'wet',None,fc,False))
    P+=[fin([(.57,.04),(.72,.16),(.88,.25),(.80,.05),(.79,-.03),(.87,-.23),(.71,-.14),(.57,-.04)]),fin([(-.22,.20),(-.10,.36),(.05,.31),(.18,.27),(.26,.16)]),fin([(.05,-.20),(.12,-.31),(.22,-.25),(.28,-.15)])]
    P.append(xf(fin([(0,0),(.17,.05),(.22,-.02),(.17,-.09),(.02,-.05)]),(-.24,-.118,-.05),(D(0),D(20),D(-12))))
    P+=[ball(.042,(-.44,-.083,.045),'wet',3,(.75,.62,.30) if not ck else (.75,.70,.6),(1,.5,1)),ball(.024,(-.443,-.103,.045),'glass',2,(.01,.01,.01),(1,.5,1)),tube([(-.33,-.10,.14),(-.29,-.112,.04),(-.32,-.105,-.10)],.007,'plain',5,(.10,.05,.03) if ck else (.12,.15,.16)),tube([(-.625,-.014,-.012),(-.55,-.055,-.03)],.007,'plain',5,(.06,.04,.04))]
    return P
@ic
def fischRoh(n): shoot(n,fish(),el=8,rz=8,tilt=18,light=1.35)
@ic
def fischGeb(n):
    P=fish(True); P+=[S(tube([(-1.0,0,0),(-.6,0,0)],[.022,.028],'wood',8,(1.9,1.6,1.2)),3),S(tube([(.58,0,0),(1.06,0,0)],.028,'wood',8,(1.9,1.6,1.2)),3),S(tube([(-1.12,0,0),(-1.0,0,0)],[.002,.022],'wood',8,(1.2,1,.8)),3)]
    for o in P: xf(o,rot=(0,D(0),0))
    shoot(n,P,el=8,rz=8,tilt=-40,light=1.35)
def crab(c,c2,cl):
    P=[]; b=ball(.40,(0,0,.22),'wet',4,c,(1.25,.85,.5)); 
    for v in b.data.vertices:
        a=math.atan2(v.co.y,v.co.x); v.co*= 1+.025*sin(a*18)*(1 if v.co.y<.1 else .4); v.co.z=max(v.co.z,.1)+.02*noise.noise(v.co*7)
    b.data.update(); tint(b,lambda p,q:q*(1+.55*noise.noise(p*6))*(1.1 if p.z>.3 else .85)); P.append(b)
    P+=[ball(.035,(x,y,.41-.25*(x*x+y*y)),'wet',2,c2,(1,1,.6)) for x,y in((-.2,.05),(.2,.05),(-.09,.14),(.09,.14),(-.12,-.12),(.12,-.12))]
    for s in(-1,1):
        P+=[tube([(s*.11,-.30,.22),(s*.13,-.40,.33)],.022,'wet',7,c2),ball(.045,(s*.13,-.415,.36),'glass',2,(.012,.012,.012))]
        for k in range(4):
            a=D(-4+26*k); d=Vector((cos(a)*s,sin(a),0)); q=Vector((s*.36,.0+.07*k,.2)); L=1-.07*abs(k-1); P.append(tube([q,q+d*.27*L+Vector((0,0,.14)),q+d*.48*L+Vector((0,.05,.02)),q+d*.62*L+Vector((0,.12,-.17))],[.05,.05,.035,.006],'wet',7,[c,c,c2,c2]))
        # Schere: Arm + zwei Finger
        P.append(tube([(s*.36,-.17,.2),(s*.58,-.27,.27),(s*.56,-.46,.27)],[.055,.065,.06],'wet',8,c)); P.append(ball(.165,(s*.50,-.60,.27),'wet',3,c,(.82,1.1,.62),(0,0,D(s*18))))
        P.append(tube([(s*.56,-.68,.27),(s*.56,-.84,.27),(s*.44,-.97,.27)],[.095,.07,.006],'wet',8,[c,c2,cl])); P.append(tube([(s*.42,-.68,.27),(s*.36,-.80,.27),(s*.37,-.92,.27)],[.06,.045,.005],'wet',8,[c,c2,cl]))
    return P
@ic
def krabbe(n): shoot(n,[ao(join(crab((.20,.22,.12),(.36,.25,.11),(.75,.66,.5)),'k'),14,.2,.4)],el=60,light=1.6)
@ic
def krabbeGeb(n): shoot(n,[ao(join(crab((.68,.10,.025),(.80,.22,.05),(.12,.05,.03)),'k'),14,.2,.4)],el=60,light=1.3)
@ic
def fleischRoh(n): shoot(n,[mott(o,.35,5) for o in steak(True,1,60)],el=52,rz=-18,light=1.3)
@ic
def fleischGeb(n):
    m=loft([(-.52,0,.05,.05),(-.49,0,.17,.18),(-.38,0,.29,.31),(-.18,0,.37,.39),(.05,0,.35,.36),(.25,0,.25,.26),(.42,0,.15,.15),(.52,0,.10,.10),(.54,0,.05,.05)],'wet',28,(.42,.155,.045))
    bm=bmesh.new(); bm.from_mesh(m.data); bmesh.ops.subdivide_edges(bm,edges=bm.edges,cuts=2,use_grid_fill=True); bm.to_mesh(m.data); bm.free(); noisy(m,.05,3); mott(m,.45,4,2); tint(m,lambda p,c:c*(.35 if abs(((p.x*1-.35*p.z)%.21)-.105)<.017 and -.42<p.x<.3 else 1)*(.55 if p.x>.42 else 1))
    b=(.80,.72,.55); P=[m,tube([(.4,0,0),(.65,0,0),(.86,0,0)],[.06,.052,.062],'plain',12,b),ball(.085,(.89,0,.055),'plain',3,b),ball(.08,(.89,0,-.05),'plain',3,b)]
    shoot(n,P,el=12,rz=-14,tilt=-36,light=1.35)
@ic
def trocken(n):
    P=[S(tube([(-.66,0,.01),(-.2,.0,.03),(.25,0,.0),(.68,0,.03)],[.035,.04,.038,.032],'wood',9,(1.9,1.6,1.2),jitter=.06),3)]
    for k,(x,L,w) in enumerate(((-.40,.86,.27),(-.03,1.02,.29),(.37,.78,.27))):
        ph=k*1.9; Q=lambda v:(0,.05*cos(pi*(1-v/.12)),.05*sin(pi*v/.12)) if v<.12 else (0,-.05-.03*sin((v-.12)*8+ph),-(v-.12)*L)
        def f(u,v):
            _,y,z=Q(v); h=1-.35*max(0,(v-.8)/.2)**2; return (x+(u-.5)*w*h*(1+.12*sin(v*11+ph))+.03*sin(v*6+ph),y*1.0-.03*cos((u-.5)*4)+.012*sin(u*17+v*5),z)
        o=sheet(f,14,34,'wet',(.27,.085,.045)); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.04; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); fixn(o)
        tint(o,lambda p,c,k=k:c*(1+1.3*noise.noise(Vector((p.x*20,p.y*3,p.z*2.5+k*5))))); P.append(o)
        for dx in(-.05,.06): P.append(tube([Vector(f(.5+dx/w+.05*sin(v*9),v))+Vector((0,-.035,0)) for v in(.3+dx,.42+dx,.55+dx,.68+dx)],[.004,.012,.010,.003],'wet',5,(.70,.40,.24)))
    shoot(n,P,el=8,rz=8,light=1.6)
def pot(c=(.46,.19,.09),fill=None):
    o=lathe([(.001,0),(.26,0),(.30,.03),(.42,.18),(.47,.36),(.44,.52),(.38,.62),(.375,.66),(.43,.70),(.44,.73),(.41,.75),(.36,.72),(.33,.66),(.36,.5),(.38,.36),(.3,.12),(.001,.08)],'plain',40,c); fixn(o); noisy(o,.012,4); mott(o,.35,3); tint(o,lambda p,q:q*(.38+.62*min(1,max(0,(p.z+.08*noise.noise(p*6))/.30)))*(1.25 if .52<p.z<.56 else 1))
    P=[o]
    for s in(-1,1): P.append(tube([(s*.42,0,.56),(s*.56,0,.60),(s*.60,0,.48),(s*.55,0,.36),(s*.45,0,.34)],[.045,.045,.04,.045,.05],'plain',10,c))
    return P
@ic
def topf(n): 
    P=pot(); P.append(S(wrap((0,0,.605),.392,2,.018,col=(1.2,.95,.6),st=30,sd=6),1)); shoot(n,[ao(join(P,'p'),20,.4,.6)],el=20,rz=-14,light=1.45)
@ic
def eintopf(n):
    P=pot((.34,.15,.08)); s=ball(.355,(0,0,.665),'wet',4,(.50,.19,.035),(1,1,.06)); noisy(s,.01,9); mott(s,.4,7); P.append(s)
    cs=[(.72,.30,.03),(.30,.09,.035),(.20,.34,.06),(.72,.58,.28)]
    for k in range(17): a=k*2.4; r=.29*math.sqrt((k+.5)/17); P.append(ball(R.uniform(.05,.075),(cos(a)*r,sin(a)*r,.69),'wet',2,cs[k%4],(1.2,.9,.7),(R.random(),R.random(),a),noise_amt=.18))
    P.append(S(tube([(.12,.02,.70),(.30,.12,.95),(.46,.2,1.22)],[.03,.026,.034],'wood',9,(2.0,1.6,1.15)),2))
    shoot(n,P,el=43,rz=-10,light=1.4)
@ic
def konserve(n):
    prof=[(.001,.03),(.33,.03),(.345,0),(.365,0),(.365,.035),(.35,.05)]
    for i in range(1,24): z=.05+.80*i/24; prof.append((.35+(.012*sin((z-.28)/.36*pi*2*4) if .28<z<.64 else 0),z))
    prof+=[(.35,.86),(.365,.875),(.365,.91),(.345,.91),(.335,.875),(.25,.875),(.24,.862),(.001,.862)]; o=fixn(lathe(prof,'metal',56,(.62,.62,.60)))
    for c,d,r in(((.18,-.36,.56),.13,.17),((-.30,-.24,.27),.10,.14)):
        c=Vector(c); q=Vector((c.x,c.y,0)).normalized()
        for v in o.data.vertices: k=(v.co-c).length/r; v.co-=q*d*math.exp(-k*k)
    o.data.update(); tint(o,lambda p,c:c*(1+.25*noise.noise(p*5)) if noise.fractal(p*5+Vector((2,0,1)),1,2,4)<.42-.5*(abs(p.z-.45)>.38) else np.array((.30,.11,.04)))
    shoot(n,[o],el=26,tilt=-9,light=1.5)
@ic
def heilkraut(n):
    P=[card('herb',lambda u,v,s=s:((u-.5)*1.0*s,.05*v+y,v*1.0),1,1,(1.9,2.0,1.8)) for s,y in((1,0),(-.85,.06))]
    P+=[leaf(.6,.2,(0,-.02,.05),(D(50+8*(k%2)),0,D(-160+k*46)),(.13,.26,.06),.45) for k in range(4)]; shoot(n,P,el=8,light=1.35)
@ic
def verband(n):
    c=(1.95,1.9,1.85); L=.52; T=5
    def f(u,v): a=u*2*pi*T; r=.07+.062*u*T; return ((v-.5)*L,cos(a)*r,sin(a)*r)
    r=.38; o=sheet(f,150,6,'cloth',c,6,.8); t=sheet(lambda u,v:((v-.5)*L+.04*u,-.0-r-.0-(u*.62),-.0+(-(.38)*(1-(1-min(1,u*1.6))**2))+.012*sin(u*14)) if u>0 else ((v-.5)*L,-r,0),24,6,'cloth',c,.8,.8)
    for q in(o,t): so=q.modifiers.new('s','SOLIDIFY'); so.thickness=.016; bpy.context.view_layer.objects.active=q; bpy.ops.object.modifier_apply(modifier='s')
    P=[o,t,xf(ball(.05,(0,0,0),'plain',2,(.36,.05,.03),(1,1,.08)),(.02,-.86,-.36))]; shoot(n,[ao(join(P[:2],'v'),14,.07,.8)],el=26,rz=-48,light=1.35)
@ic
def salbe(n):
    o=lathe([(.001,0),(.36,0),(.42,.05),(.46,.2),(.44,.34),(.45,.38),(.46,.42),(.42,.44),(.38,.41),(.37,.3),(.001,.3)],'plain',40,(.46,.21,.11)); fixn(o); mott(o,.3,3); g=ball(.385,(0,0,.37),'wet',4,(.22,.42,.10),(1,1,.22))
    for v in g.data.vertices: a=math.atan2(v.co.y,v.co.x); q=math.hypot(v.co.x,v.co.y)/.385; v.co.z+=.035*sin(q*11-a)*(1-q)*1.6+(.13*math.exp(-(q*3.4)**2))
    g.data.update(); mott(g,.2,6); sp=S(tube([(.05,-.03,.42),(.32,.14,.62),(.60,.32,.84)],[.045,.03,.035],'wood',9,(2.0,1.65,1.2)),2)
    P=[o,g,sp,leaf(.36,.2,(-.12,-.40,.02),(D(8),0,D(118)),(.18,.34,.08),.1),leaf(.32,.18,(-.02,-.46,.02),(D(12),0,D(75)),(.15,.30,.07),.1)]
    shoot(n,P,el=36,rz=-6,light=1.35)
@ic
def flasche(n):
    q=[]; N=40
    for i in range(N): a=2*pi*i/N; e=.55; q.append((abs(cos(a))**e*(1 if cos(a)>0 else -1)*.40,abs(sin(a))**e*(1 if sin(a)>0 else -1)*.20))
    g=(.34,.36,.30); b=plate(q,[(.88,0,g),(.98,.03,g),(1,.07,g),(1,.30,g),(1.025,.32,g),(1.025,.35,g),(1,.37,g),(1,.60,g),(1.025,.62,g),(1.025,.65,g),(1,.67,g),(1,.84,g),(.95,.92,g),(.75,.98,g),(.35,1.0,g)],'metal',True)
    def dent(o,c,d,r):
        for v in o.data.vertices: v.co.y+=d*math.exp(-((v.co-Vector(c)).length/r)**2)
        o.data.update()
    dent(b,(-.12,-.2,.47),.05,.12); tint(b,lambda p,c:c*(1+.2*noise.noise(p*4)) if noise.fractal(p*4.5+Vector((7,2,3)),1,2,4)<.40 else np.array((.70,.70,.68)))
    P=[b,cyl(.13,.10,(-.12,0,.98),'metal',18,(.55,.55,.53)),cyl(.165,.12,(-.12,0,1.06),'metal',10,(.14,.13,.12)),tube([(.10,0,.97),(.12,0,1.13),(.24,0,1.15),(.34,0,1.10),(.35,0,.90)],.035,'metal',8,(.55,.55,.53))]
    P+=[ball(.022,(-.12+.19*cos(a),-.05-.02*sin(a),1.12-.05*i),'metal',1,(.7,.7,.7)) for i,a in enumerate((3.1,2.9,2.8))]
    P+=[S(box((.10,.43,.72),(.20,0,.40),'cloth',(.62,.45,.28),bevel=.01),2),box((.13,.03,.10),(.20,-.225,.55),'metal',(.7,.6,.35),bevel=.01)]
    shoot(n,P,el=16,rz=-22,light=1.5)
@ic
def rucksack(n):
    c=(.80,.86,.52); d=(.62,.42,.24); P=[]
    def bag(sz,loc,col,b=.09,nz=.02): o=box(sz,loc,'cloth',col,bevel=b); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm,edges=bm.edges,cuts=4,use_grid_fill=True); [setattr(v,'co',v.co) for v in bm.verts]; bm.to_mesh(o.data); bm.free(); sm=o.modifiers.new('m','SMOOTH'); sm.iterations=4; sm.factor=.5; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='m'); noisy(o,nz,5); [setattr(p,'use_smooth',True) for p in o.data.polygons]; return S(o,1.6)
    P+=[bag((.86,.46,.95),(0,0,.50),c,.12,.03),bag((.90,.52,.24),(0,-.02,.96),(.95,1.0,.62),.08,.02),bag((.50,.20,.40),(0,-.29,.28),(.90,.95,.58),.06,.015),bag((.16,.34,.42),(-.47,-.02,.28),c,.05,.012),bag((.16,.34,.42),(.47,-.02,.28),c,.05,.012),bag((.54,.05,.17),(0,-.41,.43),(1.0,1.05,.66),.02,.006)]
    for x in(-.2,.2): P+=[S(box((.085,.03,.46),(x,-.285,.74),'cloth',d,rot=(D(-4),0,0),bevel=.008),2),box((.125,.03,.085),(x,-.31,.60),'metal',(.75,.62,.35),bevel=.012)]
    P+=[S(box((.07,.025,.22),(0,-.435,.36),'cloth',d,bevel=.006),2),box((.10,.025,.07),(0,-.45,.31),'metal',(.75,.62,.35),bevel=.01)]
    rl=S(tube([(-.52,-.02,1.19),(.52,-.02,1.19)],.135,'cloth',20,(1.45,1.05,.75),jitter=.03),2); P+=[rl]+[S(torus(.14,.022,(x,-.02,1.19),'cloth',d,(0,D(90),0),20,6),2) for x in(-.27,.27)]
    P+=[S(torus(.075,.02,(sx*.522,-.02,1.19),'cloth',(.7,.5,.35),(0,D(90),0),18,6),1) for sx in(-1,1)]
    shoot(n,[ao(join(P,'r'),14,.2,.8)],el=16,rz=-24,light=1.5)
@ic
def weste(n):
    c=(.58,.29,.13); P=[]
    def pan(out,y,col,puffy=.07,m='skin'): 
        o=plate(out,[(1,0,col),(1.0,.03,col),(.97,.05,col),(.80,.05+puffy*.7,col),(.45,.05+puffy,col)],m,True,1.4); xf(o,rot=(D(90),0,0)); return xf(o,(0,y,0))
    fr=[(.035,0),(.47,.0),(.50,.18),(.47,.42),(.40,.60),(.34,.74),(.36,.90),(.40,1.05),(.21,1.10),(.17,.92),(.10,.74),(.035,.62)]
    def fine(o,k=3): 
        r=[]
        for i in range(len(o)): a=o[i]; b=o[(i+1)%len(o)]; r+=[(a[0]+(b[0]-a[0])*j/k,a[1]+(b[1]-a[1])*j/k) for j in range(k)]
        return r
    back=[(-.49,.02),(.49,.02),(.48,.42),(.36,.72),(.40,1.05),(.21,1.10),(.10,1.02),(-.10,1.02),(-.21,1.10),(-.40,1.05),(-.36,.72),(-.48,.42)]
    P.append(pan(fine(back,2),.10,(.17,.085,.045),.01))
    for s in(-1,1):
        f=fine([(s*x,z) for x,z in fr]); P.append(pan(f,.03,c)); E=f+[f[0]]
        P.append(S(tube([(x*.985,-.022,z*.985+.008) for x,z in E],.017,'cloth',6,(1.1,.72,.42)),2))
        pk=[(s*.13,.13),(s*.38,.13),(s*.39,.33),(s*.12,.33)]; P.append(xf(pan(fine(pk),-.07,(.48,.22,.095),.015),(0,0,0))); P.append(box((.29,.03,.075),(s*.255,-.14,.33),'skin',(.40,.18,.08),bevel=.01)); P.append(ball(.022,(s*.255,-.16,.32),'metal',2,(.8,.65,.35)))
    for z in(.10,.24,.38,.52):
        P.append(S(tube([(-.09,-.075,z),(0,-.10,z+.035),(.09,-.075,z+.07)],.014,'cloth',6,(1.7,1.4,.95)),2)); P.append(S(tube([(.09,-.075,z),(0,-.09,z+.035),(-.09,-.075,z+.07)],.014,'cloth',6,(1.7,1.4,.95)),2))
    o=join(P,'w'); mott(o,.3,4); shoot(n,[ao(o,14,.12,.6)],el=6,rz=-10,light=1.5)
@ic
def leuchtrakete(n):
    red=(.55,.05,.03); P=[cyl(.15,.78,(0,0,.0),'wet',28,red),lathe([(.15,.78),(.172,.79),(.172,.84),(.15,.93),(.09,1.05),(.03,1.12),(.001,1.13)],'wet',28,(.72,.62,.42)),cyl(.158,.10,(0,0,.10),'metal',28,(.65,.63,.58)),cyl(.156,.16,(0,0,.44),'plain',28,(.72,.62,.42)),cyl(.158,.03,(0,0,.70),'metal',28,(.65,.63,.58))]
    P+=[lathe([(.10,0),(.13,-.09),(.115,-.09),(.07,0)],'metal',20,(.35,.33,.30)),S(tube([(.0,-.185,.62),(0,-.185,-.70)],.028,'wood',8,(2.1,1.75,1.25)),3)]+[torus(.185,.016,(0,-.015,z),'metal',(.5,.45,.4)) for z in(.2,.62)]
    P+=[tube([(.02,0,-.02),(.06,.02,-.14),(.16,.0,-.19),(.20,-.02,-.30)],.017,'cloth',6,(1.7,1.6,1.4))]
    # Warnpfeil auf der Banderole
    P+=[xf(mk([(-.05,0,0),(.05,0,0),(0,0,.09)],[(0,1,2)],'plain',None,(.10,.03,.02)),(-.09,-.1385,.475),(0,0,D(-33)))]
    shoot(n,P,el=6,rz=-20,tilt=40,light=1.35)
@ic
def blatt(n):
    W,H=.86,1.16
    def f(u,v,lift=0):
        x=(u-.5)*W; z=(v-.5)*H; e=.014*sin(v*31)+.010*sin(v*67+1); fr=.012*sin(u*29)+.010*sin(u*53+2); x+=e*abs(u-.5)*2*(1 if u>.5 else -.6); z+=fr*abs(v-.5)*2
        y=.06*sin(v*4.2+u*1.4)-.20*max(0,u+v-1.45)**1.6*1.6-.10*max(0,.32-u-v)**1.5*2; return (x,y-lift,z)
    def cc(i,j):
        u,v=i/30,j/40; q=(.86,.70,.42); s=1-.45*math.exp(-min(u,1-u,v,1-v)/.035)-.10*noise.noise(Vector((u*5,v*6,2))); r=math.hypot((u-.70)*W/.17,(v-.22)*H/.17); s*=1-.38*math.exp(-((r-1)/.10)**2)-(.08 if r<1 else 0); return tuple(a*b*s for a,b in zip(q,(1,1-.12*(1-s),1-.3*(1-s))))
    o=sheet(f,30,40,'plain',[cc(i,j) for j in range(41) for i in range(31)]); P=[o]; ink=(.045,.035,.045)
    def ln(u0,u1,v,r=.0085,w=.006): N=int((u1-u0)*60)+2; P.append(tube([Vector(f(u0+(u1-u0)*i/N,v+w*sin(i*2.1+v*40)*(1+.6*sin(i*.9)),.008)) for i in range(N+1)],r,'plain',4,ink))
    ln(.14,.52,.87,.013,.010)
    for k in range(8):
        v=.77-.068*k; e=R.uniform(.72,.88) if k not in(3,7) else .5; m=R.uniform(.35,.5); ln(.13,m,v); ln(m+.04,e,v)
    # kleine Inselskizze
    P.append(tube([Vector(f(.30+.13*cos(a)*(1+.18*sin(3*a)),.14+.052*sin(a)*(1+.2*cos(2*a)),.008)) for a in [2*pi*i/24 for i in range(25)]],.008,'plain',4,ink))
    for s in(-1,1): P.append(tube([Vector(f(.31+s*.03,.115,.01)),Vector(f(.31-s*.03,.165,.01))],.009,'plain',4,(.45,.04,.03)))
    shoot(n,P,el=6,rz=16,tilt=9,light=1.2)
IDS='holz stein faser palmzweig ton metall stoff leder seil kohle draht roehre batterie segel beere kokos banane pilz fischRoh fischGeb krabbe krabbeGeb fleischRoh fleischGeb trocken eintopf konserve heilkraut verband salbe messer axt axt2 hacke speer speer2 fackel flasche rucksack weste leuchtrakete topf blatt'.split()
def sheet_icons(path='/tmp/items_work/items_icons.png'):
    cw,ch=150,182; w=Image.new('RGB',(9*cw,5*ch),(22,26,24)); d=ImageDraw.Draw(w)
    for i,n in enumerate(IDS):
        x,y=i%9*cw,i//9*ch; p=ICON+n+'.webp'; d.text((x+6,y+118),n,fill=(215,215,200))
        if os.path.exists(p): im=Image.open(p).convert('RGBA'); w.paste(im,(x+4,y+4),im); s=im.resize((40,40),Image.LANCZOS); w.paste(s,(x+104,y+132),s)
    w.save(path); print(path,'fehlend:',[n for n in IDS if not os.path.exists(ICON+n+'.webp')])
if __name__=='__main__':
    a=sys.argv[1:]; assert set(IDS)==set(ICO),set(IDS)^set(ICO)
    if not a or 'models' in a: models()
    err=[]
    for n in ([x for x in a if x in ICO] if a else IDS):
        reset(IDS.index(n)+1)
        try: ICO[n](n)
        except Exception as e:
            import traceback; traceback.print_exc(); err.append(n)
    sheet_icons(); print('FEHLER' if err else 'OK',err)
