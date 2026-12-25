"""US ANSI keyboard geometry, in 360 x 306 design units.

The input boundary resolves physical positions to the immutable Key objects
below. Labels are artwork on the caps and never come from a text API.
"""
from dataclasses import dataclass

WIDTH,HEIGHT=360,306
PITCH=20
ROW=15
TOP=205


@dataclass(frozen=True,slots=True)
class Key:
    slot: int
    label: str
    x: float
    y: float
    span: float
    height: float
    zone: str
    panel: bool

    @property
    def center(self):
        return self.x,self.y

    def surface(self,pressed):
        # The toe touches the back of the depressed cap so its glyph remains legible.
        return self.x,self.y-self.height/2+2+2*int(pressed)

    @property
    def pose(self):
        if self.label=='Space':
            return 'bonk'
        if self.zone=='left':
            return 'rush'
        if self.zone=='middle':
            return 'tail'
        if self.label in ('Enter','Back','Shift','Ctrl','Alt','Win','Menu','Ent'):
            return 'lazy'
        return 'work'

    @property
    def side(self):
        return -1 if self.zone=='left' else 1


# Extended scan positions add 0x100. Pause has a separate position.
POSITIONS={}
def add(code,label,row,start,width=1,height=1,panel=False,zone=None):
    x=30+(start+width/2)*PITCH
    y=TOP+(row+(height-1)*.5)*ROW
    if not zone:
        zone='left' if x<140 else 'middle' if x<=204 else 'right'
    assert code not in POSITIONS
    POSITIONS[code]=Key(len(POSITIONS),label,x,y,width*PITCH-1.5,
                        height*ROW-3,zone,panel)


def line(row,start,code,labels):
    for offset,label in enumerate(labels):
        add(code+offset,label,row,start+offset)


add(1,'Esc',0,0)
for i in range(12):
    code=0x3b+i if i<10 else 0x57+i-10
    add(code,'F'+str(i+1),0,2+i+i//4*.5)
add(0x29,chr(96),1,0)
line(1,1,2,'1234567890-=')
add(0x0e,'Back',1,13,2)
add(0x0f,'Tab',2,0,1.5)
line(2,1.5,0x10,'QWERTYUIOP[]')
add(0x2b,chr(92),2,13.5,1.5)
add(0x3a,'Caps',3,0,1.75)
line(3,1.75,0x1e,"ASDFGHJKL;'")
add(0x1c,'Enter',3,12.75,2.25)
add(0x2a,'Shift',4,0,2.25)
line(4,2.25,0x2c,'ZXCVBNM,./')
add(0x36,'Shift',4,12.25,2.75)
for i,(code,name) in enumerate([(0x1d,'Ctrl'),(0x15b,'Win'),(0x38,'Alt'),
                               (0x138,'Alt'),(0x15c,'Win'),(0x15d,'Menu'),(0x11d,'Ctrl')]):
    add(code,name,5,i*1.25+(6.25 if i>=3 else 0),1.25)
add(0x39,'Space',5,3.75,6.25)

# When an auxiliary key is pressed, the right side flips to the
# navigation and numeric pad, without changing the scale of any key.
for row,items in enumerate([
        [(0x137,'Prt'),(0x46,'Scr'),(0x245,'Pau')],
        [(0x152,'Ins'),(0x147,'Hm'),(0x149,'PgU')],
        [(0x153,'Del'),(0x14f,'End'),(0x151,'PgD')],
        [],[None,(0x148,'Up')],
        [(0x14b,'Left'),(0x150,'Dn'),(0x14d,'Rt')]]):
    for col,item in enumerate(items):
        if item:
            add(*item,row,7.8+col,panel=True,zone='right')
for row,items in enumerate([
        [(0x45,'Num'),(0x135,'/'),(0x37,'*'),(0x4a,'-')],
        [(0x47,'7'),(0x48,'8'),(0x49,'9'),(0x4e,'+')],
        [(0x4b,'4'),(0x4c,'5'),(0x4d,'6')],
        [(0x4f,'1'),(0x50,'2'),(0x51,'3'),(0x11c,'Ent')],
        [(0x52,'0'),None,(0x53,'.')]],1):
    for col,item in enumerate(items):
        if item:
            add(*item,row,11+col,2 if item[1]=='0' else 1,
                2 if item[1] in ('+','Ent') else 1,panel=True,zone='right')

KEYS=tuple(POSITIONS.values())
assert len(KEYS)==104
MAIN=tuple(k for k in KEYS if not k.panel)
AUX=tuple(k for k in KEYS if k.panel or k.x+k.span/2<=181)
REPRESENTATIVE={'rush':POSITIONS[0x1e], 'work':POSITIONS[0x26],
                'lazy':POSITIONS[0x1c], 'tail':POSITIONS[0x30],
                'bonk':POSITIONS[0x39]}


def physical_key(scan,flags,virtual):
    """Return a physical cap only, dropping break, overrun and fake packets."""
    if flags&1 or virtual==255 or scan==255:
        return None
    if virtual==0x13 or (flags&4 and scan in (0x1d,0x45)):
        return POSITIONS[0x245]
    if virtual==0x2c:
        return POSITIONS[0x137]
    if virtual==0x90:
        return POSITIONS[0x45]
    return POSITIONS.get(scan | (0x100 if flags&2 else 0))

