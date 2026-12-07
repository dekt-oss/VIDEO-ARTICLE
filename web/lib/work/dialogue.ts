// 대화형(haru) 컷의 대사 — 승인 화면이 화자 이름표와 함께 읽기 전용으로 보여 준다.
// 이름은 영상 자막의 이름표와 같다(docs/plans/2026-12-05-template-engine-dialogue-default.md §0).
const SPEAKER_NAME: Record<string, string> = { host: "하나 박사", guest: "궁금이" };

/** 대사가 없는 컷(일반 설명형·그림 버전)은 빈 배열. */
export function dialogueLines(cut: { lines?: { who: string; text: string }[] | null }): { name: string; text: string }[] {
  return (Array.isArray(cut.lines) ? cut.lines : []).map((l) => ({ name: SPEAKER_NAME[l.who] ?? l.who, text: l.text }));
}
