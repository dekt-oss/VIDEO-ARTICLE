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
</defs>'''


def tokkuri(p, i, cx, base, s=1.0, color='ind'):
    """도쿠리(술병): 목이 잘록한 도자기. color: ind(남색 유약) | cer(흰 도자기)."""
    f = f'url(#{p}-{color})'
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="70" ry="12" fill="#000" opacity="0.35"/>'
            f'<path d="M-22 -250 C-24 -230 -18 -205 -16 -190 C-60 -170 -78 -110 -72 -60 C-66 -14 -40 0 0 0 C40 0 66 -14 72 -60 C78 -110 60 -170 16 -190 C18 -205 24 -230 22 -250 Z" fill="{f}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-250" rx="26" ry="8" fill="#0B1220" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-50 -120 C-48 -150 -36 -165 -24 -172" stroke="#fff" stroke-width="8" stroke-linecap="round" fill="none" opacity="0.55"/>'
            f'<path d="M-70 -80 C-30 -70 30 -70 70 -80" stroke="#FFFDF7" stroke-width="6" fill="none" opacity="0.5"/>'
            f'</g></g>')


def ochoko(p, i, cx, base, s=1.0, fill=True):
    """오초코(작은 잔)."""
    liq = f'<ellipse cx="0" cy="-58" rx="50" ry="10" fill="url(#{p}-sake)" opacity="0.95"/>' if fill else ''
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="3" rx="48" ry="9" fill="#000" opacity="0.3"/>'
            f'<path d="M-58 -62 C-54 -20 -30 0 0 0 C30 0 54 -20 58 -62 Z" fill="url(#{p}-cer)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-62" rx="58" ry="12" fill="#F7F1E4" stroke="{INK}" stroke-width="5"/>{liq}'
            f'<circle cx="0" cy="-58" r="14" fill="none" stroke="#2B4C9B" stroke-width="5" opacity="0.8"/>'
            f'</g></g>')


def sake_bottle(p, i, cx, base, s=1.0, label_id=None, labels=('吟醸',), frost=False):
    """사케 병(상표 없음). labels: 라벨에 차례로 바꿔 띄울 한자 낱말들 — 각 낱말은 id {label_id}-{k}."""
    lid = label_id or f'{i}-lb'
    def stack(w):   # 세로 글씨: 한 글자씩 아래로 쌓는다(SVG writing-mode 는 렌더러마다 눕는다)
        fs = 64 if len(w) <= 2 else 52
        step = fs * 1.08
        y0 = -185 - step * (len(w) - 1) / 2
        return ''.join(f'<text x="0" y="{y0 + j * step:.0f}" text-anchor="middle" dominant-baseline="central" font-family="Wanted Sans" '
                       f'font-weight="800" font-size="{fs}" fill="{INK}">{ch}</text>' for j, ch in enumerate(w))
    words = ''.join(f'<g id="{lid}-{k}" opacity="{1 if k == 0 else 0}">{stack(w)}</g>' for k, w in enumerate(labels))
    fr = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#E6F4FF" opacity="0.85"/>' for x, y, r in
                 [(-48, -120, 5), (-40, -60, 4), (44, -150, 5), (50, -90, 4), (-30, -170, 3), (36, -40, 4), (-52, -30, 3)]) if frost else ''
    return (f'<g id="{i}"><g transform="translate({cx} {base}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="80" ry="12" fill="#000" opacity="0.35"/>'
            f'<path d="M-22 -440 L-22 -360 C-22 -330 -70 -320 -70 -270 L-70 -10 C-70 -3 -63 0 -56 0 L56 0 C63 0 70 -3 70 -10 L70 -270 C70 -320 22 -330 22 -360 L22 -440 Z" '
            f'fill="url(#{p}-btl)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="-25" y="-462" width="50" height="28" rx="6" fill="#D4A72C" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-54" y="-290" width="108" height="210" rx="10" fill="#FFF8EE" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-46" y="-282" width="92" height="194" rx="6" fill="none" stroke="#C2410C" stroke-width="3"/>{words}'
            f'<path d="M-52 -250 L-52 -40" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity="0.25"/>{fr}'
            f'</g></g>')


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
