"""위스키 편 그림 부품(2판, 2026-12-05 운영자 "허접하다" 지적 뒤 다시 그림).
원칙: 빛은 왼쪽 위 · 유리는 투명(가장자리만 밝게) + 반사 줄 · 술은 호박색 그라데이션 + 표면 타원 · 바 위 그림자와 호박색 빛 고임 ·
배경은 흐린 보케(빛망울) · 상표는 그리지 않는다(상표 없는 라벨 + 숫자만)."""
import math
import random

INK = '#120A05'
PERSP = 0.2


def defs(p):
    return f'''<defs>
  <filter id="{p}-b4" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="{p}-b10" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"/></filter>
  <filter id="{p}-b22" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>
  <filter id="{p}-glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="{p}-shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="6" dy="10" stdDeviation="8" flood-color="#000" flood-opacity="0.55"/></filter>
  <linearGradient id="{p}-a12" x1="0" x2="1"><stop offset="0" stop-color="#8F5A12"/><stop offset="0.3" stop-color="#E9B04A"/><stop offset="0.42" stop-color="#FFE3A0"/><stop offset="0.7" stop-color="#D08C25"/><stop offset="1" stop-color="#7A4A0C"/></linearGradient>
  <linearGradient id="{p}-a18" x1="0" x2="1"><stop offset="0" stop-color="#4A1A05"/><stop offset="0.3" stop-color="#A9461A"/><stop offset="0.42" stop-color="#E7894A"/><stop offset="0.7" stop-color="#8E3610"/><stop offset="1" stop-color="#3A1404"/></linearGradient>
  <linearGradient id="{p}-lshade" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.38"/></linearGradient>
  <linearGradient id="{p}-glass" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.34"/><stop offset="0.13" stop-color="#fff" stop-opacity="0.07"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.02"/><stop offset="0.86" stop-color="#fff" stop-opacity="0.06"/><stop offset="1" stop-color="#fff" stop-opacity="0.3"/></linearGradient>
  <linearGradient id="{p}-bglass" x1="0" x2="1"><stop offset="0" stop-color="#DDE7E2" stop-opacity="0.5"/><stop offset="0.12" stop-color="#fff" stop-opacity="0.1"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.03"/><stop offset="0.88" stop-color="#fff" stop-opacity="0.08"/><stop offset="1" stop-color="#C9D6D0" stop-opacity="0.45"/></linearGradient>
  <linearGradient id="{p}-bar" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#6B3D1C"/><stop offset="0.08" stop-color="#4A2812"/><stop offset="1" stop-color="#1E0F06"/></linearGradient>
  <linearGradient id="{p}-wood" x1="0" x2="1"><stop offset="0" stop-color="#3A1E0C"/><stop offset="0.25" stop-color="#8A5328"/><stop offset="0.42" stop-color="#A86A36"/><stop offset="0.7" stop-color="#6E3F1C"/><stop offset="1" stop-color="#2A1408"/></linearGradient>
  <linearGradient id="{p}-cork" x1="0" x2="1"><stop offset="0" stop-color="#3B2412"/><stop offset="0.35" stop-color="#9A6A3E"/><stop offset="1" stop-color="#2E1A0C"/></linearGradient>
  <linearGradient id="{p}-label" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#F7EBCD"/><stop offset="1" stop-color="#E3CD9A"/></linearGradient>
  <linearGradient id="{p}-metal" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#6E6A64"/><stop offset="0.35" stop-color="#2E2B28"/><stop offset="1" stop-color="#151311"/></linearGradient>
  <linearGradient id="{p}-gold" x1="0" x2="1"><stop offset="0" stop-color="#8C6A22"/><stop offset="0.45" stop-color="#F3D27A"/><stop offset="1" stop-color="#9A7426"/></linearGradient>
  <radialGradient id="{p}-caustic"><stop offset="0" stop-color="#FFC266" stop-opacity="0.85"/><stop offset="1" stop-color="#FFC266" stop-opacity="0"/></radialGradient>
  <radialGradient id="{p}-caustic18"><stop offset="0" stop-color="#F0803A" stop-opacity="0.8"/><stop offset="1" stop-color="#F0803A" stop-opacity="0"/></radialGradient>
  <radialGradient id="{p}-shad"><stop offset="0" stop-color="#000" stop-opacity="0.6"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
  <radialGradient id="{p}-head" cx="0.4" cy="0.38"><stop offset="0" stop-color="#B07440"/><stop offset="0.7" stop-color="#7A4721"/><stop offset="1" stop-color="#4A2810"/></radialGradient>
  <radialGradient id="{p}-honey"><stop offset="0" stop-color="#FFB547" stop-opacity="0.55"/><stop offset="1" stop-color="#FFB547" stop-opacity="0"/></radialGradient>
  <linearGradient id="{p}-sea" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#3E7DA6"/><stop offset="1" stop-color="#173A57"/></linearGradient>
  <linearGradient id="{p}-sky" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2B3E5E"/><stop offset="1" stop-color="#8098B4"/></linearGradient>
</defs>'''


