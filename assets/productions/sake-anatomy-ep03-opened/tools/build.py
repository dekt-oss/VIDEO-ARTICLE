"""째리의 술 해부 · 사케 3편 「딴 다음 날이 더 맛있다?」 — 세계 5개(병·달력·온도계·냉장고·퀴즈). 배경음악 없음(운영자 2026-12-13).
근거 표시: 문장 1~3 = 💬 체험담 배지, 4~9 = 📄 공식 배지(script.ANECDOTE / OFFICIAL). 기획 정본: docs/기획_째리의술해부_사케_따고남겨두면_2026-12-13.md
다시: python tools/tts.py (대본 바꿀 때) → python tools/build.py → npx hyperframes@0.9.72 check --safe-zone reels
그림 좌표는 화면 좌표(1080×1920) 그대로. 카메라는 각 세계의 #<id>-cam 묶음에 x·y·scale 로 건다(기준점 0,0)."""
import json, math, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
comp = root / 'compositions'
sys.path.insert(0, str(Path(__file__).parent))
from script import BEATS, ANECDOTE, OFFICIAL

NAVY, INK, CREAM, TOMATO, YEL = '#1F2A44', '#0E1525', '#FFF8EE', '#C2410C', '#FDE68A'
GLAZE_D, GLAZE_M, GLAZE_L = '#2E1B10', '#5B3A23', '#8A5A35'
MASH, MILK, CLEAR_TOP, WATER = '#E9DFC8', '#F4EFE4', '#E8C873', '#8EC5E8'
FONTS = """@font-face { font-family: 'Wanted Sans'; src: url('assets/fonts/WantedSans-ExtraBold.otf'); font-weight: 800; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-Bold.woff2'); font-weight: 700; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-SemiBold.woff2'); font-weight: 600; }
    @font-face { font-family: 'Pretendard'; src: url('assets/fonts/Pretendard-ExtraBold.woff2'); font-weight: 800; }"""

# ---------- 시간표: 내레이션이 시계 ----------
VO = json.loads((root / 'assets' / 'vo' / 'vo.json').read_text(encoding='utf-8'))
GAP, LEAD, TAIL = 0.27, {'bottle': 0.3}, {'quiz': 2.4}
MIN = {'calendar': 3.4}
EXTRA = {('bottle', 0): 0.4, ('bottle', 5): 0.4, ('thermo', 1): 0.5}   # 뚜껑 따기·색 변화·온도 상승은 볼 시간을 조금 더
ORDER = ['bottle', 'calendar', 'thermo', 'fridge', 'quiz']
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.15); BT[w] = []; CAP[w] = []; i = 0
    for v, (bw, text) in zip(VO, BEATS):
        if bw != w:
            continue
        slot = round(v['end'] - v['head'] + GAP + EXTRA.get((w, i), 0), 3)
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v]); t += slot; i += 1
    for a, b in zip(CAP[w], CAP[w][1:]):
        a[2] = b[1]
    SCN[w] = round(max(MIN.get(w, 0), t + TAIL.get(w, 0.1)), 2)
STARTS, _t = {}, 0.0
for w in ORDER:
    STARTS[w] = round(_t, 2); _t += SCN[w]
TOTAL = round(_t, 2)

KW = [('체험담', '#7C3AED'), ('공식', '#0F766E'), ('산소', '#2563EB'), ('온도', '#C2410C'), ('히네카', '#8A5A35'), ('한 달', '#B45309'), ('4℃', '#2563EB')]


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
        js.append(f'tl.set("{e}", {{ opacity: 1 }}, 0);' if (w == 'bottle' and k == 0) else
                  f'tl.fromTo("{e}", {{ opacity: 0, scale: 0.96, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {a});')
        if b is not None:
            js.append(f'tl.to("{e}", {{ opacity: 0, filter: "blur(6px)", duration: 0.12, ease: "power2.in" }}, {round(b - 0.12, 3)});')
    return '\n    '.join(js)


def cam(sel, t, s, fx, fy, dur=0.9, cx=540, cy=730, ease='power2.inOut'):
    """초점 (fx,fy) 를 화면 (cx,cy) 에 배율 s 로 — 카메라 묶음의 x·y·scale(기준점 0,0)."""
    return f'tl.to("{sel}", {{ x: {round(cx - s * fx, 1)}, y: {round(cy - s * fy, 1)}, scale: {s}, duration: {dur}, ease: "{ease}" }}, {t});'


