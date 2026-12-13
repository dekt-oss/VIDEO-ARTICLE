"""삼성증권 2편(코스피 2027 · 현대차 로봇) 섬네일 — R4 섬네일 양식(실사 배경 + 큰 제목 + 노란 숫자 + 스티커 + 막대 카드).
정지 HTML → hyperframes snapshot 으로 PNG. 숫자는 전부 docs/scripts/haru_samsung_*.json fact_sheet 원문에서.
python make_samsung.py   → outputs/haru_thumbs/<편>/index.html  (그다음 npx hyperframes snapshot <폴더> --at 0.5 --no-end)
"""
import shutil
from pathlib import Path

WT = Path(__file__).resolve().parents[6]   # thumbs→episodes→tools→haru-shorts→templates→assets→저장소
OUT = WT / "outputs" / "haru_thumbs"
BG = WT / "outputs" / "haru_bg"
YEL, RED = "#FFD23F", "#FF4D5E"

HEAD = """<!doctype html><html lang="ko"><head><meta charset="utf-8"/>
<script src="assets/gsap.min.js"></script><style>
@font-face { font-family:"P"; src:url("assets/Pretendard-Black.otf"); font-weight:900; }
@font-face { font-family:"P"; src:url("assets/Pretendard-ExtraBold.otf"); font-weight:800; }
html,body { margin:0; background:#05070F; }
#root { position:absolute; inset:0; width:1080px; height:1920px; overflow:hidden; font-family:"P"; color:#fff; background:#05070F; }
.c { position:absolute; left:0; width:1080px; text-align:center; }
.tg { display:inline-block; font-size:36px; font-weight:800; padding:8px 22px; border-radius:10px; background:#E8202E; }
.h1 { font-weight:900; letter-spacing:-2px; text-shadow:0 6px 0 rgba(0,0,0,.6); }
.src { font-size:28px; font-weight:700; color:#C9D4E5; } .src span { background:#05070FCC; padding:8px 18px; border-radius:10px; }
.lb { position:absolute; text-align:center; font-weight:800; color:#fff; text-shadow:0 3px 8px #000; }
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1080" data-height="1920">
"""
TAIL = """</div><script>
const tl = gsap.timeline({paused:true}); tl.set({}, {}, 1);
window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl;
</script></body></html>"""
SHADE = ('<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,7,15,.92) 0%,rgba(5,7,15,.78) 30%,'
         'rgba(5,7,15,.2) 46%,rgba(5,7,15,.1) 70%,rgba(5,7,15,.65) 88%,rgba(5,7,15,.92) 100%)"></div>')


def bars(items, top_value, card_title, x0=120, gap=0, w=180, hmax=300):
    """items: [(라벨, 값 글자, 수치, 강조?)] — 막대 높이는 수치 비례(0 은 바닥선만)."""
    step = gap or (840 - w) // max(1, len(items) - 1)
    out = f'<div style="position:absolute;left:40px;top:26px;font-size:36px;font-weight:800;color:#fff;text-shadow:0 3px 8px #000">{card_title}</div>'
    for i, (lab, txt, v, hi) in enumerate(items):
        x, h = x0 + i * step - 40, max(8, round(hmax * v / top_value))
        col = RED if hi else "#8A97AE"
        glow = f";box-shadow:0 0 40px {RED}88" if hi else ""
        out += (f'<div style="position:absolute;left:{x}px;bottom:70px;width:{w}px;height:{h}px;border-radius:12px 12px 0 0;background:{col}{glow}"></div>'
                f'<div class="lb" style="left:{x - 60}px;bottom:{80 + h}px;width:{w + 120}px;font-size:{60 if hi else 50}px;font-weight:900;color:{YEL if hi else "#fff"}">{txt}</div>'
                f'<div class="lb" style="left:{x - 60}px;bottom:20px;width:{w + 120}px;font-size:34px">{lab}</div>')
    return f'<div style="position:absolute;left:90px;top:880px;width:900px;height:520px;border-radius:28px;background:rgba(10,16,28,.42);border:2px solid rgba(255,255,255,.35)">{out}</div>'


