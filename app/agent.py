import io, json, random, time
from PIL import Image
import world as W
from emu import Emu, Takeover
from nav import Nav, D, ts, live_grid
OPP = dict(up='down', down='up', left='right', right='left')
BADGES = ['회색', '블루', '오렌지', '무지개', '핑크', '골드', '진홍', '그린']

class Agent:
    def __init__(self, e, brain):
        self.e = e; self.brain = brain; self.nav = Nav(e)
        self.mem = dict(goal='모험 시작', notes=[], hist=[], catch=[], seen_maps=[], badges=0, decisions=0)
        self.thought = ''; self.log = []; self.question = None; self.answer = None; self.crops = []; self.last_save = 0; self.activity = ''
        self.plan = []
    # ---------- 저장
    def save(self, name='auto'):
        self.e.save(name); (W.ROOT / 'states' / (name + '.json')).write_text(json.dumps(self.mem, ensure_ascii=False), encoding='utf-8'); self.last_save = time.time()
    def load(self, name):
        self.e.load(name); p = W.ROOT / 'states' / (name + '.json')
        if p.exists(): self.mem.update(json.loads(p.read_text(encoding='utf-8')))
    def say(self, kind, text):
        self.log.append(dict(t=time.strftime('%H:%M:%S'), kind=kind, text=text)); del self.log[:-200]
        with open(W.ROOT / 'play.log', 'a', encoding='utf-8') as f: f.write(f"{time.strftime('%m-%d %H:%M:%S')} [{kind}] {text}\n")
    def milestones(self):
        e = self.e; b = e.badges()
        if b != self.mem['badges'] and e.m[0xD162]:
            for i in range(8):
                if b >> i & 1 and not self.mem['badges'] >> i & 1: self.say('달성', BADGES[i] + '배지 획득!')
            self.mem['badges'] = b; self.save(f'badge_{bin(b).count("1")}')
        mp = e.m[0xD35D]
        if mp in W.HEADERS and W.MAPS[mp] not in self.mem['seen_maps']:
            self.mem['seen_maps'].append(W.MAPS[mp]); self.say('이동', W.MAPS[mp] + ' 첫 도착')
        if mp == 0x76: self.say('달성', '전당등록!'); self.save('hall_of_fame')
        if time.time() - self.last_save > 45 and e.ready(): self.save()
    # ---------- 기본 흐름
    def crop(self):
        im = self.e.pb.screen.image.convert('RGB').crop((0, 96, 160, 144)); k = im.tobytes()
        if not self.crops or self.crops[-1][0] != k: self.crops.append((k, im)); del self.crops[:-8]
    def box(self): return self.e.tm(12, 0) == 0x79 and self.e.tm(17, 19) == 0x7E
    def stable(self, n=10):
        a = self.e.tilemap(); self.e.tick(n); return a == self.e.tilemap()
    def flow(self, limit=1500):
        """대화·연출을 진행. 'ready' | 'menu' | 'stuck'"""
        e = self.e; ok = 0; same = 0; prev = None; quiet = 0
        for _ in range(limit):
            if e.in_battle: self.battle(); ok = 0; continue
            if e.ready() and not (self.box() and e.m[0xD162] == 0 and e.cursor()):
                ok += 1
                if ok > 3: return 'ready'
                e.tick(4); continue
            ok = 0
            if e.text or self.box():
                if not self.stable(12): continue
                if e.cursor(): return 'menu'
                self.crop(); t = e.tilemap(); same = same + 1 if t == prev else 0; prev = t
                if same > 40: return 'menu'
                e.press('b' if same % 6 < 5 else 'a', 5, 8)
            else:
                e.tick(6); quiet = quiet + 1 if e.any_cursor() else 0
                if quiet > 12: return 'menu'
        return 'stuck'
    def step(self, d):
        e = self.e; p = e.pos; e.down(d)
        try:
            for _ in range(26):
                e.tick(1)
                if e.pos != p or e.in_battle or e.text: break
        finally: e.up(d)
        if e.pos[0] != p[0]: e.tick(24)
        ok = 0
        for _ in range(500):
            if e.in_battle or e.text: break
            ok = ok + 1 if e.ready() else 0
            if ok >= 2: break
            e.tick(1)
        return e.pos != p
    def face(self, d):
        e = self.e; want = dict(down=0, up=4, left=8, right=12)[d]
        for _ in range(4):
            if e.m[0xC109] == want: return
            e.down(d); e.tick(2); e.up(d); e.tick(14)
    def warp(self):
        e = self.e; p = e.pos; H, w = e.m[0xD367] * 2, e.m[0xD368] * 2
        ds = sorted(D, key=lambda d: 0 if not (0 <= p[1] + D[d][0] < H and 0 <= p[2] + D[d][1] < w) else 1)
        for d in ds:
            self.step(d)
            if e.pos[0] != p[0] or e.text or e.in_battle: return True
            if e.pos != p: self.step(OPP[d])
            if e.pos[0] != p[0]: return True
        return False
    def travel(self, goal, what, here=False, maxsteps=6000):
        e = self.e; fails = {}; texts = 0; temp = set(); blocked = 0; at = {}
        try:
            for _ in range(maxsteps):
                self.milestones()
                if e.in_battle or e.text or not e.ready():
                    r = self.flow()
                    if r != 'ready': return f'{what}: 도중에 선택 화면이 떴음'
                    if self.stop_low(): return f'{what}: 이동 중단. 파티 HP가 위험함'
                p = e.pos
                if goal(*p): return f'{what}: 도착 (x{p[2]},y{p[1]})'
                path = self.nav.search(goal, here)
                if path is None and blocked < (2 if what == '훈련' else 8): blocked += 1; self.nav.banned -= temp; temp.clear(); fails.clear(); e.tick(45); continue
                if path is None: return f'{what}: 갈 수 있는 경로가 없음 (현재 {W.MAPS[p[0]]} x{p[2]},y{p[1]})'
                if not path: return f'{what}: 도착'
                d, v, k = path[0]
                moved = self.warp() if k == 'warp' else self.step(d)
                if e.text:
                    texts += 1; r = self.flow()
                    if r == 'menu': return f'{what}: 도중에 선택 화면이 떴음'
                    at[e.pos] = at.get(e.pos, 0) + 1
                    if at[e.pos] > 2 or texts > 25: return f'{what}: 대화 때문에 계속 막힘 (x{e.pos[2]},y{e.pos[1]})'
                elif not moved and not e.in_battle:
                    key = (p, v[0]) if k in ('warp', 'edge') else (p, v); fails[key] = fails.get(key, 0) + 1
                    if fails[key] >= 3: self.nav.banned.add(key); temp.add(key)
                    e.tick(16)
            return f'{what}: 걸음 수 한도 초과'
        finally: self.nav.banned -= temp
    def stop_low(self):
        p = self.e.party(); return bool(p) and sum(x['hp'] for x in p) < .2 * sum(x['maxhp'] for x in p)
    # ---------- 행동
    def talk(self, x, y):
        e = self.e; mp = e.pos[0]; g = live_grid(e); T = ts(e.m[0xD366]); spots = {}
        ident = next((i for i, sy, sx, _ in e.sprites() if (sy, sx) == (y, x)), None)
        for attempt in range(6):
            if ident is not None:
                cur = next(((sy, sx) for i, sy, sx, _ in e.sprites() if i == ident), None)
                if cur is None: return '대상이 사라졌음'
                y, x = cur
            spots = {}
            for d, (dy, dx) in D.items():
                spots[(y - dy, x - dx)] = d; my, mx = y - dy, x - dx
                if 0 <= my < len(g) and 0 <= mx < len(g[0]) and g[my][mx] in T['counters']: spots[(y - 2 * dy, x - 2 * dx)] = d
            r = self.travel(lambda a, b, c: a == mp and (b, c) in spots, f'대상(x{x},y{y}) 접근', here=True)
            if '도착' not in r: return r
            if ident is not None and next(((sy, sx) for i, sy, sx, _ in e.sprites() if i == ident), (y, x)) != (y, x): continue
            self.face(spots[e.pos[1:]]); self.crops = []; e.press('a', 6, 20)
            if e.text or e.in_battle: return '대화함, 선택 화면이 떴음' if self.flow() == 'menu' else '대화를 마침'
        return f'(x{x},y{y})에서 A를 눌렀지만 반응이 없음'
    def heal(self):
        e = self.e; r = self.travel(lambda a, b, c: 'POKECENTER' in W.MAPS[a] or a == W.MAP_ID['INDIGO_PLATEAU_LOBBY'], '포켓몬센터')
        if '도착' not in r: return r
        n = min(e.sprites(), key=lambda s: s[1] * 100 + abs(s[2] - (3 if e.pos[0] != 0xAE else 7)), default=None)
        if not n: return '간호사를 찾지 못함'
        r = self.talk(n[2], n[1])
        for _ in range(4):
            if e.cursor() and e.text: e.press('a', 6, 30)
            if self.flow() == 'ready': break
        ok = all(p['hp'] == p['maxhp'] for p in e.party()); return '회복 완료' if ok else '회복 확인 실패: ' + r
    def grind(self, level, slot=0):
        mp = self.e.pos[0]
        for _ in range(15):
            r = self._grind(level, slot)
            if '훈련 중단' not in r and '다른 맵' not in r and 'HP가 위험' not in r: return r
            h = self.heal()
            if '완료' not in h: return f'훈련 후 회복 실패: {h}'
            b = self.travel(lambda a, y, x: a == mp, '훈련장 복귀')
            if '도착' not in b: return b
        return '훈련 중단: 회복을 15번 반복해도 목표 레벨에 못 미침'
    def _grind(self, level, slot):
        e = self.e; mp = e.pos[0]; T = ts(e.m[0xD366])
        for n in range(3000):
            ps = e.party()
            if slot >= len(ps): return '해당 슬롯에 포켓몬이 없음'
            if ps[slot]['level'] >= level: return f'레벨 {level} 달성'
            if ps[0]['hp'] < .35 * ps[0]['maxhp'] or not any(ps[0]['pp']): return '훈련 중단: 선두의 HP나 PP가 부족해 회복이 필요함'
            if e.pos[0] != mp: return '훈련 중 다른 맵으로 이동됨'
            g = live_grid(e); p = e.pos
            grass = [(y, x) for y, r in enumerate(g) for x, t in enumerate(r) if (t == T['grass'] if T['grass'] != 255 else e.m[0xD366] in (15, 17, 22) and t in T['passable']) and (y, x) != p[1:]]
            near = sorted(grass, key=lambda q: abs(q[0] - p[1]) + abs(q[1] - p[2]))[:6]
            if not near: return '이 맵에는 풀숲이 없음'
            tgt = random.choice(near[:3]); ok = set(grass); r = self.travel(lambda a, b, c: a == mp and (b, c) == tgt, '훈련', here=True, maxsteps=300)
            if '경로가 없음' in r: r = self.travel(lambda a, b, c: a == mp and (b, c) in ok, '훈련', here=True, maxsteps=300)
            if '도착' not in r: return r
        return '훈련 시간 초과'
    # ---------- 전투
    def dmg(self, a, b, mid):
        if not mid: return 0
        mv = W.move(mid); ef = mv['effect']
        if mv['name'] in ('SeismicToss', 'NightShade'): return a['level'] * (W.eff(mv['type'], b['types']) > 0)
        if mv['name'] == 'SonicBoom': return 20
        if mv['name'] == 'DragonRage': return 40
        if mv['power'] < 2 or mv['name'] in ('SelfDestruct', 'Explosion', 'DreamEater', 'Bide', 'Counter'): return 0
        ph = mv['type'] < 0x14; A = a['atk'] if ph else a['spc']; Df = max(1, b['dfn'] if ph else b['spc'])
        x = ((2 * a['level'] / 5 + 2) * mv['power'] * A / Df / 50 + 2) * W.eff(mv['type'], b['types']) * (1.5 if mv['type'] in a['types'] else 1) * mv['acc'] * .92
        if ef == 0x27 or mv['name'] in ('HyperBeam', 'Dig', 'Fly'): x *= .55
        if ef == 0x1D: x *= 3
        if ef == 0x2C: x *= 2
        return x
    def best(self, me, en):
        c = [(self.dmg(me, en, m), i) for i, m in enumerate(me['moves']) if m and me['pp'][i] > 0]
        return max(c, default=(0, -1))
    def main_menu(self):
        m = self.e.m; return m[0xCC24] == 14 and m[0xCC25] in (9, 14, 15) and self.e.cursor() is not None
    def pick(self, right, low):
        e = self.e
        for _ in range(4):
            if (e.m[0xCC25] > 9) != right: e.press('right' if right else 'left', 5, 10)
            elif (e.m[0xCC26] == 1) != low: e.press('down' if low else 'up', 5, 10)
            else: break
        e.press('a', 5, 24)
    def menu_to(self, i, base=0):
        e = self.e
        for _ in range(12):
            c = e.m[0xCC26] - base
            if c == i: return True
            e.press('down' if c < i else 'up', 5, 9)
        return False
    def list_to(self, i):
        e = self.e
        for _ in range(60):
            c = e.m[0xCC36] + e.m[0xCC26]
            if c == i: return True
            e.press('down' if c < i else 'up', 5, 10)
        return False
    def use_move(self, i):
        self.pick(False, False); self.menu_to(i, 1); self.e.press('a', 5, 30)
    def switch(self, i):
        self.pick(False, True); self.e.tick(40); self.menu_to(i); self.e.press('a', 5, 30); self.e.press('a', 5, 40)
    def bag_item(self, name, slot=0):
        ids = [W.ITEMS.get(i) for i, _ in self.e.bag()]
        if name not in ids: return False
        self.pick(True, False); self.e.tick(20); self.list_to(ids.index(name)); self.e.press('a', 5, 40)
        if 'BALL' not in name: self.menu_to(slot); self.e.press('a', 5, 40)
        return True
    def battle(self):
        e = self.e; m = e.m; e.tick(30); auto = False; turn = 0; prev = None; same = 0; start = None; seen_en = None; party0 = m[0xD162]
        while e.in_battle:
            if self.main_menu():
                e.tick(6); me = e.mon(0xD013, False); en = e.mon(0xCFE4, False); wild = m[0xD056] == 1
                if start is None:
                    start = en['name']; self.say('전투', f"{'야생' if wild else '트레이너의'} {en['name']} Lv{en['level']} ↔ {me['name']} Lv{me['level']}")
                self.activity = f"전투: {en['name']} Lv{en['level']}"
                turn += 1; same = 0; ps = e.party(); d, i = self.best(me, en)
                if m[0xD059] == 2: self.pick(True, True); continue
                balls = [n for n in ('POKE_BALL', 'GREAT_BALL', 'ULTRA_BALL') if any(W.ITEMS.get(x) == n for x, _ in e.bag())]
                if wild and en['name'] in self.mem['catch'] and balls:
                    if en['hp'] > .4 * en['maxhp'] and 0 < d < en['hp'] * .8: self.use_move(i)
                    else: self.bag_item(balls[0])
                    continue
                back = [k for k, p in enumerate(ps) if p['hp'] > .3 * p['maxhp'] and k != m[0xCC2F]]
                danger = me['hp'] < .3 * me['maxhp'] or d == 0
                if wild:
                    if danger and turn < 6: self.pick(True, True)
                    elif i >= 0: self.use_move(i)
                    else: self.use_move(0)
                    continue
                if en['name'] != seen_en: seen_en, fresh = en['name'], True
                else: fresh = False
                easy = me['level'] >= en['level'] + 4 and d > en['maxhp'] / 4
                if not (auto and not (danger and (back or self.potions()))) and not easy and (fresh or danger):
                    a = self.decide('battle', dict(나=self.show(me), 상대=self.show(en), 예상피해={W.MOVES[x - 1]: round(self.dmg(me, en, x)) for x in me['moves'] if x}))
                    k = a['type']
                    if k == 'auto': auto = True
                    elif k == 'fight' and 0 <= a.get('move', -1) < 4 and me['moves'][a['move']]: self.use_move(a['move']); continue
                    elif k == 'switch' and 0 <= a.get('slot', -1) < len(ps) and ps[a['slot']]['hp'] > 0 and a['slot'] != m[0xCC2F]: self.switch(a['slot']); continue
                    elif k == 'item' and self.bag_item(a.get('item', ''), a.get('slot', 0)): continue
                self.use_move(max(i, 0)); continue
            if not self.stable(10): continue
            c = e.cursor()
            if c and e.b16(0xD014) == 0 and c[1] == 0:
                ps = e.party(); k = max(range(len(ps)), key=lambda j: ps[j]['hp'] / max(1, ps[j]['maxhp']) + ps[j]['level'] / 50 if ps[j]['hp'] else -1)
                self.menu_to(k); e.press('a', 5, 30); e.press('a', 5, 60); continue
            if c and m[0xCC28] == 1 and e.b16(0xD014) == 0: e.press('a', 5, 30); continue
            if c and m[0xCC28] == 1 and m[0xD056] == 1 and e.b16(0xCFE5) > 0: e.press('b', 5, 30); continue
            t = e.tilemap(); same = same + 1 if t == prev else 0; prev = t
            if c and same >= 1 and c[1] != 5: self.act_menu(); same = 0; continue
            if not c: self.crop()
            e.press('b' if same % 5 < 4 else 'a', 5, 8)
            if same > 60: self.act_menu(); same = 0
        self.activity = ''; n = e.m[0xD162]
        if start and n > party0:
            nm = e.party()[-1]['name']; self.say('달성', f'{nm} 포획!'); self.mem['catch'] = [x for x in self.mem['catch'] if x != nm]
    def potions(self): return any(W.ITEMS.get(i, '').endswith('POTION') for i, _ in self.e.bag())
    def act_menu(self):
        a = self.decide('menu', {})
        if a['type'] == 'press': self.buttons(a.get('buttons', []))
        else: self.e.press('b')
    def buttons(self, bs):
        for b in bs[:20]:
            if b in D or b in ('a', 'b', 'start', 'select'): self.e.press(b, 6, 24)
    # ---------- 판단
    def show(self, p):
        return dict(이름=p['name'], Lv=p['level'], HP=f"{p['hp']}/{p['maxhp']}", 상태=p['status'], 타입=[W.TYPES.get(t, t) for t in dict.fromkeys(p['types'])],
                    기술=[f"{W.MOVES[x - 1]}(PP{p['pp'][i]})" for i, x in enumerate(p['moves']) if 0 < x <= 165])
    def state(self, kind, extra):
        e = self.e; mp, y, x = e.pos; h = W.HEADERS.get(mp)
        s = [f'kind={kind}', f"목표: {self.mem['goal']}", '메모: ' + ' / '.join(self.mem['notes'][-25:]), '최근 행동:\n' + '\n'.join(self.mem['hist'][-14:]),
             f"위치: {W.MAPS.get(mp)} x{x},y{y}  돈 {e.money()}  배지 {[BADGES[i] for i in range(8) if e.badges() >> i & 1]}",
             '파티: ' + json.dumps([self.show(p) for p in e.party()], ensure_ascii=False), '가방: ' + ', '.join(f"{W.ITEMS.get(i, i)}x{q}" for i, q in e.bag()),
             '포획 목록: ' + str(self.mem['catch'])]
        if extra: s.append(json.dumps(extra, ensure_ascii=False))
        if kind == 'field' and h:
            s += ['워프: ' + ', '.join(f"(x{e.m[0xD3AF + 4 * i]},y{e.m[0xD3AE + 4 * i]})→{W.MAPS.get(e.m[0xD3B1 + 4 * i], '바깥')}" for i in range(min(e.m[0xD3AD], 32))),
                  '연결: ' + str({k: W.MAPS[v] for k, v in h['conn'].items()}), '사람·물건 N: ' + ', '.join(f'(x{b},y{a},그림{pic})' for _, a, b, pic in e.sprites()),
                  '지도 (.통행 #벽 G풀 ~물 T벨나무 W워프 S간판 N사람/물건 @나):\n' + self.nav.ascii()]
        if kind == 'menu': s.append('선택/메뉴 화면이다. 이미지를 보고 press로 고르거나 b로 닫아라.')
        return '\n'.join(s)
    def decide(self, kind, extra):
        e = self.e; e.tick(2); pngs = [e.png()]
        if self.crops:
            im = Image.new('RGB', (160, 48 * len(self.crops)))
            for i, (_, c) in enumerate(self.crops): im.paste(c, (0, 48 * i))
            b = io.BytesIO(); im.resize((320, im.height * 2), 0).save(b, 'PNG'); pngs.append(b.getvalue())
        txt = self.state(kind, extra) + ('\n두 번째 이미지는 직전 대화 기록이다.' if len(pngs) > 1 else '')
        sp, e.speed = e.speed, 1.0; box = self.brain.ask(txt, pngs)
        try:
            while 'r' not in box: e.tick(2)
        finally: e.speed = sp if e.speed == 1.0 else e.speed
        r = box['r']; self.plan = r.get('then') or []; self.crops = []; self.mem['decisions'] += 1; self.thought = str(r.get('thought', ''))
        if r.get('goal'): self.mem['goal'] = str(r['goal'])
        if r.get('note'): self.mem['notes'].append(str(r['note'])); del self.mem['notes'][:-40]
        self.say('판단', self.thought + '  → ' + json.dumps(r['action'], ensure_ascii=False)); return r['action']
    def ask_user(self, q, opts):
        self.question = dict(question=q, options=opts[:5]); self.answer = None; self.say('질문', q)
        try:
            sp, self.e.speed = self.e.speed, 1.0
            while self.answer is None: self.e.tick(4)
        finally: self.e.speed = sp; self.question = None
        self.mem['notes'].append(f'사용자 결정: {q} → {self.answer}'); self.say('사용자', self.answer); return '사용자 답변: ' + self.answer
    def run_action(self, a):
        t = a['type']; e = self.e
        if t == 'go':
            nm = a.get('map') or W.MAPS[e.pos[0]]; mp = W.MAP_ID.get(nm)
            if mp is None: mp = next((i for i, n in W.MAPS.items() if n.startswith(nm)), None)
            if mp is None: return '모르는 맵 이름'
            if 'x' in a and 'y' in a: return self.travel(lambda i, y, x: (i, y, x) == (mp, a['y'], a['x']), f"{W.MAPS[mp]} x{a['x']},y{a['y']}")
            return self.travel(lambda i, y, x: i == mp, W.MAPS[mp])
        if t == 'talk': return self.talk(int(a['x']), int(a['y']))
        if t == 'press': self.buttons(a.get('buttons', [])); return '입력함'
        if t == 'heal': return self.heal()
        if t == 'buy': return self.buy(dict(a['items']), a.get('x'), a.get('y'))
        if t == 'lead': return self.lead(int(a['slot']))
        if t == 'use_item': return self.use_item(a['item'], int(a.get('slot', 0)), a.get('forget'))
        if t == 'grind': return self.grind(int(a['level']), int(a.get('slot', 0)))
        if t == 'catch': self.mem['catch'] = list(a.get('species', [])); return '포획 목록 변경'
        if t == 'ask_user': return self.ask_user(str(a.get('question')), [str(o) for o in a.get('options', [])])
        return '지금 쓸 수 없는 action: ' + t
    GOOD = ('도착', '회복 완료', '마침', '달성', '변경', '입력함', '구입함', '사용자 답변', '성공')
    def turn(self):
        e = self.e; r = self.flow(); self.milestones()
        if r == 'ready': self.save()
        a = self.decide('field' if r == 'ready' else 'menu', {}); plan = [a] + [x for x in self.plan if isinstance(x, dict) and 'type' in x][:7]; self.plan = []
        for k, a in enumerate(plan):
            self.activity = json.dumps(a, ensure_ascii=False)
            try: res = self.run_action(a)
            except (KeyError, TypeError, ValueError) as x: res = f'action 형식 오류: {x!r}'
            self.activity = ''; self.mem['hist'].append(f'- {json.dumps(a, ensure_ascii=False)} ⇒ {res}'); del self.mem['hist'][:-40]; self.say('결과', res)
            if not any(g in res for g in self.GOOD) or '도중' in res or '실패' in res: break
            if k + 1 < len(plan) and a['type'] != 'press' and self.flow() != 'ready': break
    # ---------- 필드 메뉴
    def open_start(self, idx):
        e = self.e
        if self.flow() != 'ready': return False
        for _ in range(4):
            e.press('start', 6, 30)
            if e.text and e.cursor(): break
        else: return False
        dexd = e.m[0xD74A] >> 5 & 1          # 도감을 받으면 메뉴가 한 칸 밀린다
        self.menu_to(idx + (1 if dexd else 0)); e.press('a', 6, 50); return True
    def close(self):
        for _ in range(14):
            if self.e.ready(): return True
            self.e.press('b', 6, 20)
        return False
    def lead(self, slot):
        e = self.e; ps = e.party()
        if not 0 < slot < len(ps): return '이미 선두이거나 없는 슬롯'
        if not self.open_start(0): return '메뉴 열기 실패'
        self.menu_to(slot); e.press('a', 6, 30); self.menu_to(e.m[0xCC28] - 1); e.press('a', 6, 40)
        self.menu_to(0); e.press('a', 6, 60); self.close(); n = e.party()
        return f"{n[0]['name']}을(를) 선두로 변경" if [x['name'] for x in n] != [x['name'] for x in ps] or n[0]['hp'] != ps[0]['hp'] else '순서 변경 실패'
    def use_item(self, name, slot=0, forget=None):
        e = self.e; ids = [W.ITEMS.get(i) for i, _ in e.bag()]
        if name not in ids: return '가방에 없는 도구'
        had = dict(e.bag()); before = [(p['hp'], p['status'], p['moves'], p['level'], p['id']) for p in e.party()]
        if not self.open_start(1): return '메뉴 열기 실패'
        self.list_to(ids.index(name)); e.press('a', 6, 30)
        if not name.startswith(('BICYCLE',)): self.menu_to(0); e.press('a', 6, 40)
        picked = False
        for _ in range(60):
            if e.ready(): break
            now = [(p['hp'], p['status'], p['moves'], p['level'], p['id']) for p in e.party()]
            if now != before or dict(e.bag()) != had and picked: break
            if not self.stable(8): continue
            c = e.cursor()
            if not c: self.crop(); e.press('a', 5, 16); continue
            if e.m[0xCC28] == 1 and c[1] > 9: e.press('a', 5, 40)                       # 예/아니오
            elif c[1] == 0 and e.m[0xCC28] == len(before) - 1 and not picked: self.menu_to(slot); e.press('a', 6, 60); picked = True
            elif picked and name[:2] in ('TM', 'HM'):
                if forget is None: break
                self.menu_to(forget, e.m[0xCC26] if e.m[0xCC26] else 0) if False else [e.press('down', 5, 9) for _ in range(forget)]; e.press('a', 6, 60)
            else: e.press('b', 5, 16)
        for _ in range(30):
            if e.ready(): break
            self.crop() if self.box() else None; e.press('b', 6, 20)
        now = [(p['hp'], p['status'], p['moves'], p['level'], p['id']) for p in e.party()]
        return f'{name} 사용 성공' if now != before or dict(e.bag()) != had else f'{name} 사용 효과 없음 또는 실패'
    def buy(self, items, x=None, y=None):
        e = self.e; r = self.travel(lambda a, b, c: 'MART' in W.MAPS[a], '상점')
        if '도착' not in r: return r
        if x is None: n = min(e.sprites(), key=lambda s: s[2]); x, y = n[2], n[1]
        r = self.talk(x, y); done = []
        if not (e.text and e.cursor()): return '점원 메뉴가 열리지 않음: ' + r
        e.press('a', 6, 50)
        for name, q in items.items():
            for _ in range(40):
                if e.cursor() and e.m[0xCF7A] < 20 and self.stable(8): break
                e.press('b', 5, 10) if e.text and not e.cursor() else e.tick(6)
            inv = [W.ITEMS.get(v) for v in e.m[0xCF7B:0xCF7B + min(e.m[0xCF7A], 12)]]
            if name not in inv: done.append(f'{name} 없음(판매: {inv})'); continue
            had = dict(e.bag()); self.list_to(inv.index(name)); e.press('a', 6, 30)
            for _ in range(min(int(q), 99) - 1): e.press('up', 5, 6)
            e.press('a', 6, 40)
            for _ in range(20):
                if e.m[0xCC28] == 1 and e.cursor(): break
                e.tick(8)
            e.press('a', 6, 60)
            for _ in range(30):
                if dict(e.bag()) != had: break
                e.press('a', 5, 12)
            self.settle_list(); done.append(f'{name} {"구입함" if dict(e.bag()) != had else "구입 실패"}')
        for _ in range(12):
            if e.ready(): break
            e.press('b', 6, 24)
        return ', '.join(done)
    def settle_list(self):
        e = self.e
        for _ in range(20):
            if e.cursor() and e.m[0xCC28] != 1: return
            e.press('b' if e.text and not e.cursor() else 'a', 5, 14)
