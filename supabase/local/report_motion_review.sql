-- Disposable local database only. No references to application tables, no live migration.
begin;
create schema motion_review_local;
revoke all on schema motion_review_local from public, anon, authenticated;
grant usage on schema motion_review_local to service_role;

create domain motion_review_local.sha256_hex as text
  check (value ~ '^[0-9a-f]{64}$');

create function motion_review_local.digest_parts(variadic parts text[]) returns text
language plpgsql immutable set search_path = pg_catalog as $$
begin
  if parts is null or array_position(parts, null) is not null then
    raise exception 'motion_review:digest_missing' using errcode = '22004';
  end if;
  return (select encode(sha256(convert_to(coalesce(string_agg(
    octet_length(convert_to(part, 'UTF8'))::text || ':' || part, '' order by idx), ''), 'UTF8')), 'hex')
  from unnest(parts) with ordinality as p(part, idx));
end
$$;

create table motion_review_local.synthetic_actors (
  id text primary key check (id ~ '^synthetic:[a-z0-9_-]+$')
);
create table motion_review_local.source_versions (
  id uuid primary key default gen_random_uuid(),
  report_id text not null check (report_id ~ '^synthetic:[a-z0-9_-]+$'),
  artifact_sha motion_review_local.sha256_hex not null,
  anchors jsonb not null,
  anchors_sha motion_review_local.sha256_hex not null,
  unique (report_id, id)
);
create table motion_review_local.current_inputs (
  report_id text not null,
  directive_id uuid not null,
  source_id uuid not null,
  fact_sheet jsonb not null check (jsonb_typeof(fact_sheet) = 'object'),
  reasoning jsonb not null check (jsonb_typeof(reasoning) = 'object'),
  directive_sha motion_review_local.sha256_hex not null,
  source_rev bigint not null default 1,
  fact_rev bigint not null default 1,
  reasoning_rev bigint not null default 1,
  directive_rev bigint not null default 1,
  latest_snapshot_id uuid,
  primary key (report_id, directive_id),
  foreign key (report_id, source_id) references motion_review_local.source_versions(report_id, id)
);
create table motion_review_local.snapshots (
  id uuid primary key,
  report_id text not null,
  directive_id uuid not null,
  version bigint not null,
  source_id uuid not null,
  source_rev bigint not null,
  fact_rev bigint not null,
  reasoning_rev bigint not null,
  directive_rev bigint not null,
  directive_sha motion_review_local.sha256_hex not null,
  visual_facts jsonb not null,
  digest motion_review_local.sha256_hex not null,
  unique (report_id, directive_id, version),
  unique (report_id, directive_id, id),
  foreign key (report_id, directive_id) references motion_review_local.current_inputs,
  foreign key (report_id, source_id) references motion_review_local.source_versions(report_id, id)
);
alter table motion_review_local.current_inputs
  add foreign key (report_id, directive_id, latest_snapshot_id)
  references motion_review_local.snapshots(report_id, directive_id, id);
create table motion_review_local.approvals (
  snapshot_id uuid primary key references motion_review_local.snapshots,
  actor text not null references motion_review_local.synthetic_actors,
  approved_at timestamptz not null default clock_timestamp()
);
create table motion_review_local.revocations (
  snapshot_id uuid primary key references motion_review_local.snapshots,
  actor text not null references motion_review_local.synthetic_actors,
  revoked_at timestamptz not null default clock_timestamp(),
  reason text not null check (btrim(reason) <> '')
);
create table motion_review_local.render_jobs (
  id uuid primary key default gen_random_uuid(),
  snapshot_id uuid not null unique references motion_review_local.approvals,
  render_digest motion_review_local.sha256_hex not null,
  lang text not null default 'ko' check (lang = 'ko')
);
create table motion_review_local.approval_requests (
  request_id uuid primary key,
  job_id uuid not null references motion_review_local.render_jobs,
  actor text not null references motion_review_local.synthetic_actors,
  requested_at timestamptz not null default clock_timestamp()
);

create function motion_review_local.immutable() returns trigger
language plpgsql set search_path = pg_catalog as $$
begin
  raise exception 'motion_review:immutable' using errcode = '55000';
