"use client";

// 리포트 작업 화면의 규정·근거 검사 결과 + [재검사]. 화면을 하나로 합치며 빠졌던 것을 되살렸다(2026-12-15).
// ★ 검사 대상은 **초안 대본**이다. 렌더는 지시서 컷 나레이션으로 나가므로 컷에서 고친 문장은 여기서 검사되지 않는다.
import CompliancePanel from "@/components/CompliancePanel";
import EvidencePanel from "@/components/EvidencePanel";
import type { ReportDraft } from "@/lib/reportTypes";
import type { PendingStatus } from "@/lib/queries";
import { useGeneration, genPhaseLabel } from "@/lib/useGeneration";
import { reportCheckLabel } from "@/lib/work/reportChecks";

export default function ReportChecks({ reportId, draft, validationCurrent, recheckPending, disabled }: {
  reportId: string;
  draft: ReportDraft;
  validationCurrent: boolean;
  recheckPending: PendingStatus;
  /** 초안을 새로 만드는 중이면 재검사를 겹쳐 넣지 않는다. */
  disabled: boolean;
}) {
  const recheck = useGeneration({
    kickoffUrl: "/api/report-compliance-check",
    kickoffBody: { report_id: reportId },
    statusUrl: `/api/report-draft-status?report_id=${encodeURIComponent(reportId)}&mode=recheck`,
    okMsg: "재검사를 마쳤습니다.",
    resumeFrom: recheckPending,
  });
  return (
    <details className="aux-panel">
      <summary>규정 · 근거 검사 — {reportCheckLabel(draft)}{!validationCurrent && " · 옛 대본 기준"}</summary>
      <p className="muted">
        초안 대본을 검사한 결과입니다. 아래 컷에서 직접 고친 나레이션은 검사하지 않으니 발행 전에 직접 확인하세요.
      </p>
      <button className="btn" onClick={() => void recheck.run()} disabled={disabled || recheck.busy}>
        {recheck.busy ? `${genPhaseLabel(recheck.phase)} ${recheck.elapsedSec}s` : "🔍 재검사 (1~3분)"}
      </button>
      <EvidencePanel evidence={draft.evidence} storyPlan={draft.story_plan} />
      <CompliancePanel compliance={draft.compliance} />
    </details>
  );
}
