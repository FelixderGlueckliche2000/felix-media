"""6er-Grids + Ball-Abfolge mit Hook, Untertiteln, Voiceover (Piper thorsten-high) und Mixkit-Musik."""
import subprocess, sys, os, json, wave
from PIL import Image, ImageDraw, ImageFont

V = '/tmp/vids'; OUT = '/tmp/build/final'; TMP = '/tmp/build/tmp2'
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
BEBAS = '/tmp/build/fonts/Bebas.ttf'; MONT = '/tmp/build/fonts/Montserrat.ttf'
VOICE = '/tmp/voices/de_DE-thorsten-high.onnx'
W, H, TW, TH, BAR_Y, BAR_H = 1080, 1920, 540, 576, 576, 192
CREAM = (255, 246, 214); INK = (40, 34, 30); CORAL = (232, 72, 60); YEL = (253, 212, 8)
RAW = f'{V}/IMG_6662_Morgenroutine_lang.mp4'


def sh(*a):
    subprocess.run(list(a), check=True)


# ---------- Quellen: (datei, start, länge, crop w,h,x,y, vorfilter)
SRC = {
    'M1': (RAW, 4.5, 7.0, 1080, 1152, 0, 500, None),
    'M2': (RAW, 12.0, 7.0, 1080, 1152, 0, 500, None),
    'M3': (RAW, 27.0, 7.0, 1080, 1152, 0, 500, None),
    'M4': (RAW, 42.0, 7.0, 1080, 1152, 0, 400, None),
    'M5': (RAW, 58.0, 7.0, 1080, 1152, 0, 400, None),
    'M6': (RAW, 72.0, 7.0, 1080, 1152, 0, 330, None),
    'W1': (f'{V}/Wade_2_FruehSterben.mp4', 5.3, 3.0, 920, 981, 0, 930, 'delogo=x=745:y=860:w=280:h=340'),
    'W2': (f'{V}/Wade_1_ZweitesHerz.mp4', 4.5, 3.0, 920, 981, 0, 930, 'delogo=x=745:y=860:w=280:h=340'),
    'W3': (f'{V}/Wade_1_ZweitesHerz.mp4', 8.5, 4.0, 920, 981, 0, 930, 'delogo=x=745:y=860:w=280:h=340'),
}
for i in range(1, 7):
    SRC[f'B{i}'] = (f'{V}/Ball_{i}.mp4', 0.0, None, 920, 981, 0, 0, None)


