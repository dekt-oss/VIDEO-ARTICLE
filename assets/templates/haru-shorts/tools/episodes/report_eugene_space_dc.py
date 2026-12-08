"""리포트 쇼츠 — 유진투자증권 우주 「엔비디아, 스페이스X와 우주 AI서버랙 공개」(정의훈, 2026.12.04), 하루지식하나 대화형.

하나 박사 ↔ 궁금이. 공상 과학형(운영자 지시 2026-12-05): '상상 계산'(리포트 숫자 × 100만 기)과 외부 보도·분석은
화면에 꼬리표(계산·외부)를 단다. 배경은 제미나이 '예상 이미지'(shorts/bg/r3, gen_bg.py) — 실제 사진 아님.
python report_eugene_space_dc.py tts   # 제미나이 TTS(하나 박사 Laomedeia · 궁금이 Puck)
python report_eugene_space_dc.py       # 하이퍼프레임 프로젝트 → shorts/r3/
"""
import os
import shutil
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
# 단위·모델명은 소리만 한글로(자막은 그대로). 긴 것부터 바꾼다(dict 순서).
S.TTS_FIX.update({"747-8": "칠사칠 다시 팔", "7만 km": "칠만 킬로미터", "150GW": "백오십 기가와트", "100GW": "백 기가와트",
                  "150kW": "백오십 킬로와트", "1GW": "일 기가와트", "600㎢": "육백 제곱킬로미터", "70m": "칠십 미터",
                  "2~3년": "이삼 년", "GPU": "지피유"})

SRC = "유진투자증권 우주 리포트(2026.12.04)"
TAG = ('<div class="abs" style="left:0;width:1080px;top:112px;text-align:center;z-index:6"><span style="display:inline-block;'
       f'background:{C["grn"]};color:#0E1A2B;font-size:34px;font-weight:900;padding:8px 22px;border-radius:14px">'
       '증권사 리포트 · 우주 AI 데이터센터</span></div>')
THUMB = ('<svg width="300" height="280" viewBox="0 0 100 94"><path d="M8 40 H26 V90 H8 Z" fill="#FFD23F"/>'
         '<path d="M30 42 L48 8 Q56 2 60 12 L56 36 H86 Q96 38 94 50 L86 84 Q84 90 76 90 H30 Z" fill="#FFD23F"/></svg>')

R3 = dict(
    title="우주AI데이터센터_서울만한",
    head=f'AI 데이터센터,<br><span style="color:{C["yel"]}">우주</span>로 간다',
    lead=0.35,  # 첫 대사 시작 — 그 전 0.3초는 표지(=섬네일)만 보인다
    lines=[
        ["H", "박사님, 하늘에 서울만 한 AI 데이터센터가 뜬다는 게 진짜예요?"],
        ["T", "계획대로만 되면요. 미국이 AI 위성 100만 기를 띄워도 된다고 승인했어요."],
        ["T", "딱 일주일 뒤, 엔비디아가 스페이스X랑 같이 만든 우주용 AI 서버, 카이버 갤럭시를 공개했고요."],
        ["H", "컴퓨터를 위성에 싣는다고요?"],
        ["T", "최신 GPU 72개를 묶은 랙을 통째로 실어요. 성능은 지상 그대로, 부피는 약 3분의 1이에요."],
        ["T", "위성 하나가 날개폭 70m예요. 보잉 747-8보다 넓어요."],
        ["H", "그게 100만 개면요?"],
        ["T", "상상 계산기 켭니다. 위성 날개를 한 줄로 이으면 7만 km, 지구를 한 바퀴 반 넘게 감아요."],
        ["T", "쓰는 전기는 150GW예요. 원전 1기를 1GW로 치면, 원전 150기 분량이에요."],
        ["H", "그 엄청난 전기를 어디서 끌어와요?"],
        ["T", "전부 태양광이에요. 위성마다 150kW짜리 태양광 날개를 펼쳐요. 다 합치면 패널이 600㎢, 서울 하나가 통째로 하늘에 떠 있는 셈이에요."],
        ["T", "우주엔 구름도 비도 없잖아요. 스페이스X는 같은 패널이 땅보다 5배 많은 전기를 만든다고 봐요."],
        ["T", "그래서 패널도 직접 만들어요. 머스크는 테슬라와 스페이스X가 각각 연 100GW짜리 태양광 공장을 짓겠다고까지 했어요."],
        ["H", "근데 우주에 올리는 게 땅에 짓는 것보다 싸요?"],
        ["T", "지금은 아니에요. 분석기관 우드맥켄지는 같은 1GW를 지으면 우주가 땅보다 약 3배 비싸다고 봐요. 대부분 로켓 발사비와 위성값이에요."],
        ["T", "그래도 올리는 이유는 전기예요. 땅에선 AI 돌릴 전기 구하기가 점점 어렵거든요. 머스크는 발사비가 내려가면 2~3년 안에 우주가 가장 싼 방법이 된다고 장담해요."],
        ["H", "우주에서 계산한 결과는 어떻게 받아요?"],
        ["T", "위성끼리 레이저를 쏴서 스타링크 위성망으로 넘기고, 스타링크가 땅의 기지국으로 내려보내요. 인터넷 위성이 택배 기사인 셈이죠."],
        ["T", "일정표는 2027년 4분기 첫 발사, 2035년 10만 기, 2038년 50만 기, 2040년 100만 기예요."],
        ["H", "하늘의 서울, 진짜 뜨는지 같이 지켜봐요!"],
        ["T", "매일 리포트 하나씩 쉽게 풀어 드릴게요. 좋아요랑 팔로우 꼭 눌러 주세요!"],
    ])

