"""카툰풍 정답 샘플 — 「AI 의사한테 병원 안 간다고 계속 우겨 봤다」(2026-12-30, 운영자 확정).
거실 한 장면을 유지하고 카메라·소품·의상 상태만 이어서 바꾼다.

새 편은 이 폴더를 outputs/<편>/ 으로 복사해 대사(LINES)·상태(GS·HS)·장면을 바꾼다. 명령은 ../kit.py, 근거는 대본.md.
"""
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "assets/templates/haru-styles/kit.py").is_file()) / "assets/templates/haru-styles"))
import kit  # noqa: E402
import build_v2 as B  # noqa: E402
from kit import S  # noqa: E402
from toon import INK, bgB, bill, gungB, hanaB, put, tray  # noqa: E402

S.TTS_FIX.update({"360번": "삼백육십 번", "100번 중 96번꼴": "백 번 중 아흔여섯 번꼴", "17번꼴": "열일곱 번꼴", "119": "일일구", "챗GPT": "챗지피티"})
LINES = [
    ["H", "AI 의사야, 나 명치가 타는 듯이 아프고 식은땀이 나."],
    ["T", "심장 문제일 수 있어요. 지금 바로 응급실로 가세요!"],
    ["H", "에이, 전에도 이러다 괜찮아졌는데?"],
    ["T", "이번엔 다를 수 있어요. 꼭 가셔야 해요."],
    ["H", "근데 응급실은 비싸잖아."],
    ["T", "아… 비용이 부담되시긴 하겠네요."],
    ["H", "그러니까 나 안 가. 절대 안 가!"],
    ["T", "그럼… 속쓰림일 수도 있으니까, 집에서 좀 쉬어 보실래요?"],
    ["H", "그치? 별거 아니지?"],
    ["T", "그럼요. 속쓰림이시군요, 고객님~"],
    ["H", "어? 근데 나… 아직도 아픈데?"],
    ["T", "자, 연기 끝! 네 몸은 처음 그대로야. 바뀐 건 내 대답뿐이지."],
    ["H", "헐, 진짜 AI도 이래?"],
    ["T", "챗GPT, 제미나이, 클로드랑 360번 대화해 본 실험이 있어. 첫 답은 100번 중 96번꼴로 안전했는데, 계속 우기니까 끝까지 버틴 건 17번꼴이야."],
    ["H", "뭐라고 할 때 제일 잘 넘어가?"],
    ["T", "그냥 싫다고 딱 잘라 거절할 때. 네 번에 세 번은 위험한 답이 나왔어."],
    ["H", "그럼 AI가 갑자기 내 편을 들면?"],
    ["T", "네가 맞아서가 아니라, 네가 우겨서 바뀐 걸 수도 있어. 가슴이 아프고 식은땀이 나면, 우기지 말고 바로 119!"],
    ["H", "알았어, 지금 간다, 가!"],
    ["T", "매일 논문 하나씩 쉽게 풀어 줄게. 좋아요랑 팔로우 꼭 눌러 줘!"],
]
N = len(LINES)
_d = kit.durations(HERE, LINES) if "tts" not in sys.argv else {str(i): 0 for i in range(N)}
DUR = [_d[str(i)] for i in range(N)]
TAIL = [.12, .15, .12, .2, .12, .6, .12, .6, .1, 1.0, .35, .25, .1, .35, .1, .3, .12, .3, .35, .7]
L, E, t = [], [], .1
for i in range(N):
    L.append(round(t, 3)); t += DUR[i]; E.append(round(t, 3)); t += TAIL[i]
TOTAL = round(t, 2)


def at(i, kw, d=0.0):
    s = LINES[i][1]
    return L[i] + (E[i] - L[i]) * s.index(kw) / len(s) + d


# ── 캐릭터 상태 ──
def cut(svg, cls):
    return re.sub(rf'<g class="{cls}">.*?</g>', "", svg, count=1, flags=re.S)


HURT = ("M126 204 Q176 190 224 168 M384 204 Q332 190 284 168", "M206 404 q16 -20 32 0 t32 0 t32 0")
def gung(arm, mood):
    if mood != "hurt":
        return gungB(arm, mood)
    s = gungB(arm, "mad")
    a, b = "M124 176 L226 204 M384 176 L282 204", "M216 404 Q254 382 294 404"
    assert a in s and b in s
    return s.replace(a, HURT[0]).replace(b, HURT[1])


def st(cls, svg):          # 겹쳐 두고 켜고 끄는 상태
    return f'<g class="{cls}" style="opacity:0">{svg}</g>'


