"""논문 쇼츠 — 「AI 코딩 비용 80%는 코드에 안 쓰인다」(arXiv 2611.23375), 하루지식하나 쇼츠 틀.

틀(음성·자막·하나 박사·표지·효과음)은 goofy-panini 의 build_shorts.py 를 그대로 import 해서 쓴다(복사·수정 안 함).
python build_paper_short.py cover   # 표지(첫 화면) PNG — Edge 헤드리스 캡처
python build_paper_short.py tts     # 제미나이 TTS(하나 박사 Laomedeia · 주린이 Puck)
python build_paper_short.py         # 하이퍼프레임 프로젝트 → shorts/p1/
숫자는 논문 원문에서 확인한 것만(대본_v2.md 사실표).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARU = HERE.parent.parent / "tools"   # 저장소의 하루 쇼츠 틀(assets/templates/haru-shorts/tools)
sys.path.insert(0, str(HARU))
import build_shorts as S  # noqa: E402
from build_shorts import mid, groups_js, W, H  # noqa: E402
from build_v2 import pop, slam, stick, shake, counter, C  # noqa: E402

S.HERE = HERE      # 출력·표지·썸네일 경로를 이 폴더로
# 음성: 틀 기본(제미나이 하나 박사 Laomedeia · 궁금이 Puck, 1.25). TTS_ENGINE=edge 면 무료 Edge 로 시험.
S.NAME["H"] = "궁금이"   # 논문 편 상대역(주식 아님 — 운영자 지시 2026-12-02)
S.COL["H"] = C["blu"]

SRC_P = "출처 · 토론토대 Aspuru-Guzik·Bernales, arXiv 2611.23375"
TAG = ('<div id="tagw" class="abs" style="left:0;width:1080px;top:112px;text-align:center"><span style="display:inline-block;'
       f'background:{C["grn"]};color:#0E1A2B;font-size:34px;font-weight:900;padding:8px 22px;border-radius:14px">'
       '토론토대 논문 · AI 코딩 에이전트</span></div>')

# ---------- 그림(SVG, 0원) ----------
MAG = ('<svg width="{s}" height="{s}" viewBox="0 0 100 100"><circle cx="42" cy="42" r="28" fill="none" stroke="{c}" stroke-width="10"/>'
       '<path d="M63 63 L90 90" stroke="{c}" stroke-width="14" stroke-linecap="round"/></svg>')
WRENCH = ('<svg width="{s}" height="{s}" viewBox="0 0 100 100"><path d="M70 10 A22 22 0 0 0 52 42 L14 80 A8 8 0 0 0 26 92 L64 54 '
          'A22 22 0 0 0 92 32 L78 44 L64 38 L60 24 Z" fill="{c}"/></svg>')
THERMO = f"""<svg width="300" height="460" viewBox="0 0 300 460">
  <rect x="115" y="20" width="70" height="320" rx="35" fill="{C['card']}" stroke="{C['ink']}" stroke-width="8"/>
  <rect id="merc" x="133" y="60" width="34" height="290" rx="17" fill="{C['blu']}" style="transform-origin:150px 350px"/>
  <circle cx="150" cy="380" r="62" fill="{C['blu']}" stroke="{C['ink']}" stroke-width="8"/>
  {''.join(f'<path d="M190 {y} L215 {y}" stroke="{C["ink"]}" stroke-width="6"/>' for y in range(80, 330, 50))}
  <g id="snow" stroke="#DDEBFF" stroke-width="8" stroke-linecap="round" style="transform-origin:255px 90px">
    <path d="M255 50 L255 130 M220 70 L290 110 M220 110 L290 70"/></g></svg>"""
LOOP = f"""<svg width="420" height="420" viewBox="0 0 420 420"><g id="loopg" style="transform-origin:210px 210px">
  <path d="M210 40 A170 170 0 1 1 72 110" fill="none" stroke="{C['red']}" stroke-width="22" stroke-linecap="round"/>
  <path d="M40 80 L100 70 L82 132 Z" fill="{C['red']}"/></g></svg>"""
WHEEL = (f'<circle r="34" fill="#1B2333" stroke="{C["ink"]}" stroke-width="6"/>'
         f'<path d="M-24 0 L24 0 M0 -24 L0 24" stroke="{C["dim"]}" stroke-width="6"/>')
CAR = f"""<svg width="460" height="230" viewBox="0 0 460 230">
  <path d="M40 140 L80 70 Q92 50 120 50 L300 50 Q330 50 350 76 L390 120 Q420 124 420 150 L420 165 L30 165 L30 152 Q30 140 40 140 Z" fill="{C['red']}"/>
  <rect x="120" y="66" width="80" height="50" rx="10" fill="#BFD7F2"/><rect x="215" y="66" width="90" height="50" rx="10" fill="#BFD7F2"/>
  <g transform="translate(110 170)"><g id="wh0">{WHEEL}</g></g><g transform="translate(340 170)"><g id="wh1">{WHEEL}</g></g>
  <path d="M0 205 Q115 185 230 205 T460 205 L460 230 L0 230 Z" fill="#EEF4FF"/></svg>"""
THUMB = ('<svg width="300" height="280" viewBox="0 0 100 94"><path d="M8 40 H26 V90 H8 Z" fill="#FFD23F"/>'
         '<path d="M30 42 L48 8 Q56 2 60 12 L56 36 H86 Q96 38 94 50 L86 84 Q84 90 76 90 H30 Z" fill="#FFD23F"/></svg>')
SPRAY = "".join(f'<circle class="sp" cx="{x}" cy="{y}" r="{r}" fill="#EEF4FF"/>'
                for x, y, r in ((40, 30, 10), (70, 10, 7), (20, 60, 8), (95, 40, 6), (55, 70, 9)))

# ---------- 대본(대본_v2.md 와 같은 글) ----------
P1 = dict(
    title="AI코딩비용_80퍼센트",
    head=f'AI 코딩 비용<br><span style="color:{C["yel"]}">80%는 코드 밖으로</span>',
    cover="paper1.png", cover_flat=True,
    lines=[
        ["H", "AI한테 코딩 시키면, 돈은 다 코드 짜는 데 쓰는 거지?"],
        ["T", "아니. 토큰 열 개 중 여덟 개는 코드를 한 줄도 안 바꿔."],
        ["T", "파일 이름 하나 바꾸는 데 약 2,300토큰. 고친 건 400토큰, 나머지 1,900은 읽고, 찾고, 테스트하는 데 썼어."],
        ["T", "추정한 최소 비용은 약 350토큰. 실제 비용의 14에서 22%야."],
        ["H", "그럼 나머지는 다 낭비네?"],
        ["T", "연구진은 대부분 아니래. 뭘 고칠지 알아내는 값이라서, 덜 읽게 하지 말고 미리 알려주래."],
        ["H", "그럼 AI 창의력을 최대한 낮춰서, 매번 똑같이 답하게 하면 덜 헤매겠네?"],
        ["T", "반대야. 같은 검색만 300번 한도까지 되풀이하다 멈췄어. 눈길에 헛바퀴 도는 차처럼. 그렇게 멈춘 실행이 전체 토큰의 3분의 2를 태웠어."],
        ["H", "아, AI 코딩 비용은 코드가 아니라 알아내는 데 나가는 거네?"],
        ["T", "바로 그거. 매일 논문 하나씩 쉽게 풀어 줄게. 좋아요랑 팔로우 꼭 눌러 줘!"],
    ])


def p1(L, E, total):
    coins = "".join(f'<div class="coin" style="left:{125 + (i % 5) * 172}px;top:{560 + (i // 5) * 172}px"><b>T</b>'
                    f'<i class="{"gr" if i < 8 else "gd"}"></i></div>' for i in range(10))
    css = f"""
  .coin {{ position:absolute; width:150px; height:150px; border-radius:50%; background:{C['yel']}; box-shadow:0 8px 0 #B8901A; }}
  .coin b {{ position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font-size:76px; font-weight:900; color:#6B5200; z-index:2; }}
  .coin i {{ position:absolute; inset:0; border-radius:50%; opacity:0; }} .coin i.gr {{ background:#55637A; }} .coin i.gd {{ box-shadow:0 0 0 10px {C['grn']}; }}
  .hrow {{ position:absolute; left:70px; width:940px; height:190px; border-radius:36px; background:{C['card']}; }}
  .hrow .ic {{ position:absolute; left:34px; top:40px; }} .hrow .lb {{ position:absolute; left:160px; top:26px; font-size:44px; font-weight:900; }}
  .hrow .bar {{ position:absolute; left:160px; top:96px; height:60px; border-radius:14px; transform-origin:0 50%; }}
  .hrow .v {{ position:absolute; top:88px; font-size:66px; font-weight:900; }}
  .row {{ position:absolute; left:70px; width:940px; height:180px; border-radius:36px; display:flex; align-items:center; justify-content:center; gap:26px; font-size:62px; font-weight:900; }}
  #x3 {{ position:absolute; left:110px; top:650px; width:860px; height:14px; background:{C['red']}; transform-origin:0 50%; }}
  .sp {{ opacity:0; }}
"""
    body = TAG + f"""
    <div id="g0" class="g">{coins}
      <div id="l0a" class="abs h" style="left:70px;top:925px;font-size:46px;color:#9fb0c8">■ 코드 안 바뀜 <span style="color:{C['ink']}">80%</span></div>
      <div id="l0b" class="abs h" style="left:660px;top:925px;font-size:46px;color:{C['grn']}">■ 코드 수정</div>
      <div id="st0" class="sticker" style="left:250px;top:1010px;background:{C['yel']};font-size:48px">토론토대 연구진 · 열역학으로 측정</div>
      <div class="src" style="top:1105px">{SRC_P} · p1</div></div>
    <div id="g1" class="g"><div class="big h" style="top:470px;font-size:56px">파일 이름 하나 바꾸기</div>
      <div class="big" style="top:545px;font-size:40px;font-weight:800;color:{C['dim']}">총 약 2,300토큰</div>
      <div class="hrow" style="top:630px"><div class="ic">{WRENCH.format(s=96, c=C['grn'])}</div><div class="lb">고치기</div>
        <div id="b10" class="bar" style="width:150px;background:{C['grn']}"></div><div class="v" style="left:330px;color:{C['grn']}">400</div></div>
      <div class="hrow" style="top:850px"><div class="ic">{MAG.format(s=96, c=C['yel'])}</div><div class="lb">읽기 · 찾기 · 테스트</div>
        <div id="b11" class="bar" style="width:560px;background:{C['yel']}"></div><div id="n11" class="v" style="left:740px;color:{C['yel']}">0</div></div>
      <div class="src" style="top:1105px">{SRC_P} · p3</div></div>
    <div id="g2" class="g"><div class="big" style="top:490px;font-size:46px;font-weight:800;color:{C['dim']}">연구진이 추정한 최소 비용</div>
      <div id="n2" class="big h" style="top:570px;font-size:210px;color:{C['grn']}">0</div>
      <div class="big h" style="top:800px;font-size:56px;color:{C['grn']}">토큰</div>
      <div id="c2" class="card" style="top:890px;height:170px;display:flex;align-items:center;justify-content:center;gap:22px;font-size:54px;font-weight:900">
        실제 비용의 <span style="color:{C['yel']};font-size:80px">14~22%</span></div>
      <div class="src" style="top:1105px">{SRC_P} · p1·p3</div></div>
    <div id="g3" class="g"><div id="q3" class="big h" style="top:450px;font-size:210px;color:{C['pink']}">?</div>
      <div id="w3" class="row" style="top:570px;background:{C['card']};color:{C['dim']}">그냥 낭비</div><div id="x3"></div>
      <div id="r3" class="row" style="top:790px;background:{C['grn']};color:{C['bg']}">{MAG.format(s=90, c=C['bg'])} 알아내는 값</div>
      <div id="st3" class="sticker" style="left:150px;top:1000px;background:{C['yel']};font-size:46px">덜 읽기 ✕ &nbsp;미리 알려주기 ○</div>
      <div class="src" style="top:1105px">연구진 해석(직접 측정은 아님) · arXiv 2611.23375 p23</div></div>
    <div id="g4" class="g"><div class="abs" style="left:150px;top:500px">{THERMO}</div>
      <div id="t4" class="abs h" style="left:470px;top:600px;width:520px;font-size:60px;line-height:1.25">창의력(온도) ↓<br><span style="color:{C['blu']}">매번 같은 답</span></div>
      <div id="q4" class="sticker" style="left:520px;top:860px;background:{C['pink']};font-size:56px">덜 헤매겠지?</div></div>
    <div id="g5" class="g"><div class="abs" style="left:330px;top:450px">{LOOP}</div>
      <div class="abs h" style="left:330px;top:600px;width:420px;text-align:center;font-size:54px">같은 검색</div>
      <div id="n5" class="abs h" style="left:330px;top:670px;width:420px;text-align:center;font-size:72px;color:{C['red']}">×0</div>
      <div id="car5" class="abs" style="left:310px;top:890px">{CAR}<svg class="abs" style="left:-40px;top:120px" width="120" height="90">{SPRAY}</svg></div>
      <div class="src" style="top:1125px">{SRC_P} · p12·p19</div></div>
    <div id="g6" class="g"><div class="big" style="top:500px;font-size:46px;font-weight:800;color:{C['dim']}">헛바퀴 돌다 멈춘 실행이 쓴 토큰</div>
      <div id="n6" class="big h" style="top:590px;font-size:230px;color:{C['red']}">0%</div>
      <div id="st6" class="sticker" style="left:280px;top:900px;background:{C['red']};color:{C['ink']};font-size:54px">전체의 3분의 2</div>
      <div class="src" style="top:1105px">{SRC_P} · p25</div></div>
    <div id="g7" class="g">
      <div id="k70" class="row" style="top:540px;background:{C['card']};color:{C['dim']}">{WRENCH.format(s=80, c=C['dim'])} 코드 짜기</div>
      <div id="k71" class="row" style="top:760px;background:{C['card']};border:8px solid {C['yel']};color:{C['yel']};font-size:70px">{MAG.format(s=90, c=C['yel'])} 알아내기</div>
      <div id="st7" class="sticker" style="left:130px;top:990px;font-size:40px">※ 모델 1개 · 이름 바꾸기 작업 2종으로 잰 결과</div>
      <div class="src" style="top:1105px">{SRC_P}</div></div>
    <div id="g8" class="g"><div class="big h" style="top:470px;font-size:60px">매일 논문 하나, 쉽게</div>
      <div id="th8" class="abs" style="left:150px;top:600px">{THUMB}</div>
      <div id="lk8" class="abs h" style="left:150px;top:900px;width:340px;text-align:center;font-size:56px;color:{C['yel']}">좋아요</div>
      <div id="fw8" class="abs h" style="left:560px;top:700px;width:380px;height:150px;border-radius:75px;background:{C['red']};display:flex;align-items:center;justify-content:center;font-size:62px">+ 팔로우</div>
      <div id="nm8" class="abs h" style="left:560px;top:900px;width:380px;text-align:center;font-size:48px">하루지식하나</div></div>"""
    c5 = mid(L, E, 7, 0.55)   # '헛바퀴' 뒤 65.6% 화면으로
    spans = [("g0", L[0], L[2]), ("g1", L[2], L[3]), ("g2", L[3], L[4]), ("g3", L[4], L[6]), ("g4", L[6], L[7]),
             ("g5", L[7], c5), ("g6", c5, L[8]), ("g7", L[8], L[9]), ("g8", L[9], total)]
    js = (groups_js(spans, total)
          + f"tl.set('#l0a, #l0b, #st0',{{opacity:0}},0);"
          + f"tl.fromTo('.coin',{{scale:0}},{{scale:1,duration:0.22,stagger:0.05,ease:'back.out(2)'}},{L[1]:.3f});"
          + f"tl.to('.coin i.gr',{{opacity:1,duration:0.15,stagger:0.09}},{mid(L, E, 1, 0.22):.3f});"
          + f"tl.to('.coin i.gd',{{opacity:1,duration:0.2}},{mid(L, E, 1, 0.45):.3f});"
          + pop("#l0a", mid(L, E, 1, 0.45)) + pop("#l0b", mid(L, E, 1, 0.5)) + stick("#st0", mid(L, E, 1, 0.75), -4)
          + f"tl.fromTo('#b10',{{scaleX:0}},{{scaleX:1,duration:0.35}},{mid(L, E, 2, 0.4):.3f});"
          + f"tl.fromTo('#b11',{{scaleX:0}},{{scaleX:1,duration:0.9,ease:'power2.out'}},{mid(L, E, 2, 0.6):.3f});"
          + counter("#n11", 0, 1900, mid(L, E, 2, 0.6), 0.9, "Math.round(o.v).toLocaleString('ko-KR')")
          + counter("#n2", 0, 350, L[3] + 0.2, 0.9, "Math.round(o.v)")
          + f"tl.set('#c2',{{opacity:0}},0);" + pop("#c2", mid(L, E, 3, 0.55))
          + slam("#q3", L[4]) + f"tl.set('#w3, #r3, #st3',{{opacity:0}},0);tl.to('#q3',{{opacity:0,duration:0.15}},{L[5]:.3f});"
          + pop("#w3", L[5] + 0.05) + f"tl.fromTo('#x3',{{scaleX:0}},{{scaleX:1,duration:0.25}},{mid(L, E, 5, 0.18):.3f});"
          + slam("#r3", mid(L, E, 5, 0.3)) + stick("#st3", mid(L, E, 5, 0.62), -3)
          + f"tl.fromTo('#merc',{{scaleY:1}},{{scaleY:0.25,svgOrigin:'150 350',duration:1.0,ease:'power2.inOut'}},{L[6] + 0.3:.3f});"
          + f"tl.fromTo('#snow',{{rotation:0}},{{rotation:180,svgOrigin:'255 90',duration:2.5,ease:'none'}},{L[6]:.3f});"
          + f"tl.set('#q4',{{opacity:0}},0);" + stick("#q4", mid(L, E, 6, 0.7), 5)
          + f"tl.fromTo('#loopg',{{rotation:0}},{{rotation:720,svgOrigin:'210 210',duration:{c5 - L[7]:.2f},ease:'none'}},{L[7]:.3f});"
          + counter("#n5", 0, 300, L[7] + 0.3, 1.4, "'×'+Math.round(o.v)")
          + f"tl.set('#car5',{{opacity:0}},0);" + pop("#car5", mid(L, E, 7, 0.33))
          + f"tl.fromTo('#wh0, #wh1',{{rotation:0}},{{rotation:1440,transformOrigin:'50% 50%',duration:2.2,ease:'none'}},{mid(L, E, 7, 0.33):.3f});"
          + f"tl.fromTo('.sp',{{opacity:0.9,x:0,y:0}},{{opacity:0,x:-40,y:-30,duration:0.45,stagger:{{each:0.09,repeat:4}}}},{mid(L, E, 7, 0.35):.3f});"
          + shake("#car5", mid(L, E, 7, 0.4), 6, 8)
          + counter("#n6", 0, 65.6, c5 + 0.15, 1.0, "o.v.toFixed(1)+'%'")
          + f"tl.set('#st6',{{opacity:0}},0);" + stick("#st6", mid(L, E, 7, 0.85), -4)
          + f"tl.set('#k70, #k71, #st7',{{opacity:0}},0);" + pop("#k70", L[8] + 0.1) + slam("#k71", mid(L, E, 8, 0.55))
          + pop("#st7", mid(L, E, 8, 0.55))
          + f"tl.set('#th8, #lk8, #fw8, #nm8',{{opacity:0}},0);" + slam("#th8", mid(L, E, 9, 0.45)) + pop("#lk8", mid(L, E, 9, 0.5))
          + slam("#fw8", mid(L, E, 9, 0.75)) + pop("#nm8", mid(L, E, 9, 0.8)) + shake("#th8", mid(L, E, 9, 0.6), 8, 4)
          + PHOTO_JS(spans))
    fx = [(0.05, "impact-bass-1"), (L[1] + 0.1, "pop"), (mid(L, E, 1, 0.22), "click"), (mid(L, E, 1, 0.75), "pop"),
          (mid(L, E, 2, 0.6), "whoosh-short"), (L[3] + 0.2, "ping"), (L[4], "pop"), (mid(L, E, 5, 0.18), "error"),
          (mid(L, E, 5, 0.3), "impact-bass-1"), (L[6] + 0.3, "whoosh-short"), (L[7] + 0.3, "error"),
          (mid(L, E, 7, 0.35), "whoosh"), (c5 + 0.15, "impact-bass-1"), (mid(L, E, 8, 0.55), "ping"), (mid(L, E, 9, 0.45), "pop"), (mid(L, E, 9, 0.75), "sparkle")]
    return css, body, js, fx


PHOTO = {"on": False}
PHOTO_OF = {"g0": "p0", "g1": "p1", "g2": "p1", "g3": "p2", "g4": "p3", "g5": "p4", "g6": "p5", "g7": "p5"}
PHOTO_CSS = """
  #head, #tagw { z-index:3; }
  .ph { position:absolute; left:0; top:0; width:1080px; height:1920px; z-index:-1; overflow:hidden; }
  .ph img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
  .ph::after { content:''; position:absolute; inset:0; background:linear-gradient(180deg,rgba(14,26,43,.82) 0%,rgba(14,26,43,.45) 26%,rgba(14,26,43,.5) 50%,#0E1A2B 64%); }
"""


def PHOTO_JS(spans):
    if not PHOTO["on"]:
        return ""
    return "".join(f"tl.fromTo('#{g} .ph img',{{scale:1}},{{scale:1.08,duration:{b - a:.2f},ease:'none'}},{a:.3f});"
                   for g, a, b in spans if g in PHOTO_OF)


def p1_photo(L, E, total):
    PHOTO["on"] = True
    css, body, js, fx = p1(L, E, total)
    for g, ph in PHOTO_OF.items():
        tag = f'<div id="{g}" class="g">'
        body = body.replace(tag, tag + f'<div class="ph"><img src="assets/photos/{ph}.png"></div>', 1)
    return css + PHOTO_CSS, body, js, fx


S.SHORTS.update(p1=P1, p1ph=P1)
S.FN.update(p1=p1, p1ph=p1_photo)


# ---------- 표지(첫 화면) — 하루지식하나 시안 A 스타일: 글자·인포그래픽만, AI 사진 없음 ----------
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def cover():
    out = HERE / "shorts/cover"
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf"):
        shutil.copy(S.FONTS / f, out / "fonts" / f)
    Y, UP = "#FFD23F", "#FF4D5E"
    html = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
@font-face{{font-family:P;src:url("fonts/Pretendard-Black.otf");font-weight:900}}
@font-face{{font-family:P;src:url("fonts/Pretendard-ExtraBold.otf");font-weight:800}}
@font-face{{font-family:P;src:url("fonts/Pretendard-Bold.otf");font-weight:700}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}} *{{box-sizing:border-box}}
#r{{position:absolute;left:0;top:0;width:1080px;height:1920px;font-family:P;font-weight:900;letter-spacing:-.035em;color:#fff;overflow:hidden;
   background:radial-gradient(ellipse at 50% 30%,#1d2b47 0%,#0d1526 60%,#080d18 100%)}}
.a{{position:absolute}} .c{{left:0;right:0;text-align:center}}
.tag{{display:inline-block;font:800 38px P;padding:10px 26px;border-radius:14px}}
.card{{background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.10);border-radius:36px}}
.lab{{white-space:nowrap;font:700 40px P;color:#9fb0c8;letter-spacing:-.02em}} .mono{{font-variant-numeric:tabular-nums}}
</style></head><body><div id="r">
<div class="a c" style="top:140px"><span class="tag" style="background:#3DDC97;color:#05301d">토론토대 논문 · AI 코딩 에이전트</span></div>
<div class="a c" style="top:240px;font-size:112px;line-height:1.12">AI 코딩 토큰<br><span style="color:{Y}">80%는 딴 데 쓴다</span></div>
<div class="a card" style="left:60px;width:465px;top:560px;height:470px;padding:44px 0;text-align:center">
 <div class="lab">코드 고치기</div>
 <div class="mono" style="font-size:120px;color:#9fb0c8;margin-top:40px">400</div>
 <div class="lab" style="margin-top:14px">토큰</div></div>
<div class="a card" style="left:555px;width:465px;top:560px;height:470px;padding:44px 0;text-align:center;border-color:{UP}66;background:rgba(255,77,94,.08)">
 <div class="lab">읽기·찾기·테스트</div>
 <div class="mono" style="font-size:120px;color:{UP};margin-top:40px">1,900</div>
 <div class="lab" style="margin-top:14px">토큰</div></div>
<div class="a c lab" style="top:1060px;font-size:36px">파일 이름 하나 바꾸기 · 약 2,300토큰 중</div>
</div></body></html>"""
    f = out / "paper1.html"
    f.write_text(html, encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--screenshot={out / 'paper1.png'}", "--window-size=1200,2100", "--virtual-time-budget=3000", f.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 헤드리스 창은 창 테두리만큼 보이는 영역이 작아 1080x1920 으로 찍으면 오른쪽·아래가 흰 띠가 된다 → 크게 찍고 자른다
    from PIL import Image
    png = out / "paper1.png"
    im = Image.open(png).convert("RGB").crop((0, 0, 1080, 1920))
    assert im.getpixel((1075, 1915)) != (255, 255, 255), "표지 가장자리가 흰색 — 창 크기 확인"
    im.save(png)
    print("cover", out / "paper1.png")


def load_env():
    env = S.REPO / ".env"   # 저장소 루트의 .env(작업 폴더면 그 폴더 루트)
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.startswith("GEMINI_API_KEY=") and not os.environ.get("GEMINI_API_KEY"):
            os.environ["GEMINI_API_KEY"] = line.split("=", 1)[1].split("#")[0].strip()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "cover" in sys.argv[1:]:
        cover()
    elif "tts" in sys.argv[1:]:
        load_env()
        S.make_tts("p1")
    else:
        sid = "p1ph" if "photo" in sys.argv[1:] else "p1"
        root = HERE / "shorts" / sid
        if sid == "p1ph":   # 음성은 그림판과 같은 것을 쓴다(다시 사지 않음), 사진은 gen_photos.py 결과
            shutil.copytree(HERE / "shorts/p1/assets/audio", root / "assets/audio", dirs_exist_ok=True)
            shutil.copytree(HERE / "photos", root / "assets/photos", dirs_exist_ok=True)
        shutil.rmtree(root / "compositions", ignore_errors=True)
        S.build(sid)
        cap = root / "compositions/captions.html"   # 자막이 낱말 중간('2,300토/큰')에서 끊기지 않게
        cap.write_text(cap.read_text(encoding="utf-8").replace(".tx {", ".tx { word-break:keep-all;", 1), encoding="utf-8")
        cast = root / "compositions/cast.html"      # 상대역 얼굴·이름표: 주린이(분홍) → 궁금이(파랑)
        t = cast.read_text(encoding="utf-8")
        for a, b in ((f"background:{C['pink']}; }}", f"background:{C['blu']}; }}"), (f"color:{C['pink']}; }}", f"color:{C['blu']}; }}"),
                     (">주린이<", ">궁금이<")):
            assert a in t, a
            t = t.replace(a, b)
        cast.write_text(t, encoding="utf-8")
