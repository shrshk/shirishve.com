# Builds, rigs and renders the avatar. blender -b --factory-startup -P avatar.py -- <outdir> <still|anim|views> [size] [samples]
import bpy, sys, math, numpy as np, openvdb
from mathutils import Vector, Matrix
OUT, MODE, *rest = sys.argv[sys.argv.index('--') + 1:]
SIZE = int(rest[0]) if rest else 640
SAMPLES = int(rest[1]) if len(rest) > 1 else 48
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
scn = bpy.context.scene

# ---------- signed distance sculpting ----------
def grid(lo, hi, h):
    ax = [np.arange(l, u, h, dtype=np.float32) for l, u in zip(lo, hi)]
    return np.stack(np.meshgrid(*ax, indexing='ij'), -1)
def ell(p, c, r):
    q = (p - np.float32(c)) / np.float32(r); k = np.linalg.norm(q, axis=-1)
    g = np.linalg.norm(q / np.float32(r), axis=-1) + 1e-6
    return k * (k - 1) / g
def cap(p, a, b, ra, rb):
    a, b = np.float32(a), np.float32(b); ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def path(p, pts, rs, k=.02):
    d = None
    for i in range(len(pts) - 1):
        c = cap(p, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = c if d is None else np.minimum(d, c)
    return d
def U(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def S(a, b, k): return -U(-a, b, k)      # a minus b
def I(a, b, k): return -U(-a, -b, k)
def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bez(pts, n=9):
    P = np.array(pts, float); t = np.linspace(0, 1, n)[:, None]
    return ((1-t)**3)*P[0] + 3*((1-t)**2)*t*P[1] + 3*(1-t)*t*t*P[2] + t**3*P[3]
def mesh(name, d, lo, h, mat):
    g = openvdb.FloatGrid(background=1.0); g.copyFromArray(d.astype(np.float32)); g.transform = openvdb.createLinearTransform(voxelSize=h)
    pts, quads = g.convertToQuads(isovalue=0.0)
    pts = np.asarray(pts) + np.array(lo)
    me = bpy.data.meshes.new(name); me.from_pydata(pts.tolist(), [], np.asarray(quads)[:, ::-1].tolist()); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    m = o.modifiers.new('s', 'SMOOTH'); m.iterations = 3; m.factor = .5
    me.materials.append(mat); return o
def mir(f): return lambda p: np.minimum(f(p), f(p * np.float32([-1, 1, 1])))

# ---------- materials ----------
def lin(h): h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
def material(name, color, rough=.5, sss=0, coat=0, attr=False, bump=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Roughness'].default_value = rough
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.12, .04, .02); b.inputs['Subsurface Scale'].default_value = .5
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    if attr: a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump[0]; n.inputs['Detail'].default_value = 4
        u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump[1]; u.inputs['Distance'].default_value = .02
        nt.links.new(n.outputs[0], u.inputs['Height']); nt.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
SKIN = material('skin', '#B97A50', .48, .22, attr=True)
HAIR = material('hair', '#1B1310', .62, attr=True, bump=(40, .10)); BROW = material('brow', '#1B1310', .7)
WHITE = material('eye', '#F3EEE8', .12, coat=1)
IRIS = material('iris', '#3A2114', .15, coat=1); BLACK = material('pupil', '#080606', .08, coat=1)
JACKET = material('jacket', '#E0A526', .46, bump=(9, .12)); TEE = material('tee', '#23262B', .85); ZIP = material('zip', '#2B2A2A', .35)
GLINT = material('glint', '#FFFFFF', .1); GLINT.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2; GLINT.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1)

EYE = (.285, -.665, .075); ER = .168
# ---------- head ----------
def skull(p):
    ax = p.copy(); ax[..., 0] = np.abs(ax[..., 0])
    d = ell(p, (0, .10, .28), (.77, .90, .86))
    d = U(d, ell(p, (0, -.17, -.36), (.615, .63, .64)), .22)
    d = U(d, ell(p, (0, -.56, -.79), (.25, .20, .17)), .22)
    d = U(d, ell(ax, (.40, -.52, -.175), (.225, .20, .19)), .17)
    return d, ax
def headsdf(p):
    d, ax = skull(p)
    d = U(d, cap(ax, (.13, -.74, .285), (.42, -.63, .30), .075, .05), .13)
    d = S(d, ell(ax, (.285, -.89, .07), (.185, .19, .125)), .10)
    d = U(d, cap(p, (0, -.75, .20), (0, -.955, -.15), .06, .085), .09)
    d = U(d, ell(p, (0, -.965, -.17), (.105, .095, .085)), .05)
    d = U(d, ell(ax, (.088, -.875, -.195), (.062, .075, .055)), .035)
    d = S(d, ell(ax, (.048, -.925, -.262), (.026, .04, .022)), .02)
    # lips and a closed smile
    d = U(d, ell(p, (0, -.735, -.47), (.27, .10, .13)), .10)
    smile = lambda z0, x: z0 + .72 * x * x
    x = ax[..., 0]; yz = lambda y0, z0: np.sqrt((p[..., 1] - (y0 + 1.15 * x * x)) ** 2 + (p[..., 2] - smile(z0, x)) ** 2)
    lipw = 1 - ss(x, .12, .30)
    d = U(d, np.maximum(yz(-.815, -.437) - .034 * lipw - .003, x - .285), .03)
    d = U(d, np.maximum(yz(-.815, -.515) - .046 * lipw - .003, x - .27), .03)
    d = S(d, np.maximum(yz(-.868, -.474) - .017, x - .30), .018)
    # ears
    e = ell(ax, (.80, .06, .03), (.085, .17, .23)); e = S(e, ell(ax, (.885, .01, .04), (.06, .10, .15)), .04)
    d = U(d, e, .05)
    d = U(d, cap(p, (0, .10, -.65), (0, .20, -1.75), .37, .42), .16)
    return d
h = .0165; lo, hi = (-1.0, -1.15, -1.72), (1.0, 1.1, 1.25)
head = mesh('Head', headsdf(grid(lo, hi, h)), lo, h, SKIN)
co = np.empty(len(head.data.vertices) * 3, np.float32); head.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
rng = np.random.default_rng(4)
skin, beard, lip, blush = (np.array(lin(c)) for c in ('#BD8058', '#4A2F22', '#A25A48', '#C06A4C'))
col = np.tile(skin, (len(co), 1))
b = np.exp(-(((x - .43) / .19) ** 2 + ((z + .16) / .15) ** 2)) * (y < -.2) * .38; col += (blush - col) * b[:, None]
b = np.exp(-((x / .13) ** 2 + ((z + .16) / .10) ** 2)) * (y < -.85) * .30; col += (blush - col) * b[:, None]
line = -.36 + .62 * ss(x, .36, .72)                       # cheek line, up to the sideburn
bm = ss(line - z, -.045, .06) * ss(z, -1.12, -.92) * (1 - ss(y, .02, .16))
zc = z - .72 * x * x
tache = np.exp(-((x / .33) ** 6)) * ss(zc, -.436, -.418) * (1 - ss(zc, -.350, -.295)) * (y < -.45)
under = np.exp(-((x / .20) ** 4)) * np.exp(-(((z + .60) / .035) ** 2)) * (y < -.6) * .25
B = np.clip(np.maximum(bm, tache * .9) - under, 0, 1) * (.60 + .10 * rng.random(len(co)))
zc = z - .72 * x * x
L = (1 - ss(x, .20, .27)) * ss(zc, -.572, -.550) * (1 - ss(zc, -.438, -.424)) * (y < -.70 + 1.0 * x * x)
col += (beard - col) * (B * (1 - L))[:, None]; col += (lip - col) * (L * .75)[:, None]
crease = np.exp(-(((zc + .474) / .011) ** 2)) * (x < .30) * (y < -.55); col *= (1 - .65 * crease)[:, None]
a = head.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(col, 0, 1), np.ones(len(co))].astype(np.float32).ravel())

