#!/usr/bin/env bash
# Database backup for .github/workflows/db-backup.yml. Two modes:
#   db_backup.sh <dir>          dump the database named by $SUPABASE_DB_URL into <dir>
#   db_backup.sh --save <dir>   save <dir>'s dump to the orphan branch db-backup of the private repository $REPO, newest $KEEP kept
# Prints table names and row counts only: never a row, never the connection string.
set -euo pipefail
PG_IMAGE="${PG_IMAGE:-postgres:17}"          # must not be older than the database's Postgres (17)
SCHEMAS="${SCHEMAS:-public auth}"
pg() {                                         # run a Postgres 17 client tool; PG_LOCAL=1 uses the tools on PATH (tests)
  if [ "${PG_LOCAL:-0}" = 1 ]; then "$@"; else
    docker run --rm -i --network host -u "$(id -u):$(id -g)" -e PGCONNECT_TIMEOUT=30 -e SRC -e HOME=/tmp -v "$PWD:/w" -w /w "$PG_IMAGE" "$@"; fi
}

if [ "${1:-}" = "--save" ]; then
  dir="$2"; : "${REPO:?vars.ENGINE_REPO is not set: refusing to save a database dump anywhere else}"; : "${TOKEN:?no ENGINE_TOKEN secret}"
  KEEP="${KEEP:-14}"
  priv=$(curl -fsS -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" "https://api.github.com/repos/$REPO" \
         | python3 -c "import json,sys; print(json.load(sys.stdin).get('private'))")
  [ "$priv" = "True" ] || { echo "target repository is not private (answer: $priv): refusing to save"; exit 1; }
  url="https://x-access-token:$TOKEN@github.com/$REPO.git"
  rm -rf keep && mkdir keep
  if git clone -q --depth 1 --single-branch -b db-backup "$url" old 2>/dev/null; then
    find old -maxdepth 1 -type d -name '20*' -exec cp -r {} keep/ \; ; rm -rf old
  fi
  stamp=$(cat "$dir/STAMP"); rm -rf "keep/$stamp"; mkdir "keep/$stamp"
  cp "$dir"/db.dump "$dir"/cron_jobs.csv "$dir"/counts.tsv "$dir"/STAMP "keep/$stamp/"
  cp "$(dirname "$0")/db_restore.md" keep/RESTORE.md
  cd keep
  ls -d 20* | sort -r | tail -n +"$((KEEP + 1))" | xargs -r rm -rf
  echo "nights kept: $(ls -d 20* | wc -l) (newest $(ls -d 20* | sort | tail -1))"
  git init -q -b db-backup && git config user.name BetSweep && git config user.email support@betsweep.co
  git add -A && git commit -qm "Database backup $stamp (restore drill passed)"
  git push -qf "$url" db-backup 2>&1 | sed "s#$TOKEN#***#g"
  echo "saved to $REPO, branch db-backup"
  exit 0
fi

dir="$1"; export SRC="${SUPABASE_DB_URL:?no SUPABASE_DB_URL}"
mkdir -p "$dir"; date -u +%Y-%m-%dT%H%MZ > "$dir/STAMP"
args=(); for s in $SCHEMAS; do args+=(--schema="$s"); done
# custom format: one compressed file, restorable whole or table by table with pg_restore
pg sh -c 'pg_dump "$SRC" --format=custom --no-owner "$@" --file="$0"' "$dir/db.dump" "${args[@]}"
# rows per table at dump time, for the restore drill (exact counts)
list=$(echo "$SCHEMAS" | sed "s/[^ ]*/'&'/g; s/ /,/g")
pg sh -c 'psql "$SRC" -X -A -t -F "	" -v ON_ERROR_STOP=1 -c "$0"' \
  "select format('select %L, count(*) from %I.%I', schemaname || '.' || tablename, schemaname, tablename) from pg_tables where schemaname in ($list) order by 1" \
  > "$dir/count_queries.sql"
[ -s "$dir/count_queries.sql" ] || { echo "no tables found in: $SCHEMAS"; exit 1; }
sed 's/$/;/' "$dir/count_queries.sql" > "$dir/cq.sql"
pg sh -c 'psql "$SRC" -X -A -t -F "	" -v ON_ERROR_STOP=1 -f "$0"' "$dir/cq.sql" | sort > "$dir/counts.tsv"
# the timed jobs (pg_cron) live outside those schemas; their commands hold secrets, so this file is private like the dump
pg sh -c 'psql "$SRC" -X -v ON_ERROR_STOP=1 -c "\copy (select jobname, schedule, command, active from cron.job order by jobname) to stdout csv header"' \
  > "$dir/cron_jobs.csv" 2>/dev/null || { echo "jobname,schedule,command,active" > "$dir/cron_jobs.csv"; echo "note: no pg_cron jobs read"; }
rm -f "$dir/cq.sql" "$dir/count_queries.sql"
echo "dumped $(wc -l < "$dir/counts.tsv") tables, $(awk -F'\t' '{s+=$2} END {print s}' "$dir/counts.tsv") rows, $(($(wc -l < "$dir/cron_jobs.csv") - 1)) timed jobs, $(du -h "$dir/db.dump" | cut -f1) on disk"
