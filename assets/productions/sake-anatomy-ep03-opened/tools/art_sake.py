"""사케 3편 전용 2.5D 부품 2판(2026-12-13 소유자 피드백 "그림이 약하다·병이 허접하다" → 디테일 상향).
규칙: art25 와 같다(빛 왼쪽 위, 윗면 타원 세로 = 가로 × PERSP). 병은 곡선 윤곽·유리 두께·반사·화지 라벨(상표 없음, 붓 획 + 붉은 낙관).
부품은 지역 좌표(바닥 가운데 0,0 · 위쪽이 음수)로 그리고 translate·scale 로 놓는다. 그라데이션은 세계 접두 p 로 한 벌씩(sake_defs)."""
import math
from art25 import PERSP, INK

LIQ_DEEP = '#D9A441'

BOTTLE = ('M -88 -14 L -88 -235 C -88 -292 -25 -296 -25 -348 L -25 -418 Q -30 -420 -30 -428 L -30 -436 Q -30 -440 -26 -440 '
          'L 26 -440 Q 30 -440 30 -436 L 30 -428 Q 30 -420 25 -418 L 25 -348 C 25 -296 88 -292 88 -235 L 88 -14 '
          'Q 88 0 76 3 A 78 13 0 0 1 -76 3 Q -88 0 -88 -14 Z')
LIQUID = ('M -81 -14 L -81 -235 C -81 -249 -80 -257 -78 -262 L 78 -262 C 80 -257 81 -249 81 -235 L 81 -14 '
          'Q 81 -4 70 -1 A 70 11 0 0 1 -70 -1 Q -81 -4 -81 -14 Z')
LABEL = 'M -87 -192 A 87 15 0 0 0 87 -192 L 87 -62 A 87 15 0 0 1 -87 -62 Z'


