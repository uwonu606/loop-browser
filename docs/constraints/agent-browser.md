# agent-browser — constraint one-pager
2026-11-29

**defining constraint** agent loop는 사람 없이 끝까지 돈다. loop를 막는 것(봇 방어·접힘·rate limit·만료)은 브라우저 층이 넘기거나, 넘지 못하면 기계가 읽을 상태로 돌려준다. 막힌 페이지를 본문으로 돌려주지 않는다. — 보는 곳: `open` 하나의 결과(`ok`와 본문 파일, 또는 `challenge`·`blocked`·`authwall`·`ratelimited`·`partial`) · 쳐내는 것: 작업 중 사람 넘김, 막힌 화면을 성공으로 돌려주기, 사람이 보는 창을 앞세우기 · 출처: "막힌 곳은 우회하지 않는다"를 놓고 "보통 Chrome처럼 보인다"를 강화 / 사용자 결정 2026-11-29("봇 방어 우회 같은 기능과 사람이 에이전트 작업 중에 끼어들지 않고 에이전트 loop에 적합한 방식으로"), Chrome DevTools MCP #2199(modal 뒤에서 tool이 계속 성공을 돌려줌)

**본질** (제약 → 성질 · 판정 · 근거)
- 로그인 상태는 사람이 loop 밖에서 한 번 만들고 agent는 물려받는다 → 비밀번호 없이 Google 로그인 같은 관문 뒤를 연다 · 살아남음 · 이전 비공개 저장소 7ad859d
- agent는 아이디·비밀번호를 받지 않는다 → 평문 자격 증명이 남지 않고 2FA에 깨지지 않는다 · 살아남음 · 이전 비공개 저장소 0ebbd85
- agent 브라우저는 평소 Chrome·profile과 떨어진 실행 파일·profile을 쓴다 → 사용자 세션이 새지 않고 Windows 단일 인스턴스 충돌이 없다 · 살아남음 · 2026-11-29 agent-chrome, claude-code #24144
- 싼 길부터 연다(WebFetch → curl → browser.py → 사람, 본문이 오면 멈춤) → 브라우저를 꼭 필요한 URL에만 쓴다 · 살아남음 · 이전 비공개 저장소 e3cb2a5, dig routes 29개 · 끝의 "사람" 칸은 defining constraint로 쳐냈다(작업 중 사람 넘김)
- 공개 구조 데이터(피드·API·아카이브)가 있으면 브라우저보다 먼저 → 로그인 없이 전부를 받고 덜 막힌다 · 살아남음 · dig access.md #2
- 페이지가 받은 JSON을 남겨 API로 다시 부른다 → 접힌 목록의 전부를 받는다 · 살아남음(CSRF 토큰 요구 API는 403, Bearer 헤더 없는 x.com cursor API는 ERR_HTTP_RESPONSE_CODE_FAILURE) · 이전 비공개 저장소 2a18c7a, dig routes x.com
- 같은 호스트는 간격을 두고 429면 쉰다 → 로그인 계정이 제한되지 않는다 · 살아남음 · routes reddit(25~40번에 막힘, 30초 간격 86번 연속 200)
- 찾은 여는 길은 기록해 다음에 먼저 쓴다 → 같은 탐색을 되풀이하지 않는다 · 살아남음 · dig access.md #2
- 돌려준 본문은 파일로 남는다 → 인용 대조의 근거가 된다 · 살아남음 · dig verify_quotes
- 막힌 곳은 우회하지 않고 사람에게 넘긴다 → 군비 경쟁과 계정 정지 위험을 지지 않는다 · 부딪힘 · routes x.com "우회 안 함" · 정한 것: 놓는다(사용자). 봇 방어를 넘는 것은 층의 일. 확인 단계 없이 막는 WAF 403은 같은 IP로 되풀이하지 않고 `blocked`로 돌려준다(agent가 정함 — 사용자 답 "그렇게 해", 2026-11-29)
- 보통 사람의 Chrome처럼 보인다 → 가벼운 봇 검사를 넘는다 · 부딪힘 · 이전 비공개 저장소 7ad859d, routes Cloudflare·reCAPTCHA 약 16곳 · 정한 것: 지키고 강화한다(사용자)
- 사이트 약관·robots는 따지지 않고, 로그인한 것이 곧 그 계정의 위험을 지겠다는 동의다 → 쓸 호스트가 0이 되지 않는다 · 부딪힘 → 정해짐(이 프로젝트 전 비공개 저장소에서, 누가 정했는지는 커밋에 없음) · 이전 비공개 저장소 c76eec2(약관 조건으로 쓸 호스트가 0이 되어 장치째 지움) → 7a2d9be(되살리고 로그인 = 동의)
- 한 번에 페이지 하나, 클릭·스크롤 없음 → 호출이 단순하다 · 부딪힘 · routes 접힘 23줄(x.com 답글 254 중 34) · 정한 것: 놓는다 — 끝까지 펼쳐 읽고 못 펼치면 `partial`(agent가 정함 — 사용자 답 "그렇게 해", 2026-11-29)

**우연으로 내린 것**
- 읽기는 headless로 한다 — HeadlessChrome UA를 덮어 써야 했고 agent-chrome은 headed로 갔다. 빼도 사라지는 성질이 없다

