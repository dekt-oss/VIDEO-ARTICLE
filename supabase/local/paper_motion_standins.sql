-- 로컬 시험 DB 전용 대역(stand-in). 운영 DB 에는 절대 적용하지 않는다.
-- 운영에는 papers·drafts·published 가 이미 있다(0001_init.sql). 격리 시험 DB(PGlite)가 같은 모양을 갖게 최소 열만 둔다.
-- ★ published.final_script 는 운영에서 여러 경로가 덮어쓴다(/api/approve 승인 대본, draft-update, render-result 의 "[영상] <주소>").
--   그래서 논문 모션은 published 를 승인 원천으로 믿지 않고 전용 승인 스냅샷(pm_approvals)만 승인으로 본다.
create table if not exists papers (
  id uuid primary key default gen_random_uuid(),
  doi text,
  title text
);
create table if not exists drafts (
  paper_id uuid primary key references papers(id) on delete cascade,
  script_md text
);
create table if not exists published (
  paper_id uuid primary key references papers(id) on delete cascade,
  final_script text,
  platforms jsonb,
  published_at timestamptz default now()
);
