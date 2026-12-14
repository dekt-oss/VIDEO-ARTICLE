# 째리의 술 해부 · 사케 4편 「일본주도」 — 손작업 제작 폴더
기획(정본): `docs/기획_째리의술해부_사케_일본주도_2026-12-13.md` §11(v4.4 = 11-11). 틀은 3편(`sake-anatomy-ep03-opened`)을 복사했다.

## 상태 (2026-12-14, v4.4 — 앱에 사진 있는 술로 예시 교체)
- [x] 대본 `tools/script.py` (공통 13문장 + 끝 12Y/12I, 줄당 17자 검사 `규칙 위반 0`)
- [x] 병 사진 `assets/img/bottles/` 7장 — 술째리고 앱(k-vivino `review_products.label_image_url`) 그 상품 사진, 라벨 눈 대조 완료
- [x] 음성 `TTS_TIMEOUT_SEC=360 python tools/tts.py` — 제미나이 1회 $0.0159(180초는 시간 초과), 15문장 잘라 b00~b14. 다시 자르기만: `--resplit`(받아쓰기 `assets/vo/heard.json` 재사용, 0원)
- [x] 장면 `python tools/build.py Y|I` → `npx --yes hyperframes@0.9.72 check --safe-zone reels`(둘 다 통과, 오류 0) → `render -o renders/sake-nihonshudo_{Y,I}.mp4`(유튜브 48.47초 · 인스타 48.87초)
- [x] 썸네일 `python tools/thumbnail.py` → `renders/thumbnail.png`
- [x] 설명란 `릴스_설명란.txt`·`유튜브_설명란.txt`, 고정 댓글 `고정댓글.txt`, 주도표 `주도표.md`
- [ ] 소유자 시청 — 특히 4·5번 발음('오오카라구치'·'핫카이산 기조슈', 자동 받아쓰기가 다르게 들음) → 게시는 소유자 승인 후
