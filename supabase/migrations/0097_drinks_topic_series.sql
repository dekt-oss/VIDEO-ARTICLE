-- 0097 술 스튜디오 개편(2026-12-03 운영자: "내가 주제를 제시하는 게 메인, 수집은 서브").
-- 소재에 분류(술값연구소·명가 이야기·술 수업·술 해부)와 형태(설명형·대화형)를 단다. 스튜디오 첫 화면 입력창이 이 값과 함께 소재를 만든다.
-- 바뀌는 것: drink_topics.series·presentation(둘 다 비어도 된다 — 옛 소재·수집 후보는 그대로), drinks_create_topic 이 두 값을 받는다(0058 본문 + 두 칸).
-- 되돌리기: 0058 의 drinks_create_topic 을 다시 실행한다(칸은 남아도 해가 없다).
begin;

alter table drink_topics add column if not exists series text
  check (series is null or series in ('price_lab','story','class','anatomy'));
alter table drink_topics add column if not exists presentation text
  check (presentation is null or presentation in ('explain','dialogue'));

create or replace function drinks_create_topic(p jsonb) returns jsonb language plpgsql as $$
declare
  t drink_topics; cats text[]; v_key text; dups jsonb; src jsonb; v_kind text := coalesce(drinks_text(p, 'question_kind'), 'general');
  v_platforms text[] := drinks_text_array(p -> 'discovery_platforms');
  v_interest jsonb := case when jsonb_typeof(p -> 'interest') = 'object' and p -> 'interest' <> '{}'::jsonb then p -> 'interest' end;
  v_series text := drinks_text(p, 'series'); v_presentation text := drinks_text(p, 'presentation');   -- 0097
begin
  if drinks_text(p, 'title') is null or drinks_text(p, 'question') is null then
    perform drinks_fail('invalid_input', '제목과 질문을 입력하세요');
  end if;
  if jsonb_typeof(p -> 'categories') is distinct from 'array' then
    perform drinks_fail('invalid_input', '주종을 하나 이상 고르세요');
  end if;
  cats := drinks_text_array(p -> 'categories');
  if cardinality(cats) = 0 or not cats <@ array['sake','traditional','whisky'] then
    perform drinks_fail('invalid_input', '주종은 사케·전통주·위스키 중에서 고르세요');
  end if;
  if coalesce(drinks_text(p, 'lane'), '') not in ('evergreen','timely','reader_question') then
    perform drinks_fail('invalid_input', '공급 경로(상시 지식·시의성·독자 질문)를 고르세요');
  end if;
  if v_kind not in ('storage','misconception','selection','debate','pairing','howto','general') then
    perform drinks_fail('invalid_input', '질문 유형을 다시 고르세요');
  end if;
  if v_series is not null and v_series not in ('price_lab','story','class','anatomy') then
    perform drinks_fail('invalid_input', '분류는 술값연구소·명가 이야기·술 수업·술 해부 중에서 고르세요');
  end if;
  if v_presentation is not null and v_presentation not in ('explain','dialogue') then
    perform drinks_fail('invalid_input', '형태는 설명형·대화형 중에서 고르세요');
  end if;
  if exists (select 1 from unnest(v_platforms) x where not drinks_discovery_platform_ok(x)) then
    perform drinks_fail('invalid_input', '발견 채널 값이 잘못됐습니다');
  end if;
  v_key := drinks_dedupe_key(cats, drinks_text(p, 'question'), drinks_text(p, 'target_subject'), drinks_text(p, 'angle'));
  select jsonb_agg(jsonb_build_object('id', id, 'title', title, 'status', status, 'version', version) order by created_at)
    into dups from drink_topics where dedupe_key = v_key and status <> 'duplicate';
  -- 중복 의심은 자동 병합하지 않고 사람에게 묻는다(§5.4-3).
  if dups is not null and coalesce(p -> 'confirm_not_duplicate' = 'true'::jsonb, false) is false then
    perform drinks_fail('duplicate_suggested', '같은 주종·질문·대상·각도의 소재가 이미 있습니다', dups);
  end if;
  insert into drink_topics (title, question, reader_value, categories, lane, target_subject, angle, dedupe_key,
    reader_signal_count, question_kind, discovery_platforms, interest, series, presentation)
  values (drinks_text(p, 'title'), drinks_text(p, 'question'), drinks_text(p, 'reader_value'), cats,
    drinks_text(p, 'lane'), drinks_text(p, 'target_subject'), drinks_text(p, 'angle'), v_key,
    greatest(coalesce(drinks_int(p, 'reader_signal_count', false), 0), 0), v_kind,
    v_platforms, v_interest, v_series, v_presentation)
  returning * into t;
  perform drinks_log(t.id, 'topic', t.id, 'topic_created', null, t.status, null, null,
    jsonb_build_object('possible_duplicates', coalesce(dups, '[]'), 'question_kind', t.question_kind));
  if p ? 'source' and p -> 'source' <> 'null'::jsonb then
    src := drinks_add_source_internal(t.id, p -> 'source');
  end if;
  return jsonb_build_object('topic_id', t.id, 'source', src, 'possible_duplicates', coalesce(dups, '[]'));
end $$;

-- 첫 화면 [대본 만들기] 한 번에(한 트랜잭션): 소재 등록 → '사장님이 직접 넣은 주제'로 바로 분류 완료(triaged — 수집 후보처럼 점수 매기지 않는다)
-- → 나머지 참고 링크 → 근거 수집·초안(drinks_studio_prepare). 중간에 실패하면 아무것도 남지 않는다(반쯤 만든 소재 없음).
-- ★ 예전엔 화면이 create_topic·add_source·studio_prepare 를 따로 불러, 새 소재(inbox)가 studio_prepare 에서 늘 거부됐다(2026-12-03 독립 검사 ❌).
create or replace function drinks_studio_start(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare v_created jsonb; v_topic uuid; src jsonb; v_prep jsonb;
begin
  v_created := drinks_create_topic(p);
  v_topic := (v_created ->> 'topic_id')::uuid;
  -- 사장님이 고른 주제는 수집 후보처럼 점수로 거르지 않는다 — 기존 분류 함수(drinks_triage)를 만점으로 지나 '분류 완료'로(점수 칸 제약 충족).
  perform drinks_triage(jsonb_build_object('topic_id', v_topic,
    'expected_version', (select version from drink_topics where id = v_topic),
    'scores', jsonb_build_object('relevance', 4, 'utility', 4, 'curiosity', 4, 'fit_video', 4, 'fit_carousel', 4, 'timeliness', 4),
    'reason', '사장님이 직접 넣은 주제'));
  if jsonb_typeof(p -> 'sources') = 'array' then
    for src in select * from jsonb_array_elements(p -> 'sources') loop
      perform drinks_add_source_internal(v_topic, src);
    end loop;
  end if;
  v_prep := drinks_studio_prepare(jsonb_build_object('topic_id', v_topic, 'format_intent', 'explainer'));
  return jsonb_build_object('topic_id', v_topic, 'source', v_created -> 'source', 'possible_duplicates', v_created -> 'possible_duplicates')
    || jsonb_build_object('queued', coalesce((v_prep ->> 'queued')::boolean, false), 'existing', coalesce((v_prep ->> 'existing')::boolean, false),
                          'prepare', v_prep);
end $$;
revoke all on function drinks_studio_start(jsonb) from public, anon, authenticated;
grant execute on function drinks_studio_start(jsonb) to service_role;

commit;
