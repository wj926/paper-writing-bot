# paper-writing-bot

> AI 논문 라이팅 봇 — 큰 그림 지적을 받아 **문장·단어 레벨로 다시 쓴다.**

사람이 논문을 고칠 때 매번 신경 쓰는 라이팅 규칙(긴 문장 쪼개기, 과장 표현 줄이기,
em-dash 빼기 등)을 자동으로 적용하되, **규칙에 매몰되지 않고 논문의 흐름과 설득력을 먼저 지키는** 봇이다.

짝꿍: [paper-deep-review](https://github.com/wj926/paper-deep-review) (큰 그림 심층검토)

---

## 두 도구의 역할 분담

"무엇이 문제인지"와 "그래서 어떻게 고쳐 쓰는지"를 나눴다.

```
논문(PDF/tex/md)
   │
   ▼
[1] paper-deep-review   →  큰 그림 지적 (기여 불명확 · overclaim · 흐름 끊김)
   │   review.json
   ▼
[2] paper-writing-bot   →  그 지적 + 라이팅 규칙으로 문장을 실제로 다시 씀
   │
   ▼
수정문 + "무엇을 왜 바꿨나" 설명
```

deep-review 없이 **초고만 넣어 흐름·규칙으로 다듬는 모드**도 있다.

## 가장 중요한 설계 원칙

> **규칙은 어기면 안 되는 가드레일일 뿐, 목표가 아니다.**
> 논문의 흐름과 설득력이 최우선이고, 규칙을 지키느라 글이 어색해지면 실패다.
> 원문이 이미 좋으면 그대로 둔다 (과교정 금지).

봇 프롬프트 최상단에 우선순위를 명시했다:

1. **(최우선) 논문 흐름·설득력** — 지적 해결 + 앞뒤 문단 연결 + 섹션 역할
2. 저자 의미·voice 보존, 사실 안전 — 원문에 없는 수치·인용·주장을 지어내지 않음
3. **(가드레일) 형식 규칙** — em-dash·콜론 등은 어기지 않되, 이것 때문에 글을 비틀지 않음
4. 원문 존중 — 바꿀 이유가 분명할 때만. "변경 없음"도 정당한 선택

## 설치 · 사용

```bash
git clone https://github.com/wj926/paper-writing-bot.git && cd paper-writing-bot
pip install -e .            # PDF 입력도: pip install -e ".[pdf]"

# (1) deep-review 지적을 반영해 수정 (권장 파이프라인)
writingbot --deep ./review_out/review.json --out ./writing_out
writingbot --deep ./review_out/review.json --only-flagged   # 지적 있는 문단만

# (2) 초고만으로 흐름·규칙 다듬기
writingbot --input draft.md --out ./writing_out
writingbot --input main.tex --engine claude_cli
```

- 엔진: `claude` CLI 가 PATH 에 있어야 함 (codex/gemini/openai 도 가능).
- `.tex`/`.md`/`.txt` 는 추가 의존성 없음, `.pdf` 는 `pymupdf`.
- 출력: `revised.md`(원문↔수정+설명) · `revised.txt`(복붙용 본문) · `revised.json`

## 어떤 오류를 잡나

| 분류 | 잡는 것 | 강제 |
|---|---|---|
| 형식 | em-dash(—)/en-dash(–), 한 문단 콜론 1회 초과, 정의 안 한 약어 먼저 쓰기, 없는 사실 지어내기 | **절대** |
| 가독성 | 한 번에 못 읽는 긴 문장, 한 문단이 두 가지 일 함(너무 긴 문단), 같은 단어 반복 | 권장 |
| 표현 | 기여 약화(minimal/simple), overclaim(solves/guarantees/robust/the first), hedge(may/very/really), 구어체(the bad guy) | 권장 |

형식 중 기계적으로 확실한 것(em-dash, 콜론 초과)은 **코드가 결정론적으로 점검**한다.
em-dash 는 안전하게 자동 치환, 나머지는 보고. overclaim·흐름 같은 판단 영역은 LLM 이 본다.

## 실제 예시

위반이 잔뜩 든 한 문단을 넣었을 때:

**원문 (문제 범벅)**
> We propose a **simple yet effective** method **—** based on causal isolation **—** that **solves** the multi-robot replanning problem. Our method partitions tasks into independent clusters, and **the bad guy** (a failed robot) only affects its own cluster**:** this is **minimal modification** to existing planners, and it is **very robust**, and it **guarantees** that unaffected robots keep working **without complex tooling** while the system continues to make progress across all remaining clusters in the team.

**수정**
> We propose an effective method, based on *causal isolation*, that addresses the multi-robot replanning problem. Our method partitions tasks into independent clusters, so a failed robot affects only its own cluster. This requires only a small change to existing planners, and it keeps the unaffected robots working while the system continues to make progress across all remaining clusters in the team.

봇이 남긴 설명: em-dash 2개를 쉼표로, 과장 표현(solves/guarantees/very robust)을 사실 수준 동사로,
구어체 'the bad guy'를 'a failed robot'으로, 약화 표현(simple/minimal/without complex)을 정리, 초장문을 3문장으로 분할.
일부러 안 바꾼 것: `cluster` 는 핵심 키워드라 반복을 유지 (규칙보다 의미를 택한 판단).

## 왜 좋은가

- **일관성** — 사람이 매번 놓치는 형식·표현 규칙을 빠짐없이 적용. em-dash 는 코드가 100% 보장.
- **과교정 안 함** — 규칙을 가드레일로만 쓰고 흐름을 우선해, 글이 기계적으로 망가지지 않음.
- **설명 가능** — 무엇을 왜 바꿨는지, 무엇을 일부러 남겼는지 함께 출력. 학생이 배우며 고침.
- **사실 안전** — 원문에 없는 것을 지어내지 않음. 교정이지 창작이 아님.
- **큰 그림과 연결** — deep-review 의 구조적 지적을 문장 수정으로 바로 이어줌.
- **로컬 실행** — 구독 claude CLI 로 돌아 별도 API 과금 없이 누구나 clone 후 사용.

## 구조

| 모듈 | 역할 |
|---|---|
| [`WRITING_RULES.md`](WRITING_RULES.md) | 봇이 따르는 라이팅 규칙 본체 (배포용 원칙 문서) |
| `prompts.py` | 우선순위 계층 + 규칙을 담은 LLM 시스템 프롬프트 |
| `writer.py` | 문단 1개씩 다시 쓰기 (앞뒤 문맥·지적 전달) |
| `rules.py` | 형식 위반을 코드가 결정론적으로 점검·자동수정 |
| `deeppack.py` | deep-review 의 review.json → 문단별 지적 추출 |
| `ingest.py` | PDF/tex/md → 동일 구조로 정규화 |
| `render.py` | revised.md / revised.txt / revised.json 출력 |

## 라이팅 규칙

전체는 [WRITING_RULES.md](WRITING_RULES.md) 참고. 출처는 paper-revision 앱 프롬프트(C1~C7)와
paper-editing 스타일 프로파일에서 누적된 리뷰 기준이다.
