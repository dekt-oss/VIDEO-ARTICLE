"""리포트 쇼츠 — 하나증권 운송 「VLCC 피격과 운임 상승의 상관관계」(안도현, 2026.12.03), 하루지식하나 대화형.

하나 박사 ↔ 궁금이. 운영자 확정 대본(2026-12-05): 운임 상승은 배수(4.5배) 하나로 통일, 퍼센트 안 씀.
정유·화학 부담·기름값·조선 기회는 리포트 밖 해설 — 화면에 `해설` 꼬리표, 기름값엔 숫자 없음.
배경은 제미나이 '예상 이미지'(shorts/bg/r4, gen_bg.py) — 실제 사진 아님.
python report_hana_vlcc.py tts   # 제미나이 TTS(하나 박사 Laomedeia · 궁금이 Puck)
python report_hana_vlcc.py       # 하이퍼프레임 프로젝트 → shorts/r4/
"""
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_shorts as S  # noqa: E402
from build_shorts import mid, groups_js  # noqa: E402
from build_v2 import pop, slam, stick, shake, counter, C  # noqa: E402
import report_eugene_space_dc as R3E  # noqa: E402  표지·궁금이 설정·환경 로더를 같이 쓴다

S.TTS_FIX.update({"DHT": "디에이치티", "HMM": "에이치엠엠"})

SRC = "하나증권 운송 리포트(2026.12.03)"
TAG = ('<div class="abs" style="left:0;width:1080px;top:112px;text-align:center;z-index:6"><span style="display:inline-block;'
       f'background:{C["grn"]};color:#0E1A2B;font-size:34px;font-weight:900;padding:8px 22px;border-radius:14px">'
       '증권사 리포트 · 유조선 운임</span></div>')

R4 = dict(
    title="유조선운임_3개월만에4.5배",
    head=f'유조선 운임,<br><span style="color:{C["yel"]}">4.5배</span> 뛰었다',
    lead=R3E.R3["lead"],
    lines=[
        ["H", "박사님, 유조선 운임이 석 달 만에 4.5배가 됐대요!"],
        ["T", "초대형 유조선 하루 운임이 3분기 125,900달러에서 4분기 562,600달러. 석 달 만에 4.5배예요. 1년 전과 비교하면 7.6배고요."],
        ["H", "다른 배들도 다 올랐어요?"],
        ["T", "올랐는데 초대형만큼은 아니에요."],   # 운영자 2026-12-05: 금액 낭독 뺌(음성은 원본 첫 문장만 잘라 씀 — audio_orig/3.mp3)
        ["H", "왜 초대형만 이렇게 뛰어요?"],
        ["T", "호르무즈 해협에서 유조선이 계속 공격받고 있어서요. 10월에 28건, 11월에 20건. 전쟁 뒤 공격받은 초대형 유조선만 29척이에요."],
        ["H", "29척이 그렇게 큰가요?"],
        ["T", "판이 작아서요. 전 세계 초대형 유조선이 1,000척인데, 제대로 쓸 수 있는 건 600척, 당장 빌릴 수 있는 배는 300척 안팎이에요. 거기서 29척이 빠지는 거예요."],
        ["T", "게다가 해협 안에서만 오가는 셔틀 유조선이 50척에서 70척으로 늘었어요. 다른 바다에서 빌릴 배가 더 줄었죠."],
        ["H", "그럼 누가 돈 벌어요?"],
        ["T", "운영비는 거의 그대로라 오른 운임이 고스란히 이익이 돼요. 리포트는 세계 최대 초대형 유조선 스팟 선사 프론트라인, 배당을 많이 주는 DHT 홀딩스를 꼽았어요."],
        ["T", "국내에선 HMM이 일부 수혜예요. 바로 빌려주는 초대형 유조선을 3척쯤 가진 것으로 추정돼요."],
        ["H", "우리나라엔 영향 없어요?"],
        ["T", "있어요. 우리는 원유를 거의 다 배로 사 오잖아요. 실어 오는 값이 오르면 원유를 사다 쓰는 정유·화학 회사엔 비용 부담, 리스크예요."],
        ["H", "그럼 기름값도 올라요?"],
        ["T", "오를 압력이 생겨요. 원유값이 그대로여도 실어 오는 값이 붙으니까요. 호르무즈가 불안하면 원유값 자체도 들썩이고요."],
        ["T", "반대로 조선엔 기회가 될 수 있어요. 전 세계 초대형 유조선 22%가 20년 넘은 배거나 제재받는 배예요. 쓸 배가 모자라면 새 배 주문이 늘 수 있죠."],
        ["T", "다만 전제가 있어요. 공격이 계속되는 동안이에요. 잠잠해지면 운임은 오를 때만큼 빨리 내려올 수 있어요."],
        ["H", "운임 석 달 만에 4.5배! 선사는 웃고, 조선은 기회, 정유·화학은 부담. 호르무즈 뉴스 볼 때 기억하세요!"],
        ["T", "매일 리포트 하나씩 쉽게 풀어 드릴게요. 좋아요랑 팔로우 꼭 눌러 주세요!"],
    ])

