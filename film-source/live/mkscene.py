# writes scene_plate.py = scene.py + tagging of the moving parts (PARTS: id -> [objects]); nothing else changes
R='/tmp/claude-0/s/795787191887/scratchpad/'
s=open(R+'blend/scene.py').read()
def sub(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
sub("# ---------- bay furniture shared\n","""# ---------- tagging of the moving parts
PARTS={}; _SEEN=set()
def seen(): _SEEN.update(o.name for o in COL.objects)
def tag(pid):
    PARTS.setdefault(pid,[]).extend(o for o in COL.objects if o.name not in _SEEN); seen()
# ---------- bay furniture shared
""")
sub("sx,y=BAYS[0]; plinth(-5,y,1.5,3.6,.55)\n","sx,y=BAYS[0]; plinth(-5,y,1.5,3.6,.55); seen()\n")
a="cyl((-5,y-.62,.62),.05,.3,'copper')\n"; sub(a,a+"tag('relay')\n")
sub("cyl((5,y,.95),.05,1.1,'copper'); sphere(c,.62,'gloss',64)\n","cyl((5,y,.95),.05,1.1,'copper'); seen(); sphere(c,.62,'gloss',64)\n")
sub("rg=[c+1.95*","tag('atoms')\nrg=[c+1.95*")
sub("tube(rg,.017,'strip',True,False)\n","tube(rg,.017,'strip',True,False); tag('ring')\n")
sub("    for q in range(i+1): cyl((-5.1,yy,z0+.42+q*.27),.2,.055,mt,40,None,.012)\n",
    "    for q in range(i+1): seen(); cyl((-5.1,yy,z0+.42+q*.27),.2,.055,mt,40,None,.012); tag(f'disc-{i}-{q}')\n")
sub("cyl((5,y,.03),1.0,.05,'strip',72)\n","cyl((5,y,.03),1.0,.05,'strip',72); seen()\n")
a="sphere(B,.115,'blue',28)\n"; sub(a,a+"tag('helix')\n")
sub("plinth(-5,y,1.4,3.6,.4); zc=2.05\n","plinth(-5,y,1.4,3.6,.4); zc=2.05; seen()\n")
sub("xf=-5+.215\n","xf=-5+.215; tag('pill')\n")
a="(.02,.05,h),'dot',.008)\n"; sub(a,a[:-1]+"; tag(f'bar-{i}')\n")
a=".012,'copper',smooth=False)\nscreen(-1,y+3.0,2.35,2.6"; sub(a,".012,'copper',smooth=False)\ntag('pill')\nscreen(-1,y+3.0,2.35,2.6")
a="(.012,.86,.02),'strip')\n"; sub(a,a[:-1]+"; seen()\n")
a=".35,0,.4).m,36,(.7,1,1))\n"; sub(a,a[:-1]+"; tag(f'fruit-{i}')\n")
open(R+'plate/scene_plate.py','w').write(s)
