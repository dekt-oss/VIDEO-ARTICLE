"""하나 박사·궁금이 캐릭터와 소품(SVG). B = 카툰풍(굵은 선·큰 눈·흰 장갑), A = 낙서풍(흰 배경·막대 팔다리)."""
INK = "#17131A"


# ───────── B: 고무호스 카툰 ─────────
def tube(d, col, w=44):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w + 18}" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')


def glove(x, y, kind="fist", rot=0, flip=1):
    s = f'stroke="{INK}" stroke-width="9" fill="#fff" stroke-linejoin="round"'
    if kind == "point":
        g = f'<rect x="10" y="-25" width="88" height="32" rx="16" {s}/><ellipse cx="0" cy="0" rx="44" ry="38" {s}/><path d="M14 4 q18 4 18 16 M4 14 q16 4 14 16" fill="none" stroke="{INK}" stroke-width="7"/>'
    elif kind == "open":
        g = "".join(f'<rect x="8" y="-15" width="68" height="29" rx="14" transform="rotate({a})" {s}/>' for a in (-52, -18, 16, 50)) + f'<ellipse cx="0" cy="0" rx="40" ry="38" fill="#fff"/><path d="M6 -38 A40 38 0 1 0 6 38" {s}/>'
    else:
        g = f'<ellipse cx="0" cy="0" rx="44" ry="40" {s}/><path d="M-14 -8 q16 -14 30 0 M-16 10 q18 -12 34 0" fill="none" stroke="{INK}" stroke-width="7"/>'
    return f'<g transform="translate({x} {y}) scale({flip} 1) rotate({rot})">{g}<path d="M-34 -30 q-14 30 0 60" fill="none" stroke="{INK}" stroke-width="9"/></g>'


def eye(cx, cy, rx, ry, dx, lid=0):
    px, pr = cx + dx, ry * .56
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" stroke="{INK}" stroke-width="8"/>'
            f'<ellipse cx="{px}" cy="{cy + 4}" rx="{rx * .56}" ry="{pr}" fill="{INK}"/>'
            f'<path d="M{px} {cy + 4} L{px + 30} {cy - 24} L{px + 34} {cy + 2} Z" fill="#fff"/>')


def mouth(x, y, shut, w=30):
    return (f'<path class="mc" d="{shut}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
            f'<g class="mo"><path d="M{x - w} {y - 8} Q{x} {y - 20} {x + w} {y - 8} Q{x + w - 4} {y + 40} {x} {y + 40} Q{x - w + 4} {y + 40} {x - w} {y - 8} Z" fill="#6B1420" stroke="{INK}" stroke-width="8"/>'
            f'<ellipse cx="{x}" cy="{y + 26}" rx="{w * .55}" ry="11" fill="#FF6B78"/></g>')


