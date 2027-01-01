"""
40.5 seconds: the finished dance, then the same scene as grey shapes, with colour, with light, with its world. It loops.
  python scripts/render.py test examples/making_of.py 0,190,300,375,450,605,735,830,915,1140 --making
Needs --making, otherwise the grey stages are left out.
The times follow one voiceover. Change GONE ... HOW and the word times to fit yours.
"""
import os
exec(open(os.environ['BLOCK_KIT'], encoding='utf8').read())
tempo(60 / (40.5 / 80))          # 80 beats in 40.5 seconds
END = 40.5
scene(0, END)
random.seed(11)
GONE, SHAPE, COLOUR, LIGHT, WORLD, PARTY, HOW = 7.4, 8.9, 13.6, 17.4, 21.1, 25.36, 33.3   # when each part starts

# ---- people
her, him = Her((.43, 0, 0), -14), Him((-.43, 0, 0), 14)
HX, MX = .48, -.48


def still(t):
    """1 while the figures stand still to be built"""
    return sm(t, 7.0, 7.3) - sm(t, 16.3, 16.7)


def dance(t, a, b, c):
    """three moves that change every two bars"""
    k = (t / (2 * BAR)) % 3
    i = int(k)
    return blend(move((a, b, c)[i - 1], t), move((a, b, c)[i], t), sm(k - i, 0, .10))


def pose(t):
    s = still(t)
    T = dict(arm=(0, 0), el=(0, 0), out=(34, 34), sway=0)
    meet = sm(t, 16.5, 16.9) - sm(t, 17.5, 18.2)
    a, b = dance(t, 'bhangra', 'clap', 'bhangra'), dance(t, 'clap', 'bhangra', 'point')
    calm = sm(t, 16.4, 16.7) - sm(t, 25.2, 25.5)
    a, b = blend(a, move('sway', t), calm), blend(b, move('sway', t), calm)
    wow = sm(t, 21.4, 21.8) - sm(t, 24.6, 25.0)                       # they look round at the new world
    a, b = blend(a, move('wave', t), wow), blend(b, move('reach_left', t), wow)
    end = sm(t, HOW, HOW + .4) - sm(t, 36.9, 37.3)                    # he points up at the words, she claps
    a, b = blend(a, move('point', t), end), blend(b, move('clap', t), end)
    lp = sm(t, 39.5, 40.3)                                           # last moment: the same dance as the first frame, so the reel loops
    a, b = blend(a, dance(t - END, 'bhangra', 'clap', 'bhangra'), lp), blend(b, dance(t - END, 'clap', 'bhangra', 'point'), lp)
    a, b = blend(blend(a, T, s), move('shy', t), meet), blend(blend(b, T, s), move('reach', t), meet)
    spin = 360 * sm(t, 27.3, 28.3)
    jump = .16 * abs(math.sin(t / BT * math.pi)) * (sm(t, 25.36, 25.5) - sm(t, 28.2, 28.5)) + .22 * math.sin(math.pi * max(0, min(1, (t - 36.1) / .5)))
    her.pose(t + BT / 2, BT, x=V((HX, 0, 0)), yaw=lerp(-14, -40, meet), spin=-spin, wind=math.sin(math.pi * max(0, min(1, (t - 27.3) / 1.3))), **b)
    him.pose(t + BT / 2, BT, x=V((MX, 0, 0)), yaw=lerp(14, 40, meet), **a)
    her.r.location.z += jump
    him.r.location.z += jump


pose_all([her, him], pose)
# put both in the building pose for a moment, so the cubes know their order
pose(12)
for p, d in ((him, 0), (her, .18)):
    assemble(p.r, SHAPE + .25 + d, 12.0 + d, drop=.5, leave=(GONE, GONE + .6), skip=(p.face,))
    s0 = p.face.scale.copy()
    bulk(p.face, sca=[tuple(max(1e-4, v * max(1 - sm(f / 30, 7.2, 7.4), back(f / 30, 16.0 + d, 16.3 + d))) for v in s0) for f in FS])


# ---- the world. Every part is there at the start, sinks at GONE and comes back at its own time
def part(e, t0, pop=.45):
    flush()
    s = [max(1 - sm(f / 30, GONE, GONE + .4), back(f / 30, t0, t0 + pop)) for f in FS]
    bulk(e, sca=[(max(1e-4, q),) * 3 for q in s])
    return e