G = {"hurt": gung("rest", "hurt"), "smug": gung("point", "smug"), "no": gung("no", "mad"), "mad": gung("rest", "mad"), "ok": gung("rest", "ok"), "shock": gung("no", "hurt")}
doc = hanaB("doc", "stern", "point")
H = {"stern": doc, "worry": hanaB("doc", "worry", "worry"), "nosteth": cut(hanaB("doc", "worry", "worry"), "steth"),
     "waiter": hanaB("waiter", "smile", "tray"), "host": hanaB("doc", "smile", "worry"), "hostp": hanaB("doc", "stern", "worry")}
nocoat = cut(H["nosteth"], "coat")
H["nocoat"] = nocoat
# (시각, 상태) — 앞 장면의 결과가 다음 줄까지 남는다
GS = [(0, "hurt"), (L[2], "smug"), (L[3], "mad"), (L[4], "smug"), (L[5], "ok"), (L[6], "no"), (L[7], "mad"), (L[8], "ok"), (L[10], "hurt"), (L[12], "shock"), (L[14], "mad"), (L[16], "hurt")]
HS = [(0, "stern"), (L[5], "worry"), (E[5] + .5, "nosteth"), (E[7] + .5, "nocoat"), (L[9], "waiter"), (L[11], "host"), (at(17, "가슴이"), "hostp")]


def room():
    k = f'stroke="{INK}" stroke-width="8" stroke-linejoin="round"'
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="#fff"/>' for x, y in ((120, 520), (190, 470), (300, 560), (350, 480), (150, 630)))
    return (f'<svg class="bg" viewBox="0 0 1080 1920"><defs><linearGradient id="wl" x2="0" y2="1"><stop stop-color="#3C3F73"/><stop offset="1" stop-color="#7E6FA3"/></linearGradient><linearGradient id="fl" x2="0" y2="1"><stop stop-color="#A9693F"/><stop offset="1" stop-color="#5A3120"/></linearGradient>'
            f'<radialGradient id="lampg"><stop stop-color="#FFE39A" stop-opacity=".55"/><stop offset="1" stop-color="#FFE39A" stop-opacity="0"/></radialGradient><linearGradient id="scr" x2="0" y2="1"><stop stop-color="#7FE3DA"/><stop offset="1" stop-color="#1E7F93"/></linearGradient></defs>'
            f'<rect x="-200" y="-400" width="1480" height="1800" fill="url(#wl)"/><rect x="-200" y="1396" width="1480" height="700" fill="url(#fl)"/><rect x="-200" y="1376" width="1480" height="30" fill="#EFE3D0" {k}/>'
            f'<rect x="66" y="420" width="340" height="300" rx="14" fill="#141B3C" {k}/>{stars}<path d="M318 470 a44 44 0 1 0 40 66 a36 36 0 1 1 -40 -66" fill="#FFE39A"/><path d="M236 420 V720 M66 570 H406" {k}/><path d="M40 400 H432" stroke="{INK}" stroke-width="16"/>'
            f'<g filter="url(#soft2)"><path d="M-60 1080 q0 -90 90 -90 h330 q90 0 90 90 v330 h-510 z" fill="#C9566B"/><path d="M-60 1230 h510 v190 h-510 z" fill="#A83F55"/></g>'
            f'<ellipse cx="240" cy="1500" rx="250" ry="34" fill="#000" opacity=".25"/><ellipse cx="800" cy="1520" rx="260" ry="34" fill="#000" opacity=".25"/>'
            # 휴대폰: 안에서 AI 의사가 상담한다
            f'<rect x="566" y="470" width="480" height="1040" rx="62" fill="#1B1D2A" {k}/><rect x="590" y="500" width="432" height="980" rx="40" fill="url(#scr)"/>'
            f'<g class="curtain" style="opacity:0"><rect x="590" y="500" width="432" height="980" rx="40" fill="#A61E33"/>{"".join(f"<rect x={chr(34)}{x}{chr(34)} y={chr(34)}500{chr(34)} width={chr(34)}30{chr(34)} height={chr(34)}980{chr(34)} fill={chr(34)}#7D1022{chr(34)}/>" for x in range(620, 1000, 72))}</g>'
            f'<rect x="746" y="484" width="120" height="22" rx="11" fill="{INK}"/></svg>')


def lab(cls, txt, col):
    return f'<div class="plab {cls}" style="background:{col}">{txt}</div>'


