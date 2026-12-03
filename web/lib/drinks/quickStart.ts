// 술 스튜디오 첫 화면 입력창(QuickStart)의 순수 값·함수 — 분류(0097 series)·형태(presentation)·주종 자동 추정.
import type { Category } from "./model";

export const SERIES_LABEL = { price_lab: "① 술값연구소", story: "② 명가·명품 이야기", class: "③ 술 수업", anatomy: "④ 술 해부" } as const;
export type Series = keyof typeof SERIES_LABEL;
export const SERIES_HINT: Record<Series, string> = {
  price_lab: "왜 이 가격? — 술 이름 + 국내가·현지가(판매처·조회일)를 메모에",
  story: "양조장·제품 이야기 — 이름 + 근거 링크 2~3개",
  class: "A vs B 비교 — 비교할 두 가지",
  anatomy: "원리·공정 — 술·공정 + '왜' 질문 한 줄",
};
export const PRESENTATION_LABEL = { explain: "설명형", dialogue: "대화형" } as const;
export type Presentation = keyof typeof PRESENTATION_LABEL;

// 주종 자동 추정 — 고를 때 한 번 덜 누르게(바꿀 수 있다). 소재 등록에 주종이 하나 이상 필요하다(0058).
const CAT_WORDS: Record<Category, RegExp> = {
  whisky: /위스키|버번|스카치|싱글\s?몰트|몰트|캐스크|시바스|맥캘란|발베니|야마자키|히비키|글렌/,
  sake: /사케|니혼슈|준마이|긴조|긴죠|다이긴조|정미율|주욘다이|닷사이|양조장/,
  traditional: /막걸리|약주|탁주|청주|소주|전통주|누룩|증류식/,
};
export function guessCategories(text: string): Category[] {
  return (Object.keys(CAT_WORDS) as Category[]).filter((c) => CAT_WORDS[c].test(text));
}

