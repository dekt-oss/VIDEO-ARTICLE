import pytest

from engine.paper_motion import worker


DOI = "10.3390/coatings5040646"


def test_reviewed_layer_source_has_its_own_voice_template_and_timeline():
    fx = worker.load_fixture()
    plan, snapshot_sha, template_sha, template = worker.reviewed_plan(fx, DOI)
    original, original_sha, original_template_sha, original_template = worker.reviewed_plan(
        fx, fx.read_json(fx.REFERENCE)["doi"]
    )
    assert template == worker.LAYER_TEMPLATE
    assert original_template is None
    assert template_sha != original_template_sha
    assert snapshot_sha != original_sha
    assert plan["snapshot"] != original["snapshot"]
    assert [scene["start"] for scene in plan["scenes"]] == [0, 8, 17, 26]
    assert plan["scenes"][-1]["end"] == worker.EXPECTED_SEC
    assert all(scene["pattern"] == "layers_25d" for scene in plan["scenes"])
    assert worker.voice_sha([scene["voice"] for scene in plan["scenes"]]) != worker.voice_sha(
        [scene["voice"] for scene in original["scenes"]]
    )


def test_layer_source_tampering_and_unknown_doi_are_rejected(monkeypatch, tmp_path):
    fx = worker.load_fixture()
    source, sha = worker.LAYER_SOURCES[DOI]
    changed = tmp_path / source.name
    changed.write_bytes(source.read_bytes().replace(b"B4", b"B5"))
    monkeypatch.setitem(worker.LAYER_SOURCES, DOI, (changed, sha))
    with pytest.raises(fx.InvalidEvidence, match="layer_source"):
        worker.reviewed_plan(fx, DOI)
    with pytest.raises(worker.JobFailure, match="DOI"):
        worker.reviewed_plan(fx, "10.3390/unknown")