def pop(sel, t, rot=0):
    return (f'tl.fromTo("{sel}", {{ scale: 0.5, opacity: 0, rotation: {rot - 6} }}, '
            f'{{ scale: 1, opacity: 1, rotation: {rot}, duration: 0.38, ease: "back.out(1.7)", transformOrigin: "50% 50%" }}, {t});')


def fade(sel, t, to=1, dur=0.3):
    return f'tl.to("{sel}", {{ opacity: {to}, duration: {dur}, ease: "power2.out" }}, {t});'


def label(i, text, x, y, lx, ly, anchor='start'):
    """그림 안 이름표 + 가리키는 선(x,y 글자 기준점 → lx,ly 부품)."""
    w = 28 * len(text) + 36
    bx = x if anchor == 'start' else x - w
    return (f'<g id="{i}" opacity="0"><path d="M{lx} {ly} L{x if anchor == "start" else x} {y}" stroke="{CREAM}" stroke-width="4"/>'
            f'<circle cx="{lx}" cy="{ly}" r="8" fill="{CREAM}"/>'
            f'<rect x="{bx}" y="{y - 30}" width="{w}" height="56" rx="12" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>'
            f'<text x="{bx + w / 2}" y="{y + 10}" text-anchor="middle" font-family="Pretendard" font-weight="700" font-size="32" fill="{NAVY}">{text}</text></g>')