# 배경 '예상 이미지' — (그림, 시작 줄, 끝 줄). 끝 줄 None = 영상 끝까지.
BGS = [("hormuz", 0, 2), ("tankers", 2, 4), ("hormuz", 4, 7), ("tankers", 7, 12), ("refinery", 12, 14), ("gas", 14, 16),
       ("shipyard", 16, 17), ("hormuz", 17, None)]
LAYERS_DIR = HERE / "shorts" / "bg" / "r4" / "layers"   # <name>/{plate,object,smoke}.png — layers.py 가 만든다(없으면 평면 그림)
# 층 장면의 코드 효과 자리(1080x1920 화면 좌표) — 시범 D안(scratchpad layer_trial/gen.py page_d)에서 옮김
SCENE_FX = {"hormuz": {"fire": (542, 971), "horizon": 931}}
FX_BAR = 400 / 562600   # 막대 높이 = 하루 운임 × 이 값(최대 400px)


def _pair(x, name, q3, q4, mult, hot):
    h3, h4 = round(q3 * FX_BAR), round(q4 * FX_BAR)
    col = C["red"] if hot else C["blu"]
    return (f'<div class="hb p1" style="left:{x}px;width:110px;height:{h3}px;background:{C["dim"]}"></div>'
            f'<div class="hb p2" style="left:{x + 120}px;width:110px;height:{h4}px;background:{col}"></div>'
            f'<div class="abs h pm" style="left:{x - 20}px;width:270px;text-align:center;top:{1000 - h4 - 80}px;font-size:60px;color:{C["yel"] if hot else C["ink"]}">×{mult}</div>'
            f'<div class="abs" style="left:{x - 20}px;width:270px;text-align:center;top:1015px;font-size:40px;font-weight:800">{name}</div>')


def _layered(layers_dir, name):
    return layers_dir is not None and (Path(layers_dir) / name / "plate.png").exists()


def bg_markup(layers_dir=None):
    """배경 마크업. 층 폴더가 없으면 평면 그림 img(기존과 동일), 있으면 래퍼 div + plate/object(/smoke) img."""
    out = ""
    for i, (n, a, b) in enumerate(BGS):
        if not _layered(layers_dir, n):
            out += f'<img id="bg{i}" class="bgl" src="assets/bg/{n}.png" data-layout-allow-overlap>'
            continue
        has_smoke = (Path(layers_dir) / n / "smoke.png").exists()
        src = f"assets/bg/layers/{n}"
        fx = SCENE_FX.get(n)
        imgs = f'<img id="bg{i}p" src="{src}/plate.png" data-layout-allow-overlap>'
        if fx:
            imgs += "".join(f'<div class="lshine" id="bg{i}h{j}" style="top:{fx["horizon"] + 300 + j * 170}px;opacity:0"></div>' for j in range(3))
        if has_smoke:
            if fx:
                imgs += f'<img id="bg{i}t" class="lsmoke2" src="{src}/smoke.png" data-layout-allow-overlap>'
            imgs += f'<img id="bg{i}s" src="{src}/smoke.png" data-layout-allow-overlap>'
        glow = (f'<div id="bg{i}g" class="lglow" style="left:{fx["fire"][0] - 220}px;top:{fx["fire"][1] - 220}px"></div>' if fx else "")
        imgs += (f'<div id="bg{i}o" class="lbox"><img id="bg{i}oi" src="{src}/object.png" data-layout-allow-overlap>{glow}</div>')
        if fx:
            imgs += "".join(f'<div class="lem" id="bg{i}e{j}" style="left:{fx["fire"][0]}px;top:{fx["fire"][1]}px;opacity:0"></div>' for j in range(24))
            imgs += f'<div id="bg{i}r" class="lgrade"></div>'
        out += f'<div id="bg{i}" class="bgl" style="overflow:hidden">{imgs}</div>'
    return out


