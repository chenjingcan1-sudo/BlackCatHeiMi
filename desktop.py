"""Black cat for Windows. Run from source or bundle with build.ps1."""
import json
import sys
import time
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

from PySide6.QtCore import Qt, QTimer, QSettings, QStandardPaths, QLockFile, QPoint, QSize
from PySide6.QtGui import QIcon,QPainter,QPixmap,QCursor
from PySide6.QtWidgets import QApplication,QMenu,QMessageBox,QSystemTrayIcon,QWidget
from behavior import Behavior
from layout import WIDTH, HEIGHT, POSITIONS, KEYS
from windows_input import KeyboardPulse

ASSETS=Path(__file__).resolve().parent/'assets'
NAME='黑猫打工中'
CORNERS=('左上','右上','左下','右下')
SIZES=(180,234,288,360,432,540)
DEFAULTS=dict(size=360, corner='右下', position=None, top=True, passthrough=False, screen='',follow=True)


class FrameBank:
    """Read the entire art bank once. Input never controls which files are read."""
    def __init__(self):
        self.base={file.name:file.read_bytes() for file in ASSETS.glob('*.png')}
        with ZipFile(ASSETS/'strokes.zip') as archive:
            self.patches={tuple(map(int,name.split('-'))):archive.read(name)
                          for name in archive.namelist()}
        self.poses={}

    def get(self,name,patch):
        if name not in self.poses:
            image=QPixmap()
            if not image.loadFromData(self.base[name],'PNG'):
                raise ValueError('Invalid pose image')
            self.poses[name]=image
        base=self.poses[name]
        data=self.patches.get(patch)
        if not data:
            return base
        x,y=unpack_from('<HH',data)
        overlay=QPixmap()
        if not overlay.loadFromData(data[4:],'PNG'):
            raise ValueError('Invalid pose overlay')
        composed=base.copy()
        p=QPainter(composed)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.drawPixmap(x,y,overlay)
        p.end()
        return composed


def settings(path):
    prefs=DEFAULTS.copy()
    try:
        data=json.loads(path.read_text('utf-8'))
        if isinstance(data,dict):
            for k,v in prefs.items():
                if k in data and type(data[k]) is type(v):
                    prefs[k]=data[k]
            xy=data.get('position')
            if (isinstance(xy,list) and len(xy)==2 and
                    all(type(n) in (int,float) and 0<=n<=1 for n in xy)):
                prefs['position']=xy
    except (OSError, ValueError):
        pass
    if prefs['size'] not in SIZES:
        prefs['size']=DEFAULTS['size']
    if prefs['corner'] not in CORNERS:
        prefs['corner']=DEFAULTS['corner']
    return prefs


def pet_size(area,requested):
    width=max(1,min(requested,area.width()-16,int((area.height()-16)*WIDTH/HEIGHT)))
    return QSize(width,round(width*HEIGHT/WIDTH))


def relative_position(area,size,point):
    """Keep the same spot in the usable space after a size or monitor change."""
    delta=point-area.topLeft()
    span=area.size()-size
    return [max(0,min(1,d/max(1,length))) for d,length in
            ((delta.x(),span.width()),(delta.y(),span.height()))]


def desktop_position(area,size,prefs):
    span=area.size()-size
    if prefs['position'] is not None:
        x,y=prefs['position']
        offset=QPoint(round(span.width()*x),round(span.height()*y))
    else:
        corner=prefs['corner']
        offset=QPoint(span.width()-8 if '右' in corner else 8,
                      span.height()-8 if '下' in corner else 8)
    return area.topLeft()+offset


