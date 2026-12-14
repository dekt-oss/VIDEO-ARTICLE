# CLAUDE.md 세부 규칙 (현행)

> 2026-12-14 에 `CLAUDE.md` 를 줄이면서 긴 절을 **원문 그대로** 옮겼다. 해당 부분을 고칠 때 읽는다.
> `CLAUDE.md` 와 다르면 **`CLAUDE.md` 가 이긴다**. "→ 상세 §…" 는 옛 이력 문서 `docs/CLAUDE_상세기록.md` 의 절이다.

## 범위
- **포함:** 선별(P0) · 대본/영상 지시서(P1) · 렌더 · 음성(TTS) · 클라우드 일일 실행, 그리고 아래 **승인된 예외**.
- **제외:** 논문·리포트 라인의 유튜브 외 플랫폼 발행. **논문 → 인스타 릴스(하루지식하나)만** 열렸다(2026-12-02, `docs/deviation-youtube-upload.md` 끝 절).
  리포트 인스타는 **운영자가 편을 지목한 손 업로드만** 한다(같은 문서). TikTok 등 나머지는 제외. **범위 밖 작업은 하지 않는다.**
- **승인된 예외**(각각 근거 문서가 정본):
  - 초안 클라우드 생성(엣지 `generate-draft`) — `docs/deviation-cloud-draft.md`.
    **리포트 초안은 워커(`engine/report_draft.py`, `report-draft.yml`)가 정본이고 엣지는 폴백이다** —
    근거 게이트·논증 설계·원문 대조가 워커에만 있다. **[초안 생성]·[재검사] 버튼은 둘 다 `report_draft_requests` 큐에 적재**하고
    엣지를 직접 부르지 않는다. 수집·채점은 일일 크론이다 — 리포트 `report.yml`, 논문 `engine.yml`(`docs/deviation-scheduled-collect.md`). → 상세 §범위
  - 유튜브 업로드(버튼, 기본 비공개, 언어별 채널) — `docs/deviation-youtube-upload.md`.
    **영어 논문 라인은 일시 중지**(2026-11-24) — 영어 채널이 술째리고 쇼츠 채널이 됐다(주류 발행 계정, 공개 게시).
    — `docs/deviation-drinks-youtube-channel.md`
  - 유튜브 쇼츠 성과 수집(읽기 전용, `analytics` 매일 KST 07:00) — `docs/deviation-youtube-analytics.md`.
  - 표현방식: `comic`(만화식) · `webtoon`(장면 파생). **webtoon 은 9:16 실측(`sample-continuity` → `verify-aspect`)
    전에는 운영에 쓰지 않는다.** `RENDER_BUDGET_CAP_USD` 는 잡 단위라 여러 버전·언어 총액은 ⑤ 확인 모달만 본다.
    — `docs/수정명세서_웹툰버전_v1.md`
  - **폐기됨:** `editorial`(2026-07-28), **설명판형 `explainer`(2026-08-28)** — `docs/deviation-drop-explainer-webtoon.md`.
  - **모션그래픽 `motion`(리포트 전용, 2026-11-24 · 2026-12-03 부터 리포트 화면 버전(3D 는 숨김))** — HyperFrames 템플릿 렌더, 그림 API 0원. LLM 은 템플릿·칸만 고르고
    칸 숫자는 Fact Sheet 단위째 검문(`engine/motion/`). 실렌더 확인: `python -m scripts.motion_preview tests/fixtures/motion_usedcar.json`. — `docs/deviation-motion-graphics.md`
  - **하나 박사 대화형 `haru`(두 공장 공용, 2026-12-07)** — 대화 + 장면 배경 그림(편당 최대 5장, 실패 1회면 더 안 삼). **배경 사진은 정지가 기본**(2026-12-13, `HARU_BG_MOTION_ENABLED`).
    0원 확인: `python -m scripts.haru_preview tests/fixtures/haru_r4.json --audio-dir … --bg-dir …`. — `docs/deviation-haru-dialogue-engine.md`
  - **음성은 라인별 제미나이 묶음**(2026-12-02) — 술째리고 Alnilam, 하루 대화형 하나 박사 Laomedeia·상대역 Puck, 리포트 단독 하나 박사, 논문 단독 Puck(남).
    정본 `config.GEMINI_TTS_PRESETS`(12-03 듣기 확인 통과, 2026-12-05 부터 제미나이 전용 — Edge 폐지, `edge` 설정은 오류, 음성 실패는 잡 실패). — `docs/deviation-line-voice-presets.md`
  - 대시보드 작업 콘솔: ④⑤⑥ 이 **한 화면**(`web/components/WorkspaceClient.tsx`, 두 공장 공용).
    **돈이 나가거나 외부로 발행되는 라우트는 운영자 키 게이트**(`web/lib/apiGuard.ts`)를 거친다.
    **로그인은 없다**(0007 결정 유지). 큐 테이블은 anon 쓰기가 막혀 있어 Next 라우트가 service key 로 쓴다(`web/lib/supabase/admin.ts`).
    배포 순서는 `OPERATOR_KEY`·`SUPABASE_SERVICE_KEY` 설정 → 0031 적용(거꾸로 하면 RLS 거부).
    — `docs/deviation-cost-surface-guard.md` → 상세 §범위

