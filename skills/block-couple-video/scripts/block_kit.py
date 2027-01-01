"""
block_kit.py - a cute block couple, block words and block worlds for Blender (Cycles).
Everything is made from cubes in code: no downloads, no AI pictures, no add-ons.

A scene file loads it like this (render.py sets BLOCK_KIT for you):

    import os; exec(open(os.environ['BLOCK_KIT'], encoding='utf8').read())
    tempo(120)                      # beats per minute, first beat at 0
    scene(0, 8)                     # from second 0 to second 8
    her, him = Her(), Him()
    ...
    run()

Times are always seconds in the finished video. See references/api.md.
"""
import bpy, sys, math, random, os, time
import numpy as np
from mathutils import Vector as V, Euler, noise, Quaternion as Q

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['50', '12', 'frames', '0']
SC, SP, OUT, FR = int(ARGS[0]), int(ARGS[1]), ARGS[2], ARGS[3]
MAKING = os.environ.get('MAKING') == '1'   # 1 = materials can be shown as grey shapes first (see "Show how it was made")
TAU = math.tau
rad = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 30
C = S.collection
random.seed(7)
VAL = {}
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
C.objects.link(cam)
S.camera = cam
cd.sensor_fit = 'VERTICAL'
cd.sensor_height = 36
cd.dof.use_dof = True

def lerp(a, b, k):
    return a + (b - a) * k

