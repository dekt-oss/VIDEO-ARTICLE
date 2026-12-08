"""R3(우주 AI 데이터센터)·R4(유조선 운임) 섬네일 — 정지 HTML → hyperframes snapshot 으로 PNG."""
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
R1 = Path(__file__).resolve().parents[1] / "shorts" / "r1"
OUT = Path(__file__).resolve().parents[1] / "shorts" / "thumbs"   # 작업 폴더(커밋 안 됨)
YEL, RED, BLU, GRN = "#FFD23F", "#FF4D5E", "#4EA8FF", "#2BD67B"

HEAD = """<!doctype html><html lang="ko"><head><meta charset="utf-8"/>
<script src="assets/lib/gsap.min.js"></script><style>
@font-face { font-family:"P"; src:url("assets/fonts/Pretendard-Black.otf"); font-weight:900; }
@font-face { font-family:"P"; src:url("assets/fonts/Pretendard-ExtraBold.otf"); font-weight:800; }
@font-face { font-family:"P"; src:url("assets/fonts/Pretendard-Bold.otf"); font-weight:700; }
html,body { margin:0; background:#05070F; }
#root { position:absolute; inset:0; width:1080px; height:1920px; overflow:hidden; font-family:"P"; color:#fff; background:#05070F; }
.c { position:absolute; left:0; width:1080px; text-align:center; }
.tg { display:inline-block; font-size:36px; font-weight:800; padding:8px 22px; border-radius:10px; background:#E8202E; }
.h1 { font-weight:900; letter-spacing:-2px; text-shadow:0 6px 0 rgba(0,0,0,.6); }
.st { position:absolute; white-space:nowrap; padding:12px 26px; border-radius:16px; font-size:46px; font-weight:900; box-shadow:0 8px 0 rgba(0,0,0,.5); }
.src { font-size:28px; font-weight:700; color:#C9D4E5; } .src span { background:#05070FCC; padding:8px 18px; border-radius:10px; }
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1080" data-height="1920">
"""
TAIL = """</div><script>
const tl = gsap.timeline({paused:true}); tl.set({}, {}, 1);
window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl;
</script></body></html>"""


def stars(n=90, w=1080, h=1920, seed=7):
    r = random.Random(seed)
    return "".join(f'<circle cx="{r.randint(0, w)}" cy="{r.randint(0, h)}" r="{r.choice([1, 1, 1.5, 2])}" fill="#fff" opacity="{r.uniform(.25, .8):.2f}"/>' for _ in range(n))


def panel(x, y, w, h, cols, rows):
    cw, rh = w / cols, h / rows
    cells = "".join(f'<rect x="{x + i * cw + 2:.1f}" y="{y + j * rh + 2:.1f}" width="{cw - 4:.1f}" height="{rh - 4:.1f}" fill="url(#cell)"/>'
                    for i in range(cols) for j in range(rows))
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#0A1A3A" stroke="#8FB6FF" stroke-width="3"/>{cells}'


def satellite(cx, cy, s=1.0):
    W, H = 360 * s, 120 * s
    body_w, body_h = 130 * s, 170 * s
    return f"""
<g>
  <rect x="{cx - body_w / 2 - W - 20 * s}" y="{cy - 4 * s}" width="{W + 20 * s}" height="{8 * s}" fill="#9AA7BD"/>
  <rect x="{cx + body_w / 2}" y="{cy - 4 * s}" width="{W + 20 * s}" height="{8 * s}" fill="#9AA7BD"/>
  {panel(cx - body_w / 2 - W - 20 * s, cy - H / 2, W, H, 8, 3)}
  {panel(cx + body_w / 2 + 20 * s, cy - H / 2, W, H, 8, 3)}
  <rect x="{cx - 40 * s}" y="{cy + body_h / 2 - 10 * s}" width="{80 * s}" height="{120 * s}" fill="#E8EEF7" opacity=".9"/>
  <g stroke="#B8C4D6" stroke-width="{3 * s}">{''.join(f'<line x1="{cx - 40 * s}" y1="{cy + body_h / 2 + k * 22 * s}" x2="{cx + 40 * s}" y2="{cy + body_h / 2 + k * 22 * s}"/>' for k in range(1, 5))}</g>
  <rect x="{cx - body_w / 2}" y="{cy - body_h / 2}" width="{body_w}" height="{body_h}" rx="{14 * s}" fill="#2A3448" stroke="#C9D4E5" stroke-width="{4 * s}"/>
  <rect x="{cx - 42 * s}" y="{cy - 42 * s}" width="{84 * s}" height="{84 * s}" rx="{8 * s}" fill="{YEL}"/>
  <g stroke="{YEL}" stroke-width="{5 * s}">{''.join(f'<line x1="{cx - 42 * s + k * 21 * s}" y1="{cy - 58 * s}" x2="{cx - 42 * s + k * 21 * s}" y2="{cy - 42 * s}"/><line x1="{cx - 42 * s + k * 21 * s}" y1="{cy + 42 * s}" x2="{cx - 42 * s + k * 21 * s}" y2="{cy + 58 * s}"/>' for k in range(1, 4))}</g>
  <text x="{cx}" y="{cy + 13 * s}" text-anchor="middle" font-family="P" font-weight="900" font-size="{36 * s}" fill="#1A1300">GPU</text>
</g>"""


