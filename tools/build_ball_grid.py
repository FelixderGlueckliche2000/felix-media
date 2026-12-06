import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
R='/home/claude/repo/reels'
FT='/home/claude/fonts/Bebas.ttf'
def bar(bg, lines, path):
    ft=ImageFont.truetype(FT,92)
    im=Image.new('RGBA',(1080,192),bg+(255,)); d=ImageDraw.Draw(im)
    for line,top in zip(lines,[15,104]):
        segs=line if isinstance(line,list) else [line]
        full=''.join(t for t,_ in segs)
        bb=d.textbbox((0,0),full,font=ft); x=540-(bb[2]-bb[0])/2-bb[0]; y=top-bb[1]
        for t,col in segs:
            d.text((x,y),t,font=ft,fill=col+(255,)); x+=d.textlength(t,font=ft)
    im.save(path)
def numbers(path):
    ft=ImageFont.truetype(FT,78)
    im=Image.new('RGBA',(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(im)
    pos=[(0,0),(540,0),(0,768),(540,768),(0,1344),(540,1344)]
    for i,(x,y) in enumerate(pos):
        d.text((x+22,y+14),str(i+1),font=ft,fill=(245,197,24,255),stroke_width=4,stroke_fill=(30,20,0,255))
    im.save(path)
CREAM=(240,238,234); RED=(226,38,36); BLK=(16,8,0)
cfg={
 'A': dict(order=[1,2,3,4,5,6], off=[0,0,0,0,0,0], H=4.0, bg=(8,8,8),
           hook=[('WIE VIELE',RED),('SCHAFFST DU?',CREAM)],
           cta=[('WIE VIELE',RED),('SCHAFFST DU?',CREAM)],
           out='Ball6er_WieVieleSchaffstDu_7s.mp4'),
 'B': dict(order=[4,1,6,3,2,5], off=[1.2,0.8,1.0,1.5,0.6,0.9], H=4.5, bg=(253,212,8),
           hook=[[('DER ',BLK),('TOD',RED),(' FÄNGT',BLK)],('IN DEN FÜSSEN AN',BLK)],
           cta=[[('DER ',BLK),('TOD',RED),(' FÄNGT',BLK)],('IN DEN FÜSSEN AN',BLK)],
           out='Ball6er_TodFuesse_8s.mp4'),
}
v=sys.argv[1]; c=cfg[v]
CTA0, CTA1 = 6.7, 10.2
T = c['H'] + (CTA1-CTA0)
bar(c['bg'],c['hook'],f'hook_{v}.png'); bar(c['bg'],c['cta'],f'cta_{v}.png'); numbers('nums.png')
args=['ffmpeg','-nostdin','-v','error','-y']
for k,o in zip(c['order'],c['off']):
    args+=['-stream_loop','-1','-ss',str(o),'-i',f'{R}/raw/Ball_Uebung_{k}.mp4']
args+=['-i',f'hook_{v}.png','-i',f'cta_{v}.png','-i','nums.png','-i',f'{R}/Fuesse_6er_Grid.mp4']
fc=[]
for i in range(6):
    fc.append(f'[{i}:v]scale=540:575:flags=lanczos,setsar=1,fps=30,trim=0:{T},setpts=PTS-STARTPTS[t{i}]')
fc.append(f'color=c=black:s=1080x1920:r=30:d={T}[bg]')
pos=[(0,0),(540,0),(0,768),(540,768),(0,1344),(540,1344)]
prev='bg'
for i,(x,y) in enumerate(pos):
    fc.append(f'[{prev}][t{i}]overlay={x}:{y}:shortest=1[s{i}]'); prev=f's{i}'
fc.append(f"[{prev}][6:v]overlay=0:576:enable='lt(t,{c['H']})'[h]")
fc.append(f"[h][7:v]overlay=0:576:enable='gte(t,{c['H']})'[c]")
fc.append(f"[c][8:v]overlay=0:0,format=yuv420p[v]")
H=c['H']
fc.append(f'[9:a]atrim=0:{H},asetpts=PTS-STARTPTS,afade=t=out:st={H-0.02}:d=0.02[a1]')
fc.append(f'[9:a]atrim={CTA0}:{CTA1},asetpts=PTS-STARTPTS,afade=t=in:d=0.02[a2]')
fc.append('[a1][a2]concat=n=2:v=0:a=1[a]')
args+=['-filter_complex',';'.join(fc),'-map','[v]','-map','[a]','-t',str(T),'-c:v','libx264','-preset','veryfast','-crf','17','-c:a','aac','-b:a','192k','-movflags','+faststart',f'/mnt/user-data/outputs/{c["out"]}']
subprocess.run(args,check=True); print(c['out'],T)
