"""Inspect the two local HyperFrames fixture MP4s and extract comparable frames."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont


STRIPS = {
    "top": "1080:216:0:0",
    "bottom": "1080:480:0:1440",
    "left": "90:1224:0:216",
    "right": "150:1224:930:216",
}
BAND_LUMA = (34, 46)  # Limited-range rec.709/601 luma tolerance for authored #111b26.
REPRESENTATIVES = (0, 105, 270, 540, 810, 1079)
CUT_STARTS = (180, 390, 660)
EXPECTED_FRAMES = 1080


def run(tool: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [tool, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
    )


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def outside_pixels(video: Path) -> dict:
    audit = {}
    for name, crop in STRIPS.items():
        values = run(
            "ffmpeg", "-v", "error", "-i", str(video), "-an", "-filter_threads", "2",
            "-vf", f"crop={crop},signalstats,metadata=print:file=-", "-f", "null", "-",
        ).stdout
        lower = [int(value) for value in re.findall(r"signalstats.YMIN=(\d+)", values)]
        upper = [int(value) for value in re.findall(r"signalstats.YMAX=(\d+)", values)]
        if len(lower) != EXPECTED_FRAMES or len(upper) != EXPECTED_FRAMES:
            raise ValueError(f"{video.name}: incomplete pixel scan ({name})")
        audit[name] = {
            "frames": len(lower),
            "luma_min": min(lower),
            "luma_max": max(upper),
            "outside_tolerance": sum(
                low < BAND_LUMA[0] or high > BAND_LUMA[1] for low, high in zip(lower, upper)
            ),
        }
    return audit


def extract(video: Path, mode: str, target: Path) -> dict[int, Path]:
    indices = sorted(set(REPRESENTATIVES) | {n for cut in CUT_STARTS for n in (cut - 1, cut)})
    selector = "+".join(f"eq(n\\,{frame})" for frame in indices)
    run(
        "ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"select={selector}",
        "-fps_mode", "vfr", str(target / f"{mode}-%02d.png"),
    )
    return {frame: target / f"{mode}-{i:02d}.png" for i, frame in enumerate(indices, 1)}


def thumbnail_sheet(frames: dict, target: Path) -> None:
    thumb = (240, 427)
    row_height = thumb[1] + 27
    sheet = Image.new("RGB", (thumb[0] * 2, row_height * len(REPRESENTATIVES)), "#0f1620")
    draw = ImageDraw.Draw(sheet)
    for i, frame in enumerate(REPRESENTATIVES):
        for j, mode in enumerate(("flat", "depth")):
            x, y = j * thumb[0], i * row_height
            with Image.open(frames[mode][frame]) as source:
                sheet.paste(source.resize(thumb, Image.Resampling.LANCZOS), (x, y + 26))
            draw.text((x + 8, y + 5), f"{mode}  frame {frame}  {frame / 30:.3f}s", fill="white")
    sheet.save(target)


def coverage(project: Path, text_runs: list) -> dict:
    fonts = {
        "500": "Pretendard-Medium.otf",
        "700": "Pretendard-Bold.otf",
    }
    maps = {}
    for weight, path in fonts.items():
        with TTFont(project / "assets" / path) as font:
            maps[weight] = font.getBestCmap()
    missing = sorted({
        character for text, weight in text_runs for character in text
        if not character.isspace() and ord(character) not in maps[weight]
    })
    return {"runs": len(text_runs), "missing_glyphs": missing}


def inspect(root: Path, mode: str, target: Path) -> tuple[dict, dict[int, Path]]:
    source = root / f"final-{mode}.mp4"
    probe = json.loads(run(
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(source),
    ).stdout)
    video, = (stream for stream in probe["streams"] if stream["codec_type"] == "video")
    audio, = (stream for stream in probe["streams"] if stream["codec_type"] == "audio")
    if (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) != (
        1080, 1920, "30/1", EXPECTED_FRAMES,
    ):
        raise ValueError(f"{source.name}: unexpected dimensions, frame rate or frame count")
    if abs(float(probe["format"]["duration"]) - 36) > 0.05:
        raise ValueError(f"{source.name}: duration out of tolerance")
    audio_hash = run(
        "ffmpeg", "-v", "error", "-i", str(source), "-map", "0:a:0",
        "-c:a", "pcm_s16le", "-f", "hash", "-hash", "sha256", "-",
    ).stdout.strip()
    silence = run(
        "ffmpeg", "-hide_banner", "-i", str(source), "-vn", "-af",
        "silencedetect=noise=-42dB:d=0.6", "-f", "null", "-",
    ).stderr
    layout = load(root / f"final-{mode}-layout.json")
    project = root / f"project-{mode}"
    patterns = load(project / "plan.json")
    glyphs = coverage(project, layout["textRuns"])
    pixels = outside_pixels(source)
    frames = extract(source, mode, target)
    if layout["violations"] or layout["blockedRemoteRequests"] or glyphs["missing_glyphs"]:
        raise ValueError(f"{mode}: layout/font/network failure")
    if any(strip["outside_tolerance"] for strip in pixels.values()):
        raise ValueError(f"{mode}: lit pixels outside the fixture safe area")
    return {
        "sha256": sha(source),
        "bytes": source.stat().st_size,
        "video": {key: video[key] for key in (
            "codec_name", "width", "height", "pix_fmt", "r_frame_rate", "nb_frames", "start_time", "duration",
        )},
        "audio": {key: audio[key] for key in (
            "codec_name", "sample_rate", "channels", "start_time", "duration",
        )},
        "decoded_audio_hash": audio_hash,
        "speech_edges_sec": [(phase, float(time)) for phase, time in re.findall(
            r"silence_(start|end): ([\d.]+)", silence,
        )],
        "layout_bounds": layout["fullBounds"],
        "first_scene_frames": layout["boundaries"],
        "flat_scene_hashes": layout["flatSceneHashes"],
        "font_coverage": glyphs,
        "safe_band_pixels": pixels,
        "frames": {frame: {"file": path.name, "sha256": sha(path)} for frame, path in frames.items()},
        "scheduled_audio": patterns["voices"],
    }, frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    target = root / "frames"
    target.mkdir(exist_ok=True)
    report = {}
    captured = {}
    for mode in ("flat", "depth"):
        report[mode], captured[mode] = inspect(root, mode, target)
    for key in ("decoded_audio_hash", "speech_edges_sec", "first_scene_frames", "flat_scene_hashes",
                "scheduled_audio"):
        if report["flat"][key] != report["depth"][key]:
            raise ValueError(f"Comparison inputs diverged: {key}")
    thumbnail_sheet(captured, root / "contact-sheet.png")
    (root / "media-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Fixture media QA: two videos, 2160 timeline frames, 8640 safe-band checks, equal decoded audio")


if __name__ == "__main__":
    main()
