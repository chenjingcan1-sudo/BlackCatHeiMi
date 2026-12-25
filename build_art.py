"""Build desktop sprites, preview and app icon from our parametric artwork."""
from io import BytesIO
from pathlib import Path
import os
from zipfile import ZipFile
from struct import pack

from PIL import Image,ImageFilter,ImageDraw,ImageFont,ImageChops
from resvg_py import svg_to_bytes
from artwork import svg,MODES,TYPES
from layout import WIDTH,HEIGHT,KEYS,POSITIONS,REPRESENTATIVE
from motion import depths

assets=Path('assets')
assets.mkdir(exist_ok=True)
bold=str(Path(os.environ['WINDIR'])/'Fonts'/'arialbd.ttf')

def draw(mode,index=0,side=1,gesture=0,key=None):
    data=svg_to_bytes(svg_string=svg(mode,index,side,gesture,key),zoom=2,
                      skip_system_fonts=True,font_files=[bold])
    cat=Image.open(BytesIO(data)).convert('RGBA')
    mask=cat.getchannel('A')
    bounds=mask.getbbox()
    if min(bounds[0],bounds[1],cat.width-bounds[2],cat.height-bounds[3])<10:
        raise ValueError(('margin',mode,index,side,gesture,bounds))
    rim=Image.new('RGBA',cat.size,'#fffefa')
    for dx,dy in ((1,0),(0,1)):
        for step in (1,2,4):
            mask=ImageChops.lighter(mask,ImageChops.lighter(
                ImageChops.offset(mask,step*dx,step*dy),ImageChops.offset(mask,-step*dx,-step*dy)))
    rim.putalpha(mask.filter(ImageFilter.GaussianBlur(.85)))
    rim.alpha_composite(cat)
    return rim

def build_strokes():
    """Store only changing areas relative to the pose's normal frame."""
    with ZipFile(assets/'strokes.zip','w') as bank:
        for k in KEYS:
            if k==REPRESENTATIVE[k.pose]:
                continue
            # 0, 1, 2, 3 are the unique depths of a normal stroke.
            for i in range(0 if k.panel else 1,4):
                frame=draw(k.pose,i,key=k)
                with Image.open(assets/f'{k.pose}_{k.side}_{i}.png') as base:
                    bounds=ImageChops.difference(base,frame).getbbox(alpha_only=False)
                if bounds:
                    data=BytesIO()
                    frame.crop(bounds).save(data,format='PNG',compress_level=2)
                    bank.writestr(f'{k.slot}-{i}',pack('<HH',*bounds[:2])+data.getvalue())


def render():
    for mode in MODES:
        count=len(depths(mode)) if mode in TYPES else 1
        for i in range(count):
            for side in ([1,-1] if mode=='rush' else [1]):
                draw(mode,i,side).save(assets/f'{mode}_{side}_{i}.png')
        for g in (1,2):
            draw(mode,gesture=g).save(assets/f'{mode}_click{g}.png')
    icon=draw('look').crop((140,10,580,450))
    icon.save(assets/'cat.ico',sizes=[(s,s) for s in (16,24,32,48,64,128,256)])
    build_strokes()

def save_gif(file,frames,ms):
    samples=Image.new('RGB',(frames[0].width,frames[0].height*len(frames[::5])))
    for n,frame in enumerate(frames[::5]):
        samples.paste(frame,(0,n*frame.height))
    palette=samples.quantize(196)
    more=samples.quantize(60,method=Image.Quantize.MAXCOVERAGE)
    palette.putpalette(palette.getpalette()[:588]+more.getpalette()[:180])
    ready=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames]
    ready[0].save(file,save_all=True,append_images=ready[1:],duration=ms,loop=0,optimize=True)


def preview():
    from struct import unpack_from
    with ZipFile(assets/'strokes.zip') as bank:
        patches={name:bank.read(name) for name in bank.namelist()}

    def pose(key,i):
        index=depths(key.pose).index(depths(key.pose)[i])
        with Image.open(assets/f'{key.pose}_{key.side}_{index}.png') as src:
            out=src.copy()
        patch=patches.get(f'{key.slot}-{index}')
        if patch:
            out.paste(Image.open(BytesIO(patch[4:])),unpack_from('<HH',patch))
        return out

    def paste(im,cat,x,y,w):
        thumb=cat.resize((w,round(w*HEIGHT/WIDTH)),Image.Resampling.LANCZOS)
        im.paste(thumb,(x,y),thumb)

    font=ImageFont.truetype('msyhbd.ttc',18)
    colors=('#b9e2ca','#ffe1ad','#add6f6','#e5d8fa','#ffcdbf')
    frames=[]
    for i in (0,1,2,3,4,4,4,5,6,6,6):
        frame=Image.new('RGB',(1080,352),'#faf7f0')
        pen=ImageDraw.Draw(frame)
        for j,(scan,caption) in enumerate([(0x1e,'A   左爪'),(0x30,'B   尾尖'),(0x26,'L   右爪')]):
            x=j*360
            pen.rounded_rectangle((x+4,4,x+356,348),20,fill=colors[j])
            paste(frame,pose(POSITIONS[scan],i),x,6,360)
            pen.text((x+180,322),caption,font=font,fill='#252331',anchor='mm')
        frames.append(frame)
    frames[3].save('zones.png')
    save_gif('contact.gif',frames,85)

    actions=[('rush','左爪'),('tail','尾巴代打'),('work','右爪'),('lazy','闭眼伸爪'),('bonk','脑袋打字')]
    resting=[('box','强行装箱'),('hat','香蕉帽猫'),('loaf','黑猫面包'),('stare','深渊凝视'),('sleep','关机睡觉')]
    sheet=Image.new('RGB',(1450,590),'#faf7f0')
    pen=ImageDraw.Draw(sheet)
    for j,(mode,caption) in enumerate(actions+resting):
        x,y=j%5*290,j//5*295
        pen.rounded_rectangle((x+4,y+4,x+286,y+291),20,fill=colors[j%5])
        if mode in TYPES:
            img=pose(REPRESENTATIVE[mode],depths(mode).index(1))
        else:
            img=Image.open(assets/f'{mode}_1_0.png')
        paste(sheet,img,x+5,y+5,280)
        pen.text((x+145,y+261),caption,font=font,fill='#252331',anchor='mm')
    sheet.save('preview.png')
    seq=[]
    for scan in [0x1e,0x1f,0x30,0x15,0x26,0x19,0x1c,0x39,0x14b,0x47]:
        k=POSITIONS[scan]
        for i in range(len(depths(k.pose))):
            im=Image.new('RGB',(432,368),'#e5f1ee')
            paste(im,pose(k,i),0,0,432)
            seq.append(im)
    save_gif('typing.gif',seq,85)


if __name__=='__main__':
    render()
    preview()