# 층별 움직임(전부 scale>=1.06 이라 이동해도 가장자리가 안 비친다): 배경판 느리게, 물체 패럴랙스, 연기 크게·위로
LAYER_MOVES = {"p": ((1.06, 1.12), (0, 0), (0, 0)), "o": ((1.08, 1.18), (0, -14), (0, -10)), "s": ((1.10, 1.28), (0, -8), (0, -15))}   # 연기는 밑동에서 커지기만 — 통째로 올리면 배에서 떨어져 보인다


def scene_fx_js(i, t0, t1, has_smoke):
    """시범 D안의 코드 효과: 배 흔들림·불빛 깜빡임·불씨·바다 반짝임·붉은 색감·흐린 두 번째 연기. 장면 구간 [t0,t1) 안에서만."""
    rnd = random.Random(7 + i)
    dur = t1 - t0
    js = "".join(f"tl.to('#bg{i}oi',{{y:{-5 if j % 2 else 5},rotation:{-0.4 if j % 2 else 0.4},duration:1,ease:'sine.inOut'}},{t0 + j:.3f});"
                 for j in range(int(dur)))
    if has_smoke:
        js += f"tl.fromTo('#bg{i}t',{{scale:1.05,y:0,x:0}},{{scale:1.3,y:-30,x:40,duration:{dur:.3f},ease:'none'}},{t0:.3f});"
    t = 0.0
    while t < dur - 0.1:
        g = round(rnd.uniform(0.08, 0.22), 2)
        js += f"tl.to('#bg{i}g',{{opacity:{rnd.uniform(0.3, 0.6):.2f},scale:{rnd.uniform(0.9, 1.12):.2f},duration:{g},ease:'none'}},{t0 + t:.2f});"
        t += g
    for j in range(24):
        st, life = t0 + rnd.uniform(0, max(0.1, dur - 1.5)), rnd.uniform(1.4, 2.6)
        js += (f"tl.fromTo('#bg{i}e{j}',{{opacity:0,y:0,x:0}},{{opacity:.9,y:-{rnd.randint(40, 90)},duration:0.25}},{st:.2f});"
               f"tl.to('#bg{i}e{j}',{{opacity:0,y:-{rnd.randint(220, 420)},x:{rnd.randint(-60, 120)},duration:{life:.2f},ease:'power1.out'}},{st + 0.25:.2f});")
    k = 0
    while k * 3.2 < dur:
        js += f"tl.fromTo('#bg{i}h{k % 3}',{{x:-1080,opacity:0}},{{x:1080,opacity:1,duration:4,ease:'none'}},{t0 + k * 3.2:.2f});"
        k += 1
    js += f"tl.fromTo('#bg{i}r',{{opacity:.7}},{{opacity:1,duration:2.5,yoyo:true,repeat:{max(1, int(dur / 2.5))},ease:'sine.inOut'}},{t0:.3f});"
    return js


def bg_js(L, total, layers_dir=None):
    js = ""
    for i, (n, a, b) in enumerate(BGS):
        t0 = 0.0 if a == 0 else L[a]
        t1 = total if b is None else L[b]
        d = f"{t1 - t0:.3f}"
        js += f"tl.fromTo('#bg{i}',{{opacity:0}},{{opacity:1,duration:0.4}},{t0:.3f});"
        if _layered(layers_dir, n):
            for k, ((s0, s1), (x0, x1), (y0, y1)) in LAYER_MOVES.items():
                if k == "s" and not (Path(layers_dir) / n / "smoke.png").exists():
                    continue
                js += (f"tl.fromTo('#bg{i}{k}',{{scale:{s0},x:{x0},y:{y0}}},"
                       f"{{scale:{s1},x:{x1},y:{y1},duration:{d},ease:'none'}},{t0:.3f});")
            if n in SCENE_FX:
                js += scene_fx_js(i, t0, t1, (Path(layers_dir) / n / "smoke.png").exists())
        else:
            js += f"tl.fromTo('#bg{i}',{{scale:1.04}},{{scale:1.12,duration:{d},ease:'none'}},{t0:.3f});"
        if b is not None:
            js += f"tl.to('#bg{i}',{{opacity:0,duration:0.3}},{t1 - 0.3:.3f});"
    return js


