"""One flip-clock card per digit, with spiral rings, in the divane theme."""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import os
TH=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','theme','divane')
CW,CH,TOP,R=200,270,40,18
X0=14
W,H=CW+2*X0,TOP+CH+26
MID=TOP+int(CH*0.56)

def rmask(box,r=R):
    m=Image.new('L',(W,H),0);ImageDraw.Draw(m).rounded_rectangle(box,r,fill=255);return m
def fill(im,col,mask):
    l=Image.new('RGBA',im.size,col);l.putalpha(mask);return Image.alpha_composite(im,l)
def grad(y0,y1,c0,c1,mask):
    g=Image.new('RGBA',(W,H));d=ImageDraw.Draw(g)
    for y in range(y0,y1+1):
        t=(y-y0)/max(1,y1-y0);d.line([(0,y),(W,y)],fill=tuple(int(a+(b-a)*t) for a,b in zip(c0,c1))+(255,))
    g.putalpha(mask);return g
def band(y0,y1):
    m=Image.new('L',(W,H),0);ImageDraw.Draw(m).rectangle((0,y0,W,y1),fill=255);return m

def card(c,ember=0.5):
    im=Image.new('RGBA',(W,H))
    box=(X0,TOP,X0+CW,TOP+CH)
    # drop shadow
    im=fill(im,(0,0,0,255),rmask((X0+2,TOP+8,X0+CW+2,TOP+CH+10)).filter(ImageFilter.GaussianBlur(9)).point(lambda a:int(a*.7)))
    # two stacked pages peeking out below
    for k,col in ((2,(10,12,16)),(1,(14,17,22))):
        im=fill(im,col+(255,),rmask((X0+3*k,TOP+4*k,X0+CW-3*k,TOP+CH+4*k)))
    m=rmask(box)
    top=ImageChops.multiply(m,band(0,MID-1)); bot=ImageChops.multiply(m,band(MID,H))
    im=Image.alpha_composite(im,grad(TOP,MID,(36,41,50),(22,26,32),top))
    im=Image.alpha_composite(im,grad(MID,TOP+CH,(20,23,29),(13,15,19),bot))
    # digit
    t=Image.open(f'{TH}/{c}.png').convert('RGBA')
    t.putalpha(t.getchannel('A').point(lambda a:a*a//255))
    lay=Image.new('RGBA',(W,H));lay.paste(t,(int(X0+CW/2-88),int(MID-150)))
    lay.putalpha(ImageChops.multiply(lay.getchannel('A'),m))
    im=Image.alpha_composite(im,lay)
    # lower half sits in the top flap's shadow
    sh=Image.new('L',(W,H),0);sd=ImageDraw.Draw(sh)
    for y in range(MID,MID+46): sd.line([(0,y),(W,y)],fill=int(120*(1-(y-MID)/46)**2))
    im=fill(im,(0,0,0,255),ImageChops.multiply(sh,bot))
    im=fill(im,(0,0,0,255),ImageChops.multiply(m,band(MID,TOP+CH)).point(lambda a:int(a*.18)))
    d=ImageDraw.Draw(im)
    # split gap with a faint red ember inside
    d.rectangle((X0,MID-2,X0+CW,MID+1),fill=(5,6,8))
    gl=Image.new('L',(W,H),0);ImageDraw.Draw(gl).line([(X0+10,MID),(X0+CW-10,MID)],fill=255,width=3)
    im=fill(im,(200,40,44,255),ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(4)).point(lambda a:min(255,int(a*1.3*ember))),m))
    d=ImageDraw.Draw(im)
    d.line([(X0+6,MID),(X0+CW-6,MID)],fill=(int(70+150*ember),int(14+30*ember),int(18+30*ember)),width=1)
    d.line([(X0+2,MID-3),(X0+CW-2,MID-3)],fill=(62,68,80),width=1)
    # hinges
    for hx in (X0-5,X0+CW-3):
        hg=Image.new('RGBA',(W,H));hd=ImageDraw.Draw(hg)
        for i in range(8):
            v=int(70+80*(1-abs(i-3)/4)); hd.line([(hx+i,MID-11),(hx+i,MID+11)],fill=(v,v+6,v+16,255))
        hm=Image.new('L',(W,H),0);ImageDraw.Draw(hm).rounded_rectangle((hx,MID-11,hx+7,MID+11),3,fill=255)
        hg.putalpha(hm);im=Image.alpha_composite(im,hg)
    d=ImageDraw.Draw(im)
    # edges: soft rim + top highlight
    d.rounded_rectangle(box,R,outline=(58,66,80),width=1)
    d.arc((X0+1,TOP+1,X0+2*R,TOP+2*R),180,270,fill=(78,88,104),width=1)
    d.arc((X0+CW-2*R,TOP+1,X0+CW-1,TOP+2*R),270,360,fill=(78,88,104),width=1)
    d.line([(X0+R,TOP+1),(X0+CW-R,TOP+1)],fill=(78,88,104),width=1)
    # spiral rings
    n=6; xs=[X0+CW*(i+.5)/n for i in range(n)]
    for cx in xs:
        d.ellipse((cx-6,TOP+6,cx+8,TOP+20),fill=(5,6,8))
        d.ellipse((cx-5,TOP+16,cx+7,TOP+21),fill=(46,52,62))   # rim highlight under hole
    sh=Image.new('L',(W,H),0);sdr=ImageDraw.Draw(sh)
    for cx in xs: sdr.arc((cx-10,TOP-14,cx+8,TOP+40),180,360,fill=255,width=6)
    im=fill(im,(0,0,0,255),ImageChops.offset(sh,2,3).filter(ImageFilter.GaussianBlur(2)).point(lambda a:int(a*.6)))
    d=ImageDraw.Draw(im)
    for cx in xs:
        bb=(cx-10,TOP-14,cx+8,TOP+40)
        d.arc(bb,180,360,fill=(30,34,42),width=7)
        for w,col in ((5,(118,128,142)),(3,(170,180,194)),(1,(236,240,246))):
            d.arc(bb,185 if w<5 else 180,330 if w==1 else 360,fill=col,width=w)
    return im

