# 논문 모션(2.5D 단면 + 평면 도식) 영상공장 연동 계획 — 렌더 재검증 + 진입점 증거

2026-11-30 · `paper-motion-fixture` 워크트리(기준 HEAD `7cc64b6`, 미추적 파일만 있음) · 비용 0원 · 운영 DB·배포·게시·크론·커밋·푸시 없음.
**이 문서는 구현 전 계획이다. 앱 코드는 한 줄도 바꾸지 않았다.** #203(draft)의 미머지 함수에는 의존하지 않는다.

## 0. 먼저 알릴 것

- **기존 코드 회귀: 없음.** 이 워크트리에서 바뀐 것은 전부 미추적 파일(`hf_templates/paper_motion_fixture/`, `scripts/*paper_motion*`, `tests/*paper_motion*`, `docs/plans/2026-11-30-*`)이다. `git status --short` 로 확인.
- **영상 이상: 없음**(아래 §1). 단 **음성은 사용자용 생산 음성으로 쓰면 안 된다**(§1.3).
- **연동 시 터질 수 있는 기존 코드의 함정 2곳**(§3): 알 수 없는 버전이 유료 그림 경로로 떨어지는 두 자리. 연동 구현 전에 막아야 한다.

## 1. 새 쓰기 폴더에서 다시 렌더 (기존 MP4 재사용 없음)

폴더: `outputs/paper-motion-fixture/fresh-20261130/` (기존 `final-*.mp4`·`rerun/`·`project-*` 를 읽지도 쓰지도 않았다. 빌드부터 새로 했다.)
템플릿 해시 `b1b5f8e15ef1b8d9…`(핀과 동일, 변경 없음). 단계 기록: `steps.log`(check·build·inspect 전부 rc=0), `render-steps.log`(flat rc=0 · depth rc=0 · done).

| 항목 | 평면 2D | 2.5D |
|---|---|---|
| MP4 | `final-flat.mp4` (1,174,089 B, SHA `1551cf1e839c5009…`) | `final-depth.mp4` (1,592,705 B, SHA `bf31024ea38a04ff…`) |
| 로그 | `final-flat-render.log` | `final-depth-render.log` |
| 규격 | h264 1080×1920 30fps **1080프레임 36.000초**, AAC 48kHz 36.000초 | 동일 |
| 레이아웃 전 프레임(1080) | 위반 **0**, 외부 요청 0, 최소 모델 간격 B1 89.7 / B2 42.9px | 위반 **0**, 외부 요청 0, 최소 간격 B1 70.8 / B2 23.9px |
| 안전 영역 4띠 × 1080프레임 | 이탈 **0** | 이탈 **0** (합계 8,640회, `media-audit.json`) |
| 글꼴 | 글리프 누락 0(55개 실행) | 동일 |
| 내부 라벨 | `고온/저온 유로` 라벨 중심이 해당 채널 사각형 안(`label_level` 위반 0) | 동일 |

### 1.1 타이밍·음성 (기준 ±0.05초) — `fresh-timing.json`
- 장면 시작 프레임: 계획 180/390/660 ↔ 실측 **180/390/660**, 오차 **0.000초**(평면·2.5D 동일).
- 음성 경계(무음 검출) 12개: 평면↔2.5D 최대 차 **0.000초**. 디코딩 오디오 해시 동일(`4860cbed…e6e1`).
- 각 WAV 는 자기 장면 안에 들어감: B1 0.35–4.35, B2 6.35–10.58, B3 13.35–20.30, B4 22.35–35.72초(36초 이내).
- 평면↔2.5D 의 B3·B4 장면 HTML 해시 동일(`42e1fcaa…`, `9d03032d…`) — 실험 변수는 B1·B2 단면 표현뿐.
- 한계: 이번 두 렌더는 같은 코드·같은 입력의 첫 렌더 한 쌍이다. 렌더 간 비트 재현성은 이미 비결정으로 기록돼 있다(결과 문서 §1: 타이밍은 ±0.05초 안, 픽셀은 아님).

### 1.2 PDF 근거 — `pdf-anchor-check.json`
- 공개 PDF 를 임시로 내려받아(무료, 저장소에 넣지 않음) 해시 확인: 4,520,538 B, SHA `c986e9e3…5aad7e` **일치**, 15쪽, 15쪽 CC BY 문구 있음.
- 앵커 대조: 초록 p1 ✓, Fig.5 p6 ✓(5b·5c), Fig.6 p6 ✓(6a·6b), Fig.7 p7 ✓ + 본문 "7.1, 8.6 and 10.45 W … 40 thermoelectric modules at ΔT" ✓, §4.5·Fig.11 p10 ✓. `method`(§4.1): 절 제목 "4.1" 은 **p5**, p7 에는 이어지는 본문("bulge … in the middle of the heat exchanger plate, as shown in Figure 6b … between the two bulges placed in two rows")이 있다 — fixture 의 `method` 앵커 p7 은 이 이어지는 본문을 가리킨다.
- 이번에 새로 확인하지 않은 것: Fig. 그림 자체(그림 픽셀)와 도형의 1:1 대응은 앞 단계 독립 검사 결과를 따른다.

### 1.3 음성 — 생산 재사용 금지
- 렌더에 쓴 WAV 4개(`outputs/paper-motion-fixture/voices/B{1..4}.wav`)는 **생성 출처 기록이 없고**, 이 환경에서 소리를 들을 수 없어 **본문 문구(`voice`)와 같은 말을 하는지 확인하지 못했다**(SHA·길이·무음 경계만 확인).
- 따라서 이 WAV 는 **사용자용 생산 음성으로 재사용하지 않는다.** 이 렌더는 타이밍·합성 검증용이다.
- 앱 E2E 의 음성은 **저장소 기존 무료 경로만**: `engine/motion/build.py::_tts`(Edge TTS + 1.2배속, 0원, 실패 시 잡 실패) 또는 운영자가 승인한 오디오 파일 입력. 합성 전에 "음성에 쓸 문구 = 승인된 `voice` 문구"를 코드가 문자열로 대조한다.

### 1.4 비용 0원 확인
- 이번 작업의 외부 호출: 공개 PDF 내려받기 1회(무료), PyPI `pypdfium2` 설치 1회(무료). LLM·이미지·영상·TTS·Supabase 호출 0건. HyperFrames 렌더는 로컬 헤드리스 브라우저.
- 산출물 경로: `outputs/paper-motion-fixture/fresh-20261130/{final-flat.mp4, final-depth.mp4, project-*/, final-*-layout.json, media-audit.json, fresh-timing.json, pdf-anchor-check.json, frames/, contact-sheet.png, steps.log, render-steps.log, final-*-render.log}`.

## 2. 논문 라인 현재 진입점 (읽은 곳, `파일:줄`)

| 단계 | 진입점 | 사실 |
|---|---|---|
| ① 소재 선택(낙점) | `web/app/api/decide/route.ts:20-23` | `decisions` upsert(`picked`). 운영자 키 게이트. DOI 를 보지 않는다. |
| ② 초안 | `web/app/api/generate-draft`·엣지 `generate-draft` / `engine/draft.py` | LLM(유료)·`drafts` 행. 지시서의 입력이 된다. |
| ③ 지시서 요청 | `web/app/api/directive-generate/route.ts:17` `VERSIONS = {comic, webtoon, photo}` · `:64-93` `directive_requests` 적재 · `:108` 엣지 `generate-directive` 호출 | 화이트리스트가 코드에 박혀 있다. |
| ③' 지시서 생성 | `supabase/functions/generate-directive/index.ts:34,118`(`VIDEO_VERSIONS` 3개 밖은 거절) · `engine/directive.py:2389 process_paper`/`:2408 poll_once` | **엔진 쪽은 거절이 아니라 조용한 대체:** `engine/directive.py:1439` `version = version_type if version_type in config.VIDEO_VERSIONS else config.DEFAULT_VERSION`. |
| ④ 승인/발주 | `web/app/api/directive-approve/route.ts:82` `approvalBlockReasons(...)`(서버에서 재계산) · `:130-140` `render_jobs` 적재 · `web/lib/approvalGate.ts:21,102`(`motion_*` 사유는 이미 "엔진만 판단 가능한 차단"으로 취급) | 차단 사유 있으면 409, `force` 우회는 흔적을 남김. |
| ⑤ 렌더 | `engine/render.py:1783 process_job` → 에셋·**비용 캡**(`config.render_budget_cap`)·조립 · `:1919 poll_once` · 워커 `.github/workflows/render.yml` | **버전 분기가 없다**: 모르는 `version_type` 이면 그림 생성 경로(`_render_cut_clips`)로 가는 것으로 코드에서 읽힌다(실행으로는 확인하지 않음 — 구현 1단계 회귀 테스트로 확정). |
| (참고) 리포트 모션 | `engine/report_render.py:109 _process_motion_job`(`:148` 분기) · `engine/motion/{directive,schema,build,templates}.py` · `config.REPORT_ONLY_VERSIONS`(`config.py:5226`) · `web/lib/versions.ts` REPORT 목록 · `docs/deviation-motion-graphics.md` | **리포트 전용.** 논문 목록에는 없고, 워커 `report-video.yml` 만 Node·HyperFrames 를 설치한다(`render.yml` 에는 없음). |

