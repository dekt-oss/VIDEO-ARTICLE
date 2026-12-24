"""쇼츠 배경 '예상 이미지' 생성 — 제미나이 이미지(9:16). 이미 있으면 건너뛴다(다시 사지 않음).
python gen_bg.py r3|r4
python gen_bg.py r4 --plate hormuz   # 배경판(물체만 지운 같은 구도) 1장 — 장당 약 $0.034, 이미 있으면 건너뜀
"""
import base64
import json
import os
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[5]   # episodes→tools→haru-shorts→templates→assets→저장소
sys.path.insert(0, str(WT))
import httpx  # noqa: E402
from engine import config  # noqa: E402
from engine.util import gemini_auth  # noqa: E402
from engine.providers.image import _extract_inline_image_b64  # noqa: E402

MODEL = config.SCENE_BG_IMAGE_MODEL
STYLE = (" Photorealistic cinematic concept render, vertical 9:16 composition, dark moody lighting, lots of empty dark space "
         "in the upper third for text overlay. Absolutely no text, no letters, no numbers, no logos, no brand marks, no watermarks.")
SETS = {
    "r3": {
        "swarm": "Thousands of small bright satellites forming a glowing ring band around planet Earth seen from orbit, Earth's blue oceans, clouds and night-side city lights below, deep black space.",
        "rack": "A compact futuristic space-hardened computer server rack module with glowing GPU boards inside, gold thermal foil and radiators, floating in orbit with Earth's curve in the background.",
        "satellite": "A huge satellite in low Earth orbit with an enormous pair of long flat blue solar panel wings stretched wide, a central compute module, and folding white radiator panels, Earth curve below, sun flare.",
        "solar": "Vast fields of blue solar panels floating in orbit catching intense sunlight, stretching to the horizon above Earth, reflective cells glinting, epic scale.",
        "factory": "Inside a giant clean modern solar panel factory, long automated production lines of silicon wafers and blue solar cells, robotic arms, bright industrial lighting.",
        "laser": "Several satellites in orbit linked by thin glowing laser beams of light forming a network, one beam going down to a ground station dish antenna on Earth at night.",
        "grid": "A massive data center campus on the ground at dusk with high-voltage power transmission towers and power lines, heat haze, slightly overloaded feeling.",
    },
    "r4": {
        "hormuz": "A very large crude oil tanker ship at sea in a narrow strait at dusk, black smoke rising from a fire on its deck after an attack, dramatic orange sky, rough dark water, news-photo realism.",
        "tankers": "Aerial view of several very large crude oil tankers anchored and waiting in a sea lane, long red and black hulls, hazy sunlight.",
        "refinery": "An oil refinery and petrochemical plant by the coast at night with glowing towers, pipes and flare stacks, an oil tanker docked at the pier.",
        "shipyard": "A huge shipyard with giant gantry cranes building a new very large crude oil tanker hull in dry dock, sparks of welding, early morning light.",
        "gas": "A gas station price sign glowing at night with fuel pumps, slightly blurred cars, moody city lighting, no readable digits.",
    },
}

# 배경판 — 장면별로 지울 물체 문구(영문). box·smoke 는 layers.py 명령줄에 넘길 값의 메모다(이 파일은 erase 만 쓴다):
#   python ../layers.py shorts/bg/r4/hormuz.png shorts/bg/r4/hormuz_plate.png 0.25 0.40 0.75 0.72 shorts/bg/r4/layers/hormuz --smoke
# hormuz 상자는 2026-12-07 실제 그림 mask_check.png 로 확인(0.05~0.95 는 해·바다까지 잡았다).
LAYERS = {
    "r4": {
        "hormuz": {"erase": "the burning oil tanker ship and its black smoke", "box": (0.25, 0.40, 0.75, 0.72), "smoke": True},
    },
}


def load_env(f=None):
    f = f or WT.parents[2] / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("GEMINI_API_KEY="):
            os.environ.setdefault("GEMINI_API_KEY", line.split("=", 1)[1].split("#")[0].strip().strip('"'))
    config.SECRETS = config.Secrets()   # config 는 import 때 환경을 굳힌다 — 키를 넣은 뒤 다시 만들어야 gemini_auth 가 본다


def make_plate(name, src, out, erase, post=httpx.post):
    """원본 그림 src 를 참조로 erase 물체만 지운 편집본을 out 에 쓴다. out 이 이미 있으면 호출 0. True = 새로 만듦."""
    if out.exists():
        return False
    prompt = (f"Edit this image: remove only {erase}. Keep everything else exactly identical — same composition, camera angle, "
              "lighting, sky and water. Fill the removed area with plausible empty background. No text, no logos.")
    body = {"contents": [{"parts": [{"text": prompt},
                                    {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(src.read_bytes()).decode()}}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    r = post(f"{config.GEMINI_BASE}/{MODEL}:generateContent", headers=gemini_auth(), json=body, timeout=180)
    r.raise_for_status()
    b64 = _extract_inline_image_b64(r.json())
    if not b64:
        raise RuntimeError(f"{name}: 배경판 응답에 그림 없음 {str(r.json())[:200]}")
    out.write_bytes(base64.b64decode(b64))
    return True


def gen(name, prompt, out):
    body = {"contents": [{"parts": [{"text": prompt + STYLE}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    r = httpx.post(f"{config.GEMINI_BASE}/{MODEL}:generateContent", headers=gemini_auth(), json=body, timeout=180)
    r.raise_for_status()
    b64 = _extract_inline_image_b64(r.json())
    if not b64:
        raise RuntimeError(f"{name}: 응답에 그림 없음 {str(r.json())[:200]}")
    out.write_bytes(base64.b64decode(b64))


if __name__ == "__main__":
    load_env()
    key = sys.argv[1]
    d = WT / "assets/templates/haru-shorts/tools/episodes/shorts/bg" / key
    d.mkdir(parents=True, exist_ok=True)
    if "--plate" in sys.argv:
        for name in sys.argv[sys.argv.index("--plate") + 1:]:
            made = make_plate(name, d / f"{name}.png", d / f"{name}_plate.png", LAYERS[key][name]["erase"])  # 실패 1회에 멈춤
            print("plate", name, "made" if made else "skip(이미 있음)")
        sys.exit()
    only = sys.argv[2:]
    made = []
    for name, p in SETS[key].items():
        if only and name not in only:
            continue
        out = d / f"{name}.png"
        if out.exists():
            continue
        gen(name, p, out)   # 실패하면 바로 멈춘다(돈 드는 호출 — 한 번 실패에 원인부터 본다)
        made.append(name)
        print("made", name, out.stat().st_size)
    print(json.dumps({"model": MODEL, "made": made, "usd_each": config.PRICING[MODEL]["image_standard"]}))
