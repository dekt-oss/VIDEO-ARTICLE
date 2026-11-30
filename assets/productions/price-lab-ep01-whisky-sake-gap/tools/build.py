"""술째리고 가격연구소 EP.01 — 사케보다 위스키의 한일 가격 차이가 큰 이유. HyperFrames 장면 생성기.   python tools/build.py

디자인: 술째리고 '째리의 술 수업' 틀(남색 무대 + 주황 시리즈 띠 + 장 제목 + 카운터 뒤 째리 말풍선 자막 + 나무 카운터) —
주욘다이 편(assets/productions/sake-meika-ep01-juyondai/tools/build.py)의 시간표·자막·소리 규칙을 그대로 잇는다.
제품 사진은 쓰지 않는다(지시서 v2.0 §4): 병은 일반 실루엣, 숫자는 아래 MODEL 이 계산한 값만 화면에 낸다.
시계는 내레이션: tools/tts.py 가 잰 문장 길이·단어 시각(assets/vo/vo.json).
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from script import SEGS

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
comp.mkdir(exist_ok=True)

# ---------- 계산 팩트시트(지시서 v2.0 §2) — 화면 숫자는 전부 여기서 나온다 ----------
PRE, YEN = 50000, 8.36   # 동일 세전가, 100엔=836원(예시 환율)


def kr(rate, edu):
    tax = PRE * rate
    e = tax * edu
    vat = (PRE + tax + e) * 0.10
    return {'base': PRE, 'tax': tax, 'edu': e, 'vat': vat, 'total': PRE + tax + e + vat}


def jp(yen):
    tax = yen * YEN
    vat = (PRE + tax) * 0.10
    return {'base': PRE, 'tax': tax, 'edu': 0, 'vat': vat, 'total': PRE + tax + vat}


M = {'ks': kr(0.30, 0.10), 'js': jp(72), 'kw': kr(0.72, 0.30), 'jw': jp(280)}
GAP_S, GAP_W = M['ks']['total'] - M['js']['total'], M['kw']['total'] - M['jw']['total']
for key, want in [('ks', 73150), ('js', 55662.11), ('kw', 106480), ('jw', 57574.88)]:   # 지시서 §2 표와 같아야 한다
    assert abs(M[key]['total'] - want) < 0.01, (key, M[key]['total'])
assert abs(GAP_S - 17487.89) < 0.01 and abs(GAP_W - 48905.12) < 0.01 and round(GAP_W / GAP_S, 4) == 2.7965
assert round(M['ks']['tax'] + M['ks']['edu']) == 16500 and round(M['kw']['tax'] + M['kw']['edu']) == 46800  # 33% · 93.6%


def won(x):
    return f'{round(x):,}'


# ---------- 색(째리의 술 수업과 같은 값) ----------
NAVY, INK, CREAM, TOMATO, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A'
AMBER, WOOD_D, GOLD_T = '#F0A93B', '#8A4A26', '#E9C46A'
L_BASE, L_TAX, L_EDU, L_VAT = '#AEB8CC', TOMATO, AMBER, '#6FA8DC'   # 세전가 · 주세 · 교육세 · 부가세/소비세

VO = json.loads((root / 'assets/vo/vo.json').read_text(encoding='utf-8'))
assert len(VO) == len(SEGS), 'vo.json 이 대본과 다릅니다 — python tools/tts.py 다시'

# ---------- 시간표(주욘다이 편과 같은 규칙) ----------
FPS = 30
GAP = 0.27
GAP_AFTER = {15: 0.6}   # 마지막 문장 전 여운
LEAD = {'s01': 0.25}
LOGO = 3.0              # 마지막 로고가 혼자 보이는 시간(닫는 줄 2초 이상)
TAIL = {'s04': 0.9, 's06': LOGO + 0.3}   # s04: 2.8배를 읽을 숨
CAP_EARLY = 0.08
BGM_END = 77.0   # 배경음은 앞 77초만 쓴다 — 같은 곡을 79초 쓴 주욘다이는 유튜브를 통과, 87초 쓴 첫 판은 길이 한도 소유권 주장으로 전 세계 차단(2026-11-30)

ORDER = []
for sid, _ in SEGS:
    if sid not in ORDER:
        ORDER.append(sid)
SEG = [None] * len(SEGS)
SCENE = {}
t = 0.0
for sid in ORDER:
    s0 = t
    t += LEAD.get(sid, 0.15)
    ks = [k for k, (s, _) in enumerate(SEGS) if s == sid]
    for j, k in enumerate(ks):
        v = VO[k]
        dur = round(v['end'] - v['head'], 3)
        SEG[k] = {'k': k, 'sid': sid, 'g0': round(t, 3), 'dur': dur, 'head': v['head']}
        t += dur + (GAP_AFTER.get(k, GAP) if j < len(ks) - 1 else 0)
    t += TAIL.get(sid, 0.1)
    t = round(round(t * FPS) / FPS, 4)
    SCENE[sid] = (round(s0, 4), round(t - s0, 4))
TOTAL = round(t, 4)


def lag(k):
    return max(0.0, VO[k]['head'] + 0.05 - VO[k]['words'][0]['t'])


def C(k, i):
    return round(SEG[k]['g0'] + VO[k]['chunk_t'][i] + lag(k) - SEG[k]['head'], 3)


def W(k, word, nth=0):
    hits = [w for w in VO[k]['words'] if word in w['text']]
    assert len(hits) > nth, (k, word, [w['text'] for w in VO[k]['words']])
    return round(SEG[k]['g0'] + hits[nth]['t'] + lag(k) - SEG[k]['head'], 3)


CAPS = []
for k, (sid, chunks) in enumerate(SEGS):
    for i, text in enumerate(chunks):
        CAPS.append([sid, text, round(C(k, i) - CAP_EARLY, 3), None, k])
for a, b in zip(CAPS, CAPS[1:]):
    a[3] = b[2] if a[0] == b[0] else round(SCENE[a[0]][0] + SCENE[a[0]][1] - 0.02, 3)
CAPS[-1][3] = round(TOTAL - LOGO - 0.05, 3)

# ---------- 공통 CSS ----------
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }"""

