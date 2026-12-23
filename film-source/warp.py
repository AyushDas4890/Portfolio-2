"""Step 4: three in-between frames for every pair of key frames, reprojected through depth."""
# in-between frames: for each pixel of the new camera, look the same point of the hall up in both rendered neighbours
import json,os,sys,time,math
import numpy as np, OpenEXR
from scipy.ndimage import map_coordinates
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
R=os.path.dirname(os.path.abspath(__file__))+'/'; W,H=1280,720; F=1280*24/36
C=json.load(open(R+'cam.json')); cams=C['cam']; N=C['n']; SUB=C['sub']
X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
def depth(i):
    f=OpenEXR.File(R+f'depth/{i:04d}.exr',separate_channels=True); ch=f.parts[0].channels if len(f.parts)==1 else None
    for p in f.parts:
        for k,c in p.channels.items():
            if 'depth' in k.lower() or k.endswith('.Z') or k=='Z' or '.Depth.' in k: return np.minimum(np.asarray(c.pixels,dtype=np.float32),500)
    raise SystemExit([list(p.channels) for p in f.parts])
def basis(c):
    y,p=c[3],c[4]; fw=np.array([-math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)]); r=np.array([math.cos(y),math.sin(y),0]); return r,np.cross(r,fw),fw
def look(img,d,cam,P):
    r,u,f=basis(cam); q=P-np.array(cam[:3]); z=q@f; ok=z>.05; zz=np.where(ok,z,1); x=W/2+F*(q@r)/zz-.5; y=H/2-F*(q@u)/zz-.5
    ok&=(x>-.5)&(x<W-.5)&(y>-.5)&(y<H-.5)
    dd=map_coordinates(d,[y,x],order=0,mode='nearest'); vis=ok&(np.abs(dd-zz)<.03*zz+.06)
    return np.stack([map_coordinates(img[...,k],[y,x],order=1,mode='nearest') for k in range(3)],-1),vis,ok
def make(j):
    q=R+f'seq/{j:04d}.png'
    if os.path.exists(q): return
    a,k=divmod(j,SUB); src=lambda n:np.asarray(Image.open(R+f'graded/{n:04d}.png').convert('RGB'),dtype=np.float32)
    if k==0: Image.open(R+f'graded/{a:04d}.png').save(q,compress_level=1); return
    r,u,f=basis(cams[j]); d=depth(j); P=np.array(cams[j][:3])+d[...,None]*(f+((X-W/2)/F)[...,None]*r-((Y-H/2)/F)[...,None]*u)
    A,B=src(a),src(a+1); ia,va,oa=look(A,depth(a*SUB),cams[a*SUB],P); ib,vb,ob=look(B,depth(a*SUB+SUB),cams[a*SUB+SUB],P); t=k/SUB
    wa=(1-t)*np.where(va,1,np.where(oa,.02,1e-4)); wb=t*np.where(vb,1,np.where(ob,.02,1e-4)); s=(wa+wb)[...,None]
    Image.fromarray(np.clip((ia*wa[...,None]+ib*wb[...,None])/s+.5,0,255).astype('uint8')).save(q,compress_level=1)
if __name__=='__main__':
    os.makedirs(R+'seq',exist_ok=True); js=list(map(int,sys.argv[1].split(','))) if len(sys.argv)>1 else range(N); t=time.time()
    with ProcessPoolExecutor(4) as ex: list(ex.map(make,js))
    if len(sys.argv)==1: open(R+'seq/done','w').write('1')
    print('warped',len(js),round(time.time()-t,1),'s')
