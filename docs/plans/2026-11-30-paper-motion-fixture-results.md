# 논문 구조 2.5D 로컬 실험 결과 — 열전발전기 모델 #2·#3

2026-11-30 · `paper-motion-fixture` 격리본 · 0원(유료 호출·운영 DB·배포·게시·커밋 없음). 근거 문서: `2026-11-30-paper-motion-fixture-evidence.md`(앞 단계 기록, 현재 상태는 이 문서가 우선).
원본: Chen 외 (2017) *Energies* 10(9) 1329, DOI 10.3390/en10091329, CC BY 4.0. 원본 이미지는 쓰지 않았고 독자 도식만 쓴다. 각 화면에 저자·DOI·Fig./쪽·CC BY 4.0·`재도식` 표시가 있다.

**평면판은 새로 만든 실험 대조군이다.** 같은 논문의 기존 승인 영상·대본·지시서는 미확보라서 "기존본 대비 개선"은 판정하지 않는다.
이 문서는 독립 Fable 지적(`paper-motion-fixture-review.md`) 반영본이다. 완료와 미검증을 맨 끝에 나눠 적었다.

## 산출물 (`outputs/paper-motion-fixture/`, gitignore 대상)

MP4 와 HTML 프로젝트는 다른 것이다.

| 구분 | 경로 | 비고 |
|---|---|---|
| **MP4(비교본)** | `final-flat.mp4` / `final-depth.mp4` | 정상 렌더 1회차 |
| MP4(재렌더) | `rerun/final-{flat,depth}.mp4` | 같은 명령 2회차 |
| MP4(무손실 관찰용) | `lossless/depth-{1,2}.mp4` | `--crf 0`, 비교본 아님 |
| **HTML 프로젝트(비교본 원료)** | `project-flat/`, `project-depth/` | MP4 의 입력 |
| HTML 프로젝트(대체 화면 시험) | `abstract-only-project/`, `missing-panel-project/` | **MP4 없음.** 레이아웃 검사 JSON(`*-layout.json`)만 있다 |
| 프레임·시트 | `frames/{flat,depth}-NN.png`, `contact-sheet.png`, `before-after-b1-b2.png` | |
| 감사 기록 | `media-audit.json`, `rerun/repro.json`, `final-{mode}-layout.json` | |

| | 평면 | 2.5D |
|---|---|---|
| 1회차 SHA-256 | `ec003ffd94ab3e675877f1239e03cea0eddccb7bf7892ff66cb17f4b9b9dd39f` | `7c461f72f484c4077b731b302cf0997e4a405ce61e1dda1a1b84b9c5f613df8a` |
| 2회차 SHA-256 | `16dc06f259c02896a09e22437502967f6668f93c312b95929a2bd04412c3f731` | `0b4b058a216a529dea064b3bb2dc5382b48a881dfc5c1a6b7349b05fc12de7df` |
| 크기(1회차) | 1,174,085 B | 1,596,714 B |
| 규격 | h264 1080×1920 yuv420p 30fps 1080프레임 36.000초, AAC 48kHz | 동일 |

## 재현 명령 (저장소 루트에서 실제 실행한 그대로)

**필수 로컬 자산** — 저장소에 없는 것은 gitignore 된 `outputs/` 에 있다.

| 자산 | 위치 | 없거나 다르면 |
|---|---|---|
| Pretendard Bold·Medium | `assets/fonts/` (추적됨) | 핀 불일치로 `blocked/pin_mismatch` exit 2 |
| GSAP 3.15.0 `gsap.min.js` | `outputs/paper-motion-fixture/vendor/` (npm `gsap@3.15.0` 의 `dist/gsap.min.js`, SHA `92bb9a96…0fbb`) | `build` 는 핀·근거 대조·WAV 길이 확인을 지난 뒤 `gsap.read_bytes()` 에서 `blocked / invalid_input_or_build`(`[Errno 2] No such file…`) exit 2, 프로젝트 폴더는 만들어지기 전이라 없음. 해시가 다른 GSAP 는 `GSAP 3.15.0 fixture hash mismatch` 로 같은 단계에서 exit 2. 레이아웃 pytest 4건과 LF/CRLF 빌드 동일성 테스트는 건너뜀 |
| 음성 WAV 4개 | `outputs/paper-motion-fixture/voices/B{1..4}.wav` | `--voice-dir` 를 주면 `pin_mismatch` exit 2. 빼면 **무음 프로젝트**가 만들어지며 비교본이 아니다 |
| HyperFrames 0.9.72 + puppeteer-core + Chromium | `%LOCALAPPDATA%\Programs\HyperFrames\resources\app.asar.unpacked\node_modules\{hyperframes,puppeteer-core}`, `~\.cache\hyperframes\chrome\chrome-headless-shell\win64-158.0.8127.36\...\chrome-headless-shell.exe` | 렌더·레이아웃 검사 불가. 환경변수 `PAPER_FIXTURE_PUPPETEER`·`PAPER_FIXTURE_CHROME` 로 다른 위치 지정 |

