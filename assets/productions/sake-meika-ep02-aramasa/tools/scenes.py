"""아라마사 편 장면(build.py 가 exec 한다 — 하이볼 build.py 의 헬퍼·시간표를 그대로 쓴다).
운영자 2026-12-09 "글자만 보여주니까 별로": 장면마다 실사(위키미디어 공용, 출처 표기) · 앱 상품 사진 누끼 병 · 원리 그림을 넣는다.
thumb · hook(사케 통·주욘다이·No.6) · no6(병 넷·효모 현미경·살균 과정·냉장) · why(기포·추첨·앱 가격) · jobs(잡스 실사) ·
story(양조장 실사·재료 그림·옛 병 vs No.6·적자→흑자 곡선) · end(앱 녹화)."""
from PIL import Image as _Im

out = {}


def world(p, seed):
    return f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, seed)}</svg>'


def wrap(w, p, html, js):
    out[w] = scene(w, f'<style>{ADD_CSS}</style><div id="{p}-world-wrap" class="wwrap">{world(p, SEED[w])}{html}</div>', '\n    '.join(js))


_AR = {n: _Im.open(root / f'assets/img/real/no6{n}_cut.png').size for n in 'srxa'}


def bottle(i, n, cx, bottom, h, rot=0, glow='rgba(253,224,71,0.45)'):
    """앱 상품 사진 누끼 병(assets/img/real/no6?_cut.png, tools/cutout.py). bottom = 병 바닥 y."""
    w, hh = _AR[n]; bw = round(h * w / hh)
    return (f'<img id="{i}" src="assets/img/real/no6{n}_cut.png" alt="" style="position:absolute; left:{cx - bw // 2}px; top:{bottom - h}px; height:{h}px; '
            f'opacity:0; transform: rotate({rot}deg); filter: drop-shadow(0 0 22px {glow}) drop-shadow(0 18px 18px rgba(0,0,0,0.6));">')


def rise(sel, t, rot=0, dy=140):
    return (f'tl.fromTo("{sel}", {{ opacity: 0, y: {dy}, rotation: {rot - 6} }}, '
            f'{{ opacity: 1, y: 0, rotation: {rot}, duration: 0.45, ease: "back.out(1.5)" }}, {round(t, 2)});')


def step_row(i, top, items, label, color):
    """원리 그림 한 줄: 이름표({i}-lb) + 단계 상자({i}-s{k})를 → 로 잇는다."""
    boxes = ''.join((f'<div id="{i}-r{k}" style="font-size:40px; font-weight:800; color:#F6D9B8; opacity:0;">→</div>' if k else '')
                    + f'<div id="{i}-s{k}" style="opacity:0; min-width:120px; padding:14px 10px; border:5px solid {INK}; border-radius:18px; background:{bg}; '
                      f'text-align:center; font-weight:800; font-size:30px; color:{NAVY}; box-shadow:0 8px 0 rgba(0,0,0,0.35);">'
                      f'<div style="font-size:46px; line-height:1.1;">{ic}</div>{tx}</div>'
                    for k, (ic, tx, bg) in enumerate(items))
    return (f'<div style="position:absolute; left:40px; top:{top}px; width:1000px; display:flex; align-items:center; gap:12px;">'
            f'<div id="{i}-lb" style="opacity:0; width:150px; font-family:\'Wanted Sans\'; font-weight:800; font-size:40px; color:{color}; '
            f'-webkit-text-stroke:5px {INK}; paint-order:stroke fill;">{label}</div>{boxes}</div>')


def stamp(i, text, left, top, size=62, color='#DC2626', rot=-8):
    return (f'<div id="{i}" style="position:absolute; left:{left}px; top:{top}px; opacity:0; padding:8px 22px; border:7px solid {color}; border-radius:14px; color:{color}; '
            f'font-family:\'Wanted Sans\'; font-weight:800; font-size:{size}px; transform:rotate({rot}deg); background:rgba(255,248,238,0.92);">{text}</div>')


def slam(sel, t):
    return f'tl.fromTo("{sel}", {{ opacity: 0, scale: 2.2 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "power4.in" }}, {round(t, 2)});'


