"""움직이는 카드뉴스 게시 스크립트 — 장 고르기(네트워크 0)."""
import pytest

from engine.providers.instagram import PublishError
from scripts import ig_carousel_post as icp
from scripts.ig_carousel_post import pick_items


def test_pick_items_orders_by_number_and_prefers_mp4(tmp_path):
    for n in ("01.mp4", "02.jpg", "02.mp4", "03.jpg", "05.mp4"):
        (tmp_path / n).write_bytes(b"x")
    assert [p.name for p in pick_items(tmp_path)] == ["01.mp4", "02.mp4", "03.jpg"]   # 04 가 비면 거기서 끝


def test_pick_items_needs_two_or_more(tmp_path):
    (tmp_path / "01.mp4").write_bytes(b"x")
    with pytest.raises(SystemExit):
        pick_items(tmp_path)


def test_wait_finished_retries_throttle_but_not_other_rejections(monkeypatch):
    monkeypatch.setattr(icp.time, "sleep", lambda s: None)
    calls = []

    class IG:
        def __init__(self, first):
            self.first = first

        def container_status(self, acc, c):
            calls.append(c)
            if len(calls) == 1:
                raise PublishError("provider_rejected", "x", provider_code=self.first)
            return "FINISHED"
    icp.wait_finished(IG("4"), {}, ["p"])          # 코드 4(호출 한도)는 쉬고 다시 묻는다
    assert calls == ["p", "p"]
    calls.clear()
    with pytest.raises(PublishError):
        icp.wait_finished(IG("100"), {}, ["p"])    # 다른 거부는 바로 멈춘다
