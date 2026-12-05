"""술째리고 · 사케 마시는 법 「사케는 무조건 뜨겁게?」 대화형 — 위스키 v31 틀(앞판·세계·자막)에 상대역 주린이를 더했다.
세계 6개: hook(김 나는 도쿠리 vs 차가운 병) · meter(온도계·이름 칩) · label(라벨로 온도 고르기) · mix(겐슈·미즈와리·하이볼)
· water(와라기미즈·소주잔 유머) · end(앱 홍보). 기획: docs/기획_째리의술해부_사케마시는법_v3_대화형_2026-12-05.md
다시: python tools/tts_gemini.py (대사 바꿀 때) → python tools/build.py → npx --yes hyperframes@0.9.72 check --safe-zone reels
배경음 없음. 그림 좌표는 화면 좌표(1080×1920), 세계는 DY 만큼 아래로 내려 그린다."""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
comp.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))
from script import BEATS
import whisky_art as W
import sake_art as K

NAVY, INK, CREAM, TOMATO, YEL, PINK = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A', '#FF8FB8'
COLD, WARM, LBL, MIX = '#1D4ED8', '#C2410C', '#047857', '#7C3AED'
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }
    @font-face { font-family: 'Yuji Syuku'; src: url('assets/fonts/YujiSyuku-sake.woff2'); font-weight: 400; }"""

# ---------- 시간표: 음성이 시계 ----------
VO = json.loads((root / 'assets' / 'vo' / 'vo.json').read_text(encoding='utf-8'))
assert len(VO) == len(BEATS), (len(VO), len(BEATS))
GAP = 0.24
LEAD = {'hook': 0.25, 'thumb': 0.0}
TAIL = {'thumb': 0.5, 'end': 2.2, 'water': 0.5, 'mix': 0.7}
ORDER = ['thumb', 'hook', 'meter', 'label', 'mix', 'water', 'end']
DY = 110
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.15); BT[w] = []; CAP[w] = []
    for v, (bw, who, text) in zip(VO, BEATS):
        if bw != w:
            continue
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v, who])
        words = len(text.replace('\n', ' ').split())   # 읽기 바닥: 0.5초 + 단어당 0.3초
        t += round(max(v['end'] - v['head'] + GAP, 0.5 + 0.3 * words), 3)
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


KW = [('유키비에', COLD), ('하나비에', COLD), ("'비에'", COLD), ('누루캉', WARM), ('아츠캉', WARM), ("'캉'", WARM),
      ('긴조', LBL), ('차갑게!', COLD), ('따뜻하게.', WARM), ('겐슈', MIX), ('미즈와리', MIX), ('하이볼', MIX), ('다시와리', '#B45309'),
      ('와라기미즈', '#0369A1'), ('술째리고', TOMATO), ('땡!', '#DC2626')]


def color_kw(text):
    for w, c in KW:
        text = text.replace(w, f'\x00{w}\x01')
    for w, c in KW:
        text = text.replace(f'\x00{w}\x01', f'<b style="color:{c}">{w}</b>')
    return text.replace('\n', '<br>')


def caps(w):
    return '<div class="capbox">' + ''.join(f'<div id="{w}-cap{k}" class="captext"><span>{color_kw(c[0])}</span></div>' for k, c in enumerate(CAP[w])) + '</div>'


def caps_js(w, off=0.0):
    js = []
    for k, (t, a, b, v, who) in enumerate(CAP[w]):
        e = f'#{w}-cap{k}'
        js.append(f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {round(off + a, 3)});')
        if b is None:   # 장면의 마지막 자막은 다음 장면 첫 자막이 뜰 때까지 둔다
            nxt = [x for x in ORDER[ORDER.index(w) + 1:] if CAP[x]]
            b = (STARTS[nxt[0]] + CAP[nxt[0]][0][1] - off) if nxt else SCN[w] - 0.15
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
    return W.defs(p) + K.defs(p)


def bar_bg(p, seed=3, y=860):
    return f'{W.backdrop(p)}{W.bokeh(p, seed)}{W.bar(p, y)}'


BLUR_IN = 'tl.fromTo("#{0}-world-wrap", {{ filter: "blur(10px)" }}, {{ filter: "blur(0px)", duration: 0.25, ease: "power3.out" }}, 0);'
out = {}

# ===================== 0: 후킹 썸네일(맨 앞 1.2초, 업로드 썸네일 PNG 도 이 장면) =====================
# 2026-12-05 운영자: "너무 단순해서 안 땡긴다 → 맛있게 마시는 법 설명 쪽으로 유인". 데운 술 따르기 · 하이볼 · 얼음 버킷 셋을 한 화면에.
p = 'th'
ICE = ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{w}" rx="9" fill="#EAF6FF" fill-opacity="0.92" stroke="#8CC4EC" stroke-width="3" transform="rotate({r} {x + w / 2} {y + w / 2})"/>'
              f'<path d="M{x + 8} {y + 10} l{w * 0.4:.0f} 0" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
              for x, y, w, r in [(680, 1080, 54, 14), (735, 1066, 60, -10), (800, 1078, 50, 22), (852, 1070, 58, -6), (900, 1086, 46, 12)])
bucket = (f'<path d="M660 1110 L940 1110 L918 1326 L682 1326 Z" fill="url(#th-steel)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
          f'<rect x="648" y="1098" width="304" height="26" rx="12" fill="#E5E7EB" stroke="{INK}" stroke-width="5"/>'
          f'<path d="M690 1140 L706 1310" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity="0.55"/>'
          f'<path d="M900 1140 L888 1310" stroke="#94A3B8" stroke-width="6" stroke-linecap="round" opacity="0.6"/>'
          + ''.join(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" opacity="0.8"/>' for x, y in [(730, 1180), (760, 1240), (860, 1200), (830, 1270), (790, 1160)]))
thumb_world = f"""<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  <defs>
    <radialGradient id="th-warm" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FF9A3C" stop-opacity="0.55"/><stop offset="1" stop-color="#FF9A3C" stop-opacity="0"/></radialGradient>
    <radialGradient id="th-cool" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#5AB4FF" stop-opacity="0.5"/><stop offset="1" stop-color="#5AB4FF" stop-opacity="0"/></radialGradient>
    <linearGradient id="th-steel" x1="0" x2="1"><stop offset="0" stop-color="#9CA3AF"/><stop offset="0.3" stop-color="#F3F4F6"/><stop offset="0.65" stop-color="#C7CDD6"/><stop offset="1" stop-color="#6B7280"/></linearGradient>
  </defs>
  {W.backdrop(p)}{W.bokeh(p, 5, 26, 700, 1300)}
  <ellipse cx="290" cy="1120" rx="420" ry="360" fill="url(#th-warm)"/><ellipse cx="800" cy="1120" rx="400" ry="360" fill="url(#th-cool)"/>
  {W.bar(p, 1330)}
  <g transform="translate(176 1068) rotate(62) translate(0 100)">{K.tokkuri(p, 'th-tk', 0, 0, 1.0)}</g>
  <path d="M306 996 C330 1040 338 1120 336 1236" stroke="#FFE7B0" stroke-width="12" stroke-linecap="round" fill="none" opacity="0.95"/>
  <path d="M306 996 C330 1040 338 1120 336 1236" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none" opacity="0.8"/>
  {K.ochoko(p, 'th-oc', 336, 1330, 1.5)}
  {K.steam('th-st', 300, 1190, 3, 130)}
  <g transform="rotate(9 800 1250)">{K.sake_bottle(p, 'th-bt', 800, 1250, 0.95, labels=('冷',), frost=True)}</g>
  {bucket}{ICE}
  {K.highball(p, 'th-hb', 560, 1330, 0.78)}
