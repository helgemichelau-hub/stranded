from bl import *
import sys
R=random
def palm(name,h,lean,seed,nf=17):
    reset(seed); a=R.random()*6.28; n=15; path=[]; 
    for i in range(n): t=i/(n-1); b=lean*t**1.9; path.append((math.cos(a)*b+math.sin(t*5)*.06,math.sin(a)*b,h*t-.25*(i==0)))
    rad=[.27*(1-t)**6*1.0+.155-.045*t for t in [i/(n-1) for i in range(n)]]
    tr=tube(path,rad,'bark_palm',9,[(.75+.25*(i/n),)*3 for i in range(n)],jitter=.05,vs=1.1,us=1); top=Vector(path[-1]); P=[]
    for i in range(nf):
        an=i*2.39996+R.uniform(-.15,.15); t=i/nf; pit=1.15-1.75*t+R.uniform(-.1,.1); L=(2.9 if t<.8 else 2.4)*h/6.2*R.uniform(.9,1.08); W=.74*L/2.9; drop=1.0+.5*t; dirv=Vector((math.cos(an),math.sin(an),0)); side=Vector((-dirv.y,dirv.x,0)); tw=R.uniform(-.25,.25)
        def fn(u,v,pit=pit,L=L,W=W,drop=drop,dirv=dirv,side=side,tw=tw):
            th=pit-drop*v*1.05; x=L*(math.sin(pit)-math.sin(th))/(drop*1.05) if 0 else 0
            # Bogen integrieren
            k=8; px=0;pz=0
            for j in range(int(k*v+.5) if v<1 else k): q=pit-drop*1.05*(j+.5)/k; px+=math.cos(q)*L/k; pz+=math.sin(q)*L/k
            s=(u-.5)*2; V=abs(s)*W*.5; return top+dirv*(px+math.sin(th)*V*.55)+side*(s*W*.5*(1-.1*v))*math.cos(tw)+Vector((0,0,pz+.05-V*.5*math.cos(th)*(1 if t<.75 else 1.3)))
        c=(.95,.98,.9) if t<.8 else (1.25,.95,.6); P.append(card('frond',fn,2,8,[tuple(q*(.45+.55*min(1,(j//3)/3)) for q in c) for j in range(27)]))
    lf=join(P,'leaf'); puff(lf,top-Vector((0,0,1.2)),.5); nuts=[ball(.13,top+Vector((math.cos(k*1.3)*.2,math.sin(k*1.3)*.2,-.12-.05*(k%2))),'plain',2,(.13,.075,.03),(1,1,1.15)) for k in range(5)]
    ao(tr,16,.8); t=join([tr]+nuts,'trunk'); export(name,[t,lf]); return [t,lf]
def branch(p,d,L,r,depth,out,tips,seg=5):
    path=[Vector(p)]; dv=Vector(d).normalized(); n=5
    for i in range(n): dv=(dv+Vector((R.gauss(0,.16),R.gauss(0,.16),R.gauss(.05,.1)))).normalized(); path.append(path[-1]+dv*L/n)
    rads=[r*(1-.55*i/n) for i in range(n+1)]; out.append(tube(path,rads,'bark',seg if depth else 9,(.9,.9,.9),False,.06))
    if depth>=2: tips.append((path[-1],dv)); tips.append((path[-3],dv)); return
    for k in range(3 if depth else 4):
        a=k*2.1+R.random(); o=dv.orthogonal(); o.rotate(Quaternion(dv,a)); branch(path[-1] if k<2 else path[-2],dv*.75+o*R.uniform(.7,1.05),L*R.uniform(.55,.72),r*.45,depth+1,out,tips,5)
def tree(name,h,seed,kind,cs=1.9,dead=False,vines=0,dens=1):
    reset(seed); W=[];T=[]; branch((0,0,-.2),(R.uniform(-.1,.1),R.uniform(-.1,.1),1),h*.55,.34*h/8,0,W,T)
    for k in range(5): # Brettwurzeln
        a=k*1.257+R.uniform(-.2,.2); d=Vector((math.cos(a),math.sin(a),0)); W.append(tube([d*.12+Vector((0,0,1.3*h/8)),d*.34+Vector((0,0,.5)),d*.75+Vector((0,0,.12)),d*1.35+Vector((0,0,-.15))],[.12,.17,.13,.05],'bark',6,(.85,.85,.85),False))
    t=join(W,'trunk'); 
    if dead: ao(t,16,1); tint(t,lambda p,c:c*np.array((1.35,1.3,1.2))); export(name,[t]); return [t]
    ao(t,14,1.2); P=[]; cen=sum((q for q,_ in T),Vector())/len(T)
    for q,d in T:
        for k in range(int(2*dens)+(R.random()<(2*dens)%1)):
            c=q+Vector((R.gauss(0,.45),R.gauss(0,.45),R.gauss(.1,.3))); o=(c-cen); f=min(1,max(.35,.62+.16*o.z+.09*o.length)); s=cs*R.uniform(.8,1.2)
            P.append(xf(quad(R.choice(kind),(0,0,-s/2),s,s,(0,0,0),(f,f,f*.95)),c,(R.uniform(-1.35,-.5) if k%2 else R.uniform(-.4,.4),R.uniform(-.5,.5),R.random()*6.28)))
    for k in range(vines):
        q,_=R.choice(T); L=R.uniform(1.5,h*.4); q=q+Vector((R.gauss(0,.4),R.gauss(0,.4),0)); P.append(quad('fern',q-Vector((0,0,L)),.35,L,(0,0,R.random()*3),(.55,.6,.5)))
    lf=join(P,'leaf'); puff(lf,cen-Vector((0,0,1.4)),.3); export(name,[t,lf]); return [t,lf]
def cross(name,kind,w,h,n,seed,bend=.25,spread=.12,col=(1,1,1),rx=0):
    reset(seed); P=[quad(kind,(R.gauss(0,spread),R.gauss(0,spread),-.04),w*R.uniform(.85,1.1),h*R.uniform(.8,1.1),(rx,0,k*math.pi/n+R.uniform(-.2,.2)),col,R.uniform(-bend,bend)) for k in range(n)]
    o=join(P,'leaf'); tint(o,lambda p,c:c*(.55+.45*min(1,max(0,p.z)/h*1.6))); puff(o,(0,0,-1.5*h),1.2); export(name,[o]); return [o]
def bush(name,seed,berries):
    reset(seed); P=[]
    for k in range(17): a=k*2.4; r=.5*math.sqrt(k/17); z=.55-.5*r+R.uniform(-.1,.1); s=R.uniform(.7,.95); f=.6+.5*z; P.append(xf(quad('bush',(0,0,-s/2),s,s,(0,0,0),(f,f,f)),(math.cos(a)*r,math.sin(a)*r,z),(R.uniform(-1.3,-.2),R.uniform(-.4,.4),a+1.57)))
    lf=join(P,'leaf'); puff(lf,(0,0,-.2),.3); out=[lf]
    if berries:
        b=join([ball(.042,(math.cos(k*2.4)*(.3+.28*R.random()),math.sin(k*2.4)*(.3+.28*R.random()),.35+.42*R.random()),'plain',1,(.16,.02,.10) if k%3 else (.35,.03,.06)) for k in range(34)],'berries'); out.append(b)
    export(name,out); return out
def banana():
    reset(5); tr=[tube([(0,0,-.1),(.03,0,1),(0,.05,2.1)],[.17,.14,.10],'bark_palm',8,(.75,.85,.45)),tube([(.4,.2,-.1),(.45,.22,.7),(.42,.25,1.2)],[.11,.09,.06],'bark_palm',7,(.75,.85,.45))]; P=[]
    for (tx,ty,tz),n,L in(((0,.05,2.0),8,1.9),((.42,.25,1.15),5,1.2)):
        for i in range(n):
            an=i*2.4+R.random()*.3; pit=1.2-.75*i/n; dv=Vector((math.cos(an),math.sin(an),0)); sd=Vector((-dv.y,dv.x,0)); top=Vector((tx,ty,tz))
            def fn(u,v,pit=pit,dv=dv,sd=sd,L=L,top=top):
                px=pz=0
                for j in range(int(6*v+.5)): q=pit-1.7*(j+.5)/6; px+=math.cos(q)*L/6; pz+=math.sin(q)*L/6
                s=(u-.5)*2; return top+dv*px+sd*s*.27*L/1.5+Vector((0,0,pz+abs(s)*.10))
            P.append(card('banana',fn,2,6,(.85,.9,.8)))
    lf=join(P,'leaf'); puff(lf,(0,0,.6),.4); fr=[tube([(.1,-.1,2.0),(.3,-.28,1.95),(.36,-.34,1.5)],.03,'plain',5,(.2,.25,.06))]
    for lv in range(4):
        for k in range(8): a=k*.785+lv*.4; c=Vector((.36,-.34,1.85-lv*.13)); d=Vector((math.cos(a),math.sin(a),0)); fr.append(tube([c+d*.03,c+d*.10+Vector((0,0,-.02)),c+d*.13+Vector((0,0,.07))],[.02,.028,.012],'plain',5,(.75,.55,.06)))
    f=join(fr,'fruit'); t=join(tr,'trunk'); ao(t,12,.8); export('banana',[t,lf,f]); return [t,lf,f]
def rocks():
    res=[]
    for i,(r,sc,sub) in enumerate([(.75,(1,1.1,.75),3),(.95,(1.25,.9,.8),3),(.7,(.9,1,1.1),3),(2.6,(1.2,1,1.05),4),(3.4,(1,1.25,1.4),4),(.28,(1.1,1,.7),2)]):
        reset(i+1); o=rock(r,(0,0,r*sc[2]*.45),i*3+11,sc,sub,10); o.name='rock'; ao(o,20,r*1.5); export('rock%d'%(i+1),[o])
def misc():
    reset(3); P=[tube([(-1.3,0,.14),(-.5,.08,.17),(.4,-.03,.16),(1.2,.05,.12)],[.17,.16,.13,.08],'bark',8,(1.6,1.5,1.35),jitter=.08),tube([(.2,0,.2),(.45,.35,.4),(.6,.6,.35)],[.07,.05,.02],'bark',6,(1.6,1.5,1.35))]; o=join(P,'trunk'); ao(o); export('driftlog',[o])
    reset(4); P=[tube([(0,0,-.1),(.02,0,.32*s),(0,.02,.7*s),(0,.03,1.15*s)],[.26*s,.17*s,.09*s,.015],'rock',8,(.8,.75,.7),jitter=.12) for s in(1,)]+[xf(tube([(0,0,-.1),(0,.02,.3),(0,.03,.6)],[.15,.09,.01],'rock',7,(.8,.75,.7),jitter=.1),(.34,.12,0)),xf(tube([(0,0,-.1),(0,.02,.2),(0,.03,.4)],[.11,.07,.01],'rock',7,(.8,.75,.7),jitter=.1),(-.2,.27,0))]; o=join(P,'rock'); ao(o); export('stalag',[o])
    reset(6); P=[]
    for k in range(7): x,y=R.gauss(0,.18),R.gauss(0,.18); h=R.uniform(.1,.3); P+=[tube([(x,y,-.03),(x+.01,y,h)],[.022,.014],'plain',5,(.55,.6,.5)),lathe([(.001,h+.055),(.05,h+.045),(.085,h+.01),(.08,h-.005),(.02,h+.005)],'glow',9,(.10,.55,.42),(x+.01,y,0))]
    o=join(P,'mush'); export('mushroom',[o])
    reset(8); P=[]; o=None
    for k in range(9): a=R.random()*6.28; t=R.uniform(0,.6); L=R.uniform(.25,.7); d=Vector((math.cos(a)*math.sin(t),math.sin(a)*math.sin(t),math.cos(t))); r=L*.15; P.append(tube([(0,0,-.05),d*L*.8,d*L],[r,r*.9,.004],'glass',6,(.45,.62,.75),smooth=False))
    o=join(P,'crystal'); export('crystal',[o])
    reset(9); o=ball(.12,(0,0,.11),'plain',2,(.15,.085,.035),(1,1,1.12),noise_amt=.06); o.name='coco'; export('kokos',[o])
    reset(10); P=[card('frond',lambda u,v,a=a:(math.cos(a)*v*1.1-(u-.5)*.36*math.sin(a),math.sin(a)*v*1.1+(u-.5)*.36*math.cos(a),.05+.09*math.sin(v*3.1)+.03*a),2,5,(1.0,.95,.7)) for a in(.2,1.3,2.2)]; o=join(P,'leaf'); puff(o,(0,0,-2)); export('frondpile',[o])
if __name__=='__main__':
    sets=[palm('palm1',6.6,1.2,1),palm('palm2',5.2,2.0,2,15)]
    render('/tmp/v_palm.png',size=600,samples=12)
    tree('tree1',9,3,['clusterA','clusterB'],2.3,vines=6,dens=1.9); render('/tmp/v_tree.png',size=600,samples=12)
    tree('tree2',7,8,['clusterB','bush'],2.1,dens=1.9); tree('deadtree',5.5,12,[],dead=True)
    bush('busch',2,True); render('/tmp/v_bush.png',size=600,samples=12); bush('bush2',4,False)
    cross('fern','fern',1.25,.95,4,1,.35,.05); cross('grass1','grassA',.75,.72,3,2); cross('grass2','grassB',.7,.42,3,3); cross('reed','reed',.95,1.75,3,4,.12); cross('heilkraut','herb',.7,.5,3,5,.1,.03,(1.1,1.1,1.1))
    banana(); render('/tmp/v_ban.png',size=600,samples=12); rocks(); render('/tmp/v_rock.png',size=600,samples=12); misc()
    from PIL import Image
    w=Image.new('RGB',(3000,600)); [w.paste(Image.open('/tmp/v_%s.png'%n).convert('RGB'),(i*600,0)) for i,n in enumerate(['palm','tree','bush','ban','rock'])]; w.save('/tmp/veg.png')
