"""하나 박사 대화형 출연진 — 하나 박사(인라인 SVG)·궁금이 얼굴·이름표와 말할 때의 입·몸 움직임.

SVG 의 정본이 여기다(손작업 틀 assets/templates/haru-shorts/tools/hana.py 는 이 모듈을 가져다 쓴다).
움직임은 손작업 틀 build_shorts.build 의 cast 타임라인 그대로다.
"""

from __future__ import annotations

from .. import config

SKIN, SKIN_D = "#F7D7BE", "#E9B99A"
HAIR, HAIR_D = "#3A2217", "#26150E"
COAT, COAT_D = "#F7F5F0", "#D9DEE6"
NAVY, YEL, BLU, RED = "#16233A", "#FFD23F", "#4EA8FF", "#FF5A5F"

NAMES = {"host": "하나 박사", "guest": "궁금이"}
COLORS = {"host": YEL, "guest": BLU}


def hana_svg(pid="hana", w=300, mood="smile"):
    h = int(w * 360 / 300)
    svg = _svg(pid, w, h)
    if mood == "shock":  # 썸네일용: 눈썹 올라가고 입 동그랗게, 식은땀
        svg = svg.replace('M104 128 Q120 120 136 126', 'M102 116 Q118 104 136 112').replace('M164 126 Q180 120 196 128', 'M164 112 Q182 104 198 116')
        svg = svg.replace('d="M-20 -4 Q0 20 20 -4 Q0 4 -20 -4 Z"', 'd="M-13 0 a13 17 0 1 0 26 0 a13 17 0 1 0 -26 0 Z"')
        svg = svg.replace("</svg>", '<path d="M232 96 Q244 118 232 128 Q220 118 232 96 Z" fill="#7FC8FF" stroke="#fff" stroke-width="2"/></svg>')
    return svg


