"""사케 편 그림 부품(SVG 문자열, 화면 좌표 1080×1920). 상표·실제 병 사진 없음 — 라벨에는 한자 낱말만.
배경·바·빛망울은 위스키 편 whisky_art 를 그대로 쓴다."""
INK = '#0E1525'


def defs(p):
    return f'''<defs>
  <linearGradient id="{p}-cer" x1="0" x2="1"><stop offset="0" stop-color="#E9E2D3"/><stop offset="0.45" stop-color="#FFFDF7"/><stop offset="1" stop-color="#C9BFAE"/></linearGradient>
  <linearGradient id="{p}-ind" x1="0" x2="1"><stop offset="0" stop-color="#1E3A8A"/><stop offset="0.5" stop-color="#3B5BB5"/><stop offset="1" stop-color="#172C6B"/></linearGradient>
  <linearGradient id="{p}-gls" x1="0" x2="1"><stop offset="0" stop-color="#DDEFFF" stop-opacity="0.55"/><stop offset="0.3" stop-color="#FFFFFF" stop-opacity="0.25"/><stop offset="1" stop-color="#BFD8F2" stop-opacity="0.5"/></linearGradient>
  <linearGradient id="{p}-btl" x1="0" x2="1"><stop offset="0" stop-color="#0F3D2E"/><stop offset="0.4" stop-color="#2F7A5C"/><stop offset="1" stop-color="#0B2E22"/></linearGradient>
  <linearGradient id="{p}-sake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6D8"/><stop offset="1" stop-color="#F1E2B0"/></linearGradient>
  <linearGradient id="{p}-merc" x1="0" x2="1"><stop offset="0" stop-color="#B91C1C"/><stop offset="0.5" stop-color="#F87171"/><stop offset="1" stop-color="#991B1B"/></linearGradient>
  <linearGradient id="{p}-soju" x1="0" x2="1"><stop offset="0" stop-color="#7FD3A0" stop-opacity="0.75"/><stop offset="0.5" stop-color="#C9F2D6" stop-opacity="0.5"/><stop offset="1" stop-color="#5FB884" stop-opacity="0.8"/></linearGradient>
  <filter id="{p}-soft"><feGaussianBlur stdDeviation="6"/></filter>
  <linearGradient id="{p}-sgl" x1="0" x2="1"><stop offset="0" stop-color="#062418"/><stop offset="0.18" stop-color="#1D6B4C"/><stop offset="0.42" stop-color="#2E8A63"/><stop offset="0.7" stop-color="#14523A"/><stop offset="1" stop-color="#041A11"/></linearGradient>
  <linearGradient id="{p}-sspec" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.25" stop-color="#fff" stop-opacity="0.75"/><stop offset="0.8" stop-color="#fff" stop-opacity="0.35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <linearGradient id="{p}-washi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFDF5"/><stop offset="0.6" stop-color="#F6EEDC"/><stop offset="1" stop-color="#E9DDC2"/></linearGradient>
  <linearGradient id="{p}-sgold" x1="0" x2="1"><stop offset="0" stop-color="#7A5512"/><stop offset="0.35" stop-color="#F3D27A"/><stop offset="0.55" stop-color="#C9962E"/><stop offset="1" stop-color="#6B4A10"/></linearGradient>
  <radialGradient id="{p}-glaze" cx="0.35" cy="0.4" r="0.75"><stop offset="0" stop-color="#5B7FD6"/><stop offset="0.55" stop-color="#2A4A9E"/><stop offset="1" stop-color="#121F4F"/></radialGradient>
  <linearGradient id="{p}-drip" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F1EA"/><stop offset="1" stop-color="#D9D3C4"/></linearGradient>
  <radialGradient id="{p}-cup" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.7" stop-color="#F1EBDD"/><stop offset="1" stop-color="#CFC5B1"/></radialGradient>
  <radialGradient id="{p}-cupin" cx="0.5" cy="0.4" r="0.6"><stop offset="0" stop-color="#FFF9E6"/><stop offset="1" stop-color="#EBDDB5"/></radialGradient>
</defs>'''


