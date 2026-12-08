// 설명형 제작 화면의 순수 계산 — 슬롯별 비용 누적, 다음에 누를 것(0067). 값 import 가 없어 node --test 로 돈다.

export type EpisodeState =
  | "plan_draft" | "directive_ready" | "approved" | "buying" | "assets_complete" | "rehearsal" | "rendered"
  | "auto_qa_pass" | "process_review_pass" | "quality_review_pass" | "ready_to_publish"
  | "blocked_assets" | "blocked_no_pass" | "blocked_budget" | "unknown_billed" | "auto_qa_fail" | "review_fail";

export const EPISODE_LABEL: Record<EpisodeState, string> = {
  plan_draft: "지시서 전", directive_ready: "지시서 나옴 · 결재 대기", approved: "결재됨 · 구매 대기", buying: "구매·검수 중", assets_complete: "재료 준비 끝",
  rehearsal: "조립 중", rendered: "조립됨", auto_qa_pass: "자동 검사 통과(품질 합격 아님)", process_review_pass: "과정 검수 통과", quality_review_pass: "품질 검수 통과",
  ready_to_publish: "게시 대기", blocked_assets: "멈춤: 클립 문제", blocked_no_pass: "멈춤: 후보 전부 불합격", blocked_budget: "멈춤: 결재 금액 부족",
  unknown_billed: "멈춤: 결과 모르는 시도", auto_qa_fail: "멈춤: 자동 검사 불합격", review_fail: "멈춤: 사람 검수 불합격",
};

export interface ExplainerAttempt {
  attempt_id: string; m: number; state: string; provider: string; provider_request_id: string | null; approval_id: string;
  billed_units: number | string | null; actual_usd: number | string | null; est_usd: number | string | null; error_code: string | null; closed_by: string | null; close_note: string | null;
}
export interface ExplainerCandidate {
  candidate_id: string; k: number; status: string; cost_usd: number | string; auto_verdict: "pass" | "fail" | null; human_verdict: "pass" | "fail" | null;
  auto_report: { pass?: boolean; blocks?: string[]; duration_ms?: number; min_src_ms?: number; width?: number; height?: number } | null;
  asset: { asset_id: string; storage_key: string; sha256: string; width: number | null; height: number | null; duration_ms: number | null; state: string } | null;
  attempts: ExplainerAttempt[]; url?: string | null; urlError?: string | null;
}
export interface ExplainerSlot {
  slot_id: string; n: number; role: "reality" | "mechanism"; status: string; min_src_ms: number; candidates_planned: number; boundary_in: string | null; boundary_out: string | null;
  image_usd: number | string; selection: { candidate_id: string; selected_by: string; reason: string; selected_at: string } | null; candidates: ExplainerCandidate[];
}
export interface DirectiveSlot {
  n: number; slot_id: string; role: "reality" | "mechanism"; narration: string; tts_ms: number; last_src_ms: number; min_src_ms: number; clip_sec: number; candidates_planned: number;
  boundary_in: string; boundary_out: string; continuity_ref: number | null; visual_prompt: string; image_prompt: string; image_model: string; image_est_usd: number; motion_prompt: string; clip_prompt: string; clip_model: string; clip_est_usd: number;
  claim_ids: string[]; visual_claim_ko: string; allowed_simplification: string; forbidden_misreading: string; depiction_label: string; overlays: string | null;
  /** 사진클레이만: 화면 자막 줄, 그림 속에 째리가 나오나 */
  lines?: string[]; mascot_in_scene?: boolean;
  /** 모션그래픽만(0098): 말풍선 자막 덩어리, 장면 부품 */
  beats?: string[]; stage?: MotionStage;
}
export interface Directive {
  provider: string; resolution: string; price_as_of: string; hook_text: string; hook_scene: number; playback_speed: number; raw_ms: number; final_ms: number; edit_cuts: number; slots: DirectiveSlot[]; warnings: string[];
  estimate: { images_usd: number; clips_usd: number; estimate_usd: number; reserve_usd: number; suggested_cap_usd: number }; unverified: string[];
  variant?: "clay" | "motion"; voice?: { name?: string; rate?: string; voice?: string; preset?: string };
}

