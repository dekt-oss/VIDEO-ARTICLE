"""사케 3편(딴 사케) 전용 2.5D 부품 — art25 규칙 그대로(빛 왼쪽 위, 윗면 타원 = 가로 × PERSP).
병은 라벨 없음(특정 상품처럼 보이지 않게). 좌표: 병 바닥 중앙이 (cx, yb), 높이 위쪽으로 h."""
import math
from art25 import PERSP, INK

LIQ_PALE, LIQ_DEEP = '#F4ECCB', '#D9B25A'


def bottle_w(h):
    """사케 4홉병 반폭(옆모습). 목 24 → 어깨 곡선 → 몸통 88."""
    if h >= 330:
        return 24
    if h >= 240:
        t = (330 - h) / 90
        return 24 + 64 * math.sin(t * math.pi / 2) ** 1.4
    return 88


def _path(cx, yb, s, h0, h1, inset=0.0, step=6):
    hs = list(range(int(h0), int(h1) + 1, step)) + [h1]
    left = [(cx - (bottle_w(h) - inset) * s, yb - h * s) for h in hs]
    right = [(cx + (bottle_w(h) - inset) * s, yb - h * s) for h in reversed(hs)]
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in left + right) + ' Z'


def bottle(p, cx=540, yb=962, s=1.0, cap=True, liq_h=270, ids=True):
    """유리병 + 안의 술(옅은 색 + 진해지는 덧칠 #p-tint) + 뚜껑(#p-cap)."""
    q = (lambda n: f' id="{p}-{n}"') if ids else (lambda n: '')
    liq = _path(cx, yb, s, 10, liq_h, 7)
    lw = (bottle_w(liq_h) - 7) * s
    glass = _path(cx, yb, s, 0, 440)
    top_y, nw = yb - 440 * s, 24 * s
    bot_w = 88 * s
    out = (f'<ellipse cx="{cx}" cy="{yb + 6}" rx="{bot_w * 1.35:.0f}" ry="{bot_w * 0.26:.0f}" fill="url(#{p}-shadow)"/>'
           f'<path d="{liq}" fill="{LIQ_PALE}"/>'
           f'<path{q("tint")} d="{liq}" fill="{LIQ_DEEP}" opacity="0"/>'
           f'<ellipse{q("surf")} cx="{cx}" cy="{yb - liq_h * s:.1f}" rx="{lw:.1f}" ry="{lw * PERSP:.1f}" fill="#FFF9E2" stroke="#fff" stroke-opacity="0.6" stroke-width="2"/>'
           f'<path d="{glass}" fill="rgba(190,225,205,0.16)" stroke="{INK}" stroke-width="{5 * s:.1f}" stroke-linejoin="round"/>'
           f'<ellipse cx="{cx}" cy="{yb - 6 * s:.1f}" rx="{bot_w - 6 * s:.1f}" ry="{(bot_w - 6 * s) * PERSP:.1f}" fill="none" stroke="#DDEFE6" stroke-opacity="0.55" stroke-width="{4 * s:.1f}"/>'
           f'<path d="M{cx - 66 * s:.1f} {yb - 40 * s:.1f} L{cx - 66 * s:.1f} {yb - 230 * s:.1f} C{cx - 60 * s:.1f} {yb - 270 * s:.1f} {cx - 30 * s:.1f} {yb - 300 * s:.1f} {cx - 16 * s:.1f} {yb - 330 * s:.1f}" fill="none" stroke="#fff" stroke-opacity="0.5" stroke-width="{12 * s:.1f}" stroke-linecap="round"/>'
           f'<path d="M{cx + 70 * s:.1f} {yb - 60 * s:.1f} L{cx + 70 * s:.1f} {yb - 200 * s:.1f}" stroke="#fff" stroke-opacity="0.18" stroke-width="{6 * s:.1f}" stroke-linecap="round"/>'
           f'<ellipse cx="{cx}" cy="{top_y:.1f}" rx="{nw + 4 * s:.1f}" ry="{(nw + 4 * s) * PERSP:.1f}" fill="#20332A" stroke="{INK}" stroke-width="{4 * s:.1f}"/>')
    if cap:
        ch = 28 * s
        out += (f'<g{q("cap")}><rect x="{cx - nw - 6 * s:.1f}" y="{top_y - ch + 6 * s:.1f}" width="{2 * nw + 12 * s:.1f}" height="{ch:.1f}" rx="{5 * s:.1f}" fill="#C9A13B" stroke="{INK}" stroke-width="{4 * s:.1f}"/>'
                + ''.join(f'<path d="M{cx - nw + k * 9 * s:.1f} {top_y - ch + 12 * s:.1f} L{cx - nw + k * 9 * s:.1f} {top_y + 2 * s:.1f}" stroke="#8A6A12" stroke-width="{2 * s:.1f}"/>' for k in range(1, int(2 * nw / (9 * s))))
                + f'<ellipse cx="{cx}" cy="{top_y - ch + 6 * s:.1f}" rx="{nw + 6 * s:.1f}" ry="{(nw + 6 * s) * PERSP:.1f}" fill="#E6C25A" stroke="{INK}" stroke-width="{4 * s:.1f}"/></g>')
    return out