def sake_defs(p):
    """사케 부품용 그라데이션·필터(세계마다 한 벌)."""
    return f'''<defs>
  <linearGradient id="{p}-glass" x1="0" x2="1"><stop offset="0" stop-color="#0E3A30" stop-opacity="0.7"/><stop offset="0.07" stop-color="#5FA58D" stop-opacity="0.35"/>
    <stop offset="0.3" stop-color="#E8FFF6" stop-opacity="0.06"/><stop offset="0.72" stop-color="#D5F2E6" stop-opacity="0.05"/>
    <stop offset="0.93" stop-color="#4E9A80" stop-opacity="0.35"/><stop offset="1" stop-color="#0B3229" stop-opacity="0.75"/></linearGradient>
  <linearGradient id="{p}-liq" x1="0" x2="1"><stop offset="0" stop-color="#C9B275"/><stop offset="0.22" stop-color="#F3E8C2"/><stop offset="0.45" stop-color="#FFF9E4"/>
    <stop offset="0.78" stop-color="#E9D9A0"/><stop offset="1" stop-color="#B89F5E"/></linearGradient>
  <linearGradient id="{p}-tintg" x1="0" x2="1"><stop offset="0" stop-color="#B07A1E"/><stop offset="0.4" stop-color="{LIQ_DEEP}"/><stop offset="1" stop-color="#9A6812"/></linearGradient>
  <linearGradient id="{p}-metal" x1="0" x2="1"><stop offset="0" stop-color="#5A4512"/><stop offset="0.25" stop-color="#D9B85A"/><stop offset="0.38" stop-color="#FFF3C4"/>
    <stop offset="0.55" stop-color="#C9A13B"/><stop offset="1" stop-color="#4A380E"/></linearGradient>
  <linearGradient id="{p}-washi" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity="0.38"/><stop offset="0.25" stop-color="#000" stop-opacity="0.04"/>
    <stop offset="0.4" stop-color="#fff" stop-opacity="0.18"/><stop offset="0.75" stop-color="#000" stop-opacity="0.06"/><stop offset="1" stop-color="#000" stop-opacity="0.45"/></linearGradient>
  <linearGradient id="{p}-wglass" x1="0" x2="1"><stop offset="0" stop-color="#06140C"/><stop offset="0.2" stop-color="#1F4A31"/><stop offset="0.32" stop-color="#3E7A57"/>
    <stop offset="0.6" stop-color="#173826"/><stop offset="1" stop-color="#050E08"/></linearGradient>
  <linearGradient id="{p}-foil" x1="0" x2="1"><stop offset="0" stop-color="#3A0A12"/><stop offset="0.35" stop-color="#A8243A"/><stop offset="0.5" stop-color="#E0566B"/><stop offset="1" stop-color="#3A0A12"/></linearGradient>
  <linearGradient id="{p}-porc2" x1="0" x2="1"><stop offset="0" stop-color="#B9B3A6"/><stop offset="0.3" stop-color="#FFFFFF"/><stop offset="0.7" stop-color="#EEE9E0"/><stop offset="1" stop-color="#A9A296"/></linearGradient>
  <radialGradient id="{p}-o2" cx="0.35" cy="0.3"><stop offset="0" stop-color="#BFDBFE"/><stop offset="0.45" stop-color="#3B82F6"/><stop offset="1" stop-color="#1E3A8A"/></radialGradient>
  <radialGradient id="{p}-spot" cx="0.5" cy="0.5"><stop offset="0" stop-color="#FFD9A0" stop-opacity="0.22"/><stop offset="0.6" stop-color="#FFB86B" stop-opacity="0.06"/><stop offset="1" stop-color="#FFB86B" stop-opacity="0"/></radialGradient>
  <radialGradient id="{p}-caustic" cx="0.5" cy="0.5"><stop offset="0" stop-color="#FFF6C8" stop-opacity="0.9"/><stop offset="1" stop-color="#FFF6C8" stop-opacity="0"/></radialGradient>
  <linearGradient id="{p}-wall" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#18213A"/><stop offset="1" stop-color="#26324F"/></linearGradient>
  <linearGradient id="{p}-shield" x1="0" x2="1"><stop offset="0" stop-color="#B8860B"/><stop offset="0.35" stop-color="#FDE68A"/><stop offset="0.6" stop-color="#F5C542"/><stop offset="1" stop-color="#8A6A12"/></linearGradient>
  <linearGradient id="{p}-tube" x1="0" x2="1"><stop offset="0" stop-color="#C9D6E3"/><stop offset="0.3" stop-color="#FFFFFF"/><stop offset="0.65" stop-color="#E6EEF5"/><stop offset="1" stop-color="#9FB2C4"/></linearGradient>
  <linearGradient id="{p}-red" x1="0" x2="1"><stop offset="0" stop-color="#7F1D1D"/><stop offset="0.35" stop-color="#EF4444"/><stop offset="0.6" stop-color="#DC2626"/><stop offset="1" stop-color="#7F1D1D"/></linearGradient>
  <radialGradient id="{p}-bulb" cx="0.35" cy="0.35"><stop offset="0" stop-color="#FCA5A5"/><stop offset="0.5" stop-color="#DC2626"/><stop offset="1" stop-color="#7F1D1D"/></radialGradient>
  <linearGradient id="{p}-steel" x1="0" x2="1"><stop offset="0" stop-color="#AEBBC8"/><stop offset="0.3" stop-color="#F4F7FA"/><stop offset="0.7" stop-color="#DCE3EA"/><stop offset="1" stop-color="#97A6B5"/></linearGradient>
  <linearGradient id="{p}-steelside" x1="0" x2="1"><stop offset="0" stop-color="#8D9CAB"/><stop offset="1" stop-color="#5E6C7A"/></linearGradient>
  <radialGradient id="{p}-fridgein" cx="0.5" cy="0.15" r="0.9"><stop offset="0" stop-color="#F0F8FF"/><stop offset="0.5" stop-color="#C6E0F5"/><stop offset="1" stop-color="#7FA8CC"/></radialGradient>
  <radialGradient id="{p}-sun" cx="0.5" cy="0.5"><stop offset="0" stop-color="#FFFBEB"/><stop offset="0.5" stop-color="#FDE68A"/><stop offset="1" stop-color="#F59E0B"/></radialGradient>
  <radialGradient id="{p}-glow" cx="0.5" cy="0.5"><stop offset="0" stop-color="#FDE68A" stop-opacity="0.55"/><stop offset="1" stop-color="#FDE68A" stop-opacity="0"/></radialGradient>
  <linearGradient id="{p}-indigo" x1="0" x2="1"><stop offset="0" stop-color="#16204A"/><stop offset="0.35" stop-color="#34478A"/><stop offset="1" stop-color="#121A3C"/></linearGradient>
  <linearGradient id="{p}-vest" x1="0" x2="1"><stop offset="0" stop-color="#121212"/><stop offset="0.4" stop-color="#3A3A3A"/><stop offset="1" stop-color="#0E0E0E"/></linearGradient>
  <linearGradient id="{p}-paper" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFDF8"/><stop offset="1" stop-color="#EDE5D6"/></linearGradient>
  <filter id="{p}-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
  <filter id="{p}-blur6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
  <filter id="{p}-fiber" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9 0.05" numOctaves="2" seed="7"/>
    <feColorMatrix values="0 0 0 0 0.45  0 0 0 0 0.38  0 0 0 0 0.25  0 0 0 0.22 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
</defs>'''