EPS = {
    # k_band(p2) 밴드 5,000~8,500 · k_eps(p19) KOSPI200 2028년 영업이익 추정 1,227조원 → 1,563조원(27% 상향)
    "kospi27": ("haru_samsung_kospi27/trading.png", f"""
<div class="c" style="top:100px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:175px;font-size:84px">삼성증권이 본 2027 코스피</div>
<div class="c h1" style="top:300px;font-size:150px;line-height:1;color:{YEL};white-space:nowrap">5,000<span style="color:#fff">~</span>8,500</div>
<div class="c" style="top:500px;font-size:64px;font-weight:900;text-shadow:0 5px 0 rgba(0,0,0,.6)">앞은 낮고, 뒤는 높다</div>
<div class="c" style="top:660px"><span style="display:inline-block;font-size:68px;font-weight:900;color:#1A1300;background:{YEL};padding:10px 34px;border-radius:20px;box-shadow:0 10px 0 rgba(0,0,0,.5);transform:rotate(-2deg)">이익 전망 27%↑, 주가는 아직?</span></div>
{bars([("지수 고점 때", "1,227조원", 1227, False), ("지금 추정", "1,563조원", 1563, True)], 1563, "코스피200 2028년 영업이익 추정", x0=200, gap=440, w=200)}
<div class="lb" style="left:450px;top:1190px;width:240px;font-size:70px;font-weight:900;color:{YEL}">+27%</div>
<div class="c src" style="top:1780px"><span>자료 · 삼성증권 2027 주식시장 전망(2026.11.30) p2·p19 · 배경은 AI 이미지</span></div>
"""),
    # h_soon(p3) 로봇 업계 전망 10년 이상 → 1~3년 내 · h_future(p2) 2027년 말 1만 대 · h_prod(p11) 2028년 이후 연 3만 대
    #   80/48/0%(p8)는 오픈AI 아스트라 성적이라 현대차 섬네일에 쓰지 않는다.
    "hmc_robot": ("haru_samsung_hmc_robot/factory.png", f"""
<div class="c" style="top:100px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:175px;font-size:96px">로봇 상용화 전망</div>
<div class="c h1" style="top:300px;font-size:76px;white-space:nowrap"><s style="color:#AEB8C8;text-decoration-color:{RED};text-decoration-thickness:10px">10년 이상</s> → </div>
<div class="c h1" style="top:390px;font-size:170px;line-height:1;color:{YEL};white-space:nowrap">1~3년 내</div>
<div class="c" style="top:640px"><span style="display:inline-block;font-size:68px;font-weight:900;color:#1A1300;background:{YEL};padding:10px 34px;border-radius:20px;box-shadow:0 10px 0 rgba(0,0,0,.5);transform:rotate(-2deg)">현대차 로봇, 진짜 곧 나온다?</span></div>
{bars([("2027년 말 채비", "1만 대", 1, False), ("2028년 이후", "연 3만 대", 3, True)], 3, "현대차그룹 아틀라스 생산 (리포트 예상)", x0=200, gap=440, w=200)}
<div class="c src" style="top:1780px"><span>자료 · 삼성증권 자동차 리포트(2026.12.03) p2·p3·p11 · 배경은 AI 이미지</span></div>
"""),
}

if __name__ == "__main__":
    lib = WT / "assets" / "templates" / "haru-shorts" / "tools" / "korea-v3" / "assets" / "lib" / "gsap.min.js"
    for name, (bg, body) in EPS.items():
        d = OUT / name
        (d / "assets").mkdir(parents=True, exist_ok=True)
        for f in ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf"):
            shutil.copy(WT / "assets" / "fonts" / f, d / "assets" / f)
        shutil.copy(lib, d / "assets" / "gsap.min.js")
        shutil.copy(BG / bg, d / "assets" / "bg.png")
        img = '<img src="assets/bg.png" style="position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover">'
        (d / "index.html").write_text(HEAD + img + SHADE + body + TAIL, encoding="utf-8")
        print("ok", d)
