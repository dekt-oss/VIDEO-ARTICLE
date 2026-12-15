-- 인스타 댓글 DM: 메타가 알림(웹훅)을 빠뜨린 댓글을 5분마다 훑어 보낸다. 근거: docs/deviation-drinks-ig-comment-dm.md
-- 먼저 넣을 것: 금고(vault) 비밀 'ig_sweep_key' = 엣지 시크릿 IG_SWEEP_KEY (값은 저장소에 안 쓴다).
-- 되돌리기: select cron.unschedule('ig-comment-dm-sweep');
create extension if not exists pg_cron;
create extension if not exists pg_net;

select cron.schedule('ig-comment-dm-sweep', '*/5 * * * *', $$
  select net.http_post(
    url := 'https://nyfndhuwmoeiwvxlowsh.supabase.co/functions/v1/ig-comment-dm',
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'x-sweep-key', (select decrypted_secret from vault.decrypted_secrets where name = 'ig_sweep_key')
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 120000
  );
$$);
