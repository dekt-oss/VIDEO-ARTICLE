"""주간 리서치 컨센서스(2026-11 4주차) → 세로 쇼츠 2편. build_shorts 의 틀(음성·자막·캐릭터·렌더 묶음)을 그대로 쓴다.

python build_shorts_weekly.py tts   # 음성(제미나이 TTS, 편당 몇 센트)
python build_shorts_weekly.py       # 하이퍼프레임 프로젝트 → shorts/w1, shorts/w2
숫자는 ARIA 원문 리포트에서 확인한 것만 쓴다(출처는 화면 하단). 요약본에만 있고 원문 미확인인 수치는 쓰지 않는다.
"""
import sys
import build_shorts as S
from build_shorts import mid, groups_js, W, H
from build_v2 import pop, slam, stick, shake, counter, C

TAG = '<div class="abs" style="left:0;width:1080px;top:112px;text-align:center"><span style="display:inline-block;background:{c};color:#0E1A2B;font-size:34px;font-weight:900;padding:8px 22px;border-radius:14px">이번 주 증권사 공통 의견 · 11월 넷째 주</span></div>'


def end_card(gid, date, what):
    return f"""<div id="{gid}" class="g"><div class="big h" style="top:500px;font-size:60px;color:{C['dim']}">다음 주 체크</div>
      <div class="card" style="top:600px;height:360px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-top:16px solid {C['yel']}">
        <div style="font-size:120px;font-weight:900;color:{C['yel']}">{date}</div><div style="font-size:60px;font-weight:900">{what}</div></div>
      <div class="big h" style="top:1020px;font-size:46px;color:{C['ink']}">하루지식하나 · 매주 정리</div>
      <div class="src" style="top:1100px">※ 증권사 리포트 정리 · 투자 권유 아님</div></div>"""


# ---------- 1편: AI 쇼크인데 AI 부품은 모자라다 ----------
W1 = dict(
    title="주가폭락인데_수출은232",
    head=f'주가는 빠졌는데<br><span style="color:{C["yel"]}">수출은 폭발?</span>',
    cover="mock2/A_w1.png", cover_flat=True, cover_tag="11월 코스피 vs 수출",
    cover_txt=f'주가는<br><span style="color:#4DA3FF">−6.16%</span><br>메모리 수출은<br><span style="color:#FFD23F">+232%</span>?!',
    lines=[
        ["H", "야, 코스피가 하루에 6% 올랐다가, 다음 날 6% 빠졌대. 이게 뭐야?"],
        ["T", "11월 24일, 젠슨 황이 엔비디아로 돌아온다니까 6.32% 올라서 5,006. 다음 날엔 6.16% 빠져서 4,697. 하루 만에 도로 제자리야."],
        ["H", "왜 또 빠졌는데?"],
        ["T", "AI에 쏟아부은 돈, 진짜 회수할 수 있냐는 의심 때문이래. 그날 외국인만 1조 9천억 원어치 팔았어."],
        ["H", "그럼 AI 이제 끝난 거야?"],
        ["T", "근데 증권사들이 같이 짚은 게 있어. AI 부품은 아직도 모자라."],
        ["T", "첫째 메모리. 11월 1일부터 20일까지 메모리 수출이, 1년 전보다 232% 늘었어."],
        ["T", "둘째 기판. 칩을 올려 붙이는 판인데, 모자라서 값을 올리는 중이야. 코리아써키트는 주문 잔고가 석 달 새 115% 늘었어."],
        ["T", "셋째 ESS. 전기를 모아두는 큰 배터리야. 미국 관세가 중국산은 40.9%, 한국산은 12.5%라 한국이 유리해."],
        ["H", "아, 주가는 의심받는데, 물건은 없어서 못 파는 거네?"],
        ["T", "바로 그거. 투자 권유는 아니고, 다음 주 12월 1일 젠슨 황 청문회는 꼭 체크해."],
    ])