# ===================== thumb — 맨 앞 0.5초: deliver/thumbnail.jpg 그대로(cover.py 가 복사) =====================
out['thumb'] = scene('thumb', '<div style="position:absolute; inset:0; background:#120804;"><img id="th-p0" src="assets/img/thumb_cover.jpg" style="position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover;" alt=""></div>',
                     'tl.set(["#th-p0"], { opacity: 1 }, 0);')

SEED = {'hook': 3, 'no6': 5, 'why': 7, 'jobs': 9, 'story': 4, 'end': 3}
GOLD_B = 'border-color:#B45309; color:#B45309;'
FOUR = [('r', 230, 400, -8), ('s', 430, 460, -3), ('x', 640, 460, 3), ('a', 850, 400, 8)]

# ===================== hook — 사케 통 실사 + 삼대장? → 주욘다이(실사 병) · 아라마사 병 → 병 넷 + 왜 열광? (대사 0~2) =====================
b = BT['hook']; p = 'hk'
html = (photo('hk-bar', 'real/barrels.jpg', 540, 370, 940, 470, 'Ilkka Simomaa · CC BY 4.0')
        + boom('hk-q', '사케 삼대장?', 540, 640, 104, YEL)
        + photo('hk-ju', 'real/trad_bottles.jpg', 300, 380, 420, 440, 'koutalou · CC BY 2.0', 'cover', -3)
        + chip_at('hk-jl', '← 주욘다이 十四代', 300, 770, f'font-size:32px; {GOLD_B}')
        + bottle('hk-ar', 's', 790, 860, 470, 4)
        + chip_at('hk-al', '아라마사 新政', 790, 770, f'font-size:34px; border-color:{TOMATO}; color:{TOMATO};')
        + chip_at('hk-c', '日 잡지 「흐름을 바꾼 명주 6선」', 540, 375, 'font-size:32px;')
        + src('hk-s', '출처: GetNavi (2016.5.15)', 540, 880)
        + ''.join(bottle(f'hk-b{k}', n, cx, 860, h, r) for k, (n, cx, h, r) in enumerate(FOUR))
        + boom('hk-w', '왜 열광할까?', 540, 470, 100, PINK))
d1 = dur('hook', 1)
js = [BLUR_IN.format(p), card_in('#hk-bar', 0.05), kenburns('#hk-bar', 0.05, b[1]), pop('#hk-q', b[0] + 0.4, -4),
      out_(['#hk-q', '#hk-bar'], b[1] - 0.1, 0.15),
      card_in('#hk-ju', b[1] + 0.05, 'x: -300', -3), pop('#hk-jl', b[1] + 0.35), pop('#hk-c', b[1] + d1 * 0.3), fade_in('#hk-s', b[1] + d1 * 0.3),
      rise('#hk-ar', b[1] + d1 * 0.55, 4), pop('#hk-al', b[1] + d1 * 0.65),
      out_(['#hk-ju', '#hk-jl', '#hk-ar', '#hk-al', '#hk-c', '#hk-s'], b[2] - 0.1, 0.12),
      *[rise(f'#hk-b{k}', b[2] + 0.05 + k * 0.1, r) for k, (n, cx, h, r) in enumerate(FOUR)], pop('#hk-w', b[2] + 0.3, 3)]
wrap('hook', p, html, js)