## 3. 연동 전에 막아야 할 기존 코드의 함정 (위험도 순)

1. **`engine/render.py:1783 process_job` 의 무분기.** 논문 지시서에 새 `version_type`(예: `paper_motion`)이 들어오면 지금은 그림 생성 경로로 내려가 돈이 나간다. → 연동 첫 단계로, **자기 버전 분기를 비용·에셋 단계보다 앞에** 둔다(`report_render.py:148` 과 같은 자리). 분기 안에서 근거가 맞지 않으면 **실패로 끝내고 다른 경로로 넘기지 않는다.**
2. **`engine/directive.py:1439` 조용한 기본값 대체.** `process_paper` 가 새 버전을 `generate()` 에 그냥 넘기면 `photo`/`comic` 지시서가 **유료 LLM 으로** 만들어진다. → `process_paper` 가 `generate()` **호출 전에** 새 버전을 가로채고(0원, 코드 생성), 새 버전이 `VIDEO_VERSIONS` 로 새어 들어가지 않게 한다. 엣지 `generate-directive` 는 지금처럼 새 버전을 거절하게 두고 건드리지 않는다(트윈 규칙 회피).
3. 웹 화이트리스트(`directive-generate/route.ts:17`)와 `web/lib/versions.ts` 는 새 버전을 모른다 → 모르면 `queued` 로 조용히 버려진다(오류 없음). 새 키를 추가하되, 아래 §4 조건을 충족하는 논문에서만 보이게 한다.

## 4. 기존 계약 안의 최소 연결 경로

원칙: **새 표면을 만들지 않는다.** 기존 ③ `directive_requests` 큐 → ④ `directive-approve` → ⑤ `render_jobs` 워커를 그대로 쓰고, 버전 키 하나(`paper_motion`)만 추가한다. 리포트 `motion` 의 패턴(`REPORT_ONLY_VERSIONS`·`_process_motion_job`)을 논문판으로 복제하되 **#203 의 미머지 코드는 쓰지 않는다**(해당 함수가 필요하면 이 계획 안에서 직접 작성).

### 4.1 허용 조건 (게이트) — 한 소재의 도해를 다른 소재에 쓰지 않는다
허용은 아래를 **모두** 만족할 때만이다. 하나라도 어기면 그 논문에서 선택지를 **숨기고**, 직접 호출은 **명시 차단**한다.
1. `papers.doi`(정규화, `engine/models.py:25`·migration `0026`)가 **스냅샷 레지스트리**의 DOI 와 문자열 완전 일치. 제목·초록 유사도 매칭 금지. 지금 등재 후보는 `10.3390/en10091329` 한 건이다.
2. 레지스트리 항목은 **검수된 구조·근거 스냅샷**(지금은 `tests/fixtures/paper_motion_teg.json` 에 해당하는 것)이며 `source_snapshot_id`(PDF SHA-256) + 스냅샷 파일 해시가 핀으로 고정(현 `PINS` 방식: CRLF→LF 접은 해시). 해시가 다르면 `pin_mismatch`.
3. 해당 논문의 `paper_sources`/원문이 있으면 그 `doc_hash` 가 아니라 **스냅샷 자체의 PDF SHA** 로 대조한다(두 해시는 다른 대상이다 — 파싱본 해시와 PDF 해시를 섞지 않는다). 원문 확보 여부는 게이트가 아니다(스냅샷이 근거).
4. 한국어만. 언어는 `ko` 로 고정(리포트 motion 과 동일, `report-directive-approve/route.ts:53` 패턴).
5. 음성: Edge TTS(기존 무료 경로) 또는 승인된 오디오 입력. **`voices/*.wav`(출처 불명)는 거부.**
6. 한 스냅샷은 한 DOI 에만 묶인다. 같은 도해를 다른 DOI 에 "재사용"하려는 요청은 DOI 불일치로 차단된다.

### 4.2 구성 요소 (새 파일은 엔진 쪽 중심, 웹 변경은 최소)
| # | 변경 | 위치 | 설명 |
|---|---|---|---|
| 1 | 레지스트리 + 스냅샷 | `engine/paper_motion/registry.py` + `engine/paper_motion/snapshots/<doi-slug>.json` | DOI → 스냅샷, 핀 검증. fixture 에서 승격(복사). 근거 없는 DOI → `None`. |
| 2 | 지시서 생성(0원) | `engine/paper_motion/directive.py`; `engine/directive.py:2389 process_paper` 가 `generate()` 전에 가로챔 | 코드가 스냅샷에서 지시서(`version_type=paper_motion`, 컷=B1~B4, `claim_ids`)를 만든다. LLM 호출 0. |
| 3 | 렌더 분기 | `engine/render.py:1783 process_job` 맨 앞(비용·에셋 앞) | `paper_motion` 이면 `engine/paper_motion/render.py`: 핀 재검증 → 빌드(= `scripts/paper_motion_fixture.py` 의 `build`) → HyperFrames → QA(레이아웃·안전영역·오디오) → 업로드. `cost_estimate=0`. 실패 시 failed 로 끝(타 경로 전환 금지). |
| 4 | 웹 허용 | `web/app/api/directive-generate/route.ts:17` 에 `paper_motion` 추가, **서버에서 DOI 게이트 확인**; `web/lib/versions.ts` 에 논문 목록 항목(숨김 조건 포함); `web/lib/types.ts:325` 유니온 | 게이트 미충족 시 409 `paper_motion_not_allowed`(사유 명시). 화면은 해당 논문에서만 체크박스 노출. |
| 5 | 승인 게이트 | `web/lib/approvalGate.ts` | `paper_motion` 은 컷 수·claim 연결 검사; 기존 `motion_*` 사유 접두 규칙 재사용. |
| 6 | 워커 환경 | `.github/workflows/render.yml` | Node·HyperFrames 사전 설치 필요(`report-video.yml:107-113` 참조). **CI 전역 개편이 아니라 이 워크플로의 설치 단계 추가**다 — 별도 승인 항목. |
| 7 | 트윈·동기 | `tests/test_prompt_sync.py` 류 | `web/lib/versions.ts`·엔진 `config` 의 버전 목록·DOI 레지스트리 사본(웹 서버 게이트용 JSON) 동기 테스트. |

웹이 DOI 게이트를 쓰는 방법: 논문 목록의 DOI 는 `papers.doi` 로 읽고, 허용 DOI 는 엔진 레지스트리의 **읽기 전용 JSON 사본**(`web/lib/paperMotionDois.json`)을 쓴다. 두 파일이 같은지 파이썬 테스트가 비교한다(웹이 엔진 모듈을 직접 import 할 수 없음).

