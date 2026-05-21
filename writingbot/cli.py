"""python -m writingbot — deep 지적 또는 원문을 받아 라이팅 규칙·흐름으로 수정."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import providers, deeppack, ingest, writer
from .render import write_outputs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="writingbot",
        description="AI 논문 라이팅 봇 — deep-review 지적 + 라이팅 규칙으로 문단 수정 (흐름 최우선)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--deep", help="paper-deep-review 의 review.json (지적 반영 수정)")
    g.add_argument("--input", "-i", help="원문 파일 (.md/.tex/.txt/.pdf) — 흐름·규칙 다듬기")
    ap.add_argument("--out", "-o", default="./writing_out", help="출력 디렉토리")
    ap.add_argument("--engine", default=None, help="엔진 (claude_cli|codex_cli|gemini|openai)")
    ap.add_argument("--only-flagged", action="store_true",
                    help="(--deep) 지적 있는 문단만 수정, 나머지는 원문 유지")
    args = ap.parse_args(argv)

    engine = args.engine or providers.default_provider()
    if not providers.is_available(engine):
        print(f"엔진 '{engine}' 사용 불가. 가능: {providers.available_engines() or '없음'}", file=sys.stderr)
        return 2

    if args.deep:
        p = Path(args.deep)
        if not p.exists():
            print(f"파일 없음: {p}", file=sys.stderr)
            return 2
        items = deeppack.load(p)
        if args.only_flagged:
            items = [it for it in items if it.get("issues")]
        print(f"deep 입력: {p.name} | 문단 {len(items)}개", file=sys.stderr)
    else:
        p = Path(args.input)
        if not p.exists():
            print(f"파일 없음: {p}", file=sys.stderr)
            return 2
        doc = ingest.load(p, provider=engine)
        items = writer.items_from_doc(doc)
        print(f"원문 입력: {p.name} | 제목: {doc.get('title')} | 문단 {len(items)}개", file=sys.stderr)

    if not items:
        print("수정할 문단이 없습니다.", file=sys.stderr)
        return 1

    progress = lambda m: print(f"  {m}", file=sys.stderr, flush=True)
    result = writer.revise_items(items, provider=engine, progress=progress)
    paths = write_outputs(result, Path(args.out))
    print("\n완료:", file=sys.stderr)
    for k, v in paths.items():
        print(f"  {k}: {v}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