def backdrop(p):
    """창 안 배경: 어두운 벽 + 따뜻한 조명 + 흐린 술 선반(심도). 카메라 밖(고정)."""
    rng = [(70, 120), (140, 150), (205, 105), (300, 135), (760, 125), (830, 160), (905, 110), (980, 140)]
    bottles = ''.join(f'<path d="M{x - 22} 640 L{x - 22} {640 - h * 0.6:.0f} C{x - 22} {640 - h * 0.78:.0f} {x - 8} {640 - h * 0.8:.0f} {x - 8} {640 - h * 0.9:.0f} '
                      f'L{x - 8} {640 - h} L{x + 8} {640 - h} L{x + 8} {640 - h * 0.9:.0f} C{x + 8} {640 - h * 0.8:.0f} {x + 22} {640 - h * 0.78:.0f} {x + 22} {640 - h * 0.6:.0f} L{x + 22} 640 Z" '
                      f'fill="{["#2F4A3E", "#5A3A22", "#3A3F5E", "#6B5A2A"][k % 4]}"/>' for k, (x, h) in enumerate(rng))
    slats = ''.join(f'<path d="M{x} 424 L{x} 1036" stroke="#fff" stroke-opacity="0.03" stroke-width="3"/>' for x in range(40, 1080, 80))
    return (f'<rect x="0" y="424" width="1080" height="612" fill="url(#{p}-wall)"/>{slats}'
            f'<g opacity="0.55" filter="url(#{p}-blur6)">{bottles}<rect x="0" y="640" width="1080" height="14" fill="#3B2A1C"/></g>'
            f'<ellipse cx="540" cy="760" rx="520" ry="360" fill="url(#{p}-spot)"/>')


