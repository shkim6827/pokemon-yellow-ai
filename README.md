# pokemon-yellow-ai

AI가 포켓몬 옐로우 깨는 거 구경하려고 만든 거.

실행하면 브라우저에 게임보이가 뜨고 Claude가 알아서 플레이함. 중간에 직접 조작도 가능.

아직 웅이까지밖에 못 깼음. 풀베기, 파도타기를 안 만들어서 엔딩까지는 못 감.

## 실행 방법

```
git clone https://github.com/winning-sushi/pokemon-yellow-ai.git
cd pokemon-yellow-ai
pip install -r requirements.txt
```

`rom` 폴더에 한글판 옐로우 `.gb` 파일 넣기. 롬은 저작권 때문에 안 올림, 각자 구해야 함.

API 키 설정하고 실행 (키는 https://platform.claude.com 에서 발급)

```
$env:ANTHROPIC_API_KEY = "키"
python app/server.py
```

맥이나 리눅스는 첫 줄만 `export ANTHROPIC_API_KEY="키"` 로.

http://localhost:8377 접속하면 끝. 켜는 순간부터 AI가 돌아서 API 요금 나가니까 주의.

Claude Code 로그인돼 있으면 키 없어도 됨.

## 기타

- 방향키, X가 A버튼, Z가 B버튼, Enter 스타트, Shift 셀렉트
- 자동 저장됨. 처음부터 하려면 `python app/server.py --new`
- AI 없이 그냥 게임만 하려면 `--no-cli` 붙이고 화면에서 직접 조작 누르기
- 모델은 기본이 haiku. `POKE_MODEL` 환경변수로 sonnet, opus 변경 가능
- 5배속부터는 소리 안 남
- 윈도우 + 파이썬 3.14에서만 해봄

## 원리

게임 메모리에서 위치랑 HP 같은 걸 읽어서 화면 캡처랑 같이 AI한테 보냄. AI가 "체육관 가자" 하면 길 찾아서 걸어가는 건 코드가 함. 매 걸음 AI한테 물어보면 너무 느리고 비싸서 이렇게 했음.

메모리는 읽기만 해서 치트는 아님.

AI한테 주는 지시문은 `app/prompt.md` 에 있음. 이거 바꾸면 플레이 스타일도 바뀜.