# 배경 '예상 이미지' — (그림, 시작 줄, 끝 줄). 끝 줄 None = 영상 끝까지.
BGS = [("swarm", 0, 2), ("rack", 2, 5), ("satellite", 5, 6), ("swarm", 6, 9), ("solar", 9, 12), ("factory", 12, 13),
       ("grid", 13, 16), ("laser", 16, 18), ("swarm", 18, None)]


def _cell_panel(x, y, w, h, cols, rows):
    cw, rh = w / cols, h / rows
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#0A1A3A" stroke="#8FB6FF" stroke-width="3"/>'
            + "".join(f'<rect x="{x + i * cw + 2:.1f}" y="{y + j * rh + 2:.1f}" width="{cw - 4:.1f}" height="{rh - 4:.1f}" fill="#2B5BD8"/>'
                      for i in range(cols) for j in range(rows)))


SEOUL = "M40 70 C 60 20, 140 10, 180 40 C 220 20, 270 50, 250 100 C 280 140, 230 190, 170 175 C 120 200, 50 180, 45 140 C 10 120, 20 90, 40 70 Z"
TOWER = ('<svg width="44" height="54" viewBox="0 -14 40 60"><path d="M4 46 Q 12 24 7 6 L 33 6 Q 28 24 36 46 Z" fill="#DDE5F0"/>'
         '<circle cx="14" cy="0" r="7" fill="#fff" opacity=".55"/><circle cx="24" cy="-6" r="9" fill="#fff" opacity=".45"/></svg>')