def wine_bottle(cx, yb, s=0.8):
    """비교용 와인병(어두운 초록, 라벨 없음)."""
    def w(h):
        if h >= 300:
            return 18
        if h >= 230:
            t = (300 - h) / 70
            return 18 + 58 * math.sin(t * math.pi / 2) ** 1.6
        return 76
    hs = list(range(0, 431, 6)) + [430]
    pts = [(cx - w(h) * s, yb - h * s) for h in hs] + [(cx + w(h) * s, yb - h * s) for h in reversed(hs)]
    d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ' Z'
    return (f'<path d="{d}" fill="#24402F" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M{cx - 54 * s:.1f} {yb - 30 * s:.1f} L{cx - 54 * s:.1f} {yb - 210 * s:.1f}" stroke="#fff" stroke-opacity="0.25" stroke-width="10" stroke-linecap="round"/>'
            f'<rect x="{cx - 20 * s:.1f}" y="{yb - 460 * s:.1f}" width="{40 * s:.1f}" height="{40 * s:.1f}" fill="#7A1F2B" stroke="{INK}" stroke-width="4"/>')


def o2(i, x, y, r=24, hidden=True):
    o = ' opacity="0"' if hidden else ''
    return (f'<g id="{i}"{o}><circle cx="{x}" cy="{y}" r="{r}" fill="#3B82F6" stroke="{INK}" stroke-width="4"/>'
            f'<text data-layout-ignore x="{x}" y="{y + r * 0.36:.1f}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="{r * 0.95:.0f}" fill="#fff">O₂</text></g>')


def shield(i, x, y, sz=1.0, color='#FDE68A'):
    d = f'M{x} {y - 60 * sz:.1f} L{x + 50 * sz:.1f} {y - 40 * sz:.1f} L{x + 46 * sz:.1f} {y + 10 * sz:.1f} C{x + 40 * sz:.1f} {y + 40 * sz:.1f} {x + 16 * sz:.1f} {y + 56 * sz:.1f} {x} {y + 64 * sz:.1f} C{x - 16 * sz:.1f} {y + 56 * sz:.1f} {x - 40 * sz:.1f} {y + 40 * sz:.1f} {x - 46 * sz:.1f} {y + 10 * sz:.1f} L{x - 50 * sz:.1f} {y - 40 * sz:.1f} Z'
    return (f'<g id="{i}" opacity="0"><path d="{d}" fill="{color}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M{x - 20 * sz:.1f} {y:.1f} L{x - 4 * sz:.1f} {y + 16 * sz:.1f} L{x + 24 * sz:.1f} {y - 18 * sz:.1f}" fill="none" stroke="{INK}" stroke-width="{8 * sz:.1f}" stroke-linecap="round" stroke-linejoin="round"/></g>')


def person(x, y, c='#3A4C78'):
    """얼굴 없는 실루엣(체험담 = 특정인이 아님)."""
    return (f'<circle cx="{x}" cy="{y - 70}" r="30" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M{x - 52} {y + 20} C{x - 52} {y - 30} {x - 30} {y - 34} {x} {y - 34} C{x + 30} {y - 34} {x + 52} {y - 30} {x + 52} {y + 20} Z" fill="{c}" stroke="{INK}" stroke-width="4"/>')


def bubble_say(i, x, y, text, w=None, tail='down'):
    w = w or 30 * len(text) + 40
    tx = x - w / 2
    tl = (f'<polygon points="{x - 14},{y + 26} {x + 14},{y + 26} {x - 4},{y + 50}" fill="#FFF8EE" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
          f'<rect x="{x - 16}" y="{y + 20}" width="32" height="8" fill="#FFF8EE"/>') if tail == 'down' else ''
    return (f'<g id="{i}" opacity="0">{tl}<rect x="{tx:.0f}" y="{y - 32}" width="{w:.0f}" height="60" rx="26" fill="#FFF8EE" stroke="{INK}" stroke-width="4"/>'
            + (f'<rect x="{x - 16}" y="{y + 20}" width="32" height="6" fill="#FFF8EE"/>' if tail == 'down' else '')
            + f'<text x="{x}" y="{y + 10}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="30" fill="#1F2A44">{text}</text></g>')


def aroma(i, x, y, sharp=False, color='#FDE68A', h=150, amp=14):
    """향 줄기: 부드러운 물결(sharp=False) / 뾰족한 지그재그(sharp=True)."""
    if sharp:
        pts = ' '.join(f'L{x + (amp if k % 2 else -amp)} {y - k * h / 8:.0f}' for k in range(1, 9))
        d = f'M{x} {y} {pts}'
    else:
        d = f'M{x} {y} C{x - amp * 2} {y - h * 0.25:.0f} {x + amp * 2} {y - h * 0.5:.0f} {x} {y - h * 0.62:.0f} S{x - amp * 2} {y - h:.0f} {x + amp} {y - h * 1.1:.0f}'
    return f'<path id="{i}" d="{d}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>'


def fruit(i, x, y):
    return (f'<g id="{i}"><circle cx="{x}" cy="{y}" r="15" fill="#A7D46F" stroke="#3F6A1E" stroke-width="3"/>'
            f'<path d="M{x} {y - 14} q 6 -12 16 -10 q -4 10 -16 10" fill="#4C8A2A"/></g>')


def hineka(i, x, y):
    return (f'<g id="{i}" opacity="0"><path d="M{x} {y - 18} C{x + 14} {y - 4} {x + 14} {y + 12} {x} {y + 16} C{x - 14} {y + 12} {x - 14} {y - 4} {x} {y - 18} Z" fill="#8A5A35" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M{x - 5} {y} q 5 -6 10 0" fill="none" stroke="#E2C38E" stroke-width="2.5"/></g>')
