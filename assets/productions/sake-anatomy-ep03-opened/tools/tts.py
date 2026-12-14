"""제미나이 TTS(술째리고 Alnilam, 유료 — 편당 몇 센트)로 내레이션을 만든다. 다시: python tools/tts.py
2판(2026-12-13): 문장마다 따로 부르면 호출마다 목소리가 달라져서(소유자 지적) **대본 전체를 한 번에** 읽히고
문장 경계의 쉼에서 잘라 b00..bNN.mp3 로 나눈다. 읽기 지시는 한국어(영어 지시는 억양이 어색해질 수 있다). 1.40배는 받침이 뭉개져(소유자 지적) 1.30배로 늦췄다.
자를 곳은 받아쓰기(시각 포함, tools/transcribe.py)로 찾은 문장 경계에 가장 가까운 쉼 — '가장 긴 쉼'은 문장 안 쉼('퀴즈!' 뒤 등) 때문에 두 번 잘못 잘렸다.
통째 음성은 assets/vo/all.wav 로 남겨, 자르기만 다시 할 때는 TTS 를 다시 사지 않는다(--resplit, 받아쓰기 1회 약 1센트는 든다). 발음 확인: python tools/verify_vo.py"""
import difflib, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))   # 저장소 루트
from engine import config
from engine.providers import gemini_tts
from engine.motion.jjeri_class.build import voice_span
from script import BEATS, spoken

SPEED = 1.30                 # 이 편 전용 템포(엔진 기본 1.40 보다 느리게 — 발음 뭉개짐 지적)
STYLE = ("다음 한국어 대본을 한국인 유튜브 쇼츠 내레이터 한 사람이 처음부터 끝까지 같은 목소리, 같은 높이, 같은 힘으로 읽어 주세요. "
         "표준 한국어 발음으로 또박또박, 받침을 정확히 살려 읽고 서두르거나 뭉개지 마세요. 외국어 억양 없이 자연스러운 서울말로 읽고, "
         "한 줄이 끝날 때마다 1초쯤 쉬세요:\n\n")
SNAP_DB, SNAP_MIN = -38, 0.10     # 자를 쉼 후보(받아쓰기 시각 근처의 짧은 쉼까지)
vo = Path(__file__).resolve().parent.parent / 'assets' / 'vo'
lines = [spoken(t) for _, t in BEATS]
N = len(lines)
raw = vo / 'all.wav'
if '--resplit' not in sys.argv:
    gemini_tts._pcm_to_wav(gemini_tts._call('\n\n'.join(lines), config.GEMINI_TTS_VOICE, config.GEMINI_TTS_MODEL, STYLE), str(raw))
    print('비용(달러)', round(gemini_tts.SPENT['usd'], 4), '호출', gemini_tts.SPENT['calls'])
log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(raw), '-af', f'silencedetect=noise={SNAP_DB}dB:d={SNAP_MIN}', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r'silence_start:\s*([\d.]+)', log)]
ends = [float(x) for x in re.findall(r'silence_end:\s*([\d.]+)', log)]
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(raw)],
                           capture_output=True, text=True).stdout)
gaps = [((s + e) / 2, e - s) for s, e in zip(starts, ends) if s > 0.2 and e < dur - 0.2]   # (가운데, 길이)
# 예상 경계: 받아쓰기(시각 포함)의 줄을 대본 문장에 순서대로 붙이고, 문장 i 끝과 i+1 시작의 가운데.
from transcribe import transcribe_lines
heard = transcribe_lines(raw)
def part(line, sent):   # 줄 글자 중 문장에 들어 있는 비율
    a, b = re.sub(r'[\s,.!?]', '', line), re.sub(r'[\s,.!?]', '', sent)
    return sum(m.size for m in difflib.SequenceMatcher(None, a, b).get_matching_blocks()) / max(1, len(a))
owner, cur = [], 0
for h in heard:
    if cur + 1 < N and part(h['text'], lines[cur + 1]) > part(h['text'], lines[cur]):
        cur += 1
    owner.append(cur)
if owner[-1] != N - 1 or len(set(owner)) != N:
    raise SystemExit(f'받아쓰기를 대본 {N}문장에 맞추지 못함: {owner} — 자르지 않고 멈춘다')
exp = []
for j in range(N - 1):
    last = max(i for i, o in enumerate(owner) if o == j)
    exp.append((heard[last]['end'] + heard[last + 1]['start']) / 2)
cuts = []
for e in exp:   # 예상 경계에 가장 가까운 쉼(길수록 약간 우대), 순서 유지
    cand = [g for g in gaps if not cuts or g[0] > cuts[-1] + 0.3]
    cuts.append(min(cand, key=lambda g: abs(g[0] - e) - 0.5 * g[1])[0])
print('자른 곳', [round(c, 2) for c in cuts], '/ 받아쓰기 경계', [round(e, 2) for e in exp])
bounds = [0.0] + cuts + [dur]
out = []
for k, (sid, text) in enumerate(BEATS):
    path = vo / f'b{k:02d}.mp3'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{bounds[k]:.3f}', '-t', f'{bounds[k + 1] - bounds[k]:.3f}', '-i', str(raw),
                    '-filter:a', f'atempo={SPEED}', str(path)], check=True)   # 자르기는 입력 쪽(속도 바꾸기 전 시각)
    sec, head, end = voice_span(path)
    out.append({'k': k, 'sid': sid, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': sec, 'head': head, 'end': end})
    print(k, sid, sec, spoken(text))
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
