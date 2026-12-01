"""술째리고 위스키 EP.01 시바스 리갈 18년 미즈나라 — HyperFrames 장면 생성기(주욘다이 편 틀 재사용).   python tools/build.py [--final]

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
GAP = 0.18          # 같은 장면 안 문장 사이 숨(째리의 술 수업과 같음)
GAP_AFTER = {11: 0.5, 12: 1.0}  # 이 문장 뒤만 숨을 더 준다(마지막 문장 전 여운)
LEAD = {'s01': 0.25}  # 장면 첫 문장 전 여백(기본 0.15)
TAIL = {'s01': 0.7, 's02': 0.6, 's03': 0.3, 's04': 0.45, 's07': 2.7}   # 장면 끝 여백(기본 0.1) — 마지막은 로고 1.5초 이상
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

KW = [('미즈나라', TOMATO), ('시바스 리갈', '#B45309')]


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

exec((Path(__file__).parent / 'scenes.py').read_text(encoding='utf-8'))


# ---------- 고정 틀 ----------
SERIES = '술째리고 위스키 EP.01'
CHAPTERS = [
    ('s01', '<span style="font-size:66px">일본에서 사 오면 <span style="color:#FDE68A">돈 버는</span> 위스키</span>'),
    ('s02', '한국 <span class="vs">vs</span> 일본 가격'),
    ('s03', '근본 스카치 <span style="color:#FDE68A">시바스</span>'),
    ('s04', '<span style="color:#FDE68A">2020</span> 일본 한정 18년'),
    ('s05', '귀한 통 <span style="color:#FDE68A">미즈나라</span>'),
    ('s06', '향 · 맛 · 여운'),
    ('s07', '일본 특산품 <span style="color:#FDE68A">등극?</span>'),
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
ch_js.append(f'tl.to("#fr-ch{len(CHAPTERS) - 1}", {{ opacity: 0, duration: 0.2 }}, {W(13, "술째리고") - 0.25:.3f});')
HOPS = sorted({round(c[2] + CAP_EARLY, 2) for c in CAPS[1:]} | {0.3})
hop_js = '\n    '.join(f'tl.to("#fr-jjeri", {{ keyframes: [{{ y: -22, duration: 0.14, ease: "power2.out" }}, {{ y: 0, duration: 0.2, ease: "power2.in" }}] }}, {t:.2f});' for t in HOPS)
BIG_HOP = W(1, '유명해지기') + 0.1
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
(root / 'deliver/chivas18_ep01.srt').write_text(srt, encoding='utf-8')
(root / 'timeline.json').write_text(json.dumps({
    'total': TOTAL, 'fps': FPS, 'gap': GAP, 'lag': {k: round(lag(k), 3) for k in range(len(SEGS))}, 'cap_early': CAP_EARLY, 'final': FINAL,
    'scenes': [{'id': s, 'start': SCENE[s][0], 'dur': SCENE[s][1]} for s in ORDER],
    'segments': [{'k': k, 'sid': SEG[k]['sid'], 'start': SEG[k]['g0'], 'speech': SEG[k]['dur'], 'media_start': SEG[k]['head']} for k in range(len(SEGS))],
    'captions': [{'text': c[1], 'start': c[2], 'end': c[3]} for c in CAPS],
    'sfx': [{'file': f, 'peak_at': round(t, 3)} for f, t, v in SFX]}, ensure_ascii=False, indent=1), encoding='utf-8')
print('scenes', len(ORDER), 'total', TOTAL, {s: SCENE[s][1] for s in ORDER}, 'captions', len(CAPS), 'sfx', len(SFX), 'final' if FINAL else 'REVIEW')
