"""Step 3: camera depth for every film frame. Run three at once with PART=0, 1 and 2."""
import os
here=os.path.dirname(os.path.abspath(__file__)); __file__=os.path.join(here,'scene.py'); exec(open(__file__).read()); exec(open(os.path.join(here,'path.py')).read())
import time; os.makedirs(ROOT+'depth',exist_ok=True)
F=json.load(open(ROOT+'cam.json'))['t']
vl=S.view_layers[0]; vl.use_pass_z=True; vl.pass_alpha_threshold=.5
cy.use_denoising=False; cy.use_adaptive_sampling=False; cy.max_bounces=0; cy.diffuse_bounces=0; cy.glossy_bounces=0; cy.transmission_bounces=0; cy.pixel_filter_type='BOX'; cy.filter_width=.01
for o in S.objects:
    if o.type=='LIGHT': o.hide_render=True
im=S.render.image_settings
try: im.media_type='MULTI_LAYER_IMAGE'
except Exception as e: print(e)
im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'
t0=time.time()
PART=int(os.environ.get('PART','0')); S.render.threads_mode='FIXED'; S.render.threads=2
for i,t in enumerate(F):
    if i%3!=PART: continue
    q=ROOT+f'depth/{i:04d}.exr'
    if os.path.exists(q): continue
    set_cam(*pose(t)); render(q,1280,720,1)
    if i in(0,5): print('D',i,round(time.time()-t0,1),flush=True)
print('DEPTHDONE',round(time.time()-t0),flush=True)
