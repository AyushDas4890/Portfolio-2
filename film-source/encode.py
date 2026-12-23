"""Step 2 (no arguments): grade the key frames and write the stills.  Step 5 (--film): encode ../rebuild/film.mp4 from seq/.
Then add 'd' to cam.json (typical scene depth at every key frame: 1/median(1/depth)) and paste it into <script id="cam"> in ../rebuild/index.html, and match FIRST, GAP and HOLD there if path.py changed.
Needs ffmpeg, numpy, pillow, scipy, OpenEXR."""
import glob,os,sys,subprocess
import numpy as np
from PIL import Image,ImageFilter
H=os.path.dirname(os.path.abspath(__file__))+'/'; OUT=os.path.dirname(H[:-1])+'/rebuild/'
ST=np.array([0x15,0x0B,0x04])/255
def grade(im):
    a=np.asarray(im.convert('RGB')).astype(np.float32)/255; w,h=im.size
    hi=Image.fromarray((np.clip((a-.72)/.28,0,1)*255).astype('uint8')).resize((w//4,h//4),Image.BILINEAR)
    g=sum(np.asarray(hi.filter(ImageFilter.GaussianBlur(r)).resize((w,h),Image.BICUBIC)).astype(np.float32)/255*k for r,k in((3,.10),(12,.16),(34,.16)))
    a=1-(1-a)*(1-np.clip(g*np.array([1,.62,.36]),0,1)); return Image.fromarray((np.clip(1-(1-a)*(1-ST),0,1)*255+.5).astype('uint8')).filter(ImageFilter.UnsharpMask(radius=1.1,percent=55,threshold=2))
if '--film' not in sys.argv:
    os.makedirs(H+'graded',exist_ok=True); K=sorted(glob.glob(H+'key/*.png'))
    for f in K: grade(Image.open(f)).save(H+'graded/'+os.path.basename(f),compress_level=1)
    Image.open(H+'graded/0000.png').save(OUT+'img/plate.webp',quality=84,method=6); Image.open(H+'graded/'+os.path.basename(K[-1])).save(OUT+'img/hall.webp',quality=82,method=6)
    for i,s in enumerate(('relay','c4future','research-assistant','cancer-tf','dynamic-island','fruit-ripeness')): grade(Image.open(H+f'stills/{i}.png')).save(OUT+f'img/bay-{s}.webp',quality=82,method=6)
else:
  for f in glob.glob(H+'close/*.png'): grade(Image.open(f)).save(H+'seq/'+os.path.basename(f),compress_level=1)
  subprocess.run(['ffmpeg','-v','error','-y','-framerate','25','-i',H+'seq/%04d.png','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','23','-bf','0','-g','25','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',OUT+'film.mp4'],check=True)
