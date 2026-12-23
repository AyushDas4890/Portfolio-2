"""Step 1: render the 126 key frames of the tour and the six bay stills.  pip install bpy==5.3.1 (Python 3.13)
Finished frames are skipped, so it can be stopped and resumed. About 20 s a frame on 4 CPU cores."""
import os
here=os.path.dirname(os.path.abspath(__file__)); __file__=os.path.join(here,'scene.py'); exec(open(__file__).read()); exec(open(os.path.join(here,'path.py')).read())
for x in ('key','stills'): os.makedirs(ROOT+x,exist_ok=True)
KEYS=126; SUB=4; T,_=table(KEYS); F=np.interp(np.arange((KEYS-1)*SUB+1)/SUB,np.arange(KEYS),T)
json.dump({'n':len(F),'sub':SUB,'t':[round(float(t),4) for t in F],'cam':[[round(float(x),4) for x in (*pose(t)[0],pose(t)[1],pose(t)[2])] for t in F]},open(ROOT+'cam.json','w'))
for k in range(6):
    if not os.path.exists(ROOT+f'stills/{k}.png'): still(k); render(ROOT+f'stills/{k}.png',1200,900,14)
cam.lens=24
for i,t in enumerate(T):
    p,a,b=pose(t); C.location=p; C.rotation_euler=(math.pi/2+b,0,a); C.keyframe_insert('location',frame=i); C.keyframe_insert('rotation_euler',frame=i)
S.render.use_motion_blur=False # frames are scrubbed and paused on, so every one has to be sharp
for i in range(KEYS):
    q=ROOT+f'key/{i:04d}.png'
    if not os.path.exists(q): S.frame_set(i); render(q,1280,720,8)