# ---------- hair: cropped sides, the top swept up and across ----------
h2 = .0165; lo2, hi2 = (-1.05, -1.25, -.35), (1.05, 1.15, 1.65); p = grid(lo2, hi2, h2); sk, ax = skull(p)
X, Y, Z = ax[..., 0], p[..., 1], p[..., 2]
hairline = .56 - .10 * ss(X, .30, .62) - .95 * ss(Y, -.45, .02) - .10 * ss(Y, .2, .7)
side = np.maximum(sk - .035 - .05 * ss(Z, .25, .75), (hairline - Z) * .75)
burn = np.maximum(np.maximum(sk - .022, np.abs(Y + .12) - .085), np.maximum(-.16 - Z, Z - .5))
hair = U(side, burn, .05)
R = np.random.default_rng(11)
dome = lambda xx, yy: .28 + .86 * math.sqrt(max(.03, 1 - (xx / .79) ** 2 - ((yy - .10) / .92) ** 2))
def front(x0, z0): return np.array([x0, .13 - .90 * math.sqrt(max(.02, 1 - (x0 / .77) ** 2 - ((z0 - .28) / .86) ** 2)), z0])
# parted on one side (x < 0): every lock rises from its root, rolls over and falls to the other side
def lock(s, dx, dy, lift, w, tip=.30):
    global hair
    lift *= .74; dx *= 1.12
    e = np.array([np.clip(s[0] + dx, -.66, .66), s[1] + dy, 0]); e[2] = dome(e[0], e[1]) - .01
    c1 = s + np.array([dx * .12, -.06 - .16 * lift, lift * 1.12]); c2 = s * .42 + e * .58 + np.array([0, -.06, lift * 1.02])
    hair = U(hair, path(p, bez([s, c1, c2, e], 10), w * np.array([.62, .88, 1.05, 1.14, 1.12, 1.04, .92, .76, .54, tip])), .013)
