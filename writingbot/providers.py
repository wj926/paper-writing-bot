"""LLM provider 추상화 (standalone).

계약: call_llm(system, user, timeout, provider) -> {text, engine, fell_back}.
- claude_cli (기본): `claude -p` subprocess. 경로는 PATH 자동 탐색.
- codex_cli: `codex exec` subprocess (meta-review/폴백용).
- gemini / openai: API 키 있으면 HTTP.
주 엔진 실패/빈 응답이면 1회 폴백. CLI 호출은 직렬화(동시 호출 시 빈 응답 방지).
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request

_log = logging.getLogger("deepreview.providers")
if not _log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [llm] %(message)s"))
    _log.addHandler(_h)
    _log.setLevel(logging.INFO)

DEFAULT_TIMEOUT = 300
_CLI_LOCK = threading.Lock()   # claude/codex CLI 동시 호출 직렬화


# ── JSON 추출 (프롬프트가 ```json 블록을 돌려줌) ─────────────────────────────

def extract_json(text: str):
    """fenced ```json {...}``` 우선, 없으면 첫 균형 잡힌 {...} 파싱."""
    if not text:
        return None
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # 첫 top-level 균형 객체
    depth, start = 0, None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    start = None
    return None


def _sanitize(s: str) -> str:
    """subprocess argv 를 깨뜨리는 null/제어문자 제거."""
    return "".join(c for c in (s or "") if c == "\n" or c == "\t" or ord(c) >= 32)


def _strip_cli_status_lines(text: str) -> str:
    """claude CLI 가 stdout 앞에 찍는 상태 줄(📚 Loaded ... 등) 제거."""
    if not text:
        return text
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith(("📚", "📊", "Loaded ", "Loading ")) or s == "":
            i += 1
            continue
        break
    return "\n".join(lines[i:]).strip()


# ── claude CLI ──────────────────────────────────────────────────────────────

def _claude_bin() -> str | None:
    return os.environ.get("CLAUDE_BIN") or shutil.which("claude")


def _run_claude(system: str, user: str, timeout: int) -> str:
    binp = _claude_bin()
    if not binp:
        raise RuntimeError("claude CLI 를 찾을 수 없음 (PATH 또는 CLAUDE_BIN)")
    system, user = _sanitize(system), _sanitize(user)
    long_input = len(user) > 50000
    base = [binp, "-p", "--append-system-prompt", system, "--disable-slash-commands"]
    out = ""
    for attempt in range(3):
        with _CLI_LOCK:
            try:
                if long_input:
                    r = subprocess.run(base, input=user, capture_output=True,
                                       text=True, timeout=timeout)
                else:
                    r = subprocess.run(base + [user], capture_output=True,
                                       text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                r = None
        out = _strip_cli_status_lines((r.stdout if r else "").strip())
        if len(out) > 50:
            return out
        time.sleep(2 ** attempt)
    return out


# ── codex CLI ─────────────────────────────────────────────────────────────

def _codex_bin() -> str | None:
    return os.environ.get("CODEX_BIN") or shutil.which("codex")


def _run_codex(system: str, user: str, timeout: int) -> str:
    binp = _codex_bin()
    if not binp:
        raise RuntimeError("codex CLI 를 찾을 수 없음 (PATH 또는 CODEX_BIN)")
    # codex exec 는 system/user 구분이 없어 하나로 합쳐 stdin 으로 전달(ARG_MAX 회피).
    # read-only 샌드박스 + 격리된 임시 cwd 로 파일/명령 부작용 차단 (meta-review 는 텍스트만 필요).
    prompt = _sanitize(system + "\n\n" + user)
    with tempfile.TemporaryDirectory(prefix="deepreview_codex_") as td:
        sandbox = [binp, "exec", "-s", "read-only", "-C", td]
        with _CLI_LOCK:
            try:
                r = subprocess.run(sandbox + ["--skip-git-repo-check", "-"], input=prompt,
                                   capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                return ""
            # --skip-git-repo-check 미지원 구버전: returncode 로 판정 후 폴백
            if r.returncode != 0 and "skip-git-repo-check" in (r.stderr or ""):
                try:
                    r = subprocess.run(sandbox + ["-"], input=prompt,
                                       capture_output=True, text=True, timeout=timeout)
                except subprocess.TimeoutExpired:
                    return ""
    return (r.stdout if r else "").strip()


# ── API providers ───────────────────────────────────────────────────────────

def _run_gemini(system: str, user: str, timeout: int) -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-pro")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {"system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _run_openai(system: str, user: str, timeout: int) -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY not set")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o")
    url = "https://api.openai.com/v1/chat/completions"
    body = {"model": model, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": user}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"]


_RUNNERS = {"claude_cli": _run_claude, "codex_cli": _run_codex,
            "gemini": _run_gemini, "openai": _run_openai}


def is_available(provider: str) -> bool:
    if provider == "claude_cli":
        return _claude_bin() is not None
    if provider == "codex_cli":
        return _codex_bin() is not None
    if provider == "gemini":
        return bool(os.environ.get("GEMINI_API_KEY"))
    if provider == "openai":
        return bool(os.environ.get("OPENAI_API_KEY"))
    return False


def default_provider() -> str:
    return os.environ.get("LLM_PROVIDER", "claude_cli")


def available_engines() -> list[str]:
    return [p for p in ("claude_cli", "codex_cli", "gemini", "openai") if is_available(p)]


def _fallbacks(primary: str) -> list[str]:
    out = []
    for p in ("claude_cli", "gemini", "openai"):
        if p != primary and is_available(p):
            out.append(p)
    return out


class ProviderUnavailable(RuntimeError):
    pass


def call_llm(system: str, user: str, timeout: int | None = None,
             provider: str | None = None, allow_fallback: bool = True) -> dict:
    timeout = timeout or DEFAULT_TIMEOUT
    primary = provider or default_provider()
    if not is_available(primary):
        raise ProviderUnavailable(f"{primary} 사용 불가 (CLI/API 키 없음)")
    t0 = time.monotonic()
    try:
        text = _RUNNERS[primary](system, user, timeout)
    except Exception as e:
        text = ""
        _log.warning("primary=%s FAILED %.1fs: %s: %s", primary,
                     time.monotonic() - t0, type(e).__name__, e)
    if text and len(text) >= 50:
        _log.info("primary=%s ok %.1fs (%d chars)", primary, time.monotonic() - t0, len(text))
        return {"text": text, "engine": primary, "fell_back": False}
    if allow_fallback:
        for fb in _fallbacks(primary):
            _log.info("falling back %s -> %s", primary, fb)
            try:
                t2 = _RUNNERS[fb](system, user, timeout)
            except Exception as e:
                _log.warning("fallback=%s FAILED: %s", fb, e)
                continue
            if t2 and len(t2) >= 50:
                return {"text": t2, "engine": fb, "fell_back": True}
    return {"text": text, "engine": primary, "fell_back": False}
