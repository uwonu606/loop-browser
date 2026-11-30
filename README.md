# loop-browser

agent loop 가 웹 페이지를 열 때 쓰는 브라우저 층이다. URL 하나를 열어, 받은 페이지가 본문인지 관문인지 판정해 돌려준다. 관문은 봇 확인 화면, 차단 화면, 로그인 벽, 속도 제한처럼 본문 대신 나오는 화면이다. 관문 화면은 본문으로 돌려주지 않는다.

지금은 막힘 판정과 그것을 재는 시험대까지 있다. 봇 방어를 넘는 엔진은 아직 시험대에서 재지 않았다.

## 왜 필요한가

agent 가 쓰는 브라우저 도구는 관문 화면을 열어도 성공으로 돌려준다. Chrome DevTools MCP 에서는 modal 뒤에서 tool 이 계속 성공을 돌려준 일이 issue 로 올라왔다(#2199). 이 프로젝트 전에 조사에 쓰던 `browser.py` 도 HTTP 상태와 화면을 보지 않아서 관문 화면에 종료 코드 0 을 낸다. 이것은 코드를 읽고 이끌어 낸 것이고, 돌려서 재지는 않았다. 그러면 loop 는 "Just a moment..." 같은 화면을 본문으로 읽고 다음 일로 넘어간다.

만드는 사람이 정한 방향은 셋이다. 봇 방어를 넘는 기능을 넣고, 사람이 agent 의 작업 중에 끼어들지 않고, agent loop 에 맞게 만든다. 그래서 이 층은 관문을 넘거나, 넘지 못하면 loop 가 읽을 수 있는 상태로 돌려준다.

## 전체 그림

```
agent loop
   │  loop_browser.py open <url> --out page.txt
   ▼
엔진이 페이지를 연다 (headless 또는 headed-stealth)
   │  HTTP 상태, 마지막 주소, 제목, 본문 글자
   ▼
판정기가 본문인지 관문인지 정한다
   │
   ├─▶ page.txt      본문 (관문이어도 받은 화면을 그대로 남긴다)
   ├─▶ stdout        JSON 한 줄 (상태와 판정의 표지)
   └─▶ 종료 코드      상태마다 다르다
```

엔진은 갈아 끼우는 칸으로 둔다. 관문이 나오면 다음 칸의 엔진으로 넘기는 사다리(보통 Chromium → 탐지 지점을 고친 Playwright fork → Firefox 기반 stealth → 다른 IP)를 계획했고, 지금 있는 칸은 `headless` 와 `headed-stealth` 둘이다.

## 한 번 부르면 일어나는 일

`https://example.com` 을 열 때 걸음마다 나오는 값이다. 아래 출력은 2026-11-30 에 실제로 돌린 결과다.

| 걸음 | 하는 쪽 | 일어나는 일 | 나오는 값 |
|---|---|---|---|
| 1 | agent loop | 명령을 부른다 | `uv run --quiet loop_browser.py open https://example.com --out page.txt` |
| 2 | 엔진(`headless`) | Chromium 을 창 없이 띄우고 보통 브라우저의 User-Agent 와 `ko-KR` 로 페이지를 연다. load 를 기다린 뒤 network 가 조용해질 때까지 최대 10초, 다시 1.5초를 기다린다 | HTTP 200, 제목 `Example Domain` |
| 3 | 판정기 | HTTP 상태가 429 가 아니고, 관문 문구도 로그인 화면 주소도 없고, HTTP 상태가 400 아래라서 본문으로 본다 | `ok` |
| 4 | `loop_browser.py` | 본문을 파일에 쓴다. 첫 세 줄은 제목, 마지막 주소, HTTP 상태다 | `page.txt` 의 첫 줄 `# Example Domain` |
| 5 | `loop_browser.py` | JSON 한 줄을 내고 종료 코드로 끝난다 | 아래 출력, 종료 코드 0 |

```json
{"state": "ok", "signals": [], "http": 200, "final_url": "https://example.com/", "title": "Example Domain", "chars": 917, "engine": "headless"}
```

관문이면 3번에서 상태가 달라지고, `signals` 에 판정의 표지가 든다. 예를 들어 제목에 "Just a moment" 가 있으면 `challenge` 와 종료 코드 10 이 나온다. 판정기는 아래 순서로 본다.

1. HTTP 429 이면 `ratelimited` 다.
2. 제목에서 봇 확인 문구를 찾으면 `challenge`, 차단 문구를 찾으면 `blocked` 다. 본문이 1,500자 이하이면 본문에서도 찾는다.
3. 마지막 주소가 로그인 화면 주소(`/login`, `?next=` 같은 것)이거나, 본문이 1,500자 이하이고 로그인 문구가 있으면 `authwall` 이다.
4. HTTP 401·407 이면 `authwall`, 403·999 나 그 밖의 400 이상이면 `blocked` 다.
5. 어디에도 걸리지 않으면 `ok` 다.

## 상태

| 상태 | 뜻 | 종료 코드 |
|---|---|---|
| `ok` | 본문이다 | 0 |
| `challenge` | 봇 확인 화면이다(Cloudflare, reCAPTCHA 등) | 10 |
| `blocked` | 확인 단계 없이 막혔다 | 11 |
| `authwall` | 로그인해야 보인다 | 12 |
| `ratelimited` | 너무 자주 열어 막혔다 | 13 |
| `error` | 페이지를 여는 중에 브라우저가 오류를 냈다 | 2 |

인자가 잘못되면 종료 코드 5 로 끝난다. 끝까지 펼치지 못한 페이지를 알리는 `partial` 은 계획에만 있고 아직 없다.

## 돌리기

[uv](https://docs.astral.sh/uv/) 가 있어야 한다. Chromium 이 없으면 `uv run --with playwright playwright install chromium` 으로 받는다.

| 명령 | 하는 일 |
|---|---|
| `uv run --quiet loop_browser.py open <url> --out page.txt [--engine headless\|headed-stealth]` | 페이지 하나를 연다 |
| `uv run --quiet bench/run.py <engine> <run-name>` | 시험대의 URL 을 모두 연다. network 를 쓰고 3분쯤 걸린다 |
| `uv run --quiet bench/rejudge.py <run-name>` | 저장한 판을 지금 판정기로 다시 채점한다. network 를 쓰지 않는다 |

`headed-stealth` 는 같은 Chromium 을 창을 띄워 열고 자동화 표시를 끈다. profile 은 `~/.loop-browser/profiles/headed-stealth` 에 남는다.

## 지금 어디까지 왔나

시험대 `bench/urls.tsv` 에는 URL 20개가 있다. 본문 10개와 관문 10개(`blocked` 4, `challenge` 3, `authwall` 3)다. 2026-11-29 첫 판(`headless`, 한 기계·한 IP)에서 관문 10개 가운데 9개를 관문으로 잡았고, 본문을 관문으로 잘못 본 것은 0개였다.

이 점수는 낙관적이다. 첫 판을 본 뒤 판정기에 한국어·일본어 관문 문구를 더하고 같은 판으로 다시 채점한 값이기 때문이다. 판정기를 맞추지 않은 판으로 다시 재야 한다. 놓친 하나와 세부는 [`docs/HANDOFF.md`](docs/HANDOFF.md)의 지금 상태에 있다.

아직 없는 것은 `partial` 과 끝까지 펼치기, `ratelimited` 의 retry-after, 호스트마다의 속도 조절, 사다리의 둘째 칸부터다.

다음 일은 이 순서다.

1. 판정기를 맞추지 않은 새 판(다른 날, 다른 URL)으로 첫 판 점수를 다시 잰다.
2. 관문 10곳을 `headed-stealth` 와 탐지 지점을 고친 Playwright fork 로 열어 `headless` 와 비교한다.
3. `partial` 판정과 끝까지 펼치기를 넣는다.

## 문서

| 문서 | 언제 읽나 |
|---|---|
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | 이어 받을 때. 누가 무엇을 왜 정했는지, 지금 상태의 세부, 토대가 된 관찰, open questions |
| [`docs/constraints/agent-browser.md`](docs/constraints/agent-browser.md) | 새 요구를 받을지 판정할 때. 지켜야 할 제약, 할 것과 쳐낼 것, 바꿀 때의 규칙 |
| [`AGENTS.md`](AGENTS.md) | 이 저장소에서 일하는 agent 가 읽는다 |
