"""Build and render a local Jjeri HyperFrames project."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import re
import shutil
import subprocess

from engine import config
from .compositions import composition
from .hf_env import hyperframes_env
from .schema import validate_episode
from .stage import frame_html, index_html
from .timeline import build_timeline

ASSETS = Path(__file__).resolve().parents[3] / "assets" / "templates" / "jjeri-class" / "assets"


def run(*args, cwd=None, timeout=None, env=None):
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env)
    if proc.returncode:
        raise RuntimeError(f"{args[0]} failed ({proc.returncode}): {(proc.stderr or proc.stdout)[-3500:]}")
    return proc


def spoken(text):
    return " ".join(text.replace("·", ", ").split())


def voice_span(path):
    duration = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", str(path)).stdout.strip())
    log = run("ffmpeg", "-hide_banner", "-i", str(path), "-af",
              f"silencedetect=noise={config.JJERI_SILENCE_DB}:d={config.JJERI_SILENCE_SEC}",
              "-f", "null", "-").stderr
    spans = [(kind, float(value)) for kind, value in
             re.findall(r"silence_(start|end):\s*(-?[\d.]+)", log)]
    head = 0.0
    end = duration
    if len(spans) >= 2 and spans[0][1] <= config.JJERI_AUDIO_SPAN_TOLERANCE:
        head = spans[1][1]
    if len(spans) >= 2 and spans[-1][0] == "end" and spans[-1][1] >= duration - config.JJERI_SILENCE_TAIL_TOLERANCE:
        end = spans[-2][1]
    if end <= head or duration <= 0:
        raise ValueError("voice contains no audible speech")
    return round(duration, 3), round(max(0, head - config.JJERI_VOICE_HEAD_PAD), 3), round(min(duration, end + config.JJERI_VOICE_TAIL_PAD), 3)


def _synthesize(text, path):
    import edge_tts

    raw = path.with_suffix(".raw.mp3")
    for attempt in range(config.JJERI_TTS_RETRIES + 1):
        try:
            asyncio.run(edge_tts.Communicate(spoken(text), config.JJERI_VOICE,
                                             rate=config.JJERI_RATE).save(str(raw)))
            if not raw.is_file() or raw.stat().st_size == 0:
                raise ValueError("TTS returned an empty file")
            break
        except Exception as exc:
            if attempt == config.JJERI_TTS_RETRIES:
                raise RuntimeError("Jjeri TTS failed after retries") from exc
        finally:
            if raw.is_file() and raw.stat().st_size == 0:
                raw.unlink()
    run("ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
        f"atempo={config.JJERI_ATEMPO}", "-b:a", config.JJERI_VOICE_MP3_BITRATE, str(path))
    raw.unlink()
    return voice_span(path)


def _prepare_voices(episode, project, fixture):
    directory = project / "assets" / "vo"
    directory.mkdir()
    manifest = None
    fixture = Path(fixture).resolve() if fixture else None
    if fixture:
        manifest = json.loads((fixture / "vo.json").read_text(encoding="utf-8"))
    lines = [(scene["id"], beat["text"]) for scene in episode["scenes"] for beat in scene["beats"]]
    if manifest is not None and len(manifest) != len(lines):
        raise ValueError("voice fixture count does not match beats")
    rows = []
    for k, (sid, text) in enumerate(lines):
        path = directory / f"b{k:02d}.mp3"
        if manifest is None:
            sec, head, end = _synthesize(text, path)
        else:
            voice = manifest[k]
            file = PurePosixPath(voice["file"])
            if (voice.get("sid") != sid or voice.get("k") != k
                    or file.parts != ("assets", "vo", path.name)):
                raise ValueError(f"invalid voice fixture at beat {k}")
            shutil.copyfile(fixture / path.name, path)
            measured, _, _ = voice_span(path)
            sec, head, end = (voice[key] for key in ("sec", "head", "end"))
            if abs(measured - sec) > config.JJERI_AUDIO_SPAN_TOLERANCE:
                raise ValueError(f"voice fixture duration mismatch at beat {k}")
        rows.append({"k": k, "sid": sid, "head": head, "end": end, "sec": sec})
    return rows


def _host(identifier, start, duration):
    return (f'<div id="{identifier}" data-composition-id="{identifier}" '
            f'data-composition-src="compositions/{identifier}.html" data-start="{start}" '
            f'data-duration="{duration}" data-track-index="1" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920" style="z-index:2"></div>')


def _sound_tag(index, sound, at, total):
    peak, duration, volume = config.JJERI_SFX[sound]
    start = max(0, round(at - peak + 1 / config.JJERI_VIDEO_FPS, 3))
    duration = min(duration, round(total - start, 3))
    if duration <= 0:
        return ""
    return (f'<audio id="sfx{index:02d}" class="clip" src="assets/sfx/{sound}.mp3" '
            f'data-start="{start}" data-duration="{duration}" data-track-index="{10 + index}" '
            f'data-volume="{volume}"></audio>')


def build_project(episode, project, *, voice_assets=None, evidence=None):
    audit = {}
    if voice_assets is None:
        from .evidence import audit_episode
        episode, audit = audit_episode(episode, evidence)
    else:
        errors = validate_episode(episode, replay=True)
        if errors:
            raise ValueError(", ".join(errors))
    project = Path(project)
    compositions = project / "compositions"
    compositions.mkdir(parents=True)
    for name in ("bgm", "fonts", "img", "sfx"):
        shutil.copytree(ASSETS / name, project / "assets" / name)
    (project / "hyperframes.json").write_text(
        json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}, "media": {"autoProxy": True}}),
        encoding="utf-8",
    )
    voices = _prepare_voices(episode, project, voice_assets)
    timeline = build_timeline(episode, voices)
    total = timeline["total"]
    if not config.JJERI_MIN_RUNTIME <= total <= config.JJERI_MAX_RUNTIME:
        raise ValueError(f"duration_invalid: {total}s")

    keywords = {item["word"]: item["color"] for item in episode["keywords"]}
    hosts, vocals, sounds, stamps, warnings = [], [], [], [], []
    chapter_ids = {c["from_scene"] for c in episode["chapters"]}
    transition = 0
    for i, (item, scene) in enumerate(zip(episode["scenes"], timeline["scenes"])):
        sid, start = scene["id"], scene["start"]
        html, local_sounds, stamp = composition(item, scene, keywords, first=i == 0)
        (compositions / f"{sid}.html").write_text(html, encoding="utf-8")
        hosts.append(_host(sid, start, scene["dur"]))
        if i and sid in chapter_ids and item["template"] not in {"myth_question", "scarcity_compare", "house_rule_search", "vote_comment"}:
            sounds.append(("whoosh-short" if transition % 2 else "whoosh", start))
            transition += 1
        sounds.extend((name, start + offset) for name, offset in local_sounds)
        if stamp is not None:
            stamps.append(start + stamp)
        if item["template"] == "recap_board" and not item["slots"].get("exception_chip"):
            warnings.append(f"{sid}: recap_exception_missing")
        for beat in scene["beats"]:
            k = beat["k"]
            vocals.append(f'<audio id="vo{k:02d}" class="clip" src="assets/vo/b{k:02d}.mp3" '
                          f'data-start="{round(start + beat["start_local"], 3)}" data-duration="{beat["speech"]}" '
                          f'data-media-start="{beat["media_start"]}" data-track-index="3" data-volume="1"></audio>')

    (compositions / "frame.html").write_text(frame_html(episode, timeline, stamps), encoding="utf-8")
    effects = [_sound_tag(i, name, at, total) for i, (name, at) in enumerate(sounds)]
    (project / "index.html").write_text(index_html(total, "\n".join(hosts), "\n".join(vocals),
                                                  "\n".join(effects)), encoding="utf-8")
    (project / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    return {"duration": total, "timeline": timeline, "warnings": warnings, "evidence": audit, "caption_draft": episode["caption_draft"]}


def render(episode, work_dir, *, voice_assets=None, evidence=None):
    """Render an evidence-checked episode, or replay a trusted local voice fixture."""
    work = Path(work_dir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="jjeri-", dir=work, ignore_cleanup_errors=True) as scratch:
        project = Path(scratch) / "project"
        info = build_project(episode, project, voice_assets=voice_assets, evidence=evidence)
        npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
        package = config.MOTION_HYPERFRAMES_PKG
        env = hyperframes_env()
        checked = run(npx, "--yes", package, "check", "--safe-zone", "reels", cwd=project,
                      timeout=config.MOTION_RENDER_TIMEOUT_SEC, env=env)
        (work / "check.log").write_text(checked.stdout + checked.stderr, encoding="utf-8")
        raw = Path(scratch) / "raw.mp4"
        rendered = run(npx, "--yes", package, "render", "-o", str(raw), cwd=project,
                       timeout=config.MOTION_RENDER_TIMEOUT_SEC, env=env)
        (work / "render.log").write_text(rendered.stdout + rendered.stderr, encoding="utf-8")
        output = work / "jjeri-class.mp4"
        run("ffmpeg", "-y", "-v", "error", "-i", str(raw), "-t", str(info["duration"]), "-c:v", "copy", "-af",
            config.JJERI_LOUDNORM, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(output))
    return {"mp4": str(output), **info}
