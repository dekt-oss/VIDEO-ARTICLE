"""제미나이 받아쓰기(유료, 1센트 안팎) — 음성을 들리는 그대로 받아써 [{start, end, text}] 로 돌려준다.
tts.py(문장 경계 찾기)와 verify_vo.py(발음 확인)가 같이 쓴다. 받아쓰기 모델도 틀릴 수 있다 — 다르면 사람이 들어 본다."""
import base64, json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from engine import config

MODEL = 'gemini-2.5-flash'
ASK_LINES = ('이 한국어 음성을 들리는 그대로 받아써라. 고치거나 추측하지 말고, 뭉개져 안 들리는 음절은 [?] 로 써라. '
             '쉼으로 나뉜 말 덩어리마다 하나씩, 시작·끝 시각(초, 소수 둘째 자리)과 함께 JSON 배열 [{"start":0.0,"end":0.0,"text":""}] 만 출력.')
ASK_TEXT = '이 한국어 음성을 들리는 그대로 받아써라. 고치거나 추측하지 말고, 뭉개져 안 들리는 음절은 [?] 로 써라. 받아쓴 글만 출력.'


def _ask(path, prompt, json_out):
    key = os.getenv('GEMINI_API_KEY') or os.getenv('GEMINI_TTS_API_KEY') or config.SECRETS.gemini_api_key
    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / 'a.mp3'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(path), '-b:a', '64k', str(mp3)], check=True)
        data = base64.b64encode(mp3.read_bytes()).decode()
    gen = {'temperature': 0, **({'responseMimeType': 'application/json'} if json_out else {})}
    body = json.dumps({'contents': [{'parts': [{'text': prompt}, {'inlineData': {'mimeType': 'audio/mp3', 'data': data}}]}],
                       'generationConfig': gen}).encode()
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent', data=body,
                                 headers={'Content-Type': 'application/json', 'x-goog-api-key': key})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())['candidates'][0]['content']['parts'][0]['text'].strip()


def transcribe_lines(path):
    rows = json.loads(_ask(path, ASK_LINES, True))
    return [{'start': float(r['start']), 'end': float(r['end']), 'text': str(r['text'])} for r in rows]


def transcribe_text(path):
    return _ask(path, ASK_TEXT, False)