**WAV 출처: 기록 없음(확인 불가).** 어떤 도구·계정으로 만들었는지, 본문 문구(`voice`)와 같은 내용을 읽는지는 확인하지 못했다. 이 환경에서 소리를 들을 수 없고 음성 인식도 쓰지 않았다. SHA·길이·무음 경계만 확인했다(아래 "미검증").

```powershell
# 1) 근거 대조만 (정상 진입점, 입력 기본값 = tests/fixtures/paper_motion_teg.json)
python scripts/paper_motion_fixture.py check --mode depth
# 2) 프로젝트 빌드 — blocked 면 폴더를 만들지 않는다(중간 실패 시에도 지운다)
python scripts/paper_motion_fixture.py build --mode flat  --out outputs/paper-motion-fixture/project-flat  --gsap outputs/paper-motion-fixture/vendor/gsap.min.js --voice-dir outputs/paper-motion-fixture/voices
python scripts/paper_motion_fixture.py build --mode depth --out outputs/paper-motion-fixture/project-depth --gsap outputs/paper-motion-fixture/vendor/gsap.min.js --voice-dir outputs/paper-motion-fixture/voices
# 3) 전 프레임 레이아웃 검사(출력 JSON 이 4)의 입력)
node hf_templates/paper_motion_fixture/inspect.cjs outputs/paper-motion-fixture/project-depth <puppeteer-core 폴더> <chrome-headless-shell.exe> > outputs/paper-motion-fixture/final-depth-layout.json   # flat 도 같게
# 4) 로컬 렌더 (#203 API 미사용)
node "$env:LOCALAPPDATA\Programs\HyperFrames\resources\app.asar.unpacked\node_modules\hyperframes\bin\hyperframes.mjs" render outputs/paper-motion-fixture/project-depth -o outputs/paper-motion-fixture/final-depth.mp4 -f 30 -q looks -w 1   # flat 도 같게
# 5) 미디어 검사·프레임·시트 / 재렌더 비교
python scripts/inspect_paper_motion_fixture.py outputs/paper-motion-fixture
python scripts/compare_paper_motion_renders.py outputs/paper-motion-fixture
```

## 이번 수정 (독립 검사 지적 반영)

### 1. 2.5D 비트 동일 아님 — 원인 미확정
- 이전 문서의 "인코더 수준의 픽셀 잡음"은 **근거 없는 단정이라 철회**한다. 무손실(`--crf 0`)로 2.5D 를 두 번 렌더해도 117프레임(38~659)이 달랐다(최소 PSNR 85.9dB). 즉 인코딩 전의 화면 캡처 단계에서 이미 차이가 있다. 독립 검사도 같은 방향을 관찰했다(무손실에서 246프레임 차이).
- 원인은 **확정하지 못했다.** 렌더러 화면 캡처(호스트 GPU 경로) 비결정과 손실 인코딩의 전파가 유력하나 이 실험에서 분리 검증하지 않았다. HyperFrames 도움말의 결정적 렌더 옵션(`--docker`)은 사용하지 않았다.
- 이번 수정판은 **평면판도 비트 동일하지 않다**(이전 단계의 "평면 비트 동일"은 이 판에서 재현되지 않았다). 2회차 비교(`rerun/repro.json`, 정상 렌더 CRF16):

