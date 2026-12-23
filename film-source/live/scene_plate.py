import bpy, math, sys, re, json, random
import numpy as np
from mathutils import Vector, Matrix
ROOT='/tmp/claude-0/s/795787191887/scratchpad/'
random.seed(4); R=random.random
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
COL=S.collection
W,L,H=7.5,42.0,5.2           # half width, length, ceiling
BAYS=[(-1,11),(1,11),(-1,21),(1,21),(-1,31),(1,31)]

# ---------- materials
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear()
        s.out=s.a('ShaderNodeOutputMaterial')
    def a(s,k,**kw):
        n=s.t.nodes.new(k)
        for a,v in kw.items(): setattr(n,a,v)
        return n
    def l(s,a,b): s.t.links.new(a,b)
def pbr(name,color,rough=.5,metal=0,coat=0,emit=None,es=0,trans=0,ior=1.45):
    n=N(name); b=n.a('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value=srgb(color) if isinstance(color,str) else color
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    b.inputs['Transmission Weight'].default_value=trans; b.inputs['IOR'].default_value=ior
    if emit: b.inputs['Emission Color'].default_value=srgb(emit); b.inputs['Emission Strength'].default_value=es
    n.l(b.outputs[0],n.out.inputs[0]); n.b=b; return n
def from_above(n):
    """ceiling parts vanish for camera rays that look at them from above -> free cutaway"""
    src=n.out.inputs[0].links[0].from_socket
    g=n.a('ShaderNodeNewGeometry'); lp=n.a('ShaderNodeLightPath'); s=n.a('ShaderNodeSeparateXYZ')
    n.l(g.outputs['Incoming'],s.inputs[0])
    gt=n.a('ShaderNodeMath',operation='GREATER_THAN'); gt.inputs[1].default_value=0; n.l(s.outputs[2],gt.inputs[0])
    mu=n.a('ShaderNodeMath',operation='MULTIPLY'); n.l(gt.outputs[0],mu.inputs[0]); n.l(lp.outputs['Is Camera Ray'],mu.inputs[1])
    tr=n.a('ShaderNodeBsdfTransparent'); mx=n.a('ShaderNodeMixShader')
    n.l(mu.outputs[0],mx.inputs[0]); n.l(src,mx.inputs[1]); n.l(tr.outputs[0],mx.inputs[2]); n.l(mx.outputs[0],n.out.inputs[0])
    return n
def wood(name,a,b,axis=2,slat=0,rough=.45,along='Y'):
    n=pbr(name,a,rough); g=n.a('ShaderNodeNewGeometry')
    mp=n.a('ShaderNodeMapping'); sc=[9,9,9]; sc[axis]=.55; mp.inputs['Scale'].default_value=sc
    n.l(g.outputs['Position'],mp.inputs[0])
    vec=mp.outputs[0]
    if slat:
        s=n.a('ShaderNodeSeparateXYZ'); n.l(g.outputs['Position'],s.inputs[0])
        d=n.a('ShaderNodeMath',operation='DIVIDE'); d.inputs[1].default_value=slat; n.l(s.outputs[along],d.inputs[0])
        f=n.a('ShaderNodeMath',operation='FLOOR'); n.l(d.outputs[0],f.inputs[0])
        wn=n.a('ShaderNodeTexWhiteNoise',noise_dimensions='1D'); n.l(f.outputs[0],wn.inputs['W'])
        ad=n.a('ShaderNodeVectorMath',operation='MULTIPLY_ADD'); ad.inputs[1].default_value=(30,30,30)
        n.l(wn.outputs['Color'],ad.inputs[0]); n.l(vec,ad.inputs[2]); vec=ad.outputs[0]
    no=n.a('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.6; no.inputs['Detail'].default_value=7; no.inputs['Distortion'].default_value=.9
    n.l(vec,no.inputs['Vector'])
    r=n.a('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.72
    r.color_ramp.elements[0].color=srgb(a); r.color_ramp.elements[1].color=srgb(b); n.l(no.outputs[0],r.inputs[0])
    col=r.outputs[0]
    if slat:
        mr=n.a('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.55; mr.inputs['To Max'].default_value=1.2; n.l(wn.outputs['Value'],mr.inputs[0])
        m=n.a('ShaderNodeVectorMath',operation='SCALE'); n.l(col,m.inputs[0]); n.l(mr.outputs[0],m.inputs['Scale']); col=m.outputs[0]
    n.l(col,n.b.inputs['Base Color'])
    bp=n.a('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; n.l(no.outputs[0],bp.inputs['Height']); n.l(bp.outputs[0],n.b.inputs['Normal'])
    return n
def emis(name,c,s,above=False):
    n=N(name); e=n.a('ShaderNodeEmission'); e.inputs[0].default_value=srgb(c); e.inputs[1].default_value=s; n.l(e.outputs[0],n.out.inputs[0])
    return from_above(n) if above else n
M={}
M['slat']=wood('slat','#5e2f16','#bd7440',2,.19).m
M['timber']=wood('timber','#5a2c13','#a8622f',2).m
M['bench']=wood('bench','#6b3a1c','#b87841',1).m
M['black']=pbr('black','#0e0b09',.42).m
M['gloss']=pbr('gloss','#050505',.06,0,1).m
M['copper']=pbr('copper','#d98a55',.22,1).m
M['copperR']=pbr('copperR','#c06b35',.4,1).m
M['gold']=pbr('gold','#f0b63a',.25,1).m
M['blue']=pbr('blue','#2f6bd6',.25,0,1).m
M['cream']=pbr('cream','#d8c2a6',.35,0,.6).m
M['amber']=pbr('amber','#e07c00',.25,0,.6).m
M['plinth']=pbr('plinth','#1b120c',.38,0,.2).m
M['glass']=pbr('glass','#ffffff',.02,0,0,None,0,1,1.35).m
M['leaf']=pbr('leaf','#2c4a24',.5).m
M['pot']=pbr('pot','#241812',.6).m
M['ceil']=from_above(pbr('ceil','#0d0806',.8)).m
M['beam']=from_above(wood('beam','#2b150a','#4f2a14',0)).m
M['chev']=emis('chev','#ffe6c8',19,True).m
M['strip']=emis('strip','#ff8f3f',11).m
M['core']=emis('core','#ff7a1a',1.7).m
M['corehot']=emis('corehot','#ff2a08',2.2).m
M['dot']=emis('dot','#ff8a1e',12).m
M['white']=emis('white','#ffeedd',5).m
M['led']=emis('led','#7fe0c0',5).m
M['paint']=pbr('paint','#e8c9a8',.55).m
# polished concrete
n=pbr('floor','#4a372b',.25); g=n.a('ShaderNodeNewGeometry')
no=n.a('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.55; no.inputs['Detail'].default_value=9; no.inputs['Roughness'].default_value=.62; n.l(g.outputs['Position'],no.inputs['Vector'])
r=n.a('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.7
r.color_ramp.elements[0].color=srgb('#38281e'); r.color_ramp.elements[1].color=srgb('#6e5342'); n.l(no.outputs[0],r.inputs[0]); n.l(r.outputs[0],n.b.inputs['Base Color'])
mr=n.a('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.3; mr.inputs['From Max'].default_value=.7; mr.inputs['To Min'].default_value=.14; mr.inputs['To Max'].default_value=.34
n.l(no.outputs[0],mr.inputs[0]); n.l(mr.outputs[0],n.b.inputs['Roughness']); M['floor']=n.m
n=pbr('rubber','#0b0806',.62); no=n.a('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=60; g=n.a('ShaderNodeNewGeometry'); n.l(g.outputs['Position'],no.inputs['Vector'])
bp=n.a('ShaderNodeBump'); bp.inputs['Strength'].default_value=.2; n.l(no.outputs[0],bp.inputs['Height']); n.l(bp.outputs[0],n.b.inputs['Normal']); M['rubber']=n.m
# dusk window
n=N('dusk'); g=n.a('ShaderNodeNewGeometry'); s=n.a('ShaderNodeSeparateXYZ'); n.l(g.outputs['Position'],s.inputs[0])
mr=n.a('ShaderNodeMapRange'); mr.inputs['From Max'].default_value=5; n.l(s.outputs[2],mr.inputs[0])
r=n.a('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].color=srgb('#e08a4a'); e[1].color=srgb('#1d3350'); x=e.new(.38); x.color=srgb('#7b5a66'); x=e.new(.62); x.color=srgb('#38506f')
n.l(mr.outputs[0],r.inputs[0]); em=n.a('ShaderNodeEmission'); em.inputs[1].default_value=1.5; n.l(r.outputs[0],em.inputs[0]); n.l(em.outputs[0],n.out.inputs[0]); M['dusk']=n.m
def img_mat(path,s=1.0):
    n=N(path); t=n.a('ShaderNodeTexImage'); t.image=bpy.data.images.load(ROOT+'media/'+path); t.extension='EXTEND'
    e=n.a('ShaderNodeEmission'); e.inputs[1].default_value=s; n.l(t.outputs[0],e.inputs[0]); n.l(e.outputs[0],n.out.inputs[0]); return n.m

# ---------- geometry
def mesh(name,v,f,mat,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v],[],f); me.update()
    o=bpy.data.objects.new(name,me); COL.objects.link(o); me.materials.append(M[mat] if isinstance(mat,str) else mat)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
CF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def boxes(name,bs,mat,bevel=0):
    v=[];f=[]
    for (x0,x1,y0,y1,z0,z1) in bs:
        k=len(v); v+=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        f+=[tuple(k+i for i in q) for q in CF]
    o=mesh(name,v,f,mat)
    if bevel: m=o.modifiers.new('b','BEVEL'); m.width=bevel; m.segments=2
    return o
def box(c,s,mat,bevel=0,rot=None):
    o=boxes('box',[(-s[0]/2,s[0]/2,-s[1]/2,s[1]/2,-s[2]/2,s[2]/2)],mat,bevel); o.location=c
    if rot: o.rotation_euler=rot
    return o
def cyl(c,r,h,mat,seg=40,r2=None,bevel=0):
    r2=r if r2 is None else r2
    v=[];f=[]
    for k,(rr,z) in enumerate(((r,-h/2),(r2,h/2))):
        v+=[(rr*math.cos(2*math.pi*i/seg),rr*math.sin(2*math.pi*i/seg),z) for i in range(seg)]
    f=[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]+[tuple(range(seg-1,-1,-1)),tuple(range(seg,2*seg))]
    o=mesh('cyl',v,f,mat); 
    for p in o.data.polygons[:seg]: p.use_smooth=True
    o.location=c
    if bevel: m=o.modifiers.new('b','BEVEL'); m.width=bevel; m.segments=3
    return o
def sphere(c,r,mat,seg=48,scale=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=r,location=c); o=bpy.context.object
    o.data.materials.append(M[mat] if isinstance(mat,str) else mat); bpy.ops.object.shade_smooth()
    if scale: o.scale=scale
    return o
def tube(pts,r,mat,cyclic=False,smooth=True):
    cu=bpy.data.curves.new('t','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=6; cu.resolution_u=16; cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        sp.bezier_points.add(len(pts)-1)
        for b,p in zip(sp.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    else:
        sp.points.add(len(pts)-1)
        for b,p in zip(sp.points,pts): b.co=(*p,1)
    sp.use_cyclic_u=cyclic; o=bpy.data.objects.new('t',cu); COL.objects.link(o); cu.materials.append(M[mat]); return o
FONT=bpy.data.fonts.load(ROOT+'fonts/Mont800.ttf')
def text(s,loc,size,mat,rot=(0,0,0),ext=0.004):
    c=bpy.data.curves.new('x','FONT'); c.body=s; c.size=size; c.font=FONT; c.extrude=ext; c.align_x='CENTER'; c.align_y='CENTER'; c.materials.append(M[mat])
    o=bpy.data.objects.new('x',c); o.location=loc; o.rotation_euler=rot; COL.objects.link(o); return o
def area(loc,size,power,color,target=None,sy=None):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.size=size; l.color=srgb(color)[:3]
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); o.location=loc; COL.objects.link(o)
    d=(Vector(target)-Vector(loc)) if target else Vector((0,0,-1)); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; return o
def spot(loc,target,power,color,ang=55,blend=.6,r=.12):
    l=bpy.data.lights.new('s','SPOT'); l.energy=power; l.color=srgb(color)[:3]; l.spot_size=math.radians(ang); l.spot_blend=blend; l.shadow_soft_size=r
    o=bpy.data.objects.new('s',l); o.location=loc; COL.objects.link(o); o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o

# shell
boxes('floor',[(-W-.3,W+.3,-1,L+.3,-.3,0)],'floor')
boxes('ceil',[(-W-.3,W+.3,0,L,H,H+.1)],'ceil')
for sx in (-1,1):
    boxes('wall',[(min(sx*W,sx*(W+.3)),max(sx*W,sx*(W+.3)),0,L+.3,0,H)],'black')
    s=.19; bs=[]
    for i in range(int(L/s)):
        y=i*s; d=.06; a=sx*W; bs.append((min(a,a-sx*d),max(a,a-sx*d),y+.014,y+s-.014,.22,H))
    boxes('slats',bs,'slat',.006)
    boxes('skirt',[(min(sx*W,sx*(W-.09)),max(sx*W,sx*(W-.09)),0,L,0,.2)],'black')
    P=[]
    for y in (6,16,26,36): P.append((min(sx*W,sx*(W-1.35)),max(sx*W,sx*(W-1.35)),y-.42,y+.42,0,H))
    boxes('pillars',P,'timber',.02)
    boxes('pillbase',[(a-.03,b+.03,c-.03,d+.03,0,.24) for a,b,c,d,_,_ in P],'black',.01)
    # copper light lines: high on the wall, broken by pillars; under them a softer low line
    for (a,b) in ((.6,5.2),(7.0,15.0),(17.0,25.0),(27.0,35.0),(37,41.3)):
        x=sx*(W-.1); boxes('strip',[(min(x,x-sx*.03),max(x,x-sx*.03),a,b,3.92,3.965)],'strip')
    for y in (6,16,26,36): # vertical slit on the aisle face of every pillar
        x=sx*(W-1.36); boxes('slit',[(min(x,x-sx*.012),max(x,x-sx*.012),y-.02,y+.02,.5,H-.5)],'strip')
# end wall = dusk window with timber mullions
boxes('endlow',[(-W,W,L,L+.3,0,.5),(-W,-6,L,L+.3,.5,H),(6,W,L,L+.3,.5,H),(-6,6,L,L+.3,4.7,H)],'timber')
mesh('dusk',[(-6,L+.25,.5),(6,L+.25,.5),(6,L+.25,4.7),(-6,L+.25,4.7)],[(0,1,2,3)],'dusk')
boxes('mull',[(x-.05,x+.05,L-.05,L+.2,.5,4.7) for x in (-6,-4,-2,0,2,4,6)]+[(-6,6,L-.05,L+.2,z-.04,z+.04) for z in (.5,1.9,3.3,4.7)],'black')
# ceiling
boxes('beams',[(-W,W,y-.12,y+.12,H-.34,H-.02) for y in np.arange(2,L,4)],'beam',.01)
boxes('ducts',[(sx*3.9-.2,sx*3.9+.2,0,L,H-.62,H-.3) for sx in (-1,1)],'ceil')
v=[];f=[]
for y in np.arange(4,L-1,4):
    for sx in (-1,1):
        k=len(v); w=.07
        a=Vector((0,y,4.92)); b=Vector((sx*3.3,y,4.45))
        for p in (a,b):
            for dy,dz in ((-w,0),(w,0),(w,.05),(-w,.05)): v.append((p.x,p.y+dy,p.z+dz))
        f+=[(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7),(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7)]
mesh('chev',v,f,'chev')
# runner
boxes('runner',[(-1.6,1.6,1.2,40,0,.02)],'rubber')
boxes('inlay',[(sx*1.68-.03,sx*1.68+.03,1.2,40,0,.012) for sx in (-1,1)],'copperR')
boxes('ticks',[(sx*1.25-.22,sx*1.25+.22,y-.03,y+.03,.02,.024) for sx in (-1,1) for y in np.arange(3,40,2)],'paint')
for i,(sx,y) in enumerate(BAYS): text(f'0{i+1}',(sx*3.0,y-2.6,.004),1.5,'paint')

# ---------- tagging of the moving parts
PARTS={}; _SEEN=set()
def seen(): _SEEN.update(o.name for o in COL.objects)
def tag(pid):
    PARTS.setdefault(pid,[]).extend(o for o in COL.objects if o.name not in _SEEN); seen()
# ---------- bay furniture shared
def plinth(cx,cy,sx,sy,h,glow=True):
    box((cx,cy,h/2+.05),(sx,sy,h-.1),'plinth',.015)
    if glow: box((cx,cy,.045),(sx-.12,sy-.12,.03),'strip')
def screen(sx,y,z,w,h,path,s=1.0):
    x=sx*(W-.16); box((x,y,z),(.07,w+.09,h+.09),'black',.01)
    xf=x-sx*.042
    if sx<0: vs=[(xf,y-w/2,z-h/2),(xf,y+w/2,z-h/2),(xf,y+w/2,z+h/2),(xf,y-w/2,z+h/2)]
    else:    vs=[(xf,y+w/2,z-h/2),(xf,y-w/2,z-h/2),(xf,y-w/2,z+h/2),(xf,y+w/2,z+h/2)]
    o=mesh('scr',vs,[(0,1,2,3)],img_mat(path,s)); uv=o.data.uv_layers.new()
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
def plant(x,y,s=1.0):
    cyl((x,y,.24*s),.2*s,.48*s,'pot',28,.27*s,.01)
    v=[];f=[]
    for i in range(34):
        a=R()*6.283; lean=.12+.75*R()**1.2; ln=(.75+.65*R())*s; w=(.045+.05*R())*s; base=Vector((x+.08*s*math.cos(a),y+.08*s*math.sin(a),.46*s)); side=Vector((-math.sin(a),math.cos(a),0)); k=len(v); seg=6
        for j in range(seg+1):
            t=j/seg; out=lean*ln*t**1.7; up=ln*(t-.35*lean*t*t); ww=w*math.sin(math.pi*(.12+.88*t))**.8*(1 if j<seg else .05)
            p=base+Vector((math.cos(a)*out,math.sin(a)*out,up)); v+=[p-side*ww,p+Vector((0,0,-.02*s)),p+side*ww]
        for j in range(seg):
            q=k+3*j; f+=[(q,q+1,q+4,q+3),(q+1,q+2,q+5,q+4)]
    mesh('leaf',v,f,'leaf',True)
def bench(x,y,ln=1.9):
    box((x,y,.43),(.46,ln,.08),'bench',.012)
    for d in (-1,1): box((x,y+d*(ln/2-.2),.2),(.38,.06,.4),'black',.006)
def bay_lights(sx,y,p=1.0):
    x=sx*5.0
    spot((sx*2.6,y-1.8,H-.5),(x,y,1.3),300*p,'#ffd9ae',50)
    spot((sx*2.9,y+2.0,H-.5),(x,y,1.2),150*p,'#ffc48a',55)
    area((sx*(W-.5),y,H-.5),.5,55*p,'#ffb678',(sx*(W-.1),y,1.5),7)

# 01 relay : its logo, cast in ceramic
svg=open(ROOT+'media/relay_logo.svg').read(); d=re.search(r' d="([^"]+)"',svg).group(1)
polys=[[tuple(map(float,p.split())) for p in re.findall(r'[ML](-?[\d.]+ -?[\d.]+)',s)] for s in d.split('Z') if s.strip()]
sx,y=BAYS[0]; plinth(-5,y,1.5,3.6,.55); seen()
for i,p in enumerate(polys):
    cu=bpy.data.curves.new('logo','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=.2; cu.bevel_depth=.09; cu.bevel_resolution=6
    sp=cu.splines.new('POLY'); sp.points.add(len(p)-1); sp.use_cyclic_u=True
    for q,(px,py) in zip(sp.points,p): q.co=(px*.0118,-py*.0118,0,1)
    o=bpy.data.objects.new('logo',cu); COL.objects.link(o); cu.materials.append(M['amber' if i==0 else 'cream'])
    o.matrix_world=Matrix.Translation((-5+(.16 if i==0 else -.10),y,1.85))@Matrix.Rotation(math.radians(90),4,'Z')@Matrix.Rotation(math.radians(90),4,'X')
cyl((-5,y+.62,.75),.05,.7,'copper'); cyl((-5,y-.62,.62),.05,.3,'copper')
tag('relay')
screen(-1,y+3.0,2.35,2.3,1.44,'relay_landing-1.jpg',.55); bay_lights(-1,y); bench(-3.1,y+2.6)
# 02 c4future : one molecule of CO2, with its interval ring
sx,y=BAYS[1]; plinth(5,y,1.5,3.0,.5); c=Vector((5,y,1.95)); ax=Vector((0,math.cos(.2),math.sin(.2)))
cyl((5,y,.95),.05,1.1,'copper'); seen(); sphere(c,.62,'gloss',64)
for s in (-1,1):
    sphere(c+ax*1.22*s,.47,'copper',64)
    for dx in (-.13,.13): tube([c+Vector((dx,0,0))+ax*.4*s,c+Vector((dx,0,0))+ax*1.1*s],.055,'cream',smooth=False)
tag('atoms')
rg=[c+1.95*(ax*math.cos(t)+Vector((.82,0,.57)).normalized()*math.sin(t)*.62) for t in np.linspace(0,2*math.pi,48,endpoint=False)]
tube(rg,.017,'strip',True,False); tag('ring')
screen(1,y+3.0,2.35,2.3,1.44,'c4future_result-1.jpg',.5); bay_lights(1,y); plant(6.4,y-3.4,1.25)
# 03 research assistant : five agents, one return pipe (critic -> searcher)
sx,y=BAYS[2]; plinth(-5.1,y,1.15,5.4,.55)
ys=[y+(i-2)*1.02 for i in range(5)]
for i,yy in enumerate(ys):
    h=1.75; z0=.62; cyl((-5.1,yy,z0+.05),.33,.14,'copper',48,None,.02); cyl((-5.1,yy,z0+h+.1),.33,.12,'copper',48,None,.02)
    cyl((-5.1,yy,z0+.1+h/2),.29,h-.05,'glass',56)
    mt='corehot' if i==3 else 'core'; cyl((-5.1,yy,z0+.1+h/2),.022,h-.1,'copper',16)
    for q in range(i+1): seen(); cyl((-5.1,yy,z0+.42+q*.27),.2,.055,mt,40,None,.012); tag(f'disc-{i}-{q}')
    if i<4: tube([(-5.1,yy+.3,z0+.05),(-5.1,ys[i+1]-.3,z0+.05)],.05,'copper',smooth=False)
top=.62+1.75+.16
tube([(-5.1,ys[3],top),(-5.1,ys[3],top+.42),(-5.1,ys[3]-.35,top+.68),(-5.1,ys[1]+.35,top+.68),(-5.1,ys[1],top+.42),(-5.1,ys[1],top)],.045,'copper')
screen(-1,y+3.45,1.95,2.1,1.31,'research-assistant_webui.jpg',1.2); bay_lights(-1,y,1.0); plant(-6.3,y-3.9,1.2); bench(-4.6,y+3.5,1.7)
# 04 cancer tf atlas : the helix, hotspots lit
sx,y=BAYS[3]; cyl((5,y,.25),1.05,.5,'plinth',72,None,.02); cyl((5,y,.03),1.0,.05,'strip',72); seen()
for k in range(30):
    t=k/29; a=t*math.pi*3.4; z=.72+t*3.3; A=Vector((5+.62*math.cos(a),y+.62*math.sin(a),z)); B=Vector((5-.62*math.cos(a),y-.62*math.sin(a),z))
    tube([A,B],.022,'copperR',smooth=False); hot=k in (5,11,17,23)
    sphere(A,.135 if hot else .115,'core' if hot else 'gold',28); sphere(B,.115,'blue',28)
tag('helix')
screen(1,y+3.0,2.35,2.3,1.44,'cancer-tf_screen-1.jpg',1.1); bay_lights(1,y); bench(3.2,y+2.8)
# 05 dynamic island : the pill, hung over a black slab
sx,y=BAYS[4]; plinth(-5,y,1.4,3.6,.4); zc=2.05; seen()
cu=bpy.data.curves.new('pill','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=.14; cu.bevel_depth=.06; cu.bevel_resolution=8
rr=.5; hw=1.05; pts=[(hw+rr*math.cos(t),rr*math.sin(t)) for t in np.linspace(-math.pi/2,math.pi/2,28)]+[(-hw+rr*math.cos(t),rr*math.sin(t)) for t in np.linspace(math.pi/2,3*math.pi/2,28)]
sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1); sp.use_cyclic_u=True
for q,p in zip(sp.points,pts): q.co=(*p,0,1)
o=bpy.data.objects.new('pill',cu); COL.objects.link(o); cu.materials.append(M['gloss']); o.matrix_world=Matrix.Translation((-5,y,zc))@Matrix.Rotation(math.radians(90),4,'Z')@Matrix.Rotation(math.radians(90),4,'X')
xf=-5+.215; tag('pill')
for i,h in enumerate((.16,.34,.5,.28,.42,.2)): box((xf,y+.62+i*.105,zc),(.02,.05,h),'dot',.008); tag(f'bar-{i}')
sphere((xf-.02,y-1.12,zc),.17,'white',32,(.15,1,1)); box((xf,y-.28,zc+.1),(.015,.95,.06),'white',.006); box((xf,y-.43,zc-.1),(.015,.65,.045),'copperR',.006)
for d in (-1,1): tube([(-5,y+d*.95,zc+.5),(-5,y+d*.95,H-.35)],.012,'copper',smooth=False)
tag('pill')
screen(-1,y+3.0,2.35,2.6,1.17,'dynamic-island_home-spiderbot.jpg',.5); bay_lights(-1,y); plant(-6.4,y-3.6,1.3)
# 06 ripe or not : ripeness is a ladder
sx,y=BAYS[5]
for i,(skin,flesh) in enumerate((('#3f7a2a','#b8d25a'),('#5a7a28','#dfd86a'),('#3a3a1c','#f0d060'),('#1c120c','#6b4522'))):
    yy=y+(1.5-i)*1.0; h=.45+i*.36; box((5,yy,h/2),(1.1,.97,h),'plinth' ,.012); box((4.44,yy,h-.03),(.012,.86,.02),'strip'); seen()
    ms=pbr('skin'+str(i),skin,.45).m; mf=pbr('fl'+str(i),flesh,.35,0,.3).m
    bm_v=[];bm_f=[]; ns,nr=56,28
    for a in range(nr+1):
        th=(math.pi/2)*a/nr
        for b in range(ns):
            ph=2*math.pi*b/ns; Y=math.sin(th)*math.cos(ph); Z=math.sin(th)*math.sin(ph); X=math.cos(th); w=1-.26*max(0,Z)**1.3
            bm_v.append((X*.36*w,Y*.37*w,Z*.52+(.04 if Z>0 else 0)))
    for a in range(nr):
        for b in range(ns): bm_f.append((a*ns+b,a*ns+(b+1)%ns,(a+1)*ns+(b+1)%ns,(a+1)*ns+b))
    o=mesh('av',bm_v,bm_f,ms,True); o.location=(5,yy,h+.53)
    rim=[bm_v[nr*ns+b] for b in range(ns)]; o2=mesh('fl',[(0,.94*p[1],.95*p[2]) for p in rim]+rim,[tuple(range(ns))],mf); o2.location=(5-.004,yy,h+.53)
    o3=mesh('rim',rim+[(-.004,.94*p[1],.95*p[2]) for p in rim],[(b,(b+1)%ns,ns+(b+1)%ns,ns+b) for b in range(ns)],ms); o3.location=(5,yy,h+.53)
    sphere((4.98,yy,h+.42),.155,pbr('pit'+str(i),'#6b3a1c' if i<3 else '#2a160c',.35,0,.4).m,36,(.7,1,1)); tag(f'fruit-{i}')
screen(1,y+3.1,2.35,2.3,1.44,'fruit_result.jpg',.5); bay_lights(1,y)
# entrance: workbench left, rack + shelf right
box((-5.6,3.1,.92),(1.0,3.6,.07),'bench',.012)
for d in (-1.6,1.6): box((-5.6,3.1+d,.45),(.8,.07,.88),'black',.006)
for d,p in ((-.75,'relay_app-channel.jpg'),(.65,'cancer-tf_screen-3.jpg')):
    box((-5.95,3.1+d,1.5),(.04,1.25,.76),'black',.01); box((-5.98,3.1+d,1.05),(.05,.08,.3),'black')
    xf=-5.927; o=mesh('m',[(xf,3.1+d-.6,1.13),(xf,3.1+d+.6,1.13),(xf,3.1+d+.6,1.86),(xf,3.1+d-.6,1.86)],[(0,1,2,3)],img_mat(p,.9)); uv=o.data.uv_layers.new()
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
    box((-5.45,3.1+d,.97),(.2,.55,.02),'black',.004)
for yy in (1.4,2.35,3.3): # racks
    box((6.5,yy,1.1),(1.1,.85,2.2),'black',.01)
    for k in range(11): 
        box((5.94,yy,.28+k*.18),(.02,.74,.13),'plinth',.004)
        for q in range(3): box((5.925,yy-.3+q*.05,.28+k*.18),(.01,.018,.018),'led' if R()>.35 else 'dot')
plant(5.9,4.6,1.15); plant(-5.2,5.3,.9)
for sx in (-1,1): plant(sx*5.6,40.6,1.6); plant(sx*4.6,41,1.1); bench(sx*3.6,38.6,2.4)
area((0,1.0,4.4),2,60,'#ffcf9f',(0,3,0))

# ---------- world, camera
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0
cam=bpy.data.cameras.new('c'); C=bpy.data.objects.new('c',cam); COL.objects.link(C); S.camera=C
cam.sensor_width=36; cam.lens=24; cam.clip_end=200
def ease(x): x=max(0,min(1,x)); return x*x*x*(x*(6*x-15)+10)
def lin(t,a,b): return max(0,min(1,(t-a)/(b-a)))
F_IN,F_HOLD,F_UP,F_END=104,128,176,184
def pose(f):
    """returns position, yaw (0 = +Y, positive = left), pitch"""
    # flight
    u=lin(f,0,F_IN); s=u*u*(1.6-.6*u) if u<1 else 1     # gentle ease in
    s=ease(u)*.55+u*.45 if False else (1-(1-u)**1.9)*u**.55
    y=.4+20.0*s; x=2.3*ease(lin(f,52,F_IN)); yaw=ease(lin(f,58,F_IN))*math.radians(86); z=1.72; pitch=0.0
    d=lin(f,F_IN,F_HOLD+6); x-=.55*d; y+=.25*d; yaw+=math.radians(2.5)*d
    # rise
    k=ease(lin(f,F_HOLD-2,F_UP)); e=lin(f,F_UP-14,F_END); e=e*e*(3-2*e)
    top=Vector((0,-5.4-1.0*e,15.2+.8*e))
    p=Vector((x,y,z)); q=p.lerp(top,k); q.z=z+(top.z-z)*(k**.9); yaw=yaw*(1-ease(lin(f,F_HOLD-2,F_UP-6))); pitch=-math.radians(33.5)*ease(lin(f,F_HOLD,F_UP-4))
    return q,yaw,pitch
def set_cam(p,yaw,pitch,lens=24):
    C.location=p; C.rotation_mode='XYZ'; C.rotation_euler=(math.pi/2+pitch,0,yaw); cam.lens=lens
S.render.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=6; cy.diffuse_bounces=2; cy.glossy_bounces=3; cy.transmission_bounces=6; cy.transparent_max_bounces=12
cy.caustics_reflective=False; cy.caustics_refractive=False; cy.sample_clamp_indirect=4; cy.use_light_tree=False
S.render.use_persistent_data=True
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.7
S.render.image_settings.file_format='PNG'
def render(path,w,h,spp):
    S.render.resolution_x=w; S.render.resolution_y=h; S.render.resolution_percentage=100; cy.samples=spp; S.render.filepath=path; bpy.ops.render.render(write_still=True)

# frames spaced by on-screen motion, not by time, so slow scrubs through the turns stay smooth
def table(nf=132):
    ts=np.linspace(0,F_END,1500); P=[pose(t) for t in ts]; c=[0]
    for a,b in zip(P,P[1:]): c.append(c[-1]+abs(a[1]-b[1])*1067+abs(a[2]-b[2])*1067+(a[0]-b[0]).length*95+.35)
    return np.interp(np.linspace(0,c[-1],nf),c,ts)

def still(i):
    sx,y=BAYS[i]; hs=[1.7,1.75,1.55,2.05,1.75,1.45][i]; dist=[6.2,6.4,7.4,6.6,6.4,6.4][i]
    tgt=Vector((sx*5,y+.35,hs)); yaw=-sx*math.radians(62 if i!=2 else 74); d=Vector((-math.sin(yaw),math.cos(yaw),0))
    p=tgt-d*dist*.92; p.z=1.7; set_cam(p,yaw,math.atan2(hs-1.7-.25,dist),25)
