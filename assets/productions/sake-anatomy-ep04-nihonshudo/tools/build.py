"""째리의 술 해부 · 사케 4편 「일본주도」 — 실사 병 사진(술째리고 앱 상품 사진) 중심. 배경음악 없음, 효과음만.
다시: python tools/build.py Y|I  → compositions/*.html + index.html → npx --yes hyperframes@0.9.72 check --safe-zone reels → render
판: Y(유튜브 끝 = 팔로우·좋아요) / I(인스타 끝 = '주도' 댓글 → DM). 대본 정본 tools/script.py, 기획 docs/기획_째리의술해부_사케_일본주도_2026-12-13.md §11.
병 사진: assets/img/bottles/*.png — 앱 DB(k-vivino review_products.label_image_url)에서 받은 그 상품 사진만(다른 술 사진에 숫자 올리기 금지).
수치는 전부 양조장 공식 상품 페이지 값(기획 §9). 화면 틀(배지·장 제목·째리·말풍선·나무 카운터)은 3편과 같다."""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
comp.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))
from script import version

V = (sys.argv[1] if len(sys.argv) > 1 else 'Y').upper()
assert V in ('Y', 'I')
BEATS_V = version(V)
NAVY, INK, CREAM, TOMATO, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A'
PINK, BLUE, TEAL = '#DB2777', '#2563EB', '#0F766E'
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }"""
IMG = 'assets/img/bottles/'

# ---------- 시간표: 내레이션이 시계(3편과 같은 규칙) ----------
VO_ALL = {v['sid']: v for v in json.loads((root / 'assets' / 'vo' / 'vo.json').read_text(encoding='utf-8'))}
GAP, LEAD, TAIL = 0.05, {'duel': 0.0}, {'outro': 2.2}   # v4.6 소유자 '타이트하게': 0.1/0.15 → 0.05/0. 끝은 앱 화면을 읽을 2초가 필요해 2.2(check line_unread)
EXTRA = {('outro', 0): 0.15, ('outro', 1): 0.5, ('pair', 1): 0.2, ('table', 0): 0.3, ('table', 1): 0.3}   # 그림을 볼 시간(v4.6 에서 줄임)
ORDER = ['duel', 'scale', 'photo', 'shake', 'acid', 'pair', 'table', 'outro']
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.06); BT[w] = []; CAP[w] = []; i = 0
    for sid, bw, text in BEATS_V:
        if bw != w:
            continue
        v = VO_ALL[sid]
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v])
        t += round(v['end'] - v['head'] + GAP + EXTRA.get((w, i), 0), 3); i += 1
    for a, b in zip(CAP[w], CAP[w][1:]):
        a[2] = b[1]
    SCN[w] = round(t + TAIL.get(w, 0.04), 2)
ST, _t = {}, 0.0
for w in ORDER:
    ST[w] = round(_t, 2); _t += SCN[w]
TOTAL = round(_t, 2)

KW = [('돈 날립니다', '#DC2626'), ('일본주도', TOMATO), ('산도', TEAL), ('달콤', PINK), ('드라이', BLUE), ('단맛', PINK), ('술째리고', TOMATO), ('댓글', '#7C3AED')]


def color_kw(text):
    for k, c in KW:
        text = text.replace(k, f'<b style="color:{c}">{k}</b>')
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


def pop(sel, t, rot=0):
    return (f'tl.fromTo("{sel}", {{ scale: 0.5, opacity: 0, rotation: {rot - 6} }}, '
            f'{{ scale: 1, opacity: 1, rotation: {rot}, duration: 0.38, ease: "back.out(1.7)" }}, {round(t, 2)});')


def show(sel, t0, t1=None, dur=0.25):
    js = f'tl.to("{sel}", {{ opacity: 1, duration: {dur} }}, {round(t0, 2)});'
    if t1 is not None:
        js += f' tl.to("{sel}", {{ opacity: 0, duration: 0.2 }}, {round(t1 - 0.2, 2)});'
    return js


def slide(sel, t, dx=0, dy=60, dur=0.4):
    return f'tl.fromTo("{sel}", {{ opacity: 0, x: {dx}, y: {dy} }}, {{ opacity: 1, x: 0, y: 0, duration: {dur}, ease: "back.out(1.3)" }}, {round(t, 2)});'


def hide(sels, t):
    return f'tl.to({json.dumps(sels)}, {{ opacity: 0, duration: 0.2 }}, {round(t - 0.2, 2)});'


CSS = f"""
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {NAVY}; }}
    .wrap {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; clip-path: inset(424px 0 884px 0); }}
    .cam {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; transform-origin: 540px 730px; }}
    .capbox {{ position: absolute; left: 296px; width: 720px; top: 1052px; height: 176px; }}
    .captext {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-weight: 800; font-size: 42px; line-height: 1.42; letter-spacing: -0.02em; color: {NAVY}; opacity: 0; }}
    .captext b {{ font-weight: 800; }}
    .o {{ position: absolute; opacity: 0; }}
    .card {{ position: absolute; background: #fff; border: 5px solid {INK}; border-radius: 26px; box-shadow: 0 12px 0 rgba(0,0,0,0.35); display: flex; align-items: center; justify-content: center; opacity: 0; }}
    .card img {{ display: block; }}
    .name {{ position: absolute; left: 0; right: 0; text-align: center; white-space: nowrap; font-weight: 800; font-size: 30px; color: {CREAM}; }}
    .tag {{ position: absolute; font-family: 'Wanted Sans'; font-weight: 800; color: #fff; border: 5px solid {INK}; border-radius: 22px; padding: 2px 22px; white-space: nowrap; box-shadow: 0 8px 0 rgba(0,0,0,0.3); opacity: 0; }}
    .chip {{ position: absolute; white-space: nowrap; font-weight: 800; font-size: 34px; padding: 6px 20px; border-radius: 16px; border: 4px solid {INK}; background: {CREAM}; color: {NAVY}; opacity: 0; }}
    .src {{ position: absolute; z-index: 5; left: 84px; top: 446px; display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; font-weight: 800; font-size: 30px; padding: 4px 16px 4px 10px; border-radius: 12px; border: 3px solid {INK}; background: #D6F5EE; color: #0F4F47; opacity: 0; }}
    .note {{ position: absolute; white-space: nowrap; font-weight: 700; font-size: 24px; color: {CREAM}; background: rgba(14,21,37,0.72); border-radius: 10px; padding: 3px 12px; opacity: 0; }}
"""
ICON_OFF = '<svg width="28" height="28" viewBox="0 0 30 30"><path d="M6 2 h13 l6 6 v20 h-19 z" fill="#0F766E"/><path d="M10 13 h11 M10 18 h11 M10 23 h7" stroke="#fff" stroke-width="2.5"/></svg>'


def src_badge(i, text='양조장 공식값'):
    return f'<div id="{i}" class="src">{ICON_OFF}{text}</div>'


def card(i, img, cx, top, h, pad=18, extra=''):
    """흰 카드 + 병 사진(높이 h). 사진 원본 비율 = 대략 0.27(폭/높이)."""
    w = round(h * 0.29) + pad * 2
    return (f'<div id="{i}" class="card" style="left:{cx - w // 2}px; top:{top}px; width:{w}px; height:{h + pad * 2}px;{extra}">'
            f'<img src="{IMG}{img}.png" style="height:{h}px;"></div>')


def tag(i, text, x, y, bg, size=64):
    return f'<div id="{i}" class="tag" style="left:{x}px; top:{y}px; background:{bg}; font-size:{size}px;">{text}</div>'


def chip(i, text, x, y, bg=CREAM, color=NAVY, size=34):
    return f'<div id="{i}" class="chip" style="left:{x}px; top:{y}px; background:{bg}; color:{color}; font-size:{size}px;">{text}</div>'


def center_chip(i, text, y, bg=CREAM, color=NAVY, size=34):
    return (f'<div style="position:absolute; left:0; right:0; top:{y}px; display:flex; justify-content:center;">'
            f'<span id="{i}" class="chip" style="position:static; background:{bg}; color:{color}; font-size:{size}px;">{text}</span></div>')


def wipe(w, D):
    """v4.6: 장면 전환 = 옆에서 밀려 들어오고(0.14초) 옆으로 빠진다(0.1초) + 문장마다 카메라 펀치 인(컷 느낌)."""
    js = (f'tl.set("#{w}-wrap", {{ opacity: 1 }}, 0);' if w == 'duel' else   # 첫 화면은 밀지 않고 바로(첫 프레임이 흐리면 안 됨)
          f'tl.fromTo("#{w}-wrap", {{ opacity: 0, x: 140, filter: "blur(10px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.14, ease: "power4.out" }}, 0);')
    js += (f''
          f' tl.to("#{w}-wrap", {{ opacity: 0, x: -140, filter: "blur(10px)", duration: 0.1, ease: "power2.in" }}, {round(D - 0.1, 2)});')
    for t in BT[w][1:]:
        js += f' tl.fromTo("#{w}-cam", {{ scale: 1.07 }}, {{ scale: 1, duration: 0.3, ease: "power3.out" }}, {round(t, 2)});'
    return js


def scene(w, body, js):
    return f"""<template>
  <style>{CSS}
  </style>
  <div id="root" data-composition-id="{w}" data-width="1080" data-height="1920">
    <div id="{w}-wrap" class="wrap"><div id="{w}-cam" class="cam">{body}</div></div>
    {caps(w)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    {caps_js(w)}
    tl.set({{}}, {{}}, {SCN[w]});
    window.__timelines["{w}"] = tl;
  </script>
</template>
"""


out = {}

# ===================== 1 duel: 훅 · +12 와 −36 =====================
w = 'duel'; D = SCN[w]; b = BT[w]
body = (card('du-l', 'sawanoi', 300, 470, 430) + card('du-r', 'kijoshu', 780, 470, 430)
        + tag('du-n0', '+12', 330, 500, BLUE, 80) + tag('du-n1', '−36', 800, 500, PINK, 80)
        + f'<div style="position:absolute; left:0; right:0; top:640px; display:flex; justify-content:center;"><span id="du-st" style="display:inline-block; opacity:0; font-family:Wanted Sans; font-size:100px; color:#fff; background:#DC2626; border:8px solid {INK}; border-radius:22px; padding:0 34px; box-shadow:0 12px 0 rgba(0,0,0,0.4); white-space:nowrap;">돈 날림 주의!</span></div>'
        + center_chip('du-c0', '이게 일본주도(日本酒度)!', 900, YEL, NAVY, 52))
# v4.6 소유자 '도입부 타이트·자극적': 0초부터 병 + '돈 날림 주의!' 도장 쾅, 숫자는 0.4초에. 1번에서 숫자가 튀고 큰 칩.
D1 = CAP[w][1][3]['end'] - CAP[w][1][3]['head']
js = [wipe(w, D), slide('#du-l', 0.0, -200, 0, 0.25), slide('#du-r', 0.05, 200, 0, 0.25),
      'tl.fromTo("#du-st", { opacity: 0, scale: 2.4, rotation: -14 }, { opacity: 1, scale: 1, rotation: -7, duration: 0.18, ease: "power4.in" }, 0.08);',
      'tl.fromTo("#duel-cam", { x: -14 }, { x: 0, duration: 0.3, ease: "elastic.out(1.2, 0.3)" }, 0.26);',
      pop('#du-n0', 0.4, -4), pop('#du-n1', 0.5, 4),
      'tl.to(["#du-l", "#du-r"], { rotation: 3, yoyo: true, repeat: 5, duration: 0.07 }, 0.3);',
      'tl.to("#du-st", { opacity: 0, scale: 0.85, duration: 0.15 }, ' + str(round(b[1] - 0.15, 2)) + ');',
      'tl.to(["#du-n0", "#du-n1"], { scale: 1.25, yoyo: true, repeat: 1, duration: 0.16 }, ' + str(round(b[1] + 0.05, 2)) + ');',
      pop('#du-c0', b[1] + round(D1 * 0.5, 2))]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 2 scale: 무게 숫자 → 숫자 줄 =====================
w = 'scale'; D = SCN[w]; b = BT[w]
# 저울: 두 접시, 오른쪽 잔에 각설탕이 떨어지며 내려간다.
cubes = ''.join(f'<rect id="sc-cu{k}" x="{700 + k * 34}" y="520" width="30" height="30" rx="4" fill="#fff" stroke="{INK}" stroke-width="4" opacity="0"/>' for k in range(3))
balance = (f'<svg style="position:absolute;left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">'
           f'<rect x="525" y="620" width="30" height="330" fill="#B98B4E" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="430" y="940" width="220" height="30" rx="10" fill="#8A5A35" stroke="{INK}" stroke-width="5"/>'
           f'<g id="sc-beam"><rect x="250" y="606" width="580" height="24" rx="12" fill="#D9A55B" stroke="{INK}" stroke-width="5"/>'
           f'<g id="sc-pl"><path d="M300 630 L260 760 M300 630 L340 760" stroke="{INK}" stroke-width="4"/>'
           f'<path d="M230 760 h140 a70 30 0 0 1 -140 0 z" fill="#E2E8F0" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="270" y="712" width="60" height="50" rx="8" fill="#DBEAFE" stroke="{INK}" stroke-width="4"/></g>'
           f'<g id="sc-pr"><path d="M780 630 L740 760 M780 630 L820 760" stroke="{INK}" stroke-width="4"/>'
           f'<path d="M710 760 h140 a70 30 0 0 1 -140 0 z" fill="#E2E8F0" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="750" y="712" width="60" height="50" rx="8" fill="#DBEAFE" stroke="{INK}" stroke-width="4"/></g></g>'
           f'<circle cx="540" cy="618" r="16" fill="{TOMATO}" stroke="{INK}" stroke-width="5"/>{cubes}</svg>')
# 숫자 줄: −36(왼쪽, 달콤 쪽) ~ +12(오른쪽, 드라이 쪽). 실제 비율로(1단위 = 18px).
X0, U = 140 + 36 * 15, 15           # 0 의 x(680), 단위 폭(오른쪽 끝 860 — 릴스 안전 영역)
line = (f'<div id="sc-line" class="o" style="left:0; top:0; width:1080px; height:1920px;">'
        f'<svg style="position:absolute;left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">'
        f'<defs><linearGradient id="sc-g" x1="0" x2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="0.75" stop-color="#E5E7EB"/><stop offset="1" stop-color="{BLUE}"/></linearGradient></defs>'
        f'<rect x="140" y="760" width="{48 * U}" height="40" rx="20" fill="url(#sc-g)" stroke="{INK}" stroke-width="5"/>'
        f'<rect x="{X0 - 3}" y="740" width="6" height="80" fill="{INK}"/>'
        f'<text x="{X0}" y="860" text-anchor="middle" font-family="Wanted Sans" font-size="44" fill="{CREAM}">0</text>'
        f'<text x="140" y="860" text-anchor="middle" font-family="Wanted Sans" font-size="44" fill="{CREAM}">−36</text>'
        f'<text x="{140 + 48 * U}" y="860" text-anchor="middle" font-family="Wanted Sans" font-size="44" fill="{CREAM}">+12</text></svg>'
        f'<img src="{IMG}kijoshu.png" style="position:absolute; left:{140 - 38}px; top:560px; height:180px; border-radius:10px; background:#fff; border:4px solid {INK};">'
        f'<img src="{IMG}sawanoi.png" style="position:absolute; left:{140 + 48 * U - 40}px; top:560px; height:180px; border-radius:10px; background:#fff; border:4px solid {INK};"></div>')
body = (balance + chip('sc-c0', '당분 ↑ = 무게 ↑', 640, 470, YEL) + center_chip('sc-c1', '숫자로 = 일본주도', 860, CREAM)
        + line + chip('sc-l', '← 마이너스: 달콤 쪽', 100, 890, '#FCE7F3', '#9D174D') + chip('sc-r', '플러스: 드라이 쪽 →', 560, 890, '#DBEAFE', '#1E3A8A')
        + center_chip('sc-c2', '대체로(경향)', 470, CREAM))
js = [wipe(w, D),
      *[f'tl.fromTo("#sc-cu{k}", {{ opacity: 0, y: -80 }}, {{ opacity: 1, y: 170, duration: 0.35, ease: "power2.in" }}, {round(b[0] + 0.4 + k * 0.25, 2)});' for k in range(3)],
      f'tl.to("#sc-beam", {{ rotation: 8, svgOrigin: "540 618", duration: 0.6, ease: "back.out(2)" }}, {round(b[0] + 1.3, 2)});',
      f'tl.to("#sc-pl", {{ rotation: -8, svgOrigin: "300 630", duration: 0.6 }}, {round(b[0] + 1.3, 2)});',
      f'tl.to("#sc-pr", {{ rotation: -8, svgOrigin: "780 630", duration: 0.6 }}, {round(b[0] + 1.3, 2)});',
      *[f'tl.to("#sc-cu{k}", {{ y: 220, duration: 0.6 }}, {round(b[0] + 1.3, 2)});' for k in range(3)],
      pop('#sc-c0', b[0] + 1.5), pop('#sc-c1', b[0] + 2.2),
      hide(['#sc-c0', '#sc-c1'], b[1]),
      f'tl.to("#{w}-cam > svg", {{ opacity: 0, duration: 0.2 }}, {round(b[1] - 0.2, 2)});',
      show('#sc-line', b[1]), pop('#sc-l', b[1] + 0.9), pop('#sc-r', b[1] + 1.8), pop('#sc-c2', b[1] + 0.3)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 3 photo: 실제 병 두 개 =====================
w = 'photo'; D = SCN[w]; b = BT[w]
H = 540
body = (src_badge('ph-src')
        + card('ph-a', 'sawanoi', 330, 470, H) + tag('ph-an', '+12', 580, 520, BLUE, 96)
        + f'<div id="ph-ah" class="o" style="left:{330 - 82}px; top:{470 + 18 + round(H * 0.6)}px; width:164px; height:{round(H * 0.36)}px; border:7px solid {TOMATO}; border-radius:18px;"></div>'
        + chip('ph-ac', '大辛口 = 아주 드라이', 560, 700, '#DBEAFE', '#1E3A8A', 38)
        + '<div id="ph-al" class="note" style="left:560px; top:790px; font-size:30px;">사와노이 혼조조 오오카라구치</div>'
        + card('ph-b', 'kijoshu', 330, 470, H) + tag('ph-bn', '−36', 580, 520, PINK, 96)
        + chip('ph-bc', '공식: 上品な甘さ', 560, 700, '#FCE7F3', '#9D174D', 38)
        + '<div id="ph-bl" class="note" style="left:560px; top:790px; font-size:30px;">핫카이산 기조슈(貴醸酒)</div>'
        + '<div id="ph-bt" class="note" style="left:560px; top:846px; font-size:28px;">= 품위 있는 단맛</div>'
        + '<div id="ph-bv" class="note" style="left:560px; top:960px; font-size:28px;">사진: 연도 표기 병</div>')
js = [wipe(w, D), show('#ph-src', 0.1),
      slide('#ph-a', 0.05, 0, 80), pop('#ph-an', b[0] + 0.5, -4), show('#ph-al', b[0] + 0.7),
      f'tl.fromTo("#ph-ah", {{ opacity: 0, scale: 1.3 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)" }}, {round(b[0] + 1.6, 2)});',
      pop('#ph-ac', b[0] + 1.9),
      hide(['#ph-a', '#ph-an', '#ph-ah', '#ph-ac', '#ph-al'], b[1]),
      slide('#ph-b', b[1], 0, 80), pop('#ph-bn', b[1] + 0.5, 4), show('#ph-bl', b[1] + 0.7),
      pop('#ph-bc', b[1] + 1.8), show('#ph-bt', b[1] + 2.2), show('#ph-bv', b[1] + 0.9)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 4 shake: 숫자만 믿으면? =====================
w = 'shake'; D = SCN[w]; b = BT[w]
sign = (f'<svg id="sh-sign" class="o" style="left:390px; top:520px;" width="300" height="270" viewBox="0 0 300 270">'
        f'<path d="M150 14 L288 256 H12 Z" fill="{YEL}" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>'
        f'<rect x="136" y="88" width="28" height="100" rx="12" fill="{INK}"/><circle cx="150" cy="218" r="17" fill="{INK}"/></svg>')
body = (card('sh-a', 'sawanoi', 180, 520, 300) + card('sh-b', 'kijoshu', 900, 520, 300) + sign
        + tag('sh-an', '+12', 120, 860, BLUE, 52) + tag('sh-bn', '−36', 840, 860, PINK, 52)
        + center_chip('sh-c', '숫자 = 취향 보장? ✕', 840, YEL, NAVY, 38))
js = [wipe(w, D), show('#sh-a', 0.05), show('#sh-b', 0.05), show('#sh-an', 0.1), show('#sh-bn', 0.1),
      pop('#sh-sign', 0.4), f'tl.to("#sh-sign", {{ rotation: 6, yoyo: true, repeat: 7, duration: 0.08, transformOrigin: "50% 100%" }}, 0.8);',
      pop('#sh-c', 1.5)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 5 acid: 산도 =====================
w = 'acid'; D = SCN[w]; b = BT[w]


def glass(i, cx, acids, cubes=3, top=560):
    """잔 하나: 각설탕(흰) cubes 개 + 산 방울(연두) acids 개."""
    g = (f'<g id="{i}"><path d="M{cx - 110} {top} L{cx - 90} {top + 300} H{cx + 90} L{cx + 110} {top} Z" fill="#E0F2FE" fill-opacity="0.35" stroke="{CREAM}" stroke-width="7" stroke-linejoin="round"/>'
         f'<path d="M{cx - 103} {top + 80} L{cx - 90} {top + 300} H{cx + 90} L{cx + 103} {top + 80} Z" fill="#FDF6D8" fill-opacity="0.9"/>')
    g += ''.join(f'<rect x="{cx - 75 + k * 52}" y="{top + 240}" width="40" height="40" rx="5" fill="#fff" stroke="{INK}" stroke-width="4"/>' for k in range(cubes))
    g += ''.join(f'<circle id="{i}-a{k}" cx="{cx - 60 + (k * 47) % 125}" cy="{top + 120 + (k * 31) % 100}" r="15" fill="#A3E635" stroke="{INK}" stroke-width="4" opacity="0"/>' for k in range(acids))
    return g + '</g>'


body = (f'<svg style="position:absolute;left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">'
        f'<g id="ac-one">{glass("ac-g0", 540, 4)}</g>'
        f'<g id="ac-two" opacity="0">{glass("ac-g1", 300, 2)}{glass("ac-g2", 780, 7)}</g></svg>'
        + chip('ac-c0', '산도 = 산의 양', 650, 600, '#ECFCCB', '#365314', 40)
        + chip('ac-c1', '당분 같음', 400, 470, CREAM, NAVY, 34)
        + center_chip('ac-c3', "시큼함보다 '맛의 진하기'", 890, YEL, NAVY, 38)
        + chip('ac-l', '산↓ 순하고 달게', 120, 890, '#FCE7F3', '#9D174D', 32) + chip('ac-r', '산↑ 진하고 드라이', 590, 890, '#DBEAFE', '#1E3A8A', 32))
js = [wipe(w, D),
      *[pop(f'#ac-g0-a{k}', b[0] + 0.5 + k * 0.12) for k in range(4)], pop('#ac-c0', b[0] + 0.8), pop('#ac-c3', b[0] + 1.6),
      hide(['#ac-one', '#ac-c0', '#ac-c3'], b[1]), show('#ac-two', b[1]),
      *[show(f'#ac-g1-a{k}', b[1] + 0.3) for k in range(2)], *[pop(f'#ac-g2-a{k}', b[1] + 0.8 + k * 0.12) for k in range(7)],
      pop('#ac-c1', b[1] + 0.2), pop('#ac-r', b[1] + 0.5), pop('#ac-l', b[1] + 1.6)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 6 pair: 우라카스미 두 병 =====================
w = 'pair'; D = SCN[w]; b = BT[w]
H = 430
bar = lambda i, x, val, col: (f'<div id="{i}" class="o" style="left:{x - 46}px; top:{1010 - round(val * 160)}px; width:92px; height:{round(val * 160)}px; background:{col}; border:5px solid {INK}; border-radius:12px 12px 0 0;"></div>')
body = (src_badge('pa-src')
        + card('pa-a', 'honjikomi', 290, 480, H) + card('pa-b', 'no12', 790, 480, H)
        + '<div id="pa-na" class="name o" style="top:968px; left:90px; right:auto; width:400px; font-size:28px;">우라카스미 혼지코미</div>'
        + '<div id="pa-nb" class="name o" style="top:968px; left:590px; right:auto; width:400px; font-size:28px;">우라카스미 No.12</div>'
        + tag('pa-ta', '+1~+2', 140, 840, '#64748B', 54) + tag('pa-tb', '+1~+2', 640, 840, '#64748B', 54)
        + f'<div id="pa-eq" class="o" style="left:500px; top:600px; font-family:Wanted Sans; font-size:110px; color:{YEL}; -webkit-text-stroke:6px {INK}; paint-order:stroke fill;">=</div>'
        + chip('pa-sa', '산도 1.1', 360, 520, '#ECFCCB', '#365314', 40) + chip('pa-sb', '산도 1.5', 860 - 170, 470, '#BEF264', '#1A2E05', 44)
        + bar('pa-ba', 470, 1.1, '#A3E635') + bar('pa-bb', 590, 1.5, '#65A30D')
        + chip('pa-xa', '순한 느낌', 110, 958, '#FCE7F3', '#9D174D', 32) + chip('pa-xb', '진한 느낌', 740, 958, '#DBEAFE', '#1E3A8A', 32))
js = [wipe(w, D), show('#pa-src', 0.1), slide('#pa-a', 0.05, -150, 0), slide('#pa-b', 0.15, 150, 0),
      show('#pa-na', 0.4), show('#pa-nb', 0.5),
      pop('#pa-ta', b[0] + 1.6), pop('#pa-tb', b[0] + 1.8), pop('#pa-eq', b[0] + 2.2),
      hide(['#pa-eq', '#pa-ta', '#pa-tb', '#pa-na', '#pa-nb'], b[1] + 0.1),
      f'tl.to("#pa-a", {{ x: -90, duration: 0.3 }}, {b[1]}); tl.to("#pa-b", {{ x: 90, duration: 0.3 }}, {b[1]});',
      f'tl.fromTo("#pa-ba", {{ opacity: 1, scaleY: 0, transformOrigin: "50% 100%" }}, {{ scaleY: 1, duration: 0.5, ease: "power2.out" }}, {round(b[1] + 0.4, 2)});',
      f'tl.fromTo("#pa-bb", {{ opacity: 1, scaleY: 0, transformOrigin: "50% 100%" }}, {{ scaleY: 1, duration: 0.6, ease: "power2.out" }}, {round(b[1] + 0.9, 2)});',
      pop('#pa-sa', b[1] + 0.6), pop('#pa-sb', b[1] + 1.1), pop('#pa-xa', b[1] + 1.7), pop('#pa-xb', b[1] + 1.9)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 7 table: 대중 사케 주도표(7종, 전부 앱 사진) =====================
w = 'table'; D = SCN[w]; b = BT[w]
ROWS = [('sawanoi', '사와노이 오오카라구치', 12, '+12'), ('bessen', '코시노칸바이 벳센', 7, '+7'), ('senju', '쿠보타 센주', 5, '+5.0'),
        ('hakkaisan', '핫카이산', 5, '+5.0'), ('honjikomi', '우라카스미 혼지코미', 1.5, '+1~+2'), ('no12', '우라카스미 No.12', 1.5, '+1~+2'),
        ('kijoshu', '핫카이산 기조슈', -36, '−36')]
TX0, TU, RY, RH = 830, 6.0, 500, 66    # 0 의 x, 1단위 폭(−36 → x 614, +12 → x 902 — 릴스 오른쪽 안전 영역 안), 첫 줄 y, 줄 높이
rows = ''
for k, (img, name, val, txt) in enumerate(ROWS):
    y = RY + k * RH
    x1, x2 = (TX0, TX0 + val * TU) if val >= 0 else (TX0 + val * TU, TX0)
    col = BLUE if val > 0 else PINK
    rows += (f'<div id="tb-r{k}" class="o" style="left:0; top:{y}px; width:1080px; height:{RH}px;">'
             f'<img src="{IMG}{img}.png" style="position:absolute; left:84px; top:3px; height:{RH - 6}px; background:#fff; border-radius:6px; border:3px solid {INK};">'
             f'<div style="position:absolute; left:120px; top:12px; font-weight:800; font-size:29px; color:{CREAM}; white-space:nowrap;">{name}</div>'
             f'<div style="position:absolute; left:450px; width:140px; top:8px; text-align:right; font-family:Wanted Sans; font-size:36px; color:{YEL}; -webkit-text-stroke:5px {INK}; paint-order:stroke fill; white-space:nowrap;">{txt}</div>'
             f'<div style="position:absolute; left:{round(x1)}px; top:14px; width:{round(x2 - x1)}px; height:38px; background:{col}; border:4px solid {INK}; border-radius:8px;"></div></div>')
body = (f'<div id="tb-ax" class="o" style="left:{TX0 - 2}px; top:{RY - 10}px; width:4px; height:{RH * 7 + 10}px; background:{CREAM};"></div>'
        + rows + f'<div id="tb-ft" class="note" style="left:84px; top:{RY + 7 * RH + 2}px; font-size:28px;">공식값 · 조금 달라질 수 있음 · 사진: 술째리고 앱</div>'
        + chip('tb-l', '← 달콤 쪽', 600, 446, '#FCE7F3', '#9D174D', 28) + chip('tb-r', '드라이 쪽 →', 770, 446, '#DBEAFE', '#1E3A8A', 28)
        + chip('tb-c', '마셔 봤다면 댓글로!', 300, 446, YEL, NAVY, 30))
js = [wipe(w, D), show('#tb-ax', 0.05), pop('#tb-l', 0.2), pop('#tb-r', 0.3),
      *[f'tl.fromTo("#tb-r{k}", {{ opacity: 0, x: -60 }}, {{ opacity: 1, x: 0, duration: 0.3, ease: "power2.out" }}, {round(0.2 + k * 0.2, 2)});' for k in range(7)],
      show('#tb-ft', 1.8), hide(['#tb-l', '#tb-r'], b[1]), pop('#tb-c', b[1] + 0.1)]
out[w] = scene(w, body, '\n    '.join(js))

# ===================== 8 outro =====================
w = 'outro'; D = SCN[w]; b = BT[w]
if V == 'Y':
    body = (f'<div id="ot-card" class="o" style="left:150px; top:500px; width:780px; height:420px; background:{CREAM}; border:6px solid {INK}; border-radius:40px; box-shadow:0 14px 0 rgba(0,0,0,0.35);">'
            f'<div style="position:absolute; left:62px; top:52px; width:176px; height:176px; border-radius:50%; background:{NAVY}; border:6px solid {INK};"><img src="assets/img/jjeri.svg" style="width:148px; margin:8px;"></div>'
            f'<div style="position:absolute; left:270px; top:76px; font-family:Wanted Sans; font-size:64px; color:{NAVY};">술째리고</div>'
            f'<div style="position:absolute; left:272px; top:160px; font-weight:700; font-size:32px; color:#6B6253;">@sooljjerigo · 술 이야기</div>'
            f'<div id="ot-like" style="position:absolute; left:50px; top:270px; width:320px; height:104px; border-radius:52px; background:#F472B6; border:5px solid {INK}; color:#fff; font-weight:800; font-size:40px; display:flex; align-items:center; justify-content:center;">♥ 좋아요</div>'
            f'<div id="ot-fol" style="position:absolute; left:410px; top:270px; width:320px; height:104px; border-radius:52px; background:{BLUE}; border:5px solid {INK}; color:#fff; font-weight:800; font-size:40px; display:flex; align-items:center; justify-content:center;">+ 팔로우</div>'
            f'<div id="ot-done" style="position:absolute; left:410px; top:270px; width:320px; height:104px; border-radius:52px; background:#16A34A; border:5px solid {INK}; color:#fff; font-weight:800; font-size:40px; display:flex; align-items:center; justify-content:center; opacity:0;">✓ 팔로잉</div></div>')
    js = [wipe(w, D), slide('#ot-card', 0.05, 0, 60),
          'tl.to("#ot-like", { scale: 0.9, yoyo: true, repeat: 1, duration: 0.12 }, 1.0);',
          'tl.to("#ot-fol", { scale: 0.9, yoyo: true, repeat: 1, duration: 0.12 }, 1.8);',
          'tl.set("#ot-done", { opacity: 1 }, 2.05); tl.set("#ot-fol", { opacity: 0 }, 2.05);']
else:
    mini = ''.join(f'<div style="display:flex; justify-content:space-between; font-weight:700; font-size:24px; color:{NAVY}; padding:2px 0; border-bottom:2px dashed #CBD5E1;"><span>{n}</span><span>{t}</span></div>'
                   for _, n, _, t in ROWS[:5])
    body = (f'<div id="ot-cm" class="o" style="left:110px; top:480px; width:560px; height:150px; background:#fff; border:5px solid {INK}; border-radius:28px; box-shadow:0 10px 0 rgba(0,0,0,0.3);">'
            f'<div style="position:absolute; left:24px; top:22px; width:70px; height:70px; border-radius:50%; background:#CBD5E1;"></div>'
            f'<div style="position:absolute; left:112px; top:20px; font-weight:700; font-size:26px; color:#64748B;">댓글</div>'
            f'<div id="ot-word" style="position:absolute; left:112px; top:58px; font-family:Wanted Sans; font-size:60px; color:{TOMATO};">주도</div></div>'
            f'<svg id="ot-plane" class="o" style="left:640px; top:600px;" width="140" height="120" viewBox="0 0 140 120"><path d="M6 60 L134 8 L96 112 L70 74 Z" fill="{BLUE}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/><path d="M70 74 L134 8" stroke="{INK}" stroke-width="6"/></svg>'
            f'<div id="ot-dm" class="o" style="left:470px; top:640px; width:500px; height:370px; background:{CREAM}; border:5px solid {INK}; border-radius:28px; padding:22px 26px; box-shadow:0 12px 0 rgba(0,0,0,0.35);">'
            f'<div style="font-family:Wanted Sans; font-size:38px; color:{NAVY}; margin-bottom:8px;">DM · 자세한 주도표</div>{mini}'
            f'<div style="font-weight:800; font-size:24px; color:{TEAL}; margin-top:8px;">+ 산도·특징까지 15종</div></div>')
    js = [wipe(w, D), slide('#ot-cm', 0.05, -80, 0),
          'tl.fromTo("#ot-word", { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.5);',
          'tl.fromTo("#ot-plane", { opacity: 1, x: -380, y: -40, scale: 0.6 }, { x: 0, y: 0, scale: 1, duration: 0.6, ease: "power2.out" }, 1.0);',
          'tl.to("#ot-plane", { opacity: 0, duration: 0.2 }, 1.7);', slide('#ot-dm', 1.6, 0, 60)]
# v4.5 끝 홍보(공통 13번): 3편과 같은 앱 실제 녹화(아라마사 편 에뮬 촬영, 판매처별 가격 화면에서 끝남) — 숫자·문구 손대지 않고 축소만.
APP_VID, APP_VID_SEC, APP_FREEZE = 'assets/video/app_search.mp4', 3.73, 2.73
PH = 560; PW = round(PH * 1040 / 1444); TA = round(b[1] - 0.05, 2)
body += (f'<div id="ot-ph" style="position:absolute; left:{540 - PW // 2}px; top:450px; width:{PW}px; height:{PH}px; border:6px solid {INK}; border-radius:30px; overflow:hidden; '
         f'background:#fff url(assets/img/app_last.jpg) center/cover no-repeat; box-shadow:0 14px 0 rgba(0,0,0,0.35); opacity:0;">'
         f'<video id="ot-vid" class="clip" src="{APP_VID}" data-start="{TA}" data-duration="{APP_VID_SEC}" data-track-index="0" muted playsinline style="width:100%; height:100%; object-fit:cover; display:block;"></video>'
         f'<div id="ot-hl" style="position:absolute; left:{round(PW * 0.03)}px; top:{round(PH * 0.55)}px; width:{round(PW * 0.94)}px; height:{round(PH * 0.41)}px; border:6px solid {TOMATO}; border-radius:16px; opacity:0;"></div></div>'
         + chip('ot-lb', '술째리고 앱 실제 화면', 700, 900, 'rgba(14,21,37,0.85)', '#fff', 28))
others = ['#ot-card'] if V == 'Y' else ['#ot-cm', '#ot-dm']
js += [hide(others, b[1]),
       f'tl.fromTo("#ot-ph", {{ opacity: 0, y: 80, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.4)" }}, {TA});',
       show('#ot-lb', b[1] + 0.3),
       f'tl.fromTo("#ot-hl", {{ opacity: 0, scale: 1.15 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {round(b[1] + APP_FREEZE + 0.1, 2)});']
out[w] = scene(w, body, '\n    '.join(js))

for w, html in out.items():
    (comp / f'{w}.html').write_text(html, encoding='utf-8')

# ---------- 고정 틀(3편과 같다) ----------
CHAPTERS = [(0.0, '사케 라벨 이 숫자!'), (ST['scale'], '일본주도란?'), (ST['photo'], '실제 병으로'), (ST['shake'], '그런데!'),
            (ST['acid'], '산도 = 맛의 진하기'), (ST['pair'], '같은 주도, 다른 산도'), (ST['table'], '대중 사케 주도'), (ST['outro'], '술째리고'), (ST['outro'] + BT['outro'][1], '술째리고 앱')]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{t}</div>' for k, (s, t) in enumerate(CHAPTERS))
ch_js = []
for k, (s, t) in enumerate(CHAPTERS):
    if k > 0:
        ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {s + 0.05:.2f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {CHAPTERS[k + 1][0] - 0.14:.2f});')
HOPS = sorted({round(ST[w] + c[1], 2) for w in ORDER for c in CAP[w]} - {0.15} | {0.3})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
grain = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
frame = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {CREAM};
             background: radial-gradient(circle at 50% 45%, #33456D 0%, {NAVY} 55%, #141C30 100%); }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 274px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 326px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 76px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; }}
    #fr-ch0 {{ opacity: 1; }}
    #fr-jjeri {{ position: absolute; left: 34px; top: 1084px; width: 218px; }}
    #fr-bubble {{ position: absolute; left: 262px; top: 1040px; width: 754px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tail {{ position: absolute; left: 224px; top: 1114px; width: 44px; height: 52px; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 사케</span></div>
    {ch_html}
    <img id="fr-jjeri" src="assets/img/jjeri.svg" alt="째리">
    <svg id="fr-counter" viewBox="0 0 1080 590" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="1080" height="590" fill="#8A4A26"/><rect x="0" y="0" width="1080" height="30" fill="#A8693A"/><rect x="0" y="30" width="1080" height="8" fill="#5A2E14"/>{grain}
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

# ---------- 소리: 내레이션 + 효과음(3편 소리 재사용, 배경음악 없음) ----------
BW = lambda w, i: ST[w] + BT[w][i]
SFX = [('impact-bass-2', 0.26), ('whisky/stamp', 0.26), ('whisky/stamp', 0.4), ('whisky/stamp', 0.5),
       ('whisky/tap', BW('duel', 1) + 0.05), ('ping', BW('duel', 1) + round(D1 * 0.5, 2)),
       ('whoosh', ST['scale']), *[('whisky/tap', BW('scale', 0) + 0.75 + k * 0.35) for k in range(3)], ('whisky/barrel_knock', BW('scale', 0) + 1.2),
       ('whoosh-short', BW('scale', 1)), ('pop', BW('scale', 1) + 0.9), ('pop', BW('scale', 1) + 1.8),
       ('whoosh', ST['photo']), ('whisky/stamp', BW('photo', 0) + 0.5), ('ping', BW('photo', 0) + 1.6),
       ('whoosh-short', BW('photo', 1)), ('whisky/stamp', BW('photo', 1) + 0.5), ('sparkle', BW('photo', 1) + 1.8),
       ('impact-bass-2', ST['shake'] + 0.4), ('whisky/glass_set', ST['shake'] + 0.8),
       ('whoosh', ST['acid']), *[('sake/fizz', BW('acid', 0) + 0.5)], ('ping', BW('acid', 0) + 1.6), ('whoosh-short', BW('acid', 1)), ('sake/fizz', BW('acid', 1) + 0.8), ('pop', BW('acid', 1) + 0.5), ('pop', BW('acid', 1) + 1.6),
       ('whoosh', ST['pair']), ('pop', BW('pair', 0) + 1.6), ('pop', BW('pair', 0) + 1.8), ('sake/ding', BW('pair', 0) + 2.2),
       ('riser', BW('pair', 1) + 0.3), ('whisky/glass_set', BW('pair', 1) + 1.1), ('pop', BW('pair', 1) + 1.7), ('pop', BW('pair', 1) + 1.9),
       ('whoosh', ST['table']), *[('whisky/tap', ST['table'] + 0.2 + k * 0.2) for k in range(7)], ('pop', BW('table', 1) + 0.1),
       ('whoosh', ST['outro'])]
SFX += [('whoosh-short', BW('outro', 1)), ('whisky/coin', BW('outro', 1) + APP_FREEZE + 0.1)]
SFX += ([('click', ST['outro'] + 1.0), ('sparkle', ST['outro'] + 1.05), ('click', ST['outro'] + 1.8), ('whisky/coin', ST['outro'] + 2.05)] if V == 'Y'
        else [('click-soft', ST['outro'] + 0.5), ('whisky/swish', ST['outro'] + 1.0), ('sake/ding', ST['outro'] + 1.7)])
PEAK = {'pop': 0.119, 'click-soft': 0.072, 'click': 0.072, 'impact-bass-2': 0.126, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.0, 'sparkle': 0.025,
        'ping': 0.323, 'sake/fizz': 0.222, 'sake/ding': 0.001, 'whisky/barrel_knock': 0.001, 'whisky/coin': 0.0, 'whisky/glass_set': 0.004,
        'whisky/heavy': 0.004, 'whisky/stamp': 0.004, 'whisky/swish': 0.218, 'whisky/tap': 0.002}
LEN = {'pop': 0.72, 'click-soft': 0.37, 'click': 0.37, 'impact-bass-2': 2.0, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.5, 'sparkle': 1.0,
       'ping': 1.3, 'sake/fizz': 1.2, 'sake/ding': 1.2, 'whisky/barrel_knock': 0.57, 'whisky/coin': 0.97, 'whisky/glass_set': 0.5,
       'whisky/heavy': 0.7, 'whisky/stamp': 0.45, 'whisky/swish': 0.55, 'whisky/tap': 0.12}
VOL = {k: 0.4 for k in LEN} | {'riser': 0.3, 'impact-bass-2': 0.3, 'sake/fizz': 0.3, 'sparkle': 0.35, 'click-soft': 0.5, 'whisky/coin': 0.45}
hosts = '\n      '.join(f'<div id="{w}" data-composition-id="{w}" data-composition-src="compositions/{w}.html" data-start="{ST[w]}" data-duration="{SCN[w]}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:2"></div>' for w in ORDER)
vo_tags = '\n      '.join(f'<audio id="vo{c[3]["k"]:02d}" class="clip" src="{c[3]["file"]}" data-start="{round(ST[w] + c[1], 3)}" data-duration="{round(c[3]["end"] - c[3]["head"], 3)}" data-media-start="{c[3]["head"]}" data-track-index="3" data-volume="1"></audio>' for w in ORDER for c in CAP[w])
sfx_tags = '\n      '.join(f'<audio id="sfx{k:02d}" class="clip" src="assets/sfx/{f}.mp3" data-start="{max(0, round(t - PEAK[f] + 1 / 30, 3))}" data-duration="{LEN[f]}" data-track-index="{10 + k}" data-volume="{VOL[f]}"></audio>' for k, (f, t) in enumerate(SFX))
(root / 'index.html').write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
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
(root / f'timeline_{V}.json').write_text(json.dumps({'version': V, 'total': TOTAL, 'worlds': [{'id': w, 'start': ST[w], 'dur': SCN[w], 'beats': [c[3]['sid'] for c in CAP[w]]} for w in ORDER]}, ensure_ascii=False, indent=1), encoding='utf-8')
print(V, 'total', TOTAL, {w: (ST[w], SCN[w]) for w in ORDER})
