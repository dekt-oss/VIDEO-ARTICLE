-- 논문 2.5D 전용 큐·RPC. 이 계약을 시험 DB 및 운영 마이그레이션 양쪽의 정본으로 사용한다.
-- 기존 directives / directive_requests / render_jobs / renders Storage / upload_requests 와 테이블도 소비자도 겹치지 않는다.
-- 기본 OFF: pm_settings.enabled = false, pm_registry.enabled = false 로 태어나고 둘 다 켜야 요청이 받아진다.
-- 모든 함수는 service_role 만 실행한다. 입력은 paper_id 하나뿐이고(force·버전·언어 키는 거절), 근거·자산 핀은 서버가 발급한다.
create table if not exists pm_settings (key text primary key, value jsonb not null);
insert into pm_settings(key, value) values ('enabled', 'false'::jsonb) on conflict (key) do nothing;

create table if not exists pm_registry (
  doi          text primary key,
  revision     int  not null default 1,
  enabled      boolean not null default false,
  snapshot_sha text not null,     -- 검수된 구조·근거 스냅샷(fixture) 해시(줄바꿈 접은 값)
  template_sha text not null,
  voice_sha    text not null,     -- 승인된 모션 대사(장면별 voice)를 이은 문자열의 sha256
  fonts        jsonb not null,
  gsap_sha     text not null,
  source_id    text not null,     -- 논문 PDF 스냅샷 id(sha256:…)
  hf_version   text not null,
  note         text
);

create table if not exists paper_motion_jobs (
  id            uuid primary key default gen_random_uuid(),
  paper_id      uuid not null references papers(id) on delete cascade,
  doi           text not null,
  lang          text not null default 'ko' check (lang = 'ko'),
  status        text not null default 'queued'
                check (status in ('queued','processing','done','failed','canceled','revoked','expired')),
  request_key   text not null,
  draft_hash    text not null,    -- 요청 시점 승인 대본(published.final_script) sha256
  registry_rev  int  not null,
  pins          jsonb not null,   -- 서버가 registry 에서 복사한 근거·입력·자산 핀
  attempts      int  not null default 0,
  max_attempts  int  not null default 2,
  claimed_by    text,
  attempt_token uuid,             -- claim 마다 새로 발급(세대 토큰): heartbeat·fail·complete 가 이 값을 내야 한다
  lease_until   timestamptz,
  version       int  not null default 1,
  output_name   text,             -- 비공개 결과 파일 키(공개 Storage 주소가 아니다)
  output_sha256 text,
  output_bytes  bigint,
  tts_record    jsonb,
  qa            jsonb,
  error         text,
  expires_at    timestamptz,
  canceled_at   timestamptz,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);
create unique index if not exists paper_motion_active_key
  on paper_motion_jobs (request_key) where status in ('queued','processing','done');

create or replace function pm_hash(t text) returns text language sql immutable
as $$ select encode(sha256(convert_to(coalesce(t,''), 'UTF8')), 'hex') $$;

create or replace function pm_fail_code(code text, msg text) returns void language plpgsql
as $$ begin raise exception 'pm:%:%', code, msg; end $$;

-- 전용 승인 스냅샷. published.final_script 는 승인 원천이 아니다(여러 경로가 덮어쓴다 — "[영상] <주소>" 포함).
create table if not exists pm_approvals (
  paper_id     uuid primary key references papers(id) on delete cascade,
  doi          text not null,
  script_hash  text not null,
  draft_hash   text not null,
  pins_hash    text not null,     -- pm_current_pins(doi)::text 의 sha256 — 레지스트리 핀 전체(같은 revision 안의 변경 포함)
  registry_rev int  not null,
  approved_at  timestamptz not null default now()
);

-- Explicitly enrolled pilots have their own reviewed script, without legacy publish records.
create table if not exists pm_pilot_scripts (
  paper_id uuid primary key references papers(id) on delete cascade,
  script text not null,
  check (char_length(trim(script)) > 0)
);

create or replace function pm_approval_input(pid uuid)
returns table(paper_id uuid, final_script text, script_md text)
language sql stable set search_path = public
as $$
  select x.paper_id, x.script, x.script from pm_pilot_scripts x where x.paper_id = pid
  union all
  select p.paper_id, p.final_script, d.script_md
    from published p join drafts d on d.paper_id = p.paper_id
   where p.paper_id = pid
     and not exists (select 1 from pm_pilot_scripts x where x.paper_id = pid)
$$;

