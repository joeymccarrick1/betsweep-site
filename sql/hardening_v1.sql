-- BetSweep database tune-up v1 (2026-11-30). Safe to run more than once.
-- From the Supabase advisor report. No secrets, no data changes.
begin;

-- 1) Trigger functions should never be callable through the API.
--    (Triggers still fire: Postgres doesn't check EXECUTE when a trigger runs.)
revoke execute on function public.feed_post_guard()    from anon, authenticated, public;
revoke execute on function public.feed_profile_guard() from anon, authenticated, public;
revoke execute on function public.feed_report_hide()   from anon, authenticated, public;
revoke execute on function public.feed_rx_count()      from anon, authenticated, public;
revoke execute on function public.feed_tail_count()    from anon, authenticated, public;
revoke execute on function public.feed_tail_guard()    from anon, authenticated, public;
revoke execute on function public.feed_vote_count()    from anon, authenticated, public;

-- 2) Signed-in-only calls: signed-out visitors (anon) lose access.
--    The site only makes these calls after sign-in. msg_bot_send, feed_bot_post,
--    feed_grade and fd_quotes_dump keep anon (they check the secret inside);
--    link_hit, sweat_*, bs_is_admin and fd_quote_add are unchanged.
revoke execute on function public.feed_profile_me() from anon, public;
revoke execute on function public.feed_profile_set(text, integer, text) from anon, public;
revoke execute on function public.msg_accept(uuid, boolean) from anon, public;
revoke execute on function public.msg_add(uuid, uuid) from anon, public;
revoke execute on function public.msg_admin() from anon, public;
revoke execute on function public.msg_age_confirm() from anon, public;
revoke execute on function public.msg_block(uuid, boolean) from anon, public;
revoke execute on function public.msg_blocked(uuid, uuid) from anon, public;
revoke execute on function public.msg_delete(bigint) from anon, public;
revoke execute on function public.msg_dm(uuid) from anon, public;
revoke execute on function public.msg_group(text, text, uuid[]) from anon, public;
revoke execute on function public.msg_in(uuid) from anon, public;
revoke execute on function public.msg_inbox() from anon, public;
revoke execute on function public.msg_join(text) from anon, public;
revoke execute on function public.msg_kick(uuid, uuid) from anon, public;
revoke execute on function public.msg_leave(uuid) from anon, public;
revoke execute on function public.msg_lounge() from anon, public;
revoke execute on function public.msg_mute(uuid, boolean) from anon, public;
revoke execute on function public.msg_ok() from anon, public;
revoke execute on function public.msg_people(text) from anon, public;
revoke execute on function public.msg_prefs_set(text) from anon, public;
revoke execute on function public.msg_react(bigint, text) from anon, public;
revoke execute on function public.msg_read(uuid) from anon, public;
revoke execute on function public.msg_report(bigint, text) from anon, public;
revoke execute on function public.msg_role(uuid, uuid, boolean) from anon, public;
revoke execute on function public.msg_room_set(uuid, text, text, boolean) from anon, public;
revoke execute on function public.msg_send(uuid, text, jsonb, bigint) from anon, public;
revoke execute on function public.msg_uid(text) from anon, public;
-- keep signed-in users able to call them
grant execute on function public.feed_profile_me(), public.feed_profile_set(text, integer, text),
  public.msg_accept(uuid, boolean), public.msg_add(uuid, uuid), public.msg_admin(), public.msg_age_confirm(),
  public.msg_block(uuid, boolean), public.msg_blocked(uuid, uuid), public.msg_delete(bigint), public.msg_dm(uuid),
  public.msg_group(text, text, uuid[]), public.msg_in(uuid), public.msg_inbox(), public.msg_join(text),
  public.msg_kick(uuid, uuid), public.msg_leave(uuid), public.msg_lounge(), public.msg_mute(uuid, boolean),
  public.msg_ok(), public.msg_people(text), public.msg_prefs_set(text), public.msg_react(bigint, text),
  public.msg_read(uuid), public.msg_report(bigint, text), public.msg_role(uuid, uuid, boolean),
  public.msg_room_set(uuid, text, text, boolean), public.msg_send(uuid, text, jsonb, bigint), public.msg_uid(text)
  to authenticated;

-- 3) Pin search_path on four helper functions
alter function public.feed_clean(t text) set search_path = public, pg_temp;
alter function public.feed_handle(u uuid) set search_path = public, pg_temp;
alter function public.feed_take_guard() set search_path = public, pg_temp;
alter function public.msg_clean(t text) set search_path = public, pg_temp;

-- 4) Speed: check auth.uid() once per query instead of once per row (same rules)
alter policy "own rows" on public.user_state using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "read open" on public.feed_posts using (((status = 'open'::text) OR ((select auth.uid()) = user_id)));
alter policy "post own" on public.feed_posts with check ((((select auth.uid()) = user_id) AND (status = 'open'::text) AND (score = 0)));
alter policy "delete own" on public.feed_posts using (((select auth.uid()) = user_id));
alter policy "vote own" on public.feed_votes with check (((select auth.uid()) = user_id));
alter policy "unvote own" on public.feed_votes using (((select auth.uid()) = user_id));
alter policy "report own" on public.feed_reports with check (((select auth.uid()) = user_id));
alter policy "own subs" on public.push_subs using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "own rosters" on public.fantasy_rosters using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "own email" on public.email_prefs using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "own asks" on public.ask_log using (((select auth.uid()) = user_id));
alter policy "own picks" on public.beat_picks using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "tails read own" on public.sweat_tails using (((select auth.uid()) = user_id));
alter policy "tails in" on public.sweat_tails with check (((select auth.uid()) = user_id));
alter policy "tails out" on public.sweat_tails using (((select auth.uid()) = user_id));
alter policy "reacts read own" on public.sweat_reacts using (((select auth.uid()) = user_id));
alter policy "reacts in" on public.sweat_reacts with check ((((select auth.uid()) = user_id) AND (NOT (EXISTS ( SELECT 1
   FROM sweat_reacts r
  WHERE ((r.user_id = (select auth.uid())) AND (r.week = sweat_reacts.week) AND (r.leg = sweat_reacts.leg) AND (r.at > (now() - '00:00:10'::interval))))))));
alter policy "follow own" on public.feed_follows with check (((select auth.uid()) = follower));
alter policy "unfollow own" on public.feed_follows using (((select auth.uid()) = follower));
alter policy "tail own" on public.feed_tails with check (((select auth.uid()) = user_id));
alter policy "untail own" on public.feed_tails using (((select auth.uid()) = user_id));
alter policy "react own" on public.feed_reactions with check (((select auth.uid()) = user_id));
alter policy "change own reaction" on public.feed_reactions using (((select auth.uid()) = user_id)) with check (((select auth.uid()) = user_id));
alter policy "unreact own" on public.feed_reactions using (((select auth.uid()) = user_id));
alter policy "own blocks" on public.msg_blocks using ((user_id = (select auth.uid())));
alter policy "own age" on public.msg_age using ((user_id = (select auth.uid())));
alter policy "own prefs" on public.msg_prefs using ((user_id = (select auth.uid())));
alter policy "room messages" on public.msg_messages using ((msg_ok() AND msg_in(room_id) AND ((status = 'ok'::text) OR (user_id = (select auth.uid())) OR msg_admin()) AND (NOT (EXISTS ( SELECT 1
   FROM msg_blocks b
  WHERE ((b.user_id = (select auth.uid())) AND (b.blocked = msg_messages.user_id)))))));

commit;