BRUSH = "'Yuji Syuku', 'Wanted Sans'"


def tokkuri(p, i, cx, base, s=1.0, color='ind'):
    """도쿠리(술병): 남색 유약 + 위에서 흘러내린 흰 유약, 굽, 청해파 띠, 하이라이트."""
    body = 'M-22 -250 C-24 -230 -18 -205 -16 -190 C-60 -170 -78 -110 -72 -60 C-66 -14 -40 0 0 0 C40 0 66 -14 72 -60 C78 -110 60 -170 16 -190 C18 -205 24 -230 22 -250 Z'
    drip = ('M-22 -250 C-24 -230 -18 -205 -16 -190 C-40 -180 -54 -165 -60 -150 C-50 -140 -46 -128 -40 -132 C-34 -118 -28 -112 -22 -124 '
            'C-14 -108 -6 -104 2 -120 C10 -110 18 -106 24 -126 C32 -116 40 -118 44 -134 C50 -128 56 -136 60 -150 C54 -165 40 -180 16 -190 '
            'C18 -205 24 -230 22 -250 Z')
    waves = ''.join(f'<path d="M{x - 14} -62 A14 14 0 0 1 {x + 14} -62" stroke="#E8EEFF" stroke-width="3" fill="none" opacity="0.7"/>'
                    f'<path d="M{x - 8} -62 A8 8 0 0 1 {x + 8} -62" stroke="#E8EEFF" stroke-width="3" fill="none" opacity="0.7"/>' for x in range(-56, 60, 28))
    speck = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#0B1538" opacity="0.5"/>' for x, y, r in
                    [(-40, -90, 2), (30, -70, 2.5), (50, -100, 1.8), (-20, -40, 2), (10, -30, 1.6), (-55, -60, 1.8), (40, -40, 2)])
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="74" ry="12" fill="#000" opacity="0.4"/>'
            f'<clipPath id="{i}-cl"><path d="{body}"/></clipPath>'
            f'<path d="{body}" fill="url(#{p}-glaze)"/>'
            f'<g clip-path="url(#{i}-cl)">{speck}<path d="{drip}" fill="url(#{p}-drip)"/>'
            f'<rect x="-80" y="-12" width="160" height="20" fill="#C9A77E"/>'
            f'<rect x="-80" y="-80" width="160" height="26" fill="#1A2D6E" opacity="0.55"/>{waves}'
            f'<path d="M-52 -40 C-62 -90 -52 -140 -30 -168" stroke="url(#{p}-sspec)" stroke-width="12" stroke-linecap="round" fill="none"/>'
            f'<path d="M58 -40 C66 -90 58 -130 44 -158" stroke="#9FB6F0" stroke-width="4" fill="none" opacity="0.5"/></g>'
            f'<path d="{body}" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-250" rx="25" ry="8" fill="#2A2620" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="0" cy="-249" rx="16" ry="4" fill="#FFF3D6" opacity="0.8"/>'
            f'</g></g>')


def ochoko(p, i, cx, base, s=1.0, fill=True):
    """오초코(작은 잔): 안쪽 자노메(남색 동심원)와 술이 보이게 위에서 내려다본 각도."""
    liq = f'<ellipse cx="0" cy="-60" rx="48" ry="13" fill="#FFF4D0" opacity="0.55"/>' if fill else ''
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="3" rx="50" ry="9" fill="#000" opacity="0.35"/>'
            f'<path d="M-60 -62 C-56 -22 -30 -4 0 -4 C30 -4 56 -22 60 -62 Z" fill="url(#{p}-cup)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-20 -6 L-18 2 L18 2 L20 -6" fill="#D8CDB6" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="0" cy="-62" rx="60" ry="17" fill="url(#{p}-cupin)" stroke="{INK}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="-60" rx="34" ry="9.5" fill="none" stroke="#1F3F98" stroke-width="5"/>'
            f'<ellipse cx="0" cy="-60" rx="15" ry="4.2" fill="none" stroke="#1F3F98" stroke-width="5"/>{liq}'
            f'<ellipse cx="-24" cy="-66" rx="12" ry="3" fill="#fff" opacity="0.8"/>'
            f'<path d="M-44 -48 C-40 -30 -28 -18 -14 -14" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none" opacity="0.7"/>'
            f'</g></g>')


