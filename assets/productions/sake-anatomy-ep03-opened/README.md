# 째리의 술 해부 · 사케 「딴 다음 날이 더 맛있다?」 — 손작업 제작 폴더

기획(정본): `docs/기획_째리의술해부_사케_따고남겨두면_2026-12-13.md`. 틀은 막걸리 정답 샘플 `assets/templates/jjeri-anatomy/` 를 복사했다.

## 상태 (2026-12-13)
- [x] 대본 `tools/script.py` (11문장, 기획서 §3 과 같다)
- [x] 음성 `python tools/tts.py` — 제미나이 TTS 11개 생성(2026-12-13, 소유자 승인). 말 길이 합 약 29초
- [x] 장면 `tools/build.py` — 세계 5개(bottle · calendar · thermo · fridge · quiz). 사케 부품은 `tools/art_sake.py`
- [x] `npx --yes hyperframes@0.9.72 check --safe-zone reels`(오류 0) → `render -o renders/sake-opened.mp4`(36.8초, renders/ 는 커밋 안 함)
- [x] 음원: **배경음악 없음**(소유자 2026-12-13). 효과음만
- [x] 설명란 `릴스_설명란.txt`(기획서 §9 출처 문구)
- [ ] 소유자 시청 확인 → 게시는 소유자 승인 후

배경음악 파일은 지웠다. 효과음(`assets/sfx`)은 HyperFrames 내장 그대로다.
