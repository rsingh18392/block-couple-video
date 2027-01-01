#!/usr/bin/env python3
"""
render.py - small helper around Blender and ffmpeg. Works on Windows, Mac and Linux. No Python packages needed.

  python render.py check                                   is Blender / ffmpeg / a graphics card found?
  python render.py beats SONG.mp3 [--start 42 --length 30] speed of the song and time of the first beat
  python render.py test  SCENE.py 0,30,60 [--making]       a few small frames on one sheet (look at it!)
  python render.py full  SCENE.py [--making]               every frame, full size; run again to continue
  python render.py video SCENE.py [--song SONG.mp3 --start 42] [--mark @yourname]   frames -> mp4

Output goes to ./out/<scene name>/. Set the BLENDER environment variable if Blender is not found.
"""
import argparse, glob, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, 'block_kit.py')


def blender():
    places = [os.environ.get('BLENDER'), shutil.which('blender'), '/Applications/Blender.app/Contents/MacOS/Blender']
    places += sorted(glob.glob('C:/Program Files/Blender Foundation/Blender*/blender.exe'), reverse=True)
    for p in places:
        if p and os.path.exists(p):
            return p
    sys.exit('Blender was not found. Install it free from blender.org, or set BLENDER to its full path.')


def ffmpeg():
    p = shutil.which('ffmpeg')
    return p or sys.exit('ffmpeg was not found. Install it free from ffmpeg.org and make sure it is on your PATH.')


def draw(scene, scale, samples, out, frames, making, limit):
    """run one Blender, print only what matters, return the number of frames drawn"""
    if not os.path.exists(scene):
        sys.exit('No such scene file: ' + scene)
    env = dict(os.environ, BLOCK_KIT=KIT, MAKING='1' if making else '0', PYTHONDONTWRITEBYTECODE='1')
    cmd = [blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', scene, '--', str(scale), str(samples), out, frames]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', env=env)
    n, secs, tail = 0, 0., []
    try:
        for line in p.stdout:
            if line.startswith('FRAME'):
                n += 1
                secs += float(line.split()[2])
                if n % 30 == 0:
                    print(f'{n} frames, {secs / n:.1f} s each', flush=True)
            elif line.startswith('READY'):
                print(line.strip(), flush=True)
            elif line.strip():
                tail = (tail + [line.rstrip()])[-15:]
        p.wait(limit)
    except KeyboardInterrupt:
        p.kill()
        raise
    if p.returncode:
        print('\n'.join(tail))
        sys.exit('Blender stopped with an error (see above).')
    return n


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=['check', 'beats', 'test', 'full', 'video'])
    a.add_argument('file', nargs='?')
    a.add_argument('frames', nargs='?', default='0,15,30,45')
    a.add_argument('--making', action='store_true', help='switch on the grey / colour / light stages')
    a.add_argument('--song')
    a.add_argument('--start', type=float, default=0.)
    a.add_argument('--length', type=float, default=30.)
    a.add_argument('--mark', default='')
    a.add_argument('--samples', type=int, default=18)
    a.add_argument('--scale', type=int, default=40, help='size of test frames in percent')
    o = a.parse_args()
    if o.what == 'check':
        b = blender()
        v = subprocess.run([b, '--version'], capture_output=True, text=True, errors='replace').stdout
        print('Blender:', next((l for l in v.split('\n') if l.startswith('Blender')), '?'), '|', b)
        print('ffmpeg: ', ffmpeg())
        r = subprocess.run([b, '-b', '--factory-startup', '--python-expr', f'exec(open({KIT!r},encoding="utf8").read());print("CARD",gpu())'], capture_output=True, text=True, errors='replace')
        print('Draws on:', next((l[5:] for l in r.stdout.split('\n') if l.startswith('CARD')), 'unknown: ' + r.stderr[-400:]))
        return
    if not o.file:
        sys.exit('Which file? See: python render.py --help')
    if o.what == 'beats':
        ffmpeg()
        r = subprocess.run([blender(), '-b', '--factory-startup', '-P', os.path.join(HERE, 'beats.py'), '--', os.path.abspath(o.file), str(o.start), str(o.length)], capture_output=True, text=True, errors='replace')
        print('\n'.join(l for l in r.stdout.split('\n') if l.startswith('BEATS')) or r.stdout[-800:] + r.stderr[-800:])
        return
    scene = os.path.abspath(o.file)
    out = os.path.join(os.getcwd(), 'out', os.path.splitext(os.path.basename(scene))[0])
    if o.what == 'test':
        t = os.path.join(out, 'test')
        shutil.rmtree(t, ignore_errors=True)
        draw(scene, o.scale, 10, t, o.frames, o.making, 600)
        f = sorted(glob.glob(os.path.join(t, '*.jpg')))
        cols = min(6, len(f))
        lst = os.path.join(t, 'list.txt')
        with open(lst, 'w', encoding='utf8') as h:
            h.writelines(f"file '{os.path.basename(x)}'\n" for x in f)
        sheet = os.path.join(out, 'sheet.jpg')
        subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', f'scale=300:-1,tile={cols}x{-(-len(f) // cols)}:padding=4', '-frames:v', '1', '-update', '1', sheet], check=True)
        print('Look at:', sheet, '| frames', ', '.join(os.path.basename(x)[:-4] for x in f))
    elif o.what == 'full':
        n = draw(scene, 100, o.samples, os.path.join(out, 'frames'), 'all', o.making, None)
        print(n, 'new frames in', os.path.join(out, 'frames'))
    else:
        f = sorted(int(os.path.basename(x)[:-4]) for x in glob.glob(os.path.join(out, 'frames', '*.jpg')))
        if not f or f != list(range(f[0], f[-1] + 1)):
            sys.exit('Frames are missing. Run "full" first.')
        # soft glow on bright parts, darker corners, a little more colour
        fx = ('[0:v]format=gbrp,split[a][b];[b]scale=270:-1,curves=all=\'0/0 0.72/0 1/0.75\',gblur=sigma=7,scale=1080:1920:flags=bilinear,format=gbrp[g];'
              '[a][g]blend=all_mode=screen:all_opacity=0.45,vignette=PI/7,eq=saturation=1.06:contrast=1.03')
        if o.mark:
            fx += f",drawtext=text='{o.mark}':font=Arial:fontsize=34:fontcolor=white@0.6:shadowcolor=black@0.4:shadowx=1:shadowy=2:x=48:y=1440"
        cmd = [ffmpeg(), '-v', 'error', '-y', '-framerate', '30', '-start_number', str(f[0]), '-i', os.path.join(out, 'frames', '%04d.jpg')]
        if o.song:
            cmd += ['-ss', str(o.start), '-i', o.song]
        cmd += ['-filter_complex', fx + ',format=yuv420p[v]', '-map', '[v]'] + (['-map', '1:a', '-c:a', 'aac', '-b:a', '192k'] if o.song else [])
        dest = out + '.mp4'
        subprocess.run(cmd + ['-t', str(len(f) / 30), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-movflags', '+faststart', dest], check=True)
        print('Finished:', dest)


if __name__ == '__main__':
    main()
