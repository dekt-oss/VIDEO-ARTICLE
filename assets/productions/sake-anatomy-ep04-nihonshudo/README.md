# 째리의 술 해부 · 사케 4편 「일본주도」 — 손작업 제작 폴더
기획(정본): `docs/기획_째리의술해부_사케_일본주도_2026-12-13.md` §11(v4.6 = 11-13). 틀은 3편(`sake-anatomy-ep03-opened`)을 복사했다.

## 상태 (2026-12-14, v4.6 — 컷 빠르게 · 도입부 '돈 날림 주의!' · 산도 = 맛의 진하기)
- [x] 대본 `tools/script.py` (공통 14문장 + 끝 12Y/12I, 13번 앱 홍보는 두 판 공통, 줄당 17자 검사 `규칙 위반 0`)
- [x] 병 사진 `assets/img/bottles/` 7장 — 술째리고 앱(k-vivino `review_products.label_image_url`) 그 상품 사진, 라벨 눈 대조 완료
- [x] 음성 `TTS_TIMEOUT_SEC=360 python tools/tts.py` — v4.6 은 제미나이 2회($0.0178 '1.1'을 '1.2'로 읽어 버림 + $0.02 사용), 16문장 잘라 b00~b15(문장 안 긴 쉼은 0.18초로 줄임). 지금 자르기: `--resplit`(손 고침 없음). 다시 자르기만: `--resplit`(받아쓰기 `assets/vo/heard.json` 재사용, 0원)
- [x] 장면 `python tools/build.py Y|I` → `npx --yes hyperframes@0.9.72 check --safe-zone reels`(둘 다 통과, 오류 0) → `render -o renders/sake-nihonshudo_{Y,I}.mp4`(v4.6: 유튜브 55.97초 · 인스타 56.10초)
- [x] 썸네일 `python tools/thumbnail.py` → `renders/thumbnail.png`
- [x] 설명란 `릴스_설명란.txt`·`유튜브_설명란.txt`, 고정 댓글 `고정댓글.txt`, 주도표 `주도표.md`
- [x] 게시(2026-12-14 소유자 "업로드 해줘", v4.6): 유튜브 공개 https://youtube.com/shorts/UvcttofVgTY · 인스타 릴스 https://www.instagram.com/reel/Dg7S5SYAEmG/ (첫 전송 400 → 같은 컨테이너 재전송 200, 3편과 같음) · 인스타 참여 댓글 게시(고정은 앱에서 손으로)
- [ ] 소유자: 인스타 댓글 고정·유튜브 고정 댓글 달기, '주도' 댓글에 DM 으로 주도표 보내기(자동 DM 없음)
