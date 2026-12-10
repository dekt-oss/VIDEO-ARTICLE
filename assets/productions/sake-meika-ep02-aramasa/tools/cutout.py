"""흰 배경 상품 사진 → 누끼 PNG. 모서리에서 이어진 밝은 영역만 지운다(라벨 안 흰색은 남김).
    python tools/cutout.py <입력> <출력.png>"""
import sys
from PIL import Image, ImageDraw, ImageFilter


def cut(src, dst, thresh=28):
    im = Image.open(src).convert('RGB'); w, h = im.size
    big = Image.new('RGB', (w + 2, h + 2), (255, 255, 255)); big.paste(im, (1, 1))
    ImageDraw.floodfill(big, (0, 0), (255, 0, 255), thresh=thresh)
    px = big.load(); mk = Image.new('L', (w, h), 255); mp = mk.load()
    for y in range(h):
        for x in range(w):
            if px[x + 1, y + 1] == (255, 0, 255):
                mp[x, y] = 0
    mk = mk.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    im.putalpha(mk); im.crop(mk.getbbox()).save(dst)


if __name__ == '__main__':
    cut(sys.argv[1], sys.argv[2]); print(sys.argv[2])