for s, dx, dy, lift, w in [((-.52, .47), .10, .62, .24, .095), ((-.40, .55), .30, .60, .44, .115), ((-.25, .60), .42, .56, .57, .130), ((-.08, .615), .50, .52, .58, .135),
                           ((.10, .60), .48, .50, .50, .130), ((.27, .56), .38, .50, .38, .115), ((.42, .50), .24, .52, .25, .095), ((.54, .42), .12, .50, .14, .080)]:
    lock(front(*s), dx, dy, lift, w)
for y0, n, lift in [(-.46, 8, .44), (-.20, 8, .32), (.08, 7, .21), (.36, 6, .12)]:
    for i in range(n):
        x0 = -.54 + 1.0 * (i + .5 * R.random()) / (n - 1); x0 = min(x0, .50); s = np.array([x0, y0 + R.normal(0, .03), 0]); s[2] = dome(s[0], s[1]) - .04
        lock(s, .24 + .10 * R.random(), .46, lift * (1 - .5 * abs(x0 + .05) / .6) * R.uniform(.88, 1.12), R.uniform(.095, .125))
hairo = mesh('Hair', hair, lo2, h2, HAIR)
v = np.empty(len(hairo.data.vertices) * 3, np.float32); hairo.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
fade = (1 - ss(v[:, 2], -.12, .42)) * .55; fade = np.clip(fade + rng.normal(0, .05, len(v)) * (fade > .02), 0, .7)[:, None]
hc = np.array(lin('#1B1310')) * (1 - fade) + np.array(lin('#7A5038')) * fade
a = hairo.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[hc, np.ones(len(v))].astype(np.float32).ravel())
# eyebrows
lo3, hi3 = (-.62, -1.0, .15), (.62, -.40, .50); p = grid(lo3, hi3, .0085)
def brow(q):
    pts = [(.135, -.815, .335), (.215, -.80, .358), (.32, -.745, .362), (.44, -.645, .318)]
    return path(q, pts, [.017, .029, .026, .010])
mesh_b = mesh('Brows', mir(brow)(p), lo3, .0085, BROW)

# ---------- eyes and lids ----------
def ball(name, c, r, mat, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=c); o = bpy.context.object; o.name = name; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
eyes, lids = {}, {}
def disc(name, c, r, ang, mat, off):       # a cap of the eyeball that faces front
    o = ball(name, (0, 0, 0), r, mat, 64); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, 'X')); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -r * math.cos(ang), 0), plane_no=(0, 1, 0), clear_outer=True); bm.to_mesh(o.data); bm.free(); o.location = c; return o
for sgn, tag in ((1, 'L'), (-1, 'R')):
    c = (EYE[0] * sgn, EYE[1], EYE[2])
    eyes[tag] = [ball('Eye' + tag, c, ER, WHITE), disc('Iris' + tag, c, ER * 1.008, .62, IRIS, 0), disc('Pupil' + tag, c, ER * 1.014, .33, BLACK, 0)]
    g = ball('Glint' + tag, (c[0] - .036, c[1] - ER * .965, c[2] + .040), .0155, GLINT, 24); eyes[tag].append(g)
    up = ball('LidU' + tag, (0, 0, 0), ER * 1.075, SKIN, 64); dn = ball('LidD' + tag, (0, 0, 0), ER * 1.035, SKIN, 64)
    import bmesh
    for o, s in ((up, 1), (dn, -1)):
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -s), clear_outer=True); bm.to_mesh(o.data); bm.free()
        m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = .016; m.offset = -1
        at = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); n = len(o.data.vertices)
        zz = np.array([v.co.z for v in o.data.vertices]) * s; cc = np.tile(np.array(lin('#B0744D')), (n, 1))
        if s == 1: cc = cc * (1 - .85 * np.exp(-(zz / .012) ** 2))[:, None]
        at.data.foreach_set('color', np.c_[cc, np.ones(n)].astype(np.float32).ravel()); o.location = c
    lids[tag] = (up, dn)