CSS = f"""
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {NAVY}; }}
    .stage {{ position: absolute; inset: 0; }}
    .capbox {{ position: absolute; left: 296px; width: 720px; top: 1052px; height: 176px; }}
    .captext {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-weight: 800; font-size: 42px; line-height: 1.42; letter-spacing: -0.02em; color: {NAVY}; opacity: 0; }}
    .chip {{ position: absolute; display: inline-block; font-weight: 800; font-size: 36px; padding: 8px 22px; border-radius: 16px; border: 3px solid {INK}; white-space: nowrap; letter-spacing: -0.02em; opacity: 0; }}
    .c-yel {{ background: {YEL}; color: {NAVY}; }}
    .c-cream {{ background: {CREAM}; color: {NAVY}; }}
    .c-tom {{ background: {TOMATO}; color: #fff; }}
    .c-navy {{ background: {NAVY}; color: {CREAM}; border-color: {CREAM}; }}
    .card {{ position: absolute; background: {CREAM}; border: 4px solid {INK}; border-radius: 24px; box-shadow: 0 10px 0 rgba(0,0,0,0.25); }}
    .note {{ position: absolute; font-weight: 600; font-size: 24px; color: #C3CCDD; white-space: nowrap; }}
    .lbl {{ position: absolute; font-weight: 800; font-size: 30px; color: {CREAM}; text-align: center; white-space: nowrap; }}
    .big {{ font-family: 'Wanted Sans'; font-weight: 800; letter-spacing: -0.03em; }}
    .seg {{ position: absolute; left: 0; width: 100%; border-top: 2px solid rgba(14,21,37,0.55); }}
    .bar {{ position: absolute; }}
    .tot {{ position: absolute; width: 200px; margin-left: -25px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 30px; color: {CREAM}; white-space: nowrap; opacity: 0; }}
    .base-t {{ position: absolute; left: 0; right: 0; text-align: center; font-weight: 700; font-size: 26px; color: {NAVY}; }}
"""

KW = [('2.8배', TOMATO)]


def color_kw(text):
    for w, c in KW:
        text = text.replace(w, f'<b style="color:{c}">{w}</b>')
    return text.replace('\n', '<br>')


# ---------- 부품 ----------
INIT, SFX = [], []


def chip(cid, html, x, y, cls='c-yel', size=None, center=False):
    st = f'left:{x}px;top:{y}px' + (f';font-size:{size}px' if size else '')
    if center:
        INIT.append(f'tl.set("#{cid}", {{ xPercent: -50 }}, 0);')
    return f'<div id="{cid}" class="chip {cls}" style="{st}">{html}</div>'


def pop(sel, t, rot=0):
    return (f'tl.fromTo("{sel}", {{ scale: 0.6, opacity: 0, rotation: {rot - 5} }}, '
            f'{{ scale: 1, opacity: 1, rotation: {rot}, duration: 0.34, ease: "back.out(1.8)" }}, {t:.3f});')


def fade_in(sel, t, dy=40, dur=0.45):
    return f'tl.fromTo("{sel}", {{ y: {dy}, opacity: 0 }}, {{ y: 0, opacity: 1, duration: {dur}, ease: "expo.out" }}, {t:.3f});'


def slide_in(sel, t, dx=-120, dur=0.5):
    return f'tl.fromTo("{sel}", {{ x: {dx}, opacity: 0 }}, {{ x: 0, opacity: 1, duration: {dur}, ease: "expo.out" }}, {t:.3f});'


def out(sel, t, dur=0.25):
    tgt = json.dumps(sel) if isinstance(sel, (list, tuple)) else f'"{sel}"'
    return f'tl.to({tgt}, {{ opacity: 0, duration: {dur}, ease: "power2.in" }}, {t:.3f});'


def show(sel, t):
    tgt = json.dumps(sel) if isinstance(sel, (list, tuple)) else f'"{sel}"'
    return f'tl.set({tgt}, {{ opacity: 1 }}, {t:.3f});'


def pulse(sel, t, s=1.08):
    return f'tl.to("{sel}", {{ scale: {s}, duration: 0.22, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "50% 50%" }}, {t:.3f});'


def grow(sel, t, dur=0.45):
    """막대가 바닥에서 자란다(scaleY, 아래 기준)."""
    return f'tl.fromTo("{sel}", {{ scaleY: 0, opacity: 1 }}, {{ scaleY: 1, opacity: 1, duration: {dur}, ease: "power3.out", transformOrigin: "50% 100%" }}, {t:.3f});'


def scale_x(sel, t, dur=0.6):
    return f'tl.fromTo("{sel}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {dur}, ease: "power3.out", transformOrigin: "0% 50%" }}, {t:.3f});'


def sake_bottle(bid, x, y, w, h, extra=''):
    """일반 사케병(720mL 4합병) 실루엣 — 상표 없음."""
    return f'''<svg id="{bid}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{extra}" viewBox="0 0 100 230">
    <rect x="40" y="2" width="20" height="14" rx="3" fill="{TOMATO}" stroke="{INK}" stroke-width="3"/>
    <path d="M42 16 L42 58 C42 74 18 80 18 100 L18 218 C18 224 22 228 28 228 L72 228 C78 228 82 224 82 218 L82 100 C82 80 58 74 58 58 L58 16 Z" fill="#3F7A5C" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
    <rect x="24" y="122" width="52" height="70" rx="4" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>
    <text x="50" y="164" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="19" fill="{NAVY}">사케</text>
    <path d="M26 104 L26 200" stroke="rgba(255,255,255,0.35)" stroke-width="5" stroke-linecap="round"/>
  </svg>'''


def whisky_bottle(bid, x, y, w, h, extra=''):
    """일반 위스키병 실루엣 — 상표 없음."""
    return f'''<svg id="{bid}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{extra}" viewBox="0 0 130 200">
    <rect x="50" y="2" width="30" height="18" rx="4" fill="#6B4423" stroke="{INK}" stroke-width="3"/>
    <path d="M54 20 L54 44 C54 52 14 54 14 70 L14 186 C14 192 18 196 24 196 L106 196 C112 196 116 192 116 186 L116 70 C116 54 76 52 76 44 L76 20 Z" fill="#B8692A" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
    <path d="M18 92 L112 92 L112 186 C112 190 110 192 106 192 L24 192 C20 192 18 190 18 186 Z" fill="#8E4A18" opacity="0.55"/>
    <rect x="28" y="104" width="74" height="58" rx="4" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>
    <text x="65" y="140" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="19" fill="{NAVY}">위스키</text>
    <path d="M24 76 L24 180" stroke="rgba(255,255,255,0.3)" stroke-width="5" stroke-linecap="round"/>
  </svg>'''


