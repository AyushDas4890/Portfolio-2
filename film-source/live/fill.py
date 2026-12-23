# re-render only the boxes around the visible moving parts, with the parts hidden from the camera
exec(open('/tmp/claude-0/s/795787191887/scratchpad/plate/common.py').read())
for o in PO: o.visible_camera=False; o.visible_transmission=False # the second one empties the glass tubes; only pixels inside the mask are used
# inside the tubes the copper rod would keep a hot spot where each plate wraps it, so there the hidden plates are paper thin
for k,v in PARTS.items():
    if k.startswith('disc-'): v[0].scale=(1,1,.04)
for o in PARTS['relay'][2:]: o.visible_glossy=False # no post stubs mirrored in the plinth, the posts turn away from there
S.render.use_motion_blur=False; S.render.use_border=True; S.render.use_crop_to_border=False
BX=json.load(open(ROOT+'plate/boxes.json')); WAIT=0
order=NAMES if os.environ.get('ONLY') else [k for k in NAMES if k[0]=='k'][::2]+[k for k in NAMES if k[0]!='k']+[k for k in NAMES if k[0]=='k'][1::2]
for k in order:
    for b,(x0,y0,x1,y1) in enumerate(BX[k]): # pixels, y down
        q=ROOT+f'plate/fill2/{k}_{b}.png'
        if os.path.exists(q): continue
        t0=time.time(); set_cam(*pose(CAMT[FR[k]])); r=S.render
        r.border_min_x=x0/1280; r.border_max_x=x1/1280; r.border_min_y=1-y1/720; r.border_max_y=1-y0/720
        render(q,1280,720,8); print('F',k,b,(x1-x0)*(y1-y0)//1000,'kpx',round(time.time()-t0,1),flush=True)
print('FILLDONE',flush=True)
