"""리포트 쇼츠 — 유진투자증권 퀀트 「2026년 3분기 어닝 서프라이즈 전략과 Review」(2026.11.25), 하루지식하나 대화형.

하나 박사 ↔ 궁금이(운영자 지시 2026-12-05). 숫자는 리포트에 적힌 값만(쪽수 = 리포트 하단 [N] 표기).
python report_eugene_3q26.py tts   # 제미나이 TTS(하나 박사 Laomedeia · 궁금이 Puck)
python report_eugene_3q26.py       # 하이퍼프레임 프로젝트 → shorts/r1/
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_shorts as S  # noqa: E402
from build_shorts import mid, groups_js  # noqa: E402
from build_v2 import pop, slam, stick, shake, counter, C  # noqa: E402

S.HERE = HERE
S.NAME["H"] = "궁금이"
S.COL["H"] = C["blu"]
# 제미나이가 소수·큰 퍼센트를 잘못 읽지 않게 소리만 한글로(자막은 숫자 그대로).
S.TTS_FIX.update({"228%": "이백이십팔 퍼센트", "19.58%": "십구 점 오팔 퍼센트", "44.24%": "사십사 점 이사 퍼센트",
                  "17.08%": "십칠 점 영팔 퍼센트", "47.3조": "사십칠 점 삼 조"})

SRC = "출처 · 유진투자증권 퀀트 리포트(2026.11.25)"
TAG = ('<div class="abs" style="left:0;width:1080px;top:112px;text-align:center"><span style="display:inline-block;'
       f'background:{C["grn"]};color:#0E1A2B;font-size:34px;font-weight:900;padding:8px 22px;border-radius:14px">'
       '증권사 리포트 · 3분기 실적 리뷰</span></div>')
THUMB = ('<svg width="300" height="280" viewBox="0 0 100 94"><path d="M8 40 H26 V90 H8 Z" fill="#FFD23F"/>'
         '<path d="M30 42 L48 8 Q56 2 60 12 L56 36 H86 Q96 38 94 50 L86 84 Q84 90 76 90 H30 Z" fill="#FFD23F"/></svg>')

R1 = dict(
    title="실적역대급_주가는왜",
    head=f'실적은 역대급인데<br>주가는 <span style="color:{C["yel"]}">왜?</span>',
    lead=1.9,   # 첫 대사 시작 — 그 전 1.8초는 표지(COVER)만 보인다
    lines=[
        ["H", "실적이 예상보다 228%나 잘 나왔대. 그럼 주가는 날아갔겠네?"],
        ["T", "아니. 포스코퓨처엠 얘긴데, 발표하고 보름 만에 19.58% 빠졌어."],
        ["H", "엥? 그 회사만 이상한 거 아니야?"],
        ["T", "코스피 전체가 비슷해. 3분기 코스피 영업이익이 271조, 작년 같은 분기보다 221% 늘었거든."],
        ["T", "올해 전체 이익 예상도 연초엔 440조였는데, 지금은 997조까지 올라왔어."],
        ["H", "와, 다 같이 돈 엄청 번 거네?"],
        ["T", "다 같이는 아니야. 그 이익의 70%가 삼성전자랑 SK하이닉스 두 회사 몫이야. 둘 빼면 31%."],
        ["H", "그래도 이익이 늘었으면, 주가도 그만큼 올랐어야지."],
        ["T", "그게 안 따라왔어. 이익에 비해 주가가 비싼지 보는 PER이, 역사적 저점이래."],
        ["H", "그럼 왜 안 오르는데?"],
        ["T", "딱 잘라 말하진 않아. 대신 이건 보여줘. 올해 외국인이 224조를 팔았어. 개인은 100조, 기관은 47.3조를 샀고. 10월에 크게 빠졌을 때도 외국인은 안 돌아왔대."],
        ["H", "실적 좋은 종목은 그래도 오르는 거 아냐?"],
        ["T", "그것도 갈렸어. 똑같이 실적이 깜짝 좋았는데, LS일렉트릭은 44.24% 오르고, 삼성이앤에이는 17.08% 빠졌어.",
         "똑같이 실적이 깜짝 좋았는데, LS ELECTRIC은 44.24% 오르고, 삼성E&A는 17.08% 빠졌어."],
        ["H", "그럼 리포트는 어디를 보래?"],
        ["T", "이익은 오르는데 주가는 빠진 업종. 통신서비스, 호텔·레저, 소매유통을 꼽았어. 물론 투자 권유는 아니야."],
        ["T", "매일 리포트 하나씩 쉽게 풀어 줄게. 좋아요랑 팔로우 꼭 눌러 줘!"],
    ])


def r1(L, E, total):
    coins = "".join(f'<div class="coin{" on" if i < 7 else ""}" style="left:{125 + (i % 5) * 172}px;top:{520 + (i // 5) * 172}px"></div>'
                    for i in range(10))
    css = f"""
  .coin {{ position:absolute; width:150px; height:150px; border-radius:50%; background:{C['card']}; }}
  .coin.on {{ background:{C['yel']}; box-shadow:0 8px 0 #B8901A; }}
  .vbar {{ position:absolute; bottom:{1920 - 1010}px; width:260px; border-radius:22px 22px 0 0; transform-origin:50% 100%; }}
  .vlb {{ position:absolute; width:260px; text-align:center; font-weight:900; }}
  .row {{ position:absolute; left:70px; width:940px; height:180px; border-radius:36px; display:flex; align-items:center; justify-content:center; gap:24px; font-size:62px; font-weight:900; }}
  #x4 {{ position:absolute; left:110px; top:610px; width:860px; height:14px; background:{C['red']}; transform-origin:0 50%; }}
  .flow {{ position:absolute; left:70px; width:940px; height:150px; }}
  .flow .nm {{ position:absolute; left:0; top:44px; width:170px; font-size:48px; font-weight:900; }}
  .flow .bar {{ position:absolute; top:30px; height:90px; border-radius:16px; }}
  .flow .v {{ position:absolute; top:38px; font-size:56px; font-weight:900; }}
  #axis {{ position:absolute; left:600px; top:540px; width:6px; height:470px; background:{C['dim']}; }}
  .vs {{ position:absolute; top:560px; width:440px; height:430px; border-radius:36px; background:{C['card']}; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }}
  .vs span {{ font-size:46px; font-weight:900; }} .vs b {{ font-size:80px; font-weight:900; margin-top:20px; }} .vs i {{ font-style:normal; font-size:34px; font-weight:800; color:{C['dim']}; margin-top:14px; }}
  .sec {{ position:absolute; left:70px; width:940px; height:160px; border-radius:36px; background:{C['card']}; display:flex; align-items:center; justify-content:space-between; padding:0 50px; box-sizing:border-box; font-size:58px; font-weight:900; }}
  .sec em {{ font-style:normal; font-size:40px; color:{C['grn']}; }}
"""
    # 외국인·개인·기관: 축에서 순매도는 왼쪽, 순매수는 오른쪽(길이 = 금액 비례, 224조 = 330px).
    #   이름은 왼쪽 칸 고정, 순매도 금액 글자는 축 오른쪽에(막대와 안 겹치게).
    px = 330 / 224
    ax = 530                                       # .flow 기준 축 x(화면 x = 600)
    flows = [("외국인", -224, "-224조", C["red"]), ("개인", 100, "+100조", C["grn"]), ("기관", 47.3, "+47.3조", C["grn"])]
    frows = ""
    for i, (nm, v, lab, col) in enumerate(flows):
        w = round(abs(v) * px)
        left = ax - w if v < 0 else ax + 6
        vx = ax + 24 if v < 0 else left + w + 18
        frows += (f'<div id="f{i}" class="flow" style="top:{560 + i * 160}px"><div class="nm">{nm}</div>'
                  f'<div class="bar" style="left:{left}px;width:{w}px;background:{col};transform-origin:{"100%" if v < 0 else "0%"} 50%"></div>'
                  f'<div class="v" style="left:{vx}px;color:{col}">{lab}</div></div>')
    body = TAG + f"""
    <div id="g0" class="g"><div class="big" style="top:470px;font-size:42px;font-weight:800;color:{C['dim']}">포스코퓨처엠 · 3분기 영업이익</div>
      <div id="n0" class="big h" style="top:540px;font-size:220px;color:{C['yel']}">+0%</div>
      <div class="big" style="top:800px;font-size:40px;font-weight:800;color:{C['dim']}">예상치보다 더 나옴</div>
      <div id="st0" class="sticker" style="left:230px;top:900px;background:{C['red']};color:{C['ink']};font-size:64px">주가 -19.58%</div>
      <div class="src" style="top:1080px">실적 발표 15일(+15D) 뒤 · {SRC} p14</div></div>
    <div id="g1" class="g"><div class="big" style="top:480px;font-size:44px;font-weight:800;color:{C['dim']}">3분기 코스피 영업이익</div>
      <div id="n1" class="big h" style="top:560px;font-size:200px;color:{C['yel']}">0조</div>
      <div id="st1" class="sticker" style="left:180px;top:840px;background:{C['grn']}">작년 같은 분기보다 +221%</div>
      <div class="src" style="top:1080px">{SRC} p5</div></div>
    <div id="g2" class="g"><div class="big h" style="top:470px;font-size:50px">올해 코스피 영업이익 예상</div>
      <div id="b20" class="vbar" style="left:200px;height:{round(400 * 440 / 997)}px;background:{C['dim']}"></div>
      <div id="b21" class="vbar" style="left:620px;height:400px;background:{C['yel']}"></div>
      <div class="vlb" style="left:200px;top:{1010 - round(400 * 440 / 997) - 80}px;font-size:60px;color:{C['dim']}">440조</div>
      <div id="v21" class="vlb" style="left:620px;top:530px;font-size:72px;color:{C['yel']}">997조</div>
      <div class="vlb" style="left:200px;top:1025px;font-size:40px;color:{C['dim']}">연초 예상</div>
      <div class="vlb" style="left:620px;top:1025px;font-size:40px">지금 예상</div>
      <div class="src" style="top:1090px">{SRC} p4</div></div>
    <div id="g3" class="g"><div class="big h" style="top:440px;font-size:50px">3분기 코스피 영업이익 = 동전 10개</div>{coins}
      <div id="l3" class="abs h" style="left:70px;top:870px;font-size:44px;color:{C['yel']}">● 삼성전자 + SK하이닉스 70%</div>
      <div id="st3" class="sticker" style="left:280px;top:950px;background:{C['blu']};color:{C['bg']}">둘 빼면 +31%</div>
      <div class="src" style="top:1080px">{SRC} p5</div></div>
    <div id="g4" class="g"><div id="w4" class="row" style="top:520px;background:{C['card']};color:{C['dim']}">이익만큼 주가도 ↑</div><div id="x4"></div>
      <div id="r4" class="row" style="top:760px;background:{C['grn']};color:{C['bg']}">코스피 PER = 역사적 저점</div>
      <div id="st4" class="sticker" style="left:170px;top:970px;background:{C['yel']};font-size:42px">PER = 이익에 비해 주가가 비싼가</div>
      <div class="src" style="top:1090px">{SRC} p8</div></div>
    <div id="g5" class="g"><div class="big h" style="top:450px;font-size:48px">올해 누가 사고 팔았나</div><div id="axis"></div>{frows}
      <div id="st5" class="sticker" style="left:170px;top:1030px;background:{C['red']};color:{C['ink']};font-size:40px">10월 급락에도 외국인은 안 돌아옴</div>
      <div class="src" style="top:1120px">연초 이후 누적 순매수 · {SRC} p10</div></div>
    <div id="g6" class="g"><div class="big h" style="top:460px;font-size:46px">똑같이 실적 서프라이즈, 발표 15일 뒤</div>
      <div id="c60" class="vs" style="left:60px;border-top:14px solid {C['grn']}"><span>LS ELECTRIC</span><b style="color:{C['grn']}">+44.24%</b><i>주가</i></div>
      <div class="big h" style="top:750px;font-size:44px;color:{C['dim']}">VS</div>
      <div id="c61" class="vs" style="left:580px;border-top:14px solid {C['red']}"><span>삼성E&amp;A</span><b style="color:{C['red']}">-17.08%</b><i>주가</i></div>
      <div class="src" style="top:1080px">{SRC} p14</div></div>
    <div id="g7" class="g"><div class="big h" style="top:450px;font-size:48px">이익 ↑ 주가 ↓ 업종</div>
      {''.join(f'<div id="k{i}" class="sec" style="top:{540 + i * 180}px"><span>{n}</span><em>리포트가 꼽음</em></div>' for i, n in enumerate(("통신서비스", "호텔·레저", "소매유통")))}
      <div id="st7" class="sticker" style="left:230px;top:1090px;font-size:38px">※ 리포트 관점 · 투자 권유 아님</div></div>
    <div id="g8" class="g"><div class="big h" style="top:470px;font-size:60px">매일 리포트 하나, 쉽게</div>
      <div id="th8" class="abs" style="left:150px;top:600px">{THUMB}</div>
      <div id="lk8" class="abs h" style="left:150px;top:900px;width:340px;text-align:center;font-size:56px;color:{C['yel']}">좋아요</div>
      <div id="fw8" class="abs h" style="left:560px;top:700px;width:380px;height:150px;border-radius:75px;background:{C['red']};display:flex;align-items:center;justify-content:center;font-size:62px">+ 팔로우</div>
      <div id="nm8" class="abs h" style="left:560px;top:900px;width:380px;text-align:center;font-size:48px">하루지식하나</div></div>"""
    spans = [("g0", L[0], L[2]), ("g1", L[2], L[4]), ("g2", L[4], L[6]), ("g3", L[6], L[7]), ("g4", L[7], L[9]),
             ("g5", L[9], L[11]), ("g6", L[11], L[13]), ("g7", L[13], L[15]), ("g8", L[15], total)]
    js = (groups_js(spans, total)
          + counter("#n0", 0, 228, L[0] + 0.15, 1.1, "'+'+Math.round(o.v)+'%'")
          + f"tl.set('#st0',{{opacity:0}},0);" + stick("#st0", mid(L, E, 1, 0.6), -4) + shake("#g0", mid(L, E, 1, 0.65), 14, 6)
          + counter("#n1", 0, 271, L[3] + 0.2, 1.1, "Math.round(o.v)+'조'")
          + f"tl.set('#st1',{{opacity:0}},0);" + stick("#st1", mid(L, E, 3, 0.7), -3)
          + f"tl.set('#b20, #b21, #v21',{{opacity:0}},0);tl.set('#b20, #b21',{{opacity:1}},{L[4]:.3f});"
          + f"tl.fromTo('#b20',{{scaleY:0}},{{scaleY:1,duration:0.5,ease:'power2.out'}},{mid(L, E, 4, 0.2):.3f});"
          + f"tl.fromTo('#b21',{{scaleY:0}},{{scaleY:1,duration:0.8,ease:'power2.out'}},{mid(L, E, 4, 0.6):.3f});"
          + slam("#v21", mid(L, E, 4, 0.6) + 0.7)
          + f"tl.fromTo('.coin',{{scale:0}},{{scale:1,duration:0.2,stagger:0.05,ease:'back.out(2)'}},{L[6] + 0.1:.3f});"
          + f"tl.set('#l3, #st3',{{opacity:0}},0);" + pop("#l3", mid(L, E, 6, 0.35)) + stick("#st3", mid(L, E, 6, 0.8), -4)
          + f"tl.set('#w4, #r4, #st4',{{opacity:0}},0);" + pop("#w4", L[7] + 0.2)
          + f"tl.fromTo('#x4',{{scaleX:0}},{{scaleX:1,duration:0.25}},{mid(L, E, 8, 0.15):.3f});"
          + slam("#r4", mid(L, E, 8, 0.55)) + pop("#st4", mid(L, E, 8, 0.3))
          + f"tl.set('#f0, #f1, #f2, #st5',{{opacity:0}},0);"
          + pop("#f0", mid(L, E, 10, 0.18)) + f"tl.fromTo('#f0 .bar',{{scaleX:0}},{{scaleX:1,duration:0.6}},{mid(L, E, 10, 0.18):.3f});"
          + shake("#f0", mid(L, E, 10, 0.25), 10, 5)
          + pop("#f1", mid(L, E, 10, 0.35)) + f"tl.fromTo('#f1 .bar',{{scaleX:0}},{{scaleX:1,duration:0.4}},{mid(L, E, 10, 0.35):.3f});"
          + pop("#f2", mid(L, E, 10, 0.45)) + f"tl.fromTo('#f2 .bar',{{scaleX:0}},{{scaleX:1,duration:0.4}},{mid(L, E, 10, 0.45):.3f});"
          + stick("#st5", mid(L, E, 10, 0.72), -3)
          + f"tl.set('#c60, #c61',{{opacity:0}},0);" + slam("#c60", mid(L, E, 12, 0.4)) + slam("#c61", mid(L, E, 12, 0.72))
          + shake("#c61", mid(L, E, 12, 0.78), 10, 5)
          + f"tl.set('#k0, #k1, #k2, #st7',{{opacity:0}},0);"
          + "".join(pop(f"#k{i}", mid(L, E, 14, f), 0.3, 40) for i, f in enumerate((0.25, 0.37, 0.5)))
          + stick("#st7", mid(L, E, 14, 0.8), -3)
          + f"tl.set('#th8, #lk8, #fw8, #nm8',{{opacity:0}},0);" + slam("#th8", mid(L, E, 15, 0.45)) + pop("#lk8", mid(L, E, 15, 0.5))
          + slam("#fw8", mid(L, E, 15, 0.75)) + pop("#nm8", mid(L, E, 15, 0.8)) + shake("#th8", mid(L, E, 15, 0.6), 8, 4))
    fx = [(0.05, "impact-bass-1"), (L[0] + 0.1, "whoosh-short"), (L[0] + 1.1, "ping"), (mid(L, E, 1, 0.6), "error"), (L[3] + 1.3, "ping"),
          (mid(L, E, 4, 0.6) + 0.7, "impact-bass-1"), (L[6] + 0.1, "pop"), (mid(L, E, 6, 0.8), "pop"),
          (mid(L, E, 8, 0.15), "error"), (mid(L, E, 8, 0.55), "impact-bass-1"), (mid(L, E, 10, 0.18), "whoosh-short"),
          (mid(L, E, 10, 0.72), "error"), (mid(L, E, 12, 0.4), "pop"), (mid(L, E, 12, 0.72), "impact-bass-1")] + \
         [(mid(L, E, 14, f), "click") for f in (0.25, 0.37, 0.5)] + [(mid(L, E, 15, 0.45), "pop"), (mid(L, E, 15, 0.75), "sparkle")]
    return css + COVER_CSS, COVER + body, COVER_JS + js, fx


S.SHORTS.update(r1=R1)
S.FN.update(r1=r1)


# ---------- 표지(첫 화면 = 섬네일) — 거시: 코스피 이익 997조(+225%) vs 주가는 역사적 저점(PER). 숫자는 리포트 p4·p8 ----------
# 장면 안 HTML 로 그린다(헤드리스 캡처 없음). 섬네일 PNG 는 렌더된 영상 첫 프레임에서 뽑는다.
COVER_UNTIL = 1.8
# 3분기 코스피 영업이익(십억원) — 리포트 p5 그래프 값 그대로. 막대 높이만 쓰고, 글자는 리포트 본문 표현(271조·+221%)만.
Q3_OP = [("22", 55187), ("23", 52877), ("24", 68341), ("25", 84272), ("26", 270587)]
COVER_CSS = f"""
  #cv {{ position:absolute; inset:0; z-index:50; background:#0B1220; }}
  #cv .c {{ position:absolute; left:0; width:1080px; text-align:center; }}
  #cv .tg {{ display:inline-block; font-size:36px; font-weight:800; padding:8px 22px; border-radius:10px; background:#E8202E; color:#fff; }}
  #cv .ch {{ position:absolute; left:70px; width:940px; top:600px; height:720px; border-radius:28px; background:#111B2E; border:2px solid #22314C; }}
  #cv .gl {{ position:absolute; left:60px; width:820px; height:2px; background:#1E2B44; }}
  #cv .qb {{ position:absolute; bottom:110px; width:110px; border-radius:12px 12px 0 0; background:#3A4A66; }}
  #cv .qx {{ position:absolute; bottom:56px; width:110px; text-align:center; font-size:32px; font-weight:800; color:#7F8FA9; }}
  #cv .st {{ position:absolute; padding:12px 26px; border-radius:16px; font-size:46px; font-weight:900; box-shadow:0 8px 0 rgba(0,0,0,.45); }}
"""
_top = max(v for _, v in Q3_OP)
_bars = "".join(
    f'<div class="qb" style="left:{80 + n * 165}px;height:{round(400 * v / _top)}px;'
    f'{"background:" + C["yel"] + ";box-shadow:0 0 40px " + C["yel"] + "66" if n == 4 else ""}"></div>'
    f'<div class="qx" style="left:{80 + n * 165}px{";color:" + C["yel"] if n == 4 else ""}">3Q{y}</div>'
    for n, (y, v) in enumerate(Q3_OP))
COVER = f"""<div id="cv" data-layout-allow-overlap>
  <div class="c" style="top:150px"><span class="tg">증권사 리포트 해부</span></div>
  <div class="c h" style="top:235px;font-size:86px;line-height:1.14">이익은 역대급인데<br>외국인은 <span style="color:{C['red']}">224조</span> 던졌다</div>
  <div class="c" style="top:470px;font-size:40px;font-weight:800;color:#9fb0c8">개인은 100조 샀다 · 누가 맞을까?</div>
  <div class="ch">
    <div class="abs h" style="left:40px;top:30px;font-size:38px;color:#C9D4E5">코스피 3분기 영업이익</div>
    {''.join(f'<div class="gl" style="top:{210 + g * 100}px"></div>' for g in range(4))}
    {_bars}
    <div class="abs h" style="left:430px;top:190px;width:300px;text-align:right;font-size:72px;color:{C['yel']}">271조 →</div>
  </div>
  <div id="cv2" class="st" style="left:520px;top:900px;background:{C['grn']};color:#05301d;transform:rotate(-6deg)">+221%</div>
  <div id="cv3" class="st" style="left:110px;top:1380px;background:{C['blu']};color:#06203d;transform:rotate(-3deg)">그런데 주가는 역사적 저점</div>
  <div class="c" style="top:1510px;font-size:30px;font-weight:700;color:#6F7F99">자료 · 유진투자증권 퀀트 리포트(2026.11.25) p5·p8·p10</div>
</div>"""
# 첫 프레임부터 완성(섬네일) → 스티커 흔들림 → 1.8초에 빠지고 본편
COVER_JS = (shake("#cv3", 0.9, 10, 5)
            + f"tl.to('#cv',{{opacity:0,duration:0.2}},{COVER_UNTIL - 0.2:.2f});tl.set('#cv',{{visibility:'hidden'}},{COVER_UNTIL:.2f});")


def load_env():
    if os.environ.get("GEMINI_API_KEY"):
        return
    # 워크트리엔 .env 가 없을 수 있다 — 저장소 루트, 그다음 원본 체크아웃 루트(.claude/worktrees/<이름> 의 세 단계 위).
    for env in (S.REPO / ".env", S.REPO.parents[2] / ".env"):
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    os.environ["GEMINI_API_KEY"] = line.split("=", 1)[1].split("#")[0].strip()
                    return


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "tts" in sys.argv[1:]:
        load_env()
        S.make_tts("r1")
    else:
        root = HERE / "shorts" / "r1"
        S.build("r1")
        cap = root / "compositions/captions.html"
        cap.write_text(cap.read_text(encoding="utf-8").replace(".tx {", ".tx { word-break:keep-all;", 1), encoding="utf-8")
        cast = root / "compositions/cast.html"      # 상대역 얼굴·이름표: 주린이(분홍) → 궁금이(파랑)
        t = cast.read_text(encoding="utf-8")
        for a, b in ((f"background:{C['pink']}; }}", f"background:{C['blu']}; }}"), (f"color:{C['pink']}; }}", f"color:{C['blu']}; }}"),
                     (">주린이<", ">궁금이<")):
            assert a in t, a
            t = t.replace(a, b)
        # 출연진은 표지가 빠진 뒤 등장(표지 = 섬네일 첫 프레임에 얼굴이 겹치지 않게)
        t = t.replace("window.__timelines[\"cast\"] = tl;", f"tl.fromTo('#ca-f, #ca-n, #cb-f, #cb-n',{{opacity:0}},{{opacity:1,duration:0.2}},{COVER_UNTIL:.2f});window.__timelines[\"cast\"] = tl;", 1)
        assert "COVER" not in t and f"{COVER_UNTIL:.2f});window" in t
        cast.write_text(t, encoding="utf-8")
