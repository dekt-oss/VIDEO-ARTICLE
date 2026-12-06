# 기획안 — 템플릿(모션) 엔진 2형태화: 하나 박사 대화형(기본) · 일반 설명형 + TTS 제미나이 전용 (2026-12-05)

## 0. 운영자 결정 (2026-12-05)
1. 템플릿 엔진은 **두 형태**로 나눈다 — ① **하나 박사 대화형**(하나 박사 ↔ 궁금이, 쉽게 풀어 가는 문답) ② **일반 설명형**(지금의 `motion`, 내레이터 1명).
2. **기본값은 하나 박사 대화형.** 발주 화면·API·워커 어디서든 형태를 안 고르면 대화형이다.
3. 상대역 이름은 **궁금이**(리포트 편도). 12-03 기획서 §9-4 의 "리포트 = 주린이"는 이 결정으로 바뀐다.
4. **TTS 는 제미나이만.** Edge TTS 는 운영·시험·미리보기 어디서도 쓰지 않는다. 실패하면 무음·Edge 로 넘기지 않고 **잡을 실패**시킨다.

근거 사례: 유진투자증권 「3분기 어닝 서프라이즈 리뷰」 — 일반 `motion` 미리보기(80.8초, Edge 음성)를 보고 운영자가 대화형을 요구했다.
손작업 대화형 편 `assets/templates/haru-shorts/tools/episodes/report_eugene_3q26.py` 를 **정답 샘플**로 쓴다.

## 1. 지금 상태 (코드 확인 2026-12-05)
| 항목 | 지금 | 문제 |
|---|---|---|
| 리포트 템플릿 엔진 | `engine/motion/`(지시서 `directive.py` → 검문 `schema.py` → 조립 `build.py` → HyperFrames). 버전 키 `motion` 하나 | 내레이터 1명뿐. 하나 박사·궁금이·말 주고받기 없음 |
| 대화형 | `assets/templates/haru-shorts`(손작업 틀). 편마다 `episodes/*.py` 를 손으로 짬 | 엔진 아님 — 지시서·숫자 검문·승인 화면·렌더 큐와 안 이어짐 |
| 대화형 음성 | `config.GEMINI_TTS_PRESETS["haru_host"]`(Laomedeia)·`["haru_guest"]`(Puck), 1.25배 | 이미 있음 — 재사용 |
| Edge 가 남은 곳 | `motion/build.py _tts`(provider 분기), `providers/tts.py`(`TTS_PROVIDER=edge` + **실패 시 무음 폴백**), `paper_motion/worker.py`, `motion/jjeri_class/{build,schema}.py`, `drinks_clay.py`, `drinks_render.py`·`drinks_produce.py`(기본 인자 `tts="edge"`), `drinks_explainer_queue.py`, `scripts/explainer_rehearsal.py`(`--tts edge`), `.github/workflows/queues.yml`·`report-video.yml`(**`TTS_PROVIDER` 기본 `'edge'`**), 손작업 틀 `tts.py` 들(`TTS_ENGINE=edge`) | 기본값이 제미나이인 곳도 env 하나로 Edge 로 돌아간다. 옛 그림 버전 렌더는 워크플로 기본이 아직 Edge |

## 2. 설계
### 2-1. 형태를 어디에 두나 — 새 버전 키 `haru` (권장)
- **`haru` = 하나 박사 대화형(기본)**, **`motion` = 일반 설명형(그대로)**.
- 이유: 발주 큐가 `(report_id, version_type)` 한 줄이라 같은 리포트로 **두 형태를 나란히** 만들어 비교하려면 키가 달라야 한다. 옛 `motion` 지시서·렌더는 그대로 열린다(의미가 안 바뀜).
- 대안(헤더에 `form` 필드만 두기)은 손댈 곳이 적지만 두 형태 동시 발주·비교가 안 되고, 큐에 형태 열(마이그레이션)이 필요하다 → 채택하지 않음.
- `haru` 가 닿는 곳(빠지면 조용히 다른 경로로 샌다 — 12-03 기획 §4 H2 목록과 같다):
  `web/lib/types.ts` VersionType · `web/lib/versions.ts`(REPORT_VERSION_META 맨 앞 = 기본) · `report-directive-generate`·`report-generate-draft` 허용 목록 ·
  `config` 버전 목록·`MOTION_LANGS` 류 · `report_directive.generate` 분기 · `report_render.process_job` 분기 · 큐·DB 의 버전 CHECK 제약(있으면 마이그레이션) ·
  업로드(`publish.py` 버전 무관인지 확인) · 원가 표시(`web/lib/orderCost.ts`).

