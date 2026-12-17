from datetime import date

import pytest

from scripts.naver_keyword_trend import anchored, months_back, render


def _r(title, pairs):
    return {"title": title, "keywords": [title], "data": [{"period": f"{m}-01", "ratio": v} for m, v in pairs]}


def test_months_back_crosses_year():
    assert months_back(date(2026, 2, 28), 3) == ["2025-12", "2026-01", "2026-02"]


def test_anchored_index_and_yoy():
    ms = months_back(date(2026, 11, 30), 24)
    last12, recent, prev = set(ms[12:]), set(ms[-3:]), set(ms[9:12])
    anchor = _r("위스키", [(m, 10.0) for m in ms])                      # 12개월 합 120
    a = _r("발베니", [(m, 1.0 if m in prev else 2.0) for m in ms])        # 12개월 합 24, 전년 3 → 최근 6
    empty = {"title": "지콘", "keywords": ["지콘"], "data": []}
    out = anchored([anchor, a, empty], "위스키", last12, recent, prev)
    assert out["발베니"]["index"] == pytest.approx(20.0)
    assert out["발베니"]["yoy"] == pytest.approx(1.0)
    assert out["지콘"] == {"index": 0.0, "yoy": None}
    assert "위스키" not in out


def test_anchored_zero_anchor_raises():
    ms = months_back(date(2026, 11, 30), 24)
    with pytest.raises(ValueError):
        anchored([_r("위스키", []), _r("x", [(ms[-1], 5.0)])], "위스키", set(ms[12:]), set(ms[-3:]), set(ms[9:12]))


def test_render_has_tables():
    ms = months_back(date(2026, 11, 30), 24)
    rows = {"위스키": [{"kind": "제품", "name": "발베니", "keywords": ["발베니"], "index": 20.0, "yoy": None}]}
    md = render(rows, {"index": 12.5, "yoy": None}, [_r("위스키", [(ms[-1], 100.0)])], ms, date(2026, 11, 30))
    assert "| 1 | 발베니 | 제품 | 20.00 | — |" in md and "12.5%" in md