def _svg(pid, w, h):
    return f"""<svg id="{pid}" width="{w}" height="{h}" viewBox="0 0 300 360" xmlns="http://www.w3.org/2000/svg">
  <!-- 뒷머리(어깨까지 내려오는 긴 머리) -->
  <path d="M62 118 Q52 230 78 300 L222 300 Q248 230 238 118 Q236 50 150 44 Q64 50 62 118 Z" fill="{HAIR_D}"/>
  <!-- 가운(박사 흰 가운) -->
  <g id="{pid}-body">
    <path d="M30 360 Q34 268 104 248 L150 278 L196 248 Q266 268 270 360 Z" fill="{COAT}"/>
    <path d="M104 248 L150 278 L196 248 L188 242 L150 262 L112 242 Z" fill="{COAT_D}"/>
    <path d="M124 252 L150 278 L176 252 L176 360 L124 360 Z" fill="{BLU}"/>
    <path d="M140 270 L150 300 L160 270 L155 262 L145 262 Z" fill="{RED}"/>
    <path d="M104 248 L132 300 L118 360 L96 360 Z" fill="{COAT_D}" opacity="0.55"/>
    <path d="M196 248 L168 300 L182 360 L204 360 Z" fill="{COAT_D}" opacity="0.55"/>
    <rect x="196" y="300" width="52" height="24" rx="5" fill="{NAVY}"/>
    <text x="222" y="317" text-anchor="middle" font-family="PretendardHF" font-weight="900" font-size="15" fill="{YEL}">하나</text>
    <rect x="70" y="304" width="5" height="34" rx="2" fill="{BLU}" transform="rotate(-8 72 320)"/>
  </g>
  <!-- 목 -->
  <path d="M130 214 L130 252 Q150 266 170 252 L170 214 Z" fill="{SKIN_D}"/>
  <!-- 얼굴 -->
  <ellipse cx="150" cy="158" rx="68" ry="76" fill="{SKIN}"/>
  <ellipse cx="84" cy="164" rx="9" ry="14" fill="{SKIN_D}"/><ellipse cx="216" cy="164" rx="9" ry="14" fill="{SKIN_D}"/>
  <!-- 앞머리(옆으로 넘긴 뱅) -->
  <path d="M80 140 Q78 74 150 70 Q226 72 222 142 Q206 104 168 96 Q150 122 104 118 Q90 126 80 140 Z" fill="{HAIR}"/>
  <path d="M80 140 Q72 190 82 236 L94 236 Q86 186 92 140 Z" fill="{HAIR}"/>
  <path d="M220 140 Q228 190 218 236 L206 236 Q214 186 208 140 Z" fill="{HAIR}"/>
  <!-- 눈썹 -->
  <path d="M104 128 Q120 120 136 126" stroke="{HAIR}" stroke-width="5" fill="none" stroke-linecap="round"/>
  <path d="M164 126 Q180 120 196 128" stroke="{HAIR}" stroke-width="5" fill="none" stroke-linecap="round"/>
  <!-- 눈(깜빡임) -->
  <g id="{pid}-eyes">
    <ellipse cx="121" cy="154" rx="8" ry="10" fill="{NAVY}"/><ellipse cx="179" cy="154" rx="8" ry="10" fill="{NAVY}"/>
    <circle cx="124" cy="150" r="3" fill="#fff"/><circle cx="182" cy="150" r="3" fill="#fff"/>
  </g>
  <!-- 동그란 박사 안경 -->
  <circle cx="121" cy="154" r="23" fill="{BLU}" fill-opacity="0.10" stroke="{NAVY}" stroke-width="5"/>
  <circle cx="179" cy="154" r="23" fill="{BLU}" fill-opacity="0.10" stroke="{NAVY}" stroke-width="5"/>
  <path d="M144 152 Q150 146 156 152" stroke="{NAVY}" stroke-width="5" fill="none"/>
  <path d="M98 150 L84 146 M202 150 L216 146" stroke="{NAVY}" stroke-width="4"/>
  <path d="M108 142 L114 136" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity="0.7"/>
  <!-- 볼터치·코 -->
  <ellipse cx="104" cy="188" rx="12" ry="7" fill="{RED}" opacity="0.28"/><ellipse cx="196" cy="188" rx="12" ry="7" fill="{RED}" opacity="0.28"/>
  <path d="M148 172 Q144 184 152 186" stroke="{SKIN_D}" stroke-width="4" fill="none" stroke-linecap="round"/>
  <!-- 입(말할 때 세로로 벌어짐) -->
  <g transform="translate(150 202)"><path id="{pid}-m" d="M-20 -4 Q0 20 20 -4 Q0 4 -20 -4 Z" fill="#B23A48" stroke="#7A1F2B" stroke-width="2"/></g>
  <!-- 박사모(학사모) -->
  <path d="M96 84 Q150 100 204 84 L204 66 Q150 80 96 66 Z" fill="{NAVY}"/>
  <path d="M60 58 L150 24 L240 58 L150 90 Z" fill="{NAVY}"/>
  <path d="M60 58 L150 24 L240 58 L150 90 Z" fill="none" stroke="#2C3E5E" stroke-width="3"/>
  <circle cx="150" cy="56" r="6" fill="{YEL}"/>
  <path d="M150 56 Q206 66 222 94" stroke="{YEL}" stroke-width="5" fill="none"/>
  <path d="M216 92 L228 92 L232 124 L212 124 Z" fill="{YEL}"/>
</svg>"""