def w1(L, E, total):
    xs, vals, lab = (150, 540, 930), (4708.54, 5006.03, 4697.51), ("11/23", "11/24", "11/25")
    ys = [round(340 - (v - 4650) / 400 * 250) for v in vals]
    pts = " ".join(f"{x},{y}" for x, y in zip(xs, ys))
    dots = "".join(f'<circle id="d1{i}" cx="{x}" cy="{y}" r="16" fill="{c}"/>' for i, (x, y, c) in enumerate(zip(xs, ys, (C['dim'], C['red'], C['blu']))))
    tags = "".join(f'<div id="t1{i}" class="abs" style="left:{x - 150}px;top:{560 + y - (120 if i == 1 else -30)}px;width:300px;text-align:center"><div style="font-size:34px;font-weight:800;color:{C["dim"]}">{d}</div><div style="font-size:56px;font-weight:900;color:{c}">{v:,.2f}</div></div>'
                   for i, (x, y, d, v, c) in enumerate(zip(xs, ys, lab, vals, (C['ink'], C['red'], C['blu']))))
    css = f"""
  .vs {{ position:absolute; top:540px; width:430px; height:420px; border-radius:36px; background:{C['card']}; display:flex; flex-direction:column; align-items:center; justify-content:center; }}
  .vs span {{ font-size:44px; font-weight:800; color:{C['dim']}; }} .vs b {{ font-size:110px; font-weight:900; margin-top:16px; }} .vs i {{ font-style:normal; font-size:110px; font-weight:900; }}
  .row {{ position:absolute; left:70px; width:940px; height:180px; border-radius:36px; display:flex; align-items:center; justify-content:center; font-size:60px; font-weight:900; }}
  #x3 {{ position:absolute; left:110px; top:640px; width:860px; height:14px; background:{C['red']}; transform-origin:0 50%; }}
  .hb {{ position:absolute; bottom:{H - 1020}px; width:300px; border-radius:24px 24px 0 0; transform-origin:50% 100%; }}
"""
    body = TAG.format(c=C['grn']) + f"""
    <div id="g0" class="g"><div class="vs" style="left:60px"><span>11월 24일</span><b style="color:{C['red']}">+6%</b><i style="color:{C['red']}">↑</i></div>
      <div class="vs" style="left:590px"><span>11월 25일</span><b style="color:{C['blu']}">-6%</b><i style="color:{C['blu']}">↓</i></div>
      <div id="q0" class="sticker" style="left:330px;top:1010px;background:{C['pink']};font-size:60px">이게 뭐야?</div></div>
    <div id="g1" class="g"><div class="big" style="top:470px;font-size:44px;font-weight:800;color:{C['dim']}">코스피</div>
      <svg class="abs" style="left:0;top:560px" width="1080" height="420" viewBox="0 0 1080 420"><polyline id="ln1" points="{pts}" fill="none" stroke="{C['yel']}" stroke-width="12" stroke-linejoin="round" stroke-linecap="round" pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="1000"/>{dots}</svg>{tags}
      <div id="st1" class="sticker" style="left:300px;top:985px;background:{C['yel']};font-size:46px">젠슨 황 효과 = 하루</div>
      <div class="src" style="top:1100px">출처 · 미래에셋·신한 마감 시황 (11/24·11/25)</div></div>
    <div id="g2" class="g"><div id="q2" class="big h" style="top:470px;font-size:200px;color:{C['pink']}">?</div>
      <div id="c2" class="card" style="top:560px;height:300px;padding:40px;text-align:center;display:flex;flex-direction:column;justify-content:center">
        <div style="font-size:58px;font-weight:900;line-height:1.3">AI에 쏟아부은 돈,<br><span style="color:{C['red']}">회수할 수 있어?</span></div></div>
      <div id="st2" class="sticker" style="left:150px;top:910px;background:{C['blu']};color:{C['ink']};font-size:50px">외국인 −1조 9천억 원 (11/25)</div>
      <div class="src" style="top:1100px">출처 · 신한 마감 시황 · 미래에셋 (KRX 기준)</div></div>
    <div id="g3" class="g"><div class="row" style="top:560px;background:{C['card']};color:{C['dim']}">AI 이제 끝?</div><div id="x3"></div>
      <div id="r3" class="row" style="top:820px;background:{C['grn']};color:{C['bg']};font-size:62px">AI 부품은 아직 모자라</div></div>
    <div id="g4" class="g"><div class="big" style="top:500px;font-size:50px;font-weight:900">① 메모리 수출</div>
      <div id="n4" class="big h" style="top:600px;font-size:220px;color:{C['yel']}">+0%</div>
      <div class="big" style="top:860px;font-size:40px;font-weight:800;color:{C['dim']}">11월 1~20일 · 1년 전 대비</div>
      <div class="src" style="top:1100px">출처 · 하나증권 반도체 (11/23)</div></div>
    <div id="g5" class="g"><div class="big" style="top:500px;font-size:50px;font-weight:900">② 기판 = 칩을 올려 붙이는 판</div>
      <div class="abs" style="left:340px;top:600px;width:400px;height:160px;border-radius:20px;background:#2E7D5B"><div style="position:absolute;left:130px;top:30px;width:140px;height:100px;border-radius:12px;background:#1B2333;color:{C['ink']};font-size:40px;font-weight:900;display:flex;align-items:center;justify-content:center">칩</div></div>
      <div id="st5" class="sticker" style="left:760px;top:640px;background:{C['red']};color:{C['ink']}">판값 ↑</div>
      <div class="big" style="top:800px;font-size:40px;font-weight:800;color:{C['dim']}">코리아써키트 주문 잔고 · 석 달 새</div>
      <div id="n5" class="big h" style="top:850px;font-size:170px;color:{C['grn']}">+0%</div>
      <div class="src" style="top:1100px">출처 · 하나증권 전기전자 (11/26) · 3분기, 전분기 대비</div></div>
    <div id="g6" class="g"><div class="big" style="top:490px;font-size:50px;font-weight:900">③ ESS · 미국 관세</div>
      <div id="b60" class="hb" style="left:170px;height:327px;background:{C['red']}"></div><div id="b61" class="hb" style="left:610px;height:100px;background:{C['grn']}"></div>
      <div class="abs h" style="left:170px;top:{1020 - 327 - 90}px;width:300px;text-align:center;font-size:72px;color:{C['red']}">40.9%</div>
      <div class="abs h" style="left:610px;top:{1020 - 100 - 90}px;width:300px;text-align:center;font-size:72px;color:{C['grn']}">12.5%</div>
      <div class="abs" style="left:170px;top:1030px;width:300px;text-align:center;font-size:44px;font-weight:900">중국산</div>
      <div class="abs" style="left:610px;top:1030px;width:300px;text-align:center;font-size:44px;font-weight:900">한국산</div>
      <div class="src" style="top:1100px">출처 · 하나증권 2차전지 2027 전망 (11/23)</div></div>
    <div id="g7" class="g">
      <div id="k70" class="row" style="top:560px;background:{C['card']};justify-content:space-between;padding:0 60px;box-sizing:border-box"><span>주가</span><span style="color:{C['blu']}">의심받는 중</span></div>
      <div id="k71" class="row" style="top:780px;background:{C['card']};justify-content:space-between;padding:0 60px;box-sizing:border-box;border:8px solid {C['grn']}"><span>물건</span><span style="color:{C['grn']}">없어서 못 팖</span></div></div>
    {end_card("g8", "12/1", "젠슨 황 청문회")}"""
    spans = [("g0", L[0], L[1]), ("g1", L[1], L[2]), ("g2", L[2], L[4]), ("g3", L[4], L[6]), ("g4", L[6], L[7]),
             ("g5", L[7], L[8]), ("g6", L[8], L[9]), ("g7", L[9], L[10]), ("g8", L[10], total)]
    js = (groups_js(spans, total) + shake("#g0", 0.4, 12, 5) + stick("#q0", mid(L, E, 0, 0.6), -5)
          + f"tl.set('#d10, #d11, #d12, #t10, #t11, #t12',{{opacity:0}},0);"
          + pop("#d10", L[1] + 0.1) + pop("#t10", L[1] + 0.1)
          + f"tl.to('#ln1',{{strokeDashoffset:0,duration:{(E[1] - L[1]) * 0.55:.2f},ease:'none'}},{L[1] + 0.2:.3f});"
          + pop("#d11", mid(L, E, 1, 0.3)) + pop("#t11", mid(L, E, 1, 0.3)) + pop("#d12", mid(L, E, 1, 0.65)) + pop("#t12", mid(L, E, 1, 0.65))
          + stick("#st1", mid(L, E, 1, 0.85), -4)
          + slam("#q2", L[2]) + f"tl.set('#c2, #st2',{{opacity:0}},0);tl.to('#q2',{{opacity:0,duration:0.15}},{L[3]:.3f});"
          + pop("#c2", L[3] + 0.1) + stick("#st2", mid(L, E, 3, 0.6), 3)
          + f"tl.fromTo('#x3',{{scaleX:0}},{{scaleX:1,duration:0.25}},{L[5] + 0.2:.3f});" + slam("#r3", mid(L, E, 5, 0.5))
          + counter("#n4", 0, 232, mid(L, E, 6, 0.3), 1.2, "'+'+Math.round(o.v)+'%'")
          + stick("#st5", mid(L, E, 7, 0.35), 6) + counter("#n5", 0, 115, mid(L, E, 7, 0.65), 1.0, "'+'+Math.round(o.v)+'%'")
          + f"tl.fromTo('#b60, #b61',{{scaleY:0}},{{scaleY:1,duration:0.4,stagger:0.5,ease:'back.out(1.4)'}},{mid(L, E, 8, 0.45):.3f});"
          + f"tl.set('#k70, #k71',{{opacity:0}},0);" + pop("#k70", L[9] + 0.1) + slam("#k71", mid(L, E, 9, 0.5)))
    fx = [(0.05, "impact-bass-1"), (mid(L, E, 0, 0.6), "pop"), (mid(L, E, 1, 0.3), "ping"), (mid(L, E, 1, 0.65), "error"),
          (L[2], "pop"), (mid(L, E, 3, 0.6), "error"), (mid(L, E, 5, 0.5), "impact-bass-1"), (mid(L, E, 6, 0.3), "whoosh-short"),
          (mid(L, E, 7, 0.35), "pop"), (mid(L, E, 8, 0.45), "click"), (mid(L, E, 9, 0.5), "ping"), (L[10], "sparkle")]
    return css, body, js, fx


