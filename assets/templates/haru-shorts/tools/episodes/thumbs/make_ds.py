"""DS투자증권 「주가 누르기 방지법」 섬네일 — make_samsung.py 양식 그대로. 숫자는 docs/scripts/haru_ds_inheritance_pbr.json fact_sheet 원문에서.
python make_ds.py   → outputs/haru_thumbs/ds_inheritance/index.html  (그다음 npx hyperframes snapshot <폴더> --at 0.5 --no-end)
"""
import shutil

from make_samsung import HEAD, OUT, SHADE, TAIL, WT, YEL, bars

# d_now(p4) 지금 주가로 과세 540억원 · d_example(p1) 2028년부터 1,440억원 — 둘 다 순자산 1조원·지분 30%·PBR 0.3배
BODY = f"""
<div class="c" style="top:100px"><span class="tg">증권사 리포트 해부</span></div>
<div class="c h1" style="top:180px;font-size:104px">주가 누르던 한국 재벌</div>
<div class="c h1" style="top:315px;font-size:230px;line-height:1;color:{YEL};white-space:nowrap">박살난다</div>
<div class="c" style="top:585px;font-size:64px;font-weight:900;text-shadow:0 5px 0 rgba(0,0,0,.6)">2028년부터 상속세 계산법이 바뀐다</div>
<div class="c" style="top:705px"><span style="display:inline-block;font-size:76px;font-weight:900;color:#1A1300;background:{YEL};padding:10px 34px;border-radius:20px;box-shadow:0 10px 0 rgba(0,0,0,.5);transform:rotate(-2deg)">꿀 빠는 시대 끝!</span></div>
{bars([("여태까지", "540억원", 540, False), ("이제는", "1,440억원", 1440, True)], 1440, "같은 회사, 상속세 비교 (리포트 예시)", x0=200, gap=440, w=200)}
<div class="c src" style="top:1430px"><span>순자산 1조원 · 오너 지분 30% · PBR 0.3배 가정</span></div>
<div class="c src" style="top:1780px"><span>자료 · DS투자증권(2026.12.21) p1·p4 · 배경은 AI 이미지</span></div>
"""

if __name__ == "__main__":
    d = OUT / "ds_inheritance"
    (d / "assets").mkdir(parents=True, exist_ok=True)
    for f in ("Pretendard-Black.otf", "Pretendard-ExtraBold.otf"):
        shutil.copy(WT / "assets" / "fonts" / f, d / "assets" / f)
    shutil.copy(WT / "assets/templates/haru-shorts/tools/korea-v3/assets/lib/gsap.min.js", d / "assets" / "gsap.min.js")
    shutil.copy(WT / "outputs/haru_ds_inheritance_pbr/bg/boardroom.png", d / "assets" / "bg.png")
    img = '<img src="assets/bg.png" style="position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover">'
    (d / "index.html").write_text(HEAD + img + SHADE + BODY + TAIL, encoding="utf-8")
    print("ok", d)
