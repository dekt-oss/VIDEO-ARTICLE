"""썸네일(1080×1920, 쇼츠·릴스 표지) — 영상과 같은 그림 부품으로 그린다. 그림 API 0원.
다시: python tools/thumbnail.py → thumbnail.html → renders/thumbnail.png (playwright 로 캡처)
배치: 제목은 위 1/3(릴스 1:1 미리보기에도 핵심어 '더 맛있다?' 가 들어오게 y 420~1500 안), 병은 가운데 아래.
5판(2026-12-13): 영상에 들어간 와인 비교를 표지에도 — 왼쪽 와인병(분홍 향) · 오른쪽 사케병(노란 향), 칩은 '와인처럼?' · '진짜 적은 따로'."""
import subprocess, sys
YT = '--yt' in sys.argv   # 유튜브용(2026-12-13): 작게 보여도 읽히게 — 글자 두 줄·칩 없음·사케병 크게
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import art25 as A
import art_sake as S

root = Path(__file__).resolve().parent.parent
NAVY, INK, CREAM, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#FDE68A'
p = 'tn'
rng = [(60, 300), (170, 360), (280, 250), (800, 330), (910, 380), (1020, 270)]
shelf = ''.join(f'<rect x="{x - 40}" y="{1180 - h}" width="80" height="{h}" rx="30" fill="{["#2F4A3E", "#5A3A22", "#3A3F5E"][k % 3]}"/>' for k, (x, h) in enumerate(rng))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920">{A.defs(p)}{S.sake_defs(p)}
  <defs><radialGradient id="bg" cx="0.5" cy="0.62" r="0.75"><stop offset="0" stop-color="#3B4D7A"/><stop offset="0.55" stop-color="{NAVY}"/><stop offset="1" stop-color="#0B111F"/></radialGradient>
  <radialGradient id="warm" cx="0.5" cy="0.5"><stop offset="0" stop-color="#FFC978" stop-opacity="0.45"/><stop offset="1" stop-color="#FFC978" stop-opacity="0"/></radialGradient>
  <linearGradient id="wood" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#A8693A"/><stop offset="1" stop-color="#5A2E14"/></linearGradient></defs>
  <rect width="1080" height="1920" fill="url(#bg)"/>
  <g opacity="0.45" filter="url(#{p}-blur6)">{shelf}<rect x="0" y="1180" width="1080" height="18" fill="#3B2A1C"/></g>
  <ellipse cx="540" cy="1300" rx="560" ry="520" fill="url(#warm)"/>
  <rect x="0" y="1700" width="1080" height="220" fill="url(#wood)"/><rect x="0" y="1700" width="1080" height="14" fill="#C08250"/>
  <g transform="rotate(-7 300 1720)">{S.wine_bottle(p, 300, 1720, 1.75)}</g>
  {''.join(S.aroma(p, f'tn-wa{k}', 205 + dx, 890, False, '#F9A8D4', 60 + k * 10, 10).replace('opacity="0"', '', 1) for k, dx in enumerate((-36, 0, 36)))}
  <g transform="rotate(5 700 1720)">{S.bottle(p, 700, 1720, 1.9, cap=False, ids=False)}</g>
  {''.join(S.aroma(p, f'tn-sa{k}', 790 + dx, 875, False, '#FDE68A', 60 + k * 10, 10).replace('opacity="0"', '', 1) for k, dx in enumerate((-36, 0, 36)))}
  {S.ochoko(p, 930, 1770, 1.4)}
  <g transform="translate(960 1000) rotate(28)" opacity="0.95"><rect x="-40" y="-26" width="80" height="44" rx="5" fill="url(#{p}-metal)" stroke="{INK}" stroke-width="4"/>
    <ellipse cx="0" cy="-26" rx="40" ry="7" fill="#F6E3A0" stroke="{INK}" stroke-width="3"/></g>
</svg>'''
html = f'''<!doctype html><html lang="ko"><head><meta charset="UTF-8"><style>
@font-face {{ font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }}
@font-face {{ font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }}
html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: {NAVY}; }}
#t {{ position: absolute; left: 0; right: 0; top: 190px; text-align: center; font-family: 'Wanted Sans'; color: {CREAM}; letter-spacing: -0.04em; }}
.pill {{ display: inline-block; font-family: 'Pretendard'; font-weight: 800; font-size: 40px; color: #fff; background: #C2410C; border-radius: 999px; padding: 10px 34px; letter-spacing: -0.01em; }}
.l1 {{ font-size: {150 if YT else 112}px; line-height: 1.1; margin-top: 34px; text-shadow: 0 8px 0 rgba(0,0,0,0.35); }}
.l2 {{ font-size: {200 if YT else 168}px; line-height: 1.05; color: {YEL}; -webkit-text-stroke: 10px {INK}; paint-order: stroke fill; margin-top: 6px; position: relative; display: inline-block; }}
.l2::after {{ content: ''; position: absolute; left: 4%; right: 4%; bottom: 14px; height: 30px; background: #C2410C; z-index: -1; border-radius: 8px; transform: rotate(-1.5deg); }}
.chips {{ margin-top: 30px; font-family: 'Pretendard'; font-weight: 800; font-size: 40px; }}
.chips span {{ display: inline-block; padding: 8px 24px; border-radius: 16px; border: 4px solid {INK}; margin: 0 8px; }}
#jj {{ position: absolute; left: 10px; top: 1620px; width: 230px; transform: rotate(-8deg); }}
</style></head><body>{svg.replace('<svg ', '<svg style="position:absolute;left:0;top:0" ', 1)}
<div id="t"><span class="pill">째리의 술 해부 · 사케</span>
  <div class="l1">{'다음 날 사케가' if YT else '사케, 오픈한<br>다음 날이'}</div>
  <div class="l2">더 맛있다?</div>
  <div class="chips" style="display:{'none' if YT else 'block'}"><span style="background:#FCE7F3;color:#9D174D">🍷 와인처럼?</span><span style="background:#FEE2E2;color:#991B1B">🌡️ 진짜 적은 따로</span></div></div>
<img id="jj" src="assets/img/jjeri.svg" alt=""></body></html>'''
(root / ('thumbnail_yt.html' if YT else 'thumbnail.html')).write_text(html, encoding='utf-8')
(root / 'renders').mkdir(exist_ok=True)
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});"
      f"await p.goto('file://{root}/{'thumbnail_yt.html' if YT else 'thumbnail.html'}');await p.waitForTimeout(500);await p.screenshot({{path:'{root}/renders/{'thumbnail_yt.png' if YT else 'thumbnail.png'}'}});await b.close()}})()")
subprocess.run(['node', '-e', js], check=True)
print(root / 'renders' / ('thumbnail_yt.png' if YT else 'thumbnail.png'))