def bottle(p, cx=540, yb=962, s=1.0, cap=True, ids=True, label=True):
    """사케 4홉병. ids=True 면 #p-cap(뚜껑) · #p-tint(진해지는 덧칠) · #p-mouth(열린 입구)를 단다."""
    q = (lambda n: f' id="{p}-{n}"') if ids else (lambda n: '')
    lab = ''
    if label:
        brush = ('M -6 -180 C 6 -182 12 -174 8 -164 C 2 -146 -2 -128 2 -110 C 4 -100 10 -92 4 -84 C -2 -80 -8 -88 -10 -100 '
                 'C -14 -124 -8 -146 -12 -164 C -14 -172 -14 -178 -6 -180 Z '
                 'M -34 -150 C -24 -156 -6 -150 4 -146 C -8 -142 -24 -140 -36 -144 Z '
                 'M 18 -170 C 26 -166 30 -158 26 -150 C 22 -156 18 -162 18 -170 Z '
                 'M 10 -124 C 22 -118 32 -108 30 -96 C 22 -104 14 -112 10 -124 Z')
        lab = (f'<path d="{LABEL}" fill="#F3EAD6"/><path d="{LABEL}" fill="#F3EAD6" filter="url(#{p}-fiber)"/>'
               f'<path d="M -87 -184 A 87 15 0 0 0 87 -184" fill="none" stroke="#9A2A2A" stroke-width="2.5"/>'
               f'<path d="M -87 -70 A 87 15 0 0 0 87 -70" fill="none" stroke="#9A2A2A" stroke-width="2.5"/>'
               f'<path d="{brush}" fill="#1A1410"/>'
               f'<rect x="22" y="-104" width="20" height="20" rx="3" fill="#B91C1C"/><path d="M 26 -99 h12 M 26 -94 h12 M 32 -101 v14" stroke="#F3EAD6" stroke-width="2"/>'
               f'<path d="{LABEL}" fill="url(#{p}-washi)"/>')
    capg = ''
    if cap:
        capg = (f'<g{q("cap")}><rect x="-34" y="-478" width="68" height="40" rx="4" fill="url(#{p}-metal)" stroke="{INK}" stroke-width="3.5"/>'
                + ''.join(f'<path d="M {x} -474 L {x} -446" stroke="#5A4512" stroke-opacity="0.55" stroke-width="2"/>' for x in range(-28, 29, 7))
                + f'<rect x="-35" y="-446" width="70" height="8" rx="2" fill="#8A6A1E" stroke="{INK}" stroke-width="2.5"/>'
                f'<ellipse cx="0" cy="-478" rx="34" ry="6" fill="#F6E3A0" stroke="{INK}" stroke-width="3"/>'
                f'<ellipse cx="-8" cy="-479" rx="14" ry="2.5" fill="#fff" opacity="0.7"/></g>')
    return (f'<g transform="translate({cx} {yb}) scale({s})">'
            f'<ellipse cx="0" cy="6" rx="120" ry="20" fill="#000" opacity="0.35" filter="url(#{p}-soft)"/>'
            f'<path d="{LIQUID}" fill="url(#{p}-liq)"/>'
            f'<path{q("tint")} d="{LIQUID}" fill="url(#{p}-tintg)" opacity="0"/>'
            f'<ellipse cx="0" cy="-30" rx="46" ry="14" fill="url(#{p}-caustic)"/>'
            f'<ellipse cx="0" cy="-262" rx="78" ry="13" fill="#FFF8DC" stroke="#fff" stroke-opacity="0.8" stroke-width="2"/>'
            f'<ellipse cx="-24" cy="-264" rx="30" ry="4" fill="#fff" opacity="0.65"/>'
            f'<path d="{BOTTLE}" fill="url(#{p}-glass)"/>'
            f'{lab}'
            f'<path d="{BOTTLE}" fill="none" stroke="#E6FFF5" stroke-opacity="0.35" stroke-width="3" transform="scale(0.92 0.995)"/>'
            f'<path d="M -70 -30 L -70 -226 C -70 -262 -40 -282 -30 -330" fill="none" stroke="#fff" stroke-opacity="0.6" stroke-width="11" stroke-linecap="round" filter="url(#{p}-soft)"/>'
            f'<path d="M -58 -40 L -58 -220" stroke="#fff" stroke-opacity="0.35" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M -20 -420 L -20 -352" stroke="#fff" stroke-opacity="0.55" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M 80 -30 L 80 -228" stroke="#fff" stroke-opacity="0.28" stroke-width="4" stroke-linecap="round"/>'
            f'<ellipse cx="-52" cy="-282" rx="16" ry="7" transform="rotate(-38 -52 -282)" fill="#fff" opacity="0.8" filter="url(#{p}-soft)"/>'
            f'<ellipse cx="0" cy="-5" rx="80" ry="13" fill="none" stroke="#E6FFF5" stroke-opacity="0.45" stroke-width="3"/>'
            f'<ellipse cx="0" cy="-8" rx="48" ry="7" fill="#0B3229" opacity="0.3"/>'
            f'<path d="{BOTTLE}" fill="none" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<ellipse{q("mouth")} cx="0" cy="-440" rx="26" ry="4.5" fill="#0B1F18" stroke="{INK}" stroke-width="2.5"/>'
            f'{capg}</g>')


