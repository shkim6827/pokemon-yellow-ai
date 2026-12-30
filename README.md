# 포켓몬 옐로우 AI 플레이어

Claude가 게임보이판 포켓몬스터 옐로우(한글판)를 플레이하고, 그 과정을 브라우저의 게임보이 화면으로 관전하는 프로그램입니다. 언제든 직접 조작으로 바꿀 수 있습니다.

- Claude는 목적지, 육성, 주요 전투를 판단합니다.
- 코드는 메모리를 읽어 상태를 정리하고 길찾기, 대화, 야생 전투, 상점, 회복을 처리합니다. 메모리 값을 고치지 않습니다.
- 되돌리기 어려운 결정은 화면에서 사용자에게 묻습니다.

## 준비

게임 ROM은 포함되어 있지 않습니다. 본인이 가진 한글판 파일을 `rom/yellow_kr.gb`로 넣으세요.

```
pip install -r requirements.txt
```

판단에는 로그인된 [Claude Code](https://claude.com/claude-code)(`claude` 명령)를 사용하며, 그 계정의 사용량이 소모됩니다.

## 실행

```
python app/server.py
```

http://localhost:8377 을 엽니다. 마지막 저장 지점에서 이어지고, `--new`를 붙이면 처음부터 시작합니다. 실행하면 AI가 바로 플레이를 시작합니다. `--no-cli`를 붙이면 Claude를 호출하지 않습니다.

- 조작: 방향키, Z = B, X = A, Enter = START, Shift = SELECT
- 모델: 환경변수 `POKE_MODEL` (기본값 `haiku`)
- 소리는 4배속까지만 나옵니다.

## 구조

| 파일 | 역할 |
|---|---|
| `app/emu.py` | PyBoy 에뮬레이터, 메모리 읽기, 저장 |
| `app/world.py` | ROM에서 맵, 기술, 상성 데이터 읽기 |
| `app/nav.py` | 전역 길찾기 |
| `app/agent.py` | 이동, 전투, 상점 등 행동 실행 |
| `app/brain.py`, `app/prompt.md` | Claude 호출과 지시문 |
| `app/server.py`, `app/index.html` | 관전 서버와 게임보이 화면 |
| `app/ctl.py`, `tools/` | 개발용 도구 |

## 현재 상태

첫 체육관(회색배지)까지 클리어했습니다. 풀베기, 파도타기, 괴력 같은 필드 기술과 이후 체육관 퍼즐은 아직 구현되지 않아 끝까지 진행할 수 없습니다.
