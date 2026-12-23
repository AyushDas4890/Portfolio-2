P='/tmp/claude-0/s/795787191887/scratchpad/'
import sys
exec(open(P+('blend/scene.py' if sys.argv[-1]=='a' else 'plate/scene_plate.py')).read())
bpy.context.view_layer.update()
h=[]
for o in COL.objects:
    d=o.data; n=len(d.vertices) if o.type=='MESH' else 0; s=sum((v.co.x+2*v.co.y+3*v.co.z) for v in d.vertices) if n else 0
    h.append((o.name,o.type,n,round(s,3),tuple(round(x,4) for r in o.matrix_world for x in r)))
open(ROOT+f'plate/chk_{sys.argv[-1]}.txt','w').write('\n'.join(map(str,h)))
if sys.argv[-1]=='b':
    print(len(PARTS),{k:len(v) for k,v in PARTS.items()})
    for k,v in PARTS.items():
        print(k,[(round(o.matrix_world.translation.x,2),round(o.matrix_world.translation.y,2),round(o.matrix_world.translation.z,2)) for o in v][:9])
