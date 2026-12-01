"""제미나이 TTS(소유자 지정 목소리 Alnilam)로 문장별 내레이션 → assets/vo/vo.json.   python tools/tts_gemini.py
설정은 브랜치 claude/drinks-gemini-tts 의 engine/providers/gemini_tts.py · config(GEMINI_TTS_*)와 같다(아직 main 미머지라 여기 옮겨 씀).
- 키: GEMINI_TTS_API_KEY 또는 GEMINI_API_KEY(환경변수, 저장소 루트 .env). 오류 문구에서 키를 지운다.
- 한 사람 목소리: 모든 문장에 같은 말투(STYLE), 음 높이 중앙값이 REF_HZ ±TOL 밖이면 TRIES 번까지 다시 받아 가장 가까운 것.
- 단어 시각이 없다 → 문장 안 무음(쉼표 자리)에 자막 덩어리 시작을 맞추고, 단어 시각은 글자 수 비례(build.py W() 용 근사).
- 비용: 응답 토큰 × 단가(입력 $0.50 · 음성 출력 $10 / 100만 토큰, gemini_tts.py 와 같은 값) 누계를 출력한다.
"""
import base64, json, os, re, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from script import SEGS, spoken

MODEL, VOICE, SPEED, SR = 'gemini-2.5-flash-preview-tts', 'Alnilam', 1.40, 24000  # 소유자 지정 목소리·승인 템포(2026-11-28)
PRICE_IN, PRICE_OUT = 0.50, 10.0
# 운영자 지시(2026-12-01): 문장마다 말투를 바꾸니 음 높이가 123~211Hz 로 흔들려 다른 사람 같았다 → 한 사람으로 고정.
# 모든 문장에 같은 말투 하나. 강약은 문장 안 억양으로만. 음 높이가 기준에서 벗어나면 다시 받는다.
STYLE = ('Read this Korean line as the same friendly Korean YouTube Shorts narrator, lively and conversational with natural emphasis, '
         'but keep exactly the same voice, pitch range and energy as every other line')
REF_HZ, TOL, TRIES = 125.0, 0.15, 3   # Alnilam 사케 1편 실측 중앙 114~128Hz · 허용 ±15% · 최대 3번(브랜치 gemini_tts 와 같은 횟수)

root = Path(__file__).resolve().parent.parent
vo = root / 'assets' / 'vo'
vo.mkdir(parents=True, exist_ok=True)
SPENT = {'usd': 0.0, 'calls': 0}


def key():
    k = os.getenv('GEMINI_TTS_API_KEY') or os.getenv('GEMINI_API_KEY')
    if not k:  # 위로 올라가며 처음 만나는 .env(작업 폴더면 메인 체크아웃 것). TTS 전용 이름을 먼저 쓴다
        env = next((d / '.env' for d in root.parents if (d / '.env').exists()), None)
        vals = dict(re.findall(r'^(GEMINI_TTS_API_KEY|GEMINI_API_KEY)=["\']?([^\s"\']+)', env.read_text(encoding='utf-8'), re.M)) if env else {}
        k = vals.get('GEMINI_TTS_API_KEY') or vals.get('GEMINI_API_KEY')
    assert k, '제미나이 키 없음(GEMINI_TTS_API_KEY 또는 GEMINI_API_KEY)'
    return k


def call(text):
    body = json.dumps({'contents': [{'parts': [{'text': f'{STYLE}: {text}'}]}],
                       'generationConfig': {'responseModalities': ['AUDIO'],
                                            'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': VOICE}}}}}).encode()
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
                                 data=body, headers={'Content-Type': 'application/json', 'x-goog-api-key': key()})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            r = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'gemini TTS {e.code}: ' + re.sub(r'(AQ\.|AIza)[0-9A-Za-z_.-]+', '***', e.read().decode()[:300])) from None
    u = r.get('usageMetadata') or {}
    SPENT['usd'] += (u.get('promptTokenCount', 0) * PRICE_IN + u.get('candidatesTokenCount', 0) * PRICE_OUT) / 1e6
    SPENT['calls'] += 1
    part = r['candidates'][0]['content']['parts'][0]['inlineData']
    assert str(part.get('mimeType', '')).startswith('audio/L16'), part.get('mimeType')
    return base64.b64decode(part['data'])


