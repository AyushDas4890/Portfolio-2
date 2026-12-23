import os,json,sys
import numpy as np
from PIL import Image
sys.path.insert(0,'/tmp/claude-0/s/795787191887/scratchpad/plate')
from getmask import getmask
from scipy.ndimage import binary_dilation,label,find_objects
R='/tmp/claude-0/s/795787191887/scratchpad/plate/'; PAD=24; OVER=45000
out={}; tot=0
for f in sorted(os.listdir(R+'mask')):
    m=getmask(f[:-4])
    l,n=label(binary_dilation(m,iterations=12)); bs=[]
    for s in find_objects(l): # tight box of the raw mask + pad
        ys,xs=np.nonzero(m[s]); y,x=s[0].start,s[1].start
        bs.append([max(0,x+xs.min()-PAD),max(0,y+ys.min()-PAD),min(1280,x+xs.max()+1+PAD),min(720,y+ys.max()+1+PAD)])
    A=lambda b:(b[2]-b[0])*(b[3]-b[1]); U=lambda a,b:[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]
    while len(bs)>1:
        g,i,j=max((A(bs[i])+A(bs[j])+OVER-A(U(bs[i],bs[j])),i,j) for i in range(len(bs)) for j in range(i))
        if g<0: break
        u=U(bs[i],bs[j]); bs=[b for k,b in enumerate(bs) if k not in(i,j)]+[u]
    out[f[:-4]]=[[int(v) for v in b] for b in bs]; tot+=sum(map(A,bs))
json.dump(out,open(R+'boxes.json','w'))
print(len(out),'frames',sum(map(len,out.values())),'boxes, empty',sum(not v for v in out.values()),'mean fraction',round(tot/len(out)/921600,3))