### 4.3 차단 조건 표 (사유 코드 초안)
| 조건 | 결과 |
|---|---|
| `papers.doi` 없음/불일치 | 선택지 숨김, API 409 `paper_motion_doi_not_allowed` |
| 스냅샷·템플릿·글꼴 핀 불일치 | 지시서·렌더 `blocked/pin_mismatch`, 폴더·잡 산출 없음 |
| 스냅샷 근거 일부 누락 | 기존 fixture 규칙 그대로: 해당 장면만 초록 요약 평면 카드 `summary`, 초록도 없으면 `insufficient_evidence` 차단 |
| 비-ko 언어 요청 | 승인 단계에서 `ko` 로 고정(영어 요청은 무시하지 않고 거절) |
| 음성 출처 비승인 | 렌더 시작 전 거부 |
| 렌더 중 실패 | `failed` 로 종료. **다른 버전(만화식/3D 그래픽) 발주나 유료 경로로 전환하지 않는다** |
| 승인 게이트 `force` | 허용하되 흔적을 남기는 기존 방식 유지. 단 DOI/핀 차단은 `force` 로 우회 불가(데이터 사실 차단) |

### 4.4 격리 유지
기존 승인·큐·발행 경로의 의미는 바꾸지 않는다: `render_jobs`·`directives` 테이블 스키마 변경 없음(`version_type` 은 text), 발행(`youtube-upload`)은 기존 승인 게이트를 그대로 통과해야 한다(자동 발행 없음). 무료 경로이므로 `RENDER_BUDGET_CAP_USD` 는 건드리지 않는다.

## 5. 구현 순서(독립 검토 후) 와 검증

1. 함정 차단: `process_job` 분기 + `process_paper` 가로채기 + **회귀 테스트**(알 수 없는 버전·`paper_motion` 가 그림 경로·`generate()` 로 가지 않음, 비용 호출 0). 실제 렌더 없이 모킹된 `_render_cut_clips`·`call_json` 이 **호출되지 않음**을 단언.
2. 레지스트리·핀·지시서 생성(코드, 0원) 단위 테스트(변조 프로브: 다른 DOI·스냅샷 값·템플릿 값·WAV).
3. 로컬 E2E(0원): 가짜 DB 없이 로컬 `process_paper` → `process_job` 를 파일 기반 스텁으로(운영 DB 접근 금지), 음성은 Edge TTS 또는 승인 오디오.
4. 웹: 허용·숨김·409 라우트 테스트, 타입·lint·`pytest` 전체(web 소스를 grep 하는 테스트 있음 — 메모리 `web-changes-need-full-pytest`).
5. 별도 독립 검토 → 운영자 승인 → 워크플로 설치 단계 추가는 그다음.

## 6. 미검증·열린 질문
- 앱 E2E, 웹 화면, 워커 실환경(Node·HyperFrames 설치) — 이번 작업 범위 밖.
- ④ 초안 단계: 현재 논문 라인은 `drafts`(LLM)를 지시서의 입력으로 요구한다(`engine/directive.py:2390` `get_draft_full`). 모션 지시서는 스냅샷에서만 만들면 초안이 필요 없다. **결정 필요:** (A) 기존 계약 유지 — 초안 승인 뒤에만 `paper_motion` 발주(초안 비용은 기존 흐름의 것), (B) 스냅샷만으로 발주 허용. 이 계획은 **A 를 권장**한다(기존 ④ 승인 계약을 건드리지 않음).
- 음성 문구-음성 일치는 사람이 들어야 확인된다. 생산 전에 운영자 청취 승인 필요.
- 시청자 평가·기존 승인본 대비 개선은 여전히 미검증이다(이 렌더는 구조 비교용 실험).


---

# 개정 (Codex 계획 리뷰 6건 대응 + 구현 증거) — 2026-11-30

사용자 결정: **A(기존에 승인된 한국어 초안 유지) · 정확한 DOI 한 편(`10.3390/en10091329`) · 기본 OFF**. Codex 응답: task `task_d674bd30d1c5` / `ctx_7b64c5a1dbd5`(판정 "수정 후 재검사 필요, 구현 게이트 6건").
**설계 변경의 핵심: §4 의 "버전 키 `paper_motion` 을 기존 큐에 추가" 안을 폐기하고 *물리 분리*로 바꿨다.** 새 형식은 `directives`·`directive_requests`·`render_jobs`·`renders` 공개 Storage·`upload_requests`·`versions.ts`·초안 자동 연쇄 어느 곳에도 들어가지 않는다. 그래서 Codex 1·2·4 의 "옛 소비자·이미지 Batch·YouTube·공개 Storage 로 새 형식이 떠돈다"는 경로 자체가 없다(소스 grep 시험으로 고정: `tests/test_paper_motion_queue.py::test_new_format_does_not_reach_existing_consumers`).

| Codex 지적 | 대응 | 증거 |
|---|---|---|
| 1. 기본 버전 대체(`directive-generate:46-49`, `engine/directive.py:1439`)·엣지 호출·초안 자동 연쇄 | 기존 지시서 경로를 **수정하지 않고 쓰지도 않는다.** 전용 라우트 `/api/paper-motion-*` 와 전용 RPC 만. 입력은 `{paper_id}` 하나이고 version_type·lang·force 등 모든 다른 키는 400/`bad_input`. 초안 연쇄 목록(`versions.ts`)에 없다. | 브라우저 fetch: `force`→400, `version_type`→400; `web/lib/paperMotion.test.ts`; SQL `pm_request` 키 검사 시험 |
| 2. 버전 무관 최초·만료 회수(`db.py:512/607`)·렌더 전 이미지 Batch(`render.yml`) | **전용 테이블 `paper_motion_jobs` + 전용 폴러.** 기존 워커·Batch 스캔은 이 테이블을 읽지 않는다. 폴러는 `PAPER_MOTION_WORKER_ENABLED=1` 이 있어야만 일하고, 루프백이 아닌 DB 주소는 `PAPER_MOTION_ALLOW_REMOTE=1` 없이는 거부. | `test_worker_is_off_by_default_and_refuses_remote` |
| 3. 승인 리비전(published 덮어쓰기)·동시 변경·`directive-approve` force·컷 편집 | 승인 기록 = 현 `published.final_script`. 요청 시 sha256 을 잡에 **고정**하고 요청 키(paper·DOI·해시·레지스트리 리비전)로 중복을 접는다. 클레임 때·완료 때·상태 조회 때 해시/레지스트리/스위치가 바뀌었으면 `revoked`. **force 는 존재하지 않는다**(키 거절). 컷 편집 경로가 없다(지시서 자체가 없음). | `test_approval_change_revokes_before_claim_and_during_processing`; 브라우저 E2E 철회 시연 |
| 4. 재렌더·언어 추가(`render-result:69`, `render-add-language:79`)·영상 이관·YouTube·공개 Storage | 해당 라우트와 연결 없음. 결과는 **비공개 로컬 폴더**(`PAPER_MOTION_RESULT_DIR`)에 두고 운영자 전용 라우트가 SHA·만료·철회 확인 뒤 스트리밍(`Cache-Control: private, no-store`). 운영 Storage 비공개 버킷 전환은 이 단계에서 구현하지 않음(기본 OFF). 언어는 DB 체크 제약으로 `ko` 만. | `/api/paper-motion-result` 410(철회)·재생 200/206; `lang check (lang='ko')` |
| 5. fixture 의 불명 WAV·별도 공급 GSAP·production 오디오 계약·Node/Chrome 배선 | **WAV 를 쓰지 않는다.** 폴러가 승인 대사(스냅샷 `voice`)로 **무료 Edge TTS 를 잡마다 새로 생성**, 실패·무음이면 잡 실패(재시도 후 `failed`). 서버가 핀(스냅샷·템플릿·글꼴·GSAP·HyperFrames 버전·대사 해시)을 발급하고 폴러가 로컬 파일과 대조(불일치는 재시도 없이 실패). 현 HEAD 의 `engine/hf_render.py`(`_run`·비밀 제거 환경·`verify_output`)를 활용. Linux 고정 런타임 설치 준비 코드 `scripts/install_paper_motion_runtime.sh` 는 기본 비활성이고 워크플로에서 호출하지 않는다. | `test_tts_failure_and_silence_fail_the_job_without_output`, `test_server_pin_mismatch_is_not_retried`, `test_runtime_installer_is_off_by_default` |
| 6. 직접 함수 E2E 로는 실제 API·큐·워커 미검증 | 실제 **Next 개발 서버(브라우저) → API 라우트 → 격리 시험 DB(PGlite, 운영 무관) → Python 실제 폴러 → 실제 Edge TTS·HyperFrames → 비공개 결과 → 브라우저 `<video>` 재생**을 처음부터 끝까지 실행했다(아래). | 아래 "로컬 E2E 증거" |

