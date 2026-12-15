import test from "node:test";
import assert from "node:assert/strict";
import { badVerdictCount, reportCheckCount, reportCheckLabel } from "./reportChecks.ts";

type Arg = Parameters<typeof reportCheckCount>[0];
const ok = { rule_flags: [], llm_verdict: { 권유: "no", 수익률광고: "no", 단정: "no", 출처: "ok", 면책: "ok", 근거: "" }, hallucination_flags: [] };
const clean = { block_reasons: [], warnings: [], story_warnings: [], density_warnings: [] };

test("검사 결과가 없는 것은 통과가 아니다", () => {
  assert.equal(reportCheckCount(null), null);
  assert.equal(reportCheckCount({ compliance: null, evidence: null }), null);
  assert.equal(reportCheckLabel(null), "검사 결과 없음");
});

test("한쪽 검사만 있으면 빠진 쪽을 밝힌다", () => {
  assert.equal(reportCheckLabel({ compliance: ok, evidence: null } as unknown as Arg), "확인할 항목 없음 · 근거 검사 없음");
  assert.equal(reportCheckLabel({ compliance: null, evidence: clean } as unknown as Arg), "확인할 항목 없음 · 규정 검사 없음");
});

test("원문을 못 읽은 초안은 0건이어도 대조를 못 했다고 밝힌다", () => {
  for (const source_depth of ["summary_only", "parse_failed"])
    assert.equal(reportCheckLabel({ compliance: ok, evidence: { ...clean, source_depth } } as unknown as Arg), "확인할 항목 없음 · 원문 대조 못 함");
  assert.equal(reportCheckLabel({ compliance: null, evidence: { ...clean, source_depth: "summary_only" } } as unknown as Arg),
    "확인할 항목 없음 · 규정 검사 없음 · 원문 대조 못 함");
});

test("심사 호출이 실패해 전부 위반으로 적힌 것은 통과가 아니다", () => {
  assert.equal(badVerdictCount({ 권유: "yes", 수익률광고: "yes", 단정: "yes", 출처: "missing", 면책: "missing", 근거: "실패" }), 5);
  assert.equal(badVerdictCount(null), 0);
});

test("규칙·심사·근거에서 걸린 것을 모두 센다", () => {
  const draft = {
    compliance: {
      rule_flags: [{ category: "투자권유", severity: "block", hit: "사세요" }],
      llm_verdict: { ...ok.llm_verdict, 권유: "yes", 면책: "missing" },
      hallucination_flags: [{ scene: 2, unsupported: ["x"] }],
    },
    evidence: { block_reasons: ["a"], warnings: ["b"], story_warnings: ["c"], density_warnings: ["d"] },
  } as unknown as Arg;
  assert.equal(reportCheckCount(draft), 8);
  assert.equal(reportCheckLabel(draft), "확인할 항목 8건");
  assert.equal(reportCheckLabel({ compliance: ok, evidence: clean } as unknown as Arg), "확인할 항목 없음");
});