end $$;
create trigger immutable_source before update or delete on motion_review_local.source_versions
  for each row execute function motion_review_local.immutable();
create trigger immutable_snapshot before update or delete on motion_review_local.snapshots
  for each row execute function motion_review_local.immutable();
create trigger immutable_approval before update or delete on motion_review_local.approvals
  for each row execute function motion_review_local.immutable();
create trigger immutable_revocation before update or delete on motion_review_local.revocations
  for each row execute function motion_review_local.immutable();
create trigger immutable_job before update or delete on motion_review_local.render_jobs
  for each row execute function motion_review_local.immutable();
create trigger immutable_request before update or delete on motion_review_local.approval_requests
  for each row execute function motion_review_local.immutable();

create function motion_review_local.bump_revision() returns trigger
language plpgsql set search_path = pg_catalog as $$
begin
  new.source_rev := old.source_rev + (new.source_id is distinct from old.source_id)::int;
  new.fact_rev := old.fact_rev + (new.fact_sheet is distinct from old.fact_sheet)::int;
  new.reasoning_rev := old.reasoning_rev + (new.reasoning is distinct from old.reasoning)::int;
  new.directive_rev := old.directive_rev + (new.directive_sha is distinct from old.directive_sha)::int;
  return new;
end $$;
create trigger evidence_revision before update on motion_review_local.current_inputs
  for each row execute function motion_review_local.bump_revision();

-- The harness only admits synthetic UTF-8 source artifacts. This does not parse or ingest PDFs.
create function motion_review_local.register_source(
  p_report text, p_content bytea, p_sha motion_review_local.sha256_hex, p_anchors jsonb
) returns uuid
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
declare source uuid;
begin
  if p_content is null or p_sha is distinct from encode(sha256(p_content), 'hex')
     or jsonb_typeof(p_anchors) is distinct from 'object' or p_anchors = '{}'::jsonb then
    raise exception 'motion_review:source_invalid' using errcode = '22023';
  end if;
  if exists (
    select 1 from jsonb_each(p_anchors) a(key, value)
    where btrim(a.key) = '' or jsonb_typeof(a.value) <> 'object'
       or jsonb_typeof(a.value->'page') is distinct from 'number'
       or not coalesce((a.value->>'page') ~ '^[1-9][0-9]*$', false)
       or jsonb_typeof(a.value->'locator') is distinct from 'string'
       or coalesce(btrim(a.value->>'locator'), '') = ''
       or jsonb_typeof(a.value->'quote') is distinct from 'string'
       or coalesce(btrim(a.value->>'quote'), '') = ''
       or position(a.value->>'quote' in convert_from(p_content, 'UTF8')) = 0
  ) then
    raise exception 'motion_review:anchor_invalid' using errcode = '22023';
  end if;
  insert into source_versions(report_id, artifact_sha, anchors, anchors_sha)
  values (p_report, p_sha, p_anchors, digest_parts('motion-local-anchor-v1', p_anchors::text)) returning id into source;
  return source;
end $$;

create function motion_review_local.set_inputs(
  p_report text, p_directive_id uuid, p_source uuid, p_facts jsonb, p_reasoning jsonb,
  p_directive motion_review_local.sha256_hex
) returns void
language sql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
  insert into current_inputs(report_id, directive_id, source_id, fact_sheet, reasoning, directive_sha)
  values (p_report, p_directive_id, p_source, p_facts, p_reasoning, p_directive)
  on conflict (report_id, directive_id) do update set source_id = excluded.source_id, fact_sheet = excluded.fact_sheet,
    reasoning = excluded.reasoning, directive_sha = excluded.directive_sha
$$;

create function motion_review_local.preview(p_report text, p_directive_id uuid, p_visual jsonb) returns jsonb
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
declare
  cur current_inputs%rowtype;
  src source_versions%rowtype;
  preview_id uuid := gen_random_uuid();
  v bigint;
  fingerprint text;