# ---------- 배경 ----------
def bokeh(p, seed=3, n=16, y0=440, y1=860, colors=('#FFC266', '#FFE2A8', '#F59E5B', '#C9D8FF')):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        x, y, rad = r.randint(60, 1020), r.randint(y0, y1), r.randint(18, 58)
        out.append(f'<circle cx="{x}" cy="{y}" r="{rad}" fill="{r.choice(colors)}" opacity="{r.uniform(0.10, 0.28):.2f}" filter="url(#{p}-b10)"/>')
    return f'<g>{"".join(out)}</g>'


def bar(p, y=850):
    """바 상판: 먼 쪽 모서리 하이라이트 + 나뭇결."""
    grain = ''.join(f'<path d="M-400 {y + d} C300 {y + d - 6} 760 {y + d + 8} 1480 {y + d - 2}" stroke="#2A1508" stroke-opacity="0.45" stroke-width="3" fill="none"/>' for d in (34, 70, 112, 150))
    return (f'<rect x="-400" y="{y}" width="1880" height="{max(40, 1900 - y)}" fill="url(#{p}-bar)"/>{grain}'
            f'<rect x="-400" y="{y}" width="1880" height="5" fill="#A36A3A" opacity="0.85"/>')


def backdrop(p, top='#2A160B', bot='#0D0704'):
    """바 뒤 벽: 따뜻한 어둠(카메라가 당겨도 가장자리가 안 비도록 넓게)."""
    return (f'<linearGradient id="{p}-wall" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{bot}"/><stop offset="0.6" stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient>'
            f'<rect x="-400" y="-600" width="1880" height="2600" fill="url(#{p}-wall)"/>')


def vignette():
    return ('<rect x="0" y="424" width="1080" height="612" fill="none" stroke="#000" stroke-opacity="0.35" stroke-width="120" style="filter: blur(40px)"/>')


# ---------- 글렌캐런 잔 ----------
_GK = [(0, 24), (0.1, 58), (0.28, 80), (0.42, 80), (0.62, 64), (0.82, 50), (1.0, 47)]