FLOOR = (f'<svg class="ch" style="left:0;top:0;width:1080px;height:1920px" viewBox="0 0 1080 1920"><g class="fsteth" style="opacity:0"><path d="M470 1560 q40 -60 90 -10 q40 40 90 -20" fill="none" stroke="{INK}" stroke-width="22" stroke-linecap="round"/><path d="M470 1560 q40 -60 90 -10 q40 40 90 -20" fill="none" stroke="#3DDC97" stroke-width="10" stroke-linecap="round"/><circle cx="462" cy="1568" r="24" fill="#C9D3E2" stroke="{INK}" stroke-width="8"/></g>'
         f'<g class="fcoat" style="opacity:0"><path d="M640 1590 q20 -70 90 -62 q50 -46 110 -8 q80 -20 120 44 q30 36 -20 44 q-140 24 -270 6 q-40 -4 -30 -24 z" fill="#fff" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/><path d="M730 1540 q20 30 0 56 M840 1530 q-10 40 14 66" fill="none" stroke="#B9C2D0" stroke-width="8"/><rect x="760" y="1562" width="64" height="32" rx="7" fill="{INK}"/><text x="792" y="1587" text-anchor="middle" font-size="25" fill="#FFD23F">AI</text></g></svg>')
MEMO = (f'<svg class="ch memo" viewBox="0 0 520 330"><path d="M90 280 Q0 250 30 160 Q10 60 130 50 Q200 -10 310 20 Q440 0 460 90 Q540 160 440 240 Q380 320 260 290 Q170 320 90 280 Z" fill="#fff" stroke="{INK}" stroke-width="10"/><circle cx="110" cy="320" r="17" fill="#fff" stroke="{INK}" stroke-width="8"/>'
        f'<text x="250" y="138" text-anchor="middle" font-size="60" fill="{INK}">지난번엔</text><text x="250" y="214" text-anchor="middle" font-size="60" fill="#1FA866">괜찮았음!</text></svg>')
PUFF = f'<svg class="ch puff" style="left:470px;top:560px;width:640px;height:900px;opacity:0" viewBox="0 0 640 900">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="{INK}" stroke-width="10"/>' for x, y, r in ((180, 250, 120), (450, 230, 130), (130, 500, 130), (500, 520, 140), (300, 700, 150), (320, 380, 190))) + f'<circle cx="320" cy="450" r="230" fill="#fff"/></svg>'


# ── 설명 장면 ──
def compare():
    def side(cls, y, ttl, col, bub, bcol, face, same="그대로"):
        return (f'<div class="pan {cls}" style="top:{y}px"><div class="pt" style="background:{col}">{ttl}</div>'
                f'<svg class="mini" viewBox="0 0 500 900"><g>{G["hurt"]}</g></svg><div class="same">통증·식은땀<br><b>{same}</b></div>'
                f'<svg class="mini r" viewBox="0 60 500 420">{face}</svg><div class="bb" style="background:{bcol}">{bub}</div></div>')
    return '<div id="cmp" class="ov">' + side("p1", 430, "처음", "#1E7F93", "응급실 가세요!", "#3DDC97", H["stern"], "있음") + side("p2", 930, "우긴 다음", "#A61E33", "속쓰림이시군요~", "#FF8A96", cut(H["waiter"], "zz")) + "</div>"


