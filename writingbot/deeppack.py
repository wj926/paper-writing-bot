"""deep-review 출력(review.json / final_review_pack.json) → 문단별 지적 추출.

paper-deep-review 의 review.json 구조: {title, sections:[pack...]}.
각 pack: findings[{label, paragraph_id, text, obj_ids}], survivors[{issue_id, what, why, how_fix, severity, trigger}].
단일 섹션 final_review_pack.json 도 그대로 받는다.
"""
from __future__ import annotations

import json
from pathlib import Path


def load(path: str | Path) -> list[dict]:
    """리뷰 결과 → 문단 작업 목록.
    [{section, label, text, issues:[{what,why,how_fix,severity,trigger}]}].
    지적 없는 문단도 포함(issues=[]) — 흐름 다듬기 대상."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    packs = data.get("sections") if isinstance(data.get("sections"), list) else [data]
    out = []
    for pack in packs:
        if not isinstance(pack, dict):
            continue
        secname = (pack.get("meta") or {}).get("section", "")
        surv = {o.get("issue_id"): o for o in pack.get("survivors", [])}
        for fr in pack.get("findings", []):
            issues = []
            for iid in fr.get("obj_ids", []):
                o = surv.get(iid)
                if not o:
                    continue
                issues.append({"what": o.get("what", ""), "why": o.get("why", ""),
                               "how_fix": o.get("how_fix", ""), "severity": o.get("severity", ""),
                               "trigger": o.get("trigger", "")})
            out.append({"section": secname, "label": fr.get("label", ""),
                        "text": fr.get("text", ""), "issues": issues})
    return out
