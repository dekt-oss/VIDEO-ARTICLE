"""Compare repeated renders of the paper-motion fixture: frames, PSNR, audio, speech edges, scene starts."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

EXPECTED_STARTS = (180, 390, 660)
FPS = 30


def run(*args, cwd=None):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)


def frame_hashes(video):
    out = run("ffmpeg", "-v", "error", "-i", str(video), "-an", "-f", "framemd5", "-").stdout
    return [line.split(",")[-1].strip() for line in out.splitlines() if line and not line.startswith("#")]


def audio_hash(video):
    return run("ffmpeg", "-v", "error", "-i", str(video), "-vn", "-c:a", "pcm_s16le", "-f", "hash", "-hash", "sha256", "-").stdout.strip()


def speech_edges(video):
    err = run("ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af", "silencedetect=noise=-42dB:d=0.6", "-f", "null", "-").stderr
    return [float(v) for _, v in re.findall(r"silence_(start|end): ([\d.]+)", err)]


def scene_starts(video):
    """Frame where the heading band changes most inside +-3 frames of each expected scene start."""
    out = run("ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf",
              "crop=900:100:90:290,tblend=all_mode=difference,signalstats,metadata=print:file=-", "-f", "null", "-").stdout
    diff = [float(v) for v in re.findall(r"YAVG=([\d.]+)", out)]  # diff[i] compares frame i+1 with i
    return [max(range(s - 3, s + 3), key=lambda i: diff[i]) + 1 for s in EXPECTED_STARTS]


def psnr(a, b, stats):
    stats = Path(stats).resolve()  # the filter option cannot hold a drive-letter path: run next to the file
    err = run("ffmpeg", "-hide_banner", "-i", str(Path(a).resolve()), "-i", str(Path(b).resolve()),
              "-lavfi", f"psnr=stats_file={stats.name}", "-f", "null", "-", cwd=stats.parent).stderr
    values = [float(v) for v in re.findall(r"psnr_avg:([\d.]+)", Path(stats).read_text())]
    return {"min_psnr_avg": min(values) if values else None, "mean_psnr_avg": sum(values) / len(values) if values else None,
            "summary": re.findall(r"PSNR y:.*", err)[-1:]}


def compare(a, b, stats):
    ha, hb = frame_hashes(a), frame_hashes(b)
    diff = [i for i, (x, y) in enumerate(zip(ha, hb)) if x != y]
    sa, sb = scene_starts(a), scene_starts(b)
    ea, eb = speech_edges(a), speech_edges(b)
    return {
        "files": [str(a), str(b)],
        "sha256": [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (a, b)],
        "frames": [len(ha), len(hb)],
        "differing_frames": len(diff), "first_diff": diff[0] if diff else None, "last_diff": diff[-1] if diff else None,
        "psnr": psnr(a, b, stats) if diff else "identical",
        "audio_equal": audio_hash(a) == audio_hash(b),
        "scene_starts": [sa, sb], "scene_start_shift_sec": max(abs(x - y) for x, y in zip(sa, sb)) / FPS,
        "speech_edge_shift_sec": max(abs(x - y) for x, y in zip(ea, eb)),
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    pairs = {
        "flat_normal": (root / "final-flat.mp4", root / "rerun/final-flat.mp4"),
        "depth_normal": (root / "final-depth.mp4", root / "rerun/final-depth.mp4"),
        "depth_lossless_crf0": (root / "lossless/depth-1.mp4", root / "lossless/depth-2.mp4"),
    }
    report = {name: compare(a, b, root / "rerun" / f"psnr-{name}.txt") for name, (a, b) in pairs.items()}
    cross = compare(root / "final-flat.mp4", root / "final-depth.mp4", root / "rerun/psnr-flat-vs-depth.txt")
    report["flat_vs_depth"] = {k: cross[k] for k in ("audio_equal", "scene_starts", "scene_start_shift_sec", "speech_edge_shift_sec")}
    (root / "rerun/repro.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1, ensure_ascii=False))
