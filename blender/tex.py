import numpy as np, cv2, cairocffi as cairo, math, os
OUT='/home/claude/game/assets/tex/'; N=512
rng=np.random.default_rng(7)
def fbm(n,f0,oct=5,gain=.5,seed=0,fy=None):
    r=np.random.default_rng(seed); a=np.zeros((n,n),np.float32); amp=1;tot=0
    fx=f0; fy=fy or f0
    for o in range(oct):
        g=r.random((fy,fx),dtype=np.float32); g=np.pad(g,2,mode='wrap')
        X=(np.arange(n)+.5)/n*fx-.5+2; Y=(np.arange(n)+.5)/n*fy-.5+2
        mx,my=np.meshgrid(X.astype(np.float32),Y.astype(np.float32))
        a+=amp*cv2.remap(g,mx,my,cv2.INTER_CUBIC); tot+=amp; amp*=gain; fx*=2; fy*=2
        if max(fx,fy)>n: break
    a/=tot; return (a-a.min())/(a.max()-a.min())
def worley(n,k,seed=0,m=0):
    r=np.random.default_rng(seed); p=r.random((k*k,2)); gx,gy=np.meshgrid(np.arange(k),np.arange(k))
    p=(np.stack([gx.ravel(),gy.ravel()],1)+p)/k
    y,x=np.mgrid[0:n,0:n].astype(np.float32)/n; d1=np.full((n,n),9.,np.float32); d2=d1.copy(); idx=np.zeros((n,n),int)
    for i,(px,py) in enumerate(p):
        dx=np.abs(x-px); dx=np.minimum(dx,1-dx); dy=np.abs(y-py); dy=np.minimum(dy,1-dy); d=np.sqrt(dx*dx+dy*dy)*k
        c=d<d1; d2=np.where(c,d1,np.minimum(d2,d)); idx=np.where(c,i,idx); d1=np.where(c,d,d1)
    return d1,d2,idx
def mixc(t,stops):
    t=np.clip(t,0,1); xs=[s[0] for s in stops]; return np.stack([np.interp(t,xs,[s[1][i] for s in stops]) for i in range(3)],-1)
def normal(h,s):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s*N/64; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s*N/64
    n=np.stack([-gx,gy,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return n*.5+.5
def cavity(h,s=1.):
    b=cv2.GaussianBlur(np.tile(h,(3,3)).astype(np.float32),(0,0),6)[N:2*N,N:2*N]; return np.clip(1+(h-b)*s,.35,1.5)[...,None]
def save(name,c,q=86):
    c=np.clip(c*255,0,255).astype(np.uint8)[...,::-1]; cv2.imwrite(OUT+name+'.jpg',c,[cv2.IMWRITE_JPEG_QUALITY,q])
def pair(name,c,h,s): 
    c=c*cavity(h); save(name,c); save(name+'_n',normal(h,s),88); return c,normal(h,s)
def strokes(count,lmin,lmax,wmin,wmax,cols,seed,bg,curve=.3,ang=None):
    """viele kleine Halme/Blaetter tileable; liefert Farbe + Hoehe"""
    r=np.random.default_rng(seed); sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); c=cairo.Context(sf); c.set_source_rgb(*bg); c.paint()
    hf=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); hc=cairo.Context(hf); hc.set_source_rgb(0,0,0); hc.paint()
    for i in range(count):
        t=i/count; x,y=r.random(2)*N; a=r.random()*6.283 if ang is None else ang+r.normal()*.35; l=r.uniform(lmin,lmax); w=r.uniform(wmin,wmax); b=r.normal()*curve
        col=np.array(cols[r.integers(len(cols))])*(.45+.65*t)*r.uniform(.8,1.2)
        for ox in(-N,0,N):
            for oy in(-N,0,N):
                X,Y=x+ox,y+oy
                if not(-60<X<N+60 and -60<Y<N+60): continue
                ex,ey=X+math.cos(a)*l,Y+math.sin(a)*l; nx,ny=-math.sin(a),math.cos(a); mx,my=(X+ex)/2+nx*b*l,(Y+ey)/2+ny*b*l
                for cc,src in((c,tuple(np.clip(col,0,1))),(hc,(t,t,t))):
                    cc.move_to(X,Y); cc.curve_to(mx+nx*w,my+ny*w,mx+nx*w,my+ny*w,ex,ey); cc.curve_to(mx-nx*w,my-ny*w,mx-nx*w,my-ny*w,X,Y); cc.set_source_rgb(*src); cc.fill()
    f=lambda s: np.frombuffer(s.get_data(),np.uint8).reshape(N,N,4)[...,2::-1].astype(np.float32)/255
    return f(sf).copy(), f(hf)[...,0].copy()