def ss(t, a, b):
    k = max(0, min(1, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)

def N(t, k, **i):
    n = t.nodes.new('ShaderNode' + k)
    for a, b in i.items():
        a = a.replace('_', ' ')
        if a in n.inputs:
            n.inputs[a].default_value = b
    return n

def mth(t, op, a, b=None, c=None):
    n = t.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            t.links.new(v, n.inputs[i])
    return n.outputs[0]

def val(t, name, v=0):
    n = t.nodes.new('ShaderNodeValue')
    n.outputs[0].default_value = v
    VAL.setdefault(name, []).append(n)
    return n.outputs[0]

def setv(name, v):
    for n in VAL.get(name, []):
        n.outputs[0].default_value = v

def ramp(t, f, *st):
    r = t.nodes.new('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    while len(e) < len(st):
        e.new(0.5)
    for q, (p, c) in zip(e, st):
        q.position = p
        q.color = (*(c if hasattr(c, '__len__') else (c,) * 3), 1)
    if f:
        t.links.new(f, r.inputs[0])
    return r.outputs[0]

def mix(t, f, a, b):
    m = N(t, 'MixShader')
    L = t.links.new
    if isinstance(f, (int, float)):
        m.inputs[0].default_value = f
    else:
        L(f, m.inputs[0])
    L(a, m.inputs[1])
    L(b, m.inputs[2])
    return m.outputs[0]

def mat(n):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    return (m, t, t.nodes.new('ShaderNodeOutputMaterial'))

def act():
    return bpy.context.object

def new(o, m, s=True):
    o.data.materials.clear()
    o.data.materials.append(m)
    if s and o.type == 'MESH':
        for f in o.data.polygons:
            f.use_smooth = True
    return o

def par(o, p):
    if p:
        o.parent = p
    return o

def empty(p=(0, 0, 0), parent=None):
    e = bpy.data.objects.new('e', None)
    C.objects.link(e)
    e.location = p
    return par(e, parent)

def sph(p, r, m, s=(1, 1, 1), seg=32, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=p, radius=r)
    o = act()
    o.scale = s
    return par(new(o, m), parent)

def cyl(a, b, r, m, r2=None, seg=40, bev=0.006, parent=None):
    a, b = (V(a), V(b))
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, location=(a + b) / 2)
    o = act()
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    new(o, m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = 2
        b.limit_method = 'ANGLE'
    return par(o, parent)

def light(k, p, en, col, size=0.1, parent=None, to=None):
    l = bpy.data.lights.new('l', k)
    l.energy = en
    l.color = col
    if k == 'AREA':
        l.size = size
    else:
        l.shadow_soft_size = size
    q = bpy.data.objects.new('l', l)
    C.objects.link(q)
    q.location = p
    par(q, parent)
    if to is not None:
        q.rotation_euler = (V(to) - V(p)).to_track_quat('-Z', 'Y').to_euler()
    return q

def spl(K, t, j):
    ts = [c[0] for c in K]
    n = len(K)
    i = next((k for k in range(n - 1) if t <= ts[k + 1]), n - 2)
    W = lambda x: V(x) if hasattr(x, '__len__') else x
    g = lambda k: W(K[max(0, min(n - 1, k))][j])
    h = ts[i + 1] - ts[i]
    u = max(0, min(1, (t - ts[i]) / h))
    z = g(0) * 0
    m0 = (g(i + 1) - g(i - 1)) * (1 / (ts[i + 1] - ts[i - 1])) if i > 0 else z
    m1 = (g(i + 2) - g(i)) * (1 / (ts[i + 2] - ts[i])) if i + 2 < n else z
    return g(i) * (2 * u ** 3 - 3 * u * u + 1) + m0 * h * (u ** 3 - 2 * u * u + u) + g(i + 1) * (-2 * u ** 3 + 3 * u * u) + m1 * h * (u ** 3 - u * u)

def mixn(t, f, a, b):
    """mix two numbers or sockets by f"""
    return mth(t, 'ADD', mth(t, 'MULTIPLY', a, mth(t, 'SUBTRACT', 1, f)), mth(t, 'MULTIPLY', b, f))

def mixcol(t, f, a, b):
    """mix two colours; f, a and b may be sockets"""
    n = t.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for i, v in ((0, f), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            t.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = (*v, 1) if hasattr(v, '__len__') else v
    return n.outputs[2]

def painted(t):
    """0 where a surface is still plain grey, 1 where the colour has arrived. The colour climbs to height COLOR (metres)."""
    g = N(t, 'NewGeometry')
    s = N(t, 'SeparateXYZ')
    t.links.new(g.outputs['Position'], s.inputs[0])
    n = N(t, 'TexNoise', Scale=3.0, Detail=1)
    t.links.new(g.outputs['Position'], n.inputs['Vector'])
    d = mth(t, 'SUBTRACT', val(t, 'COLOR', 999), mth(t, 'ADD', s.outputs[2], mth(t, 'MULTIPLY', n.outputs[0], 0.35)))
    return (mth(t, 'GREATER_THAN', d, 0), mth(t, 'MULTIPLY', mth(t, 'LESS_THAN', mth(t, 'ABSOLUTE', mth(t, 'SUBTRACT', d, -0.03)), 0.035), val(t, 'RING', 0)))

def simple(n, col, rough=0.5, metal=0, em=0, var=0.5, sc=8, bump=0.2, stretch=(1, 1, 1), dist=0.02, stage=True):
    """a surface with a little variation in its colour; em = how much it glows"""
    m, t, o = mat(n)
    L = t.links.new
    tc = N(t, 'TexCoord')
    mp = N(t, 'Mapping')
    mp.inputs['Scale'].default_value = stretch
    L(tc.outputs['Object'], mp.inputs[0])
    no = N(t, 'TexNoise', Scale=sc, Detail=8)
    L(mp.outputs[0], no.inputs['Vector'])
    p = N(t, 'BsdfPrincipled', Roughness=rough, Metallic=metal)
    c = ramp(t, no.outputs[0], (0.35, [c * (1 - var) for c in col]), (0.65, col))
    if bump:
        b = N(t, 'Bump', Strength=bump, Distance=dist)
        L(no.outputs[0], b.inputs['Height'])
        L(b.outputs[0], p.inputs['Normal'])
    p.inputs['Emission Color'].default_value = (*col, 1)
    p.inputs['Emission Strength'].default_value = em
    if MAKING and stage:
        f, ring = painted(t)
        w = N(t, 'Wireframe')
        w.use_pixel_size = True
        w.inputs[0].default_value = 1.1
        c = mixcol(t, f, mixcol(t, mth(t, 'MULTIPLY', w.outputs[0], val(t, 'WIRE', 0)), (0.42, 0.42, 0.43), (0.05, 0.05, 0.055)), c)
        L(mixn(t, f, 0.85, rough), p.inputs['Roughness'])
        L(mth(t, 'MULTIPLY', f, metal), p.inputs['Metallic'])
        L(mixcol(t, mth(t, 'GREATER_THAN', ring, 0), col, (1, 0.8, 0.45)), p.inputs['Emission Color'])
        L(mth(t, 'ADD', mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', f, em), val(t, 'LAMPS', 1)), ring), p.inputs['Emission Strength'])
    L(c, p.inputs['Base Color'])
    L(p.outputs[0], o.inputs[0])
    return m

def emis(n, col, st, name=None):
    """a surface that shines by itself (bulbs, windows, stars)"""
    m, t, o = mat(n)
    e = N(t, 'Emission', Color=(*col, 1), Strength=st)
    sh = e.outputs[0]
    k = val(t, name, st) if name else st
    if MAKING:
        f, _ = painted(t)
        g = N(t, 'BsdfPrincipled', Base_Color=(0.42, 0.42, 0.43, 1), Roughness=0.85)
        t.links.new(mth(t, 'MULTIPLY', k, mth(t, 'MAXIMUM', val(t, 'LAMPS', 1), 0.06)), e.inputs[1])
        sh = mix(t, f, g.outputs[0], sh)
    elif name:
        t.links.new(k, e.inputs[1])
    t.links.new(sh, o.inputs[0])
    return m

def sky(stops, st=1.0, cam_st=1.0):
    """stops: (height -1..1, colour). st = light the sky gives, cam_st = how bright it looks"""
    w = bpy.data.worlds.new('w')
    S.world = w
    w.use_nodes = True
    t = w.node_tree
    b = next((n for n in t.nodes if n.type == 'BACKGROUND'))
    tc = N(t, 'TexCoord')
    s = N(t, 'SeparateXYZ')
    t.links.new(tc.outputs['Generated'], s.inputs[0])
    r = ramp(t, mth(t, 'ADD', mth(t, 'MULTIPLY', s.outputs[2], 0.5), 0.5), *[((h + 1) / 2, c) for h, c in stops])
    lp = N(t, 'LightPath').outputs[0]
    if MAKING:
        k = val(t, 'SKY', 1)
        col = mixcol(t, lp, mixcol(t, k, (1, 1, 1), r), mixcol(t, k, (0.052, 0.053, 0.058), r))
        t.links.new(col, b.inputs[0])
        t.links.new(mixn(t, lp, mth(t, 'MULTIPLY', val(t, 'AMBIENT', 1), st), mixn(t, k, 1.0, mth(t, 'MULTIPLY', val(t, 'SKYLEVEL', 1), cam_st))), b.inputs[1])
    else:
        t.links.new(r, b.inputs[0])
        t.links.new(mixn(t, lp, st, cam_st), b.inputs[1])

_BX = {}

def box(p, s, m, bev=0.01, parent=None, rot=(0, 0, 0)):
    _BX.setdefault((parent, m), []).append((tuple(p), tuple(s), bev, tuple(rot)))

def _cb(s, b):
    h = [v / 2 for v in s]
    b = min(b, min(h) * 0.45)
    vs = []
    ix = {}
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                g = (x, y, z)
                for a in range(3):
                    ix[g, a] = len(vs)
                    vs.append([g[k] * (h[k] - (0 if k == a else b)) for k in range(3)])
    F = []
    for a in range(3):
        u, w = ((a + 1) % 3, (a + 2) % 3)
        for sg in (-1, 1):
            q = []
            for cu, cw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                g = [0, 0, 0]
                g[a] = sg
                g[u] = cu
                g[w] = cw
                q.append(ix[tuple(g), a])
            F.append(q if sg > 0 else q[::-1])
        for su in (-1, 1):
            for sw in (-1, 1):
                g0 = [0] * 3
                g1 = [0] * 3
                g0[a] = -1
                g1[a] = 1
                for g in (g0, g1):
                    g[u] = su
                    g[w] = sw
                g0, g1 = (tuple(g0), tuple(g1))
                q = [ix[g0, u], ix[g1, u], ix[g1, w], ix[g0, w]]
                F.append(q if su * sw < 0 else q[::-1])
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                g = (x, y, z)
                q = [ix[g, 0], ix[g, 1], ix[g, 2]]
                F.append(q if x * y * z > 0 else q[::-1])
    return (np.array(vs), F)

def flush():
    for (pa, m), L_ in _BX.items():
        V_ = []
        F_ = []
        n = 0
        for p, s, b, r in L_:
            if b > 0:
                v, f = _cb(s, b)
            else:
                v = np.array([(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
                f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            if any(r):
                v = v @ np.array(Euler(r).to_matrix()).T
            V_.append(v + np.array(p))
            F_ += [tuple((i + n for i in q)) for q in f]
            n += len(v)
        me = bpy.data.meshes.new('bx')
        me.from_pydata(np.concatenate(V_).tolist(), [], F_)
        o = bpy.data.objects.new('bx', me)
        C.objects.link(o)
        me.materials.append(m)
        par(o, pa)
    _BX.clear()

SKH, SKM = ((0.62, 0.3, 0.155), (0.5, 0.225, 0.11))

HAIR = (0.022, 0.01, 0.008)

YEL = (0.93, 0.46, 0.03)

YL2 = (0.98, 0.58, 0.07)

PINK = (0.86, 0.035, 0.2)

TEAL = (0.012, 0.27, 0.3)

TL2 = (0.02, 0.38, 0.4)

CREAM = (0.86, 0.74, 0.54)

GRN = (0.07, 0.26, 0.05)

WHITE = (0.92, 0.88, 0.8)

RED = (0.72, 0.02, 0.02)

ORG = (0.9, 0.2, 0.03)

PUR = (0.4, 0.09, 0.55)

_mc = {}

def M(col, rough=0.75):
    k = (tuple(col), rough)
    if k not in _mc:
        _mc[k] = simple('m%d' % len(_mc), col, rough, var=0.1, sc=3, bump=0.03)
    return _mc[k]

GOLDM = simple('gold', (1, 0.6, 0.16), 0.24, 1, var=0.15, bump=0)

def rx(o, x=0, y=0, z=0):
    o.rotation_euler = (rad(x), rad(y), rad(z))

def flower(p, r, col, parent=None, rot=(0, 0, 0), mid=(0.95, 0.55, 0.1)):
    e = empty(p, parent)
    e.rotation_euler = rot
    for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        box((x * r * 0.62, 0, z * r * 0.62), (r * 0.62, r * 0.5, r * 0.62), M(col), 0.002, e)
    box((0, -r * 0.12, 0), (r * 0.6, r * 0.55, r * 0.6), M(mid), 0.002, e)
    return e

def vbox(c, s, m, parent, u=0.045, jit=0.35):
    box(c, s, m, 0.004, parent)
    n = [max(1, round(v / u)) for v in s]
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                if 0 < i < n[0] - 1 and 0 < j < n[1] - 1 and (0 < k < n[2] - 1) or random.random() < 0.45:
                    continue
                box([c[a] - s[a] / 2 + (x + 0.5) * s[a] / n[a] for a, x in enumerate((i, j, k))], (u * random.uniform(1, 1 + jit),) * 3, m, 0.003, parent)

_W, _H = (30, 27)

def facegrid(her, eyes='open', mouth='smile', gaze=0, blush=1):
    g = [['.'] * _W for _ in range(_H)]

    def px(x, y, c):
        if 0 <= x < _W and 0 <= y < _H:
            g[y][x] = c

    def put(x, y, rows, flip=False):
        for a, rw in enumerate(rows):
            for b, ch in enumerate(rw):
                if ch != '.':
                    px(_W - 1 - (x + b) if flip else x + b, y + a, ch)
    Y = 9
    h = 9 if her else 8
    w = 7 if her else 6
    x0 = 4
    for f in (False, True):
        X = lambda x: _W - 1 - x if f else x
        kind = eyes
        if eyes == 'wink':
            kind = 'happy' if f else 'open'
        if kind in ('open', 'wide', 'sad', 'shy'):
            top = 1 if kind == 'wide' else 0
            for y in range(-top, h):
                a = 1 if y >= h - 1 else 0
                for x in range(a, w - a):
                    px(X(x0 + x), Y + y, 'w')
            gz = gaze
            iw = w - 2
            dy = 1 if kind == 'shy' else 0
            L = min(X(x0 + 1), X(x0 + w - 2)) + max(-1, min(1, gz))
            if kind == 'shy':
                for x in range(1, w - 1):
                    px(X(x0 + x), Y - 1, 'k')
            for y in range(1, h - 1):
                for x in range(iw):
                    c = 'b' if x in (0, iw - 1) or y in (1,) else 'k'
                    if y >= h - 3:
                        c = 'l' if y == h - 2 or x in (0, iw - 1) else 'b'
                    px(L + x, Y + y + dy * 0, c)
            for a in (0, 1):
                for b in (0, 1):
                    px(L + a, Y + 1 + b, 'w')
            px(L + iw - 2, Y + h - 4, 'w')
            if 0:
                pass
            else:
                for x in range(-1 if her else 0, w + (1 if her else 0)):
                    px(X(x0 + x), Y - 1 - top, 'k')
                if her:
                    px(X(x0 - 2), Y - 2 - top, 'k')
                    px(X(x0 - 2), Y + 1, 'k')
                    px(X(x0 - 1), Y, 'k')
            if kind == 'sad':
                put(x0 + 1, Y + h, ['t.', 't.'], f) if not f else None
        elif kind == 'happy':
            put(x0 - 1, Y + 2, ['...kkk...', '..kkkkk..', '.kk...kk.', 'kk.....kk', 'k.......k'] if her else ['..kkkk..', '.kkkkkk.', 'kk....kk', 'k......k'], f)
        elif kind == 'calm':
            put(x0 - 1, Y + 4, ['k.......k', 'kk.....kk', '.kkkkkkk.', 'k..k.k..k'] if her else ['k......k', 'kk....kk', '.kkkkkk.'], f)
        elif kind == 'squeeze':
            put(x0, Y + 1, ['kk.....', '.kkk...', '...kkk.', '.....kk', '...kkk.', '.kkk...', 'kk.....'], f)
        elif kind == 'heart':
            put(x0 - 1, Y, ['.RR...RR.', 'RwRR.RRRR', 'RwRRRRRRR', 'RRRRRRRRR', '.RRRRRRR.', '..RRRRR..', '...RRR...', '....R....'], f)
        up = {'wide': 5, 'heart': 4, 'sad': 4}.get(eyes, 3 if her else 4)
        br = ['..kkkkk.', '.kk....k'] if her else ['.kkkkkk.', 'kkkkkkkk']
        if eyes in ('sad', 'shy'):
            br = ['....kkkk', '.kkkk...'] if her else ['....kkkk', '.kkkkkkk']
        put(x0, Y - up, br, f)
        if blush:
            put(2, Y + 11 if her else Y + 10, ['.ppp.', 'ppppp'] if blush > 1 else ['.ppp', 'pppp'], f)
    put(14, 18, ['dd'])
    MO = {'smile': ['r........r', 'rr......rr', '.rrrrrrrr.'], 'grin': ['rrrrrrrrrr', 'rttttttttr', '.rttttttr.', '..rrrrrr..'], 'laugh': ['rrrrrrrrrr', 'rttttttttr', 'rmmmmmmmmr', '.rmmppmmr.', '..rrrrrr..'], 'o': ['...rrrr...', '..rmmmmr..', '..rmmmmr..', '...rrrr...'], 'a': ['..rrrrrr..', '.rttttttr.', '.rmmmmmmr.', '.rmmppmmr.', '..rrrrrr..'], 'e': ['.rrrrrrrr.', 'rttttttttr', '.rrrrrrrr.'], 'sad': ['..rrrrrr..', '.rr....rr.', '.r......r.'], 'small': ['...r..r...', '....rr....'], 'kiss': ['....rr....', '...rrrr...', '....rr....']}
    put(10, 20, MO[mouth])
    if her:
        put(14, 4, ['RR', 'RR'])
    return g

_fi = {}

def faceimg(her, eyes, mouth, gaze=0, blush=1):
    k = (her, eyes, mouth, gaze, blush)
    if k in _fi:
        return _fi[k]
    P = {'k': (0.012, 0.006, 0.006), 'w': (0.95, 0.94, 0.92), 'b': (0.17, 0.055, 0.016), 'l': (0.46, 0.18, 0.05), 'p': (0.82, 0.22, 0.16) if her else (0.66, 0.17, 0.11), 'r': (0.6, 0.05, 0.06) if her else (0.42, 0.045, 0.04), 't': (0.93, 0.9, 0.86), 'm': (0.1, 0.012, 0.015), 'd': (0.4, 0.17, 0.085) if her else (0.3, 0.115, 0.055), 'R': RED, 's': SKH if her else SKM}
    g = facegrid(*k)
    im = bpy.data.images.new('f_' + '_'.join(map(str, k)), _W, _H, alpha=True)
    a = np.zeros((_H, _W, 4), np.float32)
    for y in range(_H):
        for x in range(_W):
            c = P.get(g[y][x])
            if c:
                a[_H - 1 - y, x] = (*[v ** (1 / 2.2) for v in c], 1)
    im.pixels.foreach_set(a.ravel())
    im.pack()
    _fi[k] = im
    return im

def faceplane(her, size, p, h):
    m, t, o = mat('face')
    tx = N(t, 'TexImage')
    tx.interpolation = 'Closest'
    b = N(t, 'BsdfPrincipled', Roughness=0.6)
    L = t.links.new
    L(tx.outputs[0], b.inputs['Base Color'])
    L(tx.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.1
    L(mix(t, tx.outputs[1], N(t, 'BsdfTransparent').outputs[0], b.outputs[0]), o.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=p, rotation=(rad(90), 0, 0))
    q = act()
    q.scale = (*size, 1)
    new(q, m, False)
    par(q, h)
    return (tx, q)

class Person:

    def look(s, eyes='open', mouth='smile', gaze=0, blush=1):
        s.tx.image = faceimg(s.her, eyes, mouth, gaze, blush)

    def arms(s, k, parent, x, z, m, sk, w, up, lo):
        a = empty((k * x, 0, z), parent)
        box((0, 0, -up / 2 + 0.02), (w, w * 1.25, up + 0.03), m, 0.005, a)
        e = empty((0, 0, -up), a)
        return (a, e)

HER_OUTFIT = dict(skirt=(0.8, 0.03, 0.16), skirt_light=(0.95, 0.08, 0.22), trim=(0.98, 0.52, 0.05), scarf=(0.05, 0.34, 0.3), scarf_light=(0.09, 0.48, 0.4), flower=(0.92, 0.88, 0.8), skin=(0.62, 0.3, 0.155), hair=(0.022, 0.01, 0.008))

HIM_OUTFIT = dict(kurta=(0.93, 0.5, 0.06), kurta_light=(0.98, 0.62, 0.12), jacket=(0.16, 0.035, 0.22), trouser=(0.86, 0.74, 0.54), skin=(0.5, 0.225, 0.11), hair=(0.022, 0.01, 0.008))

class Her(Person):
    her = True

    def __init__(s, p=(0, 0, 0), yaw=0, outfit=None):
        of = {**HER_OUTFIT, **(outfit or {})}
        random.seed(2)
        s.r = r = empty(p)
        rx(r, 0, 0, yaw)
        s.sk = []
        top = empty((0, 0, 0.66), r)
        s.waist = top
        par_ = top
        T = [(0.255 + 0.42 * (i / 8) ** 0.8, -0.03 - 0.0585 * i) for i in range(9)]
        for i, (w, z) in enumerate(T):
            e = empty((0, 0, z if i == 0 else z - T[i - 1][1]), par_)
            s.sk.append(e)
            par_ = e
            d = w * 0.8
            hh = 0.0625
            box((0, 0, 0), (w - 0.03, d - 0.03, hh), M(of['skirt']), 0.004, e)
            n = 9
            for sd in range(4):
                L_ = w if sd < 2 else d
                nn = n if sd < 2 else 7
                for a in range(nn):
                    u = (a + 0.5) / nn * L_ - L_ / 2
                    o = (d if sd < 2 else w) / 2 - 0.012 + (0.01 if a % 2 else 0)
                    c = M(of['skirt_light'] if a % 2 else of['skirt'])
                    q = (u, -o if sd == 0 else o, 0) if sd < 2 else (-o if sd == 2 else o, u, 0)
                    box(q, (L_ / nn * 0.96, 0.03, hh) if sd < 2 else (0.03, L_ / nn * 0.96, hh), c, 0.004, e)
            if i in (4, 7):
                for a in range(n):
                    box((-w / 2 + (a + 0.5) * w / n, -d / 2 - 0.018, 0), (0.024, 0.012, 0.024), M(of['trim']), 0.002, e, (0, rad(45), 0))
        w, z = T[-1]
        box((0, 0, -0.052), (w + 0.02, w * 0.8 + 0.02, 0.045), M(of['trim']), 0.004, e)
        box((0, 0, -0.027), (w + 0.022, w * 0.8 + 0.022, 0.014), GOLDM, 0.002, e)
        s.t = t = empty((0, 0, 0.66), r)
        z0 = -0.66
        box((0, 0, 0.71 + z0), (0.23, 0.17, 0.1), M(of['skin']), 0.005, t)
        box((0, 0, 0.82 + z0), (0.3, 0.21, 0.2), M(of['trim']), 0.006, t)
        box((0, -0.003, 0.735 + z0), (0.305, 0.214, 0.022), GOLDM, 0.002, t)
        box((0, -0.108, 0.885 + z0), (0.12, 0.006, 0.035), GOLDM, 0.002, t)
        box((0, 0, 0.93 + z0), (0.11, 0.11, 0.06), M(of['skin']), 0.004, t)
        s.a = {}
        s.e = {}
        s.h = {}
        for k in (-1, 1):
            a = empty((k * 0.19, 0, 0.895 + z0), t)
            box((0, 0, -0.055), (0.1, 0.13, 0.14), M(of['trim']), 0.005, a)
            box((0, 0, -0.125), (0.104, 0.134, 0.014), GOLDM, 0.002, a)
            box((0, 0, -0.17), (0.084, 0.095, 0.12), M(of['skin']), 0.005, a)
            e = empty((0, 0, -0.225), a)
            box((0, 0, -0.075), (0.08, 0.09, 0.17), M(of['skin']), 0.005, e)
            for i in range(5):
                box((0, 0, -0.07 - i * 0.018), (0.094, 0.104, 0.011), (GOLDM, M(of['scarf']), M(of['trim']))[i % 3], 0.002, e)
            hd = empty((0, 0, -0.175), e)
            box((0, 0, 0), (0.082, 0.094, 0.07), M(of['skin']), 0.006, hd)
            s.a[k] = a
            s.e[k] = e
            s.h[k] = hd
        for i in range(6):
            u = i / 5
            box((lerp(-0.13, 0.155, u), -0.118 - 0.004 * (i % 2), lerp(0.925, 0.735, u) + z0), (0.085, 0.03, 0.1), M(of['scarf'] if i % 2 else of['scarf_light']), 0.004, t, (0, rad(-36), 0))
        s.du = []
        q = empty((-0.135, 0.105, 0.93 + z0), t)
        for i in range(9):
            box((0, 0.012, -0.04), (0.115 + 0.012 * i, 0.02, 0.086), M(of['scarf'] if i % 2 else of['scarf_light']), 0.004, q)
            box((-0.05 - 0.006 * i, 0.013, -0.04), (0.014, 0.024, 0.086), GOLDM, 0.002, q)
            s.du.append(q)
            q = empty((0, 0, -0.078), q)
        s.hd = h = empty((0, 0, 0.955 + z0), t)
        hz = 0.235
        K = M(of['hair'])
        g = empty((0, 0, hz), h)
        box((0, 0, 0), (0.56, 0.5, 0.5), M(of['skin']), 0.012, g)
        s.tx, s.face = faceplane(True, (0.54, 0.486), (0, -0.2535, -0.005), g)
        vbox((0, 0.03, 0.265), (0.6, 0.5, 0.1), K, g)
        vbox((0, 0.235, 0), (0.6, 0.1, 0.5), K, g)
        for k in (-1, 1):
            vbox((k * 0.292, 0.045, 0.03), (0.055, 0.42, 0.42), K, g)
            [box((k * (0.055 + i * 0.062), -0.262, 0.225 - i * i * 0.0065), (0.07, 0.045, 0.085 + 0.012 * i), K, 0.004, g) for i in range(4)]
            j = empty((k * 0.297, -0.2, -0.115), g)
            box((0, 0, 0), (0.026, 0.035, 0.045), GOLDM, 0.003, j)
            box((0, 0, -0.055), (0.055, 0.055, 0.055), GOLDM, 0.004, j)
            box((0, 0, -0.095), (0.022, 0.022, 0.022), M(of['trim']), 0.002, j)
            s.e['j%d' % k] = j
        box((0, -0.268, 0.235), (0.022, 0.03, 0.13), GOLDM, 0.002, g)
        box((0, -0.275, 0.165), (0.05, 0.03, 0.05), GOLDM, 0.003, g, (0, rad(45), 0))
        for i in range(6):
            flower((0.325, -0.17 + i * 0.085, 0.16 - 0.012 * i * i + 0.02 * i), 0.055, of['flower'] if i % 2 else of['trim'], g, (0, 0, rad(90)))
        s.br = []
        q = empty((0.225, 0.12, -0.2), g)
        for i in range(8):
            w = 0.115 - 0.008 * i
            vbox((0, 0, -0.035), (w, w * 0.9, 0.066), K, q, 0.038)
            s.br.append(q)
            q = empty((0, 0, -0.066), q)
        box((0, 0, -0.012), (0.072, 0.07, 0.028), GOLDM, 0.003, q)
        box((0, 0, -0.045), (0.05, 0.05, 0.04), K, 0.004, q)
        s.g = g
        s.look()

    def joints(s):
        return [s.r, s.t, s.hd] + s.sk + list(s.a.values()) + list(s.e.values()) + s.du + s.br

    def pose(s, t, bt, arm=(0, 0), el=(0, 0), out=(8, 8), lean=0, head=(0, 0, 0), sway=1.0, spin=0, wind=0, x=None, yaw=None, walk=0):
        """arm: forward lift in degrees left,right; el: elbow bend; out: away from the body"""
        u = t / bt * math.pi
        q = math.sin(u)
        lag = lambda k: math.sin(u - k)
        bo = abs(math.cos(u))
        if x is not None:
            s.r.location = x
        s.r.location.z = 0.022 * bo * sway
        if yaw is not None:
            s.r.rotation_euler.z = rad(yaw + spin) + rad(7) * q * sway
        rx(s.t, lean, 2.5 * q * sway, 0)
        rx(s.hd, head[0] + 2.5 * bo * sway, head[1] + 6 * q * sway, head[2] + 4 * q * sway)
        for i, e in enumerate(s.sk):
            rx(e, 0.7 * wind * (i > 0) + walk * 0.5 * math.sin(u - 0.2 * i), 1.0 * lag(0.3 * i) * sway, 1.0 * lag(0.3 * i) * sway)
            k = 1 + 0.012 * i * max(0, lag(0.5 * i)) * sway
            e.scale = (1, 1, 1)
        for j, k in enumerate((-1, 1)):
            rx(s.a[k], -(arm[j] + walk * 22 * q * k), -k * out[j], 0)
            rx(s.e[k], -el[j], 0, 0)
            rx(s.e['j%d' % k], -6 * bo, -14 * lag(0.7) * sway, 0)
        for i, e in enumerate(s.du):
            rx(e, (16 if i == 0 else -0.6) + wind * (6 if i else 16) + 1.6 * lag(0.5 * i) * sway, 2.5 * lag(0.55 * i + 0.4) * sway, 0)
        for i, e in enumerate(s.br):
            rx(e, (12 if i == 0 else -0.8) + wind * 4 + 1.0 * bo, -3.2 * lag(0.4 * i + 0.3) * sway - (0 if i else 6), 0)

class Him(Person):
    her = False

    def __init__(s, p=(0, 0, 0), yaw=0, outfit=None):
        of = {**HIM_OUTFIT, **(outfit or {})}
        random.seed(3)
        s.r = r = empty(p)
        rx(r, 0, 0, yaw)
        s.l = {}
        s.k = {}
        s.a = {}
        s.e = {}
        s.h = {}
        for k in (-1, 1):
            l = empty((k * 0.088, 0, 0.4), r)
            box((0, 0, -0.085), (0.15, 0.165, 0.2), M(of['trouser']), 0.005, l)
            n = empty((0, 0, -0.18), l)
            box((0, 0, -0.075), (0.146, 0.16, 0.17), M(of['trouser']), 0.005, n)
            box((0, -0.032, -0.182), (0.16, 0.245, 0.07), M((0.24, 0.08, 0.03)), 0.006, n)
            box((0, -0.12, -0.165), (0.1, 0.08, 0.035), GOLDM, 0.003, n)
            s.l[k] = l
            s.k[k] = n
        s.t = t = empty((0, 0, 0.4), r)
        z0 = -0.4
        s.sk = []
        for i, (z, hh, w) in enumerate(((0.46, 0.13, 0.385), (0.355, 0.1, 0.405))):
            e = empty((0, 0, z + z0 if i == 0 else -0.115), t if i == 0 else s.sk[0])
            box((0, 0, 0), (w, w * 0.67, hh + 0.012), M(of['kurta']), 0.006, e)
            s.sk.append(e)
        box((0, -0.001, -0.048), (0.412, 0.28, 0.022), GOLDM, 0.002, e)
        [box((-0.18 + 0.045 * a, -0.139, -0.02), (0.018, 0.01, 0.018), GOLDM, 0.002, e, (0, rad(45), 0)) for a in range(9)]
        box((0, 0, 0.76 + z0), (0.37, 0.235, 0.48), M(of['kurta']), 0.006, t)
        box((0, -0.119, 0.84 + z0), (0.055, 0.01, 0.3), M(of['trouser']), 0.002, t)
        [box((0, -0.127, 0.94 - i * 0.07 + z0), (0.022, 0.01, 0.022), GOLDM, 0.002, t) for i in range(4)]
        box((0, -0.01, 1.0 + z0), (0.17, 0.2, 0.05), M(of['kurta_light']), 0.004, t)
        box((0, -0.012, 1.024 + z0), (0.172, 0.202, 0.01), GOLDM, 0.001, t)
        box((0, 0, 1.04 + z0), (0.12, 0.12, 0.07), M(of['skin']), 0.004, t)
        if of['jacket']:
            box((0, 0.004, 0.745 + z0), (0.386, 0.246, 0.4), M(of['jacket']), 0.006, t)
            box((0, -0.121, 0.8 + z0), (0.07, 0.01, 0.29), M(of['kurta']), 0.002, t)
            for i in range(4):
                box((0, -0.129, 0.9 - i * 0.07 + z0), (0.022, 0.01, 0.022), GOLDM, 0.002, t)
        for k in (-1, 1):
            a = empty((k * 0.24, 0, 0.955 + z0), t)
            box((0, 0, -0.105), (0.115, 0.148, 0.26), M(of['kurta']), 0.006, a)
            e = empty((0, 0, -0.225), a)
            box((0, 0, -0.055), (0.12, 0.152, 0.14), M(of['kurta']), 0.006, e)
            box((0, 0, -0.125), (0.126, 0.158, 0.02), GOLDM, 0.002, e)
            hd = empty((0, 0, -0.172), e)
            box((0, 0, 0), (0.095, 0.112, 0.085), M(of['skin']), 0.006, hd)
            s.a[k] = a
            s.e[k] = e
            s.h[k] = hd
        s.hd = h = empty((0, 0, 1.07 + z0), t)
        g = empty((0, 0, 0.235), h)
        K = M(of['hair'])
        box((0, 0, 0), (0.54, 0.49, 0.5), M(of['skin']), 0.012, g)
        s.tx, s.face = faceplane(False, (0.52, 0.468), (0, -0.2485, -0.005), g)
        vbox((0, 0.03, 0.275), (0.6, 0.53, 0.15), K, g, 0.055, 0.6)
        vbox((0, 0.24, 0.05), (0.58, 0.09, 0.4), K, g, 0.055, 0.5)
        for k in (-1, 1):
            vbox((k * 0.285, 0.06, 0.1), (0.055, 0.36, 0.26), K, g, 0.05)
            box((k * 0.285, 0, -0.045), (0.05, 0.09, 0.11), M(of['skin']), 0.006, g)
        for i in range(9):
            x = -0.25 + i * 0.0625
            box((x, -0.262 + 0.01 * random.random(), 0.215 + 0.022 * math.sin(i * 2.1)), (0.075, 0.06, 0.095), K, 0.004, g, (0, rad(random.uniform(-12, 12)), 0))
        s.g = g
        s.look()

    def joints(s):
        return [s.r, s.t, s.hd] + s.sk + [*s.l.values(), *s.k.values(), *s.a.values(), *s.e.values()]

    def pose(s, t, bt, arm=(0, 0), el=(0, 0), out=(6, 6), lean=0, head=(0, 0, 0), sway=1.0, spin=0, x=None, yaw=None, walk=0):
        u = t / bt * math.pi
        q = math.sin(u)
        bo = abs(math.cos(u))
        if x is not None:
            s.r.location = x
        s.r.location.z = 0.02 * bo * (sway if not walk else 1.3)
        if yaw is not None:
            s.r.rotation_euler.z = rad(yaw + spin) + rad(6) * q * sway
        rx(s.t, lean, 2.2 * q * sway, -5 * q * walk)
        rx(s.hd, head[0] + 2.5 * bo * sway, head[1] + 6 * q * sway, head[2] + 4 * q * sway)
        for i, e in enumerate(s.sk):
            rx(e, walk * 3 * math.sin(u - 0.6 * i), 1.8 * math.sin(u - 0.5 * i - 0.4) * sway, 0)
        for j, k in enumerate((-1, 1)):
            rx(s.a[k], -(arm[j] + walk * 30 * q * k), -k * out[j], 0)
            rx(s.e[k], -(el[j] + 12 * walk), 0, 0)
            sw = q * k * walk
            rx(s.l[k], -32 * sw if walk else 0, 0 if walk else -k * 0, 0)
            rx(s.k[k], -max(0, 34 * math.cos(u) * k * walk) - (4 if walk else max(0, q * k) * 10 * sway), 0, 0)

_G = dict(A='.###.|#####|##.##|##.##|#####|##.##|##.##', B='####.|##.##|##.##|####.|##.##|##.##|####.', C='.####|#####|##...|##...|##...|#####|.####', D='####.|#####|##.##|##.##|##.##|#####|####.', E='####|####|##..|###.|##..|####|####', F='####|####|##..|###.|##..|##..|##..', G='.####|##...|##...|##.##|##.##|#####|.####', H='##.##|##.##|##.##|#####|#####|##.##|##.##', I='##|##|##|##|##|##|##', J='...##|...##|...##|...##|##.##|#####|.###.', K='##.##|##.##|####.|###..|####.|##.##|##.##', L='##..|##..|##..|##..|##..|####|####', M='##...##|###.###|#######|#######|##.#.##|##...##|##...##', N='##...##|###..##|####.##|##.####|##..###|##...##|##...##', O='.###.|#####|##.##|##.##|##.##|#####|.###.', P='####.|##.##|##.##|####.|##...|##...|##...', Q='.###.|#####|##.##|##.##|##.##|####.|.####', R='####.|##.##|##.##|####.|####.|##.##|##.##', S='.####|##...|##...|.###.|...##|...##|####.', T='######|######|..##..|..##..|..##..|..##..|..##..', U='##.##|##.##|##.##|##.##|##.##|#####|.###.', V='##.##|##.##|##.##|##.##|##.##|.###.|..#..', W='##...##|##...##|##.#.##|#######|#######|###.###|##...##', X='##.##|##.##|.###.|..#..|.###.|##.##|##.##', Y='##.##|##.##|##.##|.###.|..#..|..#..|..#..', Z='#####|#####|..##.|.##..|##...|#####|#####')

_G.update({'0': '.###.|##.##|##.##|##.##|##.##|##.##|.###.', '1': '.##.|###.|.##.|.##.|.##.|.##.|####', '2': '####.|...##|...##|.###.|##...|##...|#####', '3': '####.|...##|...##|.###.|...##|...##|####.', '4': '##.##|##.##|##.##|#####|...##|...##|...##', '5': '#####|##...|##...|####.|...##|...##|####.', '6': '.###.|##...|##...|####.|##.##|##.##|.###.', '7': '#####|...##|...##|..##.|..##.|.##..|.##..', '8': '.###.|##.##|##.##|.###.|##.##|##.##|.###.', '9': '.###.|##.##|##.##|.####|...##|...##|.###.', '!': '##|##|##|##|##|..|##', '?': '.###.|##.##|...##|..##.|..##.|.....|..##.', '.': '..|..|..|..|..|##|##', ',': '..|..|..|..|##|##|#.'})

_G.update({"'": '##|##|#.|..|..|..|..', '-': '...|...|...|###|###|...|...', ' ': '..|..|..|..|..|..|..'})

_cube = {}

def cubemesh(m):
    if m.name not in _cube:
        v, f = _cb((1, 1, 1), 0.06)
        me = bpy.data.meshes.new('cb')
        me.from_pydata(v.tolist(), [], f)
        me.materials.append(m)
        _cube[m.name] = me
    return _cube[m.name]

BT = 0.5

BAR = 2.0

PH = 0.0

def tempo(bpm, first_beat=0.0, per_bar=4):
    """set the song's speed: beats per minute and the second of the first beat"""
    global BT, BAR, PH
    BT = 60 / bpm
    BAR = per_bar * BT
    PH = first_beat

def beat(t):
    return (t - PH) / BT % 1

def hit(t, k=7):
    return math.exp(-k * beat(t) * BT)

def sm(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)

def out(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return 1 - (1 - x) ** 3

def inn(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return x ** 3

def back(t, a, b):
    """0 to 1 with a small overshoot: a pop"""
    x = max(0, min(1, (t - a) / (b - a))) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x * x if t > a else 0

def scene(a, b):
    """this file draws the video from second a to second b. When render.py asks for a part (0-240), only that part is built."""
    global F0, F1, FS
    F0, F1 = (round(a * 30), round(b * 30))
    if '-' in FR:
        F0, F1 = (max(F0, int(FR.split('-')[0])), min(F1, int(FR.split('-')[1]) + 1))
    FS = list(range(F0 - 2, F1 + 3))

def curves_of(ob):
    """the editable curves of an animated object; works before and after Blender's new action system"""
    ac = ob.animation_data.action
    if hasattr(ac, 'fcurves'):
        return ac.fcurves
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(ac, ob.animation_data.action_slot).fcurves

def set_curve(ob, path, values, index=-1, step=False):
    """one key on every frame of the scene, written in one go (fast)"""
    ob.keyframe_insert(path, index=index, frame=FS[0])
    fc = curves_of(ob).find(path, index=max(0, index))
    n = len(FS)
    fc.keyframe_points.add(n - len(fc.keyframe_points))
    co = np.empty(2 * n, np.float32)
    co[0::2] = FS
    co[1::2] = values
    fc.keyframe_points.foreach_set('co', co)
    fc.keyframe_points.foreach_set('interpolation', (np.zeros if step else np.ones)(n, np.int32))
    fc.update()

def bulk(o, loc=None, rot=None, sca=None, quat=None):
    if quat is not None:
        o.rotation_mode = 'QUATERNION'
    for path, arr in (('location', loc), ('rotation_euler', rot), ('scale', sca), ('rotation_quaternion', quat)):
        if arr is None:
            continue
        arr = np.asarray(arr, np.float32)
        for i in range(arr.shape[1]):
            set_curve(o, path, arr[:, i], i)

def kk(o, fn):
    """fn(t)->(loc,rot in degrees or None,scale or None)"""
    L, R, S_ = ([], [], [])
    for f in FS:
        l, r, s = fn(f / 30)
        L.append(tuple(l))
        R.append([rad(x) for x in r] if r is not None else (0, 0, 0))
        S_.append((s,) * 3 if s is not None and (not hasattr(s, '__len__')) else s)
    bulk(o, L, R if r is not None else None, S_ if s is not None else None)

def pose_all(people, fn):
    J = [j for p in people for j in p.joints()]
    R = {j: [] for j in J}
    L = {p.r: [] for p in people}
    for f in FS:
        fn(f / 30)
        for j in J:
            R[j].append(tuple(j.rotation_euler))
        for p in people:
            L[p.r].append(tuple(p.r.location))
    for j in J:
        bulk(j, L.get(j), R[j])

def cams(CAM, lens=40, fstop=2.8, shake=0.012, punch=0.018, roll=None, foc=None):
    """CAM rows: time, position, look-at. Beat punch = tiny zoom on each beat."""
    global CP, CQ, LN, _CAM
    _CAM = CAM
    CP, CQ, LN, D_ = ([], [], [], [])
    pq = None
    for f in FS:
        t = f / 30
        P_ = spl(CAM, t, 1)
        T_ = spl(CAM, t, 2)
        sh = V((noise.noise((t * 1.3, 0, 3)), noise.noise((0, t * 1.4, 7)), noise.noise((5, 0, t * 1.6)))) * shake
        P_ = P_ + sh
        T_ = T_ + sh * 0.4
        d = T_ - P_
        q = d.to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Q((0, 0, 1), rad(roll(t)))
        if pq and pq.dot(q) < 0:
            q.negate()
        pq = q.copy()
        CP.append(P_.copy())
        CQ.append(q.copy())
        L_ = lens(t) if callable(lens) else lens
        LN.append(L_ * (1 + punch * hit(t)))
        D_.append(foc(t) if foc else d.length)
    bulk(cam, CP, quat=[tuple(q) for q in CQ])
    set_curve(cd, 'lens', LN)
    set_curve(cd, 'dof.focus_distance', D_)
    cd.dof.aperture_fstop = fstop
    cd.clip_start = 0.01
    cd.clip_end = 400

_wm = {}

def WM(c, em=0.3, stage=True):
    k = (tuple(c), em, stage)
    if k not in _wm:
        _wm[k] = simple('w%d' % len(_wm), c, 0.55, em=em, var=0.05, bump=0, stage=stage)
    return _wm[k]

def words(s, t0, t1, cols, y=0.6, d=3.2, k=0.86, w=0.84, cap=0.0215, x=0, build=0.26, seed=None, em=0.1, tilt=0, blast=1.0):
    """cube word that flies together exactly when sung (t0) and bursts at t1; hangs in front of the moving camera with a little drift"""
    if t1 + 1.2 < FS[0] / 30 or t0 - 1 > FS[-1] / 30:
        return
    R = random.Random(seed or s)
    rows = ['.'.join((_G[ch].split('|')[yy] for ch in s)) for yy in range(7)]
    Wd = len(rows[0])
    n = len(FS)
    T = np.array(FS) / 30
    im = min(n - 1, max(0, int((t0 + min(t1, FS[-1] / 30)) / 2 * 30) - FS[0]))
    hh = d * 18 / LN[im]
    u = min(w * 2 * hh * 9 / 16 / Wd, cap * 2 * hh * 0.5 * 1.6)
    g = empty((0, 0, 0))
    L_, Qs = ([], [])
    rq = Q((1, 0, 0), rad(-90)) @ Q((0, 1, 0), rad(tilt))
    off = V((x * hh * 9 / 16, y * hh, -d))
    pm = CP[im] + CQ[im] @ off
    for i in range(n):
        pr = CP[i] + CQ[i] @ off
        dv = (pm - pr) * (1 - k)
        mx = 0.07 * hh
        dv = dv * (mx / dv.length) if dv.length > mx else dv
        L_.append(tuple(pr + dv))
        Qs.append(tuple(CQ[im].slerp(CQ[i], k) @ rq))
    bulk(g, L_, quat=Qs)
    ms = [cubemesh(WM(c, em, False)) for c in cols]
    for yy in range(7):
        for xx in range(Wd):
            if rows[yy][xx] != '#':
                continue
            o = bpy.data.objects.new('w', ms[0] if R.random() < 0.74 or len(ms) < 2 else R.choice(ms[1:]))
            C.objects.link(o)
            o.parent = g
            o.visible_shadow = False
            h = np.array(((xx + 0.5 - Wd / 2) * u, R.uniform(-0.1, 0.1) * u, (3 - yy) * u))
            dl = 0.62 * build * xx / Wd + R.uniform(0, 0.1) * build
            TT = 0.62 * build
            a0 = t0 - 0.13 + dl
            st = h + np.array((R.uniform(-3, 3), R.uniform(-5, 2), R.uniform(-9, -3))) * u
            fl = np.array((R.uniform(-2.2, 2.2), R.uniform(-4, -0.5), R.uniform(1, 3.5))) * u * 3 * blast
            sp = np.array([R.uniform(-3, 3) for _ in range(3)])
            b0 = t1 + R.uniform(0, 0.1)
            p = np.clip((T - a0) / TT, 0, 1)
            e = 1 - (1 - p) ** 3
            bk = 1 + 0.34 * np.sin(np.pi * np.clip((T - a0 - TT * 0.55) / 0.22, 0, 1))
            z = np.maximum(0, T - b0)
            bt = 1 + 0.05 * np.exp(-7 * (T / BT % 1) * BT)
            loc = st + (h - st) * e[:, None] + fl * z[:, None] * 1.6
            loc[:, 2] -= 9 * u * 8 * z * z
            loc[:, 2] += 0
            sc = np.where(z <= 0, e * bk * bt, np.maximum(0, 1 - z / 0.42))
            rot = sp * (1 - e)[:, None] + sp * 2.2 * z[:, None]
            S3 = np.stack([sc * u * 0.965, sc * u * 1.5, sc * u * 0.965], 1)
            S3 = np.maximum(S3, 1e-05)
            bulk(o, loc, rot, S3)
            set_curve(o, 'hide_render', (sc < 0.002).astype(np.float32), step=True)
    return g

def grain(n, cols, fn, size=(0.02, 0.05), seed=5, em=0, flat=1.0):
    """n small cubes; fn(R)->function(T array)->(loc Nx3, scale N)"""
    R = random.Random(seed)
    ms = [cubemesh(WM(c, em)) if em else cubemesh(M(c)) for c in cols]
    T = np.array(FS) / 30
    for i in range(n):
        o = bpy.data.objects.new('g', R.choice(ms))
        C.objects.link(o)
        loc, sc = fn(R)(T)
        s = R.uniform(*size)
        sp = np.array([R.uniform(-5, 5) for _ in range(3)])
        sc = np.maximum(np.broadcast_to(sc, T.shape) * s, 1e-05)
        bulk(o, loc, sp * (T - T[0])[:, None] + sp, np.stack([sc, sc * flat, sc], 1))
        o.visible_shadow = s > 0.03

def dup(p, loc, rotz, sc=1.0):
    """a dancing copy of a person (same movement, shared shapes)"""
    m = {}
    top = empty(loc)
    top.rotation_euler.z = rotz
    top.scale = (sc,) * 3

    def walk(o, pa):
        c = o.copy()
        C.objects.link(c)
        c.parent = pa
        m[o] = c
        for ch in o.children:
            walk(ch, c)
        return c
    walk(p.r, top)
    return top

def sun(rot, st, col, ang=3):
    l = bpy.data.lights.new('s', 'SUN')
    l.energy = st
    l.color = col
    l.angle = rad(ang)
    q = bpy.data.objects.new('s', l)
    C.objects.link(q)
    q.rotation_euler = [rad(x) for x in rot]
    return q

def ground(x0, x1, y0, y1, u, cols, z=0, jit=0.012, path=None):
    for i in range(int(x0 / u), int(x1 / u) + 1):
        for j in range(int(y0 / u), int(y1 / u) + 1):
            c = path((i * u, j * u)) if path else None
            h = jit * random.random()
            box((i * u, j * u, z + h / 2 - 0.05), (u * 0.985, u * 0.985, 0.1 + h), M(c or random.choice(cols)), 0.004)

HC = [(0.8, 0.3, 0.16), (0.1, 0.38, 0.45), (0.88, 0.56, 0.2), (0.62, 0.12, 0.26), (0.3, 0.22, 0.55), (0.85, 0.7, 0.48), (0.14, 0.42, 0.3)]

LIT = emis('lit', (1, 0.62, 0.22), 3.2)

LIT2 = emis('lit2', (1, 0.8, 0.5), 7)

def house(x, y, w, d, h, col=None, face=-1, parent=None, lit=1, axis='y', seed=None):
    """small block house; front looks to face*axis"""
    R = random.Random(seed or x * 7 + y * 13 + h)
    e = empty((x, y, 0), parent)
    e.rotation_euler.z = {('y', -1): 0, ('y', 1): math.pi, ('x', 1): math.pi / 2, ('x', -1): -math.pi / 2}[axis, face]
    c = col or R.choice(HC)
    dk = [v * 0.6 for v in c]
    tr = [min(1, v * 1.25 + 0.08) for v in c]
    f = -d / 2
    box((0, 0, h / 2), (w, d, h), M(c), 0.012, e)
    box((0, 0, h + 0.03), (w + 0.1, d + 0.1, 0.07), M(tr), 0.008, e)
    n = max(3, int(w / 0.16))
    for i in range(n):
        if i % 2 == 0:
            box((-w / 2 + (i + 0.5) * w / n, f, h + 0.11), (w / n * 0.92, 0.09, 0.1), M(tr), 0.006, e)
    box((0, f - 0.01, 0.02), (w + 0.06, 0.1, 0.1), M(dk), 0.006, e)
    box((0, f - 0.012, 0.3), (0.26, 0.05, 0.52), M(dk), 0.008, e)
    box((0, f - 0.03, 0.28), (0.19, 0.05, 0.46), M(R.choice(HC)), 0.006, e)
    box((0.055, f - 0.06, 0.28), (0.02, 0.02, 0.02), GOLDM, 0.002, e)
    fl = max(1, int((h - 0.55) / 0.55))
    for k in range(fl):
        z = 0.86 + k * 0.55
        if z + 0.2 > h:
            break
        for i in range(max(2, int(w / 0.42))):
            xx = (i + 0.5) / max(2, int(w / 0.42)) * w - w / 2
            box((xx, f - 0.008, z), (0.23, 0.04, 0.3), M(tr), 0.006, e)
            box((xx, f - 0.022, z), (0.17, 0.03, 0.24), LIT if lit and R.random() < 0.72 else M((0.05, 0.09, 0.16)), 0.003, e)
            box((xx, f - 0.04, z), (0.018, 0.02, 0.24), M(tr), 0.002, e)
            box((xx, f - 0.05, z - 0.17), (0.26, 0.09, 0.03), M(tr), 0.004, e)
            if R.random() < 0.35:
                [box((xx - 0.08 + 0.08 * a, f - 0.075, z - 0.11), (0.06, 0.05, 0.08), M(R.choice((PINK, ORG, YEL, GRN))), 0.004, e) for a in range(3)]
    if R.random() < 0.6:
        box((0, f - 0.16, 0.66), (w * 0.7, 0.3, 0.04), M(R.choice((PINK, TEAL, YEL, ORG))), 0.006, e, (rad(16), 0, 0))
    return e

def bulbs(a, b, n, sag, parent=None, s=0.035, cols=None, flags=False):
    a, b = (V(a), V(b))
    for i in range(n + 1):
        u = i / n
        p = a.lerp(b, u)
        p.z -= sag * 4 * u * (1 - u)
        c = (cols or [(1, 0.6, 0.2)])[i % len(cols or [1])]
        if flags:
            box(p - V((0, 0, 0.05)), (0.09, 0.012, 0.1), M(c), 0.002, parent, (0, rad(45), 0))
        else:
            box(p, (s, s, s), emis('b%d' % int(c[1] * 99 + c[2] * 999), c, 2.4) if 'b%d' % int(c[1] * 99 + c[2] * 999) not in bpy.data.materials else bpy.data.materials['b%d' % int(c[1] * 99 + c[2] * 999)], 0.004, parent)
        if i:
            q = (p + pp) / 2
            d = p - pp
            box(q, (d.length, 0.008, 0.008), M((0.05, 0.04, 0.05)), 0, parent, (0, -math.asin(max(-1, min(1, d.z / d.length))), math.atan2(d.y, d.x)))
        pp = p.copy()

def ferris(p, R_, n=12, spin=20, parent=None):
    """returns the turning wheel; cabins stay upright"""
    b = empty(p, parent)
    wh = empty((0, 0, R_ + 0.35), b)
    cb = []
    for y in (-0.16, 0.16):
        for i in range(n * 3):
            a = i / (n * 3) * TAU
            box((R_ * math.cos(a), y, R_ * math.sin(a)), (0.06, 0.05, R_ * TAU / (n * 3) * 1.04), M(CREAM), 0.004, wh, (0, -a, 0))
            if i % 2 or 1:
                box((R_ * math.cos(a), y * 1.35, R_ * math.sin(a)), (0.055, 0.03, 0.055), LIT2 if i % 2 else emis('fp', (1, 0.1, 0.35), 6) if 'fp' not in bpy.data.materials else bpy.data.materials['fp'], 0.004, wh)
        for i in range(n):
            a = i / n * TAU
            box((R_ / 2 * math.cos(a), y, R_ / 2 * math.sin(a)), (R_, 0.03, 0.035), M(PINK if i % 2 else YEL), 0.003, wh, (0, -a, 0))
        for k in (-1, 1):
            box((k * R_ * 0.3, y * 1.9, (R_ + 0.35) / 2), (0.08, 0.07, R_ + 0.55), M(TEAL), 0.006, b, (0, rad(k * math.degrees(math.atan(R_ * 0.3 * 2 / (R_ + 0.4))) * -1), 0))
    box((0, 0, 0), (0.22, 0.6, 0.22), GOLDM, 0.01, wh)
    for i in range(n):
        a = i / n * TAU
        c = empty((R_ * math.cos(a), 0, R_ * math.sin(a)), wh)
        col = (PINK, YEL, TEAL, ORG)[i % 4]
        box((0, 0, -0.2), (0.26, 0.24, 0.16), M(col), 0.01, c)
        box((0, 0, 0.03), (0.3, 0.28, 0.05), M(col), 0.01, c)
        [box((k * 0.11, 0, -0.08), (0.018, 0.018, 0.2), GOLDM, 0.002, c) for k in (-1, 1)]
        cb.append(c)
    kk(wh, lambda t: ((0, 0, R_ + 0.35), (0, spin * t, 0), None))
    for c in cb:
        l = c.location.copy()
        kk(c, lambda t, l=l: (l, (0, -spin * t, 0), None))
    return (b, wh, cb)

def tree(p, h=1.4, col=(0.12, 0.36, 0.08), parent=None, blossom=None):
    e = empty(p, parent)
    box((0, 0, h * 0.28), (0.14, 0.14, h * 0.56), M((0.26, 0.12, 0.05)), 0.006, e)
    for i in range(20):
        a = random.uniform(0, TAU)
        r = random.uniform(0, 0.36) * h
        z = h * random.uniform(0.55, 1.0)
        s = random.uniform(0.16, 0.3) * h
        box((r * math.cos(a), r * math.sin(a), z), (s, s, s), M(blossom if blossom and random.random() < 0.7 else [c * random.uniform(0.75, 1.25) for c in col] if i % 3 else col), 0.008, e)
    return e

def cloud(p, s=1, parent=None, col=(0.95, 0.93, 0.96), seed=1, n=13, glow=0):
    mt = bpy.data.materials.get('cg') or emis('cg', (0.9, 0.94, 1), 1.0) if glow else M(col, 0.9)
    R = random.Random(seed)
    e = empty(p, parent)
    for i in range(n):
        x = R.uniform(-1, 1)
        w = R.uniform(0.35, 0.6) * (1.15 - abs(x) * 0.6)
        box((x * s, R.uniform(-0.25, 0.25) * s, R.uniform(-0.05, 0.3) * s * (1.1 - abs(x))), (w * s, w * s * 0.8, w * s * 0.72), mt, 0.02 * s, e)
    return e

def stars(n, rmin=40, zmin=0.05, seed=3, s=0.1, parent=None):
    R = random.Random(seed)
    m = emis('star', (1, 0.93, 0.8), 5)
    v = []
    for i in range(n):
        a = R.uniform(0, TAU)
        z = R.uniform(zmin, 1)
        r = math.sqrt(max(0, 1 - z * z))
        q = R.uniform(0.4, 1.5) * s
        box((rmin * r * math.cos(a), rmin * r * math.sin(a), rmin * z), (q, q, q), m, 0, parent)

def blend(a, b, k):
    """mix two dance moves"""
    r = {}
    for q in set(a) | set(b):
        x, y = (a.get(q, DEFAULT.get(q, 0)), b.get(q, DEFAULT.get(q, 0)))
        r[q] = tuple((lerp(i, j, k) for i, j in zip(x, y))) if hasattr(x, '__len__') else lerp(x, y, k)
    return r

DEFAULT = dict(arm=(0, 0), el=(0, 0), out=(8, 8), head=(0, 0, 0), lean=0, sway=1.0, walk=0)

def wave_(t):
    return math.sin((t - PH) / BT * math.pi)

def move(name, t):
    """ready dance moves: give the result to pose(**move('bhangra',t)). arm = lift forward, el = elbow, out = away from the body (left,right)"""
    q = wave_(t)
    h = math.sin((t - PH) / BT * math.pi * 2)
    return dict(stand=dict(arm=(4, 4), el=(8, 8), out=(8, 8), sway=0.5), sway=dict(arm=(14, 14), el=(30, 30), out=(16 + 6 * q, 16 - 6 * q)), bhangra=dict(arm=(8, 8), el=(42, 42), out=(122 + 24 * q, 122 - 24 * q), sway=1.25), clap=dict(arm=(62, 62), el=(58 + 16 * h, 58 + 16 * h), out=(-4, -4)), twist=dict(arm=(40 + 30 * q, 40 - 30 * q), el=(70, 70), out=(18, 18)), wave=dict(arm=(10, 10), el=(20, 20 + 24 * h), out=(10, 138)), reach=dict(arm=(16, 16), el=(14, 14), out=(10, 74)), reach_left=dict(arm=(16, 16), el=(14, 14), out=(74, 10)), shy=dict(arm=(52, 52), el=(84, 84), out=(-2, -2), head=(10, 0, 0), sway=0.6), point=dict(arm=(12, 12), el=(26, 6), out=(26 + 8 * q, 146 + 8 * q)))[name]

def under(e):
    """e and everything fixed to it"""
    r = []
    q = [e]
    while q:
        o = q.pop()
        r.append(o)
        q += list(o.children)
    return r

def assemble(root, t0, t1, drop=0.35, pop=0.3, leave=None, skip=()):
    """the cubes of root land one after another, lowest first, between t0 and t1. leave=(a,b): they are there from the start and vanish, highest first, between a and b. Call it after everything is built and posed."""
    flush()
    bpy.context.view_layer.update()
    L_ = []
    for o in under(root):
        if o.type == 'MESH' and o.data.vertices and (o not in skip):
            c = o.matrix_world @ (sum((V(b) for b in o.bound_box), V()) / 8)
            L_.append((c.z, o.name, o))
    L_.sort(key=lambda q: q[:2])
    n = max(1, len(L_) - 1)
    for i, (_, _, o) in enumerate(L_):
        a = lerp(t0, t1, i / n)
        z = lerp(leave[0], leave[1], 1 - i / n) if leave else -9
        l = o.location.copy()
        s = o.scale.copy()
        k = [max(back(f / 30, a, a + pop), 1 - sm(f / 30, z, z + 0.18) if leave else 0) for f in FS]
        bulk(o, [(l.x, l.y, l.z + (drop * (1 - out(f / 30, a, a + pop * 0.7)) if f / 30 >= a else 0)) for f in FS], sca=[tuple((max(0.0001, v * q) for v in s)) for q in k])

def vis(o, fn):
    """show o only while fn(t) is true"""
    set_curve(o, 'hide_render', [0 if fn(f / 30) else 1 for f in FS], step=True)

def moon(p, r=3.2, u=0.36, col=(1, 0.9, 0.66), glow=1.05):
    e = empty(p)
    ms = [emis('moon%d' % i, [c * k for c in col], glow) for i, k in enumerate((1, 0.88, 0.74))]
    n = int(r / u) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            q = math.hypot(i, j) * u
            if q < r:
                w = noise.noise((i * 0.17 + 3, j * 0.17, 1)) + 0.5 * noise.noise((i * 0.4, j * 0.4, 5))
                box((i * u, -math.sqrt(r * r - q * q) * 0.35, j * u), (u * 0.99, u * 1.4, u * 0.99), ms[0 if w > -0.08 else 1 if w > -0.28 else 2], 0.02, e)
    return e

def confetti(R, wide=2.6, top=4.2, speed=0.55):
    """use with grain(): grain(120,[PINK,YEL],confetti,(.02,.04))"""
    x, y, z0, ph = (R.uniform(-wide, wide), R.uniform(-2.2, 2.6), R.uniform(0, top), R.uniform(0, 9))
    v = R.uniform(0.7, 1.3) * speed
    return lambda T: (np.stack([x + 0.14 * np.sin(T * 1.6 + ph), y + 0 * T, (z0 - v * T) % top], 1), 1.0)

def gpu():
    """use the best graphics card Blender can find; the processor if there is none"""
    pf = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            pf.compute_device_type = kind
        except TypeError:
            continue
        pf.get_devices()
        d = [x for x in pf.devices if x.type == kind]
        if d:
            for x in pf.devices:
                x.use = x.type == kind
            S.cycles.device = 'GPU'
            return kind
    S.cycles.device = 'CPU'
    return 'CPU'

def run(upd=lambda t: None, exposure=0.05, bounces=4):
    """draw the frames. upd(t) is called before each one: change faces, lamps and values there."""
    flush()
    S.frame_start = F0 - 2
    S.frame_end = F1 + 2
    S.render.engine = 'CYCLES'
    cy = S.cycles
    kind = gpu()
    cy.samples = SP
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.08
    cy.use_denoising = True
    for d in (('OPTIX',) if kind == 'OPTIX' else ()) + ('OPENIMAGEDENOISE',):
        try:
            cy.denoiser = d
            break
        except TypeError:
            pass
    cy.max_bounces = bounces
    cy.transparent_max_bounces = 16
    cy.diffuse_bounces = 1
    cy.glossy_bounces = max(2, bounces - 1)
    cy.transmission_bounces = 4
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 4
    r = S.render
    r.use_persistent_data = os.environ.get('PERSIST', '1') == '1'
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.45
    r.resolution_x = 1080
    r.resolution_y = 1920
    r.resolution_percentage = SC
    S.view_settings.view_transform = 'Standard'
    S.view_settings.look = 'None'
    S.view_settings.exposure = exposure
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 96
    fr = range(F0, F1) if FR == 'all' else range(F0, F1, int(FR[1:])) if FR[0] == 'e' else range(F0, F1) if '-' in FR else [int(x) for x in FR.split(',')]
    os.makedirs(OUT, exist_ok=True)
    print('READY', kind, len(bpy.data.objects), 'objects', flush=True)
    for f in fr:
        p = os.path.abspath(f'{OUT}/{f:04d}.jpg')
        if os.path.exists(p):
            continue
        t0 = time.time()
        S.frame_set(f)
        upd(f / 30)
        bpy.context.view_layer.update()
        r.filepath = p
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
