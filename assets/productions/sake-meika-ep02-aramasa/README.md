# 사케 명가 EP.02 — 아라마사 대화형 (제작 중)

- 대본: docs/기획_째리의술해부_아라마사_대화형_v7_2026-12-08.md (운영자 확정 2026-12-08)
- 앱 녹화: `assets/video/app_search.mp4` — E드라이브 에뮬(AVD sooljjerigo, 앱 com.sooljjerigo.app)에서 2026-12-08 직접 녹화.
  "aramasa no.6" 검색 → 결과 → No.6 S-type 상세 → 판매처별 가격. 1040x1444(상태바 잘라냄), 6.23초,
  검색 3배속 · 결과 2배속 · 상세 2.5배속, 마지막 1.3초 정지(4.93초부터). 화면 가격은 앱 그대로(12/1 확인 값).
  build.py 에 넣을 값: `APP_VID_SEC, APP_FREEZE = 6.23, 4.93`.
- 앱 장면 그림: `assets/img/app/no6{s,r,x}_top.jpg`(No.6 S·R·X 상세 위쪽), `no6s_price_top.jpg`(판매처별 가격) — 같은 에뮬에서 캡처.
- 도구: 하이볼 폴더에서 복사(tts_gemini.py · tts.py · whisky_art.py · build.py 틀). 장면은 `tools/scenes.py`, 대본은 `tools/script.py`(v7 23줄).
- 2026-12-09 무음 임시 음성으로 build → check(오류 0, 경고는 하이볼 편과 같은 종류) → 시안 렌더 확인. **음성(vo/)은 아직 없음.**
- 다음: `TTS_TIMEOUT_SEC=120 python assets/productions/sake-meika-ep02-aramasa/tools/tts_gemini.py`(유료, 승인 후) → build → check → render --strict → ffmpeg 마무리.