begin
  select * into cur from current_inputs where report_id = p_report and directive_id = p_directive_id for update;
  if not found then raise exception 'motion_review:stale' using errcode = '55000'; end if;
  select * into src from source_versions where id = cur.source_id;
  if jsonb_typeof(p_visual) is distinct from 'array' or p_visual = '[]'::jsonb then
    raise exception 'motion_review:visual_invalid' using errcode = '22023';
  end if;
  if exists (
    select 1 from jsonb_array_elements(p_visual) f
    where jsonb_typeof(f->'fact_id') is distinct from 'string'
       or coalesce(btrim(f->>'fact_id'), '') = ''
       or jsonb_typeof(f->'anchor_id') is distinct from 'string'
       or jsonb_typeof(f->'quote') is distinct from 'string'
       or not coalesce((f->>'pattern') in ('object_hook','state_compare','ordinal_compare'), false)
       or not coalesce(src.anchors ? (f->>'anchor_id'), false)
       or (src.anchors->(f->>'anchor_id')->>'quote') is distinct from (f->>'quote')
  ) or (select count(distinct f->>'fact_id') from jsonb_array_elements(p_visual) f) <> jsonb_array_length(p_visual) then
    raise exception 'motion_review:visual_invalid' using errcode = '22023';
  end if;
  select coalesce(max(version), 0) + 1 into v
    from snapshots where report_id = p_report and directive_id = p_directive_id;
  fingerprint := digest_parts('motion-local-snapshot-v2', preview_id::text, v::text, p_report, p_directive_id::text,
    src.id::text, src.artifact_sha, src.anchors_sha, cur.source_rev::text, cur.fact_rev::text,
    cur.reasoning_rev::text, cur.directive_rev::text, cur.directive_sha,
    digest_parts('facts', cur.fact_sheet::text), digest_parts('reasoning', cur.reasoning::text),
    digest_parts('visual', p_visual::text));
  insert into snapshots values (preview_id, p_report, p_directive_id, v, cur.source_id, cur.source_rev, cur.fact_rev,
    cur.reasoning_rev, cur.directive_rev, cur.directive_sha, p_visual, fingerprint);
  update current_inputs set latest_snapshot_id = preview_id
    where report_id = p_report and directive_id = p_directive_id;
  return jsonb_build_object('id',preview_id,'version',v::text,'digest',fingerprint);
end $$;

-- Read identity from the immutable snapshot, then lock the current (report, directive) row.
-- Only the latest pin can authorize this scope's one Korean job. Old jobs are audit history.
create function motion_review_local.assert_current(
  p_snapshot uuid, p_version bigint, p_digest motion_review_local.sha256_hex
) returns motion_review_local.snapshots
language plpgsql set search_path = pg_catalog, motion_review_local, pg_temp as $$
declare snap snapshots%rowtype; cur current_inputs%rowtype;
begin
  if p_digest is null then raise exception 'motion_review:digest_missing' using errcode = '22004'; end if;
  select * into snap from snapshots where id = p_snapshot;
  if not found or snap.version is distinct from p_version or snap.digest is distinct from p_digest then
    raise exception 'motion_review:stale' using errcode = '55000';
  end if;
  select * into cur from current_inputs where report_id = snap.report_id and directive_id = snap.directive_id for update;
  if not found or cur.latest_snapshot_id is distinct from snap.id
     or (cur.source_id, cur.source_rev, cur.fact_rev, cur.reasoning_rev, cur.directive_rev, cur.directive_sha)
     is distinct from (snap.source_id, snap.source_rev, snap.fact_rev, snap.reasoning_rev, snap.directive_rev, snap.directive_sha)
     or exists (select 1 from revocations where snapshot_id = snap.id) then
    raise exception 'motion_review:stale' using errcode = '55000';
  end if;
  return snap;
end $$;