/** 설명형 만드는 방식(편의 provider). clay = 사진클레이(0079): 장면마다 점토 그림 1장, 클립 없음. */
export const CLAY_PROVIDER = "clay";
/** 모션그래픽(0098, 2026-12-04 운영자 "주류공장은 모션그래픽이 기본") — 새 편의 기본. 살 것이 없다. */
export const MOTION_PROVIDER = "motion";
export type MakeMethod = "clay" | "omni" | "motion";
export const MAKE_METHOD_LABEL: Record<MakeMethod, string> = { clay: "사진클레이", omni: "영상 클립", motion: "모션그래픽" };
/** 모션 장면 연출안(engine/motion/jjeri_story.py clean_stage) — 주욘다이 EP.01 부품 */
export interface MotionStage {
  chapter?: string | null; year?: { to: number } | null; end?: boolean;
  card?: { kicker?: string; head: string; sub?: string } | null;
  main?: { kind: "list" | "stat" | "compare" | "chips" | "bottle"; items?: { text: string }[]; label?: string; value?: string; unit?: string; left?: string; right?: string };
}
/** 모션 장면 연출을 운영자 말로(명세서 표 한 칸) */
export function motionPartLabel(st: MotionStage | undefined): string {
  if (!st) return "";
  const m = st.main;
  const main = !m ? "" : m.kind === "list" ? `목록 카드 ${(m.items ?? []).map((x) => x.text).join(" · ")}`
    : m.kind === "stat" ? `숫자 ${m.label ? `${m.label} ` : ""}${m.value ?? ""}${m.unit ?? ""}`
    : m.kind === "compare" ? `${m.left} vs ${m.right}` : m.kind === "chips" ? `칩 ${(m.items ?? []).map((x) => x.text).join(" · ")}` : "병·잔 그림";
  return [st.chapter ? `장 제목 「${st.chapter}」` : "", st.year ? `연도 ${st.year.to}` : "", st.card ? `카드 「${st.card.head}」` : "", main, st.end ? "끝 · 팔로우" : ""]
    .filter(Boolean).join(" / ");
}

/** 모션그래픽 진행 단계: 영상 만들기 → 검수. 살 것이 없어 지시서 직후 바로 만든다. */
export function motionStage(state: string | null | undefined, job: { renderer: string; status: string } | null, lastMessage?: string | null): ClayStage {
  const queued = job?.status === "queued";
  if (job?.renderer === "explainer_render" || state === "rehearsal" || state === "rendered") {
    return { step: 2, title: "모션그래픽 영상을 만들고 있어요.", canAssemble: false, stopped: false,
      note: queued ? "작업기가 깨어나는 중이에요(1~2분)." : "목소리를 입히고 화면을 렌더하는 중이에요. 보통 3~6분 걸려요." };
  }
  if (state === "auto_qa_fail" || state === "blocked_assets") {
    return { step: 2, title: "만들다 멈췄어요.", canAssemble: true, stopped: true, note: lastMessage || "다시 만들어 보세요. 목소리 값(몇 센트)만 들어요." };
  }
  if (state === "directive_ready" || state === "assets_complete" || state === "review_fail") {
    return { step: 2, title: "만들 준비가 됐어요.", canAssemble: true, stopped: false, note: "[영상 만들기]를 누르면 째리 목소리와 화면을 입혀 영상으로 만들어요." };
  }
  return { step: 3, title: "완성본을 확인해 주세요.", canAssemble: false, stopped: false, note: "" };
}