L=[];Nn=[]
# --- Boden: Sand, Gras, Dschungel, Fels, Schlamm, Kies
g=fbm(N,4,3,seed=1); rip=np.sin((np.mgrid[0:N,0:N][0]/N*9+g*3.4+fbm(N,9,3,seed=11)*.8)*2*np.pi)*.5+.5; rip=rip*np.clip(fbm(N,3,2,seed=12)*2.2-.6,0,1); grain=fbm(N,128,2,seed=2)
h=rip*.16+grain*.34+g*.4; c=mixc(g*.55+grain*.34+rip*.09+.02,[(0,(.40,.32,.22)),(.5,(.56,.47,.34)),(1,(.70,.61,.46))])
peb=worley(N,22,3); m=(peb[0]<.13)&(np.isin(peb[2],np.random.default_rng(4).choice(484,60))); c[m]=c[m]*.55+.12; h[m]+=.4
a=pair('_s',c,h,.5); L.append(a[0]);Nn.append(a[1])
c,h=strokes(9000,9,24,.7,1.8,[(.33,.37,.15),(.27,.33,.13),(.42,.41,.20),(.22,.29,.12),(.47,.42,.25)],5,(.09,.09,.045)); h=h*.8+fbm(N,6,3,seed=6)*.2
c*= .78+.45*fbm(N,3,4,seed=8)[...,None]; a=pair('_g',c,h,.45); L.append(a[0]);Nn.append(a[1])
c,h=strokes(2600,14,34,3,7,[(.30,.21,.11),(.22,.15,.08),(.36,.26,.13),(.17,.19,.08),(.26,.24,.11)],9,(.07,.05,.03),.15); c*=.7+.5*fbm(N,4,4,seed=10)[...,None]
a=pair('_j',c,h,.6); L.append(a[0]);Nn.append(a[1])
def rock(seed):
    f=fbm(N,4,7,.6,seed); r=1-np.abs(fbm(N,4,7,.6,seed+1)*2-1); r2=1-np.abs(fbm(N,9,6,.6,seed+7)*2-1); wob=fbm(N,3,4,seed=seed+3)
    st=fbm(N,2,6,.62,seed+4,fy=9); crack=np.clip((.985-r)*14,0,1)*np.clip((.985-r2)*10+.3,0,1); h=f*.45+st*.5+r*.12+crack*.18
    c=mixc(f*.55+st*.5+fbm(N,64,3,seed=seed+9)*.12-.08,[(0,(.17,.165,.155)),(.35,(.32,.31,.29)),(.65,(.46,.44,.41)),(1,(.62,.60,.55))]); moss=np.clip((wob-.66)*5,0,1)[...,None]*.4
    c=c*(.62+.38*crack[...,None]); c=c*(1-moss)+np.array([.20,.23,.11])*moss; return c,h
