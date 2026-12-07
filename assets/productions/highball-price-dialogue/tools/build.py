"""술째리고 · 「하이볼 위스키, 비싼 만큼 더 맛있을까?」 대화형 — 다시와리 편(dashi-wari-dialogue) 틀을 그대로 쓴다.
세계 7개: hook · test(8잔 블라인드·1위 토키·1:4) · why(상위권 vs 꼴찌·감점) · famous(술째리고 앱 화면 3) · market(37.5→76.9%·4분의 3) · budget(짐빔·에반 앱 화면) · end.
기획: docs/기획_째리의술해부_편의점위스키하이볼_대화형_2026-12-07.md (대본 v6). 앱 화면은 운영자 캡처(assets/img/app/), AI 이미지는 tools/IMAGES.md.
다시: python tools/tts_gemini.py → python tools/build.py → npx --yes hyperframes@0.9.72 check --safe-zone reels
배경음 없음."""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
comp.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))
from script import BEATS
import whisky_art as W

NAVY, INK, CREAM, TOMATO, YEL, PINK = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A', '#FF8FB8'
COLD, WARM, LBL, MIX = '#1D4ED8', '#C2410C', '#047857', '#7C3AED'
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }"""

# ---------- 시간표: 음성이 시계 ----------
VO = json.loads((root / 'assets' / 'vo' / 'vo.json').read_text(encoding='utf-8'))
assert len(VO) == len(BEATS), (len(VO), len(BEATS))
GAP = 0.24
LEAD = {'hook': 0.25, 'thumb': 0.0}
TAIL = {'thumb': 0.5, 'end': 0.3}   # 빈 시간 없이 타이트하게(직전 편 운영자 지시)
ORDER = ['thumb', 'hook', 'test', 'why', 'famous', 'market', 'budget', 'end']
DY = 110
# 앱 검색 녹화(운영자 촬영 2026-12-08)가 다 돌 때까지 CTA 대사 칸을 늘린다
APP_VID, APP_VID_SEC, APP_FREEZE = 'assets/video/app_search.mp4', 5.77, 4.16
HOLD = {15: APP_VID_SEC + 0.3}
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.15); BT[w] = []; CAP[w] = []
    for v, (bw, who, text) in zip(VO, BEATS):
        if bw != w:
            continue
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v, who])
        words = len(text.replace('\n', ' ').split())   # 읽기 바닥: 0.5초 + 단어당 0.3초
        t += round(max(v['end'] - v['head'] + GAP, 0.5 + 0.3 * words, HOLD.get(v['k'], 0)), 3)
    for a, b in zip(CAP[w], CAP[w][1:]):
        a[2] = b[1]
    SCN[w] = round(t + TAIL.get(w, 0.1), 2)
STARTS, _t = {}, 0.0
for w in ORDER:
    STARTS[w] = round(_t, 2); _t += SCN[w]
TOTAL = round(_t, 2)


def dur(w, k):
    v = CAP[w][k][3]
    return round(v['end'] - v['head'], 3)


KW = [('블라인드', MIX), ('탄산에 묻혀', '#64748B'), ('또렷', '#B45309'), ('산토리 토키', '#B45309'), ('36달러', TOMATO),
      ('탄산이랑', COLD), ('핵심', '#DC2626'), ('풍성', '#B45309'), ('균형', '#B45309'), ('밋밋', '#64748B'), ('감점', '#DC2626'),
      ('가쿠빈', '#B45309'), ('조니워커 블랙', '#B45309'), ('제임슨', '#15803D'), ('37.5%', '#64748B'), ('76.9%', TOMATO),
      ('4분의 3', TOMATO), ('짐빔 화이트', COLD), ('에반 윌리엄스 블랙', '#B45309'), ('술째리고', TOMATO), ('비싼 만큼', '#DC2626')]


def color_kw(text):
    for w, c in KW:
        text = text.replace(w, f'\x00{w}\x01')
    for w, c in KW:
        text = text.replace(f'\x00{w}\x01', f'<b style="color:{c}">{w}</b>')
    return text.replace('\n', '<br>')


def caps(w):
    small = 'style="font-size:32px; line-height:1.3;"'   # 4줄 대사는 말풍선(200px)을 넘지 않게
    return '<div class="capbox">' + ''.join(f'<div id="{w}-cap{k}" class="captext" {small if c[0].count(chr(10)) >= 3 else ""}><span>{color_kw(c[0])}</span></div>' for k, c in enumerate(CAP[w])) + '</div>'


def caps_js(w, off=0.0):
    js = []
    for k, (t, a, b, v, who) in enumerate(CAP[w]):
        e = f'#{w}-cap{k}'
        js.append(f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {round(off + a, 3)});')
        if b is None:   # 장면의 마지막 자막은 다음 장면 첫 자막이 뜰 때까지 둔다
            nxt = [x for x in ORDER[ORDER.index(w) + 1:] if CAP[x]]
            b = (STARTS[nxt[0]] + CAP[nxt[0]][0][1] - off) if nxt else SCN[w] + 0.2   # 마지막 자막은 끝까지(빈 말풍선 금지)
        js.append(f'tl.to("{e}", {{ opacity: 0, duration: 0.06 }}, {round(off + b - 0.06, 3)});')
    return '\n    '.join(js)


def pop(sel, t, rot=0):
    return (f'tl.fromTo("{sel}", {{ scale: 0.5, opacity: 0, rotation: {rot - 6} }}, '
            f'{{ scale: 1, opacity: 1, rotation: {rot}, duration: 0.38, ease: "back.out(1.7)", transformOrigin: "50% 50%" }}, {round(t, 2)});')


def out_(sels, t, d=0.2):
    s = ', '.join(f'"{x}"' for x in sels)
    return f'tl.to([{s}], {{ opacity: 0, duration: {d} }}, {round(t, 2)});'


def fade_in(sel, t, d=0.3):
    return f'tl.fromTo("{sel}", {{ opacity: 0 }}, {{ opacity: 1, duration: {d} }}, {round(t, 2)});'


def boom(i, text, x, y, size=64, color=YEL):
    return (f'<div class="boombox" style="left:{x - 300}px; top:{y - 60}px;"><span id="{i}" class="boom" style="font-size:{size}px; color:{color};">{text}</span></div>')


def chip_at(i, html, cx, top, extra=''):
    return (f'<div style="position:absolute; left:{cx - 300}px; top:{top}px; width:600px; display:flex; justify-content:center;">'
            f'<span id="{i}" class="chip" style="{extra}">{html}</span></div>')


def heart(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">'
            f'<path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#E5484D" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="-16" cy="-22" rx="7" ry="4" fill="#fff" opacity="0.8" transform="rotate(-30 -16 -22)"/></g></g>')


def steam_js(prefix, t, n=3, rounds=2, gap=0.9):
    """김 줄기: 줄기마다 한 트윈(반복)으로 — 겹치는 트윈·기준값 없는 fromTo 경고를 피한다."""
    js = [f'tl.set([{", ".join(f"{chr(34)}#{prefix}{k}{chr(34)}" for k in range(n))}], {{ opacity: 0, y: 20 }}, 0);']
    for k in range(n):
        s = round(t + k * 0.22, 2)
        js.append(f'tl.to("#{prefix}{k}", {{ keyframes: [{{ opacity: 0.85, y: -20, duration: 0.5, ease: "sine.out" }}, {{ opacity: 0, y: -60, duration: 0.35 }}, {{ y: 20, duration: 0.01 }}], '
                  f'repeat: {rounds - 1}, repeatDelay: {max(0.0, round(gap - 0.86, 2))} }}, {s});')
    return js


def svg_chip(i, text, x, y, anchor='start', size=26, fill=CREAM, stroke=INK, color=NAVY):
    w = sum(size if ord(ch) > 127 else size * 0.58 for ch in text) + 28
    x0 = x if anchor == 'start' else x - w
    return (f'<g id="{i}"><rect x="{x0:.0f}" y="{y - size * 0.75:.0f}" width="{w:.0f}" height="{size * 1.5:.0f}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="3"/>'
            f'<text x="{x0 + w / 2:.0f}" y="{y:.0f}" text-anchor="middle" dominant-baseline="central" font-family="Pretendard" font-weight="800" font-size="{size}" fill="{color}">{text}</text></g>')


CSS = f"""
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {NAVY}; }}
    .world {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; overflow: visible; }}
    .wwrap {{ position: absolute; inset: 0; transform: translateY({DY}px); }}
    .capbox {{ position: absolute; left: 234px; width: 606px; top: 1052px; height: 176px; }}
    .captext {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-weight: 800; font-size: 38px; line-height: 1.4; letter-spacing: -0.03em; color: {NAVY}; opacity: 0; }}
    .captext b {{ font-weight: 800; }}
    .boombox {{ position: absolute; width: 600px; height: 120px; display: flex; align-items: center; justify-content: center; }}
    .boom {{ display: inline-block; font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.03em; -webkit-text-stroke: 6px {INK}; paint-order: stroke fill; opacity: 0; white-space: nowrap; }}
    .chip {{ display: inline-flex; align-items: center; gap: 8px; font-weight: 800; font-size: 34px; padding: 6px 18px; border-radius: 14px; border: 3px solid {INK}; background: {CREAM}; color: {NAVY}; white-space: nowrap; opacity: 0; }}
