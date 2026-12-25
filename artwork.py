from functools import lru_cache
from html import escape
from layout import MAIN, AUX, REPRESENTATIVE, WIDTH, HEIGHT, ROW
from motion import TYPING as TYPES, RESTING as REST, depths
from cel import (INK, FUR, LIT, SHADOW, DEFS, path, fill, rect, oval, star,
                 group, comb, hairline, face)


def strike(key,t):
    if key is None:
        return None,None
    mode=key.pose
    pressed=t==1
    x,y=key.surface(pressed)
    # Interpolate from a shared lifted position for each pose to each individual cap.
    home={'lazy':(207,187),'work':(265,184),'rush':(88,184),
          'tail':(143,164),'bonk':(180,193)}[mode]
    return (key if pressed else None),(home[0]+(x-home[0])*t,home[1]+(y-home[1])*t)


def legend(label,x,y,size,color):
    return (f'<text x="{x}" y="{y+size*.35}" fill="{color}" text-anchor="middle" '
            f'font-family="Arial" font-weight="700" font-size="{size}">{escape(label)}</text>')


@lru_cache(maxsize=2)
def keyboard(panel=False):
    board=rect(23,202,314,94,10,'#b78062','#301d2a',2.5)
    board+=rect(23,193,314,97,9,'#ffdda9','#49313a',2.3)
    board+=rect(28,196,304,92,5,'#795244')
    for k in AUX if panel else MAIN:
        board+=cap(k,False)
    if panel:
        board+=rect(184,197,1.5,90,.75,'#efbe84')
        board+=legend('NUM',290,204,9,'#ffdc98')
        board+=star(215,250,6,'#ffe58e')
    return board


def cap(k,down):
    x,y=k.center
    w,h=k.span,k.height
    left=x-w/2
    top=y-h/2
    accent=len(k.label)>1 or k.label in ('+','-','*','/')
    if k.label.startswith('F') and k.label[1:].isdigit():
        accent=5<=int(k.label[1:])<=8
    if down:
        board=rect(left-.5,top-.5,w+1,h+3.5,2.6,'#e35e20','#ffbf31',.8)
    else:
        board=rect(left,top,w,h+2.3,2.7,'#c2854b' if accent else '#c09880')
    cy=y+2*int(down)
    board+=rect(left,cy-h/2,w,h,2.5,'#ff9935' if down else '#ffdc7c' if accent else '#fff4d9')
    board+=path(f'M{left+2} {cy-h/2+1} h{w-4}','none','#fff9de',.8)
    if k.label=='Space':
        board+=star(x,cy+1,5,'#fffbe4','#b36b2a')
    else:
        size=min(10.4,(w-1)/(len(k.label)*.62))
        board+=legend(k.label,x,cy+.15,size,'#43182a' if down else '#634138')
    return board


def feedback(key):
    x,y=key.center
    # Small side marks leave the actual legend visible.
    d=''
    for s in (-1,1):
        r=min(18,key.span*.5+1)
        d+=group(path(f'M{r} 1 l4 -3 M{r} 5 l4 2','none','#ae4319',3)+
                 path(f'M{r} 1 l4 -3 M{r} 5 l4 2','none','#ffdf55',1.7),f'scale({s} 1)')
    return group(d,f'translate({x} {y})')

def body(cx,cy,w,h):
    d='M-100 8 '
    d+=comb([(-100,8),(-100,-57),(-61,-101),(-2,-99)],41,2.25,7,-1)
    d+=comb([(-2,-99),(57,-100),(99,-61),(100,1)],36,2.25,13)
    d+=' Q102 93 36 96 L-30 96 Q-100 96 -100 8Z'
    f=path(d,'#181c25',INK,1.7)
    rim='M-93 -27 Q-77 -88 -16 -96 '
    rim+=comb([(-16,-96),(-51,-88),(-78,-60),(-93,-27)],17,4,12)
    f+=fill(rim,'#2b303a')
    for i in range(15):
        u=i/15
        x=-79+47*u
        y=-45-34*u**.6+3*(i%3)
        f+=hairline(x,y,x-6,y+6,x-9+i%4,y+12-i%3,1.9,'#242935')
    for i in range(12):
        u=i/12
        x=55+32*u
        y=-70+41*u**1.6+3*(i%3)
        f+=hairline(x,y,x+6,y+4,x+9-i%4,y+12,1.8,'#252a34')
    bottom='M-97 30 Q-88 92 -30 95 H36 Q94 91 98 22 '
    bottom+=comb([(98,22),(79,54),(42,65),(5,64)],24,4,4,-1)
    bottom+=comb([(5,64),(-30,64),(-76,60),(-97,30)],25,4)
    f+=fill(bottom,SHADOW)
    return group(f,f'translate({cx} {cy}) scale({w/100} {h/100})')