def _torn(x0, y0, w, h, seed=7):
    """찢은 화지 가장자리: 위·아래 가장자리를 살짝 들쭉날쭉하게."""
    import random
    r = random.Random(seed)
    top = ' '.join(f'L{x0 + w * k / 10:.1f} {y0 + r.uniform(-3, 3):.1f}' for k in range(1, 11))
    bot = ' '.join(f'L{x0 + w - w * k / 10:.1f} {y0 + h + r.uniform(-3, 3):.1f}' for k in range(1, 11))
    return f'M{x0} {y0} {top} L{x0 + w} {y0 + h} {bot} Z'


def sake_bottle(p, i, cx, base, s=1.0, label_id=None, labels=('吟醸',), frost=False):
    """사케 병(상표 없음): 초록 유리 + 반사광, 금박 마개와 화지 목띠, 찢은 화지 라벨에 붓글씨, 붉은 낙관.
    labels: 라벨에 차례로 바꿔 띄울 한자 낱말들 — 각 낱말은 id {label_id}-{k}."""
    lid = label_id or f'{i}-lb'
    def stack(w):   # 세로 글씨: 한 글자씩 아래로 쌓는다(SVG writing-mode 는 렌더러마다 눕는다)
        fs = 74 if len(w) <= 2 else 58
        step = fs * 1.02
        y0 = -190 - step * (len(w) - 1) / 2
        return ''.join(f'<text x="-4" y="{y0 + j * step:.0f}" text-anchor="middle" dominant-baseline="central" font-family="{BRUSH}" '
                       f'font-size="{fs}" fill="#111">{ch}</text>' for j, ch in enumerate(w))
    words = ''.join(f'<g id="{lid}-{k}" opacity="{1 if k == 0 else 0}">{stack(w)}</g>' for k, w in enumerate(labels))
    body = 'M-22 -440 L-22 -360 C-22 -330 -70 -322 -70 -272 L-70 -12 C-70 -4 -63 0 -55 0 L55 0 C63 0 70 -4 70 -12 L70 -272 C70 -322 22 -330 22 -360 L22 -440 Z'
    fibers = ''.join(f'<path d="M{x} {y} q8 -3 16 1" stroke="#CDBE9E" stroke-width="1.4" fill="none" opacity="0.7"/>' for x, y in
                     [(-46, -276), (20, -262), (-30, -120), (26, -104), (-40, -200), (30, -230), (-10, -96), (34, -150)])
    fr = ''.join(f'<g><ellipse cx="{x}" cy="{y}" rx="{r * 0.8}" ry="{r}" fill="#DFF1FF" opacity="0.75"/><circle cx="{x - r * 0.3}" cy="{y - r * 0.4}" r="{r * 0.3}" fill="#fff"/></g>'
                 for x, y, r in [(-60, -140, 6), (-56, -70, 5), (60, -168, 6), (62, -96, 5), (-64, -30, 4), (58, -40, 5), (-62, -220, 4), (60, -250, 4)]) if frost else ''
    mist = f'<rect x="-70" y="-300" width="140" height="300" fill="#E8F6FF" opacity="0.14"/>' if frost else ''
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="84" ry="13" fill="#000" opacity="0.4"/>'
            f'<ellipse cx="0" cy="10" rx="50" ry="6" fill="#2E8A63" opacity="0.25"/>'
            f'<clipPath id="{i}-cl"><path d="{body}"/></clipPath>'
            f'<path d="{body}" fill="url(#{p}-sgl)"/>'
            f'<g clip-path="url(#{i}-cl)">{mist}'
            f'<rect x="-50" y="-330" width="16" height="320" rx="8" fill="url(#{p}-sspec)"/>'
            f'<rect x="-28" y="-300" width="5" height="280" rx="2.5" fill="#fff" opacity="0.25"/>'
            f'<rect x="54" y="-300" width="6" height="290" rx="3" fill="#7FE0B0" opacity="0.35"/>'
            f'<rect x="-14" y="-440" width="7" height="90" rx="3.5" fill="#fff" opacity="0.45"/>'
            f'<ellipse cx="0" cy="-6" rx="60" ry="8" fill="#7FE0B0" opacity="0.25"/></g>'
            f'<path d="{body}" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            # 목: 화지 목띠 + 금박 마개
            f'<path d="M-24 -400 L24 -400 L26 -366 L-26 -366 Z" fill="#B91C1C" stroke="{INK}" stroke-width="3.5"/>'
            f'<path d="M-24 -392 L24 -392" stroke="#FDE68A" stroke-width="3"/>'
            f'<rect x="-27" y="-470" width="54" height="38" rx="7" fill="url(#{p}-sgold)" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-27 -458 L27 -458 M-27 -446 L27 -446" stroke="#6B4A10" stroke-width="2" opacity="0.7"/>'
            # 라벨
            f'<path d="{_torn(-58, -300, 116, 222)}" fill="#000" opacity="0.25" transform="translate(3 4)"/>'
            f'<path d="{_torn(-58, -300, 116, 222)}" fill="url(#{p}-washi)" stroke="#5B4A2E" stroke-width="2.5"/>{fibers}'
            f'<path d="M36 -286 L36 -108" stroke="#9A8A6A" stroke-width="2" stroke-dasharray="6 5" opacity="0.8"/>'
            f'<path d="M46 -286 L46 -150" stroke="#9A8A6A" stroke-width="2" stroke-dasharray="4 6" opacity="0.6"/>{words}'
            f'<rect x="22" y="-122" width="26" height="26" rx="3" fill="#C81E1E" transform="rotate(-4 35 -109)"/>'
            f'<text x="35" y="-108" text-anchor="middle" dominant-baseline="central" font-family="{BRUSH}" font-size="20" fill="#FFF1E6" data-layout-ignore transform="rotate(-4 35 -109)">酒</text>'
            f'{fr}</g></g>')