DEFS = """<defs>
  <radialGradient id="ocean" cx="45%" cy="25%" r="75%"><stop offset="0" stop-color="#3D9BE9"/><stop offset=".5" stop-color="#1D5FB0"/><stop offset="1" stop-color="#08214A"/></radialGradient>
  <radialGradient id="shade" cx="30%" cy="15%" r="90%"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".65"/></radialGradient>
  <radialGradient id="atmo" cx="50%" cy="50%" r="50%"><stop offset=".93" stop-color="#7FD3FF" stop-opacity="0"/><stop offset=".965" stop-color="#7FD3FF" stop-opacity=".55"/><stop offset="1" stop-color="#7FD3FF" stop-opacity="0"/></radialGradient>
  <linearGradient id="land" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5DAE52"/><stop offset=".6" stop-color="#3F8A3C"/><stop offset="1" stop-color="#8A7A4A"/></linearGradient>
  <linearGradient id="cell" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2F6BFF"/><stop offset="1" stop-color="#173C9E"/></linearGradient>
  <radialGradient id="sun" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#FFF6C9"/><stop offset=".3" stop-color="#FFD23F" stop-opacity=".9"/><stop offset="1" stop-color="#FFD23F" stop-opacity="0"/></radialGradient>
  <filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
</defs>"""


def earth(cx=540, cy=1760, r=780):
    """대륙·구름·대기 띠가 있는 지구 윗부분(손으로 그린 대륙 — 실제 지도 아님)."""
    lands = [
        "M120 1130 C 200 1060, 330 1050, 380 1110 C 430 1090, 470 1140, 430 1190 C 470 1240, 400 1300, 330 1280 C 280 1330, 200 1320, 170 1270 C 110 1260, 80 1190, 120 1130 Z",
        "M560 1040 C 640 1010, 760 1020, 820 1060 C 900 1050, 980 1100, 950 1160 C 1000 1210, 940 1260, 870 1240 C 830 1290, 740 1290, 700 1240 C 630 1250, 580 1200, 600 1160 C 540 1130, 520 1070, 560 1040 Z",
        "M820 1300 C 860 1280, 900 1300, 905 1340 C 930 1380, 890 1420, 850 1400 C 810 1410, 790 1360, 820 1300 Z",
        "M260 1420 C 330 1390, 420 1410, 440 1470 C 470 1530, 400 1580, 330 1560 C 270 1580, 220 1520, 240 1480 C 220 1450, 230 1430, 260 1420 Z",
        "M600 1440 C 680 1420, 760 1450, 760 1510 C 790 1560, 720 1600, 660 1580 C 600 1590, 570 1540, 590 1500 Z",
    ]
    clouds = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#fff" opacity=".55" filter="url(#soft)"/>'
                     for x, y, rx, ry in [(250, 1080, 130, 16), (480, 1060, 90, 12), (760, 1130, 150, 18), (150, 1350, 110, 14),
                                          (520, 1330, 170, 18), (900, 1420, 120, 14), (380, 1520, 140, 16), (720, 1620, 160, 18)])
    return f"""
  <circle cx="{cx}" cy="{cy}" r="{r + 40}" fill="url(#atmo)"/>
  <clipPath id="eclip"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
  <g clip-path="url(#eclip)">
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#ocean)"/>
    {''.join(f'<path d="{d}" fill="url(#land)"/>' for d in lands)}
    {clouds}
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#shade)"/>
  </g>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#9FE0FF" stroke-width="4" opacity=".6"/>"""