# ---------- puffer jacket, tee, collar ----------
h4 = .024; lo4, hi4 = (-1.75, -1.05, -3.05), (1.75, 1.25, -.85); p = grid(lo4, hi4, h4); ax = p.copy(); ax[..., 0] = np.abs(ax[..., 0])
X, Y, Z = ax[..., 0], p[..., 1], p[..., 2]
body = U(ell(p, (0, .12, -2.45), (1.02, .66, 1.05)), cap(ax, (.45, .14, -1.72), (.98, .16, -1.98), .34, .36), .30)
quilt = lambda t, w: .055 * np.abs(np.cos(np.pi * t / w)) ** .55
torso = body - quilt(Z + 1.52 + .10 * X, .36)
A, Bn = np.float32((1.02, .16, -1.92)), np.float32((1.30, .02, -3.05)); ab = Bn - A; L_ = np.linalg.norm(ab); t = ((ax - A) @ ab) / L_
arm = cap(ax, A, Bn, .37, .35) - quilt(t - .10, .34)
jk = U(torso, arm, .05)
rr = np.sqrt((p[..., 0] / 1.0) ** 2 + ((Y - .13) / .98) ** 2); collar = np.maximum(np.abs(rr - .53 - .10 * (Z + 1.3)) - .085, np.abs(Z + 1.32 - .16 * (Y + .1)) - .19) - .03
jk = U(jk, collar - .02 * np.abs(np.cos(np.pi * (Z + 1.32) / .20)), .05)
gap = np.maximum(X - .10 - .20 * ss(Z, -2.05, -1.15), Y + .05); jk = S(jk, gap, .05)   # open at the front
jacket = mesh('Jacket', jk, (lo4[0], lo4[1], lo4[2] + .17), h4, JACKET)
tee = np.maximum(U(ell(p, (0, .08, -2.45), (.90, .52, 1.05)), cap(p, (0, .13, -1.5), (0, .10, -1.9), .45, .54), .2), Z + 1.37 - .28 * (Y + .1)); teeo = mesh('Tee', tee, (lo4[0], lo4[1], lo4[2] + .17), h4, TEE)

# ---------- rig ----------
arm_d = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm_d); scn.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
def bone(n, a, b, parent=None):
    e = arm_d.edit_bones.new(n); e.head, e.tail = a, b; e.roll = 0
    if parent: e.parent = arm_d.edit_bones[parent]
bone('spine', (0, .15, -3), (0, .15, -1.65)); bone('neck', (0, .15, -1.65), (0, .12, -.95), 'spine'); bone('head', (0, .12, -.95), (0, .12, 1.2), 'neck')
for s, t_ in ((1, 'L'), (-1, 'R')):
    c = Vector((EYE[0] * s, EYE[1], EYE[2]))
    for n in ('eye', 'lidU', 'lidD'): bone(n + t_, c, c + Vector((0, -.3, 0)), 'head')
bpy.ops.object.mode_set(mode='OBJECT')
def follow(o, b):
    mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = b; bpy.context.view_layer.update(); o.matrix_world = mw
bpy.context.view_layer.update()
def skinw(o, f):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); zz = v.reshape(-1, 3)
    for n, w in f(zz).items():
        g = o.vertex_groups.new(name=n)
        for i in np.nonzero(w > 1e-3)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.parent = rig
def wh(v): a = ss(v[:, 2], -1.35, -.80); b = 1 - ss(v[:, 2], -1.70, -1.35); return {'head': a, 'spine': b, 'neck': np.clip(1 - a - b, 0, 1)}
skinw(head, wh)
for o in (jacket, teeo): skinw(o, lambda v: {'spine': np.ones(len(v))})
for o in (hairo, mesh_b): follow(o, 'head')
for t_ in 'LR':
    for o in eyes[t_]: follow(o, 'eye' + t_)
    follow(lids[t_][0], 'lidU' + t_); follow(lids[t_][1], 'lidD' + t_)
