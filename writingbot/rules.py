"""형식 규칙의 결정론적 점검 — LLM 판단(overclaim·흐름)과 분리.

기계적으로 확실한 규칙(em-dash, 한 문단 콜론 1회 초과)만 코드가 잡는다.
em-dash 는 안전하게 자동 치환, 콜론 초과는 보고만(문맥 필요해 자동수정 위험).
"""
from __future__ import annotations

import re

# 약화/overclaim/구어 — 보고용(자동 치환 안 함, 문맥 필요)
WEAKENING = ["minimal", "simple yet effective", "without complex"]
OVERCLAIM = ["solves", "guarantees", "robust", "state-of-the-art",
             "significantly improves", "the first"]
COLLOQUIAL = ["the bad guy", "the dangerous one", "fuel this process", "slipped in"]


def autofix_emdash(text: str) -> tuple[str, int]:
    """em-dash/en-dash 를 안전하게 치환. (고친 텍스트, 치환 수)."""
    n = len(re.findall(r"[—–]", text))
    if n == 0:
        return text, 0
    # ' — ' 형태는 ', ' 로, 그 외 붙은 형태는 ', ' 로 통일
    fixed = re.sub(r"\s*[—–]\s*", ", ", text)
    return fixed, n


def check(text: str) -> list[dict]:
    """남은 형식/표현 위반 보고. [{rule, severity, detail}]."""
    out = []
    if re.search(r"[—–]", text):
        out.append({"rule": "em-dash", "severity": "hard", "detail": "em-dash/en-dash 잔존"})
    colons = text.count(":")
    if colons > 1:
        out.append({"rule": "colon", "severity": "hard",
                    "detail": f"한 문단 콜론 {colons}회 (1회 초과)"})
    low = text.lower()
    for w in WEAKENING:
        if w in low:
            out.append({"rule": "weakening", "severity": "soft", "detail": f"약화 표현 '{w}'"})
    for w in OVERCLAIM:
        if re.search(r"\b" + re.escape(w) + r"\b", low):
            out.append({"rule": "overclaim", "severity": "soft", "detail": f"overclaim 표현 '{w}'"})
    for w in COLLOQUIAL:
        if w in low:
            out.append({"rule": "colloquial", "severity": "soft", "detail": f"구어체 '{w}'"})
    # 너무 긴 문장(대략 30단어 초과) 보고
    for sent in re.split(r"(?<=[.!?])\s+", text):
        wc = len(sent.split())
        if wc > 34:
            out.append({"rule": "long-sentence", "severity": "soft",
                        "detail": f"긴 문장 {wc}단어: \"{sent[:60]}...\""})
    return out
