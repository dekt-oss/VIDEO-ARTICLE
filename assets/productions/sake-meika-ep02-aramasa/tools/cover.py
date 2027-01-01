"""썸네일(1080×1920) — 0원: 그림 API 없이 HTML+SVG, Edge 헤드리스로 찍는다.
문구는 대본 v7 근거 그대로: 사케계의 스티브 잡스(닛케이 2020.10.28) · 빚더미 양조장(닛케이 「債務超過間近」) · 추첨(대사 10).
병 사진: 술째리고 앱 상품 이미지(오사케다 · 사케상자 제공, 앱 DB image_license=REVIEW_REQUIRED) 배경을 오려 씀. 배경: 메이지 신궁 사케 통(Wikimedia Commons, Ilkka Simomaa, CC BY 4.0 — 출처 표기 필수), 흐리게. 피드 4:5 가운데(y 285~1635) 안에 핵심이 다 들어간다.
    python tools/cover.py → deliver/thumbnail.png · thumbnail.jpg · cover_feed_preview.png
"""
import subprocess
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

BOTTLE = '''<svg viewBox="0 0 400 900" width="290" height="652" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#0B2418"/><stop offset="0.28" stop-color="#2F6B4A"/>
      <stop offset="0.5" stop-color="#174A33"/><stop offset="1" stop-color="#07170F"/></linearGradient>
    <linearGradient id="cap" x1="0" x2="1"><stop offset="0" stop-color="#1a1a1a"/><stop offset="0.4" stop-color="#555"/><stop offset="1" stop-color="#111"/></linearGradient>
  </defs>
  <path d="M168 40 L232 40 L232 250 C232 330 330 360 330 470 L330 860 C330 880 316 892 296 892 L104 892 C84 892 70 880 70 860 L70 470 C70 360 168 330 168 250 Z" fill="url(#gl)" stroke="#0a0a0a" stroke-width="4"/>
  <rect x="162" y="18" width="76" height="120" rx="10" fill="url(#cap)"/>
  <path d="M108 500 L108 840" stroke="#fff" stroke-width="16" stroke-linecap="round" opacity="0.22"/>
  <path d="M190 120 L190 240" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0.18"/>
  <rect x="92" y="560" width="216" height="250" rx="8" fill="#F6F1E6"/>
  <text x="200" y="745" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="210" font-style="italic" fill="#C2410C">6</text>
  <text x="200" y="600" text-anchor="middle" font-family="Georgia, serif" font-size="30" font-style="italic" fill="#3A2A1A">No.</text>
</svg>'''

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Wanted Sans'; src: url('../assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }}
@font-face {{ font-family: 'Pretendard'; src: url('../assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ width: 1080px; height: 1920px; overflow: hidden; position: relative; font-family: 'Pretendard'; background: #0B0604; }}
.bg {{ position: absolute; left: -540px; top: 0; height: 1920px; filter: blur(9px) brightness(0.45) saturate(0.8); }}
.shade {{ position: absolute; inset: 0; background: radial-gradient(ellipse 60% 38% at 50% 58%, rgba(251,191,36,0.30) 0%, rgba(120,53,15,0.15) 45%, rgba(0,0,0,0) 70%),
  linear-gradient(180deg, rgba(6,3,2,0.92) 0%, rgba(6,3,2,0.35) 30%, rgba(6,3,2,0.2) 60%, rgba(6,3,2,0.9) 88%); }}
.badge {{ position: absolute; top: 290px; left: 0; right: 0; text-align: center; }}
.badge span {{ display: inline-block; background: #FACC15; color: #1A0E05; font-family: 'Wanted Sans'; font-weight: 800; font-size: 40px; border-radius: 12px; padding: 8px 26px; }}
.t2 {{ position: absolute; top: 350px; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 200px; line-height: 1;
  letter-spacing: -0.05em; color: #fff; -webkit-text-stroke: 6px #1A0E05; paint-order: stroke fill; text-shadow: 0 12px 0 rgba(0,0,0,0.55); }}
.t2 .jp {{ font-family: 'Yu Gothic', 'YuGothic'; font-weight: 700; color: #FDBA74; font-size: 110px; margin-left: 16px; -webkit-text-stroke: 0; }}
.b {{ position: absolute; filter: drop-shadow(0 30px 30px rgba(0,0,0,0.75)); }}
.bs {{ left: 400px; top: 555px; height: 1000px; z-index: 3; filter: drop-shadow(0 0 40px rgba(253,224,71,0.55)) drop-shadow(0 30px 30px rgba(0,0,0,0.75)); }}
.bx {{ left: 640px; top: 700px; height: 800px; transform: rotate(8deg); z-index: 2; }}
.br {{ left: 175px; top: 700px; height: 800px; transform: rotate(-8deg); z-index: 2; }}
.jobs {{ position: absolute; top: 1490px; left: 0; right: 0; text-align: center; z-index: 5; }}
.jobs span {{ display: inline-block; background: #FDE047; color: #1A0E05; font-family: 'Wanted Sans'; font-weight: 800; font-size: 84px; letter-spacing: -0.04em;
  padding: 10px 34px; border: 6px solid #1A0E05; border-radius: 20px; box-shadow: 0 12px 0 rgba(0,0,0,0.5); transform: rotate(-2deg); }}
.tag {{ position: absolute; font-family: 'Wanted Sans'; font-weight: 800; font-size: 44px; padding: 10px 22px; border-radius: 16px;
  border: 5px solid #1A0E05; box-shadow: 0 10px 0 rgba(0,0,0,0.45); white-space: nowrap; z-index: 4; }}
.lot {{ right: 26px; top: 1250px; background: #DC2626; color: #fff; transform: rotate(6deg); }}
.handle {{ position: absolute; top: 1650px; left: 0; right: 0; text-align: center; font-weight: 800; font-size: 32px; color: #E7C9A9; opacity: 0.85; }}
.credit {{ position: absolute; top: 1700px; left: 0; right: 0; text-align: center; font-size: 20px; color: #fff; opacity: 0.55; }}
</style></head><body>
<img class="bg" src="../assets/img/real/barrels.jpg" alt="">
<div class="shade"></div>
<div class="badge"><span>사케 명가 EP.02</span></div>
<div class="t2">아라마사<span class="jp">新政</span></div>
<img class="b br" src="../assets/img/real/no6r_cut.png" alt="">
<img class="b bx" src="../assets/img/real/no6x_cut.png" alt="">
<img class="b bs" src="../assets/img/real/no6s_cut.png" alt="">
<div class="tag lot">추첨해야 사는 술</div>
<div class="jobs"><span>사케계의 스티브 잡스</span></div>
<div class="handle">술째리고 @sooljjerigo</div>
<div class="credit">배경: Ilkka Simomaa · CC BY 4.0 · Wikimedia Commons</div>
</body></html>"""

(root / 'deliver').mkdir(exist_ok=True)
page = root / 'deliver' / '_cover.html'
page.write_text(html, encoding='utf-8')
png = root / 'deliver' / 'thumbnail.png'
subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                '--window-size=1200,2100', '--virtual-time-budget=3000', f'--screenshot={png}', page.as_uri()], check=True)
im = Image.open(png).convert('RGB').crop((0, 0, 1080, 1920))   # 창이 뷰포트보다 커야 잘림 없이 찍힌다
assert im.size == (1080, 1920), im.size
im.save(root / 'deliver' / 'thumbnail.jpg', quality=92)
im.save(root / 'assets' / 'img' / 'thumb_cover.jpg', quality=92)   # 영상 맨 앞 0.5초(scenes.py thumb)
im.crop((0, 285, 1080, 1635)).save(root / 'deliver' / 'cover_feed_preview.png')
print(png, im.size)