-- 한국어 승인 대본인가: 비어 있지 않고, "[영상]" 이관 표식이 아니고, 한글이 있다(느슨한 언어 확인).
create or replace function pm_script_ok(t text) returns boolean language sql immutable
as $$ select coalesce(trim(t), '') <> '' and trim(t) !~ '^\[영상\]'
          and length(regexp_replace(t, '[^가-힣]', '', 'g')) >= 5 $$;

-- 레지스트리의 현재 핀(잡이 요청 때 복사한 것과 같은 모양). 같은 revision 안의 변경도 잡아낸다.
create or replace function pm_current_pins(d text) returns jsonb language sql stable
as $$ select jsonb_build_object('snapshot_sha', snapshot_sha, 'template_sha', template_sha, 'voice_sha', voice_sha,
                                'fonts', fonts, 'gsap_sha', gsap_sha, 'source_id', source_id, 'hf_version', hf_version)
        from pm_registry where doi = d $$;

-- 자격 확인: 요청·상태 화면이 같이 쓴다. 정확한 DOI + 레지스트리 + 승인된 대본이 모두 있어야 true.
create or replace function pm_eligibility(p jsonb) returns jsonb language plpgsql stable
as $$
declare pid uuid; pp record; rg record; input record; ap record; pins text;
begin
  begin pid := (p->>'paper_id')::uuid; exception when others then
    return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'bad_paper_id'); end;
  if coalesce((select value from pm_settings where key = 'enabled'), 'false'::jsonb) <> 'true'::jsonb then
    return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'disabled');
  end if;
  select * into pp from papers where id = pid;
  if not found then return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'paper_missing'); end if;
  select * into rg from pm_registry where doi = lower(trim(coalesce(pp.doi, '')));
  if not found then return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'doi_not_allowed'); end if;
  if not rg.enabled then return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'registry_disabled'); end if;
  -- 여기까지 통과하면 화면에 패널을 보여 준다(승인 전이면 승인 버튼을 보여 준다).
  select * into input from pm_approval_input(pid);
  if exists (select 1 from pm_pilot_scripts x where x.paper_id = pid)
     and pm_hash(input.final_script) <> rg.voice_sha then
    return jsonb_build_object('eligible', false, 'visible', false, 'reason', 'pilot_voice_changed');
  end if;
  if input.paper_id is null or not pm_script_ok(input.final_script) or coalesce(trim(input.script_md), '') = '' then
    return jsonb_build_object('eligible', false, 'visible', true, 'reason', 'not_approved');
  end if;
  select * into ap from pm_approvals where paper_id = pid;
  if not found then return jsonb_build_object('eligible', false, 'visible', true, 'reason', 'approval_required'); end if;
  pins := pm_hash(pm_current_pins(rg.doi)::text);
  if ap.script_hash <> pm_hash(input.final_script) or ap.draft_hash <> pm_hash(input.script_md)
     or ap.doi <> rg.doi or ap.registry_rev <> rg.revision or ap.pins_hash <> pins then
    return jsonb_build_object('eligible', false, 'visible', true, 'reason', 'approval_stale');
  end if;
  return jsonb_build_object('eligible', true, 'visible', true, 'reason', 'ok', 'doi', rg.doi, 'registry_rev', rg.revision,
                            'draft_hash', ap.script_hash || ':' || ap.draft_hash || ':' || ap.pins_hash);   -- 대본+초안+핀 승인 키
end $$;