## 구현 파일 (모두 신규, 기존 파일 변경은 `WorkspaceClient.tsx` 3줄뿐)
- SQL(번호 없음, 운영 미적용): `supabase/local/paper_motion_local.sql`(기본 OFF 스위치·레지스트리·전용 잡 테이블·`pm_*` RPC·service_role 전용), `supabase/local/paper_motion_standins.sql`(시험 DB 대역), 다리 `supabase/tests/paper_motion_bridge.mjs`.
- 엔진: `engine/paper_motion/{__init__,rpc,worker}.py` — `python -m engine.paper_motion.worker --once`.
- 웹: `web/lib/paperMotion.ts`(+`.test.ts`), 라우트 `web/app/api/paper-motion-{request,status,cancel,result}/route.ts`, `web/components/PaperMotionPanel.tsx`(허용 DOI·승인 대본이 아니면 아무것도 그리지 않음), 단독 화면 `web/app/paper-motion/[paperId]/page.tsx`, 기존 소재 흐름 탑재 `web/components/WorkspaceClient.tsx`(논문 라인 `paper_id` 일 때만).
- 시험: `tests/test_paper_motion_queue.py`(11건), `tests/paper_motion_support.py`, `scripts/paper_motion_local_bridge.py`(로컬 E2E 용 DB 기동).

## 로컬 E2E 증거 (2026-11-30, 0원·운영 무관)
- 격리 DB: `python scripts/paper_motion_local_bridge.py --port 54329`(PGlite, 127.0.0.1). Next: `NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54329 … OPERATOR_KEY=<로컬 시험 키> PAPER_MOTION_RESULT_DIR=… npx next dev -p 3100`(로그 `outputs/paper-motion-local/next.log`).
- 브라우저(실제 Chrome): `/unlock` 로 운영자 키 입력 → 허용되지 않은 DOI 논문 화면에서 **패널이 그려지지 않음**(status `doi_not_allowed`) → 그 논문에 직접 요청하면 409 `not_eligible` → 허용 DOI 논문 화면에서 패널 표시 → **버튼 클릭**으로 요청(202 queued, UI "대기 중 (시도 0/2)").
- 폴러: `PAPER_MOTION_WORKER_ENABLED=1 … python -m engine.paper_motion.worker --once`(로그 `outputs/paper-motion-local/worker-run1.log`): **1분 20초**, `status: done`, 레이아웃 QA `ok`(1080프레임·위반 0·모델 간격 B1 70.8/B2 23.9), 36.0초·1080프레임, 평균 −20.6dB(무음 아님), 비용 0.
- 결과 MP4: SHA-256 `5d60bdf9f152ab8e4e8c6e5a4e6200c974eb6e2ad18347ae7fd037d0a10377b6`, 1,562,567 B, h264 1080×1920 30fps / aac, 안전 영역 4띠×1080프레임 이탈 0. DB 기록 `tts_record`: B1–B4 모두 `edge-tts` / `ko-KR-HyunsuMultilingualNeural` 새로 생성(오디오 SHA 기록).
- 브라우저 재생: UI 상태 `done` → `<video>` 가 `/api/paper-motion-result?id=…`(운영자 쿠키 필요)에서 로드, `duration 36`, `1080×1920`, `readyState 4`, `currentTime` 진행, 오류 없음. 스크린샷 `outputs/paper-motion-local/browser-e2e-done.jpg`.
- 철회: UI "결과 철회" → 상태 `canceled`, 결과 라우트 **410**, 다음 폴러 순회에서 **파일 삭제**(결과 폴더 비어 있음, DB `output_name` 비움). 따라서 위 MP4 는 이 설계대로 **더는 디스크에 남아 있지 않다**(SHA·ffprobe·QA 기록만 남음).
- 승인 변경: 철회 후 다시 요청(202) → `published.final_script` 변경(시험 DB) → 폴러가 **TTS·렌더 없이** `revoked/approval_changed`(attempts 0).
- 거짓 성공 0건·유료/발행 호출 0건: LLM·이미지·영상·Storage·YouTube·Supabase 호출 없음(외부 접속은 무료 Edge TTS 합성뿐).

## 검증의 한계 (숨기지 않는다)
- **합성 데이터**: 논문·승인 대본·`published` 는 시험 DB 의 대역이다. 실제 운영의 `papers.doi`·`/api/approve` 기록과의 연결은 운영 데이터를 건드리지 않았으므로 미검증이다(레지스트리 시드도 시험 코드가 넣었다).
- **음성**: Edge TTS 가 승인 대사와 **같은 말을 하는지는 소리를 들어 확인하지 못했다**(기록은 텍스트·오디오 해시·평균 음량뿐). 운영자 청취 승인이 필요하다. 합성 음성의 발음(모델 "삼"·"이" 표기 등)도 미청취.
- **기존 워크스페이스 화면 전체 E2E 는 못 했다**: 그 페이지는 PostgREST 표 읽기가 필요해 PGlite RPC 다리로 통째 렌더되지 않는다. 같은 `PaperMotionPanel` 을 단독 화면(`/paper-motion/[paperId]`)으로 띄워 검증했고, `WorkspaceClient` 탑재는 `tsc`·lint·`next dev` 컴파일(해당 화면 미방문)로만 확인했다.
- 운영 비공개 결과 저장소(비공개 버킷+서명 주소)와 운영 레지스트리·스위치 켜기는 **구현하지 않았다**(기본 OFF, 소유자 승인 항목). 운영 Actions 실행·활성화·`render.yml` 변경 없음.
- #203 미머지 코드에 의존하지 않았다(현 HEAD 의 `hf_render`·`motion.build._tts` 만 사용).
- 기존 형식·리포트 동작은 수정하지 않았다(기존 파일 변경은 `WorkspaceClient.tsx` 3줄뿐, smoke 로 확인).

## 시험·smoke 기록 (구분)
- 대상 시험: `pytest -q tests/test_paper_motion_{queue,pins,fixture,layout}.py tests/test_public_repo_guards.py` → 49 passed. 웹 `node --test lib/paperMotion.test.ts` 4건, `tsc --noEmit`·`npm run lint` 통과.
- smoke 이력(전부 `bash scripts/smoke.sh`, 전용 새 TEMP): ① 구현 직후 `SMOKE FAIL 5/6` — 실패 1건은 **이번 구현의 새 시험**(`test_new_format_does_not_reach_existing_consumers`)이 내 라우트 주석에 적힌 금지어를 잡은 것(주석 고침) ② 재실행 `SMOKE FAIL 5/6`(4 failed) — **디스크 여유 5.6MB 로 가득 참**(내 smoke 임시 폴더 약 1GB×6)이 원인이라 무관한 drinks 시험(ffmpeg ENOSPC·`unknown_billed_open`)이 깨짐, 내 임시 폴더 약 6GB 삭제 ③ 최종 `SMOKE OK 6/6`(pytest 4113 passed·4 skipped, 웹 node·주류 e2e 32·tsc·lint 통과). 기존 간헐 테스트(`test_leftover_from_a_killed_run`)는 이번 회차에 통과했다(원인 미해결·범위 밖).


---

# Codex 코드 리뷰(task_714a32f249e5) 수정 증거 — 2026-11-30

사용자 지시: 다섯 항목 + UUID/폴링만 좁게 수정. Fable 추가 호출 없음, 운영 DB/Storage 적용·배포·공개/유료·크론·커밋 없음.

