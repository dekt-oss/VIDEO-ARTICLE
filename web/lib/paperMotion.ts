// 논문 2.5D 모션(전용 큐) — 순수 도우미. 기존 지시서·렌더 큐·발행 코드와 import 로 얽히지 않는다.
// 서버 RPC 계약: supabase/migrations/20261130172320_paper_motion_private_pilot.sql (기본 OFF).

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const RESULT_NAME = /^[0-9a-f-]{36}\.[0-9]+\.mp4$/;

/** 요청 본문은 {paper_id} 하나뿐이다. force·버전·언어·컷 같은 키는 게이트를 움직일 수 없으므로 거절한다. */
export function parseRequestBody(
  body: unknown,
): { ok: true; paperId: string } | { ok: false; error: string } {
  if (!body || typeof body !== "object" || Array.isArray(body)) return { ok: false, error: "body 가 객체가 아니다" };
  const keys = Object.keys(body as Record<string, unknown>);
  const extra = keys.filter((k) => k !== "paper_id");
  if (extra.length > 0) return { ok: false, error: `허용되지 않는 키: ${extra.join(",")}` };
  const id = (body as Record<string, unknown>).paper_id;
  if (typeof id !== "string" || !UUID.test(id)) return { ok: false, error: "paper_id 가 올바르지 않다" };
  return { ok: true, paperId: id.toLowerCase() };   // UUID 정규화: 대소문자만 다른 요청이 별개 잡이 되지 않는다
}

export function parseJobId(raw: unknown): string | null {
  return typeof raw === "string" && UUID.test(raw) ? raw.toLowerCase() : null;
}

/** "pm:<code>:<message>" 형태의 DB 오류를 나눈다. 다른 오류는 code="rpc_failed". */
export function parsePmError(message: string | undefined | null): { code: string; message: string } {
  const m = /pm:([a-z_]+):(.*)/s.exec(message ?? "");
  return m ? { code: m[1], message: m[2].trim() } : { code: "rpc_failed", message: String(message ?? "").slice(0, 200) };
}

export function httpStatusFor(code: string): number {
  if (code === "bad_input") return 400;
  if (code === "not_found") return 404;
  if (code === "not_eligible" || code === "lease_lost" || code === "revoked") return 409;
  return 500;
}

export function isSafeResultName(name: unknown): name is string {
  return typeof name === "string" && RESULT_NAME.test(name);
}

/** 단일 구간 Range 만 지원한다(<video> 재생·탐색용). 잘못된 값은 null → 전체 응답. */
export function parseRange(header: string | null, size: number): { start: number; end: number } | null {
  const m = /^bytes=(\d*)-(\d*)$/.exec(header ?? "");
  if (!m || (m[1] === "" && m[2] === "")) return null;
  let start: number;
  let end: number;
  if (m[1] === "") {
    const n = Number(m[2]);
    start = Math.max(0, size - n);
    end = size - 1;
  } else {
    start = Number(m[1]);
    end = m[2] === "" ? size - 1 : Math.min(Number(m[2]), size - 1);
  }
  if (!(start <= end) || start >= size) return null;
  return { start, end };
}

export interface PaperMotionJob {
  id: string;
  status: "queued" | "processing" | "done" | "failed" | "canceled" | "revoked" | "expired";
  attempts: number;
  max_attempts: number;
  error: string | null;
  output_name: string | null;
  output_sha256: string | null;
  output_bytes: number | null;
  tts_record: { scene: string; engine: string; voice: string; audio_sha256: string }[] | null;
  qa: Record<string, unknown> | null;
  expires_at: string | null;
}

export interface PaperMotionState {
  eligible: boolean;
  visible: boolean;
  reason: string;
  job: PaperMotionJob | null;
  pilot_script?: string | null;
}

export const PM_ACTIVE: PaperMotionJob["status"][] = ["queued", "processing"];

/** 서버 기능 스위치(기본 OFF). PAPER_MOTION_ENABLED=1 일 때만 라우트가 일한다. */
export function paperMotionServerEnabled(env: Record<string, string | undefined>): boolean {
  return env.PAPER_MOTION_ENABLED === "1";
}

/** 화면 스위치(기본 OFF). 빌드 시점 NEXT_PUBLIC_PAPER_MOTION_ENABLED=1 일 때만 패널이 네트워크를 쓴다. */
export function paperMotionClientEnabled(env: Record<string, string | undefined>): boolean {
  return env.NEXT_PUBLIC_PAPER_MOTION_ENABLED === "1";
}

/**
 * 다음 상태 조회까지의 지연(ms), 멈춘다면 null. 진행 중이면 계속 돌고, **조회가 실패하면 상태가 없어도 다시 시도**한다
 * (예전엔 첫 조회가 실패하면 state 가 null 이라 영영 갱신이 멈췄다).
 */
export function nextPollDelay(state: { job: { status: string } | null } | null, lastFailed: boolean, ms = 3000): number | null {
  if (lastFailed) return ms * 2;
  if (state?.job && (PM_ACTIVE as string[]).includes(state.job.status)) return ms;
  return null;
}
