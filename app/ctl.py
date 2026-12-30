"""개발용: 상태 확인과 외부 결정 전달.  ctl.py [JSON명령]"""
import asyncio, base64, json, sys
from pathlib import Path
from websockets.asyncio.client import connect
async def main():
    async with connect('ws://127.0.0.1:8377/ctl', max_size=None, ping_interval=None) as c:
        for raw in (sys.argv[1:] or ['{"t":"peek"}']):
            await c.send(raw if raw.startswith('{') else open(raw, encoding='utf-8').read()); r = json.loads(await c.recv())
        if len(sys.argv) > 1 and '"decide"' in sys.argv[-1]:
            await asyncio.sleep(1)
            for _ in range(560):
                await c.send('{"t":"peek"}'); r = json.loads(await c.recv())
                if r['pending'] or r['status']['question']: break
                await asyncio.sleep(.2)
        s = r['status']; print('\n'.join(f"[{l['kind']}] {l['text']}" for l in s['log'][-8:])); print('brain:', s['brain'], '| activity:', s['activity'], '| q:', s['question'])
        if r['pending']:
            print('-----'); print(r['pending']['text'])
            for i, p in enumerate(r['pending']['pngs']): Path('shots', f'p{i}.png').write_bytes(base64.b64decode(p))
            print('images:', len(r['pending']['pngs']))
sys.stdout.reconfigure(encoding='utf-8'); asyncio.run(main())