**방향**
- 할 것: 막힘 판정 — 돌려준 페이지가 본문인지 관문(Cloudflare·reCAPTCHA·authwall·429)인지 판정해 상태로 돌려준다 (첫 진입점) — 막힌 페이지를 본문으로 돌려주지 않는다 · dig `browser.py:189-201`(관문 화면도 종료 0), attach-test Reddit 240자 200
- 할 것: 막힘 시험대 — routes에서 막혔던 호스트를 고정 목록으로 두고, 바꾸기 전과 뒤를 같은 기계·같은 IP에서 잰다 — 우회 기법이 빨리 낡으므로, 어느 기법이 낡았는지를 숫자로 안다 · dig routes-all, agent-browser #120
- 할 것: 엔진 사다리 — 관문이면 다음 칸으로 넘긴다(보통 Chromium → 탐지 지점을 고친 Playwright fork → Firefox 기반 stealth → 다른 IP). 엔진은 갈아 끼우는 칸이다 — 넘기는 일은 층이 한다 · dig non-chromium Q4·Q5
- 할 것: 속도 조절을 층 안에 — 호스트마다 간격·쉼, 429는 `ratelimited(retry-after)` — loop가 쉴 때를 안다 · routes reddit
- 할 것: 끝까지 펼쳐 읽기 — 접힌 답글·다음 쪽, 못 펼친 것은 `partial` — 덜 받은 것을 다 받은 것처럼 돌려주지 않는다 · routes 접힘 23줄
- 쳐낼 것: 작업 중 사람 넘김(캡차를 사람이 풀기, 창에서 다시 로그인) — defining constraint · dig access.md 4칸
- 쳐낼 것: Chromium 소스 fork를 혼자 유지하기 — build 3~6시간·rebase 2~4주, 처음에는 남이 고친 엔진을 칸에 끼운다 · dig M17
- 쳐낼 것: 평소 Chrome·profile에 붙기 — 연결마다 허락 창(Chrome DevTools MCP #825), 평소 창에 친 키가 agent가 몰던 페이지로 들어간 사고(claude-code #89148) · 본질의 "평소 Chrome·profile과 떨어진 profile"
- 쳐낼 것: token 줄이기·포커스·여러 agent 공유를 진입점으로 삼기 — 공식 도구가 따라잡는 중이다 · Playwright MCP v0.0.76·v0.0.84·v0.0.85, Chrome DevTools MCP v1.8.0·v1.14.0

**변경 규칙** (이 프로젝트의 이력에서 뽑은 것부터, 선례에서 빌린 것은 그다음)
- 막힘을 고칠 때 규칙을 놓지 않고 구현을 바꾼다 — 이전 비공개 저장소 7ad859d
- 쓰이지 않게 된 장치는 빼고, 필요해지면 그때 다시 만든다 — 이전 비공개 저장소 c76eec2
- 위험이 쓰는 본인에게만 가는 판단은 도구가 대신 내리지 않는다 — 이전 비공개 저장소 7a2d9be
- 커밋 본문에 잰 것과 안 잰 것을 나눠 적는다 — 이전 비공개 저장소 0ebbd85·7ad859d·2a18c7a
- 재현 없이는 바꾸지 않는다 — Playwright MCP #1788, Chrome DevTools MCP #2621
- 바꾸기 전과 뒤를 같은 시험대·같은 기계·같은 IP에서 잰다 — 방향의 "막힘 시험대"(agent)
- 새 칸(엔진·옵션)은 flag 뒤에 넣고 수요·사용량을 본 뒤 기본값으로 — Chrome DevTools MCP #1004·#1019. 이 프로젝트는 수요·사용량 대신 시험대 숫자를 본다(agent가 고쳐 적용했다. 쓰는 사람이 한 사람이라 수요·사용량이 없다)
- 큰 결과는 응답이 아니라 파일로 — Chrome DevTools MCP design-principles
- 실패를 성공이라 보고하지 않는다 — agent-browser #1504

**tripwire** (2026-11-29 이 파일을 쓸 때 agent가 정함, 사용자가 고르지 않음)
- 시험대에서 한 엔진 칸의 통과 수가 바꾸지 않았는데 떨어진다 → 엔진 사다리의 그 칸(낡았다)
- 자동화 없는 새 profile의 보통 Chrome도 같은 곳에서 막힌다 → 엔진이 아니라 IP·profile 신원 문제, "다른 IP" 칸과 profile 쌓기 (2026-11-29 Reddit에서 한 번 관찰됨, 다시 열지는 정하지 않음 — `docs/HANDOFF.md` open questions)
- 로그인 계정이 제한·정지된다 → 속도 조절과 "WAF 403은 되풀이하지 않는다", 약관을 따지지 않는 판단
- 로그인이 loop 도중에 만료되는 일이 잦아진다 → "비밀번호를 받지 않는다"와 "로그인은 loop 밖에서 사람이"
- 의존한 stealth 엔진이 사라지거나 license·binary 비공개로 바뀐다(Camoufox 계정 정지, CloakBrowser 0.7.0) → 엔진 칸 선택, 소스 fork를 쳐낸 것
- 남에게 내놓는다 → 약관·robots를 따지지 않는 판단, 쓰는 사람의 범위
- 공식 도구가 막힘 판정이나 stealth를 넣는다 → 첫 진입점

**gate 기록** (<날짜> <요구> → <판정> — <근거>. 제약을 다시 정하는 일은 사용자가 `/constrain`으로 한다)
- ~