create function motion_review_local.approve_and_enqueue(
  p_snapshot uuid, p_version bigint, p_digest motion_review_local.sha256_hex, p_actor text, p_request uuid
) returns uuid
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
declare snap snapshots%rowtype; job uuid; same_request uuid; original_actor text;
begin
  if not exists (select 1 from synthetic_actors where id = p_actor) then
    raise exception 'motion_review:actor_denied' using errcode = '42501';
  end if;
  snap := assert_current(p_snapshot, p_version, p_digest);
  insert into approvals(snapshot_id, actor) values (snap.id, p_actor) on conflict (snapshot_id) do nothing;
  insert into render_jobs(snapshot_id, render_digest)
    values (snap.id, digest_parts('motion-local-render-v2', snap.id::text, snap.version::text, snap.digest, snap.directive_sha))
    on conflict (snapshot_id) do nothing returning id into job;
  if job is null then select id into job from render_jobs where snapshot_id = snap.id; end if;
  insert into approval_requests(request_id, job_id, actor) values (p_request, job, p_actor)
    on conflict (request_id) do nothing returning job_id into same_request;
  if same_request is null then
    select job_id, actor into same_request, original_actor from approval_requests where request_id = p_request;
    if (same_request, original_actor) is distinct from (job, p_actor) then
      raise exception 'motion_review:request_conflict' using errcode = '55000';
    end if;
  end if;
  return job;
end $$;

create function motion_review_local.revoke(p_snapshot uuid, p_actor text, p_reason text) returns void
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
declare cur current_inputs%rowtype;
begin
  if not exists (select 1 from synthetic_actors where id = p_actor) then
    raise exception 'motion_review:actor_denied' using errcode = '42501';
  end if;
  select c.* into cur from current_inputs c join snapshots s using (report_id, directive_id)
    where s.id = p_snapshot for update of c;
  if not found then raise exception 'motion_review:stale' using errcode = '55000'; end if;
  insert into revocations(snapshot_id, actor, reason) values (p_snapshot, p_actor, p_reason)
    on conflict (snapshot_id) do nothing;
  if found and cur.latest_snapshot_id = p_snapshot then
    -- Publish a new row version so a transaction with an older MVCC snapshot fails
    -- its lock acquisition instead of missing the newly committed revocation.
    update current_inputs set latest_snapshot_id = p_snapshot
      where report_id = cur.report_id and directive_id = cur.directive_id;
  end if;
end $$;

create function motion_review_local.check_job(
  p_job uuid, p_snapshot uuid, p_version bigint, p_digest motion_review_local.sha256_hex,
  p_render motion_review_local.sha256_hex
) returns boolean
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
begin
  if p_render is null then raise exception 'motion_review:digest_missing' using errcode = '22004'; end if;
  perform assert_current(p_snapshot, p_version, p_digest);
  if not exists (select 1 from render_jobs where id = p_job and snapshot_id = p_snapshot and render_digest = p_render) then
    raise exception 'motion_review:job_mismatch' using errcode = '55000';
  end if;
  return true;
end $$;

-- The local retry contract returns the pinned job identity. It does not arm a queue.
create function motion_review_local.retry_job(
  p_job uuid, p_snapshot uuid, p_version bigint, p_digest motion_review_local.sha256_hex,
  p_render motion_review_local.sha256_hex
) returns uuid
language plpgsql security definer set search_path = pg_catalog, motion_review_local, pg_temp as $$
begin
  perform check_job(p_job, p_snapshot, p_version, p_digest, p_render);
  return p_job;
end $$;

revoke all on all tables in schema motion_review_local from public, anon, authenticated, service_role;
revoke all on all functions in schema motion_review_local from public, anon, authenticated, service_role;
grant execute on function
  motion_review_local.register_source(text, bytea, motion_review_local.sha256_hex, jsonb),
  motion_review_local.set_inputs(text, uuid, uuid, jsonb, jsonb, motion_review_local.sha256_hex),
  motion_review_local.preview(text, uuid, jsonb),
  motion_review_local.approve_and_enqueue(uuid, bigint, motion_review_local.sha256_hex, text, uuid),
  motion_review_local.revoke(uuid, text, text),
  motion_review_local.check_job(uuid, uuid, bigint, motion_review_local.sha256_hex, motion_review_local.sha256_hex),
  motion_review_local.retry_job(uuid, uuid, bigint, motion_review_local.sha256_hex, motion_review_local.sha256_hex)
  to service_role;
commit;
