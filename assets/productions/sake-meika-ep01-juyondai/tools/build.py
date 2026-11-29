"""사케 명가 EP.01 주욘다이 — HyperFrames 장면 생성기.   python tools/build.py [--final]

디자인: 술째리고 '째리의 술 수업' 틀(남색 무대 + 주황 시리즈 띠 + 장 제목 + 카운터 뒤 째리 말풍선 자막 + 나무 카운터)을
그대로 잇고, 무대 칸(화면 y 440~1000)에 실물 사진 카드를 올린다.
시계는 내레이션: tools/tts.py 가 잰 문장 길이·단어 시각(assets/vo/vo.json) → 자막·화면 사건이 모두 그 시각에 걸린다.

--final 을 붙이지 않으면 화면 위쪽에 '검토용 · 사진 사용권 미확인' 표시가 붙는다(기본).
사진 사용권이 확인되기 전에는 --final 로 렌더하지 않는다(지시서 §4.1·§8).
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from script import SEGS
import jpfont

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
comp.mkdir(exist_ok=True)
FINAL = '--final' in sys.argv
JP_PKG = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--jp-font-pkg=')), None)

# ---------- 색(째리의 술 수업과 같은 값) ----------
NAVY, INK, CREAM, TOMATO, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A'
AMBER, SAL, WOOD_D = '#F0A93B', '#F2836B', '#8A4A26'
GOLD_T = '#E9C46A'

VO = json.loads((root / 'assets/vo/vo.json').read_text(encoding='utf-8'))
CUTS = json.loads((root / 'assets/img/cut/cuts.json').read_text(encoding='utf-8'))
assert len(VO) == len(SEGS), 'vo.json 이 대본과 다릅니다 — python tools/tts.py 다시'

# ---------- 시간표 ----------
FPS = 30
GAP = 0.27          # 같은 장면 안 문장 사이 숨(째리의 술 수업과 같음)
GAP_AFTER = {10: 0.75}  # 이 문장 뒤만 숨을 더 준다(마지막 문장 전 여운)
LEAD = {'s01': 0.25}  # 장면 첫 문장 전 여백(기본 0.15)
TAIL = {'s03': 0.5, 's09': 2.7}   # 장면 끝 여백(기본 0.1) — 마지막은 로고 1.5초 이상
# Edge 단어 경계 → 실제 발음: 문장마다 '첫 소리 시작(head+0.05) − 첫 단어 경계' 만큼 늦춘다.
# (고정 0.13초는 앞 무음이 긴 문장에서 자막을 0.2~0.3초 일찍 띄웠다 — 독립 검사 지적. 쉼표 뒤 무음 끝 대조: b02 0.12·b08 0.14 와 맞는다)
CAP_EARLY = 0.08    # 자막은 말보다 이만큼 먼저 뜬다

ORDER = []
for sid, _ in SEGS:
    if sid not in ORDER:
        ORDER.append(sid)
SEG = [None] * len(SEGS)  # k → dict(sid, g0, dur, head)
SCENE = {}         # sid → (start, dur)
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
    t = round(round(t * FPS) / FPS, 4)   # 장면 경계를 프레임에 맞춘다
    SCENE[sid] = (round(s0, 4), round(t - s0, 4))
TOTAL = round(t, 4)


def lag(k):
    return max(0.0, VO[k]['head'] + 0.05 - VO[k]['words'][0]['t'])


def C(k, i):
    """문장 k 의 자막 덩어리 i 가 말해지는 전역 시각."""
    return round(SEG[k]['g0'] + VO[k]['chunk_t'][i] + lag(k) - SEG[k]['head'], 3)


def W(k, word, nth=0):
    """문장 k 에서 word 를 포함하는 nth 번째 단어의 전역 시각."""
    hits = [w for w in VO[k]['words'] if word in w['text']]
    assert len(hits) > nth, (k, word, [w['text'] for w in VO[k]['words']])
    return round(SEG[k]['g0'] + hits[nth]['t'] + lag(k) - SEG[k]['head'], 3)


def END(k):
    return round(SEG[k]['g0'] + SEG[k]['dur'], 3)


# 자막(덩어리) 전역 목록: (sid, text, start, end)
CAPS = []
for k, (sid, chunks) in enumerate(SEGS):
    for i, text in enumerate(chunks):
        CAPS.append([sid, text, round(C(k, i) - CAP_EARLY, 3), None, k])
for a, b in zip(CAPS, CAPS[1:]):
    a[3] = b[2] if a[0] == b[0] else round(SCENE[a[0]][0] + SCENE[a[0]][1] - 0.02, 3)
CAPS[-1][3] = round(TOTAL - 2.45, 3)  # 마지막 자막은 로고가 뜨면 말풍선과 함께 내려간다(frame.html 과 같은 시각)

# ---------- 공통 CSS ----------
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }
    /*JPFONT*/"""

CSS = f"""
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {NAVY}; }}
    .jp {{ font-family: 'Noto Serif JP', 'Pretendard'; font-weight: 700; }}
    .stage {{ position: absolute; inset: 0; }}
    .capbox {{ position: absolute; left: 296px; width: 720px; top: 1052px; height: 176px; }}
    .captext {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-weight: 800; font-size: 42px; line-height: 1.42; letter-spacing: -0.02em; color: {NAVY}; opacity: 0; }}
    .captext b {{ font-weight: 800; }}
    .src {{ position: absolute; left: 84px; width: 912px; top: 1000px; text-align: right; }}
    .src span {{ display: inline-block; background: {YEL}; color: {NAVY}; font-weight: 600; font-size: 28px; padding: 2px 14px; border-radius: 8px; }}
    .photo {{ position: absolute; overflow: hidden; background: #fff; border: 8px solid #fff; border-radius: 10px; box-shadow: 0 16px 34px rgba(0,0,0,0.45); }}
    .photo .cam {{ position: absolute; left: 0; top: 0; transform-origin: 0 0; }}
    .photo .cam img {{ display: block; }}
    .hl {{ position: absolute; border-style: solid; border-color: {YEL}; border-radius: 6px; box-shadow: 0 0 0 3px rgba(14,21,37,0.7), 0 0 24px rgba(253,230,138,0.65); opacity: 0; }}
    .ptag {{ position: absolute; font-weight: 600; font-size: 28px; color: {CREAM}; background: rgba(14,21,37,0.86); padding: 3px 12px; border-radius: 8px; white-space: nowrap; }}
    .chip {{ position: absolute; display: inline-block; font-weight: 800; font-size: 36px; padding: 8px 22px; border-radius: 16px; border: 3px solid {INK}; white-space: nowrap; letter-spacing: -0.02em; opacity: 0; }}
    .c-yel {{ background: {YEL}; color: {NAVY}; }}
    .c-cream {{ background: {CREAM}; color: {NAVY}; }}
    .c-tom {{ background: {TOMATO}; color: #fff; }}
    .c-navy {{ background: {NAVY}; color: {CREAM}; border-color: {CREAM}; }}
    .c-dim {{ background: #D6DCE6; color: #4B5568; }}
    .year {{ position: absolute; font-family: 'Wanted Sans'; font-weight: 800; font-size: 150px; line-height: 1; color: {YEL}; letter-spacing: -0.04em; text-shadow: 0 6px 0 rgba(0,0,0,0.35); }}
    .card {{ position: absolute; background: {CREAM}; border: 4px solid {INK}; border-radius: 24px; box-shadow: 0 10px 0 rgba(0,0,0,0.25); }}
    .note {{ position: absolute; font-weight: 600; font-size: 28px; color: #C3CCDD; }}
    .lbl {{ position: absolute; font-weight: 800; font-size: 30px; color: {CREAM}; text-align: center; white-space: nowrap; }}
"""