## 지금 진행 중인 것 — 실사형(`photo`) 등급제
- 남은 단계는 **`docs/로드맵_실사형엔진_완성까지.md`**(지시서 승인 → G2 → G4 → **G3 품질 판정**).
  **G3 전에는 "돌아간다"고만 말하고 "품질이 됐다"고 하지 않는다.**
- 기획·명세: `docs/기획서_시퀀스등급제_v2.md`·`docs/작업명세서_시퀀스등급제_v2.md`. 시퀀스 등급제는 **photo 에만** 붙는다.
- 진입점: `python -m scripts.regen_from_draft <paper_id>` → 지시서 → `engine.render`.
- **편 전체를 사기 전에 시퀀스 하나만 본다:** `python -m scripts.preview_sequence <directive_id>`
  (계획·비용 먼저, `--yes` 로 실행). 화면만 바뀌는 작업은 **`--reuse <지난 preview 폴더>` 로 0원 검증**한다.
  최종본에 그대로 쓸 그림은 **`--keep`**(안 붙이면 돌릴 때마다 다시 산다). `--keep` 은 `--free`·`--reuse` 와 같이 못 쓴다.
  새 프롬프트가 그리는 **그림 자체**를 볼 때만 비용을 말하고 승인을 받는다. → 상세 §photo
- **화풍은 2026-09-08 확정 — 임의로 바꾸지 않는다.** 정본은 `config.VISUAL_ROLE_STYLE` / `VISUAL_ROLE_NEGATIVE` /
  `PHOTO_GLOBAL_STYLE`, `tests/test_photo_style_is_locked.py` 가 고정한다(깨지면 "의도한 변경이냐"는 질문).
  바꾼다면 실측 렌더로 판정하고 핸드오프에 기록을 남긴다. 화풍 문자열을 바꾸면 **`PROMPT_CONTRACT_VERSION` 을 반드시 올린다**(안 올리면 캐시가 옛 그림을 준다).
  화풍이 정해지는 자리는 넷(역할별 접미사 · `visual_prompt` · `world` · `global_style`)이다. → 상세 §화풍
- 실사형 프롬프트는 **`engine/photo_prompt.py` 한 자리**(두 공장 공용). 영상/스틸·scene_kind 는 코드가 정한다
  (`photo_contract.assign_motion_sources`). 리포트의 "원리"는 `financial_reasoning` 단계이고, 단계 종류(과정/숫자/리스크)를
  코드가 가른다(`report_reasoning.step_kind`). 화면 구성 계약(`directive.STAGING_CONTRACT`)과 Jev 경고는 **경고·fail-open** 이다 —
  Jev 로 **차단을 새로 만들지 않고, 채점(취향)에는 쓰지 않는다**. 근거 판정 경고는 리포트 라인에만, 주입·확신 과장·교차 모순은 그림자 전용.
  경고 분류(`engine/warning_triage.py`)에서 새 코드는 숨기지 않고 action 으로 본다. 프롬프트 원문을 grep 하는 테스트는 `photo_prompt.py` 도 같이 읽는다.
  → 상세 §리포트 원리 · §Jev · §규칙통합 · §화면구성
