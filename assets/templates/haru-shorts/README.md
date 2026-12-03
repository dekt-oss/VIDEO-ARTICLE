# 하루지식하나 쇼츠 틀 (대화형 · 하나 박사)

2026-12-02 운영자가 "최신 엔진"으로 지정한 하루지식하나 쇼츠 틀을 작업 폴더(git 밖)에서 저장소로 옮긴 것이다.
**아직 자동 엔진이 아니다** — 장면 그림·애니메이션은 편마다 `tools/episodes/*.py` 에 손으로 짠다. 논문마다 자동으로 만드는 엔진은
`docs/plans/2026-12-02-paper-motion-only.md` 다음 단계다.

- 틀: `tools/build_shorts.py`(음성·자막·하나 박사/상대역·표지·효과음·하이퍼프레임 프로젝트), `tools/build_v2.py`(장면 부품·자막 덩어리), `tools/hana.py`(하나 박사 SVG), `tools/build_cover_mock2.py`(표지 시안)
- 편 예시: `tools/episodes/paper_2611_23375.py` — 논문 「AI 코딩 비용 80%」(arXiv 2611.23375, 2026-12-02 유튜브·인스타 게시본). 상대역 이름은 궁금이.
- 음성: 엔진 공용 제미나이 묶음 `config.GEMINI_TTS_PRESETS["haru_host"|"haru_guest"]` — `gemini-3.8-flash-tts`, 하나 박사 Laomedeia · 상대역 Puck,
  말투 지시 없음(3.8 은 지시문을 소리로 읽는다), 1.25배. 기본이 제미나이(유료, 편당 몇 센트) — Edge 로 시험하려면 `TTS_ENGINE=edge`.
- 글꼴은 저장소 `assets/fonts`, 효과음은 `tools/korea-v3/assets/sfx`(Pixabay Content License, CREDITS.md; beep.wav 는 삐 처리음).
- 표지 캡처는 Windows Edge 헤드리스 경로를 쓴다. 결과물(`shorts/`·mp4)은 git 에 넣지 않는다(.gitignore).
- 하이퍼프레임 버전은 고정돼 있지 않다(수동 `npx hyperframes render`) — 엔진으로 옮길 때 `config.MOTION_HYPERFRAMES_PKG` 로 고정한다.
