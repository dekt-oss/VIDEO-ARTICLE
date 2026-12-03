// 실행: node --test web/lib/drinks/quickStart.test.ts
import test from "node:test";
import assert from "node:assert/strict";
import { guessCategories, SERIES_LABEL, PRESENTATION_LABEL } from "./quickStart.ts";

test("주종을 주제 글에서 추정한다 — 고를 때 한 번 덜 누르게", () => {
  assert.deepEqual(guessCategories("시바스 18 미즈나라는 왜 일본이 쌀까"), ["whisky"]);
  assert.deepEqual(guessCategories("주욘다이는 어떻게 명가가 됐나"), ["sake"]);
  assert.deepEqual(guessCategories("막걸리는 왜 뽀얀가"), ["traditional"]);
  assert.deepEqual(guessCategories("버번 캐스크 사케"), ["whisky", "sake"]);
  assert.deepEqual(guessCategories("오늘 날씨"), []);
});

test("분류·형태 키는 DB 제약(0097)과 같다", () => {
  assert.deepEqual(Object.keys(SERIES_LABEL), ["price_lab", "story", "class", "anatomy"]);
  assert.deepEqual(Object.keys(PRESENTATION_LABEL), ["explain", "dialogue"]);
});
