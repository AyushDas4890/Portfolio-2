exec(open('/tmp/claude-0/s/795787191887/scratchpad/plate/common.py').read())
for o in PO: o.visible_camera=False
vl=S.view_layers[0]; vl.use_pass_z=True; vl.pass_alpha_threshold=.5
cy.use_denoising=False; cy.use_adaptive_sampling=False; cy.max_bounces=0; cy.diffuse_bounces=0; cy.glossy_bounces=0; cy.transmission_bounces=0; cy.pixel_filter_type='BOX'; cy.filter_width=.01
for o in S.objects:
    if o.type=='LIGHT': o.hide_render=True
im=S.render.image_settings
try: im.media_type='MULTI_LAYER_IMAGE'
except Exception as e: print(e)
im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'
PART=int(os.environ.get('PART','0')); S.render.threads_mode='FIXED'; S.render.threads=2; t0=time.time()
REAL={FR[k] for k in FR if k[0]!='k'} # really rendered, no warp needed
for i,t in enumerate(x for x in range(501) if x not in REAL):
    if i%3!=PART: continue
    q=ROOT+f'plate/depth/{t:04d}.exr'
    if os.path.exists(q): continue
    set_cam(*pose(CAMT[t])); render(q,1280,720,1); print('D',t,flush=True)
print('DEPTHDONE',round(time.time()-t0),flush=True)