def _gw(t):
    for (t0, w0), (t1, w1) in zip(_GK, _GK[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0); u = (1 - math.cos(math.pi * u)) / 2
            return w0 + (w1 - w0) * u
    return _GK[-1][1]


def glencairn(p, i, cx, base, age, level=0.34, H=232, tag=True, tag_above=False):
    """위스키 시음 잔(글렌캐런). base = 잔 바닥이 바에 닿는 y. age 12/18 로 술 색이 다르다."""
    y0 = base - 44; yr = y0 - H
    def Y(t):
        return y0 - H * t
    ts = [k / 40 for k in range(41)]
    left = [(cx - _gw(t), Y(t)) for t in ts]
    right = [(cx + _gw(t), Y(t)) for t in reversed(ts)]
    body = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in left + right) + ' Z'
    lt = [k / 40 * level for k in range(41)]
    liq = ('M' + ' L'.join(f'{cx - _gw(t) + 6:.1f} {Y(t):.1f}' for t in [0.03] + lt[1:])
           + ' L' + ' L'.join(f'{cx + _gw(t) - 6:.1f} {Y(t):.1f}' for t in reversed([0.03] + lt[1:])) + ' Z')
    lw = _gw(level) - 6; ly = Y(level)
    hl = 'M' + ' L'.join(f'{cx - _gw(t) + 13:.1f} {Y(t):.1f}' for t in [k / 20 for k in range(3, 17)])
    hr = 'M' + ' L'.join(f'{cx + _gw(t) - 12:.1f} {Y(t):.1f}' for t in [k / 20 for k in range(5, 12)])
    surf = '#FFD98A' if age == 12 else '#E99A5C'
    caus = 'caustic' if age == 12 else 'caustic18'
    tag_svg = ''
    ty = (yr - _gw(1) * PERSP - 82) if tag_above else base + 32
    if tag:
        tag_svg = (f'<g filter="url(#{p}-shadow)"><rect x="{cx - 70}" y="{ty:.0f}" width="140" height="58" rx="10" fill="#17110C" stroke="url(#{p}-gold)" stroke-width="4"/>'
                   f'<text x="{cx}" y="{ty + 42:.0f}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="38" fill="#F3D27A">{age}년</text></g>')
    return (f'<g id="{i}">'
            f'<ellipse cx="{cx + 46}" cy="{base + 6}" rx="118" ry="22" fill="url(#{p}-{caus})"/>'
            f'<ellipse cx="{cx - 22}" cy="{base + 2}" rx="78" ry="13" fill="url(#{p}-shad)"/>'
            # 받침·대
            f'<path d="M{cx - 58} {base - 6} Q{cx} {base + 10} {cx + 58} {base - 6} L{cx + 52} {base - 20} Q{cx} {base - 10} {cx - 52} {base - 20} Z" fill="url(#{p}-glass)" stroke="#fff" stroke-opacity="0.7" stroke-width="3"/>'
            f'<path d="M{cx - 14} {base - 18} L{cx - 22} {y0 + 2} L{cx + 22} {y0 + 2} L{cx + 14} {base - 18} Z" fill="url(#{p}-glass)" stroke="#fff" stroke-opacity="0.6" stroke-width="3"/>'
            f'<ellipse cx="{cx}" cy="{y0 - 4}" rx="22" ry="7" fill="#fff" fill-opacity="0.18"/>'
            # 술
            f'<path d="{liq}" fill="url(#{p}-a{age})"/><path d="{liq}" fill="url(#{p}-lshade)"/>'
            f'<ellipse cx="{cx}" cy="{ly:.1f}" rx="{lw:.1f}" ry="{lw * PERSP:.1f}" fill="{surf}" stroke="#fff" stroke-opacity="0.5" stroke-width="2"/>'
            f'<path d="M{cx - lw * 0.7:.1f} {ly - lw * PERSP * 0.3:.1f} Q{cx - lw * 0.2:.1f} {ly - lw * PERSP * 0.9:.1f} {cx + lw * 0.3:.1f} {ly - lw * PERSP * 0.8:.1f}" stroke="#fff" stroke-opacity="0.6" stroke-width="3" fill="none"/>'
            # 유리
            f'<path d="{body}" fill="url(#{p}-glass)" stroke="#fff" stroke-opacity="0.78" stroke-width="3.5" stroke-linejoin="round"/>'
            f'<ellipse cx="{cx}" cy="{yr:.1f}" rx="{_gw(1):.1f}" ry="{_gw(1) * PERSP:.1f}" fill="#fff" fill-opacity="0.04" stroke="#fff" stroke-opacity="0.85" stroke-width="3.5"/>'
            f'<path d="{hl}" stroke="#fff" stroke-opacity="0.62" stroke-width="7" stroke-linecap="round" fill="none"/>'
            f'<path d="{hr}" stroke="#fff" stroke-opacity="0.28" stroke-width="4" stroke-linecap="round" fill="none"/>'
            f'<circle cx="{cx - _gw(0.9) + 16:.1f}" cy="{Y(0.9):.1f}" r="4" fill="#fff" opacity="0.9"/>'
            f'{tag_svg}</g>')