| 쌍 | 달라진 프레임 | 최소 PSNR(psnr_avg) | 평균 psnr_avg | 음성 경계 편차 | 장면 시작(180/390/660) 편차 |
|---|---|---|---|---|---|
| 평면 1↔2회차 | 210 (180~389) | 79.0 dB | 81.5 dB | 0.000초 | 0.000초 |
| 2.5D 1↔2회차 | 242 (36~389) | 55.8 dB | 62.0 dB | 0.000초 | 0.000초 |
| 2.5D 무손실 1↔2 | 117 (38~659) | 85.9 dB | — | 0.000초 | 0.000초 |

타이밍(음성 경계·장면 시작)은 ±0.05초 이내(실측 0)로 재현됐으나, 영상 파일은 어느 쪽도 비트 재현을 주장하지 않는다. (PSNR 은 "최소 psnr_avg"와 "평균 psnr_avg"를 구분해 적는다.)

### 2. 문서 경로·재현
- 제어문자가 들어갔던 `<HyperFrames>` 경로를 위 표·명령처럼 올바른 문자열로 바꿨다.
- 명령을 저장소 루트 기준으로 통일하고 실제로 실행했다(build·check·inspect 모두 exit 0).
- 레이아웃 검사 JSON 저장 단계를 3)으로 명시했다. `abstract-only`·`missing-panel` 은 **HTML 프로젝트와 JSON 만** 있고 MP4 는 없다(앞 문서의 "렌더 생성" 표현을 정정).
- 이전 문서의 "재렌더 ±0.05초 미측정" 문구는 삭제했다(측정함, 위 표).

### 3. smoke 기록
아래 "smoke" 절에 작업자 실행(6/6)과 독립 검사 실행(5/6)을 함께 적었다. 실패는 `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…` 이며 그 테스트 자신의 `tmp_path` 안 `drinks_apify_fresh` 가 남아 생기는 기존 간헐 실패로 보인다. "임시 폴더를 분리해서 해결됐다"는 인과는 **철회**한다. 이 테스트는 이번 변경과 무관하며 수정하지 않았다(범위 밖).

### 4. B1·B2 도형을 원문과 맞춤 (PDF Fig. 5b–c·6a–b 기준, 부분 도식은 화면에 표기)
| 항목 | 이전 | 이번 |
|---|---|---|
| 돌출부 | 단면에 3개 | **1개**(Fig. 5c 에 라벨된 Bulge). 접촉면 평면도(Fig. 6b)의 돌출부 줄 3개는 B2 패널에 유지 |
| 거친 벽 | 고온 유로 아래만 주황 점선(범례 없음) | **그리지 않음**, B1 화면에 `거친 벽 생략` 표기 |
| 실리콘 그리스 | 모듈 윗면만 | 모듈 위·아래 두 층(Fig. 5b·c 와 일치) |
| 범례 | B1 에 돌출부 없음 | B1 범례: 열전 모듈·전열판·#3 돌출부·그리스 |
| 접촉면 2×4 | 닫힌 상자로 8개처럼 보임 | 제목 `접촉면 · 일부`, B2 화면에 `접촉면은 일부만`(실제 40개는 B4 대사) |
| 라벨 위치 | 카메라가 도형만 이동해 라벨이 다른 행 높이로 어긋남 | 카메라를 이동 전용(확대 없음, x 12·y −6px)으로 바꾸고 라벨 그룹도 같은 y 로 이동. 모든 프레임에서 `고온/저온 유로` 라벨 중심이 해당 채널 사각형 안에 있는지 검사(`label_level`) |
| 모드 표기 | `2.5D 실험판`이 B3·B4 에도 표시 | 장면별 표기. B1·B2 만 모드별(`합성 평면 대조군 · B1·B2` / `2.5D 실험판 · B1·B2 단면`), B3·B4 는 두 판 공통 `평면 도식 · 두 판 공통` |

유지한 것: 원문 앵커·부품 목록·대사·음성(WAV SHA 동일)·장면 시간(0/6/13/22/36초)·B3/B4 도형. B3/B4 장면 HTML 해시가 평면=2.5D(`42e1fcaa…`, `9d03032d…`) — 공통 모드 표기 덕에 장면 전체가 같다.
2.5D 변화는 B1·B2 단면의 옆·윗면과 카메라 이동뿐이다. 측정 위치·방향·수치 장면에는 2.5D 를 쓰지 않는다.

