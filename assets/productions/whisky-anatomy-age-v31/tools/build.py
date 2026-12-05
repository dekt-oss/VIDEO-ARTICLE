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
GAP, LEAD, TAIL = 0.27, {'duel': 0.2, 'thumb': 0.0}, {'quiz': 1.6, 'blend': 0.9, 'thumb': 1.2}
ORDER = ['thumb', 'duel', 'cask', 'peat', 'blend', 'quiz']
DY = 110          # 장면 그림을 아래로 내리는 양(위쪽에 배지·제목 자리, 2026-12-05 운영자: 썸네일에서 배지가 잘림)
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


def caps_js(w, off=0.0):
    js = []
    for k, (t, a, b, v) in enumerate(CAP[w]):
        e = f'#{w}-cap{k}'
        js.append(f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {round(off + a, 3)});')
        end = b if b is not None else SCN[w] - 0.15
        js.append(f'tl.to("{e}", {{ opacity: 0, filter: "blur(6px)", duration: 0.12, ease: "power2.in" }}, {round(off + end - 0.12, 3)});')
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
    .world {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; overflow: visible; }}
    .wwrap {{ position: absolute; inset: 0; transform: translateY({DY}px); }}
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
    .note {{ position: absolute; left: 0; right: 0; text-align: center; top: 396px; font-weight: 600; font-size: 30px; color: #C9D3EA; opacity: 0; }}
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


# ---------- 위스키 그림 부품: tools/whisky_art.py (2판, 2026-12-05) ----------
import whisky_art as W


def mini_icon(kind):
    s = {'spiky': f'<path d="M20 2 L25 13 L38 12 L28 21 L34 34 L20 27 L6 34 L12 21 L2 12 L15 13 Z" fill="#F87171" stroke="{INK}" stroke-width="2.5"/>',
         'round': f'<circle cx="20" cy="20" r="16" fill="#FBBF77" stroke="{INK}" stroke-width="2.5"/>',
         'lemon': f'<ellipse cx="20" cy="22" rx="16" ry="12" fill="#FDE047" stroke="{INK}" stroke-width="2.5"/><path d="M20 10 C24 4 30 4 33 6" stroke="#4D7C0F" stroke-width="4" fill="none"/>',
         'plum': f'<circle cx="20" cy="22" r="15" fill="#9F3B5B" stroke="{INK}" stroke-width="2.5"/><path d="M20 8 L22 2" stroke="#4D7C0F" stroke-width="4"/>',
         'wave': f'<path d="M2 24 C8 14 14 14 20 24 C26 34 32 34 38 24" stroke="#38BDF8" stroke-width="6" fill="none" stroke-linecap="round"/>',
         'smoke': f'<path d="M14 36 C4 28 22 22 12 12 C8 8 14 2 18 4 M26 36 C18 28 34 22 26 12" stroke="#9CA3AF" stroke-width="5" fill="none" stroke-linecap="round"/>',
         'candy': f'<circle cx="20" cy="20" r="11" fill="#F9A8D4" stroke="{INK}" stroke-width="2.5"/><path d="M9 20 L2 14 L2 26 Z M31 20 L38 14 L38 26 Z" fill="#F9A8D4" stroke="{INK}" stroke-width="2"/>'}[kind]
    return f'<svg width="40" height="40" viewBox="0 0 40 40">{s}</svg>'


def stamp(i, text, x, y, rot=-12, color='#DC2626', w=250):
    return (f'<g id="{i}" opacity="0" transform="rotate({rot} {x} {y})"><rect x="{x - w / 2}" y="{y - 48}" width="{w}" height="96" rx="18" fill="#FFF8EE" fill-opacity="0.92" stroke="{color}" stroke-width="9"/>'
            f'<text x="{x}" y="{y + 19}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="54" fill="{color}">{text}</text></g>')


def heart(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">'
            f'<defs><radialGradient id="{i}-g" cx="0.35" cy="0.3"><stop offset="0" stop-color="#FF8A8A"/><stop offset="1" stop-color="#C81E1E"/></radialGradient></defs>'
            f'<path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="url(#{i}-g)" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="-16" cy="-22" rx="7" ry="4" fill="#fff" opacity="0.8" transform="rotate(-30 -16 -22)"/></g></g>')


def drop(i, x, y, r=14):
    return (f'<path id="{i}" d="M{x} {y - 2 * r} C{x + r} {y - r * 0.6} {x + r} {y + r * 0.7} {x} {y + r} C{x - r} {y + r * 0.7} {x - r} {y - r * 0.6} {x} {y - 2 * r} Z" '
            f'fill="#F2A464" stroke="#FFE2B8" stroke-width="2" opacity="0"/>')


def bar_scene(p, g12='g12', g18='g18', seed=3):
    """두 잔 장면(첫 장면·마지막 장면 공용): 따뜻한 바 + 빛망울 + 글렌캐런 두 잔."""
    return (f'{W.backdrop(p)}{W.bokeh(p, seed)}{W.bar(p, 860)}'
            f'{W.glencairn(p, f"{p}-{g12}", 340, 900, 12, tag_above=True)}{W.glencairn(p, f"{p}-{g18}", 740, 900, 18, level=0.36, tag_above=True)}')


out = {}

# ===================== 0: 후킹 썸네일(맨 앞 1.2초, 업로드 썸네일 PNG 도 이 장면) =====================
p = 'th'
thumb_world = f"""<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  {W.backdrop(p)}{W.bokeh(p, 5, 22, 300, 1300)}{W.bar(p, 1330)}
  <g transform="translate(540 1330) scale(1.55) translate(-540 -900)">{W.glencairn(p, 'th-g12', 330, 900, 12, tag=False)}{W.glencairn(p, 'th-g18', 750, 900, 18, level=0.36, tag=False)}</g>
</svg>"""
TH_CSS = """
    .th-t { position: absolute; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.04em;
             -webkit-text-stroke: 10px #120A05; paint-order: stroke fill; }
"""
thumb_html = (f'<div class="th-t" style="top:380px; font-size:118px; color:#fff;">18년이 12년보다</div>'
              f'<div class="th-t" style="top:520px; font-size:150px; color:{YEL};">무조건</div>'
              f'<div class="th-t" style="top:690px; font-size:118px; color:#fff;">더 맛있다고?</div>'
              f'<div id="th-no" class="th-t" style="top:860px; font-size:96px; color:#fff;"><span style="background:#DC2626; -webkit-text-stroke:0; border:6px solid #120A05; border-radius:24px; padding:6px 34px;">아닐 수도!</span></div>'
              '<div class="th-t" style="top:1350px; left:64px; right:auto; width:300px; font-size:72px; color:#FDE68A;">12년</div><div class="th-t" style="top:1350px; left:715px; right:auto; width:300px; font-size:72px; color:#FDBA74;">18년</div>')
js = ['tl.fromTo("#th-no", { scale: 1.6, opacity: 0, rotation: -8 }, { scale: 1, opacity: 1, rotation: -4, duration: 0.25, ease: "power4.in" }, 0.25);',
      'tl.to("#th-wrap", { opacity: 0, filter: "blur(10px)", duration: 0.18, ease: "power2.in" }, ' + str(round(SCN['thumb'] - 0.18, 2)) + ');']
out['thumb'] = scene('thumb', f'<style>{TH_CSS}</style><div id="th-wrap" style="position:absolute; inset:0;">{thumb_world}{thumb_html}</div>', '\n    '.join(js))

# ===================== 세계 1: 두 잔 대결 (문장 0~3) =====================
b = BT['duel']; D = SCN['duel']; p = 'du'
duel_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  <g id="du-cam">
    {bar_scene(p)}
    {W.lemon('du-lemon', 150, 700, 1.0)}{W.apple('du-apple', 190, 820, 0.9)}
    {W.peach('du-peach', 930, 700, 1.0)}{W.raisins('du-raisin', 900, 820, 1.1)}
    {W.shard('du-shard', 540, 690)}{W.orb('du-orb', 540, 690)}
    {stamp('du-stamp', '대체로 O', 880, 600, -12)}
  </g>
</svg>'''
html = (chip_at('du-f12', f'{mini_icon("lemon")}상큼한 생과일', 340, 470, f'border-color:{C12};')
        + chip_at('du-f18', f'{mini_icon("plum")}잘 익은 과일', 740, 470, f'border-color:{C18};')
        + '<div class="chiprow">'
        + f'<span id="du-k0" class="chip">{mini_icon("spiky")}거친 맛</span><span id="du-a0" class="arrow">→</span>'
        + f'<span id="du-k1" class="chip">{mini_icon("round")}둥근 맛</span><span id="du-a1" class="arrow">+</span>'
        + f'<span id="du-k2" class="chip" style="background:{YEL};">묵직한 입안</span></div>'
        + boom('du-boom0', '?!', 540, 560, 110) + boom('du-boom3', '묵직~', 820, 600, 64, '#FBBF77'))
FR12 = ['#du-lemon', '#du-apple']; FR18 = ['#du-peach', '#du-raisin']
js = ['tl.set("#du-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      # 0 훅: 두 잔이 미끄러져 들어와 '쨍'
      'tl.fromTo("#du-g12", { x: -420 }, { x: 0, duration: 0.45, ease: "power3.out" }, 0.0);',
      'tl.fromTo("#du-g18", { x: 420 }, { x: 0, duration: 0.45, ease: "power3.out" }, 0.0);',
      pop('#du-boom0', 0.5, -4), 'tl.to("#du-boom0", { opacity: 0, duration: 0.2 }, 2.4);',
      'tl.fromTo("#du-g12", { rotation: 0 }, { rotation: -4, duration: 0.12, yoyo: true, repeat: 3, ease: "sine.inOut", svgOrigin: "340 900" }, 0.6);',
      'tl.fromTo("#du-g18", { rotation: 0 }, { rotation: 4, duration: 0.12, yoyo: true, repeat: 3, ease: "sine.inOut", svgOrigin: "740 900" }, 0.6);',
      # 1 18년 인정: 카메라가 18년 잔으로, 도장 쾅
      cam('#du-cam', b[1] + 0.1, 1.25, 740, 780, 0.8, 600, 780),
      f'tl.fromTo("#du-stamp", {{ opacity: 0, scale: 1.8 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "power4.in", svgOrigin: "880 600" }}, {b[1] + 1.2});',
      cam('#du-cam', b[2] - 0.3, 1, 0, 0, 0.6, 0, 0), out_(['#du-stamp'], b[2] - 0.3),
      # 2 과일: 12년 옆엔 레몬·사과, 18년 옆엔 복숭아·건포도
      pop('#du-f12', b[2] + 0.3), *[pop(s, round(b[2] + 0.4 + k * 0.2, 2), (-8, 6)[k]) for k, s in enumerate(FR12)],
      pop('#du-f18', b[2] + 1.9), *[pop(s, round(b[2] + 2.0 + k * 0.2, 2), (6, -6)[k]) for k, s in enumerate(FR18)],
      *[f'tl.to("{s}", {{ y: -8, duration: 0.5, yoyo: true, repeat: 3, ease: "sine.inOut" }}, {round(b[2] + 0.8 + k * 0.3, 2)});' for k, s in enumerate(FR12 + FR18)],
      out_(['#du-f12', '#du-f18'] + FR12 + FR18, b[3] - 0.1),
      # 3 거친 맛(뾰족) → 둥근 맛(구슬) + 묵직
      pop('#du-k0', b[3] + 0.2), f'tl.fromTo("#du-shard", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)", svgOrigin: "540 690" }}, {b[3] + 0.2});',
      f'tl.to("#du-shard", {{ opacity: 0, duration: 0.35, ease: "power2.in" }}, {b[3] + 0.75});',
      f'tl.to("#du-a0", {{ opacity: 1, duration: 0.2 }}, {b[3] + 0.7});', pop('#du-k1', b[3] + 0.8),
      f'tl.fromTo("#du-orb", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35 }}, {b[3] + 1.0});',
      f'tl.to("#du-a1", {{ opacity: 1, duration: 0.2 }}, {b[3] + 1.5});', pop('#du-k2', b[3] + 1.6),
      out_(['#du-orb'], b[3] + 2.6, 0.3),
      f'tl.to("#du-g18", {{ y: 10, duration: 0.18, ease: "power3.in", yoyo: true, repeat: 1 }}, {b[3] + 1.9});', pop('#du-boom3', b[3] + 1.9, 4),
      f'tl.to("#du-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power2.in" }}, {round(D - 0.2, 2)});']
out['duel'] = scene('duel', f'<div id="du-world-wrap" class="wwrap">{duel_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 2: 숙성 창고 — 천사의 몫 (문장 4~5) =====================
b = BT['cask']; D = SCN['cask']; p = 'ck'
LV0 = 670
drops = ''.join(drop(f'ck-d{k}', 520 + (k % 3) * 20, 560, 11) for k in range(9))
cask_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  <g id="ck-cam">
    {W.warehouse(p)}
    {W.barrel_front(p, 'ck-barrel', 540, 540, 1030, 200, 246, 'ck-liq', LV0)}
    {W.wisps(p, 'ck-v', 540, 540, 5)}
    {drops}{W.angel(p, 'ck-angel', 830, 640)}
  </g>
</svg>'''
years = ['1년', '5년', '10년', '15년', '18년']
hud = '<div class="hud">' + ''.join(f'<span id="ck-h{k}">⏳ {t}</span>' for k, t in enumerate(years)) + '</div>'
html = (hud + chip_at('ck-rate', '매년 술 1~3% 증발', 760, 470, f'background:{YEL};')
        + chip_at('ck-name', '천사의 몫', 800, 470, 'font-size:40px;')
        + chip_at('ck-why', '줄어든 양 + 기다린 시간', 470, 470, f'border-color:{TOMATO};'))
lv_end = 90
js = ['tl.fromTo("#ck-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#ck-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      'tl.fromTo("#ck-cam", { scale: 1.12, x: -65, y: -90 }, { scale: 1, x: 0, y: 0, duration: 1.2, ease: "power2.out" }, 0);',
      f'tl.set("#ck-h0", {{ opacity: 1 }}, {b[0]});',
      *[f'tl.set("#ck-h{k}", {{ opacity: 0 }}, {round(b[0] + 0.55 * (k + 1), 2)}); tl.set("#ck-h{k + 1}", {{ opacity: 1 }}, {round(b[0] + 0.55 * (k + 1), 2)});' for k in range(4)],
      f'tl.to("#ck-liq", {{ y: {lv_end}, duration: 2.4, ease: "none" }}, {b[0] + 0.2});',
      *[f'tl.fromTo("#ck-v{k}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: -40, duration: 1.0, ease: "sine.out" }}, {round(b[0] + 0.2 + k * 0.25, 2)}); tl.to("#ck-v{k}", {{ opacity: 0, y: -90, duration: 0.6 }}, {round(b[0] + 1.2 + k * 0.25, 2)});' for k in range(5)],
      *[f'tl.fromTo("#ck-d{k}", {{ opacity: 0, y: 40, x: 0 }}, {{ opacity: 0.9, y: -60, x: {(-1) ** k * 26}, duration: 0.8, ease: "power1.out" }}, {round(b[0] + 0.3 + k * 0.28, 2)}); tl.to("#ck-d{k}", {{ opacity: 0, y: -110, duration: 0.3 }}, {round(b[0] + 1.1 + k * 0.28, 2)});' for k in range(9)],
      pop('#ck-rate', b[0] + 0.8),
      # 5 천사의 몫 → 값
      out_(['#ck-rate', '#ck-h4'], b[1] - 0.1),
      f'tl.fromTo("#ck-angel", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.6)" }}, {b[1] + 0.1});',
      f'tl.to("#ck-angel", {{ y: -12, duration: 0.4, yoyo: true, repeat: 5, ease: "sine.inOut" }}, {b[1] + 0.6});',
      pop('#ck-name', b[1] + 0.4),
      pop('#ck-why', b[1] + 2.2),
      f'tl.to("#ck-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['cask'] = scene('cask', f'<div id="ck-world-wrap" class="wwrap">{cask_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 3: 쿨일라 두 병 (문장 6~8) =====================
b = BT['peat']; D = SCN['peat']; p = 'pt'
peat_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  <g id="pt-cam">
    {W.backdrop(p)}{W.bokeh(p, 11)}
    {W.islay(p, 'pt-sea', 0, 540, 760, 880)}{W.honey(p, 'pt-honey', 540, 1080, 880)}
    {W.bar(p, 870)}
    {W.bottle(p, 'pt-b12', 340, 930, 12, 0.86)}
    {W.bottle(p, 'pt-b18', 740, 930, 18, 0.86)}
    {heart('pt-heart', 470, 640, 1.3)}
  </g>
</svg>'''
html = (chip_at('pt-name', '쿨일라 12 vs 18', 540, 470, 'font-size:38px;')
        + chip_at('pt-s18', f'{mini_icon("candy")}순하고 달콤', 740, 470, f'border-color:{C18};')
        + chip_at('pt-s12', f'{mini_icon("wave")}바다 향{mini_icon("smoke")}연기 향', 300, 470, f'border-color:{C12};')
        + chip_at('pt-pick', '개성파 픽 = 12년', 740, 540, f'background:{YEL};')
        + boom('pt-boom', '팡!', 300, 600, 110, '#E5E7EB'))
js = ['tl.fromTo("#pt-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#pt-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      'tl.fromTo("#pt-b12", { y: -500, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "power3.in" }, 0.1);',
      'tl.fromTo("#pt-b18", { y: -500, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "power3.in" }, 0.3);',
      'tl.to("#pt-b12", { y: -10, duration: 0.08, yoyo: true, repeat: 1 }, 0.55);', 'tl.to("#pt-b18", { y: -10, duration: 0.08, yoyo: true, repeat: 1 }, 0.75);',
      pop('#pt-name', b[0] + 0.5),
      out_(['#pt-name'], b[1] - 0.1),
      # 7 18년 순하고 달콤(꿀빛) → 12년 바다·연기 팡
      'tl.to("#pt-honey", { opacity: 1, duration: 0.4 }, ' + str(b[1] + 0.2) + ');',
      *[f'tl.fromTo("#pt-honey-d{k}", {{ scaleY: 0.2 }}, {{ scaleY: 1, duration: 0.8, ease: "power2.out", svgOrigin: "{600 + k * 90} 424" }}, {round(b[1] + 0.3 + k * 0.12, 2)});' for k in range(5)],
      pop('#pt-s18', b[1] + 0.3),
      f'tl.to("#pt-b18", {{ rotation: -4, duration: 0.3, yoyo: true, repeat: 1, ease: "sine.inOut", svgOrigin: "740 930" }}, {b[1] + 0.3});',
      'tl.to("#pt-sea", { opacity: 1, duration: 0.3 }, ' + str(b[1] + 2.0) + ');',
      *[f'tl.fromTo("#pt-sea-w{k}", {{ x: 0 }}, {{ x: -60, duration: 1.6, ease: "none", repeat: 2 }}, {b[1] + 2.0});' for k in range(4)],
      *[f'tl.fromTo("#pt-sea-s{k}", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: -60, duration: 1.2, ease: "sine.out" }}, {round(b[1] + 2.2 + k * 0.15, 2)});' for k in range(5)],
      pop('#pt-s12', b[1] + 2.0), pop('#pt-boom', b[1] + 2.7, -6),
      f'tl.fromTo("#pt-b12", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.12, yoyo: true, repeat: 1, ease: "power2.out", svgOrigin: "340 930" }}, {b[1] + 2.7});',
      out_(['#pt-s18', '#pt-s12', '#pt-boom', '#pt-honey'], b[2] - 0.1),
      # 8 하트 + 개성파 픽
      cam('#pt-cam', b[2] + 0.1, 1.2, 340, 760, 0.7, 420, 780),
      f'tl.fromTo("#pt-heart", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(2)", svgOrigin: "470 640" }}, {b[2] + 0.6});',
      f'tl.to("#pt-heart", {{ scale: 1.12, duration: 0.25, yoyo: true, repeat: 5, ease: "sine.inOut", svgOrigin: "470 640" }}, {b[2] + 1.0});',
      pop('#pt-pick', b[2] + 1.4),
      f'tl.to("#pt-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['peat'] = scene('peat', f'<div id="pt-world-wrap" class="wwrap">{peat_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 4: 막내 나이 (문장 9) =====================
b = BT['blend']; D = SCN['blend']; p = 'bl'
CASKS = [(230, '25년'), (540, '21년'), (850, '18년')]
HY = 600
heads = ''.join(f'<g id="bl-c{k}" opacity="0">{W.barrel_head(p, f"bl-h{k}", x, HY, 96, t)}</g>' for k, (x, t) in enumerate(CASKS))
streams = ''.join(f'<path id="bl-s{k}" d="M{x} {HY + 60} C{x} {HY + 120} {540 + (x - 540) * 0.15:.0f} {HY + 110} 540 {HY + 150}" stroke="url(#{p}-a18)" stroke-width="16" stroke-linecap="round" fill="none" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1"/>' for k, (x, _) in enumerate(CASKS))
crown = (f'<g id="bl-crown" opacity="0" filter="url(#{p}-glow)"><path d="M810 492 L820 452 L840 476 L850 440 L860 476 L880 452 L890 492 Z" fill="url(#{p}-gold)" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
         f'<circle cx="850" cy="438" r="6" fill="#FDE68A"/></g>')
blend_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  <g id="bl-cam">
    {W.warehouse(p)}{W.bar(p, 930)}
    {heads}
    {streams}
    {W.bottle(p, 'bl-bottle', 540, 945, 18, 0.45)}
    {crown}
  </g>
</svg>'''
html = (chip_at('bl-rule', '표시 나이 = 가장 어린 술', 540, 420, f'background:{YEL};')
        + boom('bl-boom', '막내!', 850, 790, 64, YEL))
js = ['tl.fromTo("#bl-world-wrap", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0);',
      'tl.set("#bl-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      *[f'tl.fromTo("#bl-c{k}", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)", svgOrigin: "{x} {HY}" }}, {round(0.2 + k * 0.2, 2)});' for k, (x, _) in enumerate(CASKS)],
      *[f'tl.fromTo("#bl-s{k}", {{ attr: {{ "stroke-dashoffset": 1.1 }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.5, ease: "power2.in" }}, {round(0.6 + k * 0.15, 2)});' for k in range(3)],
      out_([f'#bl-s{k}' for k in range(3)], 1.8, 0.3),
      f'tl.to(["#bl-c0", "#bl-c1"], {{ opacity: 0.45, duration: 0.3 }}, {b[0] + 1.7});',
      f'tl.fromTo("#bl-crown", {{ opacity: 0, y: -40 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "bounce.out" }}, {b[0] + 1.9});',
      pop('#bl-rule', b[0] + 1.2), pop('#bl-boom', b[0] + 2.1, 6),
      f'tl.to("#bl-world-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});']
out['blend'] = scene('blend', f'<div id="bl-world-wrap" class="wwrap">{blend_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 5: 결론·퀴즈·팔로우 → 첫 장면(두 잔)으로 돌아와 반복 재생 =====================
b = BT['quiz']; D = SCN['quiz']; p = 'qz'
quiz_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{W.defs(p)}
  <g id="qz-duo">{bar_scene(p)}</g>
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
out['quiz'] = scene('quiz', f'<div id="qz-world-wrap" class="wwrap">{quiz_world}{html}</div>', '\n    '.join(js))

for w, h in out.items():
    (comp / f'{w}.html').write_text(h, encoding='utf-8')

# ---------- 고정 틀: 뒤판(배경·나무 카운터) + 앞판(배지·제목·째리·말풍선·자막) ----------
# 2026-12-05 운영자: "가운데만 직사각형, 위아래 남색이 레터박스 같다" → 장면이 화면 전체를 채우고, 제목·자막은 그 위에 얹는다.
S0 = STARTS['duel']
CHAPTERS = [(S0, '위스키 숙성 해부'), (S0 + BT['duel'][1], '18년의 맛'), (STARTS['cask'], '천사의 몫'),
            (STARTS['peat'], '반전! 쿨일라'), (STARTS['blend'], '숫자의 비밀'), (STARTS['quiz'], '그래서 결론은?'),
            (STARTS['quiz'] + BT['quiz'][1], '퀴즈 타임')]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{t}</div>' for k, (s, t) in enumerate(CHAPTERS))
ch_js = []
for k, (s, t) in enumerate(CHAPTERS):
    ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {s + 0.05:.2f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {CHAPTERS[k + 1][0] - 0.14:.2f});')
HOPS = sorted({round(STARTS[w] + c[1], 2) for w in ORDER for c in CAP[w]} | {round(S0 + 0.3, 2)})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
grain_lines = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
all_caps = ''.join(caps(w) for w in ORDER if CAP[w])
all_caps_js = '\n    '.join(caps_js(w, STARTS[w]) for w in ORDER if CAP[w])
frame = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #120A05; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-family: 'Pretendard'; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    <svg id="fr-counter" viewBox="0 0 1080 590" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="1080" height="590" fill="#8A4A26"/><rect x="0" y="0" width="1080" height="30" fill="#A8693A"/><rect x="0" y="30" width="1080" height="8" fill="#5A2E14"/>{grain_lines}
    </svg>
    <div id="fr-handle" data-layout-ignore>술째리고 &nbsp;@sooljjerigo</div>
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
    #fr-top {{ position: absolute; left: 0; top: 0; width: 1080px; height: 640px; background: linear-gradient(180deg, rgba(10,6,3,0.92) 0%, rgba(10,6,3,0.7) 55%, rgba(10,6,3,0) 100%); }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 330px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 384px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 80px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; }}
    #fr-jjeri {{ position: absolute; left: 34px; top: 1084px; width: 218px; }}
    #fr-bubble {{ position: absolute; left: 262px; top: 1040px; width: 754px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tail {{ position: absolute; left: 224px; top: 1114px; width: 44px; height: 52px; }}
  </style>
  <div id="root" data-composition-id="front" data-width="1080" data-height="1920">
    <div id="fr-chrome">
      <div id="fr-top"></div>
      <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 위스키</span></div>
      {ch_html}
      <img id="fr-jjeri" src="assets/img/jjeri.svg" alt="째리">
      <div id="fr-bubble"></div>
      <svg id="fr-tail" viewBox="0 0 44 52" xmlns="http://www.w3.org/2000/svg"><polygon points="44,4 4,26 44,48" fill="{CREAM}"/><polyline points="40,6 4,26 40,46" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></svg>
    </div>
    <div class="note" id="fr-note-ck" style="top:478px;">째리 생각</div><div class="note" id="fr-note-pt" style="top:478px;">리뷰어들 평 · 설명란에 출처</div>
    {all_caps}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#fr-chrome", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2 }}, {S0 - 0.1:.2f});
    tl.set("#fr-jjeri", {{ y: 0 }}, 0);
    {hop_js}
    {chr(10).join('    ' + j for j in ch_js)}
    tl.to("#fr-note-ck", {{ opacity: 1, duration: 0.25 }}, {STARTS['cask'] + BT['cask'][1] + 2.2:.2f}); tl.to("#fr-note-ck", {{ opacity: 0, duration: 0.15 }}, {STARTS['peat'] - 0.15:.2f});
    tl.to("#fr-note-pt", {{ opacity: 1, duration: 0.25 }}, {STARTS['peat'] + 0.6:.2f}); tl.to("#fr-note-pt", {{ opacity: 0, duration: 0.15 }}, {STARTS['blend'] - 0.15:.2f});
    {all_caps_js}
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["front"] = tl;
  </script>
</template>
"""
(comp / 'front.html').write_text(front, encoding='utf-8')

# ---------- 소리 (배경음 없음) ----------
S = STARTS
bd, bc, bp, bb, bq = BT['duel'], BT['cask'], BT['peat'], BT['blend'], BT['quiz']
SFX = [('whisky/stamp', S['thumb'] + 0.5), ('whisky/swish', S['duel']), ('whisky/glass_set', S['duel'] + 0.42), ('whisky/clink', S['duel'] + 0.6), ('pop', S['duel'] + 0.5),
       ('whisky/stamp', S['duel'] + bd[1] + 1.45),
       ('whisky/swish', S['duel'] + bd[2] + 0.3), ('click-soft', S['duel'] + bd[2] + 0.45), ('whisky/swish', S['duel'] + bd[2] + 1.9), ('click-soft', S['duel'] + bd[2] + 2.05),
       ('click-soft', S['duel'] + bd[3] + 0.2), ('whisky/shine', S['duel'] + bd[3] + 1.0), ('whisky/heavy', S['duel'] + bd[3] + 1.9),
       ('whisky/swish', S['cask']), ('whisky/barrel_knock', S['cask'] + 0.15), ('whisky/ticks', S['cask'] + bc[0]), ('whisky/vapor', S['cask'] + bc[0] + 0.3),
       ('whisky/angel', S['cask'] + bc[1] + 0.1), ('whisky/coin', S['cask'] + bc[1] + 2.2),
       ('whisky/swish', S['peat']), ('whisky/glass_set', S['peat'] + 0.55), ('whisky/glass_set', S['peat'] + 0.75),
       ('whisky/pour', S['peat'] + bp[1] + 0.25), ('whisky/waves', S['peat'] + bp[1] + 2.0), ('whisky/crackle', S['peat'] + bp[1] + 2.3), ('impact-bass-1', S['peat'] + bp[1] + 2.7),
       ('whisky/heartbeat', S['peat'] + bp[2] + 0.6), ('click-soft', S['peat'] + bp[2] + 1.4),
       ('whisky/swish', S['blend']), ('whisky/barrel_knock', S['blend'] + 0.2), ('whisky/pour', S['blend'] + 0.6), ('click-soft', S['blend'] + bb[0] + 1.2), ('whisky/shine', S['blend'] + bb[0] + 1.9),
       ('whisky/swish', S['quiz']), ('pop', S['quiz'] + bq[0] + 0.4), ('pop', S['quiz'] + bq[1] + 0.2), ('click-soft', S['quiz'] + bq[1] + 0.8), ('click-soft', S['quiz'] + bq[1] + 1.1), ('click-soft', S['quiz'] + bq[1] + 1.4),
       ('pop', S['quiz'] + bq[2] + 0.2), ('whisky/tap', S['quiz'] + bq[2] + 1.6), ('whisky/glass_set', S['quiz'] + SCN['quiz'] - 0.6)]
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'click': 0.05, 'impact-bass-1': 0.073, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.0, 'sparkle': 0.05,
        'whisky/swish': 0.27, 'whisky/vapor': 0.8, 'whisky/waves': 0.0, 'whisky/pour': 0.05}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'click': 0.3, 'impact-bass-1': 2.1, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.5, 'sparkle': 1.0,
       'whisky/clink': 1.51, 'whisky/glass_set': 0.5, 'whisky/stamp': 0.45, 'whisky/barrel_knock': 0.57, 'whisky/heavy': 0.7, 'whisky/ticks': 2.26,
       'whisky/vapor': 1.6, 'whisky/angel': 1.96, 'whisky/coin': 0.97, 'whisky/waves': 3.2, 'whisky/crackle': 2.2, 'whisky/pour': 1.5,
       'whisky/heartbeat': 1.22, 'whisky/shine': 0.98, 'whisky/tap': 0.12, 'whisky/swish': 0.55}
VOL = {'pop': 0.4, 'click-soft': 0.45, 'click': 0.4, 'impact-bass-1': 0.3, 'whoosh': 0.4, 'whoosh-short': 0.4, 'riser': 0.3, 'sparkle': 0.35,
       'whisky/clink': 0.55, 'whisky/glass_set': 0.45, 'whisky/stamp': 0.6, 'whisky/barrel_knock': 0.5, 'whisky/heavy': 0.55, 'whisky/ticks': 0.35,
       'whisky/vapor': 0.35, 'whisky/angel': 0.4, 'whisky/coin': 0.4, 'whisky/waves': 0.35, 'whisky/crackle': 0.3, 'whisky/pour': 0.4,
       'whisky/heartbeat': 0.55, 'whisky/shine': 0.35, 'whisky/tap': 0.5, 'whisky/swish': 0.35}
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