# ===================== no6 — 병 넷 → 6호 효모(현미경 실사) → 살균 과정 그림(보통 2번 vs 생주 0번) → 냉장 (대사 3~8) =====================
b = BT['no6']; p = 'n6'
PRESS, HEAT, TANK, BOT = ('🍶', '짜기', CREAM), ('🔥', '가열 살균', '#FECACA'), ('🛢️', '숙성', CREAM), ('🍾', '병입', CREAM)
html = (''.join(bottle(f'n6-b{k}', n, cx, 860, h + 40, r) for k, (n, cx, h, r) in enumerate(FOUR))
        + boom('n6-no', 'No.6', 540, 420, 120, YEL)
        + src('n6-s', '병 사진: 술째리고 앱 상품 이미지', 540, 880)
        + photo('n6-ye', 'real/yeast.jpg', 360, 380, 600, 400, 'M. D. Murtey · P. Ramasamy · CC BY 3.0')
        + f'<div id="n6-six" style="position:absolute; left:700px; top:400px; width:340px; text-align:center; opacity:0;">'
          f'<div data-layout-ignore style="font-family:Georgia,serif; font-style:italic; font-size:220px; line-height:1; color:#F5B72E; -webkit-text-stroke:6px {INK}; paint-order:stroke fill;">6</div>'
          f'<div style="font-weight:800; font-size:40px; color:{CREAM}; -webkit-text-stroke:5px {INK}; paint-order:stroke fill;">6호 효모</div>'
          f'<div style="font-weight:800; font-size:28px; color:#F6D9B8;">이 양조장에서 나온<br>가장 오래된 효모</div></div>'
        + chip_at('n6-yl', '효모 현미경 사진', 360, 800, 'font-size:28px;')
        + boom('n6-q', '생주?', 540, 620, 120, PINK)
        + step_row('n6-a', 400, [PRESS, HEAT, TANK, HEAT, BOT], '보통<br>사케', '#FCA5A5')
        + step_row('n6-g', 640, [PRESS, BOT], '생주', '#93C5FD')
        + f'<div id="n6-zero" style="position:absolute; left:560px; top:660px; opacity:0; font-family:\'Wanted Sans\'; font-weight:800; font-size:64px; color:#93C5FD; -webkit-text-stroke:6px {INK}; paint-order:stroke fill; transform:rotate(-4deg);">살균 0번!</div>'
        + bottle('n6-cold', 's', 540, 870, 500, 0, 'rgba(147,197,253,0.85)')
        + chip_at('n6-f', '갓 짠 듯 신선', 250, 520, f'font-size:42px; {GOLD_B}')
        + chip_at('n6-c', '❄ 냉장 필수', 830, 620, f'font-size:42px; border-color:{COLD}; color:{COLD};'))
d3, d7 = dur('no6', 0), dur('no6', 4)
js = [BLUR_IN.format(p), fade_in('#n6-s', b[0] + 0.2),
      *[rise(f'#n6-b{k}', b[0] + k * 0.12, r) for k, (n, cx, h, r) in enumerate(FOUR)],
      pop('#n6-no', b[0] + d3 * 0.5, -3),
      f'tl.to("#n6-no", {{ scale: 1.18, duration: 0.15, yoyo: true, repeat: 1 }}, {round(b[1] + 0.3, 2)});',
      out_([f'#n6-b{k}' for k in range(4)] + ['#n6-no', '#n6-s'], b[2] - 0.1, 0.12),
      card_in('#n6-ye', b[2] + 0.05, 'x: -300', -2), kenburns('#n6-ye', b[2], dur('no6', 2) + 0.4, 1.15), pop('#n6-yl', b[2] + 0.3),
      f'tl.fromTo("#n6-six", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2)" }}, {round(b[2] + dur("no6", 2) * 0.35, 2)});',
      out_(['#n6-ye', '#n6-yl', '#n6-six'], b[3] - 0.1, 0.12), pop('#n6-q', b[3] + 0.1, 4), out_(['#n6-q'], b[4] - 0.1, 0.12),
      # "보통 사케는 열로 두 번 살균하는데," → 짜기 → 🔥 → 숙성 → 🔥 → 병 / "생주는 한 번도 안 해" → 짜기 → 병
      fade_in('#n6-a-lb', b[4] + 0.05, 0.15),
      *[pop(f'#n6-a-s{k}', b[4] + 0.15 + k * d7 * 0.1, 0) for k in range(5)], *[fade_in(f'#n6-a-r{k}', b[4] + 0.1 + k * d7 * 0.1, 0.1) for k in range(1, 5)],
      *[f'tl.to("#n6-a-s{k}", {{ scale: 1.15, duration: 0.12, yoyo: true, repeat: 3 }}, {round(b[4] + d7 * 0.45, 2)});' for k in (1, 3)],
      fade_in('#n6-g-lb', b[4] + d7 * 0.62, 0.15), pop('#n6-g-s0', b[4] + d7 * 0.66), pop('#n6-g-s1', b[4] + d7 * 0.74), fade_in('#n6-g-r1', b[4] + d7 * 0.7, 0.1), pop('#n6-zero', b[4] + d7 * 0.82, -4),
      out_(['#n6-a-lb', '#n6-g-lb', '#n6-zero'] + [f'#n6-a-s{k}' for k in range(5)] + [f'#n6-a-r{k}' for k in range(1, 5)] + ['#n6-g-s0', '#n6-g-s1', '#n6-g-r1'], b[5] - 0.1, 0.12),
      rise('#n6-cold', b[5] + 0.05), pop('#n6-f', b[5] + 0.3, -3), pop('#n6-c', b[5] + dur('no6', 5) * 0.5, 3)]
