-- Social posts: 1 to 25 legs (owner 12/4 9:37 AM: a 19-leg slip would not post - "Social posts take 1 to 25 legs").
-- The page has allowed 25 since 10/31 (social.py) and the 10/31 social.sql carried this same change, but the database still checks 1 to 15
-- (feed_posts_legs_check). Widening a check: every existing post already passes, nothing else changes. Run once in the SQL editor.
alter table public.feed_posts drop constraint if exists feed_posts_legs_check;
alter table public.feed_posts add constraint feed_posts_legs_check check (jsonb_typeof(legs) = 'array' and jsonb_array_length(legs) between 1 and 25);