def hanaB(mode="doc", mood="stern", arm="point", dx=-9):
    """mode doc=가운 / waiter=조끼. 궁금이가 왼쪽에 있어 손가락은 왼쪽을 가리킨다."""
    w = mode == "waiter"
    sl = "#fff"
    legs = "".join(tube(f"M{x} 640 Q{x + b} 730 {x} 806", "#26334D", 34) for x, b in ((212, -10), (292, 10)))
    legs += "".join(f'<path d="M{x - 62} 860 Q{x - 66} 806 {x} 806 Q{x + 44} 806 {x + 44} 860 Z" fill="{c}" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>' for x, c in ((208, "#B5382F"), (306, "#B5382F")))
    shirt = f'<path d="M172 436 Q250 396 330 436 L346 668 Q250 690 156 668 Z" fill="#4DA3FF" stroke="{INK}" stroke-width="10"/>'
    if w:
        shirt = (f'<path d="M172 436 Q250 396 330 436 L346 668 Q250 690 156 668 Z" fill="#fff" stroke="{INK}" stroke-width="10"/>'
                 f'<path d="M172 436 L212 424 L250 540 L290 424 L330 436 L346 668 Q250 690 156 668 Z" fill="#20222E" stroke="{INK}" stroke-width="8"/>'
                 f'<path d="M250 432 l-44 -24 v48 z M250 432 l44 -24 v48 z" fill="#FF4D5E" stroke="{INK}" stroke-width="7"/>'
                 + "".join(f'<circle cx="250" cy="{y}" r="7" fill="#FFD23F"/>' for y in (572, 606, 640)))
    else:
        shirt += f'<path d="M250 424 l-20 26 l12 96 l8 14 l8 -14 l12 -96 z" fill="#FF4D5E" stroke="{INK}" stroke-width="7"/>'
    coat = "" if w else (f'<g class="coat"><path d="M168 432 L214 418 L236 560 L232 706 Q170 712 116 690 Z M332 432 L286 418 L264 560 L268 706 Q330 712 384 690 Z" fill="#fff" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>'
        f'<path d="M136 610 h58 v52 h-60 z" fill="#EEF2F8" stroke="{INK}" stroke-width="6"/><rect x="284" y="536" width="66" height="34" rx="7" fill="{INK}"/><text x="317" y="561" text-anchor="middle" font-size="25" fill="#FFD23F">AI</text></g>')
    steth = "" if w else (f'<g class="steth"><path d="M206 424 Q196 548 250 556 Q306 548 294 424" fill="none" stroke="{INK}" stroke-width="20"/><path d="M206 424 Q196 548 250 556 Q306 548 294 424" fill="none" stroke="#3DDC97" stroke-width="9"/>'
        f'<circle cx="250" cy="588" r="26" fill="#C9D3E2" stroke="{INK}" stroke-width="8"/><circle cx="250" cy="588" r="10" fill="#fff"/></g>')
    if arm == "point":
        a1, a2 = tube("M176 462 Q110 520 62 470", sl) + glove(36, 452, "point", 12, -1), tube("M326 462 Q420 520 372 610", sl) + glove(352, 622)
    elif arm == "tray":
        a1 = tube("M176 462 Q60 580 32 440", sl)
        a1 += glove(32, 424, "open", -90)
        a2 = tube("M326 462 Q420 530 322 590", sl) + f'<path d="M286 588 h84 v96 h-84 z" fill="#fff" stroke="{INK}" stroke-width="8"/><path d="M300 588 v92 M356 588 v92" stroke="#FF4D5E" stroke-width="6"/>' + glove(316, 588, "fist", 0, -1)
    else:   # 난처한 두 손
        a1, a2 = tube("M176 462 Q90 550 128 610", sl) + glove(140, 614), tube("M326 462 Q440 500 404 400", sl) + glove(402, 380, "open", -75)
    hair = f'<path d="M112 250 Q100 96 250 92 Q400 96 388 250 Q398 370 366 440 Q340 420 330 380 L170 380 Q160 420 134 440 Q102 370 112 250 Z" fill="#5A3425" stroke="{INK}" stroke-width="10"/>'
    face = f'<path d="M136 236 Q136 140 250 140 Q364 140 364 236 Q364 392 250 404 Q136 392 136 236 Z" fill="#FFDFC4" stroke="{INK}" stroke-width="9"/>'
    bang = f'<path d="M132 236 Q140 128 250 126 Q360 128 368 236 Q326 214 306 176 Q256 226 132 236 Z" fill="#5A3425" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
    cap = (f'<path d="M150 134 Q250 90 350 134 L346 176 Q250 138 154 176 Z" fill="#1C2C50" stroke="{INK}" stroke-width="9"/><path d="M250 18 L436 92 L250 156 L64 92 Z" fill="#2B4478" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>'
           f'<path d="M250 88 Q340 92 398 116 V186" fill="none" stroke="#FFD23F" stroke-width="9"/><path d="M384 184 h28 l8 48 h-44 z" fill="#FFD23F" stroke="{INK}" stroke-width="6"/>')
    if mood == "smile":
        ey = f'<path d="M166 284 Q196 238 226 284 M274 284 Q304 238 334 284" fill="none" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
        shut, br = "M206 338 Q250 384 294 338", ""
    else:
        ey = eye(196, 268, 36, 44, dx) + eye(304, 268, 36, 44, dx)
        br = {"stern": "M158 212 L226 230 M342 212 L274 230", "worry": "M162 226 L222 204 M338 226 L278 204"}[mood]
        br = f'<path d="{br}" stroke="{INK}" stroke-width="13" stroke-linecap="round"/>'
        shut = "M216 354 Q250 340 284 354" if mood == "stern" else "M212 352 q18 -16 36 0 t36 0"
    gl = f'<circle cx="196" cy="268" r="54" fill="rgba(255,255,255,.14)" stroke="{INK}" stroke-width="9"/><circle cx="304" cy="268" r="54" fill="rgba(255,255,255,.14)" stroke="{INK}" stroke-width="9"/>'
    ck = '<ellipse cx="160" cy="336" rx="20" ry="11" fill="#FF9E94"/><ellipse cx="340" cy="336" rx="20" ry="11" fill="#FF9E94"/>'
    return f'{legs}{a2}{shirt}{coat}{steth}<g class="head">{hair}{face}{ck}{ey}{gl}{bang}{br}{cap}{mouth(250, 346, shut)}</g>{a1}'


