-- 0096 째리 지시서 — 사장님 수정 지시로 다시 만들기(2026-12-03 제작 개편 P1a). 0094 의 두 함수를 같은 본문 + 수정 지시만 더해 바꾼다.
-- 흐름: 지시서(대본)를 먼저 보고 → "이렇게 고쳐" 지시 → 같은 승인 근거로 다시 생성(완료된 판의 regenerate_of + instruction).
-- 되돌리기: 0094 의 drinks_request_jjeri_episode·drinks_jjeri_generation_context 를 다시 실행한다(instruction 칸은 무시된다).
begin;

create or replace function drinks_request_jjeri_episode(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare
  t drink_topics; r drink_topic_reviews; d drink_deliverables; q drink_develop_requests; pr drink_plan_revisions;
  v_budget uuid := drinks_uuid(p, 'budget_id'); b jsonb; v_input jsonb;
  v_lesson text := drinks_text(p, 'lesson');
  v_format text := coalesce(drinks_text(p, 'format'), 'jjeri_class'); v_cap numeric := drinks_num(p, 'max_usd');
  v_retry uuid := drinks_uuid(p, 'retry_of', false);
  v_regenerate uuid := drinks_uuid(p, 'regenerate_of', false);
  v_instruction text := nullif(btrim(coalesce(drinks_text(p, 'instruction'), '')), '');
begin
  if v_retry is not null and (v_regenerate is not null or v_instruction is not null) then
    perform drinks_fail('invalid_input', '실패 재시도와 새 지시서 생성은 함께 요청할 수 없습니다');
  end if;
  -- 0096 실패한 수정 지시 생성을 재시도하면 그 요청의 지시·이전 판을 그대로 이어받는다(지시가 조용히 사라지지 않게).
  if v_retry is not null then
    select (rq.jjeri_input ->> 'regenerate_of')::uuid, rq.jjeri_input ->> 'instruction' into v_regenerate, v_instruction
      from drink_develop_requests rq where rq.id = v_retry and rq.kind = 'jjeri' and rq.topic_id = drinks_uuid(p, 'topic_id');
  end if;
  -- 0096 사장님 수정 지시: 완료된 판을 다시 만들 때만, 500자까지.
  if v_instruction is not null and (v_regenerate is null or char_length(v_instruction) > 500) then
    perform drinks_fail('invalid_input', '수정 지시는 완료된 지시서를 다시 만들 때 500자까지 쓸 수 있습니다');
  end if;
  if p -> 'spend_confirmed' is distinct from 'true'::jsonb or v_cap is null or v_cap <= 0
      or v_cap > (drinks_develop_limits() ->> 'max_usd_per_request')::numeric or scale(v_cap) > 4 then
    perform drinks_fail('jjeri_budget_confirmation', '최대 2회 호출과 요청 금액 상한을 확인해 주세요');
  end if;
  if v_format not in ('jjeri_class','jjeri_anatomy') then
    perform drinks_fail('invalid_input', '지원하는 째리 지시서 형식을 선택하세요');
  end if;
  if (v_format = 'jjeri_class' and (v_lesson is null or v_lesson !~ '^[1-9][0-9]{0,2}교시$'))
      or (v_format = 'jjeri_anatomy' and v_lesson is not null) then
    perform drinks_fail('invalid_input', '교시를 1교시에서 999교시 사이로 입력하세요');
  end if;
  perform drinks_reap_develop();
  t := drinks_lock_topic(drinks_uuid(p, 'topic_id'), null, false);
  r := drinks_jjeri_current_review(t, drinks_uuid(p, 'review_id'), drinks_text(p, 'review_hash'));
  if cardinality(drinks_text_array(r.brief -> 'required_claims' -> 'video')) = 0 then
    perform drinks_fail('required_claims_missing', '승인된 기획에 영상 필수 주장을 넣어 주세요');
  end if;
  if t.status <> 'selected' or not 'video' = any(t.selected_formats) or t.selected_review_id is distinct from r.id then
    perform drinks_fail('format_not_selected', '현재 승인 근거로 영상을 편성한 뒤 지시서를 요청하세요');
  end if;
  select * into d from drink_deliverables where topic_id = t.id and format = 'video' and locale = 'ko';
  select * into pr from drink_plan_revisions where id = d.current_revision_id;
  v_input := jsonb_build_object('review_hash', r.approved_hash, 'content_hash', drinks_evidence_content_hash(r.evidence_pack, r.brief),
    'topic', t.title, 'lesson', v_lesson, 'max_usd', v_cap, 'deliverable_id', d.id, 'deliverable_version', d.version,
    'current_revision_id', d.current_revision_id, 'current_plan_version', pr.version, 'current_plan_hash', pr.input_hash,
    'retry_of', v_retry) || case when v_format = 'jjeri_anatomy'
      then jsonb_build_object('format', v_format) else '{}'::jsonb end || case when v_regenerate is not null
      then jsonb_build_object('regenerate_of', v_regenerate) else '{}'::jsonb end || case when v_instruction is not null
      then jsonb_build_object('instruction', v_instruction) else '{}'::jsonb end;
  select * into q from drink_develop_requests where topic_id = t.id and kind = 'jjeri' and status in ('queued','running');
  if found then
    if q.jjeri_input = v_input and q.budget_id = v_budget then
      return drinks_develop_request_json(q) || jsonb_build_object('existing', true);
    end if;
    perform drinks_fail('develop_in_progress', '다른 째리 생성 요청이 진행 중입니다');
  end if;
  -- Approval advances the video revision. A retried submission after approval must still reuse the approved request.
  select rq.* into q from drink_develop_requests rq
    join drink_jjeri_approvals a on a.request_id = rq.id
    where rq.topic_id = t.id and rq.review_id = r.id and rq.budget_id = v_budget
      and coalesce(rq.jjeri_input ->> 'format','jjeri_class') = v_format
      and (rq.jjeri_input ->> 'lesson') is not distinct from v_lesson and (rq.jjeri_input ->> 'max_usd')::numeric = v_cap
      and (rq.jjeri_input ->> 'retry_of')::uuid is not distinct from v_retry
      and (rq.jjeri_input ->> 'regenerate_of')::uuid is not distinct from v_regenerate
      and (rq.jjeri_input ->> 'instruction') is not distinct from v_instruction
    order by rq.created_at desc limit 1;
  if found then return drinks_develop_request_json(q) || jsonb_build_object('existing', true); end if;
  if v_retry is not null then
    perform 1 from drink_develop_requests where id = v_retry and topic_id = t.id and kind = 'jjeri'
      and review_id = r.id and status in ('failed','blocked','canceled')
      and jjeri_input ->> 'review_hash' = r.approved_hash and coalesce(jjeri_input ->> 'format','jjeri_class') = v_format
      and (jjeri_input ->> 'lesson') is not distinct from v_lesson;
    if not found then perform drinks_fail('invalid_state', '같은 승인 근거·형식·교시의 실패 작업만 재시도할 수 있습니다'); end if;
  end if;
  if v_regenerate is not null then
    perform 1 from drink_develop_requests where id = v_regenerate and topic_id = t.id and kind = 'jjeri'
      and review_id = r.id and status = 'succeeded'
      and jjeri_input ->> 'review_hash' = r.approved_hash and coalesce(jjeri_input ->> 'format','jjeri_class') = v_format
      and (jjeri_input ->> 'lesson') is not distinct from v_lesson;
    if not found then perform drinks_fail('invalid_state', '같은 승인 근거·형식·교시의 완료 작업만 새로 생성할 수 있습니다'); end if;
  end if;
  -- Completed double clicks reuse the same request, including failed attempts. A retry is an explicit, new authorization.
  select * into q from drink_develop_requests where topic_id = t.id and kind = 'jjeri'
    and review_id = r.id and budget_id = v_budget and jjeri_input = v_input order by created_at desc limit 1;
  if found then return drinks_develop_request_json(q) || jsonb_build_object('existing', true); end if;
  b := drinks_develop_budget_json(v_budget);
  if b is null or b ->> 'status' is distinct from 'open' or (b ->> 'expired')::boolean
      or (b ->> 'remaining_usd')::numeric < v_cap then
    perform drinks_fail('budget_exceeded', '요청 상한을 감당할 수 있는 유효한 개발 결재를 선택하세요');
  end if;
  insert into drink_develop_requests (topic_id, kind, review_id, budget_id, jjeri_input)
    values (t.id, 'jjeri', r.id, v_budget, v_input) returning * into q;
  perform drinks_log(t.id, 'topic', t.id, 'jjeri_episode_requested', null, 'queued', q.id::text, null,
    jsonb_build_object('review_id', r.id, 'review_hash', r.approved_hash, 'max_usd', v_cap, 'lesson', v_lesson));
  return drinks_develop_request_json(q) || jsonb_build_object('existing', false);
end $$;

create or replace function drinks_jjeri_generation_context(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare q drink_develop_requests; t drink_topics; r drink_topic_reviews;
begin
  q := drinks_develop_lock(p);
  if q.kind <> 'jjeri' then perform drinks_fail('invalid_state', '째리 생성 요청이 아닙니다'); end if;
  if q.cancel_requested then perform drinks_fail('canceled', '운영자가 취소했습니다'); end if;
  select * into t from drink_topics where id = q.topic_id;
  r := drinks_jjeri_current_review(t, q.review_id, q.jjeri_input ->> 'review_hash');
  if q.jjeri_input ->> 'content_hash' is distinct from drinks_evidence_content_hash(r.evidence_pack, r.brief) then
    perform drinks_fail('jjeri_review_changed', '승인 근거의 내용이 바뀌었습니다');
  end if;
  return jsonb_build_object('topic', q.jjeri_input -> 'topic', 'lesson', q.jjeri_input -> 'lesson',
    -- 0096 수정 지시 + 이전 판(다시 만들기 대상 요청의 결과 지시서)
    'instruction', q.jjeri_input -> 'instruction',
    'previous_episode', (select pr.result -> 'plan' -> coalesce(q.jjeri_input ->> 'format','jjeri_class')
      from drink_develop_requests pr where pr.id = (q.jjeri_input ->> 'regenerate_of')::uuid
        and pr.topic_id = q.topic_id and pr.kind = 'jjeri'),
    'format', coalesce(q.jjeri_input ->> 'format','jjeri_class'),
    'required_claim_ids', r.brief -> 'required_claims' -> 'video',
    'evidence', jsonb_build_object('approved', true, 'selected_claim_ids', r.brief -> 'selected_claim_ids',
      'claims', r.evidence_pack -> 'claims',
      'sources', coalesce((select jsonb_agg(jsonb_build_object('snapshot_id', s.id, 'title', s.title,
        'publisher', s.publisher, 'url', s.canonical_url) order by s.id)
        from drink_source_snapshots s where s.id in (
          select (ref ->> 'snapshot_id')::uuid from jsonb_array_elements(r.evidence_pack -> 'claims') c,
            jsonb_array_elements(c -> 'source_refs') ref
          where c ->> 'claim_id' = any(drinks_text_array(r.brief -> 'selected_claim_ids')))), '[]'::jsonb)));
end $$;

commit;