-- 운영자가 "이 대본·초안으로 모션을 만든다"를 명시적으로 승인한다 — 현재 값의 스냅샷을 남긴다.
create or replace function pm_approve(p jsonb) returns jsonb language plpgsql
as $$
declare extra text; pid uuid; pp record; rg record; input record;
begin
  select k into extra from jsonb_object_keys(p) k where k <> 'paper_id' limit 1;
  if extra is not null then perform pm_fail_code('bad_input', 'unknown key: ' || extra); end if;
  pid := (p->>'paper_id')::uuid;
  if coalesce((select value from pm_settings where key = 'enabled'), 'false'::jsonb) <> 'true'::jsonb then
    perform pm_fail_code('not_eligible', 'disabled'); end if;
  select * into pp from papers where id = pid;
  if not found then perform pm_fail_code('not_eligible', 'paper_missing'); end if;
  select * into rg from pm_registry where doi = lower(trim(coalesce(pp.doi, '')));
  if not found then perform pm_fail_code('not_eligible', 'doi_not_allowed'); end if;
  if not rg.enabled then perform pm_fail_code('not_eligible', 'registry_disabled'); end if;
  select * into input from pm_approval_input(pid);
  if exists (select 1 from pm_pilot_scripts x where x.paper_id = pid)
     and pm_hash(input.final_script) <> rg.voice_sha then
    perform pm_fail_code('not_approvable', 'pilot_voice_changed');
  end if;
  if input.paper_id is null or not pm_script_ok(input.final_script) or coalesce(trim(input.script_md), '') = '' then
    perform pm_fail_code('not_approvable', 'draft_or_script_missing_or_marker');
  end if;
  insert into pm_approvals(paper_id, doi, script_hash, draft_hash, pins_hash, registry_rev)
  values (pid, rg.doi, pm_hash(input.final_script), pm_hash(input.script_md), pm_hash(pm_current_pins(rg.doi)::text), rg.revision)
  on conflict (paper_id) do update set doi = excluded.doi, script_hash = excluded.script_hash,
        draft_hash = excluded.draft_hash, pins_hash = excluded.pins_hash, registry_rev = excluded.registry_rev,
        approved_at = now();
  return pm_eligibility(p);
end $$;

create or replace function pm_request(p jsonb) returns jsonb language plpgsql
as $$
declare el jsonb; rg record; key text; j paper_motion_jobs; extra text; why text;
begin
  -- 입력은 paper_id 하나. force·version_type·lang·cuts 같은 키로 게이트를 움직일 수 없다.
  select k into extra from jsonb_object_keys(p) k where k <> 'paper_id' limit 1;
  if extra is not null then perform pm_fail_code('bad_input', 'unknown key: ' || extra); end if;
  perform 1 from pm_approvals where paper_id = (p->>'paper_id')::uuid for share;   -- 동시 pm_approve 와 직렬화
  el := pm_eligibility(p);
  if not (el->>'eligible')::boolean then perform pm_fail_code('not_eligible', el->>'reason'); end if;
  select * into rg from pm_registry where doi = el->>'doi';
  key := (p->>'paper_id')::uuid::text || '|' || rg.doi || '|' || (el->>'draft_hash') || '|' || rg.revision;
  update paper_motion_jobs set status = 'expired', version = version + 1, updated_at = now()
   where request_key = key and status = 'done' and expires_at < now();             -- 만료된 결과는 유효한 duplicate 가 아니다
  select * into j from paper_motion_jobs where request_key = key and status in ('queued','processing','done')
    order by created_at desc limit 1;
  if found then
    why := pm_drift(j);                                          -- 옛 상태를 유효한 duplicate 로 돌려주지 않는다
    if why is null then return to_jsonb(j) || jsonb_build_object('duplicate', true); end if;
    update paper_motion_jobs set status = 'revoked', error = why, version = version + 1, updated_at = now() where id = j.id;
  end if;
  insert into paper_motion_jobs(paper_id, doi, request_key, draft_hash, registry_rev, pins)
  values ((p->>'paper_id')::uuid, rg.doi, key, el->>'draft_hash', rg.revision,
          pm_current_pins(rg.doi))
  returning * into j;
  return to_jsonb(j) || jsonb_build_object('duplicate', false);
end $$;

-- 승인·레지스트리가 요청 뒤에 바뀌었는지(철회). 바뀌었으면 사유를 돌려준다.
create or replace function pm_drift(j paper_motion_jobs) returns text language plpgsql stable
as $$
declare rg record; input record; ap record; pp record;
begin
  if coalesce((select value from pm_settings where key = 'enabled'), 'false'::jsonb) <> 'true'::jsonb then return 'disabled'; end if;
  select * into pp from papers where id = j.paper_id;
  if not found then return 'paper_missing'; end if;
  if lower(trim(coalesce(pp.doi, ''))) <> j.doi then return 'doi_changed'; end if;
  select * into rg from pm_registry where doi = j.doi;
  if not found or not rg.enabled then return 'registry_disabled'; end if;
  if rg.revision <> j.registry_rev then return 'registry_changed'; end if;
  if pm_current_pins(j.doi) <> j.pins then return 'pins_changed'; end if;   -- 같은 revision 안의 핀 변경
  select * into input from pm_approval_input(j.paper_id);
  select * into ap from pm_approvals where paper_id = j.paper_id;
  if ap.paper_id is null or input.paper_id is null or not pm_script_ok(input.final_script)
     or (ap.script_hash || ':' || ap.draft_hash || ':' || ap.pins_hash) <> j.draft_hash
     or ap.script_hash <> pm_hash(input.final_script) or ap.draft_hash <> pm_hash(input.script_md) or ap.doi <> j.doi
     or ap.pins_hash <> pm_hash(pm_current_pins(j.doi)::text) then
    return 'approval_changed';
  end if;
  return null;