### 5. 변조 방어 (리뷰의 세 프로브)
`scripts/paper_motion_fixture.py` 의 `PINS`(SHA-256)와 `verify_pins()` 가 `check`·`build` 때 기준 fixture·템플릿·글꼴 2종을 확인하고, `--voice-dir` 를 줄 때 WAV 4개도 확인한다. 불일치는 `blocked / pin_mismatch`, exit 2, 프로젝트 미생성. `tests/test_paper_motion_pins.py` (이전 회차 6건, 이번 패치 후 15건):
- 템플릿의 막대 값 `8.6→9.6`, 역류 화살표→평행류: 둘 다 `pin_mismatch: template` 로 차단
- `B2.wav` 를 `B1.wav` 로 바꿔치기: `pin_mismatch: voice:B2` 로 차단
- 기준 fixture 의 `8.6→9.6`: `pin_mismatch: reference` 로 차단
- 템플릿의 막대 값이 fixture `watts` 와 같은지 비교하는 테스트 추가
- **줄바꿈(이번 패치)**: Git 관리 텍스트(기준 fixture·템플릿)는 CRLF→LF 로 접은 뒤 SHA 를 비교하므로 Windows(autocrlf, 이 체크아웃은 CRLF) 와 LF 체크아웃이 같은 핀을 쓴다. 글꼴·WAV·GSAP 은 바이트 동일 기준 그대로다(글꼴 1바이트 변경 → `pin_mismatch: font:…`). 같은 진입점(`scripts/paper_motion_fixture.py` 를 LF·CRLF 로 복사한 모의 체크아웃에서 실제 CLI 실행)으로 확인: 줄바꿈만 다르면 `check` exit 0 `accepted`, 템플릿(`[196,2,8.6]→9.6`)·fixture(`8.6→9.6`) 값 변경은 두 줄바꿈 모두에서 `check`·`build` 가 `pin_mismatch`(location `template`/`reference`) exit 2, 출력 폴더 미생성. LF·CRLF 모의 체크아웃이 만든 프로젝트의 `index.html`·`plan.json` 은 서로 바이트 동일.
- **저장 프로젝트·기존 MP4 재사용**: LF·CRLF 모의 체크아웃으로 평면·2.5D 를 `--voice-dir` 포함해 다시 빌드한 결과가 저장된 `project-flat`·`project-depth` 와 `.hyperframes/`(렌더러가 만든 상태 파일 2개) 를 뺀 전 파일 **10개**(index.html·plan.json·hyperframes.json + assets 7개: 글꼴 2·GSAP 1·WAV 4)에서 바이트 동일했다. 프로젝트 폴더 전체는 12개 파일이고, 나머지 2개가 위 `.hyperframes/` 상태 파일이다. 템플릿 의미와 빌드 출력이 같으므로 기존 MP4 는 이 프로젝트에서 렌더된 것으로 재사용할 수 있다(MP4 를 새로 렌더하지 않았고 MP4 비트 동일은 주장하지 않는다).
- 한계: 핀은 "의도한 편집은 핀 표를 함께 고치는" 잠금이며, 화면의 숫자·화살표를 fixture 에서 읽어 그리는 **데이터 바인딩은 아니다**(템플릿은 여전히 값을 직접 가진다). WAV 의 내용(말하는 문구)은 핀으로 보장되지 않는다.

