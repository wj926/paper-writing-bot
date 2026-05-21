"""LaTeX → 정규화 문서 파서. paper-revision 앱 latex_parser 에서 vendoring.

출력: {title, sections:[{idx, name, paragraphs:[{idx, text, page}]}]}.
"""
from __future__ import annotations

import re
from typing import Any

COMMENT_RE = re.compile(r"(?<!\\)%.*?(?:\n|$)")
MACRO_NEWCMD_RE = re.compile(
    r"\\newcommand\*?\s*\{?\\(\w+)\}?(?:\[(\d+)\])?\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
MACRO_DEF_RE = re.compile(r"\\def\s*\\(\w+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
DOC_BODY_RE = re.compile(r"\\begin\{document\}(.*?)\\end\{document\}", re.DOTALL)
SECTION_RE = re.compile(r"\\(section|subsection|chapter)\*?\s*\{([^{}]*)\}")
PAR_BREAK_RE = re.compile(r"\n\s*\n+|\\par\b")
CITE_RE = re.compile(r"\\(cite|citep|citet|citealp|citeauthor|citeyear)\*?(?:\[[^\]]*\])?\s*\{[^{}]*\}")
LABEL_RE = re.compile(r"\\(label|ref|eqref|cref|autoref|pageref)\s*\{[^{}]*\}")
FOOTNOTE_RE = re.compile(r"\\footnote\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}")
TEXT_KEEP_RE = re.compile(
    r"\\(textbf|emph|textit|texttt|underline|textsc|textrm|textsf|mathrm|operatorname)\s*\{([^{}]*)\}")
URL_RE = re.compile(r"\\url\s*\{([^{}]*)\}")
INPUT_RE = re.compile(r"\\(input|include)\s*\{([^{}]*)\}")

DROP_ENVS = [
    "figure", "figure*", "table", "table*", "algorithm", "algorithmic",
    "equation", "equation*", "align", "align*", "gather", "gather*",
    "tikzpicture", "verbatim", "verbatim*", "lstlisting", "minted",
    "comment", "thebibliography", "wrapfigure", "subfigure",
]


def _strip_comments(text: str) -> str:
    return COMMENT_RE.sub("\n", text)


def _drop_environments(text: str) -> str:
    for env in DROP_ENVS:
        pat = re.compile(r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}", re.DOTALL)
        prev = None
        while text != prev:
            prev = text
            text = pat.sub(" ", text)
    return text


def _extract_doc_body(text: str) -> str:
    m = DOC_BODY_RE.search(text)
    return m.group(1) if m else text


def _expand_macros(text: str, max_depth: int = 3, max_count: int = 200) -> str:
    macros: dict[str, tuple[int, str]] = {}
    for m in MACRO_NEWCMD_RE.finditer(text):
        name, n_args_str, body = m.group(1), m.group(2), m.group(3)
        macros[name] = (int(n_args_str) if n_args_str else 0, body)
    for m in MACRO_DEF_RE.finditer(text):
        macros[m.group(1)] = (0, m.group(2))
    text = MACRO_NEWCMD_RE.sub(" ", text)
    text = MACRO_DEF_RE.sub(" ", text)
    if not macros:
        return text
    original_len = len(text)
    for _ in range(max_depth):
        changed, count, visited = False, 0, set()
        for name, (n_args, body) in macros.items():
            if name in visited:
                continue
            visited.add(name)
            if n_args == 0:
                pat = re.compile(r"\\" + re.escape(name) + r"\b")
                new_text, n_sub = pat.subn(body, text)
            elif n_args == 1:
                pat = re.compile(r"\\" + re.escape(name) + r"\s*\{([^{}]*)\}")
                new_text, n_sub = pat.subn(lambda m: body.replace("#1", m.group(1)), text)
            else:
                continue
            if n_sub > 0:
                text, changed = new_text, True
                count += n_sub
                if count > max_count or len(text) > original_len * 10:
                    return text
        if not changed:
            break
    return text


def _convert_citations(text: str) -> str:
    return CITE_RE.sub("(cite)", text)


def _strip_labels_refs(text: str) -> str:
    return FOOTNOTE_RE.sub(" ", LABEL_RE.sub(" ", text))


def _strip_text_macros(text: str) -> str:
    prev = None
    while text != prev:
        prev = text
        text = TEXT_KEEP_RE.sub(lambda m: m.group(2), text)
    return URL_RE.sub(lambda m: m.group(1), text)


def _strip_simple_unknown_macros(text: str) -> str:
    math_segments: list[str] = []

    def _stash(m):
        math_segments.append(m.group(0))
        return f"\x00MATH{len(math_segments) - 1}\x00"

    text = re.sub(r"\$\$.*?\$\$", _stash, text, flags=re.DOTALL)
    text = re.sub(r"(?<!\\)\$[^$\n]+?\$", _stash, text)
    text = re.sub(r"\\[a-zA-Z]+\*?\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\[a-zA-Z]+\*?", "", text)
    text = re.sub(r"[{}]", "", text)
    return re.sub(r"\x00MATH(\d+)\x00", lambda m: math_segments[int(m.group(1))], text)


def _normalize_spaces(text: str) -> str:
    text = text.replace("~", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


_SENTINEL_RE = re.compile(r"\x00SEC\x00(.+?)\x00ENDSEC\x00")


def _split_by_sentinels(text: str) -> list[dict]:
    matches = list(_SENTINEL_RE.finditer(text))
    if not matches:
        ab = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, re.DOTALL)
        body = re.sub(r"\\begin\{abstract\}.*?\\end\{abstract\}", " ", text, flags=re.DOTALL)
        out = []
        if ab and len(ab.group(1).strip()) > 30:
            out.append({"name": "Abstract", "body": ab.group(1).strip()})
        if body.strip():
            out.append({"name": "Body", "body": body.strip()})
        return out
    out: list[dict] = []
    pre = text[:matches[0].start()].strip()
    if pre:
        ab = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", pre, re.DOTALL)
        if ab and len(ab.group(1).strip()) > 30:
            out.append({"name": "Abstract", "body": ab.group(1).strip()})
    for i, m in enumerate(matches):
        name = m.group(1).strip() or f"Section {i + 1}"
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():body_end].strip()
        if body:
            out.append({"name": name, "body": body})
    return out


def _split_paragraphs(body: str) -> list[str]:
    return [re.sub(r"\s+", " ", p).strip() for p in PAR_BREAK_RE.split(body) if len(p.strip()) > 30]


def parse_latex(raw: str, title_hint: str = "") -> dict[str, Any]:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("﻿"):
        text = text[1:]
    text = _strip_comments(text)
    text = _expand_macros(text)

    title = title_hint.strip()
    if not title:
        m = re.search(r"\\title\s*\{([^{}]*)\}", text)
        if m:
            title = re.sub(r"\s+", " ", m.group(1)).strip()
    if not title:
        title = "Untitled"

    abstract_body = ""
    ab_m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, re.DOTALL)
    if ab_m:
        abstract_body = ab_m.group(1).strip()
        text = text[:ab_m.start()] + " " + text[ab_m.end():]

    text = _extract_doc_body(text)
    text = _drop_environments(text)
    text = SECTION_RE.sub(lambda m: f"\n\x00SEC\x00{m.group(2).strip()}\x00ENDSEC\x00\n", text)
    text = _convert_citations(text)
    text = _strip_labels_refs(text)
    text = _strip_text_macros(text)
    text = _strip_simple_unknown_macros(text)
    text = _normalize_spaces(text)

    sections_raw = _split_by_sentinels(text)
    if abstract_body:
        ab = _normalize_spaces(_strip_simple_unknown_macros(_strip_text_macros(
            _strip_labels_refs(_convert_citations(abstract_body)))))
        if ab:
            sections_raw.insert(0, {"name": "Abstract", "body": ab})

    sections: list[dict] = []
    for s in sections_raw:
        paras = [{"idx": i, "text": t, "page": 0} for i, t in enumerate(_split_paragraphs(s["body"]))]
        if not paras:
            continue
        sections.append({"idx": len(sections), "name": s["name"], "paragraphs": paras})
    return {"title": title, "sections": sections}