def ochoko(p, cx, yb, s=1.0, i=None):
    """작은 자기 잔(안쪽 남색 쌍고리 = 사케 잔의 흔한 무늬) + 술."""
    idattr = f' id="{i}"' if i else ''
    return (f'<g{idattr} transform="translate({cx} {yb}) scale({s})">'
            f'<ellipse cx="0" cy="4" rx="62" ry="11" fill="#000" opacity="0.35" filter="url(#{p}-soft)"/>'
            f'<path d="M -52 -70 C -50 -30 -32 -6 -22 -2 L -24 2 L 24 2 L 22 -2 C 32 -6 50 -30 52 -70 Z" fill="url(#{p}-porc2)" stroke="{INK}" stroke-width="3.5"/>'
            f'<ellipse cx="0" cy="-70" rx="52" ry="9" fill="#FFFFFF" stroke="{INK}" stroke-width="3.5"/>'
            f'<ellipse cx="0" cy="-67" rx="44" ry="7" fill="#F6EDCB"/>'
            f'<ellipse cx="0" cy="-67" rx="30" ry="4.8" fill="none" stroke="#1E3A8A" stroke-width="3"/>'
            f'<ellipse cx="0" cy="-67" rx="18" ry="2.8" fill="none" stroke="#1E3A8A" stroke-width="3"/>'
            f'<path d="M -40 -58 C -38 -36 -28 -16 -20 -8" fill="none" stroke="#fff" stroke-opacity="0.8" stroke-width="5" stroke-linecap="round"/></g>')


def wine_bottle(p, cx, yb, s=0.9):
    """비교용 와인병(짙은 초록 유리·호일 캡슐·흰 라벨, 상표 없음)."""
    d = ('M -76 -14 L -76 -230 C -76 -290 -19 -300 -19 -350 L -19 -455 L 19 -455 L 19 -350 C 19 -300 76 -290 76 -230 L 76 -14 '
         'Q 76 0 64 3 A 66 11 0 0 1 -64 3 Q -76 0 -76 -14 Z')
    return (f'<g transform="translate({cx} {yb}) scale({s})">'
            f'<ellipse cx="0" cy="6" rx="105" ry="18" fill="#000" opacity="0.35" filter="url(#{p}-soft)"/>'
            f'<path d="{d}" fill="url(#{p}-wglass)" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M -75 -170 A 75 13 0 0 0 75 -170 L 75 -70 A 75 13 0 0 1 -75 -70 Z" fill="#EFE7D6"/>'
            f'<path d="M -75 -170 A 75 13 0 0 0 75 -170 L 75 -70 A 75 13 0 0 1 -75 -70 Z" fill="url(#{p}-washi)"/>'
            f'<path d="M -30 -132 h60 M -22 -116 h44" stroke="#7A1F2B" stroke-width="5" stroke-linecap="round"/>'
            f'<rect x="-21" y="-470" width="42" height="80" rx="4" fill="url(#{p}-foil)" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M -60 -30 L -60 -224 C -60 -258 -36 -282 -14 -330" fill="none" stroke="#fff" stroke-opacity="0.35" stroke-width="9" stroke-linecap="round" filter="url(#{p}-soft)"/></g>')


def o2(p, i, x, y, r=24, hidden=True):
    o = ' opacity="0"' if hidden else ''
    return (f'<g id="{i}"{o}><circle cx="{x}" cy="{y}" r="{r}" fill="url(#{p}-o2)" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="{x - r * 0.35:.1f}" cy="{y - r * 0.42:.1f}" rx="{r * 0.35:.1f}" ry="{r * 0.2:.1f}" fill="#fff" opacity="0.7"/>'
            f'<text data-layout-ignore x="{x}" y="{y + r * 0.36:.1f}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="{r * 0.9:.0f}" fill="#fff">O₂</text></g>')


