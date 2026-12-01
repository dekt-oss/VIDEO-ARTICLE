"use client";

// 논문 2.5D 모션(한국어) 패널 — 기본 OFF. NEXT_PUBLIC_PAPER_MOTION_ENABLED=1 로 빌드했을 때만 동작하고, 꺼져 있으면
// 아무것도 그리지 않으며 **네트워크 호출이 0** 이다. 켜져 있어도 정확히 허용된 DOI 의 논문에서만(visible) 보인다.
// 전용 큐·비공개 결과만 쓴다: 기존 지시서 발주·렌더 큐·공개 저장소·유튜브 업로드와 연결되지 않는다.
import { useCallback, useEffect, useRef, useState } from "react";

import { nextPollDelay, PM_ACTIVE, paperMotionClientEnabled, type PaperMotionState } from "@/lib/paperMotion";

const ENABLED = paperMotionClientEnabled({ NEXT_PUBLIC_PAPER_MOTION_ENABLED: process.env.NEXT_PUBLIC_PAPER_MOTION_ENABLED });

const REASON_TEXT: Record<string, string> = {
  not_approved: "한국어 초안과 승인된 대본이 있어야 합니다(승인 전).",
  approval_required: "이 대본·초안으로 모션을 만들려면 먼저 승인해야 합니다.",
  approval_stale: "승인 뒤에 대본·초안이 바뀌었습니다. 다시 승인해야 합니다.",
};

export default function PaperMotionPanel({ paperId }: { paperId: string }) {
  const [state, setState] = useState<PaperMotionState | null>(null);
  // 실패 횟수: 같은 값(true)으로 다시 실패해도 다음 재시도가 예약되도록 숫자로 센다(불리언이면 효과가 다시 돌지 않았다).
  const [failures, setFailures] = useState(0);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await fetch(`/api/paper-motion-status?paper_id=${encodeURIComponent(paperId)}`, { cache: "no-store" });
      if (!res.ok) throw new Error(String(res.status));
      setState((await res.json()) as PaperMotionState);
      setFailures(0);
    } catch {
      setFailures((n) => n + 1);   // 조회가 (몇 번이고) 실패해도 아래 효과가 다시 시도한다
    }
  }, [paperId]);

  useEffect(() => {
    if (ENABLED) void load();
  }, [load]);

  useEffect(() => {
    if (!ENABLED) return;
    if (timer.current) clearTimeout(timer.current);
    const delay = nextPollDelay(state, failures > 0);
    if (delay !== null) timer.current = setTimeout(() => void load(), delay);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [state, failures, load]);

  async function post(url: string, body: Record<string, string>) {
    setBusy(true);
    setMsg("");
    try {
      const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) setMsg(`요청이 거절됐습니다: ${data.error ?? res.status}`);
      await load();
    } finally {
      setBusy(false);
    }
  }

  if (!ENABLED || !state?.visible) return null;   // 꺼져 있거나 허용된 DOI 가 아니면 선택지 자체를 숨긴다
  const job = state.job;
  const active = !!job && PM_ACTIVE.includes(job.status);

  return (
    <section data-testid="paper-motion-panel" style={{ border: "1px solid var(--line, #444)", borderRadius: 8, padding: 12, margin: "8px 0" }}>
      <strong>논문 2.5D 모션 (한국어 · 실험)</strong>
      <p className="muted" style={{ margin: "4px 0" }}>
        이 논문의 검수된 도해(Fig. 5–7·11)만 쓰는 전용 작업입니다. 그림·영상 생성 비용 0원, 기존 발주·업로드와 별개이며 결과는
        운영자만 재생할 수 있습니다. 대사 음성은 구글 제미나이 TTS 로 새로 만듭니다(편당 몇 센트) — 승인 대사와 같은 말을 하는지 사람이 듣고 확인해야 합니다.
      </p>
      {state.pilot_script && (
        <details style={{ margin: "6px 0" }}>
          <summary>샘플 실제 낭독 대사</summary>
          <p style={{ whiteSpace: "pre-wrap" }}>{state.pilot_script}</p>
        </details>
      )}
      {!state.eligible && REASON_TEXT[state.reason] && (
        <p data-testid="paper-motion-reason" style={{ margin: "6px 0" }}>
          {REASON_TEXT[state.reason]}{" "}
          {state.reason !== "not_approved" && (
            <button className="btn" disabled={busy} onClick={() => void post("/api/paper-motion-approve", { paper_id: paperId })}>
              {state.pilot_script ? "샘플 낭독 대사 승인" : "이 대본·초안으로 승인"}
            </button>
          )}
        </p>
      )}
      {state.eligible && (!job || ["failed", "canceled", "revoked", "expired"].includes(job.status)) && (
        <button className="btn pick" disabled={busy} onClick={() => void post("/api/paper-motion-request", { paper_id: paperId })}>
          모션 영상 만들기
        </button>
      )}
      {active && (
        <span data-testid="paper-motion-status">
          <span className="spinner" /> {job!.status === "queued" ? "대기 중" : "만드는 중"} (시도 {job!.attempts}/{job!.max_attempts}){" "}
          <button className="btn" disabled={busy} onClick={() => void post("/api/paper-motion-cancel", { id: job!.id })}>
            취소
          </button>
        </span>
      )}
      {job && !active && (
        <p data-testid="paper-motion-status" style={{ margin: "6px 0" }}>
          상태: {job.status}
          {job.error ? ` — ${job.error}` : ""}
        </p>
      )}
      {job?.status === "done" && (
        <div>
          <video
            data-testid="paper-motion-video"
            controls
            preload="metadata"
            src={`/api/paper-motion-result?id=${encodeURIComponent(job.id)}`}
            style={{ width: 270, height: 480, background: "#000" }}
          />
          <p className="muted" style={{ margin: "4px 0" }}>
            SHA-256 {job.output_sha256?.slice(0, 16)}… · 만료 {job.expires_at?.slice(0, 10)} ·{" "}
            <button className="btn" disabled={busy} onClick={() => void post("/api/paper-motion-cancel", { id: job.id })}>
              결과 철회
            </button>
          </p>
        </div>
      )}
      {msg && <p style={{ color: "#c0392b" }}>{msg}</p>}
    </section>
  );
}
