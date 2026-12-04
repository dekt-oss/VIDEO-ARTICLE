// 순수 로직 테스트. 실행: `node --test web/lib/work/viewModel.test.ts`
// 홈 "할 것" 숫자(workCounts). 2026-11-29 운영자 지시로 '낙점 14일 뒤 보류' 규칙을 없앴다 —
// 오래된 낙점 편도 숫자에 계속 들어와야 한다(누가 보류 continue 를 되살리면 여기서 잡힌다).
import test from "node:test";
import assert from "node:assert/strict";
import { workCounts } from "./viewModel.ts";

const NOW = new Date("2026-11-29T12:00:00Z");
// 예전 입력 필드(낙점 시각·마지막 산출물 시각)를 90일 전으로 줘도 무시되어야 한다 — 규칙이 되살아나면 여기서 깨진다.
const OLD = { decidedAt: "2026-08-30T00:00:00Z", lastMadeAt: "2026-08-30T00:00:00Z" };
const pick = (paperId: string, hasDraft: boolean) => ({ paperId, hasDraft, ...OLD }) as { paperId: string; hasDraft: boolean };
const base = { candidateDecisions: [], approvedScriptIds: new Set<string>(), directiveStatus: new Map(), renders: [] };

test("낙점한 지 90일 지난 초안 없는 편도 '초안 없음' 숫자에 센다(보류 없음)", () => {
  const c = workCounts({ ...base, picked: [pick("old", false), pick("old2", false)] }, NOW);
  assert.equal(c.draftMissing, 2);
});

test("초안만 있고 오래 멈춘 편도 '대본 승인 남음' 숫자에 센다(보류 없음)", () => {
  const c = workCounts({ ...base, picked: [pick("p", true)] }, NOW);
  assert.equal(c.draftPending, 1);
  assert.equal(c.draftMissing, 0);
});

test("대본은 승인됐고 지시서 승인이 남은 편은 '지시서 승인 남음'", () => {
  const c = workCounts({ ...base, approvedScriptIds: new Set(["p"]), picked: [pick("p", true)] }, NOW);
  assert.equal(c.directivePending, 1);
});

test("지시서가 승인된 편은 사람 손을 떠난 것이라 세지 않는다", () => {
  const c = workCounts({
    ...base, approvedScriptIds: new Set(["p"]),
    directiveStatus: new Map([["p", { photo: "approved" }]]),
    picked: [pick("p", true)],
  }, NOW);
  assert.equal(c.directivePending, 0);
  assert.equal(c.draftPending, 0);
});