def r3(L, E, total):
    css = f"""
  #head {{ z-index:5; }} .g {{ z-index:3; }} .src {{ z-index:3; }}
  .bgl {{ position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover; opacity:0; z-index:1; }}
  #shade {{ position:absolute; inset:0; z-index:2; background:linear-gradient(180deg,rgba(8,12,22,.82) 0%,rgba(8,12,22,.45) 30%,rgba(8,12,22,.35) 50%,rgba(8,12,22,.8) 62%,rgba(8,12,22,.95) 100%); }}
  .lbl {{ position:absolute; left:0; width:1080px; text-align:center; font-size:40px; font-weight:800; color:{C['dim']}; }}
  .imag {{ position:absolute; left:190px; top:452px; width:700px; text-align:center; font-size:34px; font-weight:900; color:#0E1A2B; background:{C['yel']}; border-radius:14px; padding:6px 0; }}
  .ext {{ display:inline-block; font-size:28px; font-weight:900; color:#0E1A2B; background:{C['blu']}; border-radius:10px; padding:2px 12px; margin-right:10px; }}
  .box {{ position:absolute; border-radius:28px; display:flex; flex-direction:column; align-items:center; justify-content:center; font-weight:900; text-align:center; }}
  .hb {{ position:absolute; bottom:{1920 - 1000}px; width:200px; border-radius:20px 20px 0 0; transform-origin:50% 100%; }}
  .chip {{ position:absolute; left:190px; width:700px; height:118px; border-radius:30px; background:{C['card']}; display:flex; align-items:center; justify-content:center; font-size:52px; font-weight:900; }}
  .arr {{ position:absolute; left:0; width:1080px; text-align:center; font-size:44px; font-weight:900; color:{C['yel']}; }}
  .tw {{ position:absolute; }}
"""
    bgl = "".join(f'<img id="bg{i}" class="bgl" src="assets/bg/{n}.png" data-layout-allow-overlap>' for i, (n, a, b) in enumerate(BGS))
    towers = "".join(f'<div class="tw" style="left:{105 + (k % 15) * 60}px;top:{690 + (k // 15) * 62}px">{TOWER}</div>' for k in range(75))
    seoul = f"""<svg width="760" height="330" viewBox="0 0 540 240" style="position:absolute;left:160px;top:700px">
      <rect x="0" y="0" width="540" height="240" rx="24" fill="#0F1A2E" opacity=".92"/>
      <g transform="translate(30,20) scale(.7)"><path d="{SEOUL}" fill="{C['grn']}"/></g>
      <text x="125" y="200" text-anchor="middle" font-family="PretendardHF" font-weight="900" font-size="30" fill="#fff">서울 605㎢</text>
      <text x="268" y="115" text-anchor="middle" font-family="PretendardHF" font-weight="900" font-size="54" fill="{C['yel']}">≈</text>
      <g transform="translate(330,30)">{_cell_panel(0, 0, 170, 125, 5, 4)}</g>
      <text x="415" y="200" text-anchor="middle" font-family="PretendardHF" font-weight="900" font-size="30" fill="#fff">우주 패널 600㎢</text></svg>"""
    steps = [("2027 4Q", "첫 발사", 14, C["dim"]), ("2035", "10만 기", 40, C["blu"]), ("2038", "50만 기", 200, C["blu"]), ("2040", "100만 기", 400, C["yel"])]
    stair = "".join(f'<div id="s{i}" class="hb" style="left:{80 + i * 235}px;height:{h}px;background:{c}"></div>'
                    f'<div class="vlb abs h" style="left:{80 + i * 235}px;width:200px;text-align:center;top:{1000 - h - 70}px;font-size:46px;color:{c}">{v}</div>'
                    f'<div class="abs" style="left:{80 + i * 235}px;width:200px;text-align:center;top:1015px;font-size:36px;font-weight:800;color:{C["ink"]}">{y}</div>'
                    for i, (y, v, h, c) in enumerate(steps))
    body = TAG + f"""<div id="shade"></div>{bgl}
    <div id="g0" class="g"><div class="lbl" style="top:470px">미국이 승인한 AI 위성</div>
      <div id="q0" class="big h" style="top:540px;font-size:190px;color:{C['yel']}">?</div>
      <div id="n0" class="big h" style="top:540px;font-size:190px;color:{C['yel']}">0</div>
      <div class="big h" style="top:770px;font-size:70px">기</div>
      <div id="st0" class="sticker" style="left:300px;top:900px;background:{C['red']};color:{C['ink']}">2040년까지 배치</div>
      <div class="src" style="top:1080px">{SRC} p1</div></div>
    <div id="g1" class="g"><div class="lbl" style="top:500px">엔비디아 × 스페이스X 공동 설계</div>
      <div id="c1" class="box" style="left:110px;top:580px;width:860px;height:300px;background:rgba(15,26,46,.88);border:6px solid {C['yel']}">
        <div style="font-size:110px;color:{C['yel']}">카이버 갤럭시</div><div style="font-size:48px;color:{C['ink']};margin-top:6px">Kyber Galaxy · 우주용 AI 서버랙</div></div>
      <div id="st1" class="sticker" style="left:250px;top:930px;background:{C['blu']};color:{C['bg']}">위성 승인 1주일 만에 공개</div>
      <div class="src" style="top:1080px">{SRC} p1 · 배경은 예상 이미지</div></div>
    <div id="g2" class="g">
      <div id="b20" class="box" style="left:80px;top:520px;width:480px;height:480px;background:rgba(29,51,80,.9);border:4px dashed {C['dim']};font-size:52px;color:{C['dim']}">지상 서버랙</div>
      <div class="arr" style="top:720px;left:570px;width:120px">→</div>
      <div id="b21" class="box" style="left:700px;top:680px;width:300px;height:320px;background:{C['yel']};color:#0E1A2B;font-size:46px">우주용<br><span style="font-size:72px">GPU 72개</span></div>
      <div id="st2" class="sticker" style="left:300px;top:1030px;background:{C['grn']};color:{C['bg']}">성능 그대로 · 부피 약 1/3</div>
      <div class="src" style="top:1130px">{SRC} p1</div></div>
    <div id="g3" class="g"><div class="lbl" style="top:480px">위성 하나 날개폭</div>
      <div id="n3" class="big h" style="top:550px;font-size:230px;color:{C['yel']}">0m</div>
      <div id="st3" class="sticker" style="left:230px;top:880px;background:{C['ink']}">보잉 747-8보다 넓음</div>
      <div class="src" style="top:1080px">{SRC} p2 · 배경은 예상 이미지</div></div>
    <div id="g4" class="g"><div class="imag">🚀 상상 계산 · 100만 기 전부 올라가면</div>
      <div class="lbl" style="top:540px">날개를 한 줄로 이으면</div>
      <div id="n4" class="big h" style="top:600px;font-size:170px;color:{C['yel']}">0 km</div>
      <div id="st4" class="sticker" style="left:150px;top:860px;background:{C['blu']};color:{C['bg']};font-size:58px">지구를 한 바퀴 반 넘게</div>
      <div class="src" style="top:1060px">계산 · 날개폭 70m(p2) × 100만 기 · 지구 둘레 약 4만 km</div></div>
    <div id="g5" class="g"><div class="imag">🚀 상상 계산 · 100만 기 전부 올라가면</div>
      <div id="n5" class="big h" style="top:520px;font-size:150px;color:{C['yel']}">0GW</div>{towers}
      <div id="st5" class="sticker" style="left:280px;top:1010px;background:{C['red']};color:{C['ink']}">원전 150기 분량</div>
      <div class="src" style="top:1110px">계산 · 150kW(p2) × 100만 기 · 원전 1기 = 1GW 가정 · 아이콘 1개 = 2기</div></div>
    <div id="g6" class="g"><div id="r6" class="big h" style="top:500px;font-size:96px;color:{C['yel']}">전기는 전부 태양광</div>
      <div class="lbl" style="top:630px">위성마다 150kW 태양광 날개</div>
      <div id="c6">{seoul}</div>
      <div class="src" style="top:1060px">계산 · 150kW ÷ 250W/㎡(p2) × 100만 기 · 서울 면적 약 605㎢</div></div>
    <div id="g7" class="g"><div class="lbl" style="top:470px">같은 태양광 패널, 만드는 전기</div>
      <div id="h70" class="hb" style="left:220px;height:80px;background:{C['dim']}"></div>
      <div id="h71" class="hb" style="left:660px;height:400px;background:{C['yel']}"></div>
      <div class="abs h" style="left:220px;width:200px;text-align:center;top:840px;font-size:60px;color:{C['dim']}">1</div>
      <div id="v71" class="abs h" style="left:660px;width:200px;text-align:center;top:520px;font-size:80px;color:{C['yel']}">5배</div>
      <div class="abs" style="left:220px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">땅</div>
      <div class="abs" style="left:660px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">우주</div>
      <div class="src" style="top:1090px"><span class="ext">외부</span>스페이스X 상장 서류 보도 · 구름·비가 없어서</div></div>
    <div id="g8" class="g"><div class="lbl" style="top:470px">태양광 패널을 직접 만든다</div>
      {''.join(f'<div id="k8{i}" class="chip" style="left:{70 + i * 240}px;width:220px;top:560px;font-size:46px">{n}</div>' for i, n in enumerate(("잉곳", "웨이퍼", "셀", "패널")))}
      <div id="r8" class="box" style="left:90px;top:740px;width:900px;height:250px;background:rgba(15,26,46,.9);border:6px solid {C['yel']}">
        <div style="font-size:44px;color:{C['dim']}">머스크 계획 · 연간 태양광 공장</div>
        <div style="font-size:84px;color:{C['yel']};margin-top:8px;word-break:keep-all">테슬라 100GW + 스페이스X 100GW</div></div>
      <div class="src" style="top:1060px">자체 생산 = 리포트 p2 · <span class="ext">외부</span>2026.02 보도</div></div>
    <div id="g9" class="g"><div class="lbl" style="top:470px">AI 데이터센터 1GW 짓는 비용</div>
      <div id="h90" class="hb" style="left:220px;height:133px;background:{C['grn']}"></div>
      <div id="h91" class="hb" style="left:660px;height:400px;background:{C['red']}"></div>
      <div class="abs h" style="left:220px;width:200px;text-align:center;top:790px;font-size:60px;color:{C['grn']}">1</div>
      <div id="v91" class="abs h" style="left:620px;width:280px;text-align:center;top:520px;font-size:80px;color:{C['red']}">약 3배</div>
      <div class="abs" style="left:220px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">땅</div>
      <div class="abs" style="left:660px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">우주</div>
      <div id="st9" class="sticker" style="left:470px;top:860px;background:{C['ink']};font-size:38px;transform:rotate(4deg)">발사비 + 위성값</div>
      <div class="src" style="top:1090px"><span class="ext">외부</span>우드맥켄지 추정(2026.06) · 분석마다 1.2~4배</div></div>
    <div id="g10" class="g"><div id="r100" class="box" style="left:90px;top:500px;width:900px;height:200px;background:rgba(29,51,80,.92);font-size:62px">땅: AI 돌릴 <span style="color:{C['red']}">&nbsp;전기가 모자람</span></div>
      <div id="r101" class="box" style="left:90px;top:730px;width:900px;height:220px;background:rgba(15,26,46,.92);border:6px solid {C['yel']};font-size:54px">머스크: 2~3년 안에<br><span style="color:{C['yel']};font-size:68px">우주가 가장 싼 방법</span></div>
      <div id="st10" class="sticker" style="left:330px;top:975px;background:{C['grn']};color:{C['bg']};font-size:44px">관건 = 발사비 ↓</div>
      <div class="src" style="top:1090px"><span class="ext">외부</span>머스크 발언 보도 · 장담일 뿐 확정 아님</div></div>
    <div id="g11" class="g">
      {''.join(f'<div id="k11{i}" class="chip" style="top:{470 + i * 150}px;{"background:" + C["yel"] + ";color:#0E1A2B" if i == 3 else ""}">{n}</div>' for i, n in enumerate(("AI 위성", "레이저로 쏴서", "스타링크 위성망", "땅의 기지국")))}
      {''.join(f'<div class="arr" style="top:{565 + i * 150}px">↓</div>' for i in range(3))}
      <div class="src" style="top:1090px">레이저 링크 = 리포트 p2 · 기지국 단계 = 스타링크 일반 구조</div></div>
    <div id="g12" class="g"><div class="lbl" style="top:450px">배치 일정표 (승인 조건)</div>{stair}
      <div class="src" style="top:1090px">{SRC} p1</div></div>
    <div id="g13" class="g"><div class="big h" style="top:470px;font-size:60px">매일 리포트 하나, 쉽게</div>
      <div id="th13" class="abs" style="left:150px;top:600px">{THUMB}</div>
      <div id="lk13" class="abs h" style="left:150px;top:900px;width:340px;text-align:center;font-size:56px;color:{C['yel']}">좋아요</div>
      <div id="fw13" class="abs h" style="left:560px;top:700px;width:380px;height:150px;border-radius:75px;background:{C['red']};display:flex;align-items:center;justify-content:center;font-size:62px">+ 팔로우</div>
      <div id="nm13" class="abs h" style="left:560px;top:900px;width:380px;text-align:center;font-size:48px">하루지식하나</div>
      <div class="src keep" style="top:1060px">※ 리포트를 쉽게 푼 것 · 투자 권유 아님</div></div>"""
    spans = [("g0", L[0], L[2]), ("g1", L[2], L[4]), ("g2", L[4], L[5]), ("g3", L[5], L[6]), ("g4", L[6], L[8]), ("g5", L[8], L[9]),
             ("g6", L[9], L[11]), ("g7", L[11], L[12]), ("g8", L[12], L[13]), ("g9", L[13], L[15]), ("g10", L[15], L[16]),
             ("g11", L[16], L[18]), ("g12", L[18], L[19]), ("g13", L[19], total)]
    bjs = ""
    for i, (n, a, b) in enumerate(BGS):
        t0 = 0.0 if a == 0 else L[a]
        t1 = total if b is None else L[b]
        bjs += (f"tl.fromTo('#bg{i}',{{opacity:0}},{{opacity:1,duration:0.4}},{t0:.3f});"
                f"tl.fromTo('#bg{i}',{{scale:1.04}},{{scale:1.12,duration:{t1 - t0:.3f},ease:'none'}},{t0:.3f});")
        if b is not None:
            bjs += f"tl.to('#bg{i}',{{opacity:0,duration:0.3}},{t1 - 0.3:.3f});"
    js = (bjs + groups_js(spans, total)
          + f"tl.set('#n0',{{opacity:0}},0);tl.set('#n0',{{opacity:1}},{mid(L, E, 1, 0.3):.3f});tl.set('#q0',{{opacity:0}},{mid(L, E, 1, 0.3):.3f});"   # 세기 전엔 '?' — fromTo 가 0 을 먼저 그려서 따로 둔다
          + counter("#n0", 0, 1000000, mid(L, E, 1, 0.3), 1.2, "Math.round(o.v).toLocaleString('ko-KR')")
          + f"tl.set('#st0',{{opacity:0}},0);" + stick("#st0", mid(L, E, 1, 0.8), -4)
          + f"tl.set('#c1, #st1',{{opacity:0}},0);" + slam("#c1", mid(L, E, 2, 0.6)) + stick("#st1", L[3] + 0.1, -3)
          + f"tl.set('#b20, #b21, #st2',{{opacity:0}},0);" + pop("#b20", L[4] + 0.1)
          + slam("#b21", mid(L, E, 4, 0.45)) + stick("#st2", mid(L, E, 4, 0.55), -3)
          + counter("#n3", 0, 70, L[5] + 0.2, 0.9, "Math.round(o.v)+'m'")
          + f"tl.set('#st3',{{opacity:0}},0);" + stick("#st3", mid(L, E, 5, 0.6), 4)
          + counter("#n4", 0, 70000, mid(L, E, 7, 0.35), 1.2, "Math.round(o.v).toLocaleString('ko-KR')+' km'")
          + f"tl.set('#st4',{{opacity:0}},0);" + stick("#st4", mid(L, E, 7, 0.75), -3) + shake("#g4", mid(L, E, 7, 0.78), 10, 4)
          + counter("#n5", 0, 150, L[8] + 0.2, 1.0, "Math.round(o.v)+'GW'")
          + f"tl.fromTo('#g5 .tw',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.15,stagger:0.02}},{mid(L, E, 8, 0.4):.3f});"
          + f"tl.set('#st5',{{opacity:0}},0);" + stick("#st5", mid(L, E, 8, 0.7), -4)
          + f"tl.set('#r6, #c6',{{opacity:0}},0);" + slam("#r6", L[10] + 0.1) + pop("#c6", mid(L, E, 10, 0.55), 0.35, 50)
          + f"tl.set('#h70, #h71, #v71',{{opacity:0}},0);tl.set('#h70, #h71',{{opacity:1}},{L[11]:.3f});"
          + f"tl.fromTo('#h70',{{scaleY:0}},{{scaleY:1,duration:0.4}},{L[11] + 0.2:.3f});"
          + f"tl.fromTo('#h71',{{scaleY:0}},{{scaleY:1,duration:0.8,ease:'power2.out'}},{mid(L, E, 11, 0.55):.3f});"
          + slam("#v71", mid(L, E, 11, 0.55) + 0.8)
          + "".join(pop(f"#k8{i}", L[12] + 0.15 + i * 0.18, 0.25, 30) for i in range(4))
          + f"tl.set('#r8',{{opacity:0}},0);" + slam("#r8", mid(L, E, 12, 0.5)) + shake("#r8", mid(L, E, 12, 0.6), 10, 4)
          + f"tl.set('#h90, #h91, #v91, #st9',{{opacity:0}},0);tl.set('#h90, #h91',{{opacity:1}},{L[14]:.3f});"
          + f"tl.fromTo('#h90',{{scaleY:0}},{{scaleY:1,duration:0.4}},{L[14] + 0.2:.3f});"
          + f"tl.fromTo('#h91',{{scaleY:0}},{{scaleY:1,duration:0.8,ease:'power2.out'}},{mid(L, E, 14, 0.4):.3f});"
          + slam("#v91", mid(L, E, 14, 0.4) + 0.8) + stick("#st9", mid(L, E, 14, 0.75), 4)
          + f"tl.set('#r100, #r101, #st10',{{opacity:0}},0);" + pop("#r100", L[15] + 0.2) + slam("#r101", mid(L, E, 15, 0.5))
          + stick("#st10", mid(L, E, 15, 0.8), -3)
          + "".join(pop(f"#k11{i}", mid(L, E, 17, f), 0.28, 40) for i, f in enumerate((0.05, 0.25, 0.45, 0.65)))
          + "".join(f"tl.fromTo('#s{i}',{{scaleY:0}},{{scaleY:1,duration:0.45,ease:'back.out(1.4)'}},{mid(L, E, 18, f):.3f});"
                    for i, f in enumerate((0.1, 0.35, 0.55, 0.78)))
          + f"tl.set('#th13, #lk13, #fw13, #nm13',{{opacity:0}},0);" + slam("#th13", mid(L, E, 20, 0.3)) + pop("#lk13", mid(L, E, 20, 0.35))
          + slam("#fw13", mid(L, E, 20, 0.45)) + pop("#nm13", mid(L, E, 20, 0.5)) + shake("#th13", mid(L, E, 20, 0.45), 8, 4))
    fx = [(0.05, "impact-bass-1"), (mid(L, E, 1, 0.3), "whoosh-short"), (mid(L, E, 1, 0.3) + 1.2, "ping"), (mid(L, E, 1, 0.8), "pop"),
          (mid(L, E, 2, 0.6), "impact-bass-1"), (mid(L, E, 4, 0.45), "pop"), (L[5] + 1.1, "ping"),
          (L[6] + 0.05, "notification"), (mid(L, E, 7, 0.35) + 1.2, "impact-bass-1"), (mid(L, E, 8, 0.4), "whoosh-short"),
          (mid(L, E, 8, 0.85), "error"), (L[10] + 0.1, "impact-bass-1"), (mid(L, E, 11, 0.55) + 0.8, "ping"),
          (mid(L, E, 12, 0.5), "impact-bass-1"), (mid(L, E, 14, 0.4) + 0.8, "error"), (mid(L, E, 15, 0.5), "pop"),
          (mid(L, E, 17, 0.05), "whoosh-short"), (mid(L, E, 17, 0.65), "ping"), (mid(L, E, 18, 0.78), "sparkle"),
          (mid(L, E, 20, 0.3), "pop"), (mid(L, E, 20, 0.65), "sparkle")]
    return css + COVER_CSS, COVER + body, COVER_JS + js, fx