- ⚠️ **영상엔진품질 v3 문서(`docs/phase0-영상엔진품질_v3.md`, 작업지시서 v3)는 폐기된 설명판형 기준이다 — 그 순서를 따라가지 않는다.**
  살아 있는 것은 보드 렌더 경로(옛 지시서 재생용)·Q1 정지 화면·Q4 출처 노출시간뿐. → 상세 §v3

## 개발 명령어
> SessionStart 훅이 `web/`·`engine/` 의존성을 자동 설치한다.

```bash
# 엔진
python3 -m pip install -r engine/requirements.txt
python -m engine.collect                 # 수집 (최초 실행은 90일 소급)
python -m engine.collect backfill        # 플래그십 초기 백필 1회
python -m engine.diagnose <doi>          # 누락 DOI 원인 진단
python -m engine.score                   # 채점 + daily_batch (대상 = 미채점 ∩ 최근 BATCH_MAX_AGE_DAYS 일)
python -m engine.score --retry-failed    # 옛 '채점 실패' 0점 행 재채점 (비용 발생)
python -m scripts.score_axis_audit       # 채점이 사람 판정을 맞히나 — 읽기 전용·0원
python -m engine.translate               # title_ko 백필 (멱등)
python -m engine.paper_source <paper_id> # 낙점 논문 원문 확보 (낙점 이후에만)
python -m engine.draft                   # 초안 큐 폴링
pytest                                   # 순수 로직 테스트

# 대시보드
cd web && npm install && npm run dev
npm run lint && npm run build

# Supabase
supabase db push
supabase functions deploy generate-draft

# 유튜브
python -m engine.analytics               # 쇼츠 성과 스냅샷 (조회 스코프 토큰 필요)
python -m engine.perf_report             # 일간/주간/월간 분석 리포트
python -m engine.publish                 # 업로드 큐 폴링 (publish.yml 이 자동 실행)
python -m scripts.verify_image_aspect    # 웹툰 9:16 실측 (라이브 GEMINI_API_KEY 필요)
```
분석용 조회 스코프 토큰은 업로드 토큰과 분리한다. 업로드·분석 OAuth 설정은 `docs/deviation-youtube-upload.md`·`docs/deviation-youtube-analytics.md`.

## 환경변수 (`.env.example`, 값은 커밋 금지)
- 엔진: `OPENALEX_MAILTO`(이메일, API 키 아님) · `ANTHROPIC_API_KEY` · `REDDIT_CLIENT_ID/SECRET` · `SUPABASE_URL` ·
  `SUPABASE_ANON_KEY`(공개 가능) · `SUPABASE_SERVICE_KEY`(서버 전용) · `TIMEZONE=Asia/Seoul` · `COLLECT_WINDOW_DAYS`
- 대시보드(Vercel) 서버 전용 — `NEXT_PUBLIC_` 금지:
  - `OPERATOR_KEY` — `/unlock` 운영자 키. **미설정이면 전부 막힌다**(fail-closed).
  - `EDGE_INVOKE_SECRET` — 엣지 호출 공유 비밀(Vercel 과 `supabase secrets` 에 같은 값). 없으면 엣지 403.
  - `SUPABASE_SERVICE_KEY` — 큐 테이블 쓰기용. **0031 적용 전에** 설정.
  - `GITHUB_DISPATCH_TOKEN` — 버튼이 워커를 즉시 깨운다. **사실상 필수**(없으면 하루 3번 크론 KST 09/15/21 까지 대기).
  → 상세 §환경변수