c,h=rock(20); a=pair('rock',c,h,1.1); L.append(a[0]);Nn.append(a[1])
f=fbm(N,4,7,.6,30); w=worley(N,30,31); pb=np.clip(1-w[0]*2.6,0,1)*(np.random.default_rng(5).random(900)[w[2]]>.95); h=f*.7+fbm(N,40,3,seed=32)*.25+pb*.5; c=mixc(f*.8+fbm(N,30,3,seed=35)*.25,[(0,(.15,.115,.08)),(.5,(.27,.21,.15)),(1,(.42,.34,.24))])+pb[...,None]*.05; a=pair('_m',c,h,.7); L.append(a[0]);Nn.append(a[1])
w=worley(N,16,33); h=np.sqrt(np.clip(1-w[0]*1.25,0,1)); tone=np.random.default_rng(3).random(256)[w[2]]; c=mixc(tone*.7+fbm(N,16,3,seed=34)*.3,[(0,(.22,.20,.18)),(1,(.52,.49,.44))])*(.35+.65*h[...,None]); a=pair('_k',c,h,.9); L.append(a[0]);Nn.append(a[1])
for n in 'sgjmk': os.remove(OUT+f'_{n}.jpg'); os.remove(OUT+f'_{n}_n.jpg')
save('ground',np.concatenate(L,0),84); save('ground_n',np.concatenate(Nn,0),84)
# --- Objektmaterialien
y,x=np.mgrid[0:N,0:N]/N
f=fbm(N,4,6,seed=40); ring=((y*7+fbm(N,4,2,seed=41)*.35)%1); h=ring**.6*.7+fbm(N,64,2,seed=42,fy=8)*.35; c=mixc(ring*.5+f*.5,[(0,(.16,.12,.09)),(.5,(.33,.27,.20)),(1,(.47,.41,.32))]); pair('bark_palm',c,h,.8)
f=fbm(N,20,5,.55,44,fy=4); r=1-np.abs(f*2-1); h=r*.7+fbm(N,64,2,seed=45,fy=16)*.3; mo=np.clip((fbm(N,3,4,seed=46)-.5)*4,0,1)[...,None]*.5; c=mixc(h,[(0,(.09,.07,.05)),(.5,(.24,.19,.14)),(1,(.38,.32,.25))]); c=c*(1-mo)+np.array([.17,.20,.09])*mo; pair('bark',c,h,1.1)
P=4; pl=(x*P); pi=pl.astype(int); e=np.minimum(pl%1,1-pl%1); gr=fbm(N,64,4,.6,50,fy=3); tone=np.array([.85,1.05,.75,.95])[pi][...,None]; edge=np.clip(e*22,0,1); h=gr*.45+edge*.55; c=mixc(gr,[(0,(.20,.145,.09)),(.6,(.39,.30,.20)),(1,(.52,.43,.31))])*tone*(.3+.7*edge[...,None]); pair('wood',c,h,.8)
f=fbm(N,5,7,.6,60); g=fbm(N,40,3,seed=61); m=np.clip((f-.38)*5,0,1)[...,None]; ru=mixc(g*.6+f*.4,[(0,(.16,.07,.035)),(.5,(.34,.16,.07)),(1,(.50,.27,.12))]); me=mixc(g,[(0,(.22,.23,.23)),(1,(.34,.35,.345))]); pair('rust',ru*m+me*(1-m),g*.4*m[...,0]+f*.4,.7)
f=fbm(N,6,6,.6,70); s=fbm(N,96,2,seed=71,fy=3); seam=np.minimum(np.abs((x*2)%1-.5),np.abs((y*2)%1-.5)); sm=np.clip(seam*90,0,1); rx=((x*32)%1-.5)**2+((y*32)%1-.5)**2; riv=(rx<.05)&(seam>.012)&(seam<.03); d=np.clip((f-.55)*4,0,1)[...,None]
c=mixc(s*.5+f*.5,[(0,(.46,.47,.46)),(1,(.68,.69,.67))])*(1-d)+np.array([.30,.24,.17])*d; h=.5+.15*s-.3*(1-sm)+riv*.25; pair('alu',c*(.45+.55*sm[...,None]),h,.7)
wv=(np.sin(x*2*np.pi*64)*np.sin(y*2*np.pi*64))*.5+.5; f=fbm(N,4,6,seed=75); pair('cloth',mixc(f*.8+wv*.2,[(0,(.36,.33,.27)),(1,(.66,.62,.53))]),wv*.35+f*.65,.5)
c,h=strokes(5200,40,95,1,2.6,[(.45,.37,.21),(.36,.28,.15),(.52,.44,.27),(.29,.22,.12)],80,(.10,.075,.04),.05,math.pi/2); pair('thatch',c,h,.8)
c,h=strokes(9000,10,26,.8,1.7,[(.42,.40,.38),(.55,.52,.49),(.33,.31,.29)],81,(.22,.2,.19),.1,math.pi/2); pair('fur',c*1.25,h,.6)
w=worley(N,26,83); h=np.sqrt(np.clip(1-w[0]*1.1,0,1)); pair('scales',mixc(fbm(N,6,4,seed=84),[(0,(.34,.34,.34)),(1,(.74,.74,.74))])*(.35+.75*h[...,None]),h,.9)
f=fbm(N,8,5,seed=86); pair('skin',mixc(f,[(0,(.80,.80,.80)),(1,(.98,.98,.98))]),f*.3,.3)
h=1-np.abs(fbm(N,5,5,.5,95)*2-1); h2=fbm(N,9,4,.5,96); save('water_n',normal(h*.6+h2*.4,.55),88)
# --- Blattatlas (cairo)
A=1024; sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,A,A); c=cairo.Context(sf); r=np.random.default_rng(90)
def leaf(x,y,a,l,w,col,vein=True,tip=.55):
    c.save(); c.translate(x,y); c.rotate(a)
    g=cairo.LinearGradient(0,-w,0,w); k=np.array(col); 
    g.add_color_stop_rgb(0,*np.clip(k*1.12,0,1)); g.add_color_stop_rgb(.48,*np.clip(k*.92,0,1)); g.add_color_stop_rgb(.52,*np.clip(k*.7,0,1)); g.add_color_stop_rgb(1,*np.clip(k*.85,0,1))
    c.move_to(0,0); c.curve_to(l*.2,-w,l*tip,-w,l,0); c.curve_to(l*tip,w,l*.2,w,0,0); c.set_source(g); c.fill()
    if vein: c.move_to(0,0); c.line_to(l*.95,0); c.set_source_rgba(*np.clip(k*1.5,0,1),.55); c.set_line_width(max(1,w*.09)); c.stroke()
    c.restore()
