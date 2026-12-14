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
    message: "🍶 요청하신 사케 주도표예요! (째리의 술 해부 · 일본주도 편)\n\n• 일본주도: 플러스면 드라이, 마이너스면 달콤한 쪽(경향)\n• 산도: 높으면 진하고 드라이, 낮으면 순하고 달게 느껴져요\n\n[주도 / 산도]\n사와노이 오오카라구치 +12 / 1.6\n고시노칸바이 벳센 +7 / —\n고시노칸바이 시로라벨 +6 / —\n구보타 센주 +5.0 / 1.1\n핫카이산 +5.0 / 1.1\n기쿠마사무네 조센 +5.0 / —\n쇼치쿠바이 텐 +2 / 1.3\n우라카스미 혼지코미 +1~+2 / 1.1\n우라카스미 No.12 +1~+2 / 1.5\n하쿠쓰루 다이긴조 ±0 / 1.3\n오제키 원컵 니고리 −33 / 1.4\n핫카이산 기조슈 −36 / 2.5\n하쿠쓰루 아와유키(스파클링) −58 / 3.2\n쇼치쿠바이 미오(스파클링) −70 / 4.0\n\n값은 각 양조장 공식 상품 페이지 기준이고, 해마다 조금 달라질 수 있어요.\n같은 술 판매처별 가격 비교는 '술째리고' 앱에서 한눈에! (프로필 링크)",
  },
};
