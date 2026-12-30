# CLAUDE.md — video-article (논문·증권 리포트 → 숏폼 대본·영상 파이프라인)

<!-- harness:begin — claude-config 에서 자동 배달. 이 블록과 .claude/shared/ 는 손으로 고치지 말 것 -->
공통 규칙(모든 프로젝트): @.claude/shared/HARNESS.md
<!-- harness:end -->

> 이 파일은 **항상 지킬 규칙과 문서 지도**만 둔다(공통 하네스 §7). 결정 경위·실측 수치·사고 기록은
> **`docs/CLAUDE_상세기록.md`** 에 원문 그대로 있다 — 아래 각 항목의 "→ 상세 §…" 가 그 문서의 절이다.
> `docs/작업계획서.md` 는 초기 구축 계획(2026-06)이라 필요할 때만 연다.

## 한 줄 요약
매일 신선 논문·증권 리포트를 수집·LLM 채점해 **상위 후보를 대시보드에 차리고**, 사람이 1편 낙점하면
**Fact Sheet 기반으로 환각 없이 숏폼 대본 → 영상 지시서 → 렌더 → 유튜브 업로드**까지 잇는다.
공장은 둘이다: **논문 라인**과 **리포트 라인**(ARIA 포털 리포트).

## 범위
- **포함:** 선별(P0) · 대본/영상 지시서(P1) · 렌더 · 음성(TTS) · 클라우드 일일 실행, 그리고 아래 **승인된 예외**.
- **제외:** 논문·리포트 라인의 유튜브 외 플랫폼 발행. 열린 것은 **논문 → 인스타 릴스(하루지식하나)** 와 **운영자가 편을 지목한 리포트 인스타 손 업로드**뿐이다
  (`docs/deviation-youtube-upload.md` 끝 절). **범위 밖 작업은 하지 않는다.**
- **승인된 예외**(각 근거 문서가 정본, 세부는 `docs/CLAUDE_상세규칙.md` §범위):
  - **리포트 초안은 워커(`engine/report_draft.py`)가 정본이고 엣지는 폴백이다.** [초안 생성]·[재검사] 버튼은 둘 다 `report_draft_requests` 큐에 적재하고
    엣지를 직접 부르지 않는다(예외: 기본 꺼짐인 `REPORT_DRAFT_EDGE_FALLBACK=true` 는 [초안 생성]만 엣지로 보내며 근거 게이트를 건너뛴다). 수집·채점은 일일 크론(`report.yml`·`engine.yml`). — `docs/deviation-cloud-draft.md`
  - 유튜브 업로드(버튼, 기본 비공개, 언어별 채널) — `docs/deviation-youtube-upload.md`. 성과 수집은 읽기 전용 — `docs/deviation-youtube-analytics.md`.
    **영어 논문 라인은 일시 중지**(영어 채널이 술째리고 채널이 됐다) — `docs/deviation-drinks-youtube-channel.md`
  - `RENDER_BUDGET_CAP_USD` 는 잡 단위라 여러 버전·언어 총액은 ⑤ 확인 모달만 본다.
  - **폐기됨:** `editorial` · 설명판형 `explainer` · 웹툰 `webtoon` — 되살리지 않는다(저장된 옛 지시서는 계속 열린다). `docs/deviation-drop-explainer-webtoon.md`
  - 모션그래픽 `motion`(리포트 전용): LLM 은 템플릿·칸만 고르고 숫자는 Fact Sheet 로 검문한다 — `docs/deviation-motion-graphics.md`
  - 하나 박사 대화형 `haru`(두 공장): 그림은 편당 최대 5장·실패 1회면 더 안 사고, 배경 사진은 정지가 기본 — `docs/deviation-haru-dialogue-engine.md`
  - 음성은 제미나이 전용(Edge 폐지, 실패는 잡 실패), 정본 `config.GEMINI_TTS_PRESETS` — `docs/deviation-line-voice-presets.md`
  - ④⑤⑥ 은 한 화면(`web/components/WorkspaceClient.tsx`, 두 공장 공용). **돈이 나가거나 외부로 발행되는 라우트는 운영자 키 게이트**(`web/lib/apiGuard.ts`)를 거친다.
    **로그인은 없다.** 큐 테이블은 anon 쓰기가 막혀 있어 Next 라우트가 service key 로 쓴다(`web/lib/supabase/admin.ts`).
    배포 순서는 `OPERATOR_KEY`·`SUPABASE_SERVICE_KEY` 설정 → 0031 적용. — `docs/deviation-cost-surface-guard.md`

## 운영자가 고정한 결정 (되돌리지 말 것)
- **발주 화면의 체크 순서**는 ① 지시서가 이미 있는 버전 ② 마지막 선택 ③ 기본값 하나다(`web/lib/work/versionSelection.ts`).
  기본값을 전 버전으로 되돌리지 않는다(손대지 않고 누르면 여러 버전이 통째로 발주·렌더돼 돈이 나간다).
  기본값은 두 공장 모두 하나 박사 대화형 `haru`(2026-12-07, 정본 `web/lib/versions.ts`). 만화식은 쉬는 중이니 되돌리지 않는다.