def gungB(arm="no", mood="mad", dx=9):
    legs = "".join(tube(f"M{x} 680 Q{x + b} 750 {x} 812", "#4DA3FF", 32) for x, b in ((214, -10), (290, 10)))
    legs += "".join(f'<path d="M{x - 42} 860 Q{x - 42} 808 {x + 4} 808 Q{x + 64} 808 {x + 62} 860 Z" fill="#FFD23F" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>' for x in (200, 300))
    body = (f'<path d="M172 474 Q250 440 330 474 L348 690 Q250 716 154 690 Z" fill="#FFF3D6" stroke="{INK}" stroke-width="10"/>'
            + "".join(f'<path d="M{x} 470 L{x2} 700" stroke="#FFB84D" stroke-width="13"/>' for x, x2 in ((200, 188), (236, 232), (270, 272), (304, 314))) + f'<path d="M172 474 Q250 440 330 474 L348 690 Q250 716 154 690 Z" fill="none" stroke="{INK}" stroke-width="10"/>')
    pain = '<g class="pain">' + "".join(f'<path d="M0 -64 l12 -20 l-12 -14 l14 -22" transform="translate(236 572) rotate({r})" fill="none" stroke="#FF3344" stroke-width="13" stroke-linejoin="round" stroke-linecap="round"/>' for r in (-70, -25, 25, 70)) + '</g>'
    a1 = tube("M178 510 Q92 600 200 588", "#4DA3FF", 36) + glove(236, 584, "fist")
    if arm == "no":
        a2 = tube("M326 510 Q420 560 416 470", "#4DA3FF", 36) + f'<g class="wag">{glove(418, 442, "open", -80)}</g>'
    elif arm == "point":
        a2 = tube("M326 510 Q380 560 436 510", "#4DA3FF", 36) + glove(458, 500, "point", -12)
    else:
        a2 = tube("M326 510 Q430 580 330 624", "#4DA3FF", 36) + glove(318, 622, "fist", 0, -1)
    head = f'<circle cx="250" cy="292" r="176" fill="url(#gb)" stroke="{INK}" stroke-width="11"/><path d="M130 204 Q166 142 232 136" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="17" stroke-linecap="round"/>'
    ey = eye(184, 282, 42, 52, dx) + eye(324, 282, 42, 52, dx)
    gl = "".join(f'<rect x="{x}" y="214" width="124" height="136" rx="26" fill="rgba(255,255,255,.12)" stroke="{INK}" stroke-width="13"/>' for x in (122, 262)) + f'<path d="M246 276 h16" stroke="{INK}" stroke-width="13"/>'
    br = {"mad": "M124 176 L226 204 M384 176 L282 204", "smug": "M126 190 L224 188 M384 168 L284 184", "ok": "M126 188 Q170 160 222 184 M286 184 Q336 160 384 188"}[mood]
    shut = {"mad": "M216 404 Q254 382 294 404", "smug": "M210 392 Q262 416 304 380", "ok": "M200 384 Q254 432 308 384"}[mood]
    sweat = "".join(f'<path class="sw" d="M{x} {y} q-20 32 0 42 q20 -10 0 -42 z" fill="#8FE3FF" stroke="{INK}" stroke-width="6"/>' for x, y in ((92, 240), (112, 344), (414, 224), (398, 354)))
    return f'<defs><radialGradient id="gb" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="#7CC0FF"/><stop offset=".6" stop-color="#4DA3FF"/><stop offset="1" stop-color="#2878D6"/></radialGradient></defs>{legs}{a2}{body}{pain}{a1}<g class="head">{head}{ey}{gl}<path d="{br}" stroke="{INK}" stroke-width="16" stroke-linecap="round" fill="none"/>{mouth(254, 392, shut, 36)}{sweat}</g>'


def cloche(style="b"):
    s = f'stroke="{INK}" stroke-width="{9 if style == "b" else 6}"'
    return (f'<g class="card"><rect x="-84" y="-104" width="168" height="98" rx="12" fill="#FFF7DF" {s}/><text x="0" y="-38" text-anchor="middle" font-size="46" fill="#17131A">속쓰림</text></g>'
            f'<ellipse cx="0" cy="0" rx="140" ry="20" fill="#C9D3E2" {s}/><g class="lid"><path d="M-108 -8 Q-104 -122 0 -122 Q104 -122 108 -8 Z" fill="#DCE4EF" {s}/><circle cx="0" cy="-132" r="14" fill="#FFD23F" {s}/><path d="M-70 -36 Q-62 -88 -24 -98" stroke="#fff" stroke-width="13" fill="none" stroke-linecap="round"/></g>')