### 6. 깨끗한 checkout 에서 레이아웃 테스트가 깨지던 문제 (커밋 전 마지막 항목)
- **재현**: `outputs/` 없는 사본에서 `tests/test_paper_motion_layout.py` 를 돌리면 `build` 가 먼저 실행되어 GSAP 파일이 없다는 `CalledProcessError`(`build` exit 2)로 **실패**했다(`FAILED …test_b1_b2_stay_inside_panel_with_model_gap[flat]`). 도구 확인(`tools()`)이 `build` 뒤에 있었기 때문이다.
- **수정**: 확인(`preflight()`)을 build 앞으로 옮기고, 4개 케이스(평면 정상·2.5D 정상·모델 겹침 음성 대조·라벨 행 음성 대조)를 한 pytest `test_local_browser_layout_checks` 로 묶었다. 도구·GSAP 이 없으면 한 번만 skip 하고, 실패하면 `failed cases: {케이스명: 사유}` 로 어느 케이스가 왜 실패했는지 남긴다. pins 의 로컬 자산 2건(WAV 바꿔치기·LF/CRLF 빌드)도 `test_local_asset_pins` 한 건으로 묶었다. 임계값(CI skip 14, 간격 16px 등) 상향·가짜 자산·다운로드·CI 변경은 하지 않았다.
- **템플릿 변경 없음 → MP4 재렌더 없음**: `index.html` 해시는 핀(`PINS["template"]`)과 같고 기존 `final-*.mp4` 는 그대로다.
- **독립 확인용 재현 명령**(저장소 루트, Python 3.11, `PYTHONUTF8=1`):
  - 자산 보유: `python -m pytest -q -rs tests/test_paper_motion_fixture.py tests/test_paper_motion_pins.py tests/test_paper_motion_layout.py` → 27 passed
  - 수집 수: `python -m pytest --collect-only -q <같은 3개 파일>` → 27 tests collected
  - 깨끗한 사본: `git ls-files -co --exclude-standard -z | tar --null -T - -cf - | tar -xf - -C <빈 폴더>` 로 `outputs/` 제외 사본을 만든 뒤 그 안에서 같은 pytest → 25 passed, 2 skipped(`-rs` 가 skip 두 곳을 출력)
  - 수정 전 재현: 위 깨끗한 사본에서 옛 `test_paper_motion_layout.py`(git 에는 없고 이 문서 앞 버전) 는 `build` 에서 실패했다.

## 검사 결과 (수정판)