- **홈 기본 배치일은 "가장 오래된 미확인"** 이다(최신 아님). 홈 [다음 작업] 카드는 렌더 큐 작업을 띄우지 않는다(`HOME_SKIP`).
  → `docs/deviation-home-triage-flow.md`
- **수치·출처 카드(`EVIDENCE_OVERLAY_ENABLED`)와 색 범례(`OVERLAY_LEGEND_ENABLED`)는 꺼진 채 둔다**(운영자 지시 2026-09-08 · 09-24).
  주석 레이어(낱말 카드·화살표·전후 캡션)만 `MECHANISM_LABEL_OVERLAYS_ENABLED` 로 나간다.
- 리포트 화면의 페이지 번호는 Fact Sheet `source_page` 로 확인된 것만 낸다 — **지어낸 페이지 금지**.

## 영상 제작 요청이면 `shorts-video` 스킬부터
- 영상·쇼츠·릴스·대본·표지를 **만들거나 고쳐 달라는 말**(논문·리포트 PDF 를 주며 영상화하자는 말 포함)이면 다른 일보다 먼저 `shorts-video` 를 부른다.
  대본을 낼 때 **화풍 추천**(3D·카툰·낙서·대화형 등에서 1개 추천 + 대안)을 꼭 붙이고, 운영자 방향(`.claude/skills/shorts-video/references/운영자-방향.md`)을 지킨다.
- 대시보드 자동 엔진(`engine/`·`web/`)의 코드를 고치는 일에는 쓰지 않는다.

## 지금 진행 중인 것 — 실사형(`photo`) 등급제
세부(명세·진입점·프롬프트 계약·경고 분류)는 `docs/CLAUDE_상세규칙.md` §지금 진행 중인 것 — **photo 코드나 공통 Jev·경고 분류(`haru`·`motion` 도 쓴다)를 고치기 전에 읽는다.**
- 남은 단계는 `docs/로드맵_실사형엔진_완성까지.md`. **G3(품질 판정) 전에는 "돌아간다"고만 말하고 "품질이 됐다"고 하지 않는다.**
- **편 전체를 사기 전에 시퀀스 하나만 본다**(`python -m scripts.preview_sequence <directive_id>`). 화면만 바뀌면 `--reuse <지난 preview 폴더>` 로 0원 검증하고,
  최종본에 쓸 그림은 `--keep`(안 붙이면 다시 산다). 새 그림을 살 때만 비용을 말하고 승인을 받는다.
- **화풍은 확정 — 임의로 바꾸지 않는다**(`tests/test_photo_style_is_locked.py`). 화풍 문자열을 바꾸면 **`PROMPT_CONTRACT_VERSION` 을 반드시 올리고**, 실측 렌더로 판정해 핸드오프에 기록한다.
- 실사형 프롬프트는 **`engine/photo_prompt.py` 한 자리**(두 공장 공용). 화면 구성 계약과 Jev 는 **경고·fail-open** 이다 — Jev 로 차단을 새로 만들지 않고 채점에 쓰지 않는다.
- ⚠️ 영상엔진품질 v3 문서는 폐기된 설명판형 기준이다 — 그 순서를 따라가지 않는다.

## 작업 진행 규칙
1. **사용자가 요청한 일이 먼저다.** `docs/작업계획서.md` 의 체크박스는 실제 상태와 다르니 거기서 다음 할 일을 고르지 않는다.
2. **비용·외부 게시·DB 구조·되돌리기 어려운 결정**만 먼저 운영자에게 확인한다. 나머지는 합리적으로 정하고 PR 에 적는다.
   **차용 공개 스킬(scriptwriting·Screenwriter 류)은 라이선스·품질을 직접 검증한 뒤에만** 쓴다.
3. 작은 단위로 자주 커밋하고, 세션이 지정한 브랜치(없으면 새 브랜치)에 푸시해 **draft PR** 을 유지한다. 합격기준 자가 점검을 PR 에 적는다.
4. 명세와 충돌하는 구현 결정은 임의로 진행하지 말고 `docs/deviation-*.md` 를 남긴다.
5. 끝낼 때는 **`verify-before-done` 스킬**의 검증 게이트를 먼저 통과하고, 보고는 공통 하네스 §8 형식.

## 아키텍처
```
engine/     Python 엔진: 수집 → 1차 필터 → 채점 → Fact Sheet/대본/자기검증 → 지시서 → 렌더 → 발행
  config    가중치·윈도우·정규화식 등 모든 튜닝 상수
web/        Next.js(App Router) 대시보드. Vercel 배포
supabase/   SQL 마이그레이션 + RLS 정책, Edge Function
docs/       명세·계획·리뷰·deviation 기록
```
엔진·워커가 Supabase 에 쓰고, 대시보드는 클라우드 데이터를 읽는다.