# ---------- 위스키 병(상표 없음) ----------
def bottle(p, i, cx, base, age, s=1.0, extra=''):
    w, sh, nk, top = 92, base - 292, base - 348, base - 388
    body = (f'M{cx - w + 10} {base} Q{cx - w} {base} {cx - w} {base - 14} L{cx - w} {sh + 26} '
            f'C{cx - w} {sh - 26} {cx - 26} {sh - 22} {cx - 25} {nk} L{cx - 24} {top} L{cx + 24} {top} L{cx + 25} {nk} '
            f'C{cx + 26} {sh - 22} {cx + w} {sh - 26} {cx + w} {sh + 26} L{cx + w} {base - 14} Q{cx + w} {base} {cx + w - 10} {base} Z')
    lw, ltop = w - 9, sh + 18
    liq = f'M{cx - lw} {base - 16} L{cx - lw} {ltop} L{cx + lw} {ltop} L{cx + lw} {base - 16} Q{cx} {base - 8} {cx - lw} {base - 16} Z'
    col = '#2A1508'
    lab_y, lab_h = base - 236, 150
    tr = f'translate({cx} {base}) scale({s}) translate({-cx} {-base})'
    return (f'<g id="{i}"><g transform="{tr}">'
            f'<ellipse cx="{cx + 60}" cy="{base + 8}" rx="150" ry="26" fill="url(#{p}-caustic{"" if age == 12 else "18"})"/>'
            f'<ellipse cx="{cx - 30}" cy="{base + 2}" rx="120" ry="18" fill="url(#{p}-shad)"/>'
            f'<path d="{liq}" fill="url(#{p}-a{age})"/><path d="{liq}" fill="url(#{p}-lshade)"/>'
            f'<rect x="{cx - lw}" y="{ltop - 3}" width="{2 * lw}" height="7" fill="#fff" opacity="0.35"/>'
            f'<path d="{body}" fill="url(#{p}-bglass)" stroke="#E9F1EC" stroke-opacity="0.8" stroke-width="4" stroke-linejoin="round"/>'
            # 라벨: 크림 종이 + 금테 + 숫자만
            f'<rect x="{cx - 74}" y="{lab_y}" width="148" height="{lab_h}" rx="6" fill="url(#{p}-label)" stroke="#8C6A22" stroke-width="2"/>'
            f'<rect x="{cx - 66}" y="{lab_y + 8}" width="132" height="{lab_h - 16}" rx="4" fill="none" stroke="url(#{p}-gold)" stroke-width="3"/>'
            f'<text x="{cx}" y="{lab_y + 34}" text-anchor="middle" font-family="Pretendard" font-weight="700" font-size="15" letter-spacing="2" fill="{col}" data-layout-ignore="">SINGLE MALT</text>'
            f'<text x="{cx}" y="{lab_y + 100}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="66" fill="{col}">{age}</text>'
            f'<text x="{cx}" y="{lab_y + 128}" text-anchor="middle" font-family="Pretendard" font-weight="700" font-size="16" letter-spacing="4" fill="{col}" data-layout-ignore="">YEARS</text>'
            # 반사
            f'<path d="M{cx - w + 14} {sh + 40} L{cx - w + 14} {base - 26}" stroke="#fff" stroke-opacity="0.5" stroke-width="10" stroke-linecap="round"/>'
            f'<path d="M{cx + w - 12} {sh + 60} L{cx + w - 12} {base - 40}" stroke="#fff" stroke-opacity="0.22" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{cx - 15} {nk + 6} L{cx - 15} {top + 8}" stroke="#fff" stroke-opacity="0.5" stroke-width="5" stroke-linecap="round"/>'
            # 코르크 마개
            f'<rect x="{cx - 22}" y="{top - 14}" width="44" height="20" fill="#C9A27A" stroke="{INK}" stroke-width="2"/>'
            f'<rect x="{cx - 38}" y="{top - 62}" width="76" height="50" rx="12" fill="url(#{p}-cork)" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="{cx - 38}" y="{top - 30}" width="76" height="6" fill="url(#{p}-gold)"/>'
            f'{extra}</g></g>')


# ---------- 오크통 ----------
def _bw(y, top, bot, wend, wmid):
    t = (y - top) / (bot - top)
    return wend + (wmid - wend) * math.sin(math.pi * t)


