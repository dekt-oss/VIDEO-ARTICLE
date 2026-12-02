"""쇼츠 첫 화면 시안 2차 — AI 사진 없이 글자·인포그래픽만. A=처음처럼 심플(남색), B=숫자 폭탄(검정 단말).
한국 증시 색: 오름=빨강, 내림=파랑. 숫자는 대본에 있는 것만. 핵심은 y 100~1150 안(그 아래는 자막·캐릭터 자리).
python build_cover_mock2.py → shorts/cover/mock2/*.png"""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "shorts/cover/mock2"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
UP, DN, Y, G = "#FF4D5E", "#4DA3FF", "#FFD23F", "#3DDC97"

CSS = """
@font-face{font-family:P;src:url("fonts/Pretendard-Black.otf");font-weight:900}
@font-face{font-family:P;src:url("fonts/Pretendard-ExtraBold.otf");font-weight:800}
@font-face{font-family:P;src:url("fonts/Pretendard-Bold.otf");font-weight:700}
html,body{margin:0;width:1080px;height:1920px;overflow:hidden}
*{box-sizing:border-box}
#r{position:absolute;inset:0;font-family:P;font-weight:900;letter-spacing:-.035em;color:#fff;overflow:hidden}
.a{position:absolute} .c{left:0;right:0;text-align:center}
.tag{display:inline-block;font:800 38px P;padding:10px 26px;border-radius:14px}
.card{background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.10);border-radius:36px}
.lab{white-space:nowrap;font:700 40px P;color:#9fb0c8;letter-spacing:-.02em}
.mono{font-variant-numeric:tabular-nums}
"""
NAVY = "background:radial-gradient(ellipse at 50% 30%,#1d2b47 0%,#0d1526 60%,#080d18 100%)"
TERM = "background:#04060a"


def page(bg, body):
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div id="r" style="{bg}">{body}</div></body></html>'


def line(w, h, vals, color, label_last=True):
    lo, hi = min(vals), max(vals)
    xy = [(30 + i * (w - 60) / (len(vals) - 1), 30 + (hi - v) / (hi - lo) * (h - 60)) for i, v in enumerate(vals)]
    pts = " ".join(f"{x:.0f},{y:.0f}" for x, y in xy)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><polyline points="{pts}" fill="none" stroke="{color}" '
            f'stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>'
            + "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="12" fill="{color}"/>' for x, y in xy) + "</svg>")


# ---------- A: 처음처럼 심플 ----------
def a_w1():
    return page(NAVY, f"""
<div class="a c" style="top:140px"><span class="tag" style="background:{G};color:#05301d">이번 주 증권사 공통 의견 · 11월 넷째 주</span></div>
<div class="a c" style="top:240px;font-size:112px;line-height:1.12">주가는 빠졌는데<br><span style="color:{Y}">수출은 폭발?</span></div>
<div class="a card" style="left:60px;width:465px;top:560px;height:470px;padding:44px 0;text-align:center">
 <div class="lab">코스피 · 11월 25일</div>
 <div class="mono" style="font-size:100px;color:{DN};margin-top:40px">−6.16%</div>
 <div style="font-size:90px;color:{DN};margin-top:10px">↓</div></div>
<div class="a card" style="left:555px;width:465px;top:560px;height:470px;padding:44px 0;text-align:center;border-color:{UP}66;background:rgba(255,77,94,.08)">
 <div class="lab">메모리 수출 · 1년 전보다</div>
 <div class="mono" style="font-size:100px;color:{UP};margin-top:40px">+232%</div>
 <div style="font-size:90px;color:{UP};margin-top:10px">↑</div></div>
<div class="a c lab" style="top:1060px;font-size:36px">수출: 11월 1~20일 기준</div>""")