_CAST = """<template>
  <style>
    @font-face { font-family: "PretendardHF"; src: url("assets/fonts/Pretendard-Black.otf"); font-weight: 900; }
    #root { position: absolute; inset: 0; font-family: "PretendardHF", sans-serif; }
    #ca-panel { position: absolute; left: 30px; right: 30px; top: {PANEL_TOP}px; height: {PANEL_H}px; border-radius: 36px; background: {PANEL}; box-shadow: 0 10px 28px rgba(14,26,43,0.25); }
    #ca-f { position: absolute; left: 60px; top: 1455px; width: 180px; height: 216px; }
    #ca-n { position: absolute; left: 60px; top: 1672px; width: 180px; text-align: center; font-size: 30px; font-weight: 900; color: {HOST}; }
    #cb-f { position: absolute; left: 760px; top: 1525px; width: 140px; height: 140px; border-radius: 50%; background: {GUEST}; }
    #cb-f .e { position: absolute; top: 50px; width: 16px; height: 24px; border-radius: 8px; background: #0E1A2B; }
    #cb-f .gl { position: absolute; top: 42px; width: 42px; height: 38px; border: 5px solid #0E1A2B; border-radius: 12px; }
    #cb-m { position: absolute; left: 50px; top: 94px; width: 40px; height: 16px; border-radius: 0 0 20px 20px; background: #0E1A2B; transform-origin: 50% 0; }
    #cb-n { position: absolute; left: 760px; top: 1672px; width: 140px; text-align: center; font-size: 30px; font-weight: 900; color: {GUEST}; }
  </style>
  <div id="root" data-composition-id="cast" data-width="1080" data-height="1920">
    <div id="ca-panel" data-layout-ignore></div>
    <div id="ca-f" data-layout-ignore>{SVG}</div><div id="ca-n" data-layout-allow-safe-zone>{HOST_NAME}</div>
    <div id="cb-f" data-layout-ignore><div class="e" style="left:40px"></div><div class="e" style="left:84px"></div><div class="gl" style="left:18px"></div><div class="gl" style="left:76px"></div><div id="cb-m"></div></div>
    <div id="cb-n" data-layout-allow-safe-zone>{GUEST_NAME}</div>
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
{JS}
    window.__timelines["cast"] = tl;
  </script>
</template>
"""


def cast_html(talk: list[tuple[str, float, float]], total: float, show_from: float) -> str:
    """talk: [(화자, 시작, 끝)] 영상 전체 시각. show_from > 0 이면(표지) 그때까지 안 보인다."""
    js = ["tl.set('#hana-m',{scaleY:0.35,transformOrigin:'50% 0%'},0);tl.set('#cb-m',{scaleY:0.3},0);tl.set('#ca-f, #cb-f',{y:0},0);"]
    if show_from > 0:
        js.append(f"tl.fromTo('#ca-panel, #ca-f, #ca-n, #cb-f, #cb-n',{{opacity:0}},{{opacity:1,duration:{config.MOTION_HARU_COVER_FADE_SEC}}},{show_from:.2f});")
    for who, a, b in talk:
        n = max(1, int((b - a) / 0.14)) | 1
        m, f = ("#hana-m", "#ca-f") if who == "host" else ("#cb-m", "#cb-f")
        js.append(f"tl.to('{m}',{{scaleY:1.15,duration:0.07,yoyo:true,repeat:{n},ease:'none'}},{a:.3f});"
                  f"tl.to('{f}',{{y:-8,duration:0.14,yoyo:true,repeat:{max(1, n // 2) | 1},ease:'sine.inOut'}},{a:.3f});")
    blink = 1.2
    while blink < total - 0.5:
        js.append(f"tl.to('#hana-eyes',{{scaleY:0.1,transformOrigin:'50% 50%',duration:0.06,yoyo:true,repeat:1}},{blink:.2f});")
        blink += 3.7
    out = _CAST
    for key, value in (("{PANEL_TOP}", str(config.MOTION_HARU_CAST_PANEL_TOP)), ("{PANEL_H}", str(config.MOTION_HARU_CAST_PANEL_HEIGHT)),
                       ("{PANEL}", config.MOTION_HARU_PANEL_COLOR), ("{HOST}", COLORS["host"]), ("{GUEST}", COLORS["guest"]), ("{HOST_NAME}", NAMES["host"]),
                       ("{GUEST_NAME}", NAMES["guest"]), ("{SVG}", hana_svg("hana", 180)),
                       ("{JS}", "\n".join("    " + x for x in js))):
        out = out.replace(key, value)
    return out
