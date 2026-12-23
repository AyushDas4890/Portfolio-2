# Writes rebuild/models/{models.json,models.bin,env-0..5.png,lut.png} from blend/scene.py (contract: LIVE3D.md).
# Run:  R/bl/bin/python R/live/export.py [geo] [env] [lut]      (no argument = all three)
#   geo : geometry, materials, parts, lights, occluders, pipe   (keeps "sh" of an earlier env run)
#   env : six panoramas (raw float EXR kept in R/live/pano/) + "sh"
#   lut : AgX + look + exposure + stage lift
import sys, os, json, math, struct, zlib
import numpy as np
ROOT = '/tmp/claude-0/s/795787191887/scratchpad/'
LIVE = ROOT + 'live/'
OUT = '/home/user/Portfolio-2/rebuild/models/'
STAGES = [a for a in sys.argv[1:] if a in ('geo', 'env', 'lut')] or ['geo', 'env', 'lut']
os.makedirs(OUT, exist_ok=True); os.makedirs(LIVE + 'pano', exist_ok=True)

exec(compile(open(ROOT + 'blend/scene.py').read(), 'scene.py', 'exec'))     # M, S, C, cam, cy, area lights, spots ...
NP = np
UNIT = 4096
CENTRES = [(-5, 11, 1.85), (5, 11, 1.95), (-5.1, 21, 1.7), (5, 21, 2.1), (-5, 31, 2.05), (5, 31, 1.6)]
STAGE = np.array([0x15, 0x0B, 0x04]) / 255

def write_png(path, a):
    """a: h,w,3 uint8"""
    h, w = a.shape[:2]
    raw = b''.join(b'\0' + a[r].tobytes() for r in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))

# ---------------------------------------------------------------- tag the moving parts
bpy.context.view_layer.update()
def matname(o): return o.data.materials[0].name if getattr(o.data, 'materials', None) and len(o.data.materials) else ''
def centre(o):
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; return sum(b, Vector()) / 8
def base(o): return o.name.split('.')[0]
OBJ = [(o, base(o), matname(o), centre(o)) for o in S.objects if o.type in ('MESH', 'CURVE')]
def pick(n, names, mats, near, r=2.2, key=None):
    q = [o for o, b, m, c in OBJ if b in names and (mats is None or m in mats) and math.hypot(c.x - near[0], c.y - near[1]) < r]
    assert len(q) == n, (names, mats, near, len(q), n)
    return sorted(q, key=key) if key else q
CX = lambda o: tuple(round(v, 5) for v in centre(o))
PARTS = []   # id, piece, pivot, objects
def part(i, p, piv, obs): PARTS.append((i, p, tuple(float(v) for v in piv), obs))
part('relay', 0, (-5, 11, 0), pick(2, ['logo'], None, (-5, 11)) + pick(2, ['cyl'], ['copper'], (-5, 11)))
part('atoms', 1, (5, 11, 1.95), pick(3, ['Sphere'], ['gloss', 'copper'], (5, 11)) + pick(4, ['t'], ['cream'], (5, 11)))
part('ring', 1, (5, 11, 1.95), pick(1, ['t'], ['strip'], (5, 11)))
DISC = pick(15, ['cyl'], ['core', 'corehot'], (-5.1, 21), 3, lambda o: (o.location.y, o.location.z))
k = 0
for T in range(5):
    for q in range(T + 1):
        o = DISC[k]; k += 1; want = (-5.1, 21 + (T - 2) * 1.02, .62 + .42 + q * .27)
        assert (o.location - Vector(want)).length < 1e-4, (T, q, o.location); part(f'disc-{T}-{q}', 2, want, [o])
part('helix', 3, (5, 21, 0), pick(30, ['t'], ['copperR'], (5, 21)) + pick(60, ['Sphere'], ['core', 'gold', 'blue'], (5, 21)))
part('pill', 4, (-5, 31, 2.05), pick(1, ['pill'], None, (-5, 31)) + pick(1, ['Sphere'], ['white'], (-5, 31)) + pick(1, ['box'], ['white'], (-5, 31))
     + pick(1, ['box'], ['copperR'], (-5, 31)) + pick(2, ['t'], ['copper'], (-5, 31)))
