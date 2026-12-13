# deviation: 하나 박사 대화형(`haru`) 엔진 — 두 공장 공용 (2026-12-07)

## 무엇
- 새 영상 버전 `haru`: 하나 박사(host)·궁금이(guest) 대화 + 장면 배경 그림 + 2.5D 층 분리.
  정답 샘플은 손작업 R4(`assets/templates/haru-shorts/tools/episodes/report_hana_vlcc.py`, 운영자 확인 2026-12-07),
  엔진 픽스처는 `tests/fixtures/haru_r4.json`.
- 계획 근거: `docs/plans/2026-12-05-template-engine-dialogue-default.md`(운영자 결정: 대화형이 기본),
  `docs/plans/2026-12-06-핸드오프-하루대화형-스타일-엔진반영.md`, 층 분리 시범 `docs/벤치마크_aitrend_클로드만화쇼츠_2026-12-06.md` §7·§8.

## 명세와 다른 점
1. **모션 라인에 돈 드는 그림이 다시 붙는다.** `motion` 은 그림 0원이었다. `haru` 는 편당 배경 3~5장
   (`SCENE_BG_IMAGE_MODEL`, 장당 PRICING 단가) + 층 분리 장면마다 배경판 1장. 상한은 config
   `HARU_MAX_BACKGROUNDS`(5)·`HARU_MAX_LAYERED`(3) → 최대 8장. 지시서 `cost_plan` 에 적혀 ⑤ 확인 모달이 보여준다.
   그림은 에셋 캐시(`scene_bg`/`scene_plate`, 배경 번호를 cut_no 자리에)로 재사용하고 산 것만 원장에 1행씩.
   **한 번 실패하면 그 편은 더 사지 않는다**(남은 배경은 단색). 캐시 조회 실패는 사지 않고 잡 실패.
2. **논문 라인 지시서 생성이 엣지를 거치지 않는다.** 엣지 `generate-directive` 는 `haru` 를 모른다.
   `/api/directive-generate` 는 `haru` 를 큐(`directive_requests`)에만 넣고 `draft.yml` 을 깨운다
   (파이썬 `engine.directive.poll_once`). `VIDEO_VERSIONS`(엣지 미러)에는 넣지 않았다.
3. **한국어만.** 승인 라우트가 영어 잡을 만들지 않는다. "다른 언어 추가"로 영어를 걸면 엔진이 잡을 실패시킨다.
4. **사실 검문은 줄 단위.** 줄마다 근거 키(source_facts)에 없는 숫자가 든 **문장을 지운다**(모션 나레이션과 같은 함수).
   화면 칸·제목·표지 문구는 모션과 같은 검문. 면책 문구는 코드 고정(`HARU_DISCLAIMER`, 라인별).

## 기본값
- **2026-12-07 운영자 결정 "둘 다 기본값으로"** — 유료 시험 렌더 없이 바로 전환했다(손작업 R4·0원 엔진 렌더 확인으로 갈음).
  리포트·논문 발주 목록 맨 앞이 `haru` 다(`web/lib/versions.ts`), 엔진 `config.REPORT_DEFAULT_VERSION="haru"`.
  모션(리포트)·3D 그래픽(논문)은 체크하면 그대로 발주된다. 논문 엔진의 `config.DEFAULT_VERSION` 은 그림 버전 안내문 폴백 키라 그대로 둔다.
- 되돌리기: 두 배열에서 `haru` 줄을 원래 자리(뒤)로 옮기고 `REPORT_DEFAULT_VERSION` 을 `motion` 으로.

- **배경 사진은 정지가 기본**(2026-12-13 운영자, `config.HARU_BG_MOTION_ENABLED=False`): 2.5D 층·확대가 "안 하는 거보다 못하다"는 평가.
  꺼져 있으면 층을 기획(프롬프트)·구매(배경판)·조립하지 않는다 → 편당 그림 최대 5장. 되돌리려면 `True`.

## 알려진 한계
- 승인 화면은 대사를 화자 이름과 함께 **읽기 전용**으로만 보여준다 — 고치려면 지시서를 다시 만든다(렌더는 `lines` 를 쓴다).
- 장면 템플릿은 모션 템플릿을 어둡게 바꿔 0.66 배로 줄여 쓴다(손작업 R4 의 전용 막대보다 작다).

## 2026-12-08 D1~D3 고유 기능 이식 (정본은 이 엔진, 운영자 결정)
- **표지 그래프 카드:** `header.cover.chart.series[{label, fact_id}]` → `schema._cover_chart` 한 곳에서 검증
  (원문 대조 `validation.chart_value_in_source_quote` 가 참인 같은 그래프의 값만, metric 이 비지 않고 metric·scope·비교 기준이 같아야, label=period, 연도 필수, 음수 불가).
  하나라도 아니면 카드만 빠지고 `haru_cover_chart_dropped:*` 경고(리포트 라인은 그래프가 아예 없어도 경고).
- **직관 단위 변환은 하지 않는다**(정본 "12.6만 달러"와 다름): 값 라벨은 Fact Sheet 의 값·단위에 천 단위 쉼표만
  넣는다("125,900달러"), 축 라벨은 period 그대로("3Q26"). 배수(×N)는 오르는 양수 막대 2개일 때만 코드가 계산(소수 1자리 반올림).
- **음수 시계열은 명시적 예외**(2026-12-08): 값에 음수가 있으면 검증됐어도 카드를 빼고 경고한다 — 12-06 정본 표지 카드는 양수 상승 막대 2개 디자인이다.
- **표지 그래프 카드는 꺼 둠**(2026-12-08 운영자, `config.HARU_COVER_CHART_ENABLED=False`): Opus 독립 검사가 남은 오검증 구멍 3건을 찾았다 — 막대 순서를 확인하지 않아 감소가 '×N 증가'로 나감, 인용 속 지표를 확인하지 않아 다른 지표 사이 배수, '대비 N 증가'·'컨센서스' 같은 변화량·예상치가 수준값으로 통과(+ '적자 5조' 낱말 음수). 고친 뒤 실제 리포트로 확인하고 켠다. 꺼져 있으면 표지는 제목·태그·스티커만이고 경고는 남기지 않는다.
- 배수의 "채널 계산" 설명란 표시는 아직 없다(사람이 설명란에 적는다).
- **섬네일:** 렌더 잡이 첫 프레임 PNG 를 mp4 옆에 올리고 `qa.thumbnail_url` 에 남긴다(실패는 경고).
- 옮기지 않은 것: d3 조립 경로(build.py haru 분기·haru_cast·0.5초 표지·머리 제목 카드). 새 템플릿
  (`diverging_bar`·`coin_grid`·`follow_end`)은 후속.