def block(t0, build):
    e = empty()
    build(e)
    return part(e, t0)


def tiles(e, x0, x1, y0, y1, hole=None):
    u = .36
    for i in range(round(x0 / u), round(x1 / u) + 1):
        for j in range(round(y0 / u), round(y1 / u) + 1):
            if hole and abs(i) <= hole and abs(j) <= hole:
                continue
            edge = max(abs(i), abs(j))
            c = (.93, .44, .05) if edge == 4 else (.50, .035, .20) if (i + j) % 2 else (.86, .66, .48)
            h = .01 * random.random()
            box((i * u, j * u, h / 2 - .05), (u * .985, u * .985, .1 + h), M(c), .006, e)


floor = empty()
tiles(floor, -1.44, 1.44, -1.44, 1.44)
flush()
sq = [max(1 - sm(f / 30, GONE, GONE + .3), back(f / 30, SHAPE - .2, SHAPE + .2)) for f in FS]
bulk(floor, sca=[(max(1e-4, q), max(1e-4, q), 1) for q in sq])
block(WORLD, lambda e: tiles(e, -7.2, 7.2, -3.6, 13, 4))
R = random.Random(4)
for i, (x, y, h) in enumerate(((-3.3, 2.6, 2.3), (3.3, 2.6, 2.6), (-3.8, 4.6, 3.1), (3.9, 4.6, 2.5), (-4.2, 6.8, 2.6), (4.2, 6.9, 3.4), (-4.8, 9.2, 3.6), (4.9, 9.3, 2.9))):
    e = house(x, y, 1.7, 1.5, h, HC[(i * 3 + 1) % 7], 1 if x < 0 else -1, None, 1, 'x', i + 31)
    part(e, 22.35 + .11 * i)
wheel, _, _ = ferris((-1.7, 11.5, 0), 2.9, 12, 480 / END)
part(wheel, 23.2, .7)
part(moon((2.6, 15, 6.0), 1.9, .30, glow=.80), 24.1, .6)
block(24.1, lambda e: stars(150, 60, .12, s=.16, parent=e))
for i, (x, y) in enumerate(((-1.95, 1.9), (1.95, 2.0), (-2.2, 4.0), (2.3, 4.1))):
    part(tree((x, y, 0), 1.35 + .2 * (i % 2), (.10, .33, .10), None, (.95, .26, .42)), 22.9 + .12 * i)
for i in range(6):   # strings of lamps; the two nearest come on in the light part
    y = 1.5 + i * 1.5
    e = empty()
    bulbs((-3.4, y, 3.0 + .12 * i), (3.4, y + .2, 3.05 + .12 * i), 20, .55, e, .065, [(1, .55, .16), (1, .16, .38), (1, .80, .40)])
    part(e, 19.85 + .1 * i if i < 2 else 22.4 + .1 * i, .3)
paper = [PINK, YEL, (.10, .62, .58), WHITE, ORG]
confetti_ = grain(110, paper, confetti, (.022, .045), flat=.25)
for o in [o for o in C.objects if o.name.startswith('g') and o.type == 'MESH']:
    vis(o, lambda t: t < GONE - .2 or t > PARTY - .1)
# thin ground lines, like the empty 3D view
LN_ = emis('line', (.17, .17, .18), 1.)
grid = empty()
for i in range(-14, 15):
    w = .008 if i % 5 else .018
    box((i * .5, 0, -.115), (w, 14, .002), M((.20, .20, .21)), 0, grid)
    box((0, i * .5, -.115), (14, w, .002), M((.20, .20, .21)), 0, grid)
flush()
for o in under(grid):
    if o.type == 'MESH':
        vis(o, lambda t: GONE + .2 < t < LIGHT)

