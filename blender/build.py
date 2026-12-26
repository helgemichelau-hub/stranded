"""Gestrandet - Bauten, Floesse, Wracks und Orte.
Aufruf: python3 build.py [namen...] [--noicon] [--norender]   (ohne Namen: alles). Kontrollbilder: /tmp/b_<name>.png"""
from bl import *
import sys
R=random; V=Vector; pi=math.pi; UP=V((0,0,1))
SHOW={}   # Name -> Render-Optionen
def U(a,b): return R.uniform(a,b)
def lerp(a,b,t): return a+(b-a)*t
def wc(lo=.8,hi=1.35,g=.5):
    """verwitterter Holzton; g = wie grau"""
    k=U(lo,hi); return (k*(1-.06*g),k*(1+.04*g),k*(1+.28*g))
def g3(k,r=1,g=1,b=1): return (k*r,k*g,k*b)
# ---------- Hilfsformen ----------
def beam(path,w,h,m='wood',col=(1,1,1),up=UP,rag=0.,twist=0.):
    """Brett/Balken/Profil mit Rechteckquerschnitt entlang path (w quer, h in up-Richtung), rag = ausgefranste Enden"""
    P=[V(p) for p in path]; n=len(P); s=MATS[m][3]; vs=[];F=[];uv=[];L=0; up=V(up); ln=(P[-1]-P[0]).length
    u0=R.randrange(4)*.25+.02 if m=='wood' else R.random(); v0=R.random(); w_=max(w) if hasattr(w,'__len__') else w; ws=min(w_/s,.21) if m=='wood' else w_/s; hs=min(h/s,.21) if m=='wood' else h/s
    W=w if hasattr(w,'__len__') else [w]*n
    LL=[]
    for i in range(n):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized(); Y=t.cross(up)
        if Y.length<1e-3: Y=t.orthogonal()
        Y.normalize(); X=Y.cross(t).normalized()
        if twist: q=Quaternion(t,twist*(i/(n-1)-.5)); X=q@X; Y=q@Y
        if i: L+=(P[i]-P[i-1]).length
        LL.append(L)
        for a,b in((1,1),(-1,1),(-1,-1),(1,-1)):
            e=t*U(-rag,rag) if i in(0,n-1) else V(); vs.append(P[i]+X*a*h/2+Y*b*W[i]/2+e)
    for i in range(n-1):
        for k in range(4):
            k2=(k+1)%4; F.append((i*4+k,i*4+k2,(i+1)*4+k2,(i+1)*4+k)); q=ws if k%2==0 else hs; a,b=v0+LL[i]/s,v0+LL[i+1]/s; uv+=[(u0,a),(u0+q,a),(u0+q,b),(u0,b)]
    F+=[(3,2,1,0),tuple((n-1)*4+k for k in range(4))]; uv+=[(u0,v0),(u0+ws,v0),(u0+ws,v0+hs*.3),(u0,v0+hs*.3)]*2
    return mk(vs,F,m,uv,col,False)
def plank(a,b,w,t=.03,col=None,up=UP,rag=.03,bend=.012,n=2,m='wood',twist=0.):
    a,b=V(a),V(b); P=[a.lerp(b,i/n)+(V((U(-1,1),U(-1,1),U(-1,1)))*bend if 0<i<n else V()) for i in range(n+1)]
    return beam(P,w,t,m,col or wc(),up,rag,twist)
def stick(a,b,r,r2=None,m='bark',col=None,seg=6,n=2,bend=.03,tip=0,cap=True):
    """Ast/Pfahl; tip>0 = angespitztes Ende dieser Laenge"""
    a,b=V(a),V(b); r2=r*.8 if r2 is None else r2; P=[a.lerp(b,i/n)+(V((U(-1,1),U(-1,1),U(-1,1)))*bend if 0<i<n else V()) for i in range(n+1)]; rr=[lerp(r,r2,i/n) for i in range(n+1)]
    c=[col or wc(1.0,1.5,.3)]*len(P)
    if tip: d=(P[-1]-P[-2]).normalized(); P.append(P[-1]+d*tip); rr.append(.006); c=c+[tuple(min(2.6,k*1.7) for k in c[0])]
    return tube(P,rr,m,seg,c,cap,.05)
def frond(p0,p1,w=.5,n=4,sag=.1,nrm=UP,col=(.9,.8,.55),v=.12):
    """Palmwedel als Karte von Stiel p0 zu Spitze p1"""
    p0,p1=V(p0),V(p1); t=(p1-p0).normalized(); nrm=V(nrm); sd=t.cross(nrm).normalized(); nn=sd.cross(t)
    return card('frond',lambda u,q:p0.lerp(p1,q)+sd*(u-.5)*w-nn*(abs(u-.5)*v*2*w)+UP*(sag*math.sin(q*pi*.9)-0*q),2,n,col)
def shell(fn,nu,nv,keep=lambda i,j:True,th=.02,m='alu',col=lambda p,u,v:(1,1,1),inc=.45,closed=False,jag=0.,curl=0.,us=1,vs=1,edge=True,inner=lambda i,j:True,clean=()):
    """Blechhaut mit Innenseite. du x dv muss nach aussen zeigen. keep(i,j) = Zelle vorhanden. jag/curl: Risskanten verziehen/aufbiegen."""
    s=MATS[m][3]; G=[[V(fn(i/nu,j/nv)) for i in range(nu+1)] for j in range(nv+1)]; K={(i,j):bool(keep(i,j)) for i in range(nu) for j in range(nv)}
    has=lambda i,j:K.get((i%nu if closed else i,j),False)
    N=[[None]*(nu+1) for _ in range(nv+1)]; ox,oy=R.random(),R.random()
    for j in range(nv+1):
        for i in range(nu+1):
            ip,im=(i+1,i-1) if not closed else ((i+1)%nu,(i-1)%nu); du=G[j][min(ip,nu)]-G[j][max(im,0)]; dv=G[min(j+1,nv)][i]-G[max(j-1,0)][i]; k=du.cross(dv); N[j][i]=k.normalized() if k.length>1e-9 else V((0,-1,0))
    J={}
    for j in range(nv+1):
        for i in range(nu+1):
            ii=i%nu if closed else i
            if (j,ii) in J: G[j][i]=G[j][ii] if closed and i==nu else G[j][i]; continue
            c=[has(i-1,j-1),has(i,j-1),has(i-1,j),has(i,j)]; J[(j,ii)]=1
            cl=[(i-1,j-1),(i,j-1),(i-1,j),(i,j)]; cl=[(q[0]%nu if closed else q[0],q[1]) for q in cl]; c=[a or q in clean for a,q in zip(c,cl)]
            if jag and any(c) and not all(c) and (closed or 0<i<nu) and (0<j<nv or (j==nv and edge)):
                a=(G[j][min(i+1,nu)]-G[j][max(i-1,0)])*.5; b=(G[min(j+1,nv)][i]-G[max(j-1,0)][i])*.5; G[j][i]=G[j][i]+a*U(-jag,jag)+b*U(-jag,jag)+N[j][i]*U(-.35,1)*curl
    if closed:
        for j in range(nv+1): G[j][nu]=G[j][0]
    # umgeklappte Zellen vermeiden: Verzug an ihren Ecken zuruecknehmen
    if jag:
        G0=[[V(fn(i/nu,j/nv)) for i in range(nu+1)] for j in range(nv+1)]
        for _ in range(4):
            for (i,j),k in K.items():
                if not k: continue
                q=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]; p=[G[b][a] for b,a in q]; n0=N[j][i]+N[j+1][i+1]
                if min((p[(z+1)%4]-p[z]).cross(p[(z+3)%4]-p[z]).normalized().dot(n0.normalized()) for z in range(4))<.35:
                    for b,a in q:
                        for a2 in ({a,0,nu} if closed and a in(0,nu) else {a}): G[b][a2]=G[b][a2].lerp(G0[b][a2],.5)
    vv=[];cc=[]
    for sd in(0,1):
        for j in range(nv+1):
            for i in range(nu+1):
                p=G[j][i]-N[j][i]*th*sd; vv.append(p); k=col(G[j][i],i/nu,j/nv); cc.append(tuple(q*(inc if sd else 1) for q in k))
    B=(nu+1)*(nv+1); F=[];uv=[]; q=lambda i,j:(i/nu*us/s+ox,j/nv*vs/s+oy)
    for (i,j),k in K.items():
        if not k: continue
        # als Dreiecke mit gleicher Diagonale, damit die Innenhaut nie durch die Aussenhaut sticht
        a=j*(nu+1)+i; F+=[(a,a+1,a+nu+2),(a,a+nu+2,a+nu+1)]; uv+=[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j),q(i+1,j+1),q(i,j+1)]
        if inner(i,j): F+=[(B+a+nu+2,B+a+1,B+a),(B+a+nu+1,B+a+nu+2,B+a)]; uv+=[q(i+1,j+1),q(i+1,j),q(i,j),q(i,j+1),q(i+1,j+1),q(i,j)]
        for (di,dj),(e,f) in(((0,-1),(a,a+1)),((1,0),(a+1,a+nu+2)),((0,1),(a+nu+2,a+nu+1)),((-1,0),(a+nu+1,a))):
            if not has(i+di,j+dj): F.append((f,e,B+e,B+f)); uv+=[q(i,j)]*4
    o=mk(vv,F,m,uv,cc); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(o.data); bm.free(); return o
def cut_below(o,z):
    """vergrabene Flaechen entfernen"""
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if max(v.co.z for v in f.verts)<z],context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(o.data); bm.free(); return o
def grime(o,zlo=0,zhi=.5,k=.55,c=(1,.95,.85)):
    """Schmutzrand von unten"""
    def f(p,q):
        t=min(1,max(0,(p.z-zlo)/(zhi-zlo)+.25*noise.noise(p*2.3))); m=k+(1-k)*t; return q*np.array([lerp(c[i],1,t)*m for i in range(3)])
    return tint(o,f)
def done(name,parts,aod=1.2,strength=.85,rays=24,extra=(),fin=None,**k):
    lv=[]
    if isinstance(parts,list): # Blattkarten nicht als Verdecker rechnen (transparente Flaechen)
        lv=[q for q in parts if q and q.data.materials[0].name=='leaves']; parts=[q for q in parts if q and q not in lv]
    o=join(parts,name) if isinstance(parts,list) else parts
    if lv: o2=join(lv,'lv')
    o.data.validate(); ao(o,rays,aod,strength)
    if lv: ao(o2,12,.5,.5,extra=(o,)); o=join([o,o2],name)
    if fin: o=fin(o)
    o.data.validate(); export(name,[o,*extra]); SHOW[name]=k; return o
def thatch(a,b,c,d,layers=3,nu=14,sag=.06,over=.12,lift=.05,col=1.,m='thatch'):
    """Strohdachflaeche: a,b = Traufe links/rechts, c,d = First links/rechts. Lagen mit ausgefranster Unterkante"""
    a,b,c,d=map(V,(a,b,c,d)); n=(b-a).cross(c-a).normalized(); L=(c-a).length; W=(b-a).length; out=[]
    for k in range(layers):
        v0=k/layers-(over if k==0 else .06); v1=min(1,(k+1)/layers+.12); jt=[U(-.05,.05)+(.045 if i%2 else -.045) for i in range(nu+1)]; ph=U(0,9); tone=U(.85,1.1)*col
        def fn(u,v,v0=v0,v1=v1,jt=jt,ph=ph,k=k):
            i=round(u*nu); q=lerp(v0,v1,v)+(jt[i]/L if v==0 else 0); e=a.lerp(b,u); f=c.lerp(d,u); p=e.lerp(f,q)+n*(lift*(1-v)*1.4+.03*k-.02+.025*math.sin(u*W*4+ph)*(1-v*.5)); p.z-=sag*math.sin(pi*u)*(.4+q); return p
        out.append(sheet(fn,nu,2,m,[g3(tone*(.72 if r==0 else 1.05 if r==1 else .8)*U(.85,1.1)) for r in range(3) for _ in range(nu+1)],W/1.0,L/layers*1.2))
    return out
def fringe(a,b,h=.3,n=6,col=(1.1,.95,.6),nrm=(0,-1,0)):
    """haengende Halmfransen an einer Kante"""
    a,b=V(a),V(b); t=(b-a)/n; out=[]
    for i in range(n):
        p=a+t*(i-.1); q=p+t*1.2; hh=h*U(.8,1.2); out.append(card('grassA',lambda u,v,p=p,q=q,hh=hh:p.lerp(q,u)-UP*hh*v+V(nrm)*.04*v,1,1,col))
    return out
def crate(c,s,rz=0,col=None,lid=True,m='wood',tilt=(0,0)):
    """Bretterkiste s=(x,y,z), Unterkante bei c"""
    x,y,z=s; k=col or 1.; P=[box((x*.96,y*.96,z*.94),(0,0,z/2),m,wc(.45*k,.55*k),bevel=0)]; n=max(2,round(z/.17))
    for i in range(n):
        zz=(i+.5)*z/n; h=z/n*.93
        for sg in(-1,1): P.append(plank((-x/2,sg*y/2,zz),(x/2,sg*y/2,zz),.022,h,wc(.8*k,1.25*k),rag=.01,bend=.004,n=1)); P.append(plank((sg*x/2,-y/2,zz),(sg*x/2,y/2,zz),.022,h,wc(.8*k,1.25*k),rag=.01,bend=.004,n=1))
    for sx in(-1,1):
        for sy in(-1,1): P.append(box((.055,.03,z),(sx*(x/2-.03),sy*(y/2+.02),z/2),m,wc(.7*k,1.*k),bevel=0))
    if lid:
        n=max(3,round(y/.17))
        for i in range(n): yy=-y/2+(i+.5)*y/n; P.append(plank((-x/2-.02,yy,z+.012),(x/2+.02,yy,z+.012),y/n*.93,.024,wc(.85*k,1.3*k),rag=.012,bend=.006,n=1))
    o=join(P); return xf(o,c,(tilt[0],tilt[1],rz))
def barrel(c,r=.29,h=.85,m='wood',col=(1,1,1),seg=14,open_=False,rot=(0,0,0),hoop=(.05,.035,.028)):
    if m=='wood': pr=[(r*.86,0),(r*.98,h*.25),(r*1.03,h*.5),(r*.98,h*.75),(r*.88,h)]
    else: pr=[(r,0),(r,h*.31),(r*1.05,h*.33),(r,h*.35),(r,h*.64),(r*1.05,h*.66),(r,h*.68),(r,h)]
    P=[lathe(pr,m,seg,col)]; top=pr[-1][0]
    if open_: P+=[lathe([(top,h),(top*.9,h),(top*.88,h*.55)],m,seg,g3(.5,*col)),lathe([(top*.92,h*.8),(.001,h*.8)],'glass',seg,(.012,.02,.02))]
    else: P+=[lathe([(top,h),(top*.93,h),(top*.92,h-.03),(.001,h-.03)],m,seg,g3(.8,*col))]
    if m=='wood':
        for q in(.12,.33,.67,.9): i=min(3,int(q*4)); rr=lerp(pr[i][0],pr[i+1][0],q*4-i)+.004; P.append(lathe([(rr,q*h-.022),(rr+.006,q*h),(rr,q*h+.022)],'metal',seg,hoop))
    return xf(join(P),c,rot)
def stones(n,rad,s=.14,z=.03,jr=.03,seed=0,sub=1,sq=1.,arc=2*pi):
    P=[]
    for k in range(n): a=arc*k/n+U(-.08,.08); r=s*U(.75,1.2); q=U(.55,.95); P.append(rock(r*1.25,(math.cos(a)*(rad+U(-jr,jr)),math.sin(a)*(rad+U(-jr,jr))*sq,z+r*.3),seed*50+k,(U(.9,1.3),U(.9,1.2),.85),sub,5,g3(q),(0,0,U(0,6))))
    return P
def lashx(c,r=.06,n=2,t=.014): return [lash(c,r,a,n,t) for a in 'xy'[:2]]
def crossed(c,d1,d2,r,n=3,t=.012,one=False):
    """Kreuzbund: Seilwicklung diagonal um zwei Balken"""
    c=V(c); d1=V(d1).normalized(); d2=V(d2).normalized(); out=[]
    for s in((R.choice((1,-1)),) if one else (1,-1)):
        ax=(d1+d2*s).normalized(); X=ax.orthogonal().normalized(); Y=ax.cross(X); P=[]
        for i in range(n*6+1): a=i/6*2*pi; P.append(c+(X*math.cos(a)+Y*math.sin(a))*r+ax*(i/(n*6)-.5)*n*t*1.8)
        out.append(tube(P,t,'cloth',3,(.72,.58,.36),False))
    return out
def lash(c,r,axis='z',n=3,t=.016):
    P=[]
    for i in range(n*7+1): a=i/7*2*pi; h=(i/(n*7)-.5)*n*t*1.9; q=(math.cos(a)*r,math.sin(a)*r,h); q={'z':q,'x':(q[2],q[0],q[1]),'y':(q[0],q[2],q[1])}[axis]; P.append(V(c)+V(q))
    return tube(P,t,'cloth',3,(.75,.62,.4),False)
def srope(pts,r=.014,k=4,col=(.8,.68,.45),m='cloth'):
    """weich gelegtes Seil (Catmull-Rom)"""
    Q=[V(q) for q in pts]; Q=[Q[0]*2-Q[1]]+Q+[Q[-1]*2-Q[-2]]; P=[]
    for i in range(1,len(Q)-2):
        for j in range(k): t=j/k; a,b,c,d=Q[i-1:i+3]; P.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return tube(P+[Q[-2]],r,m,5,col)
def tuft(c,h=.4,w=.5,kind='grassB',col=(.8,.85,.7)): return [quad(kind,c,w,h,(U(-.15,.15),0,a+U(0,1)),col,.1) for a in(0,1.6)]

# ================= VOM SPIELER GEBAUT =================
def feuer():
    P=stones(12,.435,.098,seed=1,sub=2); 
    P.append(lathe([(.42,.0),(.3,.035),(.12,.055),(.001,.06)],'plain',12,(.028,.026,.025)))
    for k in range(6):
        a=k*pi/3+U(-.25,.25); d=V((math.cos(a),math.sin(a),0)); L=U(.3,.4); p0=d*L+V((0,0,.06)); p1=-d*.07+V((U(-.04,.04),U(-.04,.04),.20+.03*k)); m=p0.lerp(p1,.5); b=(1.0,.92,.85); c=(.16,.15,.15)
        P.append(tube([p0,m,p1],[.048,.045,.03],'bark',7,[b,g3(.35),c],True,.08))
    for k in range(5): a=U(0,6.3); r=U(.05,.25); p=V((math.cos(a)*r,math.sin(a)*r,.065)); P.append(stick(p,p+V((U(-.15,.15),U(-.15,.15),.02)),.02,.015,'bark',(.18,.17,.17),5,1))
    for k in range(14): a=U(0,6.3); r=U(0,.3); P.append(ball(U(.015,.03),(math.cos(a)*r,math.sin(a)*r,.06),'plain',1,g3(U(.012,.05)),flat=True))
    def f(p,c):
        r=math.hypot(p.x,p.y); return c*(.45+.55*min(1,max(0,(r-.36)/.16)))
    return done('feuer',P,.4,fin=lambda o:tint(o,f))
