"""움직이는 카드뉴스 게시 스크립트 — 장 고르기(네트워크 0)."""
import pytest

from scripts.ig_carousel_post import pick_items


def test_pick_items_orders_by_number_and_prefers_mp4(tmp_path):
    for n in ("01.mp4", "02.jpg", "02.mp4", "03.jpg", "05.mp4"):
        (tmp_path / n).write_bytes(b"x")
    assert [p.name for p in pick_items(tmp_path)] == ["01.mp4", "02.mp4", "03.jpg"]   # 04 가 비면 거기서 끝


def test_pick_items_needs_two_or_more(tmp_path):
    (tmp_path / "01.mp4").write_bytes(b"x")
    with pytest.raises(SystemExit):
        pick_items(tmp_path)