def gcol(b=(.23,.29,.11),v=.25): 
    k=np.array(b)*r.uniform(1-v,1+v); 
    if r.random()<.10: k=k*np.array([1.7,1.15,.8])
    return k
def clip(x,y,w,h): c.save(); c.rectangle(x,y,w,h); c.clip(); c.translate(x,y)
# Palmwedel 256x1024, Stiel unten
clip(0,0,256,1024); 
for i in range(150):
    t=i/150; Y=990-t*950; s=1 if i%2 else -1; L=(118*math.sin(min(1,t*1.25+.14)*math.pi*.62)*(1-t**5)+8)*r.uniform(.85,1.05); an=-math.pi/2+s*(1.15-.55*t)
    leaf(128,Y,an,L*1.12,4.8,gcol((.26,.31,.12)),True,.3)
c.move_to(128,1024); c.line_to(128,40); c.set_source_rgb(.36,.34,.17); c.set_line_width(6); c.stroke(); c.restore()
# Bananenblatt 192x640
clip(256,0,192,640); k=np.array((.27,.36,.13)); g=cairo.LinearGradient(0,0,192,0); g.add_color_stop_rgb(0,*k*1.1);g.add_color_stop_rgb(.49,*k*.9);g.add_color_stop_rgb(.51,*k*.7);g.add_color_stop_rgb(1,*k)
c.move_to(96,640); c.line_to(96,590); c.curve_to(-10,520,-14,120,96,6); c.curve_to(206,120,202,520,96,590); c.set_source(g); c.fill_preserve(); c.clip()
for i in range(60):
    Y=580-i*9.4
    for s in(-1,1): c.move_to(96,Y); c.curve_to(96+s*30,Y-8,96+s*60,Y-20,96+s*100,Y-44); c.set_source_rgba(*(k*(1.35 if i%2 else .55)),.4); c.set_line_width(1.6); c.stroke()
c.set_operator(cairo.OPERATOR_CLEAR)
for i in range(11): 
    s=r.choice([-1,1]); Y=r.uniform(90,520); c.move_to(96+s*100,Y-46); c.line_to(96+s*r.uniform(18,50),Y-14); c.line_to(96+s*100,Y-33); c.fill()
c.set_operator(cairo.OPERATOR_OVER); c.reset_clip(); c.move_to(96,640); c.line_to(96,20); c.set_source_rgb(.44,.46,.22); c.set_line_width(7); c.stroke(); c.restore()
def cluster(x,y,w,h,n,l,wd,base,twig=True,sp=1.):
    clip(x,y,w,h); cx,cy=w/2,h*.55
    if twig:
        for i in range(7): a=r.random()*6.28; c.move_to(cx,cy); c.line_to(cx+math.cos(a)*w*.38,cy+math.sin(a)*h*.38); c.set_source_rgb(.18,.13,.08); c.set_line_width(3); c.stroke()
    for i in range(n):
        t=i/n; a=r.random()*6.283; R=(1-t)**.6*w*.36*sp; leaf(cx+math.cos(a)*R,cy+math.sin(a)*R*.95,a+r.normal()*.6,r.uniform(.7,1.1)*l,wd,gcol(base,.22)*(.55+.6*t))
    c.restore()
