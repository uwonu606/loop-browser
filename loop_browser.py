#!/usr/bin/env -S uv run --quiet
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.58.0"]
# ///
"""Open one URL for an agent loop and say whether the page is content or a gate.

  loop_browser.py open <url> --out FILE [--engine NAME]
      Writes the page text to FILE and prints one JSON line:
      {"state": ok|challenge|blocked|authwall|ratelimited|error, "http", "final_url", "title", "chars", "signals", "engine"}
      A gate page is never reported as ok.

Exit codes: 0 ok / 10 challenge / 11 blocked / 12 authwall / 13 ratelimited / 2 error / 5 bad arguments
"""
import argparse
import glob
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

NAV_TIMEOUT_MS = 30_000
SETTLE_MS = 1_500
GATE_PAGE_MAX_CHARS = 1_500
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{} Safari/537.36"
EXIT_CODES = {"ok": 0, "challenge": 10, "blocked": 11, "authwall": 12, "ratelimited": 13, "error": 2}
BAD_ARGUMENTS = 5

CHALLENGE_PHRASES = [
    "just a moment", "verify you are human", "prove your humanity", "checking your browser",
    "checking if the site connection is secure", "security check", "client challenge",
    "making sure you're not a bot", "are you a robot", "i'm not a robot", "complete the security check",
    "enable javascript and cookies to continue", "press & hold", "human verification",
    "보안 확인 수행 중", "사용자가 봇이 아님을 확인", "セキュリティの確認", "人机验证", "安全验证",
]
BLOCKED_PHRASES = [
    "you've been blocked", "you have been blocked", "blocked by network security", "access denied",
    "you don't have permission to access", "request blocked", "the request could not be satisfied",
    "403 forbidden", "error 1020",
]
AUTHWALL_PHRASES = [
    "sign in to view", "sign in to see", "join now to see", "log in to continue", "login to continue",
    "sign in to continue", "로그인", "登录", "log in or sign up", "sign up | linkedin",
]
AUTHWALL_URL = re.compile(r"/(authwall|login|signin|sign_in|signup|register|accounts/login|uas/login)\b|[?&](redirect|next|return_to)=", re.I)


@dataclass
class Verdict:
    state: str
    signals: list[str] = field(default_factory=list)


def found(phrases: list[str], text: str) -> list[str]:
    lowered = text.lower()
    return [p for p in phrases if p in lowered]


def classify(http: int | None, title: str, final_url: str, text: str) -> Verdict:
    if http == 429:
        return Verdict("ratelimited", ["http 429"])
    gate_sized = len(text) <= GATE_PAGE_MAX_CHARS
    head = title + "\n" + (text if gate_sized else "")
    if hits := found(CHALLENGE_PHRASES, head):
        return Verdict("challenge", hits)
    if hits := found(BLOCKED_PHRASES, head):
        return Verdict("blocked", hits)
    url_hit = AUTHWALL_URL.search(final_url)
    phrase_hits = found(AUTHWALL_PHRASES, head)
    if url_hit or (gate_sized and phrase_hits):
        return Verdict("authwall", ([f"url {url_hit.group(0)}"] if url_hit else []) + phrase_hits)
    if http in (401, 407):
        return Verdict("authwall", [f"http {http}"])
    if http in (403, 999) or (http is not None and http >= 400):
        return Verdict("blocked", [f"http {http}"])
    return Verdict("ok")


def chromium_path() -> str:
    hits = sorted(glob.glob(str(Path.home() / ".cache/ms-playwright/chromium-*/chrome-linux64/chrome")))
    if not hits:
        sys.stderr.write("Chromium not found. Run `uv run --with playwright playwright install chromium`.\n")
        sys.exit(3)
    return hits[-1]


def launch(p, engine: str):
    exe = chromium_path()
    if engine == "headless":
        browser = p.chromium.launch(executable_path=exe, headless=True)
        return browser.new_context(user_agent=UA.format(browser.version), locale="ko-KR"), browser.close
    if engine == "headed-stealth":
        ctx = p.chromium.launch_persistent_context(
            str(Path.home() / ".loop-browser/profiles/headed-stealth"), executable_path=exe, headless=False,
            args=["--disable-blink-features=AutomationControlled"], ignore_default_args=["--enable-automation"],
            locale="ko-KR", viewport={"width": 1366, "height": 850},
        )
        return ctx, ctx.close
    sys.stderr.write(f"unknown engine: {engine}\n")
    sys.exit(BAD_ARGUMENTS)


def cmd_open(url: str, out: Path, engine: str) -> int:
    from playwright.sync_api import Error as PwError, sync_playwright

    with sync_playwright() as p:
        ctx, close = launch(p, engine)
        page = ctx.new_page()
        try:
            resp = page.goto(url, timeout=NAV_TIMEOUT_MS, wait_until="load")
        except PwError as e:
            close()
            print(json.dumps({"state": "error", "error": e.message.splitlines()[0], "engine": engine}, ensure_ascii=False))
            return EXIT_CODES["error"]
        try:
            page.wait_for_load_state("networkidle", timeout=10_000)
        except PwError:
            pass
        page.wait_for_timeout(SETTLE_MS)
        http = resp.status if resp else None
        title, final_url = page.title(), page.url
        text = page.inner_text("body") if page.locator("body").count() else ""
        close()
    verdict = classify(http, title, final_url, text)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# {title}\nURL: {final_url}\nHTTP: {http}\n\n{text}")
    report = {**asdict(verdict), "http": http, "final_url": final_url, "title": title[:120], "chars": len(text), "engine": engine}
    print(json.dumps(report, ensure_ascii=False))
    return EXIT_CODES[verdict.state]


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str):
        self.print_usage(sys.stderr)
        self.exit(BAD_ARGUMENTS, f"{self.prog}: error: {message}\n")


def main(argv: list[str]) -> int:
    ap = ArgumentParser(prog="loop_browser.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("open")
    s.add_argument("url")
    s.add_argument("--out", required=True, type=Path)
    s.add_argument("--engine", default="headless", choices=["headless", "headed-stealth"])
    a = ap.parse_args(argv)
    return cmd_open(a.url, a.out, a.engine)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
