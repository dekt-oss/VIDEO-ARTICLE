"""3D 무대 정답 샘플 — 「환율 1,300원 왜 안 깨질까」 엘리베이터(2026-12-30, 운영자 확정).

새 편은 이 폴더를 outputs/<편>/ 으로 복사해 대사(LINES)·장면(scene3d.js)·시각(k)·출처(notes)를 바꾼다.
명령은 ../kit.py. 끝에 ig 를 붙이면 인스타판(구독 → 팔로우). 대사·숫자 근거는 대본.md.
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "assets/templates/haru-styles/kit.py").is_file()) / "assets/templates/haru-styles"))
import kit  # noqa: E402
import lipsync  # noqa: E402
import sfx  # noqa: E402
from build_v2 import C  # noqa: E402
from hana import hana_svg  # noqa: E402
from kit import S  # noqa: E402

HIGH, NOW = 1555.8, 1330.3   # 올해 종가 최고 · 12/29 15:30
S.TTS_FIX.update({"1,300원": "천삼백 원", "1,550원": "천오백오십 원", "1,330원": "천삼백삼십 원",
                  "12%": "십이 퍼센트", "21%": "이십일 퍼센트",
                  "1,384억": "천삼백팔십사억", "1,310원": "천삼백십 원", "1,200원": "천이백 원", "9.3%": "구 점 삼 퍼센트", "1.1%": "일 점 일 퍼센트", "3분기": "삼분기"})
LINES = [
    ["H", "반도체로 달러를 쓸어 담는다는데, 환율은 왜 1,300원을 못 깨요?"],
    ["T", "올해 1,550원대까지 갔던 환율이 1,330원대까지 내려왔는데, 여기서 버티고 있지."],
    ["H", "달러가 많이 들어오면 계속 떨어져야 하는 거 아니에요?"],
    ["T", "그럴 것 같지? 대만이 먼저 겪어 봤어. AI 덕에 경상흑자가 경제 규모의 12%에서 21%로 불었거든."],
    ["T", "대만 돈 가치도 잠깐 올랐다가 제자리로 돌아왔어. 외국인이 대만 주식을 팔았고, 미국과 금리 차이도 벌어졌거든."],
    ["H", "우리도 그렇게 되는 거예요?"],
    ["T", "똑같진 않아. 한국은행은 올해 금리를 세 번 올렸으니까. 그래도 교훈은 있어. 달러는 벌기만 해선 부족하고, 원화로 바꿔야 환율을 끌어내려."],
    ["H", "기업들이 안 바꾸고 있어요?"],
    ["T", "유진투자증권은 적극적으로 바꾼다는 신호가 아직 약하다고 봐. 기업 외화예금은 1,384억 달러로 사상 최대고."],
    ["T", "신한투자증권은 1,310원대에선 달러 사려는 수요가 하락 속도를 늦춘다고 했어. 수입업체랑 해외 투자하는 사람들이지.",
     "신한투자증권은 1,310원대에선, 달러 사려는 수요가 하락 속도를 늦춘다고 했어. 수입업체랑 해외 투자하는 사람들이지."],
    ["H", "그럼 1,200원대는 물 건너간 거예요?"],
    ["T", "아니, 유진은 가능하다고 봐. 조건은 반도체로 번 돈이 국내로 퍼지는 거야."],
    ["T", "기업이 국내에 투자하려면 원화가 필요하니 달러를 팔아야 해. 소비가 살아나면 한국은행이 금리를 더 올릴 수 있고. 둘 다 원화를 밀어 올리지."],
    ["H", "지금은 어디까지 왔는데요?"],
    ["T", "3분기 설비투자는 9.3% 늘었어. 그런데 민간소비는 1.1% 느는 데 그쳤지. 공장은 뛰는데, 지갑은 아직인 거야."],
    ["T", "그러니까 달러를 얼마나 벌었나보다, 번 달러를 국내에서 쓰기 시작했나. 그게 1,300원을 깨는 열쇠야."],
    ["T", "어려운 리포트, 매일 하나씩 쉽게 풀어 줄게. 구독이랑 좋아요 꼭 눌러 줘!"],
]
IG_END = ["T", "매일 리포트 하나씩 쉽게 풀어 줄게. 좋아요랑 팔로우 꼭 눌러 줘!"]   # 인스타판(ig)의 끝 줄
VOICED = LINES + [IG_END]   # 음성 파일과 대조하는 대사 — 인스타 끝 줄 음성은 맨 뒤 번호
HEAD = ('<span class="hb">달러는 쓸어 담는데</span>'
        f'<div>환율 <span style="color:{C["yel"]}">1,300원</span><br>왜 안 깨질까?</div>'
        '<span id="hsub" class="hs">대만은 이미 겪었다</span>')
HEAD_CSS = f"""  #head {{ top:80px; font-size:122px; line-height:1.08; z-index:30; text-shadow:0 8px 0 rgba(0,0,0,.6); }}
  .hb,.hs {{ display:block; width:max-content; margin:0 auto; font-size:46px; line-height:1.2; padding:8px 28px; border-radius:14px; text-shadow:none; letter-spacing:-.02em; }}
  .hb {{ background:#fff; color:#0E1A2B; margin-bottom:4px; }} .hs {{ background:{C['red']}; color:#fff; margin-top:10px; }}
"""

IG = "ig" in sys.argv   # 인스타판: 끝 대사·버튼만 구독 → 팔로우
if IG:
    LINES = LINES[:-1] + [IG_END]
SID, LEAD, GAP = "fxig" if IG else "fxfull", 0.12, 0.12
ROOT = HERE / "shorts" / SID
B = S.B
B.SFX_VOL.update(e_boing=.5, e_click=.6, e_fall=.5, e_brake=.3, e_crash=.75, e_locked=.6, e_coins=.3, e_door=.6, e_ding=.4, e_hum=.12)


def mouth_svg(pid, x, y):
    return (f'<g transform="translate({x} {y})"><clipPath id="{pid}-cp"><path id="{pid}-c" d=""/></clipPath>'
            f'<path id="{pid}-o" d="" fill="#6E1423" stroke="#4A0C18" stroke-width="4" stroke-linejoin="round"/>'
            f'<g clip-path="url(#{pid}-cp)"><ellipse id="{pid}-g" cx="0" cy="30" rx="0" ry="0" fill="#F2727F"/>'
            f'<rect id="{pid}-t" x="-40" y="-9" width="80" height="0" fill="#fff"/></g></g>')


def hana():
    s = hana_svg("ha", 300)
    s, n = re.subn(r'<g transform="translate\(150 202\)">.*?</g>', lambda _: mouth_svg("ha", 150, 192), s, flags=re.S)
    s, m = re.subn(r'(<path d="M104 128.*?/>\s*<path d="M164 126.*?/>)', r'<g id="ha-brow">\1</g>', s, flags=re.S)
    assert n == m == 1, (n, m)
    return s


JURIN = ('<svg width="240" height="240" viewBox="0 0 240 240"><defs><radialGradient id="jg" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="#FFC4DA"/><stop offset=".5" stop-color="#FF8FB8"/><stop offset="1" stop-color="#D4537F"/></radialGradient></defs>'
         '<circle cx="120" cy="120" r="112" fill="url(#jg)"/><ellipse cx="82" cy="46" rx="34" ry="16" fill="#fff" opacity=".45" transform="rotate(-24 82 46)"/>'
         '<g id="ju-brow" stroke="#0E1A2B" stroke-width="9" stroke-linecap="round" fill="none"><path d="M58 60 Q78 48 98 58"/><path d="M142 58 Q162 48 182 60"/></g>'
         '<g id="ju-eyes" fill="#0E1A2B"><ellipse cx="80" cy="100" rx="13" ry="18"/><ellipse cx="160" cy="100" rx="13" ry="18"/><circle cx="85" cy="93" r="5" fill="#fff"/><circle cx="165" cy="93" r="5" fill="#fff"/></g>'
         '<g fill="none" stroke="#0E1A2B" stroke-width="8"><rect x="42" y="70" width="70" height="60" rx="20"/><rect x="128" y="70" width="70" height="60" rx="20"/><path d="M112 98h16"/></g>'
         + mouth_svg("ju", 120, 152) + '</svg>')

CSS = f"""
  #gl {{ position:absolute; left:0; top:0; width:1080px; height:1920px; }}
  .ch {{ position:absolute; left:0; top:0; width:0; height:0; will-change:transform; }} .ch svg {{ position:absolute; overflow:visible; filter:drop-shadow(0 10px 14px rgba(0,0,0,.5)); }}
  #pT svg {{ left:-150px; top:-360px; }} #pH svg {{ left:-120px; top:-240px; }}
  #doors {{ position:absolute; inset:0; overflow:hidden; }}
  #dl,#dr {{ position:absolute; top:0; width:50%; height:100%; background:linear-gradient(90deg,#5d6878,#aeb8c5 22%,#8793a3 55%,#c6ced8 80%,#6d7888); }} #dl {{ left:0; border-right:5px solid #1b222c; }} #dr {{ right:0; border-left:5px solid #1b222c; }}
  .top {{ position:absolute; left:0; top:0; width:1080px; height:640px; background:linear-gradient(180deg,rgba(5,8,14,.97) 0%,rgba(5,8,14,.9) 66%,rgba(5,8,14,0) 100%); }}
  .bot {{ position:absolute; left:0; top:1330px; width:1080px; height:590px; background:linear-gradient(180deg,rgba(5,8,14,0) 0%,rgba(5,8,14,.9) 24%,#05080e 60%); }}
"""


def swap(f, pairs):
    t = f.read_text(encoding="utf-8")
    for a, b in pairs:
        assert t.count(a) == 1, (f.name, t.count(a), a)
        t = t.replace(a, b)
    f.write_text(t, encoding="utf-8")


def build():
    a = ROOT / "assets"
    shutil.rmtree(ROOT / "compositions", ignore_errors=True)
    kit.durations(HERE, VOICED)
    shutil.copytree(HERE / "audio", a / "audio", dirs_exist_ok=True, ignore=shutil.ignore_patterns(kit.LINES_LOG, f"{len(LINES)}.mp3"))
    if IG:
        shutil.copy(HERE / f"audio/{len(LINES)}.mp3", a / f"audio/{len(LINES) - 1}.mp3")
        d = json.loads((a / "audio/durations.json").read_text()); d[str(len(LINES) - 1)] = round(S.dur(a / f"audio/{len(LINES) - 1}.mp3"), 3)
        (a / "audio/durations.json").write_text(json.dumps(d))
    dur = json.loads((a / "audio/durations.json").read_text(encoding="utf-8"))
    mouths, words, L, E, t = [], [], [], [], LEAD
    for i, ln in enumerate(LINES):
        txt = ln[1]
        for x, y in S.TTS_FIX.items():
            txt = txt.replace(x, y)
        m, syl = lipsync.track(txt, a / f"audio/{i}.mp3")
        mouths.append(m); words.append(syl)
        L.append(t); E.append(t + dur[str(i)]); t += dur[str(i)] + GAP
    total = round(t + .6, 3)   # 틀(S.build)과 같은 길이

    def at(i, kw):  # 실제 소리에서 그 낱말이 시작하는 시각
        return round(L[i] + words[i]["".join(s[0] for s in words[i]).index(kw)][1] / 30, 3)

    def endof(i, kw):
        s = "".join(w[0] for w in words[i])
        return L[i] + words[i][s.index(kw) + len(kw) - 1][2] / 30

    stop = round((endof(0, "담는다는데") + at(0, "환율")) / 2 - .02, 3)
    k = {"why": at(0, "왜"), "break": at(0, "못깨요"), "wide": at(1, "천오백"), "near": at(1, "천삼백") + .55, "hold": at(1, "버티"),
         "door": at(3, "대만") - .3, "surplus": at(3, "경상"), "grow": at(3, "십이퍼"),
         "drop": at(4, "잠깐"), "back": at(4, "제자리"), "sell": at(4, "외국인"), "gap": at(4, "미국과"),
         "home": L[5] - .3, "rate": at(6, "세번") - .5, "lesson": at(6, "그래도"), "conv": at(6, "원화로"),
         "vault": L[8] - .3, "amount": at(8, "천삼백"), "spring0": L[9] - .3, "spring": at(9, "천삼백십") - .3, "imp": at(9, "수입업체"), "over": at(9, "해외"),
         "cond": at(11, "조건은"), "need": at(12, "투자하려면"), "cons": at(12, "소비가"), "both": at(12, "둘다"),
         "inv": at(14, "설비"), "low": at(14, "일점일"), "wallet": at(14, "지갑"), "use": at(15, "번달러"), "keyin": at(15, "깨는"), "end": L[16], "cta": L[16] - .3, "sub": at(16, "팔로우" if IG else "구독"), "like": at(16, "좋아요")}
    heads = [[0, "대만은 이미 겪었다", C["red"]], [k["home"] + .3, "번 달러, 어디로 갔나?", "#1b63d6"], [L[10], "1,200원대 열쇠는 2개", "#c77700"], [k["cta"] + .25, "매일 리포트 하나, 쉽게", C["red"]]]
    eug = "자료: 유진투자증권 FX Weekly (2026.12.14)"
    notes = [[k["wide"] + .3, L[2], "올해 종가 최고 1,555.8원 · 12월 29일 오후 3시 30분 1,330.3원"],
             [k["surplus"], L[4], "대만 2010~24년 평균 12.1% → 2025년 1분기~2026년 3분기 평균 21.2%<br>동전 1개 = GDP의 약 1% · " + eug],
             [L[4] + .1, k["home"] + .2, "2024년 말 32.78 → 현재 33.04 · 생보사 환헤지 축소도 원인(대만 고유)<br>" + eug],
             [k["rate"], k["lesson"], "한국은행 2026년 3회 인상 · " + eug],
             [k["amount"], k["spring0"] + .2, "10월 말 기준 · 수출액 대비로는 1.2배(2020~25년 평균 1.5배)<br>" + eug],
             [k["spring"], L[10], "자료: 신한투자증권 Shinhan FX Check-up (2026.12.4)"],
             [k["cond"], L[13], "조건이 뒷받침될 경우의 전망 · " + eug],
             [k["inv"], L[15], "2026년 3분기 전년 대비 · 건설투자는 -0.7%<br>" + eug]]
    data = dict(high=HIGH, now=NOW, stop=stop, L=[round(x, 3) for x in L], E=[round(x, 3) for x in E], who=[x[0] for x in LINES], mouth=mouths, K=k, eye=dict(T=154, H=100), heads=heads, notes=[x[:2] for x in notes])

    def scene(*_):
        doors = [d for n in ("door", "home", "vault", "spring0") for d in ((k[n], "e_door"), (k[n] + .42, "e_ding"))]
        fx = doors + [(0, "e_hum"), (0, "e_fall"), (stop - .12, "e_brake"), (stop, "e_crash"), (k["break"], "e_locked"), (k["wide"], "whoosh"), (k["near"] - .6, "ping"), (k["hold"], "e_locked"),
              (L[2] + .55, "e_coins"), (k["surplus"] - .1, "pop"), (k["grow"] + .3, "e_coins"), (k["drop"], "whoosh"), (k["back"], "whoosh"), (k["back"] + .85, "e_locked"), (k["sell"], "pop"), (k["gap"], "pop"),
              (k["rate"], "pop"), (k["rate"] + .28, "pop"), (k["rate"] + .56, "pop"), (k["conv"], "sparkle"), (k["conv"] + .6, "e_locked"), (k["amount"], "e_coins"),
              (k["spring"] + .45, "e_boing"), (k["imp"], "pop"), (k["over"], "pop"), (L[11], "whoosh"), (k["cond"] + .4, "e_locked"), (k["need"], "pop"), (k["cons"] + .1, "pop"),
              (k["inv"], "pop"), (k["inv"] + .55, "e_click"), (k["low"], "e_locked"), (k["wallet"], "e_locked"), (k["use"], "sparkle"), (k["keyin"], "e_click"), (k["keyin"] + .1, "e_crash"),
              (k["cta"], "e_door"), (k["sub"] + .25, "e_click"), (k["sub"] + .3, "e_ding"), (k["like"] + .25, "e_click"), (k["like"] + .3, "sparkle")]
        return "", "", "", fx

    S.HERE = HERE
    S.SHORTS[SID] = dict(title="환율1300", head=HEAD, lines=LINES, lead=LEAD)
    S.FN[SID] = scene
    S.build(SID)
    sfx.make(a / "sfx", stop + .05, E[2] - L[2] - .3, total)
    shutil.copy(kit.HERE / "lib/three.global.js", a / "lib/three.global.js")
    js = (HERE / "scene3d.js").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False))
    if IG:
        js = js.replace("'구독중 ✓' : '구독'", "'팔로잉 ✓' : '팔로우'"); assert "팔로잉" in js
    (ROOT / "compositions/scene.html").write_text(f"""<template>
  <style>{S.CSS}{HEAD_CSS}{CSS}</style>
  <div id="root" data-composition-id="scene" data-width="1080" data-height="1920">
    <canvas id="gl" width="1080" height="1920"></canvas>
    <div id="pH" class="ch">{JURIN}</div>
    <div id="doors"><div id="dl"></div><div id="dr"></div></div>
    <div id="ctaSub"><i></i><b></b></div><div id="ctaLike"><i></i><svg width="120" height="120" viewBox="0 0 24 24" fill="#fff"><path d="M1 21h4V9H1zM23 10a2 2 0 0 0-2-2h-6.3l1-4.6v-.3c0-.4-.2-.8-.5-1.1L14.200 1 7.600 7.600A2 2 0 0 0 7 9v10a2 2 0 0 0 2 2h9c.8 0 1.500-.5 1.800-1.200l3-7.100c.1-.2.2-.5.2-.7z"/></svg><b>좋아요</b></div>
    <div class="bot"></div><div id="pT" class="ch">{hana()}</div><div class="top"></div>
    <div id="head" class="abs h">{HEAD}</div>
    {"".join(f'<div id="n{i}" class="note2">{x[2]}</div>' for i, x in enumerate(notes))}
    <style>#ctaSub,#ctaLike {{ position:absolute; opacity:0; color:#fff; font-weight:900; text-align:center; }} #ctaSub i,#ctaLike i {{ position:absolute; inset:0; border:12px solid #fff; border-radius:inherit; opacity:0; }}
      #ctaSub {{ left:190px; top:720px; width:700px; height:210px; border-radius:105px; font-size:112px; line-height:200px; box-shadow:0 16px 0 rgba(0,0,0,.35),0 30px 60px rgba(0,0,0,.45); }}
      #ctaLike {{ left:560px; top:1000px; width:250px; height:250px; border-radius:125px; box-shadow:0 14px 0 rgba(0,0,0,.35),0 26px 50px rgba(0,0,0,.45); }} #ctaLike svg {{ position:absolute; left:65px; top:32px; }} #ctaLike b {{ position:absolute; left:0; width:250px; top:158px; font-size:44px; line-height:56px; }}</style>
    <style>.note2 {{ position:absolute; left:0; width:1080px; top:1665px; text-align:center; font-size:29px; font-weight:700; color:#A9B7C9; opacity:0; }}</style>
  </div>
  <script>
    {{ {js}
    const tl = gsap.timeline({{ paused: true }}), o = {{ t: 0 }};
    tl.to(o, {{ t: {total}, duration: {total}, ease: 'none', onUpdate: () => draw(o.t) }}, 0);
    window.__timelines["scene"] = tl; }}
  </script>
</template>
""", encoding="utf-8")
    idx = ROOT / "index.html"
    h = idx.read_text(encoding="utf-8")
    h, n = re.subn(r'    <div id="cast".*?</div>\n', "", h)      # 인물은 3D 장면 안에서 그린다
    assert n == 1
    h = h.replace('<script src="assets/lib/gsap.min.js"></script>', '<script src="assets/lib/gsap.min.js"></script>\n    <script src="assets/lib/three.global.js"></script>')
    idx.write_text(h, encoding="utf-8")
    (ROOT / "compositions/cast.html").unlink()
    swap(ROOT / "compositions/captions.html", [("top:1190px", "top:1420px"), (".tx {", ".tx { word-break:keep-all;"), ("12%에서", '<span style="white-space:nowrap">12%에서</span>')])
    print("stop", stop, k, "total", total)


if __name__ == "__main__":
    kit.main(HERE, VOICED, build, ROOT)