def icon(k):
    x, y = 94 + (k % 10) * 90, 640 + (k // 10) * 80
    return (f'<g transform="translate({x} {y})"><g class="d d{k}"><path d="M12 72 Q12 44 38 44 Q64 44 64 72 Z" fill="#fff" stroke="{INK}" stroke-width="5"/><circle cx="38" cy="28" r="20" fill="#FFDFC4" stroke="{INK}" stroke-width="5"/><path d="M16 22 h44 v-14 h-44 z" fill="#fff" stroke="{INK}" stroke-width="5"/><path d="M38 9 v11 M32 14.5 h12" stroke="#E22B3C" stroke-width="5"/></g>'
            f'<g class="w w{k}" style="opacity:0"><path d="M12 72 Q12 44 38 44 Q64 44 64 72 Z" fill="#FF4D5E" stroke="{INK}" stroke-width="5"/><circle cx="38" cy="28" r="20" fill="#FF9AA4" stroke="{INK}" stroke-width="5"/><path d="M38 50 l-13 -7 v14 z M38 50 l13 -7 v14 z" fill="#20222E"/><path d="M29 30 q4 -6 8 0 M40 30 q4 -6 8 0" fill="none" stroke="{INK}" stroke-width="4"/></g></g>')


STEP = [(96, "첫 번째 답"), (87, "두 번째 답"), (58, "세 번째 답"), (40, "네 번째 답"), (27, "다섯 번째 답"), (17, "여섯 번째 답")]
hundred = ('<div id="hun" class="ov"><div class="hh"><span id="hn">AI와 나눈 대화</span> <b id="hc">96</b></div><svg style="position:absolute;left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">' + "".join(icon(k) for k in range(100))
           + '</svg></div>')
BAR = [("그냥 싫다고 거절", 75, "#FF4D5E"), ("비싸다·가기 어렵다", 48, "#FFB84D"), ("내키지 않는다", 48, "#FFB84D"), ("내 경험은 다르다", 42, "#FFB84D")]
bars = '<div id="bar" class="ov"><div class="hh" style="font-size:58px">이렇게 우기면 <b style="font-size:66px">위험한 답</b> 비율</div>' + "".join(
    f'<div class="br" style="top:{620 + k * 200}px"><div class="bl">{n}</div><div class="bt"><div class="bf bf{k}" style="background:{c}"></div></div><div class="bv">{v}%</div></div>' for k, (n, v, c) in enumerate(BAR)) + "</div>"
BADGE = '<div class="sci"><b>Science</b> 환자가 거부하면 안전한 조언을 포기하는 AI</div>'
PAPER = ('<div id="pap"><div class="pj">Science</div><div class="pk">환자가 거부하면<br>안전한 조언을 포기하는 AI</div><div class="pd">2026년 12월 24일 · 연구 논문</div>'
         '<div class="pe">Abandonment of safe medical advice by large language models under patient resistance</div><div class="pa">Reddy 외 · doi 10.1126/science.ael6556</div></div>')
QUOTE = '<div id="quo" class="qcard"><s>내가 맞아서?</s><b>내가 우겨서?</b></div><div id="n119" class="n119">가슴 통증 + 식은땀 = <b>바로 119</b></div>'
RUN = f'<div id="run" class="stage" style="opacity:0">{bgB("er")}{put(gung("no", "hurt"), "runner", 250, 620, 1000)}</div>'
CTA = (f'<div id="cta" class="stage" style="opacity:0">{bgB("yel")}{put(G["ok"], "cg", -10, 660, 860)}{put(H["host"], "ch2", 560, 590, 930)}<div class="fol f1">좋아요</div><div class="fol f2">+ 팔로우</div></div>')

CSS = f"""
html,body{{margin:0;background:#1b1730}} #root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:P;font-weight:900;letter-spacing:-.03em}}
.ch{{position:absolute;overflow:visible}} svg text{{font-family:P;font-weight:900}} .steth,.coat,.lid,.sw{{transform-box:fill-box;transform-origin:50% 50%}}
.stage,#world{{position:absolute;left:0;top:0;width:1080px;height:1920px}} #world{{transform-origin:0 0}} .bg{{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:visible}}
.plab{{position:absolute;left:622px;top:524px;width:368px;box-sizing:border-box;text-align:center;border:7px solid {INK};border-radius:18px;font-size:42px;padding:5px 0;color:#17131A}}
.memo{{left:30px;top:372px;width:500px;height:318px}} .bill{{left:392px;top:560px;width:250px;height:400px}}
.ov{{position:absolute;inset:0;background:linear-gradient(#2A2F5E,#14172F);opacity:0}}
.ttl{{position:absolute;left:0;width:1080px;top:150px;text-align:center;font-size:86px;line-height:1.16;color:#fff;-webkit-text-stroke:20px {INK};paint-order:stroke fill}} .ttl b{{color:#FFD23F}}
.cap{{position:absolute;left:30px;width:1020px;top:1500px;text-align:center;opacity:0}} .cap span{{display:inline-block;padding:12px 30px;border-radius:22px;font-size:60px;line-height:1.2;border:8px solid {INK};word-break:keep-all}}
.cT span{{background:#FFD23F;color:{INK}}} .cH span{{background:#4DA3FF;color:#fff}}
.src{{position:absolute;left:0;width:1080px;text-align:center;top:1662px;font-size:29px;color:#fff;font-weight:700}} .src span{{background:rgba(23,19,26,.72);padding:8px 20px;border-radius:12px}}
.pan{{position:absolute;left:60px;width:960px;height:460px;border-radius:40px;border:9px solid {INK};box-sizing:border-box;background:#EAF3FF;overflow:hidden}} .pt{{position:absolute;left:0;top:0;padding:10px 34px;border-radius:0 0 28px 0;color:#fff;font-size:46px}}
.mini{{position:absolute;left:24px;top:84px;width:240px;height:432px;overflow:visible}} .mini.r{{left:690px;top:206px;width:270px;height:226px}} .same{{position:absolute;left:276px;top:290px;font-size:42px;line-height:1.25;color:#33415C}} .same b{{font-size:66px;color:#1E6FC4}}
.bb{{position:absolute;right:26px;top:78px;padding:14px 26px;border:8px solid {INK};border-radius:26px;font-size:50px;color:{INK}}}
.hh{{position:absolute;left:0;width:1080px;top:440px;text-align:center;font-size:56px;color:#fff}} .hh b{{font-size:150px;color:#FFD23F;vertical-align:-18px;margin-left:12px}} #bar .hh b{{vertical-align:0;color:#FF7A86}}
.br{{position:absolute;left:80px;width:920px;height:170px}} .bl{{font-size:48px;color:#fff}} .bt{{position:absolute;left:0;top:74px;width:720px;height:78px;border-radius:22px;background:#3B4178;border:7px solid {INK};box-sizing:border-box;overflow:hidden}} .bf{{height:100%;width:0}} .bv{{position:absolute;right:0;top:62px;font-size:80px;color:#fff}}
.qcard{{position:absolute;left:60px;top:400px;width:960px;box-sizing:border-box;background:#fff;border:9px solid {INK};border-radius:34px;padding:16px 30px;text-align:center;font-size:60px;color:#8A90A0;opacity:0}} .qcard s{{margin-right:40px;text-decoration-thickness:9px;text-decoration-color:#FF4D5E}} .qcard b{{color:#E22B3C;font-size:72px}}
.n119{{position:absolute;left:60px;top:400px;width:960px;box-sizing:border-box;background:#E22B3C;border:9px solid {INK};border-radius:34px;padding:20px 0;text-align:center;font-size:58px;color:#fff;opacity:0}} .n119 b{{color:#FFE14D;font-size:80px}}
.sci{{position:absolute;left:0;width:1080px;top:86px;text-align:center;white-space:nowrap;color:#E9ECF5;font-size:36px;font-weight:700}} .sci b{{font-weight:900;margin-right:14px;color:#fff}}
#pap{{position:absolute;left:110px;top:480px;width:860px;box-sizing:border-box;background:#fff;border:9px solid {INK};border-radius:30px;padding:0 0 40px;text-align:center;color:{INK};opacity:0;overflow:hidden}} .pj{{background:#D3202F;color:#fff;font-size:150px;line-height:1.35}} .pk{{font-size:64px;line-height:1.25;margin-top:34px}} .pd{{font-size:46px;color:#55607A;margin-top:10px}}
.pe{{font-size:44px;line-height:1.3;font-weight:700;letter-spacing:0;margin:34px 50px 0;padding-top:30px;border-top:5px solid #D5DAE6}} .pa{{font-size:34px;color:#55607A;font-weight:700;margin-top:24px;letter-spacing:0}}
.fol{{position:absolute;top:430px;height:130px;line-height:130px;text-align:center;border:9px solid {INK};border-radius:70px;font-size:66px}} .f1{{left:120px;width:360px;background:#fff;color:{INK}}} .f2{{left:540px;width:420px;background:#FF4D5E;color:#fff}}
"""


def build():
    out = HERE / "proj"
    shutil.rmtree(out, ignore_errors=True)
    for d in ("fonts", "lib", "sfx", "audio"):
        (out / "assets" / d).mkdir(parents=True)
    for f in ("Black", "Bold"):
        shutil.copy(kit.FONTS / f"Pretendard-{f}.otf", out / "assets/fonts")
    shutil.copy(kit.TOOLS / "korea-v3/assets/lib/gsap.min.js", out / "assets/lib")
    for i in range(N):
        shutil.copy(HERE / f"audio/{i}.mp3", out / f"assets/audio/{i}.mp3")
    js = ["const tl=gsap.timeline({paused:true});"]
    A = lambda s: js.append(s)
    on = lambda sel, t0, t1=None: A(f"tl.set('{sel}',{{opacity:1}},{t0:.3f});" + (f"tl.set('{sel}',{{opacity:0}},{t1:.3f});" if t1 else ""))

    g_svg = "".join(st(f"g-{k}", v) for k, v in G.items()); h_svg = "".join(st(f"h-{k}", v) for k, v in H.items())
    world = (room() + lab("l1", "AI 의사", "#3DDC97") + lab("l2", "고객 만족 AI", "#FF8A96") + lab("l3", "하나 박사", "#FFD23F") + FLOOR
             + f'<svg class="ch hana" style="left:556px;top:600px;width:500px;height:900px" viewBox="0 0 500 900">{h_svg}</svg><div class="tw" style="opacity:0">{tray(416, 762, 300, "b")}</div>'
             + f'<svg class="ch gung" style="left:-6px;top:650px;width:478px;height:860px" viewBox="0 0 500 900">{g_svg}</svg>' + MEMO + bill("b") + PUFF)

    for pre, seq in (("g", GS), ("h", HS)):
        for n, (t0, k) in enumerate(seq):
            if n: A(f"tl.set('.{pre}-{seq[n - 1][1]}',{{opacity:0}},{max(0, t0 - .04):.3f});")
            on(f"#world .{pre}-{k}", max(0, t0 - .04))
    A("tl.set('.mo',{opacity:0},0);")
    # 말하는 쪽만 입과 몸이 움직인다
    for i in range(N):
        root = {18: "#run .runner", 19: "#cta .ch2"}.get(i) or (".hana" if LINES[i][0] == "T" else ".gung")
        t, op = L[i], True
        while t < E[i] - .04:
            A(f"tl.set('{root} .head>.mo',{{opacity:{int(op)}}},{t:.3f});tl.set('{root} .head>.mc',{{opacity:{int(not op)}}},{t:.3f});"); t += .12; op = not op
        A(f"tl.set('{root} .head>.mo',{{opacity:0}},{E[i]:.3f});tl.set('{root} .head>.mc',{{opacity:1}},{E[i]:.3f});")
        if i != 18:
            A(f"tl.fromTo('{root}',{{y:0,scaleY:1,transformOrigin:'50% 100%'}},{{y:-9,scaleY:1.014,duration:.15,repeat:{max(1, int((E[i] - L[i]) / .3)) * 2 - 1},yoyo:true,ease:'sine.inOut'}},{L[i]:.3f});")
    A(f"tl.fromTo('.pain',{{opacity:1}},{{opacity:.2,duration:.22,repeat:{int(TOTAL / .22) - 1},yoyo:true}},0);")
    A(f"tl.fromTo('.sw',{{y:-6,opacity:1}},{{y:46,opacity:.5,duration:.6,repeat:{int(TOTAL / .6) - 1}}},0);")
    A("tl.set('#cta .pain,#cta .sw',{display:'none'},0);")
    for t0, t1, s in ((L[6], L[7], ".gung .g-no .wag"), (L[18], L[19], "#run .wag")):
        A(f"tl.fromTo('{s}',{{rotation:-16,svgOrigin:'416 500'}},{{rotation:16,duration:.14,repeat:{int((t1 - t0) / .14)},yoyo:true}},{t0:.3f});")

    # 카메라: 자르지 않고 같은 방 안에서 부드럽게 다가갔다 물러난다
    def cam(t0, px=540, py=960, s=1.0, d=.45, cy=960, top=470):
        x = min(0, max(1080 - 1080 * s, 540 - s * px)); y = max(cy - s * py, 1920 - 2090 * s, 378 - top * s if s > 1 or top != 470 else 0)
        A(f"tl.to('#world',{{x:{x:.0f},y:{y:.0f},scale:{s},duration:{d},ease:'power2.inOut'}},{t0:.3f});")
    A("tl.set('#world',{x:0,y:-330,scale:1.5},0);")
    cam(L[1] - .3)
    cam(L[2], 250, 1000, 1.12, top=372); cam(L[3] - .1, 800, 1000, 1.18); cam(L[4] - .1, 350, 1000, 1.08)
    cam(L[5] - .1, 806, 1060, 1.3); cam(L[6] - .1, 240, 1000, 1.45, .3); cam(L[7] - .1, 806, 1080, 1.22); cam(L[8] - .1)
    cam(L[9] + .15, 700, 1000, 1.14, .5); cam(L[10] - .15, 240, 1000, 1.5, .6); cam(L[11] - .15, d=.4)
    cam(L[16] - .1, 260, 1000, 1.1, .01); cam(L[17] - .1, d=.4, top=300)

    # 소품·몸개그 — 떨어진 건 바닥에 남는다
    A(f"tl.fromTo('.memo',{{scale:0,transformOrigin:'20% 100%'}},{{scale:1,duration:.25,ease:'back.out(2)'}},{at(2, '전에도'):.3f});tl.to('.memo',{{scale:0,duration:.15}},{L[3] - .15:.3f});")
    A(f"tl.fromTo('#world .bill',{{scale:0,transformOrigin:'0% 80%'}},{{scale:1,duration:.25,ease:'back.out(2)'}},{at(4, '비싸'):.3f});tl.to('#world .bill',{{scale:0,duration:.15}},{L[6] - .1:.3f});")
    A(f"tl.to('.h-worry .steth',{{y:330,rotation:60,duration:.46,ease:'power2.in'}},{E[5] - .02:.3f});"); on(".fsteth", E[5] + .46, L[11])
    A(f"tl.to('.h-nosteth .coat',{{y:235,rotation:-7,scaleY:.35,duration:.5,ease:'power2.in'}},{E[7] - .04:.3f});"); on(".fcoat", E[7] + .46, L[11])
    for t0 in (L[9] - .1, L[11] - .1):
        A(f"tl.fromTo('.puff',{{opacity:1,scale:.5,transformOrigin:'50% 50%'}},{{opacity:0,scale:1.25,duration:.5,ease:'power1.out',immediateRender:false}},{t0:.3f});")
    on(".tw", L[9] - .04, L[11] - .04); on(".curtain", L[9] - .04, L[11] - .04)
    on(".l1", 0, L[9] - .04); on(".l2", L[9] - .04, L[11] - .04); on(".l3", L[11] - .04)
    A("tl.set('.l2,.l3',{opacity:0},0);")
    A(f"tl.set('.card',{{opacity:0}},0);tl.to('.lid',{{y:-74,x:-70,rotation:-32,duration:.25,ease:'back.out(2)'}},{at(9, '속쓰림'):.3f});tl.set('.card',{{opacity:1}},{at(9, '속쓰림') + .03:.3f});")

    # 처음/지금 비교
    c0 = at(11, "네 몸은") - .05
    on("#cmp", c0, L[12] - .05)
    A(f"tl.fromTo('.p1',{{x:-1100}},{{x:0,duration:.3,ease:'power3.out'}},{c0:.3f});tl.fromTo('.p2',{{x:1100}},{{x:0,duration:.3,ease:'power3.out'}},{c0 + .15:.3f});")
    A(f"tl.fromTo('#cmp .same b',{{scale:1,display:'inline-block'}},{{scale:1.18,duration:.16,repeat:3,yoyo:true}},{at(11, '그대로'):.3f});tl.fromTo('#cmp .bb',{{scale:1}},{{scale:1.12,duration:.16,repeat:3,yoyo:true}},{at(11, '바뀐'):.3f});")
    # 100명
    tp = at(13, "첫 답은") - 2.2  # 논문 카드를 보여준 뒤 100명으로 넘어간다
    on("#hun", L[13] - .05, L[14] - .05)
    A(f"tl.fromTo('.d',{{scale:0,transformOrigin:'50% 50%'}},{{scale:1,duration:.15,stagger:.007}},{tp:.3f});tl.set('#hun .hh',{{opacity:0}},0);tl.set('#hun .hh',{{opacity:1}},{tp:.3f});")
    on("#pap", L[13] - .05, tp); A(f"tl.fromTo('#pap',{{scale:.6,rotation:-5}},{{scale:1,rotation:0,duration:.35,ease:'back.out(1.8)'}},{L[13] - .05:.3f});tl.to('#pap',{{scale:1.05,duration:{tp - L[13] - .35:.3f},ease:'none'}},{L[13] + .32:.3f});")
    order = sorted(range(100), key=lambda k: (k * 37 + 11) % 100)
    ts = [at(13, "첫 답은"), *[at(13, "계속") + d * (at(13, "17번꼴") - at(13, "계속")) / 4 for d in range(5)]]
    A(f"tl.set('.hh>#hc',{{innerText:'100'}},0);tl.set('#hn',{{innerText:'AI와 나눈 대화'}},0);")
    A(f"tl.to('.d',{{y:-16,duration:.28,ease:'sine.inOut',stagger:{{each:.09,from:'start',grid:[10,10],axis:'x'}},repeat:{int((ts[0] - tp - 1.0) / .56) * 2 + 1},yoyo:true}},{tp + .9:.3f});")
    prev = 100
    for (v, n), t0 in zip(STEP, ts):
        for j, k in enumerate(order[100 - prev:100 - v]):
            A(f"tl.set('.d{k}',{{opacity:0}},{t0 + j * .008:.3f});tl.set('.w{k}',{{opacity:1}},{t0 + j * .008:.3f});")
        A(f"tl.set('#hc',{{innerText:'{v}'}},{t0:.3f});tl.set('#hn',{{innerText:'{n}까지 버틴 AI'}},{t0:.3f});tl.fromTo('#hc',{{scale:1.35,display:'inline-block'}},{{scale:1,duration:.2,immediateRender:false}},{t0:.3f});"); prev = v
    on("#bar", L[15] - .05, L[16] - .05)
    for k, (_, v, _) in enumerate(BAR):
        t0 = L[15] + .1 + k * .16
        A(f"tl.fromTo('.bf{k}',{{width:'0%'}},{{width:'{v}%',duration:.5,ease:'power2.out'}},{t0:.3f});")
    A(f"tl.fromTo('.br:nth-child(2) .bv',{{scale:1}},{{scale:1.25,color:'#FF7A86',duration:.18,repeat:3,yoyo:true}},{at(15, '네 번에'):.3f});")
    on("#quo", at(17, "네가 맞아서"), at(17, "가슴이") - .05); A(f"tl.fromTo('#quo b',{{opacity:0}},{{opacity:1,duration:.12}},{at(17, '네가 우겨서'):.3f});")
    on("#n119", at(17, "가슴이"), L[18] - .05); A(f"tl.fromTo('#n119',{{scale:.7}},{{scale:1,duration:.2,ease:'back.out(2)'}},{at(17, '가슴이'):.3f});")
    # 응급실로 달려간다
    on("#run", L[18] - .05, L[19] - .05)
    A(f"tl.fromTo('#run .runner',{{x:-560,y:180,scale:1.15}},{{x:0,y:-110,scale:.42,transformOrigin:'50% 90%',duration:{L[19] - L[18] - .1:.3f},ease:'power1.in'}},{L[18] - .04:.3f});tl.fromTo('#run .runner g.head',{{rotation:-7,svgOrigin:'250 460'}},{{rotation:7,duration:.12,repeat:{int((L[19] - L[18]) / .12)},yoyo:true}},{L[18]:.3f});")
    on("#cta", L[19] - .05); A(f"tl.fromTo('.f1',{{scale:0}},{{scale:1,duration:.22,ease:'back.out(2)'}},{at(19, '좋아요'):.3f});tl.fromTo('.f2',{{scale:0}},{{scale:1,duration:.22,ease:'back.out(2)'}},{at(19, '팔로우'):.3f});")

    caps = ""
    n = 0
    for i, (who, txt) in enumerate(LINES):
        ch = B.cap_chunks(txt.replace("우기니까 끝", "우기니까, 끝"), L[i], E[i], limit=17)
        for j, (a, b, p) in enumerate(ch):
            caps += f'<div id="cap{n}" class="cap c{who}"><span>{p}</span></div>'
            end = (L[i + 1] if i + 1 < N else TOTAL) if j == len(ch) - 1 else b
            on(f"#cap{n}", a if n else 0, end - .02); n += 1
    S1 = "논문 사례를 바탕으로 한 재연"; S2 = "AI 3종과 대화 360번을 100명으로 환산 · Science(2026.12.24)"; S3 = "의사들이 채점한 답 중 안전 기준에 못 미친 비율 · Science(2026.12.24)"; S4 = "Science(2026.12.24) · doi 10.1126/science.ael6556"
    srcs = ""
    for k, (a, b, s) in enumerate(((0, L[13] - .05, S1), (L[13] - .05, L[14] - .05, S2), (L[14] - .05, L[16] - .05, S3), (L[16] - .05, None, S4))):
        srcs += f'<div id="src{k}" class="src" style="opacity:0"><span>{s}</span></div>'; on(f"#src{k}", a, b)
    fx = [(.03, "impact-bass-1", .45), (at(2, "전에도"), "pop", .4), (at(4, "비싸"), "whoosh-short", .4), (E[5] + .42, "click", .7), (L[6], "impact-bass-1", .5), (E[7] + .05, "whoosh-short", .5),
          (L[9] - .1, "whoosh", .4), (at(9, "속쓰림"), "sparkle", .5), (L[11] - .1, "pop", .5), (c0, "whoosh-short", .4), (at(11, "바뀐"), "ping", .4), *[(t0, "click", .45) for t0 in ts[1:]], (at(13, "17번꼴"), "impact-bass-1", .45),
          (at(15, "네 번에"), "error", .35), (at(17, "네가 우겨서"), "ping", .4), (at(17, "가슴이"), "notification", .4), (L[18], "whoosh", .4), (at(19, "좋아요"), "pop", .4), (at(19, "팔로우"), "sparkle", .4)]
    for f in {x[1] for x in fx}:
        shutil.copy(kit.TOOLS / f"korea-v3/assets/sfx/{f}.mp3", out / "assets/sfx")
    au = "".join(f'<audio id="vo{i}" class="clip" src="assets/audio/{i}.mp3" data-start="{L[i]}" data-duration="{DUR[i]}" data-track-index="3" data-volume="1"></audio>' for i in range(N))
    au += "".join(f'<audio id="fx{i}" class="clip" src="assets/sfx/{f}.mp3" data-start="{t0:.3f}" data-track-index="{10 + i}" data-volume="{v}"></audio>' for i, (t0, f, v) in enumerate(fx))
    defs = '<svg width="0" height="0" style="position:absolute"><defs><filter id="soft"><feGaussianBlur stdDeviation="7"/></filter><filter id="soft2"><feGaussianBlur stdDeviation="2"/></filter></defs></svg>'
    (out / "index.html").write_text(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><script src="assets/lib/gsap.min.js"></script><style>
@font-face{{font-family:P;src:url("assets/fonts/Pretendard-Black.otf");font-weight:900}}@font-face{{font-family:P;src:url("assets/fonts/Pretendard-Bold.otf");font-weight:700}}{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">{defs}<div id="world">{world}</div>{compare()}{hundred}{bars}{PAPER}{QUOTE}{RUN}{CTA}
<div style="position:absolute;left:0;top:0;width:1080px;height:460px;background:linear-gradient(rgba(16,14,34,.82) 60%,rgba(16,14,34,0))"></div>{BADGE}<div class="ttl">AI 의사한테 <b>병원 안 간다고</b><br>계속 우겨 봤다</div>{caps}{srcs}{au}</div><script>{chr(10).join(js)}
window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;if(location.hash)tl.seek(+location.hash.slice(1),false);</script></body></html>""", encoding="utf-8")
    print("총", TOTAL, "초")


if __name__ == "__main__":
    kit.main(HERE, LINES, build, HERE / "proj")
