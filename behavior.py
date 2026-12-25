"""Animation clock. Only the current cap and not-yet-painted strokes are live."""
from collections import deque
import random
from motion import TYPING, RESTING, depths

OBSERVE_AT, REST_AT, SLEEP_AT = 5, 30, 180


class Behavior:
    def __init__(self, now):
        self.mode='look'
        self.side=1
        self.last=now
        self.stroke=self.clicked=-1000
        self.random_until=now
        self.idle_choice=None
        self.interval=.018
        self.contact=False
        self.contact_at=None
        self.cap=None
        self.patch=None
        # Less than a second of animation at ordinary refresh rates. Avoid
        # retaining a backlog if a device floods Windows with input.
        self.pending=deque(maxlen=24)

    def _start(self,now,cap,fast=False):
        self.cap=cap
        self.mode,self.side=cap.pose,cap.side
        self.contact_at=None
        self.stroke=now
        self.interval=.014 if fast else .018
        if fast:
            # A burst still gets an individual frame for each target.
            self.stroke-=depths(self.mode).index(1)*self.interval

    def key(self,now,cap):
        if now-self.last>1:
            self.clear()
        self.last=now
        self.idle_choice=None
        self.clicked=-1000
        self.random_until=now
        if self.cap is None:
            self._start(now,cap)
        else:
            self.pending.append(cap)

    def clear(self):
        self.pending.clear()
        self.cap=self.patch=self.contact_at=None
        self.mode='look'
        self.contact=False
        self.stroke=self.clicked=-1000

    def click(self,now):
        if not self.cap:
            self.clicked=now

    def shuffle(self,now):
        old=self.mode
        self.clear()
        self.mode=random.choice([p for p in TYPING+RESTING if p!=old])
        self.random_until=now+5
        self.stroke=now
        self.interval=.05 if self.mode=='bonk' else .032

    def _advance(self,now):
        if now-self.last>1:
            self.clear()
            return 0
        if self.pending and self.contact_at is not None:
            hold=.016 if len(self.pending)>1 else .028
            if now-self.contact_at>=hold:
                self._start(now,self.pending.popleft(),fast=True)
        sequence=depths(self.mode)
        hit=sequence.index(1)
        index=int((now-self.stroke+1e-8)/self.interval)
        if self.contact_at is None and (index>=hit or self.pending):
            # Do not skip contact if a slow paint crossed several deadlines.
            self.contact_at=now
        if self.contact_at is not None:
            index=hit+int((now-self.contact_at+1e-8)/self.interval)
        if index>=len(sequence):
            self.cap=self.contact_at=None
            return 0
        if self.mode!='bonk':
            self.patch=(self.cap.slot, sequence.index(sequence[index]))
        return index

    def frame(self,now):
        self.contact=False
        self.patch=None
        idle=now-self.last
        if now>=self.random_until:
            if idle>=OBSERVE_AT and self.cap:
                self.clear()
            if idle>=SLEEP_AT:
                self.mode='sleep'
            elif idle>=REST_AT:
                if self.idle_choice is None:
                    self.idle_choice=random.choice(RESTING[:-1])
                self.mode=self.idle_choice
            elif idle>=OBSERVE_AT:
                self.mode='look'
        elapsed=now-self.clicked
        if 0<=elapsed<.62:
            return f'{self.mode}_click{1 if elapsed<.16 else 2}.png'
        index=0
        if self.cap:
            index=self._advance(now)
        elif self.mode in TYPING:
            index=int((now-self.stroke)/self.interval)
            if index>=len(depths(self.mode)):
                index=0
        self.contact=self.mode in TYPING and depths(self.mode)[index]==1
        side=self.side if self.mode=='rush' else 1
        return f'{self.mode}_{side}_{index}.png'

    def delay_ms(self,now):
        if self.pending:
            return 8
        if self.cap or now-self.clicked<.65 or now-self.stroke<.72:
            return 12
        return 200