def T2Y(t, y0=900, k=7.0):
    return round(y0 - t * k, 1)


def thermometer(p, i, cx, y0=900, k=7.0, tmax=58, merc_id=None):
    """세로 온도계. 수은 기둥 id={merc_id}, 높이는 scaleY 로 움직인다(svgOrigin 은 cx y0)."""
    top = T2Y(tmax, y0, k)
    ticks = ''.join(f'<line x1="{cx + 26}" y1="{T2Y(v, y0, k)}" x2="{cx + (46 if v % 10 == 0 else 38)}" y2="{T2Y(v, y0, k)}" stroke="{INK}" stroke-width="4"/>' for v in range(0, 56, 5))
    mid = merc_id or f'{i}-m'
    return (f'<g id="{i}">'
            f'<rect x="{cx - 30}" y="{top - 20}" width="60" height="{y0 - top + 40}" rx="30" fill="#F8FAFC" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="{cx}" cy="{y0 + 34}" r="44" fill="url(#{p}-merc)" stroke="{INK}" stroke-width="6"/>'
            f'<rect id="{mid}" x="{cx - 13}" y="{top}" width="26" height="{y0 - top + 20}" rx="13" fill="url(#{p}-merc)"/>'
            f'<circle cx="{cx - 12}" cy="{y0 + 22}" r="10" fill="#fff" opacity="0.5"/>{ticks}</g>')


