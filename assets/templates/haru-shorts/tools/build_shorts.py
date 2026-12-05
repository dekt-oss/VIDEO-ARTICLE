"""롱폼 「반토막 시장, 2027 전망」에서 뽑은 세로 쇼츠(1080x1920) 2편.

python build_shorts.py tts    # 대사 음성 생성(edge-tts, 0원) → shorts/<id>/assets/audio
python build_shorts.py        # 하이퍼프레임 프로젝트 생성 → shorts/<id>/
숫자는 롱폼 대본(lines3.json)과 같은 출처만 쓴다 — 새 수치 없음.
"""
import asyncio, json, os, shutil, subprocess, sys, time
from pathlib import Path
import build_v2 as B
from build_v2 import pop, slam, stick, shake, counter, C
from hana import hana_svg

HERE = Path(__file__).parent
SRC = HERE / "korea-v3"
REPO = HERE.resolve().parents[3]          # 저장소 루트(assets/templates/haru-shorts/tools → 루트)
FONTS = REPO / "assets" / "fonts"          # Pretendard 는 저장소 공용 글꼴을 쓴다(같은 파일)
W, H = 1080, 1920
# ★ 2026-12-02 저장소로 옮기며 기본을 제미나이로(운영자: "구글 음성 기본"). Edge 로 시험하려면 TTS_ENGINE=edge.
GEMINI = os.getenv("TTS_ENGINE", "gemini") == "gemini"
VOICE = {"T": "pt-BR-ThalitaMultilingualNeural", "H": "ko-KR-HyunsuMultilingualNeural"}
NAME = {"T": "하나 박사", "H": "주린이"}
COL = {"T": C["yel"], "H": C["pink"]}
OUTRO = ["T", "2027년 전체 전망은 하루지식하나 롱폼에서 봐."]

SHORTS = {
    "s3": dict(
        title="반도체수출259_반토막",
        head=f'반도체 수출 <span style="color:{C["yel"]}">+259%</span>인데<br>내 주식은 왜 <span style="color:{C["blu"]}">반토막?</span>',
        lines=[
            ["H", "야, 반도체 수출이 259% 늘었대. 근데 내 주식은 왜 반토막이야?"],
            ["T", "숫자는 진짜야. 10월 반도체 수출이 1년 전보다 259% 늘었어. 20개월 연속 플러스."],
            ["H", "근데 코스피는 4,869까지 빠졌잖아."],
            ["T", "대신증권 해석은, 반도체가 망해서가 아니래. 잠깐 살 사람이 빠진 거야. 수급 공백."],
            ["T", "그리고 D램 값이 반토막 나도, 반도체 회사 이익률은 50%가 넘는대. 그만큼 많이 남긴다는 거지."],
            ["H", "그럼 반도체는 아직 안 끝난 거네?"],
            ["T", "삼성증권은 내년 반도체 수출이 50% 안팎 더 늘 거래. 물론 전망일 뿐, 투자 권유는 아니야."],
            OUTRO,
        ]),
    "s4": dict(
        title="대출3억_이자150만",
        head=f'대출 3억이면<br>내년 이자 <span style="color:{C["red"]}">+150만 원</span>',
        lines=[
            ["H", "대출 3억 있는 사람, 내년에 이자 얼마 더 내는지 알아?"],
            ["T", "삼성증권은 한국은행 기준금리가 올해 말 3.25%에서, 내년 말 3.75%까지 오른다고 봐."],
            ["T", "대출 3억이면 1년 이자가 150만 원 더 나가."],
            ["H", "아 삐이, 150만 원?", "아 ■■, 150만 원?"],
            ["T", "둘째 환율. 지금 1,330원대인데, 삼성은 내년 말 1,250원까지 본대. 원화가 더 세진다는 거야."],
            ["T", "셋째 관세. 미국이 공급과잉 나라들을 조사하는데, 거기 한국도 들어가 있어. 지금 한국 관세는 12.5%."],
            ["H", "금리, 환율, 관세. 이 세 개만 보면 되는 거지?"],
            ["T", "응, 내년 한국 시장 체크리스트야. 투자 권유는 아니고."],
            OUTRO,
        ]),
}


