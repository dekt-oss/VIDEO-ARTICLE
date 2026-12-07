"""Build the local, source-locked TEG comparison fixture for HyperFrames."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "tests/fixtures/paper_motion_teg.json"
TEMPLATE = ROOT / "hf_templates/paper_motion_fixture/index.html"
SUMMARY = "연구진은 열전발전기의 구조와 연결 방식을 비교했습니다."
ANCHOR_TITLES = {
    "B1": "Fig. 5b–c · PDF p. 6",
    "B2": "Fig. 5b–c, 6a–b · PDF pp. 6–7",
    "B3": "§4.5 · Fig. 11a–b · PDF p. 10",
    "B4": "§4.1 · Fig. 7 · PDF p. 7",
}
PATTERNS = {
    "B1": ("section_flat", "section_25d"),
    "B2": ("contact_flat", "contact_25d"),
    "B3": ("flow_flat", "flow_flat"),
    "B4": ("power_flat", "power_flat"),
}

# Locked local inputs (sha256). Git-managed text (reference fixture, template) is hashed with CRLF folded
# to LF, so a Windows (autocrlf) and a Linux checkout agree; fonts, WAVs and GSAP stay byte-exact.
# A changed reference fixture, template, font or voice file is blocked
# instead of silently rendering. Updating a pin is a deliberate edit of this table.
PINS = {
    "reference": "65f45477915dcc09209e665a7d5ce1cbfbe00b9156c13ced92081c9ca37c2115",
    "template": "4631598be98d911625c204971f690b2ce0f2c62cbb272670b5d51d7341426f82",
    "fonts": {
        "Pretendard-Bold.otf": "2e91915fab54df71cc9598ebf608b2bdb54c6fe3c066ac61dff0bc44fca71cc7",
        "Pretendard-Medium.otf": "d39e50e4bb52b4993b6a4eeb821a171254745bd824446af01e1f616b89fface0"
    },
    "voices": {
        "B1": "f5f98dcca2c7f0da6863fe42036035bb29eb115d2ec200793bbdee82a3df9e73",
        "B2": "41896dc637d50b9da27e592f040885b69e3952a2d043fc55caa031cef4f5b5d0",
        "B3": "630d1f5ed34c11ad93052c78ab253bacc4f2bcb7655deb4529dda188f477786e",
        "B4": "004bf8e623b4ec6ab11a9e78678b44d92066512ca9a8fd5ce7f6416bade4cba0"
    }
}


class InvalidEvidence(ValueError):
    def __init__(self, reason: str, location: str):
        super().__init__(location)
        self.reason = reason


def read_json(path: Path) -> dict:
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InvalidEvidence("duplicate_key", key)
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def compare_exact(actual, expected) -> bool:
    # JSON booleans and integers compare equal in Python. The source contract checks types too.
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def file_sha(path: Path, text: bool = False) -> str:
    data = path.read_bytes()
    if text:
        data = data.replace(bytes([13, 10]), bytes([10]))  # CRLF -> LF
    return hashlib.sha256(data).hexdigest()


def verify_pins(reference: Path = REFERENCE, template: Path = TEMPLATE, voice_dir: Path | None = None,
                fonts_dir: Path = ROOT / "assets/fonts") -> None:
    checks = [("reference", reference, PINS["reference"], True), ("template", template, PINS["template"], True)]
    checks += [(f"font:{name}", fonts_dir / name, value, False) for name, value in PINS["fonts"].items()]
    if voice_dir is not None:
        checks += [(f"voice:{name}", voice_dir / f"{name}.wav", value, False) for name, value in PINS["voices"].items()]
    for name, path, expected, text in checks:
        if not path.is_file() or file_sha(path, text) != expected:
            raise InvalidEvidence("pin_mismatch", name)


def preflight(data: dict, mode: str) -> dict:
    reference = read_json(REFERENCE)
    if not isinstance(data, dict) or set(data) != set(reference):
        raise InvalidEvidence("input_shape", "root keys")
    for key in ("doi", "source_snapshot_id"):
        if data[key] != reference[key]:
            raise InvalidEvidence("evidence_mismatch", key)
    anchors = data["anchors"]
    if not isinstance(anchors, dict):
        raise InvalidEvidence("input_shape", "anchors")
    for key, anchor in anchors.items():
        if not compare_exact(anchor, reference["anchors"].get(key)) or key not in reference["anchors"]:
            raise InvalidEvidence("evidence_mismatch", key)
    if not compare_exact(data["claims"], reference["claims"]):
        raise InvalidEvidence("unsupported_claim", "claims")
    if not compare_exact(data["scenes"], reference["scenes"]):
        raise InvalidEvidence("scene_mismatch", "scenes")

    plans = []
    for scene in reference["scenes"]:
        required = sorted({
            anchor for claim in scene["claims"]
            for anchor in reference["claims"][claim]["anchors"]
        })
        missing = [key for key in required if key not in anchors]
        supported = not missing
        if missing and "abstract" not in anchors:
            raise InvalidEvidence("insufficient_evidence", scene["id"])
        pattern = PATTERNS[scene["id"]][mode == "depth"]
        fallback_reason = "insufficient_structure" if scene["id"] in ("B1", "B2") else "insufficient_evidence"
        plans.append({
            **scene,
            "pattern": pattern if supported else "summary",
            "original_pattern": pattern,
            "reason": None if supported else fallback_reason,
            "missing_anchors": missing,
            "anchors": required if supported else ["abstract"],
            "caption_claims": scene["claims"] if supported else [],
            "claims": scene["claims"] if supported else [],
            "title": scene["title"] if supported else "초록에서 확인한 연구 범위",
            "captions": scene["captions"] if supported else [SUMMARY],
            "source": ANCHOR_TITLES[scene["id"]] if supported else "초록",
            "voice": scene["voice"] if supported else SUMMARY,
        })
    return {
        "status": "fallback" if any(x["missing_anchors"] for x in plans) else "accepted",
        "mode": mode,
        "snapshot": data["source_snapshot_id"],
        "scenes": plans,
    }


def audio_tracks(plan: dict, voice_dir: Path | None) -> list[dict]:
    if voice_dir is None:
        return []
    tracks = []
    for scene in plan["scenes"]:
        # An existing audio file can only represent the locked full-evidence text.
        if scene["pattern"] == "summary":
            continue
        path = voice_dir / f"{scene['id']}.wav"
        duration = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "csv=p=0", str(path),
        ], text=True).strip())
        start = scene["start"] + 0.35
        if not 0 < duration < scene["end"] - start:
            raise ValueError(f"voice does not fit {scene['id']}: {duration:.3f}s")
        tracks.append({
            "id": scene["id"], "path": path,
            "duration": duration, "start": start,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    return tracks


def build(plan: dict, out: Path, gsap: Path, voice_dir: Path | None, *, template: Path = TEMPLATE) -> None:
    tracks = audio_tracks(plan, voice_dir)
    vendor = gsap.read_bytes()
    if hashlib.sha256(vendor).hexdigest() != "92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb":
        raise ValueError("GSAP 3.15.0 fixture hash mismatch")
    index = template.read_text(encoding="utf-8")
    fonts = ["Pretendard-Bold.otf", "Pretendard-Medium.otf"]
    out.mkdir(parents=True, exist_ok=False)
    try:
        write_project(plan, out, vendor, index, fonts, tracks)
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)  # never leave a half-built project behind
        raise


def write_project(plan: dict, out: Path, vendor: bytes, index: str, fonts: list, tracks: list) -> None:
    assets = out / "assets"
    assets.mkdir()
    for name in fonts:
        shutil.copyfile(ROOT / "assets/fonts" / name, assets / name)
    (assets / "gsap.min.js").write_bytes(vendor)
    tags = []
    for track in tracks:
        name = track["path"].name
        shutil.copyfile(track["path"], assets / name)
        tags.append(
            f'<audio id="voice-{track["id"]}" class="clip" src="assets/{escape(name)}" '
            f'data-start="{track["start"]:.2f}" data-duration="{track["duration"]:.6f}" '
            'data-track-index="1" data-volume="1"></audio>'
        )
    plan["voices"] = [{k: v for k, v in track.items() if k != "path"} for track in tracks]
    encoded = json.dumps(plan, ensure_ascii=False).replace("<", "\\u003c")
    (out / "index.html").write_text(
        index.replace("__APPROVED_PLAN__", encoded)
        .replace("__DURATION__", str(plan["scenes"][-1]["end"]))
        .replace("<!-- AUDIO -->", "\n".join(tags)),
        encoding="utf-8",
    )
    (out / "hyperframes.json").write_text('{"paths":{"assets":"assets"}}\n', encoding="utf-8")
    (out / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("check", "build"):
        sub = commands.add_parser(command)
        sub.add_argument("--input", type=Path, default=REFERENCE)
        sub.add_argument("--mode", choices=("flat", "depth"), required=True)
        if command == "build":
            sub.add_argument("--out", type=Path, required=True)
            sub.add_argument("--gsap", type=Path, required=True)
            sub.add_argument("--voice-dir", type=Path)
    args = parser.parse_args()
    try:
        verify_pins(voice_dir=getattr(args, "voice_dir", None))
        plan = preflight(read_json(args.input), args.mode)
        if args.command == "build":
            build(plan, args.out, args.gsap, args.voice_dir)
    except InvalidEvidence as exc:
        print(json.dumps({"status": "blocked", "reason": exc.reason, "location": str(exc)}))
        return 2
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "blocked", "reason": "invalid_input_or_build", "location": str(exc)}))
        return 2
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
