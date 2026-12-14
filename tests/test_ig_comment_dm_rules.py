"""인스타 댓글 DM 규칙(엣지 함수 rules.ts)의 문구가 제작 폴더 정본(dm/*.txt)과 글자 그대로 같은지 — 한쪽만 고치는 사고 방지."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "supabase" / "functions" / "ig-comment-dm" / "rules.ts"


def _rules():
    src = RULES.read_text(encoding="utf-8")
    out = {}
    for mid, msg in re.findall(r'"(\d+)": \{.*?message: (".*?(?<!\\)"),?\n', src, re.S):
        out[mid] = json.loads(msg)
    return src, out


def test_every_rule_points_to_its_source_text():
    src, rules = _rules()
    assert rules, "규칙이 하나도 안 읽힘"
    for mid, msg in rules.items():
        block = src[src.index(f'"{mid}"') - 300: src.index(f'"{mid}"')]
        path = re.search(r"정본: (\S+\.txt)", block).group(1)
        assert msg == (ROOT / path).read_text(encoding="utf-8").strip(), f"{mid}: rules.ts 문구가 {path} 와 다르다"


def test_dm_text_fits_instagram_limit():
    for msg in _rules()[1].values():
        assert len(msg.encode("utf-8")) < 1000   # 인스타 DM 글 한도(1000) — 2026-12-14 987바이트로 실제 발송 성공


def test_reply_never_contains_keyword():
    """우리 자동 답글이 웹훅으로 되돌아와 또 키워드에 걸리면 DM·답글 연쇄가 생긴다 → 답글엔 키워드 금지."""
    src = RULES.read_text(encoding="utf-8")
    pairs = re.findall(r'keyword: (".*?"),\n\s*reply: (".*?"),\n', src)
    assert pairs, "keyword/reply 짝이 안 읽힘"
    for kw, reply in pairs:
        assert json.loads(kw) not in json.loads(reply).replace(" ", "")


def test_token_not_in_url():
    """페이지 토큰은 헤더로만 — URL 에 붙으면 오류 메시지·로그로 샌다."""
    src = (RULES.parent / "index.ts").read_text(encoding="utf-8")
    assert "access_token=" not in src
