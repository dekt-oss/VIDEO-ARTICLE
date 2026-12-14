"""썸네일(1080×1920, 쇼츠·릴스 표지) — 앱 병 사진 두 장(+12 사와노이 · −36 핫카이산 기조슈) + 훅 문장. 그림 API 0원.
다시: python tools/thumbnail.py → thumbnail.html → renders/thumbnail.png (playwright 캡처). 릴스 1:1 미리보기에 핵심이 들어오게 y 420~1500 안에 둔다."""
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
NAVY, INK, CREAM, YEL, PINK, BLUE = '#1F2A44', '#0E1525', '#FFF8EE', '#FDE68A', '#DB2777', '#2563EB'


def bottle(img, x, rot, num, col):
    return (f'<div style="position:absolute; left:{x}px; top:930px; transform:rotate({rot}deg);">'
            f'<div style="background:#fff; border:7px solid {INK}; border-radius:34px; padding:22px; box-shadow:0 16px 0 rgba(0,0,0,0.35);">'
            f'<img src="assets/img/bottles/{img}.png" style="height:640px; display:block;"></div>'
            f'<div style="position:absolute; left:50%; top:-70px; transform:translateX(-50%); font-family:Wanted Sans; font-size:120px; color:#fff; background:{col}; '
            f'border:7px solid {INK}; border-radius:30px; padding:0 30px; box-shadow:0 10px 0 rgba(0,0,0,0.3); white-space:nowrap;">{num}</div></div>')


html = f'''<!doctype html><html lang="ko"><head><meta charset="UTF-8"><style>
@font-face {{ font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }}
@font-face {{ font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }}
html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: radial-gradient(circle at 50% 60%, #3B4D7A 0%, {NAVY} 55%, #0B111F 100%); }}
#t {{ position: absolute; left: 0; right: 0; top: 200px; text-align: center; font-family: 'Wanted Sans'; color: {CREAM}; letter-spacing: -0.04em; }}
.pill {{ display: inline-block; font-family: 'Pretendard'; font-weight: 800; font-size: 40px; color: #fff; background: #C2410C; border-radius: 999px; padding: 10px 34px; }}
.l1 {{ font-size: 112px; line-height: 1.1; margin-top: 30px; text-shadow: 0 8px 0 rgba(0,0,0,0.35); }}
.l2 {{ font-size: 150px; line-height: 1.05; color: {YEL}; -webkit-text-stroke: 10px {INK}; paint-order: stroke fill; margin-top: 4px; }}
#vs {{ position: absolute; left: 0; right: 0; top: 1240px; text-align: center; font-family: 'Wanted Sans'; font-size: 120px; color: {YEL}; -webkit-text-stroke: 8px {INK}; paint-order: stroke fill; }}
</style></head><body>
<div id="t"><span class="pill">째리의 술 해부 · 사케 일본주도</span>
  <div class="l1">이거 모르고 사케 사면</div><div class="l2">돈 날립니다!</div></div>
{bottle('sawanoi', 110, -5, '+12', BLUE)}{bottle('kijoshu', 640, 5, '−36', PINK)}
<div id="vs">vs</div>
<img src="assets/img/jjeri.svg" style="position:absolute; left:10px; top:1650px; width:220px; transform:rotate(-8deg);">
</body></html>'''
(root / 'thumbnail.html').write_text(html, encoding='utf-8')
(root / 'renders').mkdir(exist_ok=True)
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});"
      f"await p.goto('file://{root}/thumbnail.html');await p.waitForTimeout(600);await p.screenshot({{path:'{root}/renders/thumbnail.png'}});await b.close()}})()")
subprocess.run(['node', '-e', js], check=True)
print(root / 'renders' / 'thumbnail.png')
