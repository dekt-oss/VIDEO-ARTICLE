"""한국 편 v2(대화형·드립·효과음) — 하이퍼프레임 프로젝트(korea-v2/) 생성기.

lines2.json(대본) + assets/audio/durations.json(줄별 음성 길이) → index.html + compositions/*.html
"""
import json, re
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE / "korea-v2"
SCRIPT = json.loads((HERE / "lines2.json").read_text(encoding="utf-8"))
_DUR_FILE = ROOT / "assets/audio/durations.json"   # 롱폼 편 음성 길이(생성 결과물 — 쇼츠·논문 편은 쓰지 않는다)
DUR = json.loads(_DUR_FILE.read_text(encoding="utf-8")) if _DUR_FILE.exists() else {}
W, H = 1920, 1080
GAP_LINE, GAP_SCENE = 0.14, 0.22
C = dict(bg="#0E1A2B", bg2="#15263D", ink="#F4F1EA", dim="#8EA0B8", yel="#FFD23F", red="#FF5A5F", grn="#3DDC97",
         blu="#4EA8FF", pink="#FF8FB8", card="#1D3350")
SFX_VOL = dict(pop=0.45, whoosh=0.4, **{"whoosh-short": 0.4}, **{"impact-bass-1": 0.55}, click=0.5, error=0.45, sparkle=0.4,
               ping=0.4, notification=0.4)

BASE_CSS = f"""
  #root {{ position:absolute; inset:0; font-family:'PretendardHF'; color:{C['ink']}; overflow:hidden; }}
  .src {{ position:absolute; left:120px; top:70px; font-size:28px; font-weight:500; color:{C['dim']}; }}
  .abs {{ position:absolute; }}
  .h {{ font-weight:900; letter-spacing:-0.02em; }}
  .sticker {{ position:absolute; padding:16px 30px; border-radius:22px; font-size:52px; font-weight:900; background:{C['ink']}; color:{C['bg']}; box-shadow:0 10px 0 rgba(0,0,0,0.35); }}
  .card {{ position:absolute; background:{C['card']}; border-radius:32px; }}
"""


# ---------- 애니메이션 조각 ----------
def pop(sel, t, d=0.3, y=36):
    return f"tl.fromTo('{sel}',{{opacity:0,y:{y}}},{{opacity:1,y:0,duration:{d},ease:'back.out(1.8)'}},{t:.3f});"


def slam(sel, t, s=1.7):
    return f"tl.fromTo('{sel}',{{opacity:0,scale:{s}}},{{opacity:1,scale:1,duration:0.26,ease:'back.out(2.4)'}},{t:.3f});"


def stick(sel, t, rot=-6):
    return f"tl.fromTo('{sel}',{{opacity:0,scale:0.2,rotation:{rot * 3}}},{{opacity:1,scale:1,rotation:{rot},duration:0.32,ease:'back.out(2.6)'}},{t:.3f});"


def shake(sel, t, amp=14, n=5):
    return f"tl.fromTo('{sel}',{{x:0}},{{x:{amp},duration:0.045,yoyo:true,repeat:{n},ease:'none'}},{t:.3f});"


def fade_out(sel, t, d=0.25):
    return f"tl.to('{sel}',{{opacity:0,duration:{d}}},{t:.3f});"


def counter(sel, a, b, t, d, expr):
    return (f"(()=>{{const o={{v:{a}}};const el=document.querySelector('{sel}');"
            f"tl.fromTo(o,{{v:{a}}},{{v:{b},duration:{d},ease:'power2.out',onUpdate:()=>{{el.textContent={expr};}}}},{t:.3f});}})();")


KRW = "Math.round(o.v).toLocaleString('ko-KR')"

# ---------- 아이콘(인라인 SVG) ----------
FISH = '<svg width="64" height="40" viewBox="0 0 64 40"><ellipse cx="26" cy="20" rx="24" ry="15" fill="#E3A44E"/><path d="M46 20 L64 6 L64 34 Z" fill="#E3A44E"/><circle cx="14" cy="16" r="3" fill="#5A3712"/><path d="M22 10 q6 10 0 20 M30 9 q6 11 0 22" stroke="#C9832E" stroke-width="3" fill="none"/></svg>'
CHICKEN = '<svg width="110" height="110" viewBox="0 0 110 110"><rect x="62" y="62" width="14" height="40" rx="7" transform="rotate(-45 69 82)" fill="#F4E6CF"/><circle cx="88" cy="92" r="9" fill="#F4E6CF"/><circle cx="98" cy="84" r="9" fill="#F4E6CF"/><ellipse cx="46" cy="46" rx="38" ry="32" transform="rotate(-45 46 46)" fill="#C9772A"/><ellipse cx="38" cy="36" rx="12" ry="8" transform="rotate(-45 38 36)" fill="#E59A45"/></svg>'
BOWL = '<svg width="200" height="150" viewBox="0 0 200 150"><path d="M30 40 q-6-24 8-34 M70 36 q-6-24 8-34 M110 40 q-6-24 8-34" stroke="#C8D3E0" stroke-width="5" fill="none" opacity="0.8"/><path d="M10 60 H190 Q180 140 100 145 Q20 140 10 60 Z" fill="#E9E1D2"/><ellipse cx="100" cy="60" rx="90" ry="16" fill="#F7E7C6"/><ellipse cx="100" cy="60" rx="78" ry="11" fill="#E8C07A"/><path d="M60 56 h30 M110 62 h28" stroke="#3E8E3E" stroke-width="6" stroke-linecap="round"/></svg>'
BANK = '<svg width="300" height="300" viewBox="0 0 300 300"><path d="M20 90 L150 20 L280 90 Z" fill="#8EA0B8"/><rect x="30" y="90" width="240" height="18" fill="#8EA0B8"/><rect x="50" y="118" width="28" height="130" fill="#C5D0DE"/><rect x="111" y="118" width="28" height="130" fill="#C5D0DE"/><rect x="172" y="118" width="28" height="130" fill="#C5D0DE"/><rect x="222" y="118" width="28" height="130" fill="#C5D0DE"/><rect x="20" y="250" width="260" height="26" fill="#8EA0B8"/><text x="150" y="78" text-anchor="middle" font-size="34" font-weight="900" fill="#0E1A2B" font-family="PretendardHF">BANK</text></svg>'
SHOE = '<svg width="320" height="170" viewBox="0 0 320 170"><path d="M20 120 Q20 40 70 40 L120 40 Q150 90 230 96 Q300 104 300 130 L300 140 L20 140 Z" fill="#FF5A5F"/><rect x="18" y="140" width="284" height="22" rx="10" fill="#F4F1EA"/><path d="M90 52 l40 30 M100 46 l40 30 M110 42 l40 30" stroke="#F4F1EA" stroke-width="6"/></svg>'
CROWN = '<svg width="120" height="80" viewBox="0 0 120 80"><path d="M6 74 L14 18 L40 46 L60 8 L80 46 L106 18 L114 74 Z" fill="#FFD23F"/></svg>'
CAN = '<svg width="120" height="220" viewBox="0 0 120 220"><rect x="10" y="20" width="100" height="190" rx="18" fill="#3DDC97"/><rect x="22" y="6" width="76" height="22" rx="8" fill="#B7C3D2"/><text x="60" y="120" text-anchor="middle" font-size="40" font-weight="900" fill="#0E1A2B" font-family="PretendardHF">칩</text><text x="60" y="160" text-anchor="middle" font-size="28" font-weight="900" fill="#0E1A2B" font-family="PretendardHF">ENERGY</text></svg>'


