# AI 논문 라이팅 규칙

이 문서는 `paper-writing-bot` 이 글을 고칠 때 따르는 규칙이다.
paper-revision 앱과 paper-editing 작업에서 누적된 구체 규칙을 모았다.

## 가장 중요한 원칙 (먼저 읽어라)

> **규칙은 어기면 안 되는 가드레일일 뿐, 목표가 아니다.**
> 논문의 흐름과 설득력이 최우선이다. 규칙을 지키느라 글이 어색해지면 실패다.
> 자연스러우면 원문 표현을 살려라. "변경 없음"도 정당한 선택이다.

좋은 글은 결과를 부풀리지 않고 의미를 선명하게 만든다. 약한 라이팅은 결과를
크게 보이게 하려 하고, 좋은 라이팅은 결과의 정확한 의미를 또렷하게 만든다.

우선순위:
1. **논문 흐름·설득력** — 큰 그림 지적 해결, 앞뒤 문단 연결, 섹션 역할 수행
2. **저자 의미·voice 보존, 사실 안전** — 없는 것은 절대 지어내지 않는다
3. **형식 규칙(가드레일)** — 아래 규칙은 어기지 않되, 이것 때문에 글을 비틀지 않는다

## 형식 규칙 (HARD — 절대)

- **em-dash(—) / en-dash(–) 금지.** 쉼표, 괄호, 또는 새 문장으로 바꾼다.
- **한 문단에 콜론(:) 1회 초과 금지.** 시각적으로 산만하다.
- **forward reference 금지.** 정의하지 않은 약어나 용어를 먼저 쓰지 않는다.
- **사실 안전.** 원문에 없는 수치, 인용, 모델명, 결과, 주장을 지어내지 않는다.

## 가독성 규칙

- **한 문장 한 호흡.** 한 번에 못 읽는 긴 문장(대략 30단어 또는 3절 초과)은 나눈다.
- **한 문단 한 주장.** 한 문단이 두 가지 일을 동시에 하면 나눈다. 문단이 지나치게 길어지면 안 된다.
- **첫 독자 이해.** 사전 지식 없는 리뷰어가 한 번에 따라갈 수 있어야 한다.
- **같은 단어 한 문단 반복 금지.** 다양화한다.

## 표현 규칙

- **우리 기여 약화 표현 금지.** `minimal`, `simple`, `without complex` 같은 표현은
  기여를 작아 보이게 한다. → `explicitly designed`, `with standard tooling` 등.
- **Overclaim 금지.** evidence보다 큰 주장을 줄인다.
  - 위험: `solves`, `guarantees`, `robust`, `general`, `universal`, `state-of-the-art`, `significantly improves`, `the first`
  - 안전: `mitigates`, `reduces`, `improves in our setting`, `under this threat model`, `on these benchmarks`, `to our knowledge`, `suggests`, `provides evidence that`
- **hedge 절제.** `may`, `very`, `really` 같은 약한 표현을 줄인다.
- **현학적·구어체 어휘 금지.** `fuel this process`(→ drive), `the bad guy`(→ the adversary),
  `slipped in`(→ embedded). AI 논문이 실제로 쓰는 관용 표현을 쓴다.
- **능동형 we.** "It is focused on" 보다 "We focus on".
- **구체적 명사.** `output` 보다 `final reply`, `data` 보다 `transaction record`.

## 자주 거부되는 표현 → 대체

| 거부 | 대체 |
|---|---|
| minimal modification | explicitly designed |
| simple yet effective | explicitly designed for ... |
| without complex tooling | with standard tooling |
| we propose a simple ... | we propose ... |
| the dangerous one | the most severe |
| the bad guy | the adversary |
| fuel this process | drive this process |
| slipped in | embedded |
| ASR is fundamentally inadequate | complementing ASR with covert metrics |
