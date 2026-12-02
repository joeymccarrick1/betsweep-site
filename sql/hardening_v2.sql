-- BetSweep database tune-up v2 (2026-12-01). Safe to run more than once. No secrets, no data changes.
-- Run in the Supabase SQL editor (Project > SQL editor > New query > paste > Run).
--
-- link_hit(c) counts a tap on a short link or a promo link. Anyone can call it, signed in or not (that is on purpose), and until now it
-- stored whatever text it was handed: a script could fill the table with millions of made-up codes. Nobody has - on 12/1 the table held
-- 64 codes, the longest 6 characters - so this only closes the door:
--   1. a code must look like a code (letters, digits, dash or underscore, at most 16 characters);
--   2. once the table holds 20,000 codes no NEW code is added (codes already there keep counting).
create or replace function public.link_hit(c text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if c is null or c !~ '^[A-Za-z0-9_-]{1,16}$' then return; end if;
  update public.link_hits set hits = hits + 1, last_hit = now() where code = c;
  if found then return; end if;
  if (select count(*) from public.link_hits) >= 20000 then return; end if;
  insert into public.link_hits (code, hits, last_hit) values (c, 1, now())
  on conflict (code) do update set hits = public.link_hits.hits + 1, last_hit = now();
end $$;
revoke all on function public.link_hit(text) from public;
grant execute on function public.link_hit(text) to anon, authenticated;
