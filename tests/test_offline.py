"""LLM 없이 도는 부분 테스트 (rules, deeppack, render)."""
import json
from pathlib import Path

from writingbot import rules, deeppack, render


def test_autofix_emdash():
    fixed, n = rules.autofix_emdash("We propose X — a method — for Y.")
    assert n == 2 and "—" not in fixed
    assert rules.autofix_emdash("no dash here")[1] == 0


def test_check_violations():
    v = rules.check("This solves it: really, and: again.")
    rulenames = {x["rule"] for x in v}
    assert "colon" in rulenames           # 콜론 2회
    assert "overclaim" in rulenames       # solves
    assert any(x["rule"] == "em-dash" for x in rules.check("a — b"))


def test_deeppack_load(tmp_path):
    pack = {"title": "T", "sections": [{
        "meta": {"section": "Introduction"},
        "findings": [{"label": "P0", "text": "Some text.", "obj_ids": ["p0_0"]},
                     {"label": "P1", "text": "Clean text.", "obj_ids": []}],
        "survivors": [{"issue_id": "p0_0", "what": "문제", "why": "이유",
                       "how_fix": "수정", "severity": "high", "trigger": "Some"}],
    }]}
    f = tmp_path / "review.json"
    f.write_text(json.dumps(pack))
    items = deeppack.load(f)
    assert len(items) == 2
    assert items[0]["section"] == "Introduction"
    assert items[0]["issues"][0]["how_fix"] == "수정"
    assert items[1]["issues"] == []


def test_render():
    result = {"paragraphs": [
        {"section": "Intro", "label": "P0", "original": "old", "revised_en": "new",
         "revised_ko": "새 문장", "changed": True, "what_changed": "명료화",
         "addressed": ["기여 약화 제거"], "kept_as_is": "", "emdash_autofixed": 0, "violations": []}]}
    md = render.to_markdown(result)
    assert "수정" in md and "명료화" in md and "old" in md and "new" in md
    assert render.to_revised_text(result).strip().endswith("new")