# ---- camera: one move from first to last frame, and the last frame is the first
cams([(-.5, (.24, -3.45, 1.30), (0, 0, 1.46)), (0, (.20, -3.5, 1.30), (0, 0, 1.48)), (2.4, (-.60, -4.3, 1.25), (0, 0, 1.52)), (4.7, (.55, -4.7, 1.35), (0, 0, 1.56)), (7.0, (-.35, -4.9, 1.5), (0, 0, 1.52)),
      (8.9, (-1.5, -3.9, 1.75), (0, 0, .98)), (10.8, (-.1, -4.0, 1.40), (0, 0, 1.12)), (12.6, (1.3, -4.2, 1.25), (0, 0, 1.38)), (14.6, (.7, -4.3, 1.20), (0, 0, 1.42)), (16.4, (0, -3.5, 1.35), (0, 0, 1.48)),
      (18.2, (-.5, -3.9, 1.20), (0, 0, 1.50)), (20.6, (.5, -4.6, 1.10), (0, 0, 1.55)), (22.4, (.5, -6.2, 1.45), (0, 0, 1.95)), (24.9, (-.2, -6.0, 1.3), (0, 0, 1.95)), (26.6, (-.9, -4.8, 1.0), (0, 0, 1.58)), (28.4, (.6, -4.9, 1.15), (0, 0, 1.62)),
      (30.4, (1.1, -4.9, 1.35), (0, 0, 1.68)), (32.8, (-.3, -5.1, 1.3), (0, 0, 1.68)), (35.2, (-.7, -4.7, 1.2), (0, 0, 1.64)), (37.6, (.5, -4.8, 1.2), (0, 0, 1.62)), (END, (.20, -3.5, 1.30), (0, 0, 1.48)), (END + .5, (.24, -3.45, 1.30), (0, 0, 1.46))], lens=36, fstop=5.6, shake=.008, punch=.016)

# handheld shake ends exactly where it began, for the loop
_sh = lambda t: V((noise.noise((t * 1.3, 0, 3)), noise.noise((0, t * 1.4, 7)), noise.noise((5, 0, t * 1.6)))) * .008
for _i, _f in enumerate(FS):
    _t = _f / 30
    _w = sm(_t, 39.55, END)
    if _w > 0:
        _d = (_sh(_t - END) - _sh(_t)) * _w
        CP[_i] = CP[_i] + _d
        _q = (spl(_CAM, _t, 2) + (_sh(_t) + _d) * .4 - CP[_i]).to_track_quat('-Z', 'Y')
        CQ[_i] = _q if _q.dot(CQ[_i]) > 0 else -_q
bulk(cam, CP, quat=[tuple(q) for q in CQ])

# ---- words, built from the same cubes
W1, PK, GD, AQ = (.95, .93, .88), (.95, .06, .26), (1, .62, .08), (.10, .75, .72)
words('HOW IS', -1, 4.4, (W1, (.85, .80, .72)), y=.60, w=.58, cap=.022, em=.28, seed=3)
words('THIS MADE?', -1, 4.45, (GD, (1, .72, .20)), y=.43, w=.86, cap=.024, em=.28, seed=4)
words('HOW IS', 39.85, END + 3, (W1, (.85, .80, .72)), y=.60, w=.58, cap=.022, em=.28, seed=3)
words('THIS MADE?', 39.85, END + 3, (GD, (1, .72, .20)), y=.43, w=.86, cap=.024, em=.28, seed=4)
words('JUST', 5.76, 7.9, (W1, (.85, .80, .72)), y=.62, w=.50, cap=.022, em=.28, seed=13)
words('CUBES', 6.10, 7.95, (PK, (1, .22, .40)), y=.43, w=.74, cap=.028, em=.28, seed=14)
words('SHAPE', 9.12, 12.9, ((.62, .62, .63), (.50, .50, .52)), y=.60, cap=.030, seed=5)
words('COLOR', 13.79, 16.9, (PK, GD, AQ), y=.60, cap=.030, em=.2, seed=6)
words('LIGHT', 19.49, 21.1, ((1, .82, .48), (1, .70, .30)), y=.60, cap=.030, em=.55, seed=7)
words('WORLD', 21.79, 24.9, (AQ, W1), y=.62, cap=.030, em=.25, seed=8)
words('DANCE!', 25.36, 28.3, (GD, PK, W1), y=.60, cap=.028, em=.2, seed=9)
words('3D', 36.14, 39.45, (PK, GD), y=.53, w=.44, cap=.045, em=.28, seed=10)

