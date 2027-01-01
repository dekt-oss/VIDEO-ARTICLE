# 째리의 술 해부 · 위스키 숙성 v3.1 — "아니, 18년이 12년보다 무조건 맛있는 게 아니라고요?"

대본 정본: `docs/기획_째리의술해부_위스키숙성_v3_2026-12-04.md`(v3.1) + 12번 팔로우·술째리고 문장(운영자 요청 2026-12-05).
틀: `assets/templates/jjeri-anatomy`(막걸리 정답 샘플)와 같은 바·째리·말풍선·카운터. 세계 5개 — duel · cask · peat · blend · quiz.

## 다시 만들기 (0원)
```bash
SSL_CERT_FILE=/root/.ccr/ca-bundle.crt python tools/tts.py   # 대본 바꿀 때만. 클라우드 세션은 프록시 인증서 필요
python tools/build.py
npx --yes hyperframes@0.9.72 check --safe-zone reels
npx --yes hyperframes@0.9.72 render --strict -o renders/raw.mp4
ffmpeg -y -i renders/raw.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:v copy -c:a aac -ar 48000 -movflags +faststart deliver/whisky_age_v31_review.mp4
```

## 지금 상태
- **검토본**: 음성은 무료 Edge TTS(현수). 공개본 음성은 술째리고 프리셋(제미나이 Alnilam) — 운영자 승인 후 교체.
- **배경음 없음**(일부러). 효과음은 Pixabay 라이선스(`assets/sfx/CREDITS.md`).
- 쿨일라는 이름만 말하고 실제 병·상표 그림은 쓰지 않는다. 병은 상표 없는 그림 + 숫자.