### 2-2. 지시서 (LLM 은 대사와 칸만 고른다)
- `engine/motion/directive.py` 에 **대화형 프롬프트**를 하나 더 둔다. 컷 모양:
  ```json
  {"lines": [{"who": "guest", "text": "실적이 228%나 잘 나왔대. 주가는 날아갔겠네?"},
             {"who": "host",  "text": "아니. 보름 만에 19.58% 빠졌어."}],
   "source_facts": ["posco_surprise"],
   "motion": {"template": "hook_number", "cue_words": ["228%", "빠졌어"], "slots": {...}}}
  ```
- 대사 규칙(지시문 + 코드 경고): 궁금이는 **시청자가 할 법한 질문·오해**를 말하고, 숫자·주장은 **하나 박사가** 말한다. 반말 친구 톤. 끝 컷은 하나 박사 채널 멘트(좋아요·팔로우).
  "투자 권유 아님"은 대사에서 빼고 화면 스티커·설명란(12-03 §9-2).
- 템플릿·칸은 지금 11종 그대로 쓴다. 손작업 편에서 나온 부품(동전 격자 비율, **가운데 축 양방향 막대** — 순매도/순매수처럼 음수를 왼쪽으로, 오해→사실 줄긋기, 좋아요·팔로우 끝 화면)을 템플릿으로 추가한다.
  ★ 지금 `bar_compare` 는 음수를 절댓값으로 위로 그린다(외국인 −224조가 가장 큰 노란 막대로 나옴) — 음수가 섞이면 양방향 막대로 보내도록 고친다(두 형태 공통).

### 2-3. 숫자 검문 (그대로, 대사 단위로)
- `schema.number_gate`·`scrub_narration` 을 **대사 한 줄 단위**로 돌린다. 근거 없는 숫자가 든 줄은 빼고, 컷의 줄이 다 빠지면 컷을 버린다(지금 규칙과 같음, fail-open 경고).
- 궁금이 줄도 검문한다(질문에 섞인 숫자도 화면 자막으로 나간다).
- 쪽수는 지금처럼 `source_page` 로 코드가 만든다. 지어낸 쪽수 금지.

### 2-4. 조립 (`engine/motion/build.py` 에 대화형 분기)
- **음성:** 줄마다 제미나이 — host=`haru_host`, guest=`haru_guest`. 컷 길이 = 줄 길이 합 + 줄 사이 0.12초(손작업 틀과 같다).
- **출연진 층:** 하나 박사 SVG(`haru-shorts/tools/hana.py`)를 `engine/motion/haru_cast.py` 로 옮기고, 궁금이 얼굴(파랑)·이름표, 말할 때 입·몸 움직임을 손작업 `build_shorts.build` 의 cast 타임라인 그대로 쓴다.
- **자막:** 줄마다 화자 이름표(하나 박사 노랑 · 궁금이 파랑) + 덩어리 자막(`word-break:keep-all`).
- **화면 배치:** 대화형은 아래쪽(자막 y≈1190, 출연진 y≈1455~1700)을 쓰므로 **템플릿 무대를 위쪽(약 y 300~1150)으로 줄여 올린다**.
  템플릿 HTML 을 고치지 않고 무대 바깥 래퍼에서 축소·이동한다 → `hyperframes check --safe-zone reels` 로 확인. (**미검증** — 1단계에서 실측)
  **D2 실측: `.stage` 가 이미 y≈322~1112 — 바깥 래퍼 없이 아래 띠만 내린다**(래퍼를 더하면 이중 축소, 브라우저 레이아웃 검사 오류 0).
- 출처 끝 카드·면책은 지금처럼 코드가 고정으로 붙인다.
- 표지(첫 화면 = 섬네일)는 §2-6.

### 2-5. TTS 제미나이 전용
- `config` 의 `MOTION_TTS_PROVIDER`·`PAPER_MOTION_TTS_PROVIDER`·`DRINKS_TTS_PROVIDER`·`TTS_PROVIDER` 에서 `edge` 값을 **받지 않는다**(설정돼 있으면 시작할 때 오류 — 조용히 무시하지 않는다).
- Edge 분기 코드 삭제: `motion/build._tts`, `providers/tts._edge_synthesize`·`edge` 분기, `jjeri_class`, `drinks_clay`, `drinks_render`·`drinks_produce` 기본 인자, `drinks_explainer_queue`, `scripts/explainer_rehearsal --tts edge`, 손작업 틀 `TTS_ENGINE=edge`.
- `providers/tts.synthesize` 의 **실패 시 무음 폴백을 없애고 잡 실패**로(소리 없는 영상이 나가는 걸 막는다. 모션 엔진은 이미 이 방식).
- 워크플로 `queues.yml`·`report-video.yml` 의 `TTS_PROVIDER` 기본 `'edge'` → `'gemini'`, `GEMINI_API_KEY` 시크릿 전달 확인.
- `engine/requirements.txt` 에서 `edge-tts` 제거, 테스트 `test_tts_providers.py` 등 Edge 기대값 정리.
- 시험 렌더도 제미나이(편당 몇 센트). 단위 테스트는 기존처럼 가짜 TTS(네트워크 없음)로 돈다.
- `EDGE_TTS_*` 상수는 사용처가 0 이 되면 지운다(값 중복 감사 `value-duplication-drift-audit` 대상).