**기술 스택:** 엔진 Python · 대시보드 Next.js + Vercel · DB Supabase.
LLM 모델 ID: 텍스트 LLM 전부(채점·Fact Sheet·대본·자기검증·지시서, 논문·리포트 공통) 기본값 `claude-haiku-5-5`
(2026-11-26 운영자 결정, 정본 `config.MODEL_TEXT_DEFAULT`). 그림·영상 판정과 Gemini 전용 기능(웹 검색·영상 분석)은 Gemini,
주류 라인(`DRINKS_*_MODEL`)은 따로 정한다. 출력 상한은 config 상수로만(하드코딩 4096 으로 리포트 초안이 전부 실패한 사고 2026-12-02).
모델·파라미터가 헷갈리면 추측하지 말고 `claude-api` 스킬을 본다.

## 코딩 규약
- **튜닝 상수는 전부 `engine/config.py`**. 코드에 매직넘버 금지.
- **LLM 출력은 JSON only.** 파싱 실패 시 1회 재시도, 그래도 실패면 0점 처리 + 로그. 5xx·타임아웃은 지수 백오프.
  **사고(429·타임아웃)로 실패한 채점은 행을 만들지 않는다** — 다음 실행이 다시 집는다(`score.TransientScoringError`).
- **환각 방지:** 대본 입력은 **Fact Sheet 만**. 프롬프트에 "Fact Sheet 에 없는 내용 추가 금지"를 명시하고, 각 씬은 `source_facts` 로 근거를 남긴다.
  **예외: 리포트 라인**은 원문 전문도 함께 받되(`DRAFT_INCLUDE_FULLTEXT`) 전문은 맥락용이고
  **화면에 나가는 수치·주장은 Fact Sheet 에 있는 것만**. → `docs/deviation-draft-fulltext-injection.md`
- **조회 상한(조용한 잘림) 주의:** Supabase `select()` 는 1,000행에서 조용히 잘리고 `.in()` 은 id 수백 개에서 죽는다.
  **웹은 `selectIn`/`selectAll`(`web/lib/supabase/chunked.ts`), 엔진은 `db.select_all` — 조건 없는 `.select()` 금지.**
  → 상세 §조회 계층
- **파이썬↔엣지 트윈은 같이 고친다**(지시서 프롬프트 · 논문 초안 한국어 검수). `tests/test_prompt_sync.py`·`tests/test_polish_twin_parity.py` 가 감시한다.
  리포트 초안 엣지(`generate-report-draft`, 폴백)에는 한국어 검수 축이 원래 없다 — 트윈 규칙을 이유로 새로 넣지 않는다.
- 대본 한국어 검수는 자기검증과 같은 호출에 얹혀 있고(추가 비용 0), 사실이 바뀌는 교정은 코드가 버린다. 리포트 **재검사**에서는 다듬지 않는다.
- **멱등 수집:** `papers.external_id` unique + upsert.
- **시크릿:** `SUPABASE_SERVICE_KEY`·`ANTHROPIC_API_KEY` 등은 서버·엔진 전용. `NEXT_PUBLIC_` 로 노출 금지.
- **레이트리밋:** arXiv 요청 간 3초 + User-Agent 연락처, OpenAlex 는 `mailto` polite pool.
- **타임존:** 날짜 계산은 config `TIMEZONE`(Asia/Seoul) 기준.

## 개발 명령어
> SessionStart 훅이 `web/`·`engine/` 의존성을 자동 설치한다. 전체 목록은 `docs/CLAUDE_상세규칙.md` §개발 명령어.

```bash
pytest                                   # 순수 로직 테스트
python -m engine.collect                 # 수집
python -m engine.score                   # 채점 + daily_batch (--retry-failed 는 비용 발생)
python -m engine.draft                   # 초안 큐 폴링
cd web && npm run lint && npm run build  # 대시보드 검사 (개발 서버는 npm run dev)
```

## 환경변수 (`.env.example`, 값은 커밋 금지)
대시보드(Vercel) 서버 전용 — `NEXT_PUBLIC_` 금지. 전체 설명은 `docs/CLAUDE_상세규칙.md` §환경변수.
- `OPERATOR_KEY` — 운영자 키. **미설정이면 전부 막힌다**(fail-closed).
- `EDGE_INVOKE_SECRET` — Vercel 과 `supabase secrets` 에 같은 값. 없으면 엣지 403.
- `SUPABASE_SERVICE_KEY` — 큐 테이블 쓰기용. **0031 적용 전에** 설정.
- `GITHUB_DISPATCH_TOKEN` — **사실상 필수**(없으면 버튼을 눌러도 하루 3번 크론까지 대기).

## 완료의 정의 · 합격기준
- **작업 DoD:** 합격기준 자가 점검 + 커밋/PR 반영.
- **P0 합격:** 상위 10편 중 낙점 가능 ≥3편인 날이 **7일 중 5일 이상**. 미달 시 config 로 조정.
- **P1 합격:** 낙점부터 승인까지 **사람 작업 ≤30분/편**, 발행 가능 초안의 **사실오류 0건**(자기검증 빨간 깃발이 오류를 실제로 잡는지 포함).