wrap('no6', p, html, js)

# ===================== why — 병 + 올라오는 기포 + 맛 칩 → 추첨 공 → 앱 가격 화면(웃돈) (대사 9~10) =====================
b = BT['why']; p = 'wy'
BUB = ''.join(f'<div id="wy-u{k}" style="position:absolute; left:{480 + (k * 37) % 120}px; top:{760 - (k * 53) % 120}px; width:{14 + k % 3 * 8}px; height:{14 + k % 3 * 8}px; '
              f'border-radius:50%; border:3px solid #FFF7D6; background:rgba(255,255,255,0.25); opacity:0;"></div>' for k in range(12))
TASTE = [('톡 터지는 기포', 230, 420, -4), ('새콤달콤', 860, 500, 4), ('🍷 “와인 같다”', 240, 640, -2)]
BALL_C = ['#DC2626', '#2563EB', '#F59E0B', '#16A34A', '#7C3AED', '#DB2777']
BALLS = ''.join(f'<div id="wy-ball{k}" style="position:absolute; left:{700 + (k % 3) * 74}px; top:{560 + (k // 3) * 74}px; width:64px; height:64px; border-radius:50%; background:{c}; '
                f'border:4px solid {INK}; text-align:center; line-height:56px; font-weight:800; font-size:28px; color:#fff; opacity:0;">{k + 1}</div>' for k, c in enumerate(BALL_C))
html = (bottle('wy-bt', 's', 540, 870, 500)
        + BUB
        + ''.join(chip_at(f'wy-t{k}', t, cx, top, f'font-size:42px; {GOLD_B}') for k, (t, cx, top, r) in enumerate(TASTE))
        + src('wy-s', '출처: sake-love · sipory 시음 평', 540, 880)
        + app('wy-pr', 'no6s_price', 330, 380, 420, 440, -3)
        + boom('wy-lot', '추첨!', 820, 440, 96, YEL)
        + BALLS
        + card('wy-up', 820, 720, 360, '', '정가 2~3천 엔<br>→ <b style="color:#DC2626">몇 배 웃돈</b>', f'border-color:{TOMATO}; padding:10px;')
        + src('wy-s2', '정가: 사케카이토리 · 판매가: 술째리고 앱(12/1 확인)', 540, 880))
d9, d10 = dur('why', 0), dur('why', 1)
js = [BLUR_IN.format(p), rise('#wy-bt', 0.05), fade_in('#wy-s', b[0] + 0.2),
      *[f'tl.fromTo("#wy-u{k}", {{ opacity: 0, y: 0 }}, {{ opacity: 1, y: -420, duration: 1.6, ease: "power1.in", repeat: 2 }}, {round(b[0] + 0.1 + k * 0.13, 2)});' for k in range(12)],
      *[pop(f'#wy-t{k}', b[0] + d9 * f, r) for k, ((t, cx, top, r), f) in enumerate(zip(TASTE, (0.1, 0.45, 0.7)))],
      out_(['#wy-t0', '#wy-t1', '#wy-t2', '#wy-s', '#wy-bt'] + [f'#wy-u{k}' for k in range(12)], b[1] - 0.1, 0.12),
      pop('#wy-lot', b[1] + 0.05, 4),
      *[f'tl.fromTo("#wy-ball{k}", {{ opacity: 0, y: -260, rotation: -180 }}, {{ opacity: 1, y: 0, rotation: 0, duration: 0.5, ease: "bounce.out" }}, {round(b[1] + 0.2 + k * 0.08, 2)});' for k in range(6)],
      card_in('#wy-pr', b[1] + d10 * 0.3, 'x: -300', -3), fade_in('#wy-s2', b[1] + d10 * 0.3),
      out_([f'#wy-ball{k}' for k in range(6)], b[1] + d10 * 0.3, 0.15), pop('#wy-up', b[1] + d10 * 0.35, 2)]
