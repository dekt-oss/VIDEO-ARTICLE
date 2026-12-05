# 라인별 제미나이 음성 묶음 (2026-12-02)

> **2026-12-05 운영자 결정: 제미나이 전용.** Edge TTS 는 운영·시험·미리보기 어디서도 쓰지 않는다. `edge` 설정은 시작·합성 때 오류(`config.validate_tts_provider`), 음성 실패는 무음 대신 잡 실패. 되돌리는 스위치는 없다.

운영자 결정: "각 라인이 마지막으로 쓴 구글 제미나이 TTS 로. 리포트 모션은 하루 기준(하나 박사), 논문은 대화형이면 하나 박사, 단독이면 남자 목소리."
정본은 `engine/config.py` 의 `GEMINI_TTS_PRESETS`, 호출은 `engine/providers/gemini_tts.synthesize(preset=…)` 한 곳이다.

| 묶음 | 쓰는 곳 | 모델 · 목소리 · 속도 | 기본 상태 |
|---|---|---|---|
| `drinks` | 술째리고 전부(릴스·클레이·설명형·째리 수업·해부) | 2.5-flash-preview-tts · Alnilam · 1.40, 같은 말투 지시 + 피치 검사 | **켜짐**(11-28 운영자 지정) |
| `haru_host` / `haru_guest` | 하루지식하나 대화형 쇼츠(`assets/templates/haru-shorts`) | 3.8-flash-tts · Laomedeia / Puck · 1.25, 말투 지시 없음 | 켜짐(틀 기본) |
| `report_solo` | 리포트 모션(`engine/motion`) | 3.8-flash-tts · Laomedeia · 1.25, 높이 ±5% | **켜짐**(12-03 듣기 확인 통과) |
| `paper_solo` | 논문 단독 내레이션(논문 2.5D) | 3.8-flash-tts · Puck(남) · 1.25, 높이 151.5Hz ±5% | **켜짐**(12-03 통과, 시범 대사 4장면 칸 안) |

- 인증·결제 오류(401·402·403)는 `GeminiTTSAuthError` — 째리·리포트·논문 모두 재시도하지 않는다(논문 2.5D 는 재시도 불가 실패).
- 비용은 응답 토큰 × 단가로 잰다: 술째리고·째리는 drinks 비용 기록, 논문 2.5D 는 결과 `qa.cost_usd`.
- 째리 지시서의 음성 규격(`voice`)은 지금 규격과 옛 Edge 규격 둘 다 통과한다(제미나이 전환 전에 만든 지시서). 옛 값은 읽기만 하고 합성은 항상 제미나이다.
- 하이퍼프레임 아래층: 리포트 모션도 `npx` 에 비밀값 차단 환경(`hf_render._env`)을 넘기고, GSAP 은 CDN 대신 저장소 사본(3.15.0, sha 92bb9a…)을 쓴다.
- 째리 수업·해부 **정답 샘플 도구**(`assets/templates/jjeri-*/tools`)도 제미나이 래퍼로 바꿨다(2026-12-05).