def r4(L, E, total, layers_dir=LAYERS_DIR):
    css = f"""
  #head {{ z-index:5; }} .g {{ z-index:3; }} .src {{ z-index:3; }}
  .bgl {{ position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover; opacity:0; z-index:1; }}
  #shade {{ position:absolute; inset:0; z-index:2; background:linear-gradient(180deg,rgba(8,12,22,.82) 0%,rgba(8,12,22,.45) 30%,rgba(8,12,22,.35) 50%,rgba(8,12,22,.8) 62%,rgba(8,12,22,.95) 100%); }}
  .lbl {{ position:absolute; left:0; width:1080px; text-align:center; font-size:40px; font-weight:800; color:{C['dim']}; }}
  .ext {{ display:inline-block; font-size:28px; font-weight:900; color:#0E1A2B; background:{C['blu']}; border-radius:10px; padding:2px 12px; margin-right:10px; }}
  .box {{ position:absolute; border-radius:28px; display:flex; flex-direction:column; align-items:center; justify-content:center; font-weight:900; text-align:center; }}
  .hb {{ position:absolute; bottom:{1920 - 1000}px; width:200px; border-radius:20px 20px 0 0; transform-origin:50% 100%; }}
  .chip {{ position:absolute; left:190px; width:700px; height:118px; border-radius:30px; background:{C['card']}; display:flex; align-items:center; justify-content:center; font-size:52px; font-weight:900; }}
  .arr {{ position:absolute; left:0; width:1080px; text-align:center; font-size:44px; font-weight:900; color:{C['yel']}; }}
  .co {{ position:absolute; left:110px; width:860px; height:150px; border-radius:28px; background:rgba(15,26,46,.92); border:4px solid {C['grn']}; }}
  .co b {{ position:absolute; left:40px; top:22px; font-size:56px; font-weight:900; }}
  .co i {{ position:absolute; left:40px; top:94px; font-style:normal; font-size:34px; font-weight:700; color:{C['dim']}; }}
"""
    bgl = bg_markup(layers_dir)
    if any(_layered(layers_dir, n) for n, _, _ in BGS):
        css += ("  .bgl img, .lbox { position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover; }\n"
                "  .lsmoke2 { opacity:.35; filter:blur(10px); }\n"
                "  .lglow { position:absolute; width:440px; height:440px; border-radius:50%; opacity:.5; mix-blend-mode:screen;"
                " background:radial-gradient(circle,rgba(255,170,60,.85) 0%,rgba(255,90,20,.35) 40%,transparent 70%); }\n"
                "  .lgrade { position:absolute; inset:0; background:radial-gradient(ellipse at 50% 50%,transparent 45%,rgba(60,10,0,.45) 100%); }\n"
                "  .lem { position:absolute; width:7px; height:7px; border-radius:50%; background:#FFB347;"
                " box-shadow:0 0 10px 3px rgba(255,140,40,.7); mix-blend-mode:screen; }\n"
                "  .lshine { position:absolute; left:0; width:1080px; height:6px; background:rgba(255,190,120,.3); filter:blur(3px); mix-blend-mode:screen; }\n")
        for n, fx in SCENE_FX.items():   # 확대·흔들림 축 = 불 자리(시범과 같게)
            css += "".join(f"  #bg{i}o {{ transform-origin:{fx['fire'][0]}px {fx['fire'][1] + 200}px; }} #bg{i}s, #bg{i}t {{ transform-origin:{fx['fire'][0]}px {fx['fire'][1] - 40}px; }}\n"
                           for i, (m, _, _) in enumerate(BGS) if m == n)
    h3, h4 = round(125900 * FX_BAR), round(562600 * FX_BAR)
    body = TAG + f"""<div id="shade"></div>{bgl}
    <div id="g0" class="g"><div class="lbl" style="top:450px">초대형 유조선(VLCC) 하루 운임</div>
      <div id="h00" class="hb" style="left:180px;height:{h3}px;background:{C['dim']}"></div>
      <div id="h01" class="hb" style="left:700px;height:{h4}px;background:{C['red']}"></div>
      <div class="abs h" style="left:110px;width:340px;text-align:center;top:{1000 - h3 - 70}px;font-size:54px;color:{C['ink']}">12.6만 달러</div>
      <div id="v01" class="abs h" style="left:590px;width:420px;text-align:center;top:{1000 - h4 - 75}px;font-size:58px;color:{C['yel']}">$0</div>
      <div class="abs" style="left:110px;width:340px;text-align:center;top:1015px;font-size:40px;font-weight:800">2026년 3분기</div>
      <div class="abs" style="left:630px;width:340px;text-align:center;top:1015px;font-size:40px;font-weight:800">2026년 4분기</div>
      <div id="x0" class="abs h" style="left:380px;width:320px;text-align:center;top:690px;font-size:110px;color:{C['yel']}">×4.5</div>
      <div id="st0" class="sticker" style="left:120px;top:610px;background:{C['red']};color:{C['ink']};font-size:44px">1년 전보다 7.6배</div>
      <div class="src" style="top:1080px">{SRC} p1·p2 · 프론트라인 분기 평균 · 배수는 계산</div></div>
    <div id="g1" class="g"><div class="lbl" style="top:450px">3분기 → 4분기, 배 크기별 하루 운임</div>
      {_pair(90, '초대형', 125900, 562600, 4.5, True)}{_pair(425, '중형', 101500, 324300, 3.2, False)}{_pair(760, '소형', 68300, 190800, 2.8, False)}
      <div class="src" style="top:1080px">{SRC} p2 · 회색 3분기 · 색 4분기 · 배수는 계산</div></div>
    <div id="g2" class="g"><div class="lbl" style="top:450px">호르무즈 해협 유조선 피격</div>
      <div id="h20" class="hb" style="left:220px;height:400px;background:{C['red']}"></div>
      <div id="h21" class="hb" style="left:660px;height:{round(400 * 20 / 28)}px;background:{C['red']}"></div>
      <div class="abs h" style="left:220px;width:200px;text-align:center;top:520px;font-size:70px">28건</div>
      <div class="abs h" style="left:660px;width:200px;text-align:center;top:{1000 - round(400 * 20 / 28) - 80}px;font-size:70px">20건</div>
      <div class="abs" style="left:220px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">10월</div>
      <div class="abs" style="left:660px;width:200px;text-align:center;top:1015px;font-size:40px;font-weight:800">11월</div>
      <div id="st2" class="sticker" style="left:250px;top:760px;background:{C['yel']};color:#0E1A2B;transform:rotate(-4deg)">공격받은 VLCC 29척</div>
      <div class="src" style="top:1080px">{SRC} p1 · 배경은 예상 이미지</div></div>
    <div id="g3" class="g">
      {''.join(f'<div id="k3{i}" class="chip" style="top:{460 + i * 160}px;{"background:" + C["yel"] + ";color:#0E1A2B" if i == 2 else ""}">{n}</div>' for i, n in enumerate(("전 세계 1,000척", "제대로 쓸 배 600척", "당장 빌릴 배 300척")))}
      {''.join(f'<div class="arr" style="top:{572 + i * 160}px">↓</div>' for i in range(2))}
      <div id="st3" class="sticker" style="left:330px;top:950px;background:{C['red']};color:{C['ink']}">여기서 −29척</div>
      <div class="src" style="top:1090px">{SRC} p1</div></div>
    <div id="g4" class="g"><div class="lbl" style="top:450px">해협 안에서만 도는 셔틀 유조선</div>
      <div id="h40" class="hb" style="left:220px;height:{round(400 * 50 / 70)}px;background:{C['dim']}"></div>
      <div id="h41" class="hb" style="left:660px;height:400px;background:{C['red']}"></div>
      <div class="abs h" style="left:220px;width:200px;text-align:center;top:{1000 - round(400 * 50 / 70) - 80}px;font-size:70px">50척</div>
      <div id="v41" class="abs h" style="left:660px;width:200px;text-align:center;top:520px;font-size:70px;color:{C['yel']}">70척</div>
      <div id="st4" class="sticker" style="left:280px;top:800px;background:{C['ink']};font-size:44px;transform:rotate(-4deg)">바깥에서 빌릴 배 ↓</div>
      <div class="src" style="top:1090px">{SRC} p1</div></div>
    <div id="g5" class="g"><div id="r5" class="big h" style="top:440px;font-size:64px">운임 ↑ = <span style="color:{C['yel']}">이익 ↑</span></div>
      <div class="lbl" style="top:530px">운영비는 거의 그대로</div>
      <div id="c50" class="co" style="top:600px"><b>프론트라인</b><i>세계 최대 초대형 유조선 스팟 선사</i></div>
      <div id="c51" class="co" style="top:770px"><b>DHT 홀딩스</b><i>배당을 많이 주는 선사</i></div>
      <div id="c52" class="co" style="top:940px;border-color:{C['yel']}"><b>HMM <span style="font-size:36px;color:{C['yel']}">국내 · 일부 수혜</span></b><i>바로 빌려주는 VLCC 약 3척(추정)</i></div>
      <div class="src" style="top:1110px">{SRC} p1 · 투자 권유 아님</div></div>
    <div id="g6" class="g"><div class="big h" style="top:440px;font-size:64px">정유·화학 = <span style="color:{C['red']}">리스크</span></div>
      <div id="k60" class="chip" style="left:80px;width:400px;top:600px">유조선</div>
      <div class="arr" style="top:625px;left:480px;width:120px">→</div>
      <div id="k61" class="chip" style="left:600px;width:400px;top:600px">정유공장</div>
      <div id="r6" class="box" style="left:140px;top:790px;width:800px;height:180px;background:rgba(60,14,20,.9);border:6px solid {C['red']};font-size:66px">운송비 ↑ = <span style="color:{C['red']}">&nbsp;원가 ↑</span></div>
      <div class="src" style="top:1060px"><span class="ext">해설</span>리포트 밖 채널 해석</div></div>
    <div id="g7" class="g"><div class="lbl" style="top:450px">우리가 들여오는 기름값</div>
      <div id="k70" class="chip" style="left:40px;width:250px;top:560px;font-size:44px">원유값</div>
      <div class="arr" style="top:585px;left:290px;width:60px">+</div>
      <div id="k71" class="chip" style="left:350px;width:280px;top:560px;font-size:44px;background:{C['red']}">운송비 ↑</div>
      <div class="arr" style="top:585px;left:630px;width:60px">=</div>
      <div id="k72" class="chip" style="left:690px;width:350px;top:560px;font-size:42px;background:{C['yel']};color:#0E1A2B;white-space:nowrap">들여오는 값 ↑</div>
      <div id="st7" class="sticker" style="left:150px;top:800px;background:{C['ink']};font-size:46px;transform:rotate(-3deg)">호르무즈 불안 → 원유값도 들썩</div>
      <div class="src" style="top:1060px"><span class="ext">해설</span>리포트 밖 · 숫자 없는 방향 설명</div></div>
    <div id="g8" class="g"><div class="big h" style="top:440px;font-size:64px">조선 = <span style="color:{C['grn']}">기회</span></div>
      <div class="lbl" style="top:540px">전 세계 초대형 유조선 중</div>
      <div id="n8" class="big h" style="top:590px;font-size:200px;color:{C['yel']}">0%</div>
      <div id="st8" class="sticker" style="left:220px;top:850px;background:{C['ink']};font-size:46px">20년 넘은 배 + 제재받는 배</div>
      <div class="src" style="top:1060px">22% = 리포트 p2 도표6 · <span class="ext">해설</span>주문 증가는 채널 해석</div></div>
    <div id="g9" class="g"><div class="lbl" style="top:450px">다만, 전제</div>
      <div id="r90" class="box" style="left:90px;top:530px;width:900px;height:200px;background:rgba(15,26,46,.92);border:6px solid {C['yel']};font-size:64px">피격 계속 = <span style="color:{C['yel']}">&nbsp;운임 유지</span></div>
      <div id="r91" class="box" style="left:90px;top:770px;width:900px;height:200px;background:rgba(29,51,80,.92);font-size:64px">잠잠해지면 = <span style="color:{C['red']}">&nbsp;빠르게 하락</span></div>
      <div class="src" style="top:1060px">{SRC} p1</div></div>
    <div id="g10" class="g">
      {''.join(f'<div id="k10{i}" class="chip" style="top:{470 + i * 160}px;color:{c}">{n}</div>' for i, (n, c) in enumerate((("선사는 웃고", C["yel"]), ("조선은 기회", C["grn"]), ("정유·화학은 부담", C["red"]))))}
      <div class="src keep" style="top:1000px">※ 리포트를 쉽게 푼 것 · 투자 권유 아님</div></div>
    <div id="g11" class="g"><div class="big h" style="top:470px;font-size:60px">매일 리포트 하나, 쉽게</div>
      <div id="th11" class="abs" style="left:150px;top:600px">{R3E.THUMB}</div>
      <div id="lk11" class="abs h" style="left:150px;top:900px;width:340px;text-align:center;font-size:56px;color:{C['yel']}">좋아요</div>
      <div id="fw11" class="abs h" style="left:560px;top:700px;width:380px;height:150px;border-radius:75px;background:{C['red']};display:flex;align-items:center;justify-content:center;font-size:62px">+ 팔로우</div>
      <div id="nm11" class="abs h" style="left:560px;top:900px;width:380px;text-align:center;font-size:48px">하루지식하나</div>
      <div class="src keep" style="top:1060px">※ 리포트를 쉽게 푼 것 · 투자 권유 아님</div></div>"""
    spans = [("g0", L[0], L[2]), ("g1", L[2], L[4]), ("g2", L[4], L[7]), ("g3", L[7], L[8]), ("g4", L[8], L[9]),
             ("g5", L[9], L[12]), ("g6", L[12], L[14]), ("g7", L[14], L[16]), ("g8", L[16], L[17]), ("g9", L[17], L[18]),
             ("g10", L[18], L[19]), ("g11", L[19], total)]
    bjs = bg_js(L, total, layers_dir)
    grow = lambda sel, t, d=0.6: f"tl.fromTo('{sel}',{{scaleY:0}},{{scaleY:1,duration:{d},ease:'power2.out'}},{t:.3f});"  # noqa: E731
    t01 = mid(L, E, 1, 0.3)
    js = (bjs + groups_js(spans, total)
          # g0: 3분기 막대 → 4분기 막대가 치솟으며 금액이 올라간다 → ×4.5 도장
          + grow("#h00", L[0] + 0.3, 0.4)
          + f"tl.set('#h01',{{scaleY:0}},0);" + grow("#h01", t01, 1.2)
          + f"tl.set('#v01',{{opacity:0}},0);tl.set('#v01',{{opacity:1}},{t01:.3f});"
          + counter("#v01", 0, 56.3, t01, 1.2, "o.v.toFixed(1)+'만 달러'")
          + f"tl.set('#x0, #st0',{{opacity:0}},0);" + slam("#x0", mid(L, E, 1, 0.55)) + shake("#g0", mid(L, E, 1, 0.56), 10, 4)
          + stick("#st0", mid(L, E, 1, 0.82), -4)
          # g1: 3쌍 막대, 초대형 강조
          + f"tl.set('#g1 .p1, #g1 .p2, #g1 .pm',{{opacity:0}},0);tl.set('#g1 .p1, #g1 .p2',{{opacity:1}},{L[2] + 0.1:.3f});"
          + f"tl.fromTo('#g1 .p1',{{scaleY:0}},{{scaleY:1,duration:0.35,stagger:0.12}},{L[2] + 0.15:.3f});"
          + f"tl.fromTo('#g1 .p2',{{scaleY:0}},{{scaleY:1,duration:0.4,stagger:0.25,ease:'power2.out'}},{L[3] + 0.1:.3f});"
          + f"tl.fromTo('#g1 .pm',{{opacity:0,scale:1.6}},{{opacity:1,scale:1,duration:0.26,stagger:0.25,ease:'back.out(2.4)'}},{L[3] + 0.4:.3f});"
          # g2: 피격 건수
          + f"tl.set('#h20, #h21, #st2',{{opacity:0}},0);tl.set('#h20, #h21',{{opacity:1}},{L[5]:.3f});"
          + grow("#h20", mid(L, E, 5, 0.3)) + grow("#h21", mid(L, E, 5, 0.45))
          + stick("#st2", mid(L, E, 5, 0.75), -4) + shake("#st2", mid(L, E, 5, 0.78), 10, 4)
          # g3: 1,000 → 600 → 300, −29
          + f"tl.set('#k30, #k31, #k32, #st3',{{opacity:0}},0);"
          + "".join(pop(f"#k3{i}", mid(L, E, 7, f), 0.28, 40) for i, f in enumerate((0.05, 0.3, 0.55)))
          + stick("#st3", mid(L, E, 7, 0.85), -4)
          # g4: 셔틀 50 → 70
          + f"tl.set('#h41, #v41, #st4',{{opacity:0}},0);" + grow("#h40", L[8] + 0.2, 0.4)
          + f"tl.set('#h41',{{opacity:1}},{mid(L, E, 8, 0.3):.3f});" + grow("#h41", mid(L, E, 8, 0.3), 0.7)
          + slam("#v41", mid(L, E, 8, 0.3) + 0.7) + stick("#st4", mid(L, E, 8, 0.7), 3)
          # g5: 회사 카드
          + f"tl.set('#c50, #c51, #c52',{{opacity:0}},0);" + slam("#r5", L[10] + 0.1)
          + pop("#c50", mid(L, E, 10, 0.55)) + pop("#c51", mid(L, E, 10, 0.82)) + slam("#c52", L[11] + 0.15)
          # g6: 정유·화학 리스크
          + f"tl.set('#k60, #k61, #r6',{{opacity:0}},0);" + pop("#k60", L[13] + 0.2) + pop("#k61", mid(L, E, 13, 0.3))
          + slam("#r6", mid(L, E, 13, 0.7)) + shake("#r6", mid(L, E, 13, 0.72), 10, 4)
          # g7: 기름값
          + f"tl.set('#k70, #k71, #k72, #st7',{{opacity:0}},0);"
          + pop("#k70", L[15] + 0.2) + pop("#k71", mid(L, E, 15, 0.3)) + slam("#k72", mid(L, E, 15, 0.45))
          + stick("#st7", mid(L, E, 15, 0.72), -3)
          # g8: 조선 22%
          + f"tl.set('#n8',{{opacity:0}},0);tl.set('#n8',{{opacity:1}},{mid(L, E, 16, 0.3):.3f});"
          + counter("#n8", 0, 22, mid(L, E, 16, 0.3), 1.0, "Math.round(o.v)+'%'")
          + f"tl.set('#st8',{{opacity:0}},0);" + stick("#st8", mid(L, E, 16, 0.55), -3)
          # g9: 전제
          + f"tl.set('#r90, #r91',{{opacity:0}},0);" + pop("#r90", mid(L, E, 17, 0.3)) + slam("#r91", mid(L, E, 17, 0.65))
          # g10: 요약
          + "".join(slam(f"#k10{i}", mid(L, E, 18, f)) for i, f in enumerate((0.3, 0.5, 0.68)))
          # g11: 끝 화면
          + f"tl.set('#th11, #lk11, #fw11, #nm11',{{opacity:0}},0);" + slam("#th11", mid(L, E, 19, 0.3)) + pop("#lk11", mid(L, E, 19, 0.35))
          + slam("#fw11", mid(L, E, 19, 0.45)) + pop("#nm11", mid(L, E, 19, 0.5)) + shake("#th11", mid(L, E, 19, 0.45), 8, 4))
    fx = [(0.05, "impact-bass-1"), (t01, "whoosh-short"), (t01 + 1.2, "ping"), (mid(L, E, 1, 0.55), "impact-bass-1"),
          (mid(L, E, 1, 0.82), "pop"), (L[3] + 0.4, "pop"), (mid(L, E, 5, 0.3), "error"),
          (mid(L, E, 5, 0.75), "impact-bass-1"), (mid(L, E, 7, 0.05), "click"), (mid(L, E, 7, 0.85), "error"),
          (mid(L, E, 8, 0.3) + 0.7, "ping"), (L[10] + 0.1, "notification"), (L[11] + 0.15, "pop"),
          (mid(L, E, 13, 0.7), "error"), (mid(L, E, 15, 0.45), "impact-bass-1"), (mid(L, E, 16, 0.3) + 1.0, "ping"),
          (mid(L, E, 17, 0.65), "whoosh-short"), (mid(L, E, 18, 0.3), "pop"), (mid(L, E, 18, 0.68), "pop"),
          (mid(L, E, 19, 0.3), "pop"), (mid(L, E, 19, 0.65), "sparkle")]
    return css + R3E.COVER_CSS, R3E.COVER + body, R3E.COVER_JS + js, fx


