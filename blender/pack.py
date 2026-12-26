"""Alle GLB zu assets/models.bin packen; Normalen, Farben, UV werden dabei verkleinert"""
import struct,json,glob,os,numpy as np
D='/home/claude/blend/out/'; CT={5120:'i1',5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4',5122:'<i2'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def squeeze(d):
    n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B=d[28+n:]; sem={}
    for m in j.get('meshes',[]):
        for p in m['primitives']:
            for k,a in p['attributes'].items(): sem[a]=k
    out=b''; bv=[]
    for i,A in enumerate(j['accessors']):
        V=j['bufferViews'][A['bufferView']]; o=V.get('byteOffset',0)+A.get('byteOffset',0); c=NC[A['type']]; a=np.frombuffer(B,CT[A['componentType']],A['count']*c,o).reshape(-1,c); s=sem.get(i,''); 
        if s=='NORMAL': q=np.zeros((len(a),4),'i1'); q[:,:3]=np.round(np.clip(a,-1,1)*127); a=q; A['componentType']=5120; A['normalized']=True
        elif s=='COLOR_0':
            f=a.astype(np.float32)/(65535 if a.dtype.kind=='u' and a.itemsize==2 else 255 if a.dtype.kind=='u' else 1); k=2. # Bereich bis 2 erlauben (Aufhellung), Shader-seitig ueber Material
            a=np.round(np.clip(f,0,1)*65535).astype('<u2'); A['componentType']=5123; A['normalized']=True
            if a.shape[1]==3: a=np.concatenate([a,np.full((len(a),1),65535,'<u2')],1); A['type']='VEC4'
        elif s=='JOINTS_0' and a.max()<256: a=a.astype('u1'); A['componentType']=5121
        elif s=='WEIGHTS_0': a=np.round(a*255).astype('u1'); A['componentType']=5121; A['normalized']=True
        A.pop('min',None) if s!='POSITION' and s else None; A.pop('max',None) if s!='POSITION' and s else None; A.pop('byteOffset',None); r=a.tobytes(); r+=b'\0'*(-len(r)%4); v={'buffer':0,'byteOffset':len(out),'byteLength':len(r)}
        if s=='NORMAL': v['byteStride']=4
        A['bufferView']=len(bv); bv.append(v); out+=r
    j['bufferViews']=bv; j['buffers']=[{'byteLength':len(out)}]; js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); return struct.pack('<4sII',b'glTF',2,28+len(js)+len(out))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(out),b'BIN\0')+out
if __name__=='__main__':
    idx={};b=b'';o=0
    for f in sorted(glob.glob(D+'*.glb')): d0=open(f,'rb').read(); d=squeeze(d0); o+=len(d0); idx[os.path.basename(f)[:-4]]=[len(b),len(d)]; b+=d+b'\0'*(-len(d)%4)
    j=json.dumps(idx,separators=(',',':')).encode(); j+=b' '*(-(len(j)+4)%4); open('/home/claude/game/assets/models.bin','wb').write(struct.pack('<I',len(j))+j+b); print(len(idx),'Modelle',o//1024,'->',len(b)//1024,'KB')