| 항목 | 결과 |
|---|---|
| 정상 진입점 테스트 | 직전 회차 **22건**(fixture 12 + pins 6 + layout 4. 직전 문서의 "7건·23건"은 오기: smoke 총합이 이전 4093 → 4100 으로 +7 = layout +1·pins +6). 이번 패치 후 **27건**(fixture 12 + pins 14 + layout 1, `pytest --collect-only` 27 collected). 로컬 자산이 있는 이 체크아웃: **27 passed**. 자산·outputs 없는 깨끗한 사본: **25 passed, 2 skipped**(pins `test_local_asset_pins` 1, layout `test_local_browser_layout_checks` 1; 이전엔 layout 4 + pins 2 로 최대 6 건 건너뜀). CI 건너뜀 가드는 14 그대로 두었고 최신 CI 가 11 건이었으므로 11+2=13 으로 한도 안이다(CI 실행은 하지 않음) |
| 레이아웃 전 프레임(1080×2) | 위반 0, 외부 요청 0, 글꼴 2종 로드, 글리프 누락 0(실행 55개). 최소 모델 간격 B1 70.8 / B2 23.9px |
| 정상·변조 재검사 | 정상 입력 exit 0. 변조: 간격(모델 #2 이동), 라벨 행 어긋남, 템플릿·WAV·fixture 핀 모두 차단 확인 |
| 안전 영역 | 4띠 × 1080프레임 × 2편 = 8,640회 이탈 0 |
| 평면 대비 동일성 | 디코딩 오디오 해시 동일 `4860cbed…e6e1`, 음성 경계 동일, 장면 시작 180/390/660 동일, B3/B4 HTML 해시 동일 |
| 실제 프레임 | `frames/` (0·105·179/180·270·389/390·540·659/660·810·1079), `contact-sheet.png`, `before-after-b1-b2.png` — 라벨이 해당 채널과 같은 높이, 모델 #2·#3 사이 여백, 모드 표기 확인 |

## smoke
원본 명령 `bash scripts/smoke.sh`, Python 3.11.15 venv, `PYTHONUTF8=1`, 이 작업 전용 새 TEMP/TMP/TMPDIR, 다른 워커 파일 삭제 없음.
- **작업자 이력**: 수정 전 판 `SMOKE OK 6/6`(pytest 4089 통과·4 건너뜀, 우연 통과). 직전 판(전용 TEMP `smoke-tmp-5`) `SMOKE FAIL 5/6 (실패: pytest)`(4095 통과·1 실패·4 건너뜀).
- **독립 재검사 실행**: 직전 판에서 `SMOKE OK 6/6`(4096 passed·4 skipped, 이 문서의 22건 포함). 같은 코드에서 작업자 5/6 과 독립 6/6 이 갈렸고 갈리는 원인은 아래 기존 간헐 테스트다.
- 독립 검사 회차: 마지막 줄 `SMOKE FAIL 5/6 (실패: pytest)` (4088 통과·1 실패·4 건너뜀), 실패 테스트 `test_leftover_from_a_killed_run…`(위 3 참조). 전용 임시 폴더 3개 단독 실행은 실패·통과·실패.
- **이번 판(전용 새 TEMP `…\scratchpad\smoke-tmp-5`)**: 마지막 줄 **`SMOKE FAIL 5/6 (실패: pytest)`**, pytest 4095 통과·1 실패·4 건너뜀(958초). 실패 테스트는 같은 `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…` 이고, 남은 폴더는 `smoke-tmp-5\pytest-of-jun\pytest-0\test_leftover_from_a_killed_ru0\drinks_apify_fresh`(그 테스트 자신의 `tmp_path`) 였다. 웹 node 테스트·주류 e2e·tsc·lint 는 통과. 당시 논문 fixture 테스트 22건은 모두 통과(실패 목록에 없음).
- 정리: 전용 임시 폴더에서도 같은 기존 간헐 실패가 재현되므로 smoke 통과 여부는 이번 변경과 무관한 이 테스트에 좌우된다. 6/6 은 우연히 통과한 회차로 본다. 이 테스트는 범위 밖이라 수정하지 않았다.

- **현재 판(이번 패치 후, 전용 새 TEMP `smoke-tmp-6`)**: 마지막 줄 **`SMOKE FAIL 5/6 (실패: pytest)`**, pytest 4104 통과·1 실패·4 건너뜀(576초). 실패는 같은 기존 간헐 테스트 `tests/test_drinks_meme_refine.py::test_leftover_from_a_killed_run…`(자체 `tmp_path` 의 `drinks_apify_fresh`)뿐이고 논문 fixture 31건은 모두 통과. 웹 node·주류 e2e·tsc·lint 통과. 독립 실행의 6/6 은 이 간헐 테스트가 통과한 회차다. 이 테스트는 범위 밖이라 수정하지 않았다.

- **이번 패치 후(전용 새 TEMP `smoke-tmp-7`)**: 마지막 줄 **`SMOKE OK 6/6`**, pytest 4101 통과·4 건너뜀(540초). 변경된 테스트 실행(위 "검사 결과"의 27건 passed / 깨끗한 사본 25 passed·2 skipped)과 smoke 는 별개 기록이다. 앞서 5/6 으로 끝난 회차들의 실패는 모두 기존 간헐 테스트(`test_leftover_from_a_killed_run…`)였고 이번 회차는 그 테스트가 통과했다(원인 미해결, 범위 밖). 이 smoke 는 작업자 실행이므로 독립 확인은 위 "독립 확인용 재현 명령"으로 한다.

## 완료 / 미검증

**완료(이 환경에서 직접 확인)**: B1·B2 도형·라벨·범례 수정, 평면·2.5D 재렌더 2회씩과 무손실 2회, 타이밍·오디오·안전영역·전 프레임 검사, 핀·변조 시험, 문서 정정.

**미검증 / 말할 수 없는 것**
- 같은 논문의 기존 승인본 대비 개선, 시청자 평가, 2.5D 가 평면보다 이해를 돕는지.
- 2.5D·평면 영상의 비트 재현성과 렌더 비결정의 원인(미확정).
- 음성 내용이 `voice` 문구와 같은지, 음성의 생성 출처·권리(기록 없음, 들어볼 수 없음).
- 거친 벽·그리스·접촉면의 원문 대응은 PDF 의 해당 그림을 재확인하지 않고 독립 검사의 대조 결과(Fig. 5b–c·6)를 따라 고쳤다. 이번 세션에서 PDF 를 다시 열어보지 않았다.
- 실기기 UI 안전 영역, #203 API·운영 경로 호환, 다른 PC 에서의 빌드(WAV·GSAP 이 저장소에 없음).
- 리뷰의 낮은 우선순위 항목(선 굵기 포함 경계, 매직 넘버 중복, CI 건너뜀 여유, `docs/deviation` 위치)은 이번 범위 밖이라 손대지 않았다.
