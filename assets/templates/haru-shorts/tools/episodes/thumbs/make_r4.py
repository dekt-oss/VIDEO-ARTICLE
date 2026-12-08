"""R4 섬네일 v2 — 호르무즈 피격 유조선 배경(AI 예상 이미지) + '3개월 만에 4.5배' 크게 + 부제 크게."""
import shutil
from pathlib import Path

from make import HEAD, TAIL, YEL, RED, R1, OUT

HERE = Path(__file__).parent
BG = Path(__file__).resolve().parents[1] / "shorts" / "bg" / "r4" / "hormuz.png"

q3, q4, top = 125900, 562600, 562600
h3, h4 = round(300 * q3 / top), 300
html = HEAD + f"""
<img src="assets/hormuz.png" style="position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover">
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,7,15,.9) 0%,rgba(5,7,15,.75) 30%,rgba(5,7,15,.15) 46%,rgba(5,7,15,.05) 70%,rgba(5,7,15,.6) 88%,rgba(5,7,15,.9) 100%)"></div>
<div class="c" style="top:100px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:175px;font-size:80px">호르무즈 해협 공격으로</div>
<div class="c h1" style="top:270px;font-size:120px">유조선 운임</div>
<div class="c h1" style="top:430px;font-size:140px;line-height:1;color:{YEL};white-space:nowrap"><span style="font-size:64px;color:#fff">3개월 만에 </span>4.5배<span style="font-size:84px;color:#fff"> 상승</span></div>
<div class="c" style="top:680px"><span style="display:inline-block;font-size:72px;font-weight:900;color:#1A1300;background:{YEL};padding:10px 34px;border-radius:20px;box-shadow:0 10px 0 rgba(0,0,0,.5);transform:rotate(-2deg)">누가 돈 벌고, 누가 위기인가?</span></div>
<div style="position:absolute;left:90px;top:880px;width:900px;height:520px;border-radius:28px;background:rgba(10,16,28,.32);border:2px solid rgba(255,255,255,.35)">
  <div style="position:absolute;left:40px;top:26px;font-size:36px;font-weight:800;color:#fff;text-shadow:0 3px 8px #000">초대형 유조선(VLCC) 하루 운임</div>
  <div style="position:absolute;left:120px;bottom:70px;width:200px;height:{h3}px;border-radius:12px 12px 0 0;background:#8A97AE"></div>
  <div style="position:absolute;left:40px;bottom:{70 + h3 + 10}px;width:360px;text-align:center;font-size:52px;font-weight:900;color:#fff;text-shadow:0 3px 10px #000">12.6만 달러</div>
  <div style="position:absolute;left:40px;bottom:20px;width:360px;text-align:center;font-size:34px;font-weight:800;color:#fff;text-shadow:0 3px 8px #000">2026년 3분기</div>
  <div style="position:absolute;left:560px;bottom:70px;width:200px;height:{h4}px;border-radius:12px 12px 0 0;background:{RED};box-shadow:0 0 40px {RED}88"></div>
  <div style="position:absolute;left:480px;bottom:{70 + h4 + 10}px;width:360px;text-align:center;font-size:60px;font-weight:900;color:{YEL};text-shadow:0 3px 10px #000">56.3만 달러</div>
  <div style="position:absolute;left:480px;bottom:20px;width:360px;text-align:center;font-size:34px;font-weight:800;color:#fff;text-shadow:0 3px 8px #000">2026년 4분기</div>
  <svg width="200" height="208" viewBox="0 0 250 260" style="position:absolute;left:372px;top:160px;filter:drop-shadow(0 6px 10px rgba(0,0,0,.7))">
    <line x1="30" y1="235" x2="185" y2="80" stroke="{YEL}" stroke-width="34" stroke-linecap="round"/>
    <polygon points="235,25 218,128 130,42" fill="{YEL}"/></svg>
  <div style="position:absolute;left:120px;top:140px;width:260px;text-align:center;font-size:96px;font-weight:900;color:{YEL};text-shadow:0 4px 10px #000">×4.5</div>
</div>
<div class="c src" style="top:1780px"><span>자료 · 하나증권 운송 리포트(2026.12.03) p1·p2 · 배경은 AI 생성 예상 이미지</span></div>
""" + TAIL

d = OUT / "r4b"
d.mkdir(exist_ok=True)
for sub in ("lib", "fonts"):
    if not (d / "assets" / sub).exists():
        shutil.copytree(R1 / "assets" / sub, d / "assets" / sub)
shutil.copy(BG, d / "assets" / "hormuz.png")
(d / "index.html").write_text(html, encoding="utf-8")
print("ok")