def paw(x,y,tipx,tipy,pressed=False):
    """The central toe has a horizontal tangent at the requested contact."""
    flip=1 if tipx>=x else -1
    a,b=-abs(tipx-x),y-tipy
    reach=-a
    wide=reach>75
    # Upper arm and forearm move around the shoulder, with a short round paw.
    left=(a-16,b+1)
    elbow=(a-12,b*.27) if wide else (a-21,b*.52)
    right=(a+17,b-7)
    forearm=comb([left,elbow,(-25,-25),(-20,-14)],16 if wide else 10,-1.8,16)
    d=f'M{left[0]} {left[1]} '+forearm
    d+=' C-19 -5 -15 -1 -8 -3 Q-6 -1 0 -1 Q7 -1 9 -4 C19 -3 23 -12 19 -23 '
    d+=comb([(19,-23),(14,-35),((a+30)*.59,b*.73-14),right],17 if wide else 9,-1.7,9,-1)
    f=path(d,FUR,INK,2)
    f+=fill(f'M{a-15} {b+1} l3 -4 2 2 5 -5 2 3 6 -4 0 2 6 -4 4 3 3 -1 L{a+15} {b-6}Z',FUR)
    shade=f'M{a-15} {b+2} Q{elbow[0]} {elbow[1]} -21 -17 Q-16 -3 -8 -4 Q0 1 9 -5 Q21 -6 19 -20 Q15 -9 7 -11 Q2 -7 -5 -10 '
    shade+=comb([(-5,-10),(-22,-11),(a+6,b*.6),(a-15,b+2)],26 if wide else 14,3.2,14)
    f+=fill(shade,SHADOW)
    for i in range(7):
        u=.27+i*.048
        xx=a*u+(i%3)*2
        yy=b*u-18+(i%3)*2
        f+=hairline(xx,yy,xx+3,yy+2,xx+(10 if wide else 4),yy+(3 if wide else 8),1.65,'#262c37')
    f+=path('M-8 -3 Q-13 -10 -10 -16 M9 -4 Q12 -10 8 -16','none',INK,1.6)
    f+=fill('M-8 -26 Q-1 -31 8 -26 L6 -26 L10 -24 L4 -25 L6 -23 L-2 -26 L0 -24Z','#303441')
    if pressed:
        f+=path('M-6 -3 Q0 -.8 6 -3','none','#ffb355',1.15,.9)
    return group(f,f'translate({tipx} {tipy}) scale({flip} 1)')


def tail(tipx,tipy,pressed):
    # The root stays fixed. A vertical terminal tangent places the
    # lower apex of the rounded tail exactly over the switch center.
    d=f'M57 152 C14 160 13 242 67 237 C113 232 {tipx-46} {tipy-70} {tipx-13} {tipy-44} Q{tipx} {tipy-35} {tipx} {tipy-14}'
    f=path(d,'none',INK,28)+path(d,'none',FUR,23.7)
    f+=fill('M36 178 Q19 234 72 245 Q50 251 34 229 Q21 210 36 178Z',SHADOW)
    f+=path('M38 177 Q35 183 34 191','none',LIT,2.8)
    f+=group(fill('M-6 -39 Q8 -31 9 -12 L5 -21 L6 -16 L1 -24 L2 -20Z',LIT),f'translate({tipx} {tipy})')
    if pressed:
        f+=path(f'M{tipx-5} {tipy-3} q5 2 10 0','none','#ffb355',1.15)
    return f


