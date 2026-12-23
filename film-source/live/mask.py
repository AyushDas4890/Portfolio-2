# white where a moving part is seen directly by the camera (also through the glass tubes)
exec(open('/tmp/claude-0/s/795787191887/scratchpad/plate/common.py').read())
for o in S.objects:
    if o.type=='LIGHT': o.hide_render=True
mats=set()
for o in S.objects:
    if o.type in('MESH','CURVE','FONT'): mats|=set(m for m in o.data.materials if m)
for m in mats:
    for n in m.node_tree.nodes:
        if n.type=='EMISSION':
            for l in list(n.inputs['Strength'].links): m.node_tree.links.remove(l)
            n.inputs['Strength'].default_value=0
        if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=0
n=N('MASK'); e=n.a('ShaderNodeEmission'); lp=n.a('ShaderNodeLightPath'); ad=n.a('ShaderNodeMath',operation='ADD'); su=n.a('ShaderNodeMath',operation='SUBTRACT'); su.use_clamp=True; su.inputs[0].default_value=1
n.l(lp.outputs['Diffuse Depth'],ad.inputs[0]); n.l(lp.outputs['Glossy Depth'],ad.inputs[1]); n.l(ad.outputs[0],su.inputs[1]); n.l(su.outputs[0],e.inputs[1]); n.l(e.outputs[0],n.out.inputs[0]); n.m.cycles.emission_sampling='NONE'
for o in PO:
    d=o.data
    for i in range(len(d.materials)): d.materials[i]=n.m
cy.use_denoising=False; cy.use_adaptive_sampling=False; cy.diffuse_bounces=0; cy.glossy_bounces=0; cy.max_bounces=6; cy.sample_clamp_indirect=0
S.view_settings.view_transform='Raw'; S.view_settings.look='None'; S.view_settings.exposure=0
S.render.image_settings.color_mode='BW'
PART,NP=int(os.environ.get('PART','0')),int(os.environ.get('NP','1')); S.render.threads_mode='FIXED'; S.render.threads=4 if NP==1 else 2
for i,k in enumerate(NAMES):
    q=ROOT+f'plate/mask/{k}.png'
    if i%NP!=PART or os.path.exists(q): continue
    t0=time.time(); set_cam(*pose(CAMT[FR[k]])); render(q,1280,720,2); print('M',k,round(time.time()-t0,1),flush=True)
print('MASKDONE',flush=True)
