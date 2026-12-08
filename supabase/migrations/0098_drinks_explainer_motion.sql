-- 0098 술째리고 제작 방식 '모션그래픽'(motion) — 2026-12-04 운영자:
--   "당연히 모션그래픽이 기본으로 나와야 하지. 세부 엔진을 고르는 게 아니라 표현방법과 결과물 업로드 장소 정도 골라야."
-- ① 설명형 편의 만드는 방식에 'motion' 을 더하고 새 편의 기본으로 둔다(사진클레이·영상 클립 기록은 그대로 열람).
--    모션은 살 것이 없다 — 구매 요청은 거절하고, 조립(렌더) 요청은 지시서가 나온 직후(directive_ready)부터 받는다.
-- ② 소재마다 올릴 곳(인스타 릴스·유튜브 쇼츠)을 미리 정해 둔다. 실제 게시는 여전히 [게시] 버튼에서 사람이 확인한 뒤에만.
--
-- 되돌리기: motion 편이 없는지 본 뒤 provider 체크를 ('omni','veo_fast','clay') 로, 세 함수를 0079·0087 본문으로 다시 실행하고
--   drink_topics.publish_targets 칸과 drinks_set_publish_targets 를 지운다.

alter table drink_explainer_episodes drop constraint if exists drink_explainer_episodes_provider_check;
alter table drink_explainer_episodes add constraint drink_explainer_episodes_provider_check
  check (provider in ('omni','veo_fast','clay','motion'));

