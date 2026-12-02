// 승인 차단 사유 코드 → 운영자가 읽는 말.
//
// ★ 차단 사유는 전부 **코드가 데이터로 확정한 것**이다(결정 D-E4). LLM 판단(범위확대·인과과장 등)은
//   경고로만 뜨고 승인을 막지 않는다.
// ★ 사유 코드의 정본은 engine/directive.directive_block_reasons + engine/content_mode.block_reasons 이고
//   web/lib/approvalGate.ts 가 그 미러다(tests/test_prompt_sync.py 가 어긋남을 잡는다).
//   여기 있는 것은 **표시 문자열**뿐 — 판정 로직이 아니다.
// 시퀀스 등급(engine/config.SEQUENCE_TIERS) → 운영자가 읽는 말.
//   ★ 판정은 engine/sequence_tier.effective_tier 가 한다. 여기는 표시 문자열뿐이다.
// 제작 준비도 만점. engine/config.PRODUCTION_SCORE_MAX 의 미러.
// ★ 종전에는 화면에 10 이 하드코딩돼 있었다 — 2026-09-04 에 mechanism 축이 붙어
//   만점이 12가 되면서 "10/10" 이 아니라 "12/10" 이 나갈 뻔했다.
//   tests/test_prompt_sync.py 가 파이썬 값과의 어긋남을 잡는다.
export const PRODUCTION_SCORE_MAX = 12;
// mechanism 축이 붙기 전(2026-09-04 이전)에 매겨진 행의 만점. 그 행들은 이 자로 읽는다.
export const PRODUCTION_LEGACY_SCORE_MAX = 10;

export const TIER_LABEL: Record<string, string> = {
  invest: "투자",      // 기전을 설명하는 컷 — 긴 클립 + 연출 계약 + 후보 선택
  standard: "표준",
  economy: "절약",
};