wrap('why', p, html, js)

# ===================== jobs — 스티브 잡스 실사 = No.6 → 닛케이가 붙인 실제 별명 (대사 11~12) =====================
b = BT['jobs']; p = 'jb'
html = (photo('jb-p', 'real/jobs.jpg', 300, 370, 400, 470, 'Matthew Yohe · CC BY-SA 3.0', 'cover', -3)
        + boom('jb-eq', '=', 560, 600, 130, YEL)
        + bottle('jb-b', 's', 800, 860, 480, 4)
        + card('jb-n', 540, 430, 760, '日本酒界の<br>スティーブ・ジョブズ', '“사케계의 스티브 잡스” — 실제 별명', f'border-color:{GOLD};')
        + src('jb-s', '출처: 닛케이 비즈니스 (2020.10.28)', 540, 880))
js = [BLUR_IN.format(p), card_in('#jb-p', b[0] + 0.1, 'x: -300', -3), kenburns('#jb-p', b[0], dur('jobs', 0) + 0.5, 1.1),
      pop('#jb-eq', b[0] + dur('jobs', 0) * 0.5), rise('#jb-b', b[0] + dur('jobs', 0) * 0.55, 4),
      out_(['#jb-p', '#jb-eq', '#jb-b'], b[1] - 0.1, 0.12), card_in('#jb-n', b[1] + 0.1), fade_in('#jb-s', b[1] + 0.3)]
wrap('jobs', p, html, js)

# ===================== story — 양조장 실사 → 재료 그림(알코올 첨가 ✕) → 6호 → 옛 병 vs No.6 → 적자→흑자 곡선 → 기준 (대사 13~20) =====================
b = BT['story']; p = 'st'
ING = [('🌾', '쌀'), ('🦠', '누룩'), ('💧', '물')]
ing_html = ''.join(f'<div id="st-i{k}" style="opacity:0; width:150px; padding:12px 0; border:5px solid {INK}; border-radius:18px; background:{CREAM}; text-align:center; '
                   f'font-weight:800; font-size:32px; color:{NAVY}; box-shadow:0 8px 0 rgba(0,0,0,0.35);"><div style="font-size:56px;">{ic}</div>{tx}</div>'
                   for k, (ic, tx) in enumerate(ING))
recipe = (f'<div style="position:absolute; left:60px; top:420px; width:960px; display:flex; justify-content:center; align-items:center; gap:18px;">{ing_html}'
          f'<div id="st-plus" style="opacity:0; font-size:60px; font-weight:800; color:{CREAM};">＋</div>'
          f'<div id="st-alc" style="opacity:0; position:relative; width:190px; padding:12px 0; border:5px solid #DC2626; border-radius:18px; background:#FEE2E2; text-align:center; '
          f'font-weight:800; font-size:30px; color:#B91C1C; box-shadow:0 8px 0 rgba(0,0,0,0.35);"><div style="font-size:56px;">🧪</div>양조 알코올'
          f'<div id="st-x" data-layout-ignore style="position:absolute; inset:-10px; opacity:0; display:flex; align-items:center; justify-content:center; font-size:200px; color:#DC2626; '
          f'-webkit-text-stroke:6px {INK}; paint-order:stroke fill; line-height:1;">✕</div></div></div>')