for i, o in enumerate(pick(6, ['box'], ['dot'], (-5, 31), key=lambda o: o.location.y)): part(f'bar-{i}', 4, o.location, [o])
Y = lambda o: -centre(o).y
FR = list(zip(pick(4, ['av'], None, (5, 31), key=Y), pick(4, ['fl'], None, (5, 31), key=Y), pick(4, ['rim'], None, (5, 31), key=Y),
              pick(4, ['Sphere'], ['pit0', 'pit1', 'pit2', 'pit3'], (5, 31), key=Y)))
for i, obs in enumerate(FR): part(f'fruit-{i}', 5, (5, 31 + (1.5 - i), .45 + i * .36 + .53), list(obs))
MOVING = [o for p in PARTS for o in p[3]]
assert len(MOVING) == len(set(MOVING))

# ---------------------------------------------------------------- geometry
DG = bpy.context.evaluated_depsgraph_get()
def world_tris(o):
    """evaluated object -> tri corner positions (n,3,3), corner normals (n,3,3), both in world space, winding = outward"""
    ev = o.evaluated_get(DG); me = ev.to_mesh(); me.calc_loop_triangles()
    nv, nl, nt = len(me.vertices), len(me.loops), len(me.loop_triangles)
    co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3).astype(float)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    mw = np.array(ev.matrix_world); A = mw[:3, :3]
    P = (co @ A.T + mw[:3, 3])[lv[tl]].reshape(-1, 3, 3)
    N_ = (cn @ np.linalg.inv(A))[tl]; N_ /= np.linalg.norm(N_, axis=1, keepdims=True); N_ = N_.reshape(-1, 3, 3)
    ev.to_mesh_clear()
    return P, N_, np.linalg.det(A) < 0