S.SHORTS.update(r4=R4)
S.FN.update(r4=r4)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "tts" in sys.argv[1:]:
        R3E.load_env()
        S.make_tts("r4")
    else:
        root = HERE / "shorts" / "r4"
        bg_src = HERE / "shorts" / "bg" / "r4"
        missing = [n for n, _, _ in BGS if not (bg_src / f"{n}.png").exists()]
        assert not missing, f"배경 그림 없음: {missing} — gen_bg.py r4 먼저"
        shutil.copytree(bg_src, root / "assets" / "bg", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*_plate.png", "layers"))
        for n in {n for n, _, _ in BGS if _layered(LAYERS_DIR, n)}:   # 층 폴더는 plate/object/smoke 만(mask_check 등은 안 섞는다)
            (root / "assets" / "bg" / "layers" / n).mkdir(parents=True, exist_ok=True)
            for f in ("plate", "object", "smoke"):
                if (LAYERS_DIR / n / f"{f}.png").exists():
                    shutil.copy(LAYERS_DIR / n / f"{f}.png", root / "assets" / "bg" / "layers" / n / f"{f}.png")
        shutil.copy(S.REPO / "docs" / "scripts" / "r4_thumb.png", root / "assets" / "cover.png")
        R3E.speed_up(root, 1.1, {1: 1.2})   # 10% 빠르게, 운임 금액 줄(1번)은 20%
        S.build("r4")
        R3E.patch_cast_and_captions(root)
