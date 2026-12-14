"""내레이션 발음 확인(유료, 1센트 안팎): 각 음성을 제미나이에게 받아쓰게 해 대본과 글자 단위로 비교한다.
사람 귀를 대신하지 못한다 — 받아쓰기가 대본과 다르면 그 문장을 사람이 꼭 들어 본다. 다시: python tools/verify_vo.py"""
import difflib, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from script import BEATS, spoken

PASS = 0.92                  # 글자 일치율(공백·문장부호 제외) 이 밑이면 '다시 들어 볼 것'
vo = Path(__file__).resolve().parent.parent / 'assets' / 'vo'


def norm(s):
    return re.sub(r'[\s,.!?~·\'"]', '', s)


from transcribe import transcribe_text
bad = 0
for k, (_, _, text) in enumerate(BEATS):
    heard = transcribe_text(vo / f'b{k:02d}.mp3')
    ratio = difflib.SequenceMatcher(None, norm(spoken(text)), norm(heard)).ratio()
    ok = ratio >= PASS and '[?]' not in heard
    bad += not ok
    print(f'{k:2d} {"OK " if ok else "다시"} {ratio:.2f} | 대본: {spoken(text)} | 들림: {heard}')
print('결과:', '전부 일치' if not bad else f'{bad}문장 다시 들어 볼 것')
sys.exit(1 if bad else 0)
