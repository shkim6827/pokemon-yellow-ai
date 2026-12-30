# pokemon-yellow-ai

Claude한테 포켓몬 옐로우(한글판)를 시켜보는 프로젝트.

브라우저에 게임보이가 뜨고, AI가 버튼 누르면서 플레이하는 걸 옆에서 구경할 수 있다. 보다가 답답하면 직접 조작으로 바꿔도 된다.

지금은 웅이까지 깼다. 풀베기나 파도타기 같은 필드 기술이 아직 없어서 엔딩은 못 본다.

## 실행

Python 3.10 이상. (3.14, 윈도우에서만 돌려봤다)

```
git clone https://github.com/winning-sushi/pokemon-yellow-ai.git
cd pokemon-yellow-ai
pip install -r requirements.txt
```

ROM은 저작권 때문에 안 올렸다. 갖고 있는 한글판 `.gb` 파일을 `rom/` 폴더에 넣으면 된다. 파일 이름은 아무거나 괜찮다.

그다음 API 키를 넣고 실행.

```
# PowerShell
$env:ANTHROPIC_API_KEY = "키"

# mac / linux
export ANTHROPIC_API_KEY="키"

python app/server.py
```

http://localhost:8377 로 들어가면 된다. 켜자마자 AI가 플레이를 시작하고, 그때부터 API 요금이 나간다.

키는 [Claude Console](https://platform.claude.com/)에서 만든다. 키 대신 로그인된 Claude Code가 있으면 그걸 쓴다.

## 옵션

- `--new` : 처음부터 시작. 안 붙이면 마지막 저장에서 이어간다
- `--no-cli` : AI 없이 켜기. 화면에서 "직접 조작"을 누르면 그냥 에뮬레이터로 쓸 수 있다
- `POKE_MODEL` : `haiku`(기본), `sonnet`, `opus`

키보드는 방향키, Z(B), X(A), Enter(START), Shift(SELECT). 소리는 4배속까지만 난다.

## 어떻게 돌아가나

화면만 보여주고 버튼을 고르게 하면 느리고 길도 자주 잃는다. 그래서 역할을 나눴다.

- 게임 메모리에서 위치, HP, 파티 같은 걸 읽어서 글로 정리한 다음 화면 캡처랑 같이 AI한테 보낸다
- AI는 "체육관으로 가", "2번 기술 써" 정도만 정한다
- 길찾기, 대화 넘기기, 야생 전투는 코드가 한다

메모리는 읽기만 한다. 레벨이나 돈을 고치는 치트는 없다. 화석 고르기처럼 되돌리기 힘든 건 AI가 화면에서 물어보게 했다.

| 파일 | |
|---|---|
| `app/agent.py` | 이동, 전투, 상점 |
| `app/nav.py` | 길찾기 |
| `app/brain.py` | AI 호출 |
| `app/prompt.md` | AI한테 주는 지시문 |
| `app/emu.py` | 에뮬레이터(PyBoy), 메모리 읽기 |
| `app/world.py` | ROM에서 맵, 기술 데이터 읽기 |
| `app/server.py`, `app/index.html` | 화면 |

게임 저작권은 원저작자에게 있고, 이 프로젝트는 닌텐도와 관계없다.
