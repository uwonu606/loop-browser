# loop-browser

A browser layer for agent loops: one call opens a URL and says whether the page is content or a gate (challenge, blocked, authwall, ratelimited), so a loop never reads a gate page as content.

- loop-browser에 새 요구가 오면 받기 전에 `docs/constraints/agent-browser.md`의 defining constraint·방향·변경 규칙·tripwire와 비교해 보고, 사용자가 정한 판정을 그 파일의 gate 기록에 한 줄 남긴다.

## Run
- `uv run --quiet loop_browser.py open <url> --out page.txt [--engine headless|headed-stealth]` — one JSON line on stdout, exit code per state
- `uv run --quiet bench/run.py <engine> <run-name>` — opens every URL in `bench/urls.tsv` (network, about 3 minutes)
- `uv run --quiet bench/rejudge.py <run-name>` — re-scores a saved run with the current classifier, no network

## Changing it
- Measure before and after on the same bench run, same machine, same IP. Classifier changes are scored with `bench/rejudge.py` on a run they were not tuned on.
- `bench/urls.tsv` `truth` is what the page was when someone read the saved text, with the date in `source`.
