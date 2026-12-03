"""논문 업로드의 인스타 릴스 단계(0092) — 네트워크 없이 가짜 공급자로 본다."""

import pytest

from engine import config, publish
from engine.providers.instagram import Media, PublishError, PublishTimeout

ACCT = {"connection": "facebook_login", "external_account_id": "1784", "credential_ref": "HARU_IG_TOKEN"}


class FakeIG:
    def __init__(self, statuses, publish_exc=None, media_exc=None):
        self.statuses = list(statuses)
        self.publish_exc = publish_exc
        self.media_exc = media_exc
        self.published = 0
        self.created = []

    def create_container(self, account, *, kind, url, caption):
        self.created.append((kind, url, caption))
        return "c1"

    def container_status(self, account, cid):
        return self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]

    def publish(self, account, cid):
        self.published += 1
        if self.publish_exc:
            raise self.publish_exc
        return "m1"

    def media(self, account, media_id):
        if self.media_exc:
            raise self.media_exc
        return Media(id=media_id, owner_id="1784", permalink="https://www.instagram.com/reel/x/")


def _run(ig, ticks=None):
    t = {"now": 0.0}
    return publish.post_instagram_reel("https://x/v.mp4", "cap", ig=ig, account=ACCT,
                                       sleep=lambda s: t.__setitem__("now", t["now"] + s),
                                       clock=lambda: t["now"])


def test_waits_for_finished_then_publishes_once():
    ig = FakeIG(["IN_PROGRESS", "IN_PROGRESS", "FINISHED"])
    assert _run(ig) == {"media_id": "m1", "url": "https://www.instagram.com/reel/x/"}
    assert ig.created == [("reel", "https://x/v.mp4", "cap")]
    assert ig.published == 1


def test_container_error_or_timeout_never_publishes():
    for ig in (FakeIG(["ERROR"]), FakeIG(["IN_PROGRESS"])):
        with pytest.raises(PublishError):
            _run(ig)
        assert ig.published == 0


def test_timeout_before_publish_is_plain_failure():
    class Flaky(FakeIG):
        def container_status(self, account, cid):
            raise PublishTimeout("provider_5xx", "서버 오류")
    ig = Flaky(["IN_PROGRESS"])
    with pytest.raises(PublishError) as e:
        _run(ig)
    assert not isinstance(e.value, PublishTimeout) and ig.published == 0


def test_permalink_failure_after_publish_is_still_done():
    ig = FakeIG(["FINISHED"], media_exc=PublishError("x", "y"))
    assert _run(ig) == {"media_id": "m1", "url": ""}


def test_step_records_unknown_on_publish_timeout_and_keeps_youtube(monkeypatch):
    seen = []
    monkeypatch.setattr(publish.db, "update_upload_request", lambda rid, **kw: seen.append(kw))
    monkeypatch.setattr(publish, "post_instagram_reel",
                        lambda *a, **k: (_ for _ in ()).throw(PublishTimeout("network_timeout", "응답 없음")))
    publish._instagram_step("r1", "https://x/v.mp4", "cap")
    assert seen[0]["instagram"]["instagram_status"] == "unknown"
    assert "status" not in seen[0]          # 유튜브 결과(status)는 건드리지 않는다


def test_step_records_error_without_raising(monkeypatch):
    seen = []
    monkeypatch.setattr(publish.db, "update_upload_request", lambda rid, **kw: seen.append(kw))
    monkeypatch.delenv(config.PAPER_IG_USER_ENV, raising=False)
    publish._instagram_step("r1", "https://x/v.mp4", "cap")   # 계정 ID 비밀 없음 → 오류 기록, 예외 없음
    assert seen[0]["instagram"]["instagram_status"] == "error"


def test_step_never_raises_when_result_write_fails(monkeypatch):
    # 결과 기록이 실패해도 예외가 밖으로 새면 이미 끝난 유튜브 요청이 error 로 덮인다(재시도 시 중복 공개 영상).
    def boom(*a, **k):
        raise RuntimeError("db down")
    monkeypatch.setattr(publish.db, "update_upload_request", boom)
    monkeypatch.setattr(publish, "post_instagram_reel", lambda *a, **k: {"media_id": "m1", "url": ""})
    publish._instagram_step("r1", "https://x/v.mp4", "cap")


def test_caption_capped():
    assert len(publish.build_instagram_caption("제목", "가 " * 3000)) <= config.IG_CAPTION_MAX
