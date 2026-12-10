"""손작업 편 업로드 스크립트 — 0원 순수 로직(시각 해석·설명란 두 형식)."""
import datetime as dt
from pathlib import Path

from scripts.drinks_manual_upload import captions, parse_at

P = Path(__file__).resolve().parent.parent / "assets" / "productions"


def test_parse_at_defaults_to_kst():
    assert parse_at("2026-12-10 18:00") == dt.datetime(2026, 12, 10, 9, tzinfo=dt.timezone.utc)
    assert parse_at("2026-12-10T09:00:00Z") == dt.datetime(2026, 12, 10, 9, tzinfo=dt.timezone.utc)
    assert parse_at(None) is None


def test_captions_two_files_format():
    title, desc, cap = captions(P / "sake-meika-ep02-aramasa")
    assert "아라마사" in title and desc and cap
    assert "[설정 메모]" not in desc


def test_captions_single_file_format():
    title, desc, cap = captions(P / "dashi-wari-dialogue")
    assert "다시와리" in title and "[설명" not in desc and "[설명" not in cap
