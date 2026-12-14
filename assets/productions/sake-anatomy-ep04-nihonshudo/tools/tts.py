"""(ep04 일본주도 편 — ep03 tts.py 복사, 박자가 (번호, 세계, 자막) 셋이라 그 부분만 고침. 12Y·12I 둘 다 한 번에 읽힌다)
제미나이 TTS(술째리고 Alnilam, 유료 — 편당 몇 센트)로 내레이션을 만든다. 다시: python tools/tts.py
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
# v4.6 소유자 '타이트하게': 문장 안의 쉼(0.3초 넘는 것)을 0.18초만 남기고 줄인다. 말소리는 건드리지 않는다(-40dB 밑 무음만).
TIGHT = 'silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-40dB:stop_silence=0.18,'
SNAP_DB, SNAP_MIN = -38, 0.10     # 자를 쉼 후보(받아쓰기 시각 근처의 짧은 쉼까지)
vo = Path(__file__).resolve().parent.parent / 'assets' / 'vo'
lines = [spoken(t) for _, _, t in BEATS]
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
# ep04: 받아쓰기는 assets/vo/heard.json 에 남겨 --resplit 때 다시 사지 않는다(--rehear 로만 새로 받아쓴다).
hp = vo / 'heard.json'
if '--resplit' in sys.argv and hp.exists() and '--rehear' not in sys.argv:
    heard = json.loads(hp.read_text(encoding='utf-8'))
else:
    heard = transcribe_lines(raw)
    hp.write_text(json.dumps(heard, ensure_ascii=False, indent=1), encoding='utf-8')
# 받아쓰기 시각이 60초를 넘으면 분을 빼고 0부터 다시 세는 일이 있다(2026-12-14 실측: 59.27 다음 1.2) → 단조 증가로 펴 준다.
off, prev = 0.0, -1.0
for h in heard:
    if h['start'] + off < prev - 1:
        off += 60.0
    h['start'] += off; h['end'] += off
    if h['end'] < h['start']:
        h['end'] += 60.0
    prev = h['start']
# 1순위(3편 방식): 덩어리마다 더 닮은 대본 문장에 붙인다 — 한 문장이 여러 덩어리로 나뉘어도 된다.
def part(line, sent):   # 덩어리 글자 중 문장에 들어 있는 비율
    a, b = re.sub(r'[\s,.!?]', '', line), re.sub(r'[\s,.!?]', '', sent)
    return sum(m.size for m in difflib.SequenceMatcher(None, a, b).get_matching_blocks()) / max(1, len(a))
screen = [t.replace('\n', ' ').replace('−', '-') for _, _, t in BEATS]   # 받아쓰기는 숫자를 '+12'처럼 쓴다 → 화면 글(숫자)과도 비교
sim = lambda h, j: max(part(h, lines[j]), part(h, screen[j]))
owner, cur = [], 0
for h in heard:
    if cur + 1 < N and sim(h['text'], cur + 1) > sim(h['text'], cur):
        cur += 1
    owner.append(cur)
if owner[-1] == N - 1 and len(set(owner)) == N:
    exp = []
    for j in range(N - 1):
        last = max(i for i, o in enumerate(owner) if o == j)
        exp.append((heard[last]['end'] + heard[last + 1]['start']) / 2)
else:
    exp = None
# ep04 고침: 받아쓰기가 두 문장을 한 덩어리로 붙이면(8·9번, 쉼이 짧았다) 덩어리-문장 짝짓기가 깨진다.
# 그래서 덩어리가 아니라 '대본 글자 누적 위치'로 문장 끝을 찾는다 — 덩어리 안이면 글자 비율로 시각을 나눈다.
def nchar(s):
    return len(re.sub(r'[\s,.!?~]', '', s))
if exp is None:   # 2순위(ep04): 두 문장이 한 덩어리로 붙었을 때 — 대본 글자 누적 위치로
    tot_h = sum(nchar(h['text']) for h in heard)
    tot_s = sum(nchar(x) for x in lines)
    exp, acc = [], 0
    for j in range(N - 1):
        acc += nchar(lines[j])
        pos = acc / tot_s * tot_h               # 받아쓰기 글자 위치로 환산
        run = 0
        for i, h in enumerate(heard):
            n = nchar(h['text'])
            if run + n >= pos - 0.5:
                if abs(run + n - pos) <= 2 and i + 1 < len(heard):   # 덩어리 끝 = 문장 끝
                    exp.append((h['end'] + heard[i + 1]['start']) / 2)
                else:                                                 # 덩어리 안 = 비율로
                    exp.append(h['start'] + (h['end'] - h['start']) * (pos - run) / max(1, n))
                break
            run += n
if len(exp) != N - 1:
    raise SystemExit(f'경계 {len(exp)}개 — {N - 1}개가 필요, 자르지 않고 멈춘다')
cuts = []
for e in exp:   # 예상 경계에 가장 가까운 쉼(길수록 약간 우대), 순서 유지
    cand = [g for g in gaps if not cuts or g[0] > cuts[-1] + 0.3]
    cuts.append(min(cand, key=lambda g: abs(g[0] - e) - 0.5 * g[1])[0])
for arg in sys.argv:   # 손 고침: --fix=K:T → K번째 자른 곳(1부터, BEATS 목록 K-1 번과 K 번 사이)을 T초로. 여러 개는 쉼표. 받아쓰기 시각이 틀렸을 때만(쉼 위치를 ffmpeg silencedetect 로 확인하고 쓴다)
    if arg.startswith('--fix='):
        for kv in arg[6:].split(','):
            i, t = kv.split(':'); cuts[int(i) - 1] = float(t)
print('자른 곳', [round(c, 2) for c in cuts], '/ 받아쓰기 경계', [round(e, 2) for e in exp])
bounds = [0.0] + cuts + [dur]
out = []
for k, (sid, _, text) in enumerate(BEATS):
    path = vo / f'b{k:02d}.mp3'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{bounds[k]:.3f}', '-t', f'{bounds[k + 1] - bounds[k]:.3f}', '-i', str(raw),
                    '-filter:a', f'{TIGHT}atempo={SPEED}', str(path)], check=True)   # 자르기는 입력 쪽(속도 바꾸기 전 시각)
    sec, head, end = voice_span(path)
    out.append({'k': k, 'sid': sid, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': sec, 'head': head, 'end': end})
    print(k, sid, sec, spoken(text))
(vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