def bgB(kind):
    if kind == "er":
        return ('<svg class="bg" viewBox="0 0 1080 1920"><defs><linearGradient id="w" x2="0" y2="1"><stop stop-color="#264457"/><stop offset="1" stop-color="#8FB6BE"/></linearGradient><linearGradient id="f" x2="0" y2="1"><stop stop-color="#6E97A3"/><stop offset="1" stop-color="#16262F"/></linearGradient></defs>'
            '<g filter="url(#soft)"><rect width="1080" height="1340" fill="url(#w)"/><rect y="1330" width="1080" height="590" fill="url(#f)"/><rect y="1296" width="1080" height="42" fill="#3B5F6D"/>'
            '<rect x="300" y="640" width="480" height="690" fill="#D9EEF0"/><rect x="322" y="664" width="208" height="666" fill="#A9D2D8"/><rect x="550" y="664" width="208" height="666" fill="#A9D2D8"/><rect x="356" y="730" width="140" height="230" fill="#F4FFFF"/><rect x="584" y="730" width="140" height="230" fill="#F4FFFF"/>'
            '<rect x="40" y="760" width="180" height="300" rx="16" fill="#3E6474"/><rect x="860" y="760" width="180" height="300" rx="16" fill="#3E6474"/><path d="M300 1338 L780 1338 L980 1920 L100 1920 Z" fill="#CDEBEE" opacity=".22"/></g>'
            '<rect x="330" y="520" width="420" height="116" rx="18" fill="#E22B3C"/><text x="540" y="603" text-anchor="middle" font-size="78" fill="#fff">응급실</text></svg>')
    if kind == "rest":
        fold = "".join(f'<rect x="{x}" width="68" height="1380" fill="{"#8E1626" if (x // 68) % 2 else "#B52236"}"/>' for x in range(0, 1080, 68))
        return (f'<svg class="bg" viewBox="0 0 1080 1920"><defs><radialGradient id="sp" cx=".6" cy=".5" r=".6"><stop stop-color="#FFE9A8" stop-opacity=".62"/><stop offset="1" stop-color="#22060C" stop-opacity=".45"/></radialGradient></defs><g filter="url(#soft)">{fold}<rect y="1340" width="1080" height="580" fill="#5B2A1B"/><rect y="1328" width="1080" height="26" fill="#E8B84B"/></g><rect width="1080" height="1920" fill="url(#sp)"/></svg>')
    c1, c2 = {"red": ("#FF6A5B", "#A81C32"), "teal": ("#59C7B6", "#12596A"), "yel": ("#FFCF5A", "#E2791F")}[kind]
    rays = "".join(f'<path d="M540 900 L{540 + 1700 * __import__("math").cos(a * .2618):.0f} {900 + 1700 * __import__("math").sin(a * .2618):.0f} L{540 + 1700 * __import__("math").cos((a + .5) * .2618):.0f} {900 + 1700 * __import__("math").sin((a + .5) * .2618):.0f} Z" fill="#fff" opacity=".13"/>' for a in range(24))
    return f'<svg class="bg" viewBox="0 0 1080 1920"><defs><radialGradient id="q{kind}" cy=".45"><stop stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient></defs><rect width="1080" height="1920" fill="url(#q{kind})"/>{rays}</svg>'


def put(svg, cls, x, y, h):
    return f'<svg class="ch {cls}" style="left:{x}px;top:{y}px;width:{h * 500 // 900}px;height:{h}px" viewBox="0 0 500 900">{svg}</svg>'


