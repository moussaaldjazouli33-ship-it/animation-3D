import sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F="/home/user/animation-3D/assets/fonts/"
fontfile=F+sys.argv[2]
im=Image.open(sys.argv[1]).convert("RGBA").resize((1080,1920),Image.LANCZOS)
W,H=im.size
def font(s): return ImageFont.truetype(fontfile,s)
def outlined(d,xy,txt,f,sw,anchor="mm"):
    x,y=xy
    d.text((x+3,y+5),txt,font=f,fill=(0,0,0,110),anchor=anchor,stroke_width=sw,stroke_fill=(0,0,0,110))
    d.text(xy,txt,font=f,fill=(255,255,255,255),anchor=anchor,stroke_width=sw,stroke_fill=(0,0,0,255))
def label_arrow(img,txt,lx,ly,tx,ty,size=58):
    d=ImageDraw.Draw(img); f=font(size)
    outlined(d,(lx,ly),txt,f,7)
    # flèche : de sous le texte vers la cible
    sx,sy=lx,ly+size*0.55
    ang=math.atan2(ty-sy,tx-sx); L=math.hypot(tx-sx,ty-sy)
    ex,ey=tx-math.cos(ang)*4,ty-math.sin(ang)*4
    hx=[(ex,ey),(ex-math.cos(ang-0.45)*34,ey-math.sin(ang-0.45)*34),(ex-math.cos(ang+0.45)*34,ey-math.sin(ang+0.45)*34)]
    for col,w,grow in [((0,0,0,255),11,4),((255,255,255,255),5,0)]:
        bx,by=ex-math.cos(ang)*24,ey-math.sin(ang)*24
        d.line([(sx,sy),(bx,by)],fill=col,width=w)
        c=((ex+ hx[1][0]+hx[2][0])/3,(ey+hx[1][1]+hx[2][1])/3)
        pts=[(p[0]+(p[0]-c[0])*grow/20,p[1]+(p[1]-c[1])*grow/20) for p in hx]
        d.polygon(pts,fill=col if col[0]==0 else None,outline=None)
        if col[0]==255: d.polygon(hx,fill=(255,255,255,255))
def thermo(img,x,y,val):
    d=ImageDraw.Draw(img)
    for col,g in [((0,0,0,255),5),((255,255,255,255),0)]:
        d.rounded_rectangle((x-22-g,y-g,x+22+g,y+300+g),22+g,fill=col)
        d.ellipse((x-48-g,y+260-g,x+48+g,y+356+g),fill=col)
    d.rectangle((x-10,y+190,x+10,y+290),fill=(40,130,240,255))
    d.ellipse((x-38,y+270,x+38,y+346),fill=(40,130,240,255))
    for k in range(7): d.line([(x-8,y+30+k*26),(x+10,y+30+k*26)],fill=(0,0,0,255),width=4)
    outlined(d,(x+70,y+230),val,font(84),7,anchor="lm")
ov=Image.new("RGBA",im.size,(0,0,0,0))
label_arrow(ov,"HOT SPRING",540,560,540,1090)
thermo(ov,150,760,"-20°")
outlined(ImageDraw.Draw(ov),(W//2,int(H*0.74)),"MONKEY",font(100),9)
im.alpha_composite(ov); im.convert("RGB").save(sys.argv[3])