def precut(key):
    f, ss, ln, cw, ch, cx, cy, pre = SRC[key]
    p = f'{TMP}/src_{key}.mp4'
    if not os.path.exists(p):
        vf = (pre + ',' if pre else '') + f'crop={cw}:{ch}:{cx}:{cy},scale={TW}:{TH}:flags=lanczos,setsar=1,fps=30'
        a = ['ffmpeg', '-v', 'error', '-y', '-ss', str(ss)] + (['-t', str(ln)] if ln else []) + ['-i', f, '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '14', p]
        sh(*a)
    return p


# ---------- Grafik-Bausteine
def badge(n, path, size=110):
    ft = ImageFont.truetype(BEBAS, size)
    im = Image.new('RGBA', (int(size * .82), int(size * 1.1)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((14, 2), str(n), font=ft, fill=YEL + (255,), stroke_width=6, stroke_fill=INK + (255,))
    im.save(path)


def bar(lines, path, w=W, h=BAR_H, size=96, sw=0):
    ft = ImageFont.truetype(BEBAS, size)
    im = Image.new('RGBA', (w, h), CREAM + (255,)); d = ImageDraw.Draw(im)
    lh = size * 1.12; top0 = (h - lh * len(lines)) / 2
    for i, line in enumerate(lines):
        segs = line if isinstance(line, list) else [(line, INK)]
        full = ''.join(t for t, _ in segs)
        bb = d.textbbox((0, 0), full, font=ft); x = w / 2 - (bb[2] - bb[0]) / 2 - bb[0]; y = top0 + i * lh - bb[1] + 4
        for t, col in segs:
            d.text((x, y), t, font=ft, fill=col + (255,), stroke_width=sw, stroke_fill=col + (255,)); x += d.textlength(t, font=ft) + sw
    im.save(path)


def subbox(text, path):
    ft = ImageFont.truetype(MONT, 46); ft.set_variation_by_name('ExtraBold')
    d0 = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if d0.textlength(t, font=ft) > 860 and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    tw = max(d0.textlength(l, font=ft) for l in lines); lh = 58
    bw, bh = int(tw + 56), int(lh * len(lines) + 30)
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=22, fill=(255, 255, 255, 245), outline=(230, 222, 200, 255), width=3)
    for i, l in enumerate(lines):
        x = (bw - d.textlength(l, font=ft)) / 2
        d.text((x, 12 + i * lh), l, font=ft, fill=INK + (255,))
    im.save(path)
    return bw, bh


# ---------- Voiceover
def tts(text, path, ls=0.92):
    if not os.path.exists(path):
        p = subprocess.run(['python3', '-m', 'piper', '-m', VOICE, '--length-scale', str(ls), '-f', path], input=text.encode(), capture_output=True)
        if p.returncode: raise RuntimeError(p.stderr.decode())
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def vo_plan(name, lines, start=0.35, gap=0.3, at=None):
    """lines: Liste von (gesprochen, untertitel). at: optionale feste Startzeiten."""
    plan, t = [], start
    for i, (spk, sub) in enumerate(lines):
        p = f'{TMP}/{name}_vo{i}.wav'; d = tts(spk, p)
        if at and at[i] is not None: t = max(t, at[i])
        plan.append((p, sub, t, d)); t += d + gap
    return plan, t


def mix(name, silent, music, mstart, dur, plan=None, mvol=0.5, duck=0.28):
    ins = ['-i', silent, '-ss', str(mstart), '-t', str(dur), '-i', music]
    mv = f'volume={mvol}'
    fc = ''
    if plan:
        for p, sub, t, d in plan:
            ins += ['-i', p]
        n = len(plan)
        fc += ''.join(f'[{2+i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=delays={int(t*1000)}:all=1,apad=whole_dur={dur}[v{i}];' for i, (p, s_, t, d) in enumerate(plan))
        fc += ''.join(f'[v{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0:duration=longest,highpass=f=80,equalizer=f=3500:t=q:w=1.2:g=3,acompressor=threshold=0.1:ratio=3:attack=5:release=120,volume=1.9[vo];'
        # Musik leiser, solange gesprochen wird
        cond = '+'.join(f'between(t,{t-0.15:.2f},{t+d+0.15:.2f})' for p, s_, t, d in plan)
        mv = f"volume='if({cond},{mvol*duck},{mvol})':eval=frame"
    fc += f'[1:a]aresample=48000,{mv},afade=t=in:d=0.2,afade=t=out:st={dur-0.7}:d=0.7[mu];'
    fc += ('[mu][vo]amix=inputs=2:normalize=0:duration=first,' if plan else '[mu]') + 'alimiter=limit=0.95[a]'
    out = f'{OUT}/{name}.mp4'
    sh('ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-t', str(dur),
       '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out)
    return out


def finish(name, silent, plan, music, mstart, dur, sub_y=1290, mvol=0.22):
    ins = ['-i', silent, '-ss', str(mstart), '-t', str(dur), '-i', music]
    fc, prev, k = '', '0:v', 2
    for i, (p, sub, t, d) in enumerate(plan):
        if not sub: continue
        bw, bh = subbox(sub, f'{TMP}/{name}_sub{i}.png')
        ins += ['-i', f'{TMP}/{name}_sub{i}.png']
        fc += f"[{prev}][{k}:v]overlay=(W-w)/2:{sub_y}-h/2:enable='between(t,{t-0.05:.2f},{t+d+0.15:.2f})'[s{i}];"; prev = f's{i}'; k += 1
    vo_in = k
    for i, (p, sub, t, d) in enumerate(plan):
        ins += ['-i', p]
    am = ''.join(f'[{vo_in+i}:a]aresample=48000,adelay={int(t*1000)}|{int(t*1000)},volume=1.6[v{i}];' for i in range(len(plan)))
    vmix = ''.join(f'[v{i}]' for i in range(len(plan)))
    fc += am + f'{vmix}amix=inputs={len(plan)}:normalize=0[vo];'
    fc += f'[1:a]aresample=48000,volume={mvol},afade=t=in:d=0.3,afade=t=out:st={dur-0.8}:d=0.8[mu];'
    fc += f'[mu][vo]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[duck];[duck][vo]amix=inputs=2:normalize=0,alimiter=limit=0.95[a];[{prev}]null[v]'
    out = f'{OUT}/{name}.mp4'
    sh('ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc.replace('[mu][vo]', '[mu][vosc]').replace(f'{vmix}amix=inputs={len(plan)}:normalize=0[vo];', f'{vmix}amix=inputs={len(plan)}:normalize=0,asplit=2[vo][vosc];'),
       '-map', '[v]', '-map', '[a]', '-t', str(dur), '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out)
    return out


# ---------- Grid
def grid(name, tiles, hooks, dur):
    """hooks: Liste von (zeilen, von, bis)"""
    ins, fc = [], ''
    for k, t in enumerate(tiles):
        ins += ['-stream_loop', '-1', '-i', precut(t)]
        fc += f'[{k}:v]trim=0:{dur},setpts=PTS-STARTPTS[t{k}];'
    n = len(tiles)
    for k in range(6):
        badge(k + 1, f'{TMP}/b{k+1}.png'); ins += ['-i', f'{TMP}/b{k+1}.png']
    for j, (lines, a, b) in enumerate(hooks):
        bar(lines, f'{TMP}/{name}_h{j}.png', size=80, sw=3); ins += ['-i', f'{TMP}/{name}_h{j}.png']
    pos = [(0, 0), (TW, 0), (0, 768), (TW, 768), (0, 1344), (TW, 1344)]
    fc += f'color=c=0xFFF6D6:s={W}x{H}:d={dur}:r=30[bg];'; prev = 'bg'
    for k in range(6):
        x, y = pos[k]
        fc += f'[{prev}][t{k}]overlay={x}:{y}[o{k}];[o{k}][{n+k}:v]overlay={x+10}:{y+8}[p{k}];'; prev = f'p{k}'
    for j, (lines, a, b) in enumerate(hooks):
        fc += f"[{prev}][{n+6+j}:v]overlay=0:{BAR_Y}:enable='between(t,{a},{b})'[h{j}];"; prev = f'h{j}'
    fc += f'[{prev}]format=yuv420p[v]'
    out = f'{TMP}/{name}_silent.mp4'
    sh('ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-t', str(dur),
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-an', out)
    return out


# ---------- Ball-Abfolge (Übungen nacheinander, Video vollständig, oben Hook, unten Übungsnummer)
def sequence(name, hook, vo_lines):
    vid_y, vid_h = 360, 1150   # 920x981 -> 1080x1152
    parts, t, starts = [], 0.0, []
    for i in range(1, 7):
        p = f'{V}/Ball_{i}.mp4'
        d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
        reps = 2 if d < 3.5 else 1     # kurze Clips zweimal zeigen, damit man mitmachen kann
        starts.append(t); parts.append((p, reps)); t += d * reps
    dur = t
    bar(hook, f'{TMP}/{name}_hook.png', h=360, size=118)
    labs = []
    for i in range(6):
        bar([[('ÜBUNG ', INK), (f'{i+1}', CORAL), (' VON 6', INK)]], f'{TMP}/{name}_l{i}.png', h=210, size=100); labs.append(f'{TMP}/{name}_l{i}.png')
    ins, fc = [], ''
    for k, (p, reps) in enumerate(parts):
        ins += ['-stream_loop', str(reps - 1), '-i', p]
        fc += f'[{k}:v]scale={W}:{vid_h + 2}:flags=lanczos,crop={W}:{vid_h}:0:1,setsar=1,fps=30,setpts=PTS-STARTPTS[c{k}];'
    fc += ''.join(f'[c{k}]' for k in range(6)) + 'concat=n=6:v=1:a=0[seq];'
    ins += ['-i', f'{TMP}/{name}_hook.png'] + sum([['-i', l] for l in labs], [])
    fc += f'color=c=0xFFF6D6:s={W}x{H}:d={dur}:r=30[bg];[bg][seq]overlay=0:{vid_y}[a0];[a0][6:v]overlay=0:0[a1];'
    prev = 'a1'
    for i in range(6):
        b = starts[i + 1] if i < 5 else dur + 1
        fc += f"[{prev}][{7+i}:v]overlay=0:{vid_y+vid_h}:enable='between(t,{starts[i]},{b})'[l{i}];"; prev = f'l{i}'
    fc += f'[{prev}]format=yuv420p[v]'
    out = f'{TMP}/{name}_silent.mp4'
    sh('ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-t', str(dur),
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-an', out)
    return out, dur, starts


MUS_MASSAGE = ('/tmp/music/973.mp3', 7.0)    # Mixkit "Positive Energy"
MUS_POWER = ('/tmp/music/1012.mp3', 29.0)    # Mixkit "Take this Higher"


def job(name):
    mus, ms = MUS_POWER
    if name == 'V1_Massage_VerlaengereDeinLeben':
        s = grid(name, ['M1', 'M2', 'M3', 'M4', 'M5', 'M6'], [([[('VERLÄNGERE ', CORAL), ('DAMIT', INK)], 'DEIN LEBEN'], 0, 7.0)], 7.0)
        return mix(name, s, mus, ms, 7.0)
    if name == 'V2_KopfBisFuss_MaennerKennenDasNicht':
        s = grid(name, ['M1', 'B1', 'M5', 'B3', 'M6', 'B5'],
                 [([[('MÄNNER ', INK), ('KENNEN', CORAL)], 'DAS NICHT'], 0, 3.5), ([[('WIE VIELE ', INK), ('SCHAFFST', CORAL)], 'DU?'], 3.5, 7.0)], 7.0)
        return mix(name, s, mus, ms + 8, 7.0)
    if name == 'V3_Wade_SitztDuDenGanzenTag':
        s = grid(name, ['W1', 'B2', 'W2', 'B4', 'W3', 'B6'], [([[('SITZT DU ', INK), ('DEN GANZEN TAG?', CORAL)], 'DANN MACH DAS'], 0, 7.0)], 7.0)
        return mix(name, s, mus, ms + 31, 7.0)
    if name == 'V4_BallAbfolge_LassDeineFuesseNichtSterben':
        segs = [4.4, 3.3, 3.3, 3.3, 3.3, 5.8]
        names = ['ZEHEN HOCH', 'ZEHEN KRALLEN', 'FUSS SEITLICH', 'GROSSER ZEH', 'ZEHEN EINZELN', 'ZEHEN GREIFEN']
        s, dur, st = sequence2(name, [[('LASS DEINE FÜSSE', INK)], [('NICHT STERBEN', CORAL)]], segs, names)
        lines = [("Lass deine Füße nicht sterben! Eins: Zehen hoch, und wieder runter.", None),
                 ("Zwei: Zehen krallen, und lösen.", None),
                 ("Drei: Fuß seitlich am Ball vorbei.", None),
                 ("Vier: Nur den großen Zeh heben.", None),
                 ("Fünf: Die Zehen einzeln bewegen.", None),
                 ("Sechs: Zehen greifen. Das bringt Gefühl und Halt in deine Füße. Wie viele schaffst du?", None)]
        plan, end = vo_plan(name, lines, start=0.15, gap=0.1, at=[0.15] + [x + 0.1 for x in st[1:]])
        return mix(name, s, mus, ms, dur, plan=plan, mvol=0.5), plan, st, dur


def sequence2(name, hook, segs, names):
    HOOK_Y, HOOK_H, VID_Y, VID_H, LAB_H = 230, 250, 440, 1152, 150
    dur = sum(segs); starts = [sum(segs[:i]) for i in range(6)]
    bar(hook, f'{TMP}/{name}_hook.png', h=HOOK_H, size=104)
    ins, fc = [], ''
    for k in range(6):
        ins += ['-stream_loop', '-1', '-i', f'{V}/Ball_{k+1}.mp4']
        fc += f'[{k}:v]scale={W}:{VID_H+2}:flags=lanczos,crop={W}:{VID_H}:0:1,setsar=1,fps=30,trim=0:{segs[k]},setpts=PTS-STARTPTS[c{k}];'
    fc += ''.join(f'[c{k}]' for k in range(6)) + 'concat=n=6:v=1:a=0[seq];'
    ins += ['-i', f'{TMP}/{name}_hook.png']
    for i in range(6):
        bar([[(f'{i+1} ', CORAL), (names[i], INK)]], f'{TMP}/{name}_l{i}.png', h=LAB_H, size=92); ins += ['-i', f'{TMP}/{name}_l{i}.png']
    fc += f'color=c=0xFFF6D6:s={W}x{H}:d={dur}:r=30[bg];[bg][seq]overlay=0:{VID_Y}[a0];[a0][6:v]overlay=0:{HOOK_Y}[a1];'
    prev = 'a1'
    for i in range(6):
        b = starts[i] + segs[i]
        fc += f"[{prev}][{7+i}:v]overlay=0:{VID_Y+VID_H}:enable='between(t,{starts[i]},{b})'[l{i}];"; prev = f'l{i}'
    fc += f'[{prev}]format=yuv420p[v]'
    out = f'{TMP}/{name}_silent.mp4'
    sh('ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[v]', '-t', str(dur),
       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-an', out)
    return out, dur, starts


for n in sys.argv[1:]:
    print(job(n))