def shield(p, i, x, y, sz=1.0, dull=False):
    d = (f'M{x} {y - 60 * sz:.1f} L{x + 50 * sz:.1f} {y - 40 * sz:.1f} L{x + 46 * sz:.1f} {y + 10 * sz:.1f} C{x + 40 * sz:.1f} {y + 40 * sz:.1f} {x + 16 * sz:.1f} {y + 56 * sz:.1f} {x} {y + 64 * sz:.1f} '
         f'C{x - 16 * sz:.1f} {y + 56 * sz:.1f} {x - 40 * sz:.1f} {y + 40 * sz:.1f} {x - 46 * sz:.1f} {y + 10 * sz:.1f} L{x - 50 * sz:.1f} {y - 40 * sz:.1f} Z')
    fill = '#CBD5E1' if dull else f'url(#{p}-shield)'
    return (f'<g id="{i}" opacity="0"><path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity="0.5" stroke-width="3" transform="translate({x} {y}) scale(0.82) translate({-x} {-y})"/>'
            f'<path d="M{x - 20 * sz:.1f} {y:.1f} L{x - 4 * sz:.1f} {y + 16 * sz:.1f} L{x + 24 * sz:.1f} {y - 18 * sz:.1f}" fill="none" stroke="{INK}" stroke-width="{8 * sz:.1f}" stroke-linecap="round" stroke-linejoin="round"/></g>')


def expert(p, x, yb, kind='brewer', s=1.0):
    """사케 전문가 실루엣(얼굴 없음 — 특정인이 아님). brewer = 남색 핫피·머리띠, somm = 조끼·흰 셔츠·잔."""
    if kind == 'brewer':
        body = (f'<path d="M -70 0 C -70 -70 -58 -112 0 -116 C 58 -112 70 -70 70 0 Z" fill="url(#{p}-indigo)" stroke="{INK}" stroke-width="3.5"/>'
                f'<path d="M -22 -114 L 0 -60 L 22 -114" fill="none" stroke="#F3EAD6" stroke-width="10" stroke-linejoin="round"/>'
                f'<path d="M -46 -60 h20 M 26 -60 h20 M -46 -40 h20 M 26 -40 h20" stroke="#F3EAD6" stroke-opacity="0.55" stroke-width="4"/>')
        head = (f'<circle cx="0" cy="-150" r="36" fill="#E8C7A6" stroke="{INK}" stroke-width="3.5"/>'
                f'<path d="M -36 -154 C -34 -186 34 -186 36 -154 Z" fill="#1A1410"/>'
                f'<path d="M -37 -158 Q 0 -150 37 -158 L 37 -146 Q 0 -138 -37 -146 Z" fill="#F7F3EA" stroke="{INK}" stroke-width="2.5"/>'
                f'<path d="M 34 -152 l 18 -10 l -4 14 l 12 8 l -16 2 Z" fill="#F7F3EA" stroke="{INK}" stroke-width="2.5"/>')
        hand = ''
    else:
        body = (f'<path d="M -70 0 C -70 -70 -58 -112 0 -116 C 58 -112 70 -70 70 0 Z" fill="#F4F4F4" stroke="{INK}" stroke-width="3.5"/>'
                f'<path d="M -62 0 C -60 -60 -50 -96 -20 -108 L 0 -40 L 20 -108 C 50 -96 60 -60 62 0 Z" fill="url(#{p}-vest)"/>'
                f'<path d="M -8 -108 L 0 -92 L 8 -108 Z M -5 -92 L 0 -50 L 5 -92 Z" fill="#7A1F2B"/>'
                f'<circle cx="0" cy="-30" r="3" fill="#C9A13B"/><circle cx="0" cy="-14" r="3" fill="#C9A13B"/>')
        head = (f'<circle cx="0" cy="-150" r="36" fill="#E8C7A6" stroke="{INK}" stroke-width="3.5"/>'
                f'<path d="M -37 -150 C -40 -194 40 -194 37 -150 C 30 -170 -20 -176 -37 -150 Z" fill="#3A2416"/>')
        hand = ochoko(p, 74, -60, 0.45)
    return (f'<g transform="translate({x} {yb}) scale({s})"><ellipse cx="0" cy="2" rx="80" ry="12" fill="#000" opacity="0.3" filter="url(#{p}-soft)"/>'
            f'{body}{head}{hand}</g>')


