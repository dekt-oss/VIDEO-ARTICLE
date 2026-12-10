"""하이볼 편 썸네일 배경 이미지 3장 생성(운영자 승인 2026-12-07: 제미나이, 3장, 약 $0.12).

모델: gemini-2.5-flash-image (engine/config.py IMAGE_MODEL 기본값, 장당 $0.039).
실패하면 재시도하지 않고 멈춘다(공통 하네스 §2: 돈 드는 호출은 한 번에서 멈춘다).
"""
import base64, json, os, sys, urllib.request, pathlib

MODEL = "gemini-2.5-flash-image"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets/img/gen"
COMMON = ("Photorealistic, shot on a professional camera, vertical 9:16 composition. "
          "Absolutely no text, no letters, no labels, no logos, no brand names anywhere. "
          "Keep the top third of the frame dark and empty for a headline.")
PROMPTS = {
    "a_two_glasses": "Two identical tall highball glasses with ice and sparkling soda side by side on a dark wooden bar counter. "
        "Behind the left glass a plain simple whisky bottle; behind the right glass an ornate heavy crystal decanter of whisky. "
        "Warm amber backlight, visible rising bubbles, moody premium bar atmosphere. " + COMMON,
    "b_pour": "Close-up of golden whisky being poured into a tall highball glass packed with clear ice and fizzing soda water, "
        "liquid swirling, tiny bubbles sparkling, dramatic dark background with warm rim light. " + COMMON,
    "c_price_tag": "A single tall whisky highball glass with ice and sparkling soda on a dark bar counter, "
        "a blank cream paper price tag tied to the glass with a thin string, tag is completely blank, "
        "shallow depth of field, warm amber bokeh lights. " + COMMON,
}

def gen(name, prompt):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    for p in d["candidates"][0]["content"]["parts"]:
        if "inlineData" in p:
            path = OUT / f"{name}.png"
            path.write_bytes(base64.b64decode(p["inlineData"]["data"]))
            print("saved", path.name, d.get("usageMetadata", {}).get("totalTokenCount"))
            return
    raise RuntimeError(f"{name}: 이미지 없음 {json.dumps(d)[:300]}")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, p in PROMPTS.items():
        if (OUT / f"{n}.png").exists():
            print("skip", n); continue
        try:
            gen(n, p)
        except Exception as e:
            print("FAILED", n, str(e)[:300]); sys.exit(1)