pb = rig.pose.bones
def rot(b, world_axis, deg):   # rotate a pose bone about a world axis
    r = pb[b].bone.matrix_local.to_3x3(); ax_ = r.inverted() @ Vector(world_axis); return Matrix.Rotation(math.radians(deg), 3, ax_)
def pose(f, yaw=0, pitch=0, roll=0, blink=0, look=(0, 0), breathe=0):
    def put(b, *ms):
        m = Matrix.Identity(3)
        for q in ms: m = m @ q
        pb[b].rotation_mode = 'QUATERNION'; pb[b].rotation_quaternion = m.to_quaternion(); pb[b].keyframe_insert('rotation_quaternion', frame=f)
    put('neck', rot('neck', (0, 0, 1), yaw * .3), rot('neck', (1, 0, 0), pitch * .3)); put('head', rot('head', (0, 0, 1), yaw * .7), rot('head', (1, 0, 0), pitch * .7), rot('head', (0, 1, 0), roll))
    for t_ in 'LR':
        put('eye' + t_, rot('eye' + t_, (0, 0, 1), look[0]), rot('eye' + t_, (1, 0, 0), look[1]))
        put('lidU' + t_, rot('lidU' + t_, (1, 0, 0), -35 + 47 * blink)); put('lidD' + t_, rot('lidD' + t_, (1, 0, 0), 23 - 14 * blink))
    pb['spine'].scale = (1 + .006 * breathe, 1, 1 + .012 * breathe); pb['spine'].location = (0, .014 * breathe, 0)
    pb['spine'].keyframe_insert('scale', frame=f); pb['spine'].keyframe_insert('location', frame=f)
rest_p = dict(yaw=-9, pitch=1, roll=3, look=(8, 0))
FR = 84
if MODE == 'anim':     # starts and ends on the rest pose, so the last frame is the still
    keys = [(1, {}), (9, dict(yaw=-9)), (12, dict(blink=1)), (15, {}), (30, dict(yaw=12, pitch=-1, roll=-3, look=(-2, 0), breathe=1)), (44, dict(yaw=13, pitch=-1, roll=-3, look=(-9, 0), breathe=.5)), (56, dict(yaw=4, roll=0, look=(3, 0), blink=0)), (59, dict(yaw=0, roll=1, blink=1, look=(5, 0))), (62, dict(yaw=-3, roll=2, breathe=.8)), (FR, {})]
    for f, k in keys: pose(f, **{**rest_p, **k})
else: pose(1, **rest_p)

# ---------- light, camera, render ----------
def area(loc, tgt, size, power, color='#FFFFFF'):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = lin(color); o = bpy.data.objects.new('a', l); scn.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.2, -4.6, 3.2), (0, 0, -.2), 2.6, 420, '#FFF3E4'); area((4.2, -3.4, .6), (0, 0, -.5), 4, 130, '#DCE8FF'); area((2.6, 3.6, 3.0), (0, 0, .2), 2, 520, '#FFE9CF'); area((-3.5, 2.6, 1.5), (0, 0, 0), 2, 160, '#CFE0FF')
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*lin('#E9E4DC'), 1); bg.inputs[1].default_value = .45
cam = bpy.data.cameras.new('c'); cam.lens = 85; co_ = bpy.data.objects.new('c', cam); scn.collection.objects.link(co_); scn.camera = co_
def shoot(a, dist=9.7, z=.05, tz=-.30):
    co_.location = (dist * math.sin(math.radians(a)), -dist * math.cos(math.radians(a)), z); co_.rotation_euler = (Vector((0, 0, tz)) - co_.location).to_track_quat('-Z', 'Y').to_euler()
shoot(0); r = scn.render; r.resolution_x = r.resolution_y = SIZE; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
scn.render.engine = 'CYCLES'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    scn.cycles.device = 'GPU'
except Exception as e: print('gpu', e)
scn.view_settings.view_transform = 'AgX'
try: scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('look', e)
scn.frame_start, scn.frame_end = 1, FR; r.fps = 24
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/avatar.blend')
if MODE == 'views':
    for n, a in (('front', 0), ('three', 35)): shoot(a); r.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
elif MODE == 'still': r.filepath = OUT + '/still.png'; bpy.ops.render.render(write_still=True)
else: r.filepath = OUT + '/f_'; r.use_persistent_data = True; bpy.ops.render.render(animation=True)
print('DONE', len(head.data.vertices), len(hairo.data.vertices))
