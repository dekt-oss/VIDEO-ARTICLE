"""일본어 글꼴(Noto Serif JP 700, SIL OFL) — 화면에 실제로 나오는 글자가 든 조각만 복사한다.

    npm pack @fontsource/noto-serif-jp@5 → 풀기 → python tools/jpfont.py <풀린 package 폴더>
build.py 가 끝에 compositions/*.html 을 훑어 필요한 글자를 모으고 이 모듈로 assets/fonts/jp/ 와 jp.css 를 만든다.
(렌더 시 인터넷·시스템 글꼴에 기대지 않기 위해서다.)
"""
import re, shutil, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
OUT = root / 'assets/fonts/jp'


def ranges(rng):
    out = []
    for part in rng.split(','):
        part = part.strip().replace('U+', '')
        if '-' in part:
            a, b = part.split('-')
            out.append((int(a, 16), int(b, 16)))
        elif '?' in part:
            out.append((int(part.replace('?', '0'), 16), int(part.replace('?', 'f'), 16)))
        else:
            out.append((int(part, 16), int(part, 16)))
    return out


def jp_chars(text):
    return sorted({c for c in text if 0x3000 <= ord(c) <= 0x9FFF or 0xF900 <= ord(c) <= 0xFAFF or 0xFF00 <= ord(c) <= 0xFFEF})


def build(pkg, chars, weight=700):
    css = (Path(pkg) / f'{weight}.css').read_text(encoding='utf-8')
    blocks = re.findall(r"@font-face \{(.*?)\}", css, re.S)
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob('*.woff2'):
        f.unlink()
    used, rules, missing = set(), [], set(chars)
    for b in blocks:
        file = re.search(r"url\(\./files/([^)]+\.woff2)\)", b).group(1)
        rng = re.search(r"unicode-range: ([^;]+);", b).group(1)
        rs = ranges(rng)
        hit = {c for c in chars if any(a <= ord(c) <= z for a, z in rs)}
        if hit:
            missing -= hit
            if file not in used:
                shutil.copy(Path(pkg) / 'files' / file, OUT / file)
                used.add(file)
                rules.append(f"@font-face {{ font-family: 'Noto Serif JP'; font-weight: {weight}; src: url('assets/fonts/jp/{file}') format('woff2'); unicode-range: {rng}; }}")
    assert not missing, f'글꼴에 없는 글자: {missing}'
    lic = Path(pkg) / 'LICENSE'
    if lic.exists():
        shutil.copy(lic, OUT / 'LICENSE-NotoSerifJP-OFL.txt')
    return '\n    '.join(rules), sorted(used)


if __name__ == '__main__':
    text = ''.join(p.read_text(encoding='utf-8') for p in (root / 'compositions').glob('*.html'))
    print(build(sys.argv[1], jp_chars(text))[1])
