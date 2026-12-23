# the six bay stills again, 16:9 and without the moving parts: backgrounds for the live model at the head of each case study
import os, time
_R = '/tmp/claude-0/s/795787191887/scratchpad/'
exec(open(_R + 'plate/scene_plate.py').read())
for v in PARTS.values():
    for o in v:
        o.visible_camera = False
        o.visible_transmission = False
for k, v in PARTS.items():
    if k.startswith('disc-'):
        v[0].scale = (1, 1, .04)
for o in PARTS['relay'][2:]:
    o.visible_glossy = False
S.render.use_motion_blur = False
os.makedirs(ROOT + 'plate/stage', exist_ok=True)
cams = []
for i in range(6):
    still(i)
    e = C.rotation_euler
    cams.append([round(float(x), 5) for x in (*C.location, e[2], e[0] - math.pi / 2)])
json.dump(cams, open(ROOT + 'plate/stage/cams.json', 'w'))
for i in range(6):
    q = ROOT + f'plate/stage/{i}.png'
    if os.path.exists(q):
        continue
    t0 = time.time()
    still(i)
    render(q, 1600, 900, 12)
    print('STAGE', i, round(time.time() - t0, 1), flush=True)
print('STAGEDONE', flush=True)
