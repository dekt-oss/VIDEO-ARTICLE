"""Edge TTS(무료)로 문장별 내레이션 + 단어 타임스탬프 → assets/vo/vo.json.  다시: python tools/tts.py

- 문장 하나 = 파일 하나(b00.mp3…). atempo 배속 뒤 시각은 모두 1/SPEED 로 환산한다.
- 단어 경계(WordBoundary)로 자막 덩어리마다 '말 시작 시각'을 잰다 → build.py 가 자막·화면 사건을 그 시각에 건다.
- 프록시 환경: HTTPS_PROXY 가 있으면 그것을 쓴다(인증서는 SSL_CERT_FILE 로).
- 실패는 실패다(무음 대체 금지).
"""
import asyncio, json, os, re, subprocess, sys
from pathlib import Path
import edge_tts
sys.path.insert(0, str(Path(__file__).parent))
from script import SEGS, VOICE, RATE, SPEED, spoken

root = Path(__file__).resolve().parent.parent
vo = root / 'assets' / 'vo'
vo.mkdir(parents=True, exist_ok=True)


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', s)


def speech_span(f, dur):
    """앞뒤 무음(-40dB) — 배치 때 건너뛴다(째리의 술 수업 tts.py 와 같은 규칙)."""
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(f), '-af', 'silencedetect=noise=-40dB:d=0.05', '-f', 'null', '-'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    starts = [float(x.split(': ')[1]) for x in log.splitlines() for x in [x[x.find('silence_start'):]] if x.startswith('silence_start')]
    ends = [float(x.split(' |')[0].split(': ')[1]) for x in log.splitlines() for x in [x[x.find('silence_end'):]] if x.startswith('silence_end')]
    head = ends[0] if starts and starts[0] < 0.01 and ends else 0.0
    end = starts[-1] if starts and starts[-1] > head + 0.3 else dur
    assert 0 <= head < end <= dur + 0.01, (f, head, end, dur)
    return round(max(0.0, head - 0.05), 3), round(min(dur, end + 0.08), 3)


def chunk_starts(chunks, words):
    """자막 덩어리 첫 글자가 나오는 단어의 시작 시각(원음 기준 초)."""
    target, acc, out = [], 0, []
    for c in chunks:
        target.append(acc)
        acc += len(norm(c))
    seen, wi = 0, 0
    for t in target:
        while wi < len(words) and seen + len(norm(words[wi]['text'])) <= t:
            seen += len(norm(words[wi]['text']))
            wi += 1
        assert wi < len(words), ('단어 경계 정렬 실패', chunks, t)
        out.append(words[wi]['offset'])
    assert seen <= acc
    return out


async def one(k, chunks):
    raw, f = vo / f'_raw{k:02d}.mp3', vo / f'b{k:02d}.mp3'
    words = []
    for attempt in range(3):
        try:
            c = edge_tts.Communicate(spoken(chunks), VOICE, rate=RATE, boundary='WordBoundary', proxy=os.environ.get('HTTPS_PROXY'))
            words = []
            with open(raw, 'wb') as fh:
                async for ch in c.stream():
                    if ch['type'] == 'audio':
                        fh.write(ch['data'])
                    elif ch['type'] == 'WordBoundary':
                        words.append({'offset': ch['offset'] / 1e7, 'dur': ch['duration'] / 1e7, 'text': ch['text']})
            break
        except Exception as e:  # 네트워크 일시 오류만 재시도
            if attempt == 2:
                raise
            print('재시도', k, e)
            await asyncio.sleep(2 + attempt * 3)
    assert raw.stat().st_size > 1000, f'TTS 빈 파일: {k}'
    assert ''.join(norm(w['text']) for w in words) == norm(spoken(chunks)), ('단어 경계가 문장과 다름', k, [w['text'] for w in words])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(raw), '-filter:a', f'atempo={SPEED}', '-b:a', '128k', str(f)], check=True)
    raw.unlink()
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]).decode().strip())
    head, end = speech_span(f, d)
    cs = [round(x / SPEED, 3) for x in chunk_starts(chunks, words)]
    ws = [{'t': round(w['offset'] / SPEED, 3), 'd': round(w['dur'] / SPEED, 3), 'text': w['text']} for w in words]
    return {'k': k, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end, 'chunk_t': cs, 'words': ws}


async def main():
    out = []
    for k, (sid, chunks) in enumerate(SEGS):
        r = await one(k, chunks)
        r['sid'] = sid
        out.append(r)
        print(k, sid, f"{r['end'] - r['head']:.2f}s", spoken(chunks)[:40])
    (vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('합계 말 길이', round(sum(r['end'] - r['head'] for r in out), 2), '초')

asyncio.run(main())
