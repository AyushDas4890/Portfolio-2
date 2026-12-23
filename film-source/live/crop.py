import sys
from PIL import Image
# crop.py out gain scale  k:x0,y0,x1,y1 ...   -> rows original|plate (raw)
R='/tmp/claude-0/s/795787191887/scratchpad/'; o,g,s,*it=sys.argv[1:]; g=float(g); s=float(s); rows=[]
for t in it:
    k,b=t.split(':'); b=tuple(map(int,b.split(',')))
    a=[Image.open(d+k+'.png').convert('RGB').crop(b).point(lambda v:min(255,int(v*g))) for d in ((R+'tour/key2/',R+'plate/key/') if k[0] in 'ksn' else (R+'tour/seqS/',R+'plate/seq/'))]
    w,h=int(a[0].width*s),int(a[0].height*s); r=Image.new('RGB',(2*w+8,h+6)); r.paste(a[0].resize((w,h),3),(0,0)); r.paste(a[1].resize((w,h),3),(w+8,0)); rows.append(r)
im=Image.new('RGB',(max(r.width for r in rows),sum(r.height for r in rows))); y=0
for r in rows: im.paste(r,(0,y)); y+=r.height
im.save(R+'plate/look/'+o)