## 결함별 RED → GREEN
RED: 수정 전 코드에 새 시험을 먼저 돌렸다 — `tests/test_paper_motion_review_fixes.py` **14건 전부 실패**(`outputs/paper-motion-local/review-fixes-RED.txt`).
GREEN: 수정 후 `tests/test_paper_motion_review_fixes.py` + `tests/test_paper_motion_queue.py` **25 passed**(`review-fixes-GREEN.txt`), 논문 모션 전체(`review_fixes`·`queue`·`pins`·`fixture`) **52 passed**.

| # | Codex 지적 | 수정 | 시험 |
|---|---|---|---|
| 1 | `[영상] <주소>`·기존 게시/수정 행이 승인으로 통함 · 같은 revision 핀 변경·DOI 변경 놓침 · Python 독립 확인 없음 | **전용 승인 스냅샷 `pm_approvals`**(대본+초안 해시·DOI·레지스트리 revision)를 새 RPC `pm_approve`/라우트 `/api/paper-motion-approve`로만 만든다. `published.final_script` 는 승인 원천이 아니며 `[영상]` 표식·한글 5자 미만은 거절(`not_approvable`). 요청·claim·complete·get/status·재시도마다 `pm_drift` 가 현재 DOI·레지스트리 **전체 핀(같은 revision 포함)**·승인 스냅샷·현재 대본/초안 해시를 재검증. Python 은 `job.doi == 스냅샷 doi`, `pins.source_id == source_snapshot_id` 를 서버 값과 무관하게 직접 대조 | `test_video_marker_in_published_is_not_an_approval`, `test_later_overwrite_of_published_revokes`, `test_draft_change_and_reapproval_new_revision`, `test_same_revision_pin_change_and_doi_change_revoke`, `test_python_independently_rejects_other_doi_and_snapshot` |
| 2 | 만료 lease 도 complete 가능 · claim 세대 미검사 · 같은 파일명 덮어쓰기 | claim 마다 새 **`attempt_token`**; heartbeat/fail/complete 가 토큰 일치 + `lease_until >= now()` 를 요구. 결과 이름은 `<job>.<attempt>.mp4` 만 허용. `place_output` 은 임시 `.part` → `os.link`(이미 있으면 실패, 덮어쓰기 없음) | `test_attempt_token_and_lease_expiry_fence_stale_workers`, `test_attempt_outputs_never_overwrite_each_other` |
| 3 | 조회 안 된 철회 결과·논문 삭제·타임아웃 뒤 파일 잔존 | `pm_claim` 이 조회와 무관하게 done 잡의 drift 를 철회로 바꾸고, `sweep_orphans()` 가 `pm_live_outputs` 가 모르는 결과/`.part` 를 유예(기본 1시간) 뒤 삭제(폴러 순회 앞뒤). `finish_upload` 는 서버가 거절(PmError)하면 내 시도 파일만 지우고, **타임아웃은 지우지 않는다**(커밋됐을 수 있음) | `test_orphan_sweep_*`, `test_unviewed_done_result_is_revoked_and_purged_by_the_next_poll`, `test_paper_deleted_cascade_leaves_no_file`, `test_timeout_after_commit_keeps_the_file_and_timeout_before_commit_is_swept` |
| 4 | QA 도구 없음에도 `skipped_no_browser_tools` 로 done | 도구 누락·QA 출력 오류는 `JobFailure`(done 금지) | `test_missing_or_broken_qa_tools_fail_the_job` |
| 5 | 웹이 기본 OFF 아님·모든 논문에서 기본 DB 호출·무키 개발 예외 통과 | 서버 `PAPER_MOTION_ENABLED=1` 이 없으면 5개 라우트 모두 404(DB 호출 0). 화면 `NEXT_PUBLIC_PAPER_MOTION_ENABLED=1` 이 없으면 패널은 아무것도 안 그리고 **fetch 0**, 단독 화면은 `notFound`. `OPERATOR_KEY` 없으면 `next dev` 에서도 503(`paperMotionGate`, 일반 `requireOperator` 의 개발 무키 통과를 쓰지 않음). DB 는 명시된 `PAPER_MOTION_SUPABASE_URL/KEY` 만 쓰며 기본 DB 주소로 폴백하지 않는다 | `test_web_routes_are_gated_off_by_default_and_use_a_dedicated_db`, `web/lib/paperMotion.test.ts`, 아래 로컬 실행 |
| – | 대소문자만 다른 UUID 가 별개 잡 | 웹 파싱 소문자 정규화 + SQL 키 `::uuid::text` | `test_uppercase_uuid_does_not_create_a_second_job`, 브라우저 대문자 요청 → 200 `duplicate:true` 같은 잡 |
| – | 첫 상태 조회 실패 뒤 갱신 멈춤 | 실패 **횟수**를 세 효과가 매번 다시 예약(`nextPollDelay`). 처음엔 불리언이라 두 번째 실패부터 멈추는 버그가 남았고, **브라우저 실검에서 발견해 고쳤다** | `nextPollDelay` 단위 시험 + 브라우저 실검(아래) |

## 격리 DB·권한 경계 (구분)
- 격리 시험 DB(PGlite) 에서 **SQL 권한은 실제로 검증**한다: 함수는 `anon`/`authenticated` 실행 불가·`service_role` 만(`test_only_service_role_can_run_the_functions`).
- **브리지의 한계**: `supabase/tests/paper_motion_bridge.mjs` 는 요청 자격(키)을 검사하지 않고 모든 호출을 `service_role` 로 실행한다. 따라서 이 E2E 는 *운영 PostgREST 의 JWT→role 매핑·키 보호*를 입증하지 않는다(미검증). 운영에서는 `PAPER_MOTION_SUPABASE_KEY` 로 service key 를 서버 전용으로 주고 anon 노출 시 위 SQL 권한이 막는다는 것이 설계 근거일 뿐이다.

## 로컬 실행 (0원, 수정한 경로의 실제 렌더·브라우저)
명령·환경(로그는 `outputs/paper-motion-local/`):
- A) 플래그 전부 OFF, DB 는 떠 있지 않음, 기본 DB 주소는 가짜(`127.0.0.1:9`): `next dev` → `/api/paper-motion-status`·`-request` **404 `disabled`**(DB 호출 없이 응답), 단독 화면은 not-found 페이지(패널 마크업 없음; dev 스트리밍이라 HTTP 200 로 오지만 본문은 404). 로그 `next-A-off.log`.
- B) 서버 플래그 ON + 전용 DB 설정 있음, `OPERATOR_KEY` 없음, `NODE_ENV=development`: 전용 라우트 **503 `operator_key_required`**(같은 조건에서 기존 `/api/decide` 는 키 검사를 통과해 400 — 기존 개발 예외는 그대로이고 전용 라우트만 막힘). 로그 `next-B-nokey.log`.
- C) 전체 E2E: 서버·화면 플래그 ON, 운영자 키(로컬 시험용), 전용 DB `127.0.0.1:54329`, 기본 DB 주소는 가짜(`next-C-e2e.log`).
  1. DB **꺼진 채** 브라우저로 `/paper-motion/<id>` 를 열었다 → 첫 상태 조회 500(패널 없음). 2번의 6초 재시도가 실패하는 동안 폴링이 **계속 돌았음**(2회). DB 를 올리자(`python scripts/paper_motion_local_bridge.py --port 54329 --paper-id <id>`) **새로고침 없이 패널이 나타났다**(`panel_appeared_without_reload: true`).
  2. 승인 전 상태 `approval_required` → UI "이 대본·초안으로 승인" 클릭 → "모션 영상 만들기" 표시 → 클릭 → 큐 적재.
  3. 폴러 `PAPER_MOTION_WORKER_ENABLED=1 … python -m engine.paper_motion.worker --once`(로그 `worker-run2.log`): done, 시도별 파일 `6a330bb9-….1.mp4`, 레이아웃 QA `ok`(1080프레임·위반 0·모델 간격 B1 70.8/B2 23.9), 36.0초, −20.6dB, 비용 0. SHA-256 `6c797a870413e49bc60927698018922d320cd3c14610d7156026a1cb6ca44664`, h264 1080×1920/aac, DB 기록과 일치.
  4. 브라우저 `<video>`: 36초·1080×1920·재생 진행·오류 없음, `Range` 요청 206.
  5. 대문자 UUID 요청 → 200 `duplicate:true`(같은 잡), `force` → 400 `bad_input`.
  6. `published.final_script` 를 `[영상] https://…` 로 덮자 `pm_status` 가 즉시 `not_approved` + 잡 `revoked/approval_changed`.
