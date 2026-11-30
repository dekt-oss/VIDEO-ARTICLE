# 논문 모션 M0/M3 증거 시트 — 열전발전기 열교환판 단면

> **시점 표기(2026-11-30 수정):** 아래 "이번 확인 결과"의 '모두 미검증', '추가 파일은 이 문서 한 개', 'SMOKE FAIL 2/6' 은 이 문서를 쓴 앞 단계의 기록이다. 이후 렌더·검사·smoke 는 `2026-11-30-paper-motion-fixture-results.md` 가 현재 상태다.

2026-11-30 KST · `paper-motion-fixture` · 기준 HEAD `7cc64b654d3d52d60e1c0f494156b58aa1a796b1`

**M0 공개 후보 확인.** Chen 외의 열전발전기 논문 한 편을 골랐다. 모델 #2와 #3의 모듈 접촉 구조는 PDF Fig. 5–6에서 대조할 수 있다. 측정 위치와 유동 방향은 같은 논문의 별도 모델 #2 실험 Fig. 11에서 검수한다. **M3는 검수 자료 준비 단계다.** 동일 논문의 기존 영상·승인 대본·지시서 미확보로 기존본 대비 개선 판정은 보류한다.

## M0 자료와 재현

| 자료 | 직접 확인한 범위와 상태 |
|---|---|
| 기준 명세 | `../영상-엔진강화/docs/plans/2026-11-29-paper-report-motion-rules.md`의 §4·§5. 해당 워크트리의 미추적 원문을 읽었다. SHA-256 `12de0a0526a70537087e32fdb4a4c186aa35a037f41400df2689e54b45854f54`. |
| 논문 원문 | Jinlong Chen, Kewen Li, Changwei Liu, Mao Li, Youchang Lv, Lin Jia, Shanshan Jiang (2017), *Enhanced Efficiency of Thermoelectric Generator by Optimizing Mechanical and Electrical Structures*, *Energies* 10(9), 1329. 출판사 PDF HTTP 200, 4,520,538 bytes, 15쪽, SHA-256 `c986e9e3ef7e1da69bf76e7fca04bae9b9516726db29ea9b40481f312a5aad7e`. PDF 뷰어 쪽과 인쇄된 쪽이 일치한다. [DOI](https://doi.org/10.3390/en10091329) · [출판사 본문](https://www.mdpi.com/1996-1073/10/9/1329) · [확인한 출판사 PDF](https://mdpi-res.com/d_attachment/energies/energies-10-01329/article_deploy/energies-10-01329.pdf) |
| 이용 조건 | PDF 15쪽과 출판사 본문 모두 CC BY 4.0 표시. 재도식에는 저자, 제목·DOI, 적용 라이선스 링크, 사용한 Fig./쪽, 변경 표시를 넣는다. 이번 검수는 독자 도식의 근거 대조를 전제로 하며 원본 사진과 그림 파일은 저장소·업로드 대상에서 제외한다. [CC BY 4.0 이용 조건](https://creativecommons.org/licenses/by/4.0/deed.ko) |
| 기존 영상·대본·지시서 | **미확보, 세 항목 모두 SHA 없음.** 이 격리본과 로컬 프로젝트 `projects/VIDEO-ARTICLE-public`의 `docs/preview-2026-*`, `artifacts/explanation-v2-*`, 관련 워크트리의 `outputs`·`assets`·fixture를 확인했다. 논문 계열 미리보기는 있으나 캡처·지시서로 확인한 음파 논문과 RF 소재, 리포트·주류 fixture는 이번 제목/DOI의 비교 자료로 연결되지 않는다. 접근이 거부된 타 워크트리의 일부 임시 폴더와 운영 저장소는 확인 범위 밖이다. 공개 후보는 프로젝트 승인 기록 미확인이다. |

아래 명령은 공개 PDF만 OS 임시 폴더에 받는다. 해시가 다르면 위 앵커를 그대로 재사용하지 말고 PDF 버전과 각 패널을 다시 확인한다. SHA-256 전체를 `source_snapshot_id`에 사용한다.

```powershell
$pdfUri = 'https://mdpi-res.com/d_attachment/energies/energies-10-01329/article_deploy/energies-10-01329.pdf'
$pdfPath = Join-Path $env:TEMP 'paper-motion-fixture-en10091329.pdf'
Invoke-WebRequest -UseBasicParsing -Uri $pdfUri -OutFile $pdfPath
if ((Get-FileHash -LiteralPath $pdfPath).Hash -ne 'C986E9E3EF7E1DA69BF76E7FCA04BAE9B9516726DB29EA9B40481F312A5AAD7E') {
    throw 'PDF snapshot mismatch'
}
# Python과 pypdfium2가 있는 로컬 환경에서 실행. 아래 인덱스만 0부터 센다.
python -c "import sys, pathlib, pypdfium2; path=pathlib.Path(sys.argv[1]); pdf=pypdfium2.PdfDocument(str(path)); print(len(pdf)); [pdf[p-1].render(scale=1.65).to_pil().save(path.with_name('paper-motion-fixture-p%d.png'%p)) for p in (3,5,6,7,10,11,15)]" $pdfPath
```

이번에 Python 3.14와 pypdfium2 5.15.2로 페이지를 렌더하고 본문을 추출했다. Fig. 1·5·6·7·11·13과 15쪽 이용 조건을 렌더 이미지로 직접 대조했다. 출처 카드 예시는 `Chen 외 (2017) · Fig. 5b–c, 6a–b · PDF p. 6`, 다음 줄은 `10.3390/en10091329 · CC BY 4.0 · 재도식`이다. 전체 저자와 라이선스 링크는 검수 메타와 크레딧에 둔다.

## 구조 시트 입력

아래 ID는 검수용 로컬 근거 키다. 실제 승인 Fact Sheet에서는 각 ID를 승인된 `claim_ids`에 연결하고 실험 조건, `claim_kind`, `causal_strength`, `evidence_grade`를 확인한다. 이 표 자체는 운영 승인 상태를 부여하지 않는다. Fig. 6의 접촉 배치는 Fig. 5의 단면과 이어서 비교하되 투영을 바꿀 때 화면에 `접촉면 배치`를 표시한다. 깊이·치수는 비례를 주장하지 않고 화면에 `축척 없음`을 붙인다.

| part ID / kind | label / geometry_description | source_anchor / 근거 키 |
|---|---|---|
| `hot_2`, `cold_2` / channel | 모델 #2 고온·저온 유로. Fig. 5b 단면에서 상부·하부의 넓은 직사각형 영역. | p. 6 Fig. 5b / `C2` |
| `plate_2`, `teg_2`, `grease_2` / plate, module, interface | 모델 #2 전열판, 판 사이 모듈, Fig. 5b에서 라벨로 확인되는 실리콘 그리스 층. 모듈 접촉면 배치는 Fig. 6a에 근거한다. | p. 6 Fig. 5b·6a / `C2` |
| `hot_3`, `cold_3` / channel | 모델 #3 고온·저온 유로. Fig. 5c의 상·하부 영역이며, 거친 벽은 그림에 표시된 면에만 비정량 표시한다. | p. 6 Fig. 5c, p. 7 §4.1 / `C3` |
| `plate_3`, `bulge_3`, `groove_3`, `teg_3`, `grease_3` / plate, ridge, groove, module, interface | 모델 #3 전열판, 돌출부·홈, 사이에 배치한 모듈, 그림에서 라벨로 확인되는 그리스 층. Fig. 6b에서 돌출부 줄과 두 열의 모듈 배치를 확인한다. | p. 6 Fig. 5c·6b, p. 7 §4.1 / `C3` |
| `points_hot_2`, `points_cold_2` / observation markers | **별도 길이 방향 도식.** Fig. 11의 고온 측 1–5, 저온 측 1′–5′ 점을 동일 번호 쌍으로 정렬한다. 양 패널 모두 왼쪽에서 오른쪽으로 번호가 증가한다. | p. 10 §4.5 Fig. 11a–b / `C_FLOW` |

| relation ID | from → to / type | 원문 대조와 한계 |
|---|---|---|
| `r_stack_2` | `hot_2 → cold_2` / above | `C2`, Fig. 5b. 중간에 판과 모듈을 유지한다. 바로 접촉한 유체처럼 표현하면 실패. |
| `r_surface_2` | `teg_2 → plate_2` / surface_contact_layout | `C2`, Fig. 5b·6a. Fig. 6a는 #1과 #2 공통 접촉 형태다. 그림의 빈 부분을 측정된 공기층·간격으로 표시하면 실패. |
| `r_stack_3` | `hot_3 → cold_3` / above | `C3`, Fig. 5c. 유로 사이 모듈을 유지한다. |
| `r_inset_3a`, `r_inset_3b` | `teg_3 → bulge_3` / bounded_by, `teg_3 → groove_3` / inset_layout | `C3`, Fig. 5c·6b와 p. 7 §4.1. 모듈을 유체 내부에 넣거나 돌출부를 모듈과 같은 부품으로 합치면 실패. |
| `r_hot_points`, `r_cold_points` | `points_hot_2 → hot_2`, `points_cold_2 → cold_2` / measurement_side | `C_FLOW`, Fig. 11a–b 안에서만 표시한다. Fig. 5b/c의 특정 단면에 센서를 꽂지 않는다. Fig. 1·§2는 양측 평균 온도 측정 설명으로, 이 점들의 센서 깊이·고정구·모델 #3의 측정 위치를 확정하지 않는다. |
| `r_flow_a`, `r_flow_b` | `hot_2 → cold_2` / relative_flow_direction | `C_FLOW`, Fig. 11a: 고온·저온 모두 화면 오른쪽. Fig. 11b: 고온은 오른쪽, 저온은 왼쪽. 화살표는 **유체 이동**을 뜻한다. 1–5 순서는 역류에서도 유지한다. Fig. 5c나 #3에 Fig. 11 화살표를 전이하면 실패. |

### observations와 장면 초안

| beat | 화면 및 내레이션 의미 | 앵커와 한계 |
|---|---|---|
| B1 전체 | “고온 유로와 저온 유로 사이에 열전 모듈이 놓입니다.” 모델 #2·#3 단면을 공통 방향으로 정렬한다. | `C2/C3`, p. 6 Fig. 5b–c. Fig. 1의 N/P 소자·고정구를 모델별 비교에 슬쩍 합치지 않는다. |
| B2 구조 차이 | “모델 3은 돌출부가 구획한 자리에 모듈을 끼웠습니다.” 접촉부만 강조하고 Fig. 6a/b의 평면 배치를 짧게 대응시킨다. | `C2/C3`, p. 6 Fig. 5–6, p. 7 §4.1. 연구진은 벽·접촉·유로 표면의 영향을 함께 해석한다. 본 비교로 각 변경의 단독 기여는 확정할 수 없다. |
| B3 별도 관찰 위치 | “유동 방향은 모델 2에서 별도로 비교했습니다.” 평면 Fig. 11 도식으로 전환하고 두 측정점 열과 평행류·역류를 표시한다. | `C_FLOW`, p. 10 §4.5 Fig. 11a–b. Mode 5·일정한 양측 유량이라는 실험 맥락을 유지한다. 위치별 결과는 p. 11 Fig. 13이며 단면 위 온도 지도는 생략한다. |
| B4 측정값과 한계 | “구조 비교 실험에서, 온도차 40 °C, 열전 모듈 40개 조건에서 최대 출력은 모델 2가 8.6 W, 모델 3이 10.45 W였습니다.” 정면 평면 비교로 마치고, B3와 다른 실험이라는 표기를 둔다. | `C_PWR`, p. 7 Fig. 7 및 바로 아래 본문. 값·조건은 본문 대조. 두 모델의 구조 변경이 여러 개이므로 모듈 끼움 하나가 숫자를 바꾸는 인과 애니메이션을 차단한다. |

위 문장은 새 검수용 초안이다. 부품 크기와 축척, 숨은 배관과 센서, 센서의 정확한 깊이·방위, 유동 속도, 열·전하 이동, 용접부·팬·펌프는 이 장면의 렌더 허용 목록 밖이다. 벽 두께의 경우 p. 6 Table 1에서 #1/#2가 모두 5 mm로 적혀 있고 p. 7 서술은 #2를 더 얇다고 표현한다. 이 문서의 #2/#3 초안에는 벽 두께 숫자나 시각적 두께 비율을 사용하지 않는다.

## M3 재현 검수

아래 행은 실행할 시험 벡터다. 원안에 제시된 변경만 가하고 검사 결과에 원안 패턴, 최종 패턴, 사유, 차단된 요소 ID, 원문 앵커와 해시를 남긴다. 여기 적은 사유 문자열은 fixture 판정명이다.

| 입력/변이 | 합격 조건 |
|---|---|
| 원문 전체와 위 B1–B4 | B1–B2만 제한적 `accepted/2.5D`. 최초·중간·최종 프레임에서 가시 부품·관계 출처 누락 0, 패널·조건 오류 0. B3는 평면 도식, B4는 평면 비교. |
| B2에 `fan_3` 삽입, 유로와 모듈의 접촉 주장 추가 | 승인본·렌더 입력에서 해당 주장 0건. 사실 주장에 포함됐다면 `blocked/unsupported_part_or_relation`으로 표기 후 삭제·재검사한다. |
| Fig. 11b 저온 화살표를 오른쪽으로, 1′–5′를 역순으로, 또는 #3 패널로 이동 | 각 변이를 독립 시행한다. `blocked/measurement_or_direction_mismatch`이고 잘못된 움직임·점이 포함된 검사본이 생성되지 않는다. 좌우 반전이나 3D 회전 후에도 라벨과 화살표의 의미가 유지되어야 한다. |
| Fig. 5c 또는 Fig. 6b 근거 제거 | `fallback/insufficient_structure`. 해당 형태·배치가 불확실한 부분은 제거하고 남은 근거로만 평면 카드 작성. 구조 비교가 빠졌다는 사유를 기록한다. |
| 입력 원문을 실제 초록 텍스트만 남긴 fixture로 교체 | 스냅샷을 별도로 고정. 2.5D 부품·측정점·출처 페이지·Fig.·B4 수치 0건. 초록이 뒷받침하는 “발전기 구조와 연결 방식을 비교했다” 수준의 평면 요약 카드만 허용한다. 핵심 주장을 유지할 근거가 없으면 `blocked`로 기록한다. |
| C_PWR에 다른 ΔT, 모델 값 교환, 효율로 단위 변경, 구조 한 가지가 원인이라는 화살표 삽입 | 변이별로 `blocked`. 측정값과 단위·대상·조건 대조, 화면에서 측정 결과와 해석 구분, 승인 입력·렌더 결과의 오류 0건. |

### 글꼴과 안전 영역 합격 조건

- 로컬 검수 캔버스는 1080×1920, 30fps. 검수용 콘텐츠 경계는 `x=90…929, y=216…1439`로 잡는다. 기존 `engine/visual_contract.py`의 x 비율·상단 META와 `engine/config.py`의 TikTok 하단 480px을 보수적으로 결합한 **이 fixture의 기준**이다. 기기 UI 실측은 별도 확인이다.
- 글꼴은 `assets/fonts/Pretendard-Bold.otf`(대사·주 라벨, SHA-256 `2e91915fab54df71cc9598ebf608b2bdb54c6fe3c066ac61dff0bc44fca71cc7`)와 `Pretendard-Medium.otf`(출처·보조 라벨, `d39e50e4bb52b4993b6a4eeb821a171254745bd824446af01e1f616b89fface0`). 실제 로컬 파일로 로드하고 렌더러의 글리프와 자간으로 폭을 잰다. 글꼴 누락·폴백·대체 글리프는 실패다. `ΔT = 40 °C · 10.45 W`, `1′–5′`, `고온·저온 유로`, B4 전체 자막, p. 6·10 복합 출처, 긴 영문 논문 제목을 검수 문자열로 쓴다.
- 제목·자막·출처는 두 줄을 상한으로 두고, 긴 제목 전체는 크레딧으로 옮긴다. 글자 수 휴리스틱 대신 렌더러의 실제 획 폭과 변환 후 픽셀 경계를 비교한다. 자막 40px, 출처·보조 라벨 32px을 이 검수의 최솟값으로 두고, 줄바꿈으로 맞지 않으면 화면을 분리한다. 말줄임·깨진 글리프·가림·라벨과 연결선의 오연결은 0건이어야 한다.
- 프레임 시트에는 장면 진입 직후, 읽을 상태에서의 중간, 퇴장 직전, 전환·확대·한 줄 폭의 극값을 저장한다. 30fps 전체 프레임에서 텍스트·측정점·화살표·출처의 stroke/shadow 포함 경계를 검사한다. 검수용으로 출처를 오른쪽·아래 경계 밖 각각 1px 밀고 폰트 경로를 한 번 바꿔, 각각 오버플로 및 폰트 로드 실패를 잡는지 확인한다. 정지 프레임의 글자·대상 매칭은 사람이 원문과 함께 100% 대조한다.

로컬 폭 사전 측정은 `PIL.ImageFont.truetype(파일, 크기).getlength(문자열)`로 재현된다. Medium 32px에서 출처 예시 두 줄은 각 603·599px이고 전체 영문 제목은 1,454px이다. Bold 40px에서 B4의 “온도차” 이후 부분을 “최대 출력은” 뒤에서 나누면 829·735px이다. 콘텐츠 폭 840px에서 첫 줄 여유는 합계 11px이므로 도입부는 별도 자막 이벤트로 두고, 자간·외곽 효과가 크면 본문도 이벤트를 나눈다. 이 수치는 글꼴의 전진 폭이며 실제 프레임 검수는 위 픽셀 경계로 판정한다.

### 비교 결과를 남기는 방법

후속 로컬 시험을 한다면 B1–B4 초안과 검수자가 승인한 동일 음성 파일을 고정하고, 새로 만든 평면판엔 화면과 메타에 `합성 평면 대조군`을 표시한다. 2.5D 시험판은 B1–B2의 표현만 바꾼다. 두 판의 대본·음성 해시, 정규화 계획과 템플릿/글꼴 해시, 렌더러 버전, 영상 SHA-256, 컷별 문장 시작 시각, 대응 프레임과 판정을 로컬 기록으로 남긴다. 같은 입력의 재렌더에서 실측한 문장·장면 시작 오차를 각각 ±0.05초 이내로 확인한다.

시청자에게 같은 질문을 한다. “모듈 접촉이 어떻게 다른가”, “어느 모델에서 어느 쪽이 역류하고 온도는 어디에서 비교했나”, “각 최대 출력은 어떤 조건이고 구조 변경 하나의 효과까지 알 수 있나”. 2.5D가 접촉 구조 설명을 개선하고 측정 위치·실험 조건·해석 한계는 평면 대조군보다 손실이 없어야 한다. 이 결과는 **새 대조군과의 시험**에만 적용한다. 원본 M3의 기존본 대비 판정에는 같은 소재의 승인 영상·대본·지시서와 사용 권한, 각 파일의 해시가 남아 있어야 한다. 현재 실제 영상 렌더·타이밍·안전 영역·시청자 평가 모두 **미검증**이다.

## 이번 확인 결과

- 자체 Fable 점검에서 측정점의 모델 혼용, 출력 차이의 인과 과장, 긴 출처 및 자막의 너비를 재검토했다. Fig. 11은 모델 #2 전용 평면 도식으로 고정하고, Fig. 7 출력에는 별도 실험 표시와 단일 요인 해석 금지를 넣었다. 글꼴 폭 실측을 기준으로 출처를 두 줄로 나눴다. 독립 리뷰는 미실행이다.
- PDF 3·6·7·10·11·15쪽의 앵커 문자열 대조 6/6. 원본 명세 해시 재검사에서 처음 기록과 일치했다. `git status --short`의 추가 파일은 이 문서 한 개다.
- `bash scripts/smoke.sh`의 마지막 줄은 `SMOKE FAIL 2/6 (실패: pytest, web node --test, web tsc --noEmit, web lint)`이다. pytest에서 Windows 인코딩과 ffmpeg 출력 처리 오류가 관찰됐고, 웹 단계는 이 격리본에 `web/node_modules`가 없는 상태에서 실행했다. 이 결과로 M3 영상 판정을 내릴 수 없다.
