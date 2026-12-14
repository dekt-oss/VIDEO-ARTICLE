"""째리의 술 해부 · 사케 3편 「오픈한 다음 날이 더 맛있다?」 — 세계 6개(병·달력·온도계·냉장고·퀴즈·끝인사), 2판 그림(디테일 상향). 배경음악 없음(운영자 2026-12-13).
근거 표시: 문장 1~4 = 💬 체험담 배지(1 = 와인 사례), 5~11 = 📄 공식 배지(script.ANECDOTE / OFFICIAL). 기획 정본: docs/기획_째리의술해부_사케_따고남겨두면_2026-12-13.md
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
# 4판(소유자 2026-12-13 "컷 전환을 더 빠르게, 호흡이 정적"): 문장 사이 0.27→0.1초, 장면 앞뒤 여백·퀴즈/끝 꼬리·덤 시간을 줄였다.
GAP, LEAD, TAIL = 0.1, {'bottle': 0.15}, {'quiz': 0.25, 'outro': 1.0}   # 5판: 퀴즈 → 끝인사 바로 잇기(1.0→0.25)
MIN = {'calendar': 3.0}
EXTRA = {('bottle', 0): 0.25, ('bottle', 1): 0.15, ('bottle', 6): 0.25, ('outro', 1): 0.4, ('thermo', 1): 0.3, ('thermo', 2): 0.15}   # 뚜껑 따기·와인 향·색 변화·앱 화면·온도 상승·히네카 설명은 볼 시간을 조금 더
ORDER = ['bottle', 'calendar', 'thermo', 'fridge', 'quiz', 'outro']
BT, CAP, SCN = {}, {}, {}
for w in ORDER:
    t = LEAD.get(w, 0.06); BT[w] = []; CAP[w] = []; i = 0
    for v, (bw, text) in zip(VO, BEATS):
        if bw != w:
            continue
        slot = round(v['end'] - v['head'] + GAP + EXTRA.get((w, i), 0), 3)
        BT[w].append(round(t, 3)); CAP[w].append([text, round(t, 3), None, v]); t += slot; i += 1
    for a, b in zip(CAP[w], CAP[w][1:]):
        a[2] = b[1]
    SCN[w] = round(max(MIN.get(w, 0), t + TAIL.get(w, 0.04)), 2)
STARTS, _t = {}, 0.0
for w in ORDER:
    STARTS[w] = round(_t, 2); _t += SCN[w]
TOTAL = round(_t, 2)

KW = [('체험담', '#7C3AED'), ('전문가', '#7C3AED'), ('술째리고', '#C2410C'), ('공식', '#0F766E'), ('산소', '#2563EB'), ('온도', '#C2410C'), ('히네카', '#8A5A35'), ('한 달', '#B45309'), ('4℃', '#2563EB')]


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
    return f'tl.fromTo("#{w}-wrap", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.12, ease: "power4.out" }}, 0);'


def wipe_out(w, D):
    return f'tl.to("#{w}-wrap", {{ opacity: 0, filter: "blur(8px)", duration: 0.1, ease: "power2.in" }}, {round(D - 0.1, 2)});'


def world_svg(p, inner):
    """배경(고정) + 카메라 묶음. 2.5D 공용 defs(art25) + 사케 defs(art_sake)."""
    return (f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{A.defs(p)}{S.sake_defs(p)}'
            f'{S.backdrop(p)}<g id="{p}-cam">{inner}</g></svg>')


def badge_for(w, k_local):
    """대본 번호(전역) 로 배지 종류: script.ANECDOTE / OFFICIAL 을 그대로 따른다."""
    k = [c[3]['k'] for c in CAP[w]][k_local]
    return 'anec' if k in ANECDOTE else ('off' if k in OFFICIAL else None)


out = {}
NECK_Y = 962 - 440          # 병 입구 높이(522)

# ===================== 세계 1: 병 (문장 0~6) =====================
# 3판에서 1번(와인 사례)이 끼어들었다. 아래 코드의 b[k] 는 와인 박자를 뺀 옛 번호(0 훅, 1 사케 체험담, 2 전문가, 3 강한 향, 4 공식, 5 색)이고 와인 박자는 b_wine 이다.
w = 'bottle'; D = SCN[w]; b_wine = BT[w][1]; b = [BT[w][0]] + BT[w][2:]
assert [badge_for(w, i) for i in range(7)] == [None, 'anec', 'anec', 'anec', 'anec', 'off', 'off']
o2_wine = [(150 + (k * 47) % 170, 560 + (k * 61) % 300) for k in range(8)]
o2_sake = [(430 + (k * 53) % 220, 560 + (k * 71) % 300) for k in range(8)]
aromas = ''.join(S.aroma('bt', f'bt-ar{k}', 540 + dx, NECK_Y - 30, False, '#FDE68A', 170 + k * 20) for k, dx in enumerate((-36, 0, 36)))
sharps = ''.join(S.aroma('bt', f'bt-sh{k}', 540 + dx, NECK_Y - 30, True, '#FCA5A5', 150) for k, dx in enumerate((-60, 60)))
softs = ''.join(S.aroma('bt', f'bt-so{k}', 540 + dx, NECK_Y - 30, False, '#FFF3C4', 130, 8) for k, dx in enumerate((-18, 18)))
hearts = ''.join(f'<path id="bt-hz{k}" opacity="0" d="M{x} {y + 14} C{x - 30} {y - 8} {x - 18} {y - 30} {x} {y - 14} C{x + 18} {y - 30} {x + 30} {y - 8} {x} {y + 14} Z" fill="#F472B6" stroke="{INK}" stroke-width="3"/>'
                 for k, (x, y) in enumerate([(880, 610), (950, 700), (820, 760)]))
dossier = (f'<g id="bt-dos" opacity="0"><rect x="736" y="560" width="230" height="170" rx="12" fill="#E2B04A" stroke="{INK}" stroke-width="5"/>'
           f'<path d="M736 572 l0 -22 a8 8 0 0 1 8 -8 h70 l14 18" fill="#E2B04A" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="760" y="590" width="182" height="116" rx="6" fill="#FFF8EE" stroke="#B9B2A3" stroke-width="3" stroke-dasharray="10 8"/>'
           f'<text x="851" y="658" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="28" fill="#8A7F68">공식 연구</text>'
           f'<path id="bt-dosx" d="M800 612 L902 690 M902 612 L800 690" stroke="{TOMATO}" stroke-width="8" stroke-linecap="round" opacity="0"/></g>')
experts = (f'<g id="bt-exp" opacity="0">{S.expert("bt", 150, 1040, "brewer", 0.95)}{S.expert("bt", 935, 1040, "somm", 0.95)}</g>')
wine_ar = ''.join(S.aroma('bt', f'bt-wa{k}', 250 + dx, 962 - 470, False, '#F9A8D4', 55 + k * 8, 8) for k, dx in enumerate((-30, 0, 30)))
bt_inner = (A.plate('bt') + f'<g id="bt-wine" opacity="0">{S.wine_bottle("bt", 250, 962, 0.95)}</g>'
            + f'<g id="bt-wine1" opacity="0">{S.wine_bottle("bt", 250, 962, 0.95)}</g>' + wine_ar
            + S.bottle('bt') + S.ochoko('bt', 770, 978, 1.0, 'bt-cup')
            + aromas + sharps + softs
            + ''.join(S.o2('bt', f'bt-ow{k}', x, y - 160, 20) for k, (x, y) in enumerate(o2_wine))
            + ''.join(S.o2('bt', f'bt-os{k}', x, y - 160, 20) for k, (x, y) in enumerate(o2_sake))
            + ''.join(S.o2('bt', f'bt-oz{k}', 470 + k * 45, 560, 20) for k in range(4))
            + S.shield('bt', 'bt-shw', 250, 700, 0.55, dull=True) + S.shield('bt', 'bt-shs', 540, 700, 1.0)
            + dossier + S.bubble_say('bt-q0', 250, 790, '다음 날이 더 맛있다!', 340) + hearts + experts
            + label('bt-lw', '와인', 84, 560, 250, 640) + label('bt-ls', '사케', 996, 560, 600, 640, 'end')
            + label('bt-lc', '색이 짙어진다', 996, 640, 600, 820, 'end'))
chips_bt = ('<div class="chiprow" style="top:530px;">'
            '<span id="bt-c0" class="chip" style="background:#EDE4FF;">사케 전문가의 설명</span>'
            '<span id="bt-c1" class="chip" style="background:#FFE4D6;">강한 향 ↓ 순해짐?</span></div>'
            '<div class="chiprow" style="top:975px;"><span id="bt-cw" class="chip" style="background:#FCE7F3;">와인: 오픈하면 열린다?</span></div>')
note_bt = '<div id="bt-n0" class="note">출처: 일본 주류총합연구소(NRIB)</div>'
D_TINT = 0.55          # 색 변화는 은은하게(기획 §4: 상한 경고처럼 보이지 않게)
js = ['tl.set("#bt-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      # 0 훅: 뚜껑이 톡 하고 날아간다(오픈)
      cam('#bt-cam', 0, 1.3, 540, 640, 0.01),
      'tl.to("#bt-cap", { y: -170, x: 120, rotation: 40, opacity: 0, duration: 0.6, ease: "power3.out", svgOrigin: "540 440" }, 0.7);',
      pop('#bt-boom0', 0.7, -6), 'tl.to("#bt-boom0", { opacity: 0, duration: 0.2 }, 1.7);',
      cam('#bt-cam', 1.3, 1, 0, 0, 0.7, 0, 0),
      # 1(와인): 와인병이 나오고 분홍 향이 피어난다 — '와인은 열린다고들 한다'(체험담 배지 아래)
      f'tl.fromTo("#bt-wine1", {{ opacity: 0, x: -60 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, {b_wine});',
      *[f'tl.fromTo("#bt-wa{k}", {{ opacity: 0, scale: 0.4, transformOrigin: "50% 100%" }}, {{ opacity: 1, scale: 1, duration: 0.9, ease: "power2.out" }}, {round(b_wine + 0.5 + k * 0.2, 2)});' for k in range(3)],
      pop('#bt-cw', b_wine + 0.6),
      f'tl.to(["#bt-wine1", "#bt-wa0", "#bt-wa1", "#bt-wa2", "#bt-cw"], {{ opacity: 0, duration: 0.25 }}, {b[1] - 0.2});',
      # 2 사케 체험담: 빈 서류철(공식 연구) + 말풍선 하나와 하트
      show('#bt-src0', b_wine, b[4]),
      show('#bt-dos', b[1] + 0.1, b[1] + 1.5), show('#bt-dosx', b[1] + 0.7, b[1] + 1.5),
      'tl.to("#bt-cup", { opacity: 0, duration: 0.2 }, ' + str(round(b[1] + 1.2, 2)) + ');',
      pop('#bt-q0', b[1] + 1.4), *[pop(f'#bt-hz{k}', round(b[1] + 1.6 + k * 0.2, 2)) for k in range(3)],
      f'tl.to(["#bt-q0", "#bt-hz0", "#bt-hz1", "#bt-hz2"], {{ opacity: 0, duration: 0.2 }}, {b[2] - 0.2});',
      # 2 사케 전문가: 두 사람 등장 → 병 입구 클로즈업 + 향 줄기 피어남
      f'tl.fromTo("#bt-exp", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power2.out" }}, {b[2]});',
      pop('#bt-c0', b[2] + 0.2),
      cam('#bt-cam', b[2] + 1.0, 1.35, 540, 600, 0.8),
      *[f'tl.fromTo("#bt-ar{k}", {{ opacity: 0, scale: 0.4, transformOrigin: "50% 100%" }}, {{ opacity: 1, scale: 1, duration: 0.9, ease: "power2.out" }}, {round(b[2] + 1.3 + k * 0.2, 2)});' for k in range(3)],
      f'tl.to(["#bt-ar0", "#bt-ar1", "#bt-ar2", "#bt-c0"], {{ opacity: 0, duration: 0.25 }}, {b[3] - 0.15});',
      # 3 강한 향(뾰족)이 날아가고 부드러운 향만 남는다
      *[f'tl.fromTo("#bt-sh{k}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {round(b[3] + 0.1, 2)}); tl.to("#bt-sh{k}", {{ y: -160, x: {(-1) ** (k + 1) * 80}, opacity: 0, duration: 0.9, ease: "power2.in" }}, {round(b[3] + 0.8, 2)});' for k in range(2)],
      *[f'tl.to("#bt-so{k}", {{ opacity: 1, duration: 0.4 }}, {round(b[3] + 1.3, 2)});' for k in range(2)],
      pop('#bt-c1', b[3] + 1.3),
      f'tl.to(["#bt-so0", "#bt-so1", "#bt-c1", "#bt-exp"], {{ opacity: 0, duration: 0.2 }}, {b[4] - 0.2});',
      cam('#bt-cam', b[4] - 0.2, 1, 0, 0, 0.6, 0, 0),
      # 4 공식: 와인 vs 사케 — 산소 토큰, 사케 쪽 방패가 더 단단하다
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
out[w] = scene(w, f'<div id="bottle-wrap">{world_svg("bt", bt_inner)}{chips_bt}{note_bt}{src_badge("bt-src0", "anec")}{src_badge("bt-src1", "off")}{boom("bt-boom0", "뽕!", 760, 520, 80)}</div>', '\n    '.join(js))

# ===================== 세계 2: 달력 (문장 6) =====================
w = 'calendar'; b = BT[w]; D = SCN[w]
CX0, CY0, CW, CH = 548, 560, 432, 400
cells = ''.join(f'<g id="cl-d{k}"><rect x="{CX0 + 24 + (k % 7) * 56}" y="{CY0 + 104 + (k // 7) * 52}" width="48" height="44" rx="8" fill="#E8E1D2" stroke="#B9B2A3" stroke-width="2"/>'
                f'<text data-layout-ignore x="{CX0 + 48 + (k % 7) * 56}" y="{CY0 + 133 + (k // 7) * 52}" text-anchor="middle" font-family="Pretendard" font-weight="700" font-size="20" fill="#6B6253">{k + 1}</text></g>'
                for k in range(30))
fills = ''.join(f'<rect id="cl-f{k}" x="{CX0 + 24 + (k % 7) * 56}" y="{CY0 + 104 + (k // 7) * 52}" width="48" height="44" rx="8" fill="#F5C542" opacity="0"/>' for k in range(30))
rings = ''.join(f'<rect x="{CX0 + 50 + k * 66}" y="{CY0 - 18}" width="14" height="44" rx="7" fill="url(#cl-steel)" stroke="{INK}" stroke-width="3"/>' for k in range(6))
last_x, last_y = CX0 + 24 + (29 % 7) * 56, CY0 + 104 + (29 // 7) * 52
cal = (f'<rect x="{CX0 + 10}" y="{CY0 + 14}" width="{CW}" height="{CH}" rx="20" fill="#000" opacity="0.35" filter="url(#cl-soft)"/>'
       f'<rect x="{CX0 + 6}" y="{CY0 + 8}" width="{CW}" height="{CH}" rx="20" fill="#D9D0BE" stroke="{INK}" stroke-width="4"/>'
       f'<rect x="{CX0}" y="{CY0}" width="{CW}" height="{CH}" rx="20" fill="url(#cl-paper)" stroke="{INK}" stroke-width="5"/>'
       f'<path d="M{CX0} {CY0 + 20} a20 20 0 0 1 20 -20 h{CW - 40} a20 20 0 0 1 20 20 v56 h-{CW} Z" fill="#0F766E" stroke="{INK}" stroke-width="5"/>'
       f'<text x="{CX0 + CW / 2}" y="{CY0 + 54}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="34" fill="#fff">오픈한 날부터</text>'
       f'{cells}{fills}{rings}'
       f'<g id="cl-flag" opacity="0"><path d="M{last_x + 24} {last_y + 44} L{last_x + 24} {last_y - 40}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
       f'<path d="M{last_x + 24} {last_y - 40} L{last_x + 96} {last_y - 22} L{last_x + 24} {last_y - 4} Z" fill="{YEL}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
       f'<text x="{last_x + 52}" y="{last_y - 15}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="20" fill="{NAVY}" data-layout-ignore>30</text></g>')
cl_inner = (A.plate('cl', 290, 980, 200) + S.bottle('cl', 290, 962, 0.82)
            + f'<g id="cl-twist" opacity="0"><path d="M222 {962 - 478 * 0.82 - 10:.0f} a68 18 0 1 0 136 0" fill="none" stroke="{YEL}" stroke-width="7" stroke-linecap="round"/><path d="M352 {962 - 478 * 0.82 - 18:.0f} l12 10 l-16 6" fill="none" stroke="{YEL}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + f'<g id="cl-up" opacity="0"><path d="M450 900 L450 620" stroke="{CREAM}" stroke-width="8" stroke-linecap="round"/><path d="M430 645 L450 615 L470 645" fill="none" stroke="{CREAM}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + cal)
chips_cl = ('<div class="chiprow" style="top:530px;"><span id="cl-c0" class="chip">꽉 닫기</span><span id="cl-c1" class="chip">세워 두기</span>'
            f'<span id="cl-c2" class="chip" style="background:{YEL};">늦어도 1개월</span></div>')
js = ['tl.set("#cl-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('calendar'),
      show('#cl-src', 0.1),
      'tl.set("#cl-cap", { y: -60, opacity: 0 }, 0);',
      'tl.to("#cl-cap", { y: 0, opacity: 1, duration: 0.35, ease: "power2.out" }, 0.2);',
      show('#cl-twist', 0.4), 'tl.fromTo("#cl-twist", { rotation: 0, svgOrigin: "290 560" }, { rotation: 10, yoyo: true, repeat: 3, duration: 0.15 }, 0.45);',
      pop('#cl-c0', 0.4), show('#cl-up', 1.0), pop('#cl-c1', 1.0),
      *[f'tl.to("#cl-f{k}", {{ opacity: 0.9, duration: 0.08 }}, {round(1.0 + k * 0.045, 3)});' for k in range(30)],
      pop('#cl-flag', 2.4), pop('#cl-c2', 2.4),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="calendar-wrap">{world_svg("cl", cl_inner)}{chips_cl}{src_badge("cl-src", "off")}</div>', '\n    '.join(js))

# ===================== 세계 3: 온도계 (문장 7~9) =====================
w = 'thermo'; b = BT[w]; D = SCN[w]
TX, TT, TB = 250, 560, 880               # 온도계 x · 관 위 · 관 아래
fruits = [(640 + (k * 41) % 120, 770 + (k * 37) % 140) for k in range(8)]
hinekas = [(635 + (k * 47) % 130, 900 - (k * 29) % 130) for k in range(7)]
ticks = ''.join(f'<path d="M{TX + 30} {y} h{22 if n % 2 == 0 else 12}" stroke="{INK}" stroke-width="3"/>'
                + (f'<text data-layout-ignore x="{TX + 60}" y="{y + 8}" font-family="Pretendard" font-weight="700" font-size="22" fill="{CREAM}">{40 - n * 5}</text>' if n % 2 == 0 else '')
                for n, y in enumerate(range(TT + 10, TB - 10, 40)))
therm = (f'<g id="th-ther" opacity="0"><rect x="{TX - 46}" y="{TT - 36}" width="92" height="{TB - TT + 70}" rx="46" fill="#000" opacity="0.3" filter="url(#th-soft)" transform="translate(8 8)"/>'
         f'<rect x="{TX - 40}" y="{TT - 40}" width="80" height="{TB - TT + 70}" rx="40" fill="#2B3A5C" stroke="{INK}" stroke-width="5"/>'
         f'<rect x="{TX - 18}" y="{TT - 20}" width="36" height="{TB - TT + 40}" rx="18" fill="url(#th-tube)" stroke="{INK}" stroke-width="3"/>'
         f'<rect id="th-merc" x="{TX - 9}" y="{TT}" width="18" height="{TB - TT + 30}" rx="9" fill="url(#th-red)"/>'
         f'<circle cx="{TX}" cy="{TB + 42}" r="46" fill="url(#th-tube)" stroke="{INK}" stroke-width="5"/>'
         f'<circle cx="{TX}" cy="{TB + 42}" r="34" fill="url(#th-bulb)"/>'
         f'<ellipse cx="{TX - 12}" cy="{TB + 30}" rx="10" ry="6" fill="#fff" opacity="0.7"/>'
         f'<path d="M{TX - 10} {TT - 10} L{TX - 10} {TB - 10}" stroke="#fff" stroke-opacity="0.7" stroke-width="5" stroke-linecap="round"/>'
         f'{ticks}<text x="{TX}" y="{TT - 54}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="30" fill="{CREAM}" data-layout-ignore>℃</text></g>')
th_inner = (A.plate('th', 700, 980, 220) + S.bottle('th', 700, 962, 0.95)
            + ''.join(S.fruit(f'th-f{k}', x, y) for k, (x, y) in enumerate(fruits))
            + ''.join(S.hineka(f'th-h{k}', x, y) for k, (x, y) in enumerate(hinekas))
            + therm
            + S.smoke_icon('th-ism', 470, 760) + S.sulfur_icon('th-isu', 940, 760))
chips_th = ('<div class="chiprow"><span id="th-c0" class="chip" style="background:#E3F3CF;">과일 향 ↓</span>'
            '<span id="th-c1" class="chip" style="background:#F1DFC9;">히네카 ↑</span></div>'
            '<div class="chiprow" style="top:530px;"><span id="th-c2" class="chip" style="background:#E5E7EB;">탄 듯한 냄새</span>'
            '<span id="th-c3" class="chip" style="background:#FEF3C7;">유황 같은 냄새</span></div>')
note_th = ('<div id="th-n0" class="note">히네카(老香) = 산화·열화된 냄새</div>'
           '<div id="th-n1" class="note">출처: 일본 주류총합연구소(NRIB)</div>')
js = ['tl.set("#th-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('thermo'),
      show('#th-src', 0.1),
      f'tl.set("#th-merc", {{ scaleY: 0.25, transformOrigin: "50% 100%" }}, 0);',
      f'tl.fromTo("#th-ther", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "back.out(1.6)" }}, {b[0] + 0.5});',
      pop('#th-boom0', b[0] + 1.4, -5), f'tl.to("#th-boom0", {{ opacity: 0, duration: 0.2 }}, {b[1] - 0.2});',
      # 8 온도가 오르면 과일 향 방울은 줄고 히네카 방울이 올라온다(온도가 오를 때만)
      f'tl.to("#th-merc", {{ scaleY: 0.95, duration: 1.8, ease: "power1.inOut" }}, {b[1] + 0.2});',
      *[f'tl.to("#th-f{k}", {{ opacity: 0, scale: 0.4, transformOrigin: "50% 50%", duration: 0.3 }}, {round(b[1] + 0.6 + k * 0.18, 2)});' for k in range(6)],
      *[f'tl.fromTo("#th-h{k}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power2.out" }}, {round(b[1] + 0.8 + k * 0.2, 2)});' for k in range(7)],
      pop('#th-c0', b[1] + 0.9), pop('#th-c1', b[1] + 1.6), show('#th-n0', b[1] + 0.6, b[2] + 0.1),
      # 9 히네카란? 병 속 히네카 방울로 다가가며 '탄 듯한 냄새'·'유황 같은 냄새' 그림 칩
      f'tl.to("#th-ther", {{ opacity: 0.25, duration: 0.3 }}, {b[2]});',
      cam('#th-cam', b[2] + 0.1, 1.12, 700, 800, 0.8),
      f'tl.fromTo("#th-ism", {{ opacity: 0, x: 40 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, {b[2] + 0.5});', pop('#th-c2', b[2] + 0.5),
      f'tl.fromTo("#th-isu", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power2.out" }}, {b[2] + 1.5});', pop('#th-c3', b[2] + 1.5),
      show('#th-n1', b[2] + 0.3),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="thermo-wrap">{world_svg("th", th_inner)}{chips_th}{note_th}{src_badge("th-src", "off")}{boom("th-boom0", "온도!", 700, 520, 84, TOMATO)}</div>', '\n    '.join(js))

# ===================== 세계 4: 냉장고 (문장 10) =====================
w = 'fridge'; b = BT[w]; D = SCN[w]
FX0, FX1, FY0, FY1, DEP = 380, 700, 520, 960, 70      # 앞면 좌우·위아래, 옆면 깊이(오른쪽 위로)
fr_inner = (f'<ellipse cx="560" cy="{FY1 + 12}" rx="280" ry="30" fill="#000" opacity="0.4" filter="url(#fr-soft)"/>'
            f'<path d="M{FX1} {FY0} L{FX1 + DEP} {FY0 - 30} L{FX1 + DEP} {FY1 - 30} L{FX1} {FY1} Z" fill="url(#fr-steelside)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M{FX0} {FY0} L{FX0 + DEP} {FY0 - 30} L{FX1 + DEP} {FY0 - 30} L{FX1} {FY0} Z" fill="#E6ECF2" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="{FX0}" y="{FY0}" width="{FX1 - FX0}" height="{FY1 - FY0}" rx="10" fill="url(#fr-steel)" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="{FX0 + 20}" y="{FY0 + 20}" width="{FX1 - FX0 - 40}" height="{FY1 - FY0 - 40}" rx="8" fill="url(#fr-fridgein)" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="540" cy="{FY0 + 40}" rx="120" ry="18" fill="#fff" opacity="0.8" filter="url(#fr-soft)"/>'
            f'<path d="M{FX0 + 20} 742 H{FX1 - 20}" stroke="#F4FAFF" stroke-width="10"/><path d="M{FX0 + 20} 748 H{FX1 - 20}" stroke="#7FA8CC" stroke-width="3"/>'
            + S.bottle('fr', 480, 738, 0.43) + S.bottle('fr2', 600, 738, 0.43, ids=False)
            + f'<rect x="{FX0 + 50}" y="800" width="{FX1 - FX0 - 100}" height="124" rx="12" fill="#A9C9E6" stroke="#6E93B6" stroke-width="3"/>'
            f'<path d="M{FX0 + 60} 812 H{FX1 - 60}" stroke="#fff" stroke-opacity="0.6" stroke-width="5"/>'
            f'<g id="fr-door"><path d="M{FX0} {FY0} L{FX0 - 170} {FY0 + 50} L{FX0 - 170} {FY1 - 50} L{FX0} {FY1} Z" fill="url(#fr-steel)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M{FX0 - 20} {FY0 + 40} L{FX0 - 150} {FY0 + 80} L{FX0 - 150} {FY1 - 80} L{FX0 - 20} {FY1 - 40} Z" fill="#D6E2EE" stroke="#8FA3B8" stroke-width="3"/>'
            f'<path d="M{FX0 - 30} 700 L{FX0 - 140} 724 M{FX0 - 30} 820 L{FX0 - 140} 836" stroke="#8FA3B8" stroke-width="6"/>'
            f'<rect x="{FX0 - 160}" y="{FY0 + 170}" width="12" height="110" rx="6" fill="#8FA3B8" stroke="{INK}" stroke-width="3"/></g>'
            f'<g id="fr-temp" opacity="0"><rect x="790" y="850" width="180" height="74" rx="14" fill="{INK}" stroke="{CREAM}" stroke-width="4"/>'
            f'<path d="M790 887 L{FX1 + 30} 830" stroke="{CREAM}" stroke-width="4" stroke-dasharray="8 6"/>'
            f'<text x="880" y="901" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="48" fill="#7DD3FC">4℃↓</text></g>'
            f'<g id="fr-sun" opacity="0"><circle cx="905" cy="560" r="90" fill="url(#fr-glow)"/><circle cx="905" cy="560" r="44" fill="url(#fr-sun)" stroke="{INK}" stroke-width="4"/>'
            + ''.join(f'<path d="M{905 + 60 * math.cos(a):.0f} {560 + 60 * math.sin(a):.0f} L{905 + 84 * math.cos(a):.0f} {560 + 84 * math.sin(a):.0f}" stroke="#F59E0B" stroke-width="7" stroke-linecap="round"/>' for a in [k * math.pi / 4 for k in range(8)])
            + f'<path d="M860 610 L790 690" stroke="{YEL}" stroke-width="10" stroke-dasharray="18 12" stroke-linecap="round"/>'
            f'<g id="fr-no" opacity="0"><circle cx="820" cy="655" r="40" fill="#fff" fill-opacity="0.9" stroke="{TOMATO}" stroke-width="9"/><path d="M792 627 L848 683" stroke="{TOMATO}" stroke-width="9"/></g></g>')
chips_fr = ('<div class="chiprow"><span id="fr-c0" class="chip">생주</span><span id="fr-c1" class="chip">긴조</span>'
            '<span id="fr-c2" class="chip" style="background:#DBEAFE;">빛 차단</span></div>')
js = ['tl.set("#fr-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);', wipe_in('fridge'),
      show('#fr-src', 0.1),
      f'tl.fromTo("#fr-door", {{ scaleX: 0.12, svgOrigin: "{FX0} 740" }}, {{ scaleX: 1, duration: 0.5, ease: "power2.out", svgOrigin: "{FX0} 740" }}, 0.2);',
      pop('#fr-c0', 0.5), pop('#fr-c1', 0.8), pop('#fr-temp', 1.1),
      show('#fr-sun', 1.6), pop('#fr-no', 2.1), pop('#fr-c2', 2.1),
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="fridge-wrap">{world_svg("fr", fr_inner)}{chips_fr}{src_badge("fr-src", "off")}</div>', '\n    '.join(js))

# ===================== 세계 5: 퀴즈 =====================
w = 'quiz'; b = BT[w]; D = SCN[w]
qz_inner = A.plate('qz') + S.bottle('qz') + S.ochoko('qz', 770, 978, 1.0)
quiz = ('<div class="chiprow" style="top:470px;"><span id="qz-q" class="chip" style="font-size:38px; background:' + YEL + ';">퀴즈! 늦어도 언제까지?</span></div>'
        '<div class="chiprow" style="top:550px;">'
        + ''.join(f'<span id="qz-o{k}" class="chip">{t}</span>' for k, t in enumerate(['1 일주일', '2 한 달', '3 일 년'])) + '</div>')
js = [wipe_in('quiz'),
      'tl.set("#qz-cam", { x: 92, y: 200, scale: 0.83, svgOrigin: "0 0" }, 0);',
      pop('#qz-q', 0.3), *[pop(f'#qz-o{k}', round(0.8 + k * 0.25, 2)) for k in range(3)],
      wipe_out(w, D)]
out[w] = scene(w, f'<div id="quiz-wrap">{world_svg("qz", qz_inner)}{quiz}</div>', '\n    '.join(js))

# ===================== 세계 6: 끝인사 — 술째리고 채널 카드 + 좋아요·팔로우 =====================
w = 'outro'; b = BT[w]; D = SCN[w]
burst = ''.join(f'<path id="ot-hb{k}" opacity="0" d="M{x} {y + 10} C{x - 20} {y - 6} {x - 12} {y - 22} {x} {y - 10} C{x + 12} {y - 22} {x + 20} {y - 6} {x} {y + 10} Z" fill="#F472B6"/>'
                for k, (x, y) in enumerate([(380, 800), (440, 770), (330, 760), (410, 840)]))
hand = (f'<g id="ot-hand" opacity="0"><path d="M0 0 C-6 -30 -2 -60 10 -62 C22 -64 22 -40 22 -30 L22 -6 C30 -14 44 -12 46 0 C54 -6 66 -2 66 10 C74 6 84 12 82 26 '
        f'L78 60 C74 84 54 96 30 96 C6 96 -14 82 -22 60 L-34 26 C-38 14 -26 6 -16 14 Z" fill="#FFE2C6" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/></g>')
card = (f'<rect x="150" y="520" width="780" height="420" rx="40" fill="#000" opacity="0.35" filter="url(#ot-soft)" transform="translate(10 12)"/>'
        f'<rect x="150" y="520" width="780" height="420" rx="40" fill="url(#ot-paper)" stroke="{INK}" stroke-width="6"/>'
        f'<circle cx="300" cy="650" r="88" fill="{NAVY}" stroke="{INK}" stroke-width="6"/>'
        f'<image href="assets/img/jjeri.svg" x="226" y="574" width="148" height="148"/>'
        f'<text x="420" y="640" font-family="Wanted Sans" font-weight="800" font-size="64" fill="{NAVY}">술째리고</text>'
        f'<text x="422" y="694" font-family="Pretendard" font-weight="700" font-size="34" fill="#6B6253">@sooljjerigo · 술 이야기</text>'
        f'<g id="ot-like"><rect x="200" y="780" width="320" height="104" rx="52" fill="#F472B6" stroke="{INK}" stroke-width="5"/>'
        f'<path d="M262 852 C232 830 240 804 262 812 C284 804 292 830 262 852 Z" fill="#fff"/>'
        f'<text x="400" y="848" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="40" fill="#fff">좋아요</text></g>'
        f'<g id="ot-follow"><rect x="560" y="780" width="320" height="104" rx="52" fill="#2563EB" stroke="{INK}" stroke-width="5"/>'
        f'<path d="M612 832 h40 M632 812 v40" stroke="#fff" stroke-width="9" stroke-linecap="round"/>'
        f'<text x="752" y="848" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="40" fill="#fff">팔로우</text></g>'
        f'<g id="ot-done" opacity="0"><rect x="560" y="780" width="320" height="104" rx="52" fill="#16A34A" stroke="{INK}" stroke-width="5"/>'
        f'<path d="M612 832 l14 14 l26 -28" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="752" y="848" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="40" fill="#fff">팔로잉</text></g>')
# 3판: 앱 홍보 — 술째리고 앱 실제 녹화(아라마사 편 2026-12-08 에뮬 직접 촬영, 1.8배속 3.73초, 판매처별 가격 화면에서 끝남).
# 소유자 2026-12-13: "앱은 실제 화면이나 이전에 만든 화면 영상으로". 화면 숫자·문구는 손대지 않고 자르기·축소만.
APP_VID, APP_VID_SEC, APP_FREEZE = 'assets/video/app_search.mp4', 3.73, 2.73
PH = 612; PW, PT = round(PH * 1040 / 1444), 420   # 4판: 더 크게(창 위 남색 띠까지 씀)
app_html = (f'<div id="ot-ph" style="position:absolute; left:{540 - PW // 2}px; top:{PT}px; width:{PW}px; height:{PH}px; border:6px solid {INK}; border-radius:30px; overflow:hidden; '
            f'background:#fff url(assets/img/app_last.jpg) center/cover no-repeat; box-shadow:0 14px 0 rgba(0,0,0,0.35); opacity:0;">'
            f'<video id="ot-vid" class="clip" src="{APP_VID}" data-start="{{T_APP}}" data-duration="{APP_VID_SEC}" data-track-index="0" muted playsinline style="width:100%; height:100%; object-fit:cover; display:block;"></video>'
            f'<div style="position:absolute; left:0; right:0; bottom:10px; display:flex; justify-content:center;"><span id="ot-lb" class="src" data-layout-ignore style="position:static; background:rgba(14,26,43,0.78); color:#fff; opacity:0;">술째리고 앱 실제 화면</span></div>'
            f'<div style="position:absolute; left:0; right:0; top:10px; display:flex; justify-content:center;"><span id="ot-c1" class="chip" style="position:static; background:#DBEAFE; opacity:0;">앱은 프로필 링크에서</span></div>'
            f'<div id="ot-hl" style="position:absolute; left:{round(PW * 0.03)}px; top:{round(PH * 0.55)}px; width:{round(PW * 0.94)}px; height:{round(PH * 0.41)}px; border:6px solid {TOMATO}; border-radius:16px; opacity:0;"></div></div>')
ot_inner = f'<g id="ot-card">{card}</g>' + burst + hand
cm = ('<div class="chiprow" style="top:470px;"><span id="ot-c0" class="chip" style="background:' + YEL + ';">정답은 댓글로!</span>'
      '</div>')
js = [wipe_in('outro'),
      'tl.set("#ot-cam", { x: 0, y: 0, scale: 1, svgOrigin: "0 0" }, 0);',
      'tl.fromTo("#ot-cam", { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "back.out(1.4)" }, 0.05);',
      pop('#ot-c0', 0.2),
      'tl.set("#ot-hand", { x: 420, y: 860 }, 0);',
      'tl.to("#ot-hand", { opacity: 1, duration: 0.2 }, 1.2);',
      'tl.to("#ot-hand", { x: 360, y: 830, duration: 0.35, ease: "power2.out" }, 1.2);',
      'tl.to("#ot-like", { scale: 0.92, svgOrigin: "360 832", yoyo: true, repeat: 1, duration: 0.12 }, 1.6);',
      *[f'tl.fromTo("#ot-hb{k}", {{ opacity: 0, y: 0 }}, {{ opacity: 1, y: -90, duration: 0.6, ease: "power2.out" }}, {round(1.65 + k * 0.06, 2)}); tl.to("#ot-hb{k}", {{ opacity: 0, duration: 0.25 }}, {round(2.3 + k * 0.06, 2)});' for k in range(4)],
      'tl.to("#ot-hand", { x: 720, y: 830, duration: 0.45, ease: "power2.inOut" }, 2.2);',
      'tl.to("#ot-follow", { scale: 0.92, svgOrigin: "720 832", yoyo: true, repeat: 1, duration: 0.12 }, 2.7);',
      'tl.set("#ot-done", { opacity: 1 }, 2.82); tl.set("#ot-follow", { opacity: 0 }, 2.82);',
      'tl.to("#ot-hand", { opacity: 0, duration: 0.3 }, 3.4);',
      # 2(앱): 카드가 빠지고 실제 앱 녹화가 올라온다 → 마지막 가격 화면에 강조 상자
      f'tl.to(["#ot-card", "#ot-c0"], {{ opacity: 0, duration: 0.25 }}, {b[1] - 0.15});',
      f'tl.fromTo("#ot-ph", {{ opacity: 0, y: 80, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.4)" }}, {round(b[1] - 0.05, 2)});',
      f'tl.to("#ot-lb", {{ opacity: 1, duration: 0.2 }}, {round(b[1] + 0.2, 2)});',
      f'tl.fromTo("#ot-hl", {{ opacity: 0, scale: 1.15 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {round(b[1] + APP_FREEZE + 0.1, 2)});',
      pop('#ot-c1', b[1] + 0.5)]
out[w] = scene(w, f'<div id="outro-wrap">{world_svg("ot", ot_inner)}{app_html.replace("{T_APP}", str(round(b[1], 2)))}{cm}</div>', '\n    '.join(js))

for w, html in out.items():
    (comp / f'{w}.html').write_text(html, encoding='utf-8')

# ---------- 고정 틀: 1교시와 같은 바·째리·말풍선, 장 제목은 세계마다 ----------
CHAPTERS = [(0.0, '오픈한 사케 해부'), (STARTS['bottle'] + BT['bottle'][1], '체험담'), (STARTS['bottle'] + BT['bottle'][5], '공식 자료'),
            (STARTS['calendar'], '오픈 후 보관법'), (STARTS['thermo'], '진짜 적은?'), (STARTS['thermo'] + BT['thermo'][2], '히네카란?'),
            (STARTS['fridge'], '차갑게, 어둡게'), (STARTS['quiz'], '퀴즈 타임'), (STARTS['outro'], '술째리고'), (STARTS['outro'] + BT['outro'][1], '술째리고 앱')]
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
ST, B0 = STARTS, [BT['bottle'][0]] + BT['bottle'][2:]   # 와인 박자를 뺀 옛 번호(세계 1 과 같다)
# 5판(소유자 2026-12-13 "효과음이 너무 한 종류"): 장면 사건마다 맞는 소리로 다양하게.
# sake/·whisky/ = 위스키 숙성 v3.1 편에서 코드로 합성한 효과음(저작권 없음), 나머지 = HyperFrames 내장(Pixabay Content License). 아라마사 편 폴더에서 복사.
BW, TB, OB = ST['bottle'] + BT['bottle'][1], BT['thermo'], BT['outro']
SB = lambda k: ST['bottle'] + B0[k]
SFX = [('whisky/cork', ST['bottle'] + 0.7), ('sake/fizz', ST['bottle'] + 0.85),                                  # 0 뚜껑 오픈
       ('whisky/swish', BW + 0.05), ('whisky/angel', BW + 0.5),                                                  # 1 와인병 등장·향이 열림
       ('whisky/stamp', SB(1) + 0.7), ('pop', SB(1) + 1.4), ('sparkle', SB(1) + 1.6),                            # 2 공식 연구 X·말풍선·하트
       ('whoosh-short', SB(2)), ('whisky/vapor', SB(2) + 1.3),                                                   # 3 전문가 등장·향 피어남
       ('whisky/swish', SB(3) + 0.8), ('whisky/shine', SB(3) + 1.3),                                             # 4 강한 향 날아감·순해짐
       ('whisky/glass_set', SB(4) + 0.1), *[('whisky/tap', SB(4) + 0.7 + k * 0.15) for k in range(3)], ('whisky/heavy', SB(4) + 1.1),  # 5 와인병·산소·방패
       ('whisky/tap', SB(5) + 0.3), ('whisky/tap', SB(5) + 0.55), ('ping', SB(5) + 1.4),                          # 6 산소 닿음·색 짙어짐
       ('whoosh', ST['calendar']), ('whisky/barrel_knock', ST['calendar'] + 0.45), ('whisky/ticks', ST['calendar'] + 1.0), ('sake/ding', ST['calendar'] + 2.4),
       ('whoosh', ST['thermo']), ('whisky/glass_set', ST['thermo'] + TB[0] + 0.5), ('impact-bass-2', ST['thermo'] + TB[0] + 1.4),
       ('riser', ST['thermo'] + TB[1] + 0.2), ('sake/steam', ST['thermo'] + TB[1] + 0.8),
       ('whoosh-short', ST['thermo'] + TB[2] + 0.1), ('whisky/vapor', ST['thermo'] + TB[2] + 0.5), ('whisky/crackle', ST['thermo'] + TB[2] + 1.5),
       ('whoosh', ST['fridge']), ('click', ST['fridge'] + 0.2), ('sake/ice', ST['fridge'] + 1.1), ('whisky/stamp', ST['fridge'] + 2.1),
       ('whoosh-short', ST['quiz']), ('ping', ST['quiz'] + 0.3), *[('whisky/tap', ST['quiz'] + 0.8 + k * 0.25) for k in range(3)],
       ('whoosh', ST['outro']), ('pop', ST['outro'] + 1.6), ('sparkle', ST['outro'] + 1.65), ('click', ST['outro'] + 2.7),
       ('whoosh-short', ST['outro'] + OB[1]), ('click-soft', ST['outro'] + OB[1] + 0.4), ('whisky/coin', ST['outro'] + OB[1] + APP_FREEZE + 0.1)]
# 파일마다 소리가 가장 큰 시점(초)·쓸 길이·크기 — 2026-12-13 파형 실측
PEAK = {'pop': 0.119, 'click-soft': 0.072, 'click': 0.072, 'impact-bass-2': 0.126, 'whoosh': 0.162, 'whoosh-short': 0.162, 'riser': 1.0, 'sparkle': 0.025,
        'ping': 0.323, 'sake/fizz': 0.222, 'sake/ice': 0.0, 'sake/steam': 0.642, 'sake/ding': 0.001, 'whisky/angel': 0.396, 'whisky/barrel_knock': 0.001,
        'whisky/coin': 0.0, 'whisky/cork': 0.003, 'whisky/crackle': 0.826, 'whisky/glass_set': 0.004, 'whisky/heavy': 0.004, 'whisky/shine': 0.064,
        'whisky/stamp': 0.004, 'whisky/swish': 0.218, 'whisky/tap': 0.002, 'whisky/ticks': 0.0, 'whisky/vapor': 0.798}
LEN = {'pop': 0.72, 'click-soft': 0.37, 'click': 0.37, 'impact-bass-2': 2.0, 'whoosh': 0.57, 'whoosh-short': 0.57, 'riser': 1.5, 'sparkle': 1.0,
       'ping': 1.3, 'sake/fizz': 1.2, 'sake/ice': 0.43, 'sake/steam': 1.3, 'sake/ding': 1.2, 'whisky/angel': 1.5, 'whisky/barrel_knock': 0.57,
       'whisky/coin': 0.97, 'whisky/cork': 0.25, 'whisky/crackle': 1.5, 'whisky/glass_set': 0.5, 'whisky/heavy': 0.7, 'whisky/shine': 0.98,
       'whisky/stamp': 0.45, 'whisky/swish': 0.55, 'whisky/tap': 0.12, 'whisky/ticks': 1.4, 'whisky/vapor': 1.4}
VOL = {k: 0.4 for k in LEN} | {'riser': 0.3, 'impact-bass-2': 0.3, 'sake/steam': 0.3, 'whisky/crackle': 0.3, 'whisky/ticks': 0.3, 'whisky/angel': 0.35,
                               'whisky/vapor': 0.35, 'sake/fizz': 0.3, 'sparkle': 0.35, 'click-soft': 0.5, 'whisky/cork': 0.55, 'whisky/coin': 0.45}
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
