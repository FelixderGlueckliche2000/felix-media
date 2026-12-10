import cairocffi as cairo, numpy as np, math
W,H=320,600
NAVY=(0x14/255,0x20/255,0x2B/255); GREEN=(0.49,1.0,0.61); CREAM=(0.96,0.94,0.89)
# node groups
NODES={
 'head':[(116,100),(204,100),(124,62),(196,62)],
 'neck':[(140,122),(180,122),(138,140),(182,140),(140,156),(180,156)],
 'clav':[(128,172),(192,172),(114,168),(206,168)],
 'axil':[(82,214),(238,214),(88,230),(232,230)],
 'chest':[(150,200),(170,200),(150,232),(170,232),(150,264),(170,264)],
}
STATION={1:['chest'],2:['clav'],3:['axil'],4:['neck'],5:['head'],6:list(NODES)}
PATHS=[ # each flows toward the venous angle
 [(116,100),(138,125),(140,156),(128,172)], [(204,100),(182,125),(180,156),(192,172)],
 [(82,214),(100,195),(114,180),(128,172)], [(238,214),(220,195),(206,180),(192,172)],
 [(150,280),(150,230),(146,190),(128,172)], [(170,280),(170,230),(174,190),(192,172)],
]
def body(ctx):
    ctx.new_path()
    ctx.arc(160,66,46,0,2*math.pi)
    ctx.move_to(138,104); ctx.line_to(182,104); ctx.line_to(184,150)
    # right side (viewer right)
    ctx.curve_to(230,154,262,160,270,190)
    ctx.line_to(300,410); ctx.curve_to(302,424,282,428,278,416)
    ctx.line_to(250,260); ctx.line_to(236,300)
    ctx.curve_to(234,380,238,430,244,480)
    ctx.line_to(76,480)
    ctx.curve_to(82,430,86,380,84,300)
    ctx.line_to(70,260); ctx.line_to(42,416); ctx.curve_to(38,428,18,424,20,410)
    ctx.line_to(50,190); ctx.curve_to(58,160,90,154,136,150)
    ctx.close_path()
def poly_point(pts,u):
    seg=[math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1)]; L=sum(seg); d=u*L
    for i,s in enumerate(seg):
        if d<=s: f=d/s; return (pts[i][0]+(pts[i+1][0]-pts[i][0])*f, pts[i][1]+(pts[i+1][1]-pts[i][1])*f)
        d-=s
    return pts[-1]
def render(station,t,scale=1.0):
    sw,sh=int(W*scale),int(H*scale)
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,sw,sh); ctx=cairo.Context(surf); ctx.scale(scale,scale)
    # soft shadow
    ctx.save(); ctx.translate(4,6); body(ctx); ctx.set_source_rgba(0,0,0,0.18); ctx.fill(); ctx.restore()
    body(ctx); ctx.set_source_rgba(*CREAM,0.95); ctx.set_line_width(6); ctx.stroke()
    body(ctx); ctx.set_source_rgba(*NAVY,1.0); ctx.fill()
    # vessels
    for p in PATHS:
        ctx.move_to(*p[0]); [ctx.line_to(*q) for q in p[1:]]
        ctx.set_source_rgba(*GREEN,0.35); ctx.set_line_width(2.2); ctx.stroke()
    # particles
    for k,p in enumerate(PATHS):
        for j in range(3):
            u=((t*0.55)+j/3+k*0.11)%1.0
            x,y=poly_point(p,u); ctx.arc(x,y,3.2,0,2*math.pi); ctx.set_source_rgba(*GREEN,0.9); ctx.fill()
    active=set(g for g in STATION[station])
    pulse=0.5+0.5*math.sin(t*2*math.pi*1.6)
    for g,pts in NODES.items():
        for (x,y) in pts:
            if g in active:
                r=16+8*pulse
                grad=cairo.RadialGradient(x,y,0,x,y,r); grad.add_color_stop_rgba(0,*GREEN,0.95); grad.add_color_stop_rgba(1,*GREEN,0)
                ctx.arc(x,y,r,0,2*math.pi); ctx.set_source(grad); ctx.fill()
                ctx.arc(x,y,5.5,0,2*math.pi); ctx.set_source_rgba(1,1,1,1); ctx.fill()
            else:
                ctx.arc(x,y,4,0,2*math.pi); ctx.set_source_rgba(*GREEN,0.6); ctx.fill()
    surf.flush()
    a=np.frombuffer(surf.get_data(),np.uint8).reshape(sh,sw,4).copy()
    rgba=a[:,:,[2,1,0,3]]  # BGRA premultiplied -> RGBA premult
    return rgba
