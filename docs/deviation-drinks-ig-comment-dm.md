# deviation — 술째리고 인스타 댓글 키워드 → 자동 DM (엣지 웹훅)

- **결정:** 2026-12-14 운영자. 사케 4편 「일본주도」 릴스 고정 댓글이 "'주도' 댓글 남기면 주도표 DM" 을 약속했다.
  DM 보내는 방법 세 가지(① 운영자가 손으로 ② 세션이 모아서 ③ 댓글 즉시 자동) 중 **③ 즉시 자동**을 고름("3번으로해봐").
- **왜 범위 밖인가:** CLAUDE.md 는 무인 실행·클라우드 배포를 범위 밖으로 둔다. 이 기능은 메타가 댓글마다 부르는 상시 웹훅이라
  무인 실행이다. 그래서 이 문서로 예외를 연다. **열리는 것은 "술째리고 인스타 댓글 키워드 → 그 댓글 단 사람에게 1회 DM + 그 댓글에 'DM 보냈어요' 답글 1개" 뿐**이다
  (답글은 2026-12-14 운영자 "dm보냈다고 댓글도 남겨줘 자동으로". 그 밖의 자동 댓글·팔로워 대량 DM·다른 계정은 열지 않는다).

## 흐름
1. 메타 앱(suljjaerigo-publisher) 웹훅 → `supabase/functions/ig-comment-dm`(엣지, JWT 검사 끔 — 메타는 JWT 를 못 붙인다).
2. 함수가 `X-Hub-Signature-256` 을 `META_APP_SECRET` 으로 검사한다. 틀리면 401(가짜 요청 차단).
3. `comments` 변경만 본다. 규칙(`rules.ts`: 릴스 미디어 id → 키워드·문구)이 있는 릴스, 본인 계정이 아닌 댓글, 키워드 포함일 때만.
4. `ig_comment_dms` 에 댓글 id 를 먼저 넣고(기본키 — 중복 웹훅이 와도 **한 댓글에 한 번만**), 비공개 답장(private reply) API 로 DM.
5. DM 이 나갔으면 그 댓글에 `rule.reply` 공개 답글을 단다(우리 답글은 3번의 "본인 계정" 규칙으로 다시 안 집힌다).
   - **빠진 알림 메우기(2026-12-15 운영자 "네, 배포해줘"):** 메타가 알림을 안 보낸 댓글이 실제로 1건 나왔다(원인 미확인).
     DB 예약(pg_cron `ig-comment-dm-sweep`, 5분마다)이 같은 함수를 `x-sweep-key` 로 불러 규칙 릴스의 최근 댓글을 훑고,
     기록표에 없는 7일 안 키워드 댓글만 같은 3~5번 경로로 보낸다. 열리는 범위(댓글 1개당 DM 1회·답글 1개)는 그대로다.
6. 결과(sent/failed, 오류, 답글 id)를 같은 행에 적는다. 메타에는 늘 200 을 돌려준다(재시도 폭주 방지).

## 비밀값(Supabase 엣지 시크릿, 저장소에 안 씀)
`META_APP_SECRET` · `IG_WEBHOOK_VERIFY_TOKEN`(웹훅 등록 때 쓸 임의 문자열) · `IG_PAGE_TOKEN`(술째리고 페이지 토큰, 만료 없는 것)
· `IG_SWEEP_KEY`(5분 예약용 임의 문자열 — DB 금고 `ig_sweep_key` 와 같은 값).

## 문구
정본은 제작 폴더 `dm/*.txt`. `rules.ts` 사본과 글자 그대로 같은지 `tests/test_ig_comment_dm_rules.py` 가 본다.

## 되돌리기
`select cron.unschedule('ig-comment-dm-sweep');`(5분 훑기 멈춤 — 먼저 해야 한다) → 메타 앱 대시보드에서 Instagram `comments` 구독 해제(즉시 멈춤) → 필요하면 함수 삭제(`supabase functions delete ig-comment-dm`)
→ 표는 기록용이라 남겨도 된다(지우려면 `drop table ig_comment_dms;`).