/** 사진클레이 진행 단계(스튜디오 제작 화면). 운영자 "진행이 어떻게 되는 거냐 알 수가 없네"(2026-11-10). */
export interface ClayStage { step: 1 | 2 | 3; title: string; note: string; canAssemble: boolean; stopped: boolean }
export function clayStage(state: string | null | undefined, job: { renderer: string; status: string } | null, lastMessage?: string | null): ClayStage {
  const queued = job?.status === "queued";
  if (job?.renderer === "explainer_render" || state === "rehearsal" || state === "rendered") {
    return { step: 2, title: "영상으로 조립하고 있어요.", canAssemble: false, stopped: false,
      note: queued ? "작업기가 깨어나는 중이에요(1~2분)." : "그림에 목소리·자막·째리를 붙이는 중이에요. 보통 2~4분 걸려요." };
  }
  if (job?.renderer === "explainer_buy" || state === "approved" || state === "buying") {
    return { step: 1, title: "장면 그림을 그리고 있어요.", canAssemble: false, stopped: false,
      note: queued ? "그림 작업기가 깨어나는 중이에요(1~2분)." : "장면마다 그림 1장을 그려요. 장당 10초쯤 걸려요." };
  }
  if (state === "auto_qa_fail" || state === "blocked_assets") {
    return { step: 2, title: "조립하다 멈췄어요.", canAssemble: true, stopped: true, note: lastMessage || "다시 조립해 보세요. 돈은 들지 않아요." };
  }
  if (state === "assets_complete" || state === "review_fail") {
    return { step: 2, title: "그림이 다 준비됐어요.", canAssemble: true, stopped: false, note: "영상 조립을 누르면 목소리·자막을 붙여 영상으로 만들어요. 돈은 들지 않아요." };
  }
  return { step: 3, title: "완성본을 확인해 주세요.", canAssemble: false, stopped: false, note: "" };
}

/** 이 편을 사는 데 결재가 허용해야 할 종류. DB(0079 drinks_explainer_request_buy)와 같은 규칙. */
export function neededKinds(provider: string | null | undefined): string[] {
  if (provider === MOTION_PROVIDER) return [];
  return provider === CLAY_PROVIDER ? ["image"] : ["image", "video"];
}

/** 지금 이 편에 쓸 수 있는 열린 결재. */
export function usableApproval<A extends Pick<ExplainerApproval, "status" | "expired" | "allowed_kinds">>(approvals: A[], provider: string | null | undefined): A | null {
  const need = neededKinds(provider);
  return approvals.find((a) => a.status === "open" && !a.expired && need.every((k) => a.allowed_kinds.includes(k))) ?? null;
}
export interface ExplainerEpisode {
  plan_revision_id: string; state: EpisodeState; provider: string; directive: Directive | null; order_hash: string | null; approval_id: string | null; buy_through_n: number | null;
  last_code: string | null; last_message: string | null; process_review: Record<string, unknown> | null; quality_review: Record<string, unknown> | null; version: number;
}
export interface ExplainerApproval {
  approval_id: string; stage: string; cap_usd: number | string; allowed_kinds: string[]; status: "open" | "closed"; expired: boolean; expires_at: string; remaining_usd: number | string;
  held_usd: number | string; spent_usd: number | string; order_hash: string | null;
}
export interface ExplainerStatus {
  is_explainer: boolean; approved_amount_usd: number | string | null; episode: ExplainerEpisode | null; slots: ExplainerSlot[]; approvals: ExplainerApproval[]; unknown_attempts: string[];
}

/** 한국 시각 "YYYY-MM-DD HH:mm". 서버와 브라우저가 같은 글자를 내야 한다 — 지역 설정에 기대면 클라이언트 컴포넌트에서 hydration 이 깨진다(실측). */
export function kstMinute(iso: string | null | undefined): string {
  const t = iso ? Date.parse(iso) : NaN;
  if (!Number.isFinite(t)) return "-";
  return new Date(t + 9 * 3600 * 1000).toISOString().slice(0, 16).replace("T", " ");
}

export interface SlotCost { n: number; imageUsd: number; clipsUsd: number; totalUsd: number; cumulativeUsd: number; unknownHeldUsd: number }

const num = (v: unknown): number => {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
};

