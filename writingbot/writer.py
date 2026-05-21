"""문단 수정 핵심. deep 지적(있으면) + 라이팅 규칙 + 흐름으로 다시 쓰고, 형식은 코드가 점검."""
from __future__ import annotations

import json
import time

from . import providers, rules
from .prompts import WRITER_SYSTEM


def _wrap(label: str, obj) -> str:
    return f"\n[{label}]\n{json.dumps(obj, ensure_ascii=False)}\n"


def revise_paragraph(text: str, issues: list[dict] | None = None, section: str = "",
                     prev_text: str = "", next_text: str = "", intent: str = "",
                     provider: str | None = None, timeout: int = 240) -> dict:
    """문단 하나 수정. issues 가 있으면 그 지적을 반영, 없으면 흐름·규칙으로 다듬기."""
    parts = []
    if section:
        parts.append(f"섹션: {section}")
    if prev_text:
        parts.append(f"이전 문단 끝: ...{prev_text[-250:]}")
    if next_text:
        parts.append(f"다음 문단 시작: {next_text[:250]}...")
    if intent:
        parts.append(f"저자 의도: {intent}")
    if issues:
        parts.append(_wrap("이 문단에 대한 지적(해결할 것)", [
            {k: it.get(k) for k in ("what", "why", "how_fix", "severity", "trigger")} for it in issues]))
    else:
        parts.append("이 문단에 대한 구체 지적은 없다. 흐름·가독성·표현 기준으로 필요한 만큼만 다듬어라.")
    parts += ["", "[고칠 문단]", text]
    user = "\n".join(p for p in parts if p)

    res = providers.call_llm(WRITER_SYSTEM, user, timeout=timeout, provider=provider)
    data = providers.extract_json(res.get("text", "")) or {}

    revised = (data.get("revised_en") or "").strip() or text
    changed = bool(data.get("changed", revised.strip() != text.strip()))
    # 형식 가드레일: em-dash 는 코드가 안전하게 자동 치환(최후 방어)
    revised, n_emdash = rules.autofix_emdash(revised)
    violations = rules.check(revised)

    return {
        "section": section,
        "original": text,
        "revised_en": revised,
        "revised_ko": (data.get("revised_ko") or "").strip(),
        "changed": changed or n_emdash > 0,
        "what_changed": (data.get("what_changed") or "").strip(),
        "addressed": data.get("addressed") or [],
        "kept_as_is": (data.get("kept_as_is") or "").strip(),
        "emdash_autofixed": n_emdash,
        "violations": violations,        # 남은 형식/표현 위반(보고)
        "had_issues": bool(issues),
        "engine": res.get("engine"),
    }


def revise_items(items: list[dict], provider: str | None = None, progress=None) -> dict:
    """[{section,label,text,issues}] (deeppack) 또는 [{section,text}] 목록을 순차 수정."""
    out = []
    n = len(items)
    for i, it in enumerate(items):
        prev_t = items[i - 1].get("text", "") if i > 0 else ""
        next_t = items[i + 1].get("text", "") if i + 1 < n else ""
        label = it.get("label") or f"P{i}"
        if progress:
            ni = len(it.get("issues") or [])
            progress(f"[{i + 1}/{n}] {it.get('section', '')} {label} (지적 {ni})")
        r = revise_paragraph(it.get("text", ""), issues=it.get("issues"),
                             section=it.get("section", ""), prev_text=prev_t, next_text=next_t,
                             intent=it.get("intent", ""), provider=provider)
        r["label"] = label
        out.append(r)
    return {"generated_at": time.time(), "paragraphs": out}


def items_from_doc(doc: dict) -> list[dict]:
    """ingest 정규화 문서 → 작업 목록(지적 없음, 흐름·규칙 다듬기용)."""
    items = []
    for s in doc.get("sections", []):
        for p in s["paragraphs"]:
            items.append({"section": s["name"], "label": f"P{p['idx']}", "text": p["text"], "issues": []})
    return items