</svg>"""
TH_CSS = """
    .th-t { position: absolute; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.04em;
             -webkit-text-stroke: 12px #120A05; paint-order: stroke fill; }
    .th-row { position: absolute; left: 60px; right: 60px; top: 712px; display: flex; justify-content: center; gap: 16px; }
    .th-c { font-family: 'Wanted Sans'; font-weight: 800; font-size: 44px; padding: 8px 22px; border-radius: 18px; border: 5px solid #120A05; white-space: nowrap; }
"""
thumb_html = (f'<div class="th-t" style="top:318px; font-size:104px; color:#fff;">사케, 이렇게 마셔야</div>'
              f'<div class="th-t" style="top:438px; font-size:200px; color:{YEL};">맛있다!</div>'
              '<div class="th-row">'
              '<span class="th-c" style="background:#FB923C; color:#1F0A00;">아츠캉 50℃</span>'
              '<span class="th-c" style="background:#C4B5FD; color:#1E1047;">하이볼</span>'
              '<span class="th-c" style="background:#93C5FD; color:#0B1F4A;">유키비에 5℃</span></div>')
js = ['tl.set(["#th-st0", "#th-st1", "#th-st2"], { opacity: 0.85 }, 0);',
      'tl.set(["#th-hb-sk", "#th-hb-sd"], { opacity: 0.9 }, 0);',
      'tl.set(["#th-hb-b0", "#th-hb-b2", "#th-hb-b4", "#th-hb-b6"], { opacity: 0.9, y: -120 }, 0);']
out['thumb'] = scene('thumb', f'<style>{TH_CSS}</style><div style="position:absolute; inset:0;">{thumb_world}{thumb_html}</div>', '\n    '.join(js))

# ===================== 세계 1: hook — 아츠캉! → 땡! (대사 0~1) =====================
b = BT['hook']; p = 'hk'
hook_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 3)}
  <g id="hk-tkw">{K.tokkuri(p, 'hk-tk', 360, 900, 1.15)}{K.steam('hk-st', 360, 600, 3, 130)}</g>
  <g id="hk-btw">{K.sake_bottle(p, 'hk-bt', 740, 900, 0.85, labels=('冷',), frost=True)}</g>
  {heart('hk-h0', 360, 520, 1.2)}{heart('hk-h1', 740, 440, 1.2)}
</svg>'''
html = (boom('hk-atsu', '아츠캉!', 360, 470, 92, '#FDBA74')
        + boom('hk-ddang', '땡!', 540, 600, 170, '#F87171')
        + chip_at('hk-c0', '차갑게도 OK', 740, 520, f'border-color:{COLD}; color:{COLD};')
        + chip_at('hk-c1', '데워서도 OK', 360, 520, f'border-color:{WARM}; color:{WARM};'))
d1 = dur('hook', 1)
js = [BLUR_IN.format('hk'),
      'tl.fromTo("#hk-tkw", { x: -500 }, { x: 0, duration: 0.45, ease: "power3.out" }, 0.05);',
      'tl.set("#hk-btw", { opacity: 0 }, 0);',
      *steam_js('hk-st', 0.5, rounds=4, gap=0.8),
      pop('#hk-atsu', b[0] + 1.9, -6),
      out_(['#hk-atsu'], b[1] - 0.05, 0.1),
      f'tl.fromTo("#hk-ddang", {{ scale: 2.2, opacity: 0, rotation: -10 }}, {{ scale: 1, opacity: 1, rotation: -4, duration: 0.22, ease: "power4.in", transformOrigin: "50% 50%" }}, {b[1]});',
      f'tl.to("#hk-tkw", {{ x: -14, duration: 0.05, yoyo: true, repeat: 5 }}, {b[1] + 0.22});',
      out_(['#hk-ddang'], b[1] + 0.9),
      f'tl.fromTo("#hk-btw", {{ x: 500, opacity: 1 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "power3.out" }}, {b[1] + 0.8});',
      f'tl.fromTo("#hk-h1", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)", svgOrigin: "740 440" }}, {b[1] + 0.95});',
      pop('#hk-c0', b[1] + 1.0),
      f'tl.fromTo("#hk-h0", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)", svgOrigin: "360 520" }}, {round(b[1] + d1 * 0.72, 2)});',
      pop('#hk-c1', round(b[1] + d1 * 0.72, 2))]
out['hook'] = scene('hook', f'<div id="hk-world-wrap" class="wwrap">{hook_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 2: meter — 온도마다 이름 (대사 2~4) =====================
b = BT['meter']; p = 'mt'
Y0, KK, TX = 915, 8.5, 540
# 2026-12-05 운영자: 이름 칩이 빽빽해 보기 힘들다 → 대표 넷만(유키비에·하나비에 / 누루캉·아츠캉), 상온·나머지 이름은 뺐다.
REP = [('mt-n0', '유키비에', 5, 1, 30, COLD, '#DBEAFE'), ('mt-n1', '하나비에', 10, 1, -30, COLD, '#DBEAFE'),
       ('mt-w2', '누루캉', 40, 1, 34, WARM, '#FFEDD5'), ('mt-w4', '아츠캉', 50, 1, -34, WARM, '#FFEDD5')]
CHIP_AT = {}
chips = ''
for cid, n, t, side, dy, col, bg in REP:
    ty = K.T2Y(t, Y0, KK); cy = ty + dy
    x = TX + side * 70
    chips += (f'<g id="{cid}" opacity="0"><path d="M{TX + side * 30} {ty} L{x} {cy}" stroke="{col}" stroke-width="4"/>'
              + svg_chip(f'{cid}-c', f'{n} {t}℃', x, cy, 'start' if side > 0 else 'end', size=36, fill=bg, stroke=col, color=col) + '</g>')
    CHIP_AT[cid] = (x, cy)
meter_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 9, 950)}
  {K.thermometer(p, 'mt-th', TX, Y0, KK, 58, 'mt-m')}
  {chips}
  {K.sake_bottle(p, 'mt-bt', 160, 950, 0.55, labels=('冷',), frost=True)}
  <g id="mt-tkw">{K.tokkuri(p, 'mt-tk', 930, 950, 0.75)}{K.steam('mt-st', 930, 740, 3, 100)}</g>
</svg>'''
html = (boom('mt-q', '?', 540, 470, 120, '#E5E7EB')
)


def merc(t_c, at, d=0.6):
    # 수은 기둥 높이: y0+20 아래(구슬)부터 위 끝(58℃)까지가 scaleY 1
    full = Y0 + 20 - K.T2Y(58, Y0, KK)
    s = round((Y0 + 20 - K.T2Y(t_c, Y0, KK)) / full, 3)
    return f'tl.to("#mt-m", {{ scaleY: {s}, duration: {d}, ease: "power2.inOut", svgOrigin: "{TX} {Y0 + 20}" }}, {round(at, 2)});'


def hi(sel, at, cx=None, cy=None):
    x, y = CHIP_AT[sel.lstrip('#')]
    return (f'tl.fromTo("{sel}", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)", svgOrigin: "{x} {y}" }}, {round(at, 2)});')


d3, d4 = dur('meter', 1), dur('meter', 2)
js = [BLUR_IN.format('mt'),
      f'tl.set("#mt-m", {{ scaleY: 0.35, svgOrigin: "{TX} {Y0 + 20}" }}, 0);',
      'tl.fromTo("#mt-th", { y: 300, opacity: 0 }, { y: 0, opacity: 1, duration: 0.5, ease: "back.out(1.4)" }, 0.1);',
      pop('#mt-q', b[0] + 0.4), out_(['#mt-q'], b[1] - 0.1),
      # 3 비에: 유키비에 5 · 하나비에 10
      merc(5, b[1] + d3 * 0.42),
      f'tl.fromTo("#mt-bt", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.35 }}, {b[1] + 0.4});',
      hi('#mt-n0', b[1] + d3 * 0.45, TX - 50, K.T2Y(5, Y0, KK)),
      merc(10, b[1] + d3 * 0.75, 0.4), hi('#mt-n1', b[1] + d3 * 0.78, TX - 50, K.T2Y(10, Y0, KK)),
      # 4 캉: 누루캉 40 · 아츠캉 50 + 김
      f'tl.fromTo("#mt-tkw", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.35 }}, {b[2] + 0.4});',
      merc(40, b[2] + d4 * 0.3, 0.7), hi('#mt-w2', b[2] + d4 * 0.36, TX + 50, K.T2Y(40, Y0, KK)),
      merc(50, b[2] + d4 * 0.55, 0.4), hi('#mt-w4', b[2] + d4 * 0.58, TX + 50, K.T2Y(50, Y0, KK)),
      *steam_js('mt-st', b[2] + d4 * 0.68, rounds=3, gap=0.7)]
out['meter'] = scene('meter', f'<div id="mt-world-wrap" class="wwrap">{meter_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 3: label — 차갑게? 따뜻하게? 맛으로 고르기 (대사 5~7) =====================
# 2026-12-05 운영자: 긴조·혼조조 분류표는 와닿지 않는다 → "과일 향은 차갑게 / 쌀 맛 진하고 드라이한 식중주는 따뜻하게"로 쉽게.
b = BT['label']; p = 'lb'
SNOW = ''.join(f'<g transform="translate({x} {y})" opacity="0.9"><path d="M0 -14 L0 14 M-12 -7 L12 7 M-12 7 L12 -7" stroke="#DBEAFE" stroke-width="4" stroke-linecap="round"/></g>'
               for x, y in [(150, 520), (460, 560), (120, 700), (470, 760)])
label_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  <defs><radialGradient id="lb-cool" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#5AB4FF" stop-opacity="0.55"/><stop offset="1" stop-color="#5AB4FF" stop-opacity="0"/></radialGradient>
  <radialGradient id="lb-warm" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FF9A3C" stop-opacity="0.6"/><stop offset="1" stop-color="#FF9A3C" stop-opacity="0"/></radialGradient></defs>
  {bar_bg(p, 13, 950)}
  <ellipse id="lb-gc" cx="300" cy="760" rx="300" ry="300" fill="url(#lb-cool)" opacity="0"/>
  <ellipse id="lb-gw" cx="790" cy="780" rx="300" ry="300" fill="url(#lb-warm)" opacity="0"/>
  <g id="lb-snow" opacity="0">{SNOW}</g>
  <g id="lb-btw">{K.sake_bottle(p, 'lb-bt', 340, 950, 0.95, label_id='lb-l', labels=('吟醸',), frost=True)}</g>
  {W.apple('lb-apple', 190, 780, 0.9)}{K.banana('lb-banana', 200, 880, 1.1)}
  <g id="lb-tkw">{K.tokkuri(p, 'lb-tk', 760, 950, 1.1)}{K.steam('lb-st', 760, 660, 3, 120)}{K.ochoko(p, 'lb-oc', 905, 950, 0.8)}</g>
</svg>'''
html = (boom('lb-q', '?', 540, 600, 130, '#E5E7EB')
        + chip_at('lb-t0', '과일 향 → 차갑게', 330, 470, f'border-color:{COLD}; color:{COLD}; font-size:38px; background:#EFF6FF;')
        + chip_at('lb-t1', '쌀 맛·드라이 → 따뜻하게', 740, 470, f'border-color:{WARM}; color:{WARM}; font-size:36px; background:#FFF7ED;'))
d6, d7 = dur('label', 1), dur('label', 2)
js = [BLUR_IN.format('lb'),
      'tl.fromTo("#lb-btw", { x: -500 }, { x: 0, duration: 0.45, ease: "power3.out" }, 0.1);',
      'tl.fromTo("#lb-tkw", { x: 500 }, { x: 0, duration: 0.45, ease: "power3.out" }, 0.25);',
      pop('#lb-q', b[0] + 0.7), out_(['#lb-q'], b[1] - 0.1),
      # 6 과일 향 → 차갑게 (파란빛·눈송이·사과·바나나)
      fade_in('#lb-gc', b[1] + 0.1, 0.4), fade_in('#lb-snow', b[1] + 0.3, 0.4),
      f'tl.to("#lb-btw", {{ scale: 1.08, duration: 0.3, yoyo: true, repeat: 1, svgOrigin: "340 950" }}, {b[1] + 0.1});',
      pop('#lb-t0', b[1] + 0.3), pop('#lb-apple', b[1] + 0.6, -8), pop('#lb-banana', b[1] + 0.8, 6),
      f'tl.to("#lb-tkw", {{ opacity: 0.35, duration: 0.3 }}, {b[1] + 0.1});',
      f'tl.to("#lb-btw", {{ scale: 1.08, duration: 0.25, yoyo: true, repeat: 1, svgOrigin: "340 950" }}, {round(b[1] + d6 * 0.7, 2)});',
      # 7 쌀 맛·드라이 식중주 → 따뜻하게 (주황빛·김)
      f'tl.to("#lb-tkw", {{ opacity: 1, duration: 0.3 }}, {b[2]});',
      f'tl.to(["#lb-btw", "#lb-apple", "#lb-banana", "#lb-snow", "#lb-gc"], {{ opacity: 0.35, duration: 0.3 }}, {b[2]});',
      fade_in('#lb-gw', b[2] + 0.1, 0.4),
      f'tl.to("#lb-tkw", {{ scale: 1.06, duration: 0.3, yoyo: true, repeat: 1, svgOrigin: "800 950" }}, {b[2] + 0.1});',
      pop('#lb-t1', b[2] + 0.3),
      *steam_js('lb-st', b[2] + 0.5, rounds=3, gap=0.9)]
out['label'] = scene('label', f'<div id="lb-world-wrap" class="wwrap">{label_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 4: mix — 겐슈 · 미즈와리 · 하이볼 · 다시와리 (대사 8~12) =====================
b = BT['mix']; p = 'mx'
stream = (f'<path id="mx-pour" d="M700 640 C660 650 640 700 640 790" stroke="#9AD3F5" stroke-width="12" stroke-linecap="round" fill="none" '
          f'pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/>')
mix_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 17, 950)}
  <g id="mx-a">
    <g id="mx-btw">{K.sake_bottle(p, 'mx-bt', 330, 950, 1.0, labels=('原酒',))}</g>
    {K.ochoko(p, 'mx-oc', 640, 950, 1.3)}
    <g id="mx-wgw">{K.water_glass(p, 'mx-wg', 820, 950, 0.9)}</g>
    {stream}
  </g>
  <g id="mx-hb">{K.highball(p, 'mx-hbg', 540, 950, 1.25)}</g>
  <g id="mx-dw" opacity="0">
    <ellipse cx="560" cy="950" rx="230" ry="26" fill="#000" opacity="0.25"/>
    <path d="M330 790 Q340 950 560 950 Q780 950 790 790 Z" fill="#7F1D1D" stroke="#1F0A00" stroke-width="6"/>
    <path d="M360 830 Q560 870 760 830" stroke="#FBBF24" stroke-width="10" fill="none" opacity="0.7"/>
    <ellipse cx="560" cy="790" rx="230" ry="34" fill="#C58B3A" stroke="#1F0A00" stroke-width="6"/>
    <ellipse cx="560" cy="786" rx="200" ry="24" fill="#E0A955"/>
    <path d="M470 770 L500 738 L530 770 Z" fill="#F5F0E1" stroke="#1F0A00" stroke-width="4"/>
    <rect x="560" y="752" width="70" height="34" rx="10" fill="#B45309" stroke="#1F0A00" stroke-width="4"/>
    <ellipse cx="420" cy="778" rx="34" ry="14" fill="#FDE68A" stroke="#1F0A00" stroke-width="4"/>
    <g id="mx-dwoc">{K.ochoko(p, 'mx-dwo', 860, 950, 0.8)}</g>
    {K.steam('mx-dst', 560, 640, 3, 120)}
  </g>
</svg>'''
html = (boom('mx-ugh', '으…', 330, 470, 84, '#E5E7EB')
        + chip_at('mx-gen', '겐슈 = 물 안 탄 그대로', 540, 470, f'border-color:{MIX}; font-size:38px;')
        + chip_at('mx-mz', '물 조금 = 미즈와리', 540, 470, f'border-color:{MIX}; font-size:38px;')
        + chip_at('mx-hbc', '사케 1 : 탄산수 1', 540, 470, f'border-color:{MIX}; font-size:38px; background:{YEL};')
        + boom('mx-strong', '도수 UP', 330, 560, 60, '#FCA5A5')
        + chip_at('mx-dwc', '사케 + 오뎅 국물 = 다시와리', 540, 470, f'border-color:#B45309; color:#7C2D12; font-size:36px; background:#FFF7ED;')
        + chip_at('mx-next', '다음 편에서 자세히!', 540, 545, f'border-color:{TOMATO}; color:#fff; font-size:34px; background:{TOMATO};'))
d9, d10, d11, d12m = dur('mix', 1), dur('mix', 2), dur('mix', 3), dur('mix', 4)
js = [BLUR_IN.format('mx'),
      'tl.set(["#mx-hb", "#mx-oc", "#mx-wgw"], { opacity: 0 }, 0);',
      'tl.fromTo("#mx-btw", { y: -500, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "power3.in" }, 0.1);',
      'tl.to("#mx-btw", { y: -10, duration: 0.08, yoyo: true, repeat: 1 }, 0.55);',
      pop('#mx-ugh', b[0] + 0.7, -6), out_(['#mx-ugh'], b[1] - 0.1),
      # 9 겐슈
      f'tl.to("#mx-btw", {{ scale: 1.1, duration: 0.25, yoyo: true, repeat: 1, svgOrigin: "330 700" }}, {b[1] + 0.3});',
      pop('#mx-gen', b[1] + 0.3), pop('#mx-strong', b[1] + d9 * 0.75, 6),
      out_(['#mx-gen', '#mx-strong'], b[2] - 0.1),
      # 10 미즈와리: 잔에 물 조금
      fade_in('#mx-oc', b[2] + 0.05, 0.25),
      f'tl.fromTo("#mx-wgw", {{ opacity: 0, x: 200 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }}, {b[2] + 0.1});',
      f'tl.to("#mx-wgw", {{ rotation: -35, duration: 0.35, ease: "power2.inOut", svgOrigin: "820 800" }}, {b[2] + 0.6});',
      f'tl.to("#mx-pour", {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.4, ease: "power2.in" }}, {b[2] + 0.85});',
      f'tl.to("#mx-pour", {{ opacity: 0, duration: 0.25 }}, {b[2] + 1.7});',
      f'tl.to("#mx-wgw", {{ rotation: 0, duration: 0.3 }}, {b[2] + 1.7});',
      pop('#mx-mz', round(b[2] + d10 * 0.55, 2)),
      out_(['#mx-mz'], b[3] - 0.1), out_(['#mx-a'], b[3] - 0.1, 0.25),
      # 11 하이볼: 얼음 → 사케 반 → 탄산 반, 거품
      fade_in('#mx-hb', b[3] - 0.05, 0.2),
      *[f'tl.fromTo("#mx-hbg-ice{k}", {{ y: -400, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.3, ease: "bounce.out" }}, {round(b[3] + 0.05 + k * 0.12, 2)});' for k in range(3)],
      f'tl.to("#mx-hbg-sk", {{ opacity: 0.95, duration: 0.4 }}, {b[3] + 0.5});',
      f'tl.to("#mx-hbg-sd", {{ opacity: 0.85, duration: 0.4 }}, {round(b[3] + d11 * 0.55, 2)});',
      *[f'tl.fromTo("#mx-hbg-b{k}", {{ opacity: 0, y: 0 }}, {{ opacity: 0.9, y: -230, duration: 1.0, ease: "power1.in", repeat: 1 }}, {round(b[3] + d11 * 0.6 + k * 0.09, 2)});' for k in range(8)],
      pop('#mx-hbc', round(b[3] + d11 * 0.35, 2)),
      # 12 다시와리: 오뎅 국물 그릇 + 사케 한 잔, 다음 편 예고
      out_(['#mx-hb', '#mx-hbc'], b[4] - 0.1, 0.25),
      f'tl.fromTo("#mx-dw", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, {b[4]});',
      pop('#mx-dwc', b[4] + 0.4),
      *steam_js('mx-dst', b[4] + 0.5, rounds=3, gap=0.9),
      pop('#mx-next', round(b[4] + d12m * 0.62, 2))]
out['mix'] = scene('mix', f'<div id="mx-world-wrap" class="wwrap">{mix_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 5: water — 와라기미즈 · 소주 유머 (대사 12~14) =====================
b = BT['water']; p = 'wa'
water_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 21, 950)}
  {K.ochoko(p, 'wa-oc', 330, 950, 1.5)}
  <g id="wa-wgw">{K.water_glass(p, 'wa-wg', 600, 950, 1.0)}</g>
  <g id="wa-sjw">{K.soju_glass(p, 'wa-sj', 860, 950, 1.2)}</g>
</svg>'''
html = (chip_at('wa-name', '와라기미즈 = 곁들이는 물', 540, 470, 'border-color:#0369A1; font-size:38px;')
        + chip_at('wa-alt', '사케 한 모금 ↔ 물 한 모금', 540, 545, 'font-size:32px;')
        + boom('wa-what', '?!', 860, 560, 120, '#FCA5A5')
        + boom('wa-pro', '사케 고수!', 540, 520, 92, YEL))
d12 = dur('water', 0)
js = [BLUR_IN.format('wa'),
      'tl.set(["#wa-sjw"], { opacity: 0 }, 0);',
      'tl.fromTo("#wa-oc", { y: 300, opacity: 0 }, { y: 0, opacity: 1, duration: 0.4, ease: "back.out(1.4)" }, 0.05);',
      f'tl.fromTo("#wa-wgw", {{ x: 600 }}, {{ x: 0, duration: 0.6, ease: "power3.out" }}, {b[0] + 0.5});',
      pop('#wa-name', round(b[0] + d12 * 0.4, 2)), pop('#wa-alt', round(b[0] + d12 * 0.48, 2)),
      f'tl.to("#wa-oc", {{ y: -14, duration: 0.2, yoyo: true, repeat: 1 }}, {round(b[0] + d12 * 0.72, 2)});',
      f'tl.to("#wa-wgw", {{ y: -14, duration: 0.2, yoyo: true, repeat: 1 }}, {round(b[0] + d12 * 0.82, 2)});',
      out_(['#wa-name', '#wa-alt'], b[1] - 0.1),
      # 13 주린이: 소주잔
      f'tl.fromTo("#wa-sjw", {{ opacity: 0, y: -300 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power3.in" }}, {b[1] + 0.1});',
      f'tl.to("#wa-sjw", {{ y: -10, duration: 0.08, yoyo: true, repeat: 1 }}, {b[1] + 0.45});',
      pop('#wa-what', b[1] + 0.6, 6), out_(['#wa-what'], b[2] - 0.1),
      # 14 사케 고수
      pop('#wa-pro', b[2] + 0.2, -4),
      f'tl.to("#wa-pro", {{ scale: 1.08, duration: 0.2, yoyo: true, repeat: 3, transformOrigin: "50% 50%" }}, {b[2] + 0.6});']
out['water'] = scene('water', f'<div id="wa-world-wrap" class="wwrap">{water_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 6: end — 앱 홍보(째리) → 좋아요·팔로우(주린이) (대사 15~16) =====================
# 좋아요·팔로우 유도는 이제 기본으로 넣는다(운영자 2026-12-05).
b = BT['end']; D = SCN['end']; p = 'en'
end_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 3)}
  <g id="en-duo">{K.tokkuri(p, 'en-tk', 360, 900, 1.15)}{K.steam('en-st', 360, 600, 3, 130)}
  {K.sake_bottle(p, 'en-bt', 740, 900, 0.85, labels=('冷',), frost=True)}</g>
</svg>'''
HEART = '<svg width="44" height="40" viewBox="-42 -38 84 64"><path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#fff"/></svg>'
PILL = "opacity:0; display:inline-flex; align-items:center; gap:14px; border:5px solid " + INK + "; border-radius:999px; padding:12px 34px; font-family:'Wanted Sans'; font-weight:800; font-size:50px;"
html = (f'''<div style="position:absolute; left:240px; top:470px; width:600px; display:flex; justify-content:center;">
      <div id="en-app" style="{PILL} background:{TOMATO}; color:#fff;">술째리고 앱</div></div>'''
        + chip_at('en-price', '사케 가격 바로 확인', 540, 580, 'font-size:34px;')
        + f'''<div style="position:absolute; left:90px; top:470px; width:900px; display:flex; justify-content:center; gap:26px;">
      <div id="en-like" style="{PILL} background:#E5484D; color:#fff;">{HEART}좋아요</div>
      <div id="en-follow" style="{PILL} background:#fff; color:{INK};">+ 팔로우</div></div>''')
d16 = dur('end', 1)
js = [BLUR_IN.format('en'),
      'tl.set("#en-duo", { x: 108, y: 230, scale: 0.8, svgOrigin: "0 0" }, 0);',
      *steam_js('en-st', 0.3, rounds=5, gap=1.0),
      pop('#en-app', b[0] + 0.2),
      f'tl.to("#en-app", {{ scale: 0.92, duration: 0.1, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {b[0] + 1.5});',
      pop('#en-price', b[0] + 0.6),
      out_(['#en-app', '#en-price'], b[1] - 0.1, 0.15),
      pop('#en-like', round(b[1] + d16 * 0.45, 2), -3), pop('#en-follow', round(b[1] + d16 * 0.65, 2), 3),
      f'tl.to("#en-like", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d16 * 0.45 + 0.6, 2)});',
      f'tl.to("#en-follow", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d16 * 0.65 + 0.6, 2)});',
      out_(['#en-like', '#en-follow'], round(D - 0.5, 2), 0.25),
      f'tl.to("#en-duo", {{ x: 0, y: 0, scale: 1, duration: 0.7, ease: "power2.inOut" }}, {round(D - 0.9, 2)});']
out['end'] = scene('end', f'<div id="en-world-wrap" class="wwrap">{end_world}{html}</div>', '\n    '.join(js))

for w, h in out.items():
    (comp / f'{w}.html').write_text(h, encoding='utf-8')

# ---------- 고정 틀: 뒤판 + 앞판(배지·제목·째리·주린이·말풍선·자막) ----------
S0 = STARTS['hook']
CHAPTERS = [(S0, '사케, 어떻게 마셔?'), (STARTS['meter'], '온도마다 이름이 있다'), (STARTS['label'], '내 사케는 차갑게? 따뜻하게?'),
            (STARTS['mix'], '물 타도 돼?'), (STARTS['mix'] + BT['mix'][4], '다시와리도 있다'), (STARTS['water'], '와라기미즈'), (STARTS['end'], '사케 가격은?'),
            (STARTS['end'] + BT['end'][1], '도움 됐다면?')]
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
# 주린이 반응: 땡!에 움찔, 소주잔에 갸웃, 고수에 왕관
T_DDANG = STARTS['hook'] + BT['hook'][1]
T_PRO = STARTS['water'] + BT['water'][2]
spk_js += [f'tl.to("#jr", {{ x: 10, duration: 0.05, yoyo: true, repeat: 5 }}, {T_DDANG + 0.2:.2f});',
           f'tl.fromTo("#jr-crown", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "bounce.out" }}, {T_PRO + 0.3:.2f});',
           f'tl.to("#jr-crown", {{ opacity: 0, duration: 0.2 }}, {STARTS["end"] + SCN["end"] - 0.9:.2f});']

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
      <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 사케</span></div>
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
    {all_caps_js}
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["front"] = tl;
  </script>
</template>
"""
(comp / 'front.html').write_text(front, encoding='utf-8')

# ---------- 소리 (배경음 없음) ----------
S = STARTS
bh, bm, bl, bx, bw, be = BT['hook'], BT['meter'], BT['label'], BT['mix'], BT['water'], BT['end']
SFX = [('whisky/stamp', S['thumb'] + 0.02),
       ('whisky/swish', S['hook']), ('whisky/glass_set', S['hook'] + 0.45), ('sake/steam', S['hook'] + 0.5), ('pop', S['hook'] + bh[0] + 1.9),
       ('sake/buzzer', S['hook'] + bh[1]), ('whisky/swish', S['hook'] + bh[1] + 0.8), ('whisky/glass_set', S['hook'] + bh[1] + 1.2),
       ('whisky/shine', S['hook'] + bh[1] + 1.0),
       ('whisky/swish', S['meter']), ('pop', S['meter'] + bm[0] + 0.4),
       ('click-soft', S['meter'] + bm[1] + 0.2), ('sake/ice', S['meter'] + bm[1] + dur('meter', 1) * 0.45), ('click-soft', S['meter'] + bm[1] + dur('meter', 1) * 0.78),
       ('click-soft', S['meter'] + bm[2] + 0.2), ('click-soft', S['meter'] + bm[2] + dur('meter', 2) * 0.36), ('click-soft', S['meter'] + bm[2] + dur('meter', 2) * 0.58),
       ('sake/steam', S['meter'] + bm[2] + dur('meter', 2) * 0.68),
       ('whisky/swish', S['label']), ('whisky/glass_set', S['label'] + 0.55), ('pop', S['label'] + bl[0] + 0.7),
       ('sake/ice', S['label'] + bl[1] + 0.3), ('pop', S['label'] + bl[1] + 0.6), ('pop', S['label'] + bl[1] + 0.8),
       ('click-soft', S['label'] + bl[2] + 0.3), ('sake/steam', S['label'] + bl[2] + 0.5),
       ('whisky/swish', S['mix']), ('whisky/glass_set', S['mix'] + 0.55), ('pop', S['mix'] + bx[0] + 0.7),
       ('click-soft', S['mix'] + bx[1] + 0.3), ('whisky/heavy', S['mix'] + bx[1] + dur('mix', 1) * 0.75),
       ('whisky/pour', S['mix'] + bx[2] + 0.85), ('click-soft', S['mix'] + bx[2] + dur('mix', 2) * 0.55),
       ('sake/ice', S['mix'] + bx[3] + 0.1), ('sake/fizz', S['mix'] + bx[3] + dur('mix', 3) * 0.55), ('click-soft', S['mix'] + bx[3] + dur('mix', 3) * 0.6),
       ('pop', S['mix'] + bx[4] + 0.4), ('sake/steam', S['mix'] + bx[4] + 0.5), ('click-soft', S['mix'] + bx[4] + dur('mix', 4) * 0.62),
       ('whisky/swish', S['water']), ('whisky/swish', S['water'] + bw[0] + 0.5), ('whisky/glass_set', S['water'] + bw[0] + 0.95),
       ('click-soft', S['water'] + bw[0] + dur('water', 0) * 0.55),
       ('whisky/glass_set', S['water'] + bw[1] + 0.45), ('impact-bass-1', S['water'] + bw[1] + 0.6),
       ('sake/ding', S['water'] + bw[2] + 0.2),
       ('whisky/swish', S['end']), ('pop', S['end'] + be[0] + 0.2), ('whisky/tap', S['end'] + be[0] + 1.5), ('whisky/glass_set', S['end'] + SCN['end'] - 0.6)]
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'impact-bass-1': 0.073, 'whisky/swish': 0.27, 'whisky/pour': 0.05}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'impact-bass-1': 2.1, 'whisky/glass_set': 0.5, 'whisky/stamp': 0.45, 'whisky/heavy': 0.7,
       'whisky/pour': 1.5, 'whisky/shine': 0.98, 'whisky/tap': 0.12, 'whisky/swish': 0.55,
       'sake/buzzer': 0.55, 'sake/fizz': 1.6, 'sake/steam': 1.3, 'sake/ding': 1.2, 'sake/ice': 0.43}
VOL = {'pop': 0.4, 'click-soft': 0.45, 'impact-bass-1': 0.3, 'whisky/glass_set': 0.45, 'whisky/stamp': 0.6, 'whisky/heavy': 0.55,
       'whisky/pour': 0.4, 'whisky/shine': 0.35, 'whisky/tap': 0.5, 'whisky/swish': 0.35,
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