def barrel_front(p, i, cx=540, top=520, bot=1010, wend=200, wmid=246, liq_id=None, start_lv=None):
    ys = list(range(top, bot + 1, 10))
    outline = 'M' + ' L'.join(f'{cx - _bw(y, top, bot, wend, wmid):.1f} {y}' for y in ys) + ' L' + ' L'.join(f'{cx + _bw(y, top, bot, wend, wmid):.1f} {y}' for y in reversed(ys)) + ' Z'
    seams = ''.join(f'<path d="M{cx + k * wend / 4.5:.0f} {top} Q{cx + k * wmid / 4.5:.0f} {(top + bot) / 2} {cx + k * wend / 4.5:.0f} {bot}" stroke="#1E0F06" stroke-opacity="0.55" stroke-width="3" fill="none"/>' for k in range(-4, 5))
    tones = ''.join(f'<path d="M{cx + k * wend / 4.5:.0f} {top} Q{cx + k * wmid / 4.5:.0f} {(top + bot) / 2} {cx + k * wend / 4.5:.0f} {bot} L{cx + (k + 1) * wend / 4.5:.0f} {bot} Q{cx + (k + 1) * wmid / 4.5:.0f} {(top + bot) / 2} {cx + (k + 1) * wend / 4.5:.0f} {top} Z" fill="#000" opacity="0.07"/>' for k in range(-4, 4, 2))
    def hoop(y):
        w = _bw(y, top, bot, wend, wmid) + 3
        return (f'<path d="M{cx - w:.0f} {y} Q{cx} {y + 22} {cx + w:.0f} {y}" stroke="url(#{p}-metal)" stroke-width="22" fill="none"/>'
                f'<path d="M{cx - w + 4:.0f} {y - 8} Q{cx} {y + 13} {cx + w - 4:.0f} {y - 8}" stroke="#9C958B" stroke-opacity="0.7" stroke-width="3" fill="none"/>'
                + ''.join(f'<circle cx="{cx + d * w * 0.8:.0f}" cy="{y + 9 - 4 * abs(d)}" r="4" fill="#B8B0A4"/>' for d in (-0.7, -0.2, 0.3, 0.8)))
    win = ''
    if liq_id:
        wx0, wx1, wy0, wy1 = cx - 82, cx + 82, top + 120, bot - 110
        win = (f'<clipPath id="{p}-win"><rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}" rx="16"/></clipPath>'
               f'<rect x="{wx0 - 8}" y="{wy0 - 8}" width="{wx1 - wx0 + 16}" height="{wy1 - wy0 + 16}" rx="22" fill="#1A0C04" stroke="#C98A5A" stroke-width="4"/>'
               f'<g clip-path="url(#{p}-win)"><rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}" fill="#130903"/>'
               f'<g id="{liq_id}"><rect x="{wx0}" y="{start_lv}" width="{wx1 - wx0}" height="{bot}" fill="url(#{p}-a18)"/>'
               f'<rect x="{wx0}" y="{start_lv}" width="{wx1 - wx0}" height="8" fill="#F2A464" opacity="0.9"/>'
               + ''.join(f'<circle cx="{wx0 + 20 + (k * 37) % 120}" cy="{start_lv + 40 + (k * 53) % 200}" r="{3 + k % 3}" fill="#FFD9A8" opacity="0.5"/>' for k in range(10))
               + f'</g></g>'
               f'<line x1="{wx0 - 14}" x2="{wx1 + 14}" y1="{start_lv}" y2="{start_lv}" stroke="#FDE68A" stroke-width="4" stroke-dasharray="12 9"/>'
               f'<path d="M{wx0 + 10} {wy0 + 8} L{wx0 + 10} {wy1 - 8}" stroke="#fff" stroke-opacity="0.25" stroke-width="8" stroke-linecap="round"/>')
    return (f'<g id="{i}"><ellipse cx="{cx}" cy="{bot + 6}" rx="{wmid * 1.15:.0f}" ry="30" fill="url(#{p}-shad)"/>'
            f'<path d="{outline}" fill="url(#{p}-wood)" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>{tones}{seams}'
            f'{hoop(top + 46)}{hoop(top + 150)}{hoop(bot - 150)}{hoop(bot - 46)}'
            f'<ellipse cx="{cx}" cy="{top + 2}" rx="{wend - 8}" ry="16" fill="#5A3218" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="{cx}" cy="{top + 2}" rx="15" ry="6" fill="#1A0C04"/>{win}</g>')


