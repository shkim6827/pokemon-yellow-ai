# pokemon-yellow-ai

Claude가 포켓몬스터 옐로우(한글판)를 플레이하는 프로그램입니다.

실행하면 브라우저에 게임보이가 하나 뜨고, AI가 버튼을 눌러가며 게임하는 걸 볼 수 있습니다. 보다가 답답하면 직접 조작으로 바꿔서 하셔도 됩니다.

지금은 웅이까지 깼습니다. 웅이 잡겠다고 22번 도로에서 레벨 3짜리 망키를 한참 키우더니 결국 이기긴 하더라고요. 풀베기나 파도타기는 아직 안 만들어서 엔딩까지는 못 갑니다.

## 사용법

포켓몬 옐로우 롬 파일은 알아서 구해서 `rom` 폴더에 넣으면 됩니다. 한글판 `.gb` 파일이어야 하고 파일 이름은 상관없습니다.

```bash
git clone https://github.com/winning-sushi/pokemon-yellow-ai.git
cd pokemon-yellow-ai
pip install -r requirements.txt

$env:ANTHROPIC_API_KEY = "API 키"   # 맥/리눅스는 export ANTHROPIC_API_KEY="API 키"
python app/server.py                # localhost:8377 에서 시작
```

API 키는 https://platform.claude.com 에서 발급받으시면 됩니다. Claude Code에 로그인되어 있으면 키 없이도 돌아갑니다.

켜자마자 AI가 플레이를 시작해서 그때부터 요금이 나갑니다. 안 볼 때는 꺼두세요.

## 조작

방향키, X(A버튼), Z(B버튼), Enter(START), Shift(SELECT)

진행 상황은 자동으로 저장되고, 처음부터 다시 하려면 뒤에 `--new`를 붙이면 됩니다. AI 없이 게임만 하고 싶으면 `--no-cli`로 켜고 화면에서 직접 조작을 누르세요.

기본 모델은 제일 싼 haiku입니다. 바꾸려면 `POKE_MODEL` 환경변수에 sonnet이나 opus를 넣으면 됩니다.

## 참고

처음부터 끝까지 AI가 누르는 건 아닙니다. 한 걸음마다 물어보면 느리고 돈도 많이 들어서, AI는 어디로 갈지랑 중요한 전투만 정하고 길찾기나 야생 전투는 코드로 처리했습니다. 위치나 HP는 게임 메모리에서 읽어오는데, 읽기만 하고 값을 바꾸지는 않습니다.

AI한테 주는 지시문은 `app/prompt.md`에 있으니 다르게 플레이시키고 싶으면 여기를 고치면 됩니다.

윈도우(Python 3.14)에서만 돌려봤습니다. 맥이나 리눅스는 안 해봐서 모르겠네요.
