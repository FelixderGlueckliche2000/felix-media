import subprocess, sys, os, glob, shutil
from PIL import Image, ImageDraw, ImageFont

BASE, OUT = sys.argv[1], sys.argv[2]
FT = '/home/claude/fonts/Bebas.ttf'
W, H = 1080, 1920
BAR_Y, BAR_H = 576, 192
OFF = 2.0
HOOK_END = 6.7 - OFF
BLK = (16, 8, 0); RED = (226, 38, 36); YEL = (253, 212, 8)
TMP = '/home/claude/build/tmp'; FR = f'{TMP}/cl'
shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)

# hook bar
ft = ImageFont.truetype(FT, 92)
im = Image.new('RGBA', (W, BAR_H), YEL + (255,)); d = ImageDraw.Draw(im)
for segs, top in zip([[('MÄNNER', RED), (' KENNEN', BLK)], [('DIESE ÜBUNG NICHT', BLK)]], [15, 104]):
    full = ''.join(t for t, _ in segs)
    bb = d.textbbox((0, 0), full, font=ft); x = 540 - (bb[2] - bb[0]) / 2 - bb[0]; y = top - bb[1]
    for t, col in segs:
        d.text((x, y), t, font=ft, fill=col + (255,)); x += d.textlength(t, font=ft)
im.save(f'{TMP}/h3b.png')

# close-up frames of tile 6, 0.5 s from new start point
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(OFF), '-t', '0.5', '-i', BASE, '-vf',
                f'fps=30,crop=540:576:540:1344,scale=-2:{H}:flags=lanczos,crop={W}:{H}:(iw-{W})/2:0',
                f'{FR}/%03d.png'], check=True)
frames = sorted(glob.glob(f'{FR}/*.png'))
BX, BY = 675, 1320
zooms = [1.0, 1.5, 2.4, 3.8, 6.0]          # ball flies at the lens (5 frames ≈ 0.17 s)
for f, zf in zip(frames, zooms):
    img = Image.open(f).convert('RGB')
    cw, ch = W / zf, H / zf
    x0 = min(max(0, BX - cw / 2), W - cw); y0 = min(max(0, BY - ch / 2), H - ch)
    img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BICUBIC).save(f)
for f in frames[5:7]:                       # 2 white impact frames
    Image.new('RGB', (W, H), (255, 255, 255)).save(f)

fc = (
    f"[1:v]fps=30,setsar=1[cl];"
    f"[0:v]trim=start={OFF + 0.5},setpts=PTS-STARTPTS,fps=30,setsar=1[rest];"
    f"[cl][rest]concat=n=2:v=1:a=0[cat];"
    f"[cat][2:v]overlay=0:{BAR_Y}:enable='lt(t,{HOOK_END})',format=yuv420p[v];"
    f"[0:a]atrim=start={OFF},asetpts=PTS-STARTPTS,afade=t=in:d=0.03[oa];"
    f"[3:a]adelay=167|167[t];[oa][t]amix=inputs=2:normalize=0:duration=first[aout]"
)
subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', BASE,
                '-framerate', '30', '-i', f'{FR}/%03d.png', '-i', f'{TMP}/h3b.png', '-i', f'{TMP}/thud.wav',
                '-filter_complex', fc, '-map', '[v]', '-map', '[aout]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], check=True)
print('ok')
