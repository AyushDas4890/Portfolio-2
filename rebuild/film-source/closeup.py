"""After warp.py: frames 329-352 pass right under a ceiling light, too close to reproject,
and people pause at the six stops. Render all of those for real."""
import os
here=os.path.dirname(os.path.abspath(__file__)); __file__=os.path.join(here,'scene.py'); exec(open(__file__).read()); exec(open(os.path.join(here,'path.py')).read())
os.makedirs(ROOT+'close',exist_ok=True); O=ROOT+'close/'; F=json.load(open(ROOT+'cam.json'))['t']
for j,t in enumerate(F):
    p,a,b=pose(t); C.location=p; C.rotation_euler=(math.pi/2+b,0,a); C.keyframe_insert('location',frame=j); C.keyframe_insert('rotation_euler',frame=j)
S.render.use_motion_blur=False
rest=[j for j,v in enumerate(F) if any(abs(v-(FIRST+GAP*i))<.45 for i in range(6))]
for j in [*range(329,353),*rest]:
    if j%4 and not os.path.exists(O+f'{j:04d}.png'): S.frame_set(j); render(O+f'{j:04d}.png',1280,720,8)
print('CLOSEDONE',flush=True)
