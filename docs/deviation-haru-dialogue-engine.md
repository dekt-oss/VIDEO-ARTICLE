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

## 알려진 한계
- 승인 화면에서 대사를 고치는 편집기가 없다 — `narration_ko` 는 대사를 합친 보기용이고, 렌더는 `lines` 를 쓴다.
- 장면 템플릿은 모션 템플릿을 어둡게 바꿔 0.66 배로 줄여 쓴다(손작업 R4 의 전용 막대보다 작다).
