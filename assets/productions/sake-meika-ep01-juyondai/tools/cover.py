"""커버 PNG(1080×1920) — 지시서 §6: 상단 '기울어가던 양조장' / 가운데 실제 혼마루 병 전면 / 하단 '사케의 왕이 되다 · 주욘다이 十四代'.
피드 썸네일(4:5 가운데 자르기, 화면 y 285~1635) 안에 핵심 두 줄과 병이 다 들어가게 놓는다.
    python tools/cover.py [--final]      → deliver/cover.png (+ 4:5 자른 미리보기 deliver/cover_feed_preview.png)
"""
import sys
from pathlib import Path
import subprocess
from PIL import Image

root = Path(__file__).resolve().parent.parent
FINAL = '--final' in sys.argv
jp_css = (root / 'assets/fonts/jp/jp.css').read_text(encoding='utf-8')
wm = '' if FINAL else '<div class="wm">검토용 · 제품 사진 사용권 미확인 · 공개 금지</div>'
html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }}
@font-face {{ font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }}
@font-face {{ font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }}
{jp_css}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ width: 1080px; height: 1920px; overflow: hidden; font-family: 'Pretendard';
  background: radial-gradient(circle at 50% 46%, #2E3D62 0%, #1F2A44 58%, #172036 100%); position: relative; }}
.badge {{ position: absolute; top: 300px; left: 0; right: 0; text-align: center; }}
.badge span {{ display: inline-block; background: #C2410C; color: #fff; font-weight: 700; font-size: 36px; border-radius: 999px; padding: 8px 30px; }}
.t1 {{ position: absolute; top: 372px; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 112px; letter-spacing: -0.04em; color: #FFF8EE; }}
.card {{ position: absolute; left: 405px; top: 560px; width: 270px; height: 715px; background: #fff; border: 10px solid #fff; border-radius: 14px; box-shadow: 0 24px 50px rgba(0,0,0,0.5); overflow: hidden; }}
.card img {{ position: absolute; left: 50%; top: 0; height: 695px; transform: translateX(-50%); }}  /* 원본 높이 그대로(확대 없음) */
.arrow {{ position: absolute; top: 1330px; left: 0; right: 0; text-align: center; font-size: 60px; color: #FDE68A; font-weight: 800; line-height: 1; }}
.t2 {{ position: absolute; top: 1394px; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 120px; letter-spacing: -0.04em; color: #FDE68A; text-shadow: 0 6px 0 rgba(0,0,0,0.35); }}
.t3 {{ position: absolute; top: 1540px; left: 0; right: 0; text-align: center; font-weight: 800; font-size: 54px; color: #FFF8EE; }}
.t3 .jp {{ font-family: 'Noto Serif JP'; font-weight: 700; color: #E9C46A; }}
.wm {{ position: absolute; top: 220px; left: 0; right: 0; text-align: center; font-weight: 700; font-size: 28px; color: #0E1525; }}
.wm {{ width: 640px; margin: 0 auto; background: #FDE68A; border-radius: 8px; padding: 4px 0; }}
.handle {{ position: absolute; top: 1680px; left: 0; right: 0; text-align: center; font-weight: 700; font-size: 32px; color: #C3CCDD; }}
</style></head><body>
{wm}
<div class="badge"><span>술째리고 사케 명가 EP.01</span></div>
<div class="t1">기울어가던 양조장</div>
<div class="card"><img src="assets/img/cut/honmaru_bottle.jpg"></div>
<div class="arrow">↓</div>
<div class="t2">사케의 왕이 되다</div>
<div class="t3">주욘다이 <span class="jp">十四代</span></div>
<div class="handle">술째리고 @sooljjerigo</div>
</body></html>"""
page_path = root / 'cover.html'
page_path.write_text(html, encoding='utf-8')
out = root / 'deliver' / ('cover.png' if FINAL else 'cover_review.png')
JS = '''const {chromium} = require('playwright');
(async () => { const b = await chromium.launch(); const pg = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
  await pg.goto(process.argv[1]); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(500);
  await pg.screenshot({path: process.argv[2]}); await b.close(); })();'''
subprocess.run(['node', '-e', JS, page_path.as_uri(), str(out)], check=True)  # 미리 설치된 Playwright(Node)
im = Image.open(out)
assert im.size == (1080, 1920), im.size
im.crop((0, 285, 1080, 1635)).save(root / 'deliver' / 'cover_feed_preview.png')
print(out, im.size)