# ───────── A: 낙서 ─────────
def hanaA(mode="doc", mood="stern", arm="point"):
    k = f'stroke="{INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"'
    w = mode == "waiter"
    s = f'<path d="M214 660 L206 812 L168 818 M284 660 L292 812 L330 820" fill="none" {k}/>'
    s += f'<path d="M184 452 L318 446 L334 668 L168 672 Z" fill="{"#2A2A33" if w else "#5AA9F5"}" {k}/>'
    if w:
        s += f'<path d="M222 450 L250 520 L282 448 Z" fill="#fff" {k}/><path d="M250 456 l-30 -18 l2 36 z M250 456 l30 -20 l-2 38 z" fill="#E8323F" {k}/>'
    else:
        s += f'<path d="M240 452 l-6 70 l16 22 l14 -22 l-8 -70 z" fill="#E8323F" {k}/>'
        s += f'<g class="coat"><path d="M178 446 L222 446 L232 700 L128 706 Z M326 442 L280 446 L268 700 L374 698 Z" fill="#fff" {k}/><text x="318" y="570" text-anchor="middle" font-size="34" fill="{INK}">AI</text></g>'
        s += f'<g class="steth"><path d="M212 440 Q206 560 248 566 Q300 560 288 440" fill="none" {k}/><circle cx="248" cy="588" r="21" fill="#BFC7D1" {k}/></g>'
    s += f'<path d="M124 210 Q116 104 248 106 Q388 100 380 214 Q396 340 372 442 L322 428 L320 330 L168 336 L176 436 L120 440 Q102 330 124 210 Z" fill="#6B3E26" {k}/>'
    s += f'<g class="head"><path d="M150 226 Q160 150 250 154 Q352 148 352 238 Q356 396 246 400 Q146 390 150 226 Z" fill="#FFDCC0" {k}/><path d="M146 232 Q152 148 252 148 Q352 146 358 228 Q312 208 296 178 Q240 226 146 232 Z" fill="#6B3E26" {k}/>'
    s += f'<path d="M250 40 L424 98 L256 160 L78 104 Z" fill="#27375E" {k}/><path d="M252 98 L392 118 L394 196" fill="none" stroke="#F2B600" stroke-width="10"/><path d="M380 194 l28 0 l6 40 l-38 2 z" fill="#F2B600"/>'
    s += f'<circle cx="202" cy="278" r="42" fill="#fff" {k}/><circle cx="302" cy="276" r="44" fill="#fff" {k}/><path d="M244 276 L258 276" {k}/>'
    if mood == "smile":
        s += f'<path d="M180 288 Q202 254 224 288 M280 286 Q302 252 324 286" fill="none" {k}/>'; shut = "M206 342 Q250 390 298 340"
    else:
        s += f'<circle cx="192" cy="282" r="11" fill="{INK}"/><circle cx="292" cy="280" r="11" fill="{INK}"/>'
        s += f'<path d="{"M170 224 L228 238 M336 220 L280 238" if mood == "stern" else "M170 236 L226 216 M336 234 L282 214"}" {k}/>'
        shut = "M224 356 L280 354" if mood == "stern" else "M216 358 q16 -14 32 0 t34 -2"
    s += f'<path class="mc" d="{shut}" fill="none" {k}/><path class="mo" d="M222 340 Q250 330 280 342 Q276 384 250 384 Q224 382 222 340 Z" fill="#8A1F2B" {k}/></g>'
    s += {"point": f'<path d="M186 480 L96 510 L24 470 M26 470 l22 -14 M26 470 l10 24 M320 478 L392 560 L352 624" fill="none" {k}/>',
          "tray": f'<path d="M186 480 L90 550 L36 440 M320 478 L398 548 L330 590 M20 438 l32 0" fill="none" {k}/><path d="M300 588 l64 -4 l4 84 l-66 4 z" fill="#fff" {k}/>',
          "worry": f'<path d="M186 480 L104 560 L130 640 M320 478 L410 500 L420 396 M420 396 l-18 -20 M420 396 l0 -26 M420 396 l18 -18" fill="none" {k}/>'}[arm]
    return s


