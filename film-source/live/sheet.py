import sys
from PIL import Image,ImageEnhance
P='/tmp/claude-0/s/795787191887/scratchpad/plate/'; d,o,cols,*ks=sys.argv[1:]; cols=int(cols); g=float(d.split(':')[1]) if ':' in d else 1; d=d.split(':')[0]
w=1920//cols; h=w*9//16; im=Image.new('RGB',(w*cols,h*((len(ks)+cols-1)//cols)))
for i,k in enumerate(ks): im.paste(Image.open(P+d+'/'+k+'.png').convert('RGB').point(lambda v:min(255,int(v*g))).resize((w,h),3),(i%cols*w,i//cols*h))
im.save(P+'look/'+o)