-- ① 지시서 요청 — 0087 본문 그대로, 기본 방식만 clay → motion
create or replace function drinks_explainer_request_plan(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare pl drink_plan_revisions; e drink_explainer_episodes; v_provider text := drinks_text(p, 'provider');
begin
  perform drinks_lock_topic((select x.topic_id from drink_plan_revisions x where x.id = drinks_uuid(p, 'plan_revision_id')), null, false);
  pl := drinks_explainer_lock_plan(p);
  insert into drink_explainer_episodes (plan_revision_id, topic_id, provider)
    values (pl.id, pl.topic_id, coalesce(v_provider, 'motion'))
    on conflict (plan_revision_id) do nothing;
  select * into e from drink_explainer_episodes where plan_revision_id = pl.id for update;
  if e.state <> 'plan_draft' then perform drinks_fail('invalid_state', '지시서가 이미 있습니다(' || e.state || ')'); end if;
  if v_provider is not null and v_provider <> e.provider then
    if exists (select 1 from drink_production_jobs j where j.plan_revision_id = pl.id and j.renderer = 'explainer_plan' and j.status in ('queued','running')) then
      perform drinks_fail('job_running', '지시서를 만드는 중이라 지금은 방식을 바꿀 수 없습니다 — 끝난 뒤에 다시 누르세요');
    end if;
    update drink_explainer_episodes set provider = v_provider, last_code = null, last_message = null where plan_revision_id = pl.id;
  end if;
  return drinks_explainer_enqueue(pl, 'explainer_plan', null);
end $$;

-- ② 구매 요청 — 0079 본문 + 모션 거절
create or replace function drinks_explainer_request_buy(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare pl drink_plan_revisions; e drink_explainer_episodes; a drink_spend_approvals; v_through int := drinks_int(p, 'through_n', false); v_res jsonb;
  v_kinds text[];
begin
  pl := drinks_explainer_lock_plan(p);
  select * into e from drink_explainer_episodes where plan_revision_id = pl.id for update;
  if not found or e.directive is null then perform drinks_fail('directive_missing', '장면별 지시서를 먼저 만드세요'); end if;
  if e.provider = 'motion' then perform drinks_fail('nothing_to_buy', '모션그래픽은 살 것이 없습니다 — [영상 만들기]를 누르세요'); end if;
  if exists (select 1 from drink_explainer_attempts t join drink_explainer_slots s on s.slot_id = t.slot_id
             where s.plan_revision_id = pl.id and t.state = 'unknown_billed') then
    perform drinks_fail('unknown_billed_open', '결과를 모르는 시도가 있습니다 — billed/void 로 닫기 전에는 사지 않습니다');
  end if;
  if e.state not in ('directive_ready','approved','buying','blocked_budget') then
    perform drinks_fail('invalid_state', '지금은 구매를 요청할 수 없습니다(' || e.state || ')');
  end if;
  select * into a from drink_spend_approvals where id = drinks_uuid(p, 'spend_approval_id') for share;
  if not found then perform drinks_fail('not_found', '결재를 찾지 못했습니다'); end if;
  if a.status <> 'open' or a.expires_at <= now() then perform drinks_fail('approval_closed', '열린 결재가 아닙니다'); end if;
  if a.plan_revision_id is distinct from pl.id then perform drinks_fail('ownership', '이 제작안 전용 결재여야 합니다'); end if;
  v_kinds := case when e.provider = 'clay' then array['image'] else array['image','video'] end;
  if not (a.allowed_kinds @> v_kinds) then
    perform drinks_fail('kind_not_approved', case when e.provider = 'clay' then '사진클레이 결재는 그림을 허용해야 합니다' else '설명형 결재는 그림과 영상을 둘 다 허용해야 합니다' end);
  end if;
  if a.order_hash is not null and a.order_hash is distinct from e.order_hash then
    perform drinks_fail('order_changed', '결재 때 본 지시서와 지금 지시서가 다릅니다');
  end if;
  v_res := drinks_explainer_enqueue(pl, 'explainer_buy', a.id);
  if not (v_res ->> 'existing')::boolean then
    update drink_explainer_episodes set approval_id = a.id, buy_through_n = v_through, last_code = null, last_message = null,
      state = case when state in ('directive_ready','blocked_budget') then 'approved' else state end
      where plan_revision_id = pl.id;
  end if;
  return v_res;
end $$;

-- ③ 조립 요청(0원) — 0079 본문 + 모션은 지시서 직후부터(살 것이 없으니 구매 단계를 한 칸씩 지나 자산 완료로 올린다)
create or replace function drinks_explainer_request_assemble(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare pl drink_plan_revisions; e drink_explainer_episodes; v_need int; v_have int;
begin
  pl := drinks_explainer_lock_plan(p);
  select * into e from drink_explainer_episodes where plan_revision_id = pl.id for update;
  if not found or e.directive is null then perform drinks_fail('directive_missing', '장면별 지시서가 없습니다'); end if;
  if e.provider not in ('clay','motion') then
    v_need := jsonb_array_length(coalesce(e.directive -> 'slots', '[]'::jsonb));
    select count(*) into v_have from drink_explainer_selections x join drink_explainer_slots s on s.slot_id = x.slot_id where s.plan_revision_id = pl.id;
    if v_have < v_need then perform drinks_fail('selection_incomplete', '아직 고르지 않은 슬롯이 있습니다(' || v_have || '/' || v_need || ')'); end if;
  end if;
  if e.provider = 'motion' and e.state = 'directive_ready' then
    update drink_explainer_episodes set state = 'approved' where plan_revision_id = pl.id;
    update drink_explainer_episodes set state = 'buying' where plan_revision_id = pl.id;
    update drink_explainer_episodes set state = 'assets_complete' where plan_revision_id = pl.id;
  elsif e.state = 'blocked_assets' then
    update drink_explainer_episodes set state = 'approved' where plan_revision_id = pl.id;
    update drink_explainer_episodes set state = 'buying' where plan_revision_id = pl.id;
    update drink_explainer_episodes set state = 'assets_complete' where plan_revision_id = pl.id;
  elsif e.state not in ('assets_complete','rehearsal','auto_qa_fail','review_fail') then
    perform drinks_fail('invalid_state', '지금은 조립을 요청할 수 없습니다(' || e.state || ')');
  end if;
  update drink_explainer_episodes set last_code = null, last_message = null where plan_revision_id = pl.id;
  return drinks_explainer_enqueue(pl, 'explainer_render', null);
end $$;

-- ④ 올릴 곳 — 소재마다. 기본은 둘 다. 게시 화면이 이 값으로 계정을 미리 고른다(게시는 여전히 사람이 누른다).
alter table drink_topics add column if not exists publish_targets text[] not null default array['instagram','youtube']::text[];
alter table drink_topics drop constraint if exists drink_topics_publish_targets_check;
alter table drink_topics add constraint drink_topics_publish_targets_check
  check (cardinality(publish_targets) between 1 and 2 and publish_targets <@ array['instagram','youtube']::text[]);

create or replace function drinks_set_publish_targets(p jsonb) returns jsonb language plpgsql set search_path = public, pg_temp as $$
declare t drink_topics; v text[]; v_pres text := drinks_text(p, 'presentation');
begin
  select array_agg(distinct x order by x) into v from jsonb_array_elements_text(coalesce(p -> 'targets', '[]'::jsonb)) x;
  if v is null or not (v <@ array['instagram','youtube']::text[]) then
    perform drinks_fail('invalid_input', '올릴 곳은 인스타 릴스·유튜브 쇼츠 중에서 하나 이상 고르세요');
  end if;
  if v_pres is not null and v_pres not in ('explain','dialogue') then
    perform drinks_fail('invalid_input', '표현방법은 설명형·대화형 중 하나입니다');
  end if;
  t := drinks_lock_topic(drinks_uuid(p, 'topic_id'), null, false);
  update drink_topics set publish_targets = v, presentation = coalesce(v_pres, presentation) where id = t.id;
  perform drinks_log(t.id, 'topic', t.id, 'publish_targets_set', null, null, array_to_string(v, ','), null,
    jsonb_build_object('targets', v, 'presentation', coalesce(v_pres, t.presentation)));
  return jsonb_build_object('topic_id', t.id, 'publish_targets', to_jsonb(v), 'presentation', coalesce(v_pres, t.presentation));
end $$;

revoke all on function drinks_set_publish_targets(jsonb) from public, anon, authenticated;
grant execute on function drinks_set_publish_targets(jsonb) to service_role;
revoke all on function drinks_explainer_request_plan(jsonb), drinks_explainer_request_buy(jsonb), drinks_explainer_request_assemble(jsonb) from public, anon, authenticated;
grant execute on function drinks_explainer_request_plan(jsonb), drinks_explainer_request_buy(jsonb), drinks_explainer_request_assemble(jsonb) to service_role;
