"""참고 사진 원본 받기(검토용) — assets/img/src/. 사용권 미확인 자료라 저장소에는 올리지 않는다(.gitignore).
    python tools/fetch_refs.py      # 받은 뒤 python tools/cuts.py
UA 위장·우회 없음: 기본 curl 로 한 번씩만 요청한다. 실패하면 멈춘다.
"""
import hashlib, json, subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = root / 'assets/img/src'
out.mkdir(parents=True, exist_ok=True)
for a in json.loads((root / 'asset_manifest.json').read_text(encoding='utf-8'))['photos']:
    f = out / a['file']
    if f.exists():
        continue
    subprocess.run(['curl', '-sSfL', '--max-time', '30', '-o', str(f), a['image_url']], check=True)
    got = hashlib.sha256(f.read_bytes()).hexdigest()
    if got != a['sha256']:  # 원격 사진이 바뀌면 강조 상자 좌표가 조용히 어긋난다 — 멈춘다
        f.unlink()
        raise SystemExit(f"{a['file']}: 받은 파일이 기록과 다릅니다(sha256) — tools/cuts.py·build.py 좌표를 다시 맞춰야 합니다")
    print('OK', a['file'])
