"""썸네일(1080×1920) — 0원: 그림 API 없이 HTML+SVG, Edge 헤드리스로 찍는다.
문구는 대본 v7 근거 그대로: 사케계의 스티브 잡스(닛케이 2020.10.28) · 빚더미 양조장(닛케이 「債務超過間近」) · 추첨(대사 10).
병 사진: 술째리고 앱 상품 이미지(오사케다 · 사케상자 제공, 앱 DB image_license=REVIEW_REQUIRED) 배경을 오려 씀. 배경 실사: 아키타 밤거리 「清酒 新政 アラマサ」 간판(Wikimedia Commons, over hilowsee, CC BY-SA 2.0 — 출처 표기 필수). 피드 4:5 가운데(y 285~1635) 안에 핵심이 다 들어간다.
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
body {{ width: 1080px; height: 1920px; overflow: hidden; position: relative; font-family: 'Pretendard';
  background: radial-gradient(ellipse 70% 45% at 50% 58%, #7A2E0C 0%, #3A1606 40%, #120804 75%, #070302 100%); }}
.six {{ position: absolute; left: 0; right: 0; top: 470px; text-align: center; font-family: Georgia, serif; font-style: italic;
  font-size: 1050px; line-height: 1; color: #F59E0B; opacity: 0.16; filter: blur(2px); }}
.rays {{ position: absolute; left: 50%; top: 1080px; width: 1600px; height: 1600px; margin: -800px 0 0 -800px;
  background: repeating-conic-gradient(rgba(253,224,71,0.07) 0deg 6deg, transparent 6deg 18deg);
  -webkit-mask: radial-gradient(circle, #000 0%, transparent 62%); }}
.photo {{ position: absolute; left: -135px; top: 505px; width: 1600px; height: 1200px; }}   /* 원본 크기 그대로: 간판(원본 y 180~370)이 화면 y 700~890 */
.shade {{ position: absolute; inset: 0; background: linear-gradient(180deg, #070302 0%, #070302 25%, rgba(7,3,2,0.4) 30%, rgba(7,3,2,0) 34%, rgba(7,3,2,0) 50%, rgba(7,3,2,0.55) 62%, rgba(7,3,2,0.9) 74%, #070302 88%); }}
.credit {{ position: absolute; top: 1708px; left: 0; right: 0; text-align: center; font-size: 20px; color: #fff; opacity: 0.6; font-family: 'Pretendard'; }}
.glow {{ position: absolute; left: 140px; top: 800px; width: 800px; height: 800px; border-radius: 50%; background: radial-gradient(circle, rgba(251,191,36,0.55) 0%, rgba(234,88,12,0.25) 40%, transparent 70%); }}
.bs {{ position: absolute; left: 360px; top: 870px; height: 625px; filter: drop-shadow(0 0 28px rgba(253,224,71,0.55)) drop-shadow(0 30px 30px rgba(0,0,0,0.7)); transform: rotate(-4deg); }}
.bx {{ position: absolute; left: 545px; top: 950px; height: 530px; filter: drop-shadow(0 0 22px rgba(244,114,182,0.5)) drop-shadow(0 24px 24px rgba(0,0,0,0.7)); transform: rotate(9deg); }}
.badge {{ position: absolute; top: 300px; left: 0; right: 0; text-align: center; }}
.badge span {{ display: inline-block; background: #FACC15; color: #1A0E05; font-family: 'Wanted Sans'; font-weight: 800; font-size: 40px;
  border-radius: 12px; padding: 8px 26px; transform: rotate(-2deg); }}
.t1 {{ position: absolute; top: 380px; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800;
  font-size: 128px; line-height: 1.02; letter-spacing: -0.05em; color: #fff; text-shadow: 0 8px 0 rgba(0,0,0,0.45); }}
.t1 b {{ display: block; font-size: 168px; color: #FDE047; -webkit-text-stroke: 4px #1A0E05; paint-order: stroke fill; }}
.bottle {{ position: absolute; left: 395px; top: 690px; width: 290px; filter: drop-shadow(0 0 60px rgba(251,146,60,0.65)) drop-shadow(0 30px 30px rgba(0,0,0,0.6)); transform: rotate(6deg); }}
.tag {{ position: absolute; font-family: 'Wanted Sans'; font-weight: 800; font-size: 50px; padding: 12px 26px; border-radius: 18px;
  border: 5px solid #1A0E05; box-shadow: 0 10px 0 rgba(0,0,0,0.4); white-space: nowrap; }}
.debt {{ left: 26px; top: 1040px; background: #fff; color: #DC2626; transform: rotate(-7deg); z-index: 2; }}
.lot {{ right: 20px; top: 1210px; z-index: 2; background: #DC2626; color: #fff; transform: rotate(6deg); }}
.arrow {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }}
.t2 {{ position: absolute; top: 1470px; z-index: 3; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800;
  font-size: 158px; line-height: 1; letter-spacing: -0.05em; color: #fff; -webkit-text-stroke: 5px #1A0E05; paint-order: stroke fill; text-shadow: 0 10px 0 rgba(0,0,0,0.55); }}
.t2 .jp {{ font-family: 'Yu Gothic', 'YuGothic'; font-weight: 700; color: #FDBA74; font-size: 104px; margin-left: 18px; -webkit-text-stroke: 0; }}
.handle {{ position: absolute; top: 1660px; left: 0; right: 0; text-align: center; font-weight: 800; font-size: 32px; color: #E7C9A9; opacity: 0.85; }}
</style></head><body>
<img class="photo" src="../assets/img/real/sign_night.jpg" alt="">
<div class="shade"></div>
<div class="glow"></div>
<img class="bx" src="../assets/img/real/no6x_cut.png" alt="">
<img class="bs" src="../assets/img/real/no6s_cut.png" alt="">
<div class="badge"><span>사케 명가 EP.02</span></div>
<div class="t1">사케계의<b>스티브 잡스</b></div>
<div class="tag debt">빚더미 양조장 →</div>

<div class="tag lot">추첨해야 사는 술</div>
<div class="t2">아라마사<span class="jp">新政</span></div>
<div class="credit">사진: over hilowsee · CC BY-SA 2.0 · Wikimedia Commons</div>
<div class="handle">술째리고 @sooljjerigo</div>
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
