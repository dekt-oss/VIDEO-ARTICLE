# 술째리고 위스키 EP.01 — 시바스 리갈 18년 미즈나라 · 제작 로그

**상태: 예약 게시(2026-12-02 18:00 KST, 운영자 지시 2026-12-01).** 공개본 `deliver/chivas18_ep01_final.mp4`(`build.py --final`, 65.7초), 커버 = 첫 프레임. 사진 사용권은 미확인인 채 운영자가 게시를 지시했다.
- 유튜브 쇼츠(술째리고): https://youtube.com/shorts/_DKMIIpGIUA — private + publishAt 2026-12-02T09:00:00Z 확인
- 인스타 릴스: 컨테이너 미리 처리 완료, PC 예약 작업 `chivas18-ep01-ig-reels`(12/2 17:30 깨어나 18:00 게시 + 첫 댓글). 게시 스크립트·로그: `~/Downloads/chivas18-ep01-publish/`
- 문구: `릴스_설명란.txt`, `릴스_댓글.txt`, `유튜브_설명란.txt`
주욘다이 편(`../sake-meika-ep01-juyondai`)의 '째리의 술 수업' 틀을 재사용했다.

| 문서 | 내용 |
|---|---|
| `준비노트.md` | 제품 정체·가격·근거 수집(1차) |
| `대본_v2.md` | 확정 대본 + 문장별 근거표 + 사진 쓰임(운영자 2·3차 수정 반영) |
| `CREDITS.md` | 출처·음악·음성·사진 권리 상태 |

## 다시 만들기
```bash
# 사진: 빅카메라 상품 페이지(https://www.biccamera.com/bc/item/7460056/)의 제조사 소개 이미지 chivasregal_01~07.jpg 를
#       assets/img/src/bic_cms_01~07.jpg 로 손으로 저장(사이트가 자동 다운로드를 막는다). 저장소에는 넣지 않는다.
python tools/cuts.py            # 자르기(늘리지 않음)
python tools/script.py          # 대본 = 확정 원문 검사
python tools/tts_gemini.py      # 음성(유료 소액, 이번 편 약 $0.05) — 바꿀 때만. 특정 문장만: python tools/tts_gemini.py 3 12
python tools/build.py           # 장면·index.html·SRT·timeline.json (공개본: --final)
npx --yes hyperframes@0.9.72 check --safe-zone reels
npx --yes hyperframes@0.9.72 render --strict -o renders/raw.mp4
ffmpeg -y -i renders/raw.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false" -c:v copy -c:a aac -ar 48000 -movflags +faststart deliver/chivas18_ep01_review.mp4
```
화면만 바꿀 때는 음성을 다시 만들지 않는다(`assets/vo/` 그대로 → 0원).

## 음성
제미나이 TTS `gemini-2.5-flash-preview-tts`, 목소리 **Alnilam**(소유자 지정 2026-11-28), atempo 1.40 — 브랜치 `claude/drinks-gemini-tts` 설정과 같다(main 미머지).
모든 문장에 같은 말투 하나, 음 높이 중앙값이 125Hz ±15% 밖이면 3번까지 다시 받는다(운영자 지적 2026-12-01: 문장마다 말투를 바꾸니 123~211Hz 로 흔들려 다른 사람 같았다).
v4 실측 110~170Hz(14문장 중 12문장 123~156Hz). 단어 시각이 없어 자막 시작은 문장 안 쉼에, 칩 등장은 글자 수 비례로 맞춘다.

## 검수(v4, 2026-12-01)
- `hyperframes check --safe-zone reels` 통과. 경고: 맛 카드 페이드인 순간 대비, 자막 1개 1.8초(빠른 말).
- 65.7초 · 1080×1920 · 30fps · −14.6 LUFS · 최고 −2.6 dBFS · 검은 프레임 0.
- **미검증:** 음성을 귀로 듣지 않았다(발음·톤). 사진 사용권.
