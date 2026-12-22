#!/usr/bin/env bash
# Restore drill for .github/workflows/db-backup.yml: load <dir>/db.dump into the empty throw-away database <url> and check every
# table holds the number of rows counted at dump time (<dir>/counts.tsv). Exit 1 on any difference. Prints names and counts only.
#   db_restore_drill.sh <dir> <url>
set -euo pipefail
dir="$1"; export DST="$2"
PG_IMAGE="${PG_IMAGE:-postgres:17}"
# the drill empties its target first: only ever a throw-away database on this machine
case "$DST" in *@127.0.0.1:*|*@localhost:*) ;; *) echo "restore drill target must be a local throw-away database"; exit 1;; esac
pg() { if [ "${PG_LOCAL:-0}" = 1 ]; then "$@"; else
    docker run --rm -i --network host -u "$(id -u):$(id -g)" -e DST -e HOME=/tmp -v "$PWD:/w" -w /w "$PG_IMAGE" "$@"; fi; }
# what a Supabase database has that a bare Postgres lacks: its roles, and the extensions schema the tables' defaults may call
pg sh -c 'psql "$DST" -X -q -v ON_ERROR_STOP=1' <<'SQL'
do $$ declare r text; begin
  foreach r in array array['anon','authenticated','service_role','authenticator','supabase_admin','supabase_auth_admin',
                           'supabase_storage_admin','dashboard_user','supabase_read_only_user','supabase_realtime_admin','supabase_replication_admin'] loop
    if not exists (select 1 from pg_roles where rolname = r) then execute format('create role %I', r); end if;
  end loop; end $$;
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
create extension if not exists "uuid-ossp" with schema extensions;
drop schema if exists public cascade;
SQL
# pg_restore reports what it could not replay (a grant to a role or a call into an extension only Supabase has) and carries on;
# the row counts below are the test.
pg sh -c 'pg_restore --no-owner --dbname="$DST" "$0" 2>"$1" || true' "$dir/db.dump" "$dir/restore.err"
errs=$(grep -c '^pg_restore: error' "$dir/restore.err" || true)
echo "pg_restore finished: $errs statement(s) could not be replayed on a bare Postgres"
grep '^pg_restore: error' "$dir/restore.err" | sed -E 's/(.{160}).*/\1/' | sort | uniq -c | sort -rn | head -15 || true
# one count per dumped table; a table that did not come back prints nothing and shows up in the diff
awk -F'\t' '{split($1, p, "."); printf "select '"'"'%s'"'"', count(*) from \"%s\".\"%s\";\n", $1, p[1], substr($1, length(p[1]) + 2)}' "$dir/counts.tsv" > "$dir/drill.sql"
pg sh -c 'psql "$DST" -X -A -t -F "	" -f "$0" 2>/dev/null' "$dir/drill.sql" | sort > "$dir/restored.tsv" || true
rm -f "$dir/drill.sql"
if diff <(sort "$dir/counts.tsv") <(sort "$dir/restored.tsv") > "$dir/drill.diff"; then
  echo "RESTORE DRILL PASSED: $(wc -l < "$dir/counts.tsv") tables, $(awk -F'\t' '{s+=$2} END {print s}' "$dir/counts.tsv") rows came back"
  rm -f "$dir/restore.err" "$dir/restored.tsv" "$dir/drill.diff"
else
  echo "RESTORE DRILL FAILED: tables whose rows did not come back (< dumped, > restored):"; cat "$dir/drill.diff"; exit 1
fi
