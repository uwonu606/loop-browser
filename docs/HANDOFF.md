# loop-browser — 이어 받는 사람을 위한 기록
2026-11-29

이 저장소를 만들기 전에 저장소 밖에서 조사를 했다. 그 결과 가운데 여기서 정한 토대만 이 파일에 옮겼고, 조사 원문은 저장소에 없다. 이 파일과 `docs/constraints/agent-browser.md`(one-pager)만 읽으면 다음 일을 이어 갈 수 있게 쓴다. 새 요구를 거르는 기준은 one-pager이고, 이 파일은 그 기준이 어디서 왔는지와 지금 어디까지 왔는지를 적는다.

## 정한 것과 누가 정했나

"agent가 정함"은 사용자가 그 결정의 내용을 자기 말로 고르거나 고치지 않았다는 뜻이다. 사용자가 "그렇게 해"처럼 권한 쪽을 받아들인 결정도 agent가 정한 것으로 둔다.

| 결정 | 누가 | 근거 |
|---|---|---|
| 봇 방어 우회를 넣는다 · 사람이 작업 중에 끼어들지 않는다 · agent loop에 맞게 만든다 | 사용자 | 2026-11-29 "봇 방어 우회 같은 기능과 사람이 에이전트 작업 중에 끼어들지 않고 에이전트 loop에 적합한 방식으로 만들고 싶어." agent가 권한 "막히는 곳은 사람이 같은 창에서 한 번 넘기고, agent가 그 창의 상태를 그대로 이어 쓴다"는 이 말로 버려졌다 |
| 위 말을 one-pager의 defining constraint 한 문장으로 묶음("막힌 페이지를 본문으로 돌려주지 않는다" 포함) | agent | 사용자 말 + Chrome DevTools MCP #2199(modal 뒤에서 tool이 계속 성공을 돌려줌) |
| 로그인은 loop 밖 준비 단계에서 사람이 한 번 한다 | agent | "작업 중에"를 작업 전 준비까지 넓혀 읽지 않음. 넓히면 비밀번호를 받아야 해 "비밀번호를 받지 않는다"가 깨진다 |
| 확인 단계 없이 막는 WAF 403은 같은 IP로 되풀이하지 않고 `blocked`로 돌려준다 | agent (사용자 답 "그렇게 해") | 같은 IP로 두드리면 IP와 로그인 계정이 함께 제한될 수 있다 |
| "한 번에 페이지 하나, 클릭·스크롤 없음"을 놓고 끝까지 펼쳐 읽는다, 못 펼치면 `partial` | agent (사용자 답 "그렇게 해") | 지난 조사 기록에서 접힘·첫 쪽만으로 덜 받은 경우 23건(x.com 답글 254개 중 34개, reddit "답글 더 보기") |
| 첫 진입점 = 막힘 판정 + 막힘 시험대 | agent | 지금 쓰던 도구가 관문 화면을 성공으로 돌려준다, 우회 효과를 재려면 기준이 먼저 |
| 쓰는 사람 = 먼저 사용자 자신의 agent 조사 일 | agent | 이력이 모두 자기 조사 일에서 나왔다. 남에게 내놓으면 약관·robots 판단을 다시 연다(one-pager tripwire) |
| 저장소 이름 `loop-browser` | agent | `agent-browser`는 vercel-labs 도구 이름과 겹친다 |
| 시험대 정답은 지난 기록이 아니라 2026-11-29 저장한 본문을 읽고 붙인다 | agent | 기록과 오늘 본 페이지가 5곳에서 달랐다(사이트가 바뀜) |

## 지금 상태