def scene_html(sid, d, css, body, js, src):
    return f"""<template>
  <style>{BASE_CSS}{css}</style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    {f'<div id="{sid}-src" class="src">출처 · {src}</div>' if src else ''}
    <div id="{sid}-cam" style="position:absolute;inset:0">{body}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#{sid}-cam", {{scale: 1}}, {{scale: 1.04, duration: {d}, ease: "none"}}, 0);
    {js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


# ---------- 장면 ----------
# 각 함수: (sid, L, E, d) → css, body, js, src, sfx[(t, name)]
#   L[i]/E[i] = i번째 줄의 장면 안 시작/끝 시각

def k01(s, L, E, d):
    css = f"""
  #{s}-k {{ left:0; right:0; top:250px; text-align:center; font-size:190px; color:{C['yel']}; }}
  #{s}-dn {{ left:0; right:0; top:500px; text-align:center; font-size:150px; color:{C['red']}; }}
  #{s}-q {{ left:1560px; top:90px; font-size:240px; color:{C['pink']}; }}
  #{s}-st1 {{ left:1260px; top:690px; background:{C['yel']}; }}
  #{s}-st2 {{ left:250px; top:560px; background:{C['red']}; color:{C['ink']}; }}
"""
    body = f"""
    <div id="{s}-k" class="abs h">코스피 9,000</div>
    <div id="{s}-dn" class="abs h">↘ -7%</div>
    <div id="{s}-q" class="abs h">?</div>
    <div id="{s}-st1" class="sticker">끝에 공개함 ㅋ</div>
    <div id="{s}-st2" class="sticker">킹받네 진짜</div>"""
    js = (slam(f"#{s}-k", 0.05) + slam(f"#{s}-dn", L[1] + 0.9) + shake(f"#{s}-cam", L[1] + 1.15, 18)
          + f"tl.to('#{s}-k',{{y:-110,scale:0.7,duration:0.3}},{L[1] + 0.9:.3f});"
          + slam(f"#{s}-q", L[2] + 0.1) + stick(f"#{s}-st1", L[3] + 0.2, 6) + stick(f"#{s}-st2", L[4] + 0.3, -8)
          + shake(f"#{s}-st2", L[4] + 0.7, 8, 7))
    return css, body, js, "대신증권 2027 연간전망", [(0.05, "impact-bass-1"), (L[1] + 0.9, "error"), (L[3] + 0.2, "pop"), (L[4] + 0.3, "pop")]


def k02(s, L, E, d):
    fish = lambda n, pre: "".join(f'<div id="{pre}{i}" class="fish">{FISH}</div>' for i in range(n))
    css = f"""
  #{s}-t {{ left:120px; top:150px; font-size:92px; }}
  #{s}-n {{ left:120px; top:280px; font-size:170px; color:{C['yel']}; }}
  .stall {{ position:absolute; top:220px; width:700px; height:560px; }}
  .stall .roof {{ height:70px; border-radius:20px 20px 0 0; background:repeating-linear-gradient(90deg,#FF5A5F 0 70px,#F4F1EA 70px 140px); }}
  .stall .grid {{ display:flex; flex-wrap:wrap; gap:10px; padding:22px; background:{C['card']}; height:430px; align-content:flex-start; }}
  .stall .lab {{ margin-top:14px; font-size:48px; font-weight:900; text-align:center; }}
  .fish {{ width:96px; height:60px; }} .fish svg {{ width:96px; height:60px; }}
  #{s}-legend {{ left:160px; top:150px; font-size:30px; color:{C['dim']}; font-weight:700; }}
  #{s}-st {{ left:1260px; top:170px; background:{C['pink']}; }}
"""
    body = f"""
    <div id="{s}-t" class="abs h">반도체가 다 해먹는다</div>
    <div id="{s}-n" class="abs h">+0%</div>
    <div id="{s}-L" class="stall" style="left:160px"><div class="roof"></div><div class="grid">{fish(10, s + '-a')}</div><div class="lab">작년 <span style="color:{C['dim']}">100개</span></div></div>
    <div id="{s}-R" class="stall" style="left:1060px"><div class="roof"></div><div class="grid">{fish(36, s + '-b')}</div><div class="lab">올해 <span style="color:{C['yel']}">360개</span></div></div>
    <div id="{s}-legend" class="abs">붕어빵 1마리 = 10개 · 반도체 수출 +259% 를 붕어빵으로 바꾼 예시</div>
    <div id="{s}-st" class="sticker">사장님 손목 RIP</div>"""
    t3 = L[3]
    js = (slam(f"#{s}-t", 0.05) + pop(f"#{s}-n", L[1] + 0.3)
          + counter(f"#{s}-n", 0, 259, L[1] + 0.3, 1.4, "'+'+Math.round(o.v)+'%'")
          + f"tl.to('#{s}-t, #{s}-n',{{opacity:0,y:-40,duration:0.25}},{t3 - 0.2:.3f});"
          + pop(f"#{s}-L", t3, 0.3, 60) + f"tl.fromTo('#{s}-L .fish',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.15,stagger:0.05}},{t3 + 0.3:.3f});"
          + pop(f"#{s}-R", t3 + 1.3, 0.3, 60) + f"tl.fromTo('#{s}-R .fish',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.12,stagger:0.045}},{t3 + 1.6:.3f});"
          + pop(f"#{s}-legend", t3 + 0.5) + stick(f"#{s}-st", L[4] + 0.2, 7))
    return css, body, js, "대신증권 · 2026년 10월 반도체 수출 +259.4%", [(0.05, "impact-bass-1"), (L[1] + 1.7, "ping"), (t3, "whoosh-short"), (t3 + 1.6, "pop"), (t3 + 2.6, "pop"), (L[4] + 0.2, "pop")]


def k03(s, L, E, d):
    chips = "".join(f'<div id="{s}-c{i}" class="chip" style="top:{300 + (i % 3) * 140}px">{"HBM" if i % 2 else "D램"}</div>' for i in range(9))
    css = f"""
  #{s}-srv {{ position:absolute; left:960px; top:220px; width:520px; height:560px; background:#1D3350; border:8px solid #3A5A82; border-radius:40px; }}
  .eye {{ position:absolute; top:120px; width:90px; height:90px; border-radius:50%; background:{C['ink']}; }}
  .eye i {{ position:absolute; left:30px; top:30px; width:36px; height:36px; border-radius:50%; background:{C['bg']}; }}
  #{s}-mouth {{ position:absolute; left:110px; top:290px; width:300px; height:170px; background:#091320; border-radius:20px 20px 150px 150px; transform-origin:50% 0; }}
  #{s}-mouth b {{ position:absolute; top:0; width:44px; height:40px; background:{C['ink']}; }}
  .chip {{ position:absolute; left:160px; width:150px; height:90px; border-radius:14px; background:{C['yel']}; color:{C['bg']}; font-size:36px; font-weight:900; display:flex; align-items:center; justify-content:center; }}
  #{s}-lab {{ left:960px; top:800px; width:520px; text-align:center; font-size:40px; font-weight:900; color:{C['blu']}; }}
  #{s}-sweat {{ left:1500px; top:190px; width:46px; height:70px; background:{C['blu']}; border-radius:50% 50% 50% 50% / 60% 60% 40% 40%; }}
  #{s}-f {{ left:120px; top:180px; font-size:150px; color:{C['yel']}; }}
  #{s}-tag {{ left:130px; top:360px; background:{C['blu']}; color:{C['bg']}; }}
"""
    body = f"""
    <div id="{s}-srv"><div class="eye" style="left:110px"><i></i></div><div class="eye" style="left:320px"><i></i></div>
      <div id="{s}-mouth"><b style="left:40px"></b><b style="left:216px"></b></div></div>
    <div id="{s}-lab" class="abs">AI 서버 (배고픔)</div>
    {chips}
    <div id="{s}-sweat" class="abs"></div>
    <div id="{s}-f" class="abs h">+50%</div>
    <div id="{s}-tag" class="sticker">내년 반도체 수출 · 삼성증권 피셜</div>"""
    js = pop(f"#{s}-srv", 0.0, 0.3, 0) + pop(f"#{s}-lab", 0.2)
    js += f"tl.fromTo('#{s}-mouth',{{scaleY:0.25}},{{scaleY:1,duration:0.16,yoyo:true,repeat:{int((E[0] - 0.4) / 0.16)},ease:'sine.inOut'}},0.4);"
    for i in range(9):
        t = 0.5 + i * 0.36
        js += (f"tl.fromTo('#{s}-c{i}',{{opacity:0,x:-260}},{{opacity:1,x:0,duration:0.18}},{t:.2f});"
               f"tl.to('#{s}-c{i}',{{x:930,y:{460 - (300 + (i % 3) * 140)},scale:0.3,opacity:0,duration:0.35,ease:'power2.in'}},{t + 0.2:.2f});")
    js += pop(f"#{s}-sweat", L[1] + 0.2, 0.3, -20) + f"tl.to('#{s}-sweat',{{y:60,opacity:0,duration:0.8}},{E[1]:.3f});"
    js += slam(f"#{s}-f", L[2] + 0.6) + stick(f"#{s}-tag", L[2] + 1.0, -4)
    return css, body, js, "삼성증권 2027 글로벌 경제전망", [(0.6, "whoosh-short"), (1.8, "whoosh-short"), (L[2] + 0.6, "impact-bass-1"), (L[2] + 1.0, "pop")]


def k04(s, L, E, d):
    css = f"""
  .lane {{ position:absolute; left:160px; height:120px; border-radius:60px; transform-origin:0 50%; }}
  #{s}-l1 {{ top:330px; width:560px; background:#33507A; }}
  #{s}-l2 {{ top:560px; width:950px; background:{C['yel']}; }}
  .lt {{ position:absolute; left:190px; font-size:44px; font-weight:900; }}
  .km {{ position:absolute; font-size:64px; font-weight:900; }}
  #{s}-hd {{ left:120px; top:160px; font-size:72px; }}
  #{s}-can {{ left:1600px; top:250px; }}
  #{s}-canl {{ left:1180px; top:740px; background:{C['grn']}; }}
"""
    body = f"""
    <div id="{s}-hd" class="abs h">기본 체력 vs 실제 성장률</div>
    <div id="{s}-l1" class="lane"></div><div class="lt" style="top:362px">평소 5km = 기본 체력 2.3%</div>
    <div id="{s}-l2" class="lane"></div><div id="{s}-l2t" class="lt" style="top:592px;color:{C['bg']}">올해 8.5km = 성장률 3.9%</div>
    <div id="{s}-k2" class="km" style="left:1130px;top:584px;color:{C['yel']}">내년도 3.3%</div>
    <div id="{s}-can" class="abs">{CAN}</div>
    <div id="{s}-canl" class="sticker">반도체 에너지드링크</div>"""
    js = (pop(f"#{s}-hd", 0.05) + f"tl.fromTo('#{s}-l1',{{scaleX:0}},{{scaleX:1,duration:0.6,ease:'power2.out'}},{L[0] + 1.0:.3f});"
          + f"tl.fromTo('#{s}-l2',{{scaleX:0}},{{scaleX:1,duration:0.9,ease:'power3.out'}},{L[1] + 0.2:.3f});" + pop(f"#{s}-l2t", L[1] + 0.6)
          + pop(f"#{s}-k2", L[1] + 1.4) + f"tl.fromTo('#{s}-can',{{opacity:0,x:300,rotation:40}},{{opacity:1,x:0,rotation:-12,duration:0.4,ease:'back.out(2)'}},{L[3] + 1.4:.3f});"
          + stick(f"#{s}-canl", L[3] + 1.8, 5) + shake(f"#{s}-l2", L[3] + 1.9, 10, 5))
    return css, body, js, "삼성증권 · 잠재성장률 2.3%, 실질 성장률 26년 3.9%·27년 3.3%", [(L[0] + 1.0, "whoosh-short"), (L[1] + 0.2, "whoosh"), (L[3] + 1.4, "whoosh-short"), (L[3] + 1.8, "pop")]


def k05(s, L, E, d):
    hs = [230, 260, 210, 520, 240, 250]
    names = ["철강", "화학", "자동차", "반도체", "건설", "유통"]
    bars = "".join(f'<div id="{s}-b{i}" class="sb" style="left:{300 + i * 220}px;height:{h}px;background:{C["yel"] if i == 3 else "#33507A"}"></div>'
                   f'<div class="sn" style="left:{300 + i * 220}px">{n}</div>' for i, (h, n) in enumerate(zip(hs, names)))
    css = f"""
  .sb {{ position:absolute; bottom:300px; width:160px; border-radius:18px 18px 0 0; transform-origin:50% 100%; }}
  .sn {{ position:absolute; top:790px; width:160px; text-align:center; font-size:36px; font-weight:900; color:{C['dim']}; }}
  #{s}-avg {{ position:absolute; left:260px; width:1360px; border-top:6px dashed {C['red']}; }}
  #{s}-avgl {{ left:1640px; font-size:36px; font-weight:900; color:{C['red']}; }}
  #{s}-eq {{ left:120px; top:120px; font-size:62px; }}
  #{s}-cr {{ left:960px; top:150px; }}
  #{s}-st {{ left:1180px; top:200px; background:{C['yel']}; }}
"""
    body = f"""
    <div id="{s}-eq" class="abs h">반도체 생산 +10% → 성장률 <span style="color:{C['yel']}">+2%p</span></div>
    {bars}
    <div id="{s}-avg" style="top:{780 - 236}px"></div><div id="{s}-avgl" class="abs" style="top:{780 - 236 - 50}px">반 평균</div>
    <div id="{s}-cr" class="abs" style="left:{300 + 3 * 220 + 20}px;top:{780 - 520 - 90}px">{CROWN}</div>
    <div id="{s}-st" class="sticker">전교 1등 혼자 캐리</div>"""
    js = (pop(f"#{s}-eq", 0.1) + "".join(f"tl.fromTo('#{s}-b{i}',{{scaleY:0}},{{scaleY:{0.45 if i == 3 else 1},duration:0.4,ease:'power2.out'}},{0.6 + i * 0.12:.2f});" for i in range(6))
          + pop(f"#{s}-avg", 1.4, 0.3, 0) + pop(f"#{s}-avgl", 1.4)
          + f"tl.to('#{s}-b3',{{scaleY:1,duration:0.7,ease:'back.out(1.5)'}},{L[1]:.3f});"
          + f"tl.to('#{s}-avg, #{s}-avgl',{{y:-90,duration:0.7,ease:'power2.out'}},{L[1] + 0.1:.3f});"
          + slam(f"#{s}-cr", L[2] + 0.3) + stick(f"#{s}-st", L[2] + 0.6, 6))
    return css, body, js, "삼성증권 2027 글로벌 경제전망 · 막대는 비유", [(L[1], "whoosh"), (L[2] + 0.3, "sparkle"), (L[2] + 0.6, "pop")]


def k06(s, L, E, d):
    nodes = ["반도체 이익", "세금 왕창", "나라 지출", "내수"]
    xs = [140, 560, 980, 1400]
    css = f"""
  .nd {{ position:absolute; top:360px; width:380px; height:190px; border-radius:95px; background:{C['card']}; border:6px solid {C['blu']};
        display:flex; align-items:center; justify-content:center; font-size:50px; font-weight:900; }}
  .ar {{ position:absolute; top:398px; font-size:96px; font-weight:900; color:{C['yel']}; }}
  #{s}-coin {{ position:absolute; top:300px; width:64px; height:64px; border-radius:50%; background:{C['yel']}; box-shadow:0 0 30px {C['yel']}; }}
  #{s}-me {{ left:1440px; top:640px; width:340px; height:150px; border:6px dashed {C['pink']}; border-radius:28px; text-align:center; font-size:48px; font-weight:900; color:{C['pink']}; padding-top:20px; box-sizing:border-box; }}
  #{s}-tiny {{ position:absolute; left:1580px; top:560px; width:22px; height:22px; border-radius:50%; background:{C['yel']}; }}
  #{s}-st {{ left:980px; top:680px; background:{C['ink']}; }}
"""
    body = "".join(f'<div id="{s}-n{i}" class="nd" style="left:{x}px">{n}</div>' for i, (n, x) in enumerate(zip(nodes, xs)))
    body += "".join(f'<div id="{s}-a{i}" class="ar" style="left:{xs[i] + 390}px">›</div>' for i in range(3))
    body += f'<div id="{s}-coin"></div><div id="{s}-me" class="abs">내 지갑</div><div id="{s}-tiny"></div><div id="{s}-st" class="sticker">(아주 쪼끔)</div>'
    span = (E[1] - L[0])
    times = [L[0] + 0.1, L[0] + span * 0.42, L[1] + 0.1, L[1] + (E[1] - L[1]) * 0.6]
    js = ""
    for i, t in enumerate(times):
        js += pop(f"#{s}-n{i}", t, 0.3, 30) + (pop(f"#{s}-a{i - 1}", t - 0.15, 0.2, 0) if i else "")
    js += f"tl.fromTo('#{s}-coin',{{x:{xs[0] + 158},opacity:0}},{{x:{xs[0] + 158},opacity:1,duration:0.2}},{times[0] + 0.3:.3f});"
    js += "".join(f"tl.to('#{s}-coin',{{x:{xs[i] + 158},duration:0.45,ease:'power2.inOut'}},{times[i]:.3f});" for i in range(1, 4))
    js += pop(f"#{s}-me", L[2]) + f"tl.fromTo('#{s}-tiny',{{opacity:0,y:-200}},{{opacity:1,y:110,duration:0.6,ease:'bounce.out'}},{L[3] + 0.2:.3f});" + stick(f"#{s}-st", L[3] + 0.8, -5)
    return css, body, js, "삼성증권 · 반도체 세수 → 재정지출 → 내수 파급", [(t, "click") for t in times] + [(L[3] + 0.6, "ping")]


def k07(s, L, E, d):
    labs = ["금리", "환율", "과열"]
    css = f"""
  #{s}-hd {{ left:0; right:0; top:180px; text-align:center; font-size:80px; }}
  .trap {{ position:absolute; top:400px; width:460px; height:300px; border-radius:36px; background:repeating-linear-gradient(-45deg,{C['yel']} 0 34px,#1A1A1A 34px 68px);
          display:flex; align-items:center; justify-content:center; }}
  .trap span {{ background:{C['bg']}; padding:16px 44px; border-radius:20px; font-size:96px; font-weight:900; }}
"""
    body = f'<div id="{s}-hd" class="abs h"> 함정 <span style="color:{C["red"]}">3개</span></div>' + "".join(
        f'<div id="{s}-t{i}" class="trap" style="left:{170 + i * 540}px"><span>{l}</span></div>' for i, l in enumerate(labs))
    t0 = L[0] + (E[0] - L[0]) * 0.6
    js = slam(f"#{s}-hd", 0.1) + "".join(slam(f"#{s}-t{i}", t0 + i * 0.3) for i in range(3))
    return css, body, js, None, [(0.1, "error")] + [(t0 + i * 0.3, "impact-bass-1" if i == 2 else "pop") for i in range(3)]


def k08(s, L, E, d):
    chickens = "".join(f'<div id="{s}-ch{i}" class="abs" style="left:{140 + (i % 3) * 150}px;top:{440 + (i // 3) * 150}px">{CHICKEN}</div>' for i in range(6))
    css = f"""
  #{s}-no {{ left:120px; top:140px; font-size:48px; color:{C['red']}; }}
  #{s}-r {{ left:120px; top:200px; font-size:96px; }}
  #{s}-calc {{ left:1060px; top:170px; width:740px; padding:40px 50px; box-sizing:border-box; }}
  #{s}-calc div {{ font-size:50px; font-weight:800; margin-bottom:14px; }}
  #{s}-res {{ font-size:96px !important; font-weight:900 !important; color:{C['red']}; }}
  #{s}-mo {{ left:120px; top:360px; font-size:48px; color:{C['dim']}; }}
  #{s}-bank {{ left:1450px; top:470px; }}
  #{s}-st {{ left:640px; top:430px; background:{C['red']}; color:{C['ink']}; font-size:80px; }}
"""
    body = f"""
    <div id="{s}-no" class="abs h">함정 ① 금리</div>
    <div id="{s}-r" class="abs h">3.25% <span style="color:{C['yel']}">→ 3.75%</span></div>
    <div id="{s}-calc" class="card"><div>대출 3억 × 0.5%p</div><div id="{s}-res">+0원</div><div style="font-size:30px;color:{C['dim']}">1년 이자 · 단순 계산</div></div>
    <div id="{s}-mo" class="abs h">÷ 12 = 매달 12.5만 원 = 치킨 6마리</div>
    {chickens}
    <div id="{s}-bank" class="abs">{BANK}</div>
    <div id="{s}-st" class="sticker">내 치킨!!</div>"""
    t3 = L[3]
    js = (pop(f"#{s}-no", 0.05) + pop(f"#{s}-r", L[0] + 1.0) + pop(f"#{s}-calc", L[2], 0.3, 0)
          + counter(f"#{s}-res", 0, 150, L[2] + 0.5, 1.2, "'+'+Math.round(o.v)+'만 원'")
          + f"tl.to('#{s}-r, #{s}-calc',{{opacity:0.25,duration:0.3}},{t3 - 0.1:.3f});"
          + pop(f"#{s}-mo", t3) + f"tl.fromTo('#{s}-ch0, #{s}-ch1, #{s}-ch2, #{s}-ch3, #{s}-ch4, #{s}-ch5',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.2,stagger:0.08,ease:'back.out(2)'}},{t3 + 0.4:.3f});"
          + pop(f"#{s}-bank", t3 + 0.6, 0.3, 0))
    for i in range(6):
        js += f"tl.to('#{s}-ch{i}',{{x:{1500 - (140 + (i % 3) * 150)},y:{560 - (440 + (i // 3) * 150)},scale:0.2,opacity:0,duration:0.35,ease:'power2.in'}},{t3 + 2.4 + i * 0.12:.3f});"
    js += stick(f"#{s}-st", L[4] + 0.2, -7) + shake(f"#{s}-st", L[4] + 0.5, 12, 7)
    return css, body, js, "삼성증권 · 한국은행 기준금리 2026년 말 3.25% → 2027년 말 3.75% 전망", [
        (L[2] + 0.5, "ping"), (t3 + 0.4, "pop"), (t3 + 2.4, "whoosh"), (L[4] + 0.2, "impact-bass-1")]


def k09(s, L, E, d):
    css = f"""
  #{s}-no {{ left:120px; top:140px; font-size:48px; color:{C['red']}; }}
  #{s}-fx {{ left:120px; top:200px; font-size:110px; }}
  #{s}-shoe {{ left:180px; top:460px; }}
  #{s}-tag {{ left:560px; top:470px; width:440px; height:150px; background:{C['ink']}; color:{C['bg']}; border-radius:20px; text-align:center; font-size:80px; font-weight:900; line-height:150px; }}
  #{s}-was {{ left:560px; top:640px; width:440px; text-align:center; font-size:36px; font-weight:700; color:{C['dim']}; }}
  #{s}-eq {{ left:1100px; top:450px; font-size:64px; color:{C['grn']}; }}
  .bowl {{ position:absolute; top:560px; }}
  #{s}-st {{ left:1200px; top:200px; background:{C['grn']}; }}
"""
    body = f"""
    <div id="{s}-no" class="abs h">함정 ② 환율</div>
    <div id="{s}-fx" class="abs h">1,500원대 <span style="color:{C['grn']}">→ 1,250원</span></div>
    <div id="{s}-shoe" class="abs">{SHOE}</div>
    <div id="{s}-tag" class="abs">150,000원</div><div id="{s}-was" class="abs">$100 운동화 직구</div>
    <div id="{s}-eq" class="abs h">-25,000원 =</div>
    <div id="{s}-b1" class="bowl" style="left:1100px">{BOWL}</div><div id="{s}-b2" class="bowl" style="left:1340px">{BOWL}</div>
    <div id="{s}-st" class="sticker">직구러 개이득</div>"""
    js = (pop(f"#{s}-no", 0.05) + pop(f"#{s}-fx", L[0] + 1.6) + stick(f"#{s}-st", L[2] + 0.1, 5)
          + pop(f"#{s}-shoe", L[2] + 1.2) + pop(f"#{s}-tag", L[2] + 1.4) + pop(f"#{s}-was", L[2] + 1.6)
          + counter(f"#{s}-tag", 150000, 125000, L[2] + 2.6, 1.0, KRW + "+'원'")
          + pop(f"#{s}-eq", L[3]) + slam(f"#{s}-b1", L[3] + 0.9) + slam(f"#{s}-b2", L[3] + 1.3))
    return css, body, js, "대신증권(현재 1,500원대) · 삼성증권(2027년 말 1,250원 전망)", [
        (L[2] + 0.1, "pop"), (L[2] + 2.6, "ping"), (L[3] + 0.9, "pop"), (L[3] + 1.3, "pop")]


def k10(s, L, E, d):
    path = "M 140 820 C 380 810, 520 780, 640 690 S 900 400, 1040 260 C 1110 190, 1170 200, 1220 320 S 1340 780, 1560 840"
    stages = [("출발", 220, 860), ("가속", 560, 720), ("과열", 860, 480), ("환희", 1040, 150), ("공포", 1130, 560)]
    css = f"""
  #{s}-no {{ left:120px; top:140px; font-size:48px; color:{C['red']}; }}
  #{s}-svg {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; }}
  .sg {{ position:absolute; font-size:40px; font-weight:900; color:{C['dim']}; }}
  #{s}-dot {{ position:absolute; opacity:0; left:0; top:0; width:46px; height:46px; margin:-23px 0 0 -23px; border-radius:50%; background:{C['yel']}; box-shadow:0 0 30px {C['yel']}; }}
  #{s}-pop {{ left:1300px; top:180px; font-size:120px; color:{C['red']}; }}
  #{s}-ph {{ left:1340px; top:250px; width:440px; height:560px; background:#0A1220; border:8px solid #3A5A82; border-radius:44px; padding:30px 22px; box-sizing:border-box; }}
  .bub {{ background:#F7E36B; color:#1A1A1A; font-size:30px; font-weight:800; padding:14px 20px; border-radius:20px; margin-bottom:16px; }}
  .bub.g {{ background:#E9EEF5; }}
  #{s}-sys {{ font-size:30px; color:{C['dim']}; text-align:center; font-weight:700; margin-top:10px; }}
"""
    body = f"""
    <div id="{s}-no" class="abs h">함정 ③ 과열</div>
    <svg id="{s}-svg" viewBox="0 0 {W} {H}"><path id="{s}-p" d="{path}" fill="none" stroke="{C['blu']}" stroke-width="10" stroke-linecap="round"/></svg>
    {''.join(f'<div id="{s}-g{i}" class="sg" style="left:{x}px;top:{y}px">{n}</div>' for i, (n, x, y) in enumerate(stages))}
    <div id="{s}-dot"></div>
    <div id="{s}-pop" class="abs h">펑</div>
    <div id="{s}-ph" class="abs">
      <div id="{s}-m0" class="bub g">ㅋㅋ 또 올랐네</div>
      <div id="{s}-m1" class="bub">마통 뚫어서 풀매수함</div>
      <div id="{s}-m2" class="bub g">나도 영끌함 ㄱㄱ</div>
      <div id="{s}-sys">알못님이 나갔습니다.</div>
    </div>"""
    js = f"""
    {pop(f'#{s}-no', 0.05)}
    const P = document.querySelector('#{s}-p'); const Lp = P.getTotalLength();
    tl.fromTo(P, {{strokeDasharray: Lp, strokeDashoffset: Lp}}, {{strokeDashoffset: 0, duration: 1.8, ease: 'none'}}, {L[0] + 1.6:.3f});
    {''.join(pop(f'#{s}-g{i}', L[1] + i * 0.55, 0.25, 15) for i in range(5))}
    const D = document.querySelector('#{s}-dot'); const o = {{v: 0}};
    const place = () => {{ const q = P.getPointAtLength(Lp * o.v); D.style.left = q.x + 'px'; D.style.top = q.y + 'px'; }};
    tl.fromTo('#{s}-dot', {{opacity: 0}}, {{opacity: 1, duration: 0.2}}, {L[1]:.3f});
    tl.fromTo(o, {{v: 0}}, {{v: 0.47, duration: {max(1.5, L[3] - L[1] + 0.8):.2f}, ease: 'power1.inOut', onUpdate: place}}, {L[1]:.3f});
    {slam(f'#{s}-pop', L[1] + 2.6)}
    tl.to('#{s}-pop', {{opacity: 0, duration: 0.3}}, {L[2]:.3f});
    tl.to('#{s}-g3', {{color: '{C['red']}', scale: 1.3, duration: 0.3}}, {L[3] + 0.5:.3f});
    {pop(f'#{s}-ph', L[3], 0.3, 60)}
    {pop(f'#{s}-m0', L[3] + 0.5)}{pop(f'#{s}-m1', L[3] + 1.3)}{pop(f'#{s}-m2', L[3] + 2.1)}
    {pop(f'#{s}-sys', L[4] + 0.6, 0.2, 0)}
    tl.to('#{s}-ph', {{opacity: 0.4, duration: 0.3}}, {L[4] + 1.2:.3f});
    """
    return css, body, js, "대신증권 · 하이먼 민스키 모델", [(L[1] + 2.6, "impact-bass-1"), (L[3] + 0.5, "notification"), (L[3] + 1.3, "pop"), (L[3] + 2.1, "pop"), (L[4] + 0.6, "click")]


def k11(s, L, E, d):
    css = f"""
  #{s}-pct {{ left:120px; top:170px; font-size:170px; color:{C['blu']}; }}
  #{s}-pl {{ left:130px; top:370px; font-size:40px; color:{C['dim']}; font-weight:700; }}
  .why {{ position:absolute; left:120px; width:760px; height:150px; border-radius:30px; display:flex; align-items:center; padding-left:44px; box-sizing:border-box; font-size:56px; font-weight:900; }}
  #{s}-w1 {{ top:460px; background:{C['card']}; color:{C['dim']}; }}
  #{s}-x {{ position:absolute; left:100px; top:530px; width:800px; height:12px; background:{C['red']}; transform-origin:0 50%; }}
  #{s}-w2 {{ top:650px; background:{C['grn']}; color:{C['bg']}; }}
  #{s}-shop {{ left:1060px; top:200px; width:640px; height:560px; }}
  #{s}-shop .aw {{ height:90px; border-radius:20px 20px 0 0; background:repeating-linear-gradient(90deg,{C['blu']} 0 80px,{C['ink']} 80px 160px); }}
  #{s}-shop .wall {{ height:470px; background:#25406A; position:relative; }}
  #{s}-shop .door {{ position:absolute; left:220px; top:150px; width:200px; height:320px; background:#122338; border-radius:12px 12px 0 0; }}
  #{s}-sign {{ position:absolute; left:160px; top:40px; width:320px; padding:16px 0; background:{C['yel']}; color:{C['bg']}; text-align:center; border-radius:14px; font-size:46px; font-weight:900; transform-origin:50% -30px; }}
  #{s}-sign small {{ display:block; font-size:28px; }}
"""
    body = f"""
    <div id="{s}-pct" class="abs h">-7.4%</div><div id="{s}-pl" class="abs">2026년 10월 코스피</div>
    <div id="{s}-w1" class="why">반도체 망함?</div><div id="{s}-x"></div>
    <div id="{s}-w2" class="why">살 사람 잠깐 없음</div>
    <div id="{s}-shop" class="abs"><div class="aw"></div><div class="wall"><div class="door"></div>
      <div id="{s}-sign">BREAK TIME<small>잠깐 쉬어요</small></div></div></div>"""
    js = (slam(f"#{s}-pct", 0.3) + pop(f"#{s}-pl", 0.5) + pop(f"#{s}-w1", L[1] + 0.4)
          + f"tl.fromTo('#{s}-x',{{scaleX:0}},{{scaleX:1,duration:0.25,ease:'power3.out'}},{L[1] + (E[1] - L[1]) * 0.45:.3f});"
          + slam(f"#{s}-w2", L[1] + (E[1] - L[1]) * 0.6) + pop(f"#{s}-shop", L[2], 0.35, 40)
          + f"tl.fromTo('#{s}-sign',{{rotation:-14}},{{rotation:14,duration:0.7,yoyo:true,repeat:5,ease:'sine.inOut'}},{L[3] + 0.2:.3f});")
    return css, body, js, "대신증권 · 반도체 업황이 아닌 수급 공백 영향", [(0.3, "impact-bass-1"), (L[1] + (E[1] - L[1]) * 0.45, "error"), (L[2], "whoosh-short"), (L[3] + 0.2, "ping")]


def k12(s, L, E, d):
    css = f"""
  #{s}-t {{ left:120px; top:200px; font-size:96px; line-height:1.2; }}
  .chipk {{ position:absolute; top:640px; padding:20px 42px; border-radius:24px; border:6px solid {C['red']}; font-size:58px; font-weight:900; }}
  #{s}-st {{ left:1160px; top:520px; background:{C['pink']}; font-size:60px; }}
"""
    body = f"""
    <div id="{s}-t" class="abs h">한국은<br><span style="color:{C['yel']}">반도체</span>가<br>멱살 잡고 끌고 간다</div>
    <div id="{s}-k0" class="chipk" style="left:120px">금리</div><div id="{s}-k1" class="chipk" style="left:380px">환율</div><div id="{s}-k2" class="chipk" style="left:640px">과열</div>
    <div id="{s}-st" class="sticker">끌려가는 중 ㅠ</div>"""
    a = L[0] + (E[0] - L[0]) * 0.62
    js = slam(f"#{s}-t", 0.2) + "".join(pop(f"#{s}-k{i}", a + i * 0.4, 0.25, 20) for i in range(3)) + stick(f"#{s}-st", L[1] + 0.4, -6)
    return css, body, js, None, [(0.2, "impact-bass-1"), (a, "pop"), (a + 0.4, "pop"), (a + 0.8, "pop"), (L[1] + 0.4, "pop")]


FN = dict(k01=k01, k02=k02, k03=k03, k04=k04, k05=k05, k06=k06, k07=k07, k08=k08, k09=k09, k10=k10, k11=k11, k12=k12)


def cap_chunks(text, a, b, limit=22):
    parts, cur = [], ""
    for w in re.split(r"(?<=[,.?!])\s+", text):
        if cur and len(cur) + len(w) + 1 > limit:
            parts.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    parts.append(cur)
    tot = sum(len(p) for p in parts) or 1
    out, x = [], a
    for p in parts:
        dd = (b - a) * len(p) / tot
        out.append((x, x + dd, p))
        x += dd
    return out


def main():
    t = 0.0
    hosts, audios, caps, sfx, talk = [], [], [], [], []
    for sc in SCRIPT["scenes"]:
        sid = sc["id"]
        L, E, lt = [], [], 0.15
        for i, ln in enumerate(sc["lines"]):
            dd = DUR[f"{sid}_{i}"]
            L.append(lt); E.append(lt + dd)
            audios.append(f'<audio id="vo-{sid}-{i}" class="clip" src="assets/audio/{sid}_{i}.mp3" data-start="{t + lt:.3f}" data-duration="{dd:.3f}" data-track-index="3" data-volume="1"></audio>')
            cap = ln[2] if len(ln) > 2 and isinstance(ln[2], str) else ln[1]
            for a, b, p in cap_chunks(cap, t + lt, t + lt + dd):
                caps.append((a, b, p, ln[0]))
            talk.append((ln[0], t + lt, t + lt + dd))
            lt += dd + GAP_LINE
        d = round(lt - GAP_LINE + GAP_SCENE, 3)
        css, body, js, src, fx = FN[sid](sid, L, E, d)
        (ROOT / "compositions" / f"{sid}.html").write_text(scene_html(sid, d, css, body, js, src), encoding="utf-8")
        hosts.append(f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{t:.3f}" data-duration="{d}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
        sfx += [(t + x, n) for x, n in fx]
        sfx.append((t, "whoosh-short" if sid != "k01" else None))
        t += d
    total = round(t + 0.5, 3)
    sfx = [(x, n) for x, n in sfx if n]
    sfx_tags = []
    for i, (x, n) in enumerate(sorted(sfx)):
        f = "beep.wav" if n == "beep" else f"{n}.mp3"
        sfx_tags.append(f'<audio id="fx{i}" class="clip" src="assets/sfx/{f}" data-start="{max(0, x):.3f}" data-track-index="{10 + i}" data-volume="{SFX_VOL.get(n, 0.4)}"></audio>')

    # 자막: 말한 사람 이름표 + 글
    groups, cjs = [], []
    for i, (a, b, txt, spk) in enumerate(caps):
        tag = "덕후" if spk == "A" else "알못"
        col = C["yel"] if spk == "A" else C["pink"]
        txt = txt.replace("■■", '<span class="cen">■■</span>')
        groups.append(f'<div id="cap{i}" class="cg"><span class="who" style="background:{col}">{tag}</span><span class="tx">{txt}</span></div>')
        cjs.append(f"tl.fromTo('#cap{i}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.1}},{a:.3f});"
                   f"tl.to('#cap{i}',{{opacity:0,duration:0.08}},{b - 0.08:.3f});tl.set('#cap{i}',{{opacity:0,visibility:'hidden'}},{b:.3f});")
    (ROOT / "compositions" / "captions.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    .cg {{ position:absolute; left:0; right:0; bottom:62px; text-align:center; opacity:0; overflow:visible; }}
    .who {{ display:inline-block; vertical-align:middle; color:#0E1A2B; font-size:34px; font-weight:900; padding:10px 18px; border-radius:14px; margin-right:12px; }}
    .tx {{ display:inline-block; vertical-align:middle; background:rgba(8,14,24,0.82); color:#fff; font-size:54px; font-weight:800; padding:10px 32px; border-radius:18px; }}
    .cen {{ background:#000; color:#000; border-radius:6px; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{W}" data-height="{H}">
    {''.join(groups)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {''.join(cjs)}
    window.__timelines["captions"] = tl;
  </script>
</template>
""", encoding="utf-8")

    # 출연진: 왼쪽 아래 덕후(안경), 오른쪽 아래 알못. 말하는 쪽이 통통 튀고 입이 움직인다.
    tjs = []
    for spk, a, b in talk:
        who = "ca" if spk == "A" else "cb"
        n = max(1, int((b - a) / 0.14))
        tjs.append(f"tl.to('#{who}-m',{{scaleY:1.2,duration:0.07,yoyo:true,repeat:{n | 1},ease:'none'}},{a:.3f});"
                   f"tl.to('#{who}-f',{{y:-10,duration:0.14,yoyo:true,repeat:{max(1, n // 2) | 1},ease:'sine.inOut'}},{a:.3f});")
    (ROOT / "compositions" / "cast.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    .face {{ position:absolute; bottom:110px; width:130px; height:130px; border-radius:50%; }}
    .face .e {{ position:absolute; top:46px; width:16px; height:22px; border-radius:8px; background:#0E1A2B; }}
    .face .m {{ position:absolute; left:45px; top:86px; width:40px; height:16px; border-radius:0 0 20px 20px; background:#0E1A2B; transform-origin:50% 0; }}
    .nm {{ position:absolute; bottom:62px; width:130px; text-align:center; font-size:30px; font-weight:900; }}
    #ca-f {{ left:50px; background:{C['yel']}; }} #cb-f {{ right:50px; background:{C['pink']}; }}
    #ca-n {{ left:50px; color:{C['yel']}; }} #cb-n {{ right:50px; color:{C['pink']}; }}
    .gl {{ position:absolute; top:38px; width:40px; height:36px; border:5px solid #0E1A2B; border-radius:12px; }}
  </style>
  <div id="root" data-composition-id="cast" data-width="{W}" data-height="{H}">
    <div id="ca-f" class="face"><div class="gl" style="left:16px"></div><div class="gl" style="left:70px"></div><div class="e" style="left:36px;top:48px"></div><div class="e" style="left:88px;top:48px"></div><div id="ca-m" class="m"></div></div>
    <div id="ca-n" class="nm">덕후</div>
    <div id="cb-f" class="face"><div class="e" style="left:36px"></div><div class="e" style="left:78px"></div><div id="cb-m" class="m"></div></div>
    <div id="cb-n" class="nm">알못</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set('#ca-m, #cb-m', {{scaleY: 0.3}}, 0); tl.set('#ca-f, #cb-f', {{y: 0}}, 0);
    {''.join(tjs)}
    window.__timelines["cast"] = tl;
  </script>
</template>
""", encoding="utf-8")

    nl = "\n    "
    (ROOT / "index.html").write_text(f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8" />
    <script src="assets/lib/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Black.otf"); font-weight: 900; }}
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-ExtraBold.otf"); font-weight: 800; }}
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Bold.otf"); font-weight: 700; }}
      @font-face {{ font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Medium.otf"); font-weight: 500; }}
      html, body {{ margin:0; background:{C['bg']}; }}
      #bg {{ position:absolute; inset:0; background: radial-gradient(1400px 900px at 70% 30%, {C['bg2']}, {C['bg']}); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
    <div id="bg"></div>
    {nl.join(hosts)}
    <div id="cast" data-composition-id="cast" data-composition-src="compositions/cast.html" data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>
    <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total}" data-track-index="5" data-track-kind="captions" data-width="{W}" data-height="{H}"></div>
    {nl.join(audios)}
    {nl.join(sfx_tags)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""", encoding="utf-8")
    print("total", total, "caps", len(caps), "sfx", len(sfx_tags))


if __name__ == "__main__":
    main()
