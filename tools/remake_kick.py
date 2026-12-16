"""Remake with new start point + 0.17 s kick-at-lens effect.
usage: kick.py BASE OUT OFF TILE TX TY HOOK
  TILE 1-6, (TX,TY) = kick target in the full-screen close-up of that tile,
  HOOK = 'orig' (keep original bar) or 'knochen'."""
import subprocess, sys, os, glob, shutil
from PIL import Image, ImageDraw, ImageFont

BASE, OUT, OFF, TILE, TX, TY, HOOK = sys.argv[1:8]
OFF = float(OFF); TILE = int(TILE); TX = int(TX); TY = int(TY)
FT = '/home/claude/fonts/Bebas.ttf'
W, H = 1080, 1920
BAR_Y, BAR_H = 576, 192
HOOK_END = 6.7 - OFF
TILES = {1: (0, 0), 2: (540, 0), 3: (0, 768), 4: (540, 768), 5: (0, 1344), 6: (540, 1344)}
CREAM = (240, 238, 234); RED = (226, 38, 36); BLK = (16, 8, 0); YEL = (253, 212, 8)
ZOOMS = [1.0, 1.15, 1.3, 1.5, 1.75, 2.05, 2.4, 2.8, 3.3, 3.9, 4.6, 5.4, 6.3]  # 13 frames
NWHITE = 3          # 16 frames total = 2.3x the old 7
CL = 0.8            # close-up length (s)
TMP = '/home/claude/build/tmp'; FR = f'{TMP}/cl_{TILE}'
shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)

barpng = f'{TMP}/bar_{HOOK}.png'
if HOOK == 'orig':
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(OFF), '-i', BASE, '-frames:v', '1',
                    '-vf', f'crop={W}:{BAR_H}:0:{BAR_Y}', barpng], check=True)
    bar_end = CL            # only needs pinning over the close-up; source has its own bar after
else:
    ft = ImageFont.truetype(FT, 92)
    if HOOK == 'maenner':
        bg = YEL; lines = [[('MÄNNER', RED), (' KENNEN', BLK)], [('DIESE ÜBUNG NICHT', BLK)]]
    else:
        bg = (8, 8, 8); lines = [[('26 ', RED), ('KNOCHEN.', CREAM)], [('NULL TRAINING.', CREAM)]]
    im = Image.new('RGBA', (W, BAR_H), bg + (255,)); d = ImageDraw.Draw(im)
    for segs, top in zip(lines, [15, 104]):
        full = ''.join(t for t, _ in segs)
        bb = d.textbbox((0, 0), full, font=ft); x = 540 - (bb[2] - bb[0]) / 2 - bb[0]; y = top - bb[1]
        for t, col in segs:
            d.text((x, y), t, font=ft, fill=col + (255,)); x += d.textlength(t, font=ft)
    im.save(barpng)
    bar_end = HOOK_END

tx, ty = TILES[TILE]
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(OFF), '-t', str(CL), '-i', BASE, '-vf',
                f'fps=30,crop=540:576:{tx}:{ty},scale=-2:{H}:flags=lanczos,crop={W}:{H}:(iw-{W})/2:0',
                f'{FR}/%03d.png'], check=True)
frames = sorted(glob.glob(f'{FR}/*.png'))
for f, zf in zip(frames, ZOOMS):
    img = Image.open(f).convert('RGB')
    cw, ch = W / zf, H / zf
    x0 = min(max(0, TX - cw / 2), W - cw); y0 = min(max(0, TY - ch / 2), H - ch)
    img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BICUBIC).save(f)
for f in frames[len(ZOOMS):len(ZOOMS) + NWHITE]:
    Image.new('RGB', (W, H), (255, 255, 255)).save(f)

mask = (f"drawbox=x=0:y={BAR_Y}:w={W}:h={BAR_H}:color=black@1:t=fill:enable='lt(t,{HOOK_END - CL})',"
        if HOOK != 'orig' else '')
fc = (
    f"[1:v]fps=30,setsar=1[cl];"
    f"[0:v]trim=start={OFF + CL},setpts=PTS-STARTPTS,fps=30,setsar=1,{mask}null[rest];"
    f"[cl][rest]concat=n=2:v=1:a=0[cat];"
    f"[cat][2:v]overlay=0:{BAR_Y}:enable='lt(t,{bar_end})',format=yuv420p[v];"
    f"[0:a]atrim=start={OFF},asetpts=PTS-STARTPTS,afade=t=in:d=0.03[oa];"
    f"[3:a]adelay={int(len(ZOOMS) / 30 * 1000)}|{int(len(ZOOMS) / 30 * 1000)}[t];[oa][t]amix=inputs=2:normalize=0:duration=first[aout]"
)
subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', BASE,
                '-framerate', '30', '-i', f'{FR}/%03d.png', '-i', barpng, '-i', f'{TMP}/thud.wav',
                '-filter_complex', fc, '-map', '[v]', '-map', '[aout]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], check=True)
print('ok', OUT)
