"""표지: 본편 3D 장면에서 카메라·표정·제목 크기만 바꿔 한 장 찍는다. python build.py 다음에 python cover.py → 표지.png"""
import re
import shutil
from build import ROOT, kit
HERE = ROOT.parents[1]
P = HERE / "shorts/cover"; shutil.rmtree(P, ignore_errors=True); P.mkdir(parents=True, exist_ok=True)
for n in ("assets", "compositions"): shutil.copytree(ROOT / n, P / n, dirs_exist_ok=True)
shutil.copy(ROOT / "index.html", P / "index.html")
f = P / "compositions/scene.html"; s = f.read_text(encoding="utf-8")
def sw(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
sw("else { c = key(CAM, t);", "else { c = [.5, 2.6, 15.6, 0, 1.8, 0];")
sw("mine = on ? shock * .35 : shock;", "mine = 1;")
sw("(t % 3.1 > 2.95 || (who === 'H' && (t + 1.3) % 3.7 > 3.55)) && shock < .1 ? .1 : 1 + .28 * shock", "1.28")
sw("${-9 * o * on - 15 * shock}", "-15")
sw("</template>", "<style>#head { transform:scale(1.36); transform-origin:540px 60px; } .top { height:860px !important; } .bot, .note2 { display:none; }</style></template>") if s.count("</template>") == 1 else None
f.write_text(s, encoding="utf-8")
x = P / "index.html"; h = x.read_text(encoding="utf-8")
h, n = re.subn(r'<div[^>]*compositions/captions\.html[^>]*></div>', "", h); assert n == 1, n   # 자막 빼기
x.write_text(h, encoding="utf-8")
shutil.copy(kit.frames(P, "13.0")[0], HERE / "표지.png")