def boom(i, text, x, y, size=64, color=YEL):
    """의성어 글자(효과음과 같은 순간)."""
    return (f'<div class="boombox" style="left:{x - 300}px; top:{y - 60}px;"><span id="{i}" class="boom" style="font-size:{size}px; color:{color};">{text}</span></div>')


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
    .chiprow {{ position: absolute; left: 84px; width: 912px; top: 950px; display: flex; justify-content: center; gap: 12px; }}
    .chip {{ display: inline-flex; align-items: center; gap: 8px; font-weight: 700; font-size: 32px; padding: 6px 16px; border-radius: 14px; border: 3px solid {INK}; background: {CREAM}; color: {NAVY}; white-space: nowrap; opacity: 0; }}
    .arrow {{ font-weight: 800; font-size: 34px; color: {CREAM}; opacity: 0; }}
    .src {{ position: absolute; left: 84px; top: 446px; display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; font-weight: 800; font-size: 32px; padding: 4px 16px 4px 10px; border-radius: 12px; border: 3px solid {INK}; opacity: 0; }}
    .src.anec {{ background: #EDE4FF; color: #4C1D95; }}
    .src.off {{ background: #D6F5EE; color: #0F4F47; }}
    .note {{ position: absolute; right: 84px; top: 446px; white-space: nowrap; font-weight: 700; font-size: 28px; color: {CREAM}; background: rgba(14,21,37,0.78); border-radius: 10px; padding: 4px 12px; opacity: 0; }}
"""


def scene(w, body, js, extra_css=''):
    return f"""<template>
  <style>{CSS}{extra_css}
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


# ---------- 공용 그림: 2.5D 부품은 tools/art25.py · 사케 부품은 tools/art_sake.py ----------
import art25 as A
import art_sake as S

ICON_ANEC = '<svg width="30" height="30" viewBox="0 0 30 30"><path d="M4 6 h22 a3 3 0 0 1 3 3 v10 a3 3 0 0 1 -3 3 h-12 l-6 5 v-5 h-4 a3 3 0 0 1 -3 -3 v-10 a3 3 0 0 1 3 -3 z" fill="#7C3AED"/></svg>'
ICON_OFF = '<svg width="30" height="30" viewBox="0 0 30 30"><path d="M6 2 h13 l6 6 v20 h-19 z" fill="#0F766E"/><path d="M10 13 h11 M10 18 h11 M10 23 h7" stroke="#fff" stroke-width="2.5"/></svg>'


def src_badge(i, kind):
    return (f'<div id="{i}" class="src anec">{ICON_ANEC}체험담</div>' if kind == 'anec'
            else f'<div id="{i}" class="src off">{ICON_OFF}공식 자료</div>')


def show(sel, t0, t1=None, dur=0.25):
    js = f'tl.to("{sel}", {{ opacity: 1, duration: {dur} }}, {round(t0, 2)});'
    if t1 is not None:
        js += f' tl.to("{sel}", {{ opacity: 0, duration: 0.2 }}, {round(t1 - 0.2, 2)});'
    return js


def wipe_in(w):
    return f'tl.fromTo("#{w}-wrap", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, 0);'


def wipe_out(w, D):
    return f'tl.to("#{w}-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.15, ease: "power2.in" }}, {round(D - 0.15, 2)});'


def world_svg(p, inner):
    return f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{A.defs(p)}<g id="{p}-cam">{inner}</g></svg>'


out = {}
NECK_Y = 962 - 440          # 병 입구 높이(522)

# ===================== 세계 1: 병 (문장 0~5) =====================
w = 'bottle'; b = BT[w]; D = SCN[w]
o2_wine = [(150 + (k * 47) % 170, 560 + (k * 61) % 300) for k in range(8)]
o2_sake = [(430 + (k * 53) % 220, 560 + (k * 71) % 300) for k in range(8)]
aromas = ''.join(S.aroma(f'bt-ar{k}', 540 + dx, NECK_Y - 40, False, '#FDE68A', 170 + k * 20) for k, dx in enumerate((-36, 0, 36)))
sharps = ''.join(S.aroma(f'bt-sh{k}', 540 + dx, NECK_Y - 40, True, '#FCA5A5', 150) for k, dx in enumerate((-60, 60)))
softs = ''.join(S.aroma(f'bt-so{k}', 540 + dx, NECK_Y - 40, False, '#FFF3C4', 130, 8) for k, dx in enumerate((-18, 18)))
people = (f'<g id="bt-ppl" opacity="0">{S.person(190, 960)}{S.person(890, 960, "#4A3A78")}</g>'
          + S.bubble_say('bt-q0', 270, 790, '다음 날이 더 맛있다!', 340)
          + S.bubble_say('bt-q1', 860, 790, '나도 그래!', 200))
dossier = (f'<g id="bt-dos" opacity="0"><rect x="736" y="560" width="230" height="170" rx="12" fill="#E2B04A" stroke="{INK}" stroke-width="5"/>'
           f'<path d="M736 572 l0 -22 a8 8 0 0 1 8 -8 h70 l14 18" fill="#E2B04A" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="760" y="590" width="182" height="116" rx="6" fill="#FFF8EE" stroke="#B9B2A3" stroke-width="3" stroke-dasharray="10 8"/>'
           f'<text x="851" y="658" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="28" fill="#8A7F68">공식 연구</text>'
           f'<path id="bt-dosx" d="M800 612 L902 690 M902 612 L800 690" stroke="{TOMATO}" stroke-width="8" stroke-linecap="round" opacity="0"/></g>')
shop = (f'<g id="bt-shop" opacity="0"><g transform="translate(40 0)"><rect x="96" y="640" width="220" height="200" fill="#2E3D62" stroke="{INK}" stroke-width="5"/>'
        + ''.join(f'<path d="M{96 + k * 44} 600 h44 v46 a22 22 0 0 1 -44 0 z" fill="{"#FFF8EE" if k % 2 else TOMATO}" stroke="{INK}" stroke-width="4"/>' for k in range(5))
        + f'<rect x="130" y="700" width="70" height="140" fill="#1A2440" stroke="{INK}" stroke-width="4"/>'
        + f'<text x="206" y="572" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="34" fill="{CREAM}">판매점</text></g></g>')
bt_inner = (A.plate('bt') + f'<g id="bt-wine" opacity="0">{S.wine_bottle(250, 962, 0.95)}</g>'
            + S.bottle('bt') + aromas + sharps + softs
            + ''.join(S.o2(f'bt-ow{k}', x, y - 160, 20) for k, (x, y) in enumerate(o2_wine))
            + ''.join(S.o2(f'bt-os{k}', x, y - 160, 20) for k, (x, y) in enumerate(o2_sake))
            + ''.join(S.o2(f'bt-oz{k}', 470 + k * 45, 560, 20) for k in range(4))
            + S.shield('bt-shw', 250, 700, 0.55, '#CBD5E1') + S.shield('bt-shs', 540, 700, 1.0)
            + people + dossier + shop
            + label('bt-lw', '와인', 84, 560, 250, 640) + label('bt-ls', '사케', 996, 560, 600, 640, 'end')
            + label('bt-lc', '색이 짙어진다', 996, 640, 600, 820, 'end'))
chips_bt = ('<div class="chiprow" style="top:470px;">'
            '<span id="bt-c0" class="chip" style="background:#EDE4FF;">판매점의 설명</span>'
            '<span id="bt-c1" class="chip" style="background:#FFE4D6;">강한 향 ↓ 순해짐?</span></div>')
note_bt = '<div id="bt-n0" class="note">출처: 일본 주류총합연구소(NRIB)</div>'
D_TINT = 0.55          # 색 변화는 은은하게(기획 §4: 상한 경고처럼 보이지 않게)
js = ['tl.set("#bt-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      # 0 훅: 뚜껑이 톡 하고 날아간다
      cam('#bt-cam', 0, 1.25, 540, 700, 0.01),
      'tl.to("#bt-cap", { y: -170, x: 120, rotation: 40, opacity: 0, duration: 0.6, ease: "power3.out", transformOrigin: "50% 50%" }, 0.7);',
      pop('#bt-boom0', 0.7, -6), 'tl.to("#bt-boom0", { opacity: 0, duration: 0.2 }, 1.7);',
      cam('#bt-cam', 1.2, 1, 0, 0, 0.7, 0, 0),
      # 1 체험담: 배지 + 실루엣 말풍선 + 빈 서류철(공식 연구)
      show('#bt-src0', b[1], b[4]),
      show('#bt-dos', b[1] + 0.1, b[1] + 1.5), show('#bt-dosx', b[1] + 0.7, b[1] + 1.5),
      show('#bt-ppl', b[1] + 1.2, b[4]), pop('#bt-q0', b[1] + 1.4), pop('#bt-q1', b[1] + 1.9),
      f'tl.to(["#bt-q0", "#bt-q1"], {{ opacity: 0, duration: 0.2 }}, {b[2] - 0.2});',
      # 2 판매점: 향이 '열린다' — 병 입구 클로즈업 + 향 줄기 피어남
      show('#bt-shop', b[2], b[4]), pop('#bt-c0', b[2] + 0.2),
      cam('#bt-cam', b[2] + 0.3, 1.35, 540, 600, 0.8),
      *[f'tl.fromTo("#bt-ar{k}", {{ opacity: 0, scale: 0.4, transformOrigin: "50% 100%" }}, {{ opacity: 1, scale: 1, duration: 0.9, ease: "power2.out" }}, {round(b[2] + 0.8 + k * 0.2, 2)});' for k in range(3)],
      f'tl.to(["#bt-ar0", "#bt-ar1", "#bt-ar2", "#bt-c0"], {{ opacity: 0, duration: 0.25 }}, {b[3] - 0.15});',
      # 3 강한 향(뾰족)이 날아가고 부드러운 향만 남는다
      *[f'tl.fromTo("#bt-sh{k}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {round(b[3] + 0.1, 2)}); tl.to("#bt-sh{k}", {{ y: -160, x: {(-1) ** (k + 1) * 80}, opacity: 0, duration: 0.9, ease: "power2.in" }}, {round(b[3] + 0.8, 2)});' for k in range(2)],
      *[f'tl.to("#bt-so{k}", {{ opacity: 1, duration: 0.4 }}, {round(b[3] + 1.3, 2)});' for k in range(2)],
      pop('#bt-c1', b[3] + 1.3),
      f'tl.to(["#bt-so0", "#bt-so1", "#bt-c1"], {{ opacity: 0, duration: 0.2 }}, {b[4] - 0.2});',
      cam('#bt-cam', b[4] - 0.2, 1, 0, 0, 0.6, 0, 0),
      # 4 공식: 와인 vs 사케 — 산소 토큰, 사케 쪽 방패가 더 두껍다
      show('#bt-src1', b[4], D), show('#bt-n0', b[4] + 0.1, b[5]),
      f'tl.fromTo("#bt-wine", {{ opacity: 0, x: -60 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, {b[4] + 0.1});',
      show('#bt-lw', b[4] + 0.4, b[5]), show('#bt-ls', b[4] + 0.5, b[5]),
      *[f'tl.fromTo("#bt-ow{k}", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 160, duration: 0.8, ease: "power1.in" }}, {round(b[4] + 0.7 + k * 0.08, 2)});' for k in range(8)],
      *[f'tl.fromTo("#bt-os{k}", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 40, duration: 0.6, ease: "power1.in" }}, {round(b[4] + 0.7 + k * 0.08, 2)}); tl.to("#bt-os{k}", {{ y: -40, opacity: 0.0, duration: 0.4, ease: "power2.out" }}, {round(b[4] + 1.35 + k * 0.08, 2)});' for k in range(8)],
      pop('#bt-shw', b[4] + 1.1), pop('#bt-shs', b[4] + 1.2),
      f'tl.to(["#bt-wine", "#bt-shw", "#bt-shs", "#bt-lw", "#bt-ls"] , {{ opacity: 0, duration: 0.25 }}, {b[5] - 0.1});',
      *[f'tl.to("#bt-ow{k}", {{ opacity: 0, duration: 0.2 }}, {b[5] - 0.1});' for k in range(8)],
      # 5 그래도 영향은 있다: 산소 몇 개가 천천히 스며들고 색이 조금 짙어진다
      *[f'tl.fromTo("#bt-oz{k}", {{ opacity: 0, y: -40, scale: 1 }}, {{ opacity: 1, y: 120, scale: 0.75, transformOrigin: "50% 50%", duration: 1.0, ease: "power1.inOut" }}, {round(b[5] + 0.2 + k * 0.25, 2)}); tl.to("#bt-oz{k}", {{ opacity: 0, duration: 0.3 }}, {round(b[5] + 1.2 + k * 0.25, 2)});' for k in range(4)],
      f'tl.to("#bt-tint", {{ opacity: {D_TINT}, duration: 1.6, ease: "power1.inOut" }}, {b[5] + 0.8});',
      show('#bt-lc', b[5] + 1.4),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="bottle-wrap">{world_svg("bt", bt_inner)}{chips_bt}{note_bt}{src_badge("bt-src0", "anec")}{src_badge("bt-src1", "off")}{boom("bt-boom0", "톡!", 760, 520, 80)}</div>', '\n    '.join(js))

# ===================== 세계 2: 달력 (문장 6) =====================
w = 'calendar'; b = BT[w]; D = SCN[w]
cells = ''.join(f'<rect id="cl-d{k}" x="{560 + (k % 7) * 56}" y="{640 + (k // 7) * 56}" width="48" height="48" rx="8" fill="#2E3D62" stroke="{INK}" stroke-width="3"/>' for k in range(30))
cal = (f'<rect x="540" y="560" width="432" height="380" rx="20" fill="#FFF8EE" stroke="{INK}" stroke-width="6"/>'
       f'<rect x="540" y="560" width="432" height="66" rx="20" fill="#0F766E" stroke="{INK}" stroke-width="6"/>'
       f'<text x="756" y="606" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="34" fill="#fff">딴 날부터</text>{cells}'
       f'<g id="cl-flag" opacity="0"><path d="M690 912 L690 830" stroke="{INK}" stroke-width="6"/><path d="M690 830 L750 848 L690 866 Z" fill="{YEL}" stroke="{INK}" stroke-width="4"/></g>')
cl_inner = (A.plate('cl', 290, 980, 200) + S.bottle('cl', 290, 962, 0.85)
            + f'<g id="cl-twist" opacity="0"><path d="M226 {962 - 440 * 0.85 - 30:.0f} a64 18 0 1 0 128 0" fill="none" stroke="{YEL}" stroke-width="7" stroke-linecap="round"/><path d="M348 {962 - 440 * 0.85 - 38:.0f} l12 10 l-16 6" fill="none" stroke="{YEL}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + f'<g id="cl-up" opacity="0"><path d="M440 900 L440 620" stroke="{CREAM}" stroke-width="8" stroke-linecap="round"/><path d="M420 645 L440 615 L460 645" fill="none" stroke="{CREAM}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + cal)
chips_cl = ('<div class="chiprow" style="top:470px;"><span id="cl-c0" class="chip">꽉 닫기</span><span id="cl-c1" class="chip">세워 두기</span>'
            f'<span id="cl-c2" class="chip" style="background:{YEL};">늦어도 1개월</span></div>')
js = ['tl.set("#cl-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('calendar'),
      show('#cl-src', 0.1),
      'tl.set("#cl-cap", { y: -60, opacity: 0 }, 0);',
      'tl.to("#cl-cap", { y: 0, opacity: 1, duration: 0.35, ease: "power2.out" }, 0.2);',
      show('#cl-twist', 0.4), 'tl.fromTo("#cl-twist", { rotation: 0, svgOrigin: "290 595" }, { rotation: 10, yoyo: true, repeat: 3, duration: 0.15 }, 0.45);',
      pop('#cl-c0', 0.4), show('#cl-up', 1.0), pop('#cl-c1', 1.0),
      *[f'tl.to("#cl-d{k}", {{ fill: "#E2B04A", duration: 0.08 }}, {round(1.0 + k * 0.045, 3)});' for k in range(30)],
      pop('#cl-flag', 2.4), pop('#cl-c2', 2.4),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="calendar-wrap">{world_svg("cl", cl_inner)}{chips_cl}{src_badge("cl-src", "off")}</div>', '\n    '.join(js))

# ===================== 세계 3: 온도계 (문장 7~8) =====================
w = 'thermo'; b = BT[w]; D = SCN[w]
TX, TT, TB = 260, 560, 900               # 온도계 x · 관 위 · 관 아래
fruits = [(620 + (k * 41) % 130, 760 + (k * 37) % 150) for k in range(8)]
hinekas = [(615 + (k * 47) % 140, 900 - (k * 29) % 140) for k in range(7)]
th_inner = (A.plate('th', 690, 980, 220) + S.bottle('th', 690, 962, 0.95, cap=True)
            + ''.join(S.fruit(f'th-f{k}', x, y) for k, (x, y) in enumerate(fruits))
            + ''.join(S.hineka(f'th-h{k}', x, y) for k, (x, y) in enumerate(hinekas))
            + f'<g id="th-ther" opacity="0"><rect x="{TX - 34}" y="{TT - 30}" width="68" height="{TB - TT + 60}" rx="34" fill="#FFF8EE" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="{TX}" cy="{TB + 40}" r="52" fill="#FFF8EE" stroke="{INK}" stroke-width="6"/>'
            f'<rect id="th-merc" x="{TX - 14}" y="{TT}" width="28" height="{TB - TT + 20}" rx="14" fill="{TOMATO}"/>'
            f'<circle cx="{TX}" cy="{TB + 40}" r="38" fill="{TOMATO}"/>'
            + ''.join(f'<path d="M{TX + 34} {y} h18" stroke="{INK}" stroke-width="4"/>' for y in range(TT + 20, TB, 60)) + '</g>')
chips_th = ('<div class="chiprow"><span id="th-c0" class="chip" style="background:#E3F3CF;">과일 향 ↓</span>'
            '<span id="th-c1" class="chip" style="background:#F1DFC9;">히네카 ↑</span></div>')
note_th = '<div id="th-n0" class="note">히네카(老香) = 산화·열화된 냄새</div>'
js = ['tl.set("#th-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('thermo'),
      show('#th-src', 0.1),
      f'tl.set("#th-merc", {{ scaleY: 0.25, transformOrigin: "50% 100%" }}, 0);',
      f'tl.fromTo("#th-ther", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "back.out(1.6)" }}, {b[0] + 0.5});',
      pop('#th-boom0', b[0] + 1.4, -5), f'tl.to("#th-boom0", {{ opacity: 0, duration: 0.2 }}, {b[1] - 0.2});',
      # 8 온도가 오르면 과일 향 방울은 줄고 히네카 방울이 올라온다(온도가 오를 때만)
      f'tl.to("#th-merc", {{ scaleY: 0.95, duration: 1.8, ease: "power1.inOut" }}, {b[1] + 0.2});',
      cam('#th-cam', b[1] + 0.2, 1.06, 600, 780, 0.9),
      *[f'tl.to("#th-f{k}", {{ opacity: 0, scale: 0.4, transformOrigin: "50% 50%", duration: 0.3 }}, {round(b[1] + 0.6 + k * 0.18, 2)});' for k in range(6)],
      *[f'tl.fromTo("#th-h{k}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power2.out" }}, {round(b[1] + 0.8 + k * 0.2, 2)});' for k in range(7)],
      pop('#th-c0', b[1] + 0.9), pop('#th-c1', b[1] + 1.6), show('#th-n0', b[1] + 0.6),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="thermo-wrap">{world_svg("th", th_inner)}{chips_th}{note_th}{src_badge("th-src", "off")}{boom("th-boom0", "온도!", 700, 520, 84, TOMATO)}</div>', '\n    '.join(js))

# ===================== 세계 4: 냉장고 (문장 9) =====================
w = 'fridge'; b = BT[w]; D = SCN[w]
FX0, FX1, FY0, FY1 = 360, 720, 540, 960
fr_inner = (f'<ellipse cx="540" cy="{FY1 + 14}" rx="260" ry="34" fill="url(#fr-shadow)"/>'
            f'<rect x="{FX0}" y="{FY0}" width="{FX1 - FX0}" height="{FY1 - FY0}" rx="22" fill="#DDE6F0" stroke="{INK}" stroke-width="6"/>'
            f'<rect x="{FX0 + 22}" y="{FY0 + 22}" width="{FX1 - FX0 - 44}" height="{FY1 - FY0 - 44}" rx="10" fill="#BFD8EE" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M{FX0 + 22} 740 H{FX1 - 22}" stroke="#F4F8FC" stroke-width="10"/>'
            + S.bottle('fr', 470, 734, 0.42) + S.bottle('fr2', 610, 734, 0.42, ids=False)
            + f'<rect x="{FX0 + 70}" y="800" width="{FX1 - FX0 - 140}" height="120" rx="10" fill="#A9C9E6"/>'
            f'<g id="fr-door"><path d="M{FX1} {FY0} L{FX1 + 170} {FY0 + 40} L{FX1 + 170} {FY1 - 40} L{FX1} {FY1} Z" fill="#EEF3F8" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<rect x="{FX1 + 140}" y="{FY0 + 160}" width="12" height="110" rx="6" fill="#8FA3B8" stroke="{INK}" stroke-width="3"/></g>'
            f'<g id="fr-temp" opacity="0"><rect x="{FX0 + 90}" y="{FY0 - 60}" width="180" height="74" rx="14" fill="{INK}" stroke="{CREAM}" stroke-width="4"/>'
            f'<text x="{FX0 + 180}" y="{FY0 - 9}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="48" fill="#7DD3FC">4℃↓</text></g>'
            f'<g id="fr-sun" opacity="0"><circle cx="150" cy="560" r="46" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
            + ''.join(f'<path d="M{150 + 62 * math.cos(a):.0f} {560 + 62 * math.sin(a):.0f} L{150 + 84 * math.cos(a):.0f} {560 + 84 * math.sin(a):.0f}" stroke="{YEL}" stroke-width="7" stroke-linecap="round"/>' for a in [k * math.pi / 4 for k in range(8)])
            + f'<path id="fr-ray" d="M200 600 L330 700" stroke="{YEL}" stroke-width="10" stroke-dasharray="18 12" stroke-linecap="round"/>'
            f'<g id="fr-no" opacity="0"><circle cx="265" cy="650" r="40" fill="none" stroke="{TOMATO}" stroke-width="9"/><path d="M237 622 L293 678" stroke="{TOMATO}" stroke-width="9"/></g></g>')
chips_fr = ('<div class="chiprow"><span id="fr-c0" class="chip">생주</span><span id="fr-c1" class="chip">긴조</span>'
            '<span id="fr-c2" class="chip" style="background:#DBEAFE;">빛 차단</span></div>')
js = ['tl.set("#fr-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('fridge'),
      show('#fr-src', 0.1),
      'tl.fromTo("#fr-door", { scaleX: 0.15, svgOrigin: "720 750" }, { scaleX: 1, duration: 0.5, ease: "power2.out", svgOrigin: "720 750" }, 0.2);',
      pop('#fr-c0', 0.5), pop('#fr-c1', 0.8), pop('#fr-temp', 1.1),
      show('#fr-sun', 1.6), pop('#fr-no', 2.1), pop('#fr-c2', 2.1),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="fridge-wrap">{world_svg("fr", fr_inner)}{chips_fr}{src_badge("fr-src", "off")}</div>', '\n    '.join(js))

# ===================== 세계 5: 퀴즈 → 첫 장면(뚜껑 닫힌 병)으로 돌아와 반복 재생 =====================
w = 'quiz'; b = BT[w]; D = SCN[w]
qz_inner = A.plate('qz') + S.bottle('qz')
quiz = ('<div class="chiprow" style="top:470px;"><span id="qz-q" class="chip" style="font-size:38px; background:' + YEL + ';">퀴즈! 늦어도 언제까지?</span></div>'
        '<div class="chiprow" style="top:550px;">'
        + ''.join(f'<span id="qz-o{k}" class="chip">{t}</span>' for k, t in enumerate(['1 일주일', '2 한 달', '3 일 년'])) + '</div>')
js = [wipe_in('quiz'),
      'tl.set("#qz-cam", { x: 92, y: 200, scale: 0.83, svgOrigin: "0 0" }, 0);',
      cam('#qz-cam', round(D - 0.9, 2), 1.25, 540, 700, 0.7),
      pop('#qz-q', 0.3), *[pop(f'#qz-o{k}', round(0.8 + k * 0.25, 2)) for k in range(3)],
      f'tl.to(["#qz-q", "#qz-o0", "#qz-o1", "#qz-o2"], {{ opacity: 0, duration: 0.25 }}, {round(D - 0.9, 2)});']
out[w] = scene(w, f'<div id="quiz-wrap">{world_svg("qz", qz_inner)}{quiz}</div>', '\n    '.join(js))

for w, html in out.items():
    (comp / f'{w}.html').write_text(html, encoding='utf-8')

# ---------- 고정 틀: 1교시와 같은 바·째리·말풍선, 장 제목은 세계마다 ----------
CHAPTERS = [(0.0, '딴 사케 해부'), (STARTS['bottle'] + BT['bottle'][1], '체험담'), (STARTS['bottle'] + BT['bottle'][4], '공식 자료'),
            (STARTS['calendar'], '딴 뒤 보관법'), (STARTS['thermo'], '진짜 적은?'), (STARTS['fridge'], '차갑게, 어둡게'), (STARTS['quiz'], '퀴즈 타임')]
ch_html = ''.join(f'<div id="fr-ch{k}" class="ch">{t}</div>' for k, (s, t) in enumerate(CHAPTERS))
ch_js = []
for k, (s, t) in enumerate(CHAPTERS):
    if k > 0:
        ch_js.append(f'tl.fromTo("#fr-ch{k}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {s + 0.05:.2f});')
    if k + 1 < len(CHAPTERS):
        ch_js.append(f'tl.to("#fr-ch{k}", {{ opacity: 0, filter: "blur(6px)", duration: 0.14, ease: "power2.in" }}, {CHAPTERS[k + 1][0] - 0.14:.2f});')
HOPS = sorted({round(STARTS[w] + c[1], 2) for w in ORDER for c in CAP[w]} - {round(STARTS['bottle'] + CAP['bottle'][0][1], 2)} | {0.3})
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
    <div id="fr-badgebox"><span id="fr-badge">째리의 술 해부 · 사케</span></div>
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

# ---------- 소리: 내레이션 + 효과음만(배경음악 없음 — 운영자 2026-12-13) ----------
ST, B0 = STARTS, BT['bottle']
SFX = [('pop', ST['bottle'] + 0.7), ('click-soft', ST['bottle'] + B0[1] + 1.4), ('whoosh-short', ST['bottle'] + B0[2] + 0.3),
       ('sparkle', ST['bottle'] + B0[2] + 0.8), ('whoosh-short', ST['bottle'] + B0[3] + 0.8), ('click-soft', ST['bottle'] + B0[4] + 1.2),
       ('whoosh', ST['calendar']), ('click', ST['calendar'] + 0.45), ('pop', ST['calendar'] + 2.4),
       ('whoosh', ST['thermo']), ('impact-bass-1', ST['thermo'] + 1.4 + BT['thermo'][0]), ('riser', ST['thermo'] + BT['thermo'][1] + 0.2),
       ('whoosh', ST['fridge']), ('sparkle', ST['fridge'] + 1.1), ('pop', ST['quiz'] + 0.3), ('click-soft', ST['quiz'] + 0.8)]
PEAK = {'pop': 0.12, 'click-soft': 0.073, 'click': 0.05, 'impact-bass-1': 0.073, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.0, 'sparkle': 0.05}
LEN = {'pop': 0.72, 'click-soft': 0.36, 'click': 0.3, 'impact-bass-1': 2.1, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.5, 'sparkle': 1.0}
VOL = {'pop': 0.45, 'click-soft': 0.5, 'click': 0.4, 'impact-bass-1': 0.3, 'whoosh': 0.4, 'whoosh-short': 0.4, 'riser': 0.3, 'sparkle': 0.35}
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
print('total', TOTAL, {w: (STARTS[w], SCN[w]) for w in ORDER})

(root / 'timeline.json').write_text(json.dumps({
    'total': TOTAL, 'gap': GAP, 'lead': LEAD, 'tail': TAIL, 'min': MIN, 'extra': {f'{w}:{i}': v for (w, i), v in EXTRA.items()},
    'worlds': [{'id': w, 'start': STARTS[w], 'dur': SCN[w],
                'beats': [{'k': c[3]['k'], 'start_local': c[1], 'speech': round(c[3]['end'] - c[3]['head'], 3), 'media_start': c[3]['head']} for c in CAP[w]]}
               for w in ORDER],
    'chapters': [{'start': round(s, 2), 'title': t} for s, t in CHAPTERS]}, ensure_ascii=False, indent=1), encoding='utf-8')