- `loop_browser.py open <url> --out FILE [--engine headless|headed-stealth]`: 페이지 본문을 파일에 쓰고 상태(`ok`·`challenge`·`blocked`·`authwall`·`ratelimited`·`error`)를 JSON 한 줄과 종료 코드로 낸다. 페이지를 가져오는 방식(headless, 보통 UA, ko-KR)은 이 프로젝트 전에 조사에서 쓰던 `browser.py`의 `open`과 같다.
- 엔진은 `headless`와 `headed-stealth`(창을 띄우고 자동화 표시를 끈 같은 Chromium) 두 칸이다. one-pager의 엔진 사다리(보통 Chromium → 탐지 지점을 고친 Playwright fork → Firefox 기반 stealth → 다른 IP)에서 `headed-stealth`가 어느 칸인지 정한 기록은 없다.
- 아직 없는 것: `partial`과 끝까지 펼치기, `ratelimited`의 retry-after, 호스트별 속도 조절, 사다리의 둘째 칸부터(Playwright fork, Firefox 기반 stealth, 다른 IP).
- 시험대 `bench/urls.tsv` 20개 — 본문 10, 관문 10(blocked 4·challenge 3·authwall 3). 관문 쪽은 지난 조사에서 그때 쓰던 `browser.py`까지 막혔던 호스트와 LinkedIn이다. 본문 쪽은 대조용 2곳(example.com, HN), 지난 기록에서 curl은 막혔지만 `browser.py`로는 열린 4곳(medium, brunch, lobste.rs, x.com), 지난 기록에서 막혔지만 이날 다시 읽어 보니 열린 4곳(Reddit·Product Hunt·PMC·linux.do)이다.

### 첫 판 (2026-11-29, `headless`, WSL2 한 기계·한 IP)
`bench/runs/`는 `.gitignore`라 저장소에 없다. 결과:

| 잰 것 | 값 |
|---|---|
| 관문을 관문으로 잡음 | 9/10 |
| 본문을 관문으로 잘못 봄 | 0/10 |
| 상태 이름까지 맞음 | 19/20 |
| 놓친 것 | skool — 로그인해야 보이는 글이 `/about`으로 넘어가고 HTTP 200이라 `ok` |

- 이 점수는 낙관적이다. 첫 채점에서 1point3acres의 한국어 Cloudflare 화면("보안 확인 수행 중", 403)이 `blocked`로 나왔고, 그 판을 본 뒤 한국어·일본어 관문 문구를 더해 다시 채점한 값이다. 판정기를 맞추지 않은 판으로 다시 재야 한다.
- skool처럼 다른 주소로 넘어가는 곳을 잡는 규칙은 넣지 않았다. `/about` 같은 사이트별 주소를 넣으면 한 곳에 맞춘 규칙이 되어 다른 곳에서 본문을 관문으로 잘못 볼 수 있다.
- 지난 기록과 달리 이날 열린 곳: Reddit 목록(headless가 `js_challenge`를 지나 받음), Product Hunt, PMC, linux.do.

## 아직 검증하지 않은 것

- `headed-stealth` 엔진은 시험대에 돌리지 않았다. 관문 10곳 가운데 실제로 넘은 엔진 칸은 아직 없다.
- 예전 `browser.py`가 이 관문 10곳을 모두 성공(종료 0)으로 넘긴다는 것은 그 코드가 HTTP 상태와 화면을 보지 않는다는 것을 읽고 끌어낸 것이다. 돌려서 재지 않았다.
- 판정기의 점수는 한 판, 한 날짜, 한 IP다.

## 다음 일 (순서)

1. 판정기를 보지 않은 새 판(다른 날·다른 URL)으로 다시 재서 첫 판 점수를 확인한다.
2. 엔진 사다리: 관문 10곳을 `headed-stealth`와 탐지 지점을 고친 Playwright fork로 열어 같은 시험대·같은 기계·같은 IP에서 바꾸기 전(`headless`)과 견준다. 새 칸은 flag 뒤에 넣는다.
3. `partial` 판정과 끝까지 펼치기(접힌 답글·다음 쪽).

## 토대가 된 관찰

### 공식 도구가 압력을 받고도 거절한 자리 (이 프로젝트가 들어갈 자리)
2026-11-29 Playwright MCP 이슈 151개, Chrome DevTools MCP 111개, vercel-labs/agent-browser 27개·anthropics/claude-code 27개(저장본 기준)를 읽었다.
- 봇 방어 우회는 core에 넣지 않는다.
  - Playwright MCP #58: "Circumventing bot protection is out of scope for this project"(봇 방어 우회는 이 프로젝트 범위 밖이다)
  - Chrome DevTools MCP #553: "this is a product decision, not a technical one"(기술이 아니라 제품 결정이다)
  - agent-browser #120: "stealth and anti-detection stay out of core on purpose since the techniques change fast"(기법이 빨리 바뀌어 일부러 core 밖에 둔다)
