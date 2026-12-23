import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
R='/tmp/claude-0/s/795787191887/scratchpad/'
def L(d,i): return np.asarray(Image.open(R+d+f'/{i:04d}.png').convert('RGB')).astype(int)
def f(i): # brighter-than-original pixels far from change, and hue-less leftovers: compare frame to frame change
    a,b=L('tour/seqS',i),L('plate/seq',i); d=np.abs(a-b).max(-1); return i,round(float((d>6).mean()),3),b.mean().round(2)
with ProcessPoolExecutor(4) as ex: r=list(ex.map(f,range(501)))
m=np.array([x[2] for x in r]); j=np.abs(m[1:-1]-(m[:-2]+m[2:])/2); print('mean jumps',[(int(i)+1,round(float(j[i]),2)) for i in np.argsort(-j)[:12]])
c=np.array([x[1] for x in r]); j=np.abs(c[1:-1]-(c[:-2]+c[2:])/2); print('changed-area jumps',[(int(i)+1,round(float(j[i]),3)) for i in np.argsort(-j)[:12]])