export const BLOCK_LABEL: Record<string, string> = {
  photo_hook_copied_example: "컷1 이 프롬프트의 예시 문장('피일까요?' 등)을 그대로 베낌 — 이 영상과 무관",
  over_max_duration: "80초 초과",
  source_depth_duration_exceeded: "확보한 원문 깊이에 비해 영상이 너무 김",
  series_split_required: "독립 핵심 주장 2개 — 시리즈로 분할",
  video_budget_exceeded: "영상 초수 예산 초과",
  video_cost_exceeded: "영상 금액 예산 초과",
  missing_required_claims: "필수 주장을 지불한 컷이 없음",
  primary_claim_not_covered: "핵심 주장을 지불한 컷이 없음",
  claim_evidence_not_run: "주장↔원문 대조가 돌지 않은 초안입니다(엣지 경로). 검증 통과가 아니라 미검증입니다",
  cut_claim_not_in_source: "이 컷이 지불하는 주장의 인용이 원문에 없음(지어낸 인용)",
  claim_quote_not_in_source: "주장의 인용문이 원문에 없음(지어낸 인용)",
  claim_without_quote: "원문이 있는데 주장에 인용을 안 붙임",
  // ── 실사형 화면 계약(engine/photo_contract.py BLOCK_REASONS 의 표시 문자열) ──
  photo_hook_missing: "상단 고정 부제(훅)가 비었음",
  photo_visual_role_missing: "역할(MECHANISM/REALITY) 선언이 없는 컷",
  photo_forbidden_screen_request: "이미지에 차트·라벨·숫자를 요구함(가짜 숫자 위험)",
  photo_number_without_overlay: "숫자를 말하는데 화면 카드(오버레이)가 없음",
  photo_cut_count_low: "목표 길이에 비해 컷이 너무 적음(슬라이드쇼가 된다)",
  photo_mechanism_missing: "3D 도해 컷이 하나도 없음",
  photo_mechanism_spec_missing: "도해 컷에 구조(무엇→무엇) 서술이 없음",
  photo_mechanism_decorative: "도해가 배경·장식에 그침",
  photo_mechanism_on_number: "도해 컷이 숫자·전망치 단계를 옮김(블록 막대그래프가 된다)",
  photo_mechanism_on_risk: "도해 컷이 리스크·규제 단계를 옮김(은유가 된다)",
  photo_component_unrecognizable: "도해 부품이 추상어라 정체불명이 됨(알아볼 물건으로)",
  photo_scene_not_answering: "실사 컷이 나레이션에 답하지 않는 주제 사진(행위로 다시)",
  photo_scene_dull: "밋밋하거나 정적인 화면 — 흥미·호감 낮음(주인공이 무언가를 하게)",
  photo_scene_unclear: "화면이 나레이션 이해를 돕지 않음",
  photo_motion_camera_only: "카메라만 움직이는 영상 컷(주인공의 행동으로)",
  photo_stages_fragmented: "stage 를 잘게 쪼개 화면이 뚝뚝 끊김(문장 2~4개를 한 stage 로)",
  photo_consecutive_same_view: "한 영상 안 여러 문장이 같은 구도(문장마다 카메라·변화)",
  photo_prompt_label_removed: "이미지 지시문의 라벨 구절을 코드가 지움",
  photo_number_as_objects: "수치를 물건 개수·높이로 그림(억지 비교 — 카드가 쓴다)",
  photo_cause_not_shown: "'~해서'의 원인이 화면에 없음(원인 장면을 앞에)",
  photo_hook_cut_too_long: "첫 컷 나레이션이 3초를 넘음(질문 한마디로 줄이기)",
  photo_keyword_without_gloss: "풀이 없는 영어 낱말 카드(용어+쉬운 풀이로 바꾸거나 지우기)",
  photo_world_multi_place: "세계 설정에 장소가 둘 — 그림이 칸으로 쪼개짐(시퀀스를 나누기)",
  photo_skeleton_shortfall: "컷 골격보다 컷이 적음(모델이 칸을 합쳤다)",
  photo_role_name_in_prompt: "프롬프트에 역할명(MECHANISM/REALITY)이 남아 그림에 글자로 박힘",
  photo_overlay_year_unverified: "화면 카드의 연도가 Fact Sheet 에 없음(지어낸 연도)",
  photo_reuse_without_state_change: "재사용 컷인데 화면에서 무엇이 변하는지 안 밝힘",
  photo_reuse_identical_render: "재사용 컷이 기준 컷과 사실상 같은 그림(진행 없는 반복)",
  // ── 시각 시퀀스 계약(engine/visual_sequence_contract.py BLOCK_REASONS) ──
  vseq_too_few_stages: "시퀀스인데 단계가 1개뿐(한 장면으로 끝나는 설명)",
  vseq_screen_world:
    "시퀀스의 \"세계\"가 화면·인터페이스·추상 공간임 — 세계가 화면이면 그 시퀀스의 모든 컷이 " +
    "UI 렌더가 됩니다. 실제로 가 볼 수 있는 곳이나 만질 수 있는 실물로 바꿔야 합니다",
  vseq_no_progression: "단계에 상태 변화가 없음(화면이 멈춰 있다)",
  vseq_dangling_continuity: "이어받을 단계를 가리켰는데 그 단계가 없음",
  vseq_missing_entity: "참조한 개체가 선언 목록에 없음",
  vseq_quantitative_visual: "정확한 수치를 화면 물체 개수로 표현하려 함(생성 모델은 개수를 못 지킨다)",
  vseq_spec_token_in_prompt: "카메라 각도·렌즈 규격이 프롬프트에 남음(화면에 글자로 그려진다)",
  vseq_state_lineage_mismatch: "앞 단계에 없던 개체 상태를 물려받았다고 적음(있지도 않던 것을 이어받을 수 없다)",
  vseq_state_entity_undeclared: "선언하지 않은 개체가 상태·변화에 등장(단계마다 다른 모습으로 그려진다)",
  vseq_no_actual_mutation: "진행하는 시퀀스인데 변화 선언이 없음(달라졌다는 말이 모델 자기보고뿐)",
  vseq_duplicate_stage_id:
    "같은 단계 이름(stage_id)이 둘 — 색인이 덮어써서 이어받기가 엉뚱한 화면을 가리킵니다",
  vseq_literal_without_source: "실제 관측 장면이라고 선언했는데 확보한 근거가 관측 방식을 말하지 않음",
  photo_text_request_conflict: "프롬프트가 글자를 그리라고 하면서 같은 문장에서 글자를 금지함(모순)",
  photo_quoted_label_in_prompt:
    "따옴표로 이름을 붙임 — 생성 모델이 그 이름을 글자로 그려 넣습니다(언어 공유가 깨짐)",
  photo_style_word_in_prompt:
    "장면 묘사가 화풍·렌즈 기법을 지시함 — 화풍은 코드가 정하는데 여기가 이깁니다",
  photo_mechanism_prompt_detached:
    "도해 구조(components)와 장면(visual_prompt)이 서로 딴 것을 말함 — 구조가 그림에 닿지 않습니다",
  photo_split_composition:
    "화면을 갈라 두 장면을 넣음 — 9:16 을 좌우로 나누면 둘 다 손톱만 해져 도해가 비교표가 됩니다. " +
    "비교는 컷과 컷 사이에서(같은 장면, 상태만 바꾸기)",
  cut_detail_not_in_source: "확보한 원문이 지불하지 않는 구체 절차·장비·경로를 화면에 그리려 함",
};

