"""Cel drawing primitives and black cat model, in local head coordinates."""
import math
import random

INK='#080912'
FUR='#1b202a'
SHADOW='#10131d'
LIT='#303542'
DEFS="""
<defs>
 <linearGradient id="gold" x2="0" y2="1">
  <stop stop-color="#f2960c"/><stop offset=".35" stop-color="#ffce22"/><stop offset="1" stop-color="#fff795"/>
 </linearGradient>
 <linearGradient id="jade" x2="0" y2="1">
  <stop stop-color="#053d3a"/><stop offset=".4" stop-color="#147956"/><stop offset=".86" stop-color="#68df7e"/><stop offset="1" stop-color="#a4f889"/>
 </linearGradient>
 <linearGradient id="yellow" x2="0" y2="1">
  <stop stop-color="#ffe577"/><stop offset=".72" stop-color="#ffcf50"/><stop offset=".73" stop-color="#ffa330"/>
 </linearGradient>
 <linearGradient id="kraft" x2="0" y2="1">
  <stop stop-color="#d8945c"/><stop offset=".36" stop-color="#d8945c"/><stop offset=".37" stop-color="#efb880"/>
 </linearGradient>
</defs>"""


def group(content,transform='',opacity=1):
    return f'<g transform="{transform}" opacity="{opacity}">{content}</g>'