# ---- lamps
sky([(-1, (.03, .012, .05)), (0, (.62, .16, .24)), (.10, (.38, .07, .26)), (.35, (.10, .03, .20)), (1, (.02, .012, .09))], 1., 1.)
KEY = light('AREA', (-2.0, -3.0, 3.4), 170, (1, .80, .58), 1.2, to=(0, 0, .9))
FILL = light('AREA', (2.6, -2.4, 1.6), 46, (.55, .66, 1), 1.6, to=(0, 0, .9))
RIM = light('AREA', (1.7, 1.9, 2.8), 120, (1, .36, .60), .8, to=(0, 0, 1.1))
RIM2 = light('AREA', (-1.9, 1.6, 2.2), 80, (.45, .72, 1), .8, to=(0, 0, 1.1))
BACK = light('AREA', (0, 3.5, 6), 420, (1, .55, .40), 3, to=(0, 8, 0))
TOP = [(KEY, 170, 18.67), (RIM, 120, 19.11), (FILL, 46, 19.49), (RIM2, 80, 19.49), (BACK, 420, 21.8)]
for l, _, _ in TOP:
    l.visible_glossy = False


def upd(t):
    code = sm(t, 29.3, 29.9) - sm(t, 31.5, 32.1)                      # while the voice talks about code: the same dance, grey again, top to bottom and back
    setv('COLOR', lerp(7, -.6, (t - 6.95) / .5) if 6.95 < t < 7.45 else -.6 if 7.45 <= t < 13.6 else lerp(-.5, 1.0, sm(t, 13.6, 15.0)) + 1.1 * sm(t, 15.2, 15.9) if 13.6 <= t < 16 else lerp(12, -.6, code) if code > 0 else 999)
    setv('RING', .5 + 1.9 * sm(t, 14.3, 14.6) if 13.5 < t < 16 else .9 if 0 < code < 1 else 0)
    setv('WIRE', 1 if 6.9 < t < 16.3 or code > 0 else 0)
    dark = sm(t, LIGHT, LIGHT + .3)
    setv('SKY', 1 - sm(t, 7.0, 7.45) + dark)
    setv('SKYLEVEL', lerp(1, .22, sm(t, 7.0, 7.45)) + .78 * sm(t, 21.4, 22.2))
    setv('AMBIENT', lerp(lerp(.36, .62, sm(t, 7.0, 7.45)), .02, dark) + .34 * sm(t, 21.4, 22.2))
    setv('LAMPS', 1 if t < 7.4 else sm(t, 19.88, 19.96) * (.5 if 19.97 < t < 20.05 else 1))
    for l, e, on in TOP:
        k = 1 if t < 7.0 else lerp(1, .30 if l in (KEY, FILL) else .12, sm(t, 7.0, 7.45)) * (1 - dark) if t < on else 1 + 1.2 * math.exp(-9 * (t - on))
        l.data.energy = e * k
    plan = [(0, 'open', 'smile'), (.9, 'happy', 'laugh'), (2.5, 'open', 'grin'), (4.1, 'wink', 'grin'), (4.9, 'open', 'o'), (6.1, 'happy', 'laugh'), (16.0, 'calm', 'small'), (16.35, 'wide', 'o'), (16.75, 'shy', 'smile'), (17.4, 'wide', 'o'), (17.62, 'calm', 'small'), (18.67, 'wide', 'o'), (19.2, 'open', 'smile'), (19.93, 'happy', 'laugh'),
            (21.3, 'wide', 'a'), (23.0, 'open', 'grin'), (24.2, 'wide', 'o'), (25.36, 'happy', 'laugh'), (27.3, 'wink', 'grin'), (28.3, 'open', 'grin'), (30.0, 'wide', 'o'), (31.0, 'open', 'smile'), (32.3, 'happy', 'laugh'), (33.5, 'open', 'smile'), (34.6, 'open', 'grin'), (36.14, 'happy', 'laugh'), (37.3, 'sad', 'sad'), (38.5, 'shy', 'smile'), (39.3, 'open', 'smile')]
    f = [q for q in plan if q[0] <= t][-1][1:]
    if f[0] == 'open' and t > 1 and (t + .6) % 2.9 < .10:
        f = ('calm', f[1])
    look = 16.4 < t < 17.5
    her.look(*f, -1 if look else 0, 2 if 16.75 < t < 17.4 else 1)
    him.look(*(('heart', 'a') if 16.75 < t < 17.4 or 27.4 < t < 28.3 else f), 1 if look else 0)


run(upd, exposure=.08)