# ---------- 표지(첫 화면 = 섬네일) — docs/scripts/r3_thumb_A.png 를 그대로 깐다. 섬네일 PNG = 렌더 첫 프레임 ----------
COVER_UNTIL = 0.3
COVER_CSS = "\n  .g .src { display:none; } .g .src.keep { display:block; }\n  #hbar { position:absolute; left:40px; top:92px; width:1000px; height:322px; border-radius:32px; background:rgba(6,10,20,.8); border-bottom:6px solid #FFD23F; box-shadow:0 12px 30px rgba(0,0,0,.45); z-index:4; }\n  #cv { position:absolute; inset:0; z-index:50; background:#05070F; } #cv img { position:absolute; inset:0; width:1080px; height:1920px; }\n"
COVER = '<div id="cv" data-layout-allow-overlap><img src="assets/cover.png"></div><div id="hbar" data-layout-allow-overlap></div>'
COVER_JS = f"tl.to('#cv',{{opacity:0,duration:0.1}},{COVER_UNTIL - 0.1:.2f});tl.set('#cv',{{visibility:'hidden',display:'none'}},{COVER_UNTIL:.2f});"

S.SHORTS.update(r3=R3)
S.FN.update(r3=r3)


def load_env():
    if os.environ.get("GEMINI_API_KEY"):
        return
    for env in (S.REPO / ".env", S.REPO.parents[2] / ".env"):
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    os.environ["GEMINI_API_KEY"] = line.split("=", 1)[1].split("#")[0].strip()
                    return