def barrel_head(p, i, cx, cy, r, text='', dim=False):
    """통을 눕혀 쌓았을 때 보이는 둥근 뚜껑. text 는 분필 글씨."""
    clip = f'{p}-hc{i}'
    staves = ''.join(f'<line x1="{cx + d}" x2="{cx + d}" y1="{cy - r}" y2="{cy + r}" stroke="#2A1508" stroke-opacity="0.5" stroke-width="2.5"/>' for d in range(-r, r, max(8, r // 4)))
    chalk = (f'<text x="{cx}" y="{cy + r * 0.2:.0f}" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="{r * 0.52:.0f}" '
             f'fill="#F5F1E6" opacity="0.93" transform="rotate(-5 {cx} {cy})">{text}</text>') if text else ''
    return (f'<g id="{i}"{" opacity=\"0.5\"" if dim else ""}><clipPath id="{clip}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<circle cx="{cx + 6}" cy="{cy + 10}" r="{r}" fill="#000" opacity="0.4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{p}-head)"/>'
            f'<g clip-path="url(#{clip})">{staves}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - 5}" fill="none" stroke="url(#{p}-metal)" stroke-width="{max(6, r // 9)}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.62:.0f}" fill="none" stroke="#2A1508" stroke-opacity="0.45" stroke-width="3"/>{chalk}</g>')


def warehouse(p, y0=470):
    """숙성 창고: 뒤로 쌓인 통 머리들(흐리게) + 비스듬한 빛줄기."""
    rows = ''
    for row, (y, r, n) in enumerate([(y0, 62, 9), (y0 + 128, 62, 9), (y0 + 256, 62, 9)]):
        off = 0 if row % 2 == 0 else 62
        rows += ''.join(barrel_head(p, f'{p}-wh{row}-{k}', 40 + off + k * 124, y, r, dim=True) for k in range(n))
    return (f'<rect x="-400" y="-600" width="1880" height="2600" fill="#0E0905"/><g opacity="0.55">{rows}</g>'
            f'<rect x="-400" y="-600" width="1880" height="2600" fill="#0E0905" opacity="0.35"/>'
            f'<polygon points="60,424 300,424 640,1036 260,1036" fill="#FFE2A8" opacity="0.09" filter="url(#{p}-b22)"/>')


# ---------- 작은 소품 ----------
def lemon(i, x, y, s=1.0):
    seg = ''.join(f'<line x1="0" y1="0" x2="{26 * math.cos(a):.1f}" y2="{26 * math.sin(a):.1f}" stroke="#fff" stroke-width="3"/>' for a in [k * math.pi / 4 for k in range(8)])
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})"><circle r="38" fill="#F5C518" stroke="{INK}" stroke-width="3"/>'
            f'<circle r="32" fill="#FFF6B0"/><circle r="28" fill="#FFE45C"/>{seg}<circle r="4" fill="#FFF6B0"/>'
            f'<path d="M-24 -18 A30 30 0 0 1 4 -30" stroke="#fff" stroke-opacity="0.8" stroke-width="4" fill="none"/></g></g>')


def apple(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">'
            f'<path d="M0 -24 C-20 -42 -48 -26 -44 4 C-40 30 -20 44 0 36 C20 44 40 30 44 4 C48 -26 20 -42 0 -24 Z" fill="#8FD14F" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-30 -14 C-34 0 -30 14 -22 22" stroke="#fff" stroke-opacity="0.6" stroke-width="6" stroke-linecap="round" fill="none"/>'
            f'<path d="M0 -24 L3 -42" stroke="#5A3A1A" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M4 -36 C16 -50 30 -44 30 -40 C20 -30 10 -32 4 -36 Z" fill="#4D9A2A" stroke="{INK}" stroke-width="2"/></g></g>')