- 기존 형식 격리: `test_new_format_does_not_reach_existing_consumers` 통과(기존 `versions.ts`·`render.py`·`directive.py`·`db.py`·`config.py`·워크플로·공개 Storage·YouTube 경로에 `paper_motion` 문자열 없음, 전용 라우트·워커에 기존 큐/Storage/LLM 어휘 없음). 기존 파일 변경은 `WorkspaceClient.tsx` 3줄뿐.

## 미검증 (숨기지 않는다)
- 전체 Workspace 화면(`/review/[id]`)에 탑재된 패널의 브라우저 동작 — 그 페이지는 PostgREST 표 읽기가 필요해 PGlite 브리지로 렌더되지 않는다. 같은 컴포넌트를 단독 화면으로만 검증했고 `WorkspaceClient` 탑재는 `tsc`·lint 로만 확인.
- **운영 권한**: 운영 PostgREST/RLS/service key 경계, 운영 비공개 저장소, 운영 레지스트리·스위치 — 근거 없음(브리지는 자격을 검사하지 않는다).
- Edge TTS 음성이 승인 대사와 같은 말을 하는지(청취 없음), Linux 런타임 설치 스크립트 실행, 합성(시험 DB) 데이터와 실제 `papers.doi`/`/api/approve` 기록의 연결.
- 이전 회차에서 이미 검증한 항목(기존 형식 렌더·리포트 동작)은 이번에 다시 돌리지 않았다(변경 경로 외 재검사 생략 지시).

## smoke · 시험 기록 (구분)
- 대상 시험: `pytest -q tests/test_paper_motion_{review_fixes,queue,pins,fixture}.py` → **52 passed**; 웹 `node --test lib/paperMotion.test.ts` 7건, `tsc --noEmit`·`npm run lint` 통과.
- `bash scripts/smoke.sh` 원본 마지막 줄(전용 새 TEMP `smoke-tmp-12`): **`SMOKE FAIL 5/6 (실패: pytest)`**, `1 failed, 4126 passed, 4 skipped in 557.13s`. 웹 node·주류 e2e 32·tsc·lint 단계는 통과. 실패 1건은 **기존 간헐 테스트** `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…` 이며 그 테스트 자신의 `tmp_path` 안 `drinks_apify_fresh` 가 남아서 깨진다(이번 변경과 무관, 이전 회차들에서도 같은 사유로 5/6 이 있었고 통과한 회차도 있음 — 원인 미해결·범위 밖이라 손대지 않았다). 이 테스트만 따로 돌린 결과는 아래 줄.
- 그 테스트 단독 재실행: `1 passed` (간헐 실패 확인).


---

# Codex 재검사(task_77118ca4df0a) 잔여 3건 수정 증거 — 2026-11-30

사용자 지시: 잔여 3건만 독립 재현 가능한 RED/GREEN 으로. Fable 호출·운영 DB·배포·공개/유료·커밋·푸시 없음. 기존 렌더는 템플릿·미디어 변경이 없어 **재사용**했고(아래 좁은 실검만 실행), 변경 경로 밖은 다시 검사하지 않았다.

## RED → GREEN (`tests/test_paper_motion_residual_fixes.py`)
- RED(수정 전 코드): **18 failed, 1 passed, 1 skipped** — `outputs/paper-motion-local/residual-fixes-RED.txt`.
- GREEN: **19 passed + 1 skipped(심볼릭 링크 생성 권한 없음)** + 심볼릭 논리 시험 1건 추가 = 파일 전체 20 passed·1 skipped — `outputs/paper-motion-local/residual-fixes-GREEN.txt`. 연관 파일(`review_fixes`·`queue`) 포함 **44 passed·1 skipped**.
- 재현 명령(루트, Python 3.11, `PYTHONUTF8=1`): `python -m pytest -q tests/test_paper_motion_residual_fixes.py tests/test_paper_motion_review_fixes.py tests/test_paper_motion_queue.py`.

## (1) 승인 키에 검수 전체 핀 — `supabase/local/paper_motion_local.sql`
- `pm_approvals.pins_hash` = `pm_current_pins(doi)::text`(jsonb 의 정규 표기)의 sha256. 레지스트리의 `snapshot_sha·template_sha·voice_sha·fonts·gsap_sha·source_id·hf_version` 일곱 핀 전체를 묶는다. 승인 키는 `대본:초안:핀` 이고 잡의 `draft_hash` 에 복사된다.
- `pm_eligibility` 는 같은 revision 안에서 핀이 하나라도 바뀌면 `approval_stale` → **새 승인(pm_approve) 없이는 새 핀의 잡을 queued 할 수 없다**. `pm_request` 는 기존 잡을 duplicate 로 돌려주기 전에 `pm_drift` 로 재검증하고 drift 면 `revoked` 로 닫고 새로 만든다(옛 done 을 유효한 duplicate 로 돌려주지 않음).
- 경합: `pm_request`·`pm_claim`·`pm_complete` 가 승인 행을 `FOR SHARE`, `pm_approve`(upsert)가 행 쓰기 잠금을 써 같은 트랜잭션 안에서 직렬화한다. 시험: 핀 7개 각각(parametrize+fonts), 승인→요청→claim→complete→get 순서의 핀 변경 전부, 철회 후 재승인 없이 queued 불가.
- **한계**: PGlite 는 연결이 하나라 진짜 동시 트랜잭션 경합(두 연결의 인터리빙)은 재현하지 못한다. 위 시험은 *순차 인터리빙*(각 단계 사이에 변경)이고, 잠금 SQL 은 읽어서만 확인했다.

## (2) RPC 불확실 오류 — `engine/paper_motion/rpc.py`·`worker.py`
- `RpcUncertain`(PmError 의 하위 클래스 아님): HTTP 5xx(504 포함)·URLError·타임아웃·ConnectionError·HTTPException. DB 함수가 직접 낸 `pm:` 오류만 `PmError`(확정 거절).
- `finish_upload`: 확정 거절이면 **내 시도 파일만** 삭제. 불확실이면 파일을 보존하고 읽기 전용 RPC `pm_attempt_state` 로 최대 3회 재조회 — 커밋됐으면 성공, 커밋 안 됐으면 내 파일만 지우고 재시도 실패(`JobFailure`), 재조회마저 실패하면 파일을 그대로 둔다(서버가 참조하면 유효한 결과, 아니면 고아 정리).
- 실제 RPC 처리로 시험(브리지 앞의 프록시가 함수별로 응답을 바꿈): 커밋 후 504 → done 유지·파일 보존, 커밋 없는 504 → processing 유지·내 파일만 삭제(다른 시도 파일 보존), 504+재조회 503 → 파일 보존·DB done, 연결 거부 → 파일 보존, 확정 거절(lease_lost) → 내 파일만 삭제.

## (3) 정리기 — 우리 이름·전용 폴더만
- 이름: `<UUID>.<시도≥1>.mp4` 와 `<UUID>.<시도>.<토큰 hex8>.part` 완전 일치만(`reel.mp4`·`export.part`·시도 번호 없는 옛 이름·대문자 UUID·`.bak`·`.0.mp4`·디렉터리·`notes.txt` 는 보존). 심볼릭 링크·비정규 파일은 건드리지 않는다.
- 폴더: 표식 파일 `.paper-motion-results`. 표식이 없고 비어 있지 않은 폴더는 쓰기(`place_output`)도 정리도 거부한다(남의 파일이 있는 폴더).
- 경합: 후보를 고른 뒤 지우기 직전에 `pm_live_outputs` 를 한 번 더 읽어 그 사이 완료로 참조된 파일을 지우지 않는다. 정상 완료 결과와 다른 기능의 mp4 는 정리 뒤에도 남는 것을 시험으로 확인.
- **한계**: 이 Windows 계정은 심볼릭 링크를 만들 수 없어 실제 링크 파일 시험은 skip 된다 — 대신 `Path.is_symlink` 를 참으로 만든 시험으로 "링크로 보이면 건드리지 않는다" 논리만 증명했다(실제 링크 동작은 미검증).

