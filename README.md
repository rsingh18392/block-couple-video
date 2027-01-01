# Block Couple Video: a free Claude skill

Give Claude a song. Get a 3D block couple that dances to it, with the lyrics built from cubes.

Everything is made in code with Blender. No AI pictures, no video credits, no add-ons.

![grey, colour, light, world](preview.jpg)

## What you need
- [Claude Code](https://claude.com/claude-code)
- [Blender](https://www.blender.org/download/) (free). Tested with 4.1
- [ffmpeg](https://ffmpeg.org/download.html) (free)
- Python 3
- A graphics card is strongly advised. On an RTX 4060 laptop one full-size frame takes about 1 to 2 seconds

## Install
1. Press the green **Code** button, then **Download ZIP**, and unpack it.
2. Copy the folder `skills/block-couple-video` into `.claude/skills/` inside your project folder (or into `.claude/skills/` in your home folder to have it everywhere).
3. Start Claude Code in your project and write:

> Use the block couple skill. My song is song.mp3, from second 42 to 57. She wears blue, he wears white.

Claude checks Blender, finds the beat, asks you for the words, shows you test pictures and then draws the video.

## Try it without Claude
```
cd skills/block-couple-video
python scripts/render.py check
python scripts/render.py test examples/dance.py 0,60,120,180
python scripts/render.py full examples/dance.py
python scripts/render.py video examples/dance.py
```

The video that builds the couple from grey shapes:
```
python scripts/render.py full examples/making_of.py --making
python scripts/render.py video examples/making_of.py
```

## Good to know
- Songs belong to their makers. Post a silent video and add the song inside Instagram or YouTube.
- Change the outfits, places and story. Your own idea will do better than a copy of this one.
- Only tested on Windows with an NVIDIA card so far. If it fails on your computer, open an issue with the error text.
- This project is not connected to Anthropic, Minecraft or Roblox.

Made by [@rahuldesign.ai](https://www.instagram.com/rahuldesign.ai). MIT licence: free to use, change and share.