def peach(i, x, y, s=1.0):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">'
            f'<defs><radialGradient id="{i}-g" cx="0.35" cy="0.35"><stop offset="0" stop-color="#FFD0A0"/><stop offset="0.6" stop-color="#F7865A"/><stop offset="1" stop-color="#C8443A"/></radialGradient></defs>'
            f'<circle r="40" fill="url(#{i}-g)" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M2 -38 C-14 -10 -10 20 4 38" stroke="#B5403A" stroke-opacity="0.6" stroke-width="3" fill="none"/>'
            f'<path d="M2 -38 C14 -56 34 -52 36 -46 C24 -36 12 -36 2 -38 Z" fill="#4D9A2A" stroke="{INK}" stroke-width="2"/></g></g>')


def raisins(i, x, y, s=1.0):
    pts = [(-18, 8), (6, 14), (-4, -10), (20, -4), (-26, -14), (14, 24)]
    rs = ''.join(f'<ellipse cx="{a}" cy="{b}" rx="15" ry="11" fill="#4A1C36" stroke="{INK}" stroke-width="2.5" transform="rotate({(a * 7) % 50} {a} {b})"/>'
                 f'<ellipse cx="{a - 4}" cy="{b - 4}" rx="5" ry="3" fill="#fff" opacity="0.35"/>' for a, b in pts)
    return f'<g id="{i}" opacity="0"><g transform="translate({x} {y}) scale({s})">{rs}</g></g>'


def shard(i, x, y):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y})">'
            f'<defs><linearGradient id="{i}-g" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#FF8A6A"/><stop offset="1" stop-color="#B91C1C"/></linearGradient></defs>'
            f'<path d="M0 -62 L18 -22 L58 -30 L30 4 L52 44 L8 26 L-14 62 L-20 20 L-60 22 L-30 -8 L-48 -44 L-10 -26 Z" fill="url(#{i}-g)" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M-6 -40 L8 -20" stroke="#fff" stroke-opacity="0.7" stroke-width="5" stroke-linecap="round"/></g></g>')


def orb(i, x, y):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y})">'
            f'<defs><radialGradient id="{i}-g" cx="0.35" cy="0.32"><stop offset="0" stop-color="#FFE9B8"/><stop offset="0.45" stop-color="#E9A04A"/><stop offset="1" stop-color="#8E4A12"/></radialGradient></defs>'
            f'<circle r="56" fill="url(#{i}-g)" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="-18" cy="-22" rx="16" ry="10" fill="#fff" opacity="0.7"/></g></g>')


def angel(p, i, x, y):
    wing = lambda sx: (f'<path transform="translate({x + sx * 26} {y - 10}) scale({sx} 1)" d="M0 0 C14 -30 50 -44 74 -30 C60 -26 66 -16 54 -12 C64 -6 56 4 44 2 C48 10 34 16 22 10 C16 14 6 10 0 0 Z" '
                       f'fill="#FFFFFF" stroke="#C9D3EA" stroke-width="2.5"/>')
    return (f'<g id="{i}" opacity="0"><g filter="url(#{p}-glow)">{wing(1)}{wing(-1)}'
            f'<path d="M{x} {y - 44} C{x + 26} {y - 10} {x + 28} {y + 22} {x} {y + 36} C{x - 28} {y + 22} {x - 26} {y - 10} {x} {y - 44} Z" fill="url(#{p}-a12)" stroke="#7A4A0C" stroke-width="3"/>'
            f'<circle cx="{x - 8}" cy="{y + 2}" r="4" fill="#3B1F0E"/><circle cx="{x + 8}" cy="{y + 2}" r="4" fill="#3B1F0E"/>'
            f'<path d="M{x - 7} {y + 14} Q{x} {y + 20} {x + 7} {y + 14}" stroke="#3B1F0E" stroke-width="3" fill="none" stroke-linecap="round"/>'
            f'<ellipse cx="{x}" cy="{y - 58}" rx="26" ry="8" fill="none" stroke="#FDE68A" stroke-width="6"/></g></g>')