## 좁은 실검 (기존 렌더 재사용)
템플릿·미디어는 그대로이므로 새로 렌더하지 않았다. 바뀐 *결과 배치·완료 경로*만 이미 렌더된 실제 MP4(`outputs/paper-motion-fixture/fresh-20261130/final-depth.mp4`)로 실행: `place_output` → `finish_upload` → DB 확인 — `status done`, 시도별 이름 일치, SHA 일치, ffprobe 1080×1920·30fps·1080프레임·36.0초, 전용 표식 생성, 남은 `.part` 없음(`outputs/paper-motion-local/narrow-real-finish.txt`).

## 미검증 (남는 경계)
- 진짜 동시 트랜잭션 경합(위 한계), 실제 심볼릭 링크 파일, 운영 PostgREST 의 504 동작·타임아웃 값, 운영 비공개 저장소.
- 이번에는 실제 Next·브라우저·TTS·렌더를 다시 돌리지 않았다(경로 변경 없음 — 이전 회차 증거 참조).

## smoke 원본 로그 (worktree 안 안정 경로, 임시 폴더가 아니다)
`outputs/paper-motion-fixture/smoke-logs/`:
- `smoke-2026-11-30-review-fix-1.log` — 직전 회차(Codex 재검사 대상): 마지막 줄 `SMOKE FAIL 5/6 (실패: pytest)`, `1 failed, 4126 passed, 4 skipped`(기존 간헐 `test_leftover_from_a_killed_run`).
- `smoke-2026-11-30-residual-fix.log` — 이번 수정 첫 회차: 마지막 줄 **`SMOKE FAIL 5/6 (실패: pytest)`**, `1 failed, 4145 passed, 5 skipped, 1 error`. 실패 1건은 같은 기존 간헐 테스트(`drinks_apify_fresh` 잔재), error 1건은 `tests/test_paper_motion_review_fixes.py::test_timeout_after_commit…` 의 **fixture setup 에서 tmp_path 폴더가 사라진 일회성**(`FileNotFoundError`). 원인 미확인 — 논문 모션 시험 6개 파일만 새 임시 폴더에서 두 번 따로 돌린 결과 두 번 모두 `73 passed, 1 skipped`(재현 안 됨).
- `smoke-2026-11-30-residual-fix-2.log` — 같은 코드 재실행: 마지막 줄 **`SMOKE OK 6/6`**, `4147 passed, 5 skipped`(skip 5 = 기존 4 + 이번의 심볼릭 링크 생성 불가 1). 웹 node·주류 e2e 32·tsc·lint 통과.
- 정리: 이번 3건 시험(`test_paper_motion_residual_fixes.py`)은 첫 회차·재실행 모두 통과. 5/6 은 변경 경로와 무관한 간헐 테스트(와 일회성 tmp 소실 error)이고 6/6 회차가 최신 원본이다.


---

# Codex 재검사(task_6c14fe5a8cd3) 3건 — "같은 attempt 가 아직 완료할 수 있는 동안 파일을 지우지 않는다" — 2026-11-30

Fable·운영 DB/Storage·배포·커밋·유료 호출 없음. 템플릿·미디어는 변하지 않아 **재렌더하지 않았다**(바뀐 결과 배치·완료 경로만 이미 렌더된 실제 MP4 로 좁게 재확인: `outputs/paper-motion-local/narrow-real-finish-2.txt`).

## RED → GREEN (`tests/test_paper_motion_residual_fixes.py`)
- RED(수정 전 코드, 새 시험 추가 직후): **5 failed, 22 passed, 1 skipped** — `outputs/paper-motion-local/race-fixes-RED.txt`.
- GREEN: **27 passed, 1 skipped**(skip 1 = 실제 심볼릭 링크 생성 불가) — `outputs/paper-motion-local/race-fixes-GREEN.txt`. 기존 20건은 전부 통과(의도가 바뀐 시험 2건은 아래 표시), 연관 파일(`review_fixes`·`queue`·`pins`·`fixture`·`layout`·`public_repo_guards`) **63 passed**.
- 재현 명령(루트, Python 3.11, `PYTHONUTF8=1`): `python -m pytest -q tests/test_paper_motion_residual_fixes.py`.

## 핵심 invariant 와 경합 순서 (실제 HTTP 루프백 프록시 + PGlite 로 재현)
프록시(`Proxy`, 브리지 앞)는 함수별로 응답을 "정상 / 커밋하고 504 / 커밋 없이 504 / **요청을 붙잡고 504(hold)**" 로 바꾸고, `release()` 로 붙잡은 요청을 나중에 서버에 전달한다.

1. **504 → 조회가 processing(임대 유효) → 지연된 pm_complete 도착**(`test_504_then_processing_lookup_preserves_the_file_and_a_delayed_complete_still_lands`):
   이전 코드는 이를 "미커밋"으로 단정해 파일을 지웠고, 붙잡힌 같은 `pm_complete` 를 전달하면 **done + 파일 없음**이 됐다. 이제 `pm_attempt_state` 가 `live` 를 돌려 **파일 보존**, 뒤늦은 완료가 오면 done 이고 파일이 있다.
2. **504 → 임대 만료**(`…attempt_dies_deletes_only_after_the_db_proves…`)·**취소**(`…cancel_before_the_delayed_complete`): 상태 `dead` 일 때만 내 시도 파일 삭제 + 재시도 실패. 뒤늦은 `pm_complete` 는 `lease_lost`(HTTP 400) 로 거절돼 done 이 되지 않는다.
3. **조회 자체 실패/모르는 이름**은 `unknown`/`keep` → 항상 보존.
- SQL `pm_attempt_state`: 잡 행을 **FOR UPDATE** 로 잠근 채 판정 — 진행 중인 `pm_complete`/`pm_cancel` 이 있으면 끝난 뒤의 상태를 읽는다(`committed`/`live`/`dead`/`keep`). 임대 검사는 트랜잭션 시작 시각(`now()`)이 아니라 `clock_timestamp()` 로 바꿨다(`pm_complete`·`pm_fail`·`pm_heartbeat`) — 시작 전에 만료된 시도가 늦게 통과하지 못한다.
- `finish_upload`: committed → 성공 / **dead → 내 파일 삭제 + 재시도** / live·unknown → 파일 유지하고 `RpcUncertain`. (의도가 바뀐 시험: 이전 "커밋 없는 504 → 즉시 삭제" 는 "임대 유효면 보존, 임대 만료로 DB 가 완료 불가를 보장하면 정리기가 지운다" 로 바뀌었다.)

## 정리기: 유예가 아니라 DB 검문이 보호한다
- `sweep_orphans` 후보(우리 이름·전용 폴더·유예 경과)마다 **`pm_file_verdict`**(잡 행 FOR UPDATE)로 묻고 `dead` 일 때만 지운다: `committed`(done 참조)·`live`(처리 중이고 `attempts` 일치·임대 유효 — final `<uuid>.<n>.mp4` 와 part `<uuid>.<n>.<token8>.part` 모두)·`keep`(모르는 이름)·조회 실패 → **보존**. 잡이 없거나(삭제된 논문)·만료/취소/철회/실패/더 새 시도/다른 결과면 `dead`.
- **grace=0 에서도** 유효한 처리 중 시도의 final/part 는 보호되고(`…protects_a_valid_processing_attempt_even_with_grace_zero`: 보호한 덕에 뒤이은 완료가 done+파일 있음), 임대 만료 시도는 지워지며 늦은 완료는 `lease_lost`(`…deletes_a_dead_attempt_and_the_late_complete_is_rejected`).
- 이미 done 으로 참조된 결과는 보호(`pm_live_outputs` 1차 필터 + 검문). 만료된 done 은 검문이 `expired` 로 닫고 `dead` 로 본다.

