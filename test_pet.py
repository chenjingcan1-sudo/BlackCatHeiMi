import ctypes as c
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import Qt, QEvent, QPoint, QPointF, QRect
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtGui import QMouseEvent

from behavior import Behavior,TYPING,RESTING
import windows_input as win
from layout import POSITIONS
from desktop import (Pet,ASSETS,settings,DEFAULTS,pet_size,relative_position,
                     desktop_position)


class Timing(unittest.TestCase):
    def test_zones(self):
        b=Behavior(0)
        for i,(scan,mode) in enumerate([(0x1e,'rush'),(0x30,'tail'),(0x26,'work'),(0x1c,'lazy'),(0x39,'bonk')]):
            b.key(i,POSITIONS[scan])
            b.frame(i+.095)
            self.assertTrue(b.contact)
            self.assertEqual(b.mode,mode)
            b.frame(i+.5)

    def test_cancel(self):
        b=Behavior(0)
        for code in (0x1e,0x30,0x26):
            b.key(.1,POSITIONS[code])
        b.clear()
        self.assertFalse(b.pending)
        self.assertIsNone(b.cap)
        self.assertEqual(b.frame(.3),'look_1_0.png')

    def test_idle(self):
        b=Behavior(0)
        b.key(1,POSITIONS[0x1e])
        b.frame(1.08)
        b.frame(1.4)
        self.assertEqual(b.frame(5.99),'rush_-1_0.png')
        self.assertEqual(b.frame(6),'look_1_0.png')
        choice=b.frame(31)
        self.assertIn(b.mode,RESTING[:-1])
        self.assertEqual(choice,b.frame(180.99))
        self.assertEqual(b.frame(181),'sleep_1_0.png')
        b.key(185,POSITIONS[0x30])
        self.assertEqual(b.mode,'tail')
        b.shuffle(185.2)
        self.assertNotEqual(b.mode,'tail')
        b.key(186,POSITIONS[0x30])
        self.assertEqual(b.mode,'tail')
        b.frame(186.1)
        b.frame(186.4)
        b.click(187)
        self.assertIn('click1',b.frame(187.1))
        self.assertIn('click2',b.frame(187.2))
        self.assertNotIn('click',b.frame(187.7))

    def test_all_assets(self):
        b=Behavior(0)
        for m in TYPING+RESTING+('look',):
            for side in (-1,1):
                b.mode,b.side,b.stroke=m,side,0
                b.clicked=-100
                for i in range(75):
                    self.assertTrue((ASSETS/b.frame(i*.01)).is_file())
                b.click(1)
                for t in (1.1,1.4):
                    self.assertTrue((ASSETS/b.frame(t)).is_file())

    def test_privacy(self):
        buf=c.create_string_buffer(64)
        h=c.sizeof(win.RawHeader)
        win.RawHeader.from_buffer(buf).type=win.RIM_TYPEKEYBOARD
        self.assertFalse(win.cap_from_packet(buf,2**32-1))
        self.assertFalse(win.cap_from_packet(buf,h))
        c.c_ushort.from_buffer(buf,h).value=0x30
        self.assertIs(win.cap_from_packet(buf,h+16),POSITIONS[0x30])
        c.c_ushort.from_buffer(buf,h+2).value=1
        self.assertFalse(win.cap_from_packet(buf,h+16))
        win.RawHeader.from_buffer(buf).type=0
        self.assertFalse(win.cap_from_packet(buf,h+16))

    def test_prefs(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'preferences.json'
            p.write_text('{"oops"',encoding='utf8')
            self.assertEqual(settings(p),DEFAULTS)
            p.write_text('{"size":20,"top":false,"sound":true,"corner":"z"}',encoding='utf8')
            self.assertEqual(settings(p),dict(DEFAULTS,top=False))
            self.assertNotIn('sound',settings(p))
            for bad in ([.5],[-1,1],[False,.2],[0,.2,1],['x','y'],[1,1.01],None):
                p.write_text(json.dumps({'position':bad}),encoding='utf8')
                self.assertIsNone(settings(p)['position'])

    def test_free_position_bounds(self):
        for rect in (QRect(-1920,40,1920,1040),QRect(300,-880,1280,840),QRect(0,0,320,220)):
            size=pet_size(rect,360)
            start=rect.topLeft()
            end=start+QPoint(rect.width()-size.width(),rect.height()-size.height())
            for point in (start,start+QPoint(13,9),QRect(start,end).center(),end):
                coords=relative_position(rect,size,point)
                self.assertEqual(desktop_position(rect,size,dict(position=coords)),point)
            self.assertEqual(relative_position(rect,size,start-QPoint(90,90)),[0,0])
            self.assertEqual(relative_position(rect,size,end+QPoint(40,60)),[1,1])
            resized=pet_size(rect,540)
            self.assertTrue(rect.contains(QRect(desktop_position(rect,resized,dict(position=[.8,.6])),resized)))


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_ui(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'prefs.json'
            w=Pet(p,True)
            w.populate()
            w.populate()
            self.assertFalse(any('音效' in a.text() for a in w.menu.actions()))
            self.assertFalse((ASSETS/'tap.wav').exists())
            self.assertFalse(w.input.active)
            w.change('size',180)
            self.assertEqual(w.width(),180)
            self.assertEqual(settings(p)['size'],180)
            origin=w.pos()
            QTest.mousePress(w,Qt.LeftButton)
            QTest.mouseMove(w,w.rect().center()+QPoint(1,1))
            QTest.mouseRelease(w,Qt.LeftButton)
            self.assertEqual(w.pos(),origin)
            self.assertTrue(w.single.isActive())
            QTest.mouseDClick(w,Qt.LeftButton)
            QTest.mouseRelease(w,Qt.LeftButton)
            self.assertNotEqual(w.brain.mode,'look')
            self.assertFalse(w.single.isActive())
            w.change('corner','左上')
            self.assertNotEqual(w.pos(),origin)
            w.change('top',False)
            self.assertFalse(w.windowFlags() & Qt.WindowStaysOnTopHint)
            w.change('passthrough',True)
            self.assertTrue(w.windowFlags() & Qt.WindowTransparentForInput)
            w.change('passthrough',False)
            w.input.pulse.emit(POSITIONS[0x1c])
            self.assertEqual(w.brain.mode,'lazy')
            self.assertFalse(w.grab().isNull())
            w.stop()
            w.close()

    def mouse_at(self,pet,kind,point):
        # Dispatch Qt mouse events to the pet directly, with a fixed desktop
        # coordinate even when the pet has moved since the previous event.
        local=QPointF(point-pet.pos())
        button=Qt.NoButton if kind==QEvent.MouseMove else Qt.LeftButton
        held=Qt.NoButton if kind==QEvent.MouseButtonRelease else Qt.LeftButton
        event=QMouseEvent(kind,local,QPointF(point),button,held,Qt.NoModifier)
        QApplication.sendEvent(pet,event)

    def test_drag_and_restore(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'prefs.json'
            path.write_text('{"size":180,"sound":true,"corner":"左上","follow":false}',encoding='utf8')
            w=Pet(path,True)
            self.addCleanup(w.close)
            self.addCleanup(w.stop)
            area=w.screen().availableGeometry()
            offset=QPoint(63,50)
            start=w.pos()
            original=path.read_bytes()
            self.mouse_at(w,QEvent.MouseButtonPress,start+offset)
            self.mouse_at(w,QEvent.MouseMove,start+offset+QPoint(1,1))
            self.assertEqual(w.pos(),start)
            for delta in (QPoint(42,21),QPoint(185,97),QPoint(116,58)):
                self.mouse_at(w,QEvent.MouseMove,start+offset+delta)
                self.assertEqual(w.pos(),start+delta)
                self.assertEqual(path.read_bytes(),original)
            target=area.center()-offset
            self.mouse_at(w,QEvent.MouseButtonRelease,target+offset)
            self.assertEqual(w.pos(),target)
            self.assertFalse(w.single.isActive())
            self.assertEqual(w.brain.mode,'look')
            self.assertNotIn('sound',json.loads(path.read_text('utf8')))
            self.assertEqual(settings(path)['screen'],w.screen().name())
            self.assertFalse(settings(path)['follow'])
            self.assertIsNotNone(settings(path)['position'])
            restored=Pet(path,True)
            self.addCleanup(restored.close)
            self.addCleanup(restored.stop)
            self.assertEqual(restored.pos(),target)
            restored.change('top',False)
            restored.change('passthrough',True)
            restored.change('passthrough',False)
            self.assertEqual(restored.pos(),target)
            restored.change('size',288)
            self.assertTrue(area.contains(restored.geometry()))
            restored.change('size',180)
            self.assertEqual(restored.pos(),target)
            restored.change('corner','左上')
            self.assertIsNone(settings(path)['position'])
            self.assertEqual(restored.pos(),start)

    def test_drag_does_not_click(self):
        with TemporaryDirectory() as d:
            w=Pet(Path(d)/'prefs.json',True)
            self.addCleanup(w.close)
            self.addCleanup(w.stop)
            point=w.geometry().center()
            self.mouse_at(w,QEvent.MouseButtonPress,point)
            self.mouse_at(w,QEvent.MouseButtonRelease,point)
            self.assertTrue(w.single.isActive())
            self.mouse_at(w,QEvent.MouseButtonDblClick,point)
            self.mouse_at(w,QEvent.MouseMove,point-QPoint(32,48))
            self.mouse_at(w,QEvent.MouseButtonRelease,point)
            self.assertFalse(w.single.isActive())
            self.assertEqual(w.brain.mode,'look')
            # A fast release without an intermediate move still moves the pet.
            self.mouse_at(w,QEvent.MouseButtonPress,point)
            self.mouse_at(w,QEvent.MouseButtonRelease,w.screen().availableGeometry().topLeft())
            self.assertEqual(w.pos(),w.screen().availableGeometry().topLeft())
            self.assertFalse(w.single.isActive())

    def test_native_pulse(self):
        if self.app.platformName()!='windows':
            self.skipTest('requires Windows platform')
        sink=win.KeyboardPulse()
        seen=[]
        sink.pulse.connect(seen.append)
        sink.enable(True)
        sink.enable(False)
        # Send our own test packet to the real HWND with the OS read mocked.
        def fake_read(handle,cmd,buf,size,header):
            win.RawHeader.from_buffer(buf).type=win.RIM_TYPEKEYBOARD
            c.c_ushort.from_buffer(buf,header).value=0x1e
            return header+16
        send=win.user32.SendMessageW
        send.argtypes=(win.HWND,win.c_uint,win.WPARAM,c.c_ssize_t)
        with patch.object(win,'read',fake_read):
            sink.active=True
            send(int(sink.winId()),win.WM_INPUT,1,1)
            sink.active=False
        self.assertEqual(seen,[POSITIONS[0x1e]])
        sink.close()


if __name__=='__main__':
    unittest.main()