def path(d,fill='none',stroke=INK,w=2,opacity=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" opacity="{opacity}"/>'


def fill(d,color):
    return path(d,color,'none')


def oval(x,y,rx,ry,color,stroke='none',w=2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{color}" stroke="{stroke}" stroke-width="{w}"/>'


def rect(x,y,w,h,r,color,line='none',sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}" stroke="{line}" stroke-width="{sw}"/>'


def star(x,y,r,fill='#ffcf4c',line='#9d5a31'):
    points=[]
    for i in range(10):
        a=i*math.pi/5
        b=r if i%2==0 else r*.52
        points.append(f'{x+math.sin(a)*b:.2f} {y-math.cos(a)*b:.2f}')
    return path('M'+' L'.join(points)+'Z',fill,line,r*.09)


def hairline(x,y,cx,cy,tx,ty,w,color):
    """A single tapered, curved strand."""
    dx,dy=tx-x,ty-y
    k=w/max(1,math.hypot(dx,dy))
    return fill(f'M{x} {y} Q{cx} {cy} {tx} {ty} Q{cx-dy*k} {cy+dx*k} {x-dy*k*.55} {y+dx*k*.55}Z',color)


def comb(points, n, length=3, seed=7, flow=1):
    """Append an irregular edge along a cubic. Negative length flips the normal."""
    rng=random.Random(seed)
    def point(t):
        u=1-t
        weights=(u**3,3*u*u*t,3*u*t*t,t**3)
        return tuple(sum(k*p for k,p in zip(weights,axis)) for axis in zip(*points))
    result=[]
    for i in range(n):
        t=(i+rng.uniform(.20,.72))/n
        x,y=point(t)
        x1,y1=point(t+.001)
        r=math.hypot(x1-x,y1-y) or 1
        dx,dy=(x1-x)/r,(y1-y)/r
        a=length*rng.uniform(.09,1.12)*min(1,t*10,(1-t)*10)
        b=abs(a)*flow*rng.uniform(.95,2.0)
        tipx,tipy=x+dy*a+dx*b,y-dx*a+dy*b
        ex,ey=point((i+1)/n)
        result.append(f'L{x:.2f} {y:.2f} L{tipx:.2f} {tipy:.2f} L{ex:.2f} {ey:.2f}')
    return ' '.join(result)


def ear():
    # Right ear. The inner hairs follow the slope of the pinna.
    outer=path('M17 -46 C27 -63 59 -103 77 -104 C86 -104 85 -55 72 -23 L45 -17Z',SHADOW,INK,2.8)
    outer+=fill('M23 -50 Q54 -97 77 -101 C62 -94 45 -68 39 -52Z',LIT)
    outer+=fill('M33 -48 Q58 -89 75 -93 C81 -86 76 -48 66 -30Z','#382c34')
    outer+=fill('M37 -48 Q63 -81 74 -85 Q77 -51 65 -35 L60 -39 L59 -31Z','#59414a')
    outer+=fill('M42 -47 Q62 -61 67 -58 Q60 -58 53 -46 L59 -50 L58 -42 L65 -44 L60 -32Z','#785560')
    for i in range(12):
        u=i/11
        x=38+17*u
        y=-54+16*u
        outer+=hairline(x,y,x+6+u*4,y-12+u*5,x+15+3*math.sin(i),y-20+u*14,2.7 if i%3 else 4,SHADOW)
    outer+=fill('M31 -43 L42 -54 L40 -48 L49 -54 L47 -47 L56 -50 L53 -44 L62 -43 L68 -48 L67 -40 L72 -44 L70 -21Z',SHADOW)
    return outer


def eye(mood,side,turn):
    # Both eyes have a single outline, continuous with the lid.
    if mood in ('happy','sleep','blink'):
        if mood=='happy':
            return fill('M-19 2 Q-20 -2 -14 -3 Q3 -3 15 -1 L21 0 Q19 4 11 4 Q-14 4 -19 2Z','#06060b')
        return path('M-18 -1 Q-3 10 17 -2','none','#05070d',3.7)
    wide=mood in ('hat','wow','stare')
    size=1.08 if wide else 1.0
    px=1.9*turn-1.45*side
    py=-3 if mood=='up' else -.6
    pupil=11.6 if wide else 8.3
    e=oval(0,0,20.6,21.2,'url(#gold)','#070810',2.5)
    e+=fill('M-20 0 C-19 -26 16 -29 20 -3 Q11 -17 -3 -14 Q-13 -13 -20 0','#f2a014')
    e+=oval(px,py,14.7,16.9,'url(#jade)','#796416',.55)
    e+=group(fill('M-14 -4 Q-5 -11 13 -7 Q7 -17 -1 -17 Q-11 -16 -14 -4','#08362e'),f'translate({px} {py})')
    e+=oval(px+.4,py-.6,pupil,14.1 if wide else 12.6,'#070b15')
    e+=oval(px-3.5,py-8,2.9,3.3,'#fffefb')
    e+=oval(px+2,py-5.2,1.05,1.02,'#d7ffff')
    e+=path(f'M{px-5} {py+12} l-1 2.6 M-14 4 Q-14 9 -10 11','none','#fffde8',1.15)
    if mood!='bored':
        e+=group(fill('M-20 -6 C-14 -25 8 -29 20 -11 L26 -6 Q21 -8 19 -5 C13 -23 -11 -26 -20 -6','#07080d'),f'scale({side} 1)')
    if mood=='bored':
        e+=fill('M-24 -3 Q-1 -12 24 -5 L24 -24 H-24Z',FUR)
        e+=path('M-21 -4 Q0 -11 21 -6','none','#06070d',2.6)
    return group(e,f'scale({size})')


def muzzle(turn,happy,hat):
    x=31*turn
    y=5 if happy else 29
    f=fill('M-10 0 Q-6 -14 -1 -16 Q6 -15 9 -2 L7 3Z','#222632')
    f+=path('M-9 0 Q-3 -4 6 -2 Q10 -2 8 2 L2 8 Q0 10 -3 7 L-9 2Z','#251e27','#0a0910',1.1)
    f+=fill('M-8 0 Q-4 -5 6 -2 L8 0 Q0 -2 -8 1Z','#62505a')
    f+=fill('M-8 2 Q-4 1 -3 6Z M7 1 Q3 3 3 6Z','#06070b')
    if hat:
        f+=path('M-9 14 Q-10 31 0 31 Q10 30 9 14Z','#ff919b',INK,2)+path('M0 16 V24','none','#c64b67',1.3)
    if happy:
        f+=path('M0 8 L-1 17 L-11 23 M-1 17 L7 24','none',INK,1.9)
    else:
        f+=path('M0 8 L0 13 Q-8 21 -18 16 M0 13 Q6 21 14 15','none','#080910',1.75)
    return group(f,f'translate({x} {y}) rotate({turn*7})')


def whiskers(turn,happy):
    f=''
    for side in (-1,1):
        # long lateral whiskers and a few fine forehead hairs, separate from the eyes
        lines=''
        for i,(q,end) in enumerate([(-18,-9),(-7,3),(3,22),(8,32)]):
            x=22+turn*side*28
            y=(16 if happy else 29)+i*3
            tip=112-(i*3)+turn*side*8
            lines+=hairline(x,y,(x+tip)*.54,y+q,tip,y+end,1.2 if i<2 else .95,'#666571')
        f+=group(lines,f'scale({side} 1)',.82)
        # Mirror the same fine spray about the turned face's centre line.
        tuft=''
        for i,(dx,height,width) in enumerate([(1,17,1.05),(6,27,1.25),(10,21,1.1),(14,14,.95)]):
            x,y=21+i*2.5,-31+i%2
            tuft+=hairline(x,y,x+dx*.23,y-height*.57,x+dx,y-height,width,'#a8a8b4')
        f+=group(tuft,f'translate({turn*21} 0) scale({side} 1)',.87)
    return f


def face(x,y,mood='alert',scale=1,angle=0,flat=False,hat=False,turn=0):
    happy=mood=='happy'
    ears=''
    for side in (-1,1):
        rot=(28 if flat else 0)+turn*side*10
        ears+=group(ear(),f'scale({side} 1) rotate({rot} 53 -43)')
    # Sides, temples and chin are built with separate comb directions.
    skull='M-76 -27 C-68 -46 -44 -61 -19 -63 '
    skull+=comb([(-19,-63),(1,-65),(28,-65),(50,-54)],19,2.45)
    skull+=' Q71 -42 78 -24 '
    skull+=comb([(78,-24),(97,18),(80,44),(50,56)],30,2.35,11)
    skull+=comb([(50,56),(28,66),(14,66),(0,66)],14,1.8,31)
    skull+=comb([(0,66),(-26,65),(-59,57),(-76,37)],21,2,30,-1)
    skull+=comb([(-76,37),(-91,18),(-86,-11),(-76,-27)],25,2.35,8,-1)+'Z'
    f=ears+path(skull,FUR,INK,1.4)
    # Sculpt the lower face with a solid shadow cut and short feathered edges.
    d='M-80 20 Q-76 42 -49 52 Q-23 64 1 65 Q48 66 69 40 Q51 54 29 55 '
    d+=comb([(29,55),(-9,60),(-57,46),(-80,20)],26,-2.8,19,-1)
    f+=fill(d,SHADOW)
    d='M-44 -54 Q-3 -72 38 -58 L47 -54 Q31 -57 23 -55 '
    d+=comb([(23,-55),(1,-56),(-26,-56),(-44,-54)],18,3,7)
    f+=fill(d,'#2b303c')
    f+=fill('M-42 -56 Q-30 -60 -14 -62 L-24 -59 L-19 -59 L-29 -57 L-27 -59Z','#484951')
    for s in (-1,1):
        tuft='M76 -26 Q87 -4 83 13 L78 24 L79 15 L74 21 L78 4 '
        tuft+=comb([(78,4),(79,-9),(76,-16),(70,-29)],11,-3,25)
        flock=fill(tuft,LIT if s<0 else '#282b36')
        for i in range(7):
            yy=-31+5*i
            xx=64+1.4*i
            flock+=hairline(xx,yy,xx+5,yy+5,xx+4+(i%3),yy+11-i%2*3,1.45,'#303542')
        for i in range(8):
            xx=55+i*2.4
            yy=39-i*1.7
            flock+=hairline(xx,yy,xx-4,yy+6,xx-13,yy+7+i%3,1.8,'#141821')
        f+=group(flock,f'scale({s} 1)')
    for s in (-1,1):
        ex=(32*s+turn*(23 if s<0 else 21))
        ey=(-4 if happy else 4)+turn*s*1.7
        sx=1+turn*(.025 if s<0 else -.26)
        f+=group(eye(mood,s,turn),f'translate({ex} {ey}) rotate({-s*(6 if not happy else -7)}) scale({sx} 1)')
    f+=muzzle(turn,happy,hat)
    f+=whiskers(turn,happy)
    if hat:
        f+=banana()
    return group(f,f'translate({x} {y}) rotate({angle}) scale({scale})')

def banana():
    h=path('M-77 -20 Q-94 -74 -56 -89 Q-29 -99 -10 -91 L-4 -106 L9 -105 L12 -90 Q67 -94 81 -61 Q95 -23 74 -14 Q58 -40 21 -41 Q-29 -52 -77 -20Z','url(#yellow)','#5f3828',3)
    h+=path('M-7 -101 L-6 -111 L10 -109 L10 -100Z','#69402a','#5f3828')
    h+=path('M-5 -88 Q-63 -89 -93 -52 Q-103 -40 -119 -43 Q-99 -12 -65 -39 Q-38 -65 -5 -88Z','url(#yellow)','#864c22')
    h+=path('M4 -89 Q42 -64 44 -36 Q58 -8 93 -10 Q69 -34 65 -56 Q56 -84 4 -89Z','url(#yellow)','#864c22')
    h+=path('M-15 -83 Q-44 -78 -68 -56 M22 -81 Q50 -71 54 -54','none','#fff3aa',4)
    return h+star(-12,-64,11,'#fff8ce')


