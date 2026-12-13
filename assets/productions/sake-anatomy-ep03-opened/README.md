# 째리의 술 해부 · 사케 「딴 다음 날이 더 맛있다?」 — 손작업 제작 폴더

기획(정본): `docs/기획_째리의술해부_사케_따고남겨두면_2026-12-13.md`. 틀은 막걸리 정답 샘플 `assets/templates/jjeri-anatomy/` 를 복사했다.

## 상태 (2026-12-13)
- [x] 대본 `tools/script.py` (11문장, 기획서 §3 과 같다)
- [ ] 음성 `python tools/tts.py` — 제미나이 TTS(유료, 편당 몇 센트). **소유자 승인 후 실행**
- [ ] 장면 `tools/build.py` — 세계 5개(bottle · calendar · thermo · fridge · quiz)로 다시 쓴다. 지금 파일은 막걸리 샘플 그대로라 실행하지 않는다
- [ ] `npx --yes hyperframes@0.9.72 check --safe-zone reels` → `render -o renders/sake-opened.mp4`
- [ ] 음원 결정(CC BY 곡 vs `sooljjerigo-groove-117`), 설명란·출처 문구(기획서 §9)

막걸리 샘플에서 가져온 `assets/bgm`·`assets/sfx`·`CREDITS.md` 는 아직 막걸리 편 기준이다. 음원을 정하면 고친다.