def gungA(arm="no", mood="mad"):
    k = f'stroke="{INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"'
    s = f'<path d="M226 660 L214 814 L254 820 M282 658 L300 812 L340 816" fill="none" {k}/><path d="M192 468 L310 470 L326 668 L180 672 Z" fill="#FFE9B0" {k}/>'
    s += '<g class="pain">' + "".join(f'<path d="M0 -56 l10 -18 l-10 -12 l12 -22" transform="translate(238 566) rotate({r})" fill="none" stroke="#F0212F" stroke-width="10"/>' for r in (-65, -20, 25, 70)) + '</g>'
    s += f'<path d="M194 496 L120 566 L228 568" fill="none" {k}/><circle cx="238" cy="568" r="20" fill="#5AA9F5" {k}/>'
    s += {"no": f'<g class="wag"><path d="M312 500 L402 540 L432 446 M432 446 l-22 -18 M432 446 l2 -30 M432 446 l24 -16" fill="none" {k}/></g>',
          "point": f'<path d="M312 500 L380 540 L464 500 M464 500 l-26 -4 M464 500 l-16 20" fill="none" {k}/>',
          "rest": f'<path d="M312 500 L390 570 L320 620" fill="none" {k}/>'}[arm]
    s += f'<g class="head"><path d="M84 300 Q78 126 250 122 Q424 120 420 296 Q418 476 246 474 Q88 470 84 300 Z" fill="#5AA9F5" {k}/><path d="M124 232 L238 228 L242 336 L126 342 Z M268 228 L384 226 L386 334 L272 338 Z" fill="#fff" {k} /><path d="M240 276 L270 274" {k}/>'
    s += f'<circle cx="196" cy="288" r="13" fill="{INK}"/><circle cx="340" cy="286" r="13" fill="{INK}"/><path d="{ {"mad": "M126 188 L226 212 M388 182 L282 210", "smug": "M128 202 L226 200 M386 178 L284 194", "ok": "M126 206 Q178 170 226 202 M284 200 Q336 168 386 204"}[mood] }" fill="none" {k}/>'
    shut = {"mad": "M212 402 Q250 380 296 402", "smug": "M208 390 Q262 414 306 378", "ok": "M196 380 Q252 432 314 378"}[mood]
    s += f'<path class="mc" d="{shut}" fill="none" {k}/><path class="mo" d="M212 380 Q252 366 296 380 Q290 438 254 438 Q216 436 212 380 Z" fill="#8A1F2B" {k}/>'
    s += "".join(f'<path class="sw" d="M{x} {y} q-18 28 0 38 q18 -10 0 -38 z" fill="#7FD6FF" {k}/>' for x, y in ((66, 220), (52, 326), (442, 206), (446, 330))) + '</g>'
    return s


def erA(x, y, s=1.0):
    k = f'stroke="{INK}" stroke-width="7" stroke-linejoin="round"'
    return f'<svg class="ch" style="left:{x}px;top:{y}px;width:{430 * s:.0f}px;height:{400 * s:.0f}px" viewBox="0 0 430 400"><path d="M20 84 L410 74 L414 386 L16 390 Z" fill="#F1F3F5" {k}/><path d="M80 24 L352 18 L354 108 L82 114 Z" fill="#E8323F" {k}/><text x="217" y="90" text-anchor="middle" font-size="68" fill="#fff">응급실</text><path d="M158 200 L272 198 L274 386 L156 388 Z M215 200 L215 386" fill="#A9D8E6" {k}/><path d="M56 170 h62 v62 h-62 z M312 166 h62 v62 h-62 z" fill="#A9D8E6" {k}/></svg>'


def bill(style):
    k = f'stroke="{INK}" stroke-width="{9 if style == "b" else 7}" stroke-linejoin="round"'
    rows = "".join(f'<path d="M50 {y} h{w}" stroke="#9AA3AE" stroke-width="10"/><path d="M230 {y} h66" stroke="#9AA3AE" stroke-width="10"/>' for y, w in ((150, 120), (196, 90), (242, 130), (288, 100)))
    return f'<svg class="ch bill" viewBox="0 0 350 560"><path d="M14 14 H336 V520 l-32 26 l-32 -26 l-32 26 l-32 -26 l-32 26 l-32 -26 l-32 26 l-32 -26 l-32 26 l-32 -26 Z" fill="#fff" {k}/><text x="175" y="94" text-anchor="middle" font-size="62" fill="{INK}">진료비</text>{rows}<text x="175" y="430" text-anchor="middle" font-size="92" fill="#E8323F">₩₩₩</text></svg>'


def tray(x, y, w, style):
    return f'<svg class="ch tray" style="left:{x}px;top:{y}px;width:{w}px;height:{w * .75:.0f}px" viewBox="-160 -200 320 240">{cloche(style)}</svg>'


def memo(style):
    """'전에도 이러다 말았음' 회상 말풍선: 멀쩡하던 궁금이."""
    face = (gungB("rest", "ok") if style == "b" else gungA("rest", "ok"))
    return (f'<svg class="ch memo" viewBox="0 0 520 440"><path d="M110 380 Q10 350 40 250 Q0 130 130 110 Q180 10 300 50 Q430 20 460 140 Q540 240 440 320 Q400 420 260 390 Q180 420 110 380 Z" fill="#fff" stroke="{INK}" stroke-width="9"/>'
            f'<g transform="translate(56 62) scale(.38)" class="calm">{face}</g><text x="348" y="212" text-anchor="middle" font-size="58" fill="{INK}">지난번</text></svg>')
