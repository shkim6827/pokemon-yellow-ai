"""Claude Code CLI를 도구 없이 호출해 다음 행동(JSON)을 받는다. 실패하면 외부 결정(ctl.py)을 기다린다."""
import base64, json, re, subprocess, threading, time, os
from world import ROOT
SYS = (ROOT / 'app' / 'prompt.md').read_text(encoding='utf-8')
MODEL = os.environ.get('POKE_MODEL', 'haiku')

def parse(s):
    i, j = s.find('{'), s.rfind('}')
    d = json.loads(s[i:j + 1])
    if not isinstance(d.get('action'), dict) or 'type' not in d['action']: raise ValueError('action 없음')
    return d

class Brain:
    def __init__(self): self.p = None; self.turns = 0; self.status = '대기'; self.pending = None; self._ext = None; self.calls = 0; self.use_cli = True
    def _start(self):
        self.stop()
        self.p = subprocess.Popen(['claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--tools', '', '--setting-sources', '',
            '--strict-mcp-config', '--no-session-persistence', '--model', MODEL, '--system-prompt', SYS], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding='utf-8', cwd=str(ROOT), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.turns = 0
    def stop(self):
        if self.p:
            try: self.p.kill()
            except OSError: pass
            self.p = None
    def _call(self, text, pngs):
        if not self.p or self.p.poll() is not None or self.turns >= 12: self._start()
        c = [{'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': base64.b64encode(x).decode()}} for x in pngs]
        c.append({'type': 'text', 'text': text})
        self.p.stdin.write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': c}}) + '\n'); self.p.stdin.flush(); self.turns += 1
        for line in self.p.stdout:
            d = json.loads(line)
            if d.get('type') == 'result':
                self.calls += 1
                if d.get('is_error'): self.stop(); raise RuntimeError(str(d.get('result'))[:200])
                return d.get('result') or ''
        raise RuntimeError('claude 프로세스가 종료됨')
    def external(self, d): self._ext = d
    def ask(self, text, pngs):
        """비동기 요청. 결과를 담을 dict를 돌려준다."""
        box = {}; self._ext = None; self.pending = dict(text=text, pngs=pngs, t=time.time())
        def run():
            err = ''
            while 'r' not in box:
                if self._ext: box['r'] = self._ext; break
                if self.use_cli:
                    try:
                        self.status = '생각 중'
                        box['r'] = parse(self._call(text + (f'\n(직전 응답 오류: {err}. JSON만 출력)' if err else ''), pngs)); break
                    except (ValueError, json.JSONDecodeError) as x: err = str(x)[:100]; self.status = '응답 형식 오류, 재시도'; time.sleep(2); continue
                    except Exception as x: self.status = 'Claude 호출 실패: ' + str(x)
                else: self.status = '외부 결정 대기'
                for _ in range(300 if self.use_cli else 10):
                    if self._ext: break
                    time.sleep(.1)
            self.status = '실행 중'; self.pending = None
        threading.Thread(target=run, daemon=True).start(); return box