// 경고 사유 코드 → 운영자가 읽는 말.
//
// ★ 왜 따로 두는가: 경고는 **승인을 막지 않는다.** 차단과 같은 맵에 섞으면 화면에서
//   "막힌 것"과 "봐 두라는 것"이 구분되지 않는다.
// ★ 왜 이제야 생겼나(2026-09-04): mode_warnings 가 화면에 **코드 이름 그대로** 나가고
//   있었다(`photo_world_churn:3.38/분`). 감지는 하는데 운영자가 읽을 수 없으면
//   그 신호는 없는 것과 같다 — 이 저장소가 차단 쪽에서 이미 겪은 실패다.
// ★ 정본은 engine/photo_contract.WARNING_REASONS. 여기는 표시 문자열뿐이다.
export const WARNING_LABEL: Record<string, string> = {
  // ── 2026-09-28 경고 요약(WarningSummaryView)이 생기면서 라벨 없던 34개를 채웠다 — 요약 위 3개에
  //    `audit_number_not_in_source` 같은 코드가 그대로 떴다. 분류(근거 확인/고칠 것/…)는 엔진이 정한다.
  audit_number_not_in_source: "나레이션·카드의 수치가 Fact Sheet 에 없음(원문과 대조)",
  audit_hook_number_not_in_source: "훅의 수치가 Fact Sheet 에 없음(원문과 대조)",
  audit_claim_id_unknown: "컷이 원장에 없는 근거를 가리킴",
  audit_number_derived_from_source: "원장 수치의 차/합으로 계산한 값(맞는지 확인)",
  audit_number_restated_from_source: "원장 수치를 단위·표기만 바꿔 말함(확인)",
  directive_ungrounded: "최종 나레이션의 근거를 자기검증이 확인 못 함",
  directive_selfcheck_failed: "자기검증을 돌리지 못함(생성은 계속됨)",
  cut_relation_not_in_source: "컷이 말하는 관계·인과가 원문에 없음",
  hook_promise_unpaid: "훅이 약속한 것을 본문 컷이 지불하지 않음",
  bold_hook_on_weak_evidence: "근거가 약한데 단정형 훅",
  too_many_spoken_numbers: "소리 내 읽는 숫자가 너무 많음(대본 단계)",
  eq_v2_attribution_lost: "증권사 귀속이 시퀀스에서 사라짐",
  eq_v3_forecast_as_actual: "전망을 실적처럼 그림",
  paper_claim_unsupported:
    "나레이션이 논문 원문보다 세게 말함(가능성 → 단정, 일부 → 전체 등) — 판정 모델 경고, 원문과 대조해 보세요",
  report_claim_unsupported:
    "나레이션이 리포트 원문보다 세게 말함(가능성 → 단정, 일부 → 전체 등) — 판정 모델 경고, 원문과 대조해 보세요",
  equity_steps_off_screen: "논증 단계 일부가 화면에 안 나감",
  equity_steps_out_of_order: "논증 단계가 화면에서 순서가 뒤바뀜",
  vseq_cut_claim_mismatch: "단계에 든 컷인데 근거가 단계와 겹치지 않음",
  vseq_claim_unlinked: "단계가 근거를 가리키지 않음",
  vseq_invalid_return_snapshot: "되돌아간 세계의 상태가 원래 단계와 어긋남",
  vseq_static_repeat: "같은 세계·같은 상태·같은 연산이 반복됨",
  vseq_world_reset_high: "세계를 너무 자주 새로 만듦",
  photo_stage_no_transformation: "단계가 나타남·강조뿐 — 실제 변형이 없어 8초를 못 받음",
  unique_assets_over_budget: "새 이미지 컷이 모드 예산을 넘음",
  outside_mode_duration_range: "총 길이가 모드 범위 밖",
  // 코드가 이미 처리한 알림
  mode_overridden: "모드를 규칙이 바꿈",
  mode_differs_from_rule: "모델이 고른 모드가 규칙과 다름(유지)",
  forced_series_split_multiple_main_claims: "핵심 주장이 둘 이상이라 시리즈 분할로 전환",
  video_budget_not_enforced_by_demotion: "영상 예산 초과를 강등 대신 승인 전 차단으로 다룸",
  video_cap_exceeded: "영상 상한을 넘어 스틸로 강등된 컷",
  motion_gate_would_demote: "움직임 판정상 강등 대상이었던 컷",
  asset_reuse_below_target: "재사용 비율이 목표보다 낮음(실사형은 해당 없음)",
  no_novelty_event: "novelty_event 가 빈 컷(엔진이 쓰지 않는 칸)",
  photo_temporal_beats_backfilled: "영상 비트를 코드가 채움",
  photo_style_word_normalized: "화풍 어휘를 코드가 치환함",
  narration_repeat_removed: "인접 컷의 같은 문장을 코드가 한 번만 남김",
  extended_demoted_no_compression_risk: "압축 위험 근거가 없어 extended → deep 으로 내림",
  flash_with_many_evidence_units: "flash 인데 근거 단위가 많음(유지)",
  vseq_stage_without_cut: "어느 컷도 담당하지 않는 단계",
  // 2026-09-28 에 경고에서 뺐다 — 그 전에 저장된 지시서에만 남아 있다.
  vseq_route_contract_conflict: "옛 역할 선언과 정본 계획이 다름(지표로만 남김)",
  photo_mechanism_structured: "어휘는 장식적이나 단계가 진행을 구조로 선언함(면제)",
  // 벤치마크(발행된 설명 영상 105초) 실측에서 나온 것들
  photo_narrative_no_mechanism:
    "대본이 원리를 설명하는 컷이 부족함 — 그림만 도해라 화면이 겉돕니다",
  photo_world_churn:
    "시퀀스마다 새 장소를 만듦(분당 세계 수) — 한 곳에 머물며 축척만 바꾸는 편이 낫습니다",
  photo_no_close_scale: "근접 시점이 없음 — 크기 대비가 안 생겨 실감이 떨어집니다",
  photo_subject_dominates:
    "연구 대상(동물·장비)이 화면을 너무 오래 차지 — 원리·맥락·의미 컷으로 옮기세요",
  photo_hook_visual_repeated:
    "훅 두 컷이 같은 그림 — 대비를 넓게 보여준 뒤 한쪽으로 밀고 들어가야 합니다",
  photo_video_camera_repaired:
    "영상 컷이 고정이라 마지막 구간에 푸시인을 넣었습니다(코드 보정)",
  photo_video_cut_never_moves:
    "영상 컷인데 카메라가 고정 — 영상비를 내고 정지 화면을 받습니다",
  photo_visual_role_backfilled:
    "화면 역할이 비어 있어 실사(REALITY)로 채웠습니다 — 의도한 것인지 확인하세요",
  photo_source_has_no_mechanism:
    "이 논문은 '왜 그런지'를 말하지 않음 — 원리 설명형으로 만들 소재가 아닙니다(선별 단계 문제)",
  photo_number_punch_is_a_sentence:
    "화면 수치 카드에 문장이 들어감 — 수치·단위만 남기고 설명은 근거 카드로",
  // 기존 경고들
  photo_role_balance_off: "도해/실사 비율이 권장에서 벗어남",
  photo_video_cut_count_off: "영상 컷 수가 권장 범위 밖",
  photo_video_cuts_not_adjacent: "영상 컷이 흩어져 이어지는 맛이 끊김",
  photo_cut_too_long: "한 컷이 권장 상한보다 김",
  photo_mechanism_thin: "도해가 장식적일 수 있음(근거 1개)",
  photo_mechanism_spec_inherited: "재사용 컷이 기준 컷의 구조를 물려받음(면제)",
  photo_mechanism_unlabeled: "기전 시퀀스에 범례·캡션이 없음(어느 쪽이 무엇인지 화면이 말하지 않는다)",
  eq_v6_repeat_across_sequences:
    "다른 시퀀스가 같은 변화를 되풀이함(영상 전체로 보면 같은 말을 두 번)",
  photo_color_code_assigned:
    "개체별 비교색을 코드가 확정함(어긋난 색 언급은 앰버로 바꿨습니다)",
  photo_color_code_reused:
    "비교색(파랑·산호)을 개체 안의 부위 구분으로 다시 씀 — 화면 범례가 거짓이 됩니다",
  photo_keyword_is_a_sentence: "키워드 카드가 문장임(카드는 낱말 하나여야 한다)",
  photo_keyword_repeats_narration: "키워드 카드가 나레이션을 그대로 옮겨 적음(같은 말을 두 번)",
  photo_pointer_zone_unknown: "화살표가 가리킬 구역 이름이 틀림(화살표가 사라진다)",
  report_sequences_from_code_fallback:
    "모델이 시각 시퀀스를 안 써서 코드가 대신 만듦 — 컷 내용과 무관하게 이어받기가 " +
    "찍히므로 선언한 도해가 화면에 안 나올 수 있습니다(재생성 권장)",
  photo_side_by_side_layout:
    "한 장면 안에서 왼쪽·오른쪽으로 갈라 견줌 — 한 장면이면 정상이고, 둘을 견주려고 " +
    "구도를 만든 것이면 컷을 나누는 편이 낫습니다(눈으로 확인하세요)",
  photo_reuse_base_overused: "한 기준 컷에서 파생이 너무 많음(그 대상이 화면을 지배)",
  photo_undrawable_difference:
    "차이를 판정 어휘로 적음(healthier·improved 등) — 모델은 그것을 못 그려 두 화면이 같아집니다",
  photo_mechanism_starts_late:
    "원리 설명이 너무 늦게 시작함 — 전반부가 통째로 연구 소개가 됩니다",
  photo_role_claim_mismatch:
    "컷의 역할 라벨이 가리키는 근거와 맞지 않음 — 라벨만 바뀌었을 수 있습니다",
  photo_world_lead_disagrees:
    "세계를 여는 컷이 그 세계를 안 그림 — 뒤 컷들이 그 오해를 물려받습니다",
  photo_lead_cut_missing_entity:
    "여는 컷이 뒤에서 움직일 물체를 안 그림 — 없는 것은 줄일 수 없어 컷들이 같은 화면이 됩니다",
  // 대본 자기검증(engine/selfcheck) 축 — 씬 번호가 `#N` 으로 붙는다.
  korean_awkward: "한국어가 어색함(번역투·조사·문체 혼용) — 다듬기가 한 번 다시 썼거나, 사실이 흔들려 원문을 뒀습니다",
  scope_expanded: "대본이 논문 범위를 넓힘(일부 → 전체)",
  qualifier_dropped: "논문의 단서(평균적으로·특정 조건에서)가 대본에서 빠짐",
  causal_overreach: "연관을 인과로 말함",
  numeric_mismatch: "대본의 숫자·단위·방향이 Fact Sheet 와 다름",
  editorial_inference: "논문이 지지하지 않는 해석·교훈을 덧붙임",
  photo_glow_normalized:
    "발광 어휘를 코드가 앰버 강조로 옮김(화풍이 금지하는 빛남입니다)",
  photo_optics_normalized:
    "렌즈 어휘(blurred·depth of field)를 코드가 배치 표현으로 바꿨음 — 화풍은 코드가 정합니다",
  photo_prompt_number_removed:
    "이미지 프롬프트의 퍼센트 수치를 코드가 지웠음 — 같은 숫자를 화면 카드가 그립니다",
  vseq_lineage_appear_inserted:
    "앞 단계에 없던 개체를 코드가 이 단계에서 등장(APPEAR)시켰음 — 새로 나타나는 장면이 됩니다",
};