- 사람이 agent 흐름에 도중에 끼어들지 않게 agent 탭과 사람 탭을 떼어 둔다 — Playwright MCP #1343: "We can't let user get into the agent's workflow mid way via switching the tab."(사용자가 탭을 바꿔 agent 흐름에 끼어들게 할 수 없다)
- 사용자의 진짜 Chrome에는 연결마다 허락을 받는다 — Chrome DevTools MCP #825·#1794(보안 때문에 연결마다 승인). 이 프로젝트는 그래서 평소 Chrome에 붙지 않는다(one-pager 쳐낼 것).

### 공식 도구가 따라잡는 중인 자리 (첫 진입점에서 뺀 까닭)
- 응답 크기: Playwright MCP `--output-max-size`(v0.0.76, 2026-06), `browser_find`(v0.0.78, 2026-07), Chrome DevTools MCP `--slim`
- 포커스 뺏김: Playwright MCP `--background`(v0.0.85, 2026-11-09), Chrome DevTools MCP `--backgroundNewPages`(v1.14.0, 2026-11-24)
- 여러 agent 공유: Playwright MCP `isolatedContext`(v0.0.84, 2026-10-31), Chrome DevTools MCP pageId 필수(v1.8.0, 2026-08)

### 엔진만으로 안 풀릴 수 있다는 관찰
- 2026-11-29, 시험대보다 먼저: 자동화를 붙이지 않은 새 profile의 Windows Chrome도 Reddit r/LocalLLaMA에서 reCAPTCHA("Prove your humanity")를 받았다. 엔진이 아니라 새 profile·IP 신원을 볼 수 있다는 근거다.
- 같은 날 뒤의 시험대에서는 WSL의 `headless`가 같은 r/LocalLLaMA 목록을 받았다.
- 같은 날 비로그인 LinkedIn 프로필: 에이전트 전용 Chromium은 처음 몇 번 보이다가 회원가입 벽·429·999로 바뀌었고, 자동화 없는 Chrome도 세 번째 판에서 벽이 떴다. 원인은 표본이 작아 가리지 못했다.

### 지난 조사 기록에서 본 막힘 (조사 29건의 "여는 길" 기록, 겹친 것 뺀 614줄)
- 접힘·첫 쪽만으로 덜 받은 줄 23개(x.com 답글 254개 중 34개, reddit "답글 n개 더 보기", medium 작가 최근 10편 등).
- 그때 쓰던 `browser.py`까지 막힌 호스트 약 16곳(Cloudflare·reCAPTCHA·"network security"·로그인 벽).
- Reddit 속도: 몇 분 안에 25~40번 열면 막히고 23분쯤 뒤 풀렸다. 30초 간격·15번마다 10분 쉬면 86번 연속 200.
- 사람이 Reddit 캡차를 따로 만든 profile에서 한 번 넘긴 뒤 agent가 이어 받은 적이 있다(2026-11). 사용자의 방향(작업 중 사람 없음)으로 이 길은 쳐냈다.

### Chromium 소스 fork를 쳐낸 까닭
- 겪은 사람들의 말: build 3~6시간, upstream을 따라 2~4주마다 rebase, 혼자 하면 "파트타임 일". 에이전트로 rebase를 돌린 두 팀은 사람을 여럿 둔 회사다.
- 이미 고친 엔진을 가져다 쓴 사람들이 겪은 것: Camoufox maintainer 계정 정지로 하위 package가 한꺼번에 깨짐, CloakBrowser 0.7.0부터 license key, 새 버전에서 바로 막힘. 그래서 엔진은 갈아 끼우는 칸으로 둔다.

## open questions
- 사람이 넘긴 적 없는 새 profile로 Reddit reCAPTCHA를 넘을 엔진·IP 조합이 있는가
- 막힘 판정의 정답표: 막혔던 호스트들의 관문 화면을 어떤 표지로 가를 것인가. 첫 판 뒤 새로 생긴 물음: 다른 주소로 넘기는 로그인 벽(skool)을 사이트별 규칙 없이 가를 수 있는가
- 시험대에 "다른 IP" 칸을 쓸지(비용·위험)
- 위 Reddit 두 관찰(자동화 없는 Windows Chrome은 reCAPTCHA, 뒤의 WSL headless는 목록)이 왜 갈렸는가. one-pager tripwire "자동화 없는 보통 Chrome도 막힌다"와 같은 관찰이지만, 이것으로 무엇을 다시 열지는 정하지 않았다