chart = (f'<svg id="st-ch" viewBox="0 0 900 400" width="900" height="400" style="position:absolute; left:90px; top:420px; opacity:0;">'
         f'<rect x="0" y="0" width="900" height="200" fill="#16A34A" opacity="0.2"/><rect x="0" y="200" width="900" height="200" fill="#DC2626" opacity="0.2"/>'
         f'<line x1="0" y1="200" x2="900" y2="200" stroke="{CREAM}" stroke-width="4" stroke-dasharray="12 10"/>'
         f'<text x="16" y="50" font-family="Pretendard" font-weight="800" font-size="36" fill="#86EFAC">흑자</text>'
         f'<text x="16" y="380" font-family="Pretendard" font-weight="800" font-size="36" fill="#FCA5A5">적자</text>'
         f'<path id="st-line" d="M120 250 C240 330 330 360 430 320 S640 180 860 60" fill="none" stroke="#FDE047" stroke-width="14" stroke-linecap="round" '
         f'stroke-dasharray="1200" stroke-dashoffset="1200"/></svg>')
html = (boom('st-q', '누구?', 540, 600, 140, PINK)
        + photo('st-br', 'real/brewery.jpg', 540, 370, 940, 400, '掬茶 · CC BY-SA 3.0')
        + chip_at('st-brl', '아키타 · 아라마사 양조장', 540, 380, 'font-size:32px;')
        + card('st-who', 320, 640, 500, '8대째 사토 유스케', '도쿄 기자 → 2007년 귀향', f'border-color:{GOLD}; padding:12px;')
        + stamp('st-debt', '빚더미', 660, 650)
        + recipe
        + chip_at('st-down', '사케 이미지 ↓ 주범', 760, 700, 'font-size:38px; border-color:#DC2626; color:#DC2626;')
        + chip_at('st-jm', '알코올 안 섞는 술만', 300, 700, f'font-size:36px; {GOLD_B}')
        + chip_at('st-6', '단종될 뻔한 6호 효모 → 다시 주인공', 540, 790, 'font-size:34px; border-color:#B45309; color:#B45309;')
        + photo('st-old', 'real/trad_bottles.jpg', 290, 390, 440, 440, 'koutalou · CC BY 2.0', 'cover', -3)
        + chip_at('st-oldl', '흔한 사케 병', 290, 790, 'font-size:34px; border-color:#64748B; color:#475569;')
        + bottle('st-new', 'x', 800, 860, 470, 5, 'rgba(244,114,182,0.6)')
        + chip_at('st-newl', '사케 같지 않게!', 800, 790, f'font-size:34px; border-color:{MIX}; color:{MIX};')
        + boom('st-r', '반응은?', 540, 600, 120, YEL)
        + chart
        + chip_at('st-odd', '“이상한 놈” 취급', 360, 380, f'font-size:34px; border-color:{GREY}; color:#475569;')
        + chip_at('st-young', '사케 피하던 젊은 층 ♥', 620, 600, f'font-size:34px; border-color:{PINK}; color:#BE185D;')
        + boom('st-plus2', '흑자 전환!', 770, 450, 84, '#86EFAC')
        + ''.join(bottle(f'st-b{k}', n, cx, 860, h, r) for k, (n, cx, h, r) in enumerate(FOUR))
        + boom('st-std', '업계의 기준', 540, 440, 110, YEL)
        + src('st-s', '출처: 닛케이 · SAKETIMES · Minimal · Discover Japan · jcci', 540, 880))
