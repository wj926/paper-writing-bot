"""수정 결과 렌더링: revised.md (원문↔수정 + 설명) / revised.json."""
from __future__ import annotations

import json
from pathlib import Path


def to_markdown(result: dict) -> str:
    out = ["# 라이팅 수정 결과\n"]
    n_changed = sum(1 for p in result["paragraphs"] if p["changed"])
    out.append(f"총 {len(result['paragraphs'])}개 문단 중 {n_changed}개 수정.\n")
    cur_sec = None
    for p in result["paragraphs"]:
        if p.get("section") and p["section"] != cur_sec:
            cur_sec = p["section"]
            out.append(f"\n## {cur_sec}\n")
        tag = "수정" if p["changed"] else "유지"
        out.append(f"\n### {p['label']} [{tag}]")
        if p["what_changed"]:
            out.append(f"\n*{p['what_changed']}*")
        if p.get("addressed"):
            out.append("\n반영한 지적: " + "; ".join(p["addressed"]))
        out.append("\n**원문**\n")
        out.append("> " + p["original"].replace("\n", "\n> "))
        if p["changed"]:
            out.append("\n**수정**\n")
            out.append("> " + p["revised_en"].replace("\n", "\n> "))
            if p.get("revised_ko"):
                out.append(f"\n> *({p['revised_ko']})*")
        if p.get("kept_as_is"):
            out.append(f"\n유지한 부분: {p['kept_as_is']}")
        if p.get("emdash_autofixed"):
            out.append(f"\n(em-dash {p['emdash_autofixed']}곳 자동 치환)")
        if p.get("violations"):
            vs = "; ".join(f"{v['rule']}: {v['detail']}" for v in p["violations"])
            out.append(f"\n점검 경고: {vs}")
    return "\n".join(out) + "\n"


def to_revised_text(result: dict) -> str:
    """수정문만 모은 깔끔한 본문 (복붙용)."""
    chunks, cur = [], None
    for p in result["paragraphs"]:
        if p.get("section") and p["section"] != cur:
            cur = p["section"]
            chunks.append(f"\n## {cur}\n")
        chunks.append(p["revised_en"])
    return "\n\n".join(c for c in chunks if c.strip()) + "\n"


def write_outputs(result: dict, outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    paths = {}
    (outdir / "revised.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    paths["json"] = outdir / "revised.json"
    (outdir / "revised.md").write_text(to_markdown(result))
    paths["md"] = outdir / "revised.md"
    (outdir / "revised.txt").write_text(to_revised_text(result))
    paths["txt"] = outdir / "revised.txt"
    return paths
