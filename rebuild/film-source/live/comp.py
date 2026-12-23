import os,json,sys,shutil
import numpy as np
from PIL import Image
sys.path.insert(0,'/tmp/claude-0/s/795787191887/scratchpad/plate')
from getmask import getmask
from scipy.ndimage import distance_transform_edt as edt
from concurrent.futures import ProcessPoolExecutor
R='/tmp/claude-0/s/795787191887/scratchpad/'; P=R+'plate/'; BX=json.load(open(P+'boxes.json')); GROW,FEA=4,6
def comp(k):
    to=P+f'key/{k}.png'; src=R+f'tour/key2/{k}.png'
    if not BX[k]: shutil.copyfile(src,to); return
    a=np.asarray(Image.open(src).convert('RGB')).astype(np.float32); m=getmask(k)
    w=np.clip(1-(edt(~m)-GROW)/FEA,0,1); w=w*w*(3-2*w); f=np.zeros_like(a); c=np.zeros(m.shape,bool)
    for b,(x0,y0,x1,y1) in enumerate(BX[k]):
        im=np.asarray(Image.open(P+f'fill2/{k}_{b}.png').convert('RGB')); f[y0:y1,x0:x1]=im[y0:y1,x0:x1]; c[y0:y1,x0:x1]=True
    assert not (m&~c).any(),k
    w=np.where(c,w,0)[...,None]; d=np.abs(f-a)[(w[...,0]>0)&(w[...,0]<.3)]
    Image.fromarray(np.clip(a*(1-w)+f*w+.5,0,255).astype('uint8')).save(to,compress_level=1)
    return k,round(float(d.mean()),2),round(float(np.percentile(d,99)),1)
if __name__=='__main__':
    ks=sys.argv[1].split(',') if len(sys.argv)>1 else sorted(BX)
    with ProcessPoolExecutor(4) as ex: r=[x for x in ex.map(comp,ks) if x]
    r.sort(key=lambda x:-x[1]); print(len(ks),'composites; largest edge differences',r[:8])
