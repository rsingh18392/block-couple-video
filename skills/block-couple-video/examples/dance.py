"""
Start here: 8 seconds of the couple dancing under a moon. Copy this file, change the words, outfits, place and moves.
  python scripts/render.py test examples/dance.py 0,45,90,135,180,225
  python scripts/render.py full examples/dance.py
  python scripts/render.py video examples/dance.py --song your-song.mp3 --start 42
"""
import os
exec(open(os.environ['BLOCK_KIT'], encoding='utf8').read())

# ---- 1. the song: take these two numbers from  render.py beats
tempo(118, first_beat=0.0)
scene(0, 8)

# ---- 2. the people (change any colour; see HER_OUTFIT and HIM_OUTFIT in block_kit.py)
her = Her((.48, 0, 0), -14, outfit=dict(skirt=(.05, .30, .62), skirt_light=(.10, .42, .78), trim=(.95, .55, .08), scarf=(.85, .10, .20), scarf_light=(.95, .20, .30)))
him = Him((-.48, 0, 0), 14, outfit=dict(kurta=(.84, .80, .70), kurta_light=(.92, .88, .78), jacket=(.60, .06, .08)))


def pose(t):
    k = sm(t, 4 * BT, 5 * BT)                       # after 4 beats, change the move
    him.pose(t - PH + BT / 2, BT, x=V((-.48, 0, 0)), yaw=14, **blend(move('sway', t), move('bhangra', t), k))
    her.pose(t - PH + BT / 2, BT, x=V((.48, 0, 0)), yaw=-14, spin=-360 * sm(t, 8 * BT, 10 * BT), **blend(move('sway', t), move('clap', t), k))


pose_all([her, him], pose)

# ---- 3. the place
ground(-7, 7, -3, 12, .4, [(.10, .30, .34), (.13, .36, .38), (.08, .25, .30)])
for i, (x, y, h) in enumerate(((-3.2, 3, 2.4), (3.3, 3, 2.8), (-3.9, 5.5, 3.2), (4, 5.5, 2.5))):
    house(x, y, 1.7, 1.5, h, None, 1 if x < 0 else -1, None, 1, 'x', i + 5)
for i in range(4):
    bulbs((-3.3, 1.6 + i * 1.5, 3), (3.3, 1.8 + i * 1.5, 3.1), 20, .5, None, .06, [(1, .55, .16), (1, .8, .4)])
moon((.2, 15, 5.2), 2.4, .32, glow=.85)
stars(120, 60, .12, s=.16)
tree((-2, 2, 0), 1.4, blossom=(.95, .30, .45))
tree((2.1, 2.2, 0), 1.5, blossom=(.95, .30, .45))
grain(70, [PINK, YEL, WHITE], confetti, (.02, .04), flat=.25)

# ---- 4. the camera: (second, position, point it looks at)
cams([(0, (.3, -4.0, 1.3), (0, 0, 1.5)), (3, (-.8, -4.8, 1.2), (0, 0, 1.6)), (6, (.6, -4.6, 1.1), (0, 0, 1.6)), (8, (.3, -4.0, 1.3), (0, 0, 1.5))], lens=36, fstop=5.6, shake=.008)

# ---- 5. the words: text, when it is sung, when it breaks apart, colours
words('HELLO', -1, 7 * BT, (WHITE, (1, .72, .25)), y=.60, w=.74, em=.28)
words('MOON', 8 * BT, 14 * BT, ((1, .70, .20), WHITE), y=.60, w=.74, em=.28)

# ---- 6. the light
sky([(-1, (.01, .02, .05)), (0, (.10, .22, .46)), (.15, (.05, .09, .32)), (1, (.01, .015, .08))], .40)
for l in (light('AREA', (-2, -3, 3.4), 170, (1, .80, .58), 1.2, to=(0, 0, .9)), light('AREA', (2.6, -2.4, 1.6), 46, (.55, .66, 1), 1.6, to=(0, 0, .9)),
          light('AREA', (1.7, 1.9, 2.8), 110, (.50, .70, 1), .8, to=(0, 0, 1.1)), light('AREA', (-1.9, 1.6, 2.2), 70, (1, .50, .45), .8, to=(0, 0, 1.1)), light('AREA', (0, 3.5, 6), 350, (.5, .6, 1), 3, to=(0, 8, 0))):
    l.visible_glossy = False


# ---- 7. the faces: eyes, mouth, where they look (-1 left, 0, 1 right)
def faces(t):
    eyes, mouth = ('open', 'smile') if t < 4 * BT else ('happy', 'laugh') if t < 10 * BT else ('open', 'grin')
    if t > 1 and (t + .6) % 2.9 < .10 and eyes == 'open':
        eyes = 'calm'                                # a blink
    her.look(eyes, mouth, 0)
    him.look('heart' if 8 * BT < t < 10 * BT else eyes, mouth, 1)


run(faces)