class Pet(QWidget):
    def __init__(self, config, test=False):
        super().__init__()
        self.config=config
        self.prefs=settings(config)
        self.test=test
        self.brain=Behavior(time.monotonic())
        self.frames=FrameBank()
        self.current=None
        self.sprite=None
        self.setWindowTitle(NAME)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.NoFocus)
        self.tray=QSystemTrayIcon(QIcon(str(ASSETS/'cat.ico')),self)
        self.tray.setToolTip(NAME+' · 逐键跟打已暂停')
        self.tray.activated.connect(self.tray_click)
        self.menu=QMenu()
        self.menu.setStyleSheet("""
            QMenu {background: #fffaf0; color:#272533; border:1px solid #dbcfbd;
                   padding:5px; font: 10pt 'Microsoft YaHei UI';}
            QMenu::item {padding:6px 28px; border-radius:5px;}
            QMenu::item:selected {background:#ffe090;}
            QMenu::separator {height:1px; background:#e9ded2; margin:4px 8px;}
            QMenu::item:disabled {color:#846651;}
        """)
        self.menu.aboutToShow.connect(self.populate)
        self.tray.setContextMenu(self.menu)
        if not test and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        else:
            self.prefs['passthrough']=False
        self.input=KeyboardPulse()
        self.input.pulse.connect(self.key)
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)
        self.single=QTimer(self)
        self.single.setSingleShot(True)
        self.single.timeout.connect(self.click)
        self.press_at=None
        self.dragging=False
        self.refresh()
        self.apply_flags()
        app=QApplication.instance()
        for screen in app.screens():
            screen.availableGeometryChanged.connect(self.place)
        app.screenAdded.connect(self.screen_added)
        app.screenRemoved.connect(self.place)
        app.primaryScreenChanged.connect(self.place)
        app.aboutToQuit.connect(self.stop)
        if not test and self.prefs['follow']:
            self.listen(True)

    def apply_flags(self):
        flags=Qt.FramelessWindowHint|Qt.Tool|Qt.WindowDoesNotAcceptFocus
        if self.prefs['top']:
            flags |= Qt.WindowStaysOnTopHint
        if self.prefs['passthrough']:
            flags |= Qt.WindowTransparentForInput
        self.setWindowFlags(flags)
        self.place()
        if not self.test:
            self.show()

    def screen_added(self,screen):
        screen.availableGeometryChanged.connect(self.place)
        self.place()

    def place(self,*_):
        app=QApplication.instance()
        screen=next((s for s in app.screens() if s.name()==self.prefs['screen']),app.primaryScreen())
        if not screen:
            return
        if self.screen()!=screen:
            self.setScreen(screen)
        area=screen.availableGeometry()
        size=pet_size(area,self.prefs['size'])
        self.setFixedSize(size)
        self.move(desktop_position(area,size,self.prefs))

    def change(self,key,value):
        self.prefs[key]=value
        if key=='corner':
            self.prefs['position']=None
        if key in ('top','passthrough'):
            self.apply_flags()
        elif key in ('corner','screen','size','position'):
            self.place()
        try:
            temp=self.config.with_suffix('.tmp')
            temp.write_text(json.dumps(self.prefs,ensure_ascii=False,indent=2),'utf-8')
            temp.replace(self.config)
        except OSError:
            self.tray.showMessage(NAME,'本次设置已应用，未能保存到磁盘。')

    def listen(self,value):
        try:
            self.input.enable(value)
            self.tray.setToolTip(NAME+(' · 正在显示实际键位，右键可暂停' if value else ' · 逐键跟打已暂停'))
            if not value:
                self.brain.clear()
                self.refresh()
            if self.prefs['follow']!=value:
                self.change('follow',value)
        except OSError as e:
            QMessageBox.warning(None,NAME,f'无法切换键盘跟打。可从右键菜单重试。\n{e}')

    def populate(self):
        m=self.menu
        m.clear()
        m.addAction('黑猫打工中').setEnabled(False)
        def choice(menu,label,selected,callback):
            a=menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(selected)
            a.triggered.connect(callback)
            return a
        choice(m,'逐键跟打（显示实际键位）',self.input.active,self.listen)
        m.addSeparator()
        pos=m.addMenu('桌面位置')
        custom=self.prefs['position'] is not None
        pos.addAction('自由位置 · 左键拖动' if custom else '按住左键可自由拖动').setEnabled(False)
        for c in CORNERS:
            choice(pos,c,not custom and c==self.prefs['corner'],lambda _,v=c:self.change('corner',v))
        if len(QApplication.screens())>1:
            pos.addSeparator()
            for i,s in enumerate(QApplication.screens()):
                choice(pos,f'屏幕 {i+1}',self.screen()==s,lambda _,v=s.name():self.change('screen',v))
        size=m.addMenu('显示大小')
        for w in SIZES:
            choice(size,f'{w} px',w==self.prefs['size'],lambda _,v=w:self.change('size',v))
        choice(m,'始终置顶',self.prefs['top'],lambda v:self.change('top',v))
        choice(m,'鼠标穿透（托盘可恢复）',self.prefs['passthrough'],
               lambda v:self.change('passthrough',v)).setEnabled(self.tray.isVisible())
        if getattr(sys,'frozen',False):
            startup=QSettings(r'HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run',QSettings.NativeFormat)
            name='BlackCatTypingPet'
            def toggle(on):
                if on:
                    startup.setValue(name,'"'+sys.executable+'"')
                else:
                    startup.remove(name)
                startup.sync()
                if startup.status()!=QSettings.NoError:
                    self.tray.showMessage(NAME,'无法更改登录启动设置。')
            choice(m,'登录时启动',startup.contains(name),toggle)
        m.addSeparator()
        m.addAction('退出桌宠',QApplication.quit)

    def tray_click(self,reason):
        if reason==QSystemTrayIcon.Trigger:
            self.menu.popup(QCursor.pos())

    def key(self,cap):
        now=time.monotonic()
        self.single.stop()
        self.brain.key(now,cap)
        self.refresh()

    def click(self):
        self.brain.click(time.monotonic())
        self.refresh()

    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:
            self.single.stop()
            self.press_at=e.globalPosition().toPoint()
            self.grab_offset=self.press_at-self.pos()
            self.double_click=False
            self.dragging=False

    def mouseDoubleClickEvent(self,e):
        # A second press can still turn into a drag. Decide on release.
        self.mousePressEvent(e)
        if e.button()==Qt.LeftButton:
            self.double_click=True

    def is_drag(self,point):
        return self.dragging or (point-self.press_at).manhattanLength()>=max(1,QApplication.startDragDistance())

    def mouseMoveEvent(self,e):
        if self.press_at is None or not (e.buttons() & Qt.LeftButton):
            return
        point=e.globalPosition().toPoint()
        if not self.dragging:
            if not self.is_drag(point):
                return
            self.dragging=True
            self.setCursor(Qt.ClosedHandCursor)
        # Qt keeps the mouse grabbed while the button is down. Global coordinates
        # preserve the grab point even as the window moves across displays.
        self.move(point-self.grab_offset)

    def mouseReleaseEvent(self,e):
        if e.button()==Qt.RightButton and self.press_at is None:
            self.menu.popup(e.globalPosition().toPoint())
        elif e.button()==Qt.LeftButton and self.press_at is not None:
            point=e.globalPosition().toPoint()
            moved=self.is_drag(point)
            self.press_at=None
            self.dragging=False
            self.unsetCursor()
            if moved:
                screen=QApplication.screenAt(point) or self.screen()
                area=screen.availableGeometry()
                size=pet_size(area,self.prefs['size'])
                self.prefs['screen']=screen.name()
                self.change('position',relative_position(area,size,point-self.grab_offset))
            elif self.double_click:
                self.brain.shuffle(time.monotonic())
                self.refresh()
            else:
                self.single.start(QApplication.doubleClickInterval())

    def refresh(self):
        now=time.monotonic()
        frame=self.brain.frame(now)
        identity=(frame,self.brain.patch,self.brain.stroke)
        if identity!=self.current:
            self.sprite=self.frames.get(frame,self.brain.patch)
            self.current=identity
            self.update()
        delay=self.brain.delay_ms(now)
        if not self.timer.isActive() or self.timer.remainingTime()>delay:
            self.timer.start(delay)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.rect(),self.sprite)
        p.end()

    def stop(self):
        self.timer.stop()
        self.single.stop()
        self.tray.hide()
        if self.input.active:
            self.input.enable(False)
        self.brain.clear()


def main():
    app=QApplication(sys.argv)
    app.setApplicationName('BlackCatTypingPet')
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(ASSETS/'cat.ico')))
    if '--self-test' in sys.argv:
        pet=Pet(Path('__unused__.json'),test=True)
        files=list(ASSETS.glob('*.png'))
        if len(files)!=77 or any(QPixmap(str(f)).isNull() for f in files):
            return 2
        pet.populate()
        for cap in KEYS:
            i=5 if cap.pose=='bonk' else 3
            if pet.frames.get(f'{cap.pose}_{cap.side}_{i}.png',(cap.slot,i)).isNull():
                return 4
        pet.key(POSITIONS[0x1e])
        pet.click()
        if pet.grab().isNull() or app.windowIcon().isNull():
            return 3
        QTimer.singleShot(300,app.quit)
        return app.exec()
    root=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    root.mkdir(exist_ok=True,parents=True)
    lock=QLockFile(str(root/'pet.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None,NAME,'桌宠已经在运行，右键点击托盘中的黑猫即可打开设置。')
        return 0
    pet=Pet(root/'preferences.json')
    return app.exec()


if __name__=='__main__':
    sys.exit(main())
