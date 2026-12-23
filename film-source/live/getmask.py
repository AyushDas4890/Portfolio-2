import json,math
import numpy as np
from PIL import Image,ImageDraw
R='/tmp/claude-0/s/795787191887/scratchpad/'; CAM=json.load(open(R+'tour/cam.json'))['cam']
def getmask(k):
    """visible moving parts + where the relay's two posts mirror in the top of their plinth"""
    im=Image.open(R+f'plate/mask/{k}.png').convert('L').point(lambda v:255*(v>8)); d=ImageDraw.Draw(im)
    x,y,z,a,p=CAM[int(k[1:])*(4 if k[0]=='k' else 1)]
    r=np.array([math.cos(a),math.sin(a),0]); f=np.array([-math.sin(a)*math.cos(p),math.cos(a)*math.cos(p),math.sin(p)]); u=np.cross(r,f)
    for dy,top in((.62,1.1),(-.62,.77)):
        q=[]
        for h in(.57,max(.55-(top-.55),.2)):
            v=np.array([-5,11+dy,h])-(x,y,z); w=v@f
            if w>.5: q.append((640+853.333*(v@r)/w,360-853.333*(v@u)/w,853.333*.1/w))
        if len(q)==2 and q[0][2]>1.5:
            w=q[0][2]; d.line([q[0][:2],q[1][:2]],fill=255,width=max(2,int(2*w)))
            for X,Y,_ in q: d.ellipse([X-w,Y-w,X+w,Y+w],fill=255)
    return np.asarray(im)>8
