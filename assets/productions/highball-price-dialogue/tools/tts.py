"""무음 재기(speech_span)만 남은 모듈 — 음성 합성은 tools/tts_gemini.py(제미나이 전용, 2026-12-05 운영자 결정으로 옛 무료 TTS 경로 삭제)."""
import asyncio, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from script import BEATS, VOICE, RATE, SPEED, spoken

root = Path(__file__).resolve().parent.parent
vo = root / 'assets' / 'vo'


def speech_span(f, dur):
    """앞뒤 무음을 잰다(-40dB). 파일은 그대로 두고 배치 때 건너뛴다."""
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(f), '-af', 'silencedetect=noise=-40dB:d=0.05', '-f', 'null', '-'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    starts = [float(x.split(': ')[1]) for x in log.splitlines() for x in [x[x.find('silence_start'):]] if x.startswith('silence_start')]
    ends = [float(x.split(' |')[0].split(': ')[1]) for x in log.splitlines() for x in [x[x.find('silence_end'):]] if x.startswith('silence_end')]
    head = ends[0] if starts and starts[0] < 0.01 and ends else 0.0
    # 끝 무음은 파일 끝까지 이어지는 무음만 본다(문장 중간 쉼을 끝으로 잘못 잘라 대사가 끊긴 사고 2026-12-07 하이볼 b05).
    trailing = starts and (len(starts) > len(ends) or ends[-1] >= dur - 0.25)   # 끝 무음의 silence_end 는 디코더 지연으로 파일 끝보다 0.07~0.12초 앞에 찍힌다
    end = starts[-1] if trailing and starts[-1] > head + 0.3 else dur
    assert 0 <= head < end <= dur + 0.01, (f, head, end, dur)
    return round(max(0.0, head - 0.05), 3), round(min(dur, end + 0.08), 3)


async def main():
    raise SystemExit('이 파일은 더 이상 음성을 만들지 않는다 — python tools/tts_gemini.py 를 쓴다')


if __name__ == '__main__':
    asyncio.run(main())
