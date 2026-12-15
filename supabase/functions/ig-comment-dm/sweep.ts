// 웹훅이 빠뜨린 댓글 고르기(순수 함수 — tests/test_ig_comment_dm_sweep.py 가 node 로 돌린다).
export type IgComment = { id: string; text?: string; timestamp: string; from?: { id?: string; username?: string } };

// 비공개 답장은 댓글 뒤 7일까지만 된다. 1시간 여유를 둔다.
const MAX_AGE_MS = (7 * 24 - 1) * 3600_000;

export function wants(text: string, keyword: string): boolean {
  return text.replace(/[\s'"‘’“”`]/g, "").includes(keyword);
}

export function candidates(comments: IgComment[], keyword: string, selfId: string, now: number): IgComment[] {
  return comments.filter((c) =>
    c.from?.id && c.from.id !== selfId && wants(c.text ?? "", keyword) && now - Date.parse(c.timestamp) < MAX_AGE_MS
  );
}
