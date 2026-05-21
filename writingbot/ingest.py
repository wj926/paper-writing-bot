"""입력 어댑터: PDF / .tex / .md|.txt → 정규화 문서.

정규화 문서: {title, sections:[{idx, name, paragraphs:[{idx, text, page}]}]}.
파이프라인은 입력 종류를 모른다.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import providers
from ._latex import parse_latex
from .prompts import SYS_STRUCTURE


def _renumber(doc: dict) -> dict:
    for i, sec in enumerate(doc.get("sections", [])):
        sec["idx"] = i
        for j, p in enumerate(sec.get("paragraphs", [])):
            p["idx"] = j
            p.setdefault("page", 0)
    if not doc.get("title"):
        doc["title"] = "Untitled"
    return doc


# ── Markdown / plain text ───────────────────────────────────────────────────

_HEADING_RE = re.compile(r"^\s{0,3}#{1,3}\s+(.+?)\s*#*\s*$")


def parse_markdown(raw: str, title_hint: str = "") -> dict[str, Any]:
    lines = raw.replace("\r\n", "\n").split("\n")
    title = title_hint
    sections: list[dict] = []
    cur = {"name": "Body", "buf": []}

    def _flush():
        body = "\n".join(cur["buf"]).strip()
        if not body:
            return
        paras = [re.sub(r"\s+", " ", p).strip()
                 for p in re.split(r"\n\s*\n", body) if len(p.strip()) > 30]
        if paras:
            sections.append({"idx": len(sections), "name": cur["name"],
                             "paragraphs": [{"idx": i, "text": t, "page": 0}
                                            for i, t in enumerate(paras)]})

    for ln in lines:
        # 첫 # 제목 한 줄은 문서 제목 후보
        m1 = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", ln)
        h = _HEADING_RE.match(ln)
        if m1 and not title and not sections and not cur["buf"]:
            title = m1.group(1).strip()
            continue
        if h:
            _flush()
            cur = {"name": h.group(1).strip(), "buf": []}
        else:
            cur["buf"].append(ln)
    _flush()
    return _renumber({"title": title or "Untitled", "sections": sections})


# ── PDF ─────────────────────────────────────────────────────────────────────

_REFERENCES_RE = re.compile(r"^\s*references\s*$", re.IGNORECASE)
_APPENDIX_RE = re.compile(r"^\s*(appendix(\s*[A-Z0-9]{1,3})?|supplementary\s+material)\s*[:.]?\s*$", re.IGNORECASE)
_ACK_RE = re.compile(r"^\s*acknowledg(e?ments?)?\s*$", re.IGNORECASE)


def _extract_pdf_text(path: str | Path) -> dict:
    try:
        import fitz  # PyMuPDF
    except ImportError as e:
        raise RuntimeError("PDF 입력에는 PyMuPDF 가 필요합니다: pip install pymupdf") from e
    doc = fitz.open(str(path))
    boundary = doc.page_count
    for i, page in enumerate(doc):
        for line in page.get_text("text").splitlines():
            if _REFERENCES_RE.match(line) or _APPENDIX_RE.match(line) or _ACK_RE.match(line):
                boundary = i
                break
        if boundary != doc.page_count:
            break
    pages = [p.get_text("text") for p in doc]
    main = "\n".join(pages[:boundary + 1])
    meta = doc.metadata or {}
    title = (meta.get("title") or "").strip()
    if not title and pages:
        for line in pages[0].splitlines():
            s = line.strip()
            if len(s) >= 8 and not re.match(r"^arxiv:|^\d{4}\.\d{4,}", s, re.IGNORECASE):
                title = s
                break
    return {"title_guess": title or Path(path).stem, "main_text": main}


def parse_pdf(path: str | Path, provider: str | None = None) -> dict[str, Any]:
    raw = _extract_pdf_text(path)
    text = raw["main_text"]
    if len(text) > 80000:
        text = text[:80000] + "\n[...truncated for length...]"
    user = ("Below is raw extracted text of an AI/ML research paper. "
            "Return structured JSON exactly as specified.\n\n"
            "----- RAW PDF TEXT START -----\n" + text + "\n----- RAW PDF TEXT END -----")
    res = providers.call_llm(SYS_STRUCTURE, user, timeout=600, provider=provider)
    data = providers.extract_json(res.get("text", "")) or {}
    secs = data.get("sections") if isinstance(data.get("sections"), list) else []
    if not secs:
        # 폴백: 단일 섹션 덤프
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) > 60]
        return _renumber({"title": raw["title_guess"], "sections": [
            {"name": "Body (structuring failed)", "paragraphs": [{"text": t, "page": 0} for t in paras]}]})
    def _safe_int(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return 0

    cleaned = []
    for sec in secs:
        if not isinstance(sec, dict):
            continue
        kept = [{"text": str(p.get("text") or "").strip(), "page": _safe_int(p.get("page"))}
                for p in (sec.get("paragraphs") or []) if isinstance(p, dict)
                and len(str(p.get("text") or "").strip()) >= 30]
        if kept:
            cleaned.append({"name": str(sec.get("name") or "").strip() or f"Section {len(cleaned) + 1}",
                            "paragraphs": kept})
    return _renumber({"title": str(data.get("title") or raw["title_guess"]).strip(), "sections": cleaned})


# ── dispatch ────────────────────────────────────────────────────────────────

def load(path: str | Path, provider: str | None = None) -> dict[str, Any]:
    """확장자로 어댑터 자동 선택."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".pdf":
        return parse_pdf(p, provider=provider)
    if ext == ".tex":
        return _renumber(parse_latex(p.read_text(encoding="utf-8", errors="replace")))
    if ext in (".md", ".markdown", ".txt"):
        return parse_markdown(p.read_text(encoding="utf-8", errors="replace"))
    raise ValueError(f"지원하지 않는 입력 형식: {ext} (지원: .pdf .tex .md .txt)")
