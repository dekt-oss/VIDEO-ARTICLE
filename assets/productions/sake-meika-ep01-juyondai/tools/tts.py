"""제미나이 TTS(술째리고 Alnilam 묶음, 유료 — 편당 몇 센트)로 문장별 내레이션 → assets/vo/vo.json.  다시: python tools/tts.py

- 문장 하나 = 파일 하나(b00.mp3…). 속도는 묶음이 적용하므로 시각은 완성 파일 기준이다.
- shortcut: 제미나이는 단어 시각을 안 준다 — 말 구간을 글자 수 비례로 나눠 단어·자막 덩어리 시각을 만든다(±0.3초). 단어 시각이 오면 교체.
- 실패는 실패다(무음 대체 금지).
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))   # 저장소 루트
from engine.motion.jjeri_class.build import _synthesize   # 엔진과 같은 합성·재시도·앞뒤 무음 측정
from script import SEGS, spoken

vo = Path(__file__).resolve().parent.parent / 'assets' / 'vo'


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', s)


def timings(chunks, head, end):
    """말 구간(head~end, 앞뒤 여유를 뺀 안쪽)을 글자 수 비례로 나눈다. 반환: (자막 덩어리 시작 시각, 단어 목록)."""
    start, stop = head + 0.05, max(head + 0.05, end - 0.08)
    total = len(norm(spoken(chunks))) or 1
    at = lambda n: round(start + (stop - start) * n / total, 3)
    chunk_t, acc = [], 0
    for c in chunks:
        chunk_t.append(at(acc))
        acc += len(norm(c))
    words, acc = [], 0
    for w in spoken(chunks).split():
        n = len(norm(w))
        words.append({'t': at(acc), 'd': round(at(acc + n) - at(acc), 3), 'text': w})
        acc += n
    return chunk_t, words


def main():
    vo.mkdir(parents=True, exist_ok=True)
    out = []
    for k, (sid, chunks) in enumerate(SEGS):
        sec, head, end = _synthesize(spoken(chunks), vo / f'b{k:02d}.mp3')
        chunk_t, words = timings(chunks, head, end)
        out.append({'k': k, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': sec, 'head': head, 'end': end, 'chunk_t': chunk_t, 'words': words, 'sid': sid})
        print(k, sid, f"{end - head:.2f}s", spoken(chunks)[:40])
    (vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('합계 말 길이', round(sum(r['end'] - r['head'] for r in out), 2), '초')


if __name__ == '__main__':
    main()