def schutz():
    P=[]; H=1.75
    for x in(-1.05,1.05):
        P+=[stick((x,-.8,-.1),(x+U(-.05,.05),-.82,H+.12),.055,.045,n=3),stick((x-.0,-.86,H-.12),(x+.1*(1 if x>0 else -1),-.72,H+.2),.035,.025,n=1)]
        P+=[stick((x*1.02,-1.0,H+.06),(x*1.08,1.05,-.02),.045,.04,n=3)]; P+=crossed((x,-.82,H),(1,0,0),(0,0,1),.085)
    P.append(stick((-1.35,-.82,H+.02),(1.38,-.80,H+.0),.052,.04,n=4))
    for x in(-.6,-.12,.38,.72): P.append(stick((x,-.95,H+.08),(x+U(-.08,.08),1.05,-.02),.03,.024,n=2))
    for t in(.25,.52,.8): y=lerp(-.85,1.0,t); z=lerp(H+.08,.05,t); P.append(stick((-1.25,y,z+.02),(1.27,y+U(-.03,.03),z+U(-.02,.05)),.024,.018,n=3))
    sl=V((0,1.95,-H)).normalized(); n=V((0,H,1.95)).normalized()
    # Palmdach: drei Lagen Wedel, unterste zuerst
    for r,(t0,t1,cnt,cc) in enumerate([(.42,1.10,9,(.8,.72,.5)),(.18,.86,9,(.95,.9,.6)),(-.09,.6,10,(1.05,.92,.58))]):
        for i in range(cnt):
            x=lerp(-1.22,1.22,i/(cnt-1))+U(-.05,.05); a=V((x,-.85,H+.1))+sl*(t0*2.6)+n*(.16+.03*r); b=V((x+U(-.2,.2),-.85,H+.1))+sl*(t1*2.6+U(-.12,.12))+n*(.13+.03*r); b.z=max(b.z,.03); k=U(.75,1.1); P.append(frond(a,b,.72,3,.03,n,tuple(q*k*1.25 for q in cc),.08)) if (i+r)%2 else None
    P+=[xf(q,(0,0,0)) for q in thatch((1.3,1.18,.06),(-1.3,1.18,.06),(1.3,-1.02,H+.22),(-1.3,-1.02,H+.22),4,13,.05,.03,.05,.9)]
    for i in range(7): x=-1.2+i*.4+U(-.08,.08); P.append(frond((x,-.72,H+.18),(x+U(-.15,.15),-1.12,H-.28),.42,2,.05,(0,-.6,.8),(.85,.75,.45)))
    for x in(-.95,.95): P.append(stick((x*1.15,.2,-.05),(x*1.15,.15,1.0),.03,.025))
    # Boden: Liegeflaeche aus Wedeln, angelehnte Aeste an einer Seite
    P.append(sheet(lambda u,v:(lerp(-1,1,u)+.05*math.sin(v*21),lerp(-.68,.85,v)+.05*math.sin(u*25),.045+.03*math.sin(u*9)*math.sin(v*7)),9,6,'thatch',g3(.75),2,1.5))
    for i in range(6): y=-.55+i*.24; s=1 if i%2 else -1; P.append(frond((-.95*s,y,.05),(.95*s,y+U(-.15,.15),.07),.6,3,.05,UP,(1.0,.8,.45)))
    for i in range(5): y=-.55+i*.26; z=lerp(H,.1,(y+.85)/1.9); P.append(stick((1.12+U(0,.05),y,-.03),(1.12,y+.05,z),.028,.02))
    P+=[xf(rock(.17,(0,0,0),k,(1.1,1,.8),1,5),(x,y,.07)) for k,(x,y) in enumerate([(-1.15,1.02),(.1,1.1),(1.2,1.05)])]
    return done('schutz',P,.9)
