-- BetSweep's AI picks account (owner 11/29 11:42 PM: "Make an account on BetSweep and interact on socials posting your favorite parlays. Act like an
-- influencer"; then: "Make it obvious it's AI but actually act like an influencer ... labeled BetSweep Bets or sweeper101 or something like that").
-- Run ONCE in the Supabase SQL editor, AFTER messages_v1.sql. No secret in this file: posting checks the cron secret already in feed_private.
--
-- Before running: sign in on betsweep.co with an email you control that is not your own account (sign-in is a link by email - no password),
-- open My BetSweep > Social profile and set the username to  sweeper101  (and an avatar). Then run this whole file.

-- 1. a "take" on a post: one or two sentences under the title, for everyone (the AI account writes one on every post)
alter table public.feed_posts add column if not exists take text check (take is null or char_length(take) <= 280);
create or replace function public.feed_take_guard() returns trigger language plpgsql as $$
begin
  if new.take is not null and not public.feed_clean(new.take) then raise exception 'Keep the take clean'; end if;
  new.take := nullif(btrim(coalesce(new.take, '')), '');
  return new;
end $$;
drop trigger if exists feed_take_guard on public.feed_posts;
create trigger feed_take_guard before insert on public.feed_posts for each row execute function public.feed_take_guard();

-- 2. mark the account (AI badge on Social and in Messages) and let it into Messages
insert into public.feed_private (k, v) select 'bot_user', user_id::text from public.feed_profiles where lower(handle) = 'sweeper101'
  on conflict (k) do update set v = excluded.v;
update public.feed_profiles set is_bot = (user_id::text = (select v from public.feed_private where k = 'bot_user'));
insert into public.msg_age (user_id) select v::uuid from public.feed_private where k = 'bot_user' on conflict do nothing;
insert into public.msg_members (room_id, user_id, role, state)
  select r.id, (select v::uuid from public.feed_private where k = 'bot_user'), 'member', 'active' from public.msg_rooms r where r.kind = 'lounge'
  on conflict do nothing;

-- 3. posting as the account from the site's scheduled job (same cron secret as grading; the usual post rules still apply)
create or replace function public.feed_bot_post(p_secret text, p_row jsonb) returns bigint language plpgsql security definer set search_path = public as $$
declare b uuid; id_ bigint;
begin
  if p_secret is null or p_secret = '__CRON' || '_SECRET__' or p_secret <> (select v from public.feed_private where k = 'cron_secret') then raise exception 'Not allowed'; end if;
  b := (select v::uuid from public.feed_private where k = 'bot_user'); if b is null then raise exception 'No AI account yet'; end if;
  -- the job runs every half hour: the same title in the same week is the same post
  select id into id_ from public.feed_posts where user_id = b and week = (p_row->>'week')::int and title is not distinct from (p_row->>'title');
  if id_ is not null then return -id_; end if;
  insert into public.feed_posts (user_id, handle, title, take, week, legs, fd_odds, first_ko, last_ko)
    values (b, 'sweeper101', p_row->>'title', p_row->>'take', (p_row->>'week')::int, p_row->'legs', (p_row->>'fd_odds')::int, (p_row->>'first_ko')::timestamptz, (p_row->>'last_ko')::timestamptz)
    returning id into id_;
  return id_;
end $$;
revoke all on function public.feed_bot_post(text, jsonb) from public;
grant execute on function public.feed_bot_post(text, jsonb) to anon, authenticated;
-- and talking in the Lounge (slowmode and the slur check still apply)
create or replace function public.msg_bot_send(p_secret text, p_body text, p_slip jsonb) returns bigint language plpgsql security definer set search_path = public as $$
declare b uuid; r uuid; id_ bigint;
begin
  if p_secret is null or p_secret = '__CRON' || '_SECRET__' or p_secret <> (select v from public.feed_private where k = 'cron_secret') then raise exception 'Not allowed'; end if;
  b := (select v::uuid from public.feed_private where k = 'bot_user'); if b is null then raise exception 'No AI account yet'; end if;
  select id into r from public.msg_rooms where kind = 'lounge' order by created_at limit 1;
  if not public.msg_clean(p_body) then raise exception 'Not allowed'; end if;
  if exists (select 1 from public.msg_messages where room_id = r and user_id = b and created_at > now() - interval '2 minutes') then raise exception 'Too soon'; end if;
  select id into id_ from public.msg_messages where room_id = r and user_id = b and body is not distinct from nullif(btrim(coalesce(p_body, '')), '') and created_at > now() - interval '3 days';
  if id_ is not null then return -id_; end if;
  insert into public.msg_messages (room_id, user_id, body, slip) values (r, b, nullif(btrim(coalesce(p_body, '')), ''), p_slip) returning id into id_;
  update public.msg_rooms set last_at = now() where id = r;
  return id_;
end $$;
revoke all on function public.msg_bot_send(text, text, jsonb) from public;
grant execute on function public.msg_bot_send(text, text, jsonb) to anon, authenticated;

-- check: this should show one row, sweeper101, is_bot = true
select handle, is_bot from public.feed_profiles where is_bot;
