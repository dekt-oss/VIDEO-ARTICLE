"""표지: 본편 캐릭터를 크게 세우고 제목만 얹는다. python build.py 다음에 python cover.py → 표지.png"""
import subprocess
from pathlib import Path
import build as F
from toon import INK, bgB, put, tray
H = Path(__file__).resolve().parent
html = f"""<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:P;src:url("proj/assets/fonts/Pretendard-Black.otf")}}{F.CSS}
.mo{{display:none}} .sub{{position:absolute;left:0;width:1080px;top:535px;text-align:center;color:#fff;font-size:46px;letter-spacing:-.02em}} .sub b{{margin-right:20px;padding-right:20px;border-right:4px solid rgba(255,255,255,.6)}} .t{{position:absolute;left:0;width:1080px;text-align:center;color:#fff;-webkit-text-stroke:26px {INK};paint-order:stroke fill;line-height:1.1}}</style><div id="root">
<svg width="0" height="0" style="position:absolute"><defs><filter id="soft"><feGaussianBlur stdDeviation="7"/></filter></defs></svg>
{bgB("rest")}{put(F.H["waiter"], "x", 440, 640, 1120)}{tray(290, 838, 380, "b").replace('class="lid"', 'class="lid" transform="translate(-70 -74) rotate(-32)"')}{put(F.G["hurt"], "y", -50, 900, 860)}
<div class="sub"><b>Science</b>환자가 거부하면 안전한 조언을 포기하는 AI</div><div class="t" style="top:190px;font-size:102px">병원 안 간다고 우겼더니</div><div class="t" style="top:345px;font-size:132px;color:#FFD23F">AI 의사가 변했다</div></div>"""
(H / "cover.html").write_text(html, encoding="utf-8")
eb = str(max((Path.home() / "AppData/Local/ms-playwright").glob("chromium_headless_shell-*/*/chrome-headless-shell.exe")))
subprocess.run([eb, "--disable-gpu", "--allow-file-access-from-files", "--hide-scrollbars", "--window-size=1080,1920", "--virtual-time-budget=1500", f"--screenshot={H / '표지.png'}", (H / "cover.html").as_uri()], check=True, capture_output=True, timeout=40)