def huette():
    P=[]; X,Y=1.55,1.3; H=1.85; HR=2.95
    for x in(-X,X):
        for y in(-Y,Y): P.append(stick((x,y,-.15),(x+U(-.03,.03),y,H+.08),.085,.07,n=3,seg=7))
    # Waende: senkrechte Aeste, Bretter und Planken gemischt
    def wall(a,b,skip=lambda t:None):
        a,b=V(a),V(b); L=(b-a).length; d=(b-a)/L; nn=V((-d.y,d.x,0)); s=.06
        while s<L-.03:
            k=R.random(); w=U(.13,.2) if k<.55 else U(.08,.11); t=(s+w/2)/L; q=skip(t); p=a+d*(s+w/2)+nn*U(-.015,.015); z0,z1=-.06,H+U(-.05,.05)
            if q: z0,z1=q if len(q)==2 else q[:2]
            if z1-z0>.05:
                if k<.55: P.append(plank(p+UP*z0,p+d*U(-.015,.015)+UP*z1,w,.03,wc(.75,1.5),nn,.035,.008,1))
                else: P.append(stick(p+UP*z0,p+d*U(-.015,.015)+UP*(z1+.02),w*.52,w*.45,n=1,seg=5,col=wc(.9,1.5,.4),cap=False))
            s+=w+U(.002,.02)
    door=lambda t:(H-.12,H+.02) if .52<t<.79 else None
    wall((-X,-Y,0),(X,-Y,0),door); wall((X,-Y,0),(X,Y,0),lambda t:(-.06,.85) if .36<t<.62 else None); wall((X,Y,0),(-X,Y,0)); wall((-X,Y,0),(-X,-Y,0))
    for z in(.5,1.5): # Querriegel mit Bund
        for (a,b) in(((-X-.15,-Y-.06,z),(.08,-Y-.07,z)),((X+.07,-Y-.15,z),(X+.07,Y+.15,z)),((-X-.07,-Y-.15,z+.03),(-X-.07,Y+.15,z)),((-X-.15,Y+.07,z),(X+.15,Y+.07,z))): P.append(stick(a,b,.038,.03,n=3))
        for x in(-X,X): P+=crossed((x,-Y-.03,z),(1,0,0),(0,0,1),.10,3,.014,True)
    dx0,dx1=lerp(-X,X,.51),lerp(-X,X,.80)
    P+=[stick((dx0,-Y-.03,-.1),(dx0,-Y-.03,H),.055),stick((dx1,-Y-.03,-.1),(dx1+.02,-Y-.03,H),.055),stick((dx0-.12,-Y-.08,H-.1),(dx1+.12,-Y-.08,H-.08),.045)]
    # Vorhang halb zur Seite gezogen
    P.append(sheet(lambda u,v:(lerp(dx0+.04,dx0+.04+.34+.16*(1-v),u)+.03*math.sin(v*4),-Y-.05-.035*math.sin(u*13)-.05*v*u,lerp(H-.12,.12+.12*u,v)),9,4,'cloth',(.62,.55,.45),.7,2))
    # Fenster mit Klappe
    fy=lerp(-Y,Y,.49); P+=[stick((X+.05,fy-.38,.86),(X+.05,fy+.38,.87),.035),stick((X+.05,fy-.38,1.42),(X+.05,fy+.38,1.42),.035)]
    for i in range(4): y=fy-.27+i*.18; P.append(plank((X+.07,y,1.42),(X+.42,y,1.12),.165,.022,wc(.9,1.4),(0,0,1),.015,.004,1))
    P.append(stick((X+.05,fy+.2,.9),(X+.38,fy+.2,1.13),.016,.014,seg=5,n=1))
    # Giebel
    for y in(-Y,Y):
        for i in range(13):
            x=-1.4+i*2.8/12; h=H+(HR-H)*(1-abs(x)/1.95)-.04; P.append(stick((x,y+U(-.01,.01),H-.08),(x+U(-.02,.02),y,h),.05,.045,n=1,seg=5,col=wc(.8,1.4,.4),cap=False) if i%3 else plank((x,y,H-.08),(x,y,h),.2,.03,wc(),(0,1,0),.02,.005,1))
        P.append(stick((-X-.25,y-.03*(1 if y>0 else -1),H),(X+.28,y,H+.02),.055,.05,n=3))
        for s in(-1,1): P.append(stick((s*2.02,y*1.12,H-.28),(-s*.2,y*1.12,HR+.16),.05,.04,n=2))
        P+=crossed((0,y*1.12,HR+.02),(1,0,.6),(-1,0,.6),.09)
    P.append(stick((0,-Y-.5,HR-.02),(0,Y+.45,HR+.03),.06,.05,n=4))
    for s in(-1,1): # Dach
        a,b=(s*2.05,-Y-.42*s*-1*-1,H-.18),(0,0,0)
        y0,y1=(-Y-.42,Y+.42) if s>0 else (Y+.42,-Y-.42)
        P+=thatch((s*2.08,y0,H-.24),(s*2.08,y1,H-.24),(s*.0,y0,HR+.1),(s*.0,y1,HR+.1),4,15,.05,.05,.055,1.05)
        for t in(.3,.72): P.append(stick((s*lerp(2.12,0,t),-Y-.38,lerp(H-.15,HR+.2,t)+.02),(s*lerp(2.12,0,t),Y+.4,lerp(H-.15,HR+.2,t)),.026,.02,n=4,seg=5))
    P.append(sheet(lambda u,v:((u-.5)*.72,lerp(-Y-.5,Y+.5,v),HR+.23-abs(u-.5)*.75-.05*math.sin(v*pi)+.02*math.sin(v*22)+U(-.02,.02)),4,12,'thatch',g3(.8),.8,3.5))
    for i in range(5): y=-Y-.2+i*.7; s=1 if i%2 else -1; P.append(frond((-.05*s,y,HR+.24),(s*1.25,y+U(-.2,.2),HR-.42),.6,3,.05,(s*.5,0,.9),(1.35,.85,.42)))
    # Details: Laterne-Haken, Brennholz, Trittstein, Bewuchs
    for i in range(7): P.append(stick((-1.4+U(-.02,.02)+(i%4)*.12+(.06 if i>3 else 0),-Y-.62,.06+.1*(i//4)),(-1.4+(i%4)*.12+(.06 if i>3 else 0),-Y-.18,.06+.1*(i//4)),.055,.05,n=1))
    P.append(rock(.42,(lerp(dx0,dx1,.5),-Y-.38,.01),5,(1.2,.8,.28),2,6,g3(.9)))
    P+=[k for c in((-1.75,-.9,0),(1.8,1.1,0),(-1.5,1.6,0),(1.75,-1.2,0)) for k in tuft(c,.4,.5)]
    P.append(tube([(1.2,-Y-.1,1.62),(1.0,-Y-.13,1.35),(.98,-Y-.13,1.15)],.012,'cloth',4,(.7,.6,.4)))
    return done('huette',P,1.1,zoom=1)
def werkbank():
    P=[]; H=.82
    for x in(-.58,.58):
        P+=[stick((x-.1,-.34,-.02),(x+.04,.16,H-.04),.045,n=2),stick((x+.1,.34,-.02),(x-.04,-.16,H-.04),.045,n=2),stick((x,-.3,H-.075),(x,.31,H-.07),.045)]; P+=crossed((x,0,H*.62),(0,1,1.4),(0,-1,1.4),.075)
    P.append(stick((-.66,.05,.33),(.66,.02,.35),.032,n=3))
    for i,(y,w) in enumerate([(-.24,.23),(.0,.24),(.23,.2)]): P.append(plank((-.8+U(-.05,.05),y,H),(.8+U(-.05,.05),y+U(-.01,.01),H+.005),w,.055,wc(1.0,1.5),rag=.025,bend=.008,n=3))
    T=H+.03
    P+=[rock(.15,(.55,.1,T+.07),3,(1.1,.9,.8),2,7,g3(.9)),rock(.13,(.55,-.17,T+.06),8,(1.2,.8,.8),2,7,g3(.75)),box((.3,.09,.045),(.52,-.035,T+.09),'wood',wc(),(0,.0,.3)),lash((.55,-.02,T+.09),.15,'x',2,.011)]
    P+=[tube([(-.42,-.2,T+.035),(-.15,-.08,T+.03)],[.018,.022],'wood',7,(1.5,1.35,1.2)),box((.07,.15,.065),(-.43,-.205,T+.045),'metal',(.09,.085,.08),(0,0,.42),.012),lash((-.38,-.182,T+.035),.022,'x',2,.007)]
    b0=V((-.02,-.27,T+.012)); P+=[mk([b0,b0+V((.23,.035,0)),b0+V((.30,.075,0)),b0+V((.22,.075,0)),b0+V((0,.045,0)),b0+V((.02,.045,.010)),b0+V((.24,.072,.008))],[(0,1,6,5),(1,2,6),(2,3,6),(3,4,5,6),(4,0,5)],'metal',None,(.16,.16,.155),False),tube([(-.15,-.265,T+.018),(-.02,-.248,T+.018)],[.019,.016],'wood',6,(.7,.6,.5)),lash((-.05,-.252,T+.018),.018,'x',2,.005)]
    P+=[rope([(-.72+.075*math.cos(a)*(1+.02*a),.14+.075*math.sin(a),T+.012+.006*a) for a in np.linspace(0,12.6,22)],.011),barrel((-.42,.18,T-.002),.055,.12,'rust',(1.2,1.1,1),8,True)]
    P+=[stick((x,y,.05+z),(x+U(.5,.7),y+U(-.05,.05),.05+z),.035,n=1,seg=5) for x,y,z in((-.4,-.02,0),(-.35,.08,0),(-.3,.16,0),(-.4,.05,.07))]
    for k in range(5): P.append(box((U(.04,.08),.02,.004),(U(-.3,.4),U(-.3,.3),T+.004),'wood',(1.8,1.6,1.3),(0,0,U(0,3)),0))
    return done('werkbank',P,.6)
def trockengestell():
    P=[]; H=1.5
    for x in(-.75,.75):
        P+=[stick((x-.03,-.45,-.05),(x+.02,.07,H+.14),.042,.032,n=3),stick((x+.03,.45,-.05),(x-.02,-.07,H+.14),.042,.032,n=3),stick((x,-.3,.45),(x,.3,.46),.026)]; P+=crossed((x,0,H),(0,1,3),(0,-1,3),.075)
    P+=[stick((-.98,0,H+.05),(.98,.01,H+.03),.036,.03,n=4),stick((-.86,-.17,H-.42),(.86,-.17,H-.4),.022,.018,n=3),stick((-.86,.17,H-.41),(.87,.17,H-.43),.022,.018,n=3)]
    P+=stones(7,.24,.08,seed=4); P.append(lathe([(.22,.0),(.12,.03),(.001,.035)],'plain',9,(.03,.028,.026)))
    for k in range(3): a=k*2.1; P.append(stick((math.cos(a)*.2,math.sin(a)*.2,.05),(-math.cos(a)*.08,-math.sin(a)*.08,.1),.025,.02,'bark',(.22,.2,.2),5,1))
    o=join(P,'trockengestell'); M=[]
    for y,z,n in((0.0,H+.02,7),(-.17,H-.43,6),(.17,H-.44,6)):
        for i in range(n):
            x=lerp(-.6,.6,(i+.5)/n)+U(-.03,.03); L=U(.3,.44); w=U(.07,.11); ph=U(0,6); c=(U(.11,.16),U(.032,.046),U(.022,.032)); tw=U(-.4,.4)
            def fn(u,v,x=x,y=y,z=z,L=L,w=w,ph=ph,tw=tw):
                q=v*2-1; a=tw+.5*q; s=(u-.5)*w*(1-.35*abs(q)**3)*(1+.2*math.sin(v*17+ph)); return (x+s*math.cos(a),y+(.034 if q>0 else -.034)*min(1,abs(q)*3)+s*math.sin(a),z+.04-L*abs(q)*(1 if q>0 else .72))
            M.append(sheet(fn,2,8,'cloth',[tuple(k*(3.2 if r%4 else 2.2)*(1.3 if i2==1 else .85) for k in c) for r in range(9) for i2 in range(3)],.2,1))
    f=join(M,'fleisch'); ao(f,16,.3,.5,extra=(o,)); f.name='fleisch'
    return done('trockengestell',o,.6,extra=(f,))
def regenfaenger():
    P=[]; C={(-1,-1):1.45,(1,-1):1.38,(1,1):1.95,(-1,1):2.0}; W=.95
    for (sx,sy),h in C.items():
        P+=[stick((sx*W*1.08,sy*W*1.08,-.1),(sx*W,sy*W,h+.12),.045,.035,n=3)]; P+=[lash((sx*W,sy*W,h),.05,'z',3,.012),rope([(sx*W,sy*W,h),(sx*W*.88,sy*W*.88,h-.05)],.012)]
        if sy<0: P+=[rope([(sx*W,sy*W,h),(sx*1.35,sy*1.4,.02)],.010),stick((sx*1.33,sy*1.38,-.08),(sx*1.38,sy*1.44,.12),.022,seg=5,n=1)]
    def fn(u,v):
        x=(u-.5)*2; y=(v-.5)*2; q=lerp(lerp(C[(-1,-1)],C[(1,-1)],u),lerp(C[(-1,1)],C[(1,1)],u),v)-.05; e=.12*(1-x*x)*abs(y)**2*(1 if y>0 else 0)
        return (x*W*.9*(1-.10*(1-y*y)),y*W*.9*(1-.10*(1-x*x))-.0,q-.55*(1-abs(x)**1.6)*(1-abs(y+.25)**2*.55)+.012*math.sin(x*9+y*4))
    def cc(i,j,n=10): x,y=i/n*2-1,j/n*2-1; d=1-.45*(1-abs(x)**1.6)*(1-abs(y+.25)**2*.5); return (.62*d,.70*d,.66*d)
    P.append(sheet(fn,10,10,'cloth',[cc(i,j) for j in range(11) for i in range(11)],1.8,1.8))
    P.append(sheet(lambda u,v:V(fn(.62+.2*u,.6+.22*v))+V((0,0,.008)),2,2,'cloth',(.75,.62,.48),.4,.4)) # Flicken
    P.append(sheet(lambda u,v:V(fn(.36+.28*u,.3+.2*v))+V((0,0,.012)),3,2,'glass',(.03,.045,.045))) # Wasserlache
    lo=V(fn(.5,.38)); P.append(rope([lo+V((0,0,.03)),lo+V((0,-.02,-.1)),(0,-.2,.8)],.02))
    P+=[barrel((0,-.2,.0),.3,.82,'rust',(1.0,1.05,1.1),16,True),barrel((.52,-.5,0),.13,.26,'rust',(1.3,1.2,1.1),10,True)]
    P+=stones(4,.36,.08,seed=7,arc=4.5)
    return done('regenfaenger',P,.8)
def truhe():
    P=[crate((0,0,.04),(.88,.52,.42),0,.95,lid=False)]
    for i in range(4): y=-.21+i*.14; P.append(plank((-.47,y,.485+.018*(1 if i in(1,2) else 0)),(.47,y,.485+.018*(1 if i in(1,2) else 0)),.135,.035,wc(1.,1.5),rag=.015,bend=.004,n=2))
    for x in(-.3,.3): P+=[plank((x,-.285,.02),(x,-.285,.47),.06,.016,(1,1,1),(0,1,0),.0,.0,1,'rust'),plank((x,-.28,.525),(x,.28,.525),.06,.014,(1.1,1,1),UP,0,0,1,'rust')]
    P+=[box((.1,.03,.12),(0,-.29,.42),'rust',(1.2,1.1,1)),ball(.018,(0,-.312,.40),'metal',1,(.03,.03,.03))]
    for s in(-1,1): P+=[rope([(s*.455,-.13,.36),(s*.50,-.11,.30),(s*.53,0,.23),(s*.50,.11,.30),(s*.455,.13,.36)],.018),ball(.03,(s*.462,-.13,.36),'cloth',1,(.7,.58,.38)),ball(.03,(s*.462,.13,.36),'cloth',1,(.7,.58,.38))]
    for x in(-.33,.33): P.append(stick((x,-.28,.03),(x,.28,.03),.035,n=1))
    return done('truhe',P,.5,fin=lambda o:grime(o,0,.25,.6))
def ofen():
    prof=[(.52,-.03),(.54,.12),(.5,.35),(.44,.58),(.33,.78),(.2,.9),(.165,1.0)]; nu,nv=24,12; o0=V((3,1,7))
    def fn(u,v):
        a=-pi/2+u*2*pi; q=v*6; i=min(5,int(q)); r=lerp(prof[i][0],prof[i+1][0],q-i); z=lerp(prof[i][1],prof[i+1][1],q-i); n=noise.noise(V((math.cos(a)*2,math.sin(a)*2,z*3))+o0); r*=1+.09*n; return (r*math.cos(a)*1.05,r*math.sin(a),z)
    op=lambda i,j:not((i<3 or i>=21) and 1<=j<5 and not(j==4 and i in(2,21)))
    clay=lambda p,u,v:tuple(k*(.85+.35*noise.noise(p*4)) for k in ((.17,.092,.055) if noise.noise(p*2.5+o0)>-.1 else (.125,.075,.05)))
    P=[shell(fn,nu,nv,op,.10,'skin',clay,.10,True,.0,0,3.2,1.2)]
    P.append(ball(.4,(0,.02,.32),'plain',2,(.004,.0035,.003),(1.05,1.02,.95)))
    ar=[(-.31,.0),(-.33,.22),(-.26,.42),(-.12,.52),(.0,.545),(.12,.52),(.26,.42),(.33,.22),(.31,.0)]
    fr=lambda x,z:-math.sqrt(max(.01,(lerp(.54,.45,min(1,z/.55)))**2-x*x))+.03
    P.append(tube([(x,fr(x,z),z) for x,z in ar],[.075,.07,.07,.065,.07,.065,.07,.07,.08],'skin',7,(.15,.082,.05),True,.10))
    P.append(lathe([(.17,.98),(.205,1.0),(.2,1.05),(.14,1.05),(.12,.9),(.001,.88)],'skin',12,(.06,.045,.035)))
    P+=stones(9,.56,.1,seed=9,arc=4.2)
    for k in range(4): P.append(stick((-.13+k*.085,-.72+U(-.04,.04),.05),(-.1+k*.07,-.3,.08),.032,.028,'bark',(.45,.42,.4),6,1))
    P.append(lathe([(.26,.012),(.12,.03),(.001,.034)],'plain',9,(.035,.032,.03),(0,-.58,0)))
    for k in range(9): # Risse
        a=U(.4,5.8)-pi/2; z=U(.2,.6); pts=[]
        for i in range(4): u=(a+pi/2)/(2*pi); v=min(.95,z+.07*i); pts.append(V(fn(u,v))*1.004); a+=U(-.12,.12)
        P.append(tube(pts,.005,'plain',3,(.03,.018,.012),False))
    def soot(p,c):
        d=(p-V((0,-.5,.5))).length; e=max(0,1-d/.42); h=max(0,(p.z-.8)/.25); return c*(1-.75*max(e,min(1,h)*.8))
    return done('ofen',P,.5,fin=lambda o:tint(o,soot))
def palisade():
    P=[]; x=-.93; k=0
    while x<.97: r=U(.075,.095); h=U(1.42,1.62); y=U(-.03,.03); P.append(stick((x,y,-.18),(x+U(-.03,.03),y+U(-.02,.02),h-.16),r,r*.86,n=2,seg=7,bend=.012,tip=U(.17,.24),col=wc(.95,1.45,.45))); x+=r*2+U(.0,.012); k+=1
    for z in(.45,1.12): P.append(stick((-1.02,.10,z),(1.02,.11,z+U(-.05,.05)),.045,.04,n=4)); P+=[xf(lash((0,0,0),.13,'z',2,.012),(xx,.04,z),(U(-.1,.1),.35,0),(.95,1.05,1)) for xx in(-.75,-.25,.25,.75)]
    P+=[stick((x,.62,-.08),(x+.03,.08,1.05),.045,.04) for x in(-.55,.55)]
    P+=[rock(.13,(U(-.9,.9),U(-.2,-.14) if k%2 else .2,.03),k,(1.2,1,.7),1,5) for k in range(5)]; P+=tuft((-.7,-.15,0),.3,.4)+tuft((.5,.2,0),.3,.4)
    return done('palisade',P,.6,fin=lambda o:grime(o,0,.45,.55))
def falle():
    P=[]; path=[(.75,.1,-.1),(.74,.1,.45),(.62,.08,.88),(.36,.04,1.12),(.05,0,1.10),(-.14,0,.95)]
    P.append(tube(path,[.04,.036,.03,.024,.017,.010],'bark',6,(1.15,1.1,1.0),True,.05)); P+=[stick((.66,.08,.82),(.78,.12,1.12),.014,.007,seg=4,n=1),frond((-.1,0,.98),(-.38,.05,.78),.2,2,.03,UP,(.8,.8,.5))]
    P.append(rope([(-.12,0,.955),(-.13,0,.6),(-.12,0,.26)],.009))
    P+=[stick((-.26,-.02,-.06),(-.26,-.02,.27),.022,seg=5),stick((.02,.02,-.06),(.02,.02,.27),.022,seg=5),stick((-.33,-.01,.22),(.09,.01,.23),.018,seg=5),stick((-.12,.0,.27),(-.12,.0,.13),.014,seg=5)]
    P.append(rope([(-.12,.0,.15),(-.12,-.05,.06)]+[(-.12+.23*math.cos(a),-.3+.23*math.sin(a),.035+.02*math.sin(3*a)) for a in np.linspace(pi/2,pi/2+6.2,18)],.010,(1.0,.85,.55)))
    for k in range(6): a=k*1.05; P.append(stick((-.12+.29*math.cos(a),-.3+.29*math.sin(a),-.04),(-.12+.27*math.cos(a),-.3+.27*math.sin(a),.12),.012,.008,seg=4,n=1))
    P+=[ball(.045,(-.12,-.3,.035),'plain',1,(.22,.13,.05)),ball(.032,(-.05,-.33,.028),'plain',1,(.3,.17,.05))]
    for k in range(5): a=k*1.4; P.append(frond((-.12+.4*math.cos(a),-.3+.4*math.sin(a),.02),(-.12+.05*math.cos(a+1),-.3+.05*math.sin(a+1),.015),.2,2,.03,UP,(.6,.55,.35)))
    P+=[rock(.13,(.8,.2,.03),2,(1,1,.8),1,5),rock(.1,(.66,.02,.02),3,(1,1,.8),1,5)]+tuft((.75,.1,0),.35,.4)
    return done('falle',P,.4)
def fackelstaender():
    P=[stick((0,0,-.2),(.015,-.005,1.32),.05,.042,n=4,seg=7,bend=.015)]
    for k in range(4): a=k*pi/2+.4; P.append(tube([(math.cos(a)*.05,math.sin(a)*.05,1.12),(math.cos(a)*.085,math.sin(a)*.085,1.28),(math.cos(a)*.10,math.sin(a)*.10,1.42)],[.014,.013,.008],'bark',5,(1.1,1.0,.9)))
    P+=[lash((.012,0,1.17),.066,'z',4,.012),lash((.012,0,1.30),.092,'z',2,.009)]
    P.append(tube([(0,0,1.24),(0,0,1.30),(0,0,1.42),(.005,0,1.52),(0,0,1.6)],[.05,.075,.085,.065,.015],'cloth',9,[(.45,.36,.26),(.38,.3,.2),(.2,.16,.12),(.09,.08,.07),(.06,.055,.05)],True,.10))
    P+=[xf(tube([(math.cos(a)*(.083-.0025*a),math.sin(a)*(.083-.0025*a),.012*a) for a in np.linspace(0,12,26)],.013,'cloth',4,(.22,.17,.12)),(0,0,1.33),(.12,.08,0))]
    P+=stones(7,.14,.085,seed=11,sub=2)+tuft((.16,.05,0),.22,.3)
    return done('fackelstaender',P,.4)
def bett():
    P=[]
    for s in(-1,1): P.append(stick((s*.44,-.95,.07),(s*.45,.97,.08),.06,.05,n=3))
    for y in(-.92,.94): P.append(stick((-.52,y,.09),(.52,y,.1),.055,.05,n=2)); P+=[q for s in(-1,1) for q in crossed((s*.44,y,.08),(1,0,0),(0,1,0),.075)]
    for i in range(13): y=-.85+i*.14; s=1 if i%2 else -1; k=U(.75,1.1); P.append(frond((-.5*s,y,.13+.01*(i%3)),(.62*s,y+U(-.12,.12),.12),.42,3,.09,UP,(.95*k,.82*k,.5*k),.05))
    P.append(sheet(lambda u,v:((u-.5)*.84,lerp(-.86,.86,v),.155+.05*(1-(2*u-1)**4)+.012*math.sin(u*9+v*14)),6,10,'thatch',g3(.95),.9,1.8))
    def bl(u,v):
        x=(u-.5)*1.08; y=lerp(-.98,.28+.10*math.sin(u*5),v); e=abs(2*u-1); z=.275+.035*math.sin(u*7+1)*math.sin(v*6)+.018*math.sin(u*19+v*8)-.19*max(0,e-.80)/.20-(.10 if v<.05 else 0)+(.03 if v>.9 else 0); return (x,y,z)
    P.append(sheet(bl,14,12,'cloth',[(lambda s:(.62*s,.5*s,.42*s))(1 if (j%6) not in(4,) else .5) for j in range(13) for i in range(15)],1.1,1.3))
    P.append(sheet(lambda u,v:((u-.5)*1.02,lerp(.2,.38,v)+.10*math.sin(u*5),.30+.045*math.sin(v*pi)+.02*math.sin(u*11)-.12*max(0,abs(2*u-1)-.8)/.2),12,3,'cloth',(.8,.68,.55),1.1,.3))
    P.append(ball(.2,(.03,.68,.25),'cloth',2,(.85,.8,.66),(1.35,.75,.42),(0,0,.1),.10))
    return done('bett',P,.4)

# ================= FLOSS =================
def raft_hull(old=False):
    P=[]; n=8; w=2.6/n; k=(.9,1.35,.6) if not old else (.65,1.0,.4)
    for i in range(n):
        x=-1.3+w*(i+.5); r=w*U(.46,.52); y0=-2.0+U(0,.16)+.10*abs(i-3.5)/3.5; y1=2.0-U(0,.18)
        if old and i in(5,): y1=.4
        if old and i==7: continue
        c=wc(*k); e=tuple(min(2.4,q*1.6) for q in c); a=V((x,y0,r)); b=V((x+U(-.02,.02),y1,r))
        path=[a,a.lerp(b,.015),a.lerp(b,.33)+V((U(-.012,.012),0,U(-.01,.01))),a.lerp(b,.67)+V((U(-.012,.012),0,U(-.01,.01))),a.lerp(b,.985),b]; P.append(tube(path,[r*.9,r,r*1.02,r*.99,r*.96,r*.86],'bark',9,[e,c,c,c,c,e],True,.03))
        if R.random()<.5: yy=U(-1.5,1.5); s=1 if R.random()<.5 else 1; P.append(tube([(x,yy,r*1.6),(x+.03,yy+.05,r*2+.05)],[.04,.03],'bark',5,g3(1.2)))
    D=2.6/n+.02
    return P,D
def raft_deck(P,D,old=False):
    for y in(-1.5,-.05,1.45):
        P.append(stick((-1.34,y,D+.045),(1.36,y+U(-.03,.03),D+.045),.062,.055,n=4,seg=7)); n=8; w=2.6/n
        for i in range(n):
            if old and R.random()<.6: continue
            x=-1.3+w*(i+.5)+w*.5; 
            if i==n-1: x-=w*.5
            P+=crossed((x-w*.0 if i<n-1 else x,y,D+.02),(1,0,0),(0,1,0),.085,2,.014,True)
    if not old:
        for i in range(11):
            y=-1.28+i*.235
            if i==4: continue
            P.append(plank((-1.12+U(-.07,.07),y,D+.125),(1.12+U(-.08,.08),y+U(-.02,.02),D+.125),U(.17,.215),.032,wc(.85,1.55,.7),rag=.03,bend=.008,n=2))
        for s in(-1,1): P.append(stick((s*1.0,-1.55,D+.10),(s*1.0,1.55,D+.10),.03,n=3,seg=5))
    return P
def raft(level):
    P,D=raft_hull(); raft_deck(P,D); T=D+.145
    P+=[rope([(-.95+.16*math.cos(a)*(1-.012*a),-1.2+.16*math.sin(a)*(1-.012*a),T+.014+.0035*a) for a in np.linspace(0,18.8,30)],.016)]
    if level>=2:
        my=-.25; mh=3.6; P+=[stick((0,my,D-.05),(.03,my+.02,mh),.065,.042,n=5,seg=8,bend=.012,m='wood',col=(1.3,1.2,1.1))]
        P+=[plank((-.4,my-.09,T+.04),(.4,my-.09,T+.04),.10,.08),plank((-.4,my+.10,T+.04),(.4,my+.10,T+.04),.10,.08),lash((0,my,T+.13),.08,'z',4,.014)]
        P+=[stick((s*.42,my+.0,T),(0.01,my,T+.62),.035,n=1) for s in(-1,1)]
        yt=mh-.22; P+=[stick((-1.12,my-.08,yt),(1.15,my-.08,yt+.05),.04,.032,n=4),stick((-1.02,my-.12,1.12),(1.05,my-.12,1.10),.035,.028,n=4)]; P+=crossed((.02,my-.03,yt+.02),(1,0,0),(0,0,1),.085,3)+crossed((.01,my-.05,1.11),(1,0,0),(0,0,1),.085,2)
        def fn(u,v,o=0.):
            x=(u-.5)*2; w=lerp(.95,1.04,v); b=math.sin(pi*min(1,max(0,v)))**.7*(1-x*x*.75); return V((x*w*(1-.05*math.sin(pi*v)),my-.14-.42*b-o-.015*math.sin(u*17+v*5),lerp(1.13,yt-.02,v)+(.09*(1-x*x) if v<.01 else 0)-(.05*(1-abs(math.sin(u*pi*4))) if v>.99 else 0)))
        def sc(i,j): k=1.0+.28*noise.noise(V((i*.6,j*.6,3)))-(.35 if i in(3,9) else 0)*.6; k*=.7+.3*min(1,j/3); return (k*1.0,k*.96,k*.86)
        P.append(sheet(fn,12,12,'cloth',[sc(i,j) for j in range(13) for i in range(13)],2,2.2))
        for u0,v0,du,dv,c in((.12,.52,.24,.2,(.55,.62,.62)),(.55,.2,.3,.22,(.75,.5,.38)),(.62,.66,.2,.17,(1.15,1.05,.85)),(.3,.14,.17,.14,(.5,.52,.42))):
            for o in(.012,-.012): P.append(sheet(lambda u,v,o=o:fn(u0+du*u+.012*math.sin(v*5),v0+dv*v+.01*math.sin(u*6),o),3,3,'cloth',c,.6,.5))
        for i in range(8): u=(i+.3)/8; p=fn(u,1.); P.append(rope([p+V((0,-.0,-.03)),p+V((0,.05,.10)),p+V((0,.12,.0)),p+V((0,.02,-.03))],.008))
        for x,y in((-1.2,1.45),(1.2,1.45),(0,-1.75),(-1.2,-1.0),(1.2,-1.0)): P.append(rope([(0.02,my,mh-.1),V((0.02,my,mh-.1)).lerp(V((x,y,D+.06)),.5)+V((0,0,-.05)),(x,y,D+.06)],.009))
        P+=[rope([(s*1.02,my-.12,1.11),(s*1.1,.5,.8),(s*1.15,1.0,T)],.009) for s in(-1,1)]
        P.append(sheet(lambda u,v:(.03+.34*u,my+.05*math.sin(u*6)+.02,mh-.02-.10*v-.06*u+.03*u*(1-2*v)*-1),4,1,'cloth',(.7,.28,.2),.3,.1))
        P+=[plank((.35,1.5,T+.06),(.62,2.35,.35),.05,.05,wc(1,1.3)),plank((.60,2.28,.55),(.72,2.62,.12),.05,.24,wc(1,1.3),(0,.3,1))]
    if level>=3:
        P+=[barrel((-.86,.62,T),.27,.72,'wood',(.95,.95,1.0),14),crate((.82,.72,T),(.56,.44,.38),.12,1.05),crate((.80,.76,T+.41),(.4,.33,.25),-.2,.9),crate((-.8,1.18,T),(.5,.36,.3),-.1,1.15)]
        P+=[rope([(-1.17,.62,T+.0),(-1.14,.62,T+.5),(-.86,.62,T+.76),(-.58,.62,T+.5),(-.55,.62,T)],.012),rope([(.5,.72,T),(.54,.72,T+.4),(.60,.72,T+.66),(1.0,.76,T+.68),(1.09,.76,T+.42),(1.14,.74,T)],.012)]
        for x,y0,r in((1.17,-1.55,.04),(1.05,-1.35,.07)): P+=[tube([(x,y0+.45,T+.05),(x-.03,y0+2.0,T+.04+r)],.021,'wood',6,(1.5,1.35,1.2)),beam([(x,y0,T+.05),(x,y0+.12,T+.05),(x,y0+.4,T+.05),(x,y0+.52,T+.05)],[.11,.17,.14,.05],.025,'wood',(1.4,1.3,1.15))]
        P+=[tube([(-.4,.95,T+.12),(.32,1.05,T+.12)],[.12,.115],'cloth',9,(.55,.6,.5),True,.05),lash((-.2,.98,T+.12),.125,'x',2,.010),lash((.15,1.02,T+.12),.122,'x',2,.010)]
        P+=[barrel((-.38,-1.15,T),.085,.2,'rust',(1.2,1.1,1),9,True)]
    return done('floss%d'%level,P,.8,az=145 if 0 else 35)
def floss1(): return raft(1)
def floss2(): return raft(2)
def floss3(): return raft(3)
def rumpfrest():
    P,D=raft_hull(True); raft_deck(P,D,True); T=D+.13
    P+=[plank((-1.2,-1.1,T),(.4,-1.0,T),.2,.03,wc(.7,1)),plank((-1.1,-.75,T),(1.2,-.55,T-.04),.18,.03,wc(.7,1)),plank((.5,.9,T+.02),(1.5,1.7,.03),.2,.03,wc(.7,1))]
    P+=[stick((1.55,-.4,.09),(1.75,1.9,.1),.14,.12,n=3,seg=8,col=wc(.7,1)),srope([(1.0,-1.5,D+.1),(1.32,-1.6,.14),(1.45,-1.85,.02),(1.7,-1.95,.02),(1.8,-1.7,.02),(1.6,-1.6,.02),(1.55,-1.8,.03)],.015),stick((-.1,.0,D),(.35,.7,1.05),.05,.045,'wood',(.8,.8,.85))]
    P+=[k for c in((-1.35,.8,0),(.5,1.5,.05),(1.4,-1.2,0),(-.4,2.0,0)) for k in tuft(c,.55,.6)]; P+=[quad('fern',(.55,1.1,.1),.8,.55,(.2,0,.4),(.7,.75,.6)),quad('fern',(-1.1,1.5,.3),.6,.4,(-.3,0,1.4),(.7,.75,.6))]
    def moss(p,c): k=max(0,noise.noise(p*1.7+V((4,2,1)))+.15)*min(1,max(0,p.z*3)); return c*(1-k*np.array((.45,.05,.55)))
    return done('rumpfrest',P,.7,fin=lambda o:tint(xf(o,(0,0,-.10),(.03,.05,0)),moss))

# ================= FLUGZEUG =================
ST=[(-5.5,.05,.05,.05,-.27),(-5.34,.34,.30,.34,-.24),(-5.05,.56,.47,.55,-.19),(-4.65,.76,.60,.74,-.12),(-4.25,.90,.70,.88,-.06),(-3.72,1.0,1.02,.98,-.01),(-3.3,1.06,1.09,1.05,0),(-2.85,1.1,1.1,1.1,0)]
NV=29; ST=ST+[(-2.85+8.35*(k+1)/(NV-7),1.1,1.1,1.1,0) for k in range(NV-7)]; NU=24
def fus(u,v,off=0.):
    q=v*NV; i=min(NV-1,int(q+1e-6)); t=q-i; y,w,zt,zb,zc=[lerp(a,b,t) for a,b in zip(ST[i],ST[i+1])]; a=-pi/2-u*2*pi; s,c=math.sin(a),math.cos(a)
    dent=.05*max(0,noise.noise(V((c*1.3,y*.8,s*1.3))+V((5,5,5)))) if y>-3 else 0; k=1+off-dent-(.16*max(0,1-abs(y-1.6)/1.3)*max(0,s)**4)
    return V((c*w*k,y,zc+s*(zt if s>0 else zb)*k))
def alucol(p,u,v):
    n=noise.noise(p*.9+V((1,8,3))); k=.92+.35*n; s=max(0,min(1,(-p.z+.1)*1.1)); return (k*lerp(1,.72,s),k*lerp(1,.62,s),k*lerp(1.0,.5,s))
def flugzeug():
    P=[]; ends=[NV-int(max(0,2.6+3.2*noise.noise(V((i*.55,2.7,0)))+R.randrange(0,2))) for i in range(NU)]
    win={}  # Fensterzellen: Winkelindex (Zellen) links/rechts oberhalb der Mitte
    for j in range(8,26,2): win[(7,j)]=1; win[(16,j)]=1
    ws={(i,4) for i in range(8,16)}; cs={(i,5) for i in(6,7,16,17)}
    miss={(9,15),(10,15),(10,16),(11,16),(9,16),(12,16),(11,15),(18,11),(17,12),(18,12),(17,13),(13,21),(14,21),(14,22),(13,22),(12,22),(15,21),(15,22),(8,20),(7,20),(7,21),(17,25),(16,25),(15,25),(3,18),(4,19),(14,10),(13,10)}
    door={(i,j) for i in(16,17,18,19) for j in(20,21)}
    win={k:1 for k in win if k not in door and k not in miss}
    keep=lambda i,j:(i,j) not in win and (i,j) not in ws and (i,j) not in cs and (i,j) not in miss and (i,j) not in door and j<ends[i]
    P.append(shell(fus,NU,NV,keep,.03,'alu',alucol,.42,True,.42,.13,6.9,11,True,lambda i,j:j>2,set(win)|ws|cs))
    # Fensterhoehlen: Kanten wurden mitverzogen -> Rahmen + dunkles Glas darueber
    def pane(i,j,m=.0,glass=True,c=(.018,.024,.027),fr=(.75,.75,.74),wd=.05):
        u0,u1,v0,v1=i/NU+m/NU,(i+1)/NU-m/NU,(j+m)/NV,(j+1-m)/NV; q=[fus(u0,v0,.012),fus(u1,v0,.012),fus(u1,v1,.012),fus(u0,v1,.012)]; cn=sum(q,V())/4; n=(q[1]-q[0]).cross(q[3]-q[0]).normalized()
        if glass: P.append(mk([p-n*.03 for p in q],[(0,1,2,3)],'glass',None,c,False))
        if wd<.046:
          for k in range(4): P.append(beam([q[k]+(q[k]-cn)*.08,q[(k+1)%4]+(q[(k+1)%4]-cn)*.08],wd,.035,'alu',fr,n))
        else: P.append(mk([p+(p-cn)*.30+n*.004 for p in q]+[p-(p-cn)*.12+n*.02 for p in q],[(k,(k+1)%4,4+(k+1)%4,4+k) for k in range(4)],'alu',None,fr,False))
    for (i,j) in win: pane(i,j,0,R.random()<.7)
    for (i,j) in ws: pane(i,j,0,i not in(9,10),(.03,.04,.045),(.5,.5,.5),.045)
    for (i,j) in cs: pane(i,j,0,i!=16,(.025,.033,.037),(.5,.5,.5),.045)
    P.append(ball(.75,(0,-3.6,.05),'plain',2,(.006,.006,.006),(1,.7,.8)))
    # Zierstreifen, verblichen
    for ua,ub in((5.35/NU,5.8/NU),(18.2/NU,18.65/NU)):
        for a,b in((6,10.8),(13.2,19.6)): P.append(sheet(lambda u,v:fus(lerp(ua,ub,u),lerp(a,b,v)/NV,.012),1,int(b-a)*1,'alu',(.75,.30,.22),.3,4))
    # Spanten und Stringer
    for j,(a0,a1) in {15:(-10,190),17:(-15,195),19:(-20,200),21:(-20,200),23:(-25,205),25:(-20,150),27:(5,200),29:(-20,95)}.items():
        pts=[]
        for k in range(12): a=math.radians(lerp(a0,a1,k/11)); u=((-pi/2-a)/(2*pi))%1; pts.append(fus(u,j/NV,-.055)+(V((U(-.05,.05),U(-.06,.06),U(-.09,.03))) if j>=27 else V()))
        P.append(tube(pts,.034,'alu',4,(.72,.76,.62),True,0,smooth=False))
    for i in(4,6,8,10,12,14,16,18,20): 
        e=U(26.5,29.4); b=[fus((i+.5)/NU,j/NV,-.045) for j in(14,18,22,e-2)]; l=fus((i+.5)/NU,e/NV,-.045)+V((U(-.12,.12),U(-.1,.15),U(-.2,.08))); P.append(beam(b+[l],.05,.022,'alu',(.68,.72,.6),(0,0,1) if 7<i<16 else (1,0,0)))
    # Boden, Sitze, Schott
    P.append(shell(lambda u,v:((.5-u)*-1.98,lerp(-2.6,4.7,v)+.12*math.sin(u*9)*(v>.99),-.42+.02*math.sin(u*8+v*20)),4,10,lambda i,j:(i,j) not in((1,9),(2,9),(3,7)),.03,'alu',lambda p,u,v:(.55,.5,.42),.4,vs=7,us=2))
    P.append(shell(lambda u,v:((u-.5)*1.7,-2.75,lerp(-.8,.85,v)),4,4,lambda i,j:not(i==2 and j<3),.03,'alu',lambda p,u,v:(.4,.4,.38),.5))
    def seat(x,y,rz=0,t=0):
        S=[box((.48,.46,.13),(0,0,.40),'cloth',(.30,.36,.36),bevel=0),box((.47,.11,.62),(0,.25,.74),'cloth',(.28,.34,.35),(-.18,0,0),0),box((.3,.1,.16),(0,.32,1.1),'cloth',(.42,.40,.36),(-.18,0,0),0)]+[tube([(sx*.22,sy*.2,0),(sx*.22,sy*.2,.35)],.016,'metal',4,(.12,.12,.12)) for sx in(-1,1) for sy in(-1,1)]+[box((.04,.36,.04),(sx*.26,.02,.58),'metal',(.06,.06,.06),bevel=0) for sx in(-1,1)]
        return xf(join(S),(x,y,-.42),(t,0,rz))
    P+=[seat(-.6,3.4,.1),seat(.6,2.5,-.2),seat(-.6,2.2),seat(.55,.6),seat(-.58,.7,.05)]
    # lose Kabel
    for k in range(9): i=R.choice([7,9,10,13,14,15,16]); p=fus((i+.5)/NU,U(25,28)/NV,-.07); L=U(.5,1.1); P.append(tube([p,p+V((U(-.1,.1),U(.05,.25),-L*.35)),p+V((U(-.2,.2),U(.1,.45),-L*.8)),p+V((U(-.25,.25),U(.2,.6),-L))],.012,'plain',4,R.choice([(.02,.02,.02),(.10,.02,.015),(.08,.065,.02)])))
    # Fluegelstummel mit Holmen
    for s,L in((1,.95),(-1,1.35)):
        def st(u,v,s=s,L=L):
            a=u*2*pi; c=1.05-.10*v; x=math.cos(a)*c; z=math.sin(a)*(.17-.02*v)*(1 if x<0 else 1-x*.75); return V((s*(.93+L*v+.12*math.sin(a*3)*v),-.35+x*1.0,-.50+z+.06*v))
        fn=st if s<0 else (lambda u,v:st(1-u,v)); P.append(shell(fn,14,3,lambda i,j:not(j==2 and i in(2,3,9,10)),.02,'alu',lambda p,u,v:(.9,.88,.84),.4,True,.3,.08,4.4,1.2))
        for y in(-.95,.1): P.append(beam([(s*.9,y,-.5),(s*(L+.95),y,-.45),(s*(L+1.3),y+.08,-.55)],.05,.2,'alu',(.6,.64,.52)))
    # abgeloeste Bleche und Antenne
    P+=[tube([(0,-1.6,1.08),(.03,-1.5,1.42)],[.03,.015],'alu',5,(.7,.7,.7)),tube([(.03,-1.5,1.42),(.05,1.2,1.1),(.3,3.6,.95)],.006,'plain',3,(.02,.02,.02)),tube([(-.2,-5.2,-.1),(-.28,-5.62,-.1)],[.02,.012],'metal',4,(.1,.1,.1))]
    o=join(P,'flugzeug'); 
    def scorch(p,c): k=max(0,1-(p-V((.5,3.8,.9))).length/2.0); n=max(0,1-(p-V((0,-5.3,-.2))).length/1.3); return c*(1-.7*k)*(1-.45*n)
    tint(o,scorch); xf(o,(0,0,.50),(math.radians(3.2),math.radians(9),0)); cut_below(o,-.35)
    L=[] # Truemmer am Boden
    for x,y,a in((1.9,3.6,.4),(-1.9,2.2,1.2),(1.2,5.3,2.2),(2.1,-.0+1.9,2.7)): w,h=U(.6,1.0),U(.4,.7); L.append(xf(shell(lambda u,v:((u-.5)*w,(v-.5)*h,.06+.12*math.sin(u*3)*v),3,2,th=.02,m='alu',col=lambda p,u,v:(.8,.76,.7),jag=.0),(x,y,.02),(U(-.15,.15),U(-.15,.15),a)))
    def silt(p,c): t=min(1,max(0,(p.z+.05)/.45+.3*noise.noise(p*2))); return c*np.array([lerp(a,1,t) for a in(.75,.62,.48)])
    return done('flugzeug',[o]+L,1.4,fin=lambda o:tint(o,silt),az=40,el=26,size=600)
def foil(c,t): # geschlossenes Profil: u 0..1 -> (y,z), Vorderkante bei -y
    return lambda u:(-math.cos(u*2*pi)*.5*c, math.sin(u*2*pi)*t*.5*(1.25-.75*(-math.cos(u*2*pi)+1)/2*1.3)*c)
def panelwing(L,c0,c1,t,keep,nu=16,nv=14,sweep=.3,bend=0,col=alucol,jag=.35):
    def fn(u,v): c=lerp(c0,c1,v)*(1 if v<.96 else .8); y,z=foil(c,t*(1 if v<.97 else .5))(u); return V((L*v,y+sweep*v+0,z+bend*v*v-.03*max(0,noise.noise(V((v*5,u*4,3))))))
    return shell(lambda u,v:fn(1-u,v),nu,nv,lambda i,j:keep(nu-1-i,j),.02,'alu',col,.4,True,jag,.09,2*c0,L),fn
def fluegel():
    # Wurzel bei x=-3.4 (abgerissen), Spitze x=+3.4, Vorderkante -Y
    miss={(3,0),(4,0),(5,0),(6,0),(4,1),(5,1),(10,0),(11,0),(4,5),(5,5),(5,6),(4,6),(3,9),(6,1),(5,10),(6,10)}
    w,fn=panelwing(6.7,2.15,1.15,.17,lambda i,j:(i,j) not in miss,16,14,.45,.32); P=[w]
    for x in(.0,.35,.7,2.4,2.85,4.5,4.95): # Rippen
        v=x/6.7; pts=[V(fn(u,v))*.985+V((0,0,.0)) for u in np.linspace(.08,.92,10)]; P.append(tube([V((x,p.y,p.z*.9)) for p in pts],.022,'alu',4,(.7,.76,.6),True,0,smooth=False))
    for y in(-.45,.35): P.append(beam([(-.75,y+.05,-.12+U(-.05,.1)),(-.2,y,.0),(1.8,y+.12,0),(3.6,y+.22,.08)],.05,.2,'alu',(.6,.66,.5)))
    P.append(tube([(-.2,.1,.02),(-.5,.0,-.05),(-.75,.15,-.3)],.02,'plain',5,(.03,.03,.03))); P.append(tube([(-.1,-.1,.05),(-.45,-.25,.0),(-.7,-.3,-.25)],.014,'plain',4,(.12,.03,.02)))
    # Klappe haengt
    P.append(xf(shell(lambda u,v:(lerp(0,2.0,v),(u-.0)*.42,.03*math.sin(u*pi)),2,4,th=.035,m='alu',col=lambda p,u,v:(.85,.82,.78),inc=.6),(3.3,.92,.05),(-.55,0,-.06)))
    # Motorgondel mit Sternmotor
    ex=1.75; prof=[(.40,-1.50),(.50,-1.46),(.545,-1.25),(.55,-.9),(.54,-.6),(.48,.0),(.33,.6),(.12,1.05)]
    def nac(u,v): q=v*7; i=min(6,int(q)); r=lerp(prof[i][0],prof[i+1][0],q-i); y=lerp(prof[i][1],prof[i+1][1],q-i); a=-u*2*pi; return V((ex+r*math.cos(a),y,-.06+r*math.sin(a)*(1.0)))
    P.append(shell(nac,16,7,lambda i,j:(i,j) not in{(11,2),(12,2),(12,3),(13,3),(11,3)},.025,'alu',lambda p,u,v:g3((.62 if v<.45 else .85)*(.9+.3*noise.noise(p*2))),.3,True,.25,.06,3.4,2.6))
    P+=[xf(lathe([(.38,0),(.001,0.0)],'plain',14,(.01,.01,.01)),(ex,-1.05,-.06),(pi/2,0,0)),xf(lathe([(.17,0),(.17,.2),(.10,.32),(.06,.45)],'metal',10,(.10,.10,.095)),(ex,-1.1,-.06),(pi/2,0,0))]
    for k in range(9): a=k*2*pi/9; d=V((math.cos(a),0,math.sin(a))); c=V((ex,-1.22,-.06)); P+=[tube([c+d*.14,c+d*.36],[.07,.062],'metal',7,(.055,.052,.05)),tube([c+d*.2+V((.0,-.09,0)),c+d*.36+V((0,-.09,0))],.012,'metal',4,(.2,.19,.17))]
    hub=V((ex,-1.68,-.06)); P+=[xf(lathe([(.001,0),(.125,0),(.115,.1),(.07,.2),(.001,.24)],'metal',10,(.16,.15,.14)),hub+V((0,.10,0)),(pi/2,0,0))]
    for k,(a,L,bk) in enumerate(((2.0,1.45,-.10),(2.0+2.094,.95,.75),(2.0+4.189,1.0,.9))): # verbogene Blaetter
        d=V((math.cos(a),0,math.sin(a))); s=V((-d.z,0,d.x)); vs_=[]
        def bl(u,v,d=d,s=s,L=L,bk=bk): w=.05+.17*math.sin(min(1,v*1.25+.12)*pi*.62); tw=.9-.6*v; q=v**1.8*bk; return hub+d*(.08+L*v*(1-.18*abs(bk)*v))+(s*math.cos(tw)+V((0,1,0))*math.sin(tw))*(u-.5)*2*w*.8*(1 if v<.97 else .5)+V((0,q*.75,0))
        P.append(shell(bl,2,8,th=.028,m='metal',col=lambda p,u,v:(.045,.045,.045) if v<.86 else (.42,.30,.07),inc=1)); 
    P.append(tube([(ex+.42,-.75,-.42),(ex+.5,-.2,-.5),(ex+.5,.2,-.48)],.06,'rust',7,(1.1,1,.9)))
    for x,c in((.0,0),): pass
    P.append(sheet(lambda u,v:V(fn(lerp(.36,.14,u),lerp(.72,.86,v)))+V((0,0,.012)),3,2,'alu',(.75,.30,.22),.6,.9)) # Farbfeld
    o=join(P,'fluegel')
    def soot(p,c): return c*(1-.6*max(0,1-(p-V((ex,.1,.4))).length/1.1)*(1 if p.z>.2 else .5))
    tint(o,soot); xf(o,(-3.1,-.0,.44),(math.radians(5),math.radians(3),0)); cut_below(o,-.4)
    return done('fluegel',o,1.0,fin=lambda o:grime(o,-.1,.35,.6,(1,.85,.68)),az=30,el=32,size=600)
def heck():
    P=[]; W=[]
    # Rumpfkonus: y -2.2 (abgerissen, vorn) .. +2.0 (Ende)
    def con(u,v): a=-pi/2-u*2*pi; r=lerp(.88,.16,v**.85); return V((r*.92*math.cos(a),-2.3+4.3*v,.45*v+r*math.sin(a)))
    ends=[int(max(0,1.3+2.2*noise.noise(V((i*.7,9,1))))) for i in range(16)]
    P.append(shell(con,16,11,lambda i,j:j>=ends[i] and (i,j) not in{(6,3),(7,3),(6,4),(11,4),(11,5)},.025,'alu',alucol,.4,True,.35,.10,5,4.3))
    for v in(.0,.13,.27,.4): P.append(tube([con(u,v)*.97+V((0,0,.0)) for u in np.linspace(.04,.96,13)],.026,'alu',4,(.68,.74,.58),True,0,smooth=False))
    for i in(2,5,7,9,11,14): p=con(i/16,.02); P.append(beam([con(i/16,.5)*.98,con(i/16,.25)*.97,p*.97,p+V((U(-.12,.12),-U(.1,.4),U(-.15,.1)))],.045,.02,'alu',(.66,.72,.58),(0,0,1) if 5<=i<=11 else (1,0,0)))
    # Seitenleitwerk
    f,fn=panelwing(2.15,1.75,.85,.12,lambda i,j:(i,j) not in{(4,5),(5,5),(5,6),(12,2),(11,2)},14,9,.62,0,lambda p,u,v:alucol(p,u,v)); xf(f,(0,0,0),(0,-pi/2,0)); xf(f,(0,.95,.5)); P.append(f)
    P.append(xf(sheet(lambda u,v:V(fn(lerp(.40,.10,u),lerp(.58,.8,v)))+V((0,0,.012)),3,2,'alu',(.75,.30,.22),.8,.6),(0,0,0),(0,-pi/2,0))); xf(P[-1],(0,.95,.5))
    P.append(xf(sheet(lambda u,v:V(fn(lerp(.90,.60,u),lerp(.58,.8,v)))+V((0,0,-.012)),3,2,'alu',(.75,.30,.22),.8,.6),(0,0,0),(0,-pi/2,0))); xf(P[-1],(0,.95,.5))
    # Hoehenleitwerk: eine Seite ganz, eine abgebrochen
    h,_=panelwing(2.2,1.25,.7,.11,lambda i,j:(i,j) not in{(3,5),(4,5),(4,4)},14,8,.35,.05); xf(h,(.1,1.25,.42),(0,-.04,.02)); P.append(h)
    h,_=panelwing(1.2,1.25,1.0,.11,lambda i,j:not(j==4 and i in(2,3,4,9,10,11)),14,5,.2,-.12,jag=.45); h=xf(h,(0,0,0),(0,pi,0)); xf(h,(-.1,1.25,.42)); P.append(h); P.append(beam([(-.8,1.3,.42),(-1.5,1.38,.36),(-1.75,1.4,.2)],.04,.1,'alu',(.62,.68,.52)))
    for k in range(4): a=con(U(.3,.7),.03); P.append(tube([a,a+V((U(-.1,.1),-.25,-.2)),a+V((U(-.2,.2),-.45,-.6))],.011,'plain',4,(.03,.02,.02)))
    P.append(tube([(0,1.0,2.62),(.02,.7,2.7)],.012,'metal',4,(.1,.1,.1)))
    o=join(P,'heck'); xf(o,(0,0,0),(math.radians(-7),math.radians(27),0)); xf(o,(-.45,-.15,.50)); cut_below(o,-.4)
    return done('heck',o,1.2,fin=lambda o:grime(o,-.1,.4,.6,(1,.85,.68)),size=600)

# ================= SCHIFFSWRACK =================
SU,SV=22,30
def hull(u,v,off=0.):
    """u 0..1: Deckskante +x -> Kiel -> Deckskante -x ; v 0 = Bug (-Y) .. 1 = Bruchkante"""
    x=1-2*u; t=abs(x); sg=1 if x>=0 else -1; t=min(1,t*1.12-.12) if t>.107 else 0; bot=1-min(1,abs(x)/.107)
    s=v; q=min(1,s/.5); B=3.35*(1-(1-q)**2.3); p=lerp(.85,.16,min(1,s/.42)); w=B*(max(t,.0)**p if t>0 else 0)
    if t==0: w=0
    H=5.0+1.35*(1-s)**3; fl=lerp(.35,0,min(1,s/.4)); y=-11+22*s+2.6*(1-t)*(1-s)**5
    n=noise.noise(V((sg*3,s*9,t*4))); w=max(0,w+(.09*n if s>.05 else 0)+off); w=max(w,.03 if t>0 else 0); return V((sg*w,y,t*H))
def hh(s): return 5.0+1.35*(1-s)**3
def hw(s,t=1.): q=min(1,s/.5); return 3.35*(1-(1-q)**2.3)*t**lerp(.85,.16,min(1,s/.42))
def rustcol(p,u,v):
    n=noise.noise(p*.45+V((9,2,4))); m=noise.noise(p*1.3); wl=2.35+.0*p.y
    k=.92+.45*n+.25*m
    if p.z>wl+.25: return (k*.80,k*.92,k*1.10) if n>-.12 else (k*1.35,k*1.0,k*.85)
    if p.z>wl-.35: return (k*.55,k*.55,k*.55)
    return (k*1.25,k*.72,k*.62)
def schiffswrack():
    P=[]; hole=set()
    def burst(i0,j0,ri,rj,sd):
        i0,j0,ri,rj=i0*SU/26,j0*SV/34,ri*SU/26,rj*SV/34
        for i in range(SU):
            for j in range(SV):
                d=((i+.5-i0)/ri)**2+((j+.5-j0)/rj)**2+.75*noise.noise(V((i*.7,j*.7,sd)))
                if d<1: hole.add((i,j))
    burst(5.2,17,3.6,4.8,1.3); burst(20,24,2.6,3.2,4.1); burst(3.5,27.5,1.6,2,7.7); burst(21.5,12,1.4,1.7,2.2); burst(8.4,24,1.3,1.6,5.); hole|={(7,9),(2,11)}
    ends=[SV-int(max(0,2.2+4.2*noise.noise(V((i*.38,5.5,0)))+R.randrange(0,2))) for i in range(SU)]
    P.append(shell(hull,SU,SV,lambda i,j:(i,j) not in hole and j<ends[i],.05,'rust',rustcol,.38,False,.42,.32,13,22,True,lambda i,j:j>8 or i<4 or i>=SU-4))
    # Spanten hinter Loechern und an der Bruchkante
    for j in [12,14,16,18,20,22,24,26,28,30,32,33.6]:
        v=j/34; e=j>31
        for a,b in((.0,.45),(1.,.55))[:1 if j<20 and j!=16 else 2]:
            pts=[hull(lerp(a,b,k/6),v,-.12)+(V((U(-.12,.12),U(-.2,.25),U(-.1,.1))) if e else V()) for k in range(7)]
            P.append(beam(pts,.16,.07,'rust',(.7,.62,.58),(1,0,0)))
    for u in(.07,.17,.28,.72,.83,.93): P.append(beam([hull(u,j/34,-.1) for j in(11,16,21,26,31)]+[hull(u,33.2/34,-.1)+V((U(-.2,.2),U(0,.5),U(-.5,.1)))],.10,.07,'rust',(.62,.55,.5),(0,0,1)))
    # Deck (unterhalb der Schanz) mit Ladeluke und Loechern
    dz=lambda s:hh(s)-(.75 if s<.36 else .12)
    def deck(u,v): s=lerp(.035,.985,v); w=hw(s,.93)-.04; return V(((u-.5)*2*w,-11+22*s,dz(s)-.18*math.exp(-((u-.6)**2)*9)*max(0,math.sin((s-.5)*6))))
    dm={(5,18),(5,19),(6,18),(6,17),(1,21),(2,21),(1,22),(6,22),(7,21),(0,9),(6,12)}
    P.append(shell(deck,8,24,lambda i,j:not(2<=i<6 and 10<=j<15) and (i,j) not in dm and not(j==23 and i in(1,2,5)) ,.05,'rust',lambda p,u,v:g3(.95+.4*noise.noise(p*.8),1,.92,.88),.4,False,.3,.1,6.5,21,True,lambda i,j:j>14 or 1<i<6))
    y0,y1=-11+22*lerp(.035,.985,10/24),-11+22*lerp(.035,.985,15/24); zz=dz(.5) # Lukensuell
    for a,b in(((-1.62,y0),(1.62,y0)),((1.62,y0),(1.62,y1)),((1.62,y1),(-1.62,y1)),((-1.62,y1),(-1.62,y0))): P.append(beam([(a[0],a[1],zz+.22),(b[0],b[1],zz+.22)],.09,.62,'rust',(1.15,1.0,.9)))
    for k,(y,r) in enumerate(((y0+.4,.04),(y0+1.15,-.1),(y1-.45,.22))): P.append(plank((-1.75,y,zz+.57),(1.72,y+r,zz+.57-abs(r)*2),.62,.07,wc(.8,1.1,1),rag=.06,n=2,bend=.03))
    P.append(beam([(-1.4,-1.0+y0*0+1.5,zz-1.9),(1.7,2.4,zz-2.4)],.3,.1,'rust',(.6,.55,.5)))
    # Zwischendeck an der Bruchkante, Schott
    P.append(shell(lambda u,v:((u-.5)*2*(3.2),lerp(5.6,10.6,v)+.3*math.sin(u*9)*(v>.9),2.5-.3*v*v*u),6,6,lambda i,j:(i,j) not in{(1,5),(2,5),(4,5),(4,4)},.05,'rust',lambda p,u,v:(.7,.62,.56),.5,False,.3,.12,6.5,5))
    P.append(shell(lambda u,v:((u-.5)*2*3.15*(.75+.25*min(1,v*4)),5.5,lerp(.1,4.8,v)),6,5,lambda i,j:not(i==4 and j in(2,3)),.05,'rust',lambda p,u,v:(.62,.56,.52),1,us=6.4,vs=4.6))
    # Reling: hinten auf Deckskante, teils weggebogen; Schanzkleid vorn gehoert zum Rumpf
    for sg in(1,-1):
        S=[.38,.43,.48,.53,.58,.63,.68,.73,.78,.83,.88,.93]; T=[]
        for k,s in enumerate(S):
            bad=(sg>0 and k in(3,4,5)) or (sg<0 and k in(8,9)); b=V((sg*(hw(s)-.06),-11+22*s,hh(s)-.05)); t=b+(V((sg*U(.3,.7),U(-.1,.1),U(.25,.6))) if bad else V((sg*U(-.04,.04),0,.95))); T.append((b,t))
            if not(sg>0 and k==4): P.append(tube([b,t],.03,'rust',3,(1.2,1.1,1.05),True,0,smooth=False))
        for f in(.52,1.): 
            for a,b in((0,4),(5,len(T))) if sg>0 else ((0,len(T)),): P.append(tube([q[0].lerp(q[1],f) for q in T[a:b]],.024,'rust',3,(1.3,1.2,1.15),True,0,smooth=False))
    # Oberkante Schanz vorn, Stevenrohr
    for a,b in((0.,0.),(1.,1.)): P.append(tube([hull(a,j/34) for j in range(0,13,2)],.06,'rust',5,(1.0,.9,.85)))
    # Aufbau-Rest
    hy0,hy1=5.7,9.1; hx=2.15; z0=dz(.85); wh=2.25; WP=(.30,.30,.265)
    def wcol(p,u,v): n=noise.noise(p*1.1+V((3,3,3))); s=max(0,1-v*2.5)+max(0,n)*1.4; s=min(1,s); return tuple(lerp(a,b,s) for a,b in zip(WP,(.16,.075,.04)))
    def wallp(a,b,nu,nv,keep): a,b=V(a),V(b); P.append(shell(lambda u,v:a.lerp(b,u)+UP*wh*v+V((.05*math.sin(v*4+u*7),.05*math.sin(u*9),0)),nu,nv,keep,.05,'skin',wcol,.35,False,.18,.08,(b-a).length,wh))
    wallp((-hx,hy0,z0),(hx,hy0,z0),9,4,lambda i,j:not(j==2 and i in(1,3,5,7)) and not(i==4 and j<3 and 0))
    wallp((hx,hy0,z0),(hx,hy1,z0),7,4,lambda i,j:not(j==2 and i in(1,3)) and not(i==5 and j<3) and not(i==6 and j>1))
    wallp((-hx,hy1,z0),(-hx,hy0,z0),7,4,lambda i,j:not(j==2 and i in(3,5)) and not(i<2 and j>=2-i))
    P.append(shell(lambda u,v:((u-.5)*2*(hx+.3),lerp(hy0-.35,hy1+.1,v),z0+wh+.02-.55*max(0,v-.45)*(1.2-u)*1.6-.05*math.sin(u*7)),7,6,lambda i,j:(i,j) not in{(0,5),(1,5),(2,5),(5,5),(1,4),(4,2)},.06,'rust',lambda p,u,v:(1.0,.92,.88),.4,False,.35,.15,5,4))
    P.append(ball(1.,(0,7.3,z0+.9),'plain',1,(.008,.007,.006),(1.7,1.2,.8)))
    P+=[tube([(-1.3,8.0,z0+wh-.1),(-1.4,8.1,z0+wh+.9)],[.36,.34],'rust',10,(1.1,.95,.85)),tube([(1.4,6.2,z0+wh),(1.45,6.25,z0+wh+.75),(1.45,5.95,z0+wh+.95)],[.13,.13,.18],'rust',8,(1.2,1.1,1))]
    # Ladebaum
    my=4.35; mz=dz(.7); P+=[tube([(0,my,mz-.1),(.12,my+.05,mz+1.9),(.35,my+.1,mz+3.2)],[.17,.14,.10],'rust',8,(1.0,.92,.88)),tube([(.02,my-.2,mz+.5),(-.9,my-2.6,mz+1.3),(-2.1,my-5.2,mz+1.25)],[.09,.085,.06],'rust',6,(1.1,.95,.85)),tube([(.33,my+.1,mz+3.1),(-1.0,my-2.6,mz+2.0),(-2.05,my-5.1,mz+1.3)],.018,'plain',4,(.03,.025,.02)),tube([(-2.05,my-5.1,mz+1.25),(-2.2,my-5.2,mz+.4),(-2.6,my-5.2,mz+.05)],.018,'plain',4,(.03,.025,.02)),tube([(.3,my+.1,mz+2.9),(2.6,my+2.5,mz+.1)],.016,'plain',4,(.03,.025,.02))]
    # Bug: Winde, Poller, Anker mit Kette
    bz=dz(.17); P+=[xf(lathe([(.3,-.5),(.3,-.42),(.16,-.4),(.16,.4),(.3,.42),(.3,.5)],'rust',10,(1,.9,.85)),(0,-6.6,bz+.4),(0,pi/2,0)),box((.3,.6,.4),(.65,-6.6,bz+.2),'rust',(1.1,1,.9)),box((.3,.6,.4),(-.65,-6.6,bz+.2),'rust',(1.1,1,.9))]
    for x,y in((-1.5,-5.4),(1.5,-5.4),(-.7,-8.2),(.7,-8.2)): P+=[cyl(.12,.45,(x,y,dz((y+11)/22)),'rust',8,(1.1,1,.95)),cyl(.12,.45,(x,y+.4,dz((y+11)/22)),'rust',8,(1.1,1,.95))]
    for sg in(1,-1):
        u=.5-sg*.36; h=hull(u,.135)+V((sg*.06,0,0)); n=V((sg,-.55,-.35)).normalized(); P.append(xf(lathe([(.17,0),(.26,.03),(.24,.1),(.13,.1),(.12,.02)],'rust',10,(.6,.55,.5)),h,n.to_track_quat('Z','Y').to_euler()))
        if sg>0:
            a=h+n*.12; b=a+V((.12,-.05,-1.5)); P.append(tube([a,a+V((.12,-.03,-.4)),b],.045,'rust',5,(.8,.65,.55),jitter=.3)); P+=[tube([b,b+V((0,0,-1.0))],.075,'rust',6,(.9,.75,.65)),tube([b+V((-.1,-.55,-.65)),b+V((0,-.3,-.98)),b+V((0,0,-1.1)),b+V((0,.3,-.98)),b+V((-.1,.55,-.65))],[.03,.09,.11,.09,.03],'rust',6,(.9,.75,.65)),tube([b+V((0,-.28,-.05)),b+V((0,.28,-.05))],.04,'rust',5,(.9,.75,.65))]
    # Bewuchs/Tang-Vorhaenge
    o=join(P,'schiffswrack')
    def streak(p,c):
        s=noise.noise(V((p.x*1.5,p.y*1.6,p.z*.12)))*max(0,min(1,(p.z-1)/2)); c=c*(1-.5*max(0,s)*np.array((.3,.75,1)))
        t=min(1,max(0,(p.z-1.35)/1.0+.4*noise.noise(p*1.2))); return c*np.array([lerp(a,1,t) for a in(.5,.62,.42)])
    tint(o,streak); xf(o,(-.2,0,-1.25),(math.radians(-2.2),math.radians(13),0)); cut_below(o,-.45)
    L=[]
    for x,y,a,w,h in((4.6,.6,.3,1.8,1.1),(4.9,2.6,1.4,1.3,.9),(1.5,11.6,.8,1.9,1.2),(-3.9,8.9,2.2,1.4,1)): L.append(xf(shell(lambda u,v:((u-.5)*w,(v-.5)*h,.1+.25*math.sin(u*3+a)*v),4,3,lambda i,j:(i,j)!=(0,2),.04,'rust',lambda p,u,v:(1,.8,.7),.5,False,.3,.05),(x,y,.0),(U(-.2,.2),U(-.2,.2),a)))
    L+=[beam([(3.6,2.2,.1),(5.4,3.6,.25)],.16,.08,'rust',(.8,.7,.6)),beam([(4.2,-1.2,.02),(5.6,-.4,.5)],.14,.08,'rust',(.8,.7,.6))]
    return done('schiffswrack',[o]+L,2.6,.9,20,az=42,el=26,size=600)

# ================= ORTE AN LAND =================
CON=(.165,.16,.142)
def station():
    P=[]; X,Y=2.35,1.85; H0=1.0; H=2.35; HR=3.05
    ccol=lambda p,u,v:tuple(k*(.85+.4*noise.noise(p*1.2)-.25*max(0,noise.noise(V((p.x*3,p.y*3,p.z*.4))))) for k in CON)
    P.append(box((5.0,4.0,.3),(0,0,-.02),'skin',g3(.8,*CON),bevel=.03)); P+=[box((1.3,.5,.16),(-.55,-2.2,.02),'skin',g3(.75,*CON),(0,.02,.03),.03)]
    def cw(a,b,L,keep,h0=.0,h1=H0,nv=3):
        a,b=V(a),V(b); P.append(shell(lambda u,v:a.lerp(b,u)+UP*lerp(h0,h1,v),max(2,int(L/.42)),nv,keep,.16,'skin',ccol,.55,False,.12,0,L,h1-h0))
    dx0,dx1=-1.0,-.1
    cw((-X,-Y,.12),(dx0,-Y,.12),1.35,lambda i,j:1); cw((dx1,-Y,.12),(X,-Y,.12),2.45,lambda i,j:not(i==4 and j==2)); cw((X,-Y,.12),(X,Y,.12),3.7,lambda i,j:1); cw((X,Y,.12),(-X,Y,.12),4.7,lambda i,j:not(i in(7,8) and j==2)); cw((-X,Y,.12),(-X,-Y,.12),3.7,lambda i,j:1)
    P.append(shell(lambda u,v:((u-.5)*2*(X-.05),(v-.5)*2*(Y-.05),.16),2,2,th=.02,m='wood',col=lambda p,u,v:(.5,.5,.55)))
    # Bretterschalung waagerecht
    def boards(a,b,nrm,holes=(),top=lambda z:0,z0=H0+.14,z1=H+.12):
        a,b=V(a),V(b); L=(b-a).length; d=(b-a)/L; z=z0+.07; nrm=V(nrm)
        while z<z1:
            seg=[(top(z),L-top(z))]
            for h0,h1,q0,q1 in holes:
                if q0<z<q1: seg=[s for x0,x1 in seg for s in((x0,min(x1,h0)),(max(x0,h1),x1)) if s[1]-s[0]>.05]
            for x0,x1 in seg:
                if x1-x0<.1: continue
                if R.random()<.012: continue
                e=.35 if R.random()<.06 and x1-x0>1.2 else 0; P.append(plank(a+d*(x0-.03*(x0<.01))+UP*z,a+d*(x1+.03*(x1>L-.01)-e)+UP*(z-(.0 if not e else .05)),.024,.158,wc(.75,1.5,1.0),(nrm*.12+UP).normalized(),.015,.006,2 if x1-x0>1 else 1))
            z+=.148
    P+=[sheet(lambda u,v:(lerp(a[0],b[0],u),lerp(a[1],b[1],u),lerp(1,H+.05,v)),1,1,'cloth',(.03,.03,.03)) for a,b in(((X-.09,-Y,),(X-.09,Y)),((X,Y-.09),(-X,Y-.09)),((-X+.09,Y),(-X+.09,-Y)),((dx1+.05,-Y+.09),(X,-Y+.09)),((-X,-Y+.09),(dx0,-Y+.09)))]
    wf=(1.45,2.35,1.25,2.0); ox=X+wf[0]-X; 
    boards((-X,-Y,0),(X,-Y,0),(0,-1,0),[(1.35,2.25,0,2.15),(3.0,3.95,1.3,2.02)]); boards((X,-Y,0),(X,Y,0),(1,0,0),[(1.35,2.35,1.3,2.02)]); boards((X,Y,0),(-X,Y,0),(0,1,0)); boards((-X,Y,0),(-X,-Y,0),(-1,0,0),[(1.35,2.35,1.3,2.02)])
    # Giebelbretter an +-X (First entlang X)
    for s in(1,-1):
        tp=lambda z:max(0,(z-H-.05)/(HR-H)*Y)
        boards((s*X,-Y*s,0),(s*X,Y*s,0),(s,0,0),(),tp,H+.13,HR-.1); P.append(mk([(s*(X-.05),-Y,H),(s*(X-.05),Y,H),(s*(X-.05),0,HR-.05)],[(0,1,2) if s>0 else (2,1,0)],'cloth',None,(.03,.03,.03),False))
    for x in(-X,X):
        for y in(-Y,Y): P.append(plank((x*1.005,y*1.005,.1),(x*1.005,y*1.005,H+.15),.19,.19,wc(.8,1.1,1),(0,1,0),.0,.0,1))
    # Fenster mit Laeden
    def window(c,ax,w=.95,h=.72,sh=(.9,.35),glass=True):
        c=V(c); ax=V(ax); n=ax.cross(UP); fr=wc(.9,1.2,1)
        P.append(mk([c-ax*w/2-UP*h/2-n*.05,c+ax*w/2-UP*h/2-n*.05,c+ax*w/2+UP*h/2-n*.05,c-ax*w/2+UP*h/2-n*.05],[(0,1,2,3)],'glass',None,(.012,.018,.02),False))
        for a,b in((-w/2,None),(w/2,None),(0,None)): P.append(plank(c+ax*a-UP*h/2,c+ax*a+UP*h/2,.06 if a else .035,.07 if a else .03,fr,n,.0,.0,1))
        for q in(-h/2,h/2,0): P.append(plank(c-ax*(w/2+.05)+UP*q,c+ax*(w/2+.05)+UP*q,.08 if q else .03,.06 if q else .03,fr,UP,.0,.0,1))
        for s,an in((-1,sh[0]),(1,sh[1])):
            if an is None: continue
            hinge=c+ax*s*(w/2+.02)+n*.06; d=(ax*-s*math.cos(an)+n*math.sin(an)) # an=0 zu, pi offen
            for k in range(3): p=hinge+d*(.08+k*.155); P.append(plank(p-UP*(h/2+.03+U(-.01,.01)),p+UP*(h/2+.03),.145,.022,(.55*U(.8,1.2),.72*U(.85,1.15),.72),d.cross(UP),.01,.0,1))
            for q in(-.22,.22): P.append(plank(hinge+UP*q+d*.01+d.cross(UP)*.02,hinge+UP*q+d*.46+d.cross(UP)*.02,.024,.06,(.5,.62,.62),UP,0,0,1))
    window((-X+3.475,-Y-.03,1.66),(1,0,0),sh=(2.7,1.9)); window((X+.03,0,1.66),(0,1,0),.98,sh=(.15,2.5)); window((-X-.03,0,1.66),(0,-1,0),.98,sh=(2.8,None))
    # Tuer, halb offen, und Rahmen
    P+=[plank((dx0,-Y-.02,.12),(dx0,-Y-.02,2.18),.09,.16,wc(.9,1.1,1),(0,1,0),0,0,1),plank((dx1,-Y-.02,.12),(dx1,-Y-.02,2.18),.09,.16,wc(.9,1.1,1),(0,1,0),0,0,1),plank((dx0-.06,-Y-.03,2.2),(dx1+.06,-Y-.03,2.2),.16,.10,wc(.9,1.1,1),UP,0,0,1)]
    an=1.05; hg=V((dx0+.05,-Y-.06,0)); d=V((math.cos(an),-math.sin(an),0)); nn=d.cross(UP)
    for k in range(5): p=hg+d*(.08+.162*k); P.append(plank(p+UP*(.18+(U(.0,.2) if k==3 else 0)),p+UP*2.12,.155,.03,(.5*U(.8,1.2),.66*U(.85,1.15),.66),nn,.01,0,1))
    for z in(.45,1.75): P.append(plank(hg+d*.02+nn*.03+UP*z,hg+d*.8+nn*.03+UP*z,.03,.11,(.5,.62,.62),UP,0,0,1))
    P.append(ball(.028,hg+d*.72+nn*.04+UP*1.1,'metal',1,(.12,.09,.05)))
    P.append(sheet(lambda u,v:(lerp(dx0+.05,dx1-.05,u),-Y+.35,lerp(.16,2.18,v)),1,1,'cloth',(.02,.02,.02)))
    # Wellblechdach: First entlang X
    n=6; W=5.5/n
    for s in(1,-1):
        for k in range(n):
            if (s,k)==(1,4): continue
            x0=-2.75+k*W; lif=(.0,.0,0)[0]; dr=.0; tone=U(.85,1.25); lo=2.28+U(-.05,.1); bent=.16 if (s,k)in((-1,5),(1,1)) else 0
            def fn(u,v,x0=x0,lo=lo,bent=bent,k=k,s=s): y=lerp(lo,-.03,v); return V((x0+(W+.05)*u,(-1 if s<0 else 1)*y,HR+.14-(HR-H+.05)*(y/2.0)+.028*math.cos(u*2*pi*4)+.012*(k%2)+bent*(1-v)**2*u))
            f=fn if s<0 else (lambda u,v,fn=fn:fn(1-u,v)); P.append(shell(f,16,2,th=.012,m='rust',col=lambda p,u,v:(tone*1.15,tone*1.1,tone*1.1),inc=.5))
    P.append(xf(shell(lambda u,v:((u-.5)*W,(v-.5)*2.1,.028*math.cos(u*2*pi*4)+.1*v),16,2,th=.012,m='rust',col=lambda p,u,v:(1.1,.9,.8)),(2.72,1.15,.42),(math.radians(-3),math.radians(62),.04))) # herabgefallenes Blech lehnt an der Wand
    for k in range(5): x=-2.4+k*1.2; P+=[plank((x,s*2.15,H+.06),(x,0,HR+.05),.07,.11,wc(.7,1,1),UP,0,0,1) for s in(1,-1)]
    P.append(shell(lambda u,v:(lerp(-2.8,2.8,v),(u-.5)*.5,HR+.24-abs(u-.5)*.34),2,6,lambda i,j:(i,j)!=(1,4),.012,'rust',lambda p,u,v:(1.2,1.1,1.05),.5,us=.5,vs=5.6)) if 0 else P.append(tube([(-2.8,0,HR+.17),(0,0,HR+.15),(2.8,0,HR+.17)],.075,'rust',6,(1.1,1,.95)))
    # Schild ohne Text, Wetterinstrumente, Rohr, Kabel
    P+=[plank((.0,-Y-.10,2.42),(1.15,-Y-.12,2.36),.03,.30,(.95,1.0,1.0),UP,.01,.0,1),plank((.05,-Y-.125,2.42),(1.1,-Y-.142,2.365),.008,.20,(1.5,1.45,1.25),UP,.02,0,1),plank((.10,-Y-.135,2.40),(.42,-Y-.14,2.385),.008,.10,(.75,.34,.25),UP,.01,0,1)]
    mx,myy=1.9,.0; P+=[tube([(mx,myy,HR),(mx+.02,myy,HR+1.35)],[.03,.022],'metal',6,(.10,.09,.08)),tube([(mx-.3,myy,HR+1.2),(mx+.35,myy,HR+1.2)],.012,'metal',4,(.1,.09,.08))]
    for k in range(3): a=k*2.094+.3; d=V((math.cos(a),math.sin(a),0)); c=V((mx+.02,myy,HR+1.36)); P+=[tube([c,c+d*.2],.008,'metal',4,(.12,.11,.10)),xf(lathe([(.001,-.05),(.045,-.03),(.055,.02),(.04,.0),(.001,-.03)],'metal',7,(.25,.24,.22)),c+d*.22,(pi/2,0,a))]
    P.append(mk([(mx+.35,0,HR+1.12),(mx+.62,0,HR+1.06),(mx+.62,0,HR+1.36),(mx+.35,0,HR+1.28)],[(0,1,2,3),(3,2,1,0)],'metal',None,(.2,.07,.05),False)); P.append(tube([(mx-.3,0,HR+1.2),(mx-.42,0,HR+1.2)],[.03,.003],'metal',5,(.12,.11,.1)))
    P+=[tube([(-1.7,.7,HR-.35),(-1.7,.7,HR+.55)],.09,'rust',8,(1,.9,.85)),xf(lathe([(.17,0),(.001,.12)],'rust',8,(1.1,1,.9)),(-1.7,.7,HR+.6)),tube([(mx,0,HR+.9),(3.2,-.9,2.6),(4.0-1.3,-1.6,.3)],.010,'plain',4,(.02,.02,.02))]
    P+=[barrel((-2.05,-2.32,0),.28,.85,'rust',(1.0,1.05,1.15),14,True),crate((1.55,-2.25,.0),(.6,.45,.4),.2,.9),plank((1.0,-2.12,.1),(1.05,-1.93,1.25),.16,.03,wc()),plank((.75,-2.15,.1),(.88,-1.93,1.1),.14,.03,wc())]
    P+=[k for c in((-2.6,-.8,0),(-2.55,1.5,0),(2.6,-1.4,0),(.8,2.1,0),(2.6,.4,0),(-1.4,-2.2,0)) for k in tuft(c,.5,.6)]
    P+=[quad('fern',(x,y,z),w,h,(rx,0,rz),(.6,.65,.5)) for x,y,z,w,h,rx,rz in((-2.45,-1.2,.2,.7,1.2,.05,1.6),(-2.46,-.6,.1,.8,1.0,-.05,1.5),(-1.9,-1.93,.05,.6,.9,.05,0),(2.45,1.6,.1,.7,1.3,0,1.6))]
    return done('station',P,1.4,fin=lambda o:grime(o,.1,.75,.55,(.85,.95,.7)),az=33,size=600)
def funkmast():
    P=[]; H=9.0
    def w(z): return lerp(.55,.17,z/H)
    lg=[[(sx*w(z)+.012*z*z*.12,sy*w(z),z) for z in(-.1,2.9,6.0,H)] for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
    P+=[beam(p,.07,.07,'rust',(1.0,.92,.88),(sx,.01,0)) for p,(sx,_) in zip(lg,((-1,0),(1,0),(1,0),(-1,0)))]
    off=lambda z:.012*z*z*.12; Z=[0]; 
    while Z[-1]<H-.3: Z.append(min(H,Z[-1]+lerp(1.15,.62,Z[-1]/H)))
    C=((-1,-1),(1,-1),(1,1),(-1,1))
    for i,(a,b) in enumerate(zip(Z,Z[1:])):
        for k in range(4):
            p,q=C[k],C[(k+1)%4]; A=V((p[0]*w(a)+off(a),p[1]*w(a),a)); B=V((q[0]*w(b)+off(b),q[1]*w(b),b)); T=V((p[0]*w(b)+off(b),p[1]*w(b),b))
            if (i,k) in((3,1),): B=A.lerp(B,.6)+V((.25,-.2,-.3))
            P.append(tube([A,B] if (i+k)%2 else [V((q[0]*w(a)+off(a),q[1]*w(a),a)),T],.018,'rust',3,g3(U(.8,1.2),1,.9,.85),False,0,smooth=False)); P.append(tube([T,B if (i,k)!=(3,1) else V((q[0]*w(b)+off(b),q[1]*w(b),b))],.016,'rust',3,(1,.9,.85),False,0,smooth=False))
    ox=off(H); P+=[box((.5,.5,.05),(ox,0,H),'rust',(1.1,1,.9)),tube([(ox,0,H),(ox+.03,0,H+1.1)],[.03,.012],'metal',5,(.12,.10,.09)),box((1.3,1.3,.35),(0,0,.03),'skin',CON,(0,0,.05),.06)]
    for z,dy,rr in((H-.8,-.25,.0),(H-1.9,.25,2.2)): P.append(xf(lathe([(.001,0),(.2,.04),(.33,.13),(.32,.14),(.19,.055),(.001,.015)],'metal',12,(.22,.21,.19)),(off(z)+.05,dy,z),(pi/2 if dy<0 else -pi/2,0,rr*.1)))
    for z in(7.9,): P+=[tube([(off(z)-1.0,0,z),(off(z)+1.05,0,z+.08)],.022,'metal',5,(.13,.11,.1))]+[tube([(off(z)+x,-.42,z+.03),(off(z)+x+(.12 if x>.6 else 0),.42,z+.03-(.15 if x>.6 else 0))],.012,'metal',4,(.15,.13,.12)) for x in(-.95,-.6,.6,.95)]
    for k,a in enumerate((.5,2.6,4.7)): # Abspannseile
        d=V((math.cos(a),math.sin(a),0)); f=V((off(7.2),0,7.2))+d*.2; g=d*3.6+V((0,0,.12)); P.append(tube([f,f.lerp(g,.5)-UP*(.12 if k<2 else .5),g],.011,'plain',3,(.05,.035,.028),False)); P+=[box((.35,.35,.3),d*3.65,'skin',CON,(0,0,a),.04),tube([g-UP*.1,g+(f-g).normalized()*.3],.025,'rust',5)]
    f=V((off(7.2),0,7.2)); P.append(tube([f+V((-.1,.2,0)),(.1,.75,4),(-.05,.62,1.5),(.3,1.0,.03),(.9,1.3,.03)],.012,'plain',4,(.03,.025,.022))) # gerissenes Seil
    P+=[box((.38,.22,.55),(-.0,-.62,1.2),'rust',(.9,1.0,1.05),(0,.05,0),.015),tube([(.1,-.6,1.45),(.2,-.45,3),(.2,-.3,6),(ox,0,H)],.014,'plain',4,(.02,.02,.02))]; P+=tuft((.6,-.5,0),.5,.6)+tuft((-.7,.4,0),.5,.6)+[quad('fern',(-.5,-.56,0),.7,1.8,(.0,0,.1),(.6,.65,.5)),quad('fern',(.56,.1,0),.7,1.5,(0,0,1.5),(.6,.65,.5))]
    return done('funkmast',P,.8,.6,size=600)
def lager():
    P=[]
    # zusammengefallenes Zelt: vordere Stange steht schief, hintere gebrochen
    c=V((-.55,.65,0)); P+=[stick((-.55,-.65,-.05),(-.42,-.55,1.42),.035,.03,n=2),stick((-.55,1.9,-.05),(-.6,1.85,.55),.035),stick((-.62,1.8,.52),(-1.5,1.4,.10),.03),stick((-.42,-.56,1.38),(-.62,1.95,.5),.026,.022,n=2)]
    def tent(u,v): # u quer, v laengs vorn->hinten
        x=(u-.5)*2; h=lerp(1.40,.42,v**.8)-.22*math.sin(pi*v); w=lerp(1.05,1.25,v); s=abs(x)
        z=h*(1-s**.85)+.05*math.sin(x*8+v*5)*s+.10*math.sin(v*9+x*3)*(1-s)*v; z=max(z,.03+.03*math.sin(v*17+x*5)); 
        if x>.3 and v>.25: z=max(.04,z-.38*math.sin(pi*min(1,(v-.25)/.75))*(1-abs(x-.62)*2)) # eingesunken
        return V((-.5+x*w+.06*math.sin(v*11)*s,lerp(-.62,1.95,v)+.08*math.sin(x*4),z))
    P.append(shell(tent,16,14,lambda i,j:(i,j) not in{(11,5),(11,6),(12,6),(4,10),(5,10)},.012,'cloth',lambda p,u,v:tuple(k*(.72+.35*noise.noise(p*1.7)) for k in(.95,1.0,.78)),.45,False,.25,.03,2.6,3))
    P.append(sheet(lambda u,v:V(tent(.2+.14*u,.35+.16*v))+V((0,0,.018)),2,2,'cloth',(.75,.55,.4),.4,.4))
    for x,y in((-1.65,-.5),(-1.8,1.7),(.75,1.95)): P+=[stick((x-.05,y,-.05),(x-.15*(1 if x<0 else -1),y,.16),.018,seg=5,n=1),rope([(x-.08*(1 if x<0 else -1),y,.1),(x*.72,y*.95,.18)],.007)]
    P+=[rope([(-.42,-.56,1.38),(-.35,-1.55,.05)],.008),stick((-.34,-1.5,-.05),(-.33,-1.62,.15),.018,seg=5,n=1)]
    # Feuerstelle
    F=stones(10,.36,.10,seed=21,sub=1); F.append(lathe([(.33,.0),(.2,.03),(.001,.04)],'plain',11,(.035,.033,.031))); F+=[stick((math.cos(a)*.3,math.sin(a)*.3,.05),(-math.cos(a)*.12,-math.sin(a)*.12,.08),.03,.02,'bark',(.2,.19,.18),6,1) for a in(.4,1.9,3.6)]
    F+=[stick((s*.46,0,-.05),(s*.44,0,.62),.025,seg=5) for s in(-1,1)]+[stick((-.56,0,.6),(.54,0,.61),.02,seg=5)]; F+=[xf(lathe([(.001,0),(.1,0),(.115,.05),(.115,.15),(.105,.15),(.10,.03),(.001,.03)],'metal',10,(.05,.045,.04)),(.02,0,.33)),rope([(-.09,0,.47),(-.05,0,.56),(.02,0,.6),(.09,0,.56),(.13,0,.47)],.005,(.2,.18,.16))]
    P.append(xf(join(F),(1.05,-.95,0),(0,0,.5)))
    # Kiste, umgekippt offen
    P+=[crate((1.45,.75,.0),(.7,.48,.4),.35,.85,lid=False),plank((1.0,.45,.02),(1.65,.28,.05),.42,.03,wc(.8,1.1)),xf(barrel((0,0,0),.05,.12,'rust',(1.2,1.1,1),8,True),(.75,.25,.05),(1.5,0,.6)),xf(barrel((0,0,0),.05,.12,'rust',(1.1,1.1,1.2),8,True),(1.7,-.25,.0))]
    # Pfosten mit Strichliste (Fuenfergruppen)
    px,py=-1.35,-1.35; P+=[stick((px,py,-.15),(px+.04,py,1.55),.09,.082,'wood',(1.2,1.15,1.15),9,3,.01),stick((px-.35,py+.02,1.28),(px+.42,py+.03,1.34),.03),lash((px+.03,py,1.31),.095,'z',3,.012)]
    f=beam([(px+.0,py-.083,.55),(px+.015,py-.083,1.22)],.135,.012,'wood',(1.55,1.4,1.2),(0,1,0)); P.append(f)
    for r in range(6):
        for g in range(2):
            if r==0 and g==1: continue
            x0=px-.05+g*.062+r*.002; z=.61+r*.098
            for k in range(4): P.append(plank((x0+k*.0115,py-.091,z-.03),(x0+k*.0115+U(-.002,.002),py-.091,z+.03),.0055,.004,(.09,.07,.06),(0,1,0),0,0,1))
            P.append(plank((x0-.007,py-.093,z-.022),(x0+.042,py-.093,z+.022),.0055,.004,(.09,.07,.06),(0,1,0),0,0,1))
    P.append(sheet(lambda u,v:(px+.30+.10*u,py+.03+.02*math.sin(u*5),1.32-.42*v),2,4,'cloth',(.55,.5,.42),.2,.5))
    # Sitzstamm, Schlafmatte, Bewuchs
    P+=[stick((.55,-1.75,.12),(1.75,-1.6,.13),.14,.12,n=3,seg=8),frond((-.2,-.95,.03),(-1.2,-.8,.03),.45,3,.05,UP,(.7,.6,.35)),frond((.9,1.7,.03),(1.7,1.4,.03),.4,3,.05,UP,(.7,.6,.35))]; P+=[k for q in((-1.75,.6,0),(.75,1.6,0),(-1.25,-1.5,0),(1.8,1.2,0),(.1,1.9,0)) for k in tuft(q,.42,.5)]
    return done('lager',P,.8,az=25,el=32,size=600)
def hoehle():
    P=[]
    def arch(a): # Oeffnungsrand
        n=noise.noise(V((math.cos(a)*1.4,math.sin(a)*1.4,4.2))); r=1+.17*n; return (-1.0*0+1.62*math.cos(a)*r,2.95*max(-.05,math.sin(a))**.85*r if math.sin(a)>0 else -.15)
    def tun(u,v):
        a=lerp(pi+.12,-.12,u); x,z=arch(a); k=1-.45*v; n=noise.noise(V((x*1.2,v*4,z*1.2)))*.28; return V((x*k+n+.55*v*v,-.75+3.8*v,z*k*(1-.1*v)+n*.4-.05))
    # Innenflaeche muss nach innen zeigen
    P.append(sheet(lambda u,v:tun(1-u,v),16,7,'rock',[g3(max(.015,.62*(1-j/7)**1.8)*(1+.25*noise.noise(V((i,j,1))))) for j in range(8) for i in range(17)],2.5,1.8))
    P.append(sheet(lambda u,v:tun(u,v*.5),16,3,'rock',g3(.45),2.5,.9))
    P.append(mk([(-1.7,2.6,-.2),(2.3,2.6,-.2),(2.3,2.6,3.2),(-1.7,2.6,3.2)],[(0,1,2,3)],'plain',None,(.002,.002,.002),False))
    P.append(sheet(lambda u,v:((u-.5)*3.6,lerp(-1.4,2.7,v),.03+.05*noise.noise(V((u*5,v*5,0)))),6,6,'rock',[g3(max(.02,.55*(1-j/6)**1.5)) for j in range(7) for i in range(7)],1.6,1.8))
    B=[((-2.55,.15,1.15),1.5,(.95,1.35,1.35),4,11,(0,.12,.2)),((2.6,.2,1.05),1.5,(.95,1.4,1.3),4,23,(0,-.1,-.3)),((-1.75,.45,3.05),1.35,(1.15,1.35,.95),3,31,(0,.35,.1)),((1.85,.35,3.0),1.35,(1.1,1.35,1.0),3,47,(0,-.4,.2)),((.1,.35,3.72),1.45,(1.65,1.25,.62),3,53,(.12,.05,0)),((.0,2.5,2.3),2.3,(1.35,.85,1.0),3,61,(0,0,.4)),((-2.2,2.0,1.5),1.7,(.9,1.1,1.1),3,71,(0,0,1)),((2.3,2.0,1.4),1.7,(.9,1.1,1.1),3,83,(0,0,2)),
       ((-2.35,-1.25,.32),.75,(1.1,.9,.85),3,91,(0,0,0)),((2.5,-1.15,.3),.7,(1.2,.9,.8),3,97,(0,0,1)),((1.75,-1.75,.13),.36,(1.2,1,.8),2,101,(0,0,1)),((-1.6,-1.8,.1),.3,(1,1,.8),2,103,(0,0,1)),((-3.0,-.75,.2),.55,(1,1,.8),2,107,(0,0,2)),((.95,-2.0,.05),.2,(1.2,1,.7),2,109,(0,0,2)),((-1.35,-.75,.35),.55,(.8,.9,1.5),2,113,(0,.1,0)),((1.42,-.7,.3),.5,(.75,.9,1.5),2,117,(0,-.1,0))]
    for loc,r,sc,sub,sd,rot in B: k=U(.85,1.1); P.append(rock(r*1.12,loc,sd,sc,sub,11,g3(k),rot))
    for x,y,z,L,r in((-.75,-.95,2.75,.75,.13),(-.35,-.6,2.85,.5,.09),(.55,-.85,2.85,.9,.14),(.95,-.55,2.6,.45,.08),(.15,-.2,2.8,.6,.1)): P.append(tube([(x,y,z+.25),(x+.01,y,z-L*.4),(x+.02,y,z-L)],[r,r*.6,.012],'rock',7,g3(.6),False,.14))
    # Ranken und Farn
    for k in range(13): x=lerp(-2.3,2.3,k/12)+U(-.12,.12); e=abs(x)/2.3; L=U(.5,1.3); z=3.45-1.0*e**2; P.append(card('fern',lambda u,v,x=x,L=L,z=z:(x+(u-.5)*.55,-1.1-.18*math.sin(v*2)+.15*e+.0,z-L*(1-v)+.15),1,2,(.55,.62,.48)))
    for c in((-2.0,-1.7,.05),(2.2,-1.75,.05),(-2.9,-1.4,.2),(3.0,-.8,.2),(-1.3,.0,4.1),(1.0,.1,4.25),(2.2,.1,3.8),(-2.4,.3,3.7),(.2,-.4,4.2)): P+=[quad('fern' if c[2]>1 or c[0]<-2.5 else 'grassA',c,.95,.7,(U(-.3,.3),0,a+U(0,1)),(.6,.68,.52),.15) for a in(0,1.5)]
    for x in(-1.9,2.1,.4): P.append(srope([(x*.8,-.3,4.35),(x*.9,-1.05,3.95),(x+.1,-1.45,3.2),(x-.08,-1.42,2.5),(x+.10,-1.38,1.9),(x,-1.36,1.3+U(-.4,.4))],.035,3,(.8,.9,.7),'bark'))
    o=join(P,'hoehle')
    def f(p,c):
        k=1.0
        if p.y>-.95 and abs(p.x)<1.6 and p.z<2.9: k=max(.05,1-(p.y+.95)*.55) # Tiefe -> dunkel
        w=max(0,min(1,noise.noise(V((p.x*2.2,p.y*2.2,p.z*.35)))*2)); m=max(0,noise.noise(p*.9+V((2,7,1))))*(1 if p.z>1 else .5); return c*k*(1-.28*w)*np.array((1-.35*m,1,1-.45*m))
    return done('hoehle',xf(cut_below(tint(o,f),-.3),(0,0,0),(0,0,0),.8),2.2,.95,24,az=22,el=18,size=600)
def kiste():
    P=[crate((0,0,-.05),(.7,.5,.46),0,1.0,tilt=(.07,-.09))]
    P+=[srope([(-.38,.05,.44),(-.40,-.2,.40),(-.39,-.29,.25),(-.2,-.33,.08),(.05,-.36,.015),(.28,-.42,.012),(.45,-.36,.012),(.42,-.25,.012),(.33,-.32,.02)],.012),box((.24,.012,.12),(.08,-.295,.27),'cloth',(1.2,1.15,1.0),(.07,-.05,0),0)]
    for k in range(9): P.append(ball(U(.018,.032),(U(-.36,.36),-.29,U(.03,.14)),'plain',1,(.17,.16,.14),(1,.5,1)))
    for k in range(3): x=(-.22,-.15,.24)[k]; L=(1.,.6,.8)[k]; P.append(sheet(lambda u,v,x=x,k=k,L=L:(x+.055*u*(1-.6*v)+.02*math.sin(v*6+k),-.05-min(1,v*2)*.245-.012-.012*math.sin(v*9+k),.50+.02*math.sin(v*2)-.30*L*max(0,v-.5)*2),1,8,'cloth',(.42,.46,.18),.05,.4))
    return done('kiste',P,.4,fin=lambda o:grime(o,0,.3,.55,(.9,.95,.7)))
def koffer():
    # liegt flach, Griff nach -Y
    def bx(s,c,col,m='skin'): return box(s,c,m,col,bevel=.028)
    L=(.105,.055,.03); P=[bx((.7,.46,.115),(0,0,.06),L),bx((.7,.46,.10),(0,0,.165),(.12,.065,.036)),box((.705,.465,.012),(0,0,.115),'metal',(.16,.13,.08),bevel=0)]
    for x in(-.33,.33):
        for y in(-.21,.21): P+=[box((.09,.09,.10),(x*.94,y*.92,.17),'skin',(.045,.024,.015),bevel=.02),box((.09,.09,.10),(x*.94,y*.92,.055),'skin',(.045,.024,.015),bevel=.02)]
    for x in(-.17,.17): P+=[box((.055,.475,.225),(x,0,.1125),'skin',(.055,.028,.017),bevel=.006),box((.075,.012,.055),(x,-.242,.115),'metal',(.30,.24,.13),bevel=.004)]
    P+=[tube([(-.09,-.235,.115),(-.085,-.285,.118),(-.05,-.305,.12),(.05,-.305,.12),(.085,-.285,.118),(.09,-.235,.115)],[.011,.013,.018,.018,.013,.011],'skin',7,(.04,.022,.014))]
    P+=[sheet(lambda u,v:(.20+.13*u,-.1+.10*v+.02*u,.2175),1,1,'skin',(.42,.36,.24)),sheet(lambda u,v:(-.12+.10*u+.03*v,.05+.09*v-.03*u,.2175),1,1,'skin',(.25,.08,.05)),sheet(lambda u,v:(-.30+.09*u,-.14+.07*v+.01*u,.2175),1,1,'skin',(.12,.17,.17))]
    P.append(sheet(lambda u,v:(.17-.22*u,-.236-.09*v-.02*math.sin(u*9),.115-.085*v+.01*math.sin(u*7)),6,2,'skin',(.30,.30,.27),.3,.2)) # eingeklemmter Stoff
    def f(p,c): n=noise.noise(p*9); return c*(1+.45*n)*(1.35 if abs(p.x)>.33 and n>0 else 1)
    return done('koffer',P,.3,fin=lambda o:xf(tint(o,f),(0,0,-.01),(.03,.02,0)))
def blatt():
    def pg(u,v,a=0,z=0): x=(u-.5)*.30; y=(v-.5)*.42; c=.05*max(0,u+v-1.35)**1.3*3+.035*max(0,.35-u-v+.2); return V((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),.008+c+z+.004*math.sin(u*9+v*5)))
    P=[sheet(lambda u,v:pg(u,v,.35,.0)+V((.03,.02,0)),5,6,'skin',(.36,.31,.21),.4,.5),sheet(lambda u,v:pg(u,v,-.08,.008),6,8,'skin',[(.58*k,.52*k,.39*k) for j in range(9) for i in range(7) for k in[.72 if i in(0,6) or j in(0,8) else 1.0]],.4,.55)]
    P+=[sheet(lambda u,v:pg(1-u,v,-.08,.0065),6,8,'skin',(.3,.27,.19),.4,.55),sheet(lambda u,v:pg(1-u,v,.35,-.002)+V((.03,.02,0)),5,6,'skin',(.25,.22,.15),.4,.5)]
    for k in range(11): # Handschrift als verwaschene Striche, nicht lesbar
        v=.88-k*.068; a,b=.14,U(.6,.88); P.append(sheet(lambda u,w,v=v,a=a,b=b:pg(lerp(a,b,u),v+(w-.5)*.017+.004*math.sin(u*40),-.08,.0098),6,1,'plain',[(q,q*.95,q*.95) for _ in range(2) for q in [U(.03,.13) for _ in range(7)]]))
    P+=[rock(.075,(-.05,.05,.035),7,(1.25,.95,.75),2,8,g3(1.0))]
    return done('blatt',P,.12,.6)
def schrott():
    P=[]
    def pan(w,h,m,c,loc,rot,keep=lambda i,j:True): P.append(xf(shell(lambda u,v:((u-.5)*w,(v-.5)*h,.10*math.sin(u*3.5)*v+.04*math.sin(v*6)),4,3,keep,.015,m,lambda p,u,v:c,.55,False,.35,.05,w,h),loc,rot))
    pan(.95,.7,'alu',(.85,.82,.78),(-.15,.1,.18),(.35,.2,.4),lambda i,j:(i,j)!=(3,2)); pan(.75,.6,'rust',(1.1,.95,.85),(.3,-.15,.22),(-.3,.45,1.2)); pan(.6,.5,'alu',(.75,.3,.22),(-.3,-.28,.12),(-.25,-.1,2.2),lambda i,j:(i,j)!=(0,0)); pan(.55,.42,'rust',(.8,.85,.95),(.1,.35,.25),(.6,-.4,.1))
    P+=[tube([(-.6,.2,.05),(.0,.05,.42),(.35,-.02,.55),(.55,-.1,.5)],.03,'rust',7,(1.1,1,.9)),beam([(-.35,-.45,.05),(.1,.05,.38),(.35,.45,.33)],.09,.03,'alu',(.66,.72,.56)),beam([(.6,.3,.04),(.05,.1,.36)],.07,.05,'rust',(.9,.8,.75)),tube([(.5,-.42,.05),(.12,-.35,.1),(-.2,-.5,.04)],.022,'metal',6,(.12,.11,.10))]
    g=[]; 
    for k in range(20): a=k*pi/10; r=.17 if k%2 else .135; g.append((r*math.cos(a),r*math.sin(a)))
    n=20; P.append(xf(mk([(x,y,z) for z in(-.02,.02) for x,y in g],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)],'rust',None,(1.0,.85,.75),False),(.12,-.42,.14),(1.0,.2,.3)))
    P+=[xf(lathe([(.10,-.12),(.11,-.1),(.11,.1),(.10,.12),(.03,.12),(.03,.16)],'metal',10,(.08,.075,.07)),(-.42,.3,.12),(1.3,0,.6)),tube([(.35,.1,.33),(.5,.3,.2),(.42,.5,.03),(.65,.55,.02)],.012,'plain',4,(.03,.02,.02)),tube([(-.1,-.1,.3),(-.3,-.3,.35),(-.5,-.2,.1),(-.65,-.35,.02)],.010,'plain',4,(.12,.03,.02))]
    for k in range(9): a=U(0,6.3); r=U(.4,.62); P.append(cyl(.018,.03,(math.cos(a)*r,math.sin(a)*r,.0),'rust',6,(1.2,1,.9),(U(-1,1),U(-1,1),0)))
    return done('schrott',P,.5)
def ton():
    o0=V((2,9,4)); nu,nv=22,9
    def fn(u,v): a=u*2*pi; r=(1-v); n=noise.fractal(V((math.cos(a)*r*1.8,math.sin(a)*r*1.8,1))+o0,1,2,4); R_=.52*(1+.22*noise.noise(V((math.cos(a),math.sin(a),3))+o0)); z=.34*(1-r**2.2)*(1+.35*n)+.03*n-.03*(r>.99); return V((R_*r*math.cos(a),R_*r*math.sin(a),max(-.03,z)))
    def c(p): n=noise.noise(p*5+o0); w=max(0,noise.noise(p*2.2)); return (.105*(1+.35*n)*(1-.35*w),.058*(1+.3*n)*(1-.3*w),.036*(1+.2*n)*(1-.2*w))
    P=[sheet(fn,nu,nv,'glass',[c(fn(i/nu,j/nv)) for j in range(nv+1) for i in range(nu+1)],2,1)]
    for k in range(9): a=U(0,6.3); r=U(.28,.55); s=U(.05,.13); P.append(ball(s,(math.cos(a)*r,math.sin(a)*r,s*.35+.22*max(0,1-r/.45)),'skin',2,g3(U(.7,1.2),.13,.075,.048),(1.2,1,.7),(0,0,U(0,6)),.35,1.8))
    # Grabspuren
    for k in range(3): P.append(ball(.09,(-.12+k*.1,-.30,.18),'plain',1,(.06,.032,.02),(.35,1.1,.5),(-.75,0,.05*k)))
    P.append(lathe([(.2,.012),(.001,.012)],'glass',11,(.05,.032,.022),(.32,-.40,0))); P[-1]=xf(P[-1],(0,0,0),(0,0,0),(1.2,.9,1)); P+=tuft((-.45,.25,0),.3,.35)
    return done('ton',P,.4)
def schiff():
    P=[]; nu,nv=10,9
    def hl(u,v): x=1-2*u; t=abs(x); sg=1 if x>=0 else -1; q=min(1,v/.28); e=1-.35*max(0,(v-.85)/.15)**2; B=2.5*(1-(1-q)**2)*e; w=B*(t**lerp(.7,.12,min(1,v/.25)) if t>0 else 0); H=2.6+1.1*(1-v)**4+.35*v**4; return V((sg*max(w,.03 if t else 0),-15+30*v+1.6*(1-t)*(1-v)**6,-.9+(H+.9)*t))
    P.append(sheet(hl,nu,nv,'rust',[(.42,.50,.58) if hl(i/nu,j/nv).z>.25 else (.9,.4,.32) for j in range(nv+1) for i in range(nu+1)],1.6,4.5))
    P.append(sheet(lambda u,v:((u-.5)*2*(abs(hl(0,v).x)-.02),hl(0,v).y,hl(0,v).z-.03),2,9,'rust',(.9,.75,.7),3,12)); P.append(sheet(lambda u,v:hl(lerp(1,0,u),1)*1 if 0 else V((lerp(-1,1,u)*abs(hl(0,1).x)*(.35+.65*min(1,v*2)),15,lerp(-.9,hl(0,1).z,v))),2,2,'rust',(.85,.9,1.0),1,1))
    W=(.27,.27,.245); D=(.012,.016,.02); z=2.4
    P+=[box((4.2,4.6,2.0),(0,10.6,z+1.0),'skin',W,bevel=0),box((3.8,3.6,1.6),(0,10.4,z+2.8),'skin',W,bevel=0),box((4.8,2.4,1.5),(0,9.9,z+4.3),'skin',W,bevel=0),box((4.6,.06,.55),(0,8.68,z+4.55),'glass',D,bevel=0),box((3.4,.06,.4),(0,8.58,z+3.0),'glass',D,bevel=0),box((3.7,.06,.4),(0,8.28,z+1.2),'glass',D,bevel=0)]
    P+=[box((.06,2.0,.5),(s*2.42,9.9,z+4.55),'glass',D,bevel=0) for s in(1,-1)]+[box((.06,3.2,.4),(s*2.12,10.6,z+1.2),'glass',D,bevel=0) for s in(1,-1)]
    P+=[cyl(.75,2.4,(0,12.0,z+3.4),'rust',10,(.55,.5,.5)),cyl(.78,.5,(0,12.0,z+4.6),'rust',10,(1.4,.6,.45)),tube([(0,9.9,z+5),(0,9.9,z+7.6)],[.09,.05],'metal',5,(.1,.1,.1)),box((1.4,.08,.08),(0,9.9,z+6.6),'metal',(.1,.1,.1),bevel=0)]
    for y in(-7.4,-2.6,2.2): P.append(box((3.0,3.2,.55),(0,y,z+.15),'rust',(1.05,.85,.8),bevel=0))
    for y in(-10.2,-5.0,-.2,5.2): P+=[tube([(0,y,z-.2),(0,y,z+4.6)],[.18,.11],'rust',6,(1.1,1.0,.9))]+[tube([(0,y+.2*s,z+.9),(s*.8,y+s*2.3,z+3.0)],.08,'rust',4,(1.1,1.0,.9)) for s in(1,-1)]+[box((1.8,.12,.12),(0,y,z+4.1),'rust',(1.1,1,.9),bevel=0)]
    P+=[box((1.6,1.0,.6),(0,-11.7,z+.6),'rust',(1,.9,.85),bevel=0),box((.5,1.9,.5),(1.75,12.4,z+2.4),'skin',(.45,.16,.06),bevel=.0),box((.5,1.9,.5),(-1.75,12.4,z+2.4),'skin',(.45,.16,.06),bevel=0)]
    return done('schiff',P,2,.6,ground=False) if 0 else done('schiff',P,2,.6)
def planken():
    P=[]
    for x,y,z,a,L,w,t in((-.15,-.32,.03,.12,1.9,.20,0),(.1,.0,.035,-.18,1.6,.17,.05),(-.05,.3,.03,.35,1.75,.22,0),(.2,.1,.10,1.15,1.35,.16,.06),(-.45,.15,.08,-.75,1.0,.14,.04)):
        d=V((math.cos(a),math.sin(a),t)); c=V((x,y,z)); P.append(plank(c-d*L/2,c+d*L/2,w,.035,wc(1.0,1.7,1.),rag=.07,bend=.018,n=4,twist=U(-.2,.2)))
    P+=[stick((-.75,-.6,.05),(.55,-.62,.06),.055,.045,'wood',(1.4,1.45,1.5),7,3),plank((.62,-.35,.03),(.95,.3,.06),.12,.04,(.6,.75,.8),rag=.08)]
    for k in range(7): P.append(tube([(x:=U(-.8,.8),y:=U(-.3,.3),.05),(x+.01,y,.10)],.006,'rust',4,(1,.9,.8)))
    P+=[srope([(.4,-.3,.07),(.15,-.2,.10),(-.05,-.38,.07),(-.3,-.5,.02),(-.15,-.72,.02),(.2,-.78,.02)],.016),]
    for k in range(5): a=U(0,6); x,y=U(-.6,.6),U(-.35,.35); P.append(sheet(lambda u,v:(x+math.cos(a)*.5*v+.04*u,y+math.sin(a)*.5*v+.03*math.sin(v*7),.075+.03*math.sin(v*6)+.03),1,5,'cloth',(.42,.45,.18)))
    return done('planken',P,.4)
def ruine():
    P=[]; blk=0
    def wall(a,b,hf,th=.45,seed=0):
        nonlocal blk; a,b=V(a),V(b); L=(b-a).length; d=(b-a)/L; ang=math.atan2(d.y,d.x); z=0;row=0
        while z<1.5:
            h=U(.27,.36); s=-U(0,.3) if row%2 else 0
            while s<L-.1:
                w=min(U(.45,.85),L-s+.08); m=(s+w/2)/L
                if z+h*.6<hf(m) and w>.2:
                    p=a+d*(s+w/2)+UP*(z+h/2-.04); k=U(.75,1.15); o=box((w*.97,th*U(.92,1.05),h*.96),(0,0,0),'rock',g3(k),bevel=.04); xf(o,p,(U(-.025,.025),U(-.025,.025),ang+U(-.03,.03))); P.append(o); blk+=1
                s+=w
            z+=h; row+=1
    wall((-2.3,2.2,0),(2.2,2.25,0),lambda t:1.36-1.0*abs(t-.25)**.8*1.3+.12*math.sin(t*17)); wall((-2.3,2.0,0),(-2.35,-2.2,0),lambda t:1.35-1.25*t+.12*math.sin(t*13)); wall((2.25,2.0,0),(2.2,-.4,0),lambda t:.75-.6*t+.1*math.sin(t*9)); wall((-1.9,-2.25,0),(-.7,-2.25,0),lambda t:.42)
    # Sockel mit Stufe und eingravierten Rillen, Bodenplatten
    P+=[box((1.5,1.5,.32),(.25,.35,.10),'rock',g3(.95),(0,.02,.06),.06),box((1.05,1.05,.34),(.25,.35,.40),'rock',g3(1.08),(.03,.0,.10),.06),box((.62,.62,.42),(.27,.36,.76),'rock',g3(1.0),(.04,.06,.16),.07)]
    for s in(-1,1): P.append(box((.66,.05,.05),(.27,.36+s*.29,.86),'rock',g3(.35),(.04,.06,.16),0))
    for k,(x,y) in enumerate(((-.9,-1.0),(.3,-1.3),(1.3,-1.1),(-1.2,.2),(-.5,-1.9),(1.6,.6),(-1.4,1.3),(.7,-2.1))): P.append(box((U(.6,.95),U(.6,.9),.14),(x,y,.0),'rock',g3(U(.7,1.0)),(U(-.06,.06),U(-.06,.06),U(-.3,.3)),.03))
    for k,(x,y,s) in enumerate(((1.75,-1.35,.5),(2.1,-2.0,.4),(-1.2,-1.55,.42),(1.1,1.35,.45),(-1.75,-.3,.35))): P.append(box((s*1.4,s,s*.8),(x,y,s*.25),'rock',g3(U(.8,1.05)),(U(-.4,.4),U(-.4,.4),U(0,3)),.05))
    P.append(tube([(1.6,-1.9,.23),(.9,-1.65,.2),(.35,-1.62,.18)],[.23,.24,.22],'rock',10,g3(1.05))) # umgestuerzte Saeule
    P+=[cyl(.30,.35,(1.9,-1.05,-.05),'rock',10,g3(.95))]
    # Wurzeln und Bewuchs
    for pts,r in(([(-1.9,2.55,.0),(-1.85,2.5,.9),(-1.75,2.25,1.36),(-1.6,1.96,1.1),(-1.5,1.9,.4),(-1.1,1.5,.05),(-.5,1.3,.0)],.10),([(-1.75,2.2,1.38),(-1.2,2.0,1.15),(-.8,1.95,.6),(-.6,1.85,.12),(.1,1.6,.0)],.07),([(-1.8,2.2,1.37),(-2.2,1.6,1.25),(-2.04,1.0,.8),(-1.98,.7,.2),(-1.6,.4,.0)],.07)): P.append(tube(pts,[r*(1-.75*i/(len(pts)-1)) for i in range(len(pts))],'bark',6,(1.0,1.0,.85),True,.08))
    for c,h,w,kd in(((-2.4,-1.5,.4),.8,1.0,'fern'),((-1.0,2.0,1.0),.45,.9,'fern'),((.9,2.1,.8),.55,1.0,'fern'),((2.2,.9,.5),.6,.9,'fern'),((.9,.9,.2),.6,.8,'fern'),((-1.6,-2.0,.1),.6,.7,'grassA'),((1.4,-.6,.0),.55,.7,'grassA'),((-.4,-1.4,.0),.4,.5,'grassB'),((2.4,-1.6,0),.8,.9,'fern'),((-2.0,.9,.05),.5,.6,'grassB'),((.3,1.7,0),.7,.9,'fern'),((-.2,-2.3,0),.5,.6,'grassA')): P+=[quad(kd,c,w,h,(U(-.3,.3),0,a+U(0,1)),(.72,.8,.62),.15) for a in(0,1.05,2.1)]
    for x,y,z,L,rz in((-1.6,1.96,1.35,1.1,0),(-.2,1.99,1.0,.8,0),(1.2,2.0,.85,.75,0),(-2.05,.6,.95,.8,1.57),(-2.62,.3,.95,.8,1.57),(-1.0,2.5,1.2,1.1,0),(.5,2.52,.95,.8,0)): P.append(quad('fern',(x,y,z-L),.7,L,(0,0,rz),(.55,.65,.45)))
    def moss(p,c): k=max(0,min(1,noise.noise(p*1.3+V((1,5,2)))*1.6+.35)); return c*np.array((1-.42*k,1-.08*k,1-.55*k))
    return done('ruine',P,.9,fin=lambda o:tint(o,lambda p,c:moss(p,c)),az=25,el=34,size=600)
def steg():
    P=[]; Y=[-2.85,-1.45,0,1.5,2.85]; z=.72
    for k,y in enumerate(Y):
        for s in(-1,1):
            if (k,s)==(0,1): P.append(stick((s*.62+.1,y,-.5),(s*.62+.28,y-.1,.45),.095,.085,'wood',wc(.7,1,1),8,2)); continue
            P.append(stick((s*.62+U(-.04,.04),y,-.6),(s*.62+U(-.06,.06),y,z+U(.05,.55)),.095,.085,'wood',wc(.7,1.05,1),8,2,.015)); P.append(lash((s*.62,y,z-.13),.112,'z',3,.014))
        P.append(plank((-.85,y+.11,z-.14),(.85,y+.11,z-.14-(.25 if k==0 else 0)),.09,.13,wc(.7,1,1),n=1))
    for s in(-1,1): P.append(beam([(s*.5,-2.9 if s<0 else -1.5,z-.04 if s<0 else z-.08),(s*.5,-1.4,z-.03),(s*.5,1.4,z-.04),(s*.5,3.0,z-.03)],.10,.13,'wood',wc(.7,1,1)))
    y=-2.95; k=0
    while y<2.95:
        w=U(.17,.23); miss=k in(3,4,9,15,16) 
        if not miss:
            if k==2: P.append(plank((-.75,y,z+.04),(.1,y+.05,z+.03),w,.04,wc(.9,1.5,1),rag=.12))
            elif k==8: P.append(plank((-.6,y,z+.05),(.55,y+.35,.18),w,.04,wc(.9,1.5,1),rag=.05))
            else: P.append(plank((-.78+U(-.07,.07),y,z+.05),(.78+U(-.09,.09),y+U(-.03,.03),z+.05-(.14 if k<2 else 0)),w,.04,wc(.85,1.6,1),rag=.03,bend=.012,n=2,twist=U(-.12,.12)))
        y+=w+.025; k+=1
    P+=[plank((.95,-1.2,.02),(1.35,-.1,.05),.2,.04,wc(.8,1.3,1),rag=.07),rope([(-.62,1.5,z+.3),(-.75,.9,z+.12),(-.66,.3,z+.06),(-.62,0,z+.25)],.016),lash((-.62,1.5,z+.25),.105,'z',3,.016),lash((-.62,0,z+.22),.105,'z',2,.016)]
    def alg(p,c): t=min(1,max(0,(p.z-.02)/.45+.25*noise.noise(p*3))); return c*np.array([lerp(a,1,t) for a in(.38,.48,.32)])
    return done('steg',P,.8,fin=lambda o:tint(o,alg),az=30)

ALL='feuer schutz huette werkbank trockengestell regenfaenger truhe ofen palisade falle fackelstaender bett floss1 floss2 floss3 flugzeug fluegel heck schiffswrack station funkmast lager rumpfrest hoehle kiste koffer blatt schrott ton schiff planken ruine steg'.split()
ICONS=set(ALL[:12])|{'floss2'}
def info():
    P=[v.co for o in bpy.context.scene.objects if o.type=='MESH' for v in o.data.vertices]; return [round(max(p[i] for p in P)-min(p[i] for p in P),2) for i in range(3)],round(min(p.z for p in P),2)
def symbol(name,el):
    """Icon wie bl.icon, aber auf den Inhalt beschnitten (fuellt die Kachel)"""
    from PIL import Image
    icon(name,None,az=35,el=el,light=1.9); m=Image.open('/tmp/ic_%s.png'%name).convert('RGBA'); b=m.getchannel('A').point(lambda v:255*(v>20)).getbbox(); w=max(b[2]-b[0],b[3]-b[1])+8; cx,cy=(b[0]+b[2])//2,(b[1]+b[3])//2; q=m.crop((cx-w//2,cy-w//2,cx-w//2+w,cy-w//2+w)); q.resize((112,112),Image.LANCZOS).save(ICON+name+'.webp',quality=88)
def backfaces(name,**k):
    """Kontrolle: Rueckseiten einseitiger Materialien magenta"""
    for m in bpy.data.materials:
        if m.name in('cloth','thatch','leaves'): continue
        nt=m.node_tree; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; b=nt.nodes['Principled BSDF']; g=nt.nodes.new('ShaderNodeNewGeometry'); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,0,1,1); x=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(g.outputs['Backfacing'],x.inputs[0]); nt.links.new(b.outputs[0],x.inputs[1]); nt.links.new(e.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],out.inputs[0])
    render('/tmp/b_bf_%s.png'%name,size=500,samples=4,az=k.get('az',35)+180*k.get('back',0),el=30)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x[0]!='-'] or ALL
    for n in a:
        reset(100+ALL.index(n)); globals()[n](); d=info(); k=dict(SHOW[n]); ob=[o for o in bpy.context.scene.objects if o.type=='MESH']; print('INFO',n,tris(ob),*d[0],'zmin',d[1],[o.name for o in ob],flush=True)
        if '--norender' not in sys.argv:
            if '--hi' in sys.argv: k['el']=48; k['size']=600
            render('/tmp/b_%s.png'%n,**{**dict(size=420,samples=12),**k})
        if n in ICONS and '--noicon' not in sys.argv: symbol('b_floss' if n=='floss2' else 'b_'+n,el=50 if n=='schutz' else 27)
        if '--back' in sys.argv: render('/tmp/b_%s_h.png'%n,size=k.get('size',420),samples=12,az=k.get('az',35)+165,el=28)
        if '--bf' in sys.argv: backfaces(n); 