cluster(448,0,288,288,150,58,13,(.23,.28,.10)); cluster(736,0,288,288,110,72,20,(.18,.25,.10))
clip(448,288,288,288) # Farn
for i in range(9):
    a=-math.pi/2+(i-4)*.36+r.normal()*.05; Ln=150+r.uniform(-15,10); 
    for j in range(34):
        t=j/34; px=144+math.cos(a)*Ln*t; py=280+math.sin(a)*Ln*t*(1-.10*t)-0; 
        for s in(-1,1): leaf(px,py,a+s*1.15,24*(1-t)**.7+3,3.6,gcol((.25,.33,.12)),False)
c.restore(); cluster(736,288,288,288,230,34,9,(.20,.25,.10))
def grass(x,y,w,h,n,cols,wd,hm=1.):
    clip(x,y,w,h)
    for i in range(n):
        X=w/2+r.normal()*w*.17; b=r.normal()*w*.16+(X-w/2)*.6; H=h*r.uniform(.45,.97)*hm; k=np.array(cols[r.integers(len(cols))])*(.5+.6*i/n); W=wd*r.uniform(.7,1.2)
        g=cairo.LinearGradient(0,h,0,h-H); g.add_color_stop_rgb(0,*k*.45); g.add_color_stop_rgb(1,*np.clip(k*1.2,0,1)); c.move_to(X-W,h); c.curve_to(X-W,h-H*.5,X+b*.4,h-H*.8,X+b,h-H); c.curve_to(X+b*.4+W,h-H*.8,X+W,h-H*.5,X+W,h); c.set_source(g); c.fill()
    c.restore()
grass(256,640,256,384,110,[(.36,.38,.17),(.29,.33,.13),(.45,.41,.22)],5); grass(512,576,256,256,70,[(.31,.34,.14),(.25,.30,.12),(.50,.44,.25)],5,.8)
grass(768,576,256,448,60,[(.33,.35,.17),(.42,.36,.20)],6)
clip(768,576,256,448)
for i in range(9): X=40+i*22+r.normal()*6; Y=r.uniform(20,110); c.move_to(X,448); c.line_to(X,Y); c.set_source_rgb(.36,.33,.17); c.set_line_width(4); c.stroke(); c.move_to(X,Y+55); c.line_to(X,Y); c.set_line_cap(1); c.set_source_rgb(.26,.15,.08); c.set_line_width(12); c.stroke()
c.restore()
clip(512,832,256,192) # Heilkraut mit hellen Blueten
for i in range(26): a=-math.pi/2+r.normal()*.8; leaf(128,186,a,r.uniform(70,150),9,gcol((.30,.42,.20)))
for i in range(16):
    X,Y=128+r.normal()*48,60+r.normal()*24
    for j in range(5): leaf(X,Y,j*1.257,13,5,(.80,.78,.70),False)
    c.arc(X,Y,3,0,6.3); c.set_source_rgb(.75,.55,.15); c.fill()
c.restore()
b=np.frombuffer(sf.get_data(),np.uint8).reshape(A,A,4).astype(np.float32).copy(); al=b[...,3:]/255; col=np.where(al>0,b[...,:3]/np.maximum(al,1e-3),0)
# Farbe in transparente Bereiche ausbluten lassen (keine dunklen Raender)
w=(al>.5).astype(np.float32); acc=col*w; fill=col.copy(); done=w.copy()
for s in(2,5,12,30):
    k=cv2.GaussianBlur(w[...,0],(0,0),s)[...,None]; cc=cv2.GaussianBlur(acc,(0,0),s)/np.maximum(k,1e-4); u=(done<.5)&(k>.01); fill=np.where(u,cc,fill); done=np.where(u,1,done)
fill=np.where(done<.5,np.array([28,60,50]),fill)
out=np.concatenate([np.clip(fill,0,255),b[...,3:]],-1).astype(np.uint8); cv2.imwrite(OUT+'leaves.webp',out,[cv2.IMWRITE_WEBP_QUALITY,88]); cv2.imwrite('/home/claude/blend/leaves.png',out)
