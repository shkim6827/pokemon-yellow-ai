"""게임보이 플레이어 + 관전 서버. http://localhost:8377"""
import asyncio, base64, http, json, sys, threading, time, traceback
from websockets.asyncio.server import serve
from websockets.http11 import Response
from websockets.datastructures import Headers
import world as W
from emu import Emu, Takeover, BTN
from brain import Brain, setup
from agent import Agent, BADGES
PORT = 8377
MODE = '없음' if '--no-cli' in sys.argv else setup()
e = Emu(); brain = Brain(); ag = Agent(e, brain); cmds = []
if '--no-cli' in sys.argv: brain.use_cli = False

def boot():
    for n in ('auto', 'probe'):
        if (W.ROOT / 'states' / (n + '.state')).exists() and '--new' not in sys.argv: ag.load(n); return ag.say('시스템', f'{n} 저장 지점에서 이어함')
    ag.say('시스템', '처음부터 시작'); sp, e.speed = e.speed, 0
    e.tick(900, False)
    for _ in range(3): e.press('start', 6, 94)
    e.speed = sp

def game():
    booted = False
    while True:
        try:
            if not booted: boot(); booted = True
            while cmds: cmds.pop(0)()
            if e.mode == 'human': e.human_loop()
            else: ag.turn()
        except Takeover: brain._ext = None; ag.crops = []
        except Exception:
            traceback.print_exc(); ag.say('오류', traceback.format_exc().strip().splitlines()[-1]); e.release_all()
            try: e.tick(60)
            except Takeover: pass

def status():
    m = e.m; mp = m[0xD35D]
    return dict(t='status', mode=e.mode, speed=e.speed, paused=e.paused, held=list(e.held), map=W.MAPS.get(mp, '?'), x=m[0xD361], y=m[0xD360], money=e.money(),
        badges=e.badges(), party=[dict(name=p['name'], dex=W.dex(p['id']), level=p['level'], hp=p['hp'], maxhp=p['maxhp'], status=p['status']) for p in e.party()],
        thought=ag.thought, goal=ag.mem['goal'], activity=ag.activity, brain=brain.status, question=ag.question, decisions=ag.mem['decisions'], log=ag.log[-60:], frames=e.frames)

async def ws(c):
    async def frames():
        last = -1; k = 0; ap = e.audio_base + len(e.audio)
        while True:
            if e.seq != last: last = e.seq; await c.send(e.frame)
            base, buf = e.audio_base, list(e.audio); end = base + len(buf)
            if end - ap > 30 or ap > end: ap = max(base, end - 3)
            if end - ap >= 2: await c.send(b'A' + b''.join(buf[max(0, ap - base):])); ap = end
            k += 1
            if k % 12 == 0:
                try: await c.send(json.dumps(status(), ensure_ascii=False))
                except (KeyError, IndexError, ValueError): pass
            await asyncio.sleep(1 / 60)
    task = asyncio.create_task(frames()) if c.request.path != '/ctl' else None
    try:
        async for raw in c:
            d = json.loads(raw); t = d.get('t')
            if t == 'input' and d.get('b') in BTN: e.inputs.put((d['b'], bool(d.get('d'))))
            elif t == 'mode': e.mode = 'human' if d['v'] == 'human' else 'ai'; e.paused = False
            elif t == 'speed': e.speed = max(0.0, min(20.0, float(d['v'])))
            elif t == 'pause': e.paused = bool(d['v'])
            elif t == 'answer' and ag.question: ag.answer = str(d['v'])[:300]
            elif c.request.path == '/ctl':
                if t == 'decide': brain.external(d['v'])
                elif t == 'cli': brain.use_cli = bool(d['v'])
                elif t == 'load':
                    n = d['v']; cmds.append(lambda: ag.load(n)); e.mode = 'human'; await asyncio.sleep(.2); e.mode = 'ai'
                p = brain.pending
                await c.send(json.dumps(dict(status=status(), pending=p and dict(text=p['text'], pngs=[base64.b64encode(x).decode() for x in p['pngs']])), ensure_ascii=False))
    finally:
        if task: task.cancel()

def http_(conn, req):
    if req.headers.get('Upgrade', '').lower() == 'websocket': return None
    if req.path.split('?')[0] != '/': return conn.respond(http.HTTPStatus.NOT_FOUND, 'not found\n')
    b = (W.ROOT / 'app' / 'index.html').read_bytes()
    return Response(200, 'OK', Headers([('Content-Type', 'text/html; charset=utf-8'), ('Content-Length', str(len(b))), ('Cache-Control', 'no-store')]), b)

async def main():
    threading.Thread(target=game, daemon=True).start()
    async with serve(ws, '127.0.0.1', PORT, process_request=http_, origins=[f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}', None], max_queue=64):
        print(f'AI 연결: {MODE}\nhttp://localhost:{PORT}', flush=True); await asyncio.Future()
asyncio.run(main())
