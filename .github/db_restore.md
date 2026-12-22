# Restoring the BetSweep database

Each dated folder on this branch is one night's backup, saved only after it passed a restore drill
(loaded into an empty Postgres 17 and every table's row count checked). Newest 14 nights are kept.

| File | What it is |
| --- | --- |
| `db.dump` | `pg_dump` custom format of the `public` and `auth` schemas: structure and rows |
| `counts.tsv` | rows per table at dump time |
| `cron_jobs.csv` | the timed jobs (pg_cron): name, schedule, command. The commands hold secrets. |

You need `pg_restore` 17 or newer and the database connection string (Supabase > Connect > Session pooler).

## One table lost or damaged (project still exists)

    pg_restore --data-only --table=<table> --schema=public --dbname="$DB_URL" db.dump

Empty the table first if its rows are wrong rather than missing.

## Whole project lost: rebuild in a new Supabase project

1. Create the project (Postgres 17). Turn on the extensions pg_cron and pg_net (Database > Extensions).
2. Structure and rows of the site's own tables, functions and policies:

       pg_restore --no-owner --schema=public --dbname="$DB_URL" db.dump

3. Accounts. A new project already has empty auth tables, so load rows only:

       pg_restore --data-only --schema=auth --disable-triggers --dbname="$DB_URL" db.dump

   If a table's columns differ in the new project, restore `auth.users` and `auth.identities` first:
   `--table=users --table=identities`. People sign in by e-mail code, so those two are what matter.
4. Timed jobs: for each row of `cron_jobs.csv` run `select cron.schedule('<jobname>', '<schedule>', $$<command>$$);`
   in the SQL editor.
5. By hand, because they live outside the database dump: deploy the `slip-alerts` function and its secrets,
   the sign-in e-mail template and sender (Authentication > Emails), and the site URL / redirect list.
6. Put the new project URL and anon key in the engine's `account.py`, rebuild, and update the GitHub
   secret `SUPABASE_DB_URL`.
7. Compare `select count(*)` on a few tables with `counts.tsv`.
