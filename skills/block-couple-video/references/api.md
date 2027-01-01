# block_kit.py in short

Times are seconds in the finished video. Lengths are metres: the couple is about 1.7 m tall, x is right, y goes away from the camera, z is up. People face the camera (towards -y). Colours are (red, green, blue), 0 to 1.

## Time
| Call | Does |
|---|---|
| `tempo(bpm, first_beat)` | sets the song's speed; `BT` = one beat, `BAR` = four beats, `PH` = first beat |
| `scene(a, b)` | this file draws second a to b. Call it before anything that moves |
| `sm(t,a,b)` `out(t,a,b)` `back(t,a,b)` | 0 to 1 between a and b: smooth, fast then slow, pop with overshoot |
| `hit(t)` | 1 on each beat, then falls |

## People
| Call | Does |
|---|---|
| `Her((x,y,z), yaw, outfit={})` `Him(...)` | make a person. Outfit keys: `HER_OUTFIT`, `HIM_OUTFIT`. `jacket=None` = plain kurta |
| `person.pose(time, BT, x=, yaw=, arm=, el=, out=, head=, lean=, sway=, walk=)` | one moment. `arm` = lift forward, `el` = elbow, `out` = away from the body, each (left, right) in degrees. `walk=1` = steps. Only her: `spin`, `wind` |
| `move(name, t)` | ready moves: stand, sway, bhangra, clap, twist, wave, reach, reach_left, shy, point |
| `blend(a, b, k)` | mix two moves, k from 0 to 1 |
| `pose_all([her, him], pose)` | writes `pose(t)` for every frame |
| `person.look(eyes, mouth, gaze, blush)` | eyes: open wide sad shy happy calm wink squeeze heart. mouth: smile grin laugh o a e sad small kiss. Call it inside `run(upd)` |
| `person.h[-1]`, `person.h[1]` | hands; make a thing a child of one to let them hold it |
| `dup(person, place, turn)` | a dancing copy, good for a crowd |

Build people before `pose_all`. For one still moment call `person.pose(...)` once.

## Words
`words('DIL', t0, t1, (main colour, second colour), y=.60, w=.84, cap=.03, em=.28)`: cubes fly together at t0 and burst at t1. `y` = height in the picture (-1 to 1), `w` = largest width, `cap` = largest letter size, `em` = glow. Call it after `cams()`.

## Worlds
| Call | Does |
|---|---|
| `box(place, size, material, edge, parent, turn)` | one cube; cubes with the same parent and material become one object |
| `M(colour)` `simple(...)` `emis(name, colour, strength)` `GOLDM` | plain, special, shining, gold material |
| `ground(x0,x1,y0,y1,size,[colours])` | tiles |
| `house` `tree` `cloud` `bulbs` `ferris` `moon` `stars` | ready parts |
| `flower(place, size, colour)` | small flower |
| `grain(n, [colours], confetti, (min,max), flat=.25)` | many small falling pieces |
| `sky([(height, colour), ...], light, look)` | sky from -1 (down) to 1 (up) |

## Movement and light
| Call | Does |
|---|---|
| `kk(thing, lambda t: (place, turn in degrees or None, size or None))` | move anything |
| `empty(place, parent)` | invisible handle to group things |
| `vis(thing, lambda t: True or False)` | show and hide |
| `assemble(thing, t0, t1)` | its cubes land one by one |
| `cams([(t, place, look-at), ...], lens=36, fstop=5.6)` | one smooth camera path with a tiny push on each beat |
| `light('AREA', place, power, colour, size, to=point)` | a lamp |
| `run(upd, exposure=.05)` | last line of the file; `upd(t)` runs before each frame |

Call `flush()` before you use `under(thing)` or move a group you just built with boxes.
