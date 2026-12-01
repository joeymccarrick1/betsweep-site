-- BetSweep: sweeper101 posts on time from the database itself (owner 11/30 8:44 PM, "Sure let's do option 2").
-- GitHub's scheduler ran the bot-post job only twice on 11/30, so the MNF posts missed kickoff. Now the job only hands the queue to
-- the database (bot_queue_add); Supabase's own scheduler (pg_cron) posts whatever is due every 5 minutes.
-- Run once in the Supabase SQL editor. Safe to run again. Contains no secret: the functions read the one already stored in feed_private.
begin;

create table if not exists public.bot_queue (
  id bigserial primary key,
  uk text unique not null,                       -- kind + time + title/body: the same queue entry sent twice is one row
  kind text not null check (kind in ('post', 'lounge')),
  due_at timestamptz not null,
  row_ jsonb,                                    -- a Social post (feed_bot_post's p_row)
  body text, slip jsonb,                         -- a Lounge message
  sent_at timestamptz, result text,
  created_at timestamptz not null default now()
);
alter table public.bot_queue enable row level security;   -- no policies: nobody reads or writes it through the API
create index if not exists bot_queue_due on public.bot_queue (due_at) where sent_at is null;

-- the GitHub job sends the whole queue file here (same secret as feed_bot_post / feed_grade)
create or replace function public.bot_queue_add(p_secret text, p_items jsonb)
returns integer language plpgsql security definer set search_path = public as $$
declare it jsonb; n int := 0;
begin
  if p_secret is null or p_secret = '__CRON' || '_SECRET__' or p_secret <> (select v from public.feed_private where k = 'cron_secret') then raise exception 'Not allowed'; end if;
  for it in select * from jsonb_array_elements(coalesce(p_items, '[]'::jsonb)) loop
    insert into public.bot_queue (uk, kind, due_at, row_, body, slip)
    values (md5((it->>'kind') || '|' || (it->>'at') || '|' || coalesce(it->'row'->>'title', it->>'body', '')), it->>'kind', (it->>'at')::timestamptz, it->'row', it->>'body', it->'slip')
    on conflict (uk) do update set due_at = excluded.due_at, row_ = excluded.row_, body = excluded.body, slip = excluded.slip where bot_queue.sent_at is null;
    n := n + 1;
  end loop;
  return n;
end $$;

-- posts what is due; a post whose first leg has kicked off is skipped, a Lounge line older than 6 hours is dropped
create or replace function public.bot_queue_run()
returns integer language plpgsql security definer set search_path = public as $$
declare q record; s text := (select v from public.feed_private where k = 'cron_secret'); n int := 0; r bigint;
begin
  for q in select * from public.bot_queue where sent_at is null and due_at <= now() order by due_at, id limit 20 loop
    begin
      if q.kind = 'post' then
        if (q.row_->>'first_ko')::timestamptz <= now() then
          update public.bot_queue set sent_at = now(), result = 'skipped: kicked off' where id = q.id; continue; end if;
        r := public.feed_bot_post(s, q.row_);
      else
        if q.due_at < now() - interval '6 hours' then
          update public.bot_queue set sent_at = now(), result = 'skipped: too old' where id = q.id; continue; end if;
        r := public.msg_bot_send(s, q.body, q.slip);
      end if;
      update public.bot_queue set sent_at = now(), result = case when r < 0 then 'already up' else 'posted ' || r end where id = q.id; n := n + 1;
    exception when others then
      -- 'Too soon' (the Lounge's 2-minute gap) waits for the next run; anything else is written down and dropped
      if sqlerrm like 'Too soon%' then null;
      else update public.bot_queue set sent_at = now(), result = 'refused: ' || left(sqlerrm, 200) where id = q.id; end if;
    end;
  end loop;
  return n;
end $$;

revoke execute on function public.bot_queue_run() from public, anon, authenticated;
revoke execute on function public.bot_queue_add(text, jsonb) from public;
grant execute on function public.bot_queue_add(text, jsonb) to anon, authenticated;   -- checks the secret itself, like feed_bot_post

create extension if not exists pg_cron;
select cron.unschedule(jobid) from cron.job where jobname = 'betsweep-bot-queue';
select cron.schedule('betsweep-bot-queue', '*/5 * * * *', 'select public.bot_queue_run()');

commit;