# ---------- 막대 그래프(4개 막대 = 같은 영점·같은 원화 축) ----------
BASE_Y = 950
K = 366 / M['kw']['total']   # px/원 — 가장 큰 막대(한국 위스키)가 366px
BAR_W = 130
BAR_X = {'ks': 84, 'js': 234, 'kw': 534, 'jw': 684}
BAR_NAME = {'ks': '한국 사케', 'js': '일본 사케', 'kw': '한국 위스키', 'jw': '일본 위스키'}


def top_y(key):
    return round(BASE_Y - M[key]['total'] * K, 1)


def bar(key, pre):
    """세전가·주세·교육세·부가세를 아래부터 쌓는다. 각 층은 따로 자란다(id: {pre}-{key}-층)."""
    x, m = BAR_X[key], M[key]
    y, html = BASE_Y, ''
    for layer, color in [('base', L_BASE), ('tax', L_TAX), ('edu', L_EDU), ('vat', L_VAT)]:
        h = round(m[layer] * K, 1)
        if h <= 0:
            continue
        y -= h
        inner = ''
        if layer == 'base':
            inner = f'<div class="base-t" style="top:{h / 2 - 28:.0f}px">세전가<br>50,000</div>'
        html += (f'<div id="{pre}-{key}-{layer}" class="bar" data-layout-allow-overlap style="left:{x}px;top:{y:.1f}px;width:{BAR_W}px;height:{max(h, 2):.1f}px;'
                 f'background:{color};opacity:0;{"border:3px solid " + INK + ";border-bottom:none" if layer == "base" else ""}">{inner}</div>')
    html += f'<div id="{pre}-{key}-tot" class="tot" style="left:{x - 10}px;top:{top_y(key) - 42}px"><span id="{pre}-{key}-n">{won(m["total"])}</span>원</div>'
    return html


def bar_names(pre):
    return ''.join(f'<div id="{pre}-nm-{k}" class="lbl" style="left:{BAR_X[k] - 20}px;width:{BAR_W + 40}px;top:{BASE_Y + 8}px;font-size:27px;font-weight:700">{BAR_NAME[k]}</div>' for k in BAR_X)


def axis(pre):
    return f'<div id="{pre}-axis" style="position:absolute;left:40px;width:780px;top:{BASE_Y}px;height:4px;background:{CREAM};border-radius:2px"></div>'


def gap_bracket(pre, kk, jk, label_html):
    """한국 막대 꼭대기 높이 ↔ 일본 막대 꼭대기 사이 차이를 일본 막대 오른쪽 괄호로."""
    y1, y2 = top_y(kk), top_y(jk)
    x = BAR_X[jk] + BAR_W + 8
    line = (f'<svg id="{pre}-gl-{jk}" style="position:absolute;left:{BAR_X[kk]}px;top:{y1 - 2}px;width:{x + 30 - BAR_X[kk]}px;height:{y2 - y1 + 4}px;opacity:0" data-layout-allow-overlap>'
            f'<path d="M0 2 L{x + 18 - BAR_X[kk]} 2" stroke="{YEL}" stroke-width="3" stroke-dasharray="8 7"/>'
            f'<path d="M{x + 4 - BAR_X[kk]} 2 L{x + 18 - BAR_X[kk]} 2 L{x + 18 - BAR_X[kk]} {y2 - y1 + 2} L{x + 4 - BAR_X[kk]} {y2 - y1 + 2}" fill="none" stroke="{YEL}" stroke-width="5" stroke-linejoin="round"/></svg>')
    lab = f'<div id="{pre}-gt-{jk}" style="position:absolute;left:{x + 30}px;top:{(y1 + y2) / 2 - 40:.0f}px;font-weight:800;font-size:28px;line-height:1.25;color:{YEL};white-space:nowrap;opacity:0">{label_html}</div>'
    return line + lab


def layers_in(pre, key, t, step=0.16):
    js = []
    for i, layer in enumerate(['tax', 'edu', 'vat']):
        if M[key][layer] > 0:
            js.append(grow(f'#{pre}-{key}-{layer}', t + i * step, 0.3))
    js.append(fade_in(f'#{pre}-{key}-tot', t + 0.25, 14, 0.3))
    return js