def ring(ring_y=1180):
    dots = "".join(f'<circle cx="{60 + k * 32}" cy="{ring_y - 160 * (1 - ((60 + k * 32 - 540) / 560) ** 2):.0f}" r="5" fill="#E6F2FF"/>' for k in range(31))
    return f'<path d="M -20 {ring_y} Q 540 {ring_y - 330} 1100 {ring_y}" fill="none" stroke="#CFE6FF" stroke-width="3" stroke-dasharray="4 10" opacity=".8"/>{dots}'


def seoul_card(x, y):
    seoul = "M40 70 C 60 20, 140 10, 180 40 C 220 20, 270 50, 250 100 C 280 140, 230 190, 170 175 C 120 200, 50 180, 45 140 C 10 120, 20 90, 40 70 Z"
    return f"""<div style="position:absolute;left:{x}px;top:{y}px;width:540px;height:310px;border-radius:24px;background:#0F1A2EEE;border:3px solid #2B3E5E">
  <svg width="540" height="310" viewBox="0 0 540 310">
    <g transform="translate(20,40) scale(.75)"><path d="{seoul}" fill="#2BD67B" opacity=".9"/></g>
    <text x="125" y="235" text-anchor="middle" font-family="P" font-weight="900" font-size="32" fill="#fff">서울 605㎢</text>
    <text x="262" y="135" text-anchor="middle" font-family="P" font-weight="900" font-size="54" fill="{YEL}">≈</text>
    <g transform="translate(320,48)">{panel(0, 0, 175, 130, 5, 4)}</g>
    <text x="408" y="235" text-anchor="middle" font-family="P" font-weight="900" font-size="32" fill="#fff">우주 패널 600㎢</text>
    <text x="270" y="290" text-anchor="middle" font-family="P" font-weight="700" font-size="22" fill="#8C9AB3">상상 계산 · 위성 100만 기 전부 올라갈 때</text>
  </svg></div>"""


def r3():
    return HEAD + f"""
<svg style="position:absolute;inset:0" width="1080" height="1920">{DEFS}{stars()}
  <circle cx="930" cy="640" r="190" fill="url(#sun)"/>
  {earth()}
  {ring(1150)}
  {satellite(540, 840, 1.0)}
</svg>
<div class="c" style="top:140px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:225px;font-size:92px;line-height:1.14">하늘에 <span style="color:{YEL}">서울만 한</span><br>AI 데이터센터가 뜬다</div>
<div class="c" style="top:470px;font-size:42px;font-weight:800;color:#AFC3E0">엔비디아 × 스페이스X · 전기는 전부 태양광</div>
<div class="st" style="left:40px;top:1100px;font-size:84px;padding:18px 36px;border-radius:22px;background:{YEL};color:#231a00;transform:rotate(-5deg);box-shadow:0 12px 0 rgba(0,0,0,.55)">위성 100만 기 승인</div>
{seoul_card(500, 1300)}
<div class="c src" style="top:1680px"><span>자료 · 유진투자증권 우주 리포트(2026.12.04) p1·p2 · 면적은 채널 계산</span></div>
""" + TAIL


def tanker(x, y, s=1.0):
    """VLCC 옆모습 — 긴 선체 + 선미 브리지."""
    L, Hh = 700 * s, 90 * s
    return f"""<g>
  <path d="M{x} {y} L{x + L} {y} L{x + L - 40 * s} {y + Hh} L{x + 30 * s} {y + Hh} Z" fill="#1E2633" stroke="#3A475C" stroke-width="3"/>
  <path d="M{x + 12 * s} {y + Hh * .55} L{x + L - 18 * s} {y + Hh * .55} L{x + L - 40 * s} {y + Hh} L{x + 30 * s} {y + Hh} Z" fill="#B23A3A"/>
  <rect x="{x + 30 * s}" y="{y - 90 * s}" width="{110 * s}" height="{90 * s}" fill="#E8EEF7"/>
  <rect x="{x + 45 * s}" y="{y - 75 * s}" width="{80 * s}" height="{14 * s}" fill="#2A3448"/>
  <rect x="{x + 70 * s}" y="{y - 130 * s}" width="{24 * s}" height="{40 * s}" fill="{RED}"/>
  {''.join(f'<rect x="{x + (190 + k * 60) * s}" y="{y - 14 * s}" width="{40 * s}" height="{14 * s}" fill="#4A5870"/>' for k in range(8))}
</g>"""