### 2-6. 표지 = 섬네일 = 영상 첫 화면 (운영자 지시 2026-12-05, 두 형태 공통)
- **내용 = 거시 차트 + 어그로 제목 (운영자 2차 지시 2026-12-05):** 큰 숫자만 크게 띄운 표지는 "AI 같다·거부감" 판정 → 쓰지 않는다.
  - **차트가 주인공:** 리포트 그래프의 실제 값으로 그린 막대·선 차트 1개(예: 코스피 3분기 영업이익 3Q22~3Q26 막대, 마지막 막대만 강조색 + 빛).
    차트 값은 리포트 그래프 값 그대로(높이만), 글자는 리포트 본문 표현만(예: "271조 →", "+221%" 스티커). 축 숫자·반올림 라벨은 달지 않는다.
  - **제목은 갈등형 어그로:** "A인데 B했다" — 좋은 소식 + 반대 행동/결과. 예: "이익은 역대급인데 / 외국인은 **224조** 던졌다"(숫자 하나만 강조색).
    부제는 질문으로 클릭을 끈다("개인은 100조 샀다 · 누가 맞을까?"). ★ 어그로여도 **사실과 어긋나면 안 된다** — 첫 시안 "개미만 샀다?"는 기관도 47.3조 순매수라 틀려서 뺐다.
    제목·부제 숫자도 숫자 검문 대상.
  - **반전 스티커 1개:** 기울인 알약 모양("그런데 주가는 역사적 저점"). 리포트에 하락률이 없으면 지어내지 않고 리포트 표현으로.
  - **AI 티 나는 요소 금지:** 방사형 그라데이션 배경, 화면 가득 찬 초대형 숫자, 둥근 유리 카드 남발. 단색 남색 배경 + 차트 카드 + 빨간 태그("증권사 리포트 해부") + 출처 한 줄.
  - 크기: 제목 80~90px, 차트 강조 라벨 70px 안팎, 스티커 46px. 숫자 하나를 250px 로 키우지 않는다.
  - 유진 편 정답 샘플: `episodes/report_eugene_3q26.py` 의 `Q3_OP`·`COVER`(섬네일 = `shorts/r1_eugene_3q26_thumb.png`).
- **지시서:** 헤더에 `cover` 칸 — `{"tag", "title_lines"[2], "subtitle", "chart": {"kind":"bar|line", "title", "series":[{"label","value"}], "highlight", "callout", "badge"}, "sticker", "source_facts": [...]}`. 차트 series 는 리포트 그래프 값(number_facts 에 `chart` 표시)만.
  LLM 은 칸만 채우고, 숫자는 본편과 같은 `number_gate`(단위째 대조)를 거친다. 쪽수 줄은 코드가 `source_page` 로 만든다. 검문 실패 칸은 숫자 없는 문구로 바꾸고 경고(fail-open).
- **그리는 방식:** 표지를 **장면 안 HTML 층**(z 최상단)으로 그린다 — 헤드리스 브라우저 캡처를 쓰지 않는다(2026-12-05 손작업에서 Edge 헤드리스 캡처가 두 번 연속 빈 파일 → 캡처 단계 자체를 없앰).
  - 첫 프레임부터 완성(애니메이션으로 나타나지 않는다) → `COVER_UNTIL`(**0.5초**, 운영자 2026-12-06 — 스티커 흔들림·그 효과음은 폐지)에 0.12초 페이드 아웃 → 본편.
  - 첫 대사는 표지가 빠진 직후(`lead` 0.6초)에 시작한다. 그 전엔 표지 안(0.5초 이내)에서 끝나는 효과음 하나뿐. 출연진(하나 박사·궁금이)·자막은 표지가 빠진 뒤 등장한다.
  - **섬네일 PNG = 렌더된 mp4 의 첫 프레임**(`ffmpeg -frames:v 1`) → 유튜브·인스타 업로드에 같이 싣는다.