# ---------- 장면 틀 ----------
def scene_html(sid, body, js):
    S0, D = SCENE[sid]
    caps = [c for c in CAPS if c[0] == sid]
    cap_html = ''.join(f'<div id="{sid}-cap{i}" class="captext"><span>{color_kw(c[1])}</span></div>' for i, c in enumerate(caps))
    cjs = []
    for i, c in enumerate(caps):
        a, b = round(c[2] - S0, 3), round(c[3] - S0, 3)
        e = f'#{sid}-cap{i}'
        if sid == 's01' and i == 0:
            cjs.append(f'tl.set("{e}", {{ opacity: 1 }}, 0);')   # 첫 프레임에 자막이 이미 있다(썸네일)
        else:
            cjs.append(f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.18, ease: "power4.out" }}, {max(0, a):.3f});')
        cjs.append(f'tl.to("{e}", {{ opacity: 0, filter: "blur(6px)", duration: 0.12, ease: "power2.in" }}, {max(0, b - 0.12):.3f});')
    stage_in = '' if sid == 's01' else f'tl.fromTo("#{sid}-stage", {{ opacity: 0, filter: "blur(10px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, 0);'
    stage_out = '' if sid == ORDER[-1] else f'tl.to("#{sid}-stage", {{ opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in" }}, {D - 0.16:.3f});'
    all_js = '\n    '.join(INIT + [stage_in] + js + cjs + [stage_out, f'tl.set({{}}, {{}}, {D});'])
    INIT.clear()
    return f"""<template>
  <style>{CSS}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <div id="{sid}-stage" class="stage">{body}
    </div>
    <div class="capbox">{cap_html}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {all_js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def L(sid):
    S0 = SCENE[sid][0]
    return lambda g: round(g - S0, 3)


def sfx(name, g, vol=None):
    SFX.append((name, g, vol))


out_html = {}

# ===================== s01 훅 — 사케보다 위스키? (첫 프레임 = 썸네일) =====================
sid, l = 's01', L('s01')
HOOK_S = 230 * GAP_S / GAP_W   # 훅의 두 막대도 차액 비율(2.8배) 그대로
body = f'''{chip('s01-g', '한일 가격 차이 약 <span style="color:' + YEL + '">2.8배</span>', 540, 448, 'c-tom', 46, True)}
  <div id="s01-gn" class="note" style="left:0;width:1080px;text-align:center;top:530px;font-size:28px">동일 세전가 5만 원 가상 모형 · 가격 차이(차액) 비교</div>
  {sake_bottle('s01-sb', 90, 582, 160, 368)}
  {whisky_bottle('s01-wb', 790, 612, 220, 338)}
  <div id="s01-mS" style="position:absolute;left:290px;top:{950 - HOOK_S:.0f}px;width:64px;height:{HOOK_S:.0f}px;background:{YEL};border:3px solid {INK};border-radius:6px;opacity:0"></div>
  <div id="s01-mW" style="position:absolute;left:700px;top:{950 - 230}px;width:64px;height:230px;background:{YEL};border:3px solid {INK};border-radius:6px;opacity:0"></div>
  <div id="s01-mSl" class="lbl" style="left:242px;width:160px;top:{950 - HOOK_S - 50:.0f}px;font-size:28px;opacity:0">한일 차이</div>
  <div id="s01-mWl" class="lbl" style="left:652px;width:160px;top:{950 - 280}px;font-size:28px;opacity:0">한일 차이</div>
  <div id="s01-ax" style="position:absolute;left:60px;width:960px;top:950px;height:4px;background:{CREAM};border-radius:2px"></div>
  <div id="s01-q" class="big" style="position:absolute;left:0;width:1080px;top:640px;text-align:center;font-size:170px;color:{YEL};opacity:0;text-shadow:0 8px 0 rgba(0,0,0,0.35)">?</div>'''
js = [show(['#s01-g', '#s01-gn'], 0),
      pulse('#s01-sb', l(W(0, '사케보다')), 1.06),
      grow('#s01-mS', l(W(0, '사케보다')) + 0.1, 0.4), fade_in('#s01-mSl', l(W(0, '사케보다')) + 0.2, 10, 0.3),
      pulse('#s01-wb', l(W(0, '위스키의')), 1.06),
      grow('#s01-mW', l(W(0, '크게')), 0.55), fade_in('#s01-mWl', l(W(0, '크게')) + 0.3, 10, 0.3),
      pop('#s01-q', l(W(1, '왜')), -4)]
sfx('pop', W(0, '사케보다')); sfx('pop', W(0, '위스키의')); sfx('whoosh-short', W(0, '크게')); sfx('pop', W(1, '왜'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s02 한국 — 가격에 비례(종가세): 30% → 33%, 72% → 93.6% =====================
sid, l = 's02', L('s02')
TRACK = 400   # 세전 가격 100% = 400px (두 카드 같은 축)


def kr_card(p, x, name, kind, rate, edu_txt, edu_pct, tot):
    return f'''<div id="{p}" class="card" style="left:{x}px;top:520px;width:470px;height:440px;opacity:0">
    <div class="big" style="position:absolute;left:30px;top:20px;font-size:58px;color:{NAVY}">{name}</div>
    <div style="position:absolute;left:{30 + len(name) * 58}px;top:44px;font-weight:700;font-size:30px;color:#6B7583">· {kind}</div>
    <div id="{p}-r1" style="position:absolute;left:30px;top:104px;width:410px;opacity:0"><span style="font-weight:700;font-size:30px;color:#4B5568">주세</span>
      <span class="big" style="position:absolute;right:0;top:-12px;font-size:60px;color:{TOMATO}">{rate}%</span></div>
    <div id="{p}-r2" style="position:absolute;left:30px;top:182px;width:410px;opacity:0"><span style="font-weight:700;font-size:26px;color:#4B5568">교육세 <span style="font-size:24px">({edu_txt})</span></span>
      <span class="big" style="position:absolute;right:0;top:-8px;font-size:44px;color:#B45309">+{edu_pct:g}%</span></div>
    <div id="{p}-r3" style="position:absolute;left:30px;top:250px;width:410px;border-top:3px solid {INK};padding-top:8px;opacity:0"><span style="font-weight:800;font-size:26px;color:{NAVY}">세전 가격 대비</span>
      <span class="big" style="position:absolute;right:0;top:-4px;font-size:72px;color:{NAVY}"><span id="{p}-tn">{tot}</span>%</span></div>
    <div style="position:absolute;left:30px;top:362px;width:{TRACK}px;height:44px;border-radius:8px;background:#E5E7EB;border:3px solid {INK};overflow:hidden">
      <div id="{p}-f1" style="position:absolute;left:0;top:0;height:100%;width:{TRACK * rate / 100:.1f}px;background:{L_TAX}"></div>
      <div id="{p}-f2" style="position:absolute;left:{TRACK * rate / 100:.1f}px;top:0;height:100%;width:{TRACK * edu_pct / 100:.1f}px;background:{L_EDU}"></div>
    </div>
    <div style="position:absolute;left:30px;top:408px;width:{TRACK}px;text-align:right;font-weight:600;font-size:24px;color:#6B7583">막대 끝 = 세전 가격 100%</div>
  </div>'''


body = f'''{chip('s02-h', '가격에 비례하는 세금 · 종가세', 540, 446, 'c-cream', 34, True)}
  {kr_card('s02-S', 50, '사케', '발효주', 30, '주세 × 10%', 3, '33')}
  {kr_card('s02-W', 560, '위스키', '증류주', 72, '주세 × 30%', 21.6, '93.6')}'''
js = [pop('#s02-h', l(W(2, '세금이'))),
      fade_in('#s02-S', l(W(3, '사케는')), 30), fade_in('#s02-W', l(W(3, '위스키는')) - 0.2, 30),
      f'tl.set(["#s02-S-f1", "#s02-S-f2", "#s02-W-f1", "#s02-W-f2"], {{ scaleX: 0 }}, 0);',
      pop('#s02-S-r1', l(W(3, '30퍼센트'))), scale_x('#s02-S-f1', l(W(3, '30퍼센트'))),
      pop('#s02-W-r1', l(W(3, '72퍼센트'))), scale_x('#s02-W-f1', l(W(3, '72퍼센트'))),
      fade_in('#s02-S-r2', l(W(4, '교육세까지')), 16), fade_in('#s02-W-r2', l(W(4, '교육세까지')) + 0.1, 16),
      scale_x('#s02-S-f2', l(W(4, '교육세까지')) + 0.1, 0.4), scale_x('#s02-W-f2', l(W(4, '교육세까지')) + 0.2, 0.4),
      fade_in('#s02-S-r3', l(W(4, '33퍼센트와')), 16), pulse('#s02-S-r3', l(W(4, '33퍼센트와')) + 0.4, 1.05),
      fade_in('#s02-W-r3', l(W(4, '93.6')), 16), pulse('#s02-W-r3', l(W(4, '93.6')) + 0.4, 1.05)]
sfx('click-soft', W(2, '세금이')); sfx('pop', W(3, '30퍼센트')); sfx('pop', W(3, '72퍼센트'))
sfx('click-soft', W(4, '교육세까지')); sfx('pop', W(4, '33퍼센트와')); sfx('pop', W(4, '93.6'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s03 일본 — 용량·도수(종량세): 720mL 72엔, 700mL 40도 280엔 =====================
sid, l = 's03', L('s03')
body = f'''{chip('s03-x', '가격 기준 <span style="color:' + TOMATO + '">✕</span>', 540, 446, 'c-cream', 34, True)}
  {chip('s03-h', '용량·도수로 매기는 세금 · 종량세', 540, 446, 'c-cream', 34, True)}
  {sake_bottle('s03-sb', 70, 559, 170, 391, 'opacity:0')}
  <div id="s03-sT" style="position:absolute;left:262px;top:600px;opacity:0">
    <div style="font-weight:700;font-size:30px;color:{CREAM}">일반 청주</div>
    <div class="big" style="font-size:64px;color:{CREAM};line-height:1.1">720mL</div></div>
  {chip('s03-s1', '주세 72엔', 262, 760, 'c-yel', 44)}
  <div id="s03-s2" class="note" style="left:270px;top:838px;font-size:28px;opacity:0">약 602원</div>
  {whisky_bottle('s03-wb', 560, 641, 200, 309, 'opacity:0')}
  <div id="s03-wT" style="position:absolute;left:776px;top:600px;opacity:0">
    <div style="font-weight:700;font-size:30px;color:{CREAM}">위스키</div>
    <div class="big" style="font-size:56px;color:{CREAM};line-height:1.1">700mL</div>
    <div class="big" style="font-size:56px;color:{CREAM};line-height:1.1">40도</div></div>
  {chip('s03-w1', '주세 280엔', 776, 790, 'c-yel', 40)}
  <div id="s03-w2" class="note" style="left:784px;top:864px;font-size:28px;opacity:0">약 2,341원</div>
  <div id="s03-ax" style="position:absolute;left:60px;width:960px;top:950px;height:4px;background:{CREAM};border-radius:2px"></div>
  <div id="s03-nt" class="note" style="left:0;width:1080px;text-align:center;top:962px;font-size:28px;opacity:0">예시 환율 100엔=836원 · 술값이 달라도 주세는 같다</div>'''
assert won(M['js']['tax']) == '602' and won(M['jw']['tax']) == '2,341'
js = [pop('#s03-x', l(W(5, '가격'))), out('#s03-x', l(W(5, '용량과')) - 0.15, 0.15), pop('#s03-h', l(W(5, '용량과'))),
      fade_in('#s03-sb', l(W(6, '720밀리리터')), 30), fade_in('#s03-sT', l(W(6, '720밀리리터')) + 0.1, 20),
      pop('#s03-s1', l(W(6, '72엔'))), show('#s03-s2', l(W(6, '72엔')) + 0.3),
      fade_in('#s03-wb', l(W(6, '700밀리리터')), 30), fade_in('#s03-wT', l(W(6, '700밀리리터')) + 0.1, 20),
      pop('#s03-w1', l(W(6, '280엔'))), show('#s03-w2', l(W(6, '280엔')) + 0.3), show('#s03-nt', l(W(6, '700밀리리터')) + 0.3)]
sfx('click-soft', W(5, '가격')); sfx('pop', W(5, '용량과')); sfx('whoosh-short', W(6, '720밀리리터')); sfx('pop', W(6, '72엔'))
sfx('whoosh-short', W(6, '700밀리리터')); sfx('pop', W(6, '280엔'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s04 같은 세전가 5만 원 — 4개 막대 같은 축 =====================
sid, l = 's04', L('s04')
LEG = ''.join(f'<span style="display:inline-block;width:22px;height:22px;background:{c};border:2px solid {INK};vertical-align:-3px;margin:0 6px 0 14px"></span>{n}'
              for n, c in [('세전가', L_BASE), ('주세', L_TAX), ('교육세', L_EDU), ('부가세·소비세', L_VAT)])
body = f'''<div id="s04-n1" class="note" style="left:0;width:1080px;text-align:center;top:440px;font-size:28px;color:{CREAM};opacity:0">세금 비교 모형 · 실제 판매가 아님 · 관세 0%</div>
  <div id="s04-n2" class="note" style="left:0;width:1080px;text-align:center;top:474px;font-size:28px;opacity:0">동일 세전가 5만원 · 유통비 제외 · 예시 환율 100엔=836원</div>
  <div id="s04-lg" class="note" style="left:0;width:1080px;text-align:center;top:508px;font-size:26px;color:{CREAM};opacity:0">{LEG}</div>
  {axis('s04')}{bar_names('s04')}
  {''.join(bar(k, 's04') for k in BAR_X)}
  {gap_bracket('s04', 'ks', 'js', '차이<br>' + won(GAP_S) + '원')}
  {gap_bracket('s04', 'kw', 'jw', '차이<br>' + won(GAP_W) + '원')}
  {chip('s04-x', '차액 약 <span style="color:' + YEL + '">2.8배</span>', 84, 546, 'c-tom', 42)}
  <div id="s04-xn" class="note" style="left:88px;top:622px;font-size:26px;color:{CREAM};opacity:0">가격 차이끼리 비교 · 가격 자체 아님</div>'''
assert top_y('ks') - 42 > 624 + 30, '2.8배 설명과 한국 사케 총액이 겹친다'
assert top_y('kw') - 42 >= 508 + 32, '범례와 한국 위스키 총액이 겹친다'
t_base = l(W(7, '똑같이'))
js = [f'tl.set("#{sid}-{k}-base", {{ opacity: 0 }}, 0);' for k in BAR_X]
js += [grow(f'#s04-{k}-base', t_base + i * 0.08, 0.45) for i, k in enumerate(BAR_X)]
js += [show(['#s04-n1', '#s04-n2'], l(W(8, '관세와'))), fade_in('#s04-lg', l(W(8, '부가세까지')), 10, 0.3)]
js += layers_in('s04', 'ks', l(W(8, '한국'))) + layers_in('s04', 'js', l(W(8, '일본')))
js += [show(['#s04-gl-js', '#s04-gt-js'], l(W(9, '차이는'))), pulse('#s04-gt-js', l(W(9, '1만')), 1.1)]
js += layers_in('s04', 'kw', l(W(10, '한국'))) + layers_in('s04', 'jw', l(W(10, '일본')))
js += [show(['#s04-gl-jw', '#s04-gt-jw'], l(W(11, '차이는'))), pulse('#s04-gt-jw', l(W(11, '4만')), 1.1),
       pop('#s04-x', l(W(11, '2.8배')), -2), show('#s04-xn', l(W(11, '2.8배')) + 0.3),
       pulse('#s04-gt-js', l(W(11, '2.8배')) + 0.4, 1.12), pulse('#s04-gt-jw', l(W(11, '2.8배')) + 0.55, 1.12)]
sfx('whoosh-short', W(7, '똑같이')); sfx('click-soft', W(8, '관세와'))
sfx('pop', W(8, '한국')); sfx('pop', W(8, '일본')); sfx('click-soft', W(9, '차이는'))
sfx('pop', W(10, '한국')); sfx('pop', W(10, '일본')); sfx('click-soft', W(11, '차이는')); sfx('impact-bass-2', W(11, '2.8배'), 0.25)
out_html[sid] = scene_html(sid, body, js)

# ===================== s05 여행자 면세 — 한국 반입 단계의 세금(개념) =====================
sid, l = 's05', L('s05')
JW_H = round(M['jw']['total'] * K, 1)
JW_X, JW_TOP = 150, BASE_Y - JW_H
DASH_H = 150   # 개념 블록 — 크기는 금액이 아니다(숫자 표시 없음)
REQ = [('총 2L 이하', '면세'), ('총 미화 400달러 이하', '면세'), ('성인 · 자가사용', '요건을'), ('넘으면 세관 신고', '요건을')]
body = f'''<div id="s05-nt" class="note" style="left:0;width:1080px;text-align:center;top:446px;font-size:28px;color:{CREAM};opacity:0">개념 그림 · 한국 반입 단계의 세금만 해당</div>
  <div id="s05-ax" style="position:absolute;left:60px;width:400px;top:{BASE_Y}px;height:4px;background:{CREAM};border-radius:2px;opacity:0"></div>
  <div id="s05-jw" style="position:absolute;left:{JW_X}px;top:{JW_TOP}px;width:{BAR_W + 20}px;height:{JW_H}px;opacity:0">
    <div style="position:absolute;left:0;bottom:0;width:100%;height:{M['jw']['base'] * K:.1f}px;background:{L_BASE};border:3px solid {INK};border-bottom:none"></div>
    <div style="position:absolute;left:0;top:0;width:100%;height:{(M['jw']['tax'] + M['jw']['vat']) * K:.1f}px;background:{L_VAT}"></div>
    <div style="position:absolute;left:0;right:0;bottom:{M['jw']['base'] * K / 2 - 30:.0f}px;text-align:center;font-weight:800;font-size:27px;line-height:1.25;color:{NAVY}">일본 가격<br>{won(M['jw']['total'])}원</div>
  </div>
  <div id="s05-jwn" class="lbl" style="left:{JW_X - 40}px;width:{BAR_W + 100}px;top:{BASE_Y + 8}px;font-size:27px;font-weight:700;opacity:0">일본에서 산 위스키</div>
  <div id="s05-dz" style="position:absolute;left:{JW_X}px;top:{JW_TOP - DASH_H}px;width:{BAR_W + 20}px;height:{DASH_H}px;border:4px dashed {YEL};border-radius:8px;opacity:0;display:flex;align-items:center;justify-content:center;text-align:center;font-weight:800;font-size:26px;line-height:1.3;color:{YEL}">한국<br>반입 세금</div>
  <svg id="s05-dx" style="position:absolute;left:{JW_X}px;top:{JW_TOP - DASH_H}px;width:{BAR_W + 20}px;height:{DASH_H}px;opacity:0" viewBox="0 0 150 150"><path d="M14 14 L136 136 M136 14 L14 136" stroke="{TOMATO}" stroke-width="12" stroke-linecap="round"/></svg>
  {chip('s05-z', '면세 범위 안 → 0원', JW_X + 75, JW_TOP - DASH_H - 74, 'c-yel', 32, True)}
  <div id="s05-c" class="card" style="left:500px;top:520px;width:520px;height:440px;opacity:0">
    <div style="position:absolute;left:28px;top:20px;font-weight:700;font-size:26px;color:{TOMATO}">한국 입국 · 여행자</div>
    <div class="big" style="position:absolute;left:28px;top:54px;font-size:50px;color:{NAVY}">주류 별도 면세</div>
    {''.join(f'<div id="s05-r{i}" style="position:absolute;left:28px;top:{136 + i * 62}px;font-weight:800;font-size:32px;color:{NAVY};opacity:0"><span style="color:{TOMATO}">✓</span> {txt}</div>' for i, (txt, _) in enumerate(REQ))}
    <div style="position:absolute;left:28px;top:392px;font-weight:600;font-size:25px;color:#6B7583">※ 소비세 환급·해외 직구는 다른 제도</div>
  </div>
  <div id="s05-cmp" style="position:absolute;left:60px;top:560px;width:960px;height:380px;opacity:0">
    <div style="position:absolute;left:0;top:0;font-weight:800;font-size:30px;color:{CREAM}">한일 가격 차이 (모형)</div>
    <div style="position:absolute;left:0;top:74px;font-weight:700;font-size:30px;color:{CREAM}">사케</div>
    <div id="s05-bs" style="position:absolute;left:150px;top:64px;width:{720 * GAP_S / GAP_W:.0f}px;height:60px;background:{YEL};border:3px solid {INK};border-radius:8px"></div>
    <div style="position:absolute;left:{150 + 720 * GAP_S / GAP_W + 16:.0f}px;top:72px;font-family:'Wanted Sans';font-weight:800;font-size:36px;color:{YEL}">{won(GAP_S)}원</div>
    <div style="position:absolute;left:0;top:184px;font-weight:700;font-size:30px;color:{CREAM}">위스키</div>
    <div id="s05-bw" style="position:absolute;left:150px;top:174px;width:720px;height:60px;background:{YEL};border:3px solid {INK};border-radius:8px"></div>
    <div id="s05-bwn" style="position:absolute;left:640px;top:250px;font-family:'Wanted Sans';font-weight:800;font-size:36px;color:{YEL};opacity:0">{won(GAP_W)}원</div>
  </div>
  {chip('s05-up', '세금 높은 위스키 → 이점 ↑', 540, 880, 'c-tom', 38, True)}'''
t13 = l(C(13, 0))
js = [show('#s05-nt', 0.2), show('#s05-ax', 0.05), fade_in('#s05-jw', 0.1, 30), show('#s05-jwn', 0.2),
      fade_in('#s05-c', l(W(12, '주류')), 30)]
js += [pop(f'#s05-r{i}', l(W(12, w)) + (i % 2) * 0.25) for i, (_, w) in enumerate(REQ)]
js += [fade_in('#s05-dz', l(W(12, '한국에')), -20, 0.35),
       f'tl.fromTo("#s05-dx", {{ opacity: 0, scale: 0.5 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)", transformOrigin: "50% 50%" }}, {l(W(12, "수입세")):.3f});',
       f'tl.to(["#s05-dz", "#s05-dx"], {{ opacity: 0.25, duration: 0.3 }}, {l(W(12, "수입세")) + 0.5:.3f});',
       pop('#s05-z', l(W(12, '수입세')) + 0.35),
       out(['#s05-c', '#s05-jw', '#s05-jwn', '#s05-dz', '#s05-dx', '#s05-z', '#s05-ax', '#s05-nt'], t13 - 0.25, 0.22),
       show('#s05-cmp', t13), f'tl.set(["#s05-bs", "#s05-bw"], {{ scaleX: 0 }}, 0);',
       scale_x('#s05-bs', t13 + 0.05, 0.5), scale_x('#s05-bw', l(W(13, '위스키에서')), 0.7), fade_in('#s05-bwn', l(W(13, '위스키에서')) + 0.6, 10, 0.3),
       pop('#s05-up', l(W(13, '상대적인')), -2)]
sfx('pop', W(12, '주류')); sfx('click-soft', W(12, '요건을')); sfx('pop', W(12, '수입세'))
sfx('whoosh', C(13, 0)); sfx('whoosh-short', W(13, '위스키에서')); sfx('pop', W(13, '상대적인'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s06 결론 + 로고 =====================
sid, l = 's06', L('s06')
FACT = [('브랜드', 120, 560, -4), ('환율', 760, 580, 3), ('유통 마진', 420, 870, -2)]
body = f'''<div id="s06-pc" class="card" style="left:330px;top:640px;width:420px;height:190px;opacity:0">
    <div class="big" style="position:absolute;left:0;right:0;top:44px;text-align:center;font-size:72px;color:{NAVY}">실제 가격</div>
  </div>
  {''.join(chip(f's06-f{i}', n, x, y, 'c-yel', 42) for i, (n, x, y, _) in enumerate(FACT))}
  <div id="s06-k" style="position:absolute;left:0;top:470px;width:1080px;height:520px;opacity:0">
    <div style="position:absolute;left:0;right:0;top:40px;text-align:center;font-weight:800;font-size:44px;color:{CREAM}">같은 가격의 술이라도</div>
    <div class="big" style="position:absolute;left:0;right:0;top:120px;text-align:center;font-size:82px;line-height:1.15;color:{YEL}">주종에 따라<br>한일 세금 차이가 다르다</div>
    <div style="position:absolute;left:0;right:0;top:350px;text-align:center;font-weight:700;font-size:30px;color:#C3CCDD">사케 차이 {won(GAP_S)}원 · 위스키 차이 {won(GAP_W)}원</div>
    <div style="position:absolute;left:0;right:0;top:396px;text-align:center;font-weight:600;font-size:28px;color:#C3CCDD">동일 세전가 5만 원 가상 모형 · 실제 판매가 아님</div>
  </div>
  <div id="s06-end" style="position:absolute;left:0;top:448px;width:1080px;height:548px;opacity:0">
    <div class="big" style="position:absolute;left:0;right:0;top:170px;text-align:center;font-size:84px;color:{CREAM}">술 정보부터 가격까지</div>
  </div>
  <div id="s06-logo" style="position:absolute;left:0;top:448px;width:1080px;height:548px;opacity:0">
    <img src="assets/brand/sooljjerigo-logo-dark.png" style="position:absolute;left:406px;top:150px;width:268px;height:84px" alt="술째리고">
    <div style="position:absolute;left:0;right:0;top:262px;text-align:center;font-weight:700;font-size:34px;color:{CREAM}">술째리고 가격연구소 EP.01</div>
    <div style="position:absolute;left:0;right:0;top:330px;text-align:center;font-weight:600;font-size:28px;color:#C3CCDD">술 가격 검색할 땐 술째리고</div>
  </div>'''
t15, t16 = l(C(15, 0)), l(C(16, 0))
t_logo = round(SCENE[sid][1] - LOGO, 3)
js = [fade_in('#s06-pc', 0.1, 30)]
js += [pop(f'#s06-f{i}', l(W(14, w)), r) for i, ((n, x, y, r), w) in enumerate(zip(FACT, ['브랜드', '환율', '유통']))]
js += [out(['#s06-pc'] + [f'#s06-f{i}' for i in range(3)], t15 - 0.25, 0.22),
       f'tl.fromTo("#s06-k", {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "expo.out" }}, {t15:.3f});',
       out('#s06-k', t16 - 0.25, 0.22),
       f'tl.fromTo("#s06-end", {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "expo.out" }}, {t16:.3f});',
       out('#s06-end', t_logo - 0.22, 0.2),
       f'tl.fromTo("#s06-logo", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "expo.out" }}, {t_logo:.3f});']
sfx('pop', W(14, '브랜드')); sfx('pop', W(14, '환율')); sfx('pop', W(14, '유통'))
sfx('whoosh', C(15, 0)); sfx('riser', W(15, '다르다는') - 0.9, 0.2); sfx('whoosh-short', C(16, 0)); sfx('click-soft', SCENE[sid][0] + t_logo)
out_html[sid] = scene_html(sid, body, js)

# ---------- 고정 틀(주욘다이 편 frame 과 같은 구조) ----------
SERIES = '술째리고 가격연구소 EP.01'
Y = f'<span style="color:{YEL}">'
CHAPTERS = [
    ('s01', f'사케보다 {Y}위스키?</span>'),
    ('s02', f'{Y}한국</span> 가격에 매기는 세금'),
    ('s03', f'{Y}일본</span> 양에 매기는 세금'),
    ('s04', f'같은 세전가 {Y}5만 원</span>이라면'),
    ('s05', f'여행자 {Y}면세</span>라면'),
    ('s06', f'핵심은 {Y}세금 구조</span>'),
]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{h}</div>' for k, (s, h) in enumerate(CHAPTERS))
ch_js = []
for k, (s, h) in enumerate(CHAPTERS):
    st = SCENE[s][0]
    if k > 0:
        ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {st + 0.05:.3f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {SCENE[CHAPTERS[k + 1][0]][0] - 0.14:.3f});')
ch_js.append(f'tl.to("#fr-ch{len(CHAPTERS) - 1}", {{ opacity: 0, duration: 0.2 }}, {C(16, 0) - 0.25:.3f});')
HOPS = sorted({round(c[2] + CAP_EARLY, 2) for c in CAPS[1:]} | {0.3})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
BIG_HOP = W(11, '2.8배')
counter_grain = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
frame = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {CREAM};
             background: radial-gradient(circle at 50% 38%, #2E3D62 0%, {NAVY} 58%, #172036 100%); }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 274px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 326px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 76px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; white-space: nowrap; }}
    #fr-ch0 {{ opacity: 1; }}
    #fr-jjeri {{ position: absolute; left: 34px; top: 1084px; width: 218px; }}
    #fr-bubble {{ position: absolute; left: 262px; top: 1040px; width: 754px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tail {{ position: absolute; left: 224px; top: 1114px; width: 44px; height: 52px; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    <div id="fr-badgebox"><span id="fr-badge">{SERIES}</span></div>
    {ch_html}
    <img id="fr-jjeri" src="assets/img/jjeri.svg" alt="째리">
    <svg id="fr-counter" viewBox="0 0 1080 590" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="1080" height="590" fill="{WOOD_D}"/>
      <rect x="0" y="0" width="1080" height="30" fill="#A8693A"/><rect x="0" y="30" width="1080" height="8" fill="#5A2E14"/>
      {counter_grain}
    </svg>
    <div id="fr-handle" data-layout-ignore>술째리고 &nbsp;@sooljjerigo</div>
    <div id="fr-bubble"></div>
    <svg id="fr-tail" viewBox="0 0 44 52" xmlns="http://www.w3.org/2000/svg">
      <polygon points="44,4 4,26 44,48" fill="{CREAM}"/>
      <polyline points="40,6 4,26 40,46" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    </svg>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set("#fr-jjeri", {{ y: 0, rotation: 0 }}, 0);
    {hop_js}
    tl.to("#fr-jjeri", {{ keyframes: [{{ rotation: -10, duration: 0.12, ease: "power2.out" }}, {{ rotation: 0, duration: 0.5, ease: "back.out(2)" }}], transformOrigin: "50% 100%" }}, {BIG_HOP:.2f});
    {chr(10).join('    ' + j for j in ch_js)}
    tl.to(["#fr-bubble", "#fr-tail"], {{ opacity: 0, duration: 0.25 }}, {TOTAL - LOGO - 0.05:.3f});
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["frame"] = tl;
  </script>
</template>
"""
out_html['frame'] = frame
for name, h in out_html.items():
    (comp / f'{name}.html').write_text(h, encoding='utf-8')

