from PIL import Image, ImageDraw, ImageFont
F='/home/claude/fonts/Montserrat-900.ttf'
def hook(lines, path, size=80, top=340, padx=30, pady=22, overlap=8, band=None):
    """lines: list of list of (text,color). Centered horizontally; text optically centered in each bar
    using cap-height. If band=(y0,y1) given, draws no bars and centers the block inside the band."""
    ft=ImageFont.truetype(F,size)
    im=Image.new('RGBA',(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(im)
    cb=d.textbbox((0,0),'HXE',font=ft); cap_top,cap_h=cb[1],cb[3]-cb[1]
    bar_h=cap_h+2*pady
    n=len(lines)
    if band:
        total=n*bar_h-(n-1)*overlap; top=band[0]+((band[1]-band[0])-total)/2
    y=top
    for segs in lines:
        full=''.join(t for t,_ in segs); tw=d.textlength(full,font=ft)
        x0=540-tw/2
        if not band: d.rounded_rectangle((x0-padx,y,x0+tw+padx,y+bar_h),radius=10,fill=(0,0,0,255))
        x=x0; ty=y+pady-cap_top
        for t,c in segs: d.text((x,ty),t,font=ft,fill=c); x+=d.textlength(t,font=ft)
        y+=bar_h-overlap
    im.save(path); return y+overlap
