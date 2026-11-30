import assert from "node:assert/strict";
import { test } from "node:test";

import {
  httpStatusFor, isSafeResultName, nextPollDelay, paperMotionClientEnabled, paperMotionServerEnabled, parseJobId,
  parsePmError, parseRange, parseRequestBody,
} from "./paperMotion.ts";

const ID = "3f2b8a52-1c34-4f0e-9a43-0d5a1d6b7c10";

test("요청 본문은 paper_id 하나뿐 — force·버전·언어·컷 키는 거절", () => {
  assert.deepEqual(parseRequestBody({ paper_id: ID }), { ok: true, paperId: ID });
  for (const extra of ["force", "version_type", "lang", "cuts", "voice"]) {
    const r = parseRequestBody({ paper_id: ID, [extra]: true });
    assert.equal(r.ok, false, extra);
  }
  for (const bad of [null, [], "x", {}, { paper_id: 1 }, { paper_id: "../x" }]) assert.equal(parseRequestBody(bad).ok, false);
});

test("DB 오류 분해와 상태 코드", () => {
  assert.deepEqual(parsePmError("pm:not_eligible:doi_not_allowed"), { code: "not_eligible", message: "doi_not_allowed" });
  assert.equal(parsePmError("boom").code, "rpc_failed");
  assert.equal(httpStatusFor("not_eligible"), 409);
  assert.equal(httpStatusFor("bad_input"), 400);
  assert.equal(httpStatusFor("rpc_failed"), 500);
});

test("결과 파일 이름·잡 id 검증", () => {
  assert.equal(isSafeResultName(`${ID}.1.mp4`), true);
  assert.equal(isSafeResultName(`${ID}.mp4`), false);   // 시도 번호가 없는 옛 이름은 받지 않는다
  for (const bad of ["../x.mp4", `${ID}.mp4/../a`, "a.mp4", `${ID}.wav`, null]) assert.equal(isSafeResultName(bad), false);
  assert.equal(parseJobId(ID), ID);
  assert.equal(parseJobId("x"), null);
});

test("Range 해석", () => {
  assert.deepEqual(parseRange("bytes=0-9", 100), { start: 0, end: 9 });
  assert.deepEqual(parseRange("bytes=90-", 100), { start: 90, end: 99 });
  assert.deepEqual(parseRange("bytes=-10", 100), { start: 90, end: 99 });
  assert.equal(parseRange("bytes=200-300", 100), null);
  assert.equal(parseRange("junk", 100), null);
  assert.equal(parseRange(null, 100), null);
});

test("UUID 는 소문자로 정규화한다(대소문자만 다른 요청이 별개 잡이 되지 않는다)", () => {
  const upper = ID.toUpperCase();
  assert.deepEqual(parseRequestBody({ paper_id: upper }), { ok: true, paperId: ID });
  assert.equal(parseJobId(upper), ID);
});

test("기능 스위치는 기본 OFF", () => {
  assert.equal(paperMotionServerEnabled({}), false);
  assert.equal(paperMotionServerEnabled({ PAPER_MOTION_ENABLED: "0" }), false);
  assert.equal(paperMotionServerEnabled({ PAPER_MOTION_ENABLED: "1" }), true);
  assert.equal(paperMotionClientEnabled({}), false);
  assert.equal(paperMotionClientEnabled({ NEXT_PUBLIC_PAPER_MOTION_ENABLED: "1" }), true);
});

test("폴링: 진행 중이면 계속, 조회가 실패하면 상태가 없어도 다시 시도, 끝났으면 멈춘다", () => {
  assert.equal(nextPollDelay(null, true), 6000);                                   // 첫 조회 실패 → 복구 재시도
  assert.equal(nextPollDelay(null, false), null);
  assert.equal(nextPollDelay({ job: { status: "queued" } }, false), 3000);
  assert.equal(nextPollDelay({ job: { status: "processing" } }, false), 3000);
  assert.equal(nextPollDelay({ job: { status: "done" } }, false), null);
  assert.equal(nextPollDelay({ job: { status: "done" } }, true), 6000);            // 조회가 실패한 뒤에는 상태와 무관하게 재시도
});