d14, d16, d19 = dur('story', 1), dur('story', 3), dur('story', 6)
js = [BLUR_IN.format(p), pop('#st-q', b[0] + 0.05, 3), out_(['#st-q'], b[1] - 0.1, 0.12),
      card_in('#st-br', b[1] + 0.05), kenburns('#st-br', b[1], d14 + 0.5, 1.1), pop('#st-brl', b[1] + 0.2), fade_in('#st-s', b[1] + 0.3),
      card_in('#st-who', b[1] + d14 * 0.15, 'x: -300', -2), slam('#st-debt', b[1] + d14 * 0.55),
      out_(['#st-br', '#st-brl', '#st-who', '#st-debt'], b[2] - 0.1, 0.12),
      *[pop(f'#st-i{k}', b[2] + 0.05 + k * 0.12) for k in range(3)], pop('#st-plus', b[2] + dur('story', 2) * 0.45), pop('#st-alc', b[2] + dur('story', 2) * 0.55, 3),
      pop('#st-down', b[2] + dur('story', 2) * 0.7, -2), out_(['#st-down'], b[3] - 0.1, 0.1),
      slam('#st-x', b[3] + 0.2), pop('#st-jm', b[3] + 0.5, -2), pop('#st-6', b[3] + d16 * 0.55, 2),
      out_(['#st-i0', '#st-i1', '#st-i2', '#st-plus', '#st-alc', '#st-x', '#st-jm', '#st-6'], b[4] - 0.1, 0.12),
      card_in('#st-old', b[4] + 0.05, 'x: -300', -3), pop('#st-oldl', b[4] + 0.3), rise('#st-new', b[4] + dur('story', 4) * 0.4, 5), pop('#st-newl', b[4] + dur('story', 4) * 0.55),
      out_(['#st-old', '#st-oldl', '#st-new', '#st-newl'], b[5] - 0.1, 0.12), pop('#st-r', b[5] + 0.1, -3), out_(['#st-r'], b[6] - 0.1, 0.12),
      fade_in('#st-ch', b[6] + 0.05, 0.2), pop('#st-odd', b[6] + 0.15),
      f'tl.to("#st-line", {{ strokeDashoffset: 0, duration: {round(d19 * 0.85, 2)}, ease: "power1.inOut" }}, {round(b[6] + 0.1, 2)});',
      pop('#st-young', b[6] + d19 * 0.4, 2), pop('#st-plus2', b[6] + d19 * 0.8, -3),
      out_(['#st-ch', '#st-odd', '#st-young', '#st-plus2'], b[7] - 0.1, 0.12),
      *[rise(f'#st-b{k}', b[7] + 0.05 + k * 0.1, r) for k, (n, cx, h, r) in enumerate(FOUR)], pop('#st-std', b[7] + 0.4, -2)]
wrap('story', p, html, js)

# ===================== end — 앱 검색 녹화(1.8배속) → 좋아요·팔로우 (대사 21~22) =====================
b = BT['end']; p = 'en'
HEART = '<svg width="44" height="40" viewBox="-42 -38 84 64"><path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#fff"/></svg>'
PILL = "opacity:0; display:inline-flex; align-items:center; gap:14px; border:5px solid " + INK + "; border-radius:999px; padding:12px 34px; font-family:'Wanted Sans'; font-weight:800; font-size:50px;"
PH = 800; PW, PT = round(PH * 1040 / 1444), 215 - DY
# 강조 상자: 녹화 마지막 정지 화면의 판매처별 가격 4줄(1040x1444 중 y 800~1390)
html = (f'''<div id="en-ph" style="position:absolute; left:{540 - PW // 2}px; top:{PT}px; width:{PW}px; height:{PH}px; border:6px solid {INK}; border-radius:34px; overflow:hidden; background:#fff; box-shadow:0 14px 0 rgba(0,0,0,0.35); opacity:0;">
      <video id="en-vid" class="clip" src="{APP_VID}" data-start="{b[0]}" data-duration="{APP_VID_SEC}" data-track-index="0" muted playsinline style="width:100%; height:100%; object-fit:cover; display:block;"></video>
      <div style="position:absolute; left:0; right:0; bottom:14px; display:flex; justify-content:center;"><span id="en-lb" class="src" data-layout-ignore style="position:static; background:rgba(14,26,43,0.78); color:#fff;">술째리고 앱 실제 화면</span></div>
      <div id="en-hl" style="position:absolute; left:{round(PW * 0.03)}px; top:{round(PH * 0.55)}px; width:{round(PW * 0.94)}px; height:{round(PH * 0.41)}px; border:6px solid {TOMATO}; border-radius:18px; opacity:0;"></div></div>'''
        + f'''<div style="position:absolute; left:90px; top:520px; width:900px; display:flex; justify-content:center; gap:26px;">
      <div id="en-like" style="{PILL} background:#E5484D; color:#fff;">{HEART}좋아요</div>
      <div id="en-follow" style="{PILL} background:#fff; color:{INK};">+ 팔로우</div></div>''')
