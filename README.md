# paper-writing-bot

AI 논문 **라이팅 봇**. [paper-deep-review](https://github.com/wj926/paper-deep-review) 가 짚은
큰 그림 지적을 받아, 구체적인 라이팅 규칙([WRITING_RULES.md](WRITING_RULES.md))으로 문단을 다시 쓴다.

> **규칙은 가드레일일 뿐, 목표가 아니다.** 논문의 흐름과 설득력이 최우선이고,
> 규칙을 지키느라 글이 어색해지면 실패다. (자세한 철학은 `WRITING_RULES.md`)

deep-review 가 "무엇이 문제인지(큰 그림)"를 주면, 이 봇이 "그래서 어떻게 고쳐 쓰는지(문장·단어)"를 한다.

## 설치

```bash
git clone https://github.com/wj926/paper-writing-bot.git && cd paper-writing-bot
pip install -e .            # PDF 입력도: pip install -e ".[pdf]"
```

- 엔진: `claude` CLI 가 PATH 에 있어야 함. (codex/gemini/openai 도 가능)
- `.tex`/`.md`/`.txt` 입력은 추가 의존성 없음. `.pdf` 는 `pymupdf`.

## 사용

**(1) deep-review 지적을 반영해 수정** — 권장 파이프라인:
```bash
# 먼저 deep-review 로 review.json 생성, 그걸 넘긴다
writingbot --deep ./review_out/review.json --out ./writing_out
writingbot --deep ./review_out/review.json --only-flagged   # 지적 있는 문단만
```

**(2) 원문만으로 흐름·규칙 다듬기** (deep 없이):
```bash
writingbot --input draft.md --out ./writing_out
writingbot --input main.tex --engine claude_cli
```

## 출력 (`writing_out/`)
- `revised.md` — 원문 ↔ 수정 + "무엇을 왜 바꿨나" + 반영한 지적 + 점검 경고
- `revised.txt` — 수정문만 모은 본문 (복붙용)
- `revised.json` — 문단별 전체 결과 (재가공용)

## 동작

문단마다 LLM 1콜로 다시 쓴다. 프롬프트 우선순위:
1. **(최우선) 논문 흐름·설득력** — deep 지적 해결 + 앞뒤 문단 연결 + 섹션 역할
2. 저자 의미·voice 보존, 사실 안전 (없는 것 지어내기 금지)
3. **(가드레일) 형식 규칙** — em-dash·콜론 등은 어기지 않되, 이것 때문에 글을 비틀지 않음
4. 원문이 이미 좋으면 그대로 (과교정 금지, "변경 없음"도 정당)

형식 규칙 중 기계적으로 확실한 것(em-dash, 한 문단 콜론 1회 초과)은 **코드가 결정론적으로 점검**한다
(`rules.py`). em-dash 는 안전하게 자동 치환, 나머지는 보고. overclaim·흐름 같은 판단 영역은 LLM 이 본다.

## 라이팅 규칙
전체 규칙은 [WRITING_RULES.md](WRITING_RULES.md) 참고. 요약:
- 형식(절대): em-dash 금지, 한 문단 콜론 1회, forward reference 금지, 사실 안전
- 가독성: 한 문장 한 호흡, 한 문단 한 주장, 첫 독자 이해, 단어 반복 금지
- 표현: 기여 약화 금지, overclaim 금지, hedge 절제, 현학적·구어체 금지, 능동형 we, 구체적 명사

## 출처
paper-revision 앱과 paper-editing 작업에서 누적된 리뷰 기준을 라이팅 규칙으로 정리한 것.