def r4():
    data = [("초대형 VLCC", 125900, 562600, "×4.5", RED), ("중형 Suezmax", 101500, 324300, "×3.2", "#C9D4E5"), ("소형 LR2", 68300, 190800, "×2.8", "#C9D4E5")]
    top, base_y, max_h = 562600, 1210, 520
    bars = ""
    for i, (name, q3, q4, mult, col) in enumerate(data):
        x0 = 120 + i * 300
        h3, h4 = round(max_h * q3 / top), round(max_h * q4 / top)
        hot = i == 0
        glow = ' style="filter:drop-shadow(0 0 24px #FF4D5E88)"' if hot else ""
        bars += (f'<rect x="{x0}" y="{base_y - h3}" width="100" height="{h3}" rx="8" fill="#3A4A66"/>'
                 f'<rect x="{x0 + 112}" y="{base_y - h4}" width="100" height="{h4}" rx="8" fill="{RED if hot else "#7F8FA9"}"{glow}/>'
                 f'<text x="{x0 + 50}" y="{base_y - h3 - 14}" text-anchor="middle" font-family="P" font-weight="800" font-size="26" fill="#9FB0C8">{q3:,}</text>'
                 f'<text x="{x0 + 162}" y="{base_y - h4 - 14}" text-anchor="middle" font-family="P" font-weight="900" font-size="{34 if hot else 26}" fill="{YEL if hot else "#fff"}">{q4:,}</text>'
                 f'<text x="{x0 + 106}" y="{base_y + 48}" text-anchor="middle" font-family="P" font-weight="900" font-size="32" fill="{"#fff" if hot else "#AFC3E0"}">{name}</text>'
                 f'<text x="{x0 + 106}" y="{base_y + 96}" text-anchor="middle" font-family="P" font-weight="900" font-size="{44 if hot else 34}" fill="{col}">{mult}</text>')
    legend = (f'<rect x="640" y="600" width="26" height="26" rx="4" fill="#3A4A66"/><text x="676" y="622" font-family="P" font-weight="800" font-size="26" fill="#AFC3E0">3분기</text>'
              f'<rect x="770" y="600" width="26" height="26" rx="4" fill="{RED}"/><text x="806" y="622" font-family="P" font-weight="800" font-size="26" fill="#AFC3E0">4분기</text>')
    waves = "".join(f'<path d="M0 {1700 + k * 40} Q 135 {1685 + k * 40} 270 {1700 + k * 40} T 540 {1700 + k * 40} T 810 {1700 + k * 40} T 1080 {1700 + k * 40}" fill="none" stroke="#2B5C8F" stroke-width="3" opacity="{.6 - k * .1:.1f}"/>' for k in range(5))
    return HEAD + f"""
<div style="position:absolute;left:0;top:1660px;width:1080px;height:260px;background:linear-gradient(#0E2C4D,#06142A)"></div>
<div style="position:absolute;left:60px;top:560px;width:960px;height:800px;border-radius:28px;background:#0F1726;border:2px solid #22314C"></div>
<svg style="position:absolute;inset:0" width="1080" height="1920">{DEFS}
  <text x="100" y="625" font-family="P" font-weight="800" font-size="32" fill="#C9D4E5">유조선 하루 운임($)</text>
  {legend}
  {''.join(f'<line x1="100" y1="{base_y - g * 130}" x2="980" y2="{base_y - g * 130}" stroke="#1E2B44" stroke-width="2"/>' for g in range(4))}
  {bars}
  {waves}
  {tanker(190, 1600, 1.0)}
</svg>
<div class="c" style="top:140px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:225px;font-size:104px;line-height:1.12">유조선 운임<br><span style="color:{RED}">석 달 만에 4.5배</span></div>
<div class="c" style="top:480px;font-size:44px;font-weight:800;color:#AFC3E0">누가 돈 벌고, 누가 떠안나?</div>
<div class="st" style="left:600px;top:700px;font-size:56px;background:{YEL};color:#231a00;transform:rotate(6deg)">+347%</div>
<div class="c src" style="top:1820px"><span>자료 · 하나증권 운송 리포트(2026.12.03) p1·p2 · 프론트라인 분기 평균 계약운임</span></div>
""" + TAIL


for name, html in (("r3", r3()), ("r4", r4())):
    d = OUT / name
    d.mkdir(exist_ok=True)
    for sub in ("lib", "fonts"):
        if not (d / "assets" / sub).exists():
            shutil.copytree(R1 / "assets" / sub, d / "assets" / sub)
    (d / "index.html").write_text(html, encoding="utf-8")
print("ok", file=sys.stderr)
