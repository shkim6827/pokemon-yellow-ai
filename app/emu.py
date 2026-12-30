"""PyBoy 래퍼. pyboy 객체는 게임 스레드에서만 만진다."""
import numpy as np
import io, queue, threading, time, zlib, json
from pathlib import Path
from pyboy import PyBoy
import world as W
ROOT = W.ROOT
BTN = ['up', 'down', 'left', 'right', 'a', 'b', 'start', 'select']

class Takeover(Exception): pass

class Emu:
    def __init__(self):
        self.pb = PyBoy(str(ROOT / 'rom/yellow_kr.gb'), window='null', sound_emulated=True, sound_volume=100)
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory
        self.mode = 'ai'; self.speed = 3.0; self.paused = False
        self.inputs = queue.Queue(); self.held = set(); self.frame = b''; self.seq = 0; self.frames = 0
        self._next = time.perf_counter(); self._pub = 0.0; self._last = None
        self.audio = []; self.audio_base = 0
        for d in ('rec', 'states'): (ROOT / d).mkdir(exist_ok=True)
        self.rec = open(ROOT / 'rec' / f'{int(time.time())}.bin', 'ab')
    # -- 시간 진행
    def tick(self, n=1, interruptible=True):
        for _ in range(n):
            while self.paused and self.mode == 'ai': time.sleep(.03)
            if interruptible and self.mode == 'human': raise Takeover
            now = time.perf_counter(); draw = now - self._pub > 1 / 60 or self.frames % 20 == 0
            sp = 1.0 if self.mode == 'human' else self.speed; snd = 0 < sp <= 4
            self.pb.tick(1, draw, snd); self.frames += 1
            if snd: self._sound(sp)
            if draw:
                self._pub = now; self.frame = self.pb.screen.ndarray.tobytes(); self.seq += 1
            if self.frames % 20 == 0: self._record()
            if sp > 0:
                self._next += 1 / (59.73 * sp); d = self._next - time.perf_counter()
                if d > 0: time.sleep(d)
                elif d < -.25: self._next = time.perf_counter()
    def _sound(self, sp):
        a = self.pb.sound.ndarray
        if sp > 1: a = a[np.arange(0, len(a), sp).astype(int)]
        self.audio.append(a.tobytes())
        if len(self.audio) > 240: del self.audio[:120]; self.audio_base += 120
    def _record(self):
        rgb = self.pb.screen.ndarray[:, :, :3].tobytes()
        if rgb == self._last: return
        self._last = rgb; z = zlib.compress(rgb, 6)
        self.rec.write(self.frames.to_bytes(4, 'little') + len(z).to_bytes(4, 'little') + z)
    def press(self, b, hold=6, wait=14):
        self.down(b)
        try: self.tick(hold)
        finally: self.up(b)
        self.tick(wait)
    def down(self, b): self.pb.button_press(b); self.held.add(b)
    def up(self, b): self.pb.button_release(b); self.held.discard(b)
    def release_all(self):
        for b in list(self.held): self.up(b)
    def human_loop(self):
        self.release_all()
        while self.mode == 'human':
            try:
                while True:
                    b, d = self.inputs.get_nowait()
                    (self.down if d else self.up)(b)
            except queue.Empty: pass
            self.tick(1, False)
        self.release_all()
    # -- 저장
    def png(self):
        b = io.BytesIO(); self.pb.screen.image.convert('RGB').resize((320, 288), 0).save(b, 'PNG'); return b.getvalue()
    def save(self, name):
        t = ROOT / 'states' / (name + '.tmp')
        with open(t, 'wb') as f: self.pb.save_state(f)
        t.replace(ROOT / 'states' / (name + '.state')); self.rec.flush()
    def load(self, name):
        with open(ROOT / 'states' / (name + '.state'), 'rb') as f: self.pb.load_state(f)
    # -- 메모리
    def w16(self, a): return self.m[a] | self.m[a + 1] << 8
    def b16(self, a): return self.m[a] << 8 | self.m[a + 1]
    @property
    def pos(self): return self.m[0xD35D], self.m[0xD360], self.m[0xD361]
    @property
    def in_battle(self): return self.m[0xD056] not in (0, 0xFF)
    @property
    def text(self): return bool(self.m[0xCFC3] & 1)
    def tm(self, r, c): return self.m[0xC3A0 + 20 * r + c]
    def tilemap(self): return bytes(self.m[0xC3A0:0xC3A0 + 360])
    def cursor(self):
        """선택 커서가 떠 있으면 (행, 열)."""
        y, x, i = self.m[0xCC24], self.m[0xCC25], self.m[0xCC26]
        for step in (2, 1):
            r = y + i * step
            if r < 18 and x < 20 and self.tm(r, x) == 0xED: return r, x
        return None
    def any_cursor(self):
        t = self.tilemap()
        for i, v in enumerate(t):
            if v == 0xED and i % 20 and t[i - 1] in (0x7C, 0x7F): return i // 20, i % 20
        return None
    def ready(self):
        m = self.m
        h = W.HEADERS.get(m[0xD35D])
        return h is not None and (m[0xD367], m[0xD368]) == (h['H'], h['W']) and m[0xD366] == h['tileset'] and not self.in_battle and not self.text and m[0xCD6B] == 0 and not m[0xD72F] & 0xA0 and m[0xCFC4] == 0 and not m[0xD735] & 0x40
    def mon(self, a, party=True):
        m = self.m
        d = dict(id=m[a], name=W.species(m[a]), hp=self.b16(a + 1), status=m[a + 4], types=[m[a + 5], m[a + 6]], moves=list(m[a + 8:a + 12]))
        o = 33 if party else 14
        d.update(level=m[a + o], maxhp=self.b16(a + o + 1), atk=self.b16(a + o + 3), dfn=self.b16(a + o + 5), spd=self.b16(a + o + 7), spc=self.b16(a + o + 9))
        d['pp'] = [v & 63 for v in m[a + (29 if party else 25):a + (33 if party else 29)]]
        return d
    def party(self): return [self.mon(0xD16A + 44 * i) for i in range(min(self.m[0xD162], 6))]
    def bag(self):
        n = min(self.m[0xD31C], 20)
        return [(self.m[0xD31D + 2 * i], self.m[0xD31E + 2 * i]) for i in range(n)]
    def money(self): return int(''.join('%02x' % v for v in self.m[0xD346:0xD349]).replace('f', '0'))
    def badges(self): return self.m[0xD355]
    def sprites(self):
        m = self.m; hid = set(); a = 0xD5CD
        for _ in range(17):
            if m[a] == 0xFF: break
            f = m[a + 1]
            if m[0xD5A5 + f // 8] >> (f % 8) & 1: hid.add(m[a])
            a += 2
        out = []
        for i in range(1, min(m[0xD4E0], 14) + 1):
            if i in hid or m[0xC100 + 16 * i] == 0: continue
            out.append((i, m[0xC204 + 16 * i] - 4, m[0xC205 + 16 * i] - 4, m[0xC100 + 16 * i]))
        return out
    def signs(self): return [(self.m[0xD4B0 + 2 * i], self.m[0xD4B1 + 2 * i]) for i in range(min(self.m[0xD4AF], 16))]