def wisps(p, prefix, x, y, n=5, color='#FFF3DF', width=10):
    out = []
    for k in range(n):
        dx = (k - n / 2) * 18
        out.append(f'<path id="{prefix}{k}" d="M{x + dx} {y} C{x + dx - 30} {y - 50} {x + dx + 30} {y - 90} {x + dx} {y - 140} C{x + dx - 24} {y - 180} {x + dx + 20} {y - 210} {x + dx} {y - 250}" '
                   f'stroke="{color}" stroke-opacity="0.55" stroke-width="{width}" stroke-linecap="round" fill="none" filter="url(#{p}-b4)" opacity="0"/>')
    return ''.join(out)


def islay(p, i, x0=84, x1=540, y_h=740, y_b=905):
    """바다·절벽·피트 연기 — 12년 뒤 배경."""
    waves = ''.join(f'<path id="{i}-w{k}" d="M{x0 - 60} {y_h + 30 + k * 40} q30 -14 60 0 t60 0 t60 0 t60 0 t60 0 t60 0 t60 0 t60 0 t60 0" stroke="#CFE7F7" stroke-opacity="{0.6 - k * 0.12:.2f}" stroke-width="5" fill="none"/>' for k in range(4))
    return (f'<g id="{i}" opacity="0"><clipPath id="{i}-clip"><rect x="{x0}" y="424" width="{x1 - x0}" height="{y_b - 424}" rx="24"/></clipPath><g clip-path="url(#{i}-clip)">'
            f'<rect x="{x0}" y="424" width="{x1 - x0}" height="{y_h - 424}" fill="url(#{p}-sky)"/>'
            f'<rect x="{x0}" y="{y_h}" width="{x1 - x0}" height="{y_b - y_h}" fill="url(#{p}-sea)"/>'
            f'<path d="M{x0} {y_h + 4} L{x0 + 40} {y_h - 60} L{x0 + 110} {y_h - 48} L{x0 + 160} {y_h - 96} L{x0 + 230} {y_h - 70} L{x0 + 260} {y_h + 4} Z" fill="#1C2A36"/>'
            f'{waves}{wisps(p, f"{i}-s", x0 + 330, y_h - 10, 5, "#D1D5DB", 16)}</g>'
            f'<rect x="{x0}" y="424" width="{x1 - x0}" height="{y_b - 424}" rx="24" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-width="3"/></g>')


def honey(p, i, x0=540, x1=996, y_b=905):
    drops = ''.join(f'<path id="{i}-d{k}" d="M{x0 + 60 + k * 90} 424 L{x0 + 60 + k * 90} {470 + (k % 3) * 40} q0 22 -12 26 q12 4 12 -26" stroke="#E9A23B" stroke-width="10" stroke-linecap="round" fill="#E9A23B" opacity="0.9"/>' for k in range(5))
    return (f'<g id="{i}" opacity="0"><clipPath id="{i}-clip"><rect x="{x0}" y="424" width="{x1 - x0}" height="{y_b - 424}" rx="24"/></clipPath><g clip-path="url(#{i}-clip)">'
            f'<rect x="{x0}" y="424" width="{x1 - x0}" height="{y_b - 424}" fill="#3A1E0A"/>'
            f'<circle cx="{(x0 + x1) / 2}" cy="640" r="260" fill="url(#{p}-honey)"/>{drops}</g>'
            f'<rect x="{x0}" y="424" width="{x1 - x0}" height="{y_b - 424}" rx="24" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-width="3"/></g>')


def kettlebell(i, x, y):
    return (f'<g id="{i}" opacity="0"><g transform="translate({x} {y})">'
            f'<path d="M-30 -40 C-30 -76 30 -76 30 -40" stroke="#2B2B2B" stroke-width="16" fill="none" stroke-linecap="round"/>'
            f'<circle r="48" cy="10" fill="#333" stroke="{INK}" stroke-width="4"/><ellipse cx="-16" cy="-6" rx="12" ry="8" fill="#fff" opacity="0.25"/>'
            f'<text y="24" text-anchor="middle" font-family="Wanted Sans" font-weight="800" font-size="34" fill="#FDE68A">묵직</text></g></g>')