// 접미사가 컷 번호 목록인가("3,5") — 아니면 값이다("3.38/분", "0<2").
// ★ 이 구분이 없으면 `photo_world_churn:3.38/분` 이 "(컷 3.38/분)" 으로 나간다.
const CUT_LIST = /^\d+(,\d+)*$/;

function decorate(label: string, detail: string | undefined): string {
  if (!detail) return label;
  return CUT_LIST.test(detail) ? `${label} (컷 ${detail})` : `${label} — ${detail}`;
}

export function blockLabel(code: string): string {
  if (code === "motion_validation_stale") return "모션 검사본이 없거나 근거가 바뀌었습니다. 지시서를 다시 생성하세요.";
  if (code === "motion_no_cuts") return "확인할 수 있는 모션 장면이 없습니다.";
  if (code.startsWith("motion_bar_unbound:")) return "이전 검사본의 모션 근거를 확인하고 지시서를 다시 생성하세요.";
  if (code.startsWith("motion_number_conflict:")) {
    return decorate("검증된 인용의 대상·기간·기준·수치가 지시서와 일치하지 않습니다", code.split(":")[1]);
  }
  // claim_id_invalid#3 처럼 접미사가 붙는 사유가 있어 접두 매칭도 본다.
  if (BLOCK_LABEL[code]) return BLOCK_LABEL[code];
  if (code.startsWith("claim_id_invalid")) return `존재하지 않는 주장 참조(${code})`;
  // 실사형 사유는 `photo_x:3,5` 처럼 컷 번호가 붙는다 — 접두로 찾고 번호를 덧붙인다.
  const [head, detail] = code.split(":", 2);
  if (BLOCK_LABEL[head]) return decorate(BLOCK_LABEL[head], detail);
  // ★ 경고 라벨도 본다 — warningLabel 이 BLOCK_LABEL 을 보는 것과 대칭이다.
  //   경고에서 차단으로 승격되는 사유가 있다(photo_undrawable_difference 는
  //   config.PHOTO_UNDRAWABLE_BLOCKS 로 올라간다). 한쪽만 폴백을 두면 그날 코드가 그대로 나간다.
  if (WARNING_LABEL[head]) return decorate(WARNING_LABEL[head], detail);
  return code;
}

/** 경고 사유 코드 → 읽는 말. 라벨이 없으면 코드를 그대로 돌려준다(숨기지 않는다). */
export function warningLabel(code: string): string {
  if (WARNING_LABEL[code]) return WARNING_LABEL[code];
  // 자기검증 축은 `scope_expanded#3` 처럼 씬 번호를 `#` 로 붙인다 — 그것도 접두로 찾는다.
  const hash = code.indexOf("#");
  if (hash > 0 && WARNING_LABEL[code.slice(0, hash)]) {
    return `${WARNING_LABEL[code.slice(0, hash)]} (씬 ${code.slice(hash + 1)})`;
  }
  const [head, detail] = code.split(":", 2);
  if (WARNING_LABEL[head]) return decorate(WARNING_LABEL[head], detail);
  if (BLOCK_LABEL[head]) return decorate(BLOCK_LABEL[head], detail);
  return code;
}