def typing(mode,t,side,blink=False,tilt=0,key=None):
    key=key or REPRESENTATIVE.get(mode)
    down,tip=strike(key,t)
    board=keyboard(bool(key and key.panel))
    if down:
        board+=cap(down,True)

    def head(x,y,m,s=1,a=0,flat=False,turn=0):
        return face(x,y,'blink' if blink else m,s,a+tilt,flat,turn=turn)

    if mode=='tail':
        out=body(130,145,106,81)
        out+=path('M47 142 C66 100 139 119 132 175 Q135 191 164 196 L155 206 L79 206',FUR,SHADOW,2)
        out+=paw(206,169,265,202)
        out+=head(231,134,'bored',.88,1,turn=.64)+board+tail(*tip,bool(down))
    elif mode=='lazy':
        out=body(128,160,106,82)+paw(196,161,267,192)
        out+=head(142,112,'happy',.86,7-t*2,turn=.68)
        out+=board+paw(95+max(0,tip[0]-258)*.43,151,*tip,bool(down))
    elif mode=='work':
        out=body(172,144,124,96)+paw(79,143,78,193)
        out+=board+paw(259,138,*tip,bool(down))
        out+=head(162+1.8*t,126+2*t,'alert',.98,6+2*t,turn=.93)
    elif mode=='rush':
        out=body(180,144,116,88)+paw(269,126,262+5*t,190-12*t)
        out+=board+paw(91,126,*tip,bool(down))
        out+=head(180-2*t,123+5*t,'wow',1,-3*t,True)
    elif mode=='bonk':
        out=body(180,148,113,81)+paw(91,154,86,193)+paw(269,154,274,193)
        out+=board
        out+=head(tip[0],tip[1]-67,'sleep' if t>0 else 'wow')
        if t<0:
            out+=star(272,61,12)+star(295,82,7)
    else:
        out=body(180,140,115,90)+paw(91,151,86,192)+paw(269,151,274,192)
        out+=head(180,125,'up',1,-4,turn=.12)+board
    if down:
        out+=feedback(down)
    return out

def resting(mode,blink=False,tilt=0):
    def head(x,y,m,s=1,a=0,hat=False):
        return face(x,y,'blink' if blink else m,s,a+tilt,False,hat)
    if mode=='box':
        out=path('M96 185 L128 159 L228 159 L265 185Z','#945335')
        out+=body(180,160,125,61)
        out+=path('M96 183 L264 183 L251 259 L108 259Z','url(#kraft)','#543037',3)
        out+=path('M103 186 L257 186 L277 204 L82 204Z','#ffd39c','#653937',2.4)
        out+=path('M165 206 H195 V252 L190 248 L185 252 L179 248 L174 251 L165 248Z','#ffe4aa','none')
        out+=star(226,231,13,'#fff1c1')
        out+=paw(83,145,85,219)+paw(276,145,274,219)
        out+=head(180,134,'bored',1.04,-3)
    elif mode=='hat':
        out=body(181,193,77,61)+paw(131,196,128,257)+paw(230,196,233,257)
        out+=head(178,142,'hat',1.07,7,True)
    elif mode=='loaf':
        out=body(168,174,132,79)
        out+=head(226,152,'alert',.97,-6)
        out+=path('M60 220 Q81 250 153 244','none','#10111b',8)
    elif mode=='stare':
        out=body(182,189,120,63)+head(180,170,'stare',1.11)
        out+=path('M56 207 Q62 184 112 190 Q190 181 252 190 Q299 187 304 207 Q313 251 260 252 L110 252 Q47 252 56 207Z','#fff0d4','#532f38',3)
        out+=path('M62 213 Q180 202 298 211 M68 231 Q180 221 292 229','none','#ff996e',8)
        out+=path('M61 221 Q180 210 299 219','none','#c06b94',2)
    else:
        out=rect(42,173,271,84,34,'#ffe799','#6c4438',3)
        for i in range(6):
            out+=star(69+i*43,237-(i%2)*11,12)
        out+=body(185,139,111,100)
        out+=head(125,157,'sleep',.88,-27)
        d='M277 142 C292 237 126 263 82 183'
        out+=path(d,'none',INK,36)+path(d,'none','#232632',30)
        out+=path('M260 178 C234 220 139 232 102 194','none','#404251',2)
        out+=group(path('M0 0 H11 L1 12 H12 M18 -18 H32 L18 -3 H33','none','#8777aa',4),'translate(52 88) rotate(-8)')
    return out

MODES=TYPES+REST+('look',)
def svg(mode,index=0,side=1,gesture=0,key=None):
    blink=gesture==1
    tilt=9 if gesture else 0
    if mode in REST:
        content=group(resting(mode,blink,tilt),'translate(0 26)')
    else:
        content=typing(mode,depths(mode)[index],side,blink,tilt,key)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">{DEFS}<g stroke-linecap="round" stroke-linejoin="round">{content}</g></svg>'