"""


def scene(w, body, js):
    return f"""<template>
  <style>{CSS}
  </style>
  <div id="root" data-composition-id="{w}" data-width="1080" data-height="1920">
    {body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    window.__timelines["{w}"] = tl;
  </script>
</template>
"""


def defs(p):
    return W.defs(p)


def bar_bg(p, seed=3, y=860):
    return f'{W.backdrop(p)}{W.bokeh(p, seed)}{W.bar(p, y)}'


BLUR_IN = 'tl.fromTo("#{0}-world-wrap", {{ filter: "blur(10px)" }}, {{ filter: "blur(0px)", duration: 0.25, ease: "power3.out" }}, 0);'
out = {}

# ---------- 실물 사진 카드(운영자 2026-12-05: 실제 사진으로) ----------
PHOTO_CSS = f"""
    .ph {{ position: absolute; border: 7px solid {CREAM}; border-radius: 20px; overflow: hidden; box-shadow: 0 14px 0 rgba(0,0,0,0.35), 0 0 0 4px {INK}; opacity: 0; background: #fff; }}
    .ph img {{ width: 100%; height: 100%; display: block; }}
    .ph .cr {{ position: absolute; right: 10px; bottom: 8px; font-size: 19px; font-weight: 700; color: #fff; background: rgba(0,0,0,0.55); padding: 2px 10px; border-radius: 8px; }}
"""


def photo(i, src, cx, top, w, h, credit='', fit='cover', rot=0):
    cr = f'<div class="cr" data-layout-ignore>{credit}</div>' if credit else ''   # 라이선스 표기: 읽을 글이 아니라 표기 의무
    return (f'<div id="{i}" class="ph" style="left:{cx - w // 2}px; top:{top}px; width:{w}px; height:{h}px; transform: rotate({rot}deg);">'
            f'<img id="{i}-img" src="assets/img/{src}" style="object-fit:{fit};" alt="">{cr}</div>')


def card_in(sel, t, frm='y: 120', rot=0):
    return (f'tl.fromTo("{sel}", {{ opacity: 0, {frm}, rotation: {rot - 4} }}, '
            f'{{ opacity: 1, x: 0, y: 0, rotation: {rot}, duration: 0.4, ease: "back.out(1.4)" }}, {round(t, 2)});')


def kenburns(sel, t, d, s=1.08):
    return f'tl.fromTo("{sel}-img", {{ scale: 1 }}, {{ scale: {s}, duration: {round(d, 2)}, ease: "none" }}, {round(t, 2)});'




AMBER, SODA, GOLD, GREY = '#E0A040', '#DCEFFA', '#F5B72E', '#94A3B8'


def glass(i, cx, base, s=1.0):
    """하이볼 잔(상표 없음): 호박색 술({i}-liq), 얼음, 기포({i}-b0..3)."""
    ice = ''.join(f'<rect x="{x}" y="{y}" width="44" height="44" rx="8" fill="#F4FBFF" fill-opacity="0.75" stroke="#9CC9EE" stroke-width="3" transform="rotate({r} {x + 22} {y + 22})"/>'
                  for x, y, r in [(-46, -150, 12), (2, -196, -8), (-24, -240, 18)])
    bub = ''.join(f'<circle id="{i}-b{k}" cx="{-30 + k * 20}" cy="-30" r="{4 + k % 2}" fill="#fff" opacity="0.8"/>' for k in range(4))
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="64" ry="10" fill="#000" opacity="0.35"/>'
            f'<clipPath id="{i}-clip"><path d="M-56 -280 L-52 -8 C-52 -3 -48 0 -44 0 L44 0 C48 0 52 -3 52 -8 L56 -280 Z"/></clipPath>'
            f'<g clip-path="url(#{i}-clip)"><rect id="{i}-liq" x="-60" y="-250" width="120" height="260" fill="{AMBER}"/>{ice}{bub}</g>'
            f'<path d="M-56 -280 L-52 -8 C-52 -3 -48 0 -44 0 L44 0 C48 0 52 -3 52 -8 L56 -280" fill="#fff" fill-opacity="0.12" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-280" rx="56" ry="10" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-40 -255 L-37 -40" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity="0.45"/></g></g>')


def bubbles_js(i, t, rounds=3):
    return [f'tl.fromTo("#{i}-b{k}", {{ y: 0, opacity: 0.8 }}, {{ y: -200, opacity: 0, duration: 0.9, ease: "none", repeat: {rounds - 1} }}, {round(t + k * 0.2, 2)});' for k in range(4)]


CROWN = f'<path d="M-40 26 L-34 -18 L-18 2 L0 -30 L18 2 L34 -18 L40 26 Z" fill="#FACC15" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
APP_CSS = f"""
    .app {{ position: absolute; border: 6px solid {INK}; border-radius: 34px; overflow: hidden; background: #fff; box-shadow: 0 14px 0 rgba(0,0,0,0.35); opacity: 0; }}
    .app img {{ width: 100%; height: 100%; object-fit: cover; object-position: top; display: block; }}
    .card {{ position: absolute; border: 5px solid {INK}; border-radius: 24px; background: {CREAM}; box-shadow: 0 10px 0 rgba(0,0,0,0.35); opacity: 0; text-align: center; padding: 20px 18px; color: {NAVY}; }}
    .card .t {{ font-family: 'Wanted Sans'; font-weight: 800; font-size: 46px; line-height: 1.15; letter-spacing: -0.03em; }}
    .card .s {{ font-weight: 800; font-size: 30px; line-height: 1.35; margin-top: 8px; }}
    .src {{ position: absolute; font-size: 22px; font-weight: 700; color: #F6D9B8; background: rgba(0,0,0,0.5); padding: 3px 12px; border-radius: 8px; opacity: 0; white-space: nowrap; }}
"""
ADD_CSS = PHOTO_CSS + APP_CSS


def app(i, name, cx, top, w, h, rot=0):
    return f'<div id="{i}" class="app" style="left:{cx - w // 2}px; top:{top}px; width:{w}px; height:{h}px; transform: rotate({rot}deg);"><img src="assets/img/app/{name}_top.jpg" alt=""></div>'


def card(i, cx, top, w, title, sub='', extra=''):
    s = f'<div class="s">{sub}</div>' if sub else ''
    return f'<div id="{i}" class="card" style="left:{cx - w // 2}px; top:{top}px; width:{w}px; {extra}"><div class="t">{title}</div>{s}</div>'


def src(i, text, cx, top):
    return f'<div style="position:absolute; left:{cx - 400}px; top:{top}px; width:800px; display:flex; justify-content:center;"><span id="{i}" class="src" data-layout-ignore>{text}</span></div>'


out = {}

# ===================== 0: 썸네일(맨 앞 0.5초) — deliver/thumbnail.jpg 그대로 =====================
out['thumb'] = scene('thumb', '<div style="position:absolute; inset:0; background:#120A05;"><img id="th-p0" src="assets/img/thumb_cover.jpg" style="position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover;" alt=""></div>',
                     'tl.set(["#th-p0"], { opacity: 1 }, 0);')

# ===================== 1: hook — 비싼 만큼 더 맛있어? (대사 0) =====================
b = BT['hook']; p = 'hk'
hook_world = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 3)}</svg>'
html = (photo('hk-p', 'gen/b_pour.png', 540, 375, 520, 440, 'AI 생성 이미지')
        + boom('hk-q', '비싼 만큼?', 540, 860, 86, YEL))
js = [BLUR_IN.format('hk'), card_in('#hk-p', 0.05), kenburns('#hk-p', 0.05, SCN['hook']), pop('#hk-q', b[0] + 1.0, -4)]
out['hook'] = scene('hook', f'<style>{ADD_CSS}</style><div id="hk-world-wrap" class="wwrap">{hook_world}{html}</div>', '\n    '.join(js))

# ===================== 2: test — 8잔 블라인드 → 묻힘/또렷 → 1위 토키 → 탄산 궁합 → 1:4 (대사 1~5) =====================
b = BT['test']; p = 'te'
GX = [110 + k * 112 for k in range(8)]
LOST = [1, 4, 6, 7]   # 탄산에 묻힌 잔(그림 표현용 — 순위와 1:1 대응 아님)
WIN = 3
BX = [(130, AMBER, '위스키')] + [(130 + k * 166, SODA, '탄산수') for k in range(1, 5)]
ratio = ''.join(f'<g id="te-r{k}" opacity="0"><rect x="{x}" y="560" width="150" height="190" rx="18" fill="{c}" stroke="{INK}" stroke-width="6"/>'
                f'<text x="{x + 75}" y="655" text-anchor="middle" dominant-baseline="central" font-family="Pretendard" font-weight="800" font-size="36" fill="{NAVY}">{t}</text></g>'
                for k, (x, c, t) in enumerate(BX))
test_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 5)}
  <g id="te-gl">{''.join(glass(f'te-g{k}', x, 850, 0.62) for k, x in enumerate(GX))}</g>
  <g id="te-crown" opacity="0"><g transform="translate({GX[WIN]} 640)">{CROWN}</g></g>
  {ratio}
</svg>'''
html = (chip_at('te-c0', '45달러 이하 위스키 8종 · 블라인드', 540, 400, 'font-size:36px;')
        + src('te-s', '출처: Uproxx (2022.4.25)', 540, 890)
        + chip_at('te-lost', '탄산에 묻힘', 300, 470, f'font-size:34px; border-color:{GREY}; color:#475569;')
        + chip_at('te-live', '끝까지 또렷', 780, 470, 'font-size:34px; border-color:#B45309; color:#B45309;')
        + card('te-win', 540, 380, 560, '1위 산토리 토키', '36달러 · 하이볼용으로 개발', f'border-color:{GOLD};')
        + boom('te-wow', '가격 < 탄산 궁합', 540, 470, 84, YEL)
        + boom('te-14', '1 : 4', 540, 440, 110, YEL))
d1, d2, d4 = dur('test', 1), dur('test', 2), dur('test', 4)
js = [BLUR_IN.format('te'),
      *[f'tl.fromTo("#te-g{k}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {round(0.1 + k * 0.09, 2)});' for k in range(8)],
      *[j for k in range(8) for j in bubbles_js(f'te-g{k}', 0.5 + k * 0.05, 3)],
      pop('#te-c0', b[0] + 0.4), fade_in('#te-s', b[0] + 0.6),
      out_(['#te-c0'], b[1] - 0.1, 0.12),
      # 2: 묻힌 잔은 옅게, 산 잔은 진하게
      *[f'tl.to("#te-g{k}-liq", {{ fill: "#F1E6C8", duration: 0.5 }}, {round(b[1] + d2 * 0.15, 2)});' for k in LOST],
      *[f'tl.to("#te-g{k}", {{ opacity: 0.45, duration: 0.4 }}, {round(b[1] + d2 * 0.2, 2)});' for k in LOST],
      pop('#te-lost', b[1] + d2 * 0.15),
      *[f'tl.to("#te-g{k}-liq", {{ fill: "#C77A12", duration: 0.4 }}, {round(b[1] + d2 * 0.6, 2)});' for k in range(8) if k not in LOST],
      pop('#te-live', b[1] + d2 * 0.6),
      out_(['#te-lost', '#te-live'], b[2] - 0.1, 0.12),
      # 3: 1위 왕관
      f'tl.fromTo("#te-crown", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "bounce.out" }}, {round(b[2] + 0.2, 2)});',
      f'tl.to("#te-g{WIN}", {{ scale: 1.12, duration: 0.3, ease: "back.out(2)", svgOrigin: "{GX[WIN]} 850" }}, {round(b[2] + 0.2, 2)});',
      pop('#te-win', b[2] + 0.5),
      out_(['#te-win'], b[3] - 0.1, 0.12),
      # 4: 주린이 — 가격보다 탄산 궁합
      pop('#te-wow', b[3] + 0.3, -3),
      out_(['#te-wow', '#te-gl', '#te-crown', '#te-s'], b[4] - 0.12, 0.15),
      # 5: 1:4
      f'tl.fromTo("#te-r0", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {round(b[4] + 0.6, 2)});',
      *[f'tl.fromTo("#te-r{k}", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {round(b[4] + d4 * 0.3 + k * 0.14, 2)});' for k in range(1, 5)],
      pop('#te-14', b[4] + d4 * 0.55)]
out['test'] = scene('test', f'<style>{ADD_CSS}</style><div id="te-world-wrap" class="wwrap">{test_world}{html}</div>', '\n    '.join(js))

# ===================== 3: why — 상위권 vs 꼴찌 → 너무 달거나 스파이시하면 감점 (대사 6~8) =====================
b = BT['why']; p = 'wy'
why_world = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 7)}</svg>'
html = (boom('wy-q', '뭐가 다를까?', 540, 600, 96, '#E5E7EB')
        + card('wy-top', 300, 380, 440, '1·2위', '산토리 토키<br>컴퍼스박스<br>아티스트 블렌드<br><b style="color:#B45309">맛 풍성 · 균형</b>', f'border-color:{GOLD};')
        + card('wy-low', 780, 380, 300, '꼴찌', '밋밋한 맛<br><b style="color:#64748B">탄산에 묻힘</b>', f'border-color:{GREY}; background:#E2E8F0;')
        + src('wy-s', '출처: Uproxx (2022.4.25)', 540, 890)
        + card('wy-sweet', 300, 420, 400, '너무 달다', '<b style="color:#DC2626">감점</b>', 'border-color:#DC2626;')
        + card('wy-spicy', 780, 420, 380, '너무<br>스파이시', '<b style="color:#DC2626">감점</b>', 'border-color:#DC2626;'))
d7 = dur('why', 1)
js = [BLUR_IN.format('wy'),
      pop('#wy-q', b[0] + 0.3, 4), out_(['#wy-q'], b[1] - 0.1, 0.12),
      card_in('#wy-top', b[1] + 0.2, 'x: -300'), fade_in('#wy-s', b[1] + 0.4),
      card_in('#wy-low', b[1] + d7 * 0.6, 'x: 300'),
      out_(['#wy-top', '#wy-low'], b[2] - 0.1, 0.12),
      pop('#wy-sweet', b[2] + 0.2, -3), pop('#wy-spicy', b[2] + dur('why', 2) * 0.35, 3)]
out['why'] = scene('why', f'<style>{ADD_CSS}</style><div id="wy-world-wrap" class="wwrap">{why_world}{html}</div>', '\n    '.join(js))

# ===================== 4: famous — 술째리고 앱 화면: 가쿠빈 · 조니워커 블랙 · 제임슨 (대사 9~10) =====================
b = BT['famous']; p = 'fa'
fam_world = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 9)}</svg>'
FAM = [('kakubin', 290, -5, '깔끔'), ('jwblack', 540, 0, '스모키'), ('jameson', 790, 5, '부드러움')]
html = (boom('fa-q', '하이볼 대표선수?', 540, 600, 88, YEL)
        + ''.join(app(f'fa-a{k}', n, cx, 400, 270, 350, r) for k, (n, cx, r, kw) in enumerate(FAM))
        + ''.join(chip_at(f'fa-k{k}', kw, cx, 790, 'font-size:36px; border-color:#B45309; color:#B45309;') for k, (n, cx, r, kw) in enumerate(FAM))
        + src('fa-s', '술째리고 앱 화면', 540, 360))
d10 = dur('famous', 1)
js = [BLUR_IN.format('fa'),
      pop('#fa-q', b[0] + 0.2, -3), out_(['#fa-q'], b[1] - 0.1, 0.12),
      fade_in('#fa-s', b[1]),
      *[card_in(f'#fa-a{k}', b[1] + d10 * f, 'y: 160', r) for k, ((n, cx, r, kw), f) in enumerate(zip(FAM, (0.02, 0.27, 0.55)))],
      *[pop(f'#fa-k{k}', b[1] + d10 * f + 0.3) for k, f in enumerate((0.02, 0.27, 0.55))]]
out['famous'] = scene('famous', f'<style>{ADD_CSS}</style><div id="fa-world-wrap" class="wwrap">{fam_world}{html}</div>', '\n    '.join(js))

# ===================== 5: market — 37.5% → 76.9% 막대 → 4분의 3 도넛 + 블랙서클 (대사 11~12) =====================
b = BT['market']; p = 'mk'
H100 = 360
B1, B2 = round(H100 * 0.375), round(H100 * 0.769)
R, C = 130, 2 * 3.14159 * 130
mk_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 4, 900)}
  <g id="mk-bars">
    <rect id="mk-b1" x="250" y="{860 - B1}" width="200" height="{B1}" rx="12" fill="{GREY}" stroke="{INK}" stroke-width="5"/>
    <rect id="mk-b2" x="630" y="{860 - B2}" width="200" height="{B2}" rx="12" fill="{TOMATO}" stroke="{INK}" stroke-width="5"/>
    <text x="350" y="{840 - B1}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="56" fill="{CREAM}" id="mk-t1" opacity="0">37.5%</text>
    <text x="730" y="{840 - B2}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="64" fill="{YEL}" id="mk-t2" opacity="0">76.9%</text>
  </g>
  <g id="mk-donut" opacity="0">
    <circle cx="540" cy="630" r="{R}" fill="none" stroke="#3A2414" stroke-width="56"/>
    <circle id="mk-arc" cx="540" cy="630" r="{R}" fill="none" stroke="{TOMATO}" stroke-width="56" stroke-dasharray="{C:.1f}" stroke-dashoffset="{C:.1f}" transform="rotate(-90 540 630)"/>
    <text x="540" y="615" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="62" fill="{CREAM}">4분의 3+</text>
    <text x="540" y="670" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="30" fill="#F6D9B8">3만 원 미만</text>
  </g>
</svg>'''
html = (chip_at('mk-c0', '세븐일레븐 위스키 매출 중 3만 원 미만', 540, 380, 'font-size:34px;')
        + f'<div id="mk-y1" style="position:absolute; left:250px; top:870px; width:200px; text-align:center; font-size:32px; font-weight:800; color:{CREAM};">2021년</div>'
        + f'<div id="mk-y2" style="position:absolute; left:630px; top:870px; width:200px; text-align:center; font-size:32px; font-weight:800; color:{CREAM};">2026년 8월</div>'
        + src('mk-s', '출처: 세계일보 (2026.10.11)', 540, 445)
        + card('mk-bc', 540, 805, 700, '', '세븐일레븐 블랙서클 1만9천 원<br>“하이볼·홈술 수요 공략”', 'padding:10px 18px;'))
d11, d12 = dur('market', 0), dur('market', 1)
js = [BLUR_IN.format('mk'),
      pop('#mk-c0', b[0] + 0.2), fade_in('#mk-s', b[0] + 0.4),
      f'tl.fromTo("#mk-b1", {{ attr: {{ y: 860, height: 0 }} }}, {{ attr: {{ y: {860 - B1}, height: {B1} }}, duration: 0.5, ease: "power2.out" }}, {round(b[0] + d11 * 0.45, 2)});',
      fade_in('#mk-t1', b[0] + d11 * 0.5, 0.2),
      f'tl.fromTo("#mk-b2", {{ attr: {{ y: 860, height: 0 }} }}, {{ attr: {{ y: {860 - B2}, height: {B2} }}, duration: 0.6, ease: "power2.out" }}, {round(b[0] + d11 * 0.75, 2)});',
      fade_in('#mk-t2', b[0] + d11 * 0.8, 0.2),
      out_(['#mk-bars', '#mk-c0', '#mk-y1', '#mk-y2'], b[1] - 0.1, 0.15),
      fade_in('#mk-donut', b[1], 0.2),
      f'tl.to("#mk-arc", {{ strokeDashoffset: {C * (1 - 0.769):.1f}, duration: 0.9, ease: "power2.out" }}, {round(b[1] + 0.15, 2)});',
      pop('#mk-bc', b[1] + d12 * 0.5)]
out['market'] = scene('market', f'<style>{ADD_CSS}</style><div id="mk-world-wrap" class="wwrap">{mk_world}{html}</div>', '\n    '.join(js))

# ===================== 6: budget — 짐빔 화이트(이름 카드) · 에반 윌리엄스 블랙(앱 화면) (대사 13~14) =====================
b = BT['budget']; p = 'bu'
bu_world = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 13)}</svg>'
html = (boom('bu-q', '가성비 픽?', 540, 600, 100, YEL)
        + card('bu-jb', 300, 480, 380, '짐빔 화이트', '편의점에서<br>쉽게 구함', f'border-color:{COLD};')
        + app('bu-ev', 'evan', 760, 410, 290, 376, 4)
        + chip_at('bu-k', '43도 · 운 좋으면 2만 원 초반', 760, 815, 'font-size:30px; border-color:#B45309; color:#B45309;')
        + src('bu-s', '출처: GQ 코리아 (2026.11.21) · 앱 화면: 술째리고', 540, 365))
d14 = dur('budget', 1)
js = [BLUR_IN.format('bu'),
      pop('#bu-q', b[0] + 0.2, -3), out_(['#bu-q'], b[1] - 0.1, 0.12),
      card_in('#bu-jb', b[1] + 0.1, 'x: -300', -3), fade_in('#bu-s', b[1] + 0.3),
      card_in('#bu-ev', b[1] + d14 * 0.45, 'x: 300', 4), pop('#bu-k', b[1] + d14 * 0.6)]
out['budget'] = scene('budget', f'<style>{ADD_CSS}</style><div id="bu-world-wrap" class="wwrap">{bu_world}{html}</div>', '\n    '.join(js))

# ===================== 7: end — 앱 화면 넷 + 술째리고 앱 → 좋아요·팔로우 (대사 15~16) =====================
b = BT['end']; p = 'en'
end_world = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, 3)}</svg>'
HEART = '<svg width="44" height="40" viewBox="-42 -38 84 64"><path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#fff"/></svg>'
PILL = "opacity:0; display:inline-flex; align-items:center; gap:14px; border:5px solid " + INK + "; border-radius:999px; padding:12px 34px; font-family:'Wanted Sans'; font-weight:800; font-size:50px;"
MINI = [('kakubin', 195), ('jwblack', 425), ('jameson', 655), ('evan', 885 - 30)]
PH = 800; PW, PT = round(PH * 1040 / 1444), 215 - DY   # 월드가 DY 만큼 내려가 있다: 실제 위 215px ~ 말풍선(1040) 위
html = (f'''<div id="en-ph" style="position:absolute; left:{540 - PW // 2}px; top:{PT}px; width:{PW}px; height:{PH}px; border:6px solid {INK}; border-radius:34px; overflow:hidden; background:#fff; box-shadow:0 14px 0 rgba(0,0,0,0.35); opacity:0;">
      <video id="en-vid" class="clip" src="{APP_VID}" data-start="{b[0]}" data-duration="{APP_VID_SEC}" data-track-index="0" muted playsinline style="width:100%; height:100%; object-fit:cover; display:block;"></video>
      <div style="position:absolute; left:0; right:0; bottom:14px; display:flex; justify-content:center;"><span id="en-lb" class="src" data-layout-ignore style="position:static; background:rgba(14,26,43,0.78); color:#fff;">술째리고 앱 실제 화면</span></div>
      <div id="en-hl" style="position:absolute; left:{round(PW * 0.088)}px; top:{round(PH * 0.602)}px; width:{round(PW * 0.808)}px; height:{round(PH * 0.152)}px; border:6px solid {TOMATO}; border-radius:18px; opacity:0;"></div></div>'''

        + f'''<div style="position:absolute; left:90px; top:520px; width:900px; display:flex; justify-content:center; gap:26px;">
      <div id="en-like" style="{PILL} background:#E5484D; color:#fff;">{HEART}좋아요</div>
      <div id="en-follow" style="{PILL} background:#fff; color:{INK};">+ 팔로우</div></div>''')
d16 = dur('end', 1)
js = [BLUR_IN.format('en'),
      f'tl.fromTo("#en-ph", {{ opacity: 0, y: 80, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.4)" }}, {round(b[0] - 0.05, 2)});',
      fade_in('#en-lb', b[0] + 0.2),
      f'tl.fromTo("#en-hl", {{ opacity: 0, scale: 1.15 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {round(b[0] + APP_FREEZE + 0.1, 2)});',
      out_(['#en-ph', '#en-lb'], b[1] - 0.2, 0.15),
      pop('#en-like', round(b[1] + d16 * 0.3, 2), -3), pop('#en-follow', round(b[1] + d16 * 0.45, 2), 3),
      f'tl.to("#en-like", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d16 * 0.3 + 0.6, 2)});',
      f'tl.to("#en-follow", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d16 * 0.45 + 0.6, 2)});']
out['end'] = scene('end', f'<style>{ADD_CSS}</style><div id="en-world-wrap" class="wwrap">{end_world}{html}</div>', '\n    '.join(js))


for w, h in out.items():
    (comp / f'{w}.html').write_text(h, encoding='utf-8')

# ---------- 고정 틀: 뒤판 + 앞판(배지·제목·째리·주린이·말풍선·자막) ----------
S0 = STARTS['hook']
CHAPTERS = [(S0, '비싼 만큼 맛있을까?'), (STARTS['test'], '하이볼 블라인드 시음'), (STARTS['why'], '안 묻히는 위스키는?'),
            (STARTS['famous'], '하이볼 대표 위스키'), (STARTS['market'], '편의점 위스키 근황'), (STARTS['budget'], '가성비 추천'),
            (STARTS['end'], ''), (STARTS['end'] + BT['end'][1], '도움 됐다면?')]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{t}</div>' for k, (s, t) in enumerate(CHAPTERS))
ch_js = []
for k, (s, t) in enumerate(CHAPTERS):
    ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {s + 0.05:.2f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {CHAPTERS[k + 1][0] - 0.14:.2f});')

# 말하는 사람: 꼬리 방향·뛰기·입(주린이)
LINES = [(round(STARTS[w] + c[1], 2), round(c[3]['end'] - c[3]['head'], 2), c[4]) for w in ORDER for c in CAP[w]]
spk_js = ['tl.set("#fr-tailJ", { opacity: 1 }, 0); tl.set("#fr-tailR", { opacity: 0 }, 0); tl.set("#jr-m", { scaleY: 0.3, transformOrigin: "50% 0%" }, 0);']
for t, d, who in LINES:
    if who == 'J':
        spk_js.append(f'tl.set("#fr-tailJ", {{ opacity: 1 }}, {t}); tl.set("#fr-tailR", {{ opacity: 0 }}, {t});')
        spk_js.append(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t});')
    else:
        n = max(1, int(d / 0.24))
        spk_js.append(f'tl.set("#fr-tailJ", {{ opacity: 0 }}, {t}); tl.set("#fr-tailR", {{ opacity: 1 }}, {t});')
        spk_js.append(f'tl.to("#jr", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t});')
        spk_js.append(f'tl.to("#jr-m", {{ scaleY: 1, duration: 0.12, yoyo: true, repeat: {n * 2 - 1}, ease: "sine.inOut" }}, {t});')
# 주린이 반응: 첫 질문에 갸웃, "탄산이랑 잘 맞느냐구나!"에 왕관
T_Q = STARTS['hook'] + BT['hook'][0]
T_GO = STARTS['test'] + BT['test'][3]
spk_js += [f'tl.to("#jr", {{ rotation: -10, duration: 0.2, yoyo: true, repeat: 1, transformOrigin: "50% 100%" }}, {T_Q + 0.3:.2f});',
           f'tl.fromTo("#jr-crown", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "bounce.out" }}, {T_GO + 0.3:.2f});',
           f'tl.to("#jr-crown", {{ opacity: 0, duration: 0.2 }}, {STARTS["why"]:.2f});']

grain_lines = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
all_caps = ''.join(caps(w) for w in ORDER if CAP[w])
all_caps_js = '\n    '.join(caps_js(w, STARTS[w]) for w in ORDER if CAP[w])
frame = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #120A05; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["frame"] = tl;
  </script>
</template>
"""
(comp / 'frame.html').write_text(frame, encoding='utf-8')
front = f"""<template>
  <style>{CSS}
    #root {{ color: {CREAM}; }}
    #fr-top {{ position: absolute; left: 0; top: 0; width: 1080px; height: 640px; background: linear-gradient(180deg, rgba(10,6,3,0.55) 0%, rgba(10,6,3,0.35) 60%, rgba(10,6,3,0) 100%); }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 330px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 384px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 76px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; }}
    #fr-jjeri {{ position: absolute; left: 14px; top: 1094px; width: 188px; }}
    #fr-bubble {{ position: absolute; left: 222px; top: 1040px; width: 630px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tailJ {{ position: absolute; left: 184px; top: 1114px; width: 44px; height: 52px; }}
    #fr-tailR {{ position: absolute; left: 846px; top: 1114px; width: 44px; height: 52px; }}
    #jr {{ position: absolute; left: 872px; top: 1044px; width: 146px; height: 190px; }}
    #jr-f {{ position: absolute; left: 3px; top: 0; width: 140px; height: 140px; border-radius: 50%; background: {PINK}; border: 4px solid {INK}; }}
    #jr-f .e {{ position: absolute; top: 50px; width: 16px; height: 24px; border-radius: 8px; background: #0E1A2B; }}
    #jr-f .gl {{ position: absolute; top: 42px; width: 42px; height: 38px; border: 5px solid #0E1A2B; border-radius: 12px; }}
    #jr-m {{ position: absolute; left: 46px; top: 94px; width: 40px; height: 16px; border-radius: 0 0 20px 20px; background: #0E1A2B; }}
    #jr-n {{ position: absolute; left: 0; top: 146px; width: 146px; text-align: center; font-size: 28px; font-weight: 800; color: {PINK}; -webkit-text-stroke: 5px {INK}; paint-order: stroke fill; }}
    #jr-bow {{ position: absolute; left: 92px; top: -6px; width: 62px; height: 40px; transform: rotate(18deg); }}
    #jr-f .bl {{ position: absolute; top: 88px; width: 22px; height: 12px; border-radius: 50%; background: #F43F5E; opacity: 0.45; }}
    #jr-crown {{ position: absolute; left: 33px; top: -62px; width: 80px; height: 64px; opacity: 0; }}
    #fr-jn {{ position: absolute; left: 14px; top: 1300px; width: 188px; text-align: center; font-size: 30px; font-weight: 800; color: {YEL}; -webkit-text-stroke: 5px {INK}; paint-order: stroke fill; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-family: 'Pretendard'; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="front" data-width="1080" data-height="1920">
    <div id="fr-chrome">
    <svg id="fr-counter" viewBox="0 0 1080 590" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="1080" height="590" fill="#8A4A26"/><rect x="0" y="0" width="1080" height="30" fill="#A8693A"/><rect x="0" y="30" width="1080" height="8" fill="#5A2E14"/>{grain_lines}
    </svg>
    <div id="fr-handle" data-layout-ignore>술째리고 &nbsp;@sooljjerigo</div>
      <div id="fr-top"></div>
      <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 위스키</span></div>
      {ch_html}
      <img id="fr-jjeri" src="assets/img/jjeri.svg" alt="째리">
      <div id="jr">
        <div id="jr-f"><div class="e" style="left:40px"></div><div class="e" style="left:84px"></div><div class="gl" style="left:18px"></div><div class="gl" style="left:76px"></div><div class="bl" style="left:12px"></div><div class="bl" style="left:106px"></div><div id="jr-m"></div></div>
        <svg id="jr-bow" viewBox="0 0 70 44" xmlns="http://www.w3.org/2000/svg"><path d="M35 22 L6 4 C0 14 0 30 6 40 Z M35 22 L64 4 C70 14 70 30 64 40 Z" fill="#E11D48" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><circle cx="35" cy="22" r="8" fill="#FB7185" stroke="{INK}" stroke-width="4"/></svg>
        <svg id="jr-crown" viewBox="0 0 80 64" xmlns="http://www.w3.org/2000/svg"><path d="M6 58 L12 14 L28 34 L40 6 L52 34 L68 14 L74 58 Z" fill="#FACC15" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/><circle cx="40" cy="6" r="5" fill="#FDE68A" stroke="{INK}" stroke-width="3"/></svg>
        <div id="jr-n">주린이</div>
      </div>
      <div id="fr-bubble"></div>
      <svg id="fr-tailJ" viewBox="0 0 44 52" xmlns="http://www.w3.org/2000/svg"><polygon points="44,4 4,26 44,48" fill="{CREAM}"/><polyline points="40,6 4,26 40,46" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></svg>
      <svg id="fr-tailR" viewBox="0 0 44 52" xmlns="http://www.w3.org/2000/svg"><polygon points="0,4 40,26 0,48" fill="{CREAM}"/><polyline points="4,6 40,26 4,46" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></svg>
    </div>
    {all_caps}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#fr-chrome", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2 }}, {S0 - 0.1:.2f});
    tl.set("#fr-jjeri", {{ y: 0 }}, 0);
    {chr(10).join('    ' + j for j in spk_js)}
    {chr(10).join('    ' + j for j in ch_js)}
    tl.to(["#fr-badgebox", "#fr-top"], {{ opacity: 0, duration: 0.15 }}, {STARTS['end']:.2f});
    tl.to(["#fr-badgebox", "#fr-top"], {{ opacity: 1, duration: 0.2 }}, {STARTS['end'] + BT['end'][1] - 0.1:.2f});
    {all_caps_js}
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["front"] = tl;
  </script>
</template>
"""
(comp / 'front.html').write_text(front, encoding='utf-8')

# ---------- 소리 (배경음 없음) ----------
S = STARTS
bh, bt, bw, bf, bm, bb, be = BT['hook'], BT['test'], BT['why'], BT['famous'], BT['market'], BT['budget'], BT['end']
SFX = [('whisky/stamp', S['thumb'] + 0.02),
       ('whisky/swish', S['hook']), ('whisky/pour', S['hook'] + 0.2), ('pop', S['hook'] + bh[0] + 1.0),
       ('whisky/swish', S['test']), ('whisky/glass_set', S['test'] + 0.15), ('sake/fizz', S['test'] + 0.5), ('click-soft', S['test'] + bt[0] + 0.4),
       ('click-soft', S['test'] + bt[1] + dur('test', 1) * 0.15), ('whisky/shine', S['test'] + bt[1] + dur('test', 1) * 0.6),
       ('sake/ding', S['test'] + bt[2] + 0.2), ('pop', S['test'] + bt[2] + 0.5), ('pop', S['test'] + bt[3] + 0.3),
       ('whisky/tap', S['test'] + bt[4] + 0.6), ('whisky/tap', S['test'] + bt[4] + dur('test', 4) * 0.3 + 0.14), ('whisky/tap', S['test'] + bt[4] + dur('test', 4) * 0.3 + 0.42),
       ('pop', S['test'] + bt[4] + dur('test', 4) * 0.55),
       ('whisky/swish', S['why']), ('pop', S['why'] + bw[0] + 0.3), ('whisky/swish', S['why'] + bw[1] + 0.2), ('whisky/swish', S['why'] + bw[1] + dur('why', 1) * 0.6),
       ('sake/buzzer', S['why'] + bw[2] + 0.2), ('sake/buzzer', S['why'] + bw[2] + dur('why', 2) * 0.35),
       ('whisky/swish', S['famous']), ('pop', S['famous'] + bf[0] + 0.2),
       *[('whisky/swish', S['famous'] + bf[1] + dur('famous', 1) * f) for f in (0.02, 0.27, 0.55)],
       ('whisky/swish', S['market']), ('click-soft', S['market'] + bm[0] + 0.2), ('whisky/coin', S['market'] + bm[0] + dur('market', 0) * 0.75),
       ('whisky/shine', S['market'] + bm[1] + 0.15), ('click-soft', S['market'] + bm[1] + dur('market', 1) * 0.5),
       ('whisky/swish', S['budget']), ('pop', S['budget'] + bb[0] + 0.2), ('whisky/swish', S['budget'] + bb[1] + 0.1), ('whisky/swish', S['budget'] + bb[1] + dur('budget', 1) * 0.45),
       ('whisky/swish', S['end']), ('whisky/tap', S['end'] + be[0] + 0.2), ('whisky/tap', S['end'] + be[0] + 2.9), ('whisky/shine', S['end'] + be[0] + APP_FREEZE + 0.1)]
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'impact-bass-1': 0.073, 'whisky/swish': 0.27, 'whisky/pour': 0.05}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'impact-bass-1': 2.1, 'whisky/glass_set': 0.5, 'whisky/stamp': 0.45, 'whisky/heavy': 0.7,
       'whisky/pour': 1.5, 'whisky/shine': 0.98, 'whisky/tap': 0.12, 'whisky/swish': 0.55, 'whisky/coin': 0.6,
       'sake/buzzer': 0.55, 'sake/fizz': 1.6, 'sake/steam': 1.3, 'sake/ding': 1.2, 'sake/ice': 0.43}
VOL = {'pop': 0.4, 'click-soft': 0.45, 'impact-bass-1': 0.3, 'whisky/glass_set': 0.45, 'whisky/stamp': 0.6, 'whisky/heavy': 0.55,
       'whisky/pour': 0.4, 'whisky/shine': 0.35, 'whisky/tap': 0.5, 'whisky/swish': 0.35, 'whisky/coin': 0.4,
       'sake/buzzer': 0.45, 'sake/fizz': 0.4, 'sake/steam': 0.35, 'sake/ding': 0.45, 'sake/ice': 0.45}
hosts = '\n      '.join(f'<div id="{w}" data-composition-id="{w}" data-composition-src="compositions/{w}.html" data-start="{S[w]}" data-duration="{SCN[w]}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:2"></div>' for w in ORDER)
vo_tags = '\n      '.join(f'<audio id="vo{c[3]["k"]:02d}" class="clip" src="{c[3]["file"]}" data-start="{round(S[w] + c[1], 3)}" data-duration="{round(c[3]["end"] - c[3]["head"], 3)}" data-media-start="{c[3]["head"]}" data-track-index="3" data-volume="1"></audio>' for w in ORDER for c in CAP[w])
sfx_tags = '\n      '.join(f'<audio id="sfx{k:02d}" class="clip" src="assets/sfx/{f}.mp3" data-start="{max(0, round(t - PEAK.get(f, 0.005) + 1 / 30, 3))}" data-duration="{LEN[f]}" data-track-index="{10 + k}" data-volume="{VOL[f]}"></audio>' for k, (f, t) in enumerate(SFX))
(root / 'index.html').write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/lib/gsap.min.js"></script>
    <style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #120A05; }}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
      <div id="frame" data-composition-id="frame" data-composition-src="compositions/frame.html" data-start="0" data-duration="{TOTAL}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:1"></div>
      {hosts}
      <div id="front" data-composition-id="front" data-composition-src="compositions/front.html" data-start="0" data-duration="{TOTAL}" data-track-index="2" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:3"></div>
      {vo_tags}
      {sfx_tags}
    </div>
    <script>window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
""", encoding='utf-8')
print('total', TOTAL, {w: (STARTS[w], SCN[w]) for w in ORDER})