## 만료된 done 을 duplicate 로 재사용하지 않음
- `pm_request` 는 같은 요청 키의 `expires_at < now()` done 을 먼저 **명시적으로 `expired`** 로 닫고, 그다음에 중복을 찾는다 → 같은 승인 상태에서 **새 잡이 발주**된다(`duplicate:false`, queued). 직후 `pm_get` 은 옛 잡을 expired 로, 새 요청은 새 잡을 duplicate 로 돌려준다(`test_expired_done_is_not_reused_as_a_duplicate_and_a_fresh_order_is_made`). `pm_live_outputs` 에서도 만료된 done 은 빠진다. (옛 결과 파일은 다음 정리에서 지워진다.)

## 미검증 (남는 경계)
- **진짜 동시 PostgreSQL 트랜잭션**: PGlite 는 연결이 하나라 `FOR UPDATE` 직렬화가 실제로 두 연결 사이에서 동작하는지 재현하지 못했다. 위 순서는 HTTP 응답/요청의 *도착 순서*와 SQL 상태를 바꿔 만든 순차 인터리빙이다. `clock_timestamp()`/잠금 의미는 SQL 을 읽어서만 확인했다.
- 운영 PostgREST 의 504 동작·타임아웃, 운영 저장소, 실제 심볼릭 링크 파일(이 계정 권한 없음 — 논리 대역 시험만).
- 이번에는 실제 Next·브라우저·Edge TTS·렌더를 다시 돌리지 않았다(해당 경로 변경 없음, 이전 회차 증거 참조).

## smoke 원본 (이번 3건 수정 후, 한 번만 실행)
`outputs/paper-motion-fixture/smoke-logs/smoke-2026-11-30-race-fix.log` — 마지막 줄 **`SMOKE FAIL 5/6 (실패: pytest)`**, `1 failed, 4153 passed, 5 skipped in 738.38s`. 실패 1건은 같은 **기존 간헐 테스트** `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…`(자체 `tmp_path` 의 `drinks_apify_fresh` 잔재, 이번 변경과 무관). 논문 모션 시험은 모두 통과(파일 단독 27 passed·1 skipped, 연관 파일 63 passed)했고, 웹 node·주류 e2e 32·tsc·lint 단계도 통과. 직전 회차 `smoke-2026-11-30-residual-fix-2.log` 는 같은 간헐 테스트가 통과해 `SMOKE OK 6/6`(4147 passed)이었다 — 두 회차의 차이는 이 간헐 테스트뿐이다. smoke 는 비용 때문에 다시 돌리지 않았다.


---

# Codex 프로브(task_273b0c57a69c) 1건 — poll_once 가 live 504 를 일반 실패로 처리 — 2026-11-30

Fable·운영·배포·커밋·유료 없음. 브라우저 전 과정·새 렌더는 하지 않았다(렌더는 기존 로컬 MP4 대역).

## 증상(RED)과 수정
- 증상: `worker.poll_once` 가 `finish_upload` 의 `RpcUncertain`(같은 시도가 아직 live 이거나 상태 조회마저 불확실)을 **일반 예외**로 잡아 즉시 `pm_fail` 을 불렀다. 시도 한도 1회 잡은 504 한 번에 `failed` 가 되고, 보류돼 있던 같은 `pm_complete` 는 `lease_lost` 로 거절돼 "지연 완료" 계약이 실제 엔트리에서 깨졌다.
- 수정(`engine/paper_motion/worker.py`): `CompletionUncertain(RpcUncertain)` 을 새로 두고 `finish_upload` 가 live·unknown 일 때 이것을 던진다. `poll_once` 는 이를 **작업 실패와 분리**해 `pm_fail` 도 삭제도 done 표시도 없이 결과 `{"status": "completion_uncertain"}` 만 남긴다(`main` 종료 코드 0). 작업 자체의 실패(`JobFailure`: TTS·QA·렌더 등)와 완료가 아닌 다른 RPC 오류(일반 `RpcUncertain`·`PmError`)는 **기존대로** 처리한다(`test_other_failures_in_poll_once_keep_the_old_handling`).
- 명시 상태·이후 동작: 불명 직후 잡은 `processing`(임대 유효, `error` 없음, 파일 보존). 지연된 같은 `pm_complete` 가 도착하면 done. 도착하지 않고 임대가 만료되면 `pm_claim` 이 재큐(시도 횟수 남음) 또는 `failed`/`lease_expired`(소진)로 닫고, 정리기는 `pm_file_verdict` 가 `dead` 를 보장한 뒤에만 그 시도 파일을 지운다. 늦은 `pm_complete` 는 `lease_lost`.

## RED → GREEN (실제 `poll_once` + 루프백 HTTP `hold_504` Proxy + PGlite, 렌더만 기존 MP4 대역)
시험(`tests/test_paper_motion_residual_fixes.py`): `test_poll_once_keeps_a_live_attempt_alive_after_an_uncertain_complete`(세 시나리오를 한 시험에 담아 환경이 없을 때 skip 은 최대 1건) + `test_other_failures_in_poll_once_keep_the_old_handling`.
- RED(수정 전): poll 결과 `failed`(`RpcUncertain: pm_complete HTTP 504`), 두 번째는 `CompletionUncertain` 없음 — `outputs/paper-motion-local/poll-uncertain-RED.txt`(2 failed).
- GREEN: 해당 2건 통과, 파일 전체 **29 passed, 1 skipped**(skip = 실제 심볼릭 링크 생성 불가) — `outputs/paper-motion-local/poll-uncertain-GREEN.txt`. 기존 시험은 그대로 통과(연관 파일 포함 회귀는 아래 smoke).
- 시나리오: (A) 한도 1회 잡 + live 504 → processing·파일 남음·`pm_fail` 호출 없음 → 같은 `pm_complete` 지연 전달(200) → done + 파일. (B) 지연 완료 없이 임대 만료 → 다음 poll 에서 `failed`/`lease_expired`·파일 정리(dead)·늦은 완료 400 `lease_lost`·done 아님. (C) 서버가 이미 커밋한 504 → 재조회 committed → poll 결과 `done`·파일 보존.
- 재현 명령(루트, Python 3.11, `PYTHONUTF8=1`): `python -m pytest -q tests/test_paper_motion_residual_fixes.py -k "poll_once or other_failures"`. 렌더 대역은 `outputs/paper-motion-fixture/fresh-20261130/final-depth.mp4`·`vendor/gsap.min.js` 가 있어야 하며 없으면 그 시험 1건만 skip 된다.

## 미검증
- 진짜 동시 PostgreSQL 두 연결 잠금(로컬 PostgreSQL 서버·WSL 없음), 운영 PostgREST/스토리지의 504·타임아웃.
- 이번 변경에서는 실제 Next·브라우저·Edge TTS·새 렌더를 다시 돌리지 않았다(변경 경로: 워커의 예외 분기뿐).

## smoke 원본 (이 수정 후, 한 번만 실행)
`outputs/paper-motion-fixture/smoke-logs/smoke-2026-11-30-poll-uncertain-fix.log` — 마지막 줄 **`SMOKE FAIL 5/6 (실패: pytest)`**, `1 failed, 4155 passed, 5 skipped in 627.13s`. 실패 1건은 같은 **기존 간헐 테스트** `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…`(자체 `tmp_path` 의 `drinks_apify_fresh` 잔재, 이번 변경과 무관). 논문 모션 시험은 모두 통과했고 웹 node·주류 e2e 32·tsc·lint 단계도 통과. 직전 보관본: `smoke-2026-11-30-race-fix.log`(같은 간헐 1건, 5/6), `smoke-2026-11-30-residual-fix-2.log`(`SMOKE OK 6/6`).
