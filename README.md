# loop-browser

agent loop(agent 가 도구를 부르고 결과를 읽기를 되풀이하는 흐름)가 웹 페이지를 열 때 쓰는 명령줄 도구다. URL 하나를 열어, 받은 페이지가 본문인지 관문인지 판정해 상태로 알려 준다. 관문은 봇 확인 화면, 차단 화면, 로그인 벽, 속도 제한처럼 본문 대신 나오는 화면이다. 관문이면 받은 화면을 파일에 남기기는 하지만, 상태를 관문으로 알려서 loop 가 그것을 본문으로 읽지 않게 한다.

지금 있는 것은 판정과, 판정이 맞는지 재는 시험대(정답을 붙인 URL 20개)다. 관문을 넘는 기능은 아직 없다. 창을 띄워 여는 엔진 `headed-stealth` 는 있지만, 그것이 관문을 넘는지는 아직 재지 않았다.

## 왜 필요한가

이 프로젝트 전에 쓰던 도구는 관문 화면을 열어도 성공으로 돌려줬다. Chrome DevTools MCP 에서도 modal 뒤에서 tool 이 계속 성공을 돌려준 일이 issue 로 올라왔다(#2199). 이 프로젝트 전에 조사에 쓰던 `browser.py` 도 HTTP 상태와 화면을 보지 않아서 관문 화면에 종료 코드 0 을 낸다. 이것은 코드를 읽고 이끌어 낸 것이고, 돌려서 재지는 않았다. 성공으로 돌아온 관문 화면은 loop 가 본문으로 읽게 된다.

만드는 사람이 정한 방향은 셋이다. 봇 방어를 넘는 기능을 넣고, 사람이 agent 의 작업 중에 끼어들지 않고, agent loop 에 맞게 만든다. agent 는 이 방향을 "막힌 페이지를 본문으로 돌려주지 않는다"를 포함한 한 문장(one-pager 의 defining constraint)으로 묶었다. 이 도구는 관문을 넘고, 넘지 못하면 loop 가 읽을 수 있는 상태로 돌려주려 한다. 지금은 뒤쪽(상태로 돌려주기)까지 왔다.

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

엔진은 페이지를 실제로 여는 부분이고, 갈아 끼울 수 있게 둔다. 지금 엔진은 둘이고 둘 다 Chromium 이다. `headless` 는 창 없이 열고, `headed-stealth` 는 창을 띄우고 자동화 표시(사이트가 봇을 알아보는 단서인 `navigator.webdriver` 같은 것)를 끄고 연다.

계획은 사다리다. 관문이 나오면 사이트에 덜 들키는 다음 칸으로 넘긴다: 보통 Chromium → 사이트가 자동화를 알아보는 곳을 고친 Playwright fork → Firefox 기반 stealth 브라우저 → 다른 IP. 둘째 칸부터는 아직 없고, 자동으로 넘기는 일도 아직 없다. `headed-stealth` 가 이 사다리의 어느 칸인지는 정하지 않았다.

## 한 번 부르면 일어나는 일

`https://example.com` 을 열 때 걸음마다 나오는 값이다. 아래 출력은 2026-11-30 에 실제로 돌린 결과다.

| 걸음 | 하는 쪽 | 일어나는 일 | 나오는 값 |
|---|---|---|---|
| 1 | agent loop | 명령을 부른다 | `uv run --quiet loop_browser.py open https://example.com --out page.txt` |
| 2 | 엔진(`headless`) | Chromium 을 창 없이 띄우고 보통 브라우저의 User-Agent 와 `ko-KR` 로 페이지를 연다. load 를 기다린 뒤 network 가 조용해질 때까지 최대 10초, 다시 1.5초를 기다린다 | HTTP 200, 제목 `Example Domain` |
| 3 | 판정기 | 아래 판정 순서의 어느 것에도 걸리지 않아 본문으로 본다 | `ok` |
| 4 | `loop_browser.py` | 본문을 파일에 쓴다. 첫 세 줄은 제목, 마지막 주소, HTTP 상태다 | `page.txt` 의 첫 줄 `# Example Domain` |
| 5 | `loop_browser.py` | JSON 한 줄을 내고 종료 코드로 끝난다 | 아래 출력, 종료 코드 0 |

```json
{"state": "ok", "signals": [], "http": 200, "final_url": "https://example.com/", "title": "Example Domain", "chars": 917, "engine": "headless"}
```

관문이면 3번에서 상태가 달라지고, `signals` 에 판정의 근거가 든다. 찾은 문구(`"just a moment"`), HTTP 상태(`"http 403"`), 로그인 화면 주소(`"url /login"`) 같은 것이다. 예를 들어 제목에 "Just a moment" 가 있으면 상태는 `challenge`, `signals` 는 `["just a moment"]`, 종료 코드는 10 이다. 판정기는 아래 순서로 본다. 문구 목록은 `loop_browser.py` 의 `CHALLENGE_PHRASES`, `BLOCKED_PHRASES`, `AUTHWALL_PHRASES` 에 있다.

1. HTTP 429 이면 `ratelimited` 다.
2. 제목에서 봇 확인 문구를 찾으면 `challenge`, 차단 문구를 찾으면 `blocked` 다. 본문이 1,500자 이하로 짧을 때만 본문에서도 찾는다. 긴 본문은 관문 화면이 아니라고 보고, 글 속에 우연히 나온 문구로 관문을 잘못 판정하지 않으려는 것이다.
3. 마지막 주소가 로그인 화면 주소(`/login`, `?next=` 같은 것)이거나, 본문이 1,500자 이하이고 로그인 문구가 있으면 `authwall` 이다.
4. HTTP 401·407 이면 `authwall`, 403·999(LinkedIn 이 막을 때 내는 비표준 코드) 나 그 밖의 400 이상이면 `blocked` 다.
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

명령 인자가 잘못되면 argparse 가 종료 코드 2 로 끝낸다(`error` 와 같은 코드다). Chromium 이 없으면 종료 코드 3 이다. `partial` 은 계획에만 있는 상태다. 접힌 답글이나 다음 쪽처럼 열어야 보이는 부분을 끝까지 펼치지 못했을 때 알리려는 것이다.

## 돌리기

`git clone https://github.com/uwonu606/loop-browser` 로 받는다. [uv](https://docs.astral.sh/uv/) 가 있어야 한다. Chromium 이 없으면 `uv run --with playwright playwright install chromium` 으로 받는다.

| 명령 | 하는 일 |
|---|---|
| `uv run --quiet loop_browser.py open <url> --out page.txt [--engine headless\|headed-stealth]` | 페이지 하나를 연다 |
| `uv run --quiet bench/run.py <engine> <run-name>` | 시험대의 URL 을 모두 연다. 한 번 돌린 결과 묶음(판)을 `bench/runs/<run-name>/` 에 저장한다. network 를 쓰고 3분쯤 걸린다 |
| `uv run --quiet bench/rejudge.py <run-name>` | 저장한 판을 지금 판정기로 다시 채점한다. network 를 쓰지 않는다 |

`headed-stealth` 의 profile 은 `~/.loop-browser/profiles/headed-stealth` 에 남는다.

## 지금 어디까지 왔나

시험대 `bench/urls.tsv` 에는 URL 20개가 있다. 본문 10개와 관문 10개(`blocked` 4, `challenge` 3, `authwall` 3)다. 2026-11-29 첫 판(`headless`, 한 기계·한 IP)에서 관문 10개 가운데 9개를 관문으로 잡았고, 본문을 관문으로 잘못 본 것은 0개였다.

이 점수는 낙관적이다. 첫 판을 본 뒤 판정기에 한국어·일본어 관문 문구를 더하고 같은 판으로 다시 채점한 값이기 때문이다. 그 판에 맞춰 고친 판정기를 같은 판으로 채점했으니 점수가 좋게 나온다. 판정기를 고칠 때 보지 않은 새 판으로 다시 재야 한다. 놓친 하나와 세부는 [`docs/HANDOFF.md`](docs/HANDOFF.md)의 지금 상태에 있다.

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
