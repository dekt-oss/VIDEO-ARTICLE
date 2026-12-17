"""블로그 검색어 조사 — 위스키·사케 키워드의 네이버 검색량 상대 순위(데이터랩 검색어 트렌드, 무료).

    python -m scripts.naver_keyword_trend --out docs/research

데이터랩은 절대 검색량을 주지 않고 "응답 안 최댓값=100" 상댓값만 준다. 그래서 요청마다 기준어(위스키 / 사케)를
같이 넣고 기준어 대비 비율로 이어 붙인다 → 지수(기준어 12개월 합 = 100). 사케 묶음도 따로 이어 붙여 정밀도를 지킨다.
키(NAVER_CLIENT_ID/SECRET)는 출력하지 않는다. 실패하면 한 번에서 멈춘다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from engine import config

# (분류, 그룹 이름, [검색어…]). 표기 흔들림은 한 그룹에 묶는다(그룹당 20개 상한).
GROUPS: dict[str, list[tuple[str, str, list[str]]]] = {
    "위스키": [
        ("질문", "위스키 추천", ["위스키 추천", "위스키추천"]),
        ("질문", "위스키 입문", ["위스키 입문", "입문 위스키", "위스키 입문 추천"]),
        ("질문", "위스키 가격", ["위스키 가격"]),
        ("질문", "위스키 선물", ["위스키 선물", "위스키 선물세트"]),
        ("질문", "위스키 보관·유통기한", ["위스키 유통기한", "위스키 보관", "위스키 개봉 후"]),
        ("질문", "위스키 안주", ["위스키 안주"]),
        ("마시는 법", "하이볼", ["하이볼"]),
        ("마시는 법", "하이볼 만들기", ["하이볼 만들기", "하이볼 레시피", "하이볼 비율"]),
        ("구하는 곳", "편의점 위스키", ["편의점 위스키", "gs25 위스키", "cu 위스키", "세븐일레븐 위스키"]),
        ("구하는 곳", "마트 위스키", ["이마트 위스키", "트레이더스 위스키", "코스트코 위스키", "홈플러스 위스키", "롯데마트 위스키"]),
        ("구하는 곳", "면세점 위스키", ["면세점 위스키", "면세 위스키", "일본 위스키 면세"]),
        ("구하는 곳", "위스키 오픈런", ["위스키 오픈런"]),
        ("종류", "싱글몰트", ["싱글몰트", "싱글몰트 위스키"]),
        ("종류", "버번", ["버번", "버번 위스키"]),
        ("종류", "일본 위스키", ["일본 위스키", "재패니즈 위스키"]),
        ("제품", "발베니", ["발베니", "balvenie"]),
        ("제품", "맥캘란", ["맥캘란", "맥켈란", "macallan"]),
        ("제품", "글렌피딕", ["글렌피딕", "glenfiddich"]),
        ("제품", "글렌리벳", ["글렌리벳"]),
        ("제품", "글렌모렌지", ["글렌모렌지"]),
        ("제품", "글렌드로낙", ["글렌드로낙"]),
        ("제품", "조니워커", ["조니워커", "조니 워커"]),
        ("제품", "발렌타인(위스키)", ["발렌타인 위스키", "발렌타인 17", "발렌타인 21", "발렌타인 30"]),
        ("제품", "로얄살루트", ["로얄살루트"]),
        ("제품", "시바스리갈", ["시바스리갈", "시바스 리갈"]),
        ("제품", "짐빔", ["짐빔"]),
        ("제품", "메이커스마크", ["메이커스마크", "메이커스 마크"]),
        ("제품", "버팔로트레이스", ["버팔로트레이스", "버팔로 트레이스"]),
        ("제품", "와일드터키", ["와일드터키"]),
        ("제품", "잭다니엘", ["잭다니엘", "잭 다니엘"]),
        ("제품", "제임슨", ["제임슨"]),
        ("제품", "몽키숄더", ["몽키숄더", "몽키 숄더"]),
        ("제품", "야마자키", ["야마자키"]),
        ("제품", "히비키", ["히비키"]),
        ("제품", "하쿠슈", ["하쿠슈"]),
        ("제품", "가쿠빈", ["가쿠빈", "산토리 가쿠빈"]),
        ("제품", "라프로익", ["라프로익"]),
        ("제품", "탈리스커", ["탈리스커"]),
        ("제품", "아드벡", ["아드벡"]),
        ("제품", "김창수 위스키", ["김창수 위스키"]),
        ("제품", "기원 위스키", ["기원 위스키"]),
    ],
    "사케": [
        ("질문", "니혼슈", ["니혼슈", "일본술"]),
        ("질문", "사케 추천", ["사케 추천", "사케추천"]),
        ("질문", "사케 입문", ["사케 입문", "입문 사케"]),
        ("질문", "사케 종류", ["사케 종류"]),
        ("질문", "사케 가격", ["사케 가격"]),
        ("질문", "사케 선물", ["사케 선물", "사케 선물세트"]),
        ("질문", "사케 안주", ["사케 안주"]),
        ("질문", "사케 보관·유통기한", ["사케 보관", "사케 유통기한", "사케 개봉 후"]),
        ("마시는 법", "데운 사케", ["따뜻한 사케", "사케 데워", "데운 사케", "아츠캉", "사케 데우기"]),
        ("라벨", "준마이·긴조", ["준마이", "준마이 다이긴조", "다이긴조", "긴조"]),
        ("라벨", "정미보합", ["정미보합", "정미율"]),
        ("구하는 곳", "마트·편의점 사케", ["편의점 사케", "이마트 사케", "코스트코 사케", "트레이더스 사케"]),
        ("구하는 곳", "일본 여행 사케", ["일본 사케 추천", "일본 여행 사케", "면세점 사케"]),
        ("종류", "스파클링 사케", ["스파클링 사케", "미오 사케"]),
        ("제품", "닷사이", ["닷사이", "닷사이23", "닷사이 23", "닷사이45", "닷사이 45"]),
        ("제품", "쿠보타", ["쿠보타", "쿠보타 만쥬", "쿠보타 센쥬"]),
        ("제품", "핫카이산", ["핫카이산"]),
        ("제품", "쥬욘다이", ["쥬욘다이", "주욘다이", "십사대"]),
        ("제품", "아라마사", ["아라마사"]),
        ("제품", "간바레 오토상", ["간바레 오토상", "간바레오또상", "간바레오토상"]),
        ("제품", "겟케이칸", ["겟케이칸", "월계관 사케"]),
        ("제품", "하쿠츠루", ["하쿠츠루"]),
        ("제품", "키쿠스이", ["키쿠스이"]),
        ("제품", "나베시마", ["나베시마 사케"]),
        ("제품", "지콘", ["지콘"]),
    ],
}
# 기준어(분류마다). 기준어끼리도 한 번 비교해 사케 지수를 위스키 지수로 옮길 배율을 낸다.
ANCHORS = {"위스키": ["위스키"], "사케": ["사케"]}
SEASON_GROUPS = [("위스키", ["위스키"]), ("사케", ["사케"]), ("하이볼", ["하이볼"]),
                 ("위스키 선물", ["위스키 선물", "위스키 선물세트"]), ("데운 사케", ["따뜻한 사케", "사케 데워", "데운 사케", "아츠캉"])]


def month_sum(result: dict, months: set[str]) -> float:
    return sum(d["ratio"] for d in result.get("data", []) if d["period"][:7] in months)


def anchored(results: list[dict], anchor: str, last12: set[str], recent: set[str], prev: set[str]) -> dict[str, dict]:
    """기준어 대비 지수(기준어 최근 12개월 합 = 100)와 전년 같은 3개월 대비 변화율. 데이터 없는 그룹은 0."""
    by = {r["title"]: r for r in results}
    base = month_sum(by[anchor], last12)
    if base <= 0:
        raise ValueError(f"기준어 '{anchor}' 의 값이 0 — 비교 불가")
    out = {}
    for title, r in by.items():
        if title == anchor:
            continue
        now, before = month_sum(r, recent), month_sum(r, prev)
        out[title] = {"index": month_sum(r, last12) / base * 100,
                      "yoy": (now / before - 1) if before > 0 else None}
    return out


def months_back(end: date, n: int) -> list[str]:
    """end 가 속한 달부터 거슬러 n 개월의 'YYYY-MM' (오래된 순)."""
    y, m, out = end.year, end.month, []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out[::-1]


def call(body: dict) -> dict:
    cid, sec = os.getenv("NAVER_CLIENT_ID", ""), os.getenv("NAVER_CLIENT_SECRET", "")
    if not (cid and sec):
        sys.exit("NAVER_CLIENT_ID/SECRET 이 없다 — GitHub Actions 비밀값으로 돌린다")
    req = urllib.request.Request(config.DRINKS_NAVER_TREND_URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": sec,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:  # 한 번 실패하면 멈춘다(본문에 키는 없다)
        sys.exit(f"HTTP {e.code}: {e.read()[:500].decode(errors='replace')}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/research")
    ap.add_argument("--end", default=None, help="마지막 온전한 달의 말일(기본: 지난달 말)")
    a = ap.parse_args()
    today = date.today()
    end = date.fromisoformat(a.end) if a.end else date(today.year, today.month, 1) - timedelta(days=1)
    ms = months_back(end, 24)
    last12, recent, prev = set(ms[12:]), set(ms[-3:]), set(ms[9:12])
    window = {"startDate": f"{ms[0]}-01", "endDate": end.isoformat(), "timeUnit": "month"}
    per = config.DRINKS_NAVER_TREND_MAX_GROUPS - 1
    raw: dict[str, list] = {}
    rows: dict[str, list[dict]] = {}

    for cat, groups in GROUPS.items():
        anchor = cat
        rows[cat] = []
        for i in range(0, len(groups), per):
            chunk = groups[i:i + per]
            body = {**window, "keywordGroups": [{"groupName": anchor, "keywords": ANCHORS[cat]}]
                    + [{"groupName": name, "keywords": kws} for _, name, kws in chunk]}
            res = call(body)["results"]
            raw.setdefault(cat, []).append(res)
            scores = anchored(res, anchor, last12, recent, prev)
            for kind, name, kws in chunk:
                rows[cat].append({"kind": kind, "name": name, "keywords": kws, **scores[name]})
            time.sleep(config.DRINKS_NAVER_TREND_SLEEP_S)

    # 사케 → 위스키 배율, 그리고 3년 계절성(월별, 응답 안 최댓값=100)
    link = call({**window, "keywordGroups": [{"groupName": "위스키", "keywords": ["위스키"]},
                                             {"groupName": "사케", "keywords": ["사케"]}]})["results"]
    sake_vs_whisky = anchored(link, "위스키", last12, recent, prev)["사케"]
    season_months = months_back(end, 36)
    season = call({"startDate": f"{season_months[0]}-01", "endDate": end.isoformat(), "timeUnit": "month",
                   "keywordGroups": [{"groupName": n, "keywords": k} for n, k in SEASON_GROUPS]})["results"]
    raw["link"], raw["season"] = link, season

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"naver_keyword_trend_{end:%Y-%m}"
    (out / f"{stem}.json").write_text(json.dumps({"window": window, "rows": rows, "sake_vs_whisky": sake_vs_whisky,
                                                  "raw": raw}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"{stem}.md").write_text(render(rows, sake_vs_whisky, season, ms, end), encoding="utf-8")
    print(f"wrote {out / stem}.md/.json")


def pct(v: float | None) -> str:
    return "—" if v is None else f"{v * 100:+.0f}%"


def render(rows: dict[str, list[dict]], link: dict, season: list[dict], ms: list[str], end: date) -> str:
    L = [f"# 네이버 검색어 트렌드 — 위스키·사케 ({ms[12]} ~ {ms[-1]})", "",
         "출처: 네이버 데이터랩 검색어 트렌드(API HUB). **절대 검색량이 아니라 상댓값**이다.",
         "- 지수: 기준어(위스키 / 사케) 최근 12개월 검색량 = 100 으로 놓은 비율. 같은 표 안에서만 크기를 비교한다.",
         f"- 사케 검색량은 위스키의 **{link['index']:.1f}%** (최근 12개월). 사케 표 지수 × {link['index'] / 100:.3f} = 위스키 기준 지수.",
         f"- 전년비: 최근 3개월({ms[-3]}~{ms[-1]}) ÷ 1년 전 같은 3개월 − 1.", ""]
    for cat, rs in rows.items():
        L += [f"## {cat} (기준: '{cat}' = 100)", "", "| 순위 | 키워드 | 분류 | 지수 | 전년비 | 묶은 검색어 |", "|---|---|---|---|---|---|"]
        for i, r in enumerate(sorted(rs, key=lambda r: -r["index"]), 1):
            L.append(f"| {i} | {r['name']} | {r['kind']} | {r['index']:.2f} | {pct(r['yoy'])} | {', '.join(r['keywords'])} |")
        L.append("")
    months = [d["period"][:7] for d in season[0]["data"]]
    L += ["## 계절성 (최근 36개월, 다섯 키워드 중 최댓값 = 100)", "",
          "| 월 | " + " | ".join(r["title"] for r in season) + " |", "|---" * (len(season) + 1) + "|"]
    by = [{d["period"][:7]: d["ratio"] for d in r["data"]} for r in season]
    for m in months:
        L.append(f"| {m} | " + " | ".join(f"{b.get(m, 0):.1f}" for b in by) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