# ---------- 2편: 금리 또 올렸다, 폭락장에 버틴 건 ----------
W2 = dict(
    title="금리또올렸다_버틴건",
    head=f'금리 또 올렸다<br><span style="color:{C["yel"]}">폭락장에 버틴 건?</span>',
    cover="mock2/A_w2.png", cover_flat=True, cover_tag="11월 26일 한국은행",
    cover_txt=f'금리<br><span style="color:#FF4D4D">또 올렸다</span><br>근데 폭락장에<br><span style="color:#FFD23F">버틴 곳</span>이?',
    lines=[
        ["H", "주식은 이렇게 빠지는데, 금리를 또 올렸다며?"],
        ["T", "응. 11월 26일 한국은행이 기준금리를 3%에서 3.25%로 올렸어."],
        ["H", "주가가 이 난린데 왜 올려?"],
        ["T", "한은은 경제가 오히려 좋다고 봐. 내년 성장률 전망을 2.9%에서 4.1%로 확 올렸거든. 물가 잡겠다는 거야."],
        ["H", "설마 더 올려?"],
        ["T", "증권사 대부분은 내년 2월에 한 번 더 올려서, 3.5%에서 멈춘다고 봐. 3.75%까지 보는 곳도 있고."],
        ["H", "아 삐이, 그럼 이 와중에 버틴 데는 없어?", "아 ■■, 그럼 이 와중에 버틴 데는 없어?"],
        ["T", "있지. 첫째 은행. 11월 셋째 주에 코스피가 7.9% 빠질 때, 은행주는 2.9%만 빠졌어."],
        ["T", "게다가 은행들은 내년에 번 돈의 절반을, 배당이랑 자사주로 주주한테 돌려주는 게 목표래."],
        ["T", "둘째 화장품. 올해 수출이 30%쯤 늘고, 내년에도 22% 더 늘 거래. 만드는 공장이 모자랄 정도래."],
        ["H", "금리 올라도, 돈 꾸준히 버는 데는 버틴다는 거네?"],
        ["T", "그렇지. 투자 권유는 아니고, 다음 주 10일 미국 금리 결정은 꼭 체크해."],
    ])


