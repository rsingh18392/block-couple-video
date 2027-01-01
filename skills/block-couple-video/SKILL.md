---
name: block-couple-video
description: Makes vertical 9:16 music videos and lyric reels with a cute 3D block (voxel, Minecraft- or Roblox-like) couple that dances, changes expression and lives in block worlds, with lyric words that build from cubes on the beat. Everything is made in code with Blender, no AI pictures or video credits. Use when someone asks for a block couple, voxel couple, blocky characters, a Bollywood or love song reel in cube style, a 3D lyric video, or a grey-to-final "how it was made" version of one.
---

# Block couple video

You write one Python scene file per shot. `scripts/block_kit.py` has the people, faces, moves, words and worlds. `scripts/render.py` runs Blender and ffmpeg.

Paths below start at this skill's folder. Work in the user's own folder: copy an example there and write the output there. Never edit the kit for one video; add helpers in the scene file.

## Before you start
1. Run `python scripts/render.py check`. Blender (free, blender.org) and ffmpeg (free, ffmpeg.org) must be found. If one is missing, tell the user what to install and stop.
2. Ask the user for: the song file and the part to use (start second, 15 to 45 s), the words of that part, and who the two people are (outfit colours). Nothing else is needed.
3. The song: the user must be allowed to use it. For Instagram or YouTube the safest way is to post a silent file and add the song inside the app. Never download songs.

## Steps
1. **Beat.** `python scripts/render.py beats SONG.mp3 --start S --length L` gives `tempo(bpm, first_beat)`. If the dance feels double or half speed, halve or double it.
2. **Word times.** Get the second for each important word from the user, or from a speech tool if one is installed. Show the list and let the user correct it. Use 1 to 3 words on screen at a time, only the key words, and only letters A-Z, digits and ' - ! ? . , exist.
3. **Story plan.** Before any code, write one row per shot: seconds, place, what the couple does, what physically changes, how it leads into the next shot. Show it to the user. Make up your own couple, place and story. Do not copy another creator's characters or scenes.
4. **Scene file.** Copy `examples/dance.py` and change the seven numbered parts. All helpers are in `references/api.md`.
5. **Test.** `python scripts/render.py test SCENE.py 0,30,60,90` makes a sheet. Open it and look. Fix, repeat. Never start a full render of a scene you have not looked at.
6. **Full render.** `python scripts/render.py full SCENE.py`. It skips frames that exist, so it can be stopped and continued. To redo a part, delete those frames. Tell the user a time first: test one full-size frame and multiply.
7. **Video.** `python scripts/render.py video SCENE.py --song SONG.mp3 --start S` (leave out `--song` for a silent file). Several shots: join the mp4 files with ffmpeg.
8. **Look at the finished video** in a sheet of frames before you say it is done. You cannot hear it: ask the user to check the beat by ear.

## What makes it good
- The first frame already shows both faces, big, and the first word. No empty opening.
- Faces act, bodies dance. Change the expression every 1 to 2 seconds, and blink.
- Turn faces at most 45 degrees away from the camera, even when the two look at each other.
- Words land exactly when sung: `words()` starts a little early so the last cube arrives on time.
- The camera never stops. Use one smooth path, not cuts. For a loop, make the last row of `cams()` equal to the first.
- One big change on the strongest beat: the world appears, the colours flip, both jump.
- Keep the top 13% and bottom 20% of the picture free of words; the apps put buttons there. Words at `y=.60`, couple in the lower two thirds.
- Lamps: warm from the front left, cool from the right, two coloured lamps from behind. Bulbs turn white if they shine above about 2.5.
- Ferris wheel, moon, houses and lamp strings go behind the couple (y larger than 1.5).

## Show how it was made (grey, colour, light, world)
`examples/making_of.py` builds the couple from grey cubes, lets the colour climb up, switches the lamps on one by one and then raises the world. Run it with `--making`. To do this with another scene, copy the `upd(t)` function at its end: it only moves these values.

| Value | Meaning |
|---|---|
| `COLOR` | height in metres up to which things have colour; -1 = all grey, 999 = all coloured |
| `RING` | glow at the edge of the climbing colour, 0 to 2.4 |
| `WIRE` | 1 = draw the edges of the shapes |
| `SKY` | 0 = empty grey 3D view, 1 = the real sky |
| `SKYLEVEL` | how bright the sky looks |
| `AMBIENT` | soft light from everywhere; near 0 = dark room |
| `LAMPS` | 0 = bulbs and windows off, 1 = on |

`assemble(person.r, t0, t1)` drops a figure's cubes into place, lowest first.

## Honest limits
- The figures are stiff on purpose: no fingers, no lip sync. Do not promise realistic movement.
- A graphics card is close to necessary for full-size video. On a processor only, use `--samples 10` and short clips.
- Tested with Blender 4.1 on Windows with an NVIDIA card. Other versions and systems should work but have not been tested: if something fails, read the error and fix the kit.