end $$;

create or replace function pm_claim(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs; why text; lease int := coalesce((p->>'lease_sec')::int, 900);
begin
  -- 임대가 끊긴 처리 중 잡: 횟수가 남았으면 다시 줄에, 아니면 실패.
  update paper_motion_jobs set status = case when attempts >= max_attempts then 'failed' else 'queued' end,
         error = coalesce(error, 'lease_expired'), claimed_by = null, version = version + 1, updated_at = now()
   where status = 'processing' and lease_until < now();
  -- 결과 만료.
  update paper_motion_jobs set status = 'expired', version = version + 1, updated_at = now()
   where status = 'done' and expires_at < now();
  -- 아무도 조회하지 않은 완료 잡도 승인·핀이 바뀌었으면 여기서 철회한다(다음 정리에서 파일이 지워진다).
  for j in select * from paper_motion_jobs where status = 'done' loop
    why := pm_drift(j);
    if why is not null then
      update paper_motion_jobs set status = 'revoked', error = why, version = version + 1, updated_at = now() where id = j.id;
    end if;
  end loop;
  loop
    select * into j from paper_motion_jobs where status = 'queued' order by created_at limit 1 for update skip locked;
    if not found then return null; end if;
    perform 1 from pm_approvals where paper_id = j.paper_id for share;
    why := pm_drift(j);
    if why is not null then
      update paper_motion_jobs set status = 'revoked', error = why, version = version + 1, updated_at = now() where id = j.id;
      continue;
    end if;
    update paper_motion_jobs set status = 'processing', attempts = attempts + 1, claimed_by = coalesce(p->>'worker', 'worker'),
           attempt_token = gen_random_uuid(), lease_until = now() + make_interval(secs => lease), version = version + 1, updated_at = now()
     where id = j.id returning * into j;
    return to_jsonb(j);
  end loop;
end $$;

create or replace function pm_heartbeat(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs;
begin
  update paper_motion_jobs set lease_until = now() + make_interval(secs => coalesce((p->>'lease_sec')::int, 900)), updated_at = now()
   where id = (p->>'id')::uuid and status = 'processing' and claimed_by = p->>'worker'
     and attempt_token::text = p->>'token' and lease_until >= clock_timestamp() returning * into j;
  if not found then perform pm_fail_code('lease_lost', 'not processing or not the claimant'); end if;
  return to_jsonb(j);
end $$;

create or replace function pm_complete(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs; why text;
begin
  select * into j from paper_motion_jobs where id = (p->>'id')::uuid for update;
  if not found then perform pm_fail_code('not_found', 'job'); end if;
  if j.status <> 'processing' or j.claimed_by is distinct from p->>'worker'
     or j.attempt_token::text is distinct from p->>'token' or j.lease_until < clock_timestamp() then
    perform pm_fail_code('lease_lost', 'status=' || j.status);   -- 취소·철회·만료·세대가 다른 시도는 완료로 못 바꾼다
  end if;
  perform 1 from pm_approvals where paper_id = j.paper_id for share;
  why := pm_drift(j);
  if why is not null then
    -- 예외로 알리면 이 트랜잭션이 되돌려져 철회가 저장되지 않는다 — 저장하고 값으로 알린다.
    update paper_motion_jobs set status = 'revoked', error = why, version = version + 1, updated_at = now() where id = j.id;
    return jsonb_build_object('revoked', true, 'reason', why);
  end if;
  if p->>'output_name' is distinct from (j.id::text || '.' || j.attempts || '.mp4') then
    perform pm_fail_code('bad_output', 'name');                  -- 시도별 이름만 받는다
  end if;
  update paper_motion_jobs set status = 'done', output_name = p->>'output_name', output_sha256 = p->>'output_sha256',
         output_bytes = (p->>'output_bytes')::bigint, tts_record = p->'tts', qa = p->'qa', error = null,
         expires_at = now() + interval '7 days', version = version + 1, updated_at = now()
   where id = j.id returning * into j;
  return to_jsonb(j);
end $$;

create or replace function pm_fail(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs;
begin
  select * into j from paper_motion_jobs where id = (p->>'id')::uuid for update;
  if not found then perform pm_fail_code('not_found', 'job'); end if;
  if j.status <> 'processing' or j.claimed_by is distinct from p->>'worker'
     or j.attempt_token::text is distinct from p->>'token' or j.lease_until < clock_timestamp() then
    perform pm_fail_code('lease_lost', 'status=' || j.status);
  end if;
  update paper_motion_jobs set status = case when coalesce((p->>'retryable')::boolean, false) and attempts < max_attempts
                                             then 'queued' else 'failed' end,
         error = left(coalesce(p->>'error', 'failed'), 500), claimed_by = null, version = version + 1, updated_at = now()
   where id = j.id returning * into j;
  return to_jsonb(j);
end $$;

create or replace function pm_cancel(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs;
begin
  select * into j from paper_motion_jobs where id = (p->>'id')::uuid for update;
  if not found then perform pm_fail_code('not_found', 'job'); end if;
  if j.status in ('queued','processing','done') then
    update paper_motion_jobs set status = 'canceled', canceled_at = now(), claimed_by = null, version = version + 1, updated_at = now()
     where id = j.id returning * into j;
  end if;
  return to_jsonb(j) - 'pins' - 'request_key' - 'attempt_token';
end $$;

-- 화면용 상태: 가장 최근 잡 + 자격. 완료 잡의 승인이 바뀌었으면 여기서도 철회로 보인다.
create or replace function pm_status(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs; why text; el jsonb := pm_eligibility(p);
begin
  select * into j from paper_motion_jobs where paper_id = (p->>'paper_id')::uuid order by created_at desc limit 1;
  if found and j.status = 'done' then
    if j.expires_at < now() then
      update paper_motion_jobs set status = 'expired', version = version + 1, updated_at = now() where id = j.id returning * into j;
    else
      why := pm_drift(j);
      if why is not null then
        update paper_motion_jobs set status = 'revoked', error = why, version = version + 1, updated_at = now() where id = j.id returning * into j;
      end if;
    end if;
  end if;
  return jsonb_build_object('eligible', el->'eligible', 'visible', el->'visible', 'reason', el->'reason',
                           'pilot_script', case when (el->>'visible')::boolean
                             then (select script from pm_pilot_scripts x where x.paper_id = (p->>'paper_id')::uuid) end,
                            'job', case when j.id is null then null else to_jsonb(j) - 'pins' - 'request_key' - 'attempt_token' end);
end $$;

create or replace function pm_get(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs; why text;
begin
  select * into j from paper_motion_jobs where id = (p->>'id')::uuid;
  if not found then perform pm_fail_code('not_found', 'job'); end if;
  if j.status = 'done' then
    if j.expires_at < now() then
      update paper_motion_jobs set status = 'expired', version = version + 1 where id = j.id returning * into j;
    else
      why := pm_drift(j);
      if why is not null then
        update paper_motion_jobs set status = 'revoked', error = why, version = version + 1 where id = j.id returning * into j;
      end if;
    end if;
  end if;
  return to_jsonb(j) - 'pins' - 'request_key' - 'attempt_token';
end $$;

-- 이 시도가 커밋됐는가 / 아직 완료할 수 있는가 / 절대 완료할 수 없는가. complete 응답이 504 등으로 사라졌을 때 워커가 쓴다.
-- 잡 행을 FOR UPDATE 로 잠근 채 판정하므로 진행 중인 pm_complete/pm_cancel 과 직렬화된다(그 트랜잭션이 끝난 뒤의 상태를 읽는다).
--   committed: 이 시도의 결과가 done 으로 기록됨  ·  live: 같은 시도가 아직 완료할 수 있음(처리 중·임대 유효) — 파일 보존
--   dead: 이 시도는 영영 완료할 수 없음(잡 없음·임대 만료·취소/철회/만료/실패·더 새 시도·다른 결과)  ·  keep: 모르는 이름
create or replace function pm_attempt_state(p jsonb) returns jsonb language plpgsql
as $$
declare j paper_motion_jobs; m text[]; n int;
begin
  m := regexp_match(coalesce(p->>'name', ''), '^([0-9a-f-]{36})\.([1-9][0-9]*)\.mp4$');
  if m is null then return jsonb_build_object('state', 'keep', 'committed', false); end if;
  n := m[2]::int;
  select * into j from paper_motion_jobs where id = (p->>'id')::uuid for update;
  if not found then return jsonb_build_object('state', 'dead', 'committed', false); end if;
  if j.status = 'done' and j.output_name = p->>'name' then return jsonb_build_object('state', 'committed', 'committed', true); end if;
  if j.status = 'processing' and j.attempts = n and j.lease_until >= clock_timestamp() then
    return jsonb_build_object('state', 'live', 'committed', false);
  end if;
  return jsonb_build_object('state', 'dead', 'committed', false);
end $$;

-- 정리기 사전 검문: 이 이름의 파일을 지워도 되는가. 잡 행을 잠근 채 판정하며 **애매하면 보존**한다.
--   committed·live·keep → 지우지 않는다 / dead → 지워도 된다(그 시도는 DB 가 보기에 절대 완료할 수 없다).
create or replace function pm_file_verdict(p jsonb) returns jsonb language plpgsql
as $$
declare name text := coalesce(p->>'name', ''); r text[]; q text[]; j paper_motion_jobs; jid uuid; n int;
begin
  r := regexp_match(name, '^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.([1-9][0-9]*)\.mp4$');
  q := regexp_match(name, '^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.([1-9][0-9]*)\.([0-9a-f]{8})\.part$');
  if r is null and q is null then return jsonb_build_object('verdict', 'keep'); end if;
  jid := coalesce(r[1], q[1])::uuid;
  n := coalesce(r[2], q[2])::int;
  select * into j from paper_motion_jobs where id = jid for update;
  if not found then return jsonb_build_object('verdict', 'dead'); end if;          -- 잡이 없다(삭제된 논문 등)
  if r is not null then
    if j.status = 'done' and j.output_name = name then
      if j.expires_at < now() then                                                  -- 만료된 결과는 유효한 참조가 아니다
        update paper_motion_jobs set status = 'expired', version = version + 1, updated_at = now() where id = j.id;
        return jsonb_build_object('verdict', 'dead');
      end if;
      return jsonb_build_object('verdict', 'committed');
    end if;
    if j.status = 'processing' and j.attempts = n and j.lease_until >= clock_timestamp() then
      return jsonb_build_object('verdict', 'live');
    end if;
    return jsonb_build_object('verdict', 'dead');
  end if;
  if j.status = 'processing' and j.attempts = n and left(j.attempt_token::text, 8) = q[3]
     and j.lease_until >= clock_timestamp() then
    return jsonb_build_object('verdict', 'live');
  end if;
  return jsonb_build_object('verdict', 'dead');
end $$;

-- 지금 유효한 결과 파일 이름(고아 정리의 기준). 이 목록에 없는 파일은 어느 잡도 모르는 파일이다.
create or replace function pm_live_outputs(p jsonb) returns jsonb language sql stable
as $$ select coalesce(jsonb_agg(output_name), '[]'::jsonb) from paper_motion_jobs
        where status = 'done' and output_name is not null and (expires_at is null or expires_at > now()) $$;

-- 취소·철회·만료된 잡의 파일을 비우도록 워커에 알려 준다.
create or replace function pm_purge_list(p jsonb) returns jsonb language sql stable
as $$ select coalesce(jsonb_agg(jsonb_build_object('id', id, 'output_name', output_name)), '[]'::jsonb)
        from paper_motion_jobs where status in ('canceled','revoked','expired') and output_name is not null $$;

create or replace function pm_purged(p jsonb) returns jsonb language plpgsql
as $$ begin
  update paper_motion_jobs set output_name = null, version = version + 1 where id = (p->>'id')::uuid
     and status in ('canceled','revoked','expired');
  return '{}'::jsonb;
end $$;

-- service_role 만. (anon·authenticated 가 RPC 로 큐를 건드릴 수 없다.)
do $$
declare f text;
begin
  for f in select p.oid::regprocedure::text from pg_proc p join pg_namespace n on n.oid = p.pronamespace
           where n.nspname = 'public' and p.proname like 'pm\_%'
  loop
    execute format('revoke all on function %s from public, anon, authenticated', f);
    execute format('grant execute on function %s to service_role', f);
  end loop;
end $$;
alter table paper_motion_jobs enable row level security;
alter table pm_registry enable row level security;
alter table pm_settings enable row level security;
alter table pm_approvals enable row level security;
alter table pm_pilot_scripts enable row level security;

revoke all on paper_motion_jobs, pm_registry, pm_settings, pm_approvals, pm_pilot_scripts from public, anon, authenticated;
grant select, insert, update, delete on paper_motion_jobs, pm_registry, pm_settings, pm_approvals, pm_pilot_scripts to service_role;
