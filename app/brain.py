"""Claude에게 다음 행동(JSON)을 받는다. ANTHROPIC_API_KEY가 있으면 API를, 없으면 로그인된 Claude Code를 쓴다."""
import base64, getpass, json, os, shutil, subprocess, sys, threading, time
from world import ROOT
SYS = (ROOT / 'app' / 'prompt.md').read_text(encoding='utf-8')
MODEL = os.environ.get('POKE_MODEL', 'haiku')
API_MODEL = {'haiku': 'claude-haiku-5-5', 'sonnet': 'claude-sonnet-5-6', 'opus': 'claude-opus-5-6'}.get(MODEL, MODEL)

def setup():
    """키도 Claude Code도 없으면 터미널에서 키를 입력받는다. 파일에는 저장하지 않는다."""
    if os.environ.get('ANTHROPIC_API_KEY'): return 'Claude API'
    if shutil.which('claude'): return 'Claude Code'
    if sys.stdin and sys.stdin.isatty():
        k = getpass.getpass('Anthropic API 키(입력해도 보이지 않음): ').strip()
        if k: os.environ['ANTHROPIC_API_KEY'] = k; return 'Claude API'
    raise SystemExit('ANTHROPIC_API_KEY 환경변수를 설정하거나 Claude Code에 로그인하세요.')

def parse(s):
    i, j = s.find('{'), s.rfind('}')
    d = json.loads(s[i:j + 1])
    if not isinstance(d.get('action'), dict) or 'type' not in d['action']: raise ValueError('action 없음')
    return d

class Brain:
    def __init__(self): self.p = None; self.turns = 0; self.status = '대기'; self.pending = None; self._ext = None; self.calls = 0; self.use_cli = True; self.client = None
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
    def _api(self, content):
        import anthropic
        self.client = self.client or anthropic.Anthropic()
        try:
            r = self.client.messages.create(model=API_MODEL, max_tokens=16000, output_config={'effort': 'low'},
                system=[{'type': 'text', 'text': SYS, 'cache_control': {'type': 'ephemeral'}}], messages=[{'role': 'user', 'content': content}])
        except anthropic.AuthenticationError: raise RuntimeError('API 키가 올바르지 않음')
        except anthropic.NotFoundError: raise RuntimeError(f'모델을 찾을 수 없음: {API_MODEL}')
        except anthropic.RateLimitError: raise RuntimeError('API 사용 한도 초과, 잠시 뒤 재시도')
        except anthropic.APIStatusError as x: raise RuntimeError(f'API 오류 {x.status_code}: {x.message}'[:200])
        except anthropic.APIConnectionError: raise RuntimeError('API에 연결할 수 없음')
        self.calls += 1
        if r.stop_reason in ('refusal', 'max_tokens'): raise RuntimeError(f'응답이 끝나지 않음: {r.stop_reason}')
        return ''.join(b.text for b in r.content if b.type == 'text')
    def _call(self, text, pngs):
        c = [{'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': base64.b64encode(x).decode()}} for x in pngs] + [{'type': 'text', 'text': text}]
        if os.environ.get('ANTHROPIC_API_KEY'): return self._api(c)
        if not self.p or self.p.poll() is not None or self.turns >= 12: self._start()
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