KW = [('주욘다이', TOMATO), ('혼마루', '#B45309')]


def color_kw(text):
    for w, c in KW:
        text = text.replace(w, f'<b style="color:{c}">{w}</b>')
    return text.replace('\n', '<br>')


# ---------- 부품 ----------
def photo(pid, cut, x, y, w, h, focus=None, scale=None, tag=None, tagpos='bl', boxes=()):
    """실물 사진 카드. 안쪽 .cam 이 카메라(x·y·scale). 처음엔 cover 로 채우고 focus 를 가운데에.
    boxes: [(id, x, y, w, h, 굵기)] — 사진 원본 좌표의 강조 상자(실제 글자 위)."""
    cw, ch = CUTS[cut]['w'], CUTS[cut]['h']
    iw, ih = w - 16, h - 16
    s = scale or max(iw / cw, ih / ch)
    fx, fy = focus or (cw / 2, ch / 2)
    X, Y = cam_xy(iw, ih, cw, ch, fx, fy, s)
    PHOTOS[pid] = (iw, ih, cw, ch)
    bx = ''.join(f'<div id="{pid}-{b[0]}" class="hl" style="left:{b[1]}px;top:{b[2]}px;width:{b[3]}px;height:{b[4]}px;border-width:{b[5]}px"></div>' for b in boxes)
    tg = ''
    if tag:
        pos = {'bl': 'left:10px;bottom:10px', 'br': 'right:10px;bottom:10px', 'tl': 'left:10px;top:10px', 'tr': 'right:10px;top:10px'}[tagpos]
        tg = f'<div class="ptag" style="{pos}">{tag}</div>'
    INIT.append(f'tl.set("#{pid}-cam", {{ x: {X}, y: {Y}, scale: {s:.4f} }}, 0);')
    return (f'<div id="{pid}" class="photo" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<div id="{pid}-cam" class="cam" data-layout-allow-overflow style="width:{cw}px;height:{ch}px">'
            f'<img src="assets/img/cut/{cut}.jpg" width="{cw}" height="{ch}" alt="">{bx}</div>{tg}</div>')


def cam_xy(iw, ih, cw, ch, fx, fy, s):
    X, Y = iw / 2 - s * fx, ih / 2 - s * fy
    if s * cw >= iw:
        X = min(0, max(iw - s * cw, X))
    else:
        X = (iw - s * cw) / 2
    if s * ch >= ih:
        Y = min(0, max(ih - s * ch, Y))
    else:
        Y = (ih - s * ch) / 2
    return round(X, 1), round(Y, 1)


MAXZ = 1.0  # 원본 1px 을 화면 1px 넘게 늘리지 않는다(원본 픽셀 초과 확대 금지, 지시서 §4.4)


def cam(pid, fx, fy, s, t, dur=0.9, ease='power2.inOut'):
    iw, ih, cw, ch = PHOTOS[pid]
    assert s <= MAXZ, f'{pid} 확대 {s} > {MAXZ}(원본 픽셀 초과)'
    X, Y = cam_xy(iw, ih, cw, ch, fx, fy, s)
    return f'tl.to("#{pid}-cam", {{ x: {X}, y: {Y}, scale: {s}, duration: {dur}, ease: "{ease}" }}, {t:.3f});'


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


def hl(sel, t, hold=None):
    js = [f'tl.fromTo("{sel}", {{ opacity: 0, scale: 1.25 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)", transformOrigin: "50% 50%" }}, {t:.3f});']
    if hold:
        js.append(out(sel, t + hold, 0.2))
    return js


def year_roll(yid, frm, to, t, dur=0.7):
    """연도 숫자가 굴러가며 바뀐다(정수만, 지어낸 수 없음 — 두 연도 사이 표시)."""
    js = [f'tl.set("#{yid}", {{ opacity: 1 }}, {t:.3f});']
    n = abs(to - frm)
    steps = min(n, 14)
    for i in range(steps + 1):
        v = round(frm + (to - frm) * i / steps)
        js.append(f'tl.set("#{yid}-n", {{ textContent: "{v}" }}, {t + dur * i / steps:.3f});')
    js.append(f'tl.fromTo("#{yid}", {{ scale: 1.12 }}, {{ scale: 1, duration: 0.35, ease: "back.out(2)" }}, {t + dur:.3f});')
    return js


def line_draw(lid, t, dur=0.6):
    return f'tl.fromTo("#{lid}", {{ strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: {dur}, ease: "power2.out" }}, {t:.3f});'


# ---------- 장면 틀 ----------
PHOTOS, INIT, SFX = {}, [], []
SCENE_SRC = {}


