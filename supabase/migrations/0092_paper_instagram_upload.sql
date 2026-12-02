-- 논문 렌더를 유튜브 쇼츠 + 인스타 릴스(하루지식하나 계정)에 같이 올린다(2026-12-02 운영자 지시).
-- 같은 upload_requests 행에 "인스타도" 표시와 결과만 더한다 — 큐·워커(engine.publish)는 하나 그대로.
-- 인스타 실패는 유튜브 결과를 되돌리지 않는다(status 는 유튜브 기준, 인스타는 따로 instagram_status).
alter table upload_requests
  add column if not exists instagram boolean not null default false,
  add column if not exists instagram_status text
    check (instagram_status in ('done', 'error', 'unknown')),
  add column if not exists instagram_media_id text,
  add column if not exists instagram_url text,
  add column if not exists instagram_error text;
