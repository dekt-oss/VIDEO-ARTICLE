"""째리의 술 해부 · 위스키 숙성(v3.1) — 막걸리 정답 샘플(assets/templates/jjeri-anatomy) 틀을 그대로 쓰고 세계만 새로 그린다.
세계 5개: duel(두 잔) · cask(통, 천사의 몫) · peat(쿨일라 두 병) · blend(막내 나이) · quiz(결론·퀴즈·팔로우 → 첫 장면으로 돌아옴).
다시: SSL_CERT_FILE=<CA> python tools/tts.py (대본 바꿀 때) → python tools/build.py → npx --yes hyperframes@0.9.72 check --safe-zone reels
배경음은 넣지 않는다(술째리고 채널 배경음 저작권 사고 이후 기본값). 그림 좌표는 화면 좌표(1080×1920)."""
import json, math, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
sys.path.insert(0, str(Path(__file__).parent))
from script import BEATS
import art25 as A

NAVY, INK, CREAM, TOMATO, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A'
C12, C18 = '#1D4ED8', '#9A3412'
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }"""

# ---------- 시간표: 내레이션이 시계 ----------
VO = json.loads((root / 'assets' / 'vo' / 'vo.json').read_text(encoding='utf-8'))
GAP, LEAD, TAIL = 0.27, {'duel': 0.2}, {'quiz': 1.6, 'blend': 0.9}
ORDER = ['duel', 'cask', 'peat', 'blend', 'quiz']
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.15); BT[w] = []; CAP[w] = []
    for v, (bw, text) in zip(VO, BEATS):
        if bw != w:
            continue
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v]); t += round(v['end'] - v['head'] + GAP, 3)
    for a, b in zip(CAP[w], CAP[w][1:]):
        a[2] = b[1]
    SCN[w] = round(t + TAIL.get(w, 0.1), 2)
STARTS, _t = {}, 0.0
for w in ORDER:
    STARTS[w] = round(_t, 2); _t += SCN[w]
TOTAL = round(_t, 2)

KW = [('18년', C18), ('12년', C12), ('천사의 몫', '#B45309'), ('쿨일라', '#0F766E'), ('술째리고', TOMATO)]


def color_kw(text):
    for w, c in KW:
        text = re.sub(w, f'<b style="color:{c}">{w}</b>', text)
    return text.replace('\n', '<br>')


def caps(w):
    return '<div class="capbox">' + ''.join(f'<div id="{w}-cap{k}" class="captext"><span>{color_kw(c[0])}</span></div>' for k, c in enumerate(CAP[w])) + '</div>'


def caps_js(w):
    js = []
    for k, (t, a, b, v) in enumerate(CAP[w]):
        e = f'#{w}-cap{k}'
        js.append(f'tl.set("{e}", {{ opacity: 1 }}, 0);' if (w == 'duel' and k == 0) else
                  f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {a});')
        if b is not None:
            js.append(f'tl.to("{e}", {{ opacity: 0, filter: "blur(6px)", duration: 0.12, ease: "power2.in" }}, {round(b - 0.12, 3)});')
    return '\n    '.join(js)


def cam(sel, t, s, fx, fy, dur=0.9, cx=540, cy=730, ease='power2.inOut'):
    return f'tl.to("{sel}", {{ x: {round(cx - s * fx, 1)}, y: {round(cy - s * fy, 1)}, scale: {s}, duration: {dur}, ease: "{ease}" }}, {t});'


def pop(sel, t, rot=0):
    return (f'tl.fromTo("{sel}", {{ scale: 0.5, opacity: 0, rotation: {rot - 6} }}, '
            f'{{ scale: 1, opacity: 1, rotation: {rot}, duration: 0.38, ease: "back.out(1.7)", transformOrigin: "50% 50%" }}, {t});')


def out_(sels, t, dur=0.2):
    s = ', '.join(f'"{x}"' for x in sels)
    return f'tl.to([{s}], {{ opacity: 0, duration: {dur} }}, {round(t, 2)});'


def boom(i, text, x, y, size=64, color=YEL):
    return (f'<div class="boombox" style="left:{x - 300}px; top:{y - 60}px;"><span id="{i}" class="boom" style="font-size:{size}px; color:{color};">{text}</span></div>')


def chip_at(i, html, cx, top, extra=''):
    """가운데 cx 에 놓는 칩(폭 600 상자 안 가운데 정렬)."""
    return (f'<div style="position:absolute; left:{cx - 300}px; top:{top}px; width:600px; display:flex; justify-content:center;">'
            f'<span id="{i}" class="chip" style="{extra}">{html}</span></div>')


CSS = f"""
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {NAVY}; }}
    .world {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; overflow: visible; clip-path: inset(424px 0 884px 0 round 0); }}
    .capbox {{ position: absolute; left: 296px; width: 720px; top: 1052px; height: 176px; }}
    .captext {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-weight: 800; font-size: 42px; line-height: 1.42; letter-spacing: -0.02em; color: {NAVY}; opacity: 0; }}
    .captext b {{ font-weight: 800; }}
    .boombox {{ position: absolute; width: 600px; height: 120px; display: flex; align-items: center; justify-content: center; }}
    .boom {{ display: inline-block; font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.03em; -webkit-text-stroke: 6px {INK}; paint-order: stroke fill; opacity: 0; }}
    .hud {{ position: absolute; left: 84px; top: 446px; }}
    .hud span {{ position: absolute; left: 0; top: 0; white-space: nowrap; font-weight: 800; font-size: 34px; color: #fff; background: {INK}; border: 3px solid {YEL}; border-radius: 12px; padding: 4px 16px; opacity: 0; }}
    .chiprow {{ position: absolute; left: 84px; width: 912px; top: 470px; display: flex; justify-content: center; gap: 12px; }}
    .chip {{ display: inline-flex; align-items: center; gap: 8px; font-weight: 700; font-size: 32px; padding: 6px 16px; border-radius: 14px; border: 3px solid {INK}; background: {CREAM}; color: {NAVY}; white-space: nowrap; opacity: 0; }}
    .arrow {{ font-weight: 800; font-size: 34px; color: {CREAM}; opacity: 0; }}
    .note {{ position: absolute; left: 84px; top: 994px; font-weight: 600; font-size: 30px; color: #C9D3EA; opacity: 0; }}
"""


def scene(w, body, js):
    return f"""<template>
  <style>{CSS}
  </style>
  <div id="root" data-composition-id="{w}" data-width="1080" data-height="1920">
    {body}
    {caps(w)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    {caps_js(w)}
    window.__timelines["{w}"] = tl;
  </script>
</template>
"""


# ---------- 위스키 그림 부품 ----------
P = A.PERSP


def wdefs(p):
    return A.defs(p).replace('</defs>', f'''
  <linearGradient id="{p}-a12" x1="0" x2="1"><stop offset="0" stop-color="#B9822A"/><stop offset="0.4" stop-color="#F4C766"/><stop offset="1" stop-color="#A36F1E"/></linearGradient>
  <linearGradient id="{p}-a18" x1="0" x2="1"><stop offset="0" stop-color="#6E300C"/><stop offset="0.4" stop-color="#C46A22"/><stop offset="1" stop-color="#5E280A"/></linearGradient>
  <linearGradient id="{p}-bottle" x1="0" x2="1"><stop offset="0" stop-color="#14281C"/><stop offset="0.3" stop-color="#3F6B4C"/><stop offset="0.65" stop-color="#22402D"/><stop offset="1" stop-color="#0F2016"/></linearGradient>
  <linearGradient id="{p}-cask" x1="0" x2="1"><stop offset="0" stop-color="#4A2A14"/><stop offset="0.3" stop-color="#A8693A"/><stop offset="0.55" stop-color="#8A5530"/><stop offset="1" stop-color="#3E220F"/></linearGradient>
</defs>''')


def rocks(p, i, cx, age, top=730, bot=940, rt=100, rb=86):
    """두꺼운 위스키 잔 + 호박색 술 + 위에 나이 원판."""
    level = top + 80
    def w(y):
        return rb + (rt - rb) * (bot - y) / (bot - top)
    body = f'M{cx - rt} {top} L{cx - rb} {bot} A{rb} {rb * P:.1f} 0 0 0 {cx + rb} {bot} L{cx + rt} {top}'
    liq = f'M{cx - w(level) + 7:.1f} {level} L{cx - rb + 9} {bot - 22} A{rb - 9} {(rb - 9) * P:.1f} 0 0 0 {cx + rb - 9} {bot - 22} L{cx + w(level) - 7:.1f} {level} Z'
    col = C12 if age == 12 else C18
    return (f'<g id="{i}"><ellipse cx="{cx}" cy="{bot + 8}" rx="{rb * 1.3:.0f}" ry="{rb * 0.24:.0f}" fill="url(#{p}-shadow)"/>'
            f'<path d="{liq}" fill="url(#{p}-a{age})"/>'
            f'<ellipse cx="{cx}" cy="{level}" rx="{w(level) - 7:.0f}" ry="{(w(level) - 7) * P:.0f}" fill="{"#F7D98A" if age == 12 else "#D98A3E"}" stroke="{INK}" stroke-opacity="0.35" stroke-width="2"/>'
            f'<rect x="{cx - 40}" y="{level - 10}" width="44" height="40" rx="8" fill="#EAF6FF" fill-opacity="0.55" stroke="#fff" stroke-width="3" transform="rotate(-14 {cx - 18} {level + 10})"/>'
            f'<path d="{body}" fill="rgba(220,235,250,0.10)" stroke="#E8EEF8" stroke-width="6" stroke-linejoin="round"/>'
            f'<ellipse cx="{cx}" cy="{bot - 16}" rx="{rb - 4}" ry="{(rb - 4) * P:.0f}" fill="none" stroke="#E8EEF8" stroke-opacity="0.6" stroke-width="6"/>'
            f'<ellipse cx="{cx}" cy="{top}" rx="{rt}" ry="{rt * P:.0f}" fill="rgba(255,255,255,0.06)" stroke="#E8EEF8" stroke-width="6"/>'
            f'<path d="M{cx - rt + 22} {top + 26} L{cx - rb + 18} {bot - 40}" stroke="#fff" stroke-opacity="0.45" stroke-width="10" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{top - 72}" r="50" fill="{CREAM}" stroke="{INK}" stroke-width="5"/>'
            f'<text x="{cx}" y="{top - 56}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="50" fill="{col}">{age}</text></g>')


def bottle(p, i, cx, age, top=560, bot=960, w=84):
    """상표 없는 초록 병 + 숫자만 적힌 크림색 띠."""
    sh = top + 120
    body = (f'M{cx - w} {bot} L{cx - w} {sh + 40} C{cx - w} {sh} {cx - 30} {sh - 20} {cx - 28} {top + 40} L{cx - 28} {top} '
            f'L{cx + 28} {top} L{cx + 28} {top + 40} C{cx + 30} {sh - 20} {cx + w} {sh} {cx + w} {sh + 40} L{cx + w} {bot} '
            f'A{w} {w * P:.1f} 0 0 1 {cx - w} {bot} Z')
    col = C12 if age == 12 else C18
    return (f'<g id="{i}"><ellipse cx="{cx}" cy="{bot + 10}" rx="{w * 1.35:.0f}" ry="{w * 0.25:.0f}" fill="url(#{p}-shadow)"/>'
            f'<path d="{body}" fill="url(#{p}-bottle)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="{cx - 32}" y="{top - 44}" width="64" height="48" rx="8" fill="#2A1A0E" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M{cx - w + 18} {sh + 50} L{cx - w + 18} {bot - 30}" stroke="#fff" stroke-opacity="0.35" stroke-width="10" stroke-linecap="round"/>'
            f'<rect x="{cx - w + 10}" y="{sh + 90}" width="{2 * w - 20}" height="120" rx="10" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>'
            f'<text x="{cx}" y="{sh + 172}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="64" fill="{col}">{age}</text></g>')


def barrel(p, i, liq_id=None, cx=540, top=560, bot=960, wend=180, wmid=225):
    """옆에서 본 오크통. liq_id 가 있으면 앞판이 잘려 안의 술(높이 조절용 묶음)이 보인다."""
    def w(y):
        t = (y - top) / (bot - top)
        return wend + (wmid - wend) * math.sin(math.pi * t)
    ys = list(range(top, bot + 1, 10))
    outline = 'M' + ' L'.join(f'{cx - w(y):.1f} {y}' for y in ys) + ' L' + ' L'.join(f'{cx + w(y):.1f} {y}' for y in reversed(ys)) + ' Z'
    inner_ys = list(range(top + 22, bot - 21, 10))
    inner = 'M' + ' L'.join(f'{cx - w(y) + 22:.1f} {y}' for y in inner_ys) + ' L' + ' L'.join(f'{cx + w(y) - 22:.1f} {y}' for y in reversed(inner_ys)) + ' Z'
    staves = ''.join(f'<path d="M{cx + k * wend / 4:.0f} {top} Q{cx + k * wmid / 4:.0f} {(top + bot) / 2} {cx + k * wend / 4:.0f} {bot}" stroke="#3E220F" stroke-opacity="0.5" stroke-width="4" fill="none"/>' for k in (-3, -2, -1, 0, 1, 2, 3))
    hoops = ''.join(f'<path d="M{cx - w(y) - 2:.0f} {y} Q{cx} {y + 18} {cx + w(y) + 2:.0f} {y}" stroke="#1E1A16" stroke-width="16" fill="none"/>' for y in (top + 50, top + 130, bot - 130, bot - 50))
    cut = ''
    if liq_id:
        cut = (f'<clipPath id="{p}-in"><path d="{inner}"/></clipPath>'
               f'<path d="{inner}" fill="#2A160A" stroke="#C98A5A" stroke-width="6"/>'
               f'<g clip-path="url(#{p}-in)"><g id="{liq_id}"><rect x="{cx - wmid}" y="{top + 60}" width="{2 * wmid}" height="{bot - top}" fill="url(#{p}-a18)"/>'
               f'<ellipse cx="{cx}" cy="{top + 60}" rx="{wmid}" ry="16" fill="#D98A3E"/></g></g>')
    return (f'<g id="{i}"><ellipse cx="{cx}" cy="{bot + 12}" rx="{wmid * 1.1:.0f}" ry="{wmid * 0.2:.0f}" fill="url(#{p}-shadow)"/>'
            f'<path d="{outline}" fill="url(#{p}-cask)" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>{staves}{hoops}{cut}'
            f'<ellipse cx="{cx}" cy="{top + 4}" rx="{wend - 10}" ry="12" fill="#6E4122" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{cx}" cy="{top + 4}" r="10" fill="#1E1A16"/></g>')


def drop(i, x, y, r=14, fill='#E0A04A'):
    return f'<path id="{i}" d="M{x} {y - 2 * r} C{x + r} {y - r * 0.6} {x + r} {y + r * 0.7} {x} {y + r} C{x - r} {y + r * 0.7} {x - r} {y - r * 0.6} {x} {y - 2 * r} Z" fill="{fill}" stroke="{INK}" stroke-width="3" opacity="0"/>'


def mini_icon(kind):
    s = {'spiky': f'<path d="M20 2 L25 13 L38 12 L28 21 L34 34 L20 27 L6 34 L12 21 L2 12 L15 13 Z" fill="#F87171" stroke="{INK}" stroke-width="2.5"/>',
         'round': f'<circle cx="20" cy="20" r="16" fill="#FBBF77" stroke="{INK}" stroke-width="2.5"/>',
         'lemon': f'<ellipse cx="20" cy="22" rx="16" ry="12" fill="#FDE047" stroke="{INK}" stroke-width="2.5"/><path d="M20 10 C24 4 30 4 33 6" stroke="#4D7C0F" stroke-width="4" fill="none"/>',
         'plum': f'<circle cx="20" cy="22" r="15" fill="#9F3B5B" stroke="{INK}" stroke-width="2.5"/><path d="M20 8 L22 2" stroke="#4D7C0F" stroke-width="4"/>',
         'wave': f'<path d="M2 24 C8 14 14 14 20 24 C26 34 32 34 38 24" stroke="#38BDF8" stroke-width="6" fill="none" stroke-linecap="round"/>',
         'smoke': f'<path d="M14 36 C4 28 22 22 12 12 C8 8 14 2 18 4 M26 36 C18 28 34 22 26 12" stroke="#9CA3AF" stroke-width="5" fill="none" stroke-linecap="round"/>',
         'candy': f'<circle cx="20" cy="20" r="11" fill="#F9A8D4" stroke="{INK}" stroke-width="2.5"/><path d="M9 20 L2 14 L2 26 Z M31 20 L38 14 L38 26 Z" fill="#F9A8D4" stroke="{INK}" stroke-width="2"/>'}[kind]
    return f'<svg width="40" height="40" viewBox="0 0 40 40">{s}</svg>'


def stamp(i, text, x, y, rot=-12, color=TOMATO, w=230):
    return (f'<g id="{i}" opacity="0" transform="rotate({rot} {x} {y})"><rect x="{x - w / 2}" y="{y - 46}" width="{w}" height="92" rx="18" fill="none" stroke="{color}" stroke-width="9"/>'
            f'<text x="{x}" y="{y + 18}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="52" fill="{color}">{text}</text></g>')


def heart(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><path transform="translate({x} {y}) scale({s})" d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" '
            f'fill="#EF4444" stroke="{INK}" stroke-width="4"/></g>')


out = {}

# ===================== 세계 1: 두 잔 대결 (문장 0~3) =====================
b = BT['duel']; D = SCN['duel']; p = 'du'
duel_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{wdefs(p)}
  <g id="du-cam">
    {A.plate(p, 540, 960, 400)}
    {rocks(p, 'du-g12', 340, 12)}
    {rocks(p, 'du-g18', 740, 18)}
    {stamp('du-stamp', '대체로 O', 880, 640, -12)}
  </g>
</svg>'''
html = (chip_at('du-f12', f'{mini_icon("lemon")}상큼한 생과일', 340, 470, f'border-color:{C12};')
        + chip_at('du-f18', f'{mini_icon("plum")}잘 익은 과일', 740, 470, f'border-color:{C18};')
        + '<div class="chiprow">'
        + f'<span id="du-k0" class="chip">{mini_icon("spiky")}거친 맛</span><span id="du-a0" class="arrow">→</span>'
        + f'<span id="du-k1" class="chip">{mini_icon("round")}둥근 맛</span><span id="du-a1" class="arrow">+</span>'
        + f'<span id="du-k2" class="chip" style="background:{YEL};">묵직한 입안</span></div>'
        + boom('du-boom0', '?!', 540, 560, 96) + boom('du-boom3', '묵직~', 760, 560, 64, '#FBBF77'))
js = ['tl.set("#du-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      pop('#du-boom0', 0.5, -4), 'tl.to("#du-boom0", { opacity: 0, duration: 0.2 }, 2.4);',
      'tl.fromTo("#du-g12", { x: 0 }, { x: -14, duration: 0.12, yoyo: true, repeat: 3, ease: "sine.inOut" }, 0.6);',
      'tl.fromTo("#du-g18", { x: 0 }, { x: 14, duration: 0.12, yoyo: true, repeat: 3, ease: "sine.inOut" }, 0.6);',
      # 1 18년 인정: 카메라가 18년 잔으로, 도장 쾅
      cam('#du-cam', b[1] + 0.1, 1.25, 740, 800, 0.8, 600, 790),
      f'tl.fromTo("#du-stamp", {{ opacity: 0, scale: 1.8 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "power4.in", svgOrigin: "880 640" }}, {b[1] + 1.2});',
      cam('#du-cam', b[2] - 0.3, 1, 0, 0, 0.6, 0, 0), out_(['#du-stamp'], b[2] - 0.3),
      # 2 과일 비교
      pop('#du-f12', b[2] + 0.3), pop('#du-f18', b[2] + 1.9),
      out_(['#du-f12', '#du-f18'], b[3] - 0.1),
      # 3 거친 맛 → 둥근 맛 + 묵직
      pop('#du-k0', b[3] + 0.2), f'tl.to("#du-a0", {{ opacity: 1, duration: 0.2 }}, {b[3] + 0.7});', pop('#du-k1', b[3] + 0.8),
      f'tl.to("#du-a1", {{ opacity: 1, duration: 0.2 }}, {b[3] + 1.5});', pop('#du-k2', b[3] + 1.6),
      f'tl.to("#du-g18", {{ y: 14, duration: 0.25, ease: "power3.in" }}, {b[3] + 1.6});', pop('#du-boom3', b[3] + 1.6, 4),
      f'tl.to("#du-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power2.in" }}, {round(D - 0.2, 2)});']
out['duel'] = scene('duel', f'<div id="du-world-wrap">{duel_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 2: 통 — 천사의 몫 (문장 4~5) =====================
b = BT['cask']; D = SCN['cask']; p = 'ck'
drops = ''.join(drop(f'ck-d{k}', 520 + (k % 3) * 20, 540, 11) for k in range(9))
angel = (f'<g id="ck-angel" opacity="0"><g transform="translate(280 10)"><ellipse cx="506" cy="610" rx="34" ry="16" fill="#fff" stroke="{INK}" stroke-width="3" transform="rotate(-25 506 610)"/>'
         f'<ellipse cx="574" cy="610" rx="34" ry="16" fill="#fff" stroke="{INK}" stroke-width="3" transform="rotate(25 574 610)"/>'
         f'<path d="M540 570 C560 598 562 632 540 648 C518 632 520 598 540 570 Z" fill="#E0A04A" stroke="{INK}" stroke-width="3"/>'
         f'<ellipse cx="540" cy="560" rx="22" ry="7" fill="none" stroke="{YEL}" stroke-width="5"/></g></g>')
cask_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{wdefs(p)}
  <g id="ck-cam">
    {barrel(p, 'ck-barrel', 'ck-liq', top=600, bot=980)}
    {drops}{angel}
  </g>
</svg>'''
years = ['1년', '5년', '10년', '15년', '18년']
hud = '<div class="hud">' + ''.join(f'<span id="ck-h{k}">⏳ {t}</span>' for k, t in enumerate(years)) + '</div>'
html = (hud + chip_at('ck-rate', '매년 술 1~3% 증발', 760, 470, f'background:{YEL};')
        + chip_at('ck-name', '천사의 몫', 820, 470, 'font-size:40px;')
        + chip_at('ck-why', '줄어든 양 + 기다린 시간', 470, 470, f'border-color:{TOMATO};')
        + '<div class="note" id="ck-note">째리 생각</div>')
lv_end = 90
js = ['tl.fromTo("#ck-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#ck-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      f'tl.set("#ck-h0", {{ opacity: 1 }}, {b[0]});',
      *[f'tl.set("#ck-h{k}", {{ opacity: 0 }}, {round(b[0] + 0.55 * (k + 1), 2)}); tl.set("#ck-h{k + 1}", {{ opacity: 1 }}, {round(b[0] + 0.55 * (k + 1), 2)});' for k in range(4)],
      f'tl.to("#ck-liq", {{ y: {lv_end}, duration: 2.4, ease: "none" }}, {b[0] + 0.2});',
      *[f'tl.fromTo("#ck-d{k}", {{ opacity: 0, y: 40, x: 0 }}, {{ opacity: 1, y: -60, x: {(-1) ** k * 26}, duration: 0.8, ease: "power1.out" }}, {round(b[0] + 0.3 + k * 0.28, 2)}); tl.to("#ck-d{k}", {{ opacity: 0, y: -110, duration: 0.3 }}, {round(b[0] + 1.1 + k * 0.28, 2)});' for k in range(9)],
      pop('#ck-rate', b[0] + 0.8),
      # 5 천사의 몫 → 값
      out_(['#ck-rate', '#ck-h4'], b[1] - 0.1),
      f'tl.fromTo("#ck-angel", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.6)" }}, {b[1] + 0.1});',
      f'tl.to("#ck-angel", {{ y: -12, duration: 0.4, yoyo: true, repeat: 5, ease: "sine.inOut" }}, {b[1] + 0.6});',
      pop('#ck-name', b[1] + 0.4),
      pop('#ck-why', b[1] + 2.2), f'tl.to("#ck-note", {{ opacity: 1, duration: 0.25 }}, {b[1] + 2.2});',
      f'tl.to("#ck-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['cask'] = scene('cask', f'<div id="ck-world-wrap">{cask_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 3: 쿨일라 두 병 (문장 6~8) =====================
b = BT['peat']; D = SCN['peat']; p = 'pt'
peat_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{wdefs(p)}
  <g id="pt-cam">
    {A.plate(p, 540, 970, 400)}
    {bottle(p, 'pt-b12', 340, 12, 600, 965)}
    {bottle(p, 'pt-b18', 740, 18, 600, 965)}
    {heart('pt-heart', 455, 700, 1.3)}
  </g>
</svg>'''
html = (chip_at('pt-name', '쿨일라 12 vs 18', 540, 470, 'font-size:38px;')
        + chip_at('pt-s18', f'{mini_icon("candy")}순하고 달콤', 740, 470, f'border-color:{C18};')
        + chip_at('pt-s12', f'{mini_icon("wave")}바다 향{mini_icon("smoke")}연기 향', 340, 470, f'border-color:{C12};')
        + chip_at('pt-pick', '개성파 픽 = 12년', 740, 540, f'background:{YEL};')
        + boom('pt-boom', '팡!', 340, 600, 96, '#9CA3AF')
        + '<div class="note" id="pt-note">리뷰어들 평 · 설명란에 출처</div>')
js = ['tl.fromTo("#pt-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#pt-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      'tl.fromTo("#pt-b12", { y: -300, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "bounce.out" }, 0.1);',
      'tl.fromTo("#pt-b18", { y: -300, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "bounce.out" }, 0.3);',
      pop('#pt-name', b[0] + 0.5), 'tl.to("#pt-note", { opacity: 1, duration: 0.25 }, 0.6);',
      out_(['#pt-name'], b[1] - 0.1),
      # 7 18년 순하고 달콤 → 12년 팡
      pop('#pt-s18', b[1] + 0.3),
      f'tl.to("#pt-b18", {{ rotation: -4, duration: 0.3, yoyo: true, repeat: 1, ease: "sine.inOut", transformOrigin: "50% 100%" }}, {b[1] + 0.3});',
      pop('#pt-s12', b[1] + 2.0), pop('#pt-boom', b[1] + 3.2, -6),
      f'tl.fromTo("#pt-b12", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.12, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "50% 100%" }}, {b[1] + 3.2});',
      out_(['#pt-s18', '#pt-s12', '#pt-boom'], b[2] - 0.1),
      # 8 하트 + 개성파 픽
      cam('#pt-cam', b[2] + 0.1, 1.2, 340, 780, 0.7, 420, 790),
      f'tl.fromTo("#pt-heart", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(2)", svgOrigin: "455 700" }}, {b[2] + 0.6});',
      f'tl.to("#pt-heart", {{ scale: 1.12, duration: 0.25, yoyo: true, repeat: 5, ease: "sine.inOut", svgOrigin: "455 700" }}, {b[2] + 1.0});',
      pop('#pt-pick', b[2] + 1.4),
      f'tl.to("#pt-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['peat'] = scene('peat', f'<div id="pt-world-wrap">{peat_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 4: 막내 나이 (문장 9) =====================
b = BT['blend']; D = SCN['blend']; p = 'bl'
CASKS = [(230, '25년'), (540, '21년'), (850, '18년')]


def small_barrel(k, x):
    return f'<g id="bl-c{k}" transform="translate({x} 470) scale(0.33) translate(-540 -560)">{barrel(p, f"bl-cb{k}")}</g>'


streams = ''.join(f'<path id="bl-s{k}" d="M{x} 610 C{x} 680 {540 + (x - 540) * 0.15:.0f} 690 540 735" stroke="#E0A04A" stroke-width="14" stroke-linecap="round" fill="none" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/>' for k, (x, _) in enumerate(CASKS))
crown = (f'<g id="bl-crown" opacity="0"><path d="M810 452 L820 412 L840 436 L850 400 L860 436 L880 412 L890 452 Z" fill="{YEL}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/></g>')
blend_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{wdefs(p)}
  <g id="bl-cam">
    {''.join(small_barrel(k, x) for k, (x, _) in enumerate(CASKS))}
    {streams}
    <g transform="translate(540 760) scale(0.62) translate(-540 -600)">{bottle(p, 'bl-bottle', 540, 18, 600, 965)}</g>
    {crown}
  </g>
</svg>'''
html = (''.join(chip_at(f'bl-t{k}', t, x, 620 if k != 1 else 640, f'border-color:{C18};' if k == 2 else '') for k, (x, t) in enumerate(CASKS))
        + chip_at('bl-rule', '표시 나이 = 가장 어린 술', 540, 470, f'background:{YEL};')
        + boom('bl-boom', '막내!', 850, 560, 60, YEL))
js = ['tl.fromTo("#bl-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#bl-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      *[pop(f'#bl-t{k}', round(0.2 + k * 0.2, 2)) for k in range(3)],
      *[f'tl.fromTo("#bl-s{k}", {{ attr: {{ "stroke-dashoffset": 1.1 }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.5, ease: "power2.in" }}, {round(0.6 + k * 0.15, 2)});' for k in range(3)],
      out_([f'#bl-s{k}' for k in range(3)], 1.8, 0.3),
      f'tl.fromTo("#bl-crown", {{ opacity: 0, y: -40 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "bounce.out" }}, {b[0] + 1.9});',
      pop('#bl-rule', b[0] + 1.2), pop('#bl-boom', b[0] + 2.1, 6),
      f'tl.to("#bl-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['blend'] = scene('blend', f'<div id="bl-world-wrap">{blend_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 5: 결론·퀴즈·팔로우 → 첫 장면(두 잔)으로 돌아와 반복 재생 =====================
b = BT['quiz']; D = SCN['quiz']; p = 'qz'
quiz_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{wdefs(p)}
  <g id="qz-duo">{A.plate(p, 540, 960, 400)}{rocks(p, 'qz-g12', 340, 12)}{rocks(p, 'qz-g18', 740, 18)}</g>
</svg>'''
html = (chip_at('qz-free', '정답 없음 → 입맛대로!', 540, 470, f'font-size:38px; background:{YEL};')
        + chip_at('qz-q', '퀴즈! 12년산 + 집에서 10년 = ?', 540, 470, f'font-size:36px; background:{YEL};')
        + '<div class="chiprow" style="top:545px;">' + ''.join(f'<span id="qz-o{k}" class="chip">{t}</span>' for k, t in enumerate(['1 그대로 12년', '2 22년', '3 24년'])) + '</div>'
        + f'''<div style="position:absolute; left:240px; top:470px; width:600px; display:flex; justify-content:center;">
      <div id="qz-follow" style="opacity:0; display:flex; align-items:center; gap:18px; background:{TOMATO}; color:#fff; border:5px solid {INK}; border-radius:999px; padding:12px 36px; font-family:'Wanted Sans'; font-weight:800; font-size:54px;">＋ 팔로우</div></div>'''
        + chip_at('qz-handle', '술째리고 @sooljjerigo', 540, 580, 'font-size:34px;'))
js = ['tl.fromTo("#qz-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.25, ease: "power4.out" }, 0);',
      'tl.set("#qz-duo", { x: 108, y: 230, scale: 0.8, svgOrigin: "0 0" }, 0);',
      pop('#qz-free', b[0] + 0.4),
      'tl.to("#qz-g12", { y: -10, duration: 0.3, yoyo: true, repeat: 1 }, ' + str(b[0] + 1.6) + ');',
      'tl.to("#qz-g18", { y: -10, duration: 0.3, yoyo: true, repeat: 1 }, ' + str(b[0] + 1.9) + ');',
      out_(['#qz-free'], b[1] - 0.1),
      pop('#qz-q', b[1] + 0.2), *[pop(f'#qz-o{k}', round(b[1] + 0.8 + k * 0.3, 2)) for k in range(3)],
      out_(['#qz-q', '#qz-o0', '#qz-o1', '#qz-o2'], b[2] - 0.1),
      pop('#qz-follow', b[2] + 0.2),
      f'tl.to("#qz-follow", {{ scale: 0.92, duration: 0.1, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {b[2] + 1.6});',
      pop('#qz-handle', b[2] + 0.6),
      out_(['#qz-follow', '#qz-handle'], round(D - 0.9, 2), 0.25),
      f'tl.to("#qz-duo", {{ x: 0, y: 0, scale: 1, duration: 0.7, ease: "power2.inOut" }}, {round(D - 0.9, 2)});']
out['quiz'] = scene('quiz', f'<div id="qz-world-wrap">{quiz_world}{html}</div>', '\n    '.join(js))

for w, h in out.items():
    (comp / f'{w}.html').write_text(h, encoding='utf-8')

# ---------- 고정 틀: 막걸리 샘플과 같은 바·째리·말풍선 ----------
CHAPTERS = [(0.0, '위스키 숙성 해부'), (STARTS['duel'] + BT['duel'][1], '18년의 맛'), (STARTS['cask'], '천사의 몫'),
            (STARTS['peat'], '반전! 쿨일라'), (STARTS['blend'], '숫자의 비밀'), (STARTS['quiz'], '그래서 결론은?'),
            (STARTS['quiz'] + BT['quiz'][1], '퀴즈 타임')]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{t}</div>' for k, (s, t) in enumerate(CHAPTERS))
ch_js = []
for k, (s, t) in enumerate(CHAPTERS):
    if k > 0:
        ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {s + 0.05:.2f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {CHAPTERS[k + 1][0] - 0.14:.2f});')
HOPS = sorted({round(STARTS[w] + c[1], 2) for w in ORDER for c in CAP[w]} - {round(STARTS['duel'] + CAP['duel'][0][1], 2)} | {0.3})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
grain_lines = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
frame = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {CREAM};
             background: radial-gradient(circle at 50% 45%, #33456D 0%, {NAVY} 55%, #141C30 100%); }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 274px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 326px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 80px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; }}
    #fr-ch0 {{ opacity: 1; }}
    #fr-jjeri {{ position: absolute; left: 34px; top: 1084px; width: 218px; }}
    #fr-bubble {{ position: absolute; left: 262px; top: 1040px; width: 754px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tail {{ position: absolute; left: 224px; top: 1114px; width: 44px; height: 52px; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 위스키</span></div>
    {ch_html}
    <img id="fr-jjeri" src="assets/img/jjeri.svg" alt="째리">
    <svg id="fr-counter" viewBox="0 0 1080 590" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="1080" height="590" fill="#8A4A26"/><rect x="0" y="0" width="1080" height="30" fill="#A8693A"/><rect x="0" y="30" width="1080" height="8" fill="#5A2E14"/>{grain_lines}
    </svg>
    <div id="fr-handle" data-layout-ignore>술째리고 &nbsp;@sooljjerigo</div>
    <div id="fr-bubble"></div>
    <svg id="fr-tail" viewBox="0 0 44 52" xmlns="http://www.w3.org/2000/svg"><polygon points="44,4 4,26 44,48" fill="{CREAM}"/><polyline points="40,6 4,26 40,46" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></svg>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set("#fr-jjeri", {{ y: 0 }}, 0);
    {hop_js}
    {chr(10).join('    ' + j for j in ch_js)}
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["frame"] = tl;
  </script>
</template>
"""
(comp / 'frame.html').write_text(frame, encoding='utf-8')

# ---------- 소리 (배경음 없음) ----------
S = STARTS
bd, bc, bp, bb, bq = BT['duel'], BT['cask'], BT['peat'], BT['blend'], BT['quiz']
SFX = [('pop', S['duel'] + 0.5), ('impact-bass-1', S['duel'] + bd[1] + 1.45), ('click-soft', S['duel'] + bd[2] + 0.3), ('click-soft', S['duel'] + bd[2] + 1.9),
       ('click-soft', S['duel'] + bd[3] + 0.2), ('pop', S['duel'] + bd[3] + 1.6),
       ('whoosh', S['cask']), ('riser', S['cask'] + bc[0] + 0.3), ('sparkle', S['cask'] + bc[1] + 0.1), ('pop', S['cask'] + bc[1] + 2.2),
       ('whoosh', S['peat']), ('click-soft', S['peat'] + bp[1] + 0.3), ('impact-bass-1', S['peat'] + bp[1] + 3.2), ('pop', S['peat'] + bp[2] + 0.6),
       ('whoosh', S['blend']), ('click-soft', S['blend'] + bb[0] + 1.2), ('sparkle', S['blend'] + bb[0] + 1.9),
       ('whoosh-short', S['quiz']), ('pop', S['quiz'] + bq[1] + 0.2), ('click-soft', S['quiz'] + bq[1] + 0.8), ('pop', S['quiz'] + bq[2] + 0.2), ('click', S['quiz'] + bq[2] + 1.6)]
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'click': 0.05, 'impact-bass-1': 0.073, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.0, 'sparkle': 0.05}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'click': 0.3, 'impact-bass-1': 2.1, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.5, 'sparkle': 1.0}
VOL = {'pop': 0.45, 'click-soft': 0.5, 'click': 0.4, 'impact-bass-1': 0.3, 'whoosh': 0.4, 'whoosh-short': 0.4, 'riser': 0.3, 'sparkle': 0.35}
hosts = '\n      '.join(f'<div id="{w}" data-composition-id="{w}" data-composition-src="compositions/{w}.html" data-start="{S[w]}" data-duration="{SCN[w]}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:2"></div>' for w in ORDER)
vo_tags = '\n      '.join(f'<audio id="vo{c[3]["k"]:02d}" class="clip" src="{c[3]["file"]}" data-start="{round(S[w] + c[1], 3)}" data-duration="{round(c[3]["end"] - c[3]["head"], 3)}" data-media-start="{c[3]["head"]}" data-track-index="3" data-volume="1"></audio>' for w in ORDER for c in CAP[w])
sfx_tags = '\n      '.join(f'<audio id="sfx{k:02d}" class="clip" src="assets/sfx/{f}.mp3" data-start="{max(0, round(t - PEAK[f] + 1 / 30, 3))}" data-duration="{LEN[f]}" data-track-index="{10 + k}" data-volume="{VOL[f]}"></audio>' for k, (f, t) in enumerate(SFX))
(root / 'index.html').write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/lib/gsap.min.js"></script>
    <style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: {NAVY}; }}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
      <div id="frame" data-composition-id="frame" data-composition-src="compositions/frame.html" data-start="0" data-duration="{TOTAL}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:1"></div>
      {hosts}
      {vo_tags}
      {sfx_tags}
    </div>
    <script>window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
""", encoding='utf-8')
print('total', TOTAL, {w: (STARTS[w], SCN[w]) for w in ORDER})