# ---------- 소리(주욘다이 편과 같은 값) ----------
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'impact-bass-1': 0.073, 'impact-bass-2': 0.073, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.2}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'impact-bass-1': 2.1, 'impact-bass-2': 2.0, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.6}
VOL = {'pop': 0.40, 'click-soft': 0.45, 'impact-bass-1': 0.35, 'impact-bass-2': 0.3, 'whoosh': 0.32, 'whoosh-short': 0.32, 'riser': 0.25}
SFX.sort(key=lambda x: x[1])
hosts = '\n      '.join(
    f'<div id="{s}" data-composition-id="{s}" data-composition-src="compositions/{s}.html" data-start="{SCENE[s][0]}" data-duration="{SCENE[s][1]}" '
    f'data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:2"></div>'
    for s in ORDER)
vo_tags = '\n      '.join(
    f'<audio id="vo{k:02d}" class="clip" src="{VO[k]["file"]}" data-start="{SEG[k]["g0"]}" data-duration="{SEG[k]["dur"]}" '
    f'data-media-start="{SEG[k]["head"]}" data-track-index="3" data-volume="1"></audio>' for k in range(len(SEGS)))
sfx_tags = '\n      '.join(
    f'<audio id="sfx{k:02d}" class="clip" src="assets/sfx/{f}.mp3" data-start="{max(0, round(t - PEAK[f] + 1 / FPS, 3))}" data-duration="{LEN[f]}" data-track-index="{10 + k}" data-volume="{v if v is not None else VOL[f]}"></audio>'
    for k, (f, t, v) in enumerate(SFX))
