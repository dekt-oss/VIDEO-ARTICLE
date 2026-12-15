// 댓글 키워드 → DM 규칙. 릴스(미디어 id)마다 하나. 새 편을 붙일 때 여기만 더한다.
// ★ 문구 정본은 제작 폴더의 dm/*.txt — tests/test_ig_comment_dm_rules.py 가 글자 그대로 같은지 본다.
// reply 에는 keyword 를 넣지 않는다(우리 답글이 웹훅으로 되돌아와 또 걸리는 연쇄 방지 — 테스트가 본다).
// reply: DM 이 실제로 나간 뒤에만 그 댓글 밑에 남기는 공개 답글(2026-12-14 운영자 "dm보냈다고 댓글도 남겨줘 자동으로").
export type DmRule = { keyword: string; message: string; label: string; reply: string };

export const RULES: Record<string, DmRule> = {
  // 째리의 술 해부 · 사케 4편 「일본주도」 인스타 릴스 https://www.instagram.com/reel/Dg7S5SYAEmG/
  // 정본: assets/productions/sake-anatomy-ep04-nihonshudo/dm/주도표_dm.txt
  "18128976763905850": {
    label: "sake-ep04-nihonshudo",
    keyword: "주도",
    reply: "DM 보내드렸어요! 📩 안 보이면 '메시지 요청'함도 확인해 주세요 🍶",
    message: "🍶 사케 주도표 26종\n+ 드라이 / − 달콤(경향)\n\n사와노이 오오카라구치 +12\n고시노칸바이 벳센 +7\n스이게이 특별준마이 +7\n스이게이 긴레이 +6\n우라카스미 준마이 카라구치 +6~7\n구보타 센주 +5\n핫카이산 +5\n핫카이산 다이긴조 +5\n하쿠라쿠세이 준마이다이긴조 +5\n기쿠마사무네 조센 +5\n핫카이산 특별혼조조 +4\n핫카이산 준마이다이긴조 +4\n하쿠라쿠세이 준마이긴조 +4\n구보타 센주 준마이긴조 +3\n구보타 만주 +2\n쇼치쿠바이 텐 +2\n우라카스미 준마이 +1~2\n핫카이산 준마이긴조 +1\n구보타 준마이다이긴조 0\n하쿠쓰루 다이긴조 0\n핫카이산 유키무로 3년 −1\n오제키 원컵 니고리 −33\n구보타 니고리 −35\n핫카이산 기조슈 −36\n하쿠쓰루 아와유키 −58\n미오 스파클링 −70\n\n양조장 공식값, 해마다 조금 달라요\n가격 비교는 '술째리고' 앱(프로필 링크)",
  },
};
