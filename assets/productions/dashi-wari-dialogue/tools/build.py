"""술째리고 · 「요즘 일본에서 난리 난 사케 마시는 법」 다시와리 대화형 — 직전 편(sake-howto-dialogue) 틀에 실물 사진 카드를 더했다.
세계 5개: hook(사케+국물) · yatai(포장마차·오뎅 실사, 잔 눈금) · boom(돈베에 출汁缶 실사·밈·오제키 공식 X 캡처) · set(치이카와 세트 실사·4:1≈3%) · end.
기획: docs/기획_째리의술해부_다시와리_v3_대화형_2026-12-05.md. 사진은 assets/img/photos/(저장소 밖, tools/PHOTOS.md 출처).
다시: python tools/tts_gemini.py → python tools/build.py → npx --yes hyperframes@0.9.72 check --safe-zone reels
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
TAIL = {'thumb': 0.5, 'end': 0.3}   # 빈 시간 없이 타이트하게(직전 편 운영자 지시)
ORDER = ['thumb', 'hook', 'yatai', 'boom', 'set', 'end']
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


KW = [('다시와리', '#B45309'), ('포장마차', WARM), ('3분의 1', TOMATO), ('일석이조', '#DB2777'), ('닛신 돈베에', '#15803D'),
      ('대박', '#DC2626'), ('밈', MIX), ('기자쿠라', COLD), ('오제키', COLD), ('치이카와', '#DB2777'), ('국물 넷', '#B45309'),
      ('사케 하나', COLD), ('3%', TOMATO), ('술째리고', TOMATO), ('난리', '#DC2626')]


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
    return W.defs(p) + K.defs(p)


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
            f'<img id="{i}-img" src="assets/img/photos/{src}" style="object-fit:{fit};" alt="">{cr}</div>')


def card_in(sel, t, frm='y: 120', rot=0):
    return (f'tl.fromTo("{sel}", {{ opacity: 0, {frm}, rotation: {rot - 4} }}, '
            f'{{ opacity: 1, x: 0, y: 0, rotation: {rot}, duration: 0.4, ease: "back.out(1.4)" }}, {round(t, 2)});')


def kenburns(sel, t, d, s=1.08):
    return f'tl.fromTo("{sel}-img", {{ scale: 1 }}, {{ scale: {s}, duration: {round(d, 2)}, ease: "none" }}, {round(t, 2)});'


def bowl(p, i, cx, base, s=1.0):
    """국물 그릇(돈부리): 갈색 다시가 찰랑."""
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="96" ry="14" fill="#000" opacity="0.35"/>'
            f'<path d="M-110 -96 C-104 -30 -60 0 0 0 C60 0 104 -30 110 -96 Z" fill="#B91C1C" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M-96 -70 C-70 -40 70 -40 96 -70" stroke="#FDE68A" stroke-width="6" fill="none" opacity="0.8"/>'
            f'<ellipse cx="0" cy="-96" rx="110" ry="26" fill="#1F2937" stroke="{INK}" stroke-width="6"/>'
            f'<ellipse cx="0" cy="-92" rx="96" ry="19" fill="#D9A441"/>'
            f'<ellipse cx="-30" cy="-97" rx="26" ry="6" fill="#FDE68A" opacity="0.7"/></g></g>')


ADD_CSS = PHOTO_CSS
out = {}

# ===================== 0: 썸네일(맨 앞 0.5초, 업로드 썸네일 PNG 도 이 장면) =====================
TH_CSS = """
    .th-t { position: absolute; left: 0; right: 0; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.04em;
             -webkit-text-stroke: 12px #120A05; paint-order: stroke fill; }
    .th-row { position: absolute; left: 40px; right: 40px; top: 1330px; display: flex; justify-content: center; gap: 16px; }
    .th-c { font-family: 'Wanted Sans'; font-weight: 800; font-size: 46px; padding: 8px 22px; border-radius: 18px; border: 5px solid #120A05; white-space: nowrap; }
"""
p = 'th'
thumb_bg = f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{W.backdrop(p)}{W.bokeh(p, 5, 26, 700, 1300)}</svg>'
# 2026-12-05 운영자: "썸네일 좀 더 후킹되게" → 실제 붓는 장면(오제키 공식 영상 프레임) + 궁금증 문구 + 대란 스티커.
# 340만은 돈베에 발매 글 숫자라 오제키 영상 옆에 두면 그 영상 조회수로 오해된다 → 숫자는 썸네일에 쓰지 않는다.
STAR = ' '.join(f'{540 + (150 if k % 2 == 0 else 108) * __import__("math").cos(k * 3.14159 / 12):.0f},{540 + (150 if k % 2 == 0 else 108) * __import__("math").sin(k * 3.14159 / 12):.0f}' for k in range(24))
thumb_html = (f'<div style="position:absolute; left:0; right:0; top:250px; text-align:center;"><span style="display:inline-block; background:#DC2626; color:#fff; font-family:\'Wanted Sans\'; font-weight:800; font-size:62px; padding:8px 30px; border-radius:16px; border:5px solid #120A05; transform:rotate(-2deg);">일본 술꾼들 난리 난</span></div>'
              f'<div class="th-t" style="top:360px; font-size:128px; color:#fff;">사케에 국물을</div>'
              f'<div class="th-t" style="top:500px; font-size:190px; color:{YEL};">부으면?!</div>'
              + photo('th-p0', 'pour.jpg', 540, 760, 520, 884, rot=-3)
              + f'<svg style="position:absolute; left:640px; top:690px; width:400px; height:400px;" viewBox="390 390 300 300"><polygon points="{STAR}" fill="{YEL}" stroke="#120A05" stroke-width="8" stroke-linejoin="round"/>'
              f'<text x="540" y="522" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="44" fill="#120A05">일본 SNS</text>'
              f'<text x="540" y="578" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="60" fill="#DC2626">대란!</text></svg>'
              + '<div style="position:absolute; left:40px; top:1380px; transform:rotate(-8deg);"><span class="th-c" style="background:#fff; color:#DC2626; font-size:58px; border-color:#DC2626;">위험한 조합⚠</span></div>'
              + '<div style="position:absolute; right:60px; top:1530px; transform:rotate(5deg);"><span class="th-c" style="background:#FB923C; color:#1F0A00; font-size:54px;">다시와리</span></div>')
js = ['tl.set(["#th-p0"], { opacity: 1 }, 0);']
out['thumb'] = scene('thumb', f'<style>{TH_CSS}{PHOTO_CSS}</style><div style="position:absolute; inset:0;">{thumb_bg}{thumb_html}</div>', '\n    '.join(js))

# ===================== 세계 1: hook — 일본에서 난리 → 다시와리 = 사케+국물 → 그게 맛있어? (대사 0~2) =====================
b = BT['hook']; p = 'hk'
HEARTS = [(200, 560, 0.9), (880, 520, 1.1), (320, 430, 0.7), (760, 640, 0.8), (540, 470, 1.0)]
hook_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 3)}
  <g id="hk-tkw">{K.tokkuri(p, 'hk-tk', 210, 900, 0.9)}</g>
  {K.ochoko(p, 'hk-oc', 520, 900, 1.6)}
  <g id="hk-bw">{bowl(p, 'hk-bowl', 840, 900, 1.0)}{K.steam('hk-st', 840, 760, 3, 110)}</g>
  <path id="hk-pour" d="M760 790 C700 760 610 770 560 790" stroke="#D9A441" stroke-width="16" stroke-linecap="round" fill="none" opacity="0"/>
  {''.join(heart(f'hk-h{k}', x, y, s) for k, (x, y, s) in enumerate(HEARTS))}
</svg>'''
html = (boom('hk-hot', '요즘 일본 유행!', 540, 600, 84, YEL)
        + chip_at('hk-eq', '사케 + 국물 = <b style="color:#B45309">다시와리</b>', 540, 440, 'font-size:44px;')
        + boom('hk-q', '?', 520, 620, 140, '#E5E7EB'))
d1 = dur('hook', 1)
js = [BLUR_IN.format('hk'),
      'tl.fromTo("#hk-tkw", { x: -400 }, { x: 0, duration: 0.4, ease: "power3.out" }, 0.05);',
      'tl.fromTo("#hk-bw", { x: 400 }, { x: 0, duration: 0.4, ease: "power3.out" }, 0.1);',
      *steam_js('hk-st', 0.4, rounds=6, gap=0.9),
      pop('#hk-hot', b[0] + 0.3, -4),
      *[f'tl.fromTo("#hk-h{k}", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)", svgOrigin: "{x} {y}" }}, {round(b[0] + 0.5 + k * 0.15, 2)});' for k, (x, y, s) in enumerate(HEARTS)],
      out_(['#hk-hot'] + [f'#hk-h{k}' for k in range(len(HEARTS))], b[1] - 0.05, 0.15),
      # 1 다시와리: 국물이 잔으로
      'tl.fromTo("#hk-pour", { opacity: 0, strokeDasharray: 400, strokeDashoffset: 400 }, { opacity: 1, strokeDashoffset: 0, duration: 0.5, ease: "power2.out" }, ' + str(round(b[1] + 0.3, 2)) + ');',
      f'tl.to("#hk-pour", {{ opacity: 0, duration: 0.2 }}, {round(b[1] + 1.2, 2)});',
      pop('#hk-eq', b[1] + d1 * 0.45),
      # 2 그게 맛있어?
      pop('#hk-q', b[2] + 0.3, 8)]
out['hook'] = scene('hook', f'<div id="hk-world-wrap" class="wwrap">{hook_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 2: yatai — 포장마차 실사 → 오뎅+사케 실사 + 잔 눈금 → 일석이조 (대사 3~5) =====================
b = BT['yatai']; p = 'ya'; D = SCN['yatai']
GAUGE = f'''<svg id="ya-g" viewBox="0 0 220 300" style="position:absolute; left:760px; top:560px; width:220px; height:300px; opacity:0;" xmlns="http://www.w3.org/2000/svg">
  <path d="M30 20 L190 20 L172 280 L48 280 Z" fill="#ffffff" fill-opacity="0.85" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
  <path id="ya-liq" d="M38 60 L182 60 L170 272 L50 272 Z" fill="#FFF1C2" stroke="none"/>
  <line x1="24" y1="130" x2="196" y2="130" stroke="{TOMATO}" stroke-width="6" stroke-dasharray="14 8"/>
</svg>'''
html = (photo('ya-p0', 'yatai.jpg', 540, 395, 870, 490, 'Photo: Nesnad · CC BY-SA 3.0')
        + chip_at('ya-c0', '옛날 오뎅 포장마차', 540, 830, f'border-color:{WARM}; color:{WARM}; font-size:40px;')
        + photo('ya-p1', 'oden.jpg', 470, 390, 660, 495, 'Photo: Midori · CC BY-SA 3.0', rot=-2)
        + GAUGE
        + chip_at('ya-c1', '1/3 마시면', 870, 470, f'border-color:{TOMATO}; color:{TOMATO}; font-size:34px;')
        + chip_at('ya-c2', '+ 오뎅 국물', 870, 880, 'border-color:#B45309; color:#B45309; font-size:36px;')
        + boom('ya-yay', '일석이조!', 540, 640, 130, '#F9A8D4'))
d4 = dur('yatai', 1)
js = [BLUR_IN.format('ya'),
      card_in('#ya-p0', 0.1), kenburns('#ya-p0', 0.1, b[1] - 0.1),
      pop('#ya-c0', b[0] + 0.5),
      out_(['#ya-p0', '#ya-c0'], b[1] - 0.15, 0.15),
      card_in('#ya-p1', b[1], 'x: -300', -2), kenburns('#ya-p1', b[1], D - b[1]),
      fade_in('#ya-g', b[1] + 0.3, 0.25),
      f'tl.to("#ya-liq", {{ scaleY: 0.67, duration: 0.6, ease: "power2.inOut", transformOrigin: "50% 100%" }}, {round(b[1] + d4 * 0.3, 2)});',
      pop('#ya-c1', b[1] + d4 * 0.3),
      f'tl.to("#ya-liq", {{ scaleY: 1, fill: "#D9A441", duration: 0.7, ease: "power2.inOut", transformOrigin: "50% 100%" }}, {round(b[1] + d4 * 0.68, 2)});',
      pop('#ya-c2', b[1] + d4 * 0.68),
      out_(['#ya-g', '#ya-c1', '#ya-c2'], b[2] - 0.1, 0.15),
      f'tl.to("#ya-p1", {{ scale: 0.86, y: -20, duration: 0.3 }}, {b[2]});',
      pop('#ya-yay', b[2] + 0.6, -5)]
out['yatai'] = scene('yatai', f'<style>{ADD_CSS}</style><div id="ya-world-wrap" class="wwrap">{html}</div>', '\n    '.join(js))

# ===================== 세계 3: boom — 돈베에 출汁缶 실사 → 밈·품절 → 오제키 공식 X 캡처 (대사 6~8) =====================
b = BT['boom']; p = 'bo'; D = SCN['boom']
BH = [(150, 480, 0.8), (930, 440, 1.0), (180, 760, 1.0), (300, 400, 0.6), (420, 860, 0.7)]
boom_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {''.join(heart(f'bo-h{k}', x, y, s) for k, (x, y, s) in enumerate(BH))}
</svg>'''
html = (photo('bo-can', 'can.jpg', 540, 380, 334, 495)
        + chip_at('bo-c0', '12/2 세븐일레븐 한정', 540, 830, 'border-color:#15803D; color:#15803D; font-size:38px;')
        + chip_at('bo-v', '발매 글 340만 뷰', 770, 440, 'font-size:38px; background:#FEF3C7;')
        + chip_at('bo-so', '이틀 만에 품절 매장도', 770, 540, 'font-size:36px; border-color:#DC2626; color:#DC2626;')
        + chip_at('bo-no', '※ 닛신 공식 레시피 아님', 770, 640, 'font-size:30px;')
        + photo('bo-x1', 'ozeki1.jpg', 450, 385, 486, 500, '@ozeki_jp (X) · LASISA 캡처', fit='cover', rot=-2)
        + photo('bo-x2', 'ozeki2.jpg', 760, 400, 344, 480, fit='cover', rot=3)
        # 2026-12-05 운영자: 캡처 글씨가 작다 → 번역 문장을 크게 하나
        + f'<div id="bo-q" style="position:absolute; left:110px; top:640px; width:860px; opacity:0; background:{CREAM}; border:6px solid #1D4ED8; border-radius:24px; box-shadow:0 10px 0 rgba(0,0,0,0.35); padding:18px 26px; text-align:center;">'
          f'<div style="font-family:\'Wanted Sans\'; font-weight:800; font-size:50px; line-height:1.25; color:{NAVY};">“이 조합, <b style="color:#DC2626">위험합니다</b>.<br>너무 맛있어서 두 잔째 갑니다”</div>'
          f'<div style="margin-top:6px; font-size:30px; font-weight:800; color:#1D4ED8;">— 오제키 공식 X</div></div>')
d7, d8 = dur('boom', 1), dur('boom', 2)
js = [BLUR_IN.format('bo'),
      card_in('#bo-can', 0.1), pop('#bo-c0', b[0] + 1.2),
      # 7 대박 → 밈: 캔은 왼쪽으로, 하트가 쏟아지고 숫자 칩
      out_(['#bo-c0'], b[1] - 0.1, 0.1),
      f'tl.to("#bo-can", {{ x: -250, scale: 0.84, rotation: -5, duration: 0.35, ease: "power2.inOut" }}, {b[1]});',
      *[f'tl.fromTo("#bo-h{k}", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)", svgOrigin: "{x} {y}" }}, {round(b[1] + 0.3 + k * 0.12, 2)});' for k, (x, y, s) in enumerate(BH)],
      pop('#bo-v', b[1] + d7 * 0.3), pop('#bo-so', b[1] + d7 * 0.6), pop('#bo-no', b[1] + 0.9),
      out_(['#bo-can', '#bo-v', '#bo-so', '#bo-no'] + [f'#bo-h{k}' for k in range(len(BH))], b[2] - 0.12, 0.12),
      # 8 사케 회사 공식 계정: 오제키 캡처 두 장
      card_in('#bo-x1', b[2], 'x: -300', -2), kenburns('#bo-x1', b[2], d8, 1.05),
      card_in('#bo-x2', b[2] + d8 * 0.3, 'x: 300', 3),
      pop('#bo-q', b[2] + d8 * 0.4)]
out['boom'] = scene('boom', f'<style>{ADD_CSS}</style><div id="bo-world-wrap" class="wwrap">{boom_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 4: set — 치이카와 세트 실사 → 만들어 먹어보자 → 국물 4 : 사케 1 ≈ 3% (대사 9~11) =====================
b = BT['set']; p = 'se'
BX = [(150 + k * 160, '#D9A441', '국물') for k in range(4)] + [(150 + 4 * 160, '#FFF1C2', '사케')]
ratio = ''.join(f'<g id="se-b{k}" opacity="0"><rect x="{x}" y="560" width="148" height="190" rx="18" fill="{c}" stroke="{INK}" stroke-width="6"/>'
                f'<text x="{x + 74}" y="655" text-anchor="middle" dominant-baseline="central" font-family="Pretendard" font-weight="800" font-size="40" fill="{NAVY}">{t}</text></g>'
                for k, (x, c, t) in enumerate(BX))
SH = [(220, 520, 0.9), (860, 500, 1.0), (540, 430, 0.8)]
set_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 11, 950)}
  {ratio}
  {''.join(heart(f'se-h{k}', x, y, s) for k, (x, y, s) in enumerate(SH))}
</svg>'''
html = (photo('se-p', 'chiikawa.jpg', 540, 390, 660, 495, '©nagano · 다마노히카리', rot=2)
        + chip_at('se-c0', '치이카와 × 다마노히카리', 540, 830, 'font-size:38px; border-color:#DB2777; color:#DB2777;')
        + boom('se-r', '4 : 1', 540, 470, 110, YEL)
        + boom('se-pct', '도수 약 3%', 540, 850, 96, '#FDBA74'))
d11 = dur('set', 2)
js = [BLUR_IN.format('se'),
      card_in('#se-p', 0.1, 'y: 120', 2), kenburns('#se-p', 0.1, b[2]),
      pop('#se-c0', b[0] + 0.6),
      # 10 만들어 먹어보자: 하트
      *[f'tl.fromTo("#se-h{k}", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)", svgOrigin: "{x} {y}" }}, {round(b[1] + 0.2 + k * 0.15, 2)});' for k, (x, y, s) in enumerate(SH)],
      out_(['#se-p', '#se-c0'] + [f'#se-h{k}' for k in range(len(SH))], b[2] - 0.12, 0.12),
      # 11 국물 넷 + 사케 하나 → 약 3%
      *[f'tl.fromTo("#se-b{k}", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {round(b[2] + 0.15 + k * 0.16, 2)});' for k in range(4)],
      f'tl.fromTo("#se-b4", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {round(b[2] + d11 * 0.3, 2)});',
      pop('#se-r', b[2] + d11 * 0.35), pop('#se-pct', b[2] + d11 * 0.62, -3)]
out['set'] = scene('set', f'<style>{ADD_CSS}</style><div id="se-world-wrap" class="wwrap">{set_world}{html}</div>', '\n    '.join(js))

# ===================== 세계 5: end — 앱 홍보(째리) → 좋아요·팔로우(주린이) (대사 12~13) =====================
b = BT['end']; D = SCN['end']; p = 'en'
end_world = f'''<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}
  {bar_bg(p, 3)}
  <g id="en-duo">{K.ochoko(p, 'en-oc', 420, 900, 1.5)}{bowl(p, 'en-bowl', 700, 900, 0.9)}{K.steam('en-st', 700, 770, 3, 110)}</g>
</svg>'''
HEART = '<svg width="44" height="40" viewBox="-42 -38 84 64"><path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#fff"/></svg>'
PILL = "opacity:0; display:inline-flex; align-items:center; gap:14px; border:5px solid " + INK + "; border-radius:999px; padding:12px 34px; font-family:'Wanted Sans'; font-weight:800; font-size:50px;"
html = (f'''<div style="position:absolute; left:240px; top:470px; width:600px; display:flex; justify-content:center;">
      <div id="en-app" style="{PILL} background:{TOMATO}; color:#fff;">술째리고 앱</div></div>'''
        + chip_at('en-price', '사케 가격 바로 확인', 540, 580, 'font-size:34px;')
        + f'''<div style="position:absolute; left:90px; top:470px; width:900px; display:flex; justify-content:center; gap:26px;">
      <div id="en-like" style="{PILL} background:#E5484D; color:#fff;">{HEART}좋아요</div>
      <div id="en-follow" style="{PILL} background:#fff; color:{INK};">+ 팔로우</div></div>''')
d13 = dur('end', 1)
js = [BLUR_IN.format('en'),
      *steam_js('en-st', 0.3, rounds=4, gap=1.0),
      pop('#en-app', b[0] + 0.2),
      f'tl.to("#en-app", {{ scale: 0.92, duration: 0.1, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {b[0] + 1.5});',
      pop('#en-price', b[0] + 0.6),
      out_(['#en-app', '#en-price'], b[1] - 0.1, 0.15),
      pop('#en-like', round(b[1] + d13 * 0.3, 2), -3), pop('#en-follow', round(b[1] + d13 * 0.45, 2), 3),
      f'tl.to("#en-like", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d13 * 0.3 + 0.6, 2)});',
      f'tl.to("#en-follow", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d13 * 0.45 + 0.6, 2)});']
out['end'] = scene('end', f'<div id="en-world-wrap" class="wwrap">{end_world}{html}</div>', '\n    '.join(js))


for w, h in out.items():
    (comp / f'{w}.html').write_text(h, encoding='utf-8')

# ---------- 고정 틀: 뒤판 + 앞판(배지·제목·째리·주린이·말풍선·자막) ----------
S0 = STARTS['hook']
CHAPTERS = [(S0, '다시와리가 뭐야?'), (STARTS['yatai'], '원래는 포장마차 술'), (STARTS['boom'], '요즘 일본에서 난리'),
            (STARTS['set'], '집에서 만들어 보자'), (STARTS['end'], '사케 가격은?'), (STARTS['end'] + BT['end'][1], '도움 됐다면?')]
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
# 주린이 반응: 그게 맛있어?에 갸웃, 만들어 먹어보자에 왕관
T_Q = STARTS['hook'] + BT['hook'][2]
T_GO = STARTS['set'] + BT['set'][1]
spk_js += [f'tl.to("#jr", {{ rotation: -10, duration: 0.2, yoyo: true, repeat: 1, transformOrigin: "50% 100%" }}, {T_Q + 0.3:.2f});',
           f'tl.fromTo("#jr-crown", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "bounce.out" }}, {T_GO + 0.3:.2f});',
           f'tl.to("#jr-crown", {{ opacity: 0, duration: 0.2 }}, {STARTS['end']:.2f});']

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
bh, by, bb, bs, be = BT['hook'], BT['yatai'], BT['boom'], BT['set'], BT['end']
SFX = [('whisky/stamp', S['thumb'] + 0.02),
       ('whisky/swish', S['hook']), ('sake/steam', S['hook'] + 0.4), ('pop', S['hook'] + bh[0] + 0.3), ('sake/ding', S['hook'] + bh[0] + 0.6),
       ('whisky/pour', S['hook'] + bh[1] + 0.3), ('click-soft', S['hook'] + bh[1] + dur('hook', 1) * 0.45), ('pop', S['hook'] + bh[2] + 0.3),
       ('whisky/swish', S['yatai']), ('click-soft', S['yatai'] + by[0] + 0.5),
       ('whisky/swish', S['yatai'] + by[1]), ('click-soft', S['yatai'] + by[1] + dur('yatai', 1) * 0.3), ('whisky/pour', S['yatai'] + by[1] + dur('yatai', 1) * 0.68),
       ('sake/ding', S['yatai'] + by[2] + 0.6),
       ('whisky/swish', S['boom']), ('click-soft', S['boom'] + bb[0] + 1.2),
       ('whisky/swish', S['boom'] + bb[1]), ('pop', S['boom'] + bb[1] + 0.3), ('click-soft', S['boom'] + bb[1] + dur('boom', 1) * 0.3), ('impact-bass-1', S['boom'] + bb[1] + dur('boom', 1) * 0.6),
       ('whisky/swish', S['boom'] + bb[2]), ('whisky/swish', S['boom'] + bb[2] + dur('boom', 2) * 0.5), ('click-soft', S['boom'] + bb[2] + dur('boom', 2) * 0.6),
       ('whisky/swish', S['set']), ('click-soft', S['set'] + bs[0] + 0.6), ('sake/ding', S['set'] + bs[1] + 0.2),
       ('whisky/tap', S['set'] + bs[2] + 0.15), ('whisky/tap', S['set'] + bs[2] + 0.31), ('whisky/tap', S['set'] + bs[2] + 0.47), ('whisky/tap', S['set'] + bs[2] + 0.63),
       ('pop', S['set'] + bs[2] + dur('set', 2) * 0.35), ('whisky/shine', S['set'] + bs[2] + dur('set', 2) * 0.62),
       ('whisky/swish', S['end']), ('pop', S['end'] + be[0] + 0.2), ('whisky/tap', S['end'] + be[0] + 1.5)]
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