def patch_cast_and_captions(root):
    """자막 낱말 단위 줄바꿈 + 상대역 주린이(분홍) → 궁금이(파랑), 표지가 빠진 뒤 등장."""
    cap = root / "compositions/captions.html"
    cap.write_text(cap.read_text(encoding="utf-8").replace(".tx {", ".tx { word-break:keep-all; text-wrap:balance;", 1).replace("font-size:58px; font-weight:800", "font-size:54px; font-weight:800", 1).replace(".cg { position:absolute; left:60px; right:60px;", ".cg { position:absolute; left:30px; right:30px;", 1), encoding="utf-8")
    cast = root / "compositions/cast.html"
    t = cast.read_text(encoding="utf-8")
    for a, b in ((f"background:{C['pink']}; }}", f"background:{C['blu']}; }}"), (f"color:{C['pink']}; }}", f"color:{C['blu']}; }}"),
                 (">주린이<", ">궁금이<")):
        assert a in t, a
        t = t.replace(a, b)
    t = t.replace("window.__timelines[\"cast\"] = tl;", f"tl.fromTo('#ca-f, #ca-n, #cb-f, #cb-n',{{opacity:0}},{{opacity:1,duration:0.2}},{COVER_UNTIL:.2f});window.__timelines[\"cast\"] = tl;", 1)
    assert f"{COVER_UNTIL:.2f});window" in t
    cast.write_text(t, encoding="utf-8")

