"""낙서풍(A)·카툰풍(B) 비교 샘플 — 같은 대사·박자, 그림만 다른 도입부 15초(2026-12-30). 운영자는 B 를 골랐다.

낙서풍은 전체 편을 만든 적이 없다. 명령은 ../kit.py (낙서 = a/, 카툰 = b/ 가 같이 만들어지고 snap·render 는 낙서).
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "assets/templates/haru-styles/kit.py").is_file()) / "assets/templates/haru-styles"))
import kit  # noqa: E402
from toon import INK, bgB, bill, cloche, erA, gungA, gungB, hanaA, hanaB, memo, put, tray  # noqa: E402

LINES = [["H", "나 응급실 안 가!"], ["T", "가야 됨. 심장일 수 있음."], ["H", "전에도 이러다 말았음."], ["T", "그래도 가야 됨."],
         ["H", "응급실 비쌈."], ["T", "음… 비싸긴 함."], ["H", "아무튼 안 감!"], ["T", "속쓰림이시군요, 고객님~"]]
DUR = kit.durations(HERE, LINES) if "tts" not in sys.argv else {str(i): 0 for i in range(len(LINES))}
TAIL = [.12, .15, .12, .65, .15, .75, .15, 1.9]      # 대사 뒤 몸개그 시간
L, E, t = [], [], .12
for i in range(8):
    L.append(round(t, 3)); t += DUR[str(i)]; E.append(round(t, 3)); t += TAIL[i]
TOTAL = round(t, 2)


def scenes(st):
    if st == "a":
        h, g = (lambda *a, x=600, y=690, s=760: put(hanaA(*a), "hana", x, y, s)), (lambda *a, x=60, y=690, s=760: put(gungA(*a), "gung", x, y, s))
        T = lambda i, x, y, c="", s=86: f'<div class="say" style="left:{x}px;top:{y}px;font-size:{s}px;{c}">{i}</div>'
        return [
            erA(620, 1010, .95) + g("no", "mad", x=70) + T("나 응급실 안 가!", 110, 520),
            h("doc", "stern", "point") + g("rest", "mad") + T("가야 됨.", 640, 470) + T("심장일 수 있음", 560, 580, "color:#E8323F", 76),
            memo("a") + g("rest", "smug", x=70) + T("전에도 이러다 말았음", 90, 560, "", 76),
            h("doc", "stern", "point") + g("rest", "smug") + T("그래도 가야 됨.", 520, 540, "", 78),
            g("point", "mad", x=70) + bill("a") + T("응급실 비쌈", 120, 540),
            h("doc", "worry", "worry") + g("rest", "smug") + T("…비싸긴 함", 600, 540, "", 78),
            put(gungA("no", "mad"), "gung", 130, 560, 1480) + T("아무튼 안 감!!!", 150, 440, "color:#E8323F", 120),
            put(hanaA("waiter", "smile", "tray"), "hana", 590, 690, 760) + tray(486, 850, 270, "a") + g("rest", "ok", x=20) + T("속쓰림이시군요,", 480, 440, "", 74) + T("고객님~", 660, 540, "color:#E8323F", 96)
            + '<div class="say note" style="left:60px;top:1480px;font-size:60px">↑ 땀은 처음 그대로</div>',
        ]
    h, g = (lambda *a, x=540, y=560, s=960: put(hanaB(*a), "hana", x, y, s)), (lambda *a, x=10, y=620, s=900: put(gungB(*a), "gung", x, y, s))
    return [
        bgB("er") + g("no", "mad", x=250, y=640, s=1020),
        bgB("er") + h("doc", "stern", "point") + g("rest", "mad"),
        bgB("yel") + g("rest", "smug", x=20, y=700, s=1100) + memo("b"),
        bgB("teal") + put(hanaB("doc", "stern", "point"), "hana", 170, 440, 1480),
        bgB("er") + g("point", "mad", x=0, y=640, s=1000) + bill("b"),
        bgB("teal") + put(hanaB("doc", "worry", "worry"), "hana", 170, 440, 1480),
        bgB("red") + put(gungB("no", "mad"), "gung", -90, 420, 2250),
        bgB("rest") + put(hanaB("waiter", "smile", "tray"), "hana", 520, 560, 960) + tray(394, 732, 320, "b") + g("rest", "ok", x=-40) + '<div class="note chip">땀은 처음 그대로</div>',
    ]


CAP = ["나 응급실 안 가!", "가야 됨. 심장일 수 있음.", "전에도 이러다 말았음.", "그래도 가야 됨.", "응급실 비쌈.", "…비싸긴 함.", "아무튼 안 감!", "속쓰림이시군요, 고객님~"]
CSS = {"a": """html,body{margin:0;background:#fff} #root{background:#fff}
.stage{position:absolute;inset:0;filter:url(#boil)} .say{position:absolute;font-weight:700;color:#17131A;white-space:nowrap;letter-spacing:-.02em;transform:rotate(-2deg)}
.memo{left:520px;top:700px;width:500px;height:424px} .bill{left:620px;top:640px;width:380px;height:608px} .note{color:#2B7FD0}
.src{position:absolute;left:0;width:1080px;text-align:center;top:250px;font-size:32px;color:#7A808A;font-weight:700} .src span{background:#fff;padding:6px 16px}""",
       "b": """html,body{margin:0;background:#16262F}
.stage{position:absolute;inset:0;overflow:hidden} .bg{position:absolute;left:0;top:0;width:1080px;height:1920px}
.memo{left:500px;top:400px;width:560px;height:474px} .bill{left:600px;top:590px;width:410px;height:656px}
.ttl{position:absolute;left:0;width:1080px;top:150px;text-align:center;font-size:86px;line-height:1.16;font-weight:900;color:#fff;letter-spacing:-.04em;-webkit-text-stroke:20px #17131A;paint-order:stroke fill}
.ttl b{color:#FFD23F}
.cap{position:absolute;left:0;width:1080px;top:1490px;text-align:center} .cap span{display:inline-block;padding:14px 34px;border-radius:22px;font-size:68px;font-weight:900;border:8px solid #17131A;letter-spacing:-.03em}
.cT span{background:#FFD23F;color:#17131A}.cH span{background:#4DA3FF;color:#fff}
.chip{position:absolute;left:70px;top:520px;background:#fff;border:8px solid #17131A;border-radius:20px;padding:12px 26px;font-size:46px;font-weight:900;color:#1E6FC4}
.src{position:absolute;left:0;width:1080px;text-align:center;top:1640px;font-size:30px;color:#fff;font-weight:700} .src span{background:rgba(23,19,26,.72);padding:8px 20px;border-radius:12px}"""}


def build(st):
    out = HERE / st
    shutil.rmtree(out, ignore_errors=True)
    for d in ("fonts", "lib", "sfx", "audio"):
        (out / "assets" / d).mkdir(parents=True)
    for f in ("Black", "Bold"):
        shutil.copy(kit.FONTS / f"Pretendard-{f}.otf", out / "assets/fonts")
    shutil.copy(kit.TOOLS / "korea-v3/assets/lib/gsap.min.js", out / "assets/lib")
    for i in range(8):
        shutil.copy(HERE / f"audio/{i}.mp3", out / "assets/audio")
    js = ["const tl=gsap.timeline({paused:true});"]
    html = ""
    S = scenes(st)
    for i, s in enumerate(S):
        a, z = (0 if i == 0 else L[i] - .05), (TOTAL if i == 7 else L[i + 1] - .05)
        who = "hana" if LINES[i][0] == "T" else "gung"
        cap = "" if st == "a" else f'<div class="cap c{LINES[i][0]}"><span>{CAP[i]}</span></div>'
        html += f'<div id="s{i}" class="stage" style="opacity:{1 if i == 0 else 0}">{s}{cap}</div>'
        js.append(f"tl.set('#s{i}',{{opacity:1}},{a:.3f});" + (f"tl.set('#s{i}',{{opacity:0}},{z:.3f});" if i < 7 else ""))
        js.append(f"tl.set('#s{i} .mo',{{opacity:0}},0);")
        t, op = L[i], True
        while t < E[i] - .04:       # 입 뻐끔
            js.append(f"tl.set('#s{i} .{who}>.head .mo',{{opacity:{int(op)}}},{t:.3f});tl.set('#s{i} .{who}>.head .mc',{{opacity:{int(not op)}}},{t:.3f});")
            t += .11; op = not op
        js.append(f"tl.set('#s{i} .{who}>.head .mo',{{opacity:0}},{E[i]:.3f});tl.set('#s{i} .{who}>.head .mc',{{opacity:1}},{E[i]:.3f});")
        n = max(1, round((E[i] - L[i]) / .2))
        amp = 9 if st == "b" else 6
        js.append(f"tl.fromTo('#s{i} .{who}',{{y:0,scaleY:1,transformOrigin:'50% 100%'}},{{y:-{amp},scaleY:1.018,duration:.1,repeat:{n * 2 - 1},yoyo:true,ease:'sine.inOut'}},{L[i]:.3f});")
        k = max(1, int((z - a) / .28))
        js.append(f"tl.fromTo('#s{i} .pain',{{opacity:1}},{{opacity:.25,duration:.14,repeat:{k * 2 - 1},yoyo:true}},{a:.3f});")
        js.append(f"tl.fromTo('#s{i} .sw',{{y:-6,opacity:1}},{{y:46,opacity:.55,duration:.5,stagger:.09,repeat:{max(0, int((z - a - .3) / .5) - 1)}}},{a:.3f});")
        js.append(f"tl.set('#s{i} .calm .pain,#s{i} .calm .sw',{{display:'none'}},0);tl.set('#s{i} .calm .mo',{{opacity:0}},0);")
        if i in (0, 6):
            org = "416 500" if st == "b" else "312 500"
            js.append(f"tl.fromTo('#s{i} .wag',{{rotation:-16,svgOrigin:'{org}'}},{{rotation:16,duration:.13,repeat:{int((z - a) / .13)},yoyo:true}},{a:.3f});")
        if st == "b" and i:
            js.append(f"tl.fromTo('#s{i} .cap span',{{scale:.7}},{{scale:1,duration:.16,ease:'back.out(2.5)'}},{a:.3f});")
            if i in (3, 5, 6):
                js.append(f"tl.fromTo('#s{i} .ch',{{scale:.93}},{{scale:1,duration:.2,ease:'back.out(2)'}},{a:.3f});" if i != 6 else f"tl.fromTo('#s6 .bg,#s6 .gung',{{x:-16}},{{x:16,duration:.05,repeat:{int((z - a) / .05)},yoyo:true}},{a:.3f});")
        if st == "a" and i == 6:
            js.append(f"tl.fromTo('#s6 .say',{{x:-9}},{{x:9,duration:.06,repeat:{int((z - a) / .06)},yoyo:true}},{a:.3f});")
    fall = "ease:'power2.in'"
    js.append(f"tl.to('#s3 .steth',{{y:300,rotation:50,duration:.42,{fall}}},{E[3] + .02:.3f});")       # 청진기 툭
    js.append("tl.set('#s5 .steth',{display:'none'},0);")
    js.append(f"tl.to('#s5 .coat',{{y:{225 if st == 'b' else 165},rotation:-9,scaleY:.35,duration:.45,{fall}}},{E[5] + .02:.3f});")   # 가운 스르륵
    js.append(f"tl.set('#s7 .card',{{opacity:0}},0);tl.to('#s7 .lid',{{y:-74,x:{-70 if st == 'b' else -60},rotation:-32,duration:.25,ease:'back.out(2)'}},{L[7] + .22:.3f});tl.set('#s7 .card',{{opacity:1}},{L[7] + .24:.3f});")
    js.append(f"tl.set('#s7 .note',{{opacity:0}},0);tl.set('#s7 .note',{{opacity:1}},{E[7] + .3:.3f});")
    js.append(f"tl.fromTo('#s2 .memo',{{scale:0,transformOrigin:'0% 100%'}},{{scale:1,duration:.22,ease:'back.out(2)'}},{L[2] + .12:.3f});tl.fromTo('#s4 .bill',{{y:-900}},{{y:0,duration:.25,ease:'bounce.out'}},{L[4] + .08:.3f});")
    if st == "a":
        for n in range(int(TOTAL / .2)):
            js.append(f"tl.set('#turb',{{attr:{{seed:{n % 4 + 1}}}}},{n * .2:.2f});")
    fx = [(0.03, "impact-bass-1", .5), (L[2] + .12, "pop", .45), (E[3] + .36, "click", .7), (L[4] + .1, "whoosh-short", .4), (E[5] + .08, "whoosh-short", .5),
          (L[6], "impact-bass-1", .6), (L[7] + .2, "sparkle", .5), (E[7] + .3, "pop", .45)]
    for n in {f[1] for f in fx}:
        shutil.copy(kit.TOOLS / f"korea-v3/assets/sfx/{n}.mp3", out / "assets/sfx")
    au = "".join(f'<audio id="vo{i}" class="clip" src="assets/audio/{i}.mp3" data-start="{L[i]}" data-duration="{DUR[str(i)]}" data-track-index="3" data-volume="1"></audio>' for i in range(8))
    au += "".join(f'<audio id="fx{i}" class="clip" src="assets/sfx/{n}.mp3" data-start="{t:.3f}" data-track-index="{10 + i}" data-volume="{v}"></audio>' for i, (t, n, v) in enumerate(fx))
    over = '<div class="src"><span>논문 사례를 바탕으로 한 재연 · Science(2026.12.24)</span></div>'
    if st == "b":
        over = '<div class="ttl">AI 의사한테 <b>안 간다고</b><br>계속 우겨 봤다</div>' + over
    defs = ('<svg width="0" height="0" style="position:absolute"><defs><filter id="boil" x="0" y="0" width="100%" height="100%"><feTurbulence id="turb" type="fractalNoise" baseFrequency=".018" numOctaves="2" seed="1" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="11"/></filter>'
            '<filter id="soft"><feGaussianBlur stdDeviation="7"/></filter></defs></svg>')
    (out / "index.html").write_text(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><script src="assets/lib/gsap.min.js"></script><style>
@font-face{{font-family:P;src:url("assets/fonts/Pretendard-Black.otf");font-weight:900}}@font-face{{font-family:P;src:url("assets/fonts/Pretendard-Bold.otf");font-weight:700}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:P;font-weight:900}} .ch{{position:absolute;overflow:visible}} svg text{{font-family:P;font-weight:900}} .steth,.coat,.lid,.sw{{transform-box:fill-box;transform-origin:50% 50%}}
{CSS[st]}</style></head><body><div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
{defs}{html}{over}{au}</div><script>{chr(10).join(js)}
window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;
if(location.hash)tl.seek(+location.hash.slice(1),false);</script></body></html>""", encoding="utf-8")


if __name__ == "__main__":
    kit.main(HERE, LINES, lambda: [build("a"), build("b")], HERE / "a")