# ---------- 음성 ----------
GVOICE = {"T": "Laomedeia", "H": "Puck"}  # 제미나이 발랄한 여/남
TTS_FIX = {"232%": "이백삼십이 퍼센트"}  # 제미나이가 23.2% 로 읽는 숫자는 소리만 한글로. 말투 지시문은 붙이면 소리로 읽어서 안 붙인다(목소리 자체가 발랄형)
GTEMPO = 1.25  # 제미나이는 쇼츠엔 살짝 느려서 조금 당긴다


def _gemini_tts(text, spk, out):
    """엔진 공용 제미나이 음성 묶음(config.GEMINI_TTS_PRESETS haru_host·haru_guest — 모델·목소리는 위 GVOICE 와 같다).
    속도(1.25)는 아래 make_tts 의 atempo 가 맡으므로 여기서는 1.0 으로 받는다. 키는 URL 이 아니라 헤더로 간다."""
    for a, b in TTS_FIX.items():
        text = text.replace(a, b)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from engine.providers import gemini_tts
    gemini_tts.synthesize(text, str(out) + ".wav", preset="haru_host" if spk == "T" else "haru_guest", speed=1.0)
    os.replace(str(out) + ".wav", out)


async def _tts(text, voice, out):
    import edge_tts
    c = edge_tts.Communicate(text, voice, rate="+25%")
    with open(out, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])


def _ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout)


