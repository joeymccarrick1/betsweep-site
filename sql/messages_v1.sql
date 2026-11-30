-- BetSweep Messages v1 (owner 11/29 11:42 PM: "a whole section of the app that is messages ... comparable to Discord. You can make your own group chats").
-- DMs, invite-only group chats (25 people, Discord's group-DM size) and one open room run by BetSweep, the Lounge.
-- Run ONCE in the Supabase SQL editor (Project > SQL editor > New query > paste > Run), after Social v3-v5. Safe to run twice.
-- One placeholder: replace __OWNER_EMAIL__ (one place, section 9) with the email you sign in with, so you can moderate. Never commit the filled copy.
--
-- What the database enforces (the page only asks):
--   * 21+ only: nothing here works until the account taps "I'm 21 or older" for Messages (msg_age), on top of the sign-in attestation.
--   * Message requests (Discord's default): a DM from someone you don't follow lands in Requests; links in it stay plain text until you accept.
--     You can set who may DM you: everyone (into Requests), only people you follow, or nobody.
--   * Block: they can't DM you or add you to a group, and their messages are hidden from you in any room you share.
--   * Report: three reports from different accounts hide a message until you (the owner) look; you can hide anything in the Lounge.
--   * Text and betslips only - no pictures or files in v1 - 2,000 characters a message, 20 messages a minute, Lounge slowmode 10 seconds.
--   * Slurs are refused on the server (same list as Social titles); everyday swearing is not.

-- ---- 1. tables ----------------------------------------------------------------------------------------------------------------
create table if not exists public.msg_age (
  user_id uuid primary key references auth.users(id) on delete cascade,
  confirmed_at timestamptz not null default now()
);
create table if not exists public.msg_prefs (
  user_id uuid primary key references auth.users(id) on delete cascade,
  dms text not null default 'everyone' check (dms in ('everyone', 'following', 'nobody'))
);
create table if not exists public.msg_rooms (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('dm', 'group', 'lounge')),
  name text check (name is null or char_length(name) between 1 and 40),
  emoji text check (emoji is null or char_length(emoji) <= 8),
  owner uuid references auth.users(id) on delete set null,
  invite text unique,
  slow int not null default 0 check (slow between 0 and 600),
  dm_key text unique,                                   -- 'a:b' (sorted ids): one DM room per pair
  created_at timestamptz not null default now(),
  last_at timestamptz not null default now()
);
create table if not exists public.msg_members (
  room_id uuid not null references public.msg_rooms(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null default 'member' check (role in ('owner', 'admin', 'member')),
  state text not null default 'active' check (state in ('active', 'request', 'left')),
  muted boolean not null default false,
  joined_at timestamptz not null default now(),
  read_at timestamptz not null default now(),
  primary key (room_id, user_id)
);
create index if not exists msg_members_user on public.msg_members (user_id, state);
create table if not exists public.msg_messages (
  id bigint generated always as identity primary key,
  room_id uuid not null references public.msg_rooms(id) on delete cascade,
  user_id uuid references auth.users(id) on delete cascade,
  body text check (body is null or char_length(body) <= 2000),
  slip jsonb check (slip is null or (jsonb_typeof(slip) = 'object' and pg_column_size(slip) < 8000)),
  reply_to bigint references public.msg_messages(id) on delete set null,
  status text not null default 'ok' check (status in ('ok', 'deleted', 'hidden')),
  created_at timestamptz not null default now(),
  edited_at timestamptz
);
create index if not exists msg_messages_room on public.msg_messages (room_id, id desc);
create index if not exists msg_messages_user on public.msg_messages (user_id, created_at desc);
create table if not exists public.msg_reactions (
  message_id bigint not null references public.msg_messages(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  emoji text not null check (emoji in ('🔥', '🔒', '💰', '😬', '🫡', '😂')),
  primary key (message_id, user_id, emoji)
);
create table if not exists public.msg_blocks (
  user_id uuid not null references auth.users(id) on delete cascade,
  blocked uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (user_id, blocked), check (user_id <> blocked)
);
create table if not exists public.msg_reports (
  message_id bigint not null references public.msg_messages(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  reason text check (reason is null or char_length(reason) <= 200),
  created_at timestamptz not null default now(),
  primary key (message_id, user_id)
);
-- the AI picks account (owner 11/29): marked on its profile, shown with an AI badge everywhere it appears
alter table public.feed_profiles add column if not exists is_bot boolean not null default false;

-- ---- 2. helpers -------------------------------------------------------------------------------------------------------------
create or replace function public.msg_ok() returns boolean language sql stable security definer set search_path = public as $$
  select auth.uid() is not null and exists (select 1 from public.msg_age where user_id = auth.uid());
$$;
create or replace function public.msg_in(r uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.msg_members where room_id = r and user_id = auth.uid() and state in ('active', 'request'));
$$;
create or replace function public.msg_blocked(a uuid, b uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.msg_blocks where (user_id = a and blocked = b) or (user_id = b and blocked = a));
$$;
create or replace function public.msg_admin() returns boolean language sql stable security definer set search_path = public as $$
  select coalesce(auth.email() = (select v from public.feed_private where k = 'owner_email'), false);
$$;
create or replace function public.msg_uid(h text) returns uuid language sql stable security definer set search_path = public as $$
  select user_id from public.feed_profiles where lower(handle) = lower(btrim(h)) limit 1;
$$;
-- slurs only (Social's title list, minus everyday swearing)
create or replace function public.msg_clean(t text) returns boolean language plpgsql immutable as $$
declare n text; w text;
begin
  if t is null then return true; end if;
  n := lower(t); n := translate(n, '0134578@$!|', 'oieastbasil'); n := regexp_replace(n, '[^a-z ]', '', 'g');
  foreach w in array array['nigg','kike','chink','wetback','tranny','retard','pedo','paedo'] loop
    if position(w in replace(n, ' ', '')) > 0 then return false; end if; end loop;
  foreach w in array array['nig','fag','faggot','coon','spic','dyke'] loop
    if n ~ ('(^|\s)' || w || 's?(\s|$)') then return false; end if; end loop;
  return true;
end $$;

-- ---- 3. row-level security: reads only; every write goes through the functions below -------------------------------------------
alter table public.msg_age enable row level security;
alter table public.msg_prefs enable row level security;
alter table public.msg_rooms enable row level security;
alter table public.msg_members enable row level security;
alter table public.msg_messages enable row level security;
alter table public.msg_reactions enable row level security;
alter table public.msg_blocks enable row level security;
alter table public.msg_reports enable row level security;
drop policy if exists "own age" on public.msg_age;
create policy "own age" on public.msg_age for select to authenticated using (user_id = auth.uid());
drop policy if exists "own prefs" on public.msg_prefs;
create policy "own prefs" on public.msg_prefs for select to authenticated using (user_id = auth.uid());
drop policy if exists "my rooms" on public.msg_rooms;
create policy "my rooms" on public.msg_rooms for select to authenticated using (public.msg_ok() and (public.msg_in(id) or kind = 'lounge'));
drop policy if exists "room members" on public.msg_members;
create policy "room members" on public.msg_members for select to authenticated using (public.msg_ok() and public.msg_in(room_id));
drop policy if exists "room messages" on public.msg_messages;
create policy "room messages" on public.msg_messages for select to authenticated
  using (public.msg_ok() and public.msg_in(room_id) and (status = 'ok' or user_id = auth.uid() or public.msg_admin())
         and not exists (select 1 from public.msg_blocks b where b.user_id = auth.uid() and b.blocked = msg_messages.user_id));
drop policy if exists "room reactions" on public.msg_reactions;
create policy "room reactions" on public.msg_reactions for select to authenticated
  using (exists (select 1 from public.msg_messages m where m.id = message_id and public.msg_in(m.room_id)));
drop policy if exists "own blocks" on public.msg_blocks;
create policy "own blocks" on public.msg_blocks for select to authenticated using (user_id = auth.uid());

-- ---- 4. age, preferences, block ---------------------------------------------------------------------------------------------------
create or replace function public.msg_age_confirm() returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Sign in first'; end if;
  insert into public.msg_age (user_id) values (auth.uid()) on conflict (user_id) do nothing;
  perform public.feed_profile_me();
end $$;
create or replace function public.msg_prefs_set(p_dms text) returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  insert into public.msg_prefs (user_id, dms) values (auth.uid(), p_dms) on conflict (user_id) do update set dms = excluded.dms;
end $$;
create or replace function public.msg_block(p_user uuid, p_on boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  if p_on then
    insert into public.msg_blocks (user_id, blocked) values (auth.uid(), p_user) on conflict do nothing;
    -- a DM with them closes for both; a request from them is dropped
    update public.msg_members mm set state = 'left' from public.msg_rooms r
     where r.id = mm.room_id and r.kind = 'dm' and r.dm_key = least(auth.uid()::text, p_user::text) || ':' || greatest(auth.uid()::text, p_user::text);
  else delete from public.msg_blocks where user_id = auth.uid() and blocked = p_user; end if;
end $$;

-- ---- 5. rooms ---------------------------------------------------------------------------------------------------------------
-- open (or reopen) the DM with one person; returns the room. Whether it lands in their Requests depends on whether they follow you.
create or replace function public.msg_dm(p_user uuid) returns uuid language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); k text; r uuid; pref text; follows boolean; theirs text;
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  if p_user is null or p_user = me then raise exception 'Pick someone else'; end if;
  if not exists (select 1 from public.msg_age where user_id = p_user) then raise exception 'They have not turned on Messages yet'; end if;
  if public.msg_blocked(me, p_user) then raise exception 'You can''t message this person'; end if;
  k := least(me::text, p_user::text) || ':' || greatest(me::text, p_user::text);
  select id into r from public.msg_rooms where dm_key = k;
  follows := exists (select 1 from public.feed_follows where follower = p_user and followee = me);
  select dms into pref from public.msg_prefs where user_id = p_user; pref := coalesce(pref, 'everyone');
  select state into theirs from public.msg_members where room_id = r and user_id = p_user;
  if theirs is distinct from 'active' and (pref = 'nobody' or (pref = 'following' and not follows)) then raise exception 'They are not taking new messages'; end if;
  if r is null then
    insert into public.msg_rooms (kind, dm_key, owner) values ('dm', k, me) returning id into r;
  end if;
  insert into public.msg_members (room_id, user_id, role, state) values (r, me, 'member', 'active')
    on conflict (room_id, user_id) do update set state = 'active';
  insert into public.msg_members (room_id, user_id, role, state) values (r, p_user, 'member', case when follows then 'active' else 'request' end)
    on conflict (room_id, user_id) do update set state = case when public.msg_members.state = 'left' then (case when follows then 'active' else 'request' end) else public.msg_members.state end;
  return r;
end $$;
-- a group chat: you plus up to 24 people; each of them gets it as a request to accept (nobody is pulled into a chat)
create or replace function public.msg_group(p_name text, p_emoji text, p_users uuid[]) returns uuid language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); r uuid; u uuid; n int := 0;
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  if char_length(btrim(coalesce(p_name, ''))) not between 1 and 40 then raise exception 'Give the group a name (up to 40 characters)'; end if;
  if not public.msg_clean(p_name) then raise exception 'Pick another name'; end if;
  if (select count(*) from public.msg_rooms where owner = me and kind = 'group' and created_at > now() - interval '1 day') >= 10 then raise exception 'That is 10 new groups today - try tomorrow'; end if;
  insert into public.msg_rooms (kind, name, emoji, owner, invite) values ('group', btrim(p_name), nullif(btrim(coalesce(p_emoji, '')), ''), me, substr(md5(gen_random_uuid()::text), 1, 10)) returning id into r;
  insert into public.msg_members (room_id, user_id, role, state) values (r, me, 'owner', 'active');
  foreach u in array coalesce(p_users, array[]::uuid[]) loop
    exit when n >= 24;
    if u <> me and exists (select 1 from public.msg_age where user_id = u) and not public.msg_blocked(me, u) then
      insert into public.msg_members (room_id, user_id, state) values (r, u, 'request') on conflict do nothing; n := n + 1; end if;
  end loop;
  return r;
end $$;
create or replace function public.msg_add(p_room uuid, p_user uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  if not exists (select 1 from public.msg_members where room_id = p_room and user_id = auth.uid() and state = 'active' and role in ('owner', 'admin'))
     or not exists (select 1 from public.msg_rooms where id = p_room and kind = 'group') then raise exception 'Only the group''s owner or admins add people'; end if;
  if (select count(*) from public.msg_members where room_id = p_room and state <> 'left') >= 25 then raise exception 'Groups hold 25 people'; end if;
  if not exists (select 1 from public.msg_age where user_id = p_user) or public.msg_blocked(auth.uid(), p_user) then raise exception 'You can''t add this person'; end if;
  insert into public.msg_members (room_id, user_id, state) values (p_room, p_user, 'request')
    on conflict (room_id, user_id) do update set state = case when public.msg_members.state = 'left' then 'request' else public.msg_members.state end;
end $$;
create or replace function public.msg_join(p_code text) returns uuid language plpgsql security definer set search_path = public as $$
declare r uuid; o uuid;
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  select id, owner into r, o from public.msg_rooms where invite = p_code and kind = 'group';
  if r is null then raise exception 'That invite link has expired'; end if;
  if public.msg_blocked(auth.uid(), o) then raise exception 'You can''t join this group'; end if;
  if (select count(*) from public.msg_members where room_id = r and state <> 'left') >= 25 and not public.msg_in(r) then raise exception 'This group is full (25)'; end if;
  insert into public.msg_members (room_id, user_id, state) values (r, auth.uid(), 'active') on conflict (room_id, user_id) do update set state = 'active';
  return r;
end $$;
create or replace function public.msg_lounge() returns uuid language plpgsql security definer set search_path = public as $$
declare r uuid;
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  select id into r from public.msg_rooms where kind = 'lounge' order by created_at limit 1;
  if r is null then raise exception 'The Lounge is closed'; end if;
  insert into public.msg_members (room_id, user_id, state) values (r, auth.uid(), 'active') on conflict (room_id, user_id) do update set state = 'active';
  return r;
end $$;
create or replace function public.msg_accept(p_room uuid, p_yes boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  update public.msg_members set state = case when p_yes then 'active' else 'left' end, read_at = now()
   where room_id = p_room and user_id = auth.uid() and state = 'request';
end $$;
create or replace function public.msg_leave(p_room uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update public.msg_members set state = 'left' where room_id = p_room and user_id = auth.uid();
  -- an owner who leaves hands the group to the longest-standing member
  update public.msg_rooms set owner = (select user_id from public.msg_members where room_id = p_room and state = 'active' order by joined_at limit 1)
   where id = p_room and kind = 'group' and owner = auth.uid();
  update public.msg_members set role = 'owner' where room_id = p_room and user_id = (select owner from public.msg_rooms where id = p_room) and state = 'active';
end $$;
create or replace function public.msg_kick(p_room uuid, p_user uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from public.msg_members where room_id = p_room and user_id = auth.uid() and state = 'active' and role in ('owner', 'admin')) and not public.msg_admin() then
    raise exception 'Only the owner or admins remove people'; end if;
  if p_user = (select owner from public.msg_rooms where id = p_room) then raise exception 'The owner can''t be removed'; end if;
  update public.msg_members set state = 'left', role = 'member' where room_id = p_room and user_id = p_user;
end $$;
create or replace function public.msg_room_set(p_room uuid, p_name text, p_emoji text, p_new_invite boolean) returns text language plpgsql security definer set search_path = public as $$
declare c text;
begin
  if not exists (select 1 from public.msg_members where room_id = p_room and user_id = auth.uid() and state = 'active' and role in ('owner', 'admin'))
     or not exists (select 1 from public.msg_rooms where id = p_room and kind = 'group') then raise exception 'Only the owner or admins change the group'; end if;
  if p_name is not null and (char_length(btrim(p_name)) not between 1 and 40 or not public.msg_clean(p_name)) then raise exception 'Pick another name'; end if;
  update public.msg_rooms set name = coalesce(btrim(p_name), name), emoji = coalesce(nullif(btrim(coalesce(p_emoji, '')), ''), emoji),
         invite = case when p_new_invite then substr(md5(gen_random_uuid()::text), 1, 10) else invite end
   where id = p_room returning invite into c;
  return c;
end $$;
create or replace function public.msg_role(p_room uuid, p_user uuid, p_admin boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if (select owner from public.msg_rooms where id = p_room) is distinct from auth.uid() then raise exception 'Only the owner picks admins'; end if;
  update public.msg_members set role = case when p_admin then 'admin' else 'member' end where room_id = p_room and user_id = p_user and role <> 'owner';
end $$;
create or replace function public.msg_mute(p_room uuid, p_on boolean) returns void language sql security definer set search_path = public as $$
  update public.msg_members set muted = p_on where room_id = p_room and user_id = auth.uid();
$$;
create or replace function public.msg_read(p_room uuid) returns void language sql security definer set search_path = public as $$
  update public.msg_members set read_at = now() where room_id = p_room and user_id = auth.uid();
$$;

-- ---- 6. messages --------------------------------------------------------------------------------------------------------------
create or replace function public.msg_send(p_room uuid, p_body text, p_slip jsonb, p_reply bigint) returns bigint language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); st text; k text; sl int; other uuid; id_ bigint; b text := nullif(btrim(coalesce(p_body, '')), '');
begin
  if not public.msg_ok() then raise exception 'Messages are 21+ only'; end if;
  select m.state, r.kind, r.slow into st, k, sl from public.msg_members m join public.msg_rooms r on r.id = m.room_id where m.room_id = p_room and m.user_id = me;
  if st is distinct from 'active' then raise exception 'Join the chat first'; end if;
  if b is null and p_slip is null then raise exception 'Type something'; end if;
  if b is not null and char_length(b) > 2000 then raise exception 'Keep it under 2,000 characters'; end if;
  if not public.msg_clean(b) then raise exception 'That word is not allowed here'; end if;
  if (select count(*) from public.msg_messages where user_id = me and created_at > now() - interval '1 minute') >= 20 then raise exception 'Slow down - 20 messages a minute'; end if;
  if k = 'lounge' and not public.msg_admin() and exists (select 1 from public.msg_messages where room_id = p_room and user_id = me and created_at > now() - make_interval(secs => greatest(sl, 10))) then
    raise exception 'The Lounge has a % second slowmode', greatest(sl, 10); end if;
  if k = 'dm' then
    select user_id into other from public.msg_members where room_id = p_room and user_id <> me;
    if public.msg_blocked(me, other) then raise exception 'You can''t message this person'; end if;
    -- until they accept, a request holds at most 3 messages (Discord holds requests the same way)
    if (select state from public.msg_members where room_id = p_room and user_id = other) = 'request'
       and (select count(*) from public.msg_messages where room_id = p_room and user_id = me) >= 3 then raise exception 'Wait for them to accept your request'; end if;
    if (select state from public.msg_members where room_id = p_room and user_id = other) = 'left' then raise exception 'They left this chat'; end if;
  end if;
  if p_reply is not null and not exists (select 1 from public.msg_messages where id = p_reply and room_id = p_room) then p_reply := null; end if;
  insert into public.msg_messages (room_id, user_id, body, slip, reply_to) values (p_room, me, b, p_slip, p_reply) returning id into id_;
  update public.msg_rooms set last_at = now() where id = p_room;
  update public.msg_members set read_at = now() where room_id = p_room and user_id = me;
  return id_;
end $$;
create or replace function public.msg_delete(p_msg bigint) returns void language plpgsql security definer set search_path = public as $$
begin
  update public.msg_messages set status = 'deleted', body = null, slip = null
   where id = p_msg and (user_id = auth.uid() or public.msg_admin()
        or exists (select 1 from public.msg_members mm where mm.room_id = msg_messages.room_id and mm.user_id = auth.uid() and mm.role in ('owner', 'admin') and mm.state = 'active'));
end $$;
create or replace function public.msg_react(p_msg bigint, p_emoji text) returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.msg_ok() or not exists (select 1 from public.msg_messages m where m.id = p_msg and public.msg_in(m.room_id)) then raise exception 'Not in this chat'; end if;
  if exists (select 1 from public.msg_reactions where message_id = p_msg and user_id = auth.uid() and emoji = p_emoji) then
    delete from public.msg_reactions where message_id = p_msg and user_id = auth.uid() and emoji = p_emoji;
  else insert into public.msg_reactions (message_id, user_id, emoji) values (p_msg, auth.uid(), p_emoji); end if;
end $$;
create or replace function public.msg_report(p_msg bigint, p_reason text) returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.msg_ok() or not exists (select 1 from public.msg_messages m where m.id = p_msg and public.msg_in(m.room_id)) then raise exception 'Not in this chat'; end if;
  insert into public.msg_reports (message_id, user_id, reason) values (p_msg, auth.uid(), left(p_reason, 200)) on conflict do nothing;
  if (select count(*) from public.msg_reports where message_id = p_msg) >= 3 then update public.msg_messages set status = 'hidden' where id = p_msg and status = 'ok'; end if;
end $$;

-- ---- 7. the inbox: one row per room, newest first, with the last message, unread count and who is in it --------------------------
create or replace function public.msg_inbox() returns table (room_id uuid, kind text, name text, emoji text, state text, muted boolean, role text,
  last_at timestamptz, last_body text, last_handle text, unread int, people jsonb, invite text) language sql stable security definer set search_path = public as $$
  select r.id, r.kind, r.name, r.emoji, m.state, m.muted, m.role, r.last_at,
         (select case when x.slip is not null and x.body is null then '🎟️ shared a slip' else left(x.body, 80) end from public.msg_messages x
           where x.room_id = r.id and x.status = 'ok' and not exists (select 1 from public.msg_blocks b where b.user_id = auth.uid() and b.blocked = x.user_id) order by x.id desc limit 1),
         (select p.handle from public.msg_messages x join public.feed_profiles p on p.user_id = x.user_id where x.room_id = r.id and x.status = 'ok' order by x.id desc limit 1),
         (select count(*)::int from public.msg_messages x where x.room_id = r.id and x.created_at > m.read_at and x.user_id <> auth.uid() and x.status = 'ok'),
         (select coalesce(jsonb_agg(jsonb_build_object('id', p.user_id, 'h', p.handle, 'e', p.emoji, 'c', p.color, 'bot', p.is_bot, 'role', o.role, 'st', o.state) order by o.joined_at), '[]'::jsonb)
            from public.msg_members o join public.feed_profiles p on p.user_id = o.user_id where o.room_id = r.id and o.state <> 'left' and (r.kind <> 'lounge' or o.user_id = auth.uid())),
         case when m.role in ('owner', 'admin') then r.invite end
    from public.msg_members m join public.msg_rooms r on r.id = m.room_id
   where m.user_id = auth.uid() and m.state in ('active', 'request') and public.msg_ok()
   order by r.last_at desc limit 200;
$$;
-- people search for New chat: handles only, never emails; the AI account and people who follow you come first
create or replace function public.msg_people(p_q text) returns table (id uuid, h text, e text, c smallint, bot boolean, follows_me boolean) language sql stable security definer set search_path = public as $$
  select p.user_id, p.handle, p.emoji, p.color, p.is_bot, exists (select 1 from public.feed_follows f where f.follower = p.user_id and f.followee = auth.uid())
    from public.feed_profiles p join public.msg_age a on a.user_id = p.user_id
   where public.msg_ok() and p.user_id <> auth.uid() and char_length(btrim(coalesce(p_q, ''))) >= 2 and p.handle ilike btrim(p_q) || '%'
     and not public.msg_blocked(auth.uid(), p.user_id)
   order by p.is_bot desc, 6 desc, p.handle limit 12;
$$;

-- ---- 8. grants ----------------------------------------------------------------------------------------------------------------
do $$ declare f text; begin
  foreach f in array array['msg_age_confirm()', 'msg_prefs_set(text)', 'msg_block(uuid,boolean)', 'msg_dm(uuid)', 'msg_group(text,text,uuid[])', 'msg_add(uuid,uuid)', 'msg_join(text)', 'msg_lounge()',
    'msg_accept(uuid,boolean)', 'msg_leave(uuid)', 'msg_kick(uuid,uuid)', 'msg_room_set(uuid,text,text,boolean)', 'msg_role(uuid,uuid,boolean)', 'msg_mute(uuid,boolean)', 'msg_read(uuid)',
    'msg_send(uuid,text,jsonb,bigint)', 'msg_delete(bigint)', 'msg_react(bigint,text)', 'msg_report(bigint,text)', 'msg_inbox()', 'msg_people(text)'] loop
    execute 'revoke all on function public.' || f || ' from public'; execute 'grant execute on function public.' || f || ' to authenticated'; end loop;
end $$;
grant execute on function public.msg_ok(), public.msg_in(uuid), public.msg_blocked(uuid, uuid), public.msg_admin(), public.msg_uid(text), public.msg_clean(text) to authenticated;

-- ---- 9. the owner, the Lounge, live updates ---------------------------------------------------------------------------------------
insert into public.feed_private (k, v) values ('owner_email', '__OWNER_EMAIL__') on conflict (k) do update set v = excluded.v;
insert into public.msg_rooms (kind, name, emoji, slow) select 'lounge', 'The Lounge', '🏈', 10 where not exists (select 1 from public.msg_rooms where kind = 'lounge');
-- new messages and reactions reach open chats as they happen (row-level security still decides who gets them)
do $$ begin
  begin alter publication supabase_realtime add table public.msg_messages; exception when duplicate_object then null; end;
  begin alter publication supabase_realtime add table public.msg_reactions; exception when duplicate_object then null; end;
end $$;

-- ---- 10. the owner's tools (run by hand in the SQL editor) -------------------------------------------------------------------------
-- reported messages, newest first:
--   select m.id, p.handle, m.body, m.status, count(r.*) as reports from public.msg_messages m join public.msg_reports r on r.message_id = m.id
--     left join public.feed_profiles p on p.user_id = m.user_id group by 1, 2, 3, 4 order by max(r.created_at) desc;
-- hide one:   update public.msg_messages set status = 'hidden' where id = <id>;
-- put back:   update public.msg_messages set status = 'ok' where id = <id>;