/** 슬롯별 비용과 누적. 불합격 후보의 돈도 든다. 결과 모르는 시도는 금액에 넣지 않고 "가잡힌 금액"으로 따로 보여 준다. */
export function slotCosts(slots: ExplainerSlot[]): SlotCost[] {
  let cum = 0;
  return [...slots].sort((a, b) => a.n - b.n).map((s) => {
    const imageUsd = num(s.image_usd);
    const clipsUsd = s.candidates.reduce((acc, c) => acc + num(c.cost_usd), 0);
    const unknownHeldUsd = s.candidates.flatMap((c) => c.attempts).filter((a) => a.state === "unknown_billed").reduce((acc, a) => acc + num(a.est_usd), 0);
    const totalUsd = imageUsd + clipsUsd;
    cum += totalUsd;
    return { n: s.n, imageUsd, clipsUsd, totalUsd, cumulativeUsd: cum, unknownHeldUsd };
  });
}

/** 후보 판정 버튼을 보여도 되나: 파일이 저장됐고 자동 합격이고 아직 사람 판정 전이고 슬롯이 끝나지 않았다. */
export function canJudge(slot: ExplainerSlot, c: ExplainerCandidate): boolean {
  return slot.status !== "selected" && slot.status !== "no_pass" && c.status === "stored" && c.auto_verdict === "pass" && !c.human_verdict;
}

/** 후보를 고를 수 있나 — DB(0062·0067)와 같은 규칙: 슬롯이 사람 판정까지 끝났고, 자동+사람 합격인 후보만. "그나마 나은 쪽"은 없다. */
export function canSelect(slot: ExplainerSlot, c: ExplainerCandidate): boolean {
  return slot.status === "human_checked" && !slot.selection && c.status === "stored" && c.auto_verdict === "pass" && c.human_verdict === "pass";
}

export type NextStep = "request_plan" | "open_approval" | "request_buy" | "review_candidates" | "close_unknown" | "request_assemble" | "process_review" | "quality_review" | "output_review" | "none";

/** 지금 운영자가 할 일 하나. 화면의 안내일 뿐이고 막는 것은 DB 다. */
export function nextStep(s: ExplainerStatus): NextStep {
  const st = s.episode?.state;
  if (!st || st === "plan_draft") return "request_plan";
  if (st === "unknown_billed") return "close_unknown";
  if (st === "directive_ready" && s.episode?.provider === MOTION_PROVIDER) return "request_assemble";   // 0098: 살 것 없이 바로 만든다
  if (st === "directive_ready" || st === "blocked_budget") {
    return usableApproval(s.approvals, s.episode?.provider) ? "request_buy" : "open_approval";
  }
  if (st === "approved") return "request_buy";
  if (st === "buying") {
    const judging = s.slots.some((sl) => sl.status !== "selected" && sl.status !== "no_pass" && sl.candidates.some((c) => c.status === "stored" && !sl.selection));
    return judging ? "review_candidates" : "request_buy";
  }
  if (st === "assets_complete" || st === "rehearsal" || st === "blocked_assets" || st === "auto_qa_fail" || st === "review_fail") return "request_assemble";
  if (st === "auto_qa_pass") return "process_review";
  if (st === "process_review_pass") return "quality_review";
  if (st === "quality_review_pass") return "output_review";
  return "none";
}

export const PROCESS_CHECKS: [string, string][] = [
  ["directive_matches_clips", "장면별 지시서 ↔ 시각 주장표 ↔ 산 클립이 맞다"],
  ["selection_reasons_ok", "후보 선택 이유가 적혀 있고 납득된다"],
  ["cost_matches_approval", "비용 합계가 결재 금액 안이고 원장과 맞다"],
];
export const QUALITY_CHECKS: [string, string][] = [
  ["stops_in_first_1_5s", "첫 1.5초에 멈추게 한다"],
  ["no_photo_like_scene", "사진처럼 보이는 장면이 0개다"],
  ["match_boundaries_connect", "이어지는 장면(match)이 정말 이어진다"],
  ["mechanism_explains_why", "도해가 '왜'를 소리 없이 보여 준다"],
  ["no_fake_text", "가짜 글자·깨짐이 0개다"],
  ["loop_natural", "루프가 자연스럽다"],
];
