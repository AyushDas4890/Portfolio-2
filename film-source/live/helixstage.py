# the helix view, far enough back to show all of it: one 4:3 still with the helix, one clean 16:9 background
import os
_R = '/tmp/claude-0/s/795787191887/scratchpad/'
exec(open(_R + 'plate/scene_plate.py').read())
sx, y = BAYS[3]
yaw, dist = -math.radians(60), 7.7
d = Vector((-math.sin(yaw), math.cos(yaw), 0))
p = Vector((5, y + .35, 0)) - d * dist
p.z = 1.95
pitch = math.atan2(2.3 - p.z, dist)
S.render.use_motion_blur = False
set_cam(p, yaw, pitch, 25)
cams = json.load(open(ROOT + 'plate/stage/cams.json'))
cams[3] = [round(float(v), 5) for v in (*p, yaw, pitch)]
json.dump(cams, open(ROOT + 'plate/stage/cams2.json', 'w'))
render(ROOT + 'plate/stage/helix-with.png', 1200, 900, 14)
for v in PARTS.values():
    for o in v:
        o.visible_camera = False
        o.visible_transmission = False
render(ROOT + 'plate/stage/helix-clean.png', 1600, 900, 12)
print('HELIXDONE', cams[3], flush=True)