def orient(o, P, Nn, mirrored):
    """make winding and normals point outward, one connected shell at a time"""
    if mirrored: P = P[:, ::-1].copy(); Nn = Nn[:, ::-1].copy()
    g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    _, vid = np.unique(np.round(P.reshape(-1, 3) * 2e4).astype(np.int64), axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    lab = np.arange(vid.max() + 1)
    while True:
        m = lab[vid].min(1); new = lab.copy(); np.minimum.at(new, vid.ravel(), np.repeat(m, 3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    comp = lab[vid[:, 0]]; info = []
    for c in np.unique(comp):
        s = comp == c; ed = np.sort(np.concatenate([vid[s][:, [0, 1]], vid[s][:, [1, 2]], vid[s][:, [2, 0]]]), 1)
        closed = (np.unique(ed, axis=0, return_counts=True)[1] % 2 == 0).all()
        b = base(o); ctr = P[s].reshape(-1, 3).mean(0)
        if closed: v = np.einsum('ij,ij', P[s][:, 0] - ctr, np.cross(P[s][:, 1] - ctr, P[s][:, 2] - ctr))
        elif b in ('fl', 'rim'): v = -g[s][:, 0].sum()                                   # flesh and rim look at the aisle (-X)
        elif b == 'av': v = np.einsum('ij,ij', g[s], P[s].mean(1) - np.array(o.location))  # half shell: away from its centre
        else: raise SystemExit(f'open shell in {o.name}')
        if v < 0:
            P[s] = P[s][:, ::-1]; Nn[s] = Nn[s][:, ::-1]
        gg = np.cross(P[s][:, 1] - P[s][:, 0], P[s][:, 2] - P[s][:, 0])
        flip = np.einsum('ij,ij->i', gg, Nn[s].sum(1)) < -.6 * np.linalg.norm(gg, axis=1) - 1e-12          # normals agree with the winding
        if flip.any(): t = Nn[s]; t[flip] *= -1; Nn[s] = t
        info.append((bool(closed), bool(v < 0), int(flip.sum())))
    return P, Nn, info

def material(m):
    nodes = m.node_tree.nodes; b = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None); r6 = lambda v: [round(float(x), 6) for x in v]
    if b:
        g = lambda k: b.inputs[k].default_value
        return dict(name=m.name, color=r6(g('Base Color')[:3]), rough=round(g('Roughness'), 4), metal=round(g('Metallic'), 4), coat=round(g('Coat Weight'), 4),
                    emit=[0, 0, 0] if g('Emission Strength') == 0 else r6(np.array(g('Emission Color')[:3]) * g('Emission Strength')), coatRough=round(g('Coat Roughness'), 4), ior=round(g('IOR'), 4))
    e = next(n for n in nodes if n.type == 'EMISSION'); c, s = e.inputs[0], e.inputs[1]; assert not c.is_linked
    return dict(name=m.name, color=[0, 0, 0], rough=1, metal=0, coat=0, emit=r6(np.array(c.default_value[:3]) * s.default_value), coatRough=0, ior=1)

def load_json():
    return json.load(open(OUT + 'models.json')) if os.path.exists(OUT + 'models.json') else {}
def save_json(d):
    tmp = OUT + 'models.json.tmp'; json.dump(d, open(tmp, 'w'), separators=(',', ':')); os.replace(tmp, OUT + 'models.json')

def obj_boxes(o):
    """a mesh made by boxes(): 8 vertices per box, before modifiers -> world boxes"""
    v = np.array([o.matrix_world @ p.co for p in o.data.vertices]).reshape(-1, 8, 3)
    return [[round(float(x), 4) for x in (q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(), q[:, 2].min(), q[:, 2].max())] for q in v]

def geo():
    mats, mi = [], {}; V, I, parts, truth = [], [], [], {}; nv = ni = 0
    for pid, piece, piv, obs in PARTS:
        by = {}
        for o in obs:
            P, Nn, info = orient(o, *world_tris(o)); m = o.data.materials[0]
            if m.name not in mi: mi[m.name] = len(mats); mats.append(material(m))
            if len(info) > 1 or not info[0][0]: print('  shells', pid, o.name, info)
            by.setdefault(mi[m.name], []).append((P, Nn))
        allP = np.concatenate([P.reshape(-1, 3) for l in by.values() for P, _ in l]); truth[pid] = [allP.min(0).tolist(), allP.max(0).tolist()]
        rows, tri_mat = [], []
        for m in by:
            for P, Nn in by[m]:
                q = np.rint((P - np.array(piv)) * UNIT).astype(np.int64); assert np.abs(q).max() < 32768, pid
                n8 = np.rint(Nn * 127).astype(np.int64)
                ok = np.any(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) != 0, 1)       # drop triangles that collapse on the grid
                rows.append(np.concatenate([q[ok], n8[ok]], 2).reshape(-1, 6)); tri_mat += [m] * int(ok.sum())
        rows = np.concatenate(rows); u, first, inv = np.unique(rows, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); u = u[order]; idx = rank[inv].reshape(-1, 3)
        rec = np.zeros(len(u), np.dtype([('p', '<i2', 4), ('n', 'i1', 4)])); rec['p'][:, :3] = u[:, :3]; rec['n'][:, :3] = u[:, 3:]
        V.append(rec); tri_mat = np.array(tri_mat); prims = []
        for m in by:
            t = idx[tri_mat == m]; I.append((t + nv).astype('<u4').ravel()); prims.append(dict(mat=m, first=ni, count=int(t.size))); ni += int(t.size)
        nv += len(u); parts.append(dict(id=pid, piece=piece, pivot=[round(v, 5) for v in piv], prims=prims))
    vb = np.concatenate(V).tobytes(); ib = np.concatenate(I).tobytes()
    open(OUT + 'models.bin.tmp', 'wb').write(vb + ib); os.replace(OUT + 'models.bin.tmp', OUT + 'models.bin')

    lights = []
    for sx_, y_ in BAYS:
        L_ = []
        for o in S.objects:
            if o.type == 'LIGHT' and o.data.type == 'SPOT' and o.location.x * sx_ > 0 and abs(o.location.y - y_) < 4:
                l = o.data; d_ = o.matrix_world.to_3x3() @ Vector((0, 0, -1))
                L_.append(dict(pos=[round(v, 4) for v in o.location], dir=[round(v, 6) for v in d_], color=[round(v, 6) for v in l.color], power=round(l.energy, 3),
                               coneCos=round(math.cos(l.spot_size / 2), 6), blend=round(l.spot_blend, 4), radius=round(l.shadow_soft_size, 4)))
        assert len(L_) == 2; lights.append(L_)

    occ = []
    for o, b, m, c in OBJ:
        if b in ('pillars', 'pillbase'): occ += obj_boxes(o)
        elif b == 'wall':
            q = obj_boxes(o)[0]; q[0 if c.x > 0 else 1] -= math.copysign(.06, c.x); occ.append([round(v, 4) for v in q])   # wall plus its slats
        elif b == 'box' and m == 'plinth' and abs(abs(c.x) - 5.05) < .1:
            q = obj_boxes(o)[0]
            if min(q[1] - q[0], q[3] - q[2]) > .9: occ.append(q)
    cyls = []                                  # tube caps, the rods the discs are threaded on, and the CO2 post: round things in the film that hide sculptures
    for o, b, m, c in OBJ:
        if b == 'cyl' and m == 'copper' and o not in MOVING:
            z = [(o.matrix_world @ p.co).z for p in o.data.vertices]; cyls.append(dict(x=round(c.x, 4), y=round(c.y, 4), r=round(max(p.co.x for p in o.data.vertices), 4), z0=round(min(z), 4), z1=round(max(z), 4)))
    pc = next(o for o, b, m, c in OBJ if b == 't' and m == 'copper' and c.z > 2.4 and abs(c.x + 5.1) < .1 and abs(c.y - 21) < .2)
    cu2 = pc.data.copy(); cu2.bevel_depth = 0; tmp = bpy.data.objects.new('pipe-line', cu2); COL.objects.link(tmp); bpy.context.view_layer.update()
    me = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); pipe = [[round(x, 4) for x in v.co] for v in me.vertices]; bpy.data.objects.remove(tmp)
    assert pipe[0][1] > pipe[-1][1]           # critic (tube 3) first

    d = load_json(); sh = d.get('sh')
    d = dict(vertexBytes=len(vb), indexCount=ni, materials=mats, parts=parts, sh=sh or [[[0, 0, 0]] * 9] * 6, lights=lights, occluders=occ, pipe=pipe, cylinders=cyls)
    save_json(d); json.dump(truth, open(LIVE + 'bounds.json', 'w'))
    print('geo', nv, 'vertices', ni // 3, 'triangles', len(vb) + len(ib), 'bytes', len(occ), 'occluders', len(pipe), 'pipe points', 'sh kept' if sh else 'sh EMPTY')

# ---------------------------------------------------------------- panoramas and SH
def Ylm(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    return np.stack([.282094792 * np.ones_like(x), .488602512 * y, .488602512 * z, .488602512 * x, 1.092548431 * x * y, 1.092548431 * y * z, .315391565 * (3 * z * z - 1), 1.092548431 * x * z, .546274215 * (x * x - y * y)], -1)
LOBE = np.array([1, 2 / 3, 2 / 3, 2 / 3, .25, .25, .25, .25, .25])       # cosine lobe / pi
def pano_dirs(w, h):
    """contract orientation: column u = atan2(y,x), row 0 = up"""
    ph = (np.arange(w) + .5) / w * 2 * np.pi - np.pi; th = (np.arange(h) + .5) / h * np.pi; st = np.sin(th)[:, None]
    return np.stack([st * np.cos(ph), st * np.sin(ph), np.repeat(np.cos(th)[:, None], w, 1)], -1), np.repeat(st, w, 1) * (2 * np.pi / w) * (np.pi / h)
def read_exr(path):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, im.channels)[::-1, :, :3].copy(); bpy.data.images.remove(im); return a
def to_contract(a):
    """Blender's pano (camera looking along +Y) -> contract orientation: column j <- column 1.25*w-1-j"""
    w = a.shape[1]; return a[:, (w + w // 4 - 1 - np.arange(w)) % w]
def area_samples(centre, n=(3, 28)):
    """the wall-wash area lamps are invisible to camera and glossy rays, so no panorama shows them, yet they do light the diffuse parts.
    Returns directions, radiance*solid angle for every lamp patch that sees the centre."""
    dg = bpy.context.evaluated_depsgraph_get(); D, E = [], []; c = Vector(centre)
    for o in S.objects:
        if o.type != 'LIGHT' or o.data.type != 'AREA': continue
        l = o.data; sx_, sy_ = l.size, (l.size_y if l.shape == 'RECTANGLE' else l.size); ndir = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        rad = l.energy / (math.pi * sx_ * sy_)            # checked against a render in check.py
        for i in range(n[0]):
            for j in range(n[1]):
                p = o.matrix_world @ Vector((((i + .5) / n[0] - .5) * sx_, ((j + .5) / n[1] - .5) * sy_, 0)); r = p - c; d2 = r.length_squared; r.normalize(); cs = -r.dot(ndir)
                if cs <= 0: continue
                if S.ray_cast(dg, c, r, distance=math.sqrt(d2) - .01)[0]: continue
                D.append(tuple(r)); E.append(np.array(l.color) * rad * cs * (sx_ * sy_ / n[0] / n[1]) / d2)
    return np.array(D).reshape(-1, 3), np.array(E).reshape(-1, 3)
def hide_for_pano(h=True):
    for o in MOVING: o.hide_render = h; o.hide_viewport = h
    for o, b, m, c in OBJ:
        # the tube panorama starts inside the middle glass tube, on the axis of its copper rod: glass and rods are left out of all panoramas
        if m == 'glass' or (b == 'cyl' and m == 'copper' and o.dimensions.x < .05): o.hide_render = h; o.hide_viewport = h
    bpy.context.view_layer.update()
def sh_of(i, a):
    d, w = pano_dirs(a.shape[1], a.shape[0]); c = np.einsum('hwk,hwc,hw->kc', Ylm(d), a.astype(float), w)
    D, E = area_samples(CENTRES[i])
    if len(D): c += np.einsum('nk,nc->kc', Ylm(D), E)
    return c * LOBE[:, None], len(D)

def env():
    hide_for_pano(); cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_start = .001
    ims = S.render.image_settings; ims.file_format = 'OPEN_EXR'; ims.color_mode = 'RGB'; ims.color_depth = '32'
    S.render.threads_mode = 'FIXED'; S.render.threads = 3
    d = load_json(); d['sh'] = []
    for i, c in enumerate(CENTRES):
        p = LIVE + f'pano/{i}.exr'; set_cam(c, 0, 0)
        if not (os.path.exists(p) and 'keep' in sys.argv and read_exr(p).max() > .5): render(p, 1024, 512, 64)      # 'keep' reuses finished renders
        a = np.maximum(to_contract(read_exr(p)), 0)
        sh, na = sh_of(i, a); d['sh'].append([[round(float(x), 6) for x in r] for r in sh])
        s = (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
        write_png(OUT + f'env-{i}.png', np.rint(255 * np.clip((np.log2(np.maximum(s, 2. ** -8)) + 8) / 16, 0, 1)).astype(np.uint8))
        print('env', i, 'max', s.max().round(2), 'mean', s.mean((0, 1)).round(4), 'lamp patches', na, flush=True)
    save_json(d); hide_for_pano(False); cam.type = 'PERSP'

# ---------------------------------------------------------------- LUT
def lut():
    ax = 2. ** (np.arange(33) / 32 * 16 - 10); a = np.ones((33, 1089, 4), np.float32)
    for b in range(33): a[:, b * 33:b * 33 + 33, 0] = ax[None, :]; a[:, b * 33:b * 33 + 33, 1] = ax[:, None]; a[:, b * 33:b * 33 + 33, 2] = ax[b]
    im = bpy.data.images.new('lut', 1089, 33, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    im.pixels.foreach_set(a[::-1].ravel()); im.update()
    ims = S.render.image_settings; ims.file_format = 'PNG'; ims.color_mode = 'RGB'; ims.color_depth = '16'; S.render.dither_intensity = 0
    raw = LIVE + 'lut_raw16.png'; im.save_render(raw, scene=S); ims.color_depth = '8'
    v = read_exr(raw)                                   # 16-bit display values, read back untouched
    np.save(LIVE + 'lut_raw.npy', v)
    write_png(OUT + 'lut.png', np.rint(np.clip(1 - (1 - v) * (1 - STAGE), 0, 1) * 255).astype(np.uint8))
    print('lut', v.min(), v.max())

if __name__ == '__main__' and not globals().get('NO_MAIN'):
    for s in STAGES: globals()[s]()