- 손작업 틀 변경(이미 반영): `build_shorts.build` 가 `lead`(첫 대사 시작)·`cover_until`(표지 빠지는 시각)을 받는다. 정답 샘플 `episodes/report_eugene_3q26.py` 의 `COVER`·`COVER_JS`.
- 상수(`COVER_UNTIL`·`lead`)는 엔진에선 `config` 로(매직넘버 금지).

### 2-7. 화면 (대시보드)
- ⑤ `VersionOrderBar`: 리포트 버전 목록 맨 앞에 **"하나 박사 대화형(기본)"**, 그 옆 "일반 설명형". 기본 체크는 대화형 하나(운영자 고정 결정 — "기본 하나만 체크" 유지).
- 승인 화면: 컷마다 대사를 화자 이름과 함께 보여 준다(지금은 `narration_ko` 한 칸). 화면 글자 요약(`visual_prompt_ko`)은 그대로.

## 3. 단계 · 비용 (★ = 돈 드는 단계, 그 회차 승인 뒤)
| 단계 | 내용 | 비용 |
|---|---|---|
| T0 | **TTS 제미나이 전용**(§2-5) — 코드·워크플로·테스트. 대화형과 독립이라 먼저 | 0원 |
| D1 | 대화형 지시서 스키마·검문(대사 단위)·프롬프트 + 정답 샘플 fixture(유진 3분기 편을 지시서 모양으로) → `motion_preview --form haru` | 0원(LLM 안 부름, fixture) |
| D2 | 조립 대화형 분기(출연진·화자 자막·무대 축소) + 양방향 막대·동전 격자·끝 화면 템플릿 + **표지 층(§2-6)·첫 프레임 섬네일 추출** → ★ fixture 렌더 1편(제미나이 음성만) | 수 센트 |
| D3 | `haru` 버전 키 연결(§2-1 목록 전부) + 기본값 전환 + 승인 화면 대사 표시 → ★ 실제 워커로 리포트 1편(초안 LLM + 음성) | 편당 $0.05 안팎 |
| D4 | 논문 라인(하루 쇼츠 H2)도 같은 대화형 엔진·표지를 쓰도록 연결(12-03 §4 H2), 섬네일을 업로드에 연결 | 0원 + ★시범 |

## 4. 검증
- 표지: 첫 프레임에 표지 글자가 다 보이는지(프레임 0 추출 → 검사), 표지 숫자 검문, 표지 동안 출연진·자막·대사 없음, 0.5초 뒤 본편.
- 단위 테스트: 대화형 정규화(화자 값·빈 줄·숫자 검문 대사 단위·쪽수), 기본값 = `haru`(API·화면·워커 세 곳), `edge` 설정 시 오류, 저장소에 `edge_tts` import 0(grep 테스트).
- **정답 샘플 재현**: 유진 편 fixture → 엔진 렌더가 손작업 편과 같은 대사 순서·화자·숫자. `hyperframes check --safe-zone reels` 통과, 음량 −14±1 LUFS, 자막 빠짐·겹침 0.
- 매 단계 `bash scripts/smoke.sh`, 커밋 전 독립 검사(공통 하네스 §3).
- 시범 편은 운영자가 보고 판정 — 그 전에는 "돌아간다"까지만 말한다.

## 5. 되돌리는 법
- 기본값: `REPORT_VERSION_META` 순서만 바꾸면 화면·API 기본이 `motion` 으로 돌아간다. 옛 `motion`·`haru` 지시서는 둘 다 그대로 열리고 렌더된다.
- Edge 는 되돌리지 않는다(운영자 결정). 제미나이 장애 시 잡이 실패로 남고 다시 시도한다.

## 6. 정할 것
1. 버전 키 이름 — `haru`(12-03 기획과 같음) 권장. 화면 이름은 "하나 박사 대화형".
2. 논문 라인도 지금 바로 대화형 기본으로 바꿀지(D4), 리포트 먼저 할지 — 권장: 리포트 먼저(D1~D3), 논문은 D4.
3. 끝 화면 — 대화형은 손작업처럼 좋아요·팔로우 화면 + 출처 끝 카드 둘 다 둘지(길이 +7.5초).

- **화면 구성(2026-12-06 운영자 피드백)** — 대화형은 검은 레터박스(`#lb-top`·`#lb-bot`)를 쓰지 않는다. 밝은 무대 위에 남색 머리 제목 카드(y 44~290, 노란 강조선)와 하단 출연진 패널(`cast.html` 안, 둥근 남색 카드)이 따로 뜬다. 일반 motion 의 레터박스는 그대로.