index = f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/lib/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: {NAVY}; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
      <div id="frame" data-composition-id="frame" data-composition-src="compositions/frame.html" data-start="0" data-duration="{TOTAL}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:1"></div>
      {hosts}
      {vo_tags}
      <audio id="bgm" class="clip" src="assets/bgm/bed.mp3" data-start="0" data-duration="{BGM_END}" data-media-start="0" data-track-index="9" data-volume="0.16" data-fade-in="0.3" data-fade-out="2.0"></audio>
      {sfx_tags}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
(root / 'index.html').write_text(index, encoding='utf-8')


# ---------- 자막 SRT · 시간표 ----------
def srt_t(x):
    ms = int(round(x * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


srt = '\n'.join(f'{i + 1}\n{srt_t(c[2])} --> {srt_t(c[3])}\n{c[1]}\n' for i, c in enumerate(CAPS))
(root / 'deliver').mkdir(exist_ok=True)
(root / 'deliver/price_lab_ep01.srt').write_text(srt, encoding='utf-8')
(root / 'timeline.json').write_text(json.dumps({
    'total': TOTAL, 'fps': FPS, 'gap': GAP, 'lag': {k: round(lag(k), 3) for k in range(len(SEGS))}, 'cap_early': CAP_EARLY,
    'model': {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in M.items()}, 'gap_sake': round(GAP_S, 2), 'gap_whisky': round(GAP_W, 2),
    'scenes': [{'id': s, 'start': SCENE[s][0], 'dur': SCENE[s][1]} for s in ORDER],
    'segments': [{'k': k, 'sid': SEG[k]['sid'], 'start': SEG[k]['g0'], 'speech': SEG[k]['dur'], 'media_start': SEG[k]['head']} for k in range(len(SEGS))],
    'captions': [{'text': c[1], 'start': c[2], 'end': c[3]} for c in CAPS],
    'sfx': [{'file': f, 'peak_at': round(t, 3)} for f, t, v in SFX]}, ensure_ascii=False, indent=1), encoding='utf-8')
print('scenes', len(ORDER), 'total', TOTAL, {s: SCENE[s][1] for s in ORDER}, 'captions', len(CAPS), 'sfx', len(SFX))