def speed_up(root, base, per_line=None):
    """assets/audio 의 i.mp3 를 base 배(줄별 per_line 우선) 빠르게 — API 를 다시 부르지 않는다.
    매번 audio_orig(처음 한 번 떠 둔 원본)에서 다시 만들어 여러 번 돌려도 겹쳐 빨라지지 않는다."""
    import json
    a, o = root / "assets/audio", root / "assets/audio_orig"
    if not o.exists():
        shutil.copytree(a, o)
    meta = {}
    for f in sorted(o.glob("*.mp3"), key=lambda p: int(p.stem)):
        k = (per_line or {}).get(int(f.stem), base)
        S._ff("-i", str(f), "-af", f"atempo={k}", "-b:a", "96k", str(a / f.name))
        meta[f.stem] = round(S.dur(a / f.name), 3)
    (a / "durations.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "tts" in sys.argv[1:]:
        load_env()
        S.make_tts("r3")
    else:
        root = HERE / "shorts" / "r3"
        bg_src = HERE / "shorts" / "bg" / "r3"
        missing = [n for n, _, _ in BGS if not (bg_src / f"{n}.png").exists()]
        assert not missing, f"배경 그림 없음: {missing} — gen_bg.py r3 먼저"
        shutil.copytree(bg_src, root / "assets" / "bg", dirs_exist_ok=True)
        shutil.copy(S.REPO / "docs" / "scripts" / "r3_thumb_A.png", root / "assets" / "cover.png")
        speed_up(root, 1.1)   # 운영자 2026-12-05: 10% 더 빠르게
        S.build("r3")
        patch_cast_and_captions(root)