def highball(p, i, cx, base, s=1.0):
    """하이볼 잔: 얼음 3개({i}-ice0..2), 사케 층({i}-sk), 탄산 층({i}-sd), 거품({i}-b0..7)."""
    ice = ''.join(f'<g id="{i}-ice{k}"><rect x="{x}" y="{y}" width="58" height="58" rx="10" fill="#EAF6FF" fill-opacity="0.8" stroke="#9CC9EE" stroke-width="4" transform="rotate({r} {x + 29} {y + 29})"/></g>'
                  for k, (x, y, r) in enumerate([(-62, -150, 12), (4, -200, -8), (-30, -250, 20)]))
    bub = ''.join(f'<circle id="{i}-b{k}" cx="{-50 + k * 14}" cy="-40" r="{4 + k % 3}" fill="#fff" opacity="0"/>' for k in range(8))
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="80" ry="12" fill="#000" opacity="0.3"/>'
            f'<clipPath id="{i}-clip"><path d="M-72 -330 L-66 -8 C-66 -3 -62 0 -56 0 L56 0 C62 0 66 -3 66 -8 L72 -330 Z"/></clipPath>'
            f'<g clip-path="url(#{i}-clip)">'
            f'<rect id="{i}-sk" x="-80" y="-160" width="160" height="170" fill="#F4E7BA" opacity="0"/>'
            f'<rect id="{i}-sd" x="-80" y="-300" width="160" height="140" fill="#E6F3FA" opacity="0"/>{ice}{bub}</g>'
            f'<path d="M-72 -330 L-66 -8 C-66 -3 -62 0 -56 0 L56 0 C62 0 66 -3 66 -8 L72 -330" fill="url(#{p}-gls)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-330" rx="72" ry="12" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-52 -300 L-48 -40" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0.5"/>'
            f'</g></g>')


def water_glass(p, i, cx, base, s=1.0, level_id=None):
    """물잔. 물 높이는 {level_id} 를 scaleY 로(svgOrigin 바닥)."""
    lv = level_id or f'{i}-w'
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="64" ry="10" fill="#000" opacity="0.3"/>'
            f'<path id="{lv}" d="M-56 -150 L-52 -8 C-52 -3 -48 0 -44 0 L44 0 C48 0 52 -3 52 -8 L56 -150 Z" fill="#9AD3F5" opacity="0.75"/>'
            f'<path d="M-62 -230 L-52 -8 C-52 -3 -48 0 -44 0 L44 0 C48 0 52 -3 52 -8 L62 -230" fill="url(#{p}-gls)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-230" rx="62" ry="11" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-44 -200 L-40 -30" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity="0.55"/>'
            f'</g></g>')


def soju_glass(p, i, cx, base, s=1.0):
    """초록빛 소주잔(상표 없음)."""
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="3" rx="44" ry="8" fill="#000" opacity="0.3"/>'
            f'<path d="M-46 -120 L-38 -6 C-38 -2 -34 0 -30 0 L30 0 C34 0 38 -2 38 -6 L46 -120 Z" fill="url(#{p}-soju)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-40 -70 L40 -70 L38 -6 C38 -2 34 0 30 0 L-30 0 C-34 0 -38 -2 -38 -6 Z" fill="#EFFFF4" opacity="0.6"/>'
            f'<ellipse cx="0" cy="-120" rx="46" ry="9" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'</g></g>')


def steam(i, cx, y, n=3, h=110):
    """김 줄기 n개(id {i}{k}). 위로 피어오르는 S자."""
    return ''.join(f'<path id="{i}{k}" d="M{cx - 26 + k * 26} {y} C{cx - 46 + k * 26} {y - h * 0.3} {cx - 6 + k * 26} {y - h * 0.6} {cx - 26 + k * 26} {y - h}" '
                   f'stroke="#FFF7EA" stroke-width="10" stroke-linecap="round" fill="none" opacity="0"/>' for k in range(n))


def banana(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">'
            f'<path d="M-40 -10 C-20 30 30 30 46 -16 C30 10 -10 12 -40 -10 Z" fill="#FDE047" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M44 -16 L50 -26" stroke="#4D3B12" stroke-width="6" stroke-linecap="round"/></g></g>')