def make_tts(sid):
    d = HERE / "shorts" / sid / "assets/audio"
    d.mkdir(parents=True, exist_ok=True)
    meta = {}
    for i, ln in enumerate(SHORTS[sid]["lines"]):
        spk, text = ln[0], ln[1]
        out = d / f"{i}.mp3"
        parts = text.split("삐이")
        segs = []
        for j, p in enumerate(parts):
            if p.strip(" ,"):
                raw = d / f"_{i}_{j}.src"
                for k in range(6):  # 무료 TTS 가 몰아서 부르면 가끔 빈 응답을 준다 — 쉬었다 다시
                    try:
                        if GEMINI:
                            _gemini_tts(p.strip(" ,"), spk, raw)
                        else:
                            asyncio.run(_tts(p.strip(" ,"), VOICE[spk], raw))
                        break
                    except Exception as exc:
                        if k == 5 or type(exc).__name__ == "GeminiTTSAuthError":   # 키·결제 오류는 다시 불러도 소용없다
                            raise
                        time.sleep(2 + 2 * k)
                seg = d / f"_{i}_{j}.wav"
                _ff("-i", str(raw), "-af", (f"atempo={GTEMPO}," if GEMINI else "") + TRIM, "-ar", "24000", "-ac", "1", str(seg))
                segs.append(seg)
            if j < len(parts) - 1:  # 욕 자리는 삐 소리
                segs.append(SRC / "assets/sfx/beep.wav")
        ins = sum((["-i", str(s)] for s in segs), [])
        flt = "".join(f"[{k}:a]aresample=24000,aformat=channel_layouts=mono[a{k}];" for k in range(len(segs)))
        flt += "".join(f"[a{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[o]"
        _ff(*ins, "-filter_complex", flt, "-map", "[o]", "-b:a", "96k", str(out))
        for f in d.glob(f"_{i}_*"):
            f.unlink()
        meta[str(i)] = round(dur(out), 3)
    (d / "durations.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(sid, meta)


# ---------- 장면(장면 하나 = 쇼츠 한 편, 줄마다 그림 묶음이 바뀐다) ----------
def mid(L, E, i, f):
    return L[i] + (E[i] - L[i]) * f


CSS = f"""
  #root {{ position:absolute; inset:0; font-family:'PretendardHF'; color:{C['ink']}; overflow:hidden; }}
  .abs {{ position:absolute; }} .h {{ font-weight:900; letter-spacing:-0.02em; }}
  .g {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; opacity:0; }}
  .sticker {{ position:absolute; padding:16px 30px; border-radius:22px; font-size:54px; font-weight:900; background:{C['ink']}; color:{C['bg']}; box-shadow:0 10px 0 rgba(0,0,0,0.35); }}
  .card {{ position:absolute; left:70px; width:940px; border-radius:36px; background:{C['card']}; box-sizing:border-box; }}
  .big {{ position:absolute; left:0; width:{W}px; text-align:center; font-weight:900; letter-spacing:-0.03em; }}
  .src {{ position:absolute; left:0; width:{W}px; top:1150px; text-align:center; font-size:30px; font-weight:700; color:{C['dim']}; }}
  #head {{ left:0; width:{W}px; top:190px; text-align:center; font-size:84px; line-height:1.18;
          text-shadow:0 8px 0 rgba(0,0,0,.45); }}
"""


def groups_js(spans, t_end):
    """spans: [(그룹 id, 시작, 끝)] — 들어올 때 튀어 오르고 다음 그룹 시작에 사라진다."""
    js = ""
    for gid, a, b in spans:
        js += f"tl.fromTo('#{gid}',{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.25,ease:'back.out(1.6)'}},{a:.3f});"
        if b < t_end:
            js += f"tl.to('#{gid}',{{opacity:0,y:-30,duration:0.18}},{b - 0.18:.3f});"
    return js


def s3(L, E, total):
    bars = "".join(f'<div class="bar" style="left:{100 + i * 44}px;height:{50 + i * 8}px"></div>' for i in range(20))
    thumb = '<img src="assets/thumb.png" style="position:absolute;left:140px;top:560px;width:800px;border-radius:24px;box-shadow:0 0 0 6px #FFD23F,0 20px 60px rgba(0,0,0,.6)">'
    css = f"""
  .vs {{ position:absolute; top:560px; width:430px; height:420px; border-radius:36px; background:{C['card']}; display:flex; flex-direction:column; align-items:center; justify-content:center; }}
  .vs span {{ font-size:44px; font-weight:800; color:{C['dim']}; }} .vs b {{ font-size:96px; font-weight:900; margin-top:16px; }} .vs i {{ font-style:normal; font-size:120px; font-weight:900; }}
  .bar {{ position:absolute; bottom:{H - 1000}px; width:32px; border-radius:10px 10px 0 0; background:{C['grn']}; transform-origin:50% 100%; }}
  .row {{ position:absolute; left:70px; width:940px; height:190px; border-radius:36px; display:flex; align-items:center; justify-content:center; font-size:64px; font-weight:900; }}
  #x3 {{ position:absolute; left:110px; top:640px; width:860px; height:14px; background:{C['red']}; transform-origin:0 50%; }}
"""
    body = f"""
    <div id="g0" class="g"><div class="vs" style="left:60px"><span>반도체 수출</span><b style="color:{C['yel']}">+259%</b><i style="color:{C['grn']}">↑</i></div>
      <div class="big h" style="top:735px;font-size:56px;color:{C['red']}">VS</div>
      <div class="vs" style="left:590px"><span>코스피</span><b style="color:{C['blu']}">반토막</b><i style="color:{C['blu']}">↓</i></div></div>
    <div id="g1" class="g"><div id="n1" class="big" style="top:500px;font-size:190px;color:{C['yel']}">+0%</div>
      <div class="big" style="top:720px;font-size:40px;font-weight:800;color:{C['dim']}">10월 반도체 수출 · 1년 전 대비</div>{bars}
      <div id="st1" class="sticker" style="left:300px;top:1020px;background:{C['grn']}">20개월 연속 플러스</div>
      <div class="src" style="top:1135px">출처 · 대신증권 2027 연간전망</div></div>
    <div id="g2" class="g"><div class="big" style="top:560px;font-size:70px;color:{C['dim']}"><s>9,063</s></div>
      <div class="big" style="top:650px;font-size:110px;color:{C['blu']}">↓</div>
      <div id="n2" class="big" style="top:770px;font-size:200px;color:{C['blu']}">4,869</div>
      <div class="src" style="top:1020px">코스피 · 11월 20일 (언론 보도 기준)</div></div>
    <div id="g3" class="g"><div class="row" style="top:560px;background:{C['card']};color:{C['dim']}">반도체가 망해서?</div><div id="x3"></div>
      <div id="r3" class="row" style="top:820px;background:{C['grn']};color:{C['bg']};font-size:58px">살 사람이 잠깐 빔</div>
      <div id="st3" class="sticker" style="left:300px;top:1020px;background:{C['yel']}">= 수급 공백</div>
      <div class="src" style="top:1135px">출처 · 대신증권 2027 연간전망</div></div>
    <div id="g4" class="g"><div class="row" style="top:540px;background:{C['card']}">D램 값&nbsp;<span style="color:{C['red']}">-50%</span></div>
      <div class="big h" style="top:750px;font-size:100px;color:{C['yel']}">↓ 그래도</div>
      <div id="r4" class="row" style="top:900px;background:{C['card']};border:8px solid {C['grn']};height:220px;font-size:74px">이익률&nbsp;<span style="color:{C['grn']}">50%+</span></div></div>
    <div id="g5" class="g"><div id="q5" class="big h" style="top:520px;font-size:260px;color:{C['pink']}">?</div>
      <div id="c5" class="card" style="top:620px;height:400px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-top:16px solid {C['yel']}">
        <div style="font-size:44px;font-weight:800;color:{C['dim']}">삼성증권 · 2027 반도체 수출</div><div style="font-size:150px;font-weight:900;color:{C['yel']}">+50%</div><div style="font-size:44px;font-weight:800">안팎 더 늘어날 전망</div></div>
      <div id="nf5" class="sticker" style="left:180px;top:1060px;font-size:38px">※ 전망일 뿐 · 투자 권유 아님</div></div>
    <div id="g6" class="g"><div class="big h" style="top:470px;font-size:64px">2027 전체 전망은</div>{thumb}
      <div class="big h" style="top:1050px;font-size:60px;color:{C['yel']}">하루지식하나 롱폼에서 ▶</div></div>"""
    spans = [("g0", L[0], L[1]), ("g1", L[1], L[2]), ("g2", L[2], L[3]), ("g3", L[3], L[4]), ("g4", L[4], L[5]), ("g5", L[5], L[7]), ("g6", L[7], total)]
    js = (groups_js(spans, total)
          + counter("#n1", 0, 259, L[1] + 0.2, 1.3, "'+'+Math.round(o.v)+'%'")
          + f"tl.fromTo('#g1 .bar',{{scaleY:0}},{{scaleY:1,duration:0.18,stagger:0.06}},{mid(L, E, 1, 0.55):.3f});"
          + stick("#st1", mid(L, E, 1, 0.8), -4)
          + counter("#n2", 9063, 4869, L[2] + 0.3, 1.0, B.KRW) + shake("#g2", L[2] + 1.3, 16, 6)
          + f"tl.fromTo('#x3',{{scaleX:0}},{{scaleX:1,duration:0.25}},{mid(L, E, 3, 0.35):.3f});"
          + slam("#r3", mid(L, E, 3, 0.55)) + stick("#st3", mid(L, E, 3, 0.82), 5)
          + slam("#r4", mid(L, E, 4, 0.45))
          + slam("#q5", L[5] + 0.1) + f"tl.to('#q5',{{opacity:0,duration:0.15}},{L[6] - 0.1:.3f});"
          + f"tl.set('#c5, #nf5',{{opacity:0}},0);" + pop("#c5", L[6] + 0.1, 0.3, 50) + pop("#nf5", mid(L, E, 6, 0.3)))
    fx = [(0.05, "impact-bass-1"), (L[1] + 1.5, "ping"), (mid(L, E, 1, 0.8), "pop"), (L[2] + 1.3, "error"),
          (mid(L, E, 3, 0.35), "error"), (mid(L, E, 3, 0.55), "pop"), (mid(L, E, 4, 0.45), "impact-bass-1"),
          (L[5] + 0.1, "pop"), (L[6] + 0.1, "whoosh-short"), (L[7], "sparkle")]
    return css, body, js, fx


def s4(L, E, total):
    thumb = '<img src="assets/thumb.png" style="position:absolute;left:140px;top:560px;width:800px;border-radius:24px;box-shadow:0 0 0 6px #FFD23F,0 20px 60px rgba(0,0,0,.6)">'
    rows = [("금리", "3.75%", C["red"]), ("환율", "1,250원", C["grn"]), ("관세", "12.5%", C["yel"])]
    css = f"""
  .row {{ position:absolute; left:70px; width:940px; height:170px; border-radius:36px; background:{C['card']}; display:flex; align-items:center; justify-content:space-between; padding:0 50px; box-sizing:border-box; font-size:60px; font-weight:900; }}
  .ok {{ width:90px; height:90px; border-radius:50%; background:{C['grn']}; color:{C['bg']}; display:flex; align-items:center; justify-content:center; font-size:60px; }}
"""
    body = f"""
    <div id="g0" class="g"><div class="abs" style="left:290px;top:500px">{B.BANK.replace('width="300" height="300"', 'width="500" height="500"')}</div>
      <div id="q0" class="sticker" style="left:270px;top:1010px;background:{C['pink']};font-size:64px">이자 얼마 더?</div></div>
    <div id="g1" class="g"><div class="big" style="top:520px;font-size:46px;font-weight:800;color:{C['dim']}">한국은행 기준금리 전망</div>
      <div class="big h" style="top:610px;font-size:120px;color:{C['dim']}">3.25%</div><div class="big" style="top:740px;font-size:44px;font-weight:800;color:{C['dim']}">올해 말</div>
      <div class="big h" style="top:800px;font-size:90px;color:{C['red']}">↓</div>
      <div id="r1" class="big h" style="top:880px;font-size:160px;color:{C['red']}">3.75%</div><div class="big" style="top:1060px;font-size:44px;font-weight:800;color:{C['dim']}">내년 말</div>
      <div class="src" style="top:1125px">출처 · 삼성증권 2027 글로벌 경제전망</div></div>
    <div id="g2" class="g"><div class="card" style="top:540px;height:520px;padding:50px;text-align:center">
        <div style="font-size:64px;font-weight:900">대출 3억 × 0.5%p</div><div style="font-size:44px;font-weight:800;color:{C['dim']};margin-top:30px">1년 이자</div>
        <div id="n2" style="font-size:170px;font-weight:900;color:{C['red']}">+0만 원</div><div style="font-size:32px;font-weight:700;color:{C['dim']}">단순 계산 · 대출금리가 같은 폭으로 오른다고 볼 때</div></div>
      <div id="bp" class="sticker" style="left:360px;top:1072px;background:{C['red']};color:{C['ink']};font-size:60px">아 ■■</div></div>
    <div id="g3" class="g"><div class="big" style="top:520px;font-size:46px;font-weight:800;color:{C['dim']}">원·달러 환율</div>
      <div class="big h" style="top:610px;font-size:120px;color:{C['dim']}">1,330원대</div>
      <div class="big h" style="top:770px;font-size:90px;color:{C['grn']}">↓</div>
      <div id="r3" class="big h" style="top:870px;font-size:160px;color:{C['grn']}">1,250원</div>
      <div class="src" style="top:1080px">현재 11월 27일 마감 1,337.9원 (언론 보도) · 27년 말 전망 삼성증권</div></div>
    <div id="g4" class="g"><div class="big" style="top:520px;font-size:46px;font-weight:800;color:{C['dim']}">한국 관세 (미국)</div>
      <div id="r4" class="big h" style="top:600px;font-size:220px;color:{C['yel']}">12.5%</div>
      <div class="card" style="top:900px;padding:36px 40px;font-size:46px;font-weight:800;line-height:1.35;text-align:center">미국 공급과잉 조사 대상에<br><span style="color:{C['red']}">한국 포함</span></div></div>
    <div id="g5" class="g"><div class="big h" style="top:470px;font-size:70px">2027 한국 체크리스트</div>
      {''.join(f'<div id="k{i}" class="row" style="top:{620 + i * 200}px;border-left:16px solid {c}"><span>{a}</span><span style="color:{c}">{b}</span><div class="ok">✓</div></div>' for i, (a, b, c) in enumerate(rows))}</div>
    <div id="g6" class="g"><div class="big h" style="top:470px;font-size:64px">2027 전체 전망은</div>{thumb}
      <div class="big h" style="top:1050px;font-size:60px;color:{C['yel']}">하루지식하나 롱폼에서 ▶</div></div>"""
    spans = [("g0", L[0], L[1]), ("g1", L[1], L[2]), ("g2", L[2], L[4]), ("g3", L[4], L[5]), ("g4", L[5], L[6]), ("g5", L[6], L[8]), ("g6", L[8], total)]
    js = (groups_js(spans, total) + shake("#g0", 0.5, 12, 5) + stick("#q0", mid(L, E, 0, 0.5), -5)
          + slam("#r1", mid(L, E, 1, 0.6))
          + counter("#n2", 0, 150, L[2] + 0.3, 1.2, "'+'+Math.round(o.v)+'만 원'")
          + f"tl.set('#bp',{{opacity:0}},0);" + stick("#bp", L[3] + 0.05, -8) + shake("#g2", L[3] + 0.3, 16, 7)
          + slam("#r3", mid(L, E, 4, 0.4)) + slam("#r4", L[5] + 0.3)
          + "".join(pop(f"#k{i}", mid(L, E, 6, f), 0.3, 40) for i, f in enumerate((0.05, 0.35, 0.65))))
    fx = [(0.05, "impact-bass-1"), (mid(L, E, 0, 0.5), "pop"), (mid(L, E, 1, 0.6), "impact-bass-1"), (L[2] + 1.5, "ping"),
          (L[3] + 0.05, "impact-bass-1"), (mid(L, E, 4, 0.4), "whoosh-short"), (L[5] + 0.3, "impact-bass-1")] + \
         [(mid(L, E, 6, f), "click") for f in (0.05, 0.35, 0.65)] + [(L[8], "sparkle")]
    return css, body, js, fx


FN = dict(s3=s3, s4=s4)


def build(sid):
    sh, root = SHORTS[sid], HERE / "shorts" / sid
    for sub in ("lib", "sfx"):
        shutil.copytree(SRC / "assets" / sub, root / "assets" / sub, dirs_exist_ok=True)
    (root / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf", "Pretendard-Medium.otf"):
        shutil.copy(FONTS / f, root / "assets" / "fonts" / f)
    thumb = HERE / "2027전망_반토막시장_썸네일.png"   # 롱폼 편 전용 그림(저장소에는 없음) — 있을 때만
    if thumb.exists():
        shutil.copy(thumb, root / "assets/thumb.png")
    (root / "compositions").mkdir(exist_ok=True)
    DUR = json.loads((root / "assets/audio/durations.json").read_text(encoding="utf-8"))

    L, E, caps, audios, t = [], [], [], [], sh.get("lead", 0.15)   # lead: 표지만 보이는 시간(첫 대사 시작)
    for i, ln in enumerate(sh["lines"]):
        dd = DUR[str(i)]
        L.append(t); E.append(t + dd)
        audios.append(f'<audio id="vo{i}" class="clip" src="assets/audio/{i}.mp3" data-start="{t:.3f}" data-duration="{dd:.3f}" data-track-index="3" data-volume="1"></audio>')
        for a, b, p in B.cap_chunks(ln[2] if len(ln) > 2 else ln[1], t, t + dd, limit=15):
            caps.append((a, b, p, ln[0]))
        t += dd + 0.12
    total = round(t + 0.6, 3)
    css, body, js, fx = FN[sid](L, E, total)
    if sh.get("cover"):  # 첫 줄 동안 실사 사진 + 큰 훅 문구, 끝나면 본편으로
        shutil.copy(HERE / "shorts/cover" / sh["cover"], root / "assets/cover.png")
        ce = sh.get("cover_until") or (E[0] + 0.1)   # cover_until: 표지가 빠지는 시각(없으면 첫 대사 끝)
        css += """
  #cover { position:absolute; inset:0; z-index:50; overflow:hidden; background:#000; }
  #cover img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
  #cover .dim { position:absolute; inset:0; background:linear-gradient(180deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.25) 45%,rgba(0,0,0,.1) 60%,rgba(0,0,0,.6) 100%); }
  #cover .ct { position:absolute; left:0; width:100%; top:200px; text-align:center; font-weight:900; color:#fff; font-size:118px; line-height:1.12; letter-spacing:-0.04em;
    -webkit-text-stroke:6px #000; paint-order:stroke fill; text-shadow:0 10px 0 rgba(0,0,0,.6); }
  #cover .tag { position:absolute; left:50%; top:110px; transform:translateX(-50%); font-size:42px; font-weight:900; color:#fff; background:#E8202E; padding:8px 26px; border-radius:14px; }
  #cover .fl { position:absolute; inset:0; background:#fff; opacity:0; }"""
        if sh.get("cover_flat"):  # 완성된 인포그래픽 한 장(글자 포함) — 덧씌우지 않고 살짝 들어왔다 빠진다
            body = '<div id="cover" data-layout-allow-overlap><img id="cimg" src="assets/cover.png"></div>' + body
            js = (f"tl.fromTo('#cimg',{{scale:1.06,opacity:0.4}},{{scale:1,opacity:1,duration:0.35,ease:'power2.out'}},0);"
                  f"tl.to('#cover',{{opacity:0,duration:0.25}},{ce:.3f});tl.set('#cover',{{visibility:'hidden'}},{ce + 0.26:.3f});") + js
        else:
          body = f'<div id="cover" data-layout-allow-overlap><img id="cimg" src="assets/cover.png"><div class="dim"></div><div class="tag">{sh["cover_tag"]}</div><div id="ctx" class="ct">{sh["cover_txt"]}</div><div id="cfl" class="fl"></div></div>' + body
          js = (f"tl.fromTo('#cimg',{{scale:1.25}},{{scale:1.05,duration:{ce:.3f},ease:'power2.out'}},0);"
              "tl.fromTo('#cfl',{opacity:0.9},{opacity:0,duration:0.3},0);"
              "tl.fromTo('#ctx',{opacity:0,scale:1.8},{opacity:1,scale:1,duration:0.28,ease:'back.out(2)'},0.05);"
              + shake("#ctx", 0.35, 10, 4)
              + f"tl.to('#cover',{{opacity:0,duration:0.25}},{ce:.3f});tl.set('#cover',{{visibility:'hidden'}},{ce + 0.26:.3f});") + js

    scene = f"""<template>
  <style>{CSS}{css}</style>
  <div id="root" data-composition-id="scene" data-width="{W}" data-height="{H}">
    <div id="cam" style="position:absolute;inset:0">
    <div id="head" class="abs h">{sh['head']}</div>
    {body}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo('#cam',{{scale:1}},{{scale:1.03,duration:{total},ease:'none'}},0);
    tl.fromTo('#head',{{opacity:0,scale:1.5}},{{opacity:1,scale:1,duration:0.26,ease:'back.out(2.2)'}},0.03);
    {js}
    window.__timelines["scene"] = tl;
  </script>
</template>
"""
    (root / "compositions/scene.html").write_text(scene, encoding="utf-8")

    groups, cjs = [], []
    for i, (a, b, txt, spk) in enumerate(caps):
        txt = txt.replace("■■", '<span class="cen">■■</span>')
        groups.append(f'<div id="cap{i}" class="cg"><span class="who" style="background:{COL[spk]}">{NAME[spk]}</span><br><span class="tx">{txt}</span></div>')
        cjs.append(f"tl.fromTo('#cap{i}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.1}},{a:.3f});tl.to('#cap{i}',{{opacity:0,duration:0.08}},{b - 0.08:.3f});tl.set('#cap{i}',{{opacity:0,visibility:'hidden'}},{b:.3f});")
    (root / "compositions/captions.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    .cg {{ position:absolute; left:60px; right:60px; top:1190px; text-align:center; opacity:0; }}
    .who {{ display:inline-block; color:#0E1A2B; font-size:30px; font-weight:900; padding:6px 16px; border-radius:12px; margin-bottom:10px; }}
    .tx {{ display:inline-block; background:rgba(8,14,24,0.85); color:#fff; font-size:58px; font-weight:800; padding:12px 30px; border-radius:20px; line-height:1.25; }}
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

    tjs = ["tl.set('#hana-m',{scaleY:0.35,transformOrigin:'50% 0%'},0);tl.set('#cb-m',{scaleY:0.3},0);tl.set('#ca-f, #cb-f',{y:0},0);"]
    for (a, b), ln in zip(zip(L, E), sh["lines"]):
        n = max(1, int((b - a) / 0.14)) | 1
        m, f = ("#hana-m", "#ca-f") if ln[0] == "T" else ("#cb-m", "#cb-f")
        tjs.append(f"tl.to('{m}',{{scaleY:1.15,duration:0.07,yoyo:true,repeat:{n},ease:'none'}},{a:.3f});"
                   f"tl.to('{f}',{{y:-8,duration:0.14,yoyo:true,repeat:{max(1, n // 2) | 1},ease:'sine.inOut'}},{a:.3f});")
    bt = 1.2
    while bt < total - 0.5:
        tjs.append(f"tl.to('#hana-eyes',{{scaleY:0.1,transformOrigin:'50% 50%',duration:0.06,yoyo:true,repeat:1}},{bt:.2f});")
        bt += 3.7
    (root / "compositions/cast.html").write_text(f"""<template>
  <style>
    #root {{ position:absolute; inset:0; font-family:'PretendardHF'; }}
    #ca-f {{ position:absolute; left:60px; top:1455px; width:180px; height:216px; }}
    #ca-n {{ position:absolute; left:60px; top:1672px; width:180px; text-align:center; font-size:30px; font-weight:900; color:{C['yel']}; }}
    #cb-f {{ position:absolute; left:760px; top:1525px; width:140px; height:140px; border-radius:50%; background:{C['pink']}; }}
    #cb-f .e {{ position:absolute; top:50px; width:16px; height:24px; border-radius:8px; background:#0E1A2B; }}
    #cb-f .gl {{ position:absolute; top:42px; width:42px; height:38px; border:5px solid #0E1A2B; border-radius:12px; }}
    #cb-m {{ position:absolute; left:50px; top:94px; width:40px; height:16px; border-radius:0 0 20px 20px; background:#0E1A2B; transform-origin:50% 0; }}
    #cb-n {{ position:absolute; left:760px; top:1672px; width:140px; text-align:center; font-size:30px; font-weight:900; color:{C['pink']}; }}
  </style>
  <div id="root" data-composition-id="cast" data-width="{W}" data-height="{H}">
    <div id="ca-f">{hana_svg("hana", 180)}</div><div id="ca-n">하나 박사</div>
    <div id="cb-f"><div class="e" style="left:40px"></div><div class="e" style="left:84px"></div><div class="gl" style="left:18px"></div><div class="gl" style="left:76px"></div><div id="cb-m"></div></div>
    <div id="cb-n">주린이</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {''.join(tjs)}
    window.__timelines["cast"] = tl;
  </script>
</template>
""", encoding="utf-8")

    fx_tags = [f'<audio id="fx{i}" class="clip" src="assets/sfx/{n}.mp3" data-start="{x:.3f}" data-track-index="{10 + i}" data-volume="{B.SFX_VOL.get(n, 0.4)}"></audio>'
               for i, (x, n) in enumerate(sorted(fx))]
    nl = "\n    "
    (root / "index.html").write_text(f"""<!doctype html>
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
      #bg {{ position:absolute; inset:0; background: radial-gradient(1200px 1400px at 50% 30%, {C['bg2']}, {C['bg']}); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
    <div id="bg"></div>
    <div id="scene" data-composition-id="scene" data-composition-src="compositions/scene.html" data-start="0" data-duration="{total}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>
    <div id="cast" data-composition-id="cast" data-composition-src="compositions/cast.html" data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>
    <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total}" data-track-index="5" data-track-kind="captions" data-width="{W}" data-height="{H}"></div>
    {nl.join(audios)}
    {nl.join(fx_tags)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""", encoding="utf-8")
    print(sid, "total", total, "lines", len(L), "caps", len(caps), "sfx", len(fx_tags))


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if a in SHORTS] or list(SHORTS)  # 예: python build_shorts.py tts s4
    for sid in only:
        make_tts(sid) if "tts" in sys.argv[1:] else build(sid)
