"""finish.py for the clean plate: grade + sharpen, warp the in-betweens through the plate depth, encode."""
import glob,os,subprocess,sys,time
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
R='/tmp/claude-0/s/795787191887/scratchpad/'; OUT='/home/user/Portfolio-2/rebuild/'
sys.path.insert(0,R)
src=open(R+'film_enc.py').read()
exec(src[src.index('import numpy'):src.index('n=json.load')].split('ST=np')[0]); exec('ST=np'+src[:src.index('n=json.load')].split('ST=np')[1])
G,Q=R+'plate/graded/',R+'plate/seq/'
def finish(path,to):
    if not os.path.exists(to): grade(Image.open(path)).filter(ImageFilter.UnsharpMask(radius=1.1,percent=55,threshold=2)).save(to,compress_level=1)
def key(i): finish(R+f'plate/key/k{i:04d}.png',G+f'{i:04d}.png')
code=open(R+'warp_tour.py').read()
for a,b in (('tour/graded/','plate/graded/'),('tour/seq/','plate/seq/'),('tour/depth/','plate/depth/')): assert a in code; code=code.replace(a,b)
ns={'__name__':'warpP'}; exec(compile(code,'warpP','exec'),ns)
def between(j): ns['make'](j)
def extra(p): finish(p,Q+os.path.basename(p)[1:])
if __name__=='__main__':
    t=time.time(); real=sorted(glob.glob(R+'plate/key/s*.png')+glob.glob(R+'plate/key/n*.png'))
    with ProcessPoolExecutor(4) as ex: # really rendered in-betweens first, the warp then skips them
        list(ex.map(key,range(126))); list(ex.map(extra,real)); list(ex.map(between,range(501)))
    assert all(os.path.exists(Q+f'{i:04d}.png') for i in range(501))
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','25','-i',Q+'%04d.png','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','23','-bf','0','-g','25','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',OUT+'film-plate.mp4'],check=True)
    Image.open(G+'0000.png').save(OUT+'img/plate-clean.webp',quality=86,method=6)
    print(round(time.time()-t),'s',os.path.getsize(OUT+'film-plate.mp4')//1024,'KB')
