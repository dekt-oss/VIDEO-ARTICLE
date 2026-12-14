-- 0099 인스타 댓글 → 즉시 DM 기록표 (2026-12-14 운영자 "3번으로 해봐" — 댓글 달리면 바로 DM).
--   엣지 함수 ig-comment-dm 이 댓글마다 한 줄을 먼저 '찜'(기본키)하고 DM 을 보낸다 → 메타가 알림을 재전송해도 한 번만 간다.
--   서비스 키만 읽고 쓴다(RLS 켜고 정책 없음 — 대시보드 anon 에 노출하지 않는다: 시청자 아이디가 들어 있다).
-- 근거: docs/deviation-drinks-ig-comment-dm.md
-- 되돌리기: drop table ig_comment_dms;  (엣지 함수 ig-comment-dm 을 먼저 지우거나 메타 웹훅 구독을 끈 뒤)

create table if not exists ig_comment_dms (
  comment_id  text primary key,
  media_id    text not null,
  from_id     text,
  username    text,
  rule        text,
  status      text not null check (status in ('claimed','sent','failed')),
  message_id  text,
  error       text,
  reply_id    text,           -- DM 뒤 남긴 공개 답글 id
  reply_error text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
alter table ig_comment_dms enable row level security;

-- 웹훅 전에 손으로 보낸 첫 건(2026-12-14, 사케 4편 릴스의 첫 '주도' 댓글) — 다시 보내지 않게 기록해 둔다.
insert into ig_comment_dms (comment_id, media_id, rule, status, message_id, reply_id)
values ('17998402053097509', '18128976763905850', 'sake-ep04-nihonshudo', 'sent', 'manual-2026-12-14', '17876811366642452')
on conflict (comment_id) do nothing;