def f0(path):
    """음 높이 중앙값(Hz) — 자기상관, 소리 있는 구간만."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout
    x, fs, out = np.frombuffer(raw, np.int16).astype(float), 16000, []
    for i in range(0, len(x) - 640, 320):
        w = x[i:i + 640]
        if np.sqrt((w ** 2).mean()) < 500:
            continue
        w = w - w.mean()
        c = np.correlate(w, w, 'full')[639:]
        lo, hi = fs // 350, fs // 70
        j = lo + int(np.argmax(c[lo:hi]))
        if c[j] > 0.5 * c[0]:
            out.append(fs / j)
    return float(np.median(out)) if out else 0.0


def silences(f):
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(f), '-af', 'silencedetect=noise=-38dB:d=0.08', '-f', 'null', '-'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    st = [float(m) for m in re.findall(r'silence_start: ([\d.]+)', log)]
    en = [float(m) for m in re.findall(r'silence_end: ([\d.]+)', log)]
    return list(zip(st, en + [None] * (len(st) - len(en))))


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', s)


def one(k, chunks):
    f = vo / f'b{k:02d}.mp3'
    with tempfile.TemporaryDirectory() as td:
        best, hz = None, 0.0
        for tries in range(1, TRIES + 1):
            wav = Path(td) / f'a{tries}.wav'
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(wav)],
                           input=call(spoken(chunks)), check=True)
            h = f0(wav)
            if best is None or abs(h - REF_HZ) < abs(hz - REF_HZ):
                best, hz = wav, h
            if abs(hz - REF_HZ) <= REF_HZ * TOL:
                break
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(best), '-filter:a', f'atempo={SPEED}', '-b:a', '128k', str(f)], check=True)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]).decode())
    sil = silences(f)
    head = sil[0][1] if sil and sil[0][0] < 0.02 and sil[0][1] else 0.0
    end = sil[-1][0] if sil and sil[-1][1] is None and sil[-1][0] > head + 0.3 else d
    head, end = round(max(0, head - 0.04), 3), round(min(d, end + 0.06), 3)
    # 자막 덩어리 시작: 글자 비례 예상 시각에서 가장 가까운 문장 안 무음 끝(±0.6초)으로 당긴다
    lens = [len(norm(c)) for c in chunks]
    tot, span = sum(lens), (end - 0.06) - (head + 0.04)
    inner = [e for s, e in sil if e and head + 0.1 < e < end - 0.1]
    cs, acc = [], 0
    for i, n in enumerate(lens):
        t = head + 0.04 + span * acc / tot
        if i and inner:
            near = min(inner, key=lambda e: abs(e - t))
            if abs(near - t) < 0.6:
                t = near
        cs.append(round(t, 3))
        acc += n
    bounds = cs + [end - 0.06]
    words = []
    for i, c in enumerate(chunks):  # 덩어리 안에서 단어 시각은 글자 수 비례
        ws = c.replace('\n', ' ').split()
        wl = [max(1, len(norm(w))) for w in ws]
        a, b, s = bounds[i], bounds[i + 1], 0
        for w, n in zip(ws, wl):
            words.append({'t': round(a + (b - a) * s / sum(wl), 3), 'd': round((b - a) * n / sum(wl), 3), 'text': norm(w) or w})
            s += n
    return {'k': k, 'file': f'assets/vo/b{k:02d}.mp3', 'sec': round(d, 3), 'head': head, 'end': end, 'chunk_t': cs, 'words': words,
            'tts': {'engine': 'gemini', 'model': MODEL, 'voice': VOICE, 'speed': SPEED, 'f0_hz': round(hz), 'tries': tries}}


if __name__ == '__main__':
    only = [int(a) for a in sys.argv[1:]]
    old = json.loads((vo / 'vo.json').read_text(encoding='utf-8')) if only and (vo / 'vo.json').exists() else []
    out = []
    for k, (sid, chunks) in enumerate(SEGS):
        if only and k not in only and k < len(old):
            out.append(old[k]); continue
        r = one(k, chunks)
        r['sid'] = sid
        out.append(r)
        print(k, sid, f"{r['end'] - r['head']:.2f}s", spoken(chunks)[:30])
    (vo / 'vo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('합계 말 길이', round(sum(r['end'] - r['head'] for r in out), 2), '초 · 호출', SPENT['calls'], '회 · 비용 약 $', round(SPENT['usd'], 4))
