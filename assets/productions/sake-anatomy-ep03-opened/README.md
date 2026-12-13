# 째리의 술 해부 · 사케 「오픈한 다음 날이 더 맛있다?」 — 손작업 제작 폴더

기획(정본): `docs/기획_째리의술해부_사케_따고남겨두면_2026-12-13.md`. 틀은 막걸리 정답 샘플 `assets/templates/jjeri-anatomy/` 를 복사했다.

## 상태 (2026-12-13, v3 — 와인 사례·앱 홍보·짧은 캡션)
- [x] 대본 `tools/script.py` (15문장, 기획서 §3 v3 와 같다. 줄당 17자 검사 내장)
- [x] 음성 `TTS_TIMEOUT_SEC=180 python tools/tts.py` — 제미나이(15문장은 기본 대기 45초로 모자라 타임아웃이 났다) TTS **한 번 호출**로 15문장을 읽혀 `assets/vo/all.wav`, 문장별로 잘라 b00~b14(1.30배). 다시 자르기만: `--resplit`(TTS 비용 0, 받아쓰기 1회 약 1센트 — 결과가 매번 달라 자르는 위치가 조금 바뀔 수 있다). 발음 점검: `python tools/verify_vo.py`
- [x] 장면 `tools/build.py` — 세계 6개(bottle · calendar · thermo · fridge · quiz · outro). 부품 `tools/art_sake.py`(v2 디테일)
- [x] `npx --yes hyperframes@0.9.72 check --safe-zone reels`(통과) → `render -o renders/sake-opened.mp4`(50.3초 — 5판: 장면별 효과음 26종, 퀴즈 → 끝인사 바로 이음)
- [x] 썸네일 `python tools/thumbnail.py` → `renders/thumbnail.png`(1080×1920)
- [x] 음원: **배경음악 없음**(소유자 2026-12-13). 효과음만
- [x] 캡션 `릴스_설명란.txt`(짧게: 훅·핵심·앱·출처) · 고정 댓글 `고정댓글.txt`(퀴즈 번호 + 경험담 질문)
- [ ] 소유자 시청 확인 → 게시는 소유자 승인 후



배경음악 파일은 지웠다. 효과음(`assets/sfx`)은 HyperFrames 내장 + 위스키 편에서 코드로 합성한 소리(`sake/`·`whisky/`)를 장면별로 섞어 쓴다(5판, 26종).