d22 = dur('end', 1)
js = [BLUR_IN.format(p),
      f'tl.fromTo("#en-ph", {{ opacity: 0, y: 80, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.4)" }}, {round(b[0] - 0.05, 2)});',
      fade_in('#en-lb', b[0] + 0.2),
      f'tl.fromTo("#en-hl", {{ opacity: 0, scale: 1.15 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {round(b[0] + APP_FREEZE + 0.1, 2)});',
      out_(['#en-ph', '#en-lb'], b[1] - 0.2, 0.15),
      pop('#en-like', round(b[1] + d22 * 0.3, 2), -3), pop('#en-follow', round(b[1] + d22 * 0.45, 2), 3),
      f'tl.to("#en-like", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d22 * 0.3 + 0.6, 2)});',
      f'tl.to("#en-follow", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d22 * 0.45 + 0.6, 2)});']
wrap('end', p, html, js)

S = STARTS
bh, bn, bw, bj, bs, be = BT['hook'], BT['no6'], BT['why'], BT['jobs'], BT['story'], BT['end']
SFX = [('whisky/stamp', S['thumb'] + 0.02), ('whisky/swish', S['hook']), ('pop', S['hook'] + bh[0] + 0.4),
       ('whisky/swish', S['hook'] + bh[1] + 0.05), ('pop', S['hook'] + bh[1] + dur('hook', 1) * 0.3), ('whisky/swish', S['hook'] + bh[1] + dur('hook', 1) * 0.55),
       *[('whisky/tap', S['hook'] + bh[2] + 0.05 + k * 0.1) for k in range(4)], ('pop', S['hook'] + bh[2] + 0.3),
       ('whisky/swish', S['no6']), ('pop', S['no6'] + bn[0] + dur('no6', 0) * 0.5), ('whisky/swish', S['no6'] + bn[2] + 0.05),
       ('whisky/shine', S['no6'] + bn[2] + dur('no6', 2) * 0.35), ('pop', S['no6'] + bn[3] + 0.1),
       *[('click-soft', S['no6'] + bn[4] + 0.15 + k * dur('no6', 4) * 0.1) for k in range(5)], ('sake/steam', S['no6'] + bn[4] + dur('no6', 4) * 0.45),
       ('pop', S['no6'] + bn[4] + dur('no6', 4) * 0.82), ('sake/ice', S['no6'] + bn[5] + dur('no6', 5) * 0.5),
       ('sake/fizz', S['why'] + bw[0] + 0.1), ('pop', S['why'] + bw[1] + 0.05), *[('whisky/tap', S['why'] + bw[1] + 0.3 + k * 0.08) for k in range(0, 6, 2)],
       ('whisky/coin', S['why'] + bw[1] + dur('why', 1) * 0.6),
       ('whisky/swish', S['jobs']), ('pop', S['jobs'] + bj[0] + dur('jobs', 0) * 0.5), ('whisky/shine', S['jobs'] + bj[1] + 0.1),
       ('whisky/swish', S['story']), ('pop', S['story'] + bs[0] + 0.05), ('whisky/swish', S['story'] + bs[1] + 0.05),
       ('impact-bass-1', S['story'] + bs[1] + dur('story', 1) * 0.55 + 0.3), ('click-soft', S['story'] + bs[2] + 0.1),
       ('sake/buzzer', S['story'] + bs[3] + 0.2), ('whisky/shine', S['story'] + bs[3] + dur('story', 3) * 0.55),
       ('whisky/swish', S['story'] + bs[4] + 0.05), ('pop', S['story'] + bs[5] + 0.1), ('whisky/coin', S['story'] + bs[6] + dur('story', 6) * 0.8),
       ('whisky/shine', S['story'] + bs[7] + 0.4),
       ('whisky/swish', S['end']), ('whisky/tap', S['end'] + be[0] + 0.2), ('whisky/tap', S['end'] + be[0] + 1.4), ('whisky/shine', S['end'] + be[0] + APP_FREEZE + 0.1)]