def w2(L, E, total):
    css = f"""
  .row {{ position:absolute; left:70px; width:940px; height:180px; border-radius:36px; display:flex; align-items:center; justify-content:space-between; padding:0 60px; box-sizing:border-box; font-size:60px; font-weight:900; background:{C['card']}; }}
  .hb {{ position:absolute; top:640px; width:300px; border-radius:0 0 24px 24px; transform-origin:50% 0; }}
  .step {{ position:absolute; width:290px; border-radius:28px; background:{C['card']}; display:flex; flex-direction:column; align-items:center; justify-content:center; box-sizing:border-box; }}
"""
    body = TAG.format(c=C['yel']) + f"""
    <div id="g0" class="g"><div class="abs" style="left:290px;top:480px">{S.B.BANK.replace('width="300" height="300"', 'width="500" height="500"')}</div>
      <div id="q0" class="sticker" style="left:300px;top:1000px;background:{C['red']};color:{C['ink']};font-size:60px">금리 또 ↑</div></div>
    <div id="g1" class="g"><div class="big" style="top:500px;font-size:46px;font-weight:800;color:{C['dim']}">한국은행 기준금리</div>
      <div class="big h" style="top:580px;font-size:120px;color:{C['dim']}">3.00%</div>
      <div class="big h" style="top:720px;font-size:90px;color:{C['red']}">↓</div>
      <div id="r1" class="big h" style="top:800px;font-size:180px;color:{C['red']}">3.25%</div>
      <div class="src" style="top:1100px">11월 26일 결정 · 출처 대신·하나·SK증권 금통위 리뷰</div></div>
    <div id="g2" class="g"><div id="q2" class="big h" style="top:470px;font-size:200px;color:{C['pink']}">왜?</div>
      <div id="c2" class="card" style="top:560px;height:420px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center">
        <div style="font-size:46px;font-weight:800;color:{C['dim']}">한은 · 내년 성장률 전망</div>
        <div style="font-size:90px;font-weight:900;color:{C['dim']};margin-top:10px">2.9% →</div>
        <div id="n2" style="font-size:170px;font-weight:900;color:{C['grn']}">2.9%</div></div>
      <div id="st2" class="sticker" style="left:330px;top:1010px;background:{C['yel']};font-size:50px">물가 잡기</div>
      <div class="src" style="top:1100px">출처 · 유진·신한투자증권 금통위 리뷰 (8월 2.9% → 11월 4.1%)</div></div>
    <div id="g3" class="g"><div class="big" style="top:490px;font-size:50px;font-weight:900">다음 인상은? (내년 2월)</div>
      <div id="p30" class="step" style="left:60px;top:780px;height:200px"><div style="font-size:36px;font-weight:800;color:{C['dim']}">지금</div><div style="font-size:66px;font-weight:900">3.25%</div></div>
      <div id="p31" class="step" style="left:395px;top:680px;height:300px;border:8px solid {C['yel']}"><div style="font-size:36px;font-weight:800;color:{C['yel']}">증권사 대부분</div><div style="font-size:68px;font-weight:900;color:{C['yel']}">3.50%</div></div>
      <div id="p32" class="step" style="left:730px;top:580px;height:400px"><div style="font-size:36px;font-weight:800;color:{C['dim']}">일부</div><div style="font-size:66px;font-weight:900;color:{C['red']}">3.75%</div></div>
      <div id="bp" class="sticker" style="left:70px;top:620px;background:{C['red']};color:{C['ink']};font-size:60px">아 ■■</div>
      <div class="src" style="top:1100px">3.50%: 하나·대신·SK·메리츠 · 3.75%: 키움 (금통위 리뷰)</div></div>
    <div id="g4" class="g"><div class="big" style="top:490px;font-size:50px;font-weight:900">① 은행 · 11월 셋째 주</div>
      <div id="b40" class="hb" style="left:170px;height:{79 * 4}px;background:{C['blu']}"></div><div id="b41" class="hb" style="left:610px;height:{29 * 4}px;background:{C['grn']}"></div>
      <div class="abs" style="left:170px;top:570px;width:300px;text-align:center;font-size:46px;font-weight:900">코스피</div>
      <div class="abs" style="left:610px;top:570px;width:300px;text-align:center;font-size:46px;font-weight:900">은행주</div>
      <div class="abs h" style="left:170px;top:{640 + 79 * 4 + 10}px;width:300px;text-align:center;font-size:80px;color:{C['blu']}">−7.9%</div>
      <div class="abs h" style="left:610px;top:{640 + 29 * 4 + 10}px;width:300px;text-align:center;font-size:80px;color:{C['grn']}">−2.9%</div>
      <div class="src" style="top:1100px">출처 · 하나증권 은행 Weekly (11/23)</div></div>
    <div id="g5" class="g"><div class="big" style="top:490px;font-size:50px;font-weight:900">은행들 내년 목표</div>
      <svg class="abs" style="left:390px;top:570px" width="300" height="300" viewBox="0 0 300 300"><circle cx="150" cy="150" r="140" fill="{C['card']}"/><path id="pie5" d="M150 150 L150 10 A140 140 0 0 1 150 290 Z" fill="{C['yel']}"/></svg>
      <div id="r5" class="big h" style="top:890px;font-size:62px">번 돈의 <span style="color:{C['yel']}">50%</span> → 주주에게</div>
      <div class="big" style="top:980px;font-size:36px;font-weight:800;color:{C['dim']}">배당 + 자사주 (주주환원율)</div>
      <div class="src" style="top:1100px">출처 · 키움증권 은행 (11/26)</div></div>
    <div id="g6" class="g"><div class="big" style="top:490px;font-size:50px;font-weight:900">② 화장품 수출</div>
      <div class="row" style="top:580px"><span>올해</span><span id="n60" style="color:{C['pink']};font-size:90px">+0%</span></div>
      <div class="row" style="top:790px"><span>내년 전망</span><span id="n61" style="color:{C['pink']};font-size:90px">+0%</span></div>
      <div id="st6" class="sticker" style="left:250px;top:990px;background:{C['pink']};font-size:46px">공장이 모자랄 정도</div>
      <div class="src" style="top:1100px">출처 · 하나증권 화장품 (11/25·11/26)</div></div>
    <div id="g7" class="g">
      <div id="k70" class="row" style="top:560px"><span>금리</span><span style="color:{C['red']}">↑ 올라도</span></div>
      <div id="k71" class="row" style="top:780px;border:8px solid {C['grn']}"><span>꾸준히 버는 곳</span><span style="color:{C['grn']}">버팀</span></div></div>
    {end_card("g8", "12/10", "미국 금리 결정")}"""
    spans = [("g0", L[0], L[1]), ("g1", L[1], L[2]), ("g2", L[2], L[4]), ("g3", L[4], L[7]), ("g4", L[7], L[8]),
             ("g5", L[8], L[9]), ("g6", L[9], L[10]), ("g7", L[10], L[11]), ("g8", L[11], total)]
    js = (groups_js(spans, total) + shake("#g0", 0.5, 12, 5) + stick("#q0", mid(L, E, 0, 0.6), -5)
          + slam("#r1", mid(L, E, 1, 0.6))
          + slam("#q2", L[2]) + f"tl.set('#c2, #st2',{{opacity:0}},0);tl.to('#q2',{{opacity:0,duration:0.15}},{L[3]:.3f});"
          + pop("#c2", L[3] + 0.1) + counter("#n2", 2.9, 4.1, mid(L, E, 3, 0.3), 1.0, "o.v.toFixed(1)+'%'") + stick("#st2", mid(L, E, 3, 0.8), 4)
          + f"tl.set('#p30, #p31, #p32, #bp',{{opacity:0}},0);" + pop("#p30", L[5] + 0.1) + slam("#p31", mid(L, E, 5, 0.45)) + pop("#p32", mid(L, E, 5, 0.8))
          + stick("#bp", L[6] + 0.05, -8) + shake("#g3", L[6] + 0.3, 16, 7)
          + f"tl.fromTo('#b40, #b41',{{scaleY:0}},{{scaleY:1,duration:0.4,stagger:0.6,ease:'power2.out'}},{mid(L, E, 7, 0.35):.3f});"
          + f"tl.fromTo('#pie5',{{scale:0,transformOrigin:'150px 150px'}},{{scale:1,duration:0.35,ease:'back.out(1.6)'}},{L[8] + 0.2:.3f});" + slam("#r5", mid(L, E, 8, 0.4))
          + counter("#n60", 0, 30, mid(L, E, 9, 0.2), 0.8, "'+'+Math.round(o.v)+'%'") + counter("#n61", 0, 22, mid(L, E, 9, 0.5), 0.8, "'+'+Math.round(o.v)+'%'")
          + stick("#st6", mid(L, E, 9, 0.8), -4)
          + f"tl.set('#k70, #k71',{{opacity:0}},0);" + pop("#k70", L[10] + 0.1) + slam("#k71", mid(L, E, 10, 0.5)))
    fx = [(0.05, "impact-bass-1"), (mid(L, E, 0, 0.6), "pop"), (mid(L, E, 1, 0.6), "impact-bass-1"), (L[2], "pop"),
          (mid(L, E, 3, 0.3), "whoosh-short"), (mid(L, E, 5, 0.45), "ping"), (L[6] + 0.05, "impact-bass-1"),
          (mid(L, E, 7, 0.35), "click"), (mid(L, E, 8, 0.4), "pop"), (mid(L, E, 9, 0.5), "whoosh-short"),
          (mid(L, E, 10, 0.5), "ping"), (L[11], "sparkle")]
    return css, body, js, fx


S.SHORTS.update(w1=W1, w2=W2)
S.FN.update(w1=w1, w2=w2)

if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if a in ("w1", "w2")] or ["w1", "w2"]
    for sid in only:
        S.make_tts(sid) if "tts" in sys.argv[1:] else S.build(sid)
