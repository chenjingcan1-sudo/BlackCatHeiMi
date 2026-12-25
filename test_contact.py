"""End-to-end checks on exported art, using only synthesized key positions."""
import unittest

from PIL import Image
from PySide6.QtWidgets import QApplication
from artwork import strike
from behavior import Behavior
from desktop import ASSETS, FrameBank
from motion import depths
from layout import KEYS, MAIN, AUX, POSITIONS, WIDTH, HEIGHT, physical_key


class Contact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.bank=FrameBank()

    def test_geometry(self):
        self.assertEqual(len(KEYS),104)
        for layout in MAIN,AUX:
            for k in layout:
                for other in layout:
                    if k!=other:
                        self.assertTrue(abs(k.x-other.x)>=(k.span+other.span)/2 or
                                        abs(k.y-other.y)>=(k.height+other.height)/2,(k,other))
        for k in KEYS:
            for t in depths(k.pose):
                down,tip=strike(k,t)
                if t==1:
                    self.assertIs(down,k)
                    self.assertEqual(tip,k.surface(True))
                else:
                    self.assertIsNone(down)
                    self.assertLess(tip[1],k.surface(False)[1])

    def test_all_contact_pixels(self):
        for key in KEYS:
            with self.subTest(key=key):
                b=Behavior(0)
                b.key(0,key)
                name=b.frame(.095)
                self.assertTrue(b.contact)
                img=self.bank.get(name,b.patch).toImage()
                x,y=(round(v*2) for v in key.surface(True))
                self.assertLess(img.pixelColor(x,y-1).red(),90)
                self.assertGreater(img.pixelColor(x,y).red(),155)
                # Test the colored key field below the legend across the actual cap.
                # Count a strip so a descender or bracket cannot hide the sample.
                def orange(cap):
                    return sum(img.pixelColor(round(2*cap.x)+dx,round(2*cap.y+14)).getRgb()[:3]==(255,153,53)
                               for dx in range(-10,11,2))>=4
                self.assertEqual([k for k in (AUX if key.panel else MAIN) if orange(k)],[key])
                b.frame(.5)
                self.assertIsNone(b.cap)
                self.assertIsNone(b.patch)

    def test_no_clipping(self):
        for name in self.bank.base:
            with Image.open(ASSETS/name) as im:
                self.assertEqual(im.size,(2*WIDTH,2*HEIGHT))
                x,y,r,d=im.getbbox()
                self.assertGreater(min(x,y,im.width-r,im.height-d),0,name)

    def test_real_key_layout(self):
        for scan,letters in [(0x10,'QWERTYUIOP'),(0x1e,'ASDFGHJKL'),(0x2c,'ZXCVBNM'),(2,'1234567890')]:
            for i,letter in enumerate(letters):
                self.assertEqual(physical_key(scan+i,0,0).label,letter)
                self.assertIsNone(physical_key(scan+i,1,0))
        self.assertEqual(physical_key(0x1c,0,13).label,'Enter')
        self.assertEqual(physical_key(0x1c,2,13).label,'Ent')
        self.assertEqual(physical_key(0x48,2,0).label,'Up')
        self.assertEqual(physical_key(0x48,0,0).label,'8')
        self.assertIsNone(physical_key(0x2a,2,255))
        for code,k in POSITIONS.items():
            with self.subTest(code=code):
                self.assertIs(physical_key(code&255,(code>>8)*2,0),k)

    def test_bursts_in_order(self):
        for spacing in (0,.02,.05,.085,.12,.2):
            b=Behavior(0)
            expected=[POSITIONS[code] for code in [0x1e,0x30,0x26,0x39,0x1c,0x30,0x30,0x11c,0x20]]
            seen=[]
            i=0
            for n in range(500):
                t=n*.006
                while i<len(expected) and t>=i*spacing:
                    b.key(t,expected[i])
                    i+=1
                b.frame(t)
                if b.contact and b.contact_at==t:
                    seen.append(b.cap)
            self.assertEqual(expected,seen)
            self.assertFalse(b.pending)
            self.assertIsNone(b.cap)