def a_w2():
    return page(NAVY, f"""
<div class="a c" style="top:140px"><span class="tag" style="background:{Y};color:#3a2d00">이번 주 증권사 공통 의견 · 11월 넷째 주</span></div>
<div class="a c" style="top:240px;font-size:112px;line-height:1.12">금리 또 올렸다<br><span style="color:{Y}">폭락장에 버틴 곳은?</span></div>
<div class="a card" style="left:60px;right:60px;top:540px;height:210px;display:flex;align-items:center;justify-content:center;gap:30px">
 <div class="lab" style="font-size:44px">기준금리</div>
 <div class="mono" style="font-size:84px;color:#9fb0c8">3.00%</div>
 <div style="font-size:80px;color:{UP}">→</div>
 <div class="mono" style="font-size:96px;color:{UP}">3.25%</div></div>
<div class="a card" style="left:60px;right:60px;top:780px;height:330px;padding:34px 50px">
 <div class="lab" style="margin-bottom:26px">11월 셋째 주 하락폭</div>
 <div style="display:flex;align-items:center;gap:24px;margin-bottom:22px"><div class="lab" style="width:150px;color:#fff">코스피</div>
  <div style="height:70px;width:600px;background:{DN};border-radius:14px"></div><div class="mono" style="font-size:66px;color:{DN}">−7.9%</div></div>
 <div style="display:flex;align-items:center;gap:24px"><div class="lab" style="width:150px;color:#fff">은행주</div>
  <div style="height:70px;width:220px;background:{Y};border-radius:14px"></div><div class="mono" style="font-size:66px;color:{Y}">−2.9%</div></div></div>""")


# ---------- B: 숫자 폭탄 ----------
GRID = ('<div class="a" style="inset:0;background-image:linear-gradient(rgba(255,255,255,.045) 2px,transparent 2px),'
        'linear-gradient(90deg,rgba(255,255,255,.045) 2px,transparent 2px);background-size:90px 90px"></div>')


def b_w1():
    return page(TERM, GRID + f"""
<div class="a" style="left:0;right:0;top:200px;height:440px;opacity:.28">{line(1080, 440, [4708, 5006, 4697], DN)}</div>
<div class="a c lab" style="top:150px;font-size:44px;color:#c9d3e3">코스피 · 11월 25일 하루</div>
<div class="a c mono" style="top:230px;font-size:236px;line-height:1;color:{DN};text-shadow:0 0 60px {DN}88">−6.16%</div>
<div class="a c" style="top:600px"><span style="font-size:84px;background:#fff;color:#04060a;padding:4px 44px;border-radius:20px">근데</span></div>
<div class="a c lab" style="top:770px;font-size:44px;color:#c9d3e3">메모리 수출 · 1년 전보다</div>
<div class="a c mono" style="top:840px;font-size:236px;line-height:1;color:{UP};text-shadow:0 0 60px {UP}88">+232%</div>
<div class="a c lab" style="top:1160px;font-size:32px;color:#6f7c90">수출은 11월 1~20일 · 자료: 증권사 리포트·관세청</div>""")


def b_w2():
    return page(TERM, GRID + f"""
<div class="a c lab" style="top:150px;font-size:44px;color:#c9d3e3">한국은행 기준금리 · 11월 26일 또 인상</div>
<div class="a c mono" style="top:230px;font-size:236px;line-height:1;color:{UP};text-shadow:0 0 60px {UP}88">3.25%</div>
<div class="a c" style="top:600px"><span style="font-size:84px;background:#fff;color:#04060a;padding:4px 44px;border-radius:20px">근데</span></div>
<div class="a c lab" style="top:770px;font-size:44px;color:#c9d3e3">코스피 −7.9% 빠질 때 은행주는</div>
<div class="a c mono" style="top:840px;font-size:236px;line-height:1;color:{Y};text-shadow:0 0 60px {Y}88">−2.9%</div>
<div class="a c lab" style="top:1160px;font-size:32px;color:#6f7c90">11월 셋째 주 · 자료: 증권사 리포트·한국은행</div>""")


def shoot(name, html):
    f = OUT / f"{name}.html"
    f.write_text(html, encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--screenshot={OUT / (name + '.png')}", "--window-size=1080,1920", "--virtual-time-budget=3000", f.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    (OUT / "fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf"):
        shutil.copy(HERE / "shorts/w1/assets/fonts" / f, OUT / "fonts" / f)
    for n, fn in (("A_w1", a_w1), ("A_w2", a_w2), ("B_w1", b_w1), ("B_w2", b_w2)):
        shoot(n, fn())
        print(n)
