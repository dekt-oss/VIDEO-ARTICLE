# 편차 기록 — 기본 그림 모델을 `gemini-2.5-flash-image` 에서 교체 (2026-12-23)

**왜.** 구글 종료 일정에 2027-03-15 종료, 대체는 `gemini-3.1-flash-lite-image` 로 적혀 있다. 그대로 두면 그날부터 그림 생성이 실패한다.

## 고른 모델: `gemini-3.1-flash-lite-image` (화풍 판정 전 — 임시)

공식 문서 확인(2026-12-23, ai.google.dev → aistudio.google.com/docs 의 deprecations · pricing · image-generation · models):

| 모델 | 1K 한 장 | 생각·글 출력 / 1M | 입력 / 1M | 생각 기본 | 9:16 1K |
|---|---:|---:|---:|---|---|
| `gemini-2.5-flash-image` (옛) | $0.039 | — | $0.30 | 없음 | 768x1344 |
| **`gemini-3.1-flash-lite-image`** | $0.0336 | $1.50 | $0.25 | minimal | 지원(크기표 없음) |
| `gemini-nano-banana-2.1` | $0.0336 | $7.50 | $1.50 | medium | 768x1376 |
| `gemini-nano-banana-3` | $0.0336 | $7.50 | $1.50 | medium | 756x1344 |

- 그림 값은 같고, 따로 붙는 생각·입력 값은 lite 가 가장 싸다. 원장은 그림 값만 적으므로 lite 가 실제 청구와도 가장 가깝다.
- 약점: 문서가 lite 를 "여러 참조 그림·여러 번 이어 고치기에 최적화되지 않음"이라고 적는다. 실사 시퀀스는 앞 그림 한 장을 참조로 잇는다 — 비교 그림에서 꼭 본다. 떨어지면 `gemini-nano-banana-3` 로 간다(`IMAGE_MODEL` 등 환경변수로 바로 바꿀 수 있고 단가도 이미 있다).
- 요청 형식(`generateContent` + `responseModalities` + `imageConfig.aspectRatio`)은 문서에 그대로 있어 바꾸지 않았다.
- Gemini 3 계열은 중간 생각 그림(`thought: true`)을 최종 그림보다 앞에 실을 수 있다 → 파서가 건너뛴다.

## 같이 정한 것

- **화풍 문자열은 그대로다.** 그래서 `PROMPT_CONTRACT_VERSION` 도 올리지 않았다. 캐시 키에 모델이 들어 있어 옛 그림이 새 모델 그림으로 섞이지 않는다.
  대신 이미 렌더한 편을 다시 렌더하면 실사 그림·대화형 배경은 새로 산다.
- **주류 설명형(사진클레이·클립)은 지시서에 저장된 `image_model` 을 쓴다.** 안 그러면 이미 산 사진클레이 편을 다시 조립할 때 `image_missing` 으로 멈추고, 클립 편은 시작 그림을 또 산다.
  지시서만 만들고 2027-03-15 까지 안 산 편은 그 뒤 구매가 실패하므로 지시서를 다시 만든다.
- **주류 장면 그림·카드 사진은 사기 전에 옛 모델 해시(`prior_hash`)로도 찾는다.** 지시서에 모델이 없어, 안 그러면 이미 산 제작안의 재실행이
  `already_bought` 로 막히거나 화면 예상 0원인데 새로 산다.
- 주류 시험 스크립트(`scripts/drinks_pilot.py`)는 손대지 않았다. 옛 시험 편을 다시 조립하려면 `IMAGE_MODEL=gemini-2.5-flash-image` 를 붙인다
  (이미 산 것을 찾기만 한다. 안 붙이면 `not_bought`·`order_mismatch` 로 사기 전에 멈춘다).
- **주류 결재 화면의 실사 예상 단가는 0.039 그대로다**(SQL `drinks_spend_limits`). 실제(0.0336)보다 높은 쪽이라 안전하고, 낮추려면 운영 DB 함수를 바꿔야 한다.
- PRICING 의 옛 모델 줄은 남긴다. 옛 원장·지시서가 단가를 읽는다.

## 머지 전에 남은 것 — 비교 그림(유료, 승인 필요)

실사형(`IMAGE_MODEL`) · 사진클레이 · 대화형 배경 세 라인의 화풍이 유지되는지, 그리고 실제 응답의 크기와 파일 형식(PNG/JPEG)을 본다. 판정 전에는 머지하지 않는다.
