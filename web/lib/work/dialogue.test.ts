// 실행: `node --test web/lib/work/dialogue.test.ts`
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dialogueLines } from "./dialogue.ts";

test("대화형 컷의 대사에 화자 이름이 순서대로 붙는다", () => {
  assert.deepEqual(
    dialogueLines({ lines: [{ who: "guest", text: "왜 안 올라?" }, { who: "host", text: "외국인이 팔았어." }] }),
    [{ name: "궁금이", text: "왜 안 올라?" }, { name: "하나 박사", text: "외국인이 팔았어." }],
  );
});

test("대사가 없는 컷은 빈 배열 — 기존 나레이션 편집 칸이 그대로 나온다", () => {
  assert.deepEqual(dialogueLines({}), []);
  assert.deepEqual(dialogueLines({ lines: null }), []);
});

test("승인 화면(SequenceEditor)이 이 도우미로 대사를 그린다", () => {
  const src = readFileSync(new URL("../../components/SequenceEditor.tsx", import.meta.url), "utf-8");
  assert.match(src, /dialogueLines\(c\)/);
  assert.match(src, /\{l\.name\}/);
});