def scene_html(sid, body, js, src=None):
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
    src_html = ''  # 운영자 결정(2026-11-29): 자막 위 출처 띠를 화면에서 뺀다. 출처는 게시 캡션·README
    stage_in = '' if sid == 's01' else f'tl.fromTo("#{sid}-stage", {{ opacity: 0, filter: "blur(10px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, 0);'
    stage_out = '' if sid == ORDER[-1] else f'tl.to("#{sid}-stage", {{ opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in" }}, {D - 0.16:.3f});'
    all_js = '\n    '.join(INIT + [stage_in] + js + cjs + [stage_out, f'tl.set({{}}, {{}}, {D});'])
    INIT.clear()
    return f"""<template>
  <style>{CSS}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <div id="{sid}-stage" class="stage">{body}
    {src_html}</div>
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

# ===================== s01 훅 — 실물 병 + 2025 성과, 기울어가던 양조장이 왕이 되기까지? =====================
sid, l = 's01', L('s01')
body = photo('h1', 'honmaru_bottle', 110, 448, 330, 548, scale=0.76, focus=(105, 350), tag='주욘다이 혼마루', tagpos='bl')
body += f'''<div id="s01-head" class="lbl" style="left:500px;top:470px;width:480px;font-size:34px;color:{GOLD_T}">The Sakenomy Award 2025</div>
  {chip('s01-r1', '브랜드 부문 <span style="color:#9A2E0A">1위</span>', 520, 540, 'c-cream', 44)}
  {chip('s01-r2', '양조장 부문 <span style="color:#9A2E0A">1위</span>', 520, 630, 'c-cream', 44)}
  <div id="s01-note" class="note" style="left:524px;top:722px">사케노미 앱 이용자 평가 기반</div>
  {chip('s01-q1', '기울어가던 양조장', 520, 800, 'c-dim', 38)}
  <svg id="s01-arr" style="position:absolute;left:640px;top:866px;width:80px;height:60px;opacity:0" viewBox="0 0 80 60"><path d="M40 4 L40 44 M22 28 L40 48 L58 28" fill="none" stroke="{YEL}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>
  {chip('s01-q2', '사케의 왕?', 560, 912, 'c-tom', 42)}'''
js = [f'tl.set(["#s01-head"], {{ opacity: 1 }}, 0);',
      pop('#s01-r1', 0.12), pop('#s01-r2', 0.42),
      f'tl.set("#s01-note", {{ opacity: 1 }}, 0.6);',
      f'tl.to("#h1-cam", {{ scale: 0.80, x: "-=6", duration: {SCENE[sid][1]:.2f}, ease: "none" }}, 0);',
      fade_in('#s01-q1', l(W(0, '기울어가던'))),
      f'tl.to(["#s01-r1", "#s01-r2"], {{ opacity: 0.8, duration: 0.3 }}, {l(W(0, "기울어가던")):.3f});',
      f'tl.fromTo("#s01-arr", {{ opacity: 0, y: -14 }}, {{ opacity: 1, y: 0, duration: 0.3 }}, {l(C(0, 1)):.3f});',
      pop('#s01-q2', l(W(0, '왕이')), -3)]
sfx('pop', W(0, '왕이'))
sfx('click-soft', 0.12 + 0.0); sfx('click-soft', 0.42)
out_html[sid] = scene_html(sid, body, js)

# ===================== s02 1993 — 경영 악화, 도지 은퇴, 24세 후계자 =====================
sid, l = 's02', L('s02')
KURA = f'''<svg id="s02-kura" style="position:absolute;left:116px;top:680px;width:360px;height:270px;opacity:0" viewBox="0 0 400 300">
    <path d="M20 120 L200 40 L380 120 Z" fill="#2B2B33" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
    <rect x="50" y="118" width="300" height="160" fill="{CREAM}" stroke="{INK}" stroke-width="6"/>
    <rect x="50" y="228" width="300" height="50" fill="#3A4256"/>
    <path d="M50 228 L350 228" stroke="{INK}" stroke-width="5"/>
    <rect x="170" y="170" width="60" height="108" fill="#6B4423" stroke="{INK}" stroke-width="5"/>
    <circle cx="200" cy="96" r="22" fill="#9A6334" stroke="{INK}" stroke-width="5"/>
  </svg>'''
PIN = f'<svg id="s02-pin" style="position:absolute;left:100px;top:604px;width:48px;height:64px;opacity:0" viewBox="0 0 56 74"><path d="M28 70 C10 44 4 34 4 26 A24 24 0 0 1 52 26 C52 34 46 44 28 70 Z" fill="{TOMATO}" stroke="{INK}" stroke-width="4"/><circle cx="28" cy="26" r="9" fill="{CREAM}"/></svg>'
body = f'''<div id="s02-y" class="year" style="left:90px;top:440px;opacity:0"><span id="s02-y-n">2025</span></div>
  {PIN}<div id="s02-pref" class="lbl" style="left:156px;top:612px;text-align:left;opacity:0">야마가타현</div>
  {KURA}
  <div id="s02-kn" class="lbl" style="left:96px;top:944px;width:400px;opacity:0">다카기 주조</div>
  {chip('s02-c1', '실적 하락 <span style="color:' + TOMATO + '">↓</span>', 560, 520, 'c-cream', 38)}
  {chip('s02-c2', '양조 책임자 은퇴', 560, 610, 'c-cream', 38)}
  <div id="s02-p" class="card" style="left:560px;top:710px;width:420px;height:210px;opacity:0">
    <svg style="position:absolute;left:22px;top:30px;width:120px;height:150px" viewBox="0 0 120 150"><circle cx="60" cy="44" r="32" fill="{NAVY}"/><path d="M8 146 C8 96 32 84 60 84 C88 84 112 96 112 146 Z" fill="{NAVY}"/></svg>
    <div style="position:absolute;left:158px;top:28px;font-weight:800;font-size:34px;color:{TOMATO}">24세 후계자</div>
    <div style="position:absolute;left:158px;top:84px;font-weight:800;font-size:40px;line-height:1.2;color:{NAVY}">다카기<br>아키쓰나</div>
  </div>
  {chip('s02-c3', '직접 양조 시작', 600, 934, 'c-tom', 38)}'''
js = year_roll('s02-y', 2025, 1993, 0.05, 0.6) + [
    pop('#s02-pin', l(W(1, '야마가타현'))), fade_in('#s02-pref', l(W(1, '야마가타현')), 20),
    fade_in('#s02-kura', l(W(1, '다카기')), 30), fade_in('#s02-kn', l(W(1, '주조')), 20),
    slide_in('#s02-c1', l(W(2, '악화되고')), 120),
    slide_in('#s02-c2', l(W(2, '책임자마저')), 120),
    fade_in('#s02-p', l(C(2, 1))),
    pop('#s02-c3', l(W(2, '직접')), -3)]
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('pop', W(1, '야마가타현')); sfx('click-soft', W(2, '악화되고')); sfx('click-soft', W(2, '책임자마저'))
sfx('pop', W(2, '직접'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s03 淡麗辛口 → 芳醇旨口 =====================
sid, l = 's03', L('s03')
RICE = f'''<svg id="s03-rice" style="position:absolute;left:640px;top:650px;width:260px;height:148px;opacity:0" viewBox="0 0 300 170">
    <path class="st" d="M110 70 C96 50 124 40 110 18" fill="none" stroke="#9AA6BF" stroke-width="7" stroke-linecap="round"/>
    <path class="st" d="M150 66 C136 46 164 36 150 10" fill="none" stroke="#9AA6BF" stroke-width="7" stroke-linecap="round"/>
    <path class="st" d="M190 70 C176 50 204 40 190 18" fill="none" stroke="#9AA6BF" stroke-width="7" stroke-linecap="round"/>
    <ellipse cx="150" cy="96" rx="104" ry="22" fill="#FFFFFF" stroke="{INK}" stroke-width="5"/>
    <path d="M46 96 C52 150 248 150 254 96 Z" fill="#8E2A14" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    {''.join(f'<ellipse cx="{x}" cy="{y}" rx="9" ry="5" fill="#FFF" stroke="#D7D2C6" stroke-width="2"/>' for x, y in [(96, 92), (122, 86), (150, 84), (178, 86), (204, 92), (110, 98), (138, 96), (166, 96), (194, 98)])}
  </svg>'''
body = f'''<div id="s03-L" class="card" style="left:70px;top:450px;width:440px;height:520px;opacity:0">
    <div style="position:absolute;left:0;right:0;top:22px;text-align:center;font-weight:700;font-size:28px;color:#4B5568">당시 '고급'의 기준</div>
    <div style="position:absolute;left:0;right:0;top:66px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:84px;color:{NAVY}">드라이</div>
    <div style="position:absolute;left:0;right:0;top:172px;text-align:center;font-weight:700;font-size:28px;color:#6B7583">카라구치</div>
  </div>
  {chip('s03-l1', '깔끔함', 130, 700, 'c-cream', 38)}{chip('s03-l2', '드라이', 300, 700, 'c-cream', 38)}
  {chip('s03-l3', '고급 사케의 대명사', 110, 820, 'c-navy', 34)}
  <div id="s03-R" class="card" style="left:570px;top:450px;width:440px;height:520px;opacity:0;border-color:{TOMATO}">
    <div style="position:absolute;left:0;right:0;top:22px;text-align:center;font-weight:700;font-size:28px;color:{TOMATO}">다카기의 선택</div>
    <div style="position:absolute;left:0;right:0;top:66px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:84px;color:{TOMATO}">풍미</div>
  </div>
  {RICE}
  {chip('s03-r1', '갓 찐 쌀의 향', 640, 808, 'c-yel', 36)}
  {chip('s03-r2', '단맛', 620, 892, 'c-yel', 36)}{chip('s03-r3', '감칠맛', 770, 892, 'c-yel', 36)}
  <svg id="s03-x" style="position:absolute;left:70px;top:450px;width:440px;height:520px;opacity:0" viewBox="0 0 440 520"><rect x="4" y="4" width="432" height="512" rx="22" fill="rgba(31,42,68,0.55)"/></svg>'''
t_hjm = l(W(4, '하지만'))
js = [fade_in('#s03-L', l(C(3, 0))), pop('#s03-l1', l(W(3, '깔끔하고'))), pop('#s03-l2', l(W(3, '드라이한'))),
      fade_in('#s03-l3', l(C(3, 1)), 20),
      f'tl.set("#s03-x", {{ opacity: 0 }}, 0);', f'tl.to("#s03-x", {{ opacity: 1, duration: 0.3 }}, {t_hjm:.3f});',
      slide_in('#s03-R', t_hjm, 140),
      fade_in('#s03-rice', l(W(4, '찐')), 20),
      f'tl.fromTo("#s03-rice .st", {{ y: 6, opacity: 0.3 }}, {{ y: -8, opacity: 1, duration: 0.9, ease: "sine.inOut", stagger: 0.12 }}, {l(W(4, "찐")):.3f});',
      pop('#s03-r1', l(W(4, '향과'))), pop('#s03-r2', l(W(4, '단맛'))), pop('#s03-r3', l(W(4, '감칠맛을'))),
      f'tl.to("#s03-R", {{ scale: 1.03, duration: 0.25, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "50% 50%" }}, {l(W(4, "담기로")):.3f});']
sfx('pop', W(3, '깔끔하고')); sfx('pop', W(3, '드라이한')); sfx('whoosh', W(4, '하지만'))
sfx('pop', W(4, '향과')); sfx('pop', W(4, '단맛')); sfx('pop', W(4, '감칠맛을'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s04 1994 — 첫 제품 4종, 中取り·無濾過 =====================
sid, l = 's04', L('s04')
t6 = l(C(6, 0))
body = f'''<div id="s04-y" class="year" style="left:80px;top:436px;font-size:120px;opacity:0"><span id="s04-y-n">1993</span></div>'''
body += photo('p13', 'lineup2013', 570, 448, 430, 548, scale=0.56, focus=(400, 560), tag='2013년 촬영', tagpos='bl',
              boxes=[('b1', 300, 515, 200, 345, 7)])
body += f'''{chip('s04-c1', '첫 작품', 90, 600, 'c-cream', 40)}
  <div id="s04-nk" class="lbl" style="left:90px;top:680px;text-align:left;font-size:40px;line-height:1.3;opacity:0">나카도리 준마이<br>무로카</div>
  {chip('s04-c2', '네 가지 사케 · 큰 인기', 80, 830, 'c-tom', 36)}'''
body += photo('pl', 'nakadori_label', 70, 448, 420, 548, scale=0.68, focus=(250, 420), tag='현대 사진 · 1994년 당시 아님', tagpos='bl',
              boxes=[('b1', 392, 88, 72, 178, 7), ('b2', 22, 228, 92, 344, 7)])
PRESS = f'''<div id="s04-dg" class="card" style="left:520px;top:448px;width:490px;height:400px;opacity:0">
    <div style="position:absolute;left:24px;top:18px;font-weight:800;font-size:30px;color:{NAVY}">술을 짤 때</div>
    {''.join(f'<div id="s04-seg{i}" style="position:absolute;left:28px;top:{78 + i * 74}px;width:300px;height:62px;border-radius:12px;border:3px solid {INK};background:{bg};display:flex;align-items:center;justify-content:center;font-weight:800;font-size:30px;color:{fg}">{t}</div>'
              for i, (t, bg, fg) in enumerate([('초반', '#E5E7EB', '#6B7583'), ('중간', YEL, NAVY), ('후반', '#E5E7EB', '#6B7583')]))}
    <div id="s04-pick" style="position:absolute;left:338px;top:158px;font-weight:800;font-size:30px;white-space:nowrap;color:{TOMATO};opacity:0">← 나카도리</div>
    <div id="s04-flt" style="position:absolute;left:28px;top:312px;width:440px;height:66px;border-radius:12px;border:3px dashed #9AA6BF;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:30px;color:#6B7583;opacity:0">추가 여과 <span style="color:{TOMATO};margin-left:12px">생략</span>&nbsp;=&nbsp;<span style="color:{NAVY}">무로카</span></div>
  </div>
  {chip('s04-t1', '과일 같은 향', 540, 868, 'c-yel', 34)}{chip('s04-t2', '단맛·감칠맛', 790, 868, 'c-yel', 34)}
  {chip('s04-t3', '깔끔한 뒷맛', 650, 940, 'c-cream', 34)}
  <div id="s04-nt" class="note" style="left:520px;top:418px;opacity:0">※ 나카도리 준마이 무로카 제품의 공정 설명</div>'''
body += PRESS
js = year_roll('s04-y', 1993, 1994, 0.05, 0.25) + [
    fade_in('#p13', 0.1, 30),
    pop('#s04-c1', l(W(5, '첫'))),
    fade_in('#s04-nk', l(W(5, '나카도리')), 20),
] + hl('#p13-b1', l(W(5, '나카도리'))) + [
    cam('p13', 400, 690, 0.86, l(W(5, '나카도리')) + 0.1, 1.0),
    pop('#s04-c2', l(C(5, 1))),
    # 문장 6: 라벨 확대 + 공정 도식
    out(['#s04-y', '#s04-c1', '#s04-nk', '#s04-c2', '#p13'], t6 - 0.25, 0.22),
    f'tl.set("#pl", {{ opacity: 0 }}, 0);', fade_in('#pl', t6 - 0.05, 30),
    cam('pl', 428, 180, 1.0, t6 + 0.15, 0.9),
    fade_in('#s04-dg', t6 + 0.05, 30), f'tl.set("#s04-nt", {{ opacity: 1 }}, {t6 + 0.3:.3f});',
    f'tl.fromTo(["#s04-seg0", "#s04-seg1", "#s04-seg2"], {{ x: -30, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.3, stagger: 0.1, ease: "power2.out" }}, {t6 + 0.05:.3f});',
    f'tl.to(["#s04-seg0", "#s04-seg2"], {{ opacity: 0.55, duration: 0.25 }}, {l(W(6, "중간")) + 0.2:.3f});',
    f'tl.fromTo("#s04-seg1", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.3, ease: "back.out(2)", transformOrigin: "50% 50%" }}, {l(W(6, "중간")):.3f});',
    fade_in('#s04-pick', l(W(6, '선별하고')), 0),
] + hl('#pl-b1', l(W(6, '선별하고'))) + [
    cam('pl', 70, 400, 1.0, l(W(6, '추가')) - 0.1, 0.8),
    fade_in('#s04-flt', l(W(6, '추가')), 16),
] + hl('#pl-b2', l(W(6, '생략한'))) + [
    cam('pl', 250, 420, 0.68, l(W(6, '과일처럼')) - 0.1, 0.9),
    pop('#s04-t1', l(W(6, '과일처럼'))), pop('#s04-t2', l(W(6, '단맛과'))), pop('#s04-t3', l(W(6, '뒷맛은')))]
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('click-soft', W(5, '나카도리')); sfx('pop', C(5, 1))
sfx('whoosh', C(6, 0)); sfx('click-soft', W(6, '중간')); sfx('click-soft', W(6, '생략한'))
sfx('pop', W(6, '과일처럼')); sfx('pop', W(6, '단맛과')); sfx('pop', W(6, '뒷맛은'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s06 1996 — ふなくち + 술쌀별 純米吟醸 =====================
sid, l = 's06', L('s06')
t8b = l(C(8, 0))
body = f'''<div id="s06-y" class="year" style="left:80px;top:436px;font-size:120px;opacity:0"><span id="s06-y-n">1994</span></div>
  <div id="s06-fk" class="card" style="left:540px;top:452px;width:460px;height:190px;opacity:0">
    <div style="position:absolute;left:24px;top:16px;font-weight:700;font-size:28px;color:{TOMATO}">갓 짜낸 생주</div>
    <div style="position:absolute;left:24px;top:54px;font-family:'Wanted Sans';font-weight:800;font-size:62px;color:{NAVY}">후나쿠치</div>
    <div style="position:absolute;left:24px;top:138px;font-weight:600;font-size:28px;color:#6B7583">후에 '후나다레'로 이름을 바꿈</div>
  </div>'''
CARDS = [('ya', 'yamada', '', '야마다니시키', 80, -6, (400, 520)), ('om', 'omachi', '', '오마치', 390, 0, (250, 400)), ('ai', 'aiyama', '', '아이야마', 700, 6, (455, 560))]
for pid, cut, jp, ko, x, rot, foc in CARDS:
    body += photo(pid, cut, x, 640, 300, 330, focus=foc, scale={'yamada': 0.42, 'omachi': 0.62, 'aiyama': 0.36}[cut])
    body += f'<div id="{pid}-n" class="chip c-cream" style="left:{x + 150}px;top:930px;font-size:32px">{ko}</div>'
    INIT.append(f'tl.set("#{pid}-n", {{ xPercent: -50 }}, 0);')
body += f'''{chip('s06-c1', '술쌀별 준마이긴죠 시리즈', 540, 562, 'c-tom', 34)}
  <div id="s06-rt" class="note" style="left:96px;top:574px;opacity:0">현대 라벨 · 참고 이미지</div>'''
body += photo('p03', 'lineup2003', 70, 448, 940, 548, scale=0.6, focus=(950, 650), tag='2003년 촬영 라인업', tagpos='bl',
              boxes=[('b1', 596, 536, 208, 268, 6), ('b2', 796, 540, 228, 330, 6), ('b3', 1026, 554, 228, 312, 6)])
body += f'''{chip('s06-n2', '아이야마', 527, 880, 'c-cream', 30, True)}
  {chip('s06-n3', '야마다니시키', 735, 880, 'c-cream', 30, True)}
  {chip('s06-c2', '쌀의 개성으로 고르는 재미', 540, 470, 'c-yel', 34, True)}'''
js = year_roll('s06-y', 1994, 1996, 0.05, 0.3) + [
    slide_in('#s06-fk', l(W(7, '갓')), 140),
    f'tl.set("#s06-rt", {{ opacity: 1 }}, {l(W(7, "야마다니시키")):.3f});']
for (pid, cut, jp, ko, x, rot, foc), wd in zip(CARDS, ['야마다니시키', '오마치', '아이야마']):
    tt = l(W(7, wd))
    js += [f'tl.fromTo("#{pid}", {{ y: 160, opacity: 0, rotation: 0 }}, {{ y: 0, opacity: 1, rotation: {rot}, duration: 0.45, ease: "back.out(1.4)" }}, {tt:.3f});',
           pop(f'#{pid}-n', tt + 0.15),
           f'tl.to("#{pid}-cam", {{ scale: "+=0.03", duration: 2.5, ease: "none" }}, {tt:.3f});']
    sfx('pop', W(7, wd))
js += [
    f'tl.to("#s06-fk", {{ x: 160, opacity: 0, duration: 0.3, ease: "power2.in" }}, {l(W(7, "술쌀별")) - 0.1:.3f});',
    pop('#s06-c1', l(W(7, '술쌀별'))),
    # 문장 11: 같은 시대 실제 라인업에서 색이 다른 라벨
    out(['#s06-y', '#s06-c1', '#s06-rt'] + [f'#{c[0]}' for c in CARDS] + [f'#{c[0]}-n' for c in CARDS], t8b - 0.25, 0.22),
    f'tl.set("#p03", {{ opacity: 0 }}, 0);', fade_in('#p03', t8b - 0.05, 30),
    cam('p03', 925, 700, 0.84, t8b + 0.1, 1.0),
] + hl('#p03-b1', l(W(8, '색의'))) + hl('#p03-b2', l(W(8, '색의')) + 0.15) + hl('#p03-b3', l(W(8, '색의')) + 0.3) + [
    pop('#s06-n2', l(W(8, '라벨을'))), pop('#s06-n3', l(W(8, '라벨을')) + 0.12),
    f'tl.to("#p03", {{ scale: 1.02, duration: 3.0, ease: "none", transformOrigin: "50% 50%" }}, {l(C(8, 1)):.3f});',
    pop('#s06-c2', l(W(8, '고르는')))]
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('pop', W(7, '갓')); sfx('pop', W(7, '술쌀별')); sfx('whoosh', C(8, 0))
sfx('click-soft', W(8, '색의')); sfx('pop', W(8, '고르는'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s08 통념을 깨고 — 지콘·히로키 같은 새 세대 양조가를 자극(영향, 계열 아님) =====================
sid, l = 's08', L('s08')
body = photo('h8', 'honmaru_bottle', 410, 600, 260, 380, scale=0.52, focus=(105, 350), tag='주욘다이', tagpos='bl')
body += photo('jk', 'jikon', 80, 630, 260, 340, scale=0.72, focus=(120, 225), tag='지콘 · 현대 사진', tagpos='bl')
body += photo('hk', 'hiroki_bottle', 740, 630, 260, 340, scale=0.48, focus=(102, 340), tag='히로키 · 현대 사진', tagpos='br')
body += f'''<div id="s08-old" class="card" style="left:70px;top:462px;width:300px;height:140px;opacity:0">
    <div style="position:absolute;left:0;right:0;top:12px;text-align:center;font-weight:700;font-size:28px;color:#4B5568">당시 고급 =</div>
    <div style="position:absolute;left:0;right:0;top:46px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:64px;color:{NAVY}">드라이</div>
  </div>
  <svg id="s08-crk" style="position:absolute;left:70px;top:462px;width:300px;height:140px;opacity:0" viewBox="0 0 300 140"><path d="M150 0 L134 36 L162 66 L140 102 L156 140" fill="none" stroke="{TOMATO}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/></svg>
  {chip('s08-c1', '맛의 통념을 깨다', 410, 478, 'c-tom', 36)}
  <svg style="position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none" viewBox="0 0 1080 1920">
    <path id="s08-l1" d="M410 800 L340 800" fill="none" stroke="{YEL}" stroke-width="8" stroke-dasharray="0.25 0.18" pathLength="1" stroke-linecap="round" opacity="0"/>
    <path id="s08-l2" d="M670 800 L740 800" fill="none" stroke="{YEL}" stroke-width="8" stroke-dasharray="0.25 0.18" pathLength="1" stroke-linecap="round" opacity="0"/>
  </svg>
  {chip('s08-c2', '새로운 세대 양조가', 540, 552, 'c-yel', 34, True)}
  {chip('s08-c3', '자기만의 술', 540, 552, 'c-yel', 34, True)}
  <div id="s08-nt" class="note" style="left:0;width:1080px;text-align:center;top:984px;opacity:0">※ 영향을 준 관계 · 같은 회사·레시피 공유 아님</div>'''
t_jk, t_hk = l(W(9, '지콘')), l(W(9, '히로키'))
js = [fade_in('#h8', 0.05, 30),
      fade_in('#s08-old', 0.1, 20),
      f'tl.fromTo("#s08-crk", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.2, ease: "power4.in" }}, {l(W(9, "깨고")):.3f});',
      f'tl.to("#s08-old", {{ rotation: -4, y: 10, duration: 0.25, ease: "power2.out" }}, {l(W(9, "깨고")) + 0.15:.3f});',
      pop('#s08-c1', l(W(9, '깨고')) + 0.1, 2),
      f'tl.fromTo("#jk", {{ x: -80, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "expo.out" }}, {t_jk:.3f});',
      f'tl.fromTo("#s08-l1", {{ opacity: 0, strokeDashoffset: 0 }}, {{ opacity: 1, strokeDashoffset: -0.86, duration: 1.4, ease: "none" }}, {t_jk + 0.1:.3f});',
      f'tl.fromTo("#hk", {{ x: 80, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "expo.out" }}, {t_hk:.3f});',
      f'tl.fromTo("#s08-l2", {{ opacity: 0, strokeDashoffset: 0 }}, {{ opacity: 1, strokeDashoffset: -0.86, duration: 1.4, ease: "none" }}, {t_hk + 0.1:.3f});',
      f'tl.set("#s08-nt", {{ opacity: 1 }}, {t_jk + 0.2:.3f});',
      pop('#s08-c2', l(W(9, '새로운'))),
      out('#s08-c2', l(W(9, '자기만의')) - 0.12, 0.12),
      pop('#s08-c3', l(W(9, '자기만의'))),
      f'tl.to("#h8", {{ scale: 1.05, duration: 0.3, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "50% 50%" }}, {l(W(9, "자극한")):.3f});']
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('impact-bass-2', W(9, '깨고') + 0.1, 0.25)
sfx('pop', W(9, '지콘')); sfx('pop', W(9, '히로키')); sfx('pop', W(9, '새로운')); sfx('pop', W(9, '자기만의'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s09 2025 다시 1위 + 마무리 + 로고 =====================
sid, l = 's09', L('s09')
t17 = l(C(11, 0))
body = photo('h9', 'honmaru_bottle', 110, 448, 330, 548, scale=0.76, focus=(105, 350), tag='주욘다이 혼마루', tagpos='bl')
body += f'''<div id="s09-y" class="year" style="left:520px;top:440px;font-size:130px;opacity:0"><span id="s09-y-n">1994</span></div>
  <div id="s09-head" class="lbl" style="left:500px;top:600px;width:480px;font-size:32px;color:{GOLD_T};opacity:0">The Sakenomy Award 2025</div>
  {chip('s09-r1', '브랜드 부문 <span style="color:#9A2E0A">1위</span>', 520, 660, 'c-cream', 44)}
  {chip('s09-r2', '양조장 부문 <span style="color:#9A2E0A">1위</span>', 520, 750, 'c-cream', 44)}
  <div id="s09-note" class="note" style="left:524px;top:842px;line-height:1.35;opacity:0">사케노미 앱 이용자 평가 기반<br>(2024.11.1~2025.10.31)</div>
  <div id="s09-end" style="position:absolute;left:0;top:448px;width:1080px;height:548px;opacity:0">
    <div style="position:absolute;left:0;right:0;top:120px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:72px;color:{CREAM};letter-spacing:-0.03em">사케의 기준을 바꾼 술</div>
    <div style="position:absolute;left:0;right:0;top:220px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:120px;letter-spacing:-0.04em;color:{GOLD_T}">주욘다이</div>
  </div>
  <div id="s09-logo" style="position:absolute;left:0;top:448px;width:1080px;height:548px;opacity:0">
    <img src="assets/brand/sooljjerigo-logo-dark.png" style="position:absolute;left:406px;top:150px;width:268px;height:84px" alt="술째리고">
    <div style="position:absolute;left:0;right:0;top:262px;text-align:center;font-weight:700;font-size:34px;color:{CREAM}">사케 명가 EP.01 · 주욘다이</div>
    <div style="position:absolute;left:0;right:0;top:330px;text-align:center;font-weight:600;font-size:28px;color:#C3CCDD">다음 편 · 지콘</div>
  </div>'''
t_logo = round(SCENE[sid][1] - 2.4, 3)
js = [fade_in('#h9', 0.05, 30)] + year_roll('s09-y', 1994, 2025, l(W(10, '30년이')), 0.9) + [
    f'tl.set(["#s09-head", "#s09-note"], {{ opacity: 1 }}, {l(W(10, "사케노미의")) - 0.2:.3f});',
    pop('#s09-r1', l(W(10, '브랜드와'))), pop('#s09-r2', l(W(10, '양조장'))),
    f'tl.to(["#s09-r1", "#s09-r2"], {{ scale: 1.08, duration: 0.22, yoyo: true, repeat: 1, ease: "power2.out", stagger: 0.12 }}, {l(W(10, "1위에")):.3f});',
    # 마지막 문장: 기준을 바꾼 술
    out(['#s09-y', '#s09-head', '#s09-r1', '#s09-r2', '#s09-note'], t17 - 0.25, 0.22),
    f'tl.to("#h9", {{ x: -500, opacity: 0, duration: 0.4, ease: "power2.in" }}, {t17 - 0.25:.3f});',
    f'tl.fromTo("#s09-end", {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "expo.out" }}, {t17:.3f});',
    out('#s09-end', t_logo - 0.22, 0.2),
    f'tl.fromTo("#s09-logo", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "expo.out" }}, {t_logo:.3f});']
sfx('riser', W(10, '30년이') - 0.6, 0.25); sfx('pop', W(10, '브랜드와')); sfx('pop', W(10, '양조장'))
sfx('whoosh', C(11, 0)); sfx('click-soft', SCENE[sid][0] + t_logo)
out_html[sid] = scene_html(sid, body, js)

# ---------- 고정 틀 ----------
SERIES = '술째리고 사케 명가 EP.01'
CHAPTERS = [
    ('s01', f'주욘다이 <span class="jp" style="color:{GOLD_T}">十四代</span>'),
    ('s02', '<span style="color:#FDE68A">1993</span> 기울어가던 양조장'),
    ('s03', '드라이 <span class="vs">vs</span> 풍미'),
    ('s04', '<span style="color:#FDE68A">1994</span> 첫 작품'),
    ('s06', '<span style="color:#FDE68A">1996</span> 술쌀별 시리즈'),
    ('s08', '주욘다이가 남긴 것'),
    ('s09', '<span style="color:#FDE68A">2025</span> 다시 1위'),
]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{h}</div>' for k, (s, h) in enumerate(CHAPTERS))
ch_js = []
for k, (s, h) in enumerate(CHAPTERS):
    st = SCENE[s][0]
    if k > 0:
        ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {st + 0.05:.3f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {SCENE[CHAPTERS[k + 1][0]][0] - 0.14:.3f});')
# 마지막 문장에서 장 제목을 내린다(가운데 큰 문구와 겹치지 않게)
ch_js.append(f'tl.to("#fr-ch{len(CHAPTERS) - 1}", {{ opacity: 0, duration: 0.2 }}, {C(11, 0) - 0.25:.3f});')
HOPS = sorted({round(c[2] + CAP_EARLY, 2) for c in CAPS[1:]} | {0.3})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
BIG_HOP = W(9, '깨고') + 0.1
counter_grain = ''.join(f'<path d="M0 {y} C300 {y - 10} 700 {y + 12} 1080 {y - 4}" fill="none" stroke="#6E3A1C" stroke-width="5"/>' for y in (90, 170, 260, 360, 470))
WM = '' if FINAL else f'<div id="fr-wm" data-layout-ignore style="position:absolute;left:0;right:0;top:214px;text-align:center"><span style="display:inline-block;font-weight:700;font-size:28px;color:{INK};background:{YEL};border-radius:8px;padding:3px 14px;opacity:0.9">검토용 렌더 · 제품 사진 사용권 미확인 · 공개 금지</span></div>'
frame = f"""<template>
  <style>
    {FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: 'Pretendard'; color: {CREAM};
             background: radial-gradient(circle at 50% 38%, #2E3D62 0%, {NAVY} 58%, #172036 100%); }}
    .jp {{ font-family: 'Noto Serif JP', 'Pretendard'; font-weight: 700; }}
    #fr-badgebox {{ position: absolute; left: 0; right: 0; top: 274px; text-align: center; }}
    #fr-badge {{ display: inline-block; font-weight: 700; font-size: 30px; color: #fff; background: {TOMATO}; border-radius: 999px; padding: 6px 24px; }}
    .ch {{ position: absolute; left: 0; right: 0; top: 326px; text-align: center; font-family: 'Wanted Sans'; font-weight: 800; font-size: 76px; line-height: 1.1; letter-spacing: -0.035em; color: {CREAM}; opacity: 0; white-space: nowrap; }}
    #fr-ch0 {{ opacity: 1; }}
    .ch .vs {{ font-size: 54px; color: #C3CCDD; }}
    #fr-jjeri {{ position: absolute; left: 34px; top: 1084px; width: 218px; }}
    #fr-bubble {{ position: absolute; left: 262px; top: 1040px; width: 754px; height: 200px; background: {CREAM}; border: 5px solid {INK}; border-radius: 30px; box-shadow: 0 8px 0 rgba(0,0,0,0.25); }}
    #fr-tail {{ position: absolute; left: 224px; top: 1114px; width: 44px; height: 52px; }}
    #fr-counter {{ position: absolute; left: 0; top: 1330px; width: 1080px; height: 590px; }}
    #fr-handle {{ position: absolute; left: 0; right: 0; top: 1376px; text-align: center; font-weight: 700; font-size: 32px; color: #F6D9B8; opacity: 0.85; }}
  </style>
  <div id="root" data-composition-id="frame" data-width="1080" data-height="1920">
    <div id="fr-badgebox"><span id="fr-badge">{SERIES}</span></div>
    {WM}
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
    tl.to(["#fr-bubble", "#fr-tail"], {{ opacity: 0, duration: 0.25 }}, {TOTAL - 2.45:.3f});
    tl.set({{}}, {{}}, {TOTAL});
    window.__timelines["frame"] = tl;
  </script>
</template>
"""
out_html['frame'] = frame

# ---------- 일본어 글꼴(필요한 조각만) ----------
font_css = ''
jp_dir = root / 'assets/fonts/jp'
chars = jpfont.jp_chars(''.join(out_html.values()))
if JP_PKG:
    font_css, used = jpfont.build(JP_PKG, chars)
    (jp_dir / 'jp.css').write_text(font_css, encoding='utf-8')
    print('일본어 글꼴 조각', len(used), '개, 글자', len(chars))
else:
    assert (jp_dir / 'jp.css').exists(), '일본어 글꼴이 없습니다 — --jp-font-pkg=<@fontsource/noto-serif-jp 풀린 폴더> 로 한 번 실행'
    font_css = (jp_dir / 'jp.css').read_text(encoding='utf-8')
for name, h in out_html.items():
    (comp / f'{name}.html').write_text(h.replace('/*JPFONT*/', font_css), encoding='utf-8')

# ---------- 소리 ----------
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'impact-bass-1': 0.073, 'impact-bass-2': 0.073, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.2, 'whoosh-cinematic': 0.5}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'impact-bass-1': 2.1, 'impact-bass-2': 2.0, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.6, 'whoosh-cinematic': 1.5}
VOL = {'pop': 0.40, 'click-soft': 0.45, 'impact-bass-1': 0.35, 'impact-bass-2': 0.3, 'whoosh': 0.32, 'whoosh-short': 0.32, 'riser': 0.25, 'whoosh-cinematic': 0.3}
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
      <audio id="bgm" class="clip" src="assets/bgm/bed.mp3" data-start="0" data-duration="{TOTAL}" data-media-start="0" data-track-index="9" data-volume="0.16" data-fade-in="0.3" data-fade-out="2.0"></audio>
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
(root / 'deliver/juyondai_ep01.srt').write_text(srt, encoding='utf-8')
(root / 'timeline.json').write_text(json.dumps({
    'total': TOTAL, 'fps': FPS, 'gap': GAP, 'lag': {k: round(lag(k), 3) for k in range(len(SEGS))}, 'cap_early': CAP_EARLY, 'final': FINAL,
    'scenes': [{'id': s, 'start': SCENE[s][0], 'dur': SCENE[s][1]} for s in ORDER],
    'segments': [{'k': k, 'sid': SEG[k]['sid'], 'start': SEG[k]['g0'], 'speech': SEG[k]['dur'], 'media_start': SEG[k]['head']} for k in range(len(SEGS))],
    'captions': [{'text': c[1], 'start': c[2], 'end': c[3]} for c in CAPS],
    'sfx': [{'file': f, 'peak_at': round(t, 3)} for f, t, v in SFX]}, ensure_ascii=False, indent=1), encoding='utf-8')
print('scenes', len(ORDER), 'total', TOTAL, {s: SCENE[s][1] for s in ORDER}, 'captions', len(CAPS), 'sfx', len(SFX), 'final' if FINAL else 'REVIEW')
