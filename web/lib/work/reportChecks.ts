// 리포트 초안 검사(규정 · 근거)에서 **사람이 봐야 할 항목 수**. 결정 바·승인 확인창·검사 패널이 같은 수를 쓴다.
import type { ComplianceVerdict, ReportDraft } from "@/lib/reportTypes";

/** LLM 심사에서 걸린 항목 수. 심사 호출이 실패하면 엔진이 전부 위반으로 적는다. */
export function badVerdictCount(v: ComplianceVerdict | null | undefined): number {
  return v
    ? (["권유", "수익률광고", "단정", "출처", "면책"] as const)
        .filter((k) => v[k] === "yes" || v[k] === "missing").length
    : 0;
}

/** 검사 결과가 아예 없으면 null — "0건(통과)"과 다르다. */
export function reportCheckCount(
  draft: Pick<ReportDraft, "compliance" | "evidence"> | null | undefined,
): number | null {
  const c = draft?.compliance;
  const e = draft?.evidence;
  if (!c && !e) return null;
  return (c?.rule_flags ?? []).length + badVerdictCount(c?.llm_verdict) + (c?.hallucination_flags ?? []).length
    + (e?.block_reasons ?? []).length + (e?.warnings ?? []).length
    + (e?.story_warnings ?? []).length + (e?.density_warnings ?? []).length;
}

/** 원문을 못 읽어 인용 대조를 못 한 초안인가 — 걸린 항목이 0건이어도 통과가 아니다. */
export function sourceUnchecked(sourceDepth: string | null | undefined): boolean {
  return sourceDepth === "summary_only" || sourceDepth === "parse_failed";
}

/** 모든 검사를 했고 걸린 것이 없을 때만 이 문구 **그대로**다. */
export const CHECKS_CLEAR = "확인할 항목 없음";

/** 검사 상태 한 줄. 한쪽 검사만 있으면 통과로 읽히지 않게 빠진 쪽을 밝힌다. */
export function reportCheckLabel(
  draft: Pick<ReportDraft, "compliance" | "evidence"> | null | undefined,
): string {
  const n = reportCheckCount(draft);
  if (n === null) return "검사 결과 없음";
  const parts = [n === 0 ? CHECKS_CLEAR : `확인할 항목 ${n}건`];
  if (!draft?.compliance) parts.push("규정 검사 없음");
  if (!draft?.evidence) parts.push("근거 검사 없음");
  else if (sourceUnchecked(draft.evidence.source_depth)) parts.push("원문 대조 못 함");
  return parts.join(" · ");
}