def bubble_say(i, x, y, text, w=None):
    w = w or 30 * len(text) + 40
    return (f'<g id="{i}" opacity="0"><rect x="{x - w / 2 + 4:.0f}" y="{y - 28}" width="{w:.0f}" height="60" rx="26" fill="#000" opacity="0.25"/>'
            f'<polygon points="{x - 14},{y + 24} {x + 14},{y + 24} {x - 6},{y + 48}" fill="#FFF8EE" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<rect x="{x - w / 2:.0f}" y="{y - 32}" width="{w:.0f}" height="60" rx="26" fill="#FFF8EE" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{x - 12}" y="{y + 20}" width="24" height="8" fill="#FFF8EE"/>'
            f'<text x="{x}" y="{y + 10}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="30" fill="#1F2A44">{text}</text></g>')


def aroma(p, i, x, y, sharp=False, color='#FDE68A', h=150, amp=14):
    """향 줄기(빛 번짐 + 본선): 부드러운 물결 / 뾰족한 지그재그."""
    if sharp:
        d = f'M{x} {y} ' + ' '.join(f'L{x + (amp if k % 2 else -amp)} {y - k * h / 8:.0f}' for k in range(1, 9))
    else:
        d = f'M{x} {y} C{x - amp * 2} {y - h * 0.25:.0f} {x + amp * 2} {y - h * 0.5:.0f} {x} {y - h * 0.62:.0f} S{x - amp * 2} {y - h:.0f} {x + amp} {y - h * 1.1:.0f}'
    return (f'<g id="{i}" opacity="0"><path d="{d}" fill="none" stroke="{color}" stroke-opacity="0.5" stroke-width="20" stroke-linecap="round" filter="url(#{p}-soft)"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>')


def fruit(i, x, y):
    return (f'<g id="{i}"><circle cx="{x}" cy="{y}" r="15" fill="#A7D46F" stroke="#3F6A1E" stroke-width="3"/>'
            f'<ellipse cx="{x - 5}" cy="{y - 5}" rx="5" ry="3" fill="#fff" opacity="0.6"/>'
            f'<path d="M{x} {y - 14} q 6 -12 16 -10 q -4 10 -16 10" fill="#4C8A2A"/></g>')


def hineka(i, x, y):
    return (f'<g id="{i}" opacity="0"><path d="M{x} {y - 18} C{x + 14} {y - 4} {x + 14} {y + 12} {x} {y + 16} C{x - 14} {y + 12} {x - 14} {y - 4} {x} {y - 18} Z" fill="#8A5A35" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="{x - 4}" cy="{y - 2}" rx="3" ry="5" fill="#E2C38E" opacity="0.7"/></g>')


def smoke_icon(i, x, y):
    """탄 듯한 냄새: 그을린 연기."""
    return (f'<g id="{i}" opacity="0">' + ''.join(
        f'<path d="M{x + dx} {y} C{x + dx - 18} {y - 30} {x + dx + 18} {y - 50} {x + dx} {y - 80}" fill="none" stroke="#6B7280" stroke-width="10" stroke-linecap="round" opacity="{op}"/>'
        for dx, op in ((-22, 0.7), (0, 0.95), (22, 0.7)))
        + f'<rect x="{x - 42}" y="{y}" width="84" height="22" rx="8" fill="#3B2A1C" stroke="{INK}" stroke-width="3"/></g>')


def sulfur_icon(i, x, y):
    """유황 같은 냄새: 노란 유황 결정."""
    return (f'<g id="{i}" opacity="0"><path d="M{x - 40} {y + 20} L{x - 22} {y - 30} L{x} {y - 10} L{x + 16} {y - 44} L{x + 40} {y + 20} Z" fill="#FACC15" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>'
            f'<path d="M{x - 22} {y - 30} L{x - 10} {y + 20} M{x + 16} {y - 44} L{x + 8} {y + 20}" stroke="#A16207" stroke-width="3"/>'
            f'<path d="M{x - 26} {y - 14} l 8 -12" stroke="#FEF9C3" stroke-width="4" stroke-linecap="round"/></g>')
