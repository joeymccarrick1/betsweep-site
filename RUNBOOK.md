# BetSweep rebuild runbook

You are rebuilding the BetSweep site and boards for the NFL fantasy/betting model in the Google Sheet "Fantasy Projection Model 2026" (spreadsheet ID 1Tmt5vp--RhvErt6ZGm6vIje7hcrf-aFXovpRrUjENI8). Nobody is watching; work unattended, never invent data, never guess at a missing stat, and verify every write you make. Everything you need is self-contained: the generator bundle lives inside the boards artifact itself (this file is gen/RUNBOOK.md in that bundle).

## OUTPUTS
All exist already; always update in place, never create new ones except the weekly receipt on Tuesdays.
- Public site: https://betsweep.co, deployed by GitHub Pages from the repo joeymccarrick1/betsweep-site (branch main, root). This is the primary output. Pages: / (landing page), /boards/ (matchup boards), /build/ (parlay builder + img/preview.png), /team/ (Fantasy - formerly My Team: Sleeper league import or hand-built roster, graded by the model; /fantasy/ is a redirect to it), /firsttd/ (First Touchdown Scorer: the model's first-TD probability per player, fair odds, FanDuel price and edge), /dfs/ (DFS lineup builder: DraftKings/FanDuel player-list import, classic and single-game MVP/Captain contests, model projections in site scoring, cap optimizer), /receipts/ (index), /receipts/week<W>/, /season/. The repo also holds a posts/ folder the owner uploads pictures into by hand; the landing page shows the newest six. build_site.py generates every page, the site-wide menu, og.png (link preview), wordmark.png / wordmark-ink.png and favicon.png.
- claude.ai artifacts (boards RTTqiN3sdMHGgojimQ9hZv, builder FQVqm3BhG4BfMPd63tRQRa, Fantasy EbpLXvGQWy6MoybbFsjxNY, First TD EKtgfWz91Q8ckuPuxfmak4, DFS W4L5R482imAeJhDxUHDMPF, season A7tt7rCuMgVvwSqBm9A7Pv): archives since 11/5 - not refreshed, not read (Step 7 retired; the generators come from git in Step 1).
- Weekly receipts: built on Tuesdays into /receipts/week<W-1>/ on the site (see step 5) and logged in the sheet tab 'AUTO - Boards Archive' with that URL.
- Sheet tab 'AUTO - Snap Trends' (model input: snap-share trends from nflverse; the projection tabs read its column J). Refreshed every run in step 2b.

## STEP 1 — Get the generators (one git clone; changed 11/5)
**Where the engine lives (11/24): the PRIVATE repo joeymccarrick1/betsweep-site-archive holds `gen-overrides`, `sheet-mirror` and `promo-drafts`. The public site repo joeymccarrick1/betsweep-site holds only the live site (`main`) and `feeds`. Every clone of those three branches below uses the archive address. If a clone of the archive is refused (private repo not attached to this session), attach it (add the repository joeymccarrick1/betsweep-site-archive to the session) and retry once; if it is still refused, write the dev-log row saying so and stop - never build from the old public copies, they are frozen at 11/24 and will be deleted.**

`git clone -q --depth 1 --branch gen-overrides https://github.com/joeymccarrick1/betsweep-site-archive.git gen && cd gen` - that folder is your work folder: every generator script, template.html, assets/ (self-hosted fonts + html2canvas), this RUNBOOK, PROMO_DESK.md, push/ (reference copies of the Supabase function and SQL - not run) and research/. Print "generators: gen-overrides <short sha>" (`git rev-parse --short HEAD`). Nothing is fetched from the claude.ai artifact any more: the bundle at https://claude.ai/artifact/RTTqiN3sdMHGgojimQ9hZv is an archive (its gen/ copies stop at 11/5), and Step 1a (overrides on top of the bundle) is gone because the branch is the source. If the clone fails, retry once after 30 seconds; if it still fails, write the dev-log row saying so and stop - do not build from an older copy.

## STEP 2 — Sheets read for all inputs
Mirror first (11/3, owner: "the rebuild is expensive for what changes"): `git clone -q --depth 1 --branch sheet-mirror https://github.com/joeymccarrick1/betsweep-site-archive.git sm` (the site repo's .github/sheets_pull.py pushes the ranges below as in/*.json + games.csv every 30 minutes once the owner's SHEETS_SA_JSON secret exists). If the clone succeeds and sm/in/MIRROR.json's "pulled" stamp is under 25 minutes old: `cp sm/in/*.json sm/in/games.csv in/`, print the stamp in the summary ("inputs from sheet-mirror <stamp>") and SKIP the three connector calls below - go straight to the weather paragraph. Tabs this run writes to and re-reads later (Weekly Availability, Game Weather, Boards Archive, PROMO - Promoted Bets, Snap Trends) are still re-read with get_values after the write as their steps say. If the stamp is stale (GitHub runs the 5,35 schedule only about once an hour under load - the 11/5 morning rebuild found a 77-minute-old pull), refresh it yourself first: in the site clone (Step 6a; the repo is attached, so `gh` is signed in) run `gh workflow run sheet-mirror.yml --ref main`, wait 60 seconds, then poll `gh run list --workflow=sheet-mirror.yml --limit 1` every 30 seconds until it shows "completed success" (normally 2-3 minutes; give up after 6), delete sm/ and clone the branch again - the stamp is now minutes old, so copy and skip the connector calls. Only if the branch is missing, `gh` is refused, or the run does not complete, read through the connector as before and say "mirror stale/missing" in the summary.
Call mcp__Google_Sheets__get_spreadsheet with includeGridData=true, fields=["sheets.properties.title","sheets.data.startRow","sheets.data.startColumn","sheets.data.rowData.values.formattedValue"], and these ranges, split into THREE calls because one call is too large for the connector:
- (call A) 'AUTO - QB Projections'!A1:AS300, 'AUTO - RB Projections'!A1:BD300, 'AUTO - WR Projections'!A1:AV300, 'AUTO - TE Projections'!A1:AR250
- (call B) 'V2 - Leg Board'!A4:R1604, 'AUTO - First TD Odds'!A1:L1200, 'AUTO - FanDuel Links'!A1:J6000, 'AUTO - FanDuel Game Lines'!A1:K8000 (the tab passed 3,500 rows by Week 9 - a 3000-row read dropped the latest pulls; grow this with the tab)
- (call C) '2026 Matchup Boards'!A1:Q560, 'AUTO - Defensive Stat Matchup Ranks'!A1:P68, 'AUTO - Game Weather'!A3:P40, 'AUTO - Weekly Availability'!A1:M300, 'V2 - Game Scripts'!A4:K20, 'V2 - Best Legs'!A6:K60, 'AUTO - Script Multipliers'!A1:H23, 'AUTO - Boards Archive'!A1:F60, 'V2 - Boards Results Feed'!A1:AG1200, 'V2 - Boards Results Feed'!AJ1:BK3000 (the whole tab, 3,000 rows: Week 6 alone had 1,698 graded legs, so a 1500-row read silently truncated the receipt's leg tiles), 'V2 - Weekly Scorecard'!A1:K200, 'V2 - FanDuel Leg Snapshots'!A1:AB20000 (the whole tab - at ~1,700 frozen legs a week a 6000-row read would have silently dropped legs from the season page and home track record from about Week 9; if the snapshot tasks grow the tab past 20,000 rows, grow this range with it, and if the connector says the call is too large give this range its own call), 'AUTO - SGP Correlations'!A1:C80, 'AUTO - Game Day Status'!A1:F200, 'AUTO - Player Game Log'!A1:X6000, 'AUTO - Kicker Projections'!A1:P100, 'AUTO - DST Projections'!A1:M50, 'V1 - Eligible Fantasy Projections'!A1:I650, 'AUTO - Snap Trends'!A1:J700, 'V2 - First TD Board'!A3:P700, 'AUTO - Settings'!A1:B300, 'AUTO - Model Calls Archive'!A1:AQ2000, 'PROMO - Promoted Bets'!A1:N100, 'AUTO - Book Odds'!A1:L15000 (the whole tab - 7,600+ prop rows plus the gl| game-line rows on 10/22, so a 6000-row read would silently drop the later games and the game lines; DraftKings + Hard Rock rungs written by FanDuelOdds.gs v2026-10-22; if missing write in/bookodds.json as {"values": []} and the builder simply shows no other-book prices), 'AUTO - Market Values'!A1:J1000 (FantasyCalc values written by the sheet's MarketValues.gs; if the tab is missing or empty, write in/market.json as {"values": []} and the trade calculator builds unblended), 'AUTO - WR CB Matchups'!A1:AT2500 (Mike Clay / ESPN WR-CB cheatsheet rows the owner loads each week - Week 7 from screenshots on 10/21; flags.py reads the current week's rows for the Coverage flag; if missing write in/wrcb.json as {"values": []} and no coverage flags are produced), 'AUTO - FanDuel Unders'!A1:L1500 (FanDuel main-line unders written by FanDuelOdds.gs v2026-10-27; build_builder.py prices them; if missing write in/unders.json as {"values": []}), 'V2 - Unders Snapshots'!A1:L20000 (in/undersnaps.json; add "V2 - Unders Snapshots": "undersnaps.json" to prep.py's BY_TITLE if the bundle's prep.py lacks it - write the file by hand from the range result; if the tab is empty write {"values": [[]]}), 'V2 - Model Best Picks'!A1:O20000 (in/bestpicks.json via prep.py; columns M-O DK / HR / consensus implied % since 11/3; 7,200+ rows by Week 9 - the tier is frozen before every kickoff, so a 6000-row read silently dropped Week 8's later freezes from the Model's Best grades; grow with the tab), 'V2 - Closing Lines'!A1:J20000 (FanDuel's last pre-kickoff price per week + line, kept by the sheet's ClosingLines.gs every 30 min - copy at gen/ClosingLines.gs.txt; build_season.py's CLV card; if missing write in/closing.json as {"values": []}), 'AUTO - Market Team Points'!A1:Z33 (FanDuel-implied team points that feed 'V2 - Game Scripts'; confidence.py reads the formula column; if missing write in/teammkt.json as {"values": []}), 'AUTO - Confidence Archive'!A1:R3000 (game confidence grades frozen before kickoff, appended in step 2c; graded on the season page; if the tab is empty or missing write in/confarc.json as {"values": []}), 'AUTO - DK Salaries'!A1:L1500 (DraftKings main-slate player list written every 3 hours by the sheet's DKSalaries.gs - copy at gen/DKSalaries.gs.txt; build_dfs.py builds it into the DFS page so DraftKings salaries load with no import; if the tab is missing or empty write in/dksal.json as {"values": []} and the DFS page simply asks for a file as before)

If a call still reports the message is too large, split it further; prep assigns files by sheet title, so order does not matter. Each result is written to a file on disk; note the paths. Run python3 prep.py <file> on each — it writes in/*.json by sheet title (the two Results Feed ranges are split by startColumn) and downloads the nflverse schedule to in/games.csv (https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv; if the download fails, retry once with curl, then stop and report). Confirm prep printed a row count for every range across the three runs; a missing file means a range or tab name is wrong — stop and report rather than building from partial data (links.json, ftdodds.json or gamelines.json having only its header row is fine - the parlay builder then prices moneyline/spread/total legs off the nflverse consensus line instead of FanDuel; rows with Market 'Alt Spread' / 'Alt Total' are FanDuel's alternate lines and feed the builder's 'Alt game lines' panel: it just means FanDuel betslip IDs / first-TD prices have not been pulled this week).

Weather (added 11/1, every run, after prep): the sheet's 'AUTO - Game Weather' rows were pairing last week's venues with this week's matchups (Week 8 read ATL-TB as a roofed game in Atlanta), so flags.py dropped most games' forecasts. In the site clone run `git fetch -q origin feeds`, then `python3 weather_feed.py <clone> <WEEK>`. On "weather feed: N games ..." it has replaced in/weather.json; then mcp__Google_Sheets__batch_clear_values 'AUTO - Game Weather'!A4:P40 and update_values with out/weather_values.json, so the sheet matches. On "kept the sheet's weather" carry on and say so in the summary. Never edit rows 1-3 of that tab.

## STEP 2a — Trades and injuries (every run, before building)
The projection tabs take each player's team from his most recent game log, so a traded player stays on his old team until he plays for the new one. Check for trades every run: download https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/roster_weekly_2026.csv, take the rows for the current week with status ACT and position QB/RB/WR/TE, and compare each model player's team (column B of the four projection tabs, in/proj_*.json) with the roster team (LAR = LA). For every ACT player whose roster team differs from the model team, confirm the trade/signing with one web search, then append a row to the sheet tab 'AUTO - Team Overrides' (Player | New Team | Effective Week | Source | Note | Added) — the Team column in all four projection tabs reads that tab first (row must use the model's exact player name). Ignore DEV/practice-squad and CUT rows (they are not model starters). Then refresh injuries: download https://github.com/nflverse/nflverse-data/releases/download/injuries/injuries_2026.csv (current week rows) and the official reports/news; in 'AUTO - Weekly Availability' set E = OUT only for players officially ruled out, on IR/PUP/reserve, or listed Out/Doubtful on the final report; set E = QUESTIONABLE for Questionable designations and for DNP players without a designation yet; name the source and date in K/L and the practice status in M; keep the model's exact player name in B and his model team in C (a row with the wrong team does not match). Never invent a status. A row whose J starts with "OWNER" is the owner's own call - read the OWNER rule in Step 2a-ii before touching it (only an official designation or a completed roster move replaces it, never a report). Replacement starters: when a starting QB is ruled out and the man who will start has NO 2026 game log (he is not on 'AUTO - QB Projections'), add one more Weekly Availability row for him: B his name as FanDuel spells it, C team, D QB, E CLEARED, G = STARTER, H = the ruled-out starter's name, J a one-line reason with the source - the site then shows him on the team's fill-in QB projection, flagged FILL-IN STARTER, and prices his FanDuel lines with a risk flag (fillin.py). If you added overrides or availability rows, wait 30 seconds and re-read the projection tabs, Leg Board, First TD Board and Weekly Availability (prep.py on each) before Step 3.

Availability reach check (11/10): after the injury refresh and the trade check run `python3 avail_check.py` (needs in/avail.json and in/proj_*.json as just read). The four projection tabs read a status with week + NAME + TEAM + POSITION together (QB!AD, RB!AB, WR!Z, TE!X) - that is what keeps two players who share a name apart - so a row whose team or position is not what the projection tab has for the player (a trade the game log has not caught up with, LAR for LA, a tight end entered as WR) matches nothing, and the player projects as healthy with no warning. The script prints "IGNORED BY THE SHEET: <player> (<team> <pos>) <status> - the projection tab has him as ..." for each such row: fix that row in 'AUTO - Weekly Availability' (the team code and position exactly as his projection tab has them), re-read the tab into in/avail.json and run it again until it ends "..., 0 ignored". Players on no projection tab are listed on their own line and need nothing. `python3 avail_check.py --selftest` covers the cases. On 11/10 all 84 Week 10 rows reached the model.

Owner notes (added 11/1): after the injury refresh, read the owner's player-page notes. In the site clone (Step 6a) run `git pull -q origin main`, then `python3 risk_notes.py <clone>/data/risk-notes.json <WEEK>` (prints "risk notes: N this week ..."). It writes in/risk_notes.json (flags.py turns HURT / LIMITED into a 'bad' flag, STARTING / ROLE_UP into a 'good' flag) and out/risk_notes_avail.json: the 'AUTO - Weekly Availability' rows to add. Append each row; if that player already has a row for this week, change only its E (to OUT) and J/K instead of appending. An official Out always stands; a note never clears an official status. If data/risk-notes.json is missing or empty, print "risk notes: none" and carry on. Count these rows in the "wait 30 seconds and re-read" rule above.

## STEP 2a-ii — Context desk (added 11/4, every run, right after the injury refresh and the owner notes, BEFORE Step 2b)
The owner (11/4): "I wish you'd take news into account when making projections" (Emanuel Wilson stayed the model's RB1 after Charbonnet and Price came back). Seven scripts read the public `feeds` branch of the site repo (.github/feeds.py mirrors ESPN/RotoWire/CBS/Yahoo/PFT news, ESPN team injury pages, ESPN depth charts, Sleeper + ESPN projections, in-game box scores) plus nflverse, and write `in/ctx_*.json` (flags.py reads every one: player notes become flags on his legs and player page, game notes go on the game card's collapsible "Context" line) and PROPOSED availability rows. Run them in this order; each prints a one-line summary for the run log. None of them writes to the sheet - you do, with judgment, per the rules below. The sandbox cannot reach raw.githubusercontent.com, so each script falls back to `git fetch origin feeds` in /home/claude/betsweep-site (the Step 6 clone must exist first - clone it before this step if it does not).
1. `python3 news_desk.py <WEEK>` - player news -> flags (News: out / limited / role up / role down / back / trade; Trending), `out/news_rows.json` = proposed 'AUTO - Weekly Availability' rows, `in/trending.json`, `out/trending_w<W>.json`.
2. `python3 depth_check.py <WEEK>` - ESPN depth charts vs the model's roles -> flags (Depth chart: demoted / promoted / starter), `out/depth_rows.json` = proposed Forced Role rows.
3. `python3 def_inj.py <WEEK>` - defenders on the injury report vs Clay's primary corners -> the receiver's Coverage flag becomes "Corner out" (good) / "Corner questionable" (watch); defensive report lines on the game card.
4. `python3 stakes.py <WEEK>` - standings, division game, short week / off a bye, primetime, body clock, neutral site, indoors, referee crew (when nflverse has the assignment) -> game card context; from Week 16 "Resting risk" when a team has clinched.
5. `python3 role_rising.py <WEEK>` - nflverse snap shares: "Role rising" / "Role up" (good) and "Snaps falling" (watch) for RB/WR/TE.
6. `python3 consensus.py <WEEK>` - model vs Sleeper + ESPN projections -> "Model disagrees with consensus" (watch, we are far below) / "Model above consensus" (info); `out/consensus_w<W>.json` kept on the site for the Tuesday grade.
Applying the proposed rows (news_rows.json, depth_rows.json) to 'AUTO - Weekly Availability' (append at the first empty row; same 13 columns; "wait 30 seconds and re-read" rule applies):
- An OFFICIAL status always wins: if the player already has a row this week with E filled, do not touch E. If his row exists with E empty, only fill G (Forced Role) when the proposal is a Forced Role and G is empty.
- (audit 11/10) A row whose reason (J) starts with "NEWS DESK:" is the desk's own earlier read, not an official status. When a later proposal for the same player is MORE severe (QUESTIONABLE -> OUT), overwrite E, J, K, L on that row with the new proposal and say so in the run log - Josh Jacobs sat at QUESTIONABLE ("exits game with hand injury") a day after "needs surgery on fractured finger, out up to 3 weeks"; the old rule ("E filled, do not touch") kept him there. Never downgrade this way (OUT -> QUESTIONABLE needs an official report or the owner), and a row that says the hold is deliberate ("IR not yet official - entered QUESTIONABLE until the team confirms") moves only when the new headline is that confirmation or a stated absence ("will miss several weeks").
- (audit 11/10) What news_desk.py does by itself since 11/10, so you do not have to catch it by eye: weekly statuses and role plans published before the team's last kickoff are dropped (they were about a game already played - on the Tuesday 11/10 morning build "won't play in Week 9" items became 15 proposed rows and 28 flags for Week 10; it prints how many it dropped); an in-game exit from the game just played is a "News: left last game" watch flag, never OUT; ESPN team-report lines use ESPN's own status (an IR player "hopeful to return" is OUT, not "back / practising"); "activated off injured reserve", "attorneys released a statement", "inactive lists released", "released then re-signed" are not absences; "week-to-week" from before the last game proposes QUESTIONABLE, not OUT. `python3 news_desk.py --selftest` runs those wording cases (16/16) - run it after any edit to the buckets. A proposal that still quotes last week's game is a bug: skip the row and put the headline in the run log.
- (owner 11/10: "Jacobs, Puka, Stevenson are all questionable") A row whose reason (J) starts with "OWNER" is the owner's own call. Never change its E, J or K from a news or depth proposal, whatever the headline says; news_desk.py reads these rows, proposes nothing against them, puts the owner's status on the player's news flag and prints "owner status held - <player> stays <status>" - copy those lines into the run log. Only an OFFICIAL status replaces an owner row: the team's own game-status designation on the final injury report (Step 2a's nflverse refresh), the inactives list, or a completed roster move (the player's nflverse roster status for the week is RES / reserve, i.e. he IS on injured reserve - "expected to", "likely to" or "will miss" from a reporter is not official, and neither is ESPN's own Out / Doubtful tag before the final report). Then write the official status, keep the owner's text at the end of J ("was OWNER 11/10: questionable"), and say so in the summary so he sees it. When the owner gives a status in chat, write it this way: E = his status, J = "OWNER <date>: <status>. <what the reports say, with the source>", K = "owner in chat <date time>".
- OUT only from "ruled out / placed on IR / season-ending / suspended" wording (news_desk already restricts it) - read the quoted headline; if it is about LAST week's game ("rest of Sunday's game") or about a different player with the same surname, skip it.
- QUESTIONABLE rows: append when the tab has no row for him; put the practice word in M. These are what Step 2a's nflverse refresh would add on Friday anyway - this just gets them in on Wednesday/Thursday.
- Forced Role rows from depth_check: append when he has no Forced Role and no OUT this week. Never set OUT from a depth chart (the owner's role-loss call is his - 11/4 Wilson is the precedent: healthy but zero role -> OUT with "role loss, not an injury" in J).
- QB1 proposals: confirm the team's current QB1 row is not contradicting it (two QB1s for one team = read the news again; the later-dated item wins).
- Every row you append cites the script's source text (J = "NEWS DESK: <headline>" / "DEPTH CHART: ..."; K = source + link). Count the rows in the summary ("context desk: N news rows, M depth rows, trending top: ...").
- (11/17) The official report beats a desk row. After the rows above are applied and the tab is re-read into in/avail.json, run `python3 availfix.py`. For every "NEWS DESK:" row that still says QUESTIONABLE it reads the team's official report (nflverse injuries) and prints `[availfix] <player> (<team>) QUESTIONABLE -> CLEARED: ...` (no game status on the final report, or not on the report at all) or `-> OUT: ...` (Out / Doubtful on the final report). It corrects in/avail.json itself and writes out/avail_fixes.json: write each item of its "updates" to the sheet with update_values (the range is E:L of that row; the nulls leave F:I and K as they are), re-read the tab, and run it again - it should end "0 corrected". A `held:` line is a player who is off the report but may be on injured reserve (the roster or ESPN says so, or neither could be read): read the news for him and set OUT, or leave the row. It never touches an OWNER row, a row the injury refresh wrote, or an OUT. Put "availfix: N corrected (names), M held" in the summary. The hourly rebuild runs the same correction on its own copy every time, so the site is right even before a session fixes the sheet.
Then re-read 'AUTO - Weekly Availability'!A1:M440 -> prep.py (avail.json) so the builds see the new rows. The summary's Step 2 line gets: "context desk: news X notes / Y rows applied; depth Z rows; corners affected N; consensus below/above a/b".
Tuesday (after grading, with the other Step 5 checks): `python3 context_grade.py <GRADED WEEK>` -> research/context_grade_w<W>.txt: (1) consensus disagreements - who was closer, by side and stat; (2) trending top-20 fade test (hit vs implied). Put the block in the dev-log row. Rules: "Trending" becomes a watch flag + under-side nudge only after two graded weeks of trending legs 3+ pts under implied; "below consensus" losing two weeks running means our under-projections are stale inputs -> look at what the news desk missed, do not change the projection formulas from this.

## STEP 2b — Refresh snap-share trends
The model's snap-decline adjustment reads this tab. Run: python3 build_snaps.py → "wrote out/snaps_values.json: N rows for week W (D SNAPS DOWN, U SNAPS UP); matched to model names: M" (N is normally 350–450; if the nflverse download fails and there is no cached file the script exits with an error — then skip this step, keep the tab as it is, and say so in the summary). Then: (i) mcp__Google_Sheets__batch_clear_values on 'AUTO - Snap Trends'!A2:I700 (ONLY columns A–I; never touch J2, which holds the factor ARRAYFORMULA, nor J:L otherwise); (ii) update_values with the "range" and "values" from out/snaps_values.json, then update_values with the "range" ('AUTO - Snap Trends'!M2:M700) and "values" from out/snaps_return.json (column M = RETURN for first-games-back players; the J factor multiplies them by 'AUTO - Settings'!B278 - write the whole M2:M700 so last week's markers are cleared; the script also prints "first games back (column M = RETURN ...): N players: names" - put N and the names in the summary); (iii) read out/snaps_meta.txt and write K2 = the week number and L2 = the L2 text; (iv) read back 'AUTO - Snap Trends'!A2:J12 and confirm column J shows numbers (1 or a factor below 1), not errors. STRENGTH OF SCHEDULE (2026-10-29, every run, right after the snap tab): python3 build_sos.py -> "sheet one-sided weights found for 5 of 5 stats ..." then "wrote out/sos_values.json: N players for week W; multipliers a-b (mean m); below 0.95: x, above 1.05: y" (N ~ 500, mean 0.97-1.00; if the first line says WARNING the 'AUTO - Settings' matchup-weight labels moved - stop and report, do not write the tab; it needs in/gamelog.json, in/settings.json and the four in/proj_*.json from Step 2, and downloads in/stats_player_week_2025.csv once). Then (v) mcp__Google_Sheets__batch_clear_values on 'AUTO - SOS Adjust'!A2:W700 (never row 1), (vi) update_values with the "range" and "values" from out/sos_values.json (split into two calls of ~250 rows if the connector refuses the size), (vii) read back 'AUTO - SOS Adjust'!A2:I6 and confirm columns F:I are numbers near 1. 'V2 - Leg Board'!H multiplies every yards / receptions / longest-reception projection by the player's column (z_s; Anytime TD untouched), so the Leg Board re-read below picks the new numbers up; build_boards.py applies the same multipliers to the stat chips from out/sos_values.json, which is why build_sos.py must run before Step 3 (if it did not run, the chips simply show the unadjusted numbers and the legs are still right). Wait 30 seconds for the projection tabs to recalculate, then re-read with get_spreadsheet (same fields; split as needed) only these ranges and run python3 prep.py on each result (it overwrites just those inputs): '2026 Matchup Boards'!A1:Q560, 'V2 - Game Scripts'!A4:K20, 'V2 - Leg Board'!A4:R1604, 'V2 - Best Legs'!A6:K60, 'AUTO - QB Projections'!A1:AS300, 'AUTO - RB Projections'!A1:BD300, 'AUTO - WR Projections'!A1:AV300, 'AUTO - TE Projections'!A1:AR250, 'AUTO - Snap Trends'!A1:M700, 'V2 - First TD Board'!A3:P700.

## STEP 3 — Build the pages, in this order
1. python3 build_firsttd.py FIRST ("cross-check vs 'V2 - First TD Board': M matched, max |diff| = X pts" then "wrote .../out/firsttd.html: P players, G games, week W, F with FanDuel prices, B with betslip IDs"; P is normally 230–300; if it prints the WARN line about the site and Sheet disagreeing by more than 0.5 pts, still publish but say so in the summary — it also writes out/firsttd_top.json and out/firsttd_all.json, which the boards, the parlay builder's First TD legs and the DFS page read).
1v. VOICE - "Sweep says" (owner 11/4: personality on the cards). Before build_boards, write out/voice.json yourself (no script writes it): {"week": W, "built": "<iso>", "games": {"<gid>": "<one line>"}, "legs": {"<Player>|<Market>|<Line>": "<one line>"}, "picks": {"<gid>": "<Player>|<Market>|<Line>"}}. PICKS (owner 11/10, Sweep says share cards): for every game line, name the ONE leg that best backs it - LOW RISK (builder risk score under 2), agreeing with the line (an unders call gets an under leg; a backup-QB game never gets that QB's or his receivers' overs), keyed exactly like the builder (Player|Market|Line, e.g. "Josh Allen|Under Passing Yards|237.5"). build_boards.py puts it on the card's "Share this take" button, and since 11/10 evening it puts NOTHING else there (owner, looking at "41.5 is fair - play Skattebo catching passes" shared with "J.J. McCarthy 175+ passing yards": "You're saying play skattebo catching passes and then share a different leg. I like mccarthy passing but that's not what sweep says"). The old fall-back to the game's safest leg is gone: a pick that is missing, is not a leg on that game's board (the boards carry over rungs only - no player unders yet), has no price, belongs to a player who is out or questionable, is not low risk, or is not a player the line itself tells the reader to play, leaves the card with the line alone. So write them together, PICK FIRST: (a) choose the leg - on the board, low risk; (b) write the line around it; (c) the line may tell the reader to play, take, bet or back a player ONLY when that exact leg is the pick. When the leg the model likes is flagged (Skattebo, Week 10: model 73% against FanDuel's 65% on 5+ receiving yards, but snaps down, Singletary rising, Harris back, limited in practice - risk score 9), the line may describe the edge next to its flags; it must not say play it. OWNER OK: voice.json "owner_ok": ["<Player>", ...] lets a named player's leg ride on the card despite its risk score - only for players the owner has cleared in his own words, never for a player who is out or questionable. Week 10: "Cam Skattebo" (owner 11/10: "Skattebo's the unquestioned guy in that room ... He was injured last game but if he's back he'll be full go" - so "play Skattebo catching passes" may stand with Cam Skattebo|Receiving Yards|5 as its pick IF he is active Thursday; drop both if he is ruled out). Clear the list each new week. After Step 2, build_boards.py prints "sweep cards: N lines, K carry their leg, M have no pick" and, for every refused pick, "PICK REFUSED (fix the pick or the line, then run this script again): <gid>: <why>" - fix voice.json for each game it names (another low-risk leg and a line that matches it, or a line that only describes) and run build_boards.py once more; a game left on that list goes in the summary. LEANS (owner 11/10, "I'd roll with sweep says more often" - Sweep says called the under while the same card's best parlay printed the over): next to the lines, write down what each line tells a bettor to do - "leans": {"<gid>": {"total": "under" | "over", "side": "<TEAM>"}} - `total` when the line calls the under or the over, `side` when it backs a team to win or cover (team code as in the gid). Leave out the part a line does not call, and leave the game out when its line describes rather than calls (most lines do; "A 42.5 total might be generous" is an under, "Lions -2.5, 51.5, long flight" is nothing). Never write a lean the line does not say, and keep line, lean and pick in step (an unders line: total under, an under pick). build_boards.py then keeps that card's best parlay from fighting the line and prints "sweep leans: N games with a lean on record; best parlay changed in K ..." (see "Sweep says leads" below). One line per game (every game on the slate; <= 140 characters, plain text, no emoji, no hashtags) and one line for each of the top 5 plus-money looks (the Model's Best plus tier, by edge). Voice: the sharp friend in the group chat - mid-30s, funny, quick, confident, never a hype man. Every line must carry one concrete thing from THIS run's data (the spread/total, the script chance, the model total vs the market, a flag, a news-desk item, a corner, a snap share) so it is a take, not a vibe. Never: a joke about an injury or a player's health, "lock" / "can't lose" / guarantees, profanity, a fact you did not read in the inputs. If you have nothing specific for a game, leave it out (missing = no line printed). Budget: 5 minutes. build_boards.py prints the game line under the Context line; build_today.py prints it on the Today card. Print "voice: G game lines, L leg lines".
2. python3 build_boards.py ("wrote .../out/matchup-boards.html: N games, ... week W"; W must equal 'AUTO - Settings'!B2, N should be 13–16; every card carries a "Best parlay" block under its scoreboard — the 2–4-leg FanDuel slip, priced -110 to +500, most likely to cash per the model, with the best leg starred; it is built from the Leg Board legs the script strips use plus the game's moneyline / spread / total legs (gamelines.py: priced per game script, anchored halfway to the market, FanDuel prices from in/gamelines.json or the nflverse consensus line; legs where model and market disagree by 4+ points are never used), so it needs no extra input).
2c. Confidence archive: build_boards.py (step 2) wrote out/conf_rows.json ("wrote out/conf_rows.json: G games graded for confidence ..."; G = games not kicked off). mcp__Google_Sheets__append_values with range 'AUTO - Confidence Archive'!A1 and values = its "values" list (18 columns A..R; never write the header). Skip if G is 0. One block per run is expected; the season page grades the last row frozen before each kickoff.
2b. python3 build_calls.py ("wrote out/calls_rows.json: G games frozen for week W"; G = games that have not kicked off). Then mcp__Google_Sheets__append_values with range 'AUTO - Model Calls Archive'!A1 and values = the "values" list from out/calls_rows.json (29 columns, A..AC; never write the header again, never touch columns AD onward). This is the model's record of what it called - score, script odds, FanDuel lines, the chances it showed, the best parlay - frozen before kickoff; the Tuesday grading reads it. One block of rows per run is expected (the grader uses the last row frozen before each kickoff). If G is 0 (every game has kicked off) skip the append.
3. FIRST python3 rztd.py <W> (red-zone TD model, 11/3: downloads nflverse play-by-play 2025 + 2026 into in/ if missing, refits, prints "wrote out/rztd.json: N players for week W"; if it fails with "No module named numpy/scipy" run `pip install --break-system-packages numpy scipy` and retry; if it still fails the builder prints "warn: red-zone TD model not applied" and uses the projection model alone - say so in the summary). THEN python3 build_builder.py (prints "red-zone TD model: N anytime-TD legs blended", then "anytime TD: A legs (X added from the FanDuel Links tab beyond the Leg Board)" - A is normally 200+; if X is 0 the Links tab was not read in full - then "wrote .../out/builder.html: L legs, G games, week W, K with FanDuel links, T first-TD legs"; L is normally 1,200–1,800; if it is under 300 the Leg Board is thin for the week — still publish, but say so in the summary; T is 0 until FanDuel first-TD prices are in 'AUTO - First TD Odds').
3b. Game-line freshness: build_builder.py prints either "game lines fresh: newest gl| row <stamp>, N rows, G of G games" or "WARNING: DK/HR game lines stale - ...". If it prints the WARNING, copy that line verbatim into the two-line summary and into the dev-log row (the owner has to run FanDuel odds > Refresh game lines (DK/HR) now in the sheet; the rebuild cannot do it). Do not stop the run for it.
3a. Unders freeze (11/4): build_builder.py prints "wrote out/unders_rows.json: N main-line unders not yet kicked off"; if N > 0, mcp__Google_Sheets__append_values with range 'V2 - Unders Snapshots'!A1 and values = the "values" list from out/unders_rows.json (12 columns A..L; never write the header again). Model's Best freeze: build_builder.py also prints "model's best: E even-odds (overs + unders), T TDs, S safer legs" and "wrote out/best_rows.json: N Model's Best legs not yet kicked off". If N > 0, mcp__Google_Sheets__append_values with range 'V2 - Model Best Picks'!A1 and values = the "values" list from out/best_rows.json (15 columns A..O since 11/3 - M DK implied %, N HR implied %, O consensus implied % for the three-book test; never write the header again). One block per run is expected - the season page grades the LAST row frozen before each kickoff per (week, player, market, line). If N is 0 (everything has kicked off) skip the append.
3b. python3 build_live.py ("wrote .../out/live.html: L legs, G games, week W" - the Live page: tracked legs vs the live ESPN box score; it reads out/builder_data.json and out/best_parlays.json, so it must run after the boards and the builder).
3b2. python3 build_today.py ("wrote out/today.html + today.json: G games over D days, P plus/TD legs, N news notes, voice lines V") - the /today/ page (the installed app opens here; first bottom tab): today's (or the next) games with FanDuel line + model script, the plus-money looks for those games, news-desk notes per game, best parlay, "You today" (slip legs in today's games, Sleeper roster vs the news - in the browser), the rest of the week, the record; and /b/today.json = a ready morning brief per game day for the push function (slip-alerts.ts mode "brief", pg_cron 9:05 am CT; owner deploys). Needs out/builder_data.json, out/best_parlays.json, in/gamelines.json, in/ctx_news.json (Step 2a-ii), out/voice.json (1v, optional). If it fails, say so and carry on - the old /today/ in the clone stays.
3b3. python3 build_teasers.py ("wrote out/teasers.html + teasers.json: N teased legs over G games, week W; K six-point legs cross 3 and 7; best 6-pt pair edge +X pts") - the Teaser finder /teasers/ (11/5): every FanDuel main spread and total teased 6 / 6.5 / 7 points, priced by the game-line model (gamelines.py: margin sd 12.6, total sd 12.9, model centre shrunk 50% to the market), classic pairs that cross 3 and 7, editable two-leg prices. Reads out/builder_data.json + in/gamelines.json + in/games.csv, so it runs after the builder. "0 legs" means every game has kicked off (normal on a Monday run; the page then says so).
3b6. python3 build_survivor.py ("wrote out/survivor.html: week W-18, G games (F FanDuel moneylines, S closing spreads, E estimated), N lines behind the ratings, home field +H, ratings vs last four weeks' lines rmse R") - the Survivor planner /survivor/ (owner 11/10: "I just want betsweep to help me optimize in leagues I'm already in"): for elimination pools (one team a week, never the same team twice) the visitor marks the teams he has used, per pool, and gets the best pick this week and the best team for every week left - an exact weeks x teams assignment done in the browser. This week's win chances are FanDuel's moneylines with the vig removed (in/gamelines.json); later weeks are estimates from team ratings fitted to the season's closing spreads in in/games.csv (ridge, recent weeks weighted, SD 13.5) and marked "est." on the page. Needs out/builder_data.json (the week) and in/games.csv. Put the printed line in the run log; if F is 0 on a week whose lines are posted, say so (the page then shows estimates for this week too). If it fails, say so and carry on - the old /survivor/ in the clone stays.
3b7. python3 build_slipcheck.py ("wrote out/slipcheck.html (Sweep my slip, /sweep/)") - the front door of "Sweep my slip" (owner 11/10): a visitor uploads or pastes a screenshot of any FanDuel slip, import.js (slipimport.py - the same reader /me/ uses; the picture never leaves the phone) matches the legs to this week's board, puts them in the betslip and opens /build/?sweep=1#slip, where build_builder.py's sweepBlock() shows the verdict: the slip's chance (joint()) against its price (the one printed on the screenshot when there is one), how many legs are low risk (riskScore()), the weakest leg, a one-tap swap to a safer line with the new price and chance, and Drop. The same verdict opens from the "Sweep this slip" button in the builder's slip panel. No data of its own; nothing to check beyond the printed line.
3b9. python3 build_pairs.py ("wrote out/pairs.html + pairs.json: N players with an anytime-TD price over G games, week W; best pair A or B P% (fair F, low risk)") - the either-or touchdown pair maker /pairs/ (owner 11/8-11/10: an either-or leg is judged as a pair). Needs out/builder_data.json (after build_builder.py). FanDuel sells "A or B to score" as one leg and its price is in no feed we pull, so the page prices the pair itself (pairs.py: same game = mixed over the four endings with each leg's own per-ending chance, different games = the plain product; risk = the SAFER player's) and the visitor types FanDuel's price to see what he is paying. With no touchdown prices posted yet it prints "0 players ... best pair none yet" and the page says prices usually land by Thursday - not an error. build_site.py places it at /pairs/ and copies /b/pairs.json. build_promo.py prices "A or B | Either TD" promo legs with the same pairs.py (chance and pair risk).
3b10. python3 build_boost.py ("wrote out/boost.html + boost.json: N legs in the pool over G games, S same-game parlays, week W") - the Boost finder /boost/ (owner 11/10 deep dive): the visitor enters a profit boost's rules and the page finds the slip closest to fair before the boost, one leg per game (exact arithmetic), plus a checker for same-game boosts where he types FanDuel's quote. Needs out/builder_data.json and out/best_parlays.json.
3b11. python3 build_shop.py ("wrote out/shop.html + shop.json: B of P legs pay more at another book, N listed at 1.5+ points; widest: ...") - Line shop /shop/ (owner 11/10 deep dive): every leg where DraftKings or Hard Rock pays more than FanDuel at the same line, biggest gap first. Needs out/builder_data.json.
3b12. python3 shadow_slips.py ("shadow slips: house W-L (...), no-screen ..., value ..., under-mix ...; N written or refreshed this run, log M slips") - paper slips (owner 11/10 deep dive): four three-leg recipes per game day built from the same board, logged to the site's data/shadow-slips.json (kept across builds, frozen at kickoff, graded from the game log). Nothing is posted as a pick. Run it any time after build_builder.py and before build_site.py; put its line in the Tuesday log row. build_today.py itself now also prints "under of the day: ..." (under_day.py, data/under-day.json) and "lines to check: ..." (stale_lines.py, /b/stale.json) - copy both lines into the run log.
3b4. python3 build_beat.py ("wrote out/beat.html + beat.json: pool N legs in the -150..+150 band, model's five: ...") - Beat the model /beat/ (11/5): the week's pool of player props priced -150..+150 and the model's five (highest edge, chance >= 50%, one per player and game, at most two unders). The Edge Function's hourly run freezes the first build's five into Supabase beat_model (so the Thursday-morning five stand all week); picks are graded Tuesday by its grade mode from /data/graded-w<W-1>.json (Step 5a0). Runs after the builder.
3b8. python3 badbeats.py <W-1> (owner 11/10, 'Missed by one': prints "wrote out/badbeats.html: week N, X near misses ..."; needs in/legsnaps.json with the previous week graded - if it prints 0 near misses because grading has not landed yet, it still writes the page; build_site.py places it at /badbeats/. The file must be the plain-source format - <title>, description, font link, <style>, body - like build_beat.py; the first version wrote a whole html document and would have been nested inside the site shell. Step 6c: delete the clone's badbeats/ first, copy site/badbeats/).
3c. (Promoted bets are built in step 6b, after the repo clone is located, because their posters use the owner's slip screenshots from the clone's promo-slips/ folder.)
4. python3 build_team.py (prints "SOS applied to N of P players (M moved 0.3+ FP)" first - N is normally 250-350; "note: no SOS multipliers" means Step 2b did not write out/sos_values.json - then "wrote .../out/team.html: P players (A active), week W" — this is the Fantasy page; P is normally 500–600 and A 280–340; if A is under 200 the projection tabs are not populated for the week — still publish the other pages, skip the Fantasy page and the DFS page and say so).
5. python3 build_dfs.py ("wrote .../out/dfs.html: P players (A active), week W"; when in/dksal.json has a fresh DraftKings list the page pre-loads those salaries - a WARN line means it was skipped, still publish; mention it in the summary).
5a0. python3 build_mydata.py ("wrote out/data/box-w{1,..,W-1}.json: wk N players / finals ...") - per-week box scores + finals for the My BetSweep page, which grades anyone's saved slips in the browser; build_site.py copies out/data to site/data. Needs the game log read from Step 2; nothing else. Also writes (11/5) out/data/close-w<W>.json (closing lines per slip key from in/closing.json = 'V2 - Closing Lines', plus this build's prices - the CLV numbers on /me/; "no closing lines" just means the tab was not read this run) and out/data/graded-w<W>.json (hit/miss per slip key from in/results_legs.json - Beat the model grading; "no graded legs in the feed" is normal before Tuesday).
5a. python3 build_trade.py ("wrote .../out/trade.html: P players valued, week W (games through week W-1), ... top PPR ppg: ..."; the trade calculator - rest-of-season values from the game log, availability table (IR "through Week N" / "out for the season" text is parsed into games missed), snap trends and the schedule; superflex / TE premium / scoring / league size are page toggles that recompute every value client-side; also writes out/trade_values.json; values blend 70% ours / 30% FantasyCalc when in/market.json has rows (the sheet's MarketValues.gs fills 'AUTO - Market Values' daily; a copy is gen/MarketValues.gs); priors: the last two nflverse weekly seasons (downloaded if missing); the Dynasty toggle uses gen/dynasty.json (age curves, survival, rookie-pick ppg - research in gen/research/dynasty/) and in/roster_2026.csv for birth dates, which it downloads from the nflverse GitHub release if the file is not in in/ (the print line ends with "ages on file for N of P players" on the page; if N is far below P the roster download failed - rerun once, then publish anyway, the page says who is missing an age). If the printed top-5 ppg names look wrong - a backup on top, or a star missing - the game log read (Step 2) is short; re-read it before publishing. build_site.py places it at /trade/ and the home page has its tile.)
5a3. python3 build_dossier.py ("wrote out/dossier: G game dossiers for week W, L situational leans, defense profiles for 32 teams") - /dossier/ and /dossier/<gid>/ + /b/dossier.json (owner 11/5): per game, each offense against its most similar past defenses, each defense's leaks by role, script, weather, defensive injuries, news, and the situational spots from research/situational_spots.json (re-run research/situational_backtest.py only at season end). Run it BEFORE 5a2 build_teams.py (team pages link to the dossier when it exists) and after build_players.py. Step 6c: delete the clone's dossier/ first, copy site/dossier/.
5a2. python3 build_teams.py ("wrote out/teams: 32 team pages + directory, N game box scores, through week W") - /teams/ and /teams/<abbr>/ (owner 11/5): record, per-game offense / defense with league ranks, ATS and over/under, every game with team stats and a player box score (out/teams/box/<game_id>.json, loaded when a game is opened), season leaders. Runs AFTER build_players.py (it links names to existing player pages); downloads nflverse stats_team_week_2026.csv if missing. Step 6c: delete the clone's teams/ first, copy site/teams/.
5a1. python3 build_targets.py ("wrote out/targets.json: B buy-low, S sell-high for week W (market values on|off); P players screened") - the Trade desk (11/5): buy-low / sell-high fantasy targets from out/trade_values.json (so it runs AFTER build_trade.py), in/ctx_role.json, in/ranks.json and the schedule left. build_today.py renders out/targets.json as the "Trade desk" section of /today/ - so when build_today.py (3b2) has already run, run it AGAIN after this step (`python3 build_today.py`; it is quick) or the section is missing. out/social_targets.txt holds the week's one-line social post (Buy low / Sell high) for the promo desk.
5c. python3 build_players.py ("wrote out/players: N player pages (L with props this week), week W"; N is normally 300-450, L 200-300 - the Players directory /player/ and one page per player /player/<slug>/: his priced legs from out/builder_data.json with the DK / HR prices, hit rate vs each line from the nflverse game log, matchup pill, flags, snap / target share and game log. Needs out/builder_data.json (step 3) and the nflverse files Step 2b downloaded (in/stats_player_week_2026.csv, in/snap_counts_2026.csv, in/injuries_2026.csv - plydata.py downloads any that are missing). If L is 0 the builder data is missing - still publish the rest and say so.)
5d. python3 build_usage.py ("wrote out/usage.html: R risers, F fallers (week W)" and "wrote out/benefits.html: N players newly out/doubtful (M with games missed), K out for a while (week W)") - Usage trends (/usage/) and Who benefits (/benefits/). Statuses come from in/avail.json ('AUTO - Weekly Availability', Step 2 call C) first, then the nflverse weekly report. N = 0 early in the week is normal. Run after 5c (it links names to the player pages).
5e. python3 build_guide.py ("wrote out/guide.html") - How to read BetSweep (/guide/), static.
5b. python3 build_legal.py ("wrote out/legal-terms.html, out/legal-privacy.html, out/legal-responsible.html") - the Terms of Use, Privacy Policy and Responsible Gambling + affiliate-disclosure pages for BetSweep LLC; static text, no inputs. build_site.py places them at /terms/, /privacy/ and /responsible-gambling/ and every footer links to them.

## STEP 4 — Images (changed 11/5: no pre-rendered card PNGs)
(11/13: the owner had both buttons taken off the matchup boards - "We can take copy card as image and story 9:16 off of every matchup board"; the receipts and season pages keep theirs.) The "Copy card as image" / "Story 9:16" buttons render in the reader's browser (html2canvas, loaded on first tap from /s/), so do NOT run render_images.py on the boards and do not commit boards/img/ - 32 PNGs (19 MB) per run were the biggest thing growing the site repo. Still every run, if Playwright is available: `python3 render_images.py out/builder.html out/img-build img` ("rendered preview" - the one 16:9 shot behind the home page's builder tile, ~300 KB; Step 6c replaces build/ wholesale, so it has to be rendered each run or the tile goes blank). If Playwright is unavailable, skip it: the tile falls back to its text.

## STEP 5 — Tuesdays only
- 0d. FLAG REPORT CARD (owner 11/10 deep dive; after the leg snapshots are graded): `python3 research/fetch_snapshots.py <GRADED WEEK>` downloads the board the site published before each kickoff time of that week (GitHub API; files go to research/snapshots/, not committed) and prints a `python3 research/risk_grade.py ...` command - add the earlier weeks' arguments from research/risk_grade_w6-9.txt's header lines if you want the season pooled, run it, save the output as research/risk_grade_w<W>.txt and commit it. Put four facts in the dev-log row: favorites (-350..-140) hit % by risk tier (low / some / high) for the week and pooled, the Short view rule's hit % against its break-even, the "LEGS THE SITE SHOWED AT OR ABOVE THE PRICE" by-market line, and the held-out test's POOLED favorites line. Then `python3 research/two_way.py <GRADED WEEK>` (both sides of every main line) and the `shadow slips:` line. Rule: nothing here changes a flag, a weight or the owner's low-risk rule by itself - a change is proposed to the owner only after the same reading holds in three graded weeks running.
The run after the week's games: build the weekly receipt and refresh the season page BEFORE assembling the site.
- 0) Grade the model calls first: python3 build_calls_results.py (prints "graded week W-1: G games - ML h/n, spread h/n, total h/n, script h/n, best parlay h/n; margin MAE model x vs market y; ..."). Then write the grades back: for each item in out/calls_grades.json "updates", mcp__Google_Sheets__update_values with that item's range (columns AD:AQ of the frozen row) and values. If it exits with "no archived week has final scores yet", skip and say so. It also writes out/calls_week<W-1>.json, which build_results.py turns into the "Calls" card on the receipt.
- 0b) (11/10) Grade the promoted bets BEFORE the receipt: do step e) now (grade_promos.py, write its updates to the sheet, then re-read 'PROMO - Promoted Bets'!A1:N100 into in/promos.json). The receipt's 'What we posted' block only appears when the week's promo rows already have a Result - on 11/10 the Week 9 receipt was built first and went out without the block while the receipts index said "posted slips 0-9" (patched in by hand that afternoon). After step a, check: `grep -c "What we posted" out/results-week<W-1>.html` must be 1 whenever that week has promo rows; if it is 0, re-read in/promos.json and run build_results.py again before going on.
- 0c) (11/10) Grade the chat-built slips: read 'ASSIST - Slip Log'!A1:J500 with mcp__Google_Sheets__get_values and save the reply's values as in/assist.json ({"values": [...]}), then python3 grade_assist.py (prints one line per slip of last week - "row N <slip>: WON|LOST (h/n) +x.xxu at <price>" or "open ... <why>" - and "assist log week W: A won, B lost (+U.UUu at the logged prices), P left open for a hand grade"; writes out/assist_grades.json). Write each item of its "updates" back with mcp__Google_Sheets__update_values (two cells per row: Result in I, the leg-by-leg note in J - the note keeps whatever was there). It only fills rows whose Result is empty, never changes a hand grade, and leaves a slip open when a leg cannot be read or a player has no stat row (unless another leg plainly missed). Put the summary line in the run summary and name the open rows so they get a hand grade. Same grader rules as the PROMO tab (slipgrade.py; grade_promos.py is unchanged). Checks: `python3 tests/assist_grade.py` (the Week 9 slips that were graded by hand: the grader agrees with all five it can read).
- a) python3 build_results.py (its scorecard's 'What we posted' block grades the week's promoted bets from in/promos.json at the posted FanDuel odds - the honest headline next to the 1,700-leg pool; rows need a Result of Hit/Missed, which grade_promos.py writes) → "wrote out/results-week<W-1>.html week W-1: G games, P players, L legs" (the feed follows 'AUTO - Settings'!B2-1 automatically). If it exits with "no snapshot rows in the feed", the week is not graded yet: skip 5b–5d, say so in the summary, do not create an empty receipt.
- b) (changed 11/5) No receipt artifact and no receipt PNGs: the receipt lives at https://betsweep.co/receipts/week<W-1>/ (Step 6 copies site/receipts/week<W-1>/); its image buttons render in the browser like the boards'.
- c) Append one row to 'AUTO - Boards Archive' (Week | Page | URL | Built (CT) | Note): ["<W-1>", "Week <W-1> receipt", "https://betsweep.co/receipts/week<W-1>/", "<YYYY-MM-DD HH:MM CT>", "auto"] - the receipts index lists every week in this tab, so the row matters; the URL is the site's own page (11/5; older rows still carry claude.ai links and build_site.py maps those). One row per week: if that week already has a row, update its URL instead.
- d) Re-read 'AUTO - Boards Archive'!A1:F60 with get_values, overwrite in/archive.json with {"values": rows}, (no boards re-run needed since 11/5 - the site strips the boards' archive nav and the receipts index reads this tab in Step 6), then python3 build_season.py (its calibration card - hit rate vs model % by edge bucket, line depth, warning and matchup (tough / middle / soft, rebuilt leak-free from in/gamelog.json weeks before the leg's week), plus the Brier line: raw model vs FanDuel price vs the number the site shows (calib.py blend) vs the best blend - fills from the graded legsnaps rows; its "Game calls vs the closing line" table (model ML vs FanDuel favourites, where we disagreed, spread, total, margin error and win Brier next to the market, per week + season) fills from in/calls.json + in/games.csv; its summary carries the promoted-bets record (W-L and units at posted odds, by week) from in/promos.json; if a bucket shows the recommended legs hitting 10+ points under the model for a second straight week, say so in the summary and the log row rather than changing formulas mid-run) and python3 render_images.py out/season-receipt.html out/img-season img, and publish out/season-receipt.html to the season artifact URL with its two PNGs as files.
- e) Grade the promoted bets (run as step 0b, before the receipt - listed here for the details): python3 grade_promos.py (prints "week W-1: slot N <title>: Cashed|Missed|PENDING (h/n)" per promo and writes out/promo_grades.json). Write each item in its "updates" back with mcp__Google_Sheets__update_values (Result in column I, the leg-by-leg note in column M; the script only touches rows whose Result is empty). A PENDING slip (a player with no stat row, or a First TD leg) stays empty for the owner to settle; say which in the summary. Re-run step 3c's build_promo.py afterwards (it happens in 6b anyway) so the home page shows Cashed / Missed.
- e2) (11/17) Refit FanDuel's same-game discount once the new week's builder has been built: `python3 research/sgp_discount.py` ("wrote research/sgp_discount.json + .md: N quotes, c = ..."). Commit both files with the research files. It reads in/promos.json (every same-game promo whose column E is FanDuel's own price and whose legs each carry a price) and out/builder_data.json (the correlation tables). The generators read the json at build time (sgp.py); if c moves by more than a third week to week, say so in the dev-log row.
On non-Tuesday runs skip this step entirely (no receipt, no season rebuild).

Unders check (11/4, Tuesdays, after grading): `python3 unders_check.py <GRADED WEEK>` -> the printed block (both sides of every frozen main line at real prices, by market / price band / the two cuts) goes in the dev-log row; nothing changes on the site until a cut is positive two graded weeks running with 60+ legs each. Red-zone TD check (11/3, Tuesdays, after grading): `python3 rz_check.py <GRADED WEEK>` -> one line ("rz check week W: n legs - log loss raw / rz / shown avg / FanDuel") for the summary and the dev-log row; if it prints REVERT, set RZ_W = 0 in rztd.py on gen-overrides and log it. Live 'from here' grade (11/4, Tuesdays, after grading, from Week 9): `python3 live_grade.py` -> research/live_grade_w<W>.txt and a DEVLOG line (Brier from-here vs pregame; anytime-TD live calls hit vs from-here). Inputs are the public `feeds` branch (livelog.json = in-game box scores every 10 min; livelegs_w<W>.json = the live page's tracked legs pinned on the first in-game run) and in/results.json; the sandbox cannot reach raw.githubusercontent.com so it falls back to `git fetch origin feeds` in /home/claude/betsweep-site. If it prints "no pinned legs" the feeds workflow never saw a live game that week - check the Actions log. Three weeks of Q3-Q4 TD calls landing near their from-here chance is the bar before anything is shown as a product (next step then: log FanDuel live TD prices in feeds.py). Calibration scoreboard (added 11/1, Tuesdays, after grading): `python3 calib_market.py <GRADED WEEK>` -> out/calib_market.md / .json and one line ("calib week W: ... drifting: ..."). Put the line in the dev-log row and the run summary, and the DRIFTING list on the receipt. When closing prices exist it also grades line movement (price moved our way / flat / away). Never change a projection from it without the owner.
Weather scorecard (11/24, Tuesdays, after grading; owner 11/23: "Do better at catching weather"): in the site clone `git fetch -q origin feeds`, then `python3 wx_score.py <clone> <GRADED WEEK>` and `python3 wx_score.py <clone>` (season). Each prints one line per open-air game (our last forecast before kickoff -> WET or dry at the nearest weather station) and a tally line "weather scorecard ...: N open-air games graded | wet W: caught C, missed M | dry games called 60%+: F | waiting P". Copy the week's tally line and the season's tally line into the dev-log row and the run summary, and list every game marked "<-- MISSED" by name. A missed wet game is the owner's business the same day: say it first in the summary. "no file yet" or 0 graded = say so in one line (the file starts with Week 12; grades land four hours after each kickoff). Read-only: nothing on the site changes from this step.
Loss autopsy (added 11/1, Tuesdays, after grading): `python3 loss_autopsy.py <GRADED WEEK>` -> out/autopsy.json and two lines ("All graded legs: N losses - variance a, role b, ...; k we could have seen coming" and the same for promo legs). Put both lines on the week's receipt under the scorecard (plain text, one line each), in the dev-log row, and in the run summary. Tags and rules are in the script's docstring; one tag per player + market (alt-line ladders are counted once).

## STEP 6 — Assemble and deploy the site (every run)
- a) Locate the repo clone FIRST (the build needs its posts/ folder). The scheduled task should have joeymccarrick1/betsweep-site attached as a repository, so it is normally already cloned in the session's working directory at the start of the run: find it (e.g. `git rev-parse --show-toplevel` in the working directory, or look for a folder containing CNAME and posts/ whose `git remote get-url origin` ends in joeymccarrick1/betsweep-site). Make sure you are on main and up to date: `git checkout main && git pull --ff-only origin main`. Only if no clone exists, try mcp__claude-code-remote__add_repo owner "joeymccarrick1" repo "betsweep-site" access "push" and then `git clone https://github.com/joeymccarrick1/betsweep-site <clone>`. If neither works, skip 6b–6e, say "site push skipped: repo not attached to the scheduled task" in the summary and the log row, and continue to step 7.
- b) FIRST, approved promo drafts (owner 11/3): `git clone -q --depth 1 --branch promo-drafts https://github.com/joeymccarrick1/betsweep-site-archive.git pd` (if the branch does not exist, skip), then python3 promo_approve.py pd → "wrote out/promo_rows.json: N approved drafts to append". If N > 0: append_values with the range and values in that file (one call), re-read 'PROMO - Promoted Bets'!A1:N100 into in/promos.json, and name the new rows in the summary ("approved drafts added: wk9 slot 3 ..."). Drafts with "post": true are the owner's approval - this is the one case where the run adds PROMO rows; it never edits existing rows and never sets "post" itself. THEN python3 build_promo.py <clone>/promo-slips ("wrote out/promos.json: N promoted bets for week W" and "wrote 3N promo posters (feed 4:5, square, story) -> out/promo/" - the slips the owner lists on 'PROMO - Promoted Bets' with Status LIVE, priced by the model leg by leg (Anytime TD, First TD, Either TD pairs, stat lines, game lines; it reads out/builder_data.json and out/firsttd_all.json) and rendered as 1080x1350, 1080x1080 and 1080x1920 posters for X / Instagram, with the owner's FanDuel screenshot from <clone>/promo-slips/<week>-<slot>.png|jpg in the phone frame when present. If the tab has no LIVE rows for week W it writes an empty list and the home page has no Promoted section. Never edit the owner's rows or add promoted bets yourself.) THEN python3 build_site.py betsweep.co <clone>/posts → writes ./site/: index.html (the home page: the sheet's Best Legs as "top plays" with FanDuel links, anytime-TD and game-line radar, the best same-game parlay, the week's slate with live scores, the track record, the page tiles, and the newest six pictures from <clone>/posts in its gallery - all built by home.py from in/bestlegs.json, out/builder_data.json, out/best_parlays.json, in/scorecard.json and in/legsnaps.json, so it must run after the boards, builder and season steps), boards/ (+img/), build/ (+img/), live/, team/ and fantasy/ (the Fantasy page and its redirect; if out/team.html exists), firsttd/ (if out/firsttd.html exists), dfs/ (if out/dfs.html exists), p/ (web copies of the pictures used), receipts/index.html, receipts/week<W-1>/ (only if built this run), season/ (only if built this run), CNAME, .nojekyll, og.png, favicon.png, wordmark.png, wordmark-ink.png, 404.html, plus the installable-app files: manifest.webmanifest, sw.js (service worker, versioned per build so phones pick up the new pages), offline.html, apple-touch-icon.png, app/icon-*.png and app/maskable-*.png.
- c) Copy site/ over the clone WITHOUT deleting older receipts or the owner's posts: delete the clone's boards/ (including boards/img/ - the pre-rendered PNGs are gone as of 11/5), build/, live/, social/, team/, fantasy/, firsttd/, dfs/, trade/, player/, usage/, benefits/, guide/, teasers/, survivor/, sweep/, pairs/, short/, simple/, beat/, api/, teams/, dossier/, p/, promo/, s/ and any legacy top-level img/, then copy site/s/ (11/5: the shared, content-hashed site-*.css / app-*.js / tpl-*.css, the fonts and html2canvas - every page links them), site/index.html, site/boards/, site/build/, site/live/ (if built), site/social/, site/team/ and site/fantasy/ (if built), site/firsttd/ (if built), site/dfs/ (if built), site/trade/ (if built - delete the clone's trade/ first; added 10/30, it was missing from this list so the live Trade page only updated when a run happened to copy it), site/teasers/, site/survivor/, site/sweep/, site/pairs/, site/boost/ and site/shop/ (11/10 evening, if built - delete the clone's copies first), site/short/ and site/simple/ (11/10, if built; simple/ is the one-file redirect to /short/), site/beat/, site/api/ (11/5; delete the clone's copies first), site/player/, site/usage/, site/benefits/, site/guide/ (if built; added 10/30 - delete the clone's copies first, so a player who left the board does not keep a stale page), site/terms/, site/privacy/, site/responsible-gambling/ (delete the clone's copies of those three first), site/p/, site/promo/ (if present; delete the clone's promo/ first), site/sitemap.xml and site/robots.txt (added 10/30), site/b/ (copy OVER the clone's b/ without deleting it - last week's short-link pages must keep working after their promo posters are gone), site/receipts/index.html, site/CNAME, site/.nojekyll, site/og.png, site/favicon.png, site/wordmark.png, site/wordmark-ink.png, site/404.html, and the app files site/manifest.webmanifest, site/sw.js, site/offline.html, site/apple-touch-icon.png and site/app/*.png (copy the PNGs into the clone's app/ folder WITHOUT deleting app/README.md, app/package.json, app/capacitor.config.json or app/www/ - those are the store-wrapper project); copy site/season/ only if it was rebuilt this run; copy site/receipts/week<W-1>/ only if the receipt was built this run. NEVER delete, rename or overwrite anything in the clone's posts/ or promo-slips/ folders (the owner uploads there by hand). Never delete anything under receipts/week*/ that the new build did not produce. (audit 11/10) Also copy site/badbeats/ (when built this run - delete the clone's badbeats/ first) and site/how/ (built every run from the generators' how_body.html since 11/10 - delete the clone's how/ first; the page used to be hand-stitched in the repo with a frozen old header). After everything is copied, run `python3 lab/merged/make.py` from the clone root: it restitches the Game Desk concept page (/lab/merged/, linked from every home game card) from the new build/index.html and prints "wrote lab/merged/index.html for week W" - it showed last week's header for a day because nothing re-ran it. If it fails, say so in the summary and carry on (the old page stays).
- d) `git add -A`, commit with `git -c user.name="BetSweep" -c user.email="support@betsweep.co" commit -m "Week W boards <date>"` (plus " + Week W-1 receipt" on Tuesdays), and push directly to main: `git push origin HEAD:main` (GitHub Pages deploys from main; do NOT open a pull request and do NOT push to a claude/ branch instead). If the push is refused because main moved while you were building (ordinary since 11/4: the price job commits data/price-moves.json to main every half hour, and a retry without a pull can never succeed), run `git pull --rebase -q origin main` and push again - up to three tries, ten seconds apart; never force-push. If it is still refused, record the exact error message from git in the summary and the log row, and continue to step 7.
- e) Verify with WebFetch on https://betsweep.co/boards/ after ~2 minutes that the h1 shows Week W; if it still shows the old week, say so in the summary (Pages deploys can lag a few minutes) — do not push again.

## STEP 7 — Artifact mirrors (retired 11/5)
Nothing to publish. The claude.ai copies of the boards / builder / Fantasy / First TD / DFS pages are no longer refreshed (the site is the product; the nav links to them were rewritten to site paths weeks ago), and the generator bundle in the boards artifact is an archive - the branch in Step 1 is the source. Skip this step.

## STEP 8 — Log
One row to 'MASTER - Model Development Log' (append_values on 'MASTER - Model Development Log'!A1): [today's date, "Boards auto-rebuild: week W, snap trends N rows (D down), first TD P players (F priced, max diff X pts), N games, L builder legs (K with FanDuel links, T first-TD legs), Fantasy page P players (A active), DFS page built <yes|no>, images K/K, site push <ok <commit sha>|refused: <git error>|skipped: <reason>>, <receipt created: url | no receipt (reason)>, boards v<version>", "automated"]. One row per run.

## The Daily Sweep (owner 11/10: "I'd love for us to start 1-3")
One house slip per game day at the top of the home page, with its own public record. Nothing new on the sheet: it is a row of 'PROMO - Promoted Bets' whose Title starts with "Daily Sweep" ("Daily Sweep: Capital Gains"); legs, FanDuel odds, link, Status and Result work as for every promoted bet. gen/sweep.py is the one place that knows the convention (is_sweep, name, record, one_per_day, risk_score) - `python3 sweep.py --selftest`.
- build_promo.py (Step 6b) marks at most one Sweep per game day (CT date of the first kickoff; lowest slot wins) and prints, for the run log: `daily sweep: Thu 11/12 - slot 1 "Daily Sweep: ..." +305, 4 legs`, plus `DAILY SWEEP WARNING - ...` lines when a day has two, a leg is "Some risk" / "High risk", the price is outside +200..+450, the slip is not 3-5 legs, or column E has no price. Copy every warning line into the summary so the owner sees it - the card still goes up; he decides.
- home.py sweep_block() (called from build_today.py, first thing on "/"): the day's card from the moment it is posted until that day's games are over, otherwise a line saying when the next one posts and how the last one did. Which of the two shows is decided in the browser from the clock, so the page is right between rebuilds; a missed Sweep stays up as a miss (the live script never hides a data-keep card). The rest of the promoted bets stay in the grid further down, called "Side action" from the week the first Sweep exists, with "Long shot" on slips at +2000 or longer.
- Record: every Sweep row with a Result, at the posted FanDuel odds, one unit each (grade_promos.py on Tuesday writes the Result like for any promo). Shown on the hero, the receipt's "What we posted" block (first tile) and the season page. A row without a Result is pending and counts for nothing.
- The record is the record: a Sweep goes on the tab BEFORE its first kickoff and is never edited, re-priced, renamed or replaced afterwards, and none is ever added after the fact. This run never creates one - promo_approve.py appends approved `type: "sweep"` drafts (PROMO_DESK.md "sweep" slot), or the owner adds the row in chat. If build_promo prints a Sweep whose first kickoff has already passed and that was not in the previous build's /b/promos.json, say so in the summary.

## Who is at home (audit 11/10)
A game id ("NYG-WAS") and a game's a / b are the two teams in the scripts tab's order - alphabetical in practice - NOT away-home. Labels built from them ("NYG @ WAS") were wrong for 11 of 14 games in Week 10 on the home page slate, the best parlay, the game-line cards, the teaser finder and the Sweep says share cards. build_builder.py now puts `home`, `away` and `nt` (neutral site) on every game from the nflverse schedule (in/games.csv), and every "@" is printed from them: home.py at() / at_gid(), build_teasers.py _at(), build_boards.py sweep_card() via game_for(). A neutral-site game, or one the schedule does not know, prints "A vs B". build_today.py (FanDuel's "Away @ Home" game string), build_live.py, build_firsttd.py, build_dossier.py and build_results.py already read the schedule. When adding a page: never print "@" from a gid.

## Site checks (added in the 11/10 audit) - tests/
- 12/1, what the publish job actually runs: `tests/site_crawl.py` then `tests/gate.py`, nothing else. The other suites in tests/ run only when a session runs them. The gate holds a publish for a script error, a missing local file, a broken image, 'undefined' / 'NaN' in the text, and (new 12/1) a page with more than 40,000 elements (`HEAVY` in gate.py; the heaviest today are the NFL boards at 28,237 - the Premier League board went out at 83,841 that morning and froze phones).
- 12/1, crawl speed: ten pages at once (`CRAWL_PAGES`, was six), each still given 1.8 seconds. 236 -> 151 seconds over 711 pages on a two-core machine, and `tests/crawl_same.py a.json b.json` showed the same findings page by page (fourteen at once: 118 seconds, also the same - not used, to leave a slower runner room). Waiting only until a page "settles" was tried and dropped: site scripts set timers out to about a second on every page, so nothing settled early.
- 12/1, `tests/local_gate.py` also borrows the clone's old `/s/tpl-<hash>.css` files (frozen receipts and the Season page point at them), so a local run reports what the publish job would.
- 12/1, build speed: the news desk step was 34 of the build's 96 seconds - it rebuilt a regex per player per news item (about a million). Fixed in `news_desk.py` (`who()` tests the plain name first, `_rx()` keeps patterns): 24.3 s -> 0.4 s locally with every output file byte-for-byte the same. The next largest is the boards' joint-chance simulation (`build_boards.joint_prob`, ~10 s, 30,000 seeded draws in plain Python); a numpy or exact version would change NFL parlay chances by simulation noise, so it was left alone.
Four scripts that load the built site in a headless phone-sized browser against a local server (`cd <site clone> && python3 -m http.server 8801 &`); every request that is not local is blocked, so nothing touches Supabase, ESPN or FanDuel. Run them after a hotfix to a page script and whenever a build feels off - they take about four minutes together.
- `python3 tests/site_crawl.py` then `python3 tests/site_summary.py`: every page (476 on 11/10) - JS errors on load, failed local requests, broken images, sideways overflow, "undefined" / "NaN" in the text, local links with no file behind them, title / description / canonical / h1. A clean run prints "js-error pages 0, bad-response pages 0, broken-img pages 0, overflow pages 0, flag pages 0" (a `hardrock://` deep link is not a page - ignore that one "broken link").
- `python3 tests/site_clicks.py /build/ /boards/ /live/ /team/ /dfs/ /trade/ /social/ /me/ /`: types into every text box and clicks every button, toggle and select it can find, and names the control behind any JS error. A page that loads clean can still be broken behind a tap: this is what found the Parlay Builder's Save slip throwing `byKey is not defined` (nothing had saved since 11/5), the Social "Sharps" tab and the Trade page's click handler.
- `python3 tests/builder_slip_totals.py` (needs out/builder_data.json from the same build): a game total stays on the game it was picked for. A total's key has no game in it - "Over 40.5|Total|41" was the MAIN total of three Week 10 games and an alternate total of most others - and the builder resolved a stored key to the first leg with that number, so a reload or coming back to the tab swapped IND-MIA over 40.5 (-115) for NYG-WAS over 40.5 (-142). Since 11/10 the builder records the game per shared key in `bs_slipg_w<W>` ({key: [gid, ...]}, synced with the account), saved slips carry the same map in `g`, the page slip (template.html) reads it (a key on record for another game shows as "priced in the builder") and records the card a total was tapped on, and build_boards.py writes one slip leg per game for a shared key. NOT done: the Live page and My BetSweep still match a total by key alone (display only - totals are not graded), and the proper fix is a key that names the game for totals everywhere (builder legKey, build_boards.leg_key, home.leg_key, the Edge Function) - that changes stored keys, so do it between seasons or with a migration.
- `python3 news_desk.py --selftest`: the news wording cases (see Step 2a-ii).
- `BASE=http://localhost:8802 python3 tests/survivor_plan.py` (needs a built site): the Survivor planner's road is checked against an exact search for three sets of used teams, plus pools, reload, kicked-off games and the week rolling over.
- (`tests/simple_view.py` was removed 12/1: the Short view it tested was retired - /short/ is a redirect to the home page.)
- `python3 pairs.py` (13 arithmetic cases for an either-or pair) and `BASE=http://localhost:8802 python3 tests/pairs_page.py` (needs a built site and out/builder_data.json from the same build): the /pairs/ page computes the same numbers as pairs.py for every pair on the board, prices a picked pair, judges a typed FanDuel price, drops kicked-off games and calls out a ruled-out player.
- `BASE=http://localhost:8802 python3 tests/slip_verdict.py` (needs a built site and out/builder_data.json from the same build): "Sweep my slip" - a clean slip reads clean with the price panel's own numbers, a risky leg is named and the one-tap swap really swaps it, Drop removes it, and a slip handed over by /sweep/ carries its printed price and names the legs that are not on the board (the picture reader itself is stood in for; it needs the tesseract download).
- `BASE=http://localhost:8802 python3 tests/deepdive_pages.py` (needs a built site and out/*.json from the same build; 11/10 evening): the Boost finder (one leg per game, the page's numbers recomputed from /b/boost.json, the FanDuel link's ids read back, the rules honoured, the first card proven the likeliest triple by brute force), Line shop (every row a real better price at the same line, kicked-off games leave), the Short view's "3 favorites" and all-three chance, the home page's new blocks, the Live page's win card, and - with no browser - the Under of the day / Lines to check / shadow-slip rules on made-up boards. `python3 tests/gate.py` after a crawl turns it into ok / HOLD for an unattended publish.
- `python3 sweep.py --selftest`: the Daily Sweep convention and record maths. `BASE=http://localhost:8802 python3 tests/sweep_hero.py` (needs a built site whose week has a Daily Sweep row for its first game day): the hero at four moments of the week with the browser clock faked and ESPN answered from the test - before the game, in play, the morning after a win, the morning after a miss.
The generators that only read in/ and out/ run in seconds in any session that has the mirror (11/10: news_desk, badbeats, build_legal, build_players, build_usage, build_boards 5 s, build_builder 2 s, build_today, build_live, build_dfs, build_trade), so a generator change can be run and its page placed with wrap() / place() and tested here before the scheduled rebuild picks it up - do that instead of trusting a hand-patched copy of the live page. Sweep says share button: build_boards.py writes out/sweepcards.json (the per-game buttons + the share-card script) and build_today.py puts the same button under the line on the home cards, so build_boards must run before build_today (it does: Step 2, then 3b2).
Hand-patching the live site (the hotfix pattern): patch the page on main AND the generator on gen-overrides with the same exact-string replacement (assert the old string occurs once), run the checks above against the patched clone, commit both. /tmp/audit/wraptest.py in the audit session showed how to call build_site.py's wrap() / place() for one page without a full build (exec everything before `made = []`, then the block you need); the last pass of build_site.py turns the inline base64 logo into /logo.png - a page wrapped by hand needs the same replacement or it is 130 KB heavier than its neighbours. Names at the top level of build_site.py are global to the whole script: a new block must not reuse one (the first draft of the /how/ block overwrote `_hl`, the hashlib alias, and every later wrap() would have failed).

## Static assets and page weight (11/5)
build_site.py writes /s/site-<hash>.css (nav + brand layer + @font-face), /s/app-<hash>.js (site-wide script), /s/tpl-<hash>.css (the template CSS every template page shares), /s/fonts/*.woff2 (Barlow italic 800, Barlow Condensed 500/600/700, IBM Plex Sans 400/500/600 - latin subsets, OFL) and /s/html2canvas.min.js (MIT), all from the generator folder's assets/. wrap() replaces the inline copies with links, drops the Google Fonts link and swaps the cdnjs html2canvas tag for a stub that loads the local copy on first use. The service worker serves /data/ files and any cache:'no-store' request network-first (risk notes and price moves change hourly). Result: ~27 KB less HTML per page (65 KB more on template pages), no third-party requests on load, 35.6 -> 24.4 MB per build.

## Out-of-the-box batch (11/5, owner: "Let's do all of your out of the box things ... push a rebuild as soon as you're done")
What shipped, where it lives, and what only the owner can switch on (the rebuild just builds; nothing below needs a step beyond Step 3):
- Weather pushes are unconditional (owner: "I haven't seen anything about weather. Always push weather updates"): the Edge Function's hourly run pushes every game with a HIGH/MODERATE kickoff-hour risk to every subscriber (with the user's own legs in that game named, or "Nothing of yours is in it"), once per game per week (bs_marks), and posts it to Discord. build_today.py leads every morning brief with "Weather: A-B high (wind 18, rain); ..." for the day's games.
- Line moves: .github/price_moves.py on main (every 30 min) now covers every leg in /b/live-legs.json + /b/plus.json (not just the plus tier) and keys each move by the slip key; the hourly run pushes 3+ point moves on legs a user has saved (push_sent key __mv__<key>|<dir>, once per direction).
- CLV + one leg away (/me/): saved slips carry px {key: {o, p}} (price + chance at save time; template.html, build_builder.py, build_live.py); build_mydata.py writes data/close-w<W>.json from 'V2 - Closing Lines'; account.py shows "Closing line: beat it on X of N legs" per slip, per-leg ▲/▼ vs the close, and "One leg away: <leg> N short" on busted slips; the Edge Function's recap mode pushes the same the morning after (cron betsweep-recap Mon/Tue/Fri 05:35 UTC).
- Friend leagues on /beat/ (owner 11/10, "Friend leagues for Beat the model"): build_beat.py LEAGUE_CSS / LEAGUE_JS draw the "Your leagues" card (#btlg) above the leaderboard - start a league, share the invite link betsweep.co/beat/?league=<8 characters> (opening it signed in joins the league and cleans the address; signed out it asks for a sign-in first), one board per league with the model as an unranked row, and a league counts only the weeks graded after it was created so everyone starts level. No elimination or survivor league type here on purpose (owner 11/10: BetSweep helps with the pools he is already in - that is the Survivor planner). Everything goes through seven security-definer functions in sql/betsweep-leagues.sql (beat_league_create / _join / _leave / _rename / _delete / _mine / _board); the two tables (beat_leagues, beat_league_members) have row level security on and no policies, so nothing reads them directly, and the board returns display names and hits only - never a user id or an e-mail. Limits: 10 leagues started and 25 joined per account, 200 people per league. ONE-TIME OWNER STEP: run sql/betsweep-leagues.sql in the Supabase SQL editor (it needs the 11/5 script's beat_picks / beat_model; safe to run twice). Until then the first call comes back PGRST202 and the card hides itself - nothing else on the page changes, so the build never depends on it. Checks: `psql -v sqlfile=sql/betsweep-leagues.sql -f tests/leagues_test.sql` on any scratch Postgres 15+ (it makes and drops its own database, stands in for Supabase's auth schema and roles, and ends "LEAGUES TEST PASSED"); `BASE=http://localhost:8802 python3 tests/beat_leagues.py` for the card (Supabase is stood in for in the page: functions missing, signed out with an invite, start, join by link, board order, leave, bad code, phone and desktop).
- Teaser finder /teasers/ (Step 3b3), Beat the model /beat/ (Step 3b4; Supabase tables beat_picks / beat_model; grade mode Tuesday 16:40 UTC), Trade desk on /today/ (Step 5a1), /api/ (build_site.py writes it; lists every /b and /data JSON and the feeds branch files), Ask the model (/today/ form -> Edge Function mode "ask", user JWT, 20 a day, context = the builder's legs for the surname asked + the top edges; ANTHROPIC_API_KEY on the function), Listen (speechSynthesis reads the day's brief; no server), fantasy roster sync (build_team.py upserts fantasy_rosters when signed in; the inactives mode pushes "X is INACTIVE ... best bench: Y" on game days and the startsit mode the Saturday-night bench-beats-starter note), email digest opt-in on /me/ (email_prefs; email mode via Resend Thu/Sun 15:20 UTC).
- Owner-only switches (nothing works until these are done; say so in the summary if the owner asks why a mode is silent): redeploy gen/push/slip-alerts.ts as the slip-alerts Edge Function; run gen/push/betsweep-11-5.sql in the SQL editor with __CRON_SECRET__ replaced by the real cron secret (the owner's copy lives outside the repo); add secrets DISCORD_WEBHOOK, RESEND_API_KEY + EMAIL_FROM, ANTHROPIC_API_KEY (ASK_MODEL optional, default claude-haiku-5-5). The SQL file's header lists them.
- Game-day Action (.github/workflows/gameday.yml + gameday.py on main, Sundays 13-23 UTC and Mon 0-1 UTC every 30 min, Tue/Fri 00:08/00:38 UTC for TNF/MNF-adjacent posts): joins the feeds branch's inactives with the mirror's projections and writes 'AUTO - Weekly Availability' (E=OUT, J/K/L) and 'AUTO - Game Day Status' rows through the service account (SHEETS_SA_JSON, which must be an editor on the sheet). The LLM "NFL game-day inactives check" task is redundant once this Action is seen writing rows.
- Commit ids before 2026-11-10 22:05Z: that evening main, gen-overrides, gen-patch, gen-patch2, promo-drafts and promo-studio were rewritten to replace a personal e-mail address with support@betsweep.co (author / committer lines, and 63 old versions of RUNBOOK.md and the workflow files). Files, messages, dates and order are unchanged, but every commit id on those branches changed, so an id quoted before then - in the dev log, in this file, in an old chat - is an OLD id that no branch carries any more. commit-map-2026-11-10.json in this folder maps old to new (first 8 characters; "heads" has the branch tips: main 9a65c922 -> 5f6e217f, gen-overrides a4fb7557 -> 5779bce9). Never push a clone made before that moment; re-clone. Commit as BetSweep <support@betsweep.co> only.
- Secrets: nothing in this repo holds a key. The VAPID private key, the cron secret and the service-account JSON live only in the owner's Supabase / GitHub secrets; gen/push/*.sql keep __CRON_SECRET__ / __OWNER_EMAIL__ placeholders. Never commit a file with a real value, and never post one in the summary.

## Rules
- History: dated "shipped / fixed" notes that no step depends on live in CHANGELOG.md (same folder) - read it only when debugging a feature's past; this file keeps the procedure and the mechanisms the steps rely on.
Model-first (odds are only a price); never invent results or fill missing rows with zeros; never create duplicate automations or extra artifacts beyond the Tuesday receipt; if any step fails in a way you cannot fix from the data, stop, log the failure in the dev log row, and leave the previously published site and pages untouched. End with a two-line summary of what was published.

## Calibration (calib.py) and research scripts
- calib.py holds W_MODEL (0.5 since 2026-10-20): every player-prop leg's shown "Model %" on the boards, builder, home page and live/promo pages is W_MODEL x raw hist-adjusted model % + (1 - W_MODEL) x FanDuel implied %, and edge = shown - book. build_boards.py blends at Leg Board ingestion (keeps raw_p), build_builder.py blends every player leg in one pass before the game lines are added (game lines are priced in gamelines.py and are NOT blended), home.py blends the sheet's Best Legs the same way. Ranking is unchanged; hard edge gates were halved to keep the same pools (boards best-legs +2.5, best-parlay pools -1.5/-3, home TD radar +/-2.5, floor legs -2.5, builder quick-slip value +1.5 / anchor -0.5). The sheet's Leg Board, Best Legs and the frozen snapshots keep the RAW number (that is what the calibration card grades), so a sheet edge of +5 is a site edge of +2.5. Move W_MODEL only when the season receipt's Brier line names a different weight as best for a second straight graded week; log the move.
- Game-line harness: gen/gameline_backtest.py (python3 -I gen/gameline_backtest.py; nflverse 2024-26, strict walk-forward, EPA / turnover / rest / bodies-out / weather lenses, CLV; writes out/gameline_backtest_results.md) is THE harness. gen/research/gl_backtest.py in/games.csv [--season S --week W] is the lighter 2020-26 version (univariate upset-flag rates + a one-week post-mortem print) kept for the Tuesday "why did the favourites lose" question; both reached the same answer on 2026-10-20 (no pre-kick public signal beats the closing line). Nothing from either feeds the live pages unless a season-level test beats the close two seasons running.
- Research (not part of the build, kept under gen/research/): matchup_study.py (symmetric vs one-sided opponent multiplier, walk-forward 2025-26: promoted the one-sided factor on 2026-10-20), recency_study.py (EWMA / last-3 / position-mean shrinkage / rushing level vs the plain season mean: recency weighting rejected, shrinkage k=2 queued for a sheet-level test after Week 7). Run with python3 -I <script> nv/stats_player_week_<yr>.csv ... after downloading the nflverse weekly stats.

## Other books on the betslips (DraftKings, Hard Rock) and the Hard Rock line swap (hrswap.py)
- 'AUTO - Book Odds' (FanDuelOdds.gs v2026-10-20) is joined onto every builder leg and every boards slip leg by the normalised key 'player|market|line' (First TD special-cased) in build_builder.py and build_boards.py -> l.bks = {dk:{o,s}, hr:{o,s}}. Send to DraftKings = sportsbook.draftkings.com/?outcomes=<id>+<id> (ids URL-encoded, '+' joined; confirmed for cross-game parlays 10/21). Send to Hard Rock = share.hardrock.bet/Pt0T/bet?deep_link_value=hardrock://betslip/<id> for ONE leg, hardrock://betslip/<id>,<id> (app scheme; app must be installed) for 2+ legs - the share link only ever carries one selection (owner-tested 10/21). A book button is shown when any leg has that book's price and live only when the book prices every un-started leg.
- DraftKings' and especially Hard Rock's alt ladders are sparser than FanDuel's, so many prop legs have no exact rung at that book. hrswap.py gives such legs l.alt = {dk, hr}: the book's nearest rung (within MAX_GAP per market, inside the model ladder's range +/- one spacing) with its price/id and the model's probability AT THAT LINE (probit interpolation between the two neighbouring rungs of the player's raw ladder; linear probit fit only beyond the ends; clamped monotone; calib.shrink against that book's implied price). Send to DraftKings / Send to Hard Rock use the exact rung when the book posts it and the nearest line otherwise, automatically (owner's call 10/21: one tap, no per-leg swap UI); the note under the send buttons lists every substitution ('Send to DraftKings uses its nearest line where it doesn't post ours: Chase Brown 50+ (-113) for 51+. The prices and model % on this slip are FanDuel's.') and the 'Same slip at each book' row marks a substituted price with ~. The slip, edges, fair odds and grading stay against FanDuel; a substituted line is never a promoted bet.
- Game lines at the other books: FanDuelOdds.gs v2026-10-21 adds h2h/spreads/totals + alternate_spreads/alternate_totals to the per-event call (+5 credits per game) and writes DraftKings' and Hard Rock's as 'gl|<Away @ Home>|<Market>|<Side>|<Point>' rows in AUTO - Book Odds. glbooks.py joins them onto game-line legs in build_builder.py and build_boards.py: same number -> l.bks[book] (exact); different number within 3.5 (spread) / 4.5 (total) -> l.ba[book] with the model's chance at that number (leg chance moved by the ratio of gamelines.py's margin/total normal at the two numbers; no second blend - game lines are already market-anchored); moneylines never substitute. Field names: l.bks = exact book prices, l.ba = book alternatives (NOT 'alt' - on game-line legs l.alt is the FanDuel alternate-spread/total flag the builder's floor and quick-build filters read; a clash there in v216-v220 made quick builds and floor legs skip any leg with a book alternative).
- Before pushing a JS edit to gen-overrides: extract the page's main <script> and run node --check on it (an inline // comment on a one-line template swallowed a brace on 10/21 and shipped a dead builder).

## Injury-shaped games (injweeks.py, owner 10/22) - an injury is not a role change
- Rule from the owner (TreVeyon Henderson / Corey Kiner, Week 7): when a player is hobbled or leaves a game and backups get more snaps, that is NOT the starter losing his role and NOT the backup winning it. Notice the injury.
- injweeks.py reads nflverse snap_counts_<season>.csv and injuries_<season>.csv (build_snaps.py downloads both into in/ in Step 2b, so Step 2b must run before Step 3) plus in/avail.json. A player's game is INJURY-LIMITED when his snap share fell below 75% of his own median in other games (median >= 25%) AND an injury explains it: on that week's report (Questionable / Doubtful, or Limited / DNP with an injury), on the next week's report, or he missed the team's next game. A week he sat out hurt is ABSENT. For a same-position teammate, those weeks are FILL-IN weeks only if his own share rose 8+ points AND the hurt teammate is back this week (on this week's report as anything but Out / Doubtful, or played the team's latest game; anyone OUT on the availability tab - IR, released - is never back).
- build_snaps.py sets those weeks aside before computing season / last-two / trend, so the sheet's snap-decline factor (column J, reads the Trend) no longer cuts a player for a game he played hurt; the Signal column says e.g. 'STABLE (injury wks 5,6 set aside)'.
- flags.py: form, usage, floor, snaps and main-line hit-rate reads use healthy, normal-role games only. New flags: 'Healthy again' (info: recent games were injury-limited, he is off the report or full in practice - not a lost role; the projection may still understate him), 'Playing hurt' (watch: same, but still on this week's report), 'Fill-in fading' (watch, rotational players under 60% snaps only: his bump came while a teammate was hurt and that teammate is back / may return). The sheet's Role Down signal on an injury-limited player and Role Up on a fill-in player are shown as info, not bad / good. 'Rising: X' (next man up) now requires the player's OWN last-two share to be 5+ points under his season share - a teammate gaining time is not him losing it - and never counts a riser whose gain was fill-in for a hurt teammate who is back.

## Target competition (flags.py, 10/21)
- A WR/TE leg gets 'Target competition' when a same-room body is arriving: (a) a returning starter with NO 2026 game log, entered on AUTO - Weekly Availability this week as QUESTIONABLE / CLEARED / ACTIVE with 'returning starter', 'season debut', 'first game back', 'activated' or 'back this week' in the reason (Tank Dell 10/21 - the game-log based teammate-returning check cannot see a player who has not played all year, so Step 2a MUST enter such players on the tab with that wording); (b) a receiver traded in within the last two logged weeks who drew 4+ targets in his first game (Marvin Harrison Jr. to HOU, Week 6). Depth players surfacing in the log are NOT competition (injury symptom). BAD (out of every listed parlay and quick build) when the player's own last-3 targets are below his season rate and he is not the room's primary target; otherwise a watch. Step 2a: when news says a long-absent receiver is set to play, add him to the availability tab with the wording above - that is what arms this flag.

## Coverage (Mike Clay WR-CB cheatsheet) - 'AUTO - WR CB Matchups'
- The owner loads Clay's ESPN WR-CB cheatsheet each week (PDF when he has it, screenshots otherwise - Week 7 was three screenshots transcribed by hand into rows 83-166; the Week 5 PDF load defined the 44-column layout, Week 7 added AS/AT 'Clay Matchup T/R delta' / 'F/R delta'). Primary CB = the corner with the highest alignment exposure (WR LWR% x CB RCB% + Slot x Slot + RWR x LCB%); AI-AR are sheet formulas (sample status, alignment defense rank/score, CB favorability z-scores within the week, signals, flag). Note: from Week 7 the Alignment Def Score is (16.5 - rank)/15.5 so POSITIVE = easier (rank 1 = allows the most FF points, per the ESPN key); the Week 5 rows used the opposite sign.
- flags.py reads the current week's rows (in/wrcb.json) and adds one flag to every WR receiving leg (rec yds, receptions, longest rec, anytime TD, rush+rec): 'Coverage edge' (good) when Clay's deltas are >= +8% targets AND >= +0.15 pts/route; 'Tough coverage' (WATCH, not bad - first week in the pipeline, does not gate parlays) when <= -8% AND <= -0.15; 'Coverage' (watch) when the sheet flag is DIFFICULT; info otherwise. Text names the corner, his exposure, the corner's targets/pts per route allowed and Clay's deltas. build_boards.py cov_strip() puts a 'Coverage' line on every game card: each team's receivers by projected target share with their primary corner and ▲ / ▼ / ·.
- Promote 'Tough coverage' to a bad flag only after a graded week shows flagged legs under-hit (grade Week 7 WR legs by coverage flag on the Tuesday receipt).

## Accounts (optional sign-in)
- gen/account.py holds the Supabase project URL + anon key (public by design), the sign-in dialog, the storage-sync script and the /me/ page. build_site.py imports it: every page gets the header "Sign in" button and loads supabase-js + /account.js (deferred); /me/index.html is written each build. Nothing on the site requires an account; signed in, the bs_* browser-storage keys that hold what a person built (saved slips, builder slip, trade scenarios, hand-built team, Sleeper username/league) are mirrored to the user_state table (gen/account.sql, run once in the Supabase SQL editor; row-level security = own rows only) and merged back on any device. Do not add analytics or write anything else to the account without the owner; the privacy page (build_legal.py) describes exactly what is stored. /me/ grades saved slips from site/data/box-w<W>.json (build_mydata.py); promo cards carry a Tail button (home.py) that saves the promo as a slip {id: promo-<W>-<slot>, keys: the builder keys build_promo.py puts on each leg}; totals and first-TD legs grade as pending for now.
- If the Supabase project changes, edit SUPABASE_URL / SUPABASE_ANON in gen/account.py; set GOOGLE = True only after the Google provider is configured in Supabase (Authentication > Providers) - the button then appears in the dialog.

## Home page: picks skip role-risk players; every bet has DraftKings / Hard Rock buttons (owner 10/22)
- home.py `_flagged()`: a player is never a Top Play / TD play / floor leg / next-man-up pick when the leg has a bad flag, or the player
  has a bad ROLE flag in the builder's `pf` (Target competition, Backfield competition, Rising, Limited, Snaps down, Role Down, Carries
  down, Targets down, Cold L3, Fill-in, Usage falling, Boom/bust). Trail script removes rushing / rush+rec / TD legs only. Context flags
  (Tough matchup, low O/U, main-line hit rate) do not remove a pick. Trigger: Hutchinson (target competition) and Lloyd (Jacobs back,
  Strong ahead) were Top Plays on 10/22 because top_plays() only checked a keyword list.
- flags.py Backfield competition (RBs): a same-team RB returning starter with no 2026 game log on the availability tab -> BAD for every
  other back; the text names any teammate who out-carried him last game.
- booklinks.py builds DK / HR links with the betslip rules (exact rung, else the book's nearest line, ≈ marks a substitution).
  home.py puts DK / HR buttons on play cards, next-man cards, game-line cards, the floor slip and the best parlay; build_promo.py stores
  `books` on each promo (none for First TD / Either TD / estimated rungs - wrong market) and the promo cards show
  "Bet it on DraftKings / Hard Rock".
- build_boards.py best_parlay(): the same ROLE_RISK list keeps a leg out of the board's best parlay entirely (it used to stay in with a
  6% ranking penalty and a ⚠). Context flags still cost 6% each; 3+ still drop the leg. The home page's "Best parlay" reads this file.

## Promo prices: same-game parlays use FanDuel's SGP price, never the legs multiplied (owner 10/22)
- The Week 7 TNF SGP was written as +679 and the lotto as +8850 by multiplying the leg odds; FanDuel priced them +595 and +5337 (SGP
  pricing builds in the correlation - Henderson TD + Henderson 30+ rush yards especially). Column E of 'PROMO - Promoted Bets' for a
  same-game slip must be FanDuel's own SGP price (from the betslip / the owner), and build_promo.py no longer fills a blank E for a
  same-game slip. The model % on a same-game promo multiplies the legs as if independent, so treat its EV as rough.

## First games back: projection haircut + flag (owner OK 10/23, live from the Sat 10/24 rebuild)
- Backtest (nflverse 2019-25, RB/WR/TE): in the first two games after an injury-limited game (snaps < 75% of his median, median 25%+,
  injury on that or the next week's report) players produced 0.937 (train 2019-22) / 0.938 (test 2023-25) of their all-games average
  relative to players without one; vs their healthy-games average 0.83. The projection tabs average all games, so the factor is 0.935
  ('AUTO - Settings'!B278; 1 = off). Test MAE 28.24 -> 27.80 yds. No post-bye bounce either (post-bye -0.8 PPR vs own average, n=809).
- build_snaps.py marks those players RETURN in 'AUTO - Snap Trends' column M (written in Step 2b); J2's ARRAYFORMULA multiplies the snap
  factor by B278 for them. flags.py adds a 'First game back' WATCH flag with the history (it does not remove them from parlays).
- Why: the 10/22 injury-week change (set aside limited games in the snap trend) restored first-games-back players to a healthy baseline,
  which history says overshoots (Henderson 10/22: 9 rushing yards).

## DFS salaries - 'AUTO - DK Salaries' (added 2026-10-25)
- DraftKings: fully automatic. DKSalaries.gs (in the sheet's Apps Script project, separate file from FanDuelOdds.gs, no onOpen) reads DraftKings' public NFL lobby, picks the classic main slate (Featured tag, else most games, else soonest), and writes DraftKings' own player-list CSV (A:I) plus Updated / Draft group / Slate / Start (K1:L4) to 'AUTO - DK Salaries' every 3 hours (trigger made by installDKSalaries). On a failed pull it keeps the last list and writes 'Last error' in K6:L6. build_dfs.py embeds the list unless the slate started 2+ days before the build; the page loads it for DraftKings automatically, and a viewer's own imported file (showdown, other slate) takes precedence until the week changes.
- FanDuel: no public salary feed (it sits behind a login), so viewers import FanDuel's 'Download players list' file: drop it on the salaries box, choose it, or paste it. The page explains how to get the file on a phone (desktop-site mode in Safari / Chrome). Planned for Week 8: the owner drops the FanDuel file into the process each slate so FanDuel loads automatically too.

## Upgrades shipped 2026-10-26 (owner-approved list; nothing here changes a projection)
- Builder matchup chip + "soft matchups only" filter (build_builder.py isSoft): every player leg shows its opponent's rank vs that stat and position (season, L3; #1 allows the most) under the player line; the filter keeps legs ranked top 12 on both (game lines have no rank and drop out). Same definition everywhere the owner asks "does it pass the matchup test".
- "Build me a +N" in the builder's slip panel (build_builder.py genRun): target price, clean / soft / leave-out filters, 3-8 legs; scope = the game picked in the filters (same-game) or the whole slate with one leg per game. Beam search over the most likely open legs, finalists re-priced with joint() (model %) and with FanDuel's implied probabilities through the same correlations; same-game prices shown with ≈ as an estimate (0.85 / book-joint + 0.15, fitted on the owner's 10/25-26 quotes). Top 3 shown, "Load into my slip".
- Promo cards (build_promo.py): the slip's model % is now the builder's correlated joint (Gaussian copula with bd corr / glcorr, 100k draws, seed 7); the old leg product is kept per promo as p_indep. Tuesday (Step 5), after grade_promos.py, score both on every graded same-game promo: Brier of p vs Brier of p_indep against Cashed=1 / Missed=0, and write one dev-log row with both numbers and n. Do not switch methods on fewer than 20 graded same-game promos; report and let the owner decide.
- Promo checks (build_promo.py promo_checks): a card is HELD BACK (not shown on the home page) when a leg's player is in the builder but that market / line is not, when a game-line text matches lines in several games (write totals as 'Over 43.5 (KC-SEA)'), [10/29: when the row has its own FanDuel link / share code in F, only the several-games ambiguity still blocks - an unmatched leg becomes a warning and the card shows with 'Model price not available for every leg' (the 777s row: Jacobs Rush + Rec 70+ is not on FanDuel's current ladder, which only has 81+)] or when a game line comes from a different game than every other leg of a one-game slip. Warnings only for players missing from the build (their game started - the builder drops started games) and legs without a model price. The run prints 'PROMO CHECK FAILED - slot N ...'; put each in the summary and the dev-log row. Never edit the owner's row to make a check pass.
- Live promo grading on the home page (home.py PROMO_LIVE_JS): while a promo's games are on, the page reads ESPN's scoreboard + summaries every 60 s, marks legs ✓ / ✗, labels a card "Busted: <leg>" and hides it once that leg's game is final; all legs hit = "Cashed". A player with no box line stays open (inactive = FanDuel void). Display only; Tuesday grading from the game log is the record.
- My BetSweep exposure card (account.py): for the latest week's saved slips (+ the working builder slip), every player in 2+ slips with the stake and to-win riding on him; a line calls out anyone in more than half of the open slips. Also fixed 10/26: a syntax error ('+bet<small>') that had blanked the /me/ page script (live hot-fix 0d71827).
- Season page "Model vs market" (build_season.py disagreements_block): tally + game-by-game ledger of big game-line disagreements (win % 10+ pts off FanDuel's no-vig, margin or total 3+ pts off the line), 1u on the model's side at FanDuel's price (-110 when the archive has no odds). Display only. Promotion rule: the model's side may feed picks in a market only after 40+ graded disagreements there with positive units AND a model Brier below the market's on those games in both halves of the sample - then ask the owner.

## Game confidence + market's script (shipped 2026-10-27, owner 10/26 "where we're lacking")
- confidence.py, called by build_boards.py for every card. Display only: no projection changes.
- Grade = sum of flag points: market gap (model margin 3+ off FanDuel's main spread = 2, 5+ = 3; total 4+ off = 1), line moved 1+ pt since the first archived model call this week (2), QB change / starter with <=2 starts / QB questionable (2 each), newly-out players who played one of the team's last two games carrying 20%+ of targets or 25%+ of carries (1; 35% / 40% = 2), boom/bust QB vs a top-10-tough pass defense (1). 0-1 HIGH, 2-3 MEDIUM, 4+ LOW (LOW opens by default). Context (rest, bye, division, road) shown, scores 0.
- Market's read: endings from FanDuel's spread + total with the sheet's own formula (SD 13.5, blowout 9.5, shootout 50.5). The best parlay is weighted by the market's endings when a line exists (model endings otherwise) - backtest gbt/results.md (2019-26 nflverse closing lines, train 2019-23 / test 2024-26): market endings log-loss 1.245 vs formula 1.315, margin MAE 9.48 vs 10.27; best blend weight on the market = 1.0. The strips and the model's bar are unchanged.
- "Hit either way": best-parlay candidates with 60%+ chance under all four endings, no risk flags, priced within 3 pts of fair; up to 4, one per player.
- Summary card "Trust least" lists the 5 most-flagged games. Season page "Game confidence, graded" table: our margin miss vs the market's by grade, from 'AUTO - Confidence Archive' (step 2c). Do not re-weight flags until each grade has 30+ graded games; report the table in the Tuesday log row.
- SHIPPED 10/26 (owner: "whatever gets us closer to winning"): 'V2 - Game Scripts'!A5 now reads 'AUTO - Market Team Points' (new tab): per team, FanDuel's main spread + total for this week's game (main = odds closest to -110, game matched on both full team names in 'AUTO - FanDuel Game Lines') -> implied points (total - spread)/2; falls back to 'AUTO - Team Score Projections'!K (our formula) when no line is posted. Team Score Projections itself is unchanged, so player projections, kickers and DSTs are untouched. The scripts now move with the line until kickoff (injury / QB news gets in). Old A5: =IFERROR(LET(t,'AUTO - Team Score Projections'!A2:A33,o,...!B2:B33,pa,...!K2:K33,pb,...!L2:L33,FILTER({t,o,pa,pb},o<>"BYE",o<>"",t<o,ISNUMBER(pa))),"") - restore it to roll back. Consequence: the season page's "Game calls vs the closing line" and "Model vs market" will show little disagreement from Week 8 on; the confidence box shows our formula's read and flags its gap to the line.

## Closing line value (owner 10/27)
- Sheet script ClosingLines.gs (copy: gen/ClosingLines.gs.txt; owner installs once: Extensions > Apps Script > + Script "ClosingLines" > paste > run installClosingLines). Every 30 min it copies FanDuel's current price for every prop line whose game kicks off within 3 hours from 'AUTO - FanDuel Odds' into 'V2 - Closing Lines' (one row per week + line, overwritten until kickoff, so the last pre-kickoff pull stays). Tab created 10/27 with its header.
- 11/5: the Apps Script was never installed, so the tab stayed empty. The price-moves Action (.github/price_moves.py closing(), :12/:42) now keeps, per frozen leg (legsnaps Latest Snapshot TRUE), the newest mirror FanDuel price pulled after the freeze and before kickoff in data/closing-w<W>.json on main; sheets_pull.py merges those rows into in/closing.json in the tab's columns (sheet rows win). Nothing to install. The closing price is only as fresh as the sheet's last FanDuel pull before kickoff ('Pulled at' says when).
- build_season.py clv_block(): joins the frozen legs (Latest Snapshot TRUE) to their closing rows (week + lowercase key) and only counts a closing price pulled after the freeze. Shows, overall and per market (20+ legs): legs the model liked (raw edge >= +5) whose price shortened, their average move in implied points, legs the model faded that shortened, and "Market agreed" = share of legs that moved 1+ pt in the direction the model leaned (|raw edge| >= 2). Weeks 6-7 have no closing prices (nothing captured then) - the card fills from Week 8. Read it every Tuesday: a market below ~50% "agreed" over 300+ legs is a market where the model has no edge - say so in the log row before promoting legs from it.

## Short bet links, 2026-10-27 (shortlinks.py)
- Owner posts bets on X / Instagram; FanDuel's addToBetslip links are 400+ characters. Every promoted bet now has betsweep.co/b/w<week>-<slot>: a landing page (legs, model % per leg, FanDuel price, "Bet it on FanDuel", "Load into the builder", Share on X) with the promo's square poster as its X/OG card (copied to /b/<code>/card.png so it outlives promo/). build_site.py writes them from out/promos.json and prints "short links: ..." - put that line in the run summary so the owner can copy them. The home-page promo card shows the short link with Copy, the Share-on-X caption ends with it, and the posters' footer reads betsweep.co/b/w8-5 instead of betsweep.co.
- Builder slip panel "Short link": stores the slip in Supabase table short_links (no sign-in) and copies betsweep.co/b/?s=<6 chars>; /b/ renders it client-side (query string, not a path, so X's crawler gets a real 200 page with the BetSweep card - GitHub Pages would 404 a path). Visits are counted in link_hits via link_hit() (owner: Supabase > Table editor > link_hits).
- One-time setup by the owner: run gen/shortlinks.sql in the Supabase SQL editor. Until then the builder button says "Short links are still being set up"; the promo pages need nothing.
- posters.py = the promo poster module (was social.py until 10/26; social.py is now the Social page). build_promo imports posters - if a run prints "module 'social' has no attribute 'slip_image'" the bundle is missing posters.py.

## Model's Best tier, 2026-10-27
- Owner's target: picks that hit 65-70%. Built as a tier, tracked honestly. Tier rules live in build_builder.py (the NT block) and build_boards.py best_parlay():
  - even: FanDuel price -135..+115 and the model 8+ pts off the price on that side (unders: model's under chance minus FanDuel's under price; needs 'AUTO - FanDuel Unders' from FanDuelOdds.gs v2026-10-27). Weeks 6-7: unders 59% (n=393), overs 55% (n=104).
  - td: Anytime TD with raw model >= FanDuel implied AND price +200 or shorter (n=18, 10-8, +34% - small). Longer prices dropped: the full Week 6 pool at any price went 9-79 and bigger gaps did worse.
  - safe: CALIBRATED (shown) model % >= 65% ("top end pulled down": raw 80%+ only hit 59%, calibrated 65%+ hit 64-68%), raw >= price, no "Cleared this line in only" warning, best rung per player+market. Out of sample (fit Wk 6, test Wk 7) the 65%+ rule hit 61.6% at heavy juice, -5.5% - it is the "safer" tier, not the money tier.
- Home page "Model's Best" section (home.py model_best) and builder ?best=1 / "Model's Best only" show it; best parlays draw player legs only from the tier.
- Frozen each run to 'V2 - Model Best Picks' (step 3a); build_season.py best_block() grades it from in/gamelog.json at the frozen odds (over: actual >= line; under: actual < line; TD: rush TD + rec TD >= 1; players with no stat row are not graded).
- Revisit after Weeks 8-9: drop any tier whose units are negative two weeks running; do not tune thresholds on the week being graded.

## FanDuel addToBetslip rejecting valid selections, 2026-10-29 afternoon (owner: "Nothing is loading on fanduel from betsweep")
- Every FanDuel link on the site (home, boards, builder, social, promos) failed with the app's "Selection not added ... network issue, or it is no longer available" from ~1 PM CT, while DraftKings and Hard Rock sends worked. Ruled out on our side: the 14:51 odds refresh returned the SAME market/selection ids for the failing legs (Golden ATD 42.619720845/48301335; 2,058 of 3,174 build ids unchanged), FanDuel's own single-leg link format (marketId=..&selectionId=.., no [i]) failed identically, and the owner's third-party tail links from X failed too. Conclusion: FanDuel-side (endpoint or app build). Do NOT change the link format on this evidence; the bracket form marketId[i]/selectionId[i] worked through Week 7. If it recurs: test FanDuel's own link from column E of 'AUTO - FanDuel Links' first, then a desktop browser; if those fail it is FanDuel. The 'Refresh FanDuel links' menu item points at a function that no longer exists (refreshFanDuelLinks) - use 'Refresh now', which writes the Links tab; the dead item is removed in FanDuelOdds.gs v2026-10-29b.

## One betslip look on every page + Post to Social everywhere, 2026-10-30 (owner: "I want the betslip to look the same on all pages. On the matchup boards I can't post to BetSweep social... make it look like on the parlay builder. Make sure there's no bugs")
- template.html page slip (#bslip; boards, live, season, fantasy, DFS, first TD, trade) now has the Parlay Builder's action area: FanDuel / DraftKings / Hard Rock pills, Save / Copy / Clear, the "Post to BetSweep Social" card and "Short link"; "Other books" and "Open in Parlay Builder" moved to small links underneath. It exposes window.bsSlipLegs / window.bsGameKo (from the page's priced legs and their ko) - the same two hooks the builder gives social.py POST_JS and shortlinks.py BTN_JS.
- build_site.py wrap() appends social.POST_CSS / POST_HTML / POST_JS + shortlinks.BTN_JS to any page that has id="postsl" and no id="sdlg" (the builder carries its own, never twice). One copy of the posting code; both modules now fall back to #bslipFlags for messages and to __BSL.week / __BSW for the week.
- Guard: if the slip holds legs this page cannot price (added in the builder, or a page with no slip prices such as Fantasy), Post and Short link stop with "N of these legs are priced in the builder... open the slip in the Parlay Builder" - a post never silently drops legs.
- Tested (local site, stubbed signed-in account): boards and builder produce the identical feed_posts row (week, 3 legs with FanDuel ids, first kickoff, +185) and short_links row; a post opens /social/#p<id>; Fantasy refuses with the guard message; one #sdlg per page; builder page still removes the template slip (no double slip); no page errors.

## Strength of schedule, 2026-10-29 (owner 10/27 "do the others"; build_sos.py, tab 'AUTO - SOS Adjust', Leg Board H z_s)
- Two blind spots in the one-sided matchup factor: a defense's "allowed" numbers depend on who it played, and a player's season average depends on who HE played. build_sos.py fits, per position-stat, team-game totals y ~ L x a[offense] x b[defense] by iterative proportional fitting (pseudo-count K=4 toward 1 + 0.35 x last season's final factor), using the sheet's own game log for weeks < W. Per player: schedule divisor D = (m + 0.5 (S - m)) / m with S = sum of b over the defenses he has faced (D > 1 = soft schedule so far, his average is inflated); opponent factor stays one-sided, 1 + 0.75 x min(0, b[opp] - 1). Multiplier written to the tab = (1/D) x that / the sheet's own factor for the stat (reproduced from the same log with the weights in 'AUTO - Settings' B210:B215), so nothing is double counted; 1 = no change; Anytime TD, pass TD and TDs are untouched.
- Validation (scratchpad sos/: backtest.py, uniform.py, vsprod.py, hybrid.py, validate.py): nflverse 2019-26, parameters chosen on 2019-23, tested 2024-26 against the ACTUAL production factor - MAE lower on all 10 stats, 10 of 10 significant by game-level bootstrap, mean -1.2% (QB pass yds -1.2, QB rush -1.1, RB rush -1.1, RB rec -2.2, RB rec yds -2.5, WR rec -0.8, WR rec yds -0.6, TE rec -1.7, TE rec yds -0.7); Week 6+ only -0.85%. Every setting in the 18-cell grid (rho 0/0.35, divisor 0.3-0.7, factor 0.5-1.0) improved all 10 stats, none significantly worse, so the uniform middle was taken rather than per-stat tuning. Symmetric factors were rejected (QB rush yds, TE rec yds got worse vs one-sided). On the production pipeline itself (frozen Week 6-7 projections from 'V2 - FanDuel Leg Snapshots' x the walk-forward multiplier vs actuals, 836 player-market-weeks): -0.7% pooled MAE, CI [-1.5%, +0.2%]; Receptions -1.5% (significant), Passing Yards -2.1%, Receiving Yards -0.2%, Rushing Yards +0.3% (ns). Week 8 is the first week whose frozen legs carry it: grade it on the season page like any other change.
- Rollback: batch_clear_values 'AUTO - SOS Adjust'!A2:W700 (the Leg Board lookup falls back to 1) and skip the build_sos.py line in Step 2b. Since 10/29 (owner: "whenever you want to get to the SOS") the Fantasy and DFS pages carry it too: build_team.py (whose loader build_dfs.py reuses) multiplies each QB/RB/WR/TE's pass yds / rush yds / receptions / rec yds by out/sos_values.json F:I, moves the full-PPR total by the stat deltas (0.04/pass yd, 0.1/rush or rec yd, 1/rec; TDs untouched), prints "SOS applied to N of P players (M moved 0.3+ FP)", and shows an "SOS +0.7" / "SOS −0.4" chip next to the snaps chip when the move is 0.3+. If out/sos_values.json is missing it prints a note and the pages run unadjusted - so build_sos.py (Step 2b) must run before Steps 3.4 and 3.5. The trade calculator is rest-of-season (season ppg + age curves), not this week's matchup, so it does not take the weekly multiplier. Rollback for the pages: delete out/sos_values.json before Step 3 (or clear the tab as above).
- Caveat: fill-in starters and anyone not on a projection tab have no row (multiplier 1); combined "A / B" legs use the first name's row, like the market multiplier.

## Trade calculator: rookie picks + TE premium (owner 10/28, build_trade.py)
- Picks were priced far below the market (2027 early 1st = 1,221, rank 66). A pick is now priced as the player it becomes, the same way every player is: his first three seasons from the draft year (70% of the expected best-ppg as a rookie, then 100%) above the flex baseline plus a tenth of his points as a floor (players on a roster get a quarter), each season discounted 20% a year from today. FantasyCalc's pick rows ('AUTO - Market Values' Pos = PICK) are now matched to our ten picks (2028 early/mid/late from the 2027 ratios) and blended 30% like players. Check 10/28 vs FantasyCalc on the 0-9,999 scale: 2027 early 1st 4,606 vs 4,034 market (rank 19), mid 2,968 vs 2,656, late 1,933 vs 2,052, 2nd 1,407 vs 1,313; 2028 firsts ~20% above market (we discount less), 3rds below (busts are zero here).
- TE premium used to lower some tight ends (the bonus lifted TE18 too, so a low-catch TE lost ground). Now the replacement level is measured in base scoring (adj0) and each tight end's bonus rides on top: with +1.0 on, 59 of 60 TEs went up, none down (Bowers 5,284 -> 7,563, McBride 4,563 -> 7,098). Test: scratchpad tradetest3.js (serves up/out on :8812, dynasty on -> pick values, then TE filter with the premium off/on).



## Players, Usage trends, Who benefits, How-to guide, slip alerts (owner 10/30: "I love all of these let's try and do them all")
- plydata.py: one per-player season view (nflverse weekly stats + snap counts + injury report, this week's builder legs, statuses from in/avail.json first). Display only - nothing here feeds a projection or a price.
- build_players.py -> /player/ (directory, search + position filter) and /player/<slug>/ (slug = name lowercased, dots and Jr/Sr/II suffix dropped, non-alphanumerics -> "-"; two players with one name get -<team>). Pages share /player/player.css and /player/player.js. "+" writes the shared slip key bs_slipk_w<W> ("player|market|line", line rounded like JS Math.round) so the leg is in the slip on every page; the bar at the bottom opens the builder. The builder's player cards link "player page" with the same slug rule (plSlug in build_builder.py) - change both together. Owner 10/31: the builder's player NAME (list rows and cards, a.pname) links to /player/<slug>/ too, and the boards' icon next to each name (news_icon() in build_boards.py, class .newsl) now opens his player page in the same tab instead of ESPN news - ESPN news stays as the "News (ESPN)" link on the player page. build_boards.py _pslug() is a third copy of the slug rule. A name with no page (deep backup) or a shared name (-<team> pages) hits 404.html, whose script sends /player/<x>/ to /player/?q=<x>. Phone bottom tabs (APP_TABS in build_site.py) are exactly Boards, Builder, Fantasy, Live, Social (owner 10/30). Fantasy: after a Sleeper league is chosen only that league shows, with a "Switch league (N)" button (build_team.py, .leagues.picked). FanDuel screenshot import (owner 11/1, slipimport.py): /me/ has an "Import a FanDuel slip" card; build_site.py writes /import.js. The visitor's browser cleans the picture up (brightest channel, dark themes inverted, x2, threshold), reads it with tesseract.js from jsdelivr, matches each leg to this week's builder data and saves it to bs_slips_w<W> with the builder's own keys (Either TD as 'A or B|Either TD|1'). Drive / quarter props are listed as not imported. The builder's Saved slips header links to it. Weather-turn pushes (owner 11/1): push/slip-alerts.ts checks Open-Meteo for open-air stadiums 6h before kickoff and alerts users whose slips hold passing / receiving overs in that game (one push per game, push_sent player 'wx|<gid>').
- build_usage.py -> /usage/ (last 3 team games vs earlier, RB/WR/TE; injweeks.py tags fill-in bumps and played-hurt dips; Out/Doubtful players are left off) and /benefits/ (newly Out/Doubtful players with a real role: teammates' snaps / targets / carries / PPR with vs without him this season, weeks he left hurt excluded, weeks before his first game not counted as missed; no "without" games -> teammates' last-3 roles, no invented split; out-for-a-while players listed at the bottom).
- build_guide.py -> /guide/ (linked from every footer and a home tile). When colours, grades, tiers or the betslip change, change the matching paragraph in build_guide.py.
- Nav: Players and Usage added to the top menu; home tiles for Players, Who Benefits, Usage Trends and the guide.
- Slip alerts (web push): /me/ card "Slip alerts" (account.py PUSH_JS, public VAPID key in account.py) subscribes the device and saves it to Supabase public.push_subs; the service worker (build_site.py SW) shows the notification. Server: Supabase Edge Function "slip-alerts" (gen/push/slip-alerts.ts, no npm packages - RFC 8291/8292 in WebCrypto, tested 10/30 by decrypting a captured push and verifying the VAPID signature) run every 10 minutes by pg_cron (gen/push/push.sql with the cron secret filled in): reads the live builder data file on betsweep.co, ESPN's injuries feed (Out / IR / Suspension = OUT, Doubtful = DOUBTFUL), every user's bs_slips_w<W> + bs_slipk_w<W>, and sends one alert per user / week / player / status (public.push_sent) for games not yet kicked off, with a same-game swap idea (model edge > 0, 45-75%, healthy, not on his slips). The rebuild does nothing for alerts; the function, its secrets (VAPID_PUBLIC, VAPID_PRIVATE, CRON_SECRET) and the cron job live in Supabase. The VAPID private key and cron secret are NOT in this bundle. Limits: ESPN's feed carries injury rulings, not healthy scratches.

- 10/30 evening (owner: "group like props ... collapsible"; "do 1-4"): player pages group props into collapsible Receiving / Rushing / Passing / Touchdowns (anytime, first, 2+, 3+) / Unders sections - his position's main group opens, the rest show a one-line summary (lines, best edge); a "BetSweep's record on him" section from in/legsnaps.json (latest frozen copy of each graded leg: VALUE / STRONG VALUE W-L and units at the FanDuel price, every-line hit rate vs book %); schema.org ProfilePage data on each page. build_site.py writes site/sitemap.xml (every page this build made, plus receipts weeks; not /me/, /b/, /fantasy/) and site/robots.txt - step 6c copies both. The owner should add betsweep.co to Google Search Console and submit https://betsweep.co/sitemap.xml once.
- Slip alerts, 10/30 evening: the function also sends live updates during games (a leg on a saved slip hits or busts, a slip cashes; ESPN scoreboard + summary box scores, the same grading as the home page's promo cards; one combined note per user per run; push_sent remembers every event) and a Thursday "Model's Best is up" note (pg_cron at 15:00 UTC Thursdays with body {"mode":"weekly"}; legs with a Model's Best tier from the live builder data). Per-device opt-outs: push_subs.live / push_subs.weekly (gen/push/push.sql adds them), toggles on /me/.
- DFS salaries, 10/30 evening (owner: "let's do draft kings and if I can just upload salaries for Fanduel you can save that across the board"): Supabase public.dfs_salaries (site dk|fd, week, slate, csv). DraftKings: the slip-alerts function's mode "dk" (pg_cron every 3 hours, gen/push/dfs.sql) reads DraftKings' public lobby + draftables (the Google Apps Script DKSalaries.gs was blocked with 403s) and stores the main classic slate as DraftKings' own CSV. FanDuel: the owner loads FanDuel's player list on /dfs/ and taps "Share these salaries with everyone" (shown only when bs_is_admin() says the signed-in account is the owner's). The DFS page loads the shared list for this week for every visitor unless they loaded their own; build-time 'AUTO - DK Salaries' embedding still works as a fallback.
- Short-link pages, 10/30 night: Save slip (writes bs_slips_w<W>, so it shows on My BetSweep, syncs, and gets alerts); /b/?p=<id> opens a Social post as a short-link page (tapping a post on /social/ goes there); /b/books.json now also carries this week's FanDuel ids per leg, so every short-link page rebuilds its FanDuel link from current ids (FanDuel re-issues prop ids during the week).
- Home page, 10/30 night (owner: "add players on the home page to my betslip without jumping to the parlay builder"): every "+ Builder" link is a "+ Slip" toggle writing bs_slipk_w<W> (multi-leg cards: "+ Add all to slip"); a bar at the bottom counts the legs and opens the betslip. Cmd/Ctrl-click still opens the builder.
- Injury-limited override, 10/30 night (owner on George Pickens: "He wasn't injured. He just lost blocking snaps to Flournoy"): 'not injury-limited' in a player's reason (column J) on this week's 'AUTO - Weekly Availability' row tells injweeks.py his low-snap games were not the injury - no first-game-back flag or RETURN haircut (build_snaps.py column M), no teammate fill-in tags; his game status is untouched.


## Risk layer: live injury / weather / owner notes on every page (owner 11/1: "Injuries and weather seem to be the biggest challenges for us today")
- Supabase table risk_feed (risk.py SQL; owner ran betsweep-risk.sql): rows `inj|<player>` and `wx|<game>` are written every 10 minutes by the slip-alerts function (ESPN injuries for on-board players before kickoff; Open-Meteo wind 15+/gusts 28+/rain 60%+ in the 24 h before kickoff, with the game's QB/WR/TE list) and expire 25 minutes after their last refresh; `note|<player>` rows come from the owner's panel on player pages (only bs_is_admin() can write them).
- /risk.js (risk.py, script tag in every page head): chips next to player names (Out / Doubtful / Questionable / Weather / BetSweep note), ruled-out players cannot be added (builder toggle + any button[data-k]), a pill when the open betslip holds an at-risk leg with "Remove ruled-out legs", and `window.BSRisk`. Class names are bsr* - the boards already use .rkc for rank chips.
- Builder: quick builds and the generator skip any leg BSRisk.avoid() marks; each betslip leg shows "Some risk" / "High risk" (riskScore: model flags bad 3 / watch 1 / good -1 plus live list out 10 / warn 3), and the slip notes count high-risk legs.
- Promo watch: build_site writes /b/promos.json; slip-alerts pushes the owner "Promo at risk" when a LIVE promo leg is hit by an injury, a weather turn or a note before kickoff (deduped in push_sent as promo|code|player|tag).
- Owner notes reach the rebuild through the GitHub Action .github/workflows/risk-notes.yml (every 30 min -> data/risk-notes.json) and Step 2a's risk_notes.py.
- flags.py (11/1, owner-directed, review in Week 8 grading): steady rain at kickoff (rain with 50%+ or any precip 70%+) is now a 'bad' Rain flag for QB/WR/TE (was a watch note for everyone) and a 'good' Rain = run game flag for RBs, like wind; lighter rain stays a watch. New 'Playing through it' watch flag: on this week's report (not Out, not practising in full) after his last game's snap share fell to 75% or less of his season share (season 45%+), when the injury-limited read has not already flagged him.
- Feeds branch (11/1): .github/workflows/feeds.yml mirrors ESPN (injuries, scoreboard, game-day inactives for games within 3 h) and builds weather.json (ESPN home team/venue + Open-Meteo kickoff hour) every ~10 min to the orphan branch `feeds`. The slip-alerts function falls back to it whenever ESPN blocks Supabase, and Step 2 reads weather.json through weather_feed.py.
- Game-day inactives (11/1): slip-alerts checks each game's summary for players listed Out on game day (inactives post ~90 min before kickoff) for games within 3 hours; they become OUT ("Inactive") in the same run, so slip pushes ("X is INACTIVE tonight"), risk chips and the promo watch all fire.
- Promo swap (11/1): the "Promo at risk" push names the best clean replacement from the same game and market (no model warning, not on the risk list, similar line, model within 8 pts) and opens /build/?new=1&add=... with the swapped slip (new=1 replaces the open betslip).
- Anytime-TD calibration audit (11/1, weeks 6-7 legs + weeks 2-7 projections): overall calibrated (32.5% predicted vs 34.0% hit; Brier .218 vs book .223); WR over by ~6 pts, RB under by ~7-10, 50%+ calls too high (60% -> 47%). No recalibration held up out of sample - re-test logit p' = -0.283 + 0.804*logit(p) once Weeks 8-9 are graded. Model-over-book "value" TD legs (edge 5+ pts) hit 20% (n=25): treat big model-vs-book TD gaps with suspicion.
- Who should I start? (11/1, owner): /team/compare/ (build_startsit.py, called at the end of build_team.py; build_site places out/startsit.html + startsit.json as /team/compare/ + data.json). Search bars with + for more players; full/half/standard scoring and Best bet / Safe floor / Upside modes; the pick = projection adjusted for injury status (live risk list too), flags and the floor/ceiling band from his own game-to-game spread; reasons name the projection gap, matchup ranks, volume, snaps and the top flag. Linked from the Fantasy menu and a banner on /team/.
- Stale eligibility fix (11/1): 'V1 - Eligible Fantasy Projections' still carried Week 6 opponents and marked Saquon Barkley, Stefon Diggs, Caleb Williams, Jordan Mason and 17 others OUT/IR on the Week 8 Fantasy page. build_team.py now counts a V1 designation only when its opponent is this week's opponent, and this week's availability tab (CLEARED / ACTIVE / QUESTIONABLE) overrides it. Live /team/ data was patched 11/1 against ESPN's injury report.

## Picking better legs (owner 11/1 after SNF: "Can we identify when the model's projections are more likely to be wrong and adjust?")
- Study 1 (nflverse 2019-25, fit 2019-24, test 2025 + 2026 wk1-7): the closing spread predicts margin far better than any baseline (MAE 9.7 vs 11.1) and P(favorite wins by 14+) = 17% / 24% / 37% / 48% for spreads 0-3 / 3.5-6.5 / 7-9.5 / 10+. Players lose snaps in ACTUAL blowouts (WRs -7.7 pts of snap share, -12% targets when won by 17+; veterans -10 pts) but the pre-game spread predicts only ~1 pt of it, and a spread-based player multiplier did not hold up out of sample - not promoted. Veteran WRs on 7+ point favorites: -13% rec yds, -15% PPR (2019-24, n=137; 2025 n=24 same direction) -> flags.py WATCH "Blowout rest risk" (FanDuel spread from gamelines.json first, nflverse spread_line second; veteran = 8+ years or age 30+ from in/roster_2026.csv). Big underdogs do NOT get extra pass volume pre-game (team attempts -3%).
- Study 2 (graded legs Weeks 6-7, n=3,298): model 10+ pts above FanDuel said ~65%, hit ~50% (still +6% units - right direction, overstated size); small samples (<=3 games) the book was better; passing-yards legs hit 64% vs model 52% (model low); a 50/50 model-book blend beat the model alone in both weeks out of sample. build_builder.py adds WATCH "Market disagrees" on legs 10+ pts above the book and INFO price-shop notes ("Better price elsewhere" / "Best price: FanDuel", 3+ implied pts vs DraftKings / Hard Rock on the same leg). Re-test the blend on Week 8 before it changes edges.
- Pending study: red-zone share vs TD history for anytime TDs, target/carry-share trends, neutral pace / pass rate, opposing defensive starters out, QB scramble vs pressure (nflverse play-by-play).
- SHIPPED 11/1 (owner: "You have my OK to change whatever you think needs to change ... to get our overall percentage higher"): builder leg % = 50% model + 50% FanDuel implied for yardage / reception / longest-catch legs (Anytime / First / 2+ TD keep the model; game lines unchanged). Weeks 6-7 out of sample: log loss better than the model alone in both weeks; the 200 likeliest legs hit +1 to +2 pts more. Edges are about half their old size (same order); the parlay generator's edge floor moved -0.04 -> -0.02 to match. l.pm = the model's own %. Re-check with calib_market.py every Tuesday; revert if the blend loses to the model two weeks running.
- SHIPPED 11/1 (owner: "Start with 1-4"): (1) listed parlays stay short - boards best parlay is already 2-4 legs, builder quick builds 3/4/5, generator default 4 (the owner can still pick up to 8 by hand); promos the assistant proposes aim for 3-5 legs and climb a rung instead of adding legs. (2) No -250-or-shorter legs in quick builds, the generator or the boards best parlay unless the leg's % is at or above the price (model + market). (3) Builder player cards default to the rung 10-25% under the projection (best edge among those; Longest Reception and TDs keep the -110 rule). (4) Model's Best: Longest Reception dropped, Rushing Yards need raw model 5+ pts over the price; the boards best parlay uses the same rules.
- Returning starters on the boards (11/1, owner: "How come Charbonnet's not on our matchup boards"): build_boards.py adds a row tagged RETURNING STARTER for this week's availability rows (CLEARED / ACTIVE / QUESTIONABLE) whose reason says "no 2026 game log" (RB/WR/TE), projected with returning.py exactly as the builder prices him (last year's share x team volume, first-game discounts). Step 2a must keep writing "no 2026 game log" in J for those players.

## Deep dig (owner 11/4: "how we can become more efficient and successful overall") - 4,929 graded FanDuel legs, Weeks 6-8
- The priced pool loses 8.1% at a unit each (49.1% hit vs 53.8% implied); FanDuel shades favorites: every price band from -130 to -300+ hit 5-9 pts under implied (-9 to -12%), plus-money legs as a whole broke even (+1.2%). "Floor" legs are the worst product, not the safest.
- By market: Rushing Yards -19% at every line depth and on BOTH sides (Model's Best Week 8: rushing overs 24% hit, rushing unders 31%) - actual/projection has a median of 0.75-0.81 with a long right tail, so a symmetric hit % is wrong. Longest Reception -12% (already dropped). Receiving Yards -7%, Receptions -7%. Passing Yards +4%: the projection runs 6-7% low, lines ABOVE the projection hit 63% (+19%), floors lose. Anytime TD +3%: scorers at +151 and up +8% (246 legs), favorites -8%.
- Edge works only at plus money: raw model 10+ pts over the book hit 50% vs 49% implied (+5%) overall, but at +150 or longer the +5-pt-edge legs went 41% vs 32% implied, +31% at 1u (150 legs, positive Weeks 6 and 7, -2% Week 8); at -200 or shorter the same edge lost 21%. Model fades (edge <= -10) lost 12% - the direction has information, the size does not.
- Model's Best Week 8 (245 frozen legs): 45.7% hit, -17% - the even tier was the worst line on the site. SHIPPED 11/4: new tier "plus" (+150 or longer, raw edge >= +5, rec yds / receptions / ATD / passing / longest; overs) leads the home page and the builder tier filter; Rushing Yards out of every tier; the safer tier off the home page; copy rewritten with the Week 6-8 numbers.
- SHIPPED 11/4 (build_builder.py, before calib): Rushing Yards and Passing Yards leg chances come from the empirical actual/projection ratio distribution of the graded legs (one ratio per player-market-week) instead of the model's symmetric number; 3-fold out-of-sample log loss (blended 50/50 with the book) better for rushing in all three folds and passing in two; receiving / receptions were worse with it and keep the model. Revert if raw beats it two graded weeks running (calib_market.py drift table).
- Also 11/4: home-page top plays skip Rushing Yards and anything -200 or shorter; the Floor legs section + floor slip are off the home page; the boards' best parlay skips Rushing Yards entirely.
- Unders (11/4 estimate on the 3,716 frozen over legs, under price = 1.07 - over implied, no real prices): unders overall break-even (-3%); the one cut that looked real was rushing-yard unders where the over is -200 or shorter (+16%, n=154) - consistent with rushing overs being the worst product. Real prices now freeze every run ('V2 - Unders Snapshots'); unders_check.py grades them from Week 9.
- Promos went 0-28 in Weeks 6-8 (all Missed). Parlays of 50-60% legs cannot post a record; PROMO_DESK now builds core slips from 2-3 plus-money edge / TD legs and adds a daily singles post (3-5 plus-tier legs) - the product whose record is worth showing.
- Efficiency (DONE 11/4, owner: "do what you think with the rebuilds"): the rebuild schedule is now 8 runs a week - morning run trig_01VKDuEUicorttyff7XL4a5D at 7:40 AM Tue/Thu/Sat/Sun (the only run that does Step 5 and the Boards Archive), afternoon run trig_011jY6sHm8qJEkssdPhd3MRu at 3:40 PM Tue/Thu, Sunday midday trig_01Gc3ve4rMdcohD7rEYcyZRz at 12:40 PM, plus the 9:52 AM Sunday weather rebuild. The Saturday bet brief (sheet-only, pre-site) is disabled - the Wednesday drafts, the Saturday check run and the boards cover it. Was: 13 Opus rebuilds a week (Tue/Thu/Sat/Sun x3 + Sunday weather) at 35-45 min each; two of yesterday's three failed on a usage limit and the Sunday inactives check has failed the same way. The sheet-mirror branch now removes the three big reads from every run. Recommended cadence (owner to approve): Tue 7:40 + 3:40, Thu 7:40 + 3:40, Sat 7:40, Sun 7:40 + 9:52 (weather) + 12:40 - 8 runs instead of 13 with nothing lost (the 12:40 Tue/Thu/Sat and 3:40 Sat/Sun runs change almost nothing).

## Live "from here" grading + FanDuel affiliate hook (11/4, owner "let's do it all" items 3 and 7)
- feeds.py (site repo, every 10 min on game days) now writes livelog.json (every in-progress game: score, period, clock, possession, red zone, full box score; rolling 10 days) and pins livelegs_w<W>.json the first time a week has a live game, from /b/live-legs.json (written by build_live.py via build_site.py: the tracked player legs with the pregame chance the page showed). Pinned once, never overwritten -> a later rebuild cannot leak in-game information into the replay. live_grade.py (gen) mirrors the page's chanceNow() math in Python; if build_live.py's formulas change, change live_grade.py the same way.
- Affiliate: template.html carries a click hook that reads /b/aff.json ({"fd": ...}); build_site.py writes it from the sheet's 'AUTO - Settings' row **FanDuel affiliate** (col A exactly that, col B the value). Value with `{url}` = tracking template wrapping the URL-encoded deep link; anything else = query params appended. Empty/missing row = {} = nothing changes. The deep links in the markup, the sheet's link formats, copied links and the Supabase shortlinks are untouched; when the owner has a tag, the shortlink redirect (shortlinks.py SQL) and the promo posts are the two places still plain - one change each, with the owner. Footer disclosure ("may earn a commission") already exists on every page.

## Context desk (11/4 evening, owner: "take news into account", "what else can we add... game importance, local news, trending names")
Shipped as RUNBOOK Step 2a-ii. Sources (all mirrored to the `feeds` branch by .github/feeds.py, which the sandbox can read via git): ESPN NFL news API, ESPN team injury pages (one beat line per player - the best role source), RotoWire / CBS / Yahoo / PFT / NFL.com RSS, ESPN core-API depth charts (hourly, with each player's ESPN injury status), Sleeper + ESPN weekly projections (hourly), nflverse injuries / snap counts / schedules (direct). Scripts: news_desk.py, depth_check.py, def_inj.py, stakes.py, role_rising.py, consensus.py, context_grade.py; flags.py reads in/ctx_*.json (CTX player notes -> flags; CTX_G -> build_boards ctx_strip() "Context" line on every game card; CTX_CB -> Corner out / questionable in the Coverage flag). First catch, before the checker was even finished (11/4 9:40 PM): Sam Darnold ruled out (quad) for ARI-SEA, Drew Lock starts; Garrett Wilson in concussion protocol; Brissett traded to BAL - none of it was in the sheet. Not done yet: referee assignments (nflverse has no 2026 referee column yet - stakes.py prints the crew note as soon as it does), Yahoo projections (OAuth), beat-writer X accounts (no API), the "Manual Opportunity Adj" lever (a production formula change - owner + backtest first). Hypotheses to grade before anything changes a number: trending-as-fade (context_grade.py), below-consensus = stale input, one-sided defense multiplier (BUF-MIN / CHI-SEA shape: the Rush/Pass Yds Matchup columns only ever subtract - test a two-sided version on Weeks 6-9 before touching it).

## Items 6 and 7 of the context list (owner 11/4 10:48 PM: "just go ahead and do 6 and 7") - tested, NOT promoted to inputs
- (6) Volume quality / snap-trend direction (research/tprr_study.py, .txt): nflverse 2025 + 2026 weekly stats x snap counts, routes proxied as offense snaps x team dropback rate. On 2025 a snap-trend multiplier (k=0.6) and TPRR x routes both beat the season average for targets (MAE 2.05 -> 2.02 / 1.99). On 2026 neither did (2.15 -> 2.18 / 2.17), and on this model's own frozen Week 6-8 projections the multiplier made rec yds worse (MAE 22.2 -> 22.6) and receptions worse (1.63 -> 1.66): players whose snap share rose 15+ pts delivered 9% UNDER the projection (n=60), those whose share fell 15+ beat it by 11% (n=29). The model's recent-game weighting and the Snap Trends factor already price role changes, if anything too hard. Decision: no multiplier; role_rising.py's flags were flipped to say so ("Role rising" = watch: do not pay extra for the name; "Snaps falling" = info: not a fade). Tuesday follow-up (Nov 10 reminder, item j): re-run with Week 9 graded - if rising-snap players under-deliver and falling-snap players over-deliver two weeks running, propose DAMPENING the role lean (shrink the recent-game weight / the Snap Trends cut), with a 3-fold OOS test first.
- (7) Referee crews (research/ref_study.py, .txt): pbp 2023-2026 + games.csv referee / closing totals, 881 games. Crew penalty and DPI rates do not persist season to season (r = 0.21 / 0.14), and 2023-24 crew rankings did not predict 2025 totals - the high-scoring crews reverted (-0.7 vs the line) while low-penalty crews ran +3.1 (n=97), i.e. noise. Decision: the crew is never an input; stakes.py keeps a one-line info note when nflverse carries the assignment (it does not for 2026 yet) and says so. 2026 penalties are up (15.1/game vs 12.7 in 2025) - league-wide, not crew-specific.

## /today/ + the morning brief (11/4 late, owner: "Sleeper, FanDuel, BetSweep - the few apps on the phone during football season")
- build_today.py (Step 3b2) builds /today/: one scroll for the day. The browser picks "today" from the kickoff stamps in America/Chicago, so one build serves Thu-Mon (a game day stays "today" until ~4 am; with no game today it shows "Next up: Sunday"; after MNF it points at receipts). Cards: FanDuel spread/total (in/gamelines.json: home team's point, Over's point) + model score/script, weather + short-week chips (flags WX / CTX_G), the news desk's notes for the two teams, the 3 best plus/TD-tier legs (home.play_card, so + Slip and the FanDuel / DK / HR buttons work), the best parlay, links to the card / builder / Game Desk / live. With 3+ games the cards collapse their looks behind a "Looks & parlay" toggle and a "Today's looks" grid (top 6 by raw-model-minus-price, cloned from the cards) leads the page. "You today": slip legs in today's games (bs_slipk_w<W> + bs_slips_w<W> vs the leg keys per game embedded in the page), your Sleeper roster vs the news (reads the username / league the Fantasy page saved, Sleeper's public API, marks your players' news red), or a "Connect your Sleeper team" row. Share = html2canvas of the first game card -> Web Share / download. manifest start_url = /today/?source=app; bottom tabs = Today, Boards, Builder, Fantasy, Live (Social moved to the menu); top menu gets Today after Home.
- /b/today.json: {"briefs": {"YYYY-MM-DD": {"title", "body", "url"}}} per game day - the Edge Function's new mode "brief" (owner/slip-alerts.ts; reference copy push/slip-alerts.ts) sends it at 9:05 am CT to every subscriber with the weekly preference on, once per date (push_sent player = __brief__<date>). Owner: deploy the updated function and run owner/betsweep-brief.sql once (secret stays in owner/; never in the bundle).
- Short view /short/ - shipped the afternoon of 11/10 as "Simple view" at /simple/ and renamed that evening (owner: "Let's call Simple view, Short view instead"): every word a visitor sees and the address say Short, /simple/ is a redirect page build_site.py writes, and a phone that stored bs_view=simple is treated as short. The generator files keep their names (build_simple.py, out/simple.html, out/simple.json, tests/simple_view.py). (owner 11/10: casual friends "want to just open up the app and everything they could want is right there and not have to do any extra reading"; "Just make sure that simple mode stays with the same overall aesthetic. Let's just push it to the site"). build_simple.py is NOT a step of its own: build_site.py calls build_simple.build() last, right before it places the page, so the page always shows this run's final promos, Sweep says lines and best parlays; it prints "wrote out/simple.html (Short view, /short/): week W, G games, E easy picks, house slip yes|none posted, Sweep says lines N" (or "note: Short view not built this run: ..." - then say so in the summary). What is on it, top to bottom: the Daily Sweep when one is LIVE and not settled; "3 easy picks" (three favorites priced -350..-140 that the model has at or within two points of FanDuel's price, risk score under 2, overs only, one per player, two per game at most, each with FanDuel ids - fewer than three qualify and the card is left out) behind one "Bet all 3 on FanDuel" link; then every game as one row (the moneyline side the model has higher, its chance, the projected score when it agrees with the pick) that opens to the game's Sweep says line, its best parlay with a Bet link, and a link to the full board. No new modelling: every number is the full site's. Looks: it is a plain page source, so the template gives it the header, fonts, palette, dark / light and the playbook background; inside it uses the brand layer's own pieces - .seg for the Short | Full switch, .bsbtn for buttons, .brush under section titles - and the home page's card and Sweep says shapes. Keep it that way: no colours or fonts of its own. Switch: Full is the default for everyone. The home page head carries a "Short view" pill (build_today.py) and the nav has the entry; tapping the pill, or "Make this my home page" on /short/, stores bs_view=short on the device, after which the bare home address (and the installed app's /?source=app) opens /short/; any other query, any hash and every other page are left alone, and "Full" on /short/ stores bs_view=full. Opening /short/ from a shared link changes nobody's home page. Kicked-off games drop out in the browser (a day with nothing left loses its heading; the easy picks go once one of their games has started), and a player ruled out since the build is struck with the one-tap button removed, because the link still carries him.
- Sweep says leads (owner 11/10: "If we're having sweep says say take the unders but our best parlay for this game says over 45.5 and Vikings ML I feel like there's an issue" / "I'd roll with sweep says more often"). voice.json "leans" (Step 1v) is the only input - the text of a line is never parsed, a game with no line has no lean, a lean naming a team that is not in the game or a total that is not under / over is ignored. With a lean, build_boards.py best_parlay() (a) drops the game line on the other side (the over under an unders call; the other team's moneyline and spread under a side call), (b) drops any leg that is 10+ points likelier in the ending the line fades than in the one it calls (unders: shootout vs close-low; overs: the reverse; a side: the other team winning by 10+ vs this one), and (c) first looks for a slip that carries the line's own game leg (the under itself, the side's moneyline or spread) and takes it when it is within 5 cents of fair, otherwise the best slip left. The chances and EV printed are never tilted by the lean - only which legs may be used changes. The card says "Agrees with Sweep says (the under)" or "Rebuilt to agree with Sweep says (...)" (hover / long-press shows what the run would have printed without it); when nothing in the -110 to +500 window agrees it prints "no build this run: Sweep says leans ..." and the game has no best parlay that run (home card, Live page and archive follow, they read out/best_parlays.json). A game without a lean builds exactly as before (checked 11/10: byte-identical slips for all 14 games). Record: out/sweep_leans.json per run, and build_calls.py writes the lean and the slip the same run would have printed without it into the archive's "Built for" cell ("close, low | Sweep says: the under | without it: Over 39.5|Total|39.5|-115 ; Browns ML|Moneyline|1|194 @ +450") so the two can be graded side by side on a Tuesday before anyone calls this rule a winner. Player unders are still not candidates for the boards' best parlay (the boards carry over ladders only) - an unders call is carried by the game under and by legs that do not need points.
- Backup QB flag (owner 11/9, after Carson Wentz for the Vikings on Monday night: "we shouldn't have had so much trust on a backup QB that's starting for an offense that was already not performing well"). flags.py Engine.backup_qb(team) fires when BOTH hold: (1) this week's quarterback is a stand-in - the projection tab's quarterback for the team (most projected passing yards, not OUT; failing that whoever started the last game) is not the one who has started most of the team's games, and he has three or fewer starts for them (or nobody is projected and last week's starter is out: "unsettled"); (2) the offense was already struggling - bottom 12 of 32 in points per game before this week (in/games.csv scores). Engine.leg() then puts a BAD flag "Backup QB" on the overs of that passing game only: the stand-in's passing yards / TDs / completions, every teammate's receptions / receiving yards / longest reception, and a receiver's or tight end's anytime / first TD. Rushing legs, a running back's TD and all unders are untouched (unders never pass through leg()). Effect: the builder shows the note and counts 3 risk points ("Some risk"; with any other flag "High risk"), the leg is out of Top Plays, Floor legs, the boards' best parlays (ROLE_RISK in build_boards.py and home.py), promo picks and the Daily Sweep. It never changes a projection or a chance. Week 10 at the time of writing: ARI (unsettled), BAL, CLE, MIN and PHI qualify. `python3 tests/backup_qb.py` checks the rule on a hand-made game log (12 cases) and, with in/ filled, which legs carry it; its last line lists this week's teams - read it on Thursdays and say so in the summary when a team on it has a quarterback who is plainly the regular starter (then the projection tab is behind, not the rule).
- Sweep says share card (build_boards.py SWEEPCARD_JS, drawn in the browser on the boards and the home page): since 11/10 evening its footer is the real wordmark (/wordmark.png, the cream letters with the red sweep - owner: "Make this the BetSweep logo when sharing sweep says"), drawn from the image the site header already loads; the word set in red type remains only as the fall-back while the image has not arrived. The take is sized to the room the footer and the leg box leave (58px down to 40px on the square card), so a five-line take with a leg still clears the logo.
- Sweep says (Step 1v): the rebuild session writes out/voice.json; build_boards.py (voice_line) and build_today.py print the game line; missing lines print nothing. Rules are in Step 1v - specific, funny, never about injuries, no guarantees.
- Fantasy page (build_team.py, 11/4 late): after a Sleeper league loads, a "The league, by the model" panel - every roster's best lineup under the league's scoring (power rankings, record, top scorer, the owner's team highlighted) and every matchup this week with a win chance (~5.2 pts of noise per starter) - with a "Share to the chat" button that renders the card to a PNG (Web Share on phones, download elsewhere). Hidden for hand-built rosters and leagues under 3 teams. Verified with a mocked Sleeper API in Playwright (6 teams, 3 matchups).

## Visual system (11/5 overnight, owner: "really think about aesthetic... make it look as good as possible", brand board attached)
Brand board = chalkboard navy with chalk plays, cream paper, one red, heavy italic wordmark + the swoosh, a hand-brushed red stroke.
Working notes with the diagnosis and tokens: research/design_notes.md. What changed (all generators; nothing in the model):
- One page-title style everywhere: a small red WEEK N over the title in the brand italic (build_site.wrap() rewrites "Week N · <b>Title</b>" into <small>+<b>; template.html .mast h1; .uw/.soc/.sp/.gd/.pd h1 for the self-styled pages). Before: three styles (tracked caps 16px in the mast, condensed 30px, italic 28-30px).
- Headings and labels in sentence case; uppercase condensed is reserved for controls (buttons, tabs, chips) and data labels (MODEL / BOOK / EDGE, LIVE / FINAL). Section titles on home, Today and the guide carry the brushed red stroke (--brush, BRAND_CSS .brush / .sec h2.t::after) - the one signature next to the swoosh. Home went from 39% uppercase text nodes to 18%; the fantasy page's seven caps labels became two.
- One control system (BRAND_CSS in build_site.py, loaded after every page's own CSS): primary = red fill, secondary = 1.5px outline, selected = inverted ink; 8px radius on every control and input, 14px on cards, pills only for status (LIVE, FINAL, BEST, confidence); condensed caps face on buttons; 36-44px tall; visible red focus ring; reduced-motion respected. Covers builder tabs, live Picks/Every leg (was unstyled Arial), players filters, refresh, Today share/live/links, slip buttons, FanDuel go buttons (kicked-off state is grey, not red).
- Palette: dark ground moved to the board's teal-navy (--bg #0e1820, --card #152230, --chalk #1c2b3a, --line #2a3b4b) in template.html, LANDING_CSS and player.css (inherits template tokens); light stays the board's cream. --redtxt (#f0594e dark / #b8261d light) for small red text so it clears 4.5:1; fills, swoosh and wordmark keep #d7332a. Contrast checked: ink/mute/good/bad all 4.8:1+ in both themes.
- Boards: Slate summary is one compact row (was a 380px chalk hero for one number); finished games no longer repeat the score under the header pill (live.py .tick.final); view buttons are secondary with an inverted selected state; help button quiet.
- Fantasy: CTA is a card with an inner red bar in the brand italic (was a red-outlined caps box); tabs "From Sleeper / Build it by hand"; form in the system face. Player page: three hero actions (Parlay Builder primary, Matchup board, News), sub line as items so a wrapped line never starts with "·", sentence-case sections. Builder: "Search" tab + a "?" help chip on phones. Home: stats line in body type with condensed figures, tighter lede, book buttons grouped, "+ Slip" as a chip. Receipts index and 404 in the brand voice ("posted slips 0–11").
- Verified (/tmp/gt, Playwright, 18 pages x dark/light x 390/1280): no JS errors, no horizontal overflow, one h1 signature on every page. Before/after composite: research/before-after-11-5.png (sent to the owner).
Rules for new pages: use the tokens (never a new colour), the control classes above, sentence-case headings, caps only on controls/data labels, cards 14px / controls 8px, no drop shadows on the chalkboard, chalk plays only in heroes.

## Efficiency pass (11/5 morning, owner: "weed out any inefficiencies we have throughout everything")
- Generators: one git branch (Step 1). The artifact bundle and Steps 1a / 7 are retired; the branch holds every file the bundle held (verified by sha256 on 11/5) plus assets/.
- Site: build_site.py writes the shared, content-hashed /s/ files (see "Static assets and page weight") - 35.6 -> 24.4 MB per build, 27 KB less HTML on every page, no Google Fonts / cdnjs requests; the service worker no longer pins /data/ files for a whole build (risk notes and price moves are hourly); the Today share button finally had html2canvas to call.
- Repo: no boards/img/ PNGs (Step 4) - they were 19 MB of binary per run, the biggest driver of the site repo's 793 MB history. Still recommended, owner's call: squash main once (`git checkout --orphan fresh && git add -A && git commit -m "squash" && git branch -M main && git push -f origin main` from a clean clone) - Pages only needs the latest tree; the feeds / sheet-mirror / promo-drafts / gen-overrides branches are unaffected. Stray branches gen-patch, gen-patch2, promo-studio can be deleted.
- Scheduled tasks: .github/gameday.py + workflows/gameday.yml write the Sunday game-day inactives (official ESPN lists from the feeds branch x the sheet mirror) to 'AUTO - Weekly Availability' and 'AUTO - Game Day Status' with no Claude session; it also covers Thursday and Monday nights. It needs the service account shared as EDITOR on the sheet; until then it exits with the fix line and the "NFL game-day inactives check" task keeps running (it failed on a usage limit on 11/2). Once a Sunday shows the Action writing rows, disable that task. Same pattern is the next candidate for the Thu/Sat/Sun pregame snapshot tasks.
- This file: dated history moved to CHANGELOG.md (149 -> 109 KB read per run).

## Injury-aware formula team score (owner 11/5)
- confidence.py Conf: after loading 'AUTO - Market Team Points' col H (our season-average formula), each team's score is adjusted for this week's absences: own main passer to date (60%+ of starts) OUT or replaced by a named starter (availability tab Forced Role QB1/STARTER beats the projections QB Role) -2.6 pts; regular pass catchers (played 60%+ of team games) listed OUT -2.4 x their season target share. Fit + every-season holdout: research/injury_team_pts.py (nflverse 2023-26) - both terms cut the formula's MAE in all four held-out seasons; opponent absences and backs' carry share flipped sign and are NOT used. Conf.formula_raw keeps the tab value; Conf.inj = {team: (pts, reasons)}.
- Flows to: confidence flags ("Our formula disagrees with the line"), builder games fa/fb + ia/ib, the Live page Model row ("Model adjusted for injuries" note when 0.5+ pts). The sheet tab itself is unchanged.

## Defense vs role (owner 11/5)
- defrole.py: per defense, the opposing QB1 / RB1 / WR1 / WR2 / TE1 (roles from per-game attempts / carries / targets before that week) - beat his own season average? (stats_player_week_2026.csv, every game) and cleared FanDuel's main line? (legsnaps main rung closest to -110). research/def_role.py is the leave-one-week-out test (Weeks 6-8): adding the defense's shrunk rate (K=4) to the model's % helped Weeks 6-7 slightly and hurt Week 8; vs FanDuel's price ~nothing. So: B = 0.25 logit per unit of rate gap (0-2 pts on a leg).
- Used in: build_builder.py (leg p / e + an info flag "vs WR1s: x/n" + l["dv"]), build_boards.py (shown %, so best parlays and edges see it, + good/watch flag), build_teams.py ("Against each role" section). Re-run research/def_role.py on Tuesdays as weeks are graded; if adding it keeps losing log loss two weeks running, set defrole.B = 0.

## Live page additions (owner 11/5 "do all of these")
- Fair live price: every open leg in a live game shows "fair <American odds>" from the live chance (no live FanDuel feed exists for props; ESPN's pickcenter is DraftKings game lines only and not confirmed live) - the user compares it with FanDuel's live price.
- My season: the Live page saves each week's settled My week legs as localStorage bs_log_w<W> (account.py SYNC includes it, so it syncs per account) and totals them by week / market / price band at 1u each.
- Share my week: html2canvas image card (record, units, cashed legs, still-alive legs) -> native share sheet, download fallback.
- Inactive alerts (push/slip-alerts.ts): swap suggestion prefers a teammate in the same stat, then a teammate, then the game; the push opens /build/?drop=<player>&add=<key>#slip (builder handles ?drop=). OWNER must redeploy the slip-alerts Edge Function for this.

## Our number vs the line (owner 11/5)
- Tuesday (after grading): `python3 -I research/gl_disagree.py <dir with games.csv + stats_player_week_2023..2026.csv> out/gl_disagree.json` (copy to research/gl_disagree.json and commit). build_season.py gl_record_block() shows the walk-forward formula's record vs the closing spread / total when 3+ / 5+ apart, plus the paper-tracked "fade our total when 5+ off" line. Through Week 9: sides 3+ 157-167 (48.5%), 5+ 68-82 - the line wins; fading sides failed the 2026 holdout (2023-25 76-58 -> 2026 6-10). Never promote a side or total because the formula disagrees with the line.

## What changed feed (owner 11/5)
- .github/feeds.py (feeds Action, every 10 min / 3 min in game windows) diffs each run against the previous feeds-branch files and appends to changes.json (7 days, 400 events): injury status changes, game-day inactives, weather tier / rain-chance (20+ pts) / wind (5+ mph) changes, new player-news items. The Live page "What changed" card fetches it from raw.githubusercontent plus /data/price-moves.json (every move on your legs, 8+ implied pts elsewhere), filters to projected skill players (live data "sk") and shows events since the user last closed the card (bs_chg_seen).

## Ask BetSweep + bet sizing (owner 11/5)
- Ask BetSweep (MOVED 11/11: it is in the site menu on every page now, ask.py - see "Early 11/11" at the foot; the builder has no box of its own). As first built: build_builder.py BUILDER_JS askAnswer() - a search box above the builder grid (also /build/?ask=<query>, in the menu). Parses player (legs + game logs + flags; last name / unique first name; ties go to the player who has the asked stat), stat (rec yds, rush, pass, rec, long, TD, rush+rec), line number and "under"; answers with FanDuel price, model %, edge, fair odds, projection, warnings and flags (incl. defense vs role) + Add to slip. "who benefits X out" lists legs whose leg or player flags mention X. No AI call - deterministic, nothing leaves the page.
- Bet sizing: stakeRow() in the builder slip and the shared template slip: quarter Kelly on the model's fair chance vs FanDuel's price, units (1u = 1% bankroll, optional bankroll field, bs_bankroll synced), capped 3u single / 2u two legs / 1u three+.

## New prop markets (owner 11/5): Passing TDs, Interceptions, Completions, Rush Attempts
- FanDuelOdds.gs 2026-11-05 pulls player_pass_tds, player_pass_interceptions, player_pass_completions (+ alternate), player_rush_attempts into 'AUTO - FanDuel Links' only (LINKS_ONLY - never the odds tab / Leg Board), ~5 more Odds API credits per game per refresh. OWNER pastes the new FanDuelOdds.gs into Apps Script once.
- newmkt.py prices them from in/stats_player_week_2026.csv: shrunk season average (k=3) x opponent factor ^ alpha; Poisson (TDs, INTs) / normal sd = c*sqrt(mean) (completions c=1.4, rush attempts c=1.6, shrink RBs toward the 8+ carry mean). research/newmkt.py: 2023-24 fit, 2025-26 test - all four calibrated; Brier vs plain average: pass TD -0.010, INT -0.013, completions -0.009, rush attempts -0.0002 (tie). build_builder.py adds the legs (sk "nm"), blended toward the price by the normal calibration pass; build_live.py tracks them in-game.

## When to fade - tests run 11/5 (owner: "is there a better way of knowing when to fade")
- Situations (research/gl_disagree.py segments, our number 3+ off the closing line, pre-2026 | 2026): no segment holds in both periods with a usable sample. Watch: short-rest games (Thursday) - our side 8-16 | 0-1. QB-change games flipped (32-40 | 2-0); early-season totals flipped (63% | 35%).
- Line movement (research/line_move.py, first vs last freeze in the calls archive): spread moves 1+ bet with the move 4-3, totals 1.5+ 2-1 - too few (Weeks 6-9). Rerun Tuesdays; with data/closing-w*.json the prop version is the season page's CLV card.
- Tested situational spots (2006-25, both decades) now show on each Live game's details strip ("Tested spot") from out/dossier.json.
- Popular players (research/star_unders.py, Weeks 6-8 main lines): no star effect - big-line overs 47.0% vs rest 47.1%. Market-wide main-line overs hit 47%. Rushing-yard unders on main lines under 40 yds went 33-25, 37-20, 37-26 (all three weeks) - unders_check.py now prints this cut at real under prices; same promotion rule (two graded weeks, 60+ legs, positive units).

## 11/6 batch ("do all of it")
- Fresh lists: risk.js stale() - a ruled-out player (risk_feed block: injury report, game-day inactive, owner OUT) hides his single-pick cards (article.play, with a "Hidden since the build" note) and puts a red swap banner on any listed parlay (.bestslip / cards with leg lists) holding him. Live, every page, no rebuild.
- Pace / PROE (research/pace_proe.py, pbp 2022-26): adding pace + neutral pass rate over expected to the dropback projection did NOT help (2025: MAE 6.34 -> 6.54 with all terms, 6.343 with PROE only). Not shipped; season averages already carry it.
- Your CLV: the Live page stores each tracked leg's price per week (bs_clv_w<W>, synced) and My season compares it with data/closing-w<W>.json.
- Value alerts: price_moves.py marks a DRIFTED move value=true when the leg's model % is 4+ pts above the new implied; risk.js chip "better price now +X"; slip-alerts pushes the owner once per key (VALUE). Owner redeploys slip-alerts.
- Track record: build_builder.py D.rec[market][band] from graded legsnaps (shown % band, 10-pt); trk() badge "hit X% of N" on builder rows when 40+ legs. Weeks 6-8: rushing yards shown 60-70% hit 56%, receptions / rec yds within ~3 pts.

## Outcome ranges / recalibration + best rung (owner 11/6)
- research/ranges.py: pricing lines from each player's own game-to-game shape (pooled by position) was LESS accurate than the model in every market - not shipped.
- research/recal.py (Tuesday re-run): shown = sigmoid(c + a*logit(raw) + b*logit(book)) per market, leave-one-week-out. Rushing yards c = -0.4 in every held-out week (X+ overs near the projection miss ~10 pts more than priced at every line size: <40 46% vs 56% implied, 70+ 41% vs 54%, lead backs 49% vs 58%), log loss 0.6954 -> 0.6713; longest reception c = -0.25. calib.shown() applies RECAL (a=0.1 keeps the model's ordering); passing yards improved overall but not Week 8 - re-test with Week 9 before adding. Receiving yards / receptions / TDs keep the 50/50 blend.
- Best rung: build_builder marks l["br"] (EV per unit at the shown %) on the best rung of each graded-market ladder priced -200..+400 when +2% or better and not in a losing zone; builder chip "★ best rung +X% EV".

## Deep-dive features #4-#8 (owner 11/6 "I'll want you to do all of them")
- Bad beat or bad bet? (build_live.py verdictOf): once a game is final, every hit / dead leg gets a chip from the work he got vs his usual (D.vol = targets, carries, pass attempts per game, Weeks < this week, 2+ games; box tgt / patt / ratt). Overs: dead + high work = Bad beat, dead + low work = Bad read, hit on light work = Lucky. Unders mirror it. Also fixed: the Live page never shipped "u", so unders showed and graded as overs - now detected from the "Under ..." market name and "u" is in FIELDS.
- Cash-out advisor + hedge (build_live.py cashBlock): open slip cards with a stake show "Fair cash-out" = live chance x payout; type FanDuel's offer for Take it / Fair / Hold. One leg left: the hedge bet on the other side that returns the same amount either way (H = payout / decimal), at FanDuel's typed price or the fair one, compared with the cash-out. Renders no longer wipe a field being typed in (render(force) + focus guard).
- Fantasy x betting: fdimplied.py adds p.fd (FanDuel ladders -> expected stats: power de-vig, K from the unders tab or 1.09 / 1.10 TDs; sum of P(X >= k), probit interpolation, geometric tail) and p.ins (main-line over on his main stat, FanDuel ids, kickoff). Fantasy page: "FD" under every player, Points switch Model / FanDuel lines / Blend (bs_fp_mode), "Insure against their stars" card (win chance if it hits, from research/insurance_shift.py: over on the main stat = +24% QB / +34% RB / +46% WR / +45% TE of his average, a TD +34 / 61 / 74 / 78%). Who should I start? shows "His FanDuel props add up to" and whether FanDuel agrees.
- Scenario explorer (scenario.py, build_builder.py): l.sc = chance under each ending [a by 10+, close & low, shootout, b by 10+] (probit.json / script multipliers for props, gamelines per-script chances for game lines), one probit shift so the endings mix back to the shown %. Builder slip panel: "What does this slip need?" (slip chance per ending per game, tap to fix an ending: legs of that game show "if shootout: X%", slip reprices, same-game correlation halved under a fixed ending).
- Sharps (social.py): Social's third tab ranks posters by CLV of posted legs vs data/closing-w<W>.json (player props; score = total CLV / (legs + 15); 5+ legs listed); "Sharp" badge for 15+ legs and score > 0.3 (top 5). No SQL change - reads open posts with the public key.

## Better projections / better bets (owner 11/6 "start on those three, then everything else")
- News edge (.github/price_moves.py news_edge on main): every Out / Doubtful / IR / inactive after the build for a player who had props -> his teammates' over legs (WR/TE for a pass catcher, RB for a back): first FanDuel pull after the news and first 3+ pt move logged in data/news-edge.json (the latency study - run it after Sunday: median minutes from news to move); legs FanDuel re-pulled without moving -> price-moves.json "news" -> risk.js chip "⚡ X out · price hasn't moved", owner push in slip-alerts (NEWS; needs a redeploy).
- Off-market: builder chip "🏷 FanDuel best by X pts" when FanDuel is 3+ implied pts longer than BOTH DraftKings and Hard Rock (about 30 legs a week; FanDuel tracks them closely, median gap 0.1), "cheaper at ..." the other way; price_moves logs them in data/offmarket-w<W>.json - grade on Tuesday (hit rate vs FanDuel implied).
- Market adoption (research/clv_fit.py): build Thu -> Fri morning, the market moved toward the raw model on 50% of moved legs (w ~ 0 in every market). Re-run Tuesday with the closing prices: python3 research/clv_fit.py build/data-*.js <mirror links.json>.
- Blend weight (research/blend_weight.py, legsnaps Weeks 6-8, leave-one-week-out): FanDuel alone beats the 50/50 blend pooled (best model weight ~0.1). By market: passing yards, rushing yards, longest reception -> 0 (book only, every held-out week for passing); receptions ~0.3; receiving yards ~0.2-0.3 (noisy); anytime TD ~0.6-0.7 (the model adds real value). NOT applied yet - owner decision; Tuesday re-run with Week 9, then set per-market weights in calib.py.
- Red-zone TD model (rz_check weeks 6/7/8, 345 legs): log loss rz 0.600 vs raw 0.605 vs FanDuel 0.614 (lost week 8 only). Now also on the boards' anytime-TD legs and the builder's 2+/3+ TD (Poisson mean moved with the anytime blend).
- Tested, not shipped: FanDuel ladder internal pricing (no monotone violations; the "outliers" are count-stat curvature); referee crews (research/referee_totals.py - high-over crews went 48.8% then 41.1% over); OL / secondary starters out (research/line_injuries.py: 1 OL starter out -2 rush yds se 2.6, 1 DB out +4 pass yds se 4); air-yards share (research/air_share.py helps a targets-only baseline slightly, research/air_vs_ours.py makes OUR projection worse every held-out week).
- Parlay pricing: graded legs return about -8 to -10% each at every price below +200; model-edge legs pay only at plus money (+9% at +120..+199, +59% at +200..+399) and lose at -130 or shorter (-8% to -23%). Builder slip flag on 2+ favorites. Live: "Same bet, several slips" note.
- Fix: Live "What changed" price moves threw on one-digit-hour pull times ('0:11') and never showed.

## Similar defenses (owner 11/6: "I want us to utilize the similar defenses")
- simdef.py = the Game preview split for every player this week: main stat (QB pass, RB rush, WR/TE rec yds) in the 3 past games against defenses most like this week's opponent vs his season average, plus how many of those 3 beat his average. Builder chip "vs similar D +41% · 3/3"; boards listed-parlay ranking uses it as a tiebreaker (+-3 pts at +-50%). Owner rule for best bets and promos: among legs that already qualify on edge, prefer the higher similar-defense split. It never changes a probability.
- Tested before shipping (research/similar_def.py): 2024-26 it did not predict the next game; graded FanDuel overs 2026: split +20% hit 46.5% vs 56.7% priced, 3 of 3 above average 45.1% vs 56.7%. TNF Week 9: Meyers +41% (65 yds) and Zay -34% (6) right, Rodriguez +28% (19) and Bateman +20% (6) wrong.
- Tuesday: run research/similar_def.py with the new week graded and report to the owner (FanDuel overs by split band and by 3/3 consistency). If the tiebreaker's picks keep losing to the price, tell the owner - his call whether it stays.

## Deep-dive batch (11/10 evening, owner: "Get to all of this")
- STEP 6c AND s/ (11/10 evening): do NOT delete the clone's s/ folder any more. Copy site/s/ over it and remove only the hashed files (site-*.css, app-*.js, tpl-*.css) that no page in the clone links - `python3 -c "import reprice; print(reprice.copy_into_clone('<clone>'))"` does the whole of Step 6c this way and is the preferred way to do it. On 11/10 the 3:56 PM run emptied s/, the template stylesheet had a new name, and /season/ and /receipts/week9/ (built that morning, not rebuilt by an afternoon run) served with no layout until the reprice's browser check caught it.
- AUTO-REPRICE: `.github/workflows/reprice.yml` on main runs `reprice.py` (this bundle) every hour at :20, 6:20 AM - 11:20 PM CT, and on demand (Actions > reprice > Run workflow: publish = all / changed / none). reprice.py is this RUNBOOK's script chain with no session: mirror -> in/, the context desk scripts (flags only - it never writes the Sheet), every Step 3 generator, build_promo.py, build_site.py, its own checks, then Step 6c as code (`copy_into_clone`), a headless-browser crawl gate (tests/gate.py) and the push. It skips itself when the mirror is over 3 hours old or the mirror's week is not the week the site serves (rolling the week, grading, the Sheet archives and the Sweep says lines stay a session's job). It re-uses the last session's Sweep says lines from /b/voice.json - build_site.py now publishes out/voice.json there, so WRITE voice.json AS BEFORE and it travels. A session may use the same code for Step 6c: `python3 -c "import reprice; print(reprice.copy_into_clone('<clone>'))"` after build_site.py copies ./site over the clone by the Step 6c rules (posts/, promo-slips/, lab/, .github/ untouched; b/, data/, receipts/, app/, season/ added to, never emptied).
- What the hourly run can and cannot freshen (measured 11/10 8:40 PM): FanDuel game lines are pulled into the sheet every 6 hours (FanDuelGameLines.gs, 0:59 / 6:59 / 12:59 / 18:59 CT on 11/10 - the first note here said "about hourly", which was wrong: 96 credits were spent between 6:24 AM and 6:59 PM, three 31-credit pulls) and DraftKings / Hard Rock with the props schedule or when the owner runs the menu item. FanDuel PLAYER PROPS ('AUTO - FanDuel Links' column Updated) had one pull that day, 6:24 AM, and the unders tab ('V2 - Unders') had not been pulled since 11/5 - prop prices are only as fresh as the sheet's own pull, which the owner controls in the sheet.
- STALE UNDERS (fixed): build_builder.py joined 'V2 - Unders' rows to the week's ladder by player + market + line only; with the tab still holding Week 9's pull, 15 of last week's under lines sat on the Week 10 board with last week's prices and selection ids (and went into Beat the model, the DET-NE Sweep says line and 15 rows of 'V2 - Unders Snapshots' stamped Week 10 - those 15 rows, 'Pulled (CT)' 2026-11-05, are NOT Week 10 lines: research/two_way.py and unders_check.py must not grade them as such). An under row now counts only when its own kickoff day is the game's day; the builder prints how many it left out. fdimplied.py ignores under rows whose kickoff day has passed. When writing Sweep says, never cite an under unless build_builder.py printed it as priced this run.
- NEWS DESK: an ESPN team-report "Out" whose own line says the player was a full participant / practiced in full / has no designation is last game's label -> QUEST, not OUT (Skattebo 11/10: "Out. ... listed as a full participant in Tuesday's practice" had put "Cam Skattebo out" in Thursday's brief). Selftest 28/28.
- UNDER OF THE DAY (under_day.py, called by build_today.py; card on the home page and the Short view; data/under-day.json): per game day the under shown at 55%+ and at or above break-even with the widest gap, "Market disagrees" legs last, questionable players skipped, no risk screen (the flags describe overs). The entry follows the board until its game kicks off, then freezes; graded from the game log; record on the card and in Track record once it has one. No qualifying under = no card.
- LINES TO CHECK (stale_lines.py, called by build_today.py; home page block, /b/stale.json): a player the news desk has OUT since the last FanDuel props pull, who had props this week or in the last two graded weeks -> his position-room teammates' legs with the note that our price predates the news. It is a list to open in the app, not a claim that FanDuel has not moved.
- THE MORNING BRIEF now leads (after weather) with the Daily Sweep when one is posted for the day, else the day's favorites, then the Under of the day; the plus-money looks no longer lead the push. THE DAILY SWEEP stays at FOUR favorites near +300 (owner 11/10 9:25 PM: "Keep it at 4" - PROMO_DESK.md rule 3a carried a three-leg default for two hours that evening and it was withdrawn). Track record on the home page leads with the Daily Sweep's record.
- SHORT VIEW: "3 easy picks" is "3 favorites" with "All three hit: about N%" (the shown chances multiplied) and a second button when DraftKings or Hard Rock pays more for the same three legs at their exact lines. tests/simple_view.py still reads #sveasy.
- LIVE: a cashed slip gets "Share the win" (a 1080x1350 canvas card, no library). The hedge helper and the cash-out advisor were already there (11/6).
- PAGE COUNTS are built and OFF: account.py PAGE_COUNTS = False. After the owner runs sql/betsweep-pagehits.sql, set PAGE_COUNTS = True and PAGE_COUNTS_SINCE to that date; the same build then adds the anonymous "+1" to the shared script and the three sentences to the privacy page.
- favicon.png is written at 96 px (was the full 96 KB logo); logo.png keeps full size.
- Model port: research/model_port/ (inventory + parity harness). Nothing on the site reads it.
- SURVIVOR PLANNER USES THE MODEL TOO (owner 11/10 9:05 PM: "I want it to be the models projections as well not just going off of fanduels lines"): build_survivor.py gives every game two win chances - FanDuel's (as before) and the model's - and the page plans on their average ("Both", the default) or on either alone; option rows show both numbers. This week the model's number is its formula team scores (builder_data games fa / fb - the projection built from the player tabs and the injury report, NOT pa / pb, which are FanDuel's implied totals) turned into a win chance. Later weeks are not projected by the sheet, so there it is the line-based margin moved by half of each team's running gap between formula points and FanDuel-implied points; those gaps live in data/survivor-model.json on the site (one per team and week, written before kickoff, merged every build - Week 9 was seeded from the 11/8 10:06 AM board). The run-log line now ends "model: N projected this week, M later games nudged by T team gaps from weeks ...": N should equal the week's games. tests/survivor_plan.py checks the road against an exact search under each of the three settings.

## Late evening 11/10 (owner 9:19-9:41 PM)
- ESPN'S STALE "OUT" TAG (owner: "Cam Skattebo says ruled out on betsweep but that's not true ... he was out last week but will be back"). ESPN's injury page keeps LAST game's Out / Doubtful on a player until the new week's report replaces it; the alerts function copies that tag into Supabase risk_feed and risk.js showed "Ruled out" and refused his legs. Three places now know better, with the same three patterns (HOPE = practising / expected to play, LATER = points past this week, FIRM = the note itself says he is out): (1) .github/feeds.py on main writes feeds notout.json every 10 minutes - src "espn" when the line's own note is hopeful (shown as Questionable), src "owner" for the calls in data/risk-clear.json on main (shown as "Good to go"; an entry lapses after its "until" day or as soon as ESPN posts a NEWER Out / Doubtful line that is not itself hopeful); (2) risk.py RISK_JS reads notout.json and never overrides a game-day inactive (detail "Inactive") or an owner Out note; (3) push/slip-alerts.ts espnStatuses() applies the same rule before it pushes "is OUT" or writes risk_feed - THE OWNER MUST REDEPLOY THE FUNCTION for (3); until then the site is right but a push can still say OUT. To clear a player by hand: add him to data/risk-clear.json on main ({"note", "by", "at" (ISO time of the call), "until" (YYYY-MM-DD)}), append a CLEARED row to 'AUTO - Weekly Availability', run the feeds workflow. tests/risk_notout.py drives a built page with both feeds faked (ESPN Out alone, + the owner's call, + ESPN's own note, a game-day inactive, an owner Out note).
- EITHER-OR TDs ARE SAME-GAME ONLY (owner: "you can only bet on 2TDs from the same game"): /pairs/ offers a second player only from the first player's game, the best-pairs list is built per game, an old ?a=&b= link across two games keeps the first player and asks for a same-game second; build_promo.py prints EITHER-OR WARNING when a promoted "A or B" leg pairs two games; PROMO_DESK.md rule 6. tests/pairs_page.py.
- THE DAILY SWEEP STAYS AT FOUR LEGS (owner 9:25 PM: "Keep it at 4").
- THE SHORT HOME PAGE (owner 9:39 PM: "Let's compact the home page a little bit. There's just a lot going on. Maybe some things can move to different or new pages. Slate probably doesn't need to be on the home page. The first section with today's game looks really good though. Just make it better"). "/" was 15,690px on a phone (18 screens); it is about 5,400 on a one-game day and 8,100 on a twelve-game Sunday. Order: head, the Daily Sweep (a slim strip while no slip is posted for the day: home.py SWEEP_JS adds .teasing), today's game cards, posted promos, Model's Best as THREE ROWS (home.best_teaser - the script hides rows already on screen in today's game card and rows that kicked off), the lead parlay, You today, three news notes, Ask the model, Track record, eight doors ("Where to next"), latest posts. The game card: a three-number strip (spread shown from the favorite's side, total, the site's score) instead of the run-on line, a kickoff countdown, one main button (Matchup board), and on a day with three or more games every card folds to head + numbers + the take with "More on this game". landing_merge.merge() composes the page from home.BLOCKS (home.sections() now keeps every block by name) and no longer appends home.py's scripts a second time - THE SECOND COPY UNDID EVERY "+ Slip" TAP ON THE HOME PAGE (two listeners: add, then remove) and put two #hsbar bars in the page.
- WHERE THE REST WENT (build_site.py, right after the home merge; fragments from build_today.py's out/today_parts.json and home.BLOCKS): /best/ Model's Best in full + top plays (left out while there are none) + next man up + the radar + every game's parlay; /slate/ the week's games (home.slate cards, live scores); /news/ every news note grouped out / limited / back with a team filter, and Lines to check; /targets/ the trade desk; /all/ "Every page", written from NAV_GROUPS. /today/ still redirects to "/".
- THE MENU (owner 9:33 PM: "make the organization of the pages more optimized where they are in the menu"): NAV_GROUPS = Today, Short view, Games (6), Betting (8), Play (3), Players (4), Fantasy (5), Results (6) - by what the visitor is doing; Betting had been one list of thirteen. The five bottom tabs are the owner's from 11/5 and did not change.
- WHERE TO NEXT (same message: "more fluid ... moving from one to the next"): build_site.py NEXT maps a path prefix to two or three doors (research -> build -> check -> track -> results); wrap() puts the strip above the disclaimer on every page with an entry (451 pages). A new page needs a NEXT entry and a NAV_GROUPS line - tests/home_compact.py fails without them.
- PHONE PASS (owner 9:41 PM: "Most people will use their phones ... Make sure it looks really good all over"), all in the shared site CSS / app script so every page gets it: (1) text that sits on the page background (titles, introductions, breadcrumbs) is 15px from the edge instead of 5 - BIGGER_CSS keeps the 5px page gutter for cards; (2) an introduction longer than ~190 characters under an h1 folds to three lines with a More button (foldIntro in APP_JS; phones only); (3) .subt notes are sentences, not five lines of tracked capitals; (4) a parlay's book buttons are one full-width FanDuel button and two half-width ones (they were three squeezed columns), a leg card's three books fill one row at 38px; (5) .sech = a section title with one "see all" pill. tests/home_compact.py (31 checks): page height both days, the moved sections, + Slip adds once, menu group sizes, a strip on every content page with live doors, title insets.
- THE SHEET'S ODDS SCRIPT, v2026-11-10 (owner 9:25 PM on more frequent props / unders pulls: "Love it. Do it."). FOUND FIRST: THE 11/5 FILE WAS A REGRESSION. It was edited on FanDuelOdds.gs while FanDuelOdds.gs.txt held the newer 10/29 text, then copied over both - dropping (1) the FanDuel UNDERS tab ('AUTO - FanDuel Unders', v10/27; last pulled 11/5 6:09 PM, which is why no under was priced in Week 10 and Under of the day had no card), (2) the 2+ / 3+ TD prices (v10/28), (3) the rule that an odds refresh keeps the DraftKings / Hard Rock game-line rows (v10/22 - every props refresh wiped them until the next lines run), (4) the game-day menu item installing both jobs (v10/29). The new file is the 10/29 text + the 11/5 markets, and adds: TODAY'S-GAMES PULLS - outside the fixed windows, every hour 9 AM-7 PM CT the trigger refreshes only the games kicking off within 9 hours when that is four or fewer (Thursday and Monday afternoons, Sunday's night game, Saturdays, holidays): about 20 credits a game against about 280 for the slate; every other game's rows stay in all five tabs as last pulled, each with its own stamp (so stale_lines.py now reads the pull time per player, not one stamp for the tab). A CREDIT GUARD - the Script property BS_CREDITS_LEFT is written by every refresh; an extra pull is skipped unless the credits left exceed CORE_PER_DAY (580) x days to the 1st x 1.15 by its cost; rows 7-8 of the odds tab's status block say what the last extra pull did and why. The Odds API resets credits on the 1st; the owner's balance (14,806 on 11/10 6:24 AM, about 560 a day used 11/1-11/10) says the 20K plan, which the fixed schedule nearly fills - the extras are about 500 credits a week and the guard throttles them when the month runs short. 100K is the next plan ($59 against $30).
  THE OWNER PASTES IT (Extensions > Apps Script > FanDuelOdds > replace all > Save, then menu FanDuel odds > Turn on scheduled refresh once). Sent 11/10 as FanDuelOdds-2026-11-10.gs.txt. Until then: no unders, no 2+/3+ TD prices, props once a day.
  BEFORE HANDING OVER ANY NEW FanDuelOdds.gs: `node tests/gs/harness.js` (25 checks). It runs the script in Node against a fake sheet and a fake Odds API with The Odds API's billing, and compares a full refresh tab by tab with the last two installed versions kept in tests/gs/ - add the file being replaced when the script changes again. FanDuelOdds.gs and FanDuelOdds.gs.txt must be the same text (the harness checks); edit one, copy to the other.
- PAGE COUNTS ARE ON (account.PAGE_COUNTS = True, since "November 10, 2026"; owner 9:25 PM on the SQL: "On it"). The request fails quietly until sql/betsweep-pagehits.sql has been run and counts from the moment it has; the session cannot reach Supabase to confirm. Reading the counts: the two queries at the foot of that SQL file.

## Early 11/11 (owner 12:15 AM): Ask BetSweep in the menu, Theme on My BetSweep, Short view on the home page only
Owner: "Can ask betsweep just be on the Menu? I'd want this on the menu of every page. And then it doesn't have to be actually on any page itself it can just be in the menu. Also put theme in My Betsweep rather than the menu. Put short view access just on the home page not in the menu."
- THE MENU IS NOW: the Ask BetSweep box, Today, and the six groups (Games, Betting, Play, Players, Fantasy, Results). build_site.py NAV_GROUPS has no Short view and no "Ask BetSweep" line; sitenav() puts ask.form() first inside .tabs (first thing in the open menu on a phone, the right end of the tab row on a wide screen - CSS order) and no longer writes the Theme group.
- ASK BETSWEEP = ask.py (form(), CSS, JS). CSS rides in the shared stylesheet (NAV_CSS), JS in the shared app script (APP_JS), so every page gets the same one. NO PAGE HAS AN ASK BOX OF ITS OWN: the builder's box (#ask, askAnswer and friends) and the home page's "Ask the model" section (#tdask) are deleted. Do not add one back to a page; change ask.py.
  - What it reads: /b/ask.json (build_site.py writes it right after placing the builder) = {week, src}; src is the Parlay Builder's own data file, read as text and parsed - never loaded as a script, because /team/, /trade/ and /dfs/ keep their own data in window.__BS. On /build/ it uses the board already on the page. Plus /b/players.json, so a player with nothing on the board is still recognised ("FanDuel has no lines for him on the board right now", his page, his game's board). The build stops if it cannot find exactly one builder data file.
  - What it answers: player + stat (+ line, "under"), a player, a last name two players share ("Which one?"), a team (codes only in questions of three words or fewer - "was", "no", "car" are English), "who benefits X out" (only notes about an absence: Fill-in volume and the like; when the only notes are about his RETURN it says he is back and lists who loses work), "best" / "safest" / "plus money" / "best td" (the Model's Best tiers the model assigned, minus ruled-out players - not a new ranking). Legs of games that have kicked off are never offered. The header line of every answer says which board it read ("Week 10 board, built ...").
  - Add to slip stays on the page: it writes bs_slipk_w<week> and dispatches a storage event so the page's own slip buttons and bars repaint (home, boards, player pages, the risk pill all listen). On /build/ it goes through window.bsSlipToggle / bsSlipHas / bsSlipCount (build_builder.py, next to toggle()), and the builder fires a 'bs-slip' event from renderSlip() so the open answer repaints. Same two refusals as the builder: a started game, a player the risk layer has ruled out.
  - The written answer (the old home-page feature: POST {mode:'ask', q} to the slip-alerts function, signed-in, 20 a day) is the link under every board answer, "Ask the model for a written answer". Signed out it asks for a free account and opens the sign-in box. The privacy page says exactly this (build_legal.py, "Ask BetSweep"; date 11/11).
  - ?ask=<question> on ANY page opens the menu with the answer (the builder's old /build/?ask= links still work).
  - The hint under the box ("Try Jahmyr Gibbs 90+ rush yds, Ravens or best td") is picked per build by build_site._ask_example(): the latest-kicking game with props, the rec / rush rung the model likes best among 30-75% chances, full name; the home team of the week's last game. On a wide screen the hint is a small panel that shows while the box has focus.
- THEME: one row under the title on /me/ (account.me_page, .thm.methm; styles in ask.CSS). The app script binds every .thm group on a page. bs_theme stays a per-device setting (it is not in account.py SYNC). Signed-out visitors had no menu path to /me/, so account.js adds a "My BetSweep" line to the menu when nobody is signed in (.mme) and removes it on sign-in (the header pill does that job).
- SHORT VIEW: the only link is the home page's own button (build_today.py #tdsimple). Gone from NAV_GROUPS, from the NEXT doors of /best/, /how/ and /guide/, and from /all/'s "Start here". /short/ itself, its "Make this my home page" switch and the /simple/ forwarder are unchanged.
- EVERY PAGE MEANS EVERY PAGE: rechrome.py. A build only wraps the pages it makes; the weekly receipts (Tuesdays), /season/ (when a week is graded) and earlier weeks' short-link pages kept the menu of the day they were built - on 11/11 that was 26 live pages on three generations of menu (/receipts/week6/ had October's flat ten tabs; /season/ had missed the 11/10 regroup). build_site.py now ends by calling rechrome.refresh(): every page that will be live after the copy and has the site menu but not this build's gets a copy in ./site with the menu block, the shared stylesheet link, the shared script link and the bottom tabs replaced (pages from before 11/5 lose their inline menu styles and inline app script for the shared files) and "Where to next" added when missing. Nothing else in the page changes. Pages in PROTECTED folders are never read; a clone-only page in a folder the build replaces wholesale is not brought back. The build prints "rechrome: N older pages given this build's menu". After the first publish N is 0 until the menu, the shared CSS or the shared script changes again.
- ALSO FIXED ON THE WAY: on a wide screen a signed-in visitor had a ninth tab, "SIGN OUT", next to the header's Out button (the line was added for phones on 11/5) and it wrapped to two lines under 1,320px - hidden above 1,240px now; no tab wraps (white-space:nowrap); the ask field narrows (210px down to 104px) before the row can overflow.
- TEST: tests/menu_ask.py (about 60 checks: every menu has the box once, no Theme or Short view in any menu, one shared script and stylesheet site-wide, the card's numbers equal the board's, add / remove, the builder's slip without a reload, kickoff, ?ask= links, Theme on /me/, 1,241px and 1,366px signed in and out, the older pages). Run it against the scratch copy of the clone - only that has the older pages: BASE=http://127.0.0.1:8803 SITE=/tmp/clonecopy python3 tests/menu_ask.py

## 11/11 8:20 AM: suggested legs on Beat the model (owner: "suggested legs around -110 that we can scroll through to build our five. Include percentage and position ranking in that stat vs defensive matchup in that stat for each leg")
- build_beat.py writes beat.json "sug" = [key, pos, kick, [[stat, offense rank, defense rank], ...]] and the page lists it under the five slots (#btsug): priced -125 to +100, one rung per player + stat + side (nearest -110), model 50%+ only, most likely first. Overs show by default (the model's top of this list is a wall of rushing unders); Unders and QB / RB / WR / TE are chips. Tap adds or removes; the five-leg and one-per-player rules, kickoff and the risk layer's ruled-out players apply.
- The pair is the builder's matchup pill: his team's rank at his position in that stat (offranks.py, 1 = produces the most) vs the opponent's rank against that position (sheet defense tab, 1 = allows the most). Colors flip on an under so green always helps the leg. Rush + Rec shows two pairs (rush, rec); Longest Reception uses rec yds; TD legs use the position's TD column. A leg with no rank column is not suggested.
- NOTE: recomputing the defense tab from the mirrored game log matches the sheet in 331 of 480 cells (max 12 ranks apart): the mirror's game log lacks low-volume players. The page uses the sheet's tab for defense, as the builder does; the offense ranks come from that thinner game log.
- 8:28 AM (owner: "Having this same best legs where you can scroll and add to parlay on the parlay builder page would be cool"): the rules moved to sugmatch.py (shared). build_builder.py puts DATA["sug"] on the board and a sideways strip "Best legs near -110" (#bq) above the grid: same chips, each card adds to or leaves the slip through toggle(), repaints on 'bs-slip'.
- 12:10 PM (owner: "Make it so you can add your 5 legs from beat the model into your betslip"): #btslip under Lock in five writes the picks to bs_slipk_w<week> (the shared slip; the beat key is the slip key), skips games under way and ruled-out players, and shows "Open betslip (n)". Works before or after locking.

- 11/11 1:38 PM, WEEK 10 WR-CB CHART (owner upload NFL26_CS_WRCB_Week_10.pdf; "Add these to receiver face-off and use it to help with what sweep says, and what we're choosing for parlays"). Loaded to 'AUTO - WR CB Matchups' rows 341-424 (84 receivers; CHI, DEN, PHI, TB on bye), read back cell for cell through the mirror. HOW TO LOAD A WEEK: page 1 parses cleanly with pdfplumber words bucketed by x (the Z% sits 1px above its row - attach it to the nearest row); page 2's "Season" rows give AD-AG keyed offense|defense. Primary CB = the listed corner when the row has the S (shadow) mark, else the defense's corner with the highest alignment exposure. From Week 10 the constant and derived columns (A, B, F, G, T, AH, AI-AR) are ONE ARRAYFORMULA each in the block's first row instead of a formula per row (same results; the per-row version is 30 KB a week through the Sheets tool). STANDING RULE: when writing Sweep says lines and choosing slip legs, read the week's chart - name a Coverage edge (Clay +8% targets and +0.15 pts/route or better) or a shadow in the game's line without telling the reader to play anyone who is not the pick, and do not lean on a receiver's overs against a shadow or a Tough coverage row.
- 11/11 3:50 PM, TWO GRADES (owner: "Run em"). (a) MAIN-LINE UNDERS, Weeks 6-9, 1,615 main lines (ladder rung nearest -110, latest freeze, players with a stat line): rushing overs hit 42.9% (n=312; every week 41.6-45.5%), so a rushing under at -114 won 57.1% against a 53.4% break-even. But the model's own rushing number does not sort them: where it had the OVER at 50%+ the under still hit 59% (n=137); its 70%+ unders hit 41% (n=17); with real under prices in Week 9 its 60%+ rushing unders went 13-15. Receptions is where the model is right: unders it gave 60-70% hit 61.5% (n=122), 70%+ hit 69.8% (n=53). Receiving yards unders are overstated (says 64%, hit 54%, n=89). Passing yards: the model has leaned the wrong way (n=112). NOTHING CHANGED on the site from this yet. (b) WR-CB CHART, Weeks 7-9 (research/wrcb_grade.py <run in sm/in>): Clay's matchup delta shows no signal - "Coverage edge" receivers went over their receiving line 54% (n=37), "Tough coverage" 52% (n=23), softest third by delta 45% vs toughest third 51%, and the sign flips week to week. The sheet's own CB Matchup Flag did better (FAVORABLE 56% over, n=25; DIFFICULT 39%, n=36) on a small sample. Shadows: 3 graded, no read. So the chart stays a note, not a projection input, and the boards' arrows should move from Clay's delta to the sheet flag only if two more weeks agree.
- 11/11 4:15 PM (owner, after the two grades: "just do the first 2. I like the coverages" - the coverage sentences and arrows stay as they are). (1) build_builder.py RUSH_UNDER_RATE = 0.57: every "Under Rushing Yards" leg shows the flat graded rate (l["flat"] = 1; the later blend and defense-vs-role passes skip it; raw_p / pm keep the model's number so the Tuesday unders freeze and unders_check.py are unchanged). Its flag says so. RE-FIT THE RATE each Tuesday from the main-line grade (Weeks 6-9: 57.1% of 312); drop the override if the model's rushing number starts sorting them. Effect: rushing unders no longer top the suggested lists on Beat the model and the builder. (2) under_day.py: receptions unders first, rushing second, receiving / passing yards last (then the old order: no "Market disagrees", widest gap).

### Under of the day skips an under the coverage disagrees with (owner 11/11 4:57 PM)
`under_day.soft_draws(in_dir, week)` reads the week's rows of in/wrcb.json and lists every receiver with a soft corner: the boards' green arrow
(Clay T/R delta >= +0.08 and F/R delta >= +0.15) or the sheet's CB Matchup Flag = FAVORABLE. `candidates(bd, soft)` drops Under Receptions and
Under Receiving Yards for those names, so the next-best under takes the day's card. Players not on the chart (tight ends, backs) are untouched.
If the chart has no rows for the week, nothing is skipped and the build prints a note. Same rule when hand-picking slip legs: no receiver
under against a soft draw, no receiver over against a shadow or Tough coverage.

### The home page is built once more after the promos (11/12)
reprice.py ran build_today.py before build_promo.py, and each workflow run starts with an empty out/, so a Sweep added to the PROMO tab never
reached the home page hero (11/12: "Daily Sweep: Wet Work" was in /b/promos.json and at /b/w10-1/ but the hero showed only the teaser). BUILD
now has a "today (with promos)" pass right after "promos". Check after any promo publish: `grep -c "<the slip name>" index.html` must be 1+.

### Winners section on the home page (owner 11/13)
`home.winners_block(IN)` lists every row of the PROMO tab whose Result is a win (sweep.res_kind == "W"), newest first, up to six: name,
FanDuel price from column E, the legs, what $10 won, a link to /b/w<week>-<slot>/. It reads only in/promos.json (all weeks), so a win stays
up after its week ends; a leg's final stat is added from in/gamelog.json when that week's row exists, never guessed. The date line comes from
the Posted column (YYYY-MM-DD) - fill it when grading. The section sits right under the Daily Sweep hero and is absent until there is a win.
First entry: Week 10 "Daily Sweep: Wet Work" +302 (WAS 24, NYG 21; Diggs 83 rec yds, Skattebo 44 rec yds, total 45), graded from ESPN's box 11/13.

### No under on a player whose role is growing (owner 11/13)
Austin Ekeler under 1.5 receptions was the 11/12 Under of the day and the first draft of that day's Daily Sweep; he caught 4. He carried
Fill-in volume, Role Up and Healthy again, with both other Washington backs out, in a rain game. Those are "good" flags, so the risk score
read the under as clean (0) - the score does not know which side of the line a leg is on. `under_day.role_against(l, pf)` now drops an
under when the player's or leg's good flags argue for the over (AGAINST: growing role, hot form, soft matchup, plus Targets up / Trail
script for catches and Carries up / Lead script for rushing). Hand-built slips follow the same rule: before any under, read the player's
flags as if the leg were the over - if they would make us like the over, the under is out, whatever the risk tag says. When the owner
pushes back on a leg, re-check that leg from scratch.

### /slate/ ("This week's games") retired (owner 11/13)
"We already have all that info on other pages." build_site.py no longer builds or links it: out of the menu, the next-door strips
(/survivor/, /teams/, /dfs/ point at the Matchup Boards instead) and the sitemap; the home page's "All N games this week" goes to /boards/.
site/slate/index.html is a noindex forwarding stub to /boards/ so old links and bookmarks still land somewhere. home.slate() still feeds
nothing public; leave it until the next clean-up.

### A still-linked stylesheet is put back automatically (11/14)
The Saturday boards session replaced s/ wholesale (commit 3afd734) and dropped s/tpl-14c6dc7c9d.css while /receipts/week9/ and /season/
still linked it; those two pages lost their styling and the gate held the next publish ("MISSING FILE ... 404 /s/tpl-..."; the owner got
GitHub's "Run failed" email). Fixed by restoring the file on main (2ffd475). reprice.copy_into_clone now restores any hashed s/ file that
a page still links from the clone's git history, so this heals on the next publish. The boards session itself still needs the same care:
it must add to s/, never replace it.

### Traded QB's newer markets follow FanDuel's game (11/14)
Kirk Cousins (LV -> MIN 11/10; Fernando Mendoza starts for LV) had his Passing TDs leg filed under LV-SEA: newmkt.Pricer takes the team from
the player's last game log. The sheet itself was right (projection tabs and availability have him MIN, Mendoza LV QB1). build_builder now
checks the FanDuel row's game name (links column I) and, when the pricer's team is not in that game, takes the team the projection tabs give
him for that game. The Week 10 slips built in chat never used that leg.

### Slip import reads alternate spreads and totals (owner 11/14)
"When I import a slip with alt gamelines, it doesn't import correctly saying game line not on this week's board." FanDuel prints alternate
lines in brackets - "Tennessee Titans (+19.5)" / ALTERNATE SPREAD, "Over (40.5)" / ALTERNATE TOTAL POINTS - and the importer's patterns
wanted the number bare at the end of the line, so every alt line failed (main lines with a unicode minus, "Green Bay Packers (−3)", too).
slipimport.parse now accepts the brackets, a −/–/~ minus or a lost sign (tries both, keeps the one that team has), and matches a total
inside the game header the legs sit under (FanDuel prints "X @ Y" above the legs, so before this a total could land in another game).
Test: `node tests/slipimport_altlines.js <builder data json>` - four screenshot texts from 11/14, every leg must read OK.

### Imported totals load into their own game; totals graded on My BetSweep (owner 11/14, second report)
The owner's imported 12-leg game-line slip loaded with all seven totals in DET-NE. A total's key ("Over 49.5|Total|50") has no game in it;
the builder puts each one back in its game from bs_slipg_w<W> ({key: [gid, ...]}, slip order), but the importer never wrote that map, so
every total resolved to the first game with that number. slipimport now builds the map from the matched legs (gmapOf), writes it when it
loads a slip, and saves it on the slip (g) like the builder's Save slip; My BetSweep's "Load into betslip" passes it too. Every total now
carries its game (builder too), so My BetSweep grades totals from the final score instead of "totals need the game"; totals saved before
11/14 without a game stay ungraded rather than guessed. Test: `node tests/slipimport_load.js <builder data json>` - the owner's slip, all 12
legs must resolve to their own games.

### Every place a slip travels keeps each total's game (owner 11/14, Social post)
"Can this show the games? How do we tell what under it's taking?" - his 12-leg Social post listed "Under 49.5 game total" with no game. Worse,
Social's Tail on FanDuel re-resolved each leg's FanDuel ids by key alone (fdmap), so every total with a shared number would have opened the
first game's market. Fixed together: Social shows "· DET vs NE" on every leg; fdmap also carries key@GAME for game lines and fdIds uses it
(never the bare key for a game line); Social's Load into my slip writes bs_slipg; the single-post page (/b/?p=) shows the game and hands
the builder key@GAME; the builder's ?add= accepts key@GAME; a promo's Tail saves its totals' games (data-g, home._tail_g).

## Phone Parlay Builder: slip sheet covered by header / buttons hidden (11/14)
Owner: "on the parlay builder a lot of times the screen gets weird on the phone where I can't see some of the buttons."
Root cause: phones zoom page content 1.1x (BIGGER_CSS in build_site.py, `body > :not(...)`). The slip (`aside.slipwrap`, a fixed bottom
sheet on phones) sat inside the zoomed `.bld` grid, so its height and bottom offset were scaled 10%: open, it ran ~20px up under the site
header (its own open/close bar hidden behind the header) and stopped short of the tab bar (page content peeking through the gap).
Fix: BIGGER_CSS skips `.slipwrap`; on screens <=900px the builder script moves the slip to <body> (and back above 900px), so its geometry is
real pixels; only `.slipwrap > .panel` gets the 1.1x (1.06 at 761-900). Open sheet tops out just under the header (dvh), the slip bar is
sticky at the top with a "Close" label, the FanDuel/DraftKings/Hard Rock row is sticky at the bottom, the sheet tucks 10px behind the tab
bar. `.bld .panel/h2/[hidden]` rules also apply under `.slipwrap` since the slip may live outside `.bld`.
Check: /tmp/slipchk2.py style Playwright run (open slip with 1 and 10 legs at 390x844, 375x667, 390x600): bar visible at top/middle/end of
the slip scroll, FanDuel never below the sheet, sheet top >= header bottom, Close works mid-scroll. Desktop slip position unchanged.

## Builder reload loop ("freaking out flashing", 11/15)
Owner screen recording: signed in, /build/ flashed between the page and a half-drawn page with "Synced from your account" over and over.
Cause: the builder's save() on load called localStorage.removeItem('bs_slipg_w<W>') whenever the slip had no totals (11/14 game-map change).
The account copy still had that key, so account.js pull() saw it missing locally, restored it, reported "changed" and reloaded the page;
the builder removed it again on load -> endless reload. Reproduced with a stubbed signed-in Supabase (/tmp/loopchk.py): 12 loads in 15s before.
Fix: builder/slipimport never removeItem the game map (write it, '{}' when empty); pull() pushes a local removal instead of restoring when the
local removal is newer; and a sync reload happens at most once per tab per 2 minutes (sessionStorage bs_sync_rl). After: 2 loads (one sync).

## Home order + collapsible Winners (11/15)
Owner: "make winners collapsible ... Daily Sweep, Winners, Promos, Everything else". home.winners_block wraps the cards in
<details id="wfold"> (closed by default, choice remembered in localStorage bs_winners_open). build_today.py leaves <!--bs:promos-->
right after Winners; landing_merge.merge drops the promos block there (falls back to the old spot with the other week blocks if the
marker is missing). Order now: sweep, winners, promo, bsunder, tdlooks, tdday, bestt, parlay, tdyou, news, record.

## Live page blank once a game kicks off (11/15)
Owner screenshot 9:00 AM: /live/ showed the header and chips only (no "updated" line, no cards) after DET-NE kicked off.
Cause: render() threw on a live game's ESPN summary (Gamecast reads drives/plays), and the 10-minute cache (bs_live_cache_w<W>)
brought the same summary back on every reload, so every redraw threw and nothing was ever drawn. Reproduced with a summary whose
drives.previous holds a null: live version blank after reload, fixed version draws all cards.
Fix (build_live.py): render() wraps renderCore(); Gamecast is drawn in its own try (a failure drops only that panel); on a failure
the cache is cleared and the page redraws without summaries; if it still fails, #upd says what broke.
Also: sw.js caches only ok responses (a 404 for a hashed file would otherwise stick until the next build), and reprice.copy_into_clone
keeps the previous build's linked data-<hash>.js in each replaced folder (pages cached a few minutes still find their data).

## Live blank, the real cause: snapshot legs without "ms" (11/15 9:21 AM)
The 9:00 fix put the error on screen: "undefined is not an object (evaluating 'l.ms.toLowerCase')". Once a game kicks off the builder
drops its legs, so Live fills them from in/legsnaps.json (D.extra, snap:1) - and those rows had no "ms" (short market name). Any saved
or starred slip holding such a leg made legText() throw and nothing drew. Fix: snapshot legs get "ms" from the builder's own
market->short map, and legText falls back to l.m. Check: a saved slip with a snapshot leg (e.g. a started game's yardage leg) draws.

## Risk check: real role, one big game, blowout script (11/15)
Owner after Week 10 Sunday (Metchie 5+, Fant 5+, Ridley 10+, Schultz 20+ yards and Kyren Williams 10+ receiving yards all lost on low
lines): "Yes make those changes" + "we have to understand when trends are going down and when there's more crowded rooms".
flags.py (WR/TE, player level): `Fringe role` (bad) = under 4 targets a game over his last four AND not in his team's top three targets;
`Quiet games` (watch) = 30%+ of games with one catch or none; `One big game` (watch) = season target average leans on one game
(max >= 2x median, average without it <= 82% of the average). build_builder.py (leg level): `Blowout script` (bad) on a running back's
receptions / receiving yards / longest reception when the model's likeliest ending is his team by 10+.
Checked on the game log through Week 9: Metchie, Fant and Ridley come out Fringe role, Schultz One big game. Low-risk legs on the
remaining Week 10 board went 118 -> 84. Chat-only rules (not in code): one slip per player per day, flat stakes, three legs when the
goal is cashing more often.

## Risk check, round two (owner 11/15: "Let's do all of it. Prepare 3 and 4 for the next rebuild.")

Five changes after the Week 10 Sunday losses. Code only; it ships with the next rebuild that passes the publish gates.

1. **Hard tags.** `sweep.HARD_RISK` = Losing zone, Fringe role, Blowout script, Target squeeze. A leg carrying any of them scores at least 2
   ("Some risk") whatever good flags it has, in `sweep.risk_score` and the builder's JS `riskScore` (keep the two lists in step). Reason:
   Dalton Schultz 20+ yards sat in a losing price zone and still read low-risk because three good flags cancelled it.
2. **Price gap.** `build_builder.py` adds a `watch` flag to floor legs (-180 or shorter, overs) where the model's own chance is 8+ points
   above FanDuel's no-vig chance. On those legs a big gap is a warning, not an edge. The build prints the count.
3. **Target squeeze.** `flags.py`, returning-teammate block: when the returner averaged 6+ targets in his last three games before going out,
   the receivers already playing get a `bad` flag with a number (last-four targets x 0.76). Backtest, Weeks 4-9 of 2026: 76% of baseline
   with a 6+-target returner (21 player-games), 96% with a 3-6 target returner (56), 94% with none (400). Small sample: re-run it after
   Week 13 before trusting 0.76. A full "share the team's targets" budget was also tested and did NOT beat a plain last-four average
   (miss 2.2397 vs 2.2387 at best, 648 player-games), so it was not built.
4. **Repeated players.** My BetSweep (`account.py`) shows a notice above the slip list when one player is on two or more open slips of the
   current week: the slips he is on and the stake riding on him.
5. **Why it lost.** Not code: the Tuesday slip-log grade adds a tag per losing slip (thin role / wrong script / bad luck).

`ROLE_RISK` in `home.py` and `build_boards.py` now includes Fringe role and Target squeeze.

## Better legs, round three (owner 11/15: "Do all of these")

Code only; ships with the next rebuild that passes the publish gates. Full numbers in `research/flag_grades.md`.

1. **Flags graded** (`flag_grade.py`): grades every flag on published boards against the game log, counting each player once a week.
   First run (Weeks 8-9): the risk score did not separate winners from losers; "Soft matchup" was the one flag clearly failing, so
   `sweep.TAG_W = {"Soft matchup": 0}` (the builder's JS reads the same table from the data file as `D.tw`). Re-run Tuesdays; a tag gets a
   weight only with 100+ player-weeks pointing the same way every week.
2. **Near-zero risk** (`build_builder.py`): floor legs (-180 or shorter) on a player who finished under half the line in a third or more of
   his games get a `bad` flag; fewer get an info line. Leg field `nz` = [games under half, games].
3. **Line moves**: `risk.js` exposes `BSRisk.move(key)`; the builder's risk score adds one watch point when FanDuel's price has drifted 3+
   points against a leg since the build (data/price-moves.json, live, no rebuild needed).
4. **Reliability**: players already had it (flags.py REL). Added team-by-market (`TREL`, 15+ graded legs, 20 phantom legs): -4 pts or worse
   = watch "Team under its prices", +4 or better = info. `data/reliability.json` lists every player and team-market score. Projection
   error was tested and left out (it pointed the wrong way).
5. **Legs that fail together**: the slip notes warn when 3+ legs (or most of a 3+ leg slip) need one team's passing game, and say how many
   separate bets the slip acts like (legs squared over the sum of the correlation matrix). `sweep.dependence(legs)` is the Python twin for
   chat-built slips.
6. **Pre-kickoff re-check**: already built (push/slip-alerts.ts, every 10 minutes: Out / Doubtful / game-day inactives on saved slips, with a
   swap idea; line-move pushes on saved legs). Nothing added. It only watches slips saved to an account, not slips sent in chat.

## Losing side (owner 11/15: "We should've never bet on Atlanta")

`build_builder.py` flags yardage overs (rushing, receiving, passing, rush + rec, longest reception) on the team the model's most likely ending
has losing by 10+ as `bad` "Losing side". Weeks 6-9 floor legs on that side hit 61% against a 71% price (439 legs); receptions held up and
are left alone. "Losing side" and "Near-zero risk" joined `sweep.HARD_RISK` (and the builder's JS list), so no good flags can clear them.
Numbers and the slip-shape replay: `research/slip_shapes.md`.

## Game-card parlay obeys the risk check (owner 11/15: "Why in the world would we have Germie Bernard 4+ receptions as the models best bet")

`build_boards.best_parlay` now drops any player leg whose flags score 2+ on `sweep.risk_score` (the Parlay Builder's Some/High risk tag) and
any floor leg (-180 or shorter) that fails the builder's near-zero rule. Before this the card only blocked `bad` role flags, so a `watch`
like "Fill-in fading" did nothing: Bernard (PIT, 0 catches on SNF) was High risk on the builder and the best parlay on the card.
The build prints how many legs the gate passed over. Numbers behind it (Weeks 6-9):
- game-card parlay player legs: 45 of 77 hit (58.4%) against 67.9% priced; 12 of the 32 misses finished under half the line, 6 at zero.
- by our own tag (Weeks 8-9): low risk 16 hit / 6 missed; Some or High risk 2 / 4.
- the model's chances at the top are not real: legs it had at 70-80% hit 65.2% (310 legs), 80-90% hit 56.4% (55). Legs passing the card's
  "65%+ and at or above the price" test: model 72.6%, FanDuel 66.8%, hit 67.0% (400 legs); at -200 or shorter 65.7% against 72.3% priced.
Open question for the owner: cap the model's chance at FanDuel's no-vig chance for "cash often" picks (the model may lower a leg, never raise it).

## Fill-in games need a teammate with a real role (owner 11/15: "Skowronek had nothing to do with Bernard. sko doesn't play snaps at all really")

`injweeks.fill()` credited a player's snap rise to ANY same-position teammate who was out those weeks and is back now. Ben Skowronek
(0-21% of PIT snaps) was out Weeks 6-8, so Germie Bernard's 91-94% snap weeks - caused by Pittman and Roman Wilson being out - were credited
to him: "Fill-in fading" on the flags, and those weeks set aside from Bernard's snap and usage trends (build_snaps.py, build_usage.py and
flags.py all call fill()). Now the absent teammate's median snap share in the games he played must be `MIN_VACATED_SHARE` (25%) or more.
Week 10 inputs: 124 players with fill-in weeks before, 119 after; the same error had Bucky Irving filling in for Sean Tucker (1% of snaps),
Josh Downs for Anthony Gould (0%), KC Concepcion and Malachi Corley for Tylan Wallace (16%). The flag text now states the hurt teammate's
snap share, so a wrong attribution is visible on its face.

Tested the same night and NOT built (research/slip_shapes.md has the method): a "targets cushion" on receptions floors (median targets
minus the line: under 2 hit 67.7%, 2-3.5 63.0%, 4+ 67.1% - nothing there) and the player's own clear rate against the price (10+ points
over the price hit 59.1%, the worst group - hot streaks are already priced). Forecast error (Brier) on 3,821 graded legs: FanDuel's no-vig
price 0.2402, our model 0.2482, own clear rate 0.2600; on legs the model had at 70%+ the model was worst (0.2821 vs FanDuel 0.2379). The
lowest of the three numbers was the only blend that stayed calibrated at the top (said 64.1%, hit 66.0%; said 72.1%, hit 68.2%).

## Honest chance, best bets off floor legs, show the work, owner veto, shadow list (owner 11/15: "Yes build all of that" ... "do everything you can think of")

Code only; ships with the next rebuild that passes the publish gates. Tests run 11/15: `python3 honest.py`, `python3 learned.py`,
sweep selftest, boards + builder + site build clean, phone-sized browser sweep of 41 pages (no JS errors, no sideways scroll).

- **honest.py** - the honest chance of a leg: what graded FanDuel legs at that price in that market actually hit (rebuilt from
  in/legsnaps.json every run, capped at 68%), minus a quarter of the gap when the model is lower, plus a fifth when the model is higher
  on a leg priced longer than -200. Each week scored on the other weeks: forecast error 0.2344 (model 0.2411, FanDuel no-vig 0.2351);
  it said 64.2% and legs hit 65.8%; legs the model had at 70%+ - model 75.6%, honest 63.0%, hit 63.4%. Tested and NOT used: a full model
  veto (too pessimistic: said 64%, hit 67%) and the player's own clear rate (no gain). Leg fields: `br` (band rate), `hp` (honest chance).
- **Game-card best parlay** (`build_boards.best_parlay`): no leg at -200 or shorter; a player leg needs the model 8+ points over the price
  (to +250), or 65%+ and at/above the price between -199 and -130. Weeks 6-9 (receiving yards, receptions, passing yards): model-liked
  floors -12.6% a leg (161 legs); model 8+ over the price on mid / even / plus legs +5% to +14% a leg (100 / 124 / 136 legs; not proven).
  The card shows the honest chance, fair price and EV ("graded"; the model's own number is in the tooltip) and a "Show the work" line per
  player leg: how often he has done it, FanDuel's implied chance, what legs at that price have hit. A leg he has cleared 15+ points less
  often than the band rate (5+ games) gets no best-bet label. On a thin board the slip falls back to game lines - check Tuesday's cards.
- **Builder**: every leg carries `br` / `hp` and an info flag "Price check"; the slip notes add a "reality check" (the legs' honest
  chances multiplied, next to the model's). Flags that failed the grade (weight 0 in `sweep.TAG_W`) and flags the owner marked wrong are
  dropped from the builder and the boards; the player page keeps everything.
- **Owner veto** (player-page note panel, risk.py): two new choices. "Avoid" -> `bad` flag "Avoid (BetSweep)", a hard tag, live on every
  page at once. "A flag on him is wrong" (name the flag in the note) -> that flag is dropped for him this week at the next rebuild and
  listed in the flag check. No database change: `risk_feed.status` is free text and risk_notes.py ignores the two for availability.
- **data/flag-audit.json** (the Tuesday flag check): the flags that moved the most players out of the low-risk pool, with the text each
  shows; the 20 biggest model-vs-FanDuel gaps (each is a real edge or an input bug - 11/15 top: Jacoby Brissett 200+ pass yds, model 26%
  vs FanDuel 62%, projection 156 vs a 215 average); the players with a flag overruled.
- **learned.py** - results-trained SHADOW list, `data/learned-w<week>-<mmdd>.json` on every build (singles 3+ points over the price, one
  per player; two-leg pairs from different games). Ridge logistic fit on all graded legs starting from FanDuel's price. Leave-one-week-out:
  its picks +6.2% a leg (698 legs) against -4.9% for the model's (1,633); features were chosen on the same weeks, so it grades in the
  shadow first. Drives nothing on the site until the owner says so.
- **"Safer" is gone**: tier labels now read "Short-priced" (results, season, ask, builder, guide); "safer swap" -> "easier swap".

## The board-shrank check compares like with like (owner 11/16: "Can we start a rebuild to get everything going today")

`reprice.board_shrank(bd, live, W)`: within a week it counts only the legs of games that have not kicked off, in the new build and on the
live site, and blocks under 60%. Finished games no longer count, so a Sunday-night or Monday rebuild can publish; a broken pull on a game
still to be played is still blocked. On a new week the board is not compared with last week's - it needs 200 legs. Before this, the
whole-board comparison (added 11/10) blocked every late-week publish (792 legs against 3,912 on 11/15).

## After the 11/16 rebuild: two things the first Monday publish showed

- **No best parlay on a game that has kicked off** (build_boards.py, at the `best_parlay` call). A rebuild after kickoff used to build a
  new "best parlay" for a game already played - the player legs are gone by then, so it fell back to game lines nobody could bet any
  more (DET-NE "Under 50.5 + NE +2.5" the morning after). The card now shows none once kickoff has passed. The pre-kickoff pick is
  still frozen in 'AUTO - Model Calls Archive' (build_calls.py only writes games not yet started), so grading is not affected.
  Open (alpha plan, item 1b): keep the pre-kickoff parlay on the card through the game and grade it there, from a published
  `data/best-parlays-w<week>.json`, instead of hiding it.
- **Renamed labels on pages a reprice does not rebuild** (rechrome.py, `RENAMED`). /season/ (Tuesday session) and the older receipts
  keep the words they were built with; rechrome now swaps the exact old label for today's ("Safer (65%+)" -> "Short-priced (65%+)").
  That is the one content change rechrome makes. Add a pair when a label is renamed; exact strings only.
- Wording: "a safer swap" -> "an easier swap" (slip check, home door), ladder button label "easier line" (builder and template.html).

## Next week's prices stay out of this week's build (weekgate.py, 11/16)

FanDuel posts Thursday's game early. On the Monday of Week 10 the price tabs already held Colts @ Texans (Thu 11/19, Week 11): 122 Leg
Board rows, 285 links, 26 first-TD prices, 20 unders, 222 game-line rows, plus the other books' prices for twelve Week 11 games. The Leg
Board joins price to projection by player, so those rows carried Week 10's projection against Week 10's opponent, and the builders filed
them under the team's (finished) Week 10 game. The first Monday rebuild that could publish put 150 of them on the site for 31 minutes
(13:57Z to 14:28Z: home page Model's Best, Boards, First TD, the shadow list, the flag audit). Until that morning the board-shrank check had
blocked every Monday publish, which is why it had not shown before.

- `weekgate.clean(IN, week)` drops, from legboard / bestlegs / links / bookodds / gamelines / ftdodds / unders in ./in, every row whose
  Game is not a pair on the week's schedule (in/games.csv), or is the right pair but four-plus days from the scheduled date. Rows with
  no readable game are kept. Archives (legsnaps, results_legs, closing) are not touched.
- Called by reprice.py right after the mirror is copied in (log line `[weekgate] ...`, summary field `next_week_rows`), and by
  build_firsttd.py, build_boards.py and build_builder.py as their first step.
- **By hand:** after `cp -r <mirror>/in/. in/`, run `python3 weekgate.py` before any desk step (consensus.py reads bookodds).
  `python3 weekgate.py --check` only reports; `python3 weekgate.py selftest` = 16 checks.
- Thursday's game appears on the site when the week rolls (Tuesday), with its own projections.
- Still open in the SHEET: the Leg Board tab itself shows those rows with the wrong week's projection until the roll.

## Social: settled slips stay (alpha step 1, 11/16)

social.py loads every open-status post of the week (no more "last 4.5 hours") and grades each on the page: open / live under Top and
New; **Cashed** tab = slips with every leg hit, busted ones folded under it; nothing open and nothing cashed -> "Last week's winners"
from `data/box-w<W-1>.json` plus a post button. House slips (`house_html`) carry their legs in `window.__BS_HOUSE` and are graded by the
same code, so they stay pinned through the game and for HOUSE_HOURS (12) after the last kickoff; hidden on the Cashed and Sharps tabs.
Grader changes: TDs are set per read, not added (a re-read doubled them); Passing TDs and Either TD are graded; a player the live box
does not list stays open (never a miss) - such a slip ends as "Final · n graded hits". Test: `python3 tests/social_feed.py [shots_dir]`
(fakes the account client and ESPN; needs ./site built).

## Busted slips leave the page, winners go to Winners (owner 11/16)

"Once one leg kills it, the bet should be off the pages or put into a lost tab. If it wins then it gets put into winners."
- **Home, live** (home.py PROMO_LIVE_JS): the moment a leg dies the card moves into a **Lost** fold (no waiting for the final); a promo
  that cashes moves into Winners and opens it. The Sweep hero is not moved: a busted Sweep is archived (strip: "Last ... Missed") with
  a copy in Lost; a cashed Sweep stays in the hero. "Cashed" now needs every leg of the card graded (a 13-leg slip whose Sunday legs
  had left the board was called Cashed when its one Monday leg hit). Passing-TD legs grade; TDs are set per read, not added.
- **Home, built** (`built_state`, `lost_block`): a promo is graded from the game log - the sheet's, or the nflverse weekly file for a
  week the sheet does not have yet - and one that has lost a leg is left out of the promo grid and listed under Lost with the leg
  that killed it. Unknown players are never a miss. Display only; the record is still the sheet's Result (Tuesday).
- **Social**: a **Lost** tab beside Cashed; a busted house slip comes off the pin.
- Tests: `python3 tests/home_filing.py [shots]` (18 checks), `python3 tests/social_feed.py [shots]` (22).

## Game cards keep their pre-kickoff best parlay (alpha plan 1b, 11/16)

build_boards.py files each game's best parlay on every build BEFORE its kickoff in `BP_FROZEN`, written to
`out/data/best-parlays-w<week>.json` and published as `/data/best-parlays-w<week>.json` (html + record + when it was filed). The next
build reads the published copy from the site clone (BS_SITE), else the last local one. After kickoff the card shows the filed parlay
with a chip - "Locked at kickoff", then "Cashed" or "Missed: <leg>" once `bp_grade` can grade it (player legs from the game log /
nflverse weekly file via home._glog, game lines from the final score) - and its add buttons are hidden. A game with nothing on file
shows no parlay block at all (the old "FanDuel has too few legs priced" line is only for games still to be played).
`BS_NOW_MS=<ms> python3 build_boards.py` builds as if it were that moment (tests only).

## Player pages lead with the last games against the line (alpha plan step 6, 11/16)

build_players.py `last10_block(p)`: under the header, one bar chart per main market for his position (QB pass / rush yds; RB rush yds,
rec yds, catches; WR and TE rec yds, catches): a bar a game, oldest to newest, up to ten (earlier-team games included), this week's
FanDuel rung priced closest to even drawn across as a dashed line, each bar marked over / under by colour and by a tick or dash, and
"Cleared 81+ in 3 of 9" in words. No props on the board this week = the season average is drawn and nothing is called a hit. Plain
HTML and CSS (site variables), no script. (The builder half of step 6 - the same picture inside a leg's details - was built the same day: `l10()`, see "Leg details lead with the picture" below. Nothing is left from step 6.)

## Social v3 database script (alpha plan step 2, 11/16) - the owner runs it

`sql/social_v3.sql` (placeholder `__CRON_SECRET__`, never commit a filled copy): feed_profiles (assigned handle, avatar colour;
`feed_profile_me()` makes it), feed_follows, feed_tails (only before the slip's first kickoff; count on the post), feed_reactions
(one per account per post: fire / lock / fade / rip; counts in `feed_posts.rx`), graded results on the post (`result`, `units`,
`graded_at`) written only through `feed_grade(secret, rows)`, and the view `feed_records` (graded, won, lost, units per account).
Tested 11/16 on a throwaway Postgres 16 with a mock auth schema: installs twice cleanly on top of v1; a user cannot edit a handle,
arrive pre-tailed or pre-graded, follow himself, follow as someone else, tail after kickoff or grade without the secret (the
placeholder itself is refused). Not tested against Supabase. Nothing on the site reads these tables yet.

## Social people, page side (alpha plan step 2, 11/16 - the owner ran sql/social_v3.sql at 11:47 AM CT)

social.py PAGE_JS: every post shows an avatar (colour from feed_profiles, else from the handle), the poster's record from
`feed_records` ("12-8 · +6.4u", only once something is graded), four one-tap reactions with counts (`rx`), a tail count and an
"I'm tailing" button before kickoff (not on your own slip). Tapping a name opens a profile (`#u=<uuid>`): record, units, graded
count, followers, Follow, their slips (older weeks use the stored `result`). New **Following** tab. A signed-in account gets its
profile row through `feed_profile_me()`. If the database lacks the v3 columns the page drops to v2 behaviour (`V3 = false`).
NOT built yet: the grading job that calls `feed_grade` (needs the owner's secret as a repo secret) - until it runs every record
reads as ungraded; "this week's sharps" strip; alerts. Tested with a faked client only (tests/social_feed.py, 34 checks) - this
workspace cannot reach Supabase, so the first real check is the owner tapping a reaction while signed in.

## Own username and avatar (owner 11/16; sql/social_v4.sql - the owner runs it, no secret in it)

`feed_profile_set(handle, color, emoji)`: username 3-20 letters / digits / underscores, clean, not reserved (betsweep, admin, support,
official, moderator, staff, fanduel, draftkings), unique ignoring case, one change every 30 days; avatar = one of eight colours plus
either initials or one of 24 fixed emoji (no uploads - nothing to moderate). Old posts take the new name; new posts carry the profile's
name. Direct edits of feed_profiles are closed. Page: a **My profile** button on Social, **Edit profile** on your own profile.
Until v4 is run the page hides the editor (`V4 = false`). Tested on the throwaway Postgres and with the faked client (42 checks).

## Correction, 11/16 12:05 PM: no Lost section on Today - the week's misses live on /receipts/

Owner: "I don't want the lost promos on the today/home page. Just in receipts somewhere." The Lost fold on Today (added at 10:42 AM)
is gone: a busted promo card is simply hidden the moment a leg dies, a busted Sweep leaves the hero (strip: "Last ... Missed"), and
slips the game log already shows lost are not built into the promo grid. `home.lost_block` now renders "This week's misses" at the
foot of /receipts/ (build_site.py). Winners behave as before; Social keeps its Lost tab (until 11/23: see "a posted slip comes off the site once a leg loses").

## 11/16 afternoon: a bogus "best rung +53% EV" chip on every graded leg (fixed), and the picture in a leg's details

- **Bug, live 13:57Z-20:5xZ on 11/16.** The honest-chance block (11/15) wrote the price-band rate to `l["br"]` - the key the page's
  best-rung star (`trk()`) reads as its EV. Every leg with a band rate (302 of 302 player legs that afternoon) wore "best rung +NN% EV"
  with its band rate as NN (Herbert 200+ at -113: "+53% EV" beside "losing zone"). The band rate now rides as `l["bnd"]`
  (build_promo reads that); `br` is the best-rung EV again and nothing else. After the fix 30 ladders have a star, 1 of the 18 default
  cards. Found while testing the chart below. Open question for Tuesday: the star's EV still uses the model's shown chance, not the
  graded one - on the graded chance almost no rung is +EV.
- **Leg details lead with the picture** (alpha plan step 6, builder half): `l10()` in the page script - up to ten games, oldest to
  newest, against THIS leg's line (works for unders and TD legs), tick or dash under each bar, the line's label in a gutter on the
  right. The page's game log keeps ten games now (`GL_KEEP`, was six), so "4 of 8 this season" is the season again (it said "of 6").
  Text fixes: "scored a TD" (was "cleared scored a TD").

## 11/16 late afternoon: played games fold in the builder; Social shows up on Today and on game cards (alpha plan step 5)

- **Builder: "N games already played".** `renderGames()` splits the week into games still to come and finished ones
  (`finished(gid)`: live final, or a final score from the build, or kickoff + 4.5 h). Finished cards go inside
  `<details class="gdone">` at the foot of the list, closed while anything is left to play and open by itself when nothing is. They
  lose their price grid (nothing to bet). `doneOpen` keeps the reader's choice across re-draws; a tap on any `#g-<gid>` link opens the
  fold first so the jump lands. On Monday the page went from about 11,900px to 1,900px on a phone.
- **Chip row**: games still to come first (build time, `_NOW_MS`), played games after them and dimmed (`a.played`). The dimming is
  re-applied on the page by `chipState()` from the clock, so a page built before kickoff is right when opened after it. Order is only
  set at build time.
- **Today: "Top on Social"** (`social.strip_html(week)`, placed after the promos by build_today.py). Reads this week's posts with the
  site's account client, keeps the ones with a game still to be played, shows the three with the most upvotes (title or first leg,
  poster, leg count, tail count, price, upvotes), and links to all of them. Nobody has posted: one line and "Post the first slip".
  No account client (script blocked, offline): the section hides itself after a few seconds. It never writes anything.
- **Boards: a line on each game card** (`social.cards_js(week)`, appended by build_boards.py): "N slips on Social" ->
  `/social/#g=<gid>`, or for a game still to come with none, "Post a slip for this game" -> `/build/#g-<gid>`. A finished game with no
  slips gets nothing.
- **Social: one game at a time.** `/social/#g=BAL-LAC` keeps only slips with a leg in that game (`inGame`), says so in a bar
  (`gfBar`), hides the pinned house slips, and "Show every game" clears it. Works with every tab.
- Tests: `python3 tests/social_elsewhere.py` (19 checks) and `python3 tests/builder_fold.py` (24 checks; it freezes the page clock an
  hour before the week's last kickoff, so it means the same thing on any day). Both run light and dark at 390x844. Neither reads the
  real database - the account client is faked - so what real posts look like there is still to be seen with real posts.
- **Fixed 17 minutes after it went out (live 21:28Z-21:45Z): the Today strip hid every real post.** The database returns
  `first_ko` / `last_ko` as text ("2026-11-17T01:15:00+00:00"); the strip did `+p.last_ko`, which is NaN, so every post failed the
  "game still to come" test and the strip showed "No slips up..." whatever had been posted. It reads them with `Date.parse` now. The
  test passed because its fake database answered with numbers. Both Social tests' fakes now answer with text, as the database does.
  **Rule: a fake of the database must copy the column types in sql/*.sql** (timestamptz -> ISO text, numeric -> number, jsonb -> object).
- Wording under the leg chart: "**0** of his last 3 scored a TD" (was "0 of 3 of his last 3").

## Social grading job (alpha plan step 2, 11/16): social_grade.py + the `social-grade` workflow

- **What it does.** Every morning (9:40 AM Central) the `social-grade` workflow on main checks out gen-overrides, downloads the
  nflverse schedule, weekly player stats and snap counts, reads open ungraded posts whose last game has kicked off (public key, the
  same read any visitor's browser makes) and grades each one. Results go to the database through `feed_grade(secret, rows)` - the
  only way `result` / `units` can be written - and from there to the record on every post and profile (`feed_records`).
- **Certain or nothing.** lost = one leg missed; won = every leg hit (units = profit on one unit at the posted price); push = every
  leg pushed. Anything else is LEFT and reported with its reason, then read again the next morning: a game without a final score,
  stats or snap counts not out yet, a player who did not play (the book voids the leg and re-prices the slip - a price the job does
  not know), a pushed leg beside winners, First TD and longest-reception legs, unknown markets. A player with no stat line counts as
  zero only when the snap counts show him on the field. A player is looked up inside the two teams of his leg's game, so two men
  with one name are never mixed.
- **The secret.** The job writes only when the repo secret `FEED_GRADE_SECRET` holds the value the owner put in the database with
  his copy of sql/social_v3.sql (11/16). Without it every run is a dry run. The value is never printed and is not in this repo.
  Owner, once: GitHub > betsweep-site > Settings > Secrets and variables > Actions > New repository secret > name
  FEED_GRADE_SECRET, value = the long value in his READY file on the `cron_secret` line. A wrong value makes `feed_grade` refuse;
  the run then fails loudly and nothing is written.
- **Run it by hand:** Actions > social-grade > Run workflow > mode `grade` (default), `dry` (read and report, write nothing) or
  `probe` (which Social scripts the database has had and how much is in it - counts and yes/no only, no names).
- **Checked:** tests/social_grade.py (24 checks on made-up finals: rounding like the page, unders, game lines both ways, pushes,
  shared names, did-not-play, the secret never printed). On real Week 10 data it agrees with the promo grader on all nine of the
  week's posted slips (six lost on the same legs, three not final). feed_grade itself was tested on the throwaway Postgres with
  sql/social_v3.sql. NOT checked from the workspace: the live database (out of reach there) - the workflow's own log is the check.
- **Not graded by this job yet:** First TD legs (needs the first scorer from play-by-play) and longest reception (not in the weekly file).
- **First look at the real database (11/16 21:50Z, through the workflow's `probe`, counts only):** both Social scripts are in
  (v3 and v4). 24 open posts (Week 8: 9, Week 9: 7, Week 10: 8), 0 graded, 1 profile, 1 reaction, 0 tails, 0 follows.
  Dry run: 24 read, 24 lost, 0 won, 0 left - every one has at least one leg that missed on the numbers (checked leg by leg with
  `detail`; the nine legs graded as zero each have a zero stat line or snaps on the field). NOTHING WRITTEN - no secret yet. The
  first real run will therefore record 24 losses; the owner was told before adding the secret.
- **A game's Social link shows that game's slips, settled or not** (11/16). `/social/#g=CIN-PIT` used to open on the Top tab, which
  lists open slips only - so a card saying "3 slips on Social" led to "No open slips". With a game asked for, the feed lists every
  slip on it: open, then cashed, then lost.

## 11/16 evening: Boards folds played games; the note under the promos is short (alpha plan step 9)

- **Boards: "N games already played".** `sinkPlayed()` in template.html (runs on every live update) used to sink finished scorecards
  below the rest. Now, while a game is still to come, finished cards live inside `<details class="bdone">` at the foot of `.grid`
  (its cards in `.bdgrid`, same columns as the grid). Closed by default; the reader's open / closed choice holds through refreshes.
  It opens by itself only when the page ARRIVES on a link to a finished game, when a link to one is tapped (chip row, slate), or
  when a card the reader has open goes final. When nothing is left to play there is no fold: every card is in the grid in kickoff
  order. Not used in render mode (`body.render`). Cards are moved only when out of place. Monday on a phone: 13,008px -> 1,783px.
  (The unrendered cards had been counted at their 900px placeholder height - `content-visibility` was already on since 11/4, so
  plan step 11's cheap half was done; the fold removes the length.)
- **`finished` on Boards** comes from live.py: a final from the feed, a final score from the build (`data-final`), or kickoff + 4.5 h.
- **Today, under the promos**: the seven-line note is now what a reader must see (what these slips are; the commission line - a
  disclosure is never tucked behind a tap) plus "How tailing and sharing work", which opens the rest (`home.PNOTE_CSS`, `.pnote`).
- **Screenshot caution:** on a short page, jumping straight to the very end makes the sticky title bar collapse and the page 60px
  shorter in the same frame; a Playwright phone screenshot taken then shows the header 60px low and no tab bar. The DOM positions
  are right (checked). Take end-of-page screenshots a little above the end.
- Tests: `python3 tests/boards_fold.py` (20 checks, clock frozen like builder_fold) and the promo-note check in tests/social_elsewhere.py.
- **Grading secret, 11/16 4:20 PM CT:** the owner said the GitHub secret was done; the workflow's `check` mode (asks the database
  with an EMPTY list, writes nothing) saw no Actions secret named FEED_GRADE_SECRET in three runs, while it could see
  SHEETS_SA_JSON. Told the owner where to look. Never reference a multi-line JSON secret in that job: GitHub then hides every brace
  in the job's log.

## GitHub's own schedule cannot be trusted here; the database timer can (measured 11/16) - sql/github_timers.sql, the owner runs it

- **Measured on Monday 11/16:** scheduled runs GitHub actually started - reprice 3 of 17 due (01:48Z, 09:55Z, 22:14Z; every other
  rebuild that day was a hand dispatch from a session), sheet-mirror 3 of 48, price-moves 3 of 48, risk-notes 3 of 48, and on
  Sunday 11/15 the game-day inactives job 3 of about 22. Nothing was cancelled - the runs simply never started. Meanwhile the
  database timer (pg_cron + pg_net, push/betsweep-live-fast.sql) started feeds.yml 20 times an hour for five hours on Sunday
  night without a miss. So "hourly auto-reprice with no session" (owner 11/10) has in practice been "a few times a day".
- **Fix:** `sql/github_timers.sql` puts every scheduled workflow on the database timer at the times its own file names: sheet
  mirror :05/:35, price moves :12/:42, risk notes every 30 min, reprice (publish = changed) hourly on game days and every three
  hours otherwise, game-day inactives on Sundays and Thursday / Monday evenings, Social grading 9:40 AM Central. No secret in the
  file: it lifts the GitHub token from the existing betsweep-feeds timer jobs inside the database and refuses to run if there is
  none. Safe to run twice. Its last statement lists job names and times only. Stop it:
  `select cron.unschedule(jobname) from cron.job where jobname like 'betsweep-gh-%';`
- Tested on the throwaway Postgres with a stand-in cron / net schema: refuses without a token or with the placeholder, makes 11
  jobs, each job's command posts the right workflow and inputs with the token, second run leaves 11. NOT run on Supabase - the
  owner's step. Until he does, a session must dispatch by hand: gameday.yml, then sheet-mirror.yml, then reprice.yml.
- The rebuild refuses a mirror older than 180 minutes (reprice.py --max-age); with the mirror arriving three times a day that
  limit alone would have skipped most scheduled rebuilds even when they did start.
- **11/17, one job was left out: the ESPN mirror (feeds.yml).** The database starts it every three minutes in game windows
  (betsweep-feeds-*: Sun 10 AM - midnight, Mon / Thu 5 PM - midnight Central), and everywhere else it was still on GitHub's
  schedule. Measured over 11/13 - 11/17: 38 scheduled runs where about 600 were due; gaps of 6 to 7 hours on Saturday, Sunday
  morning and Monday (Mon 11/16: nothing between 10:57 AM and 5:00 PM Central - Ladd McConkey's scratch reached the site with the
  first game-window run at 5:00 PM). What rides on that mirror: the injury list behind the risk chips, the refused adds and the
  "X is OUT" pushes (ESPN blocks the database, so slip-alerts reads the mirror), the Questionable translator, the news desk,
  kickoff weather, the Live page's "What changed".
  `sql/github_timers.sql` now has a twelfth job, `betsweep-gh-feeds` (every ten minutes, all week). Tested on the throwaway
  database (stand-in cron / net schemas): 12 jobs, the three older betsweep-feeds / alerts jobs untouched, a second run leaves
  12, the job's command runs and posts feeds.yml. **The owner has to run the file again** - until he does, the mirror is only
  as fresh as GitHub's schedule outside game windows. (A workflow-file route - risk-notes and price-moves asking for a mirror run
  when the feeds branch is over eight minutes old - was written and not pushed: a session may not push workflow changes to main
  on its own. The patch is in the owner_send folder of the 11/17 session if he prefers that.)

## 11/16, 8:05 PM CT: the grading secret and the database timer are both in (owner's steps, verified)

- **Secret.** GitHub now has the Actions secret FEED_GRADE_SECRET. The first `check` was REFUSED by the database (HTTP 400 "Not
  allowed"): the pasted value carried a stray space or line break. social_grade.py now trims the value (`secret_env()`), and
  `--check` prints its shape only - length, whether stray space was trimmed, and the first six characters of its SHA-256 - so a
  copy can be compared with another without showing either. After the trim: accepted, length 43, same fingerprint as the value in
  the owner's file from the morning. Nothing was written (the check sends an empty list).
- **Timer.** The owner ran sql/github_timers.sql. Seen on GitHub right on the slots, started by dispatch (not by GitHub's schedule
  and not by a session): risk-notes 02:00:01Z, sheet-mirror 02:05:01Z. From here the mirror, the rebuild, price moves, risk notes,
  game-day inactives and Social grading run from the database timer. If runs stop arriving: Supabase > Database > Cron jobs
  (names `betsweep-gh-*`), and check that the GitHub token stored with them has not expired (1 year from 11/5).
- **First graded run:** the timer starts `social-grade` (mode grade) at 9:40 AM Central on 11/17. Expected from tonight's dry
  runs: 24 posts recorded as lost, 0 won; tonight's game adds whatever was posted on it. The owner was told this three times and
  did not ask to start records at Week 11.

## 11/16 night: My BetSweep opens on a hub (alpha plan step 7); the Social block sits below today's game

- **The hub** (`account.py`: `#hub` in `me_page()`, `hubRender()` / `hubGo()` in ME_JS, styles at the top of ME_CSS). Three tiles
  and a chart, filled from the SAME numbers the slips list already works out (nothing is graded twice):
  Open slips (this week's ungraded slips: how many, units at stake, what they pay if all cash) - Record (W-L over every graded
  week, units) - Week N (that week's units once something is graded; "nothing graded yet" instead of a zero). Under them,
  **Profit by week**: a bar per week with saved slips, above the line for a winning week, below it for a losing one, an open
  ring for a week not graded yet; tap a week and its slips open in the list. Weekly, not daily: saved slips are graded from the
  weekly box files (`/data/box-w<W>.json`), so a week is the smallest honest unit. With nothing saved the hub says so.
- **Order on the page:** who line, hub, Your slips (open by default now), Bankroll (folded by default), import, exposure, alerts,
  email, builder, trades, fantasy, then the Theme switch (moved from the top - it is a setting). The two long intro paragraphs
  became one line each with "How ... work" behind a tap (`details.how`). A reader's own folded / open choices are kept
  (`bs_me_fold2`).
- The header already carries the way in: signed in, the "My BetSweep" pill with the account's initial; signed out, "Sign in".
- **Today:** "Top on Social" moved from above today's game to just below it. The 11/11 rule for that page stands: the head, then
  the game, with only the day's own callouts (Daily Sweep, winners, the day's other posted slips, Under of the day) between.
  tests/home_compact.py now names `promo` among those callouts.
- **Tests:** `python3 tests/me_hub.py` (20 checks, made-up slips and box files, light + dark). tests/social_elsewhere.py now freezes
  the page clock two hours before the week's last kickoff and reads the games and the week from the built pages, so it means the
  same thing on any day of any week (it failed after Monday's kickoff until then). tests/builder_fold.py asserts chip ORDER only
  for a page built before the last kickoff. STILL TIED TO WEEK 10: tests/social_feed.py and tests/home_filing.py (hard-coded
  BAL-LAC / week 10) - rework them the same way after Tuesday's roll.

## 11/16 late: post a slip to Social from a FanDuel screenshot (alpha plan step 3)

- **Social > "From a screenshot"** (`social.SHOT_CSS` / `SHOT_JS`, panel `#shot`). The picture is read on the phone by the reader
  My BetSweep already uses (`/import.js`, slipimport.py - tesseract.js from jsdelivr, loaded only then; the picture never leaves
  the device). The panel lists every leg it found: postable ones, and for the rest the reason - "that game has already kicked
  off", "not on this week's board at that exact line", or not a market we price. "Post these N legs" loads exactly those legs
  into the Parlay Builder (`BSLoadSlip`, the 11/1 path) and leaves a single-use note in the tab (`sessionStorage.bs_postnow`:
  the leg keys, the time, and the slip price from the picture - the price only when every leg came along, since a price for seven
  legs is wrong for five).
- **Builder:** arriving on `#slip` with a note less than two minutes old AND with exactly those legs in the slip, it opens its own
  post form by itself. The form (`POST_JS`) fills "FanDuel price you got" from the note only while the slip is exactly those legs
  (up to 30 minutes). Nothing is posted until the reader presses Post; signed out, the usual sign-in opens first.
- `window.BSImport.gmap` is now exported for it (which game a "total" leg belongs to).
- **Tests:** `python3 tests/social_shot.py` (30 checks, light + dark). The picture reader is stubbed there - it cannot load in the
  workspace; its parser has its own checks from 11/1. NOT tested: a real screenshot through the real reader on a phone, and a real
  post to the database (the test's database is a fake whose insert answers like the real one).
- Caught by the test before it shipped: an apostrophe inside a single-quoted string in SHOT_JS ("this week's board") broke the whole
  script. When a JS block is written through a Python patch string, `\'` is eaten - use double quotes for text with apostrophes.
- **The weather step no longer stops every publish between Monday night's final and Tuesday's roll (11/16 late).** The moment the
  last game went final the feed moved to week 11; weather_feed.py answered "week 11 != 10" and, being a `flag` step, failed the
  whole rebuild (exit 6: built, not copied) - reprice 44018775763 at 04:40Z, and it would have failed every hourly rebuild until
  the roll. Weather only flags games still to be played, so: feed exactly one week ahead AND every game of the build's week has
  kicked off (schedule in in/games.csv, Eastern kickoff times; a final score also counts) -> the sheet's weather stays, the step
  says so and passes. Any other mismatch, or a week whose schedule cannot be read, still fails as before. `python3
  tests/weather_gate.py` (7 checks).

## 11/16, near midnight: a posted slip's label follows the clock; a card shows the angle and the reason, not the whole caption

- **Label by the clock** (`home._pst()` at build time, `clock()` in PROMO_LIVE_JS on the page). An ungraded slip said "Pregame"
  for as long as live scores did not load - hours after the game on a page built late or with the score feed blocked. Now: Pregame
  before the first kickoff, In play from it, "Final - grading" 4.5 hours after the last one. Nothing is claimed about the result;
  Busted / Cashed still come only from the box score. `python3 tests/promo_clock.py` (4 checks, score feed blocked; skips itself
  when the build carries no ungraded slip).
- **Caption on a card** (`home._site_cap()`): a caption is written for X / Instagram - title, an angle line, each leg on its own
  line, then "Why: ..." or "Needs: ...". The card already prints the title and the legs and had lost the line breaks, so it read
  as one long paragraph repeating the legs. A caption of that shape now shows as the angle line and the reason; any other caption
  is printed whole with its line breaks (`p.cap.whole`). Share, the graphics, the short-link page and the X post still use the full
  caption.
- **Tests on a build made after the week's last game.** Such a build carries every game's final, and a final beats the clock, so
  the fold tests' "an hour before the last kickoff" saw 14 played games. They now serve the page its own data with the last game's
  final taken out for that phase (builder: `/build/data-*.js`; boards: the page itself, `data-final` on the last card).
  **The site has a service worker that answers page loads itself after the first visit** - a test that patches a page must open
  its browser context with `service_workers="block"` (tests/boards_fold.py does), or the second load is the unpatched page.
- **How the service worker serves a returning visitor (read 11/16):** pages and `/data/` are network-first (always this build's,
  the cached copy only when offline); every other same-site file - `/import.js`, `/account.js`, the hashed data files - is
  cache-first inside a cache named after the build. A new build ships a new `sw.js`, which replaces the cache, but on the ONE visit
  where it is installing the old worker can still hand out the previous build's shared script next to the new page. So new page
  code must tolerate the previous build's shared scripts: guard anything newly exported (the screenshot posting checks
  `BSImport.gmap` before calling it).

## 11/17, 12:40 AM CT: every page test now runs in any week

- **tests/home_filing.py was rebuilt on made-up slips** (36 checks). tests/fixtures/promos_w10_mnf.json holds two built promo
  records (the Sweep and a side slip with a +7.5 leg); the test gives them a kickoff two days ahead, renders them with the current
  `home.sweep_block` / `home.promos_block`, swaps them into the built Today page in place of its own Sweep and promo sections,
  fakes the score feed for BAL / LAC and sets the page clock around the kickoff. Cases: pre, bust, cash, cover, nocover, and
  "herbert" (11/16 as it happened: 129 passing yards, no passing TD). Service workers are blocked in its browser context.
- **tests/social_feed.py** reads the week from the built Social page (was hard-coded to 10 / 9).
- **The full set to run before a publish** (all week-independent now): reprice.py --publish none, then tests/home_filing.py,
  promo_clock.py, social_feed.py, social_elsewhere.py, social_shot.py, builder_fold.py, boards_fold.py, me_hub.py,
  social_grade.py, weather_gate.py, and the crawl - since 3 AM on 11/17 that is `python3 tests/local_gate.py` (the bare site_crawl.py call opened nothing; see that section).


## 11/17, ~2 AM CT: the Live page graded finished games it had no numbers for - winners shown dead, losses saved (fixed)

Found on the page-by-page pass (alpha plan step 9, Live), by opening the page on a finished week with ESPN cut off.

- **What was wrong.** The score feed the pages share (`live.py`, `window.BSLive`) stops asking ESPN once every game that has kicked
  off has a final score in the build - right for the boards and the builder, which only show the score. The Live page also needs a
  box score to grade legs, and its only box score was ESPN's, fetched per game through an ESPN id that only the feed supplies. So
  from the first rebuild after a slate's last game until the next kickoff (Friday to Sunday morning for the Thursday game, Sunday
  night to Monday night, Monday night to the Tuesday roll) the page had no score and no box score, and graded anyway: game lines
  against 0-0, every player leg as "dead - stats not loaded". Five legs that had all won read "5 legs, 0 hit, 5 dead - DEAD",
  My week read 0-5, and those five losses were written into `bs_log_w<week>` (My season, synced to the account). The ↻ button
  forced the feed and put it right until the next visit. In the code since at least 11/4.
- **The rule now (build_live.py `live()`):** a leg is settled only when the game is FINAL and the page holds real numbers for it.
  - no final score -> game-line legs wait ("final score not in yet"); in play with no feed they say "score delayed" (was 0-0 math)
  - no stat line for the player -> the leg waits ("not graded yet"). In play a man missing from a loaded box score still counts
    as 0, as before; after the final he may simply not have played, so he waits
  - did not play (the build's snap counts say so) -> **void**, never a loss. A slip with a void leg can still cash; the card says
    FanDuel voids the leg and pays the rest at a shorter price, and it does not show the full-ticket payout or the win card
  - the end of regulation is not final (a tie going to overtime used to flash every open leg dead for a moment)
  - waiting and void legs are never written to My week / My season; a result saved earlier is kept while its leg waits, so a slow
    box score cannot erase it; a record the bug filled with losses is rewritten the next time the page has real numbers
- **Where the real numbers come from now.**
  1. **The build (new, `finals.py`).** `D.fb` = for every game with a final in in/games.csv: the score, each leg player's stat line
     from the nflverse weekly stats, and who did not play (no stat line and no snaps, for a name those files know from another
     week). A box is only handed over when both teams have rows and the points the file credits to each team's players add up
     to that team's final score (297 of 300 team-games this season do; a mismatch means score only). With these the page needs no
     ESPN call for a finished game. `finals.refresh()` tries for a newer nflverse copy when a final game is missing from the one
     on hand (the hourly build keeps one copy per day).
  2. **The schedule's final-score text** (`g.fin`) when there is no `fb` entry.
  3. **ESPN**, as before, for a game in play, for a final the build has nothing for yet (Sunday evening), and for the two things
     the files lack - first touchdown and longest reception - when the reader holds or opens such a leg. The page now asks the
     feed once (`askScores()`) when a finished game has no ESPN id, so "Box score & plays" works on finished games again, and it
     retries a failed box score after a minute (it used to try once and then treat the game as "loaded, everybody 0").
- **Also fixed on the way:** finished games showed "– – –" instead of the score; a closed game inside the open Final fold said
  "Hide"; the game chips under the title did nothing for a game inside a closed fold (they now open the fold and the card and
  scroll to it, and so does a `/live/#lv-GID` link from search); the line "No game in progress · the watch list below..." was
  shown on a finished week with no watch list below - it now says the week is finished, gives next week's first kickoff from the
  schedule, and links to Receipts and My BetSweep.
- **Tests:** tests/live_finals.py (29 checks, made-up final and box score for one game of whatever week is built: finals in the
  build with ESPN cut off; score only; nothing at all; ESPN answering; a real loss; a void; in play; end of regulation; no feed)
  and tests/finals_build.py (16 checks, no network). Both are in the pre-publish set from now on.
- **Known:** touchdowns on returns are not counted as anytime touchdowns (same as before, and as the Social grader).
  (Correction to the 1:10 AM log row: My BetSweep does NOT grade a did-not-play leg as a loss - `gradeKey()` leaves a player who is
  not in the weekly file ungraded, "no box score (did not play?)".)

## 11/17, ~2:30 AM CT: Live follows a slip's total in the right game; the first screen is the game

- **A game total was matched by its number alone.** "Over 38.5|Total|39" is the main or an alternate total of most games, and the
  Live page took the first game that had it: Monday's Daily Sweep total (BAL-LAC over 38.5, -125) was being tracked against ARI-LA's
  over 38.5 (-108, final 40) - it read "hit" before Monday's game kicked off - and My week counted it once per game. The builder
  has kept a game map for such keys since 11/10 (a saved slip's `g = {key: [gid, ...]}`, the builder slip's `bs_slipg_w<W>`); the
  Live page now reads it (`resolveSlip()`), and with nothing on record uses the one game the slip's other legs are in (a same-game
  slip), else the first game as before. It also WRITES the map: adding a leg with + from a game card, pasting a slip (the team
  named with the total decides the game) and removing a leg with × all keep the record in step, for saved slips and the builder
  slip. "In a slip" marks, My week and pins go by the leg in its game (`legSlips()`, `isStar()`), not the bare key. The builder
  slip's keys are kept as a list (they were de-duplicated on every save from this page).
- **A game with nothing in the picks hid its other legs** ("Nothing tracked for this game in the picks yet." and no "Other legs").
  The list is there now.
- **First screen** (same treatment the other pages got): the tools are one line (status, "Import a slip", ↻; 44px buttons) instead
  of a card; the hub box is not drawn when its only tab would be "What changed - nothing new" (it is back the moment there is
  something new, a slip, or a pinned leg); the status line gives one time ("Live scores as of ..." while a game is on, else
  "Updated ..."); the chips under the title dim finished games, mark the game in play and bring it into view; a jump lands the card
  just under the header and the chip row (the title above the chips scrolls away, so the spot is measured after the move). A game
  in play now starts 228px from the top of a phone screen (was 375).
- **An open card of a game in play or finished** leads with the field / box-score button and the leg lists; its pregame notes
  (home, field, rest, coaches, tested spots, forecast) come last under "Pregame notes", folded. Before kickoff nothing changed.
- **Tests:** tests/live_gamemap.py (13: on record, same-game fallback, My week counts once, the builder slip, + from a card, × in a
  slip, a pasted total) and tests/live_first_screen.py (35: the three states in light and dark, chips, jumps, tools, notes).
- **The full set to run before a publish is now:** reprice.py --publish none, then tests/home_filing.py, promo_clock.py,
  social_feed.py, social_elsewhere.py, social_shot.py, builder_fold.py, boards_fold.py, me_hub.py, social_grade.py, weather_gate.py,
  finals_build.py, live_finals.py, live_gamemap.py, live_first_screen.py, and the crawl - since 3 AM on 11/17 that is `python3 tests/local_gate.py` (the bare site_crawl.py call opened nothing; see that section).
  The live tests take `SITE=<a published copy>` to check what went out.

## 11/17, ~3 AM CT: earlier weeks' saved results are re-graded once; a First TD leg is not busted by a box score that did not load

- **Earlier weeks (`fixSavedWeeks()` in build_live.py).** The week the Live page is on heals itself (above); a week that has rolled
  cannot, and its saved record (`bs_log_w<W>`, what My season adds up) may hold what the bug wrote on a Monday night or a Tuesday
  morning: player legs as losses, UNDERS as wins, game lines graded on 0-0. 3.5 seconds after the page loads, each saved earlier
  week is checked against that week's graded file (/data/box-w<W>.json - the file My BetSweep grades from). Only what the file
  settles is changed, in either direction: a player with a stat line, a moneyline or spread whose team played, a game total when
  that week's saved slips put exactly one game on record for it. Left exactly as saved: any other total (the row does not say which
  game), a first touchdown, a push, a player the file does not list, markets the file has no number for. No row is added or removed.
  My season says how many saved results were corrected on that visit. A week is read again only when its saved text changes
  (`bs_logchk`, kept on the device, not synced), so a stale copy coming back from another device is put right again; a corrected
  week is written once and syncs to the account like any other save.
- **First TD on Today and Social.** Both pages called a First TD leg dead when the game was final and they held no first scorer -
  which is also what a box score that failed to load looks like. A promo card would have shown Busted and left the Today page.
  Both now need that game's box score to have been read (`SUMOK[gid]`) before saying no one on the slip scored first.
- **Tests:** tests/live_regrade.py (22, rows built from the real file of the week before the one the site is on).
  Add it to the pre-publish set.

## 11/17, ~2:30 AM CT: a return touchdown pays an anytime-TD leg in every grader

- Every grader counted rushing and receiving touchdowns only. The book pays an anytime-TD (and 2+ / 3+ TD, either-or) leg on a kick
  or punt return and on a recovered fumble too; in the nflverse files that is about 15 offensive players a season (24 player-games
  over 2025 and 2026 so far - returners such as Parker Washington, Kalif Raymond, Ray Davis). Each was a win we would have graded lost.
- **From the nflverse files** (checked against real rows): `social_grade.Finals` rows carry `xtd` = special-teams + defensive +
  fumble-recovery touchdowns, the Social grading job adds it (`tds()`), and `finals.py` hands it to the Live page as the thirteenth
  number of a stat row (`td = rush TD + rec TD + other`).
- **From ESPN's box score in the browser** (Live, Today's promo cards, Social): the `kickReturns` and `puntReturns` tables are read
  for a touchdown column (any key with "touchdown" in it). **Not checked against a live ESPN answer** - the workspace cannot reach
  ESPN and the feed snapshots on the `feeds` branch keep only processed numbers. If ESPN names those tables differently nothing
  changes (the old behaviour); check it on the first return touchdown, or from a phone's network log on a game day.
- **The weekly box files** (/data/box-w<W>.json, from the sheet's game log) still hold rushing and receiving touchdowns only. So
  the re-grade of earlier weeks may confirm a TD leg but never takes one away, and My BetSweep can still show a return-touchdown
  leg as a miss for a past week. Fixing that means a touchdown column for returns in the game log tab - the owner's sheet.
- Tests: social_grade 28 (a punt-return scorer), finals_build 17, live_finals 31 (a return touchdown from the build and from an
  ESPN-shaped box), live_regrade 23.

## 11/17, ~3 AM CT: a finished week no longer offers bets on games that are over (end-of-week sweep of every page)

Done by opening every main page on a finished week with the score feed cut off (the state the site is in from Monday night to the
Tuesday roll) and reading what a phone shows.

- **First TD** had no idea of time at all: "Most likely to score first" and "Best edges vs FanDuel" listed finished games' players
  all week, and 31 "add to slip" FanDuel links were live on a week with every game over. Each game section and list row now carries
  its kickoff time; by the clock a kicked-off game is marked "Kicked off", loses its FanDuel buttons and has its chip dimmed, its
  players leave the two lists and the next ones move up (60 rows are built, 12 shown), and when nothing is left the lists say so.
- **Best parlay** (Today and Model's Best): a kicked-off game's parlay only dimmed and kept "Add all to FanDuel". It now loses its
  bet buttons and says "kicked off"; Today drops its lead parlay once that game has kicked off; Model's Best, once every game has,
  shows one line ("...none of its parlays can still be bet. Next week's post Tuesday.") instead of the cards.
- **The Daily Sweep record** on Today read "Record 1-0 · +3.0u" above a slip marked Missed: the two Sweeps that had lost were not
  graded yet (grading is Tuesday's). The line now names them: "Record 1-0 · +3.0u · 2 to grade Tuesday".
- **When does next week arrive?** Today said "the next slate lands Thursday morning" (twice), the short page "Next week's picks
  land Tuesday". The roll is Tuesday; Today now says "Graded on Tuesday · next week's board posts the same day" and "...posts
  Tuesday and its prop prices fill in by Thursday".
- **Social's house slips** kept "Tail on FanDuel" on a slip whose game was over whenever the score feed did not answer. By the
  clock the slip now reads "In play" / "Final · grading" and the tail link goes at kickoff.
- **Left as they are (looked at, fine or minor):** Line shop's opening sentence counts legs "right now" beside "Every listed game
  has kicked off"; Usage still links two FanDuel prices for "best-priced leg this week"; Missed by one and Usage are a week behind
  until the roll (they are weekly pages); the Season page's Daily Sweep line is last Tuesday's and is rebuilt at the roll - check
  after grading that Today, Season and Receipts give the same Sweep record.
- **Test:** tests/week_end.py (16: First TD before / during / after the week in light and dark, the parlay block on Today and on
  Model's Best, Today's wording, the record line). Add it to the pre-publish set.

## 11/17, ~3 AM CT: the local page crawl had been opening nothing - use tests/local_gate.py

- `SITE=./site python3 tests/site_crawl.py` only picks the list of pages from SITE; it loads them from a server on port 8801. With
  nothing answering there it still wrote one row per page, printed "pages 488" and exited 0. Every local "488-page crawl ok" on
  11/16 and 11/17 before 3 AM was that: no page had been opened. What did hold: the publish workflow runs the same crawl and
  `gate.py` against the site clone with its own server before it pushes, and every publish passed that.
- Now: `site_crawl.py` stops (exit 2) when nothing answers at its address, after a few retries. **`python3 tests/local_gate.py`**
  serves ./site on a free port, borrows /data/price-moves.json from the clone (the price job writes that file straight to the live
  site, so a fresh build lacks it and every page would report it missing), runs the crawl and the gate, and exits with the gate's
  verdict. `SITE=<clone> python3 tests/local_gate.py` checks a published copy. It takes about three minutes for every page; a regex
  argument limits it (`'^/(live|firsttd)/$'`).
- First real local run (3 AM, the build that went out as main 23853f97): 488 pages, 0 problems; the published copy: 514 pages, 0.
- **The full set to run before a publish:** reprice.py --publish none, then tests/home_filing.py, promo_clock.py, social_feed.py,
  social_elsewhere.py, social_shot.py, builder_fold.py, boards_fold.py, me_hub.py, social_grade.py, weather_gate.py,
  finals_build.py, live_finals.py, live_gamemap.py, live_first_screen.py, live_regrade.py, week_end.py, inactive_block.py, reprice_live.py, sgp_price.py (11/17 noon), how_stats.py (11/17 1:30 PM), flag_stats.py (11/17 2:45 PM), trade_outlook.py (11/17 3 PM) (both added
  11/17 morning), `python3 availfix.py selftest`, `python3 news_desk.py --selftest`, and tests/local_gate.py.

## 11/17, ~3:15 AM CT: a leg on an inactive player is void on the Live page from the inactives list

- The change feed the Live page already reads ("What changed") carries an "inactive" note for every player on a game's inactives
  list, about 90 minutes before kickoff. Ladd McConkey's went out at 5:00 PM CT on Monday, 2 h 15 before kickoff; on the Live page
  his legs still read as open, sat at "0 / line" all game and then (old code) went dead - while the book had voided them.
- Now (`inactive()` in build_live.py): a player with an inactive note for THIS game (his team, noted between 36 hours before and
  6 hours after kickoff) and no stat line has his legs shown as **void** before, during and after the game - same treatment as
  "did not play": the slip can still cash, the payout line and the win card are left out, nothing is saved as a win or a loss.
  If he shows up in the box score after all, the note is ignored (a wrong note cannot void a man who is playing).
- A void leg is left out of a slip's "pregame" chance as well as its chance from here.
- ~~The builder, Today and the boards do not use this yet: a leg on an inactive player can still be picked there until FanDuel pulls
  it.~~ **Wrong - corrected 11/17 7:45 AM (section below).** Those pages have refused a ruled-out player since 11/1 through the
  live injury list (risk.js), which gets the inactives too. What was really open is listed in that section.
- Tests: live_finals.py 35 (inactive before kickoff, in play, a wrong note, a note for another team or another week).


## 11/17, 7 AM CT: a desk "Questionable" no longer outlives the official injury report (availfix.py)

- **What was wrong.** The news desk enters a player as QUESTIONABLE from ESPN's team page early in the week. Nothing took the row
  back when the team's own report came out without him. Justin Herbert ("Questionable (Finger) - avoided a fracture", Mon 11/09)
  was never on the Chargers' Week 10 report; the row said QUESTIONABLE through Monday night, which put a "Questionable" flag on
  every Herbert leg (a point toward "Some risk") and "LAC QB questionable" into the game card's Low confidence.
- **How common.** Week 10 ended with 7 desk Questionable rows. The final reports contradicted 5 (Herbert not listed; Chig Okonkwo,
  Darnell Mooney, Hunter Henry, Keaton Mitchell listed with no game status - the three with snap counts in played 56-71% of
  snaps), agreed with 1 (Amon-Ra St. Brown, officially Questionable), and 1 was on a bye team (Luther Burden).
- **The rule** (`availfix.decide`, only for rows whose reason starts with "NEWS DESK:" and whose status is QUESTIONABLE):
  final report in (someone on his team has a game status) -> Out / Doubtful there = OUT; Questionable there = stays; listed with
  no status = CLEARED; not listed = CLEARED. Practice reports only -> not listed and the note is 3+ days old = CLEARED; else stays.
- **Not listed could mean injured reserve** (reserve players are not on the weekly report), so "not listed" clears only with two
  proofs: the nflverse roster has him ACT (file under 60 hours old) and ESPN's injury page (feeds mirror) lists him as nothing
  worse than Questionable. If either is missing the row stays and the log says `held:` with the reason.
- **Where it runs.** reprice.py, right after weekgate and before the desk (summary fields `avail_fixed`, `avail_held`); a session
  by hand in Step 2a-ii, which also writes the sheet cells from out/avail_fixes.json. It fetches injuries_<season>.csv (older than
  3 h) and roster_<season>.csv (older than 20 h) itself: it runs before the steps that download them, and the first rebuild of a
  UTC day starts with no csv at all.
- **Checks.** `python3 availfix.py selftest` (38). On the real Week 10 rows: 5 corrected, 0 held, St. Brown and Burden untouched;
  same result from a cold start with both nflverse files missing.
- **Not covered.** Rows the injury refresh wrote ("did not practice, no game designation yet") are the refresh's to update. A desk
  OUT is never softened here. The sheet's own tab keeps the old row until a session writes the fix.

## 11/17, 7:45 AM CT: a ruled-out player cannot be bet from any page (tests/inactive_block.py) - with a correction

- **Correction of the 3:15 AM section.** It said the builder, Today and the boards could still offer a leg on an inactive player.
  Not so: since 11/1 every page reads the live injury list (/risk.js <- Supabase risk_feed; the slip-alerts function writes a
  game-day inactive there as OUT, detail "Inactive", for games within three hours). Checked this morning in a browser with that
  list answered by the test: Boards and player pages refuse every add button of his and put a "Ruled out" chip by his name; the
  builder refuses the tap ("... not added") and leaves him out of quick builds; his single-pick cards leave Today and Model's
  Best with a note ("Hidden since the build: ..."); a listed parlay that holds him gets a red banner.
- **What really was open** (found by ruling out, page by page, a player that page offers):
  - First TD: his row kept a live "Add to slip" FanDuel link and he stayed in "Most likely to score first" / "Best edges".
  - Under of the day (Today and the Short view): his under stayed on offer with its FanDuel button. The book voids it.
  - Model's Best teaser on Today: his row stayed, with "+ Builder".
  - Boost finder: he could be one of the three legs, FanDuel link and all (the page never asked the list).
  - Line shop: his rows stayed, with the other book's button.
  - The ready-made parlays on Today and Model's Best (`div.parlay`: Best same-game parlay, the Floor slip): no banner, and
    "Add all to FanDuel" still carried his leg. They get the Boards parlay's red banner now; the three book buttons and
    "Add all to slip" are hidden while it shows and "Open the board" stays.
- **How it works now.** A row can name its player: `data-rk="Player|Market"` on the row and, where the name is not the row's
  `.n`, `data-rkn` on the name element. risk.js then marks the row `bsr-out`, puts the chip after the name and refuses every
  sportsbook link inside it (`a.fdgo`, `a.bsbtn`, FanDuel / DraftKings / Hard Rock addresses - the click handler now stops
  `a.bsrblock` as well as `button.bsrblock`). Page scripts that keep a list listen for the `bs-risk` event the list fires when
  it arrives or changes: First TD re-fills its two lists, Line shop hides the row, the Boost finder searches again without him,
  the Under of the day shows the next day's card (or goes), the teaser moves the next row up.
- **Left as it was.** A leg handed to the builder by link (`?add=`) lands in the slip and is flagged - "High risk" tag, the
  "N legs in your betslip are at risk" pill with "Remove ruled-out legs" - rather than refused (the list is not loaded yet when
  the link is read). A posted promo holding him is the promo watch's job (a push to the owner).
- **The list is only as fresh as the ESPN mirror.** In game windows that is three minutes. Outside them see the timers section
  (11/17): until the owner runs the timers SQL again the mirror can be hours old on a weekday afternoon.
- **Tests.** tests/inactive_block.py, 16 checks, any week (clock a day before the first kickoff, finals stripped): Boards control
  and blocked, a tap adds nothing, builder, player page, First TD rows / lists / tap, Today pick card / teaser / Under of the day,
  Short view, the ready-made parlay, Model's Best, Boost finder, Line shop. It is in the pre-publish set.
- **Found by building Week 11 before the roll went out** (reprice.py --allow-week-change --publish none on the first Week 11
  mirror, 7:20 AM): the build and the page gate were clean (536 pages, 0 problems). Two tests assumed a mid-week build:
  social_elsewhere expected house slips to exist (a Tuesday build has none - fixed in the test), builder_fold expected the chip
  row to lead with games still to come, which was only true for a page built after the earlier games. That one was the page's
  fault: the builder's chip ORDER now follows the clock like its dimming (`chipState`), as Boards already did.

## 11/17, 8:10 AM CT: the news desk read other men's injuries as the player's own (and in-game exits as next week's status)

Found by reading the first screen of the News page on the Week 11 build: the second card under "Out or doubtful" was Carson Beck,
Arizona's STARTING quarterback. All 20 notes in that list were then read one by one; 7 were wrong.

- **Someone else's injury** (`strip_others`, `strip_subject_injury`, the "who ..." rule in `my_clauses`):
  - "Gardner Minshew's season-ending injury opens the door for Beck" made Carson Beck "News: out" (red flag on his legs, a proposed
    OUT row) through Week 10 and into Week 11. "<Other man>'s <injury words>" is the other man's.
  - "Lions star Aidan Hutchinson feared to have suffered season-ending knee injury celebrating sack of Drake Maye" was the source
    shown for Drake Maye's OUT. (Maye IS out - "out indefinitely with potential ankle fracture", Monday - and the note and the
    proposed row now cite that item.) Who suffered it is the last man named before the verb; only verbs whose subject is the injured
    man are read this way (suffered, sustained, underwent, tore, needs surgery), never "ruled out / placed / released".
  - "X replaces Y, who is out for the season": a "who ..." clause belongs to the last man named before it.
- **A status published while the team was on the field is an exit from that game** (`in_game_window`: kickoff to 4.5 hours later),
  whatever its wording, unless it is lasting (injured reserve, surgery, multi-week). "Geno Smith ruled out with ankle injury. Geno
  Smith's day is over", "A.J. Brown ruled out of Lions game", "Brock Bowers was ruled out of Sunday's matchup ... in the opening
  quarter" all stood as "News: out" for Week 11 because no in-game phrase the desk knew was in the clause about the player - and,
  being the most severe note, they hid Monday's real reports (Bowers "day-to-day ... not as bad as we thought", Smith "tests did
  not reveal any major injuries"). Those two now read "limited / questionable" from the Monday report; Brown reads "left last game".
- **Hopeful about this week in other words** (HOPE): ESPN "Out" + "eyeing a return to action Sunday" (Monangai), + "expect him to
  make progress ahead of Sunday's game" (Hockenson) are questionable, as the 11/10 rule intended. A hopeful line about the week
  after a bye stays OUT ("coming out of the Week 11 bye").
- On the Week 11 feed: "Out or doubtful" 20 -> 14; proposed availability rows 23 -> 18 (dropped: OUT for Beck, Brown, Bowers,
  Smith, Monangai, Hockenson; added: Smith QUESTIONABLE). Nothing else changed.
- `python3 news_desk.py --selftest` 54/54 (was 28).
- A session still reads every quoted headline before it writes a row (Step 2a-ii). The flags and the News page have no reader in
  between - that is where these showed.
- Not touched: role proposals read from passing mentions ("former Raiders starting quarterback Kirk Cousins", "could be without
  starting quarterback Baker Mayfield" both propose QB1 - true, for the wrong reason).

## 11/17, 8:15 AM CT: Model's Best - the first pick is on the first screen (page pass, step 9)

- On a phone the title was followed by five lines of introduction and five lines of small print about the plus-money rule; the
  first pick card started at the bottom of the screen (about 740 px of 844). The introduction is one sentence now ("Week N. Where
  the model and FanDuel's price disagree most.") and a rule line (`main.wk .subt`) longer than 110 characters folds to two lines
  with the same "More" button the long page introductions use (`foldIntro` in build_site.py; phones only, nothing removed).
  The first card now starts at about 530 px with its three book buttons in view.
- Player pages and the News page were looked at in the same pass: both already lead with content (last ten games against the
  line; the folded introduction and the team chips). The News page's content was the problem - see the news desk section above.
- Seen on the way, NOT changed (the owner's call, goes with Tuesday's biggest-gaps list): the second "plus-money edge" on
  Week 11 is DJ Giddens anytime TD +3300, model 11% against 3% priced. A model chance nearly four times the book's on a long
  shot is far more likely an input problem than an edge.

## 11/17, 8:25 AM CT: after the roll every scheduled rebuild would have stopped - reprice read the wrong data file (fixed)

- Since 11/15 a publish keeps the previous build's `data-<hash>.js` in /build/ (a page cached for a few minutes still names it).
  `reprice.live_data` took the last data file BY NAME. After this morning's roll the folder held data-02f3... (Week 11, linked by
  the page) and data-4ed8... (Week 10, kept): the old one sorts last, so reprice saw "the site serves Week 10", the mirror said
  11, and it would have ended every run with exit 3 ("rolling the week is a session's job") - a quiet skip, no failure mail -
  until a session published again. Inside a week the same mistake only miscounted "prices moved" against one build back.
- Now it reads the file build/index.html links (newest by time if the page cannot be read). tests/reprice_live.py, 5 checks, is
  in the pre-publish set. Found while checking the 8:16 AM publish, before the first scheduled run of the new week (9:20 AM).
- tests/inactive_block.py read the builder data the same wrong way; it reads the linked file too.

## 11/17, 8:55 AM CT: a late ESPN mirror stopped every publish through the weather step (fixed; the mirror still needs the owner's timer)

- `weather_feed.py` refused a feed more than 6 hours old and returned failure; reprice.py treats that step as a flag step, so
  the run ended with exit 6 ("a flag step failed (weather feed); not copied") and NOTHING was published - prices included. The
  feed comes from the ESPN mirror, which outside game windows runs only when GitHub's own schedule fires (see the timers
  section): today the last mirror was 2:35 AM CT, so every rebuild from 8:36 AM on would have failed. A hand-dispatched
  "changed" run at 8:48 AM did (run 44107059103). The nearest kickoff was 58 hours away.
- Now (`staleness`): up to 6 hours old = used as before; 6 to 24 hours = still used, and the line says "LATE, used anyway";
  more than 24 hours, or the wrong week = the step fails as before. tests/weather_gate.py 10.
- This is the second thing in one morning that rides on that mirror (the first: injury statuses). **Until the owner runs
  sql/github_timers.sql again, a session that finds the mirror old should start it by hand:**
  `gh api repos/joeymccarrick1/betsweep-site/actions/workflows/feeds.yml/dispatches -X POST -f ref=main`.
- Probably not the first time: on Sunday 11/15 the mirror gaps were 6.6 and 6.5 hours (7:18 PM Sat - 1:56 AM, 1:56 - 8:29 AM
  CT), so a rebuild between 7:56 and 8:29 AM that morning would have failed the same way. Not checked run by run.

## 11/17, 9:40 AM CT: owner's two answers - a touchdown pick needs a role; the game-card parlay steps its bar down

- **Owner on DJ Giddens +3300 in Model's Best:** "no shot dj giddens scores. I want players that are actually getting snaps, red
  zone looks, or potential for a long touchdown." `td_role` in build_builder.py: an anytime-TD leg makes a Model's Best tier
  (plus-money or TD) only with real snaps (40%+ projected; not counted for a quarterback, who is on the field every snap),
  red-zone work (15%+ of his team's red-zone chances on 20%+ of snaps), or a long-score record (a 30+ yard catch in two or
  more games this season on 25%+ of snaps). Each TD leg carries `tdr` (which one) and `rzs` (red-zone share). The build prints
  who it kept out. Week 11 Tuesday: Giddens, Tinsley, Ty Johnson, Van Jefferson, Abdullah, Singletary, Theo Johnson, Wright,
  Kaytron Allen, Ray Davis and Kyle McCord (a quarterback at +1200) left; Brian Thomas Jr. +650 stayed. Background: plus-tier
  TD legs longer than +600 went 2 for 41 in Weeks 9-10.
- **Owner on the game-card parlay** (12 of 13 cards were two game lines at about -6%): "I want there to be a best parlay but do
  your best." `best_parlay` now retries when no slip with a player leg comes out: the edge bar steps 8 -> 4 -> 0 -> minus 3
  points (`BP_EDGE_STEPS`); every other gate stays (nothing at -200 or shorter, the risk check, zones, role and trend gates).
  On a stepped-down bar a leg with no script table (passing TDs, rush + rec ...) rides with the same chance in every ending.
  The card says "best available" (title text names the bar) and the record carries `bar`.
  Week 11 Tuesday: 3 cards have a player leg (BUF-MIA, CIN-WAS, JAX-NYG, all priced at or better than fair); 10 are still
  game lines - five of those have no props posted yet, and in Thursday's game 7 of 92 usable legs have the model at or above
  FanDuel's price and 6 of the 7 fail the risk check. `BP_DEBUG=1 python3 build_boards.py` prints the rows per game and bar.

## 11/17, 11 AM CT: Tuesday grades with Week 10 in - one flag gets a weight, a traded starter is no longer a fill-in, promo grader reads passing TDs

- **Flag grade, Weeks 8-10** (`research/flag_grades_w8_w10.txt` / `.json`; boards = the last build before Sunday's first kickoff, pulled
  from a blobless clone of the site repo because the working clone is shallow): 4,688 over legs, 636 player-weeks, all overs 2.6 points
  under their prices. By the standing rule (same direction every week, 100+ player-weeks):
  - **Matchup shifting** (info): 7.7 under, under in all three weeks, 198 player-weeks, t -2.9 -> `sweep.TAG_W["Matchup shifting"] = 1`
    (one watch point; still shown).
  - **Soft matchup** held (6.3 under, under each week). Stays at 0.
  - Not changed: Cold L3 (bad) is OVER its prices all three weeks (+6.0) but on 76 player-weeks - FanDuel seems to price the slump already;
    revisit at 100. Hot L3 (good) is no better than the average leg (0 / 0 / -9). The risk score still does not sort legs: score 0 -3.2,
    score 1 +1.1, 2-3 -6.6, 4+ -1.3; among floor legs "some risk" is the bad group (-10.7, 231 legs).
- **honest.py / learned.py with Week 10** (8,094 graded legs, Weeks 6-10): forecast error model 0.2419, FanDuel no-vig 0.2352, honest
  chance 0.2345, learned 0.2342. Legs the model had at 70%+: model said 75.7%, they hit 62.7% (honest chance said 62.9%). The shadow list
  had no real Week 10 test (first written Sunday night, three singles); Week 11 is its first full week.
- **Sheet fix - a traded starter is not a fill-in.** 'AUTO - QB Projections'!AK ("Fill-in Starter") said YES for any QB1 who had started
  under half of his CURRENT team's games, and the fill-in path projects from that team's attempts per game. Jacoby Brissett (8 starts for
  ARI at 258 yards a game, traded, 340 for BAL in Week 10) was projected 176.8 - the flag check's biggest gap two weeks running. AK2 is
  now one spilled MAP formula (AK3:AK109 cleared - nothing may be typed there): fill-in only if he ALSO has fewer 20+ attempt games this
  season on any team than half his team's games. Brissett 176.8 -> 241.4, Kirk Cousins (MIN) 196.5 -> 218.3; Beck, Lock, Mendoza,
  McCarthy, Milton, McCord and DeVito stay fill-ins. Old per-row formula:
  `=IF(A2="","",IF(AND(AE2="QB1",N(AJ2)>0,N(AI2)<'AUTO - Settings'!$B$161*N(AJ2)),"YES","NO"))`.
- **grade_promos.py** reads Passing TDs, Completions and Rushing Attempts / Carries (both Monday slips had "Passing TDs 1+ - not gradable
  here"). Re-graded Week 10 in a scratch copy: same nine results.
- **Flag check gaps worth a look each Tuesday** (data/flag-audit.json): every one of this week's 20 biggest gaps is the model UNDER
  FanDuel, most on receptions floors (Jefferson 6+ 37% vs 76%, Kittle 5+ 37% vs 69%) - the model treats a 5.0 catch average as a coin flip
  at 6+ and FanDuel does not; the honest-chance layer already discounts the model there.

## 11/17, noon CT: FanDuel's same-game discount, measured and used (owner: "get to the FanDuel same game discount")

- **What was wrong.** Every same-game price the site printed was the legs multiplied. FanDuel prices same-game legs together and keeps
  more on long slips, so the builder's "FanDuel price", its EV, the game-card best parlay and Today's same-game card all overstated the
  payout. Worst case on the Week 11 Tuesday board: JAX-NYG McCarthy 218+ pass yds + Over 46.5 showed +258 and EV +20%; FanDuel's
  price is about +188 and the slip is 3.5 cents under fair.
- **The measurement** (`research/sgp_discount.py`, `.json`, `.md`): 30 same-game slips with FanDuel's own price, Weeks 7-10 - the 16
  we posted (promo tab column E; the two Week 6 slips are the legs multiplied and are left out) and the 14 prices the owner read off
  his betslip on 11/14 for the every-game test sweeps (`research/sgp_quotes_owner.json`: 'ASSIST - Slip Log' rows 14-23 and the
  variants in their notes, with that morning's leg prices from the 10:22 AM site build). FanDuel's payout against the legs multiplied:
  4 legs 58-118% (median 87%, 18 slips), 5-6 legs 59-82% (68%, 4), 7+ legs 6-61% (28%, 6); two 3-leg quotes (80%, 103%), no 2-leg quote.
- **The estimate** (`sgp.py`): price for n legs in one game = exp(-c (n-1)^p) / joint, where joint = FanDuel's implied leg chances joined
  with the builder's own same-game correlations (n = 1 gives the leg's own price). The script fits c for p = 2, 2.5 and 3 and keeps the
  p that misses least when each slip is priced by a fit that never saw it: p = 3, c = 0.00146 (multiplier 99% at 3 legs, 96% at 4,
  91% at 5, 73% at 7, 47% at 9). Median miss: 6% of the price (3% on the twenty 2-4 leg slips, 15% on the ten longer ones), against
  10% for the old constant (0.85 / joint + 0.15) and 19% for the legs multiplied. Long slips still miss by a lot both ways; it is
  always shown with "≈".
- **Where it shows.** Builder: the slip panel's FanDuel price ("≈ +196 · same-game estimate · legs multiply to +252"), EV, edge, payout,
  suggested stake, the slip bar, Sweep this slip, swap / drop previews, "Build me a +N", saved slips (the saved price is the estimate)
  and the share text; a line under the price says why, with the measured numbers (`D.sgp.note`). The target slider keeps working on the
  legs multiplied and says so. Boards: the game-card best parlay is priced and ranked with the estimate (`rec["dec"]`; the legs
  multiplied stay in `rec["dec_mult"]`), so the calls archive, Today's same-game card, the simple view and the Boost checker all carry
  it. Guide: a section with the table. One leg per game is unchanged everywhere.
- **Not covered.** Passing TDs have no correlation code, so a quarterback's passing TDs next to his yards or the over is priced as if
  unrelated (Herbo Fully Loaded: +259 quoted, +326 estimated). Either-or TD legs take the first player's code. Promo cards still need
  FanDuel's own price typed in column E.
- **To sharpen it:** two- and three-leg quotes. Any same-game promo adds one; a handful of price checks from the owner (open the link,
  read the price) would settle the short end.
- Tests: `tests/sgp_price.py` (29: one leg per game is the legs multiplied; two legs in one game carry the mark, match the Python
  fit and sit under the legs multiplied for a quarterback with his receiver; light and dark). Added to the pre-publish set.
- Also fixed on the way: the builder's "Same slip at each book" row ran off the right edge of a phone (a column flex that wrapped).

## 11/17, 12:30 PM CT: Week 11 WR-CB chart loaded; the chart's alignment flag was upside down for Weeks 8-10; Sweep says rewritten

- **Loaded** (owner upload NFL26_CS_WRCB_Week_11.pdf, 2 pages): 'AUTO - WR CB Matchups' rows 425-502, 78 receivers, 26 offenses
  (ATL, CLV, GB, LAR, NE, SEA on bye), no shadows. Read back through the mirror: 0 mismatched cells. Clay coverage edges: Pickens,
  Lamb, St. Brown, Dell, Tyson, Nabers, DeVonta Smith, Evans. Tough coverage: Duvernay, Fehoko, Ja'Kobi Lane, Legette, Iosivas,
  Quentin Johnston, Jennings, Felton, Malachi Fields, Mooney, Brandon X. Smith.
- **The loader is a script now**: `python3 -I wrcb_load.py <pdf> <week> <first empty row>` writes out/wrcb_load.json (the four value
  blocks and the first-row array formulas, each with its range); after the mirror refresh `python3 -I wrcb_load.py <pdf> <week>
  --check in/wrcb.json` must print 0 mismatched cells. It reproduces the Week 10 block exactly.
- The mirror used to stop at row 600 of 'AUTO - WR CB Matchups' (Week 13 would not have fit). FIXED 11/17 1:16 PM: owner "Push the
  chart loading line" - .github/sheets_pull.py on main (1e494eda) and call C above now read A1:AT2500; the mirror ran on it and
  returned all 501 chart rows. (A session still does not push other files under .github on main unasked.)
- **Sign bug, fixed.** Clay's page-2 ranks: 1 = the defense that allows the MOST (the easy matchup) - checked against the cell colours
  (TEN's 1s are green, KC's 32s red) and against WR points actually allowed (correlation 0.99 with our own "allows most" order). The
  Alignment Def Score must be (16.5 - rank) / 15.5. The Week 5, 8, 9 and 10 blocks had (rank - 16.5) / 15.5, so for Weeks 8-10 the
  sheet's CB Matchup Flag was reversed: FAVORABLE meant the tough draw. What that touched: the builder's "Coverage ... Defense ranks
  tough for his alignment" watch sat on receivers with the EASY draw, and Under of the day skipped unders on the wrong receivers.
  Clay's own deltas (the ▲ ▼ arrows, Coverage edge, Tough coverage) were never affected. All four blocks are now one array formula
  each with the right sign (AK2, AK167, AK251, AK341); Week 7 was already right.
- **Regraded with one sign, Weeks 7-10** (`research/wrcb_regrade.py`, `.txt`; 297 receiver-weeks): FAVORABLE went over the receiving
  line 43.5% (46), NEUTRAL 53.2% (190), DIFFICULT 48.7% (39); thirds by alignment rank 51.6 / 48.4 / 52.7%. So the alignment read does
  not beat FanDuel's lines (easy draws do gain about 8 yards on tough ones against season averages - the line already has it). The
  11/11 note that the sheet's flag "graded with signal" (FAVORABLE 56%, DIFFICULT 39%) was the mixed signs. Nothing was demoted:
  the owner keeps the coverage sentences and arrows (11/11); the easy side now gets "Defense ranks soft for his alignment" as
  information. Under of the day keeps its coverage skip (owner: "I'd skip it if coverage disagrees").
- **Sweep says with the chart** (`voice/voice-w11.json`): a session that rewrites lines between rebuilds commits them to the bundle;
  `reprice.ensure_voice` uses that file only while its "built" stamp is newer than both out/voice.json and the published
  /b/voice.json (tests/reprice_live.py, 10 checks). Rewritten: HOU-IND (Dell has the softest matchup), BUF-MIA (Miami stingy in the
  slot; pick Cook anytime TD -185), CIN-WAS (Diggs lives in the slot, Cincinnati allows the 3rd-most to it; pick Diggs 5+ catches
  +110), DAL-TEN (Lamb and Pickens), DET-TB (St. Brown), JAX-NYG (Nabers soft, Fields and Mooney tough), MIN-SF (Minnesota stingy
  by rank, Evans the softest matchup). Two picks ride; the others describe.
- **The share card's risk gate matches the builder's** (`build_boards._risk`): graded tag weights and the hard-risk tags count. Until
  now it added kinds only, so a Losing side or Blowout script leg with three good flags counted as low risk: the morning's picks for
  CIN-WAS (Diggs 43+ yards), JAX-NYG (McCarthy 218+) and MIN-SF (McCaffrey 40+ receiving) all carried one. Board picks must be board
  markets (no Rush + Rec Yards, no Passing TDs).


## 11/17, 1 PM CT: every-page pass (owner: "look over every single page ... optimize it, make it look better") + departed targets
What changed on every page (phones, build_site.py): the title block now scrolls away and only the chip row sticks under the site bar
(`.top{display:contents}`, `.top .nav{position:sticky}`); the old hide-on-the-way-down / show-on-the-way-up title changed the page's
height each time and moved the content ~50px on browsers without scroll anchoring. A chip row with ONE link (a back link: /trade/,
/season/) is not pinned (`.top .nav:not(:has(a + a))`). `landOnHash` adds the pinned row's height.
Page by page (all measured at 390x844, light and dark, /tmp-style audit of 43 page types: no sideways scroll, no script errors):
- /dfs/: the salary instructions fold behind one row ("Load a salary list", opens itself on a message or a dragged file) so the
  player pool is on the first screen. EVERY chip on the page sat 26px low: the page template has its own `.tag` (a section heading)
  and `.dfs .tag` only overrode part of it. Reset there. Same family: /trade/ statuses used the template's `.st` (one-line chip), so
  "IR through Week 10" forced the player column to 218px and pushed the A / B add buttons off a phone for the whole table. They wrap now.
  CLASS NAMES ON TEMPLATE-BUILT PAGES (dfs, trade, season, team) COLLIDE WITH template.html (.tag, .st, .bl ...): reset what you reuse.
- /usage/ and /benefits/: the tables were 725px in a 344px box (three of seven columns showed; the FanDuel leg was two swipes right).
  On phones each player is a block: name, five labelled numbers (td[data-l]), the leg under them (td.lg). No thead on phones.
- /survivor/: pick first, then "Win chances from" (kept visible - owner 11/10), the teams grid (6 across on phones), "Pool settings"
  (plan through / rename / clear / remove) folded, tables last. render() writes the call into #svpick. "drops the whole run from 15%
  to 15%" now shows the decimal or says "about the same". tests/survivor_plan.py passes unchanged.
- /teasers/: REBUILT ON REAL HISTORY. The model's margin IS FanDuel's line, so the smooth curve said 68% for every 6-point leg and
  47% / -9.9 for every pair. build_teasers.history() now grades every teased leg, regular season since 2015, at the closing line in
  in/games.csv, by kind of move (through 3 and 7 / through one / past zero / neither / totals); a leg's chance = its kind's rate,
  shifted by the model's distance from the line. Since 2015 at 6 points: through 3 and 7 74.1% (1,157-405), one key number 70.8%,
  totals 68.2%, past zero 67.9%, neither 66.2%. At -130 a leg needs 75.2%: the page says so in one sentence ("Nothing clears this
  price; ... need about -120 or better") and the sentence follows the price box. A bare number in the box is a minus price (phone
  number pads have no minus key).
- /build/: the slip has a box for FanDuel's own same-game price (#sgq, sign button, Use it / Back to the estimate). SGQ is keyed by the
  exact legs + prices and kept for the visit; slipPrice() returns {quoted, est}. tests/sgp_price.py: 43 checks. Bankroll field styled.
- /beat/: the suggested-legs scroller fades at the bottom instead of slicing a row. /targets/: "wr37" -> "WR37" (str.capitalize()).
- /badbeats/: a promo with no price showed a lone "+". /season/: receipt links were the browser's default blue. /receipts/weekN/:
  six-column tables fit a phone. News desk notes end on a sentence or a word (was a flat [:220]). First TD: no-role players are out of
  the edges strip (projsnaps role check). Game previews: news line cleaned, "FanDuel line: HOU -11.5, total 44.5", weather sentence.
  /me/: empty slips state has two buttons. Today link chips and player-page book buttons are full touch size.
- NOT a bug: the local gate says "MISSING FILE /receipts/week10/ ['404 /s/tpl-<old>.css']" after any template.html change, because the
  kept receipt links the stylesheet it was published with and gp/site only has the new one. The clone keeps it (reprice prunes s/ only
  when no page links a file), so the published site is whole. Check the published copy with SITE=/home/claude/betsweep-site.
- STILL STALE: /how/ quotes "three graded weeks" (Weeks 6-8). Five are graded now; the numbers need a recount before the text changes.

DEPARTED TARGETS (sheet, 11/17 1 PM). Tuesday flag check, 20 biggest model-vs-FanDuel gaps: seven were Colts pass catchers. The Colts
traded Keenan Allen (SF) and Josh Downs (KC) before Week 10 - 115 targets in nine games - and the absence bump only counted teammates
who are OUT this week ON THE SAME TEAM, so nobody inherited a target. FanDuel had Treadwell 3+ catches at -130; the sheet had him at 1.25.
- New tab 'AUTO - Departed Targets' (one formula in A1): every (player, old team) in the game log whose team on the projection tabs is
  now different, with 2+ games and 3.3+ targets a game for the old team (Settings B201, the same "key absentee" bar). Column G =
  his targets for the old team / that team's games so far = the same quantity "Vacated Targets If OUT" produces.
- 'AUTO - WR Projections'!AU2:AU300, 'AUTO - TE Projections'!AQ2:AQ250, 'AUTO - RB Projections'!BB2:BB300 (Absence Target Bump):
  z_vw / z_vt / z_vr each add SUMIFS('AUTO - Departed Targets'!$G$2:$G$100, ...$A = team, ...$B = "WR" / "TE" / "RB"). Written with one
  repeatCell per tab (the row references step by themselves). Nothing else in the formulas moved; the shares are still Settings
  B197:B200. To undo: delete the three "+SUMIFS('AUTO - Departed Targets'...)" terms (repeatCell again) - the tab can stay.
- Checked through the mirror, every row of the three tabs before and after: only Colts changed. Treadwell 14.5 -> 27.8 rec yds and
  1.25 -> 2.39 catches (FanDuel 30.5 / 3+ at -130), Dulin 13.2 -> 32.1, Burks 8.2 -> 18.7 (16.5), Warren 39.2 -> 41.8 (41.5),
  Taylor 2.71 -> 3.05 catches. "Reception Audit Flag: ERROR: RECEPTIONS > TARGETS" on Burks / McGowan is the audit comparing bumped
  catches with un-bumped targets - nine other rows already carried it, nothing on the site reads it.
- The receiving side needs nothing (checked 11/17 1:30 PM): Allen's row (SF) and Downs's (KC) carry their season volume, and their
  first games for the new teams matched it - Allen 7 targets / 5 catches / 61 yards at SF (7.2 a game before), Downs 5 / 4 / 53 at KC
  (6.1). Their new teammates' rows did not move either (Kittle 6.7 targets, Evans 6.8, Rice 7.2).
- TUESDAY FLAG CHECK, the 20 biggest gaps after the fix (data/flag-audit.json built 12:59 PM) - how to read each when writing Sweep says:
  input lag, not an edge: Emari Demercado TD -120 (HOU's RB2 by ESPN's chart, 7 carries last week; the model has 0.2 TD),
  Justin Jefferson 6+ catches -310 (13 targets / 9 catches last week; the model is on his 5.0 season average), Kirk Cousins 5+ rush
  yards (a 1.1-yard projection is read as "never" - low-mean rushing lines are not a market this model prices), Ashton Dulin (the
  bump now OVERshoots FanDuel: 28 yards vs a 16.5 line, two long catches in a six-game log).
  the model's lean, and the owner's own rule agrees - avoid the overs, do not bet the unders: Miami with Kyle McCord (McCord 150+
  pass yards, Douglas and Washington 4+ catches, Gordon 50+ rush yards), Brock Purdy 225+ and George Kittle 5+ catches at MIN (#31
  against the pass - the sheet still has Kittle at 6.7 targets; it is the matchup, not the Keenan Allen trade), Joe Burrow 301+.
  a warning on a player we feature: Dalton Kincaid. FanDuel's receiving line is 25.5; he averages 54. His snaps fell to 46% the last
  two games (Dawson Knox 72%) with 3 targets in each. The model still projects 47 yards and he leads the plus-money list (3+ catches
  +162). Owner 11/15: check whether a pass catcher's trend is going down before using him. Josh Palmer to IR this week helps him;
  the snaps do not. OWNER 11/17 1:15 PM: "Kincaids still good. They were just utilizing different TE sets last week." - so Kincaid
  legs are fine in posted slips; a one-week snap dip from a personnel-package choice is not a falling trend.

## 11/17, 1:30 PM CT: owner's three answers - Kincaid stays, the chart line is pushed, /how/ is recounted and now counts itself
- Kincaid: "Kincaids still good. They were just utilizing different TE sets last week." Kincaid legs are fine in posted slips.
- 'AUTO - WR CB Matchups' mirror range: A1:AT2500 on main (see the 12:30 PM section).
- /how/ ("How BetSweep picks"): how_stats.py counts every number on the page from in/legsnaps.json on each build (how_body.html
  carries {{KEYS}}; build_site.py fills them; with no snapshots the 11/17 count stands in). Same definitions as the 11/4 audit - on
  Weeks 6-8 alone it returns that audit exactly (tests/how_stats.py, 16 checks, in the pre-publish set). Weeks 6-10, 8,094 legs:
  every leg -9% (49.0% hit vs 53.9% priced); favorites -130 to -400 hit 60% vs 67% (-10%, 3,434 legs); rushing overs -17%, negative in
  all four price bands (1,199); +150 or longer with the raw model 5+ points over: 39% vs 31%, +23% (240 legs, ahead in all five weeks;
  by week +30, +16, +55, +9, +9). Two sentences had stopped being true and are now written by the count: touchdown scorers at +151
  or longer are -3% as a group (497 legs; +8% after three weeks) and the plus-money passing sample is three legs. The weights
  sentence reads calib.W_MARKET (about half on touchdowns and receptions since 11/10 - the page still said two thirds on touchdowns).
- The same count feeds the plus tier's line on Model's Best (home.py) and the builder's tier chip (build_builder.py __PLUS_TXT__):
  how_stats.plus_phrase() = the tier's own four markets: "Weeks 6-10: 40% hit against a 30% price, +30% at a unit each (175 legs)".
- Pre-publish list: add `python3 tests/how_stats.py` (no browser, one second).
- 1:50 PM, the other tier lines were stale too (they quoted Weeks 6-7) and are counted now (how_stats.tier_phrases / _tiers, the
  builder's own tier rules; overs only, and without the touchdown role rule, which cannot be rebuilt for past weeks): the builder's
  even / touchdown / safe chips, Model's Best's touchdown and even-money subtitles (the touchdown one still said "longer-priced
  scorers have paid"), and one line on /how/ ("so far those overs have hit 59% against a 53% price (152 legs)").
  Weeks 6-10: even tier overs 59% vs 53% (+11%, 152 legs; by week -9, +20, +17, +23, +16); touchdown tier 38% vs 39% (47 legs; 4 of
  20 in Weeks 9-10); safe tier 64% vs 68% (333 legs).
- A LEAD, NOT A RULE YET: inside the even tier the result is nearly all receiving yards where the raw model is 12+ points over a
  near-even price (-135 to +115): 45 of 65 (69%) against a 53% price, ahead in all five weeks (8-12 points over: 20 of 39, no edge).
  Several lines of one player in one week count separately in that 65, so the real sample is smaller. This week it names two
  players: Dalton Kincaid (25+ / 26+ / 30+ receiving yards) and Ashton Dulin (whose number is the trade bump overshooting). Every
  leg is frozen weekly, so the count keeps itself; look again when it has 100+ legs before building a slip rule on it.
- NOT RECOUNTED (each has its own definition; a Tuesday job): the fixed-span numbers inside flag texts and slip warnings ("Weeks 6-9
  (439 legs)", "graded Weeks 6-8, favorites returned about -9% each"). They name their span, so they are dated, not wrong.
- 2:07 PM, THE BUMP OVERSHOT ON ONE PLAYER AND PUT HIM ON MODEL'S BEST: Ashton Dulin (5 catches in 6 games, two of them 55 and 30
  yards) carried "Adj Yds / Rec" 21.4, so 2.07 inherited targets were worth +20 yards: 32 projected against FanDuel's 16.5-20.5, an
  "even" tier leg on Model's Best. Inherited targets are ordinary targets, not his long ball. 'AUTO - WR Projections'!L2:L300 (Proj
  Rec Yds), the bump term only: when a receiver has fewer than 15 catches (G x D), the bump values a catch at the smaller of his own
  yards per catch and the tab's average (SUMPRODUCT(I, D) / SUMPRODUCT(G, D) = 13.0 today). 15+ catches: unchanged. Was
  ROUND(N($AU)*N($AK)*N($AL),1); now ROUND(N($AU)*N($AK)*IF(N($G)*N($D)<15,MIN(N($AL),<tab average>),N($AL)),1). One repeatCell.
  Through the mirror, all 230 receiver rows before and after: six moved - Dulin 32.1 -> 24.1, five others by under a yard (Virgil,
  T. Burks, Z. Jones, C. Allen, Bryant). On the site Dulin is now within four points of FanDuel at every line and in no tier.

## 11/17, 2:45 PM CT: owner "Fix the 2 open things" - new-market correlations, and the flag numbers count themselves
(1) PASSING TDs HAD NO CORRELATION CODE. The four markets added 11/5 (Passing TDs, Completions, Interceptions, Rush Attempts) were
built with "c": "" - a quarterback's 2+ TDs and his 225+ yards priced as strangers (model chance for the pair too low, same-game
estimate too high). research/newmkt_corr.py measures 37 pairs on nflverse 2024-25 (latent correlation = 2 sin(pi/6 x Spearman);
tetrachoric where one side is a touchdown) and writes research/newmkt_corr.json; build_builder.py gives the legs codes QB_PTD /
QB_CMP / QB_INT / <pos>_ATT and merges the rows into CORR (a row in the sheet's own tab always wins) and the stat-vs-margin / total
rows into GLCORR. Checked two ways: the method returns the sheet's own passing-yard rows (0.37/0.41 vs its 0.43/0.40; 0.13/0.14 vs
0.13/0.18), and the new numbers reproduce real joint hit rates at typical lines - QB 2+ TDs with 225+ yards: real 30.9%,
independent 22.1%, rho 0.50 gives 30.4%; QB 2+ TDs with a receiver's TD: real 22.2%, rho 0.55 gives 22.1%; back 15+ carries with
60+ yards: 33.3% vs 32.9%. Same player: no shrink. Teammates / opponents: x 0.9 (the sheet's older rows use x 0.75; here the
unshrunk number already matches the joint rates). NOTE the sheet's two touchdown rows (QB_PASS-WR_TD 0.14, QB_RUSH-QB_TD 0.25) are
about half what this method gives (0.32, 0.48) - they look like plain correlations of a yes/no, which understate; not changed today.
On the page: Jayden Daniels 2+ pass TDs with 226+ yards = about +169 (legs multiply to +247). tests/sgp_price.py: 49 checks.
Re-run `python3 research/newmkt_corr.py --write` when a season is added to in/.
(2) FLAG NUMBERS. flag_stats.py recounts on every build what the flags quote: the main-rushing-line under rate (now ALSO the flat
chance on a rushing under: RUSH_UNDER_RATE = the counted rate, guarded 0.50-0.62; 389 lines, 56.8% -> still 0.57), near-zero floor
legs (247: 61% vs 70% priced, under in all 5 weeks), yardage floors by closing spread (underdogs of 5.5+: 299 legs, 60% vs 70%;
favorites: 68%) - the "Losing side" sentence now says "underdogs of 5.5 or more" because past endings are not archived -, favorites
(-10% a leg; -6% even with a model edge), the model 10+ over the book (said 66%, hit 51%), and walk-forward what the reliability
flags went on to do: team-markets 4+ under their prices -3.7 points vs -2.9 for the rest; "Reliable" players -2.3 vs -3.4 for the
rest; "Volatile" players -3.2, THE SAME AS THE REST - that flag does not separate anything yet (kept as a watch flag; its sentence
now says so; weigh that next Tuesday). tests/flag_stats.py (14): Weeks 6-9 returns the 11/11 grade (312 lines, 57.1%).
Still typed, on purpose: role_rising.py's two "Week 6-8 check" notes (they need weekly snap shares, which are not frozen) and
build_teams.py's "tested on Weeks 6-8" (it describes a test, not a running number). Today's plus-money line on Today reads the count.

## 11/17, 3 PM CT: buy, hold or sell on the fantasy pages (owner: "suggest whether to tank or buy ... who to trade for ... get rid of vets to get better draft position")
Where: the trade calculator's league view (/trade/#league, card #slOutlook above "Trade ideas for you"), reached from a new
"Buy or sell?" card on the Fantasy page (/team/). With a Sleeper username already on the device the link imports by itself.
Code: fantasy_outlook.py (CSS + JS, window.bsOutlook) included by build_trade.py; nothing is computed at build time.
- Odds: each team's weekly score ~ Normal(mean, 19% of the league's average score; floor 14). Mean = league average + half of (its own
  points per game - average) + half of (its best lineup by the model's adjusted points per game - the average lineup). The weeks left
  (games played + 1 .. playoff_week_start - 1) are read from league/<id>/matchups/<week> and played 3,000 times, wins then points,
  playoff_teams spots, plus the median game when league_average_match is on. Seeded by league id + games played: same standings,
  same odds. Kickers, defenses and IDP slots are ignored (both teams have them; the model does not value them).
- Verdict from the reader's odds: 70%+ Buy; 35-70% Hold ("buy small, sell nothing"); 12-35% long shot; under 12% out. Sell is only
  offered in dynasty (settings.type 2) and keeper (1) leagues; a redraft team that is out is told nothing carries over.
- Who to trade for (Buy / Hold): players on teams at 25% or less who add 1+ point a week to the reader's best lineup, top five by
  gain, each with an offer: one bench player within 20% of his value, else two that add up to it, else the rookie pick nearest his
  value (dynasty values only). Who to sell (dynasty / keeper, long shot or out): the reader's veterans (QB 31+, RB 26+, WR 28+, TE 29+,
  or 70%+ of their value in this season) worth 400+, each matched to the contender (50%+) whose lineup he lifts most, with a player 25
  or younger off that bench at 60-120% of his value to ask for, else the nearest pick. The draft slot the team is tracking for
  (teams expected to finish below it + 1) is stated with "in a reverse-standings rookie draft" - it is advice to SELL POINTS, never to
  bench starters. Load puts the deal on the calculator (data-ol="give;give|get").
- NOT read: which picks each team owns (league/<id>/traded_picks), FAAB, the trade deadline date. A pick suggestion is a price, not
  a claim that the other team has that pick.
- Test: tests/trade_outlook.py (35 checks) mocks Sleeper with a ten-team league drafted from the page's own players: contender in a
  dynasty league (Buy; targets only from teams that are out; odds add up to the spots; same odds twice), the same roster at 1-9
  (Sell; buyers are contenders; draft slot stated), 1-9 in redraft (nothing to sell), and the one-tap arrival. The sandbox cannot
  reach Sleeper, so the real API has NOT been exercised end to end by a session - the calls are the same ones the page already made
  (rosters, users) plus matchups/<week>.

## 11/17, 6:30-8 PM CT: owner "what else needs to be done?" - checks, the card parlay pick, Volatile off slips, fantasy pages for many leagues, market 70%

**State at 6:30 PM.** Nothing failed in the last 25 runs; every Week 10 row of 'ASSIST - Slip Log' (rows 9-60) has a result and every
losing row a why-tag. Week 10 by tag: thin role 14, bad luck 11, wrong script 20 (7 of 52 won). After the 11/15 rules (rows 43-60, 16
losses): 1 thin role, 2 bad luck, 13 wrong script, and 12 of the 16 died on one quarterback's passing night (Rodgers 143 yards needing
200, rows 46 / 48 / 49; Herbert 129, rows 50-57 and 60). Both posted Monday slips (rows 57, 60) needed Herbert's yards and a TD pass.

**The timer note is closed.** The owner ran sql/github_timers.sql again on the morning of 11/17: since 9:20:01 AM CT feeds.yml has been
started by dispatch on every ten-minute slot (56 of 56 through 6:30 PM, none failed). The three notes above that say "until the owner
runs the timers SQL again" no longer apply; the hand dispatch is only for a mirror found old.

**Passing-yard legs, Weeks 6-10 (437 graded).** Favorites (-400 to -131) hit 62.7% against 67.9% priced, -7.6% a leg (209 legs): the
same as receiving yards (-8.6%) and receptions (-9.4%). The market is not the leak; one leg stacked into every slip is. Where the
projection sat 25+ yards over the line: 61.0% against 71.2% (-14.4%, 77 legs) - a wide gap on a passing floor is not safety. By closing
spread: underdogs of 3.5+ 57% against 68% (61 legs, 38 QB-weeks), favorites 64 / 68, within a field goal 65 / 68. Thin; not a rule.

**Game-card Best parlay (bp_pick.py, build_boards.dogml, tests/bp_pick.py 25).** Tuesday 3:50 PM: 10 of 13 cards were two game lines
at -6 to -10 cents (8 of those games had no props posted - their ~100 builder "legs" are all spreads, totals, moneylines; HOU-IND has
props and one player leg reaches the last gate, Nico Collins 6+ catches at +172, which no strip takes; MIN-SF none).
- With nothing within 5 cents of fair the picker took the best EV outright; the first pass prices at 3,000 draws, where a slip's EV
  moves about two cents by simulation alone. Now those candidates are re-priced with the card's own draws, slips within 3 cents of the
  best EV are tied, a slip with a player leg beats two game lines, then the most likely to hit wins.
- A card parlay carries no moneyline the model has under a coin flip, unless Sweep says calls that side. This - not the tie - moved
  PHI-PIT off Eagles ML + Over 38.5 (+423, 18%, -6.8c) under "Model has PIT 21.5-17": the PIT pairs were 3.4 cents behind it.
  (Told the owner at 6:50 PM it was "a fraction of a cent" - true of LAC-NYJ at 3,000 draws, not of PHI-PIT. Corrected in the report.)
- Changed 11/17 evening: PHI-PIT -> PIT -4.5 + Under 38.5 (25%), LAC-NYJ -> LAC -3.5 + Over 41.5 (24%), MIN-SF -> 49ers ML + Over 46.5
  (29%). The five big-spread cards keep "dog + total": the favorite's side is juiced to -115 and fails the 3-point gate.
- Home page: "Built for the game's most likely script" only when it is (bp_pick.fit_note); otherwise "Does best if ... (N% likely)".
- `BP_DEBUG=1 python3 build_boards.py` prints every candidate, its chance per ending, and the rule that picked.

**Volatile is off slips (owner "Sure").** sweep.TAG_W["Volatile"] = 0: no risk point, off the builder and the boards, still on the
player page. Walk-forward Weeks 7-10 it did not separate (3.2 points under the price against 3.4 for the rest). 17 players carried it;
7 legs leave Some / High risk for Low. Re-check on Tuesdays (flag_stats prints it).

**Fantasy page and Trade calculator for a manager with many leagues (fantasy_nav.py, tests/fantasy_nav.py 82, trade_outlook 35).**
Owner: "more intuitive and maybe condensed. It's a lot of scrolling ... I have a ton of sleeper teams". Measured at phone size with a
14-league mock account: Trade calculator 19.6 screens (league buttons 0.6, import box 1.2 screens down, rankings 13.7), Fantasy 8.2.
- `bsLg` (league bar + sheet): the bar shows the league on screen, record, place, and on the Trade calculator the verdict; the sheet
  lists every league with a search box past eight; each row fills in its record (one rosters call per league, three at a time, kept 30
  minutes in sessionStorage) and - Trade calculator only - Buy / Hold / Sell / Out with playoff odds (bsOutlook.quick: the card's own
  odds and 70 / 35 / 12% cut-offs, 1,500 sims, that league's schedule). 14 leagues = 14 + 56 Sleeper requests, once.
- `bsTabs`: one section at a time. Trade: Calculator / My league / Rankings (import or /trade/#league opens My league; any Load button
  opens Calculator). Fantasy: Lineup / Roster / League / Waivers (League goes for a hand-built team). The row stays under the site bar;
  on the Fantasy page the page-links row above it no longer sticks.
- A saved username loads by itself on both pages (before: typing + a button on Fantasy, only /trade/#league on Trade). A hand-built
  team (bs_team_mode = manual) is left alone. The connect form goes once connected; "Use another" in the sheet brings it back.
- Trade: the format toggles fold into one line that follows the league picked; rankings show 30 rows + "Show all N"; the method note
  folds. Fantasy: the two intro cards are two small buttons; "How this works" folds; the waiver list's matchup chip no longer stretches.
- After: Trade calculator 2 screens (Calculator), 3.3 (My league), 3.7 (Rankings); Fantasy 2.5-3.1 per tab.
- NOT done: verdict chips on the Fantasy page's own sheet (they show there only when the Trade calculator computed them in the same
  session); draft-pick ownership (league/<id>/traded_picks).

**Market share of a trade value: 30% -> 70% (build_trade.MKT_W).** Owner, after loading his own leagues: "I think we need to add
keepcuttrades rankings and blend into ours until we can beat it." KeepTradeCut's FAQ: no API, scraping forbidden, and using its full
values in another tool is forbidden by its terms - so its numbers are not used. The market on file is FantasyCalc (real trades, pulled
daily by the sheet's script into 'AUTO - Market Values'; 419 players, stamped 11/17 5:53). Its share went from 30% to 70%; the page
says so in three places. Other market sources with clear permission, if a second one is wanted: Dynasty Dealer's public API (free for
commercial use with a visible "Values by Dynasty Dealer" link; Sleeper ids; daily) and DynastyProcess's open data on GitHub (GPL-3).

## 11/17, 8 PM CT: owner "I want all four" - overlap check, posted-slip alert, pick ownership, the values scoreboard, game scripts recovered

**Values scoreboard (research/value_board.py, value_board.json).** "Blend into ours until we can beat it" needs a check that says when.
Nothing new had to be saved: every Tuesday's Trade calculator is in the site's history, and the page puts both numbers on each player
(`ours`, `mv`). The script opens each week's first build as it was published (Playwright, the old page + its data file), reads both in
redraft 1QB PPR, and compares them with PPR points per game from that week on (nflverse weekly stats). Three builds so far:
| built before | graded on | ours | market | 70% ours | 70% market |
| Week 8 | Weeks 8-10 | .427 | .442 | .438 | .446 |
| Week 9 | Weeks 9-10 | .467 | .495 | .478 | .486 |
| Week 10 | Week 10 | .387 | .446 | .416 | .429 |
(pooled Spearman rank correlation with what followed, players either side had as startable: QB 24, RB 48, WR 60, TE 24.)
- The market ranked the following weeks better in 3 of 3 builds. By position: the market at WR in all three (.47 / .59 / .61 against
  .43 / .49 / .39) and at QB in two; ours at RB in two and at TE in all three. **Our receiver values are where the market beats us.**
- Disagreements of 1,500+ (56 players): by place among their position afterwards, 23 for ours, 21 for the market - a coin flip. The
  first version of this count said 38-18 for ours; it turned a player's finish into a value off the HIGHER of the two numbers, which
  leans toward whichever side is higher on a player. The place count stands.
- Where the two disagreed and the market's own number then moved, it moved toward ours 30 of 46 times in redraft and 20 of 33 in
  dynasty. Suggestive (z about 2.4 against a coin), not proof.
- Working rule for build_trade.MKT_W (0.7 now): ours gets its share back when it out-ranks the market, pooled, in three straight
  weekly builds. Run `python3 research/value_board.py --write` on Tuesdays once the week's stats are in; the Trade calculator's note
  prints the tally from the json.

**Overlap check on posted slips (sweep.shared / share_note, tests/promo_overlap.py 14).** Two open promos (no result, not hidden) that
carry a leg on the same player - or the same game line / the same either-or pair word for word - are one bet posted twice.
build_promo prints `promo check warning - overlap: slots A and B (...) share X` and saves `shares` on each promo; the home page's cards
(home.promo_card) say "Also riding X: <other slip>. If that misses, both slips lose - play one, or size the two as one bet."
/b/promos.json carries `shares` too. An either-or TD leg does not overlap with a plain leg on one of its two players. In chat: the second
slip for a stand-alone game is built for the other script, with no player in common with the first.

**"The Daily Sweep is up" (push/slip-alerts.ts promoUp, sql/push_promo.sql, tests/promo_up.py 16) - BUILT, OFF, two owner steps.**
One push per posted slip to the devices with push_subs.promo = true: LIVE, no result, first kickoff ahead, Posted today or yesterday
(Central); push_sent `__promoup__w<week>-<slot>` / POSTED remembers who was told. /b/promos.json now carries fd, first_ko, result,
posted. The switch on My BetSweep > Slip alerts is behind account.PROMO_ALERTS = False. To turn it on: (1) the owner runs
sql/push_promo.sql (one `alter table ... add column if not exists promo boolean not null default false`, no secret), (2) he redeploys
the slip-alerts function from push/slip-alerts.ts, (3) a session sets PROMO_ALERTS = True and publishes. The test runs the function's
own text under node with the database and push service stubbed (tsc reports the same 21 Deno-only messages as before, no new ones).

**Who holds which rookie picks (fantasy_outlook.ownPicks; tests/trade_outlook.py 43).** league/<id>/traded_picks lists only the picks
that changed hands; every other pick is with its own roster. Next two seasons, rounds 1-3 (what the page prices); a first is early /
mid / late by where its original team is tracking to finish (t.er) for next year and mid for the year after. Dynasty only (the page
prices picks only there). The card lists "Your picks", pays for a target only with a pick the reader holds ("your 2028 1st", "the 2027
2nd you hold from Team 4") and asks a buyer only for a pick he holds; Load puts the priced asset on the calculator. No pick list from
Sleeper = the card says nothing about who holds what.

**Game scripts recovered (research/freeze_scripts.py -> research/scripts_history.json).** The model's read of each game at the last
build before its kickoff, from the site's history: Weeks 8, 9, 10 (14 + 15 + 14 games; the last pre-kickoff build was a median 45 to
112 minutes ahead). Weeks 6-7 had no builder data file in the history. Weekly snap shares never needed saving: in/snap_counts_2026.csv
(nflverse) holds every week.
- **Losing side, by its own definition** (yardage overs on the team the likeliest ending has losing by 10+), floor legs at -180 or
  shorter, Weeks 8-10: 58.8% against 70.3% priced on that side (-11.5 points, 318 legs, 189 player-weeks; -3.8 / -16.3 / -15.6 by
  week); 70.4% against 70.3% on the side it has winning big (311 legs: break-even, each week within a point); 66.5% against 70.3% in
  games with no big-win ending (325). Every price, not just floors: loser side 46.4 / 56.6, winner side 55.7 / 56.9.
  A yardage floor is a fair bet on the projected big winner and a bad one on the projected big loser.
- **Filed from now on** (build_boards.py SC_FROZEN -> data/scripts-w<week>.json): every build before a game's kickoff replaces that
  game's record; after kickoff it stays. flag_stats.scripts() reads the recovered weeks plus these files, and the Losing side
  sentence is now counted on the flag's own definition once 150 legs sit on each side (the closing-spread count stays as the
  fallback and is still printed). tests/flag_stats.py 18.
- MASTER log row 604 (11/17 evening). Rows 603 and 604 are both dated 11/17; 604 is this session's.

## 11/17, 9:25 PM CT: the posted-slip alert is ON (owner: "Ran the sql and slip alerts")

- account.PROMO_ALERTS = True: My BetSweep > Slip alerts shows "When BetSweep posts a slip". The box stays hidden until the device's own
  push_subs.promo is read, so a database without the column shows nothing rather than a dead switch. The session cannot reach the
  database: whether the column and the redeployed function are in is the owner's word plus that behaviour. First real check: the next
  slip posted with a kickoff ahead (Thursday's Daily Sweep) should push to a device with the switch on within one alerts run of the
  publish; the function's summary carries `posted`.
- tests/promo_up.py 17 (the flag line may carry a comment; the built My BetSweep page is checked against the flag).

## 11/17, 9:40-10:30 PM CT: the long pages, shortened (owner 9:23 PM: "Did you finish updating and optimizing every page?")

Same treatment the Fantasy page and the Trade calculator got at 8 PM: tabs, folds and "show all" buttons. No row was removed from any
page; what changed is how much opens at once. Phone lengths (390x844), live copy before -> this build:

| page | before | after | what changed |
|---|---|---|---|
| Players (/player/) | 33.9 | 3.8 | first 30 (props this week first); search and position still look through everyone; "Show all N" |
| First TD | 17.8 | 4.5 | each game folded behind a header naming its three most likely scorers; a chip, a name in the lists or #ftd-<game> opens it; one of the two top lists at a time on a phone; the method folded |
| Line shop | 14.0 | 3.4 | three-line rows with the better price on the button; first 15; an All / DraftKings / Hard Rock switch |
| Usage | 12.8 | 3.3 | first 12 of the list on screen, "Show all N"; Rising / Falling and position re-count |
| Season | 10.4* | 4.4 | on a phone its seven report cards open on their titles (shared script, see below) |
| DFS | 10.3 | 3.9 | Players / Lineup / How it works as tabs on one column (wide screens unchanged); pool opens at 20 rows; with no salaries the best projections lead (it was QBs A to Z) |
| Model's Best | 9.2 | 2.6 | one tab per tier (Plus money / TDs / Near even) and per section (Next up / Radar / Parlays), the count = cards still open to bet; /best/#parlay opens on the parlays |
| News desk | 9.0 | 2.7 | Out / Limited / Back tabs, notes two lines until tapped, the team filter re-counts the tabs and moves to the first group with a note |
| Who benefits | 7.6 | 2.7 | one folded block per injured player; the header says who got the work |
| Teams | 6.9 | 4.9 | Standings / League table tabs |
| Teasers | 6.9 | 3.2 | one teaser size per tab |

- *Measuring.* Pages built from template.html (Boards, Receipts, Season) give every off-screen `.card` a 900px placeholder
  (`content-visibility:auto; contain-intrinsic-size:auto 900px`), so `scrollHeight` at load over-states them. The 9:25 PM table said
  Receipts 27, Boards 15.4, Season 13.3; with every card laid out they are 15.0, 10.9 and 10.4. /tmp-style check: add
  `*{content-visibility:visible!important}` before reading the height. A closed `<details>` also keeps its content's box, so a test's
  "is it on screen" must use `el.checkVisibility()`, not a bounding box (tests/page_fold.py VIS).
- *Tabs.* fantasy_nav.TABS_CSS / TABS_JS are bsTabs alone (no league bar). The script goes inline before the page's own script. The
  host has to be a direct child of something as tall as the page or the row cannot stay pinned (a wrapper the height of the row pins
  nothing). A row wider than the screen scrolls sideways and keeps the chosen tab in view (`keep()`, also after a count changes).
- *Model's Best.* home.py wraps each tier in `<div class="mbgrp" data-tab data-label>` with its own "All kicked off" line; build_site.py
  tags the sections that follow and mounts the tabs (BEST_TABS_JS). B["best"] is used on /best/ only.
- *News.* build_today.py writes the three groups as data (today_parts.json `groups`); build_site.py NEWS_JS.
- *Season.* Built on Tuesdays and kept by a reprice, so its fold is in the shared stylesheet and script (build_site.py: `.card.calib.bsfold`,
  `foldCards()`), which rechrome.py puts on every kept page at each build. A folded card is `content-visibility:visible` so it takes
  its real height. Wide screens are untouched.
- *Local builds.* out/season-receipt.html and out/results-week9.html in this checkout were 11/10 leftovers, so local /season/ was a
  week-old page the publish run never builds. Moved out of out/ (to /tmp/stale_out): a local build now keeps the published Season page
  and receipts the way the workflow does. That kept page links the published copy's own /s/tpl-<hash>.css, which a local ./site
  does not have - it renders unstyled locally and styled once published.
- *Left alone, on purpose.* Boards (10.9 real: one card per game under jump chips), the Parlay Builder (7.7: game cards already folded,
  chips), weekly Receipts (15.0 real: jump chips; its scorecard is also the share image, so tabs there belong in build_results.py with
  next Tuesday's receipt), the Guide (8.3: a reading page with a contents list), legal pages. Not done yet: player pages (6.7),
  game dossiers (6.1), team pages (5.8).
- tests/page_fold.py (86): lengths in both themes, every fold / tab / cap above, deep links, wide screens. tests/week_end.py opens the
  Parlays tab before reading it; tests/inactive_block.py opens Line shop's "Show all" before counting rows.
- Not this change: tests/menu_ask.py fails one check ("Theme near the top of My BetSweep") on the published copy too - it predates the
  hub-box tabs on My BetSweep.
- *The local gate after a shared-script change.* tests/local_gate.py crawls ./site alone. When the shared stylesheet or script
  changes, rechrome.py writes a copy of every kept page (Season, the receipts, old short links: 36 pages on 11/17) into ./site, and
  those link the published copy's /s/tpl-<hash>.css, which ./site does not have: the gate HOLDs on "MISSING FILE" for /season/ and
  the receipts. That is the local crawl, not the build. Check it the way the workflow does - on the build copied into a scratch
  copy of the published site: `mkdir -p /tmp/cc/site && git -C <clone> archive HEAD | tar -x -C /tmp/cc/site`, then
  `python3 -c "import reprice as R; R.copy_into_clone('/tmp/cc/site')"`, then `SITE=/tmp/cc/site python3 tests/local_gate.py`
  (11/17: 540 pages, 0 problems). tests/page_fold.py takes the same SITE.
- Published 10:48 PM CT (gen-overrides c9f847f7, live 8ad63fad, deployment success). Published copy, phone screens: Players 3.8,
  First TD 4.5, Season 4.4, DFS 4.0, Teams 4.9, Usage 3.3, Teasers 3.2, Line shop 3.0, News 2.7, Who benefits 2.7, Model's Best 2.6;
  47 page types, no sideways scroll, no script errors; tests/page_fold.py 86 on the published copy. MASTER log row 605.

## 11/17, 11:30 PM CT: player pages, team pages and game previews under tabs (owner: "Okay keep working")

| page type | before | after | tabs |
|---|---|---|---|
| a player (382 pages) | 6.7 | 2.6 | Props / Last N / Model / Stats - opens on this week's props; with no lines this week it opens on Last N (217 pages on a Tuesday) |
| a team (32) | 5.8 | 3.0 | Stats (at a glance, per-game table, defense against each role) / Games / Leaders |
| a game preview (13) | 6.1 | 2.4 | one column: Game (script, injuries / weather / news, tested spots) / each offense; two columns (901px+) unchanged, no tab row |

- fantasy_nav.panels(host_id, blocks, key, start, weak): the panels are written with the opening one on screen and the rest `.fxoff`, so
  nothing flashes before the script runs; `<noscript>` shows them all; `#<tab id>` in the address opens a tab. These three page types
  pass key=None on purpose: a page reached from everywhere (a name on the boards, the search, a teammate link) always opens the same
  way - a player's props - instead of whatever tab was open on the last player. (Fantasy / Trade / Model's Best / News keep theirs.)
- Player tab ids: props, last, model (What the model sees + BetSweep's record on him), stats (Usage + Game log + Teammates). Team:
  stats, games, leaders. Preview: game, o<team> (e.g. #okc).
- The tab styles ride in /player/player.css (build_players.py writes it; team pages and previews link the same file), so a build that
  skips build_players.py would leave team and preview tabs unstyled - it never does (the step is in reprice.BUILD twice).
- tests/page_fold.py is 104: adds a player with props (every section under a tab, each shown once, + still adds to the slip, the row
  stays pinned, #stats), a player without, a team (box score still loads under Games, #games), a preview (phone tabs, wide unchanged,
  #o<team>).
- Looked at and left: Survivor (4.8 - a tool with a flow, the owner's toggle stays put), Home (5.9 - nine short sections he laid out),
  How (4.8, a reading page).

## 11/18, 12:15 AM CT: receipt scorecards on a phone, and the share pictures that were broken

- *Receipts.* A weekly receipt's scorecard is five groups of tiles and tables - 6 of the page's 15 phone screens. On a phone it shows
  one group at a time (Lines / Posted / Calls / Projections / Games, from the groups the page has) with two tiles to a row:
  Week 10 15.0 -> 10.4 with every card laid out, Week 9 15.3 -> 10.9. Like Season, the receipts are kept by a reprice, so this lives
  in the shared script (`foldScore()`) and stylesheet (SCORE_TABS_CSS) and reaches Weeks 5-10 through rechrome.py. The shared script
  now carries bsTabs itself (`if(!window.bsTabs){...}`), the shared sheet the tab styles. Wide screens: unchanged.
- *The share pictures ("Copy card as image", "Story 9:16").* Found while checking that a folded scorecard still shares whole. On the
  published pages as they were, in the test browser (Chromium 153):
    - the receipt scorecard: "Could not render - Attempting to parse an unsupported color function "color"". html2canvas 1.4.1 cannot
      read the `color(srgb ...)` value a browser reports for `color-mix()`, and `table.sc` has one as its background. Phone and wide.
    - every other card (Season, a receipt's Calls): the picture stopped at 992px. The tool draws an off-screen copy of the page; a
      `.card` is `content-visibility:auto` with a 900px placeholder and is never "on screen" in that copy. template.html has
      `.card.shooting{content-visibility:visible}` for this, but nothing adds `shooting` any more.
  Fix, in the shared script and sheet so it reaches the kept pages: a click on a picture button puts `.bsshoot` on its card before
  the page's own handler runs (capture phase); `.card.bsshoot` is laid out in full, a folded scorecard shows every group and hides
  its tab row, `table.sc` takes plain `var(--chalk)`. The class comes off when the picture lands (a `.shotwrap` is added) or after
  12 seconds. Pictures now: scorecard 760x8072 on a phone and 2466x5510 wide (the whole card), Calls 760x4086, Season 760x3928.
  The Story picture's right edge was cut off as well: its 540px frame is added to <body>, whose children are zoomed 1.1x (1.06x wide),
  so the card inside was 594px. `body > .storyframe{zoom:1 !important}` (shared sheet). Season's Story before / after: cut at
  "FROZE" with the chart's last week missing -> the whole width.
- Why nobody saw it: the buttons say "Could not render" / hand back a picture that looks plausible at a glance. Worth a real-phone
  check by the owner (Safari reports color-mix() the same way, so it very likely failed there too - not verified from here).
- tests/page_fold.py is 126: receipt tabs on Weeks 5-10, the four pictures against their cards' proportions, the Story frame's width. Its server falls back to
  the published copy for a /s/ file a local ./site lacks (CLONE env), the way the publish step's merge does.

## 11/18, 1:00-1:40 AM CT: "how much does this week matter" for every league, and two calibration moves (owner 12:23 AM: "strengthening our probabilities when choosing legs ... like how we're making our sleeper teams better")

**Fantasy: the week's swing.**
- The outlook's simulation already plays the rest of every league's season (fantasy_outlook.py `sim()`, 3,000 seeded runs; `quick()`
  1,500). It now also remembers, per run, who won the NEXT week to be played, so each team gets
  `t.wk = {w, pw, win, lose, opp}`: the week, how often he wins it, and his playoff odds in the runs he won it and in the runs he lost
  it. `swing(t)` is the gap in points. Only set with 200+ runs holding a game that week and 20+ on each side (a 99% favourite has no
  honest "if you lose" number). `opp` is the real opponent when Sleeper's matchups for that week are in.
- Trade page: one line under the playoff odds (`p.olwk`, `weekLine()`): "Week 11 vs Team 12 · you win it about 56% of the time · win and
  you are 51% to make the playoffs, lose and you are 19% · 33-point week · A big one." 25+ points reads "A big one." (red chip),
  10+ "It matters.", under that "A small one." / "You are close to in either way." / "It barely moves your odds."
- League switcher (fantasy_nav.py): every league row shows its swing under the record ("37-pt week", red at 25+), and with three or more
  leagues a two-button row sorts them "Sleeper order" / "Biggest week first" (kept for the visit, `bs_lg_sort`). The bar's small line
  adds "· N-pt week" at 10+. For someone with many leagues this is the answer to "which lineup do I set first".
- Checks: tests/trade_outlook.py 49 (the line sits under the odds, names the real opponent, `lose <= odds <= win`, and
  `pw*win + (1-pw)*lose` returns the playoff odds within a point); tests/fantasy_nav.py 92 (every row shows a swing, a bubble team swings
  more than an 8-2 or 1-9 one, the sort is descending and keeps all 14 leagues, "Sleeper order" puts them back).
- Limit: tested against mocked Sleeper leagues only, like the rest of the Fantasy pages - the owner's real leagues are the real test.

**Calibration (calib.py), from research/floor_depth.py on the 8,094 graded frozen legs, Weeks 6-10.**
- New study, re-run every Tuesday with blend_weight.py and recal.py: `python3 research/floor_depth.py <legsnaps.json>`. Section 1 is the
  live rule against FanDuel alone week by week (it prints "lost N straight" - the two-straight-weeks rule in one glance); 2 is shown %
  minus hit rate by how deep the line sits under the projection; 3 is the floor cut, leave-one-week-out; 4 is the watch list.
- **Anytime TD weight 0.5 -> 0.3.** FanDuel alone beat the 0.5 blend in Week 9 and Week 10 (log loss by 0.012 and 0.0145; best
  single-week weight 0 both times, after 1.0 / 0.7 / 0.5 in Weeks 6-8). Pooled best 0.1, leave-one-week-out picks 0-0.3. A step, not
  the whole way. Where the model had a scorer 8+ points over the price he scored 26.5% against a 26.5% price (34 legs). Effect this week:
  88 touchdown legs moved; a long shot's shown edge shrinks by 40% (Giddens +3300: +8.5 -> +5.1). Tier membership did not change (the
  tiers gate on the raw lead and the 11/17 role rule), the shown edges and every parlay's fair odds did.
- **Receiving-yards floor cut** (`FLOOR_CUT`, `FLOOR_BAND`, `floor_cut()`, `shown(..., line=, proj=)`): where the line is 55-85% of the
  player's projection the shown % ran 4.5 points above the hit rate (1,040 legs; high in all five weeks at 55-70%). Half of the bias
  measured on the other four weeks, taken off the held-out week: better in 5 of 5 (log loss 0.6841 -> 0.6814, 1,328 legs). So 2.25
  points come off inside the band, tapering to nothing over 50-55% and 85-90%; the under on the same line goes up by the same amount.
  Deeper floors (under 55%) and lines at or over the projection were already fine and are untouched.
  Every caller passes the line and the projection so all pages agree: builder (both blends, the unders, the track-record bands),
  boards, home's top plays, the other-book swap (hrswap.py), the face-off ceilings. Without them `shown()` is the plain blend, as before.
  Effect this week: 27 receiving-yards legs down up to 2.25, 6 unders up; two games' best parlays changed (BUF-MIA swapped Shakir 25+
  yards for Shakir 3+ catches; CIN-WAS kept its legs at a lower fair number). build_builder's defense-vs-role step still tilts the
  calibrated number afterwards (up to 1.6 points), as before.
- How BetSweep picks says both in plain words (how_stats.weights_text(): "about a third on touchdowns", and one sentence on the cut,
  written from calib.py's constants).
- tests/calib_floor.py (16): the cut inside / outside the band, no jump along it, the under mirrors, no other market touched, bad input
  falls back, and on the built board every receiving-yards and touchdown leg shows the calibrated number and no player's ladder is
  turned upside down. Added to the pre-publish set.

**Tested and NOT adopted (each is printed by floor_depth.py so Tuesday's run settles it).**
- The same cut on Receptions. The over-statement is bigger there (55-85% of projection: shown 69.5%, price 69.3%, hit 60.6% on 277 legs
  from 269 player-weeks) but the half-cut was better in 4 of 5 held-out weeks, not all (Week 6 lost 0.0022). Precedent: passing yards
  was held back on 11/6 for missing one week. Until it passes: in chat-built slips treat a receptions line sitting a little under the
  projection as over-priced, whatever the shown edge says.
- A heavier model weight on deep receiving lines (line at or under 45-60% of the projection). Fitted off-week it wins 2-3 of 5; Week 7
  carries the pooled gain.
- "Deep line, model well over the price" as a tier: receiving yards, line at or under 55% of the projection, raw model 10+ points over
  FanDuel, one rung per player-week: 32 of 50 against a 52.9% average price (+0.24 units a leg, z 1.57; weeks 5/12, 8/11, 5/7, 7/10,
  7/10). The cell was picked after looking at a grid of them, mostly fringe receivers at 5-20 yard lines (median price -113), which is
  exactly the thin-role floor leg the 11/15 slip rules keep out. Tracked, not a lead: floor_depth.py prints a "SINCE IT WAS PICKED"
  line from Week 11 on, and that line - not the 32 of 50 - decides whether it ever becomes a tier.
- Rushing and passing floors: the cut made them worse (0 of 5, 1 of 5). Rushing already has its RECAL row.
- Still untestable: DraftKings / Hard Rock consensus as "the market" (only 23 graded tier picks carry the other books' prices).

## 11/18, 7:35-9:00 AM CT: short prices (calibration + the short-priced tier) and an all-leagues lineup check (owner 7:34 AM: "Keep working")

**What started it.** A reliability table of the live shown % on the 8,094 graded frozen legs (Weeks 6-10): calibrated within a point from
0 to 70% (overall +0.6), but legs shown at 70-80% hit 65.5% (505 legs from 433 player-weeks, t 3.5, high in all five weeks). It is the
price: in the three blend markets the hit rate climbs with FanDuel's price up to about 70% and then stops (priced 68-72%: 66.3%, 72-76%:
67.7%, 76-80%: 63.4%); across every market a leg at -317 or shorter lost 14.6% a leg, negative in all five weeks. honest.py had found the
same wall on 11/15 for the builder's "honest chance" (capped at 68%); the shown % and the tier had not followed.

**1. calib.py: a price above 70% is read at half strength** (`PRICE_KNOT`, `PRICE_SLOPE`, `squeezed()`; inside `shown()`, over side of
receiving yards / receptions / passing yards). Fitted off-week the best slope above 70% was 0 in every fold; that full squeeze was better
in 4 of 5 held-out weeks and half of it in 5 of 5 (+0.0002 / +0.0062 / +0.0034 / +0.0015 / +0.0028). Knots of 68% and 72% tied their
worst week and won the other four. Effect: -300 reads as 72.5%, -400 as 75%; a leg the model merely agrees with at -300 now shows two to
three points UNDER its price. The edge is still shown against the real price. Still true after it: legs priced 76%+ show 70.9% and hit
63.4% - the squeeze is a step, like the touchdown weight. The receiving floor cut was re-tested on top of it: still 5 of 5.
Not adopted: no model credit above a short price (3 of 5 alone), squeezing the shown number itself above 68% (half size 4 of 5), a flat
cut for legs shown 70%+ (4 of 5; 5 of 5 only at 72%).

**2. build_builder.py: the short-priced tier takes nothing at -200 or shorter, and nothing with one of our red flags.**
- Price. The tier's rule on graded legs (shown 65%+, raw model at or over the price, best rung per player and market): 255 picks, 65.1%,
  -13.4 units. Its picks at -200 or shorter: 112 of 185 (60.5% against a 71.6% price), -28.1 units, losing in all five weeks. Its picks
  priced longer than -200: 54 of 71 (76.1% against 63.7%), +13.7 units, no losing week. The tighter the cap the better (-285: -0.04 a leg,
  -257: +0.03, -233: +0.06, -200: +0.19). -200 is the line the site already draws for a floor leg (honest.FLOOR_ODDS; the best-parlay rule
  of 11/15), and Week 10, graded after that rule, agreed (10 of 16 against 27 of 44). `_SAFE_FLOOR = -200`.
- Red flags. Seven of the twelve tier picks on Wednesday's board carried one (losing side, near-zero risk, backup QB, blowout script,
  tough matchup, cleared 2 of 10) - legs the owner's low-risk rule (11/7) keeps out of every slip. flag_stats.py has the two graded ones
  under their prices in every week counted (near-zero 61% against 70%, 247 legs; yardage floors on the losing side 60% against 70%).
  Judged rung by rung, so a player can still come in at another line. The backtest above cannot apply this half (past flags are not
  archived), so the live tier is narrower than the 71 picks it describes.
- Role. The near-zero rule of 11/15 (four games on record; under half the line in fewer than a third of them) now applies to every tier
  pick (`_safe_role_ok`). The flag itself only looks at legs priced -180 or shorter, and with the cap most of the tier sits at -130 to -179.
- Wednesday's board (TNF plus the first Sunday lines): the tier went from 12 picks to 1. Expect a handful on a full board, not a dozen.
- The model's lead at a short price is not an edge: priced 70%+, legs with the raw model at or over the price hit 60.5% (129) against
  66.3% for the rest (650), in every market with enough legs. This is the 11/15 slip rule ("a big gap on a short-priced floor leg is a
  warning"), now with Week 10 in.
- Words: the tier's tooltip, the Guide and the Season page say "priced longer than -200"; How BetSweep picks gets one sentence on the
  half-strength reading, written from calib.py's constants.

**3. research/floor_depth.py section 5** prints all of it each Tuesday: 5a hit rate by price, 5b the squeeze by held-out week at three
knots, 5c the tier by price cap week by week, with a "SINCE THE CAP" line from Week 11 on (if the left-out legs start beating their price,
lift the cap). tests/calib_floor.py (25): the squeeze (nothing at or under the knot, half above it, overs of the three markets only, never
lowers the number as the price shortens, no jump), every receptions / passing leg on the built board shows the calibrated number, no tier
pick at -200 or shorter, none with a red flag, each with four games on record and few near-zero games.

**4. Fantasy: every league at once** (owner 11/17: "I have a ton of sleeper teams"). Under the league bar, one line: "5 of 13 lineups
need you" and the first league to fix; a tap opens the list in place, a tap on a league opens it on its Lineup tab.
- A league needs you when a starter cannot play (out, IR, bye), a lineup spot is empty, or the model's best lineup from the same roster
  is worth a point or more over the one set in Sleeper (`GAIN_MIN`). Best-ball leagues set themselves and are never listed.
- `lineupCheck(l, pm, rosters)` in build_team.py scores a starter with `mkEntry()` - the Lineup tab's own `entry()`, lifted out of
  `render()` - so the list and the tab cannot disagree. It needs only the rosters call the league bar already makes: Sleeper's `starters`
  is the lineup as set. The other leagues are read after the first one is on screen, three at a time, kept half an hour.
- fantasy_nav.py: chips are now kept per page (`opt.ns`; the Trade page's playoff odds and the Fantasy page's lineup verdict are
  different answers about the same league), `bsLg.scan()` reads every league without opening the sheet, `opt.onUpdate` tells the page,
  `bsLg.state()` hands it the results, and the sheet's second order is worded by the page (`opt.sortLabel`: "Needs you first" here,
  "Biggest week first" on Trade; chip.ord, else chip.sw). The league bar's chip on Fantasy is the lineup verdict ("Fix 2", "+3.4", "Set").
- The fold "Who you start the most" counts each player across the lineups (two or more), with his BYE / OUT / Q tag.
- One download of Sleeper's player list, not two (`PMAPP`): the all-leagues read asks for it while the first league is still loading.
- One line until asked on purpose: opened by default, a 13-league account pushed the league itself a full screen down (the page test
  caught it: tabs at 911px).
- tests/fantasy_nav.py (125): one rosters call per league and one player list; every league starting an injured player names him; the
  best-ball league is off the list; a tap lands on that league's Lineup tab and the tab shows the same points and the same sidelined
  starters; the sheet carries the same verdicts and sorts "Needs you first"; a reload inside the half hour asks for one league only; a
  lineup that already is the model's reads Set (the page's own best lineup is played back as Sleeper's); a one-league account gets no card.
- Limits: mocked Sleeper leagues only. Not yet done: sending every league's roster to the account for Sunday inactive alerts (today only
  leagues the reader has opened are stored), and the same card on the Trade page.

## 11/18, 9:10-10:00 AM CT: the house slip changes shape on the owner's word (a trial), and free agents across leagues

**The slip rule (owner 9:09 AM, asked whether to build from legs the model likes at -130 to -199, three for about +300: "Sure we can try
it and see how it goes").** PROMO_DESK.md rule 3 and the Daily Sweep recipe now say so; sweep.py's header, the home page's teaser line
and two sentences on How BetSweep picks follow (the How page states the record and that it is a trial graded in public).
- What "the model likes it" means, from research/floor_depth.py's legs at -130 to -199 (one rung per player and market, Weeks 6-10):
  a Model's Best short-priced pick (shown 65%+, raw model at or over the price) 52 of 69, 75.4% against 64.0%; raw model 8+ points over
  the price 42 of 60, 70.0% against 61.0%, ahead in all five weeks; either one 66 of 92, ahead in all five weeks, median price -172
  (three pay about +295). The model merely at or over the price with the shown number under 65%: 105 of 185, 56.8% against 59.9% - not
  enough, and the desk rule says so. Every leg in that price range: 57.2% against 61.3%.
- In-sample, three different players drawn from one week's pool all hit 38% of the time (a +300 slip breaks even at 25%). That is the
  optimistic reading: the pool was defined on these same weeks, and the red-flag / role rules cannot be applied to the past.
- It is a TRIAL. Every slip built this way carries "trial 11/18: 3 legs, -130 to -199" in its Notes ('ASSIST - Slip Log' and the promo
  row); Tuesday's grading reports the tally to the owner. The old shape (4 legs at -300 to -200, "Keep it at 4", 11/10) is not to be
  brought back, nor plus-money legs brought in, without him.
- Wednesday's board holds 5 legs in the pool and none of them passes the low-risk rule yet (Sunday's lines are still posting); the one
  Thursday game has none. The recipe's fallback covers it: that game's Sweep says leg or a same-game either-or TD pair in the third
  spot, or two legs, or no Sweep that day - never a -200-or-shorter floor.

**Fantasy: free agents who would start for you** (the second fold in the all-leagues card).
- `lineupCheck()` now also returns `fa`: up to three unowned players in that league whose points this week beat the weakest starter the
  model would play at their position by `PICK_MIN` (2.0) or more - the Waivers tab's own comparison, a spot with nobody in it counted
  as zero. Same rosters call, no extra request. Not computed for best-ball leagues.
- The card groups them by player: "free in 4 leagues", each league a button with the margin ("+4.1"); most widely available first, five
  players at most, three league buttons each ("and N more"). A tap opens that league on its Waivers tab. With every lineup set, the
  folded line says "N free agents who would start for you".
- tests/fantasy_nav.py (129): the fold only names players nobody in that league holds, margins of two points or more, most leagues
  first, and the league's own waiver list shows the same player at the same margin.
- Limits: Sleeper does not say who is on waivers versus a free agent, the comparison is this week's points (a streaming view, not
  dynasty value), and it is tested on mocked leagues only.
- Not built yet: Sunday inactive and Saturday lineup pushes for every league. Saving every league's roster is a one-line client change,
  but slip-alerts.ts sends one push per league under one tag, so a 14-league account would get 14 buzzes for one message. The function
  needs a per-user summary first, and the owner has to redeploy it.

## 11/18, 10:35 AM CT: roster pushes for every league - the function is ready, the switch is OFF until the owner redeploys

**Why.** The Fantasy page saved only the league on screen to `fantasy_rosters`, so Sunday's inactive push and Saturday's lineup check
covered one league of a 14-league account. Saving them all is easy; the function was the problem: `inactives()` and `startsit()` sent
one push per league under one tag, each replacing the last on the phone (or, where a phone ignores tags, fourteen buzzes).

**push/slip-alerts.ts (the owner deploys it; reference copy here, his copy in owner_send/).**
- `inactives()`: one push per player per person. In one lineup: the old message, byte for byte. In several: "Joe Mixon is INACTIVE in 3
  of your lineups" and "Best bench play by the model: <league>: <player> (pts); ...", three leagues at most, then "N more on the Fantasy
  page". Each league is still marked under the old key (`__ina__<league>|<player>`), so a deploy mid-Sunday repeats nothing.
- `startsit()`: one push per person. One league with a call: the old message. Several: "Lineup check: 4 of your lineups" with the first
  call from each of three leagues. A league with no call is not marked, as before.
- tests/fantasy_push.py (17) cuts both functions out of the file and runs them under node with the database, the push service, the
  feed and the projections stubbed - what is checked is what gets deployed. The one-league expectations were also run against the
  function as deployed on 11/17 and pass there, so nothing changes for a one-league reader. tsc reports the same 53 baseline messages
  (Deno globals) before and after. In the pre-publish set.

**build_team.py: `ALL_LEAGUE_ALERTS = False`** (page data `all_alerts`). When True, the all-leagues read saves every league with a
lineup through the same `syncRoster()` the Lineup tab uses (lifted out of `render()`; one row per league, upsert on user and league);
best-ball leagues and leagues with no lineup are skipped. tests/fantasy_nav.py checks both settings with a stand-in account: off, one
row; on, thirteen.

**To switch it on (in this order):**
1. The owner pastes push/slip-alerts.ts over the slip-alerts Edge Function and deploys (Verify JWT stays off), and says so.
2. Set `ALL_LEAGUE_ALERTS = True`, run the pre-publish set, publish.
3. Privacy Policy, "Optional accounts": "your fantasy roster so alerts can cover your players" becomes "your fantasy rosters in that
   Sleeper account's leagues so alerts can cover your players" - ask the owner first; it is his document.
4. First real check: Saturday 7:05 PM CT (one "Lineup check" push naming how many lineups), then Sunday's inactives.

## 11/18, 12:35 PM CT: roster pushes for every league are ON (owner 12:34 PM: "Updated slip alerts. Change private policy.")

- The owner says the slip-alerts function of 11/18 is deployed. That is his word: nothing here can read the deployed function. The first
  real check is **Saturday 11/21, 7:05 PM CT** - ONE push titled "Lineup check: N of your lineups" (or the old single-league wording if
  only one lineup has a call) - and then Sunday's inactives ("X is INACTIVE in N of your lineups"). If several pushes arrive for one
  message, the old function is still live: set `ALL_LEAGUE_ALERTS = False`, publish, and send him the file again.
- build_team.py `ALL_LEAGUE_ALERTS = True`: the all-leagues read now saves every league with a lineup to `fantasy_rosters` for a signed-in
  reader (best-ball leagues and leagues with no lineup are skipped). The card's footnote tells a signed-in reader so: "Signed in: these
  lineups are saved to your account so inactive and lineup alerts cover every league."
- Privacy Policy (build_legal.py), "Optional accounts": "your fantasy roster" is now "your fantasy rosters in that Sleeper account's
  leagues", in the same build - the page promises to change before the site does. "Privacy Policy last updated" reads November 18, 2026;
  the line now shows the LATER of the policy date and the page-count date (it had been showing November 10 since the page counts went on,
  one day behind the 11/11 edit).
- What a saved roster is: the lineup as Sleeper had it the last time the reader had the Fantasy page open (the read is kept half an
  hour). A lineup changed in Sleeper afterwards is not seen until the next visit. To fix that the function would have to read Sleeper
  itself before it sends (league id and Sleeper name are already in the row) - a function change, so another deploy by the owner.
- tests/fantasy_nav.py (133): the built switch matches build_team.py; on, thirteen rows for fourteen leagues (not the best-ball one) and
  the footnote; off, one row and no footnote; a reader who is not signed in never sees the footnote.

## 11/18, 1:35 PM CT: roster pushes read the lineup from Sleeper first (owner 1:30 PM: "Sure that sounds great")

- push/slip-alerts.ts `freshRosters()`: before `inactives()` or `startsit()` builds a push, each saved Sleeper league of a reader a push
  can reach is re-read with one public rosters call (league id only, 4 s limit, six at a time). The roster sharing the most players
  with the saved one is his (at least half of them); starters and bench are re-split by Sleeper id. Players added since the save have
  no name here and are left out. A failure, a hand-built team, a row saved before 11/18 (no ids) or a roster that no longer looks like
  his leaves the saved lineup as it was. Nothing is written back. The reply carries `fresh` (how many were re-read).
- build_team.py: every saved starter / bench entry now carries `id` (the Sleeper player id). Rows refresh the next time the reader
  opens the Fantasy page; until then his rows have no ids and behave as before.
- Privacy Policy, "Sleeper usernames": one sentence added - signed in with alerts on, the alert service asks Sleeper for the current
  lineups in those leagues before a fantasy alert; the request carries the league's ID and nothing about the reader. Published before
  the owner deploys, as the page promises. TELL THE OWNER it was added (done in the 11/18 report).
- tests/fantasy_push.py (21): asked once per Sleeper league of a reachable reader; a starter since benched no longer counts; one since
  moved into the lineup does, with today's bench; Sleeper down or a stranger's roster keeps the saved lineup. tsc baseline unchanged.
- OWNER: paste the file again and deploy. Until he does, the deployed function simply ignores the ids.
- Same publish: build_builder.py marks the house-slip pool (`sp: 1`, chip "Sweep pool", also shown by "Model's Best only"): -130 to
  -199, a short-priced tier pick or the raw model 8+ over (passing only as a tier pick), no red flag, real role, one rung per player
  and market. PROMO_DESK.md rule 3 points the desk at it. Two legs on Wednesday's board. tests/calib_floor.py (26).

## 11/18, 2:20-3:15 PM CT: the pages left alone are tightened, and the Trade page gets its all-leagues line (owner 2:19 PM)

- Owner: "Slip alerts is good to go" - the function with `freshRosters()` is deployed, on his word. First real check stays Saturday 7:05 PM.
- "Tighten all of those you listed", phones only (760px and under), nothing removed, wide screens untouched. Lengths in phone screens,
  measured laid out in full: Boards 11.3 -> 4.9, builder 7.7 -> 5.4, Home 7.5 -> 5.0, Guide 8.3 -> 3.5, How 5.3 -> 2.4, Privacy
  6.9 -> 1.9, Terms 5.4 -> 2.3, Responsible gambling 3.6 -> 2.5, Survivor 4.8 -> 3.9.
  - Shared script (build_site.py APP_JS, so it reaches template pages too): `foldBoards()` - a game card keeps its header and
    confidence line, "Show the game" opens the rest, a #GAME link arrives open, a share picture is drawn opened; `foldDoc()` - Guide,
    How and the legal pages fold under their h2 titles (first section open, except on legal pages where the opening summary stays
    above the titles), "Open all sections", a #section link arrives open; `homeTabs()` - Model's Best / Best parlay / News / Record
    under one tab row on the home page (bsTabs, key bs_tab_home).
  - build_builder.py: on a phone only the next game and an opened game show the price grid; the others show a "Game lines" row
    (`openL`, class `glz`).
  - build_survivor.py: tables over ten rows show eight until "Show all N rows" (`capTables`, kept across re-draws); the long
    footnote sits under "How the win chances are made".
  - tests/page_tight.py (49), in the pre-publish set.
- Trade page, every league on one line (`allTrade()` in build_trade.py): "Push in 5 · hold in 4 · sell in 5" and the biggest week;
  opened, every league with its verdict, odds and swing, biggest week first; a tap opens that league. The read starts once the first
  league is on screen (the same per-league playoff-odds read the league list makes). The card's styles moved to fantasy_nav.py so both
  pages share them. tests/fantasy_nav.py (137).

## 11/18, 4:00-4:45 PM CT: one player in every league - "Find a player" on the Trade page (owner 4:00 PM)

- Owner: "Can we make it so I can look for a player and see who I should attach in a trade for each league? For example I had someone
  reach out that they wanted to trade me Jaxon Smith Ngigba in League of Ordinary Gentleman. I want to be able to see which players I
  could send him easily."
- A fourth tab on /trade/, "Find a player" (`{id:'find'}`; `/trade/#find` opens it, `/trade/#find=Name` opens it on that player; the
  player is kept for the visit in sessionStorage `bs_trade_find`). Type a name (initials work: "jsn") and every league on the account
  is read:
  - `offersFor(l, c, pm, p)` values him in THAT league's format (`inFormat()` sets the toggles, recomputes, reads plain numbers and puts
    the on-screen format back - nothing inside waits), finds the roster holding him, and packages the reader's own valued players
    (plus, in a dynasty league where Sleeper said who holds what, the rookie picks he holds - `bsOutlook.ownPicks`, a first tiered by
    today's standings) into offers: one for one at 90-112% of his value, two for one at 98-125% (centre 110%), three for one at
    106-136% (centre 120%) - `FAIR`. The side getting the best player pays for the roster spot; FantasyCalc's own calculator adds a
    value adjustment for the same reason. In a two- or three-piece offer no piece is worth as much as the player (`CAP`, 97%), and the
    third piece is under 35% of him.
  - Each offer carries both starting lineups before and after (`bsOutlook.lineup`, the model's points a week). Order: the reader's
    lineup change, plus the other lineup's change (weight 0.8 in redraft, 0.3 in dynasty, capped -10..+4), minus distance from the
    centre of its band, minus a little per extra piece, plus a little for a position that roster is thin at. Four at most; no main
    piece in more than two; no two offers sharing two pieces.
  - Leagues where another roster has him are rows (the league on screen opens by itself; a tap opens another); "On your roster in:",
    "Free agent in:" are one line each. "Open in the calculator" switches the page to that league and loads both sides.
  - Sleeper calls: rosters come from the all-leagues read when it has run (`leagueChip` seeds `FP.cache`, ten minutes); names and
    traded picks are asked only for a league where another roster has him.
- The calculator's headline now says who GIVES more ("Side A gives 9% more", then "Side B comes out ahead"). It read "Side A wins by
  9%" when Side A's pile was the bigger one - under the "Side A gives" headings that is the side coming out behind. Told the owner.
- Four tabs on a phone: `#tcTabs .tab` is tighter at 480px and under so the row does not slide (fits 360-390px).
- tests/trade_find.py (95, in the pre-publish set): four mocked leagues (redraft, dynasty superflex TE-premium with traded picks, one
  where the reader has him, one where nobody does), both themes; every value against the calculator's own numbers in that league's
  format, lineup numbers against a lineup worked out in the test, picks held vs traded away, Sleeper calls counted, the on-screen
  format restored, the calculator hand-off, no account, the link, a reload. tests/fantasy_nav.py: four tabs.
- Limits: mocked Sleeper leagues only (the sandbox cannot reach Sleeper). Not built: the reverse ("what could I get for a player I
  have"), offers where the other manager adds a piece back, IDP / kickers / defenses (not valued on the page).
- Asked the same hour: "Did we blend keep cut trade into our trade calculator?" - no: KeepTradeCut's terms forbid it; the blend is
  FantasyCalc at 70% (MKT_W), 353 of 511 players carrying a market value in the 3:05 PM build. Offered to draft a permission request.
- Same publish, found by the pre-publish set: "Lines to check" (stale_lines.py, on the home page and the News desk) had grown to 1.6
  phone screens on Wednesday's injury reports (14-22 teammate lines) and both pages failed their length checks. More than six lines:
  the first two players and two lines each show, and one button shows the rest ("Show all 14 lines (3 players out)" / "Show fewer").
  Home 6.9 -> 6.0 screens, News 5.1 -> 4.2. tests/page_tight.py checks it when the block is long (55 checks on such a day); its home
  length limit is 6.5 now - the block comes and goes with the news.
- The block's own line read "Ruled out since our last FanDuel price pull (Wed 6:34 AM CT)" at 4:40 PM. That is the normal cadence,
  not a fault: FanDuel player props are pulled into the sheet once a day (about 6:30 AM CT; game lines every six hours - see the
  11/10 note "What the hourly run can and cannot freshen"). Midweek practice reports land after it, which is what this block is
  for. Suggested to the owner 11/18: a second props pull mid-afternoon Wednesday to Saturday (his Apps Script trigger, his credits).

## 11/18, 4:45-5:15 PM CT: Boards and the builder on a phone, second pass (owner 3:52 PM)

- Owner, 45 minutes after the 3:08 PM tightening went out: "I don't really like how you have packaged and condensed the parlay builder
  and the matchup boards. I think we can make it make a little more sense."
- What was wrong with the first pass, looking at it on a phone:
  - Boards: a card was its header, the confidence line and one row, "Show the game". That row hid the kickoff, the best parlay and
    the card's own two buttons (Game Script / Projections) behind a third button with a vague name; opened, "Hide the game" sat in
    the middle of the card. The same script had also folded the weekly Receipts' game cards (it matched any card with a kickoff
    line) - not asked for, not noticed until now.
  - Builder: two different openers on one card (a pill inside the header for the player legs, a "Game lines" row under it), and the
    first game behaved differently from the rest (its price grid was open).
- Now (phones, 760px and under; wide screens untouched):
  - Boards (`tidyBoards()` in build_site.py APP_JS, class `bstidy`, board cards only = cards with a `.bestslip`): the scorecard is
    whole again - teams and projected score, the kickoff line, Game Script / Projections, the confidence line, the best parlay with
    its legs. Only fine print folds: the stadium, calm-weather detail and a spread / total that repeats the header leave the kickoff
    line (`.bsx`; back when the board is opened); the best parlay's title row is always title / price / "+ Add" (the title wraps
    inside its own box); the parlay's numbers are one line ending in "Show the work", which opens the full numbers and the leg-by-leg
    reasoning ("Show the work" was a bold label over text that was always showing). A share picture (`.bsshoot`, `.storyframe`) is
    drawn with everything in it, as before. `contain-intrinsic-size:auto 520px` on a tidy card (the template's 900px guess made the
    page look fourteen screens long before the cards rendered).
  - Builder (build_builder.py `one()`): every game card carries the same two buttons under its header, `.gsw` > `.gswb` - "Game
    lines" (`openL`) and "Player legs" (`openG`, same as tapping the header) - in the look of the boards' Game Script / Projections
    pair. Each opens its own part of the card, lines above legs. No first-game exception. A game with no player props posted has
    the one button. The header's pill is hidden on phones.
- Lengths, 13 games, phone screens measured laid out in full: Boards 11.3 (before today) -> 4.9 (first pass) -> 9.5; a card 710px ->
  524px. Builder 7.7 -> 5.4 -> 5.4. The boards gave back most of the first pass's saving on purpose: the stub was short because
  it hid the page. Next lever if the owner wants it shorter: each best parlay's legs on one line until tapped (about 6.5 screens).
- tests/page_tight.py (68): both pages re-written for the second pass; receipts cards are not folded or trimmed.

## 11/18, 5:20-5:45 PM CT: the Promo Studio goes onto the site (owner 4:09 PM: "Can you do the promo studio")

- What it is: the owner's tool at /studio/ for promo graphics - pick one of the week's promos (or type legs by hand) and it puts the
  exact legs and FanDuel prices on a 1080 canvas, either as a slip card dropped onto art he made in ChatGPT ("Slip on my art", drag
  to place) or as a full BetSweep poster (square, 4:5, story); it also writes the ChatGPT prompt. Built 11/3 on the site repo's
  `promo-studio` branch and never published. It lives in the generators now: assets/studio (one page, seven fonts with their
  licences); build_site.py copies it to site/studio. It is `noindex`, out of the sitemap, and not in the menu or on "Every page".
- It reads promos from the home page in the browser (`fetch('/')`, `parsePromos`: `article.promo`, `ul.pl li[data-who][data-mk]`,
  `.o`, `.mp`, `.pf .big`, `.cap`, `.slink code`). home.promo_card still writes exactly that. New: each leg carries `data-at` (the
  game as the schedule has it, "IND @ HOU") - the studio had been drawing a game id ("HOU-IND", alphabetical) as away-at-home.
- Changed before publishing, and why: the slip was drawn as a look-alike of a sportsbook's betslip (white card, blue header, yellow
  "SGP" chip, the book's market names, "TOTAL WAGER / TOTAL PAYOUT"), and the "ChatGPT draws it all" prompt asked for the same. A
  graphic like that reads as a screenshot of a bet placed at that book. It is BetSweep's own card now - cream, navy header with the
  wordmark, red marks; plain leg words; "EXAMPLE STAKE / WOULD PAY"; a last line "BETSWEEP PICK · FANDUEL PRICES WHEN POSTED ·
  PRICES MOVE" - and the prompt asks for that card and says it is not a sportsbook's betslip. Told the owner. (His standing ask from
  October was one BetSweep slip look everywhere; this follows it.)
- tests/studio.py (26, in the pre-publish set): a home page whose promo cards are made by home.promo_card itself (so markup drift
  fails here); every string the canvas paints is recorded and checked (legs, prices, boost arithmetic, game orientation, the example
  and source lines, no sportsbook wording); pixel colours of the card; three poster sizes; the PNG download; the two prompts; a
  multi-game promo; `?p=w11-5`; today's real home page (no promos up: says so, legs by hand still draw); a phone.
- Week 11 has no promos posted yet (Wednesday), so the live page will say "No promoted bets found" until Thursday's are up.

## 11/19, 1:05-1:30 AM CT: a Wednesday rule-out the model did not have until the owner asked (owner 1:06 AM: "Woody marks is out. We need to adjust.")

- What the owner saw: David Montgomery back, Woody Marks ruled out, FanDuel already pricing Montgomery as the lead back - and the
  site still projecting Marks at 44.5 rushing yards with Montgomery behind him at 30.
- Why: the hourly reprice only FLAGS injury news (the news desk, "Lines to check", the OUT chips) and PROPOSES availability rows
  (`out/news_rows.json`, `out/depth_rows.json`). Nothing in the hourly job writes 'AUTO - Weekly Availability'; only a model run
  (Tue/Thu/Sat/Sun) or a session does. The rule-out came in the ESPN team report Wed 11/18 2:51 PM - after Tuesday's run, before
  Thursday's - and the session read that line at about 4:40 PM Wednesday and went on with page work. That second part is the
  session's miss. RULE FROM NOW ON: when a session sees a "ruled out / placed on IR" line for a game inside 48 hours, it writes the
  row (Step 2a rules), re-mirrors and republishes before anything else.
- Sheet writes (Step 2a wording rules; every row read back; `avail_check.py`: 79 rows reach the model, 0 ignored): rows 52 and 66
  upgraded QUESTIONABLE -> OUT (Will Mallory IND TE, Marvin Harrison Jr. HOU WR); new OUT rows for Woody Marks HOU RB (concussion),
  Brevin Jordan HOU TE and Jake Ferguson DAL TE; Jawhar Jordan HOU RB set to Forced Role "DEPTH / CONTEXT" - he is not on ESPN's
  Texans RB chart and the fill-in logic had handed him 38 rushing yards.
- After the projection tabs recalculated: Montgomery RB1 44.4 rush / 16.3 rec yds, 0.31 rush TD; Demercado 22.0 / 8.7; Marks and
  Jordan 0. Builder: Montgomery rushing 45.8 vs FanDuel's 50.5, anytime TD 51% vs 56% implied. Game numbers unchanged (HOU 28-15.5).
  `voice/voice-w11.json` HOU-IND rewritten (pick Dell 30+ receiving yards). Published 1:27 AM (site 45f5152a). MASTER row 615.
- Structural limit this exposed: a back who steps into the lead role gets his carries from season averages and the fill-in share
  ("last-4 carries/targets: diagnostic only"), so the number runs low (consensus had Marks at 66.9 when we had 44.5; FanDuel has
  Montgomery at 50.5 against our 45.8). Tuesday research item, with the consensus-as-market test.
- Not built, waiting on the owner's yes: the hourly job writing official rule-outs into the availability tab itself (ESPN "ruled
  out" / IR wording, game not kicked off, never a downgrade, never an "OWNER" row), then re-mirroring before it reprices. It changes
  the automation on main and writes his sheet, so a session does not do it unasked.
- Left for Thursday's scheduled run on purpose: Jordan Addison (thumb surgery, no stated absence), Sunday's questionables, and the
  stale QB role proposals (Cousins / Mayfield / Milton).

## 11/19, 1:35-2:40 AM CT: passing TDs become a real market - the ladder, a market-anchored price, and why nobody could find them (owner 1:08 AM: "Can we have passing tds and alternate passing tds available as betting options. Honestly any legs we don't currently offer that we could offer would be great to add")

- What was true before. Passing TDs legs had been on the board since 11/5 (19 this week, one rung a quarterback), but:
  (a) the market was on NO list the pages draw from - not the builder's market filter, not a quarterback's "All props" (MORD), not the
  other-markets arrows (MO), not the player pages (MORDER / PGROUPS). They could only be met by search or by sorting the whole board.
  (b) Their leg details read "0 of his last 0", no picture, "No defensive game log": the legs carried "sk": "nm", a key no game log has.
  (c) Only FanDuel's main rung was pulled. (d) The price was no better than a base rate (below).
- What FanDuel sends through The Odds API - facts, from b/books.json as published 11/8, 11/12, 11/13, 11/15 and 11/16 and from the
  11/18 links tab: `player_pass_tds` = the main rung only; `player_pass_interceptions`, `player_pass_completions` (+ alternate) and
  `player_rush_attempts` have NEVER returned one FanDuel row (DraftKings and Hard Rock return them). The main request had paid about
  4 credits a game, every refresh since 11/5, for DraftKings / Hard Rock rows no leg could use. So "more legs" is bounded by the feed,
  and which of the other 50-odd market keys FanDuel posts through it was unknown - hence the one-time check below.
- FanDuelOdds.gs v2026-11-19 (the owner pastes it; nothing to re-install):
  - `player_pass_tds_alternate` joins the main request -> every quarterback's 1+ / 2+ / 3+ / 4+ rungs in 'AUTO - FanDuel Links' (the
    site prices any rung). A 422 from the feed drops the new key for that pull instead of failing every game (FDO_NEW_MAIN_KEYS).
  - The four dead keys leave the main request. Net about 3 credits a game LESS (harness week: 3,160 -> 2,686 credits).
  - EXTRA_MARKETS: those four, their alternates and every other NFL player key in the Odds API list. The keys switched on are asked
    of FanDuel ALONE in a second request (a market FanDuel does not post costs nothing), only for a game inside 40 hours whose extra
    rows are 20+ hours old (5+ on game day); in between the rows stay in the links tab with their own stamp (`keepExtra`). Skipped when
    the credits left would not cover the fixed schedule. A menu refresh always asks.
  - 'AUTO - Market Coverage' (new tab, not mirrored - read it with the Sheets connector): one row a key. Column C "Pull" = Y is the
    switch, so a market can be turned on from the sheet with no new paste - only switch on what the site prices (column D). The first
    refresh with a game inside 12 hours runs a one-time CHECK of every listed key (player and game markets) against FanDuel for that one
    game and writes rows / players / a sample per key (menu: "Check which other FanDuel markets exist"; property BS_MARKET_CHECK). A key
    the API rejects is isolated by halving the request and marked "error 422".
  - CREDITS_PER_GAME 21 -> 18, CORE_PER_DAY 580 -> 520 (re-measure from the credits-left readings after a week).
  - tests/gs/harness.js: the fake feed now answers as FanDuel really does; 49 checks against tests/gs/FanDuelOdds-2026-11-10.gs.txt (the
    file being replaced). RUN IT before handing over any new version.
- The price (research/ptd_model.py -> research/ptd_model.json, read by newmkt.py). Checked rung by rung on 2025-26 (570 QB games),
  the 11/5 number (shrunk season average, Poisson) was no better than the league base rate at 1+, 2+ or 4+, and Poisson was the wrong
  shape: TD counts are under-dispersed (variance 1.36, mean 1.51). Now: mean = exp(-3.614 + 1.253 ln(the market's implied team points)
  + 0.343 ln(his average shrunk k = 10 toward the league)), count ~ Binomial(8, mean / 8). Test seasons, Brier against the base rate:
  -0.005 at 1+, -0.014 at 2+, -0.010 at 3+, -0.001 at 4+; calibrated by thirds at every rung. The team total carries nearly all of it
  (a TDs-per-implied-point term for run-heavy quarterbacks added nothing). Still no leg on a quarterback with fewer than two 15-attempt
  games: on those the fit says 72% for 1+ and 58% happen. The builder passes the game's `pa` / `pb` (FanDuel's implied team points).
  This week the raw number sits a mean 3.9 points from FanDuel's price over the 19 main rungs.
- The site: build_builder.py - NEW_SK / NEW_COL (each newer market reads its own game-log column: ptd, cmp, int for quarterbacks'
  15+ attempt games, att for backs), the same keys in DEF / LG, `rank_col` gives Passing TDs the "QB Pass TD" ranks (matchup pill), MO
  and MORD list the newer markets, #fMarket lists Passing TDs and appends by itself any player market on the board it does not know,
  `lms()` writes "pass TDs" / "INTs" in sentences. build_players.py - the newer markets in MORDER / PGROUPS / `_stat`, counted over
  starts (`_games_for`), a Passing TDs chart for quarterbacks; plydata.py adds "cmp".
- tests/new_markets.py (55, in the pre-publish set): the pricer's formula and rules on a made-up season; the built board; the phone
  builder (light and dark) with a full ladder put on each quarterback - filter, All props, slider, picture, defence block, slip, Search;
  a quarterback's player page.
- Published 2:27 AM CT (site 96dba206; pre-publish set 33 of 33; new_markets, builder_fold and page_tight re-run on the published copy).
  MASTER row 616. The owner's copy of the script: owner_send/FanDuelOdds-2026-11-19.txt (identical to FanDuelOdds.gs). A check-in is set for
  11:05 AM to read 'AUTO - Market Coverage'; if the tab is not there the script has not been pasted yet.
- NEXT, once the coverage check has run (the owner must paste first): price and switch on what FanDuel really posts (candidates: pass
  attempts, longest completion / rush, pass + rush yards, kicking points, tackles + assists). Each needs a tested pricer in newmkt.py,
  a game-log column (NEW_COL), live tracking (build_live statFor) and grading (home.py, social.py, social_grade.py, grade_promos.py)
  before its switch goes to Y. Team totals / first-half lines are game markets: FanDuelGameLines.gs and gamelines.py, another paste.
  Owner decision, not taken: offering completions / interceptions / rush attempts at DraftKings' price (FanDuel's is not in the feed)
  would mean pulling those keys from all three books again, about 600 credits a week.

## 11/19, 9:35-9:45 AM CT: the hourly job now writes official rule-outs itself (owner 9:35 AM: "Yes on the hourly job")

- What runs: `.github/avail_auto.py` on MAIN (beside sheets_pull.py), as a step of the sheet-mirror job (:05 and :35) BEFORE the pull, so
  the mirror that follows holds the recalculated projection tabs and the next reprice prices from them. The reprice job itself still
  never writes the sheet.
- What it writes: OUT in 'AUTO - Weekly Availability' for a player on a projection tab (exact name + team) whose game this week has not
  kicked off, when the feeds' ESPN team report (injuries.json) lists him Injured Reserve / suspended / PUP / NFI, or Out AND the report
  line itself states the absence ("ruled out", "will not play", "won't be available for Sunday's game", "placed on injured reserve").
  ESPN's Out tag alone writes nothing (11/19 dry run left Jordan Addison, Kyler Murray, Josh Jacobs, Sam Darnold, Zachariah Branch to a
  session). Only E, J, K, L change on an existing row; the old status and reason are kept at the end of J. Its rows start
  "AUTO HOURLY:".
- What it never does: touch a row whose J starts "OWNER"; lower a status a person or a model run wrote; delete a row. It lifts only its
  OWN rows (ESPN now Questionable / Doubtful -> QUESTIONABLE, Active -> blank) before kickoff. More than 10 changes in one run, a stale
  or short ESPN feed, or an unexpected header = it writes nothing and says why.
- Where to look: `in/AVAIL_AUTO.json` in the sheet mirror (ran, status, wrote, held, can_write). First real run 9:41 AM: "nothing to
  write", can_write true (an empty update was accepted, so the service account can edit). It can never fail the mirror job.
- Sessions: treat an "AUTO HOURLY:" row like a NEWS DESK row - an official designation or the owner replaces it. Depth-chart demotions
  (the Jawhar Jordan case) and wire-only reports are still proposals for a session. `python3 .github/avail_auto.py --selftest` (11
  cases) before changing its wording rules. To turn it off: remove the step from sheet-mirror.yml.

## 11/19 afternoon: script fix, tonight's two slips, house-slip logos, team avatars
- **FanDuelOdds v2026-11-19b** (sent 10:40 AM): the first paste hit Apps Script's 6-minute limit (stopped after the links tab). Sorts use a
  plain compare (`cmpS_`) instead of localeCompare, and the market coverage check runs last, once, inside a 60 s / 30 call budget. Whether
  19b is installed and whether the coverage check has run are still unconfirmed - read 'AUTO - Market Coverage' after the 6 PM refresh.
- **Slip rules the owner added (11/19):** do not assume a blowout in a prime-time divisional game and include underdog-side legs; know the
  roster changes behind a player's numbers before citing history (Jones passing after Allen and Downs were traded); no slip where
  everything hangs on game lines.
- **Promos:** w11-1 Thursday Night Thievery (six legs, his Montgomery hunch at the core; FanDuel quote for column E still not received) and
  w11-2 Daily Sweep: Low Bar (his own five-leg FanDuel slip, +484; weak leg flagged: Burks 10+ rec yds, 2 of 8). Always poll the mirror
  for the new promo row before dispatching the reprice - a dispatch can lag several minutes.
- **House slips on Social** (owner 2:19 PM): the red "BS" disc is now the circle logo (`/logo.png`) and the name is the wordmark image
  (cream on dark, ink on light, same two selectors as the theme switch). No new image files - both were already shipped.
- **Team avatars** (owner 2:34 PM): the picker has a Team row, one emoji per club (`TEAMS` in social.py), 48 emoji in all. The database
  checks the emoji against a fixed list, so `sql/social_v5.sql` (replaces `feed_profile_set` only; no secret; safe twice) must be run by
  the owner. Until then a team pick answers "Team avatars are being switched on." Tested on a throwaway Postgres: installs twice, all 48
  accepted, an off-list emoji refused. `meBtn()` now also runs the moment the account event fires.
- **Open:** tests/page_tight fails on home (8.4 phone screens against 6.5) on the published site too - two long promo cards today. Not
  caused by these changes; look at folding promo captions on Today.
- **Hunches:** chat-only first pass so far (scratch in /tmp/hunch, not kept). The site feature is not built.

## 11/19 3:25 PM: one identity - the Social profile lives on My BetSweep (owner: "My BetSweep and my profile on the social page need to combine")
- **My BetSweep** opens on a profile card (`#mep`, `MEP_JS` / `_mep_js()` in account.py, styles at the top of ME_CSS): avatar, @username,
  posted record and followers, **Edit profile** (the same username / colour / avatar / team editor) and **My posted slips**
  (`/social/#u=<id>`). The avatar lists are read out of social.py at build time, so the two editors cannot drift.
- **Header pill:** shows the chosen emoji, else the username's initial (account.js `prof()`, `profLoad()`, `bsAccount.setProfile`).
  The profile is remembered per browser in `bs_prof` (not a synced key) and re-read at most every 10 minutes per tab.
- **Social:** the bar button is now **My slips** (opens your posted slips, as before). Editing there still works and updates the header.
- Do not put a `//` comment in the middle of a one-line script statement in social.py - it cut off the rest of the line once today.
- tests/me_profile.py (21 checks; the real account script against a stand-in client) is in the full set (34 tests).

## 11/19 4:45 PM: Waivers tab - rostered players and stale projections (owner screenshot)
- **Kenneth Walker shown as a free agent:** Sleeper carries a second, unsigned "Kenneth Walker"; `modelFor()`'s last fallback matched him
  to the model's back by name alone. Both free-agent lists (Waivers tab and the all-leagues pickup line) now skip a model player some
  roster already holds (`taken`), any Sleeper entry with no team or another position, and a second entry for the same model player.
- **Michael Carter 9.3:** the sheet projected him off one game (Week 7: 3 carries) though Tennessee has played since without him. Week 10
  check: the 13 RB/WR/TE with one or two logged games were projected 6.4 each and scored 2.6; eight never played. build_team.py now adds
  `gn` / `lw` / `idle` from the game log; `stale()` (two games or fewer AND two or more team games missed since) keeps him off the
  waiver lists unless Sleeper managers are adding him today; `thinTag()` marks "last played Wk N" / "N games" wherever he still shows.
  **The projection itself is unchanged** - this is a sheet-model weakness (no recency in LOW SAMPLE projections) to fix at the source.
- tests/waiver_truth.py (5 checks) joins the full set (35 tests).
- **Open:** tests/fantasy_nav fails 4 checks on today's data with or without this change (stand-in league: "L. Burden III (out)" while the
  sheet has him Questionable). Not looked into yet.

## 11/20 4:15-5:00 PM: the open list (owner: "get working on all of these") - what was really open, and Hunches
**Read this first: three items I listed as "not built" were already built.** The per-player/per-team reliability score (flags.py REL /
TREL, data/reliability.json, 11/15), either-or TD pairs scored as a pair (pairs.py `risk()` = the safer player's score, /pairs/, 11/10)
and lineup/inactive alerts for every league (ON since 11/18 12:35 PM). Check this file before telling the owner something is missing.

- **Hunches, /hunches/ (hunches.py, new).** Engines: rb (lead back vs a defense lead backs ran on), wr (the owner's WR-vs-CB chart:
  FAVORABLE = a hunch, DIFFICULT = a caution; the chart writes target share as 0.24 some weeks and 24% others), te, qb (pass TDs allowed
  + implied team total), back (first game back after missing 2+ team games, with what this season's returns did - the median), streak
  (3+ straight, with the next-week cover rate from games.csv: 52% / 50%, i.e. no edge, and the card says so), wind (15+ mph outdoors:
  56% unders over 649 games), rematch. Verdict: Backed = strength 2+ and no serious case against; Mixed; Caution; Info. A builder "bad"
  flag on the leg, a losing-big script (40%+), a low yards-per-carry run, a flagged QB, or a Questionable tag (in/avail.json) each count
  as a serious case against. The leg is the FanDuel rung nearest -150 (QB: the 2+ rung). The first verdict and leg of the week are
  frozen in data/hunches-w<W>.json; `grade()` marks last week's from the game log and the page shows "x of y backed legs hit".
  reprice step "hunches" (soft), build_site place_plain + /b/hunches.json, Betting menu, API page. `python3 hunches.py --selftest` (10),
  tests/hunches_page.py (10). NOT built: the owner's own entry box, history from earlier seasons for a named player (the Montgomery /
  Detroit kind of look), hunches on the game cards.
- **Today was 9.6 phone screens** on a no-game Friday: it lists the next game day, and Sunday is 11 cards. Past five games the first
  three show and "Show all N games" opens the rest (build_today.py `.tdx` / `#tdallb`; a #td-GAME link opens the list). 6.5 or under now.
- **"passing TDs" in sentences:** mktxt.low() keeps TD / TDs / INTs capitalised; used by home, boards, short, boost, shop, stale lines.
- **Tests that broke on the data, not the site:** page_tight took the first board card, which today is a game-lines-only parlay with no
  reasoning to open; fantasy_nav needed a receiver who plays in the first stand-in league on a heavy bye week. Both now choose a card /
  player that fits. Yesterday's "L. Burden III (out)" was the test's own injected injury, not a page bug.
- **Thursday's slips:** HOU 26, IND 3. The Thievery lost (Taylor could not have scored: one field goal); slip log row 61 graded by hand.
  The Daily Sweep is almost certainly lost (last feed snapshot 3:04 left: Burks 0, Dell 27, Taylor 21) but is NOT marked until the
  final box is in the game log. Promo result cells are left to the Tuesday grader.
- **Market coverage check has never run.** The tab still says "Written by FanDuelOdds.gs v2026-11-19" and "not run yet": the sheet is
  on the first paste, not 19b. New markets (interceptions, completions, rush attempts) stay blocked until the owner pastes 19b.

## 11/20 5:15-5:40 PM: "Got a hunch of your own?" and earlier-season history (owner: "Alright next")
- hunches.py `looks()`: one card for every player with a main prop (RB rushing, WR / TE receiving, QB passing TDs), whether or not the
  evidence clears the bar - verdict Backed / Mixed / **Not backed** (no leg offered). Written to /b/hunch-looks.json (about 100 KB,
  143 players this week); the page's box (`#hq`, a datalist of names; `/hunches/?p=Name` opens on a player) reads it on first use.
- `similar_line()`: what the player did in 2024-25 against defenses in the same band as this opponent is now (share of defenses that
  allow less, within 0.15; games with a real workload: 10+ carries, 4+ targets, 15+ attempts; 4+ games to show). It is appended to the
  matching hunch card too. 65%+ of 5+ games clearing the leg's line adds a point of strength; 35% or less is a serious case against.
  `past_seasons()` downloads stats_player_week_2024/2025 from nflverse into in/ when missing (as the other generators do) and is skipped
  quietly if that fails. Rosters change between seasons - the card does not know who his teammates were.
- Not built: saving the owner's own hunches to the page for everyone (needs a sheet tab in the mirror = a change on main).

## 11/20 7:00-7:25 PM: big-name news push (owner 6:53 PM: "push notifications about prominent players being out or released")
- **Built, OFF until the owner acts.** push/slip-alerts.ts `newsFinds()` (pure) + `newsUp()`, called from run() in its own try; the
  summary carries `news`. OUT = this week's OUT rows in the half-hourly sheet mirror (raw sheet-mirror in/avail.json; so NEWS DESK,
  AUTO HOURLY and OWNER rows all count), dated today or yesterday CT, his team's game still ahead. RELEASED = feeds news.json items from
  the last 36 h whose title / first line says released / waived / cut next to the player's name: one ESPN or RotoWire item, or two from
  anywhere. A device gets at most 3 a run; the 1.2 MB feed is read at most once every 10 minutes (bs_marks `__newsfeed__<bucket>`).
  Dedup: push_sent status NEWS, player `__news__out|<name>|<week>` / `__news__rel|<name>`.
- **Who is a big name:** prominent.py -> /b/prominent.json (118 this week): every QB with 4+ starts, top 30 RB / 40 WR / 14 TE by
  fantasy points a game (4+ games), from the season game log so a released player is still on it.
- **Owner steps (sent 7:10 PM):** run betsweep-push-news.sql (push_subs.news, default false), redeploy slip-alerts.ts. THEN set
  account.py `NEWS_ALERTS = True` (the switch on My BetSweep > Slip alerts; hidden until then). The switch is per device and off by default.
- tests/news_up.py 14 (in the full set): made-up rows plus tonight's real mirror and feed - finds "Kenneth Walker III is out this week"
  and "Daniel Jones has been released". The Privacy Policy lists alert kinds; this adds one setting and no new data - ask the owner
  whether he wants a line added.
- **Daniel Jones released (11/20):** no sheet change needed for Week 11 (IND played Thursday). Tuesday's Week 12 roll must have Anthony
  Richardson as the Colts' starter and Jones off the team. Kenneth Walker III was already OUT in the sheet (hourly job, 2:35 PM).

## 11/20 7:25-7:45 PM: Trade page - "what could I get for a player I have" (owner 6:53 PM: "get to work on that")
- build_trade.py `offersFor()`: a league where the reader HAS the player now returns `sells` (up to 5): one or two players from another
  roster that add up to a fair return (same `FAIR` bands, same lineup arithmetic, same score), no piece worth 97%+ of him in a pair,
  at most two ideas from one roster, no lead player twice. Two pieces = the other manager adding a piece. The league opens as its own
  block ("you have him · ask Team for X"); "Open in the calculator" loads him on Side A and the return on Side B. A league with no fair
  return stays on the "On your roster in:" line. Team names are now asked for those leagues too (one more Sleeper call each).
- Not built: buy-side offers where the OTHER manager adds a piece back (the reader's piece is worth more than the target), picks in a
  return, IDP / kickers / defenses.
- tests/trade_find.py 101.

## 11/20 7:55-8:20 PM: news push gains trades and a favorite team; Privacy Policy line (owner 7:51 PM "Yes add trades too and the privacy policy", 7:52 PM "a favorite team feature so you get all team news pushed also")
- **Trades** (`newsFinds`, key `__news__trd|<name>`): the HEADLINE only says trade / acquire / deal / land next to a big name, or
  "<name> trade grades"; one ESPN or RotoWire item or two from anywhere, 36 h. Rumour wording (could, should, rumors, candidates,
  deadline:, why / how / what ...) is skipped. Scanning the first line too produced "Kirk Cousins has been traded" from a rumour piece -
  hence headline only. The last 16 days of the real feed now give one push: Daniel Jones released. The Allen and Downs trades (11/10)
  would NOT have fired: neither is on the big-names list and the feed had CBS items only.
- **Favorite team** (`teamFinds`, `push_subs.team`, status TEAM): every OUT row for that team this week (any player, game still ahead)
  plus ESPN `/nfl/story/` items ESPN tags with the team (two teams at most on the tag), last 12 h. 3 a run, 6 in 24 h per account.
  A rule-out shares its key with the big-name push, so a device with both on hears it once. Other feeds are untagged and repetitive.
- **Owner files re-sent 8:15 PM** (the 7:10 PM pair is superseded): betsweep-push-news.sql now adds `news` and `team` (+ a code check);
  tested on a throwaway Postgres (runs twice; 'TEN' accepted, 'titans' refused). Still OFF: `NEWS_ALERTS = False` until he confirms.
  My BetSweep then shows the switch and a team picker (account.py TEAMS32).
- **Privacy Policy** (his yes): the Alerts bullet names the posted-slip switch, big-name news and the favorite team; dated November 20.
- tests/news_up.py 20.

## 11/20 8:25 PM: news alerts are ON (owner 8:22 PM: "Did the sql and slip alerts")
- account.py `NEWS_ALERTS = True`: My BetSweep > Slip alerts shows "Big-name news" and the Favorite team picker on a device that has
  notifications on (each stays hidden until that device's own setting is read, so a missing column shows nothing). The session cannot
  reach the database: that the columns and the redeployed function are in is the owner's word.
- First real check: a device that switches Big-name news on tonight should get "Kenneth Walker III is out this week" and "Daniel
  Jones has been released" on the next alerts run (both are inside their windows until about Saturday night); the function's summary
  carries `news`. Nobody has confirmed a delivered push yet.

## 11/20 10:25-11:00 PM: trade "piece back" offers; the three failing checks were the tests (owner 10:21 PM: "get to work on what's next")
- **Trade, the other manager adds a piece back** (build_trade.py `out.backs`, list `.fpo.fpb`, button key `b<i>`): one of the reader's
  players worth 103-200% of the target, for the target plus one of that roster's smaller players, with (target + add-on) / his piece
  inside the two-for-one band. Two ideas at most, one per piece sent, under the normal offers ("Or send one bigger piece and ask for
  one back"); the header says "send X, get one back" when there is no normal offer. Calculator hand-off: Side A his piece, Side B both.
  Still not built: picks inside a return or an add-back.
- **All three failing checks were wrong tests, not site bugs:** page_fold counted a kicked-off (dimmed, uncounted by design) parlay on
  Model's Best; promo_overlap expected the overlap note on Today for promos whose game is over (they stay LIVE in the sheet until
  Tuesday's grading but are off Today); new_markets expected exactly four passing-TD rungs (FanDuel posts two to five). Full set: 37 of
  37 pass (11:00 PM).
- Market coverage check: still "not run yet", and no extra-market rows in the links mirror. Next chance is Sunday morning's refresh.
- Still ungraded: Thursday's Daily Sweep (no Week 11 rows in the game log yet).

## 11/21 11:20 AM-12:00 PM: "Not played yet" on Thursday's slips (owner 11:14 AM)
- **Cause:** My BetSweep grades saved slips from /data/box-w<W>.json, which build_mydata.py writes from the sheet's game log - and the
  log gets a week on Tuesday. With no file the label was "Not played yet" for every slip of the week, Thursday's included.
- **Fix (live):** account.py `espnBox(w)`: with no file for the week, the page reads ESPN's scoreboard for that week and the box score of
  each FINISHED game and grades from that (names matched without dots / Jr. / III through a Proxy; a game needs 10+ stat lines to count).
  Unplayed and in-progress games are left out, so nothing grades early; a player with no stat line stays open until Tuesday (he may have
  had no catch). One read per week per page load (`BOXP`). tests/me_livebox.py 6 (stand-in ESPN), in the full set (38).
- **Blocked, needs the owner's yes:** pending/feeds-finals.patch adds finals.json to .github/feeds.py on main (the feed job keeps each
  finished game's final box score; the live log stops when a game stops being live, so no FINAL box was ever stored - Thursday's last
  snapshot was 3:04 left). With it the build could write box-w<W> the same night and the promo / hunch graders would not wait for
  Tuesday. The push to main was refused without his say-so; the clone was restored.

## 11/21 noon: own hunches, picks in a trade return, stale small-sample projections (owner 11:14 AM)
- **Own hunches.** New sheet tab 'ASSIST - Hunches' (Week | Player or team | his words | Show = Y | Added), mirrored as
  in/owner_hunches.json (sheets_pull.py on main - his yes: "Yeah add own hunches"). hunches.py `owner_cards()`: a player with a main prop
  gets his words as the title over the site's own evidence, case against, verdict and leg (the verdict is the evidence's: a hunch the
  numbers do not support reads Not backed); a team posts as his words alone, verdict "Our call", no leg. Shown first in the game, kind
  "From the desk". A row for a team with no game left this week is left off. The mirror runs at :05 / :35, the site at :20 when prices
  move - for a hunch to show quickly, dispatch both.
- **Picks in a trade return** (build_trade.py sells): in a dynasty league where Sleeper says who holds which pick, the other roster's
  rookie picks are pieces. A pick adds nothing to this week's lineup so the ranking never shows one on its own: the best return that
  includes a pick takes the last of the five places. tests/trade_find.py 107 (a dynasty return with "2027 2nd").
- **Stale small samples (Step 2a-iii, do this every week after the game log updates).** A back or pass catcher with two games or fewer
  on the log who has no stat line in his team's last 2+ games is given Forced Role "DEPTH / CONTEXT" in 'AUTO - Weekly Availability'
  (Availability blank, reason starting "STALE SAMPLE:"), which zeroes him and shares his work out - the same lever used for Jawhar Jordan
  on 11/19. Evidence, Weeks 4-10: 309 such player-weeks, a stat line in 19%, 0.75 PPR points on average; the sheet projected them at
  3 to 9 because the prior-season blend carries a player who is no longer playing (Michael Carter: 1 game, 3 carries, projected 8.74).
  Week 11 rows 126-130: Michael Carter TEN, Xavier Legette CAR, Kevin Austin Jr. NO, Tim Patrick NYJ, Elijah Sarratt BAL - all read
  back at 0 / not active; avail_check 0 ignored. DJ Giddens IND also fits but his game was Thursday. Remove the row when the player
  gets a stat line again. Not automated: adding it to the hourly job is a change on main (ask).
- **Other sports:** the groundwork is on the `multisport` branch since 11/15 (NBA, EPL, college football: shared core, baselines,
  walk-forward results; sports/README.md). MLB has nothing yet. Nothing from it is on the site.

## 11/21 12:25-12:50 PM: the two changes on main the owner approved ("Yes push it. Yes change the hourly job.")
- **finals.json** (site main .github/feeds.py, pushed 12:23 PM): each finished game on this week's scoreboard is read once and kept 9
  days - nine numbers a player, the box-w shape. build_mydata.py (now `build_mydata.py {clone}`) writes /data/box-w<W>.json from it for a
  week the sheet has not logged, `"final": false`, ESPN names mapped to the model's; Tuesday's sheet rows replace it. First file: IND 3
  at HOU 26, 63 players. My BetSweep uses the file when it exists and its own ESPN read (`espnBox`) only when it does not.
- **Thursday graded from the final box:** Thievery 1 of 6 (Montgomery 107, no TD; Taylor 21; Warren 22; Dell 27). Daily Sweep 2 of 5
  (Dell 27, Burks 0, Taylor 21 missed). Promo rows 48-49 Result = Missed (status left LIVE for the Tuesday pass); slip log 61-62 LOST
  with reasons.
- **Stale samples are automatic** (site main .github/avail_auto.py `stale()`, pushed 12:26 PM; RUNBOOK 2a-iii is now a check, not a
  chore): RB / WR / TE, Weekly Active with a projection, two games or fewer on the log, no stat line in the team's last 2+ games, no
  availability row of any kind this week, team not kicked off -> a new row, Forced Role DEPTH / CONTEXT, reason "STALE SAMPLE (auto):".
  At most 8 a run, outside the 10-change cap on rule-outs; the report carries `stale`. Replaying this morning's sheet found exactly the
  five entered by hand. First live run 12:27 PM: nothing to write, `stale: []`. `--selftest` has three stale cases.
- **NBA and EPL stay on hold** (owner 12:22 PM). MLB groundwork has not been started.

## 11/21 12:55 PM: "When I press close, it's not closing" (owner 12:42 PM, the at-risk box on Boards)
- risk.py `pill()` runs from `decorate()` on every page mutation, and it rewrote its own innerHTML each time - itself a mutation - so the
  box replaced itself about four times a second forever. On an iPhone a tap whose target is replaced mid-tap never becomes a click, so
  Close (and Remove ruled-out legs) worked only by luck. The box is now rewritten only when its text changes (`el.__h`), and the class
  only when it differs. Close is 44px tall (was 37).
- tests/risk_close.py 3 (stand-in risk feed; fails on the copy published before this: 4 redraws in 2.6 s). In the full set (40).

## 11/21 1:10-1:35 PM: saving a slip is obvious now (owner 1:07 PM)
- build_builder.py `saveFlow()` / `svPop()`: Save slip opens a centred box (`.svpop`, the old `.namebox` class kept on the inner box) -
  leg count and FanDuel price, a name field, Cancel / Save - then the same box says **Saved** with a green tick, the name, where it lives
  and a My BetSweep link. "Already saved" and "Nothing to save yet" use the same box. A tap outside, Esc, Cancel or Done closes it.
- The open slip on a phone has its own full-width red **Save** (`#savepin`) in the pinned row with the sportsbook buttons, so nothing
  has to be scrolled to; it is hidden when the slip is closed and on desktop (where Save slip is already in view).
- tests/builder_save_pop.py 14 (phone, light and dark; a two-leg slip staged through bs_slipk_w<W>). Full set is 41.

- **11/21 6:00-6:40 PM: a game card names its best hunch.** build_today.py reads out/hunches.json and, inside each card's opened part
  (.tdmore, under "Share this take"), shows one line: the game's top hunch (the desk's own first, then Backed, then Mixed, by strength),
  its verdict pill and "+N more", linking to /hunches/#h-<gid>. Caution / Info / Not backed hunches never show there. A game without a
  Backed or Mixed hunch shows nothing. tests/today_hunch.py (17 checks, phone light + dark) is in the pre-publish set (42 tests).
- **11/21 6:40 PM: hourly job 503s - retry, pushed 6:39 PM on the owner's yes ("Yes push the injury job").** in/AVAIL_AUTO.json read
  "error: HTTPError HTTP Error 503" at 18:05Z, 23:44Z and 00:05Z (11/22); a run that errors skips that half hour's rule-outs and stale
  checks. Site main .github/avail_auto.py now has _open() (3 tries on 429/5xx/dropped connection, error names the host only) + 3 selftest
  cases (commit 92eca234). Every report read since has been clean ("nothing to write", last read 06:35Z 11/22).

## THE MATCHUP RULE (owner 11/21 8:09 PM: "a rule that you always have to follow no matter what the leg")
Applies to every leg sent in chat or posted, TD legs included. Check it BEFORE sending, and say which legs fail.
- MUST pass **matchup** (the defense is not bottom-half / no "Tough matchup" flag for the stat the leg is priced on).
- MUST pass **game script** (not on the likely trailing side for a run/TD leg, no blowout-rest flag; chance in the likeliest script not below the overall chance).
- **WR/CB**: want the receiver with the better matchup on the weekly chart; never a "difficult" one when a teammate's is better.
- **Similar defenses**: want legs whose player has a passing record against similar defenses (2024-25); no record (rookie) is a gap to state, not a pass.
- TD-specific version of all four: /tmp-style script kept as research/tdcheck notes - defense top-16 in TDs allowed to the position, script within 5% of overall and not trailing, scored vs similar defenses at half or his priced rate. Ties in defense ranks must be averaged (a tie-ordering flaw gave unstable counts on 11/21).
- 11/21 slips: ten Sunday SGPs (slip log 63-72) were built on the risk score only and sent before this rule; the Sunday Slate promo (row 50, +2946) was the owner's slip, posted 8:10 PM.

## 11/22 12:05-1:30 AM CT: Stock Market page, /stocks/ (owner 12:04 AM: "a 'Stock Market' page ... basically wanting to add a lot of graphs")
- **What it is.** A search box, QB / RB / WR / TE jump chips, then the top 8 risers at each position as tiles: player, team badge, a graph
  of his fantasy points game by game (his last games in colour), his average over those games and the change from his earlier ones.
  Tap a tile: his stats open under his row, each stat a small tile with its own number, arrow and graph. Tap a stat: that stat's graph
  opens under the stat's row (line + dots, both averages dashed, a readout that follows a tap or the arrow keys, "Show the numbers" table).
  "Show all N rising ..." under a list adds the rest of that position's risers. The search finds every player who has a player page,
  rising or not (393), and writes the same tile from the same template, so a searched tile is the tile he has in a list.
- **Files.** build_stocks.py (new; soft step "stock market" in reprice.py BUILD, after players and usage) writes out/stocks.html.
  build_site.py places it at /stocks/ and moves the data to /stocks/data-<hash>.js (externalize(), like the builder's board); menu
  Players > Stock Market, a tile on "Everything on BetSweep", next-page links, the offline shell. build_players.py: the game log ends with
  a link to /stocks/#p=<slug>, which opens straight to that player.
- **The rule** (constants at the top of build_stocks.py; the page's footnote says it in words). Window = last 3 games with 6+ played, last 2
  with 4 or 5, none below 4. A riser averages FLOOR+ over the window (QB 12, RB / WR 8, TE 6), is up MIN_UP (1.0)+ a game on his earlier
  games, beat his earlier average in two or more window games (one blow-up is not a rise), played one of his team's last two games, is
  not Out / Doubtful, has a player page. Biggest rise first; a tie to two decimals goes by name. Everything is computed from the
  0.1-rounded PPR the page ships, so the test - and a reader - can redo it from a player's graph.
- **Injury context** (injweeks.py, facts only, no forecast). In a player's panel: "He played more snaps than usual in Week N, with X out.
  X has played since." (or "is questionable this week" / "is not ruled out this week" - what is actually known about X; his tile wears
  NOTE), "He played less than usual in Week N (shoulder).", "His earlier games include Week N (ankle), when he played less than usual."
  One sentence per teammate. A teammate who is Out / Doubtful now makes no note (nobody is back). Do NOT write "X is back": injweeks'
  back_now() is true for a teammate who was out in the latest game and is only questionable now (Carnell Tate, Week 11).
- **Phone.** The site zooms 1.1x at 760px and under, so a 390px screen is about 333px of layout: tile minimum 146px = two to a row, stat
  tiles 136px = two to a row. A long name takes a second line; a tagged tile drops the team name (the badge carries it). Tags: NOTE and Q
  amber (white ink on the light theme, dark ink on the dark one: the amber token differs), OUT / D red. A change that rounds to 0.0 has no sign.
- **Check.** tests/stocks_page.py (87 checks at launch, 105 after the second pass below), phone light + dark and desktop: the lists redone from the shipped game logs, every note
  pointing at games that are where it says, the tap flows, search parity, show-all, the deep link. In the pre-publish set (43 tests).
- **11/22 2:30 AM, second pass** (owner 2:11 AM: "any other good information for users to know that would go hand in hand ... please add it").
  (1) **Rising / Falling switch** under the search: the same four position lists for the players going the other way. A faller averaged
  FLOOR+ over his EARLIER games (he mattered), is down MIN_UP+ a game, was under his earlier average in two or more window games, played
  one of his team's last two games, is not Out / Doubtful. 8 a position, "Show all N falling". A deep link opens whichever list he is in.
  (2) **What moved** in the panel: one sentence built from the same rows the graphs draw - his chances a game then and now (pass
  attempts / carries plus targets / targets), and, when touchdowns explain a point or more of the change in the same direction, how
  many points of it were touchdowns (6 rush or catch, 4 pass). A rise built on touchdowns reads differently from one built on work.
  (3) **This week** in the panel: opponent, day and time (kickfix'd), the model's fantasy projection (out/startsit.json, the Start/Sit
  page's number), where that defense ranks against his position (1st allows the most), or "off this week" / "listed out".
  tests/stocks_page.py is 105 checks: fall lists redone from the shipped logs, the what-moved sentence redone from the shipped rows,
  projections equal to /b/startsit.json, the switch, a faller's panel, show-all falling, a deep link to a faller.
- **Not built.** A watch list (follow a player, see only yours); price moves of his props next to the fantasy trend.

## 11/22 1:00-2:30 AM CT: a run of owner asks while five promos went up (profile preview, at-risk box, Social, kickoffs)
- **Edit profile shows the picture changing** (1:02 AM: "press a color or emoji make the change in real time on the users profile
  picture"). account.py MEP_JS `preview()` / social.py `pvw()`: a tap on a colour, an emoji or a team repaints the avatar before anything
  is saved; with "Aa" picked it follows the username as it is typed; Cancel repaints from the saved profile. While the editor is open
  the picture and name are one bar (`.phd`) that sticks under the menu - the team list is a screen and a half down on a phone, so
  without that the change happened off screen. A repaint while the editor is open (the record arriving, the feed's 3-minute reload)
  now keeps what was picked and typed. tests/me_profile.py 37, tests/social_feed.py (profile part).
- **The at-risk box closes** (1:47 AM: "still won't close"). Yesterday's fix made Close fold the list reliably; the bar itself stayed
  on screen, which is what he meant both times. risk.py: Close and a new x on the bar remove the whole box and store what it said
  (`bs_risk_closed` = leg key + level + label for each at-risk leg). It stays away on every page until that changes (another leg, a
  caution turning into ruled out, a different kind of reason) and a slip with nothing at risk forgets it. tests/risk_close.py 8 - it
  FAILS on any copy where the bar survives Close. Lesson: reproduce on a phone and LOOK at the screen after the tap before fixing.
- **No public records on Social** (1:46 AM: "Don't make actual record public knowledge for each user ... I don't want to see 0-23
  -23.0u. You can put a fire emoji for users that have hit recently. Otherwise don't put anything"). social.py no longer reads or prints
  win-loss, units or graded counts (cards, profile); `HOT` = accounts with a posted slip that cashed and whose last game kicked off
  in the last HOT_DAYS (7) days - they wear a fire next to the name. The My BetSweep profile card says "N slips posted to Social" with
  the same fire and no record. A slip's own "Cashed" tag stays. The saved-slip record on My BetSweep (private) is untouched. The
  feed_records view still exists in the database; nothing on the site asks it for won / lost / units.
- **Save slip on Social** (1:10 AM). social.py `slToggle()`: a card that has not kicked off has Save slip / Saved. It writes the entry
  the builder's Save writes into bs_slips_w<week> (id "f<post id>", keys, game map for totals, posted price, per-leg prices, FanDuel
  link), so it is on My BetSweep and Live and graded; no account needed. tests/social_feed.py checks it shows on /me/.
- **Paste screenshot on Social** (1:48 AM). The "From a screenshot" panel has Paste screenshot beside Choose screenshot: reads the
  clipboard, falls back to a long-press paste box when the browser refuses (phones), and takes a plain paste while the panel is open -
  the three ways slipimport.py already had on My BetSweep. tests/social_shot.py 42.
- **Kickoff times follow FanDuel when the schedule file is behind.** kickfix.py (called from reprice.py beside weekgate / availfix):
  nflverse's games.csv had JAX @ NYG early and PIT @ PHI late on Sunday 11/22 after the two had traded windows; FanDuel's game-lines
  tab and two of the owner's betslips had them the other way. Every kickoff, lock, live window and the inactives alert read games.csv,
  so ./in/games.csv is corrected before any step (only that line; 20+ FanDuel rows that all agree, pulled within 72 hours, within
  2 days of the schedule's date, 20+ minutes apart). The run summary carries kick_fixed / a warning per change; out/kickfix.json lists
  them. `python3 kickfix.py --selftest` (15) and tests/kick_times.py (board kickoffs = FanDuel's). NOT fixed: the weather feed on main
  (.github/feeds.py) still takes its forecast hour from nflverse - it needs the owner's yes.
- **Home page: promo cards fold when two or more are live.** Five promos on a Sunday made the home page 11 to 13 phone screens,
  most of it legs and write-ups. home.py PROMO_FOLD_AT = 2: from the second live promo on, each card shows its name, legs count, price,
  Bet it on FanDuel + Tail, and "Show the N legs and why" (PROMO_FOLD_JS; aria-expanded; one card opens at a time only if tapped - they
  do not close each other). One promo alone stays open as before. tests/page_tight.py now measures the home page WITHOUT the day's
  promo / stale / under blocks (core <= 6.5 screens) and checks each folded card (<= 280px, block <= 230 + 265 x n px, toggle works).
- **Post form takes a list of legs.** social.py POST_JS: `window.BSPostLegs(legs, {week, ko(gid), title, odds, done(postId), say(text)})`
  opens the same "Post to BetSweep Social" form for legs handed to it (the builder's own button still posts the open slip). With
  `done` the page stays put after the post instead of going to Social. This is the hand-off My BetSweep's "Post to Social" uses.

## 11/22 2:30-3:30 AM CT: saved slips go to Social in one tap; several screenshots import at once (owner 2:09 AM)
- **Post a saved slip from where it is listed** ("Make it easier for you to send saved betslips to social"). Before: Load into
  betslip, open the slip, Post to Social, Post - four taps and a page change. Now (social.py SAVED_JS, one script on both pages):
  - My BetSweep: each open slip of this week has **Post to Social** next to Load into betslip (account.py, button `data-psb data-w
    data-id`; NOT class `ldb` - that class is Load into betslip's own click handler, and sharing it emptied the betslip and left the
    page). After a post the row shows **On Social** linked to the post; the saved slip carries `posted: <post id>` (synced like the
    rest of the slip). No button on a slip saved from someone's post (`post`), a tailed promo (`promo`), an older week, a graded slip.
  - Social: **From saved slips** in the top bar (only when this device has open slips of its own for the week) opens a panel listing
    them with a Post button each. Opening it closes the screenshot panel and the other way round.
  - Both look the slip's keys up on this week's board first (`BSSaved.check`, the builder's own data through `BSImport.data()`), the
    way the builder resolves keys: first leg per key and game; a total or spread goes to the game the slip has on record (`g`) and to
    no other. Left out, with the reason shown: a game that has kicked off, an either-player TD (not a board leg), a line that came
    off the board, a total with no game on record that sits in two games. With legs left out it asks first ("Post the 9 legs"); with
    none left it says so and opens no form. The slip's own name is the title unless the page made the name up ("Slip 3 - +650",
    "FanDuel 6-leg +3973"); the price is offered only for a screenshot import with every leg kept (a builder save holds an estimate).
  - The post form now says which legs are going up when it is opened from a list (`#sdL`).
  - tests/saved_post.py (60): both pages, phone light + dark, the real account script against a stand-in client.
- **Screenshot panel on Social never caught a started game.** SHOT_JS read the board's games as a map; the board ships a LIST, so
  no kickoff was ever found and a started leg got as far as the builder (which did stop it). tests/social_shot.py's stand-in had set
  the fake game as a property on the list, which is why it passed. Both fixed: the page builds a gid map; the stand-in pushes a game
  in the board's own shape. Lesson: a stand-in must have the shape of the real data, or it tests the stand-in.
- **Import several screenshots at once** ("batch import multiple slips to save multiple betslips all at once"). slipimport.py:
  the file input takes several pictures; they are read one after another ("Reading slip 2 of 5") and queue up (`PEND`), one block
  per screenshot with its own tick box, legs (folded unless something was not imported or was unticked), name and price, and one
  **Save N slips** button. A second picture chosen or pasted later JOINS the queue instead of replacing the first (a phone pastes
  one picture at a time); names typed and legs unticked survive the repaint. Left unticked with the reason: the same legs as another
  screenshot in the queue, or as a slip already saved. A picture with no legs / that cannot be read gets a dashed block and is left
  out. 12 screenshots a go; 90 seconds per picture, then it counts as unreadable; pictures arriving mid-read wait their turn.
  After a save the card lists what was saved, each with Load into betslip and Post to Social. One picture alone looks and works as
  before (same messages, Save slip / Load into betslip), plus Add another screenshot and Clear.
  tests/import_batch.py (54), reader stubbed. The node checks of the parser (tests/slipimport_*.js) are unchanged.
- **The pre-publish set is a file now: tests/prepublish.sh** (46 page tests, the two node checks of the importer, the gate). Until
  today it lived only in a session's scratch folder and was rebuilt from this handbook each time. Its header says how to run it on
  a copy of the tree and how to run the gate that counts (on a copy of the live clone). A new test joins the TESTS line there.

## 11/22 3:30 AM CT: a winner from before the record began (owner 1:12 AM: "Can we add this to our winners?")
- **The slip.** Piss Missile Monday, Week 5, Bills @ Rams (Mon 10/12, BUF 37 - LA 34 in overtime): a 10-leg same-game parlay at
  +6781 (the owner's own ticket was +10174 with a FanDuel 50% profit boost). Posted on BetSweep's social pages before the PROMO tab
  existed - the tab, and every public count of promoted bets, starts in Week 6.
- **The rule: shown, never counted** (`sweep.RECORD_FROM = 6`). The tab holds no losses for Weeks 1-5, so counting that one win
  would be a record with the misses left out: the tracked record through 11/22 is 1-47, -44.0u, and this one slip at +6781 would have
  turned it into +23.8u. So:
  - home.py `winners_block`: a W row from a week before RECORD_FROM gets a card marked `pre`: name, posted price, legs, what $10 won,
    the game from the row's Caption (first line), and "Posted on our social pages in Week 5, before this site kept a record. It is
    shown here and is not counted in the win-loss record, which starts in Week 6." No See the slip link (no page), no stat beside
    a leg (the site did not grade that week). The section's footnote then says the record starts in Week 6.
  - sweep.py `promo_weeks()` is now the season page's "Promoted bets" count (build_season.py calls it) and skips weeks before
    RECORD_FROM; build_results.py skips them too. It also reads the grader's "Cashed", which the season page used to skip.
  - If the owner ever wants Weeks 1-5 in the record, it needs every promoted bet of those weeks on the tab, misses included.
- **The row** is 'PROMO - Promoted Bets' Week 5, Slot 1, Status HIDDEN, Result Hit, Posted 2026-10-12, per-leg odds blank. Written
  only AFTER this code was live: the old code would have counted it on Tuesday's season page and linked a slip page that does not exist.
- **Checked, and one thing that does not line up.** All ten legs clear on the site's Week 5 game log (Cook 111 rush yds and 2 TDs,
  Adams 51 rec yds, Allen 210 pass / 121 rush / 1 rush TD, K. Williams 1 TD, Nacua 138 rec yds and 1 TD, Stafford 383 pass yds). The
  stat lines on the owner's winner graphic are different (Cook 78, Adams 53, Allen 342 pass / 53 rush, Nacua 111, Stafford 317).
  Every leg clears on both, so the result stands; which box score is right is NOT settled, which is the second reason the card
  prints no stats. Told the owner.
- tests/winner_pre.py (13 on made-up rows + 8 on the built page when the tab carries such a row), in tests/prepublish.sh.

## 11/22 7:35-8:30 AM CT: the owner's answers, Week 5 on the record, the importer moved up, the weather feed
- **Week 5 is on the record: 1-9** (owner: "Attaching all the promos I did before the winning piss missile so you can add that as a
  win. All these promos lost." - nine graphics). This SUPERSEDES the "shown, never counted" state of the 3:30 AM entry above.
  - 'PROMO - Promoted Bets' rows 55-63 are the nine misses (Week 5, slots 1-9, Status HIDDEN, Result Missed, posted prices - the
    boosted prices are in Notes): The Piss Missile +63120, TNF 3-Leg SGP +485, TNF 6-Leg Sweep +1790 (TB @ DAL, Thu 10/8); 8 Leg
    Parlay +836, The Either Or Parlay +9906, The Sunday Gauntlet +4192, The Teaser +1800 (Sun 10/11); Keon Control +1916, Monday
    Night SGP +584 (BUF @ LA, Mon 10/12). Row 54, the winner, is slot 10.
  - **Each of the nine was graded here**, not taken on the owner's word: every one has at least one leg that misses on the Week 5
    game log or the final scores, and each row's Notes says which ("x/y legs hit", the missed legs with the stat). Closest: Monday
    Night SGP 5/6 (Kyren Williams 49 rushing yards on a 50+ leg); Gauntlet had Cam Ward 170 on 175+.
  - `sweep.RECORD_FROM = 5` (the first week BetSweep posted promos; nothing in Weeks 1-4). `sweep.PAGES_FROM = 6` (the first week
    promoted bets had /b/w<week>-<slot>/ pages). Tracked record with Week 5: **2-56, +14.8u** at posted prices (it was 1-47, -44.0u;
    Week 5 alone is 1-9, +58.8u, all of it the one +6781 hit).
  - home.py Winners: a win from a week the record counts but before PAGES_FROM gets a card marked `soc`: final numbers beside its
    legs like any winner (the owner confirmed the game log is right and his graphic's stat lines were wrong), no See the slip link,
    and "Posted on our social pages in Week 5, before promoted bets had their own pages here. It counts in the record along with
    that week's 9 misses." A win from before RECORD_FROM keeps the `pre` card (shown, not counted, no stats). tests/winner_pre.py.
  - **The live season page was patched by hand** (main, /season/index.html): only the "Promoted bets" span, to what build_season.py
    writes for the page's own graded weeks (through Week 10) with Week 5 added: "2-54 · +16.8u ... Wk 5 1-9, Wk 6 0-7 ...". Tuesday's
    rebuild overwrites it with the same line plus Week 11. Done so the Winners footnote ("counted in the season record") is true today.
  - Week 5 has no receipt lines for these ten (that receipt was built before they were on the tab) - the footnote says receipts
    start in Week 6.
- **Importer moved to the top of Your slips** (owner: "make importing slips more clear and obvious to be something users don't
  overlook. Also make it clear 12 screenshots max at time"). It was a card of its own under Bankroll, two phone screens down. Now a
  dashed panel right under the Your slips heading (the first card), titled "Import your FanDuel bets", with Choose screenshots and
  Paste side by side and "Up to 12 screenshots at a time." in bold under them - all on the first phone screen. The queue says
  "N of 12 screenshots in this batch" and stops offering Add another at twelve. The empty list leads with an Import FanDuel
  screenshots button that opens the picker (`[data-impgo]`). Menu: Betting > Import FanDuel slips (/me/#import; the link opens Your
  slips if it was folded). The element id is still `import`; it is no longer a `.card` (me_hub's "slips come first" still holds).
  Also: "1 leg" instead of "1 legs" on a slip row. tests/import_batch.py is 72 checks.
- **Weather feed, with the owner's yes** ("Please fix the weather feed"): .github/feeds.py on main (commit 5a97e0e8) reads the
  kickoffs the hourly rebuild publishes in the builder's data (`_site_kickoffs`, from the checkout) and uses them for the forecast
  hour when they differ from nflverse's by 20 minutes to 2 days for the same week and home / away pair (`_kick`). First run 7:50 AM:
  "weather hour from the site's board: JAX @ NYG Sun 18:00 UTC -> Sun 21:25 UTC" and "PIT @ PHI Sun 21:25 UTC -> Sun 18:00 UTC";
  JAX-NYG went from 65F, no rain to 58F, 26% rain (still LOW). The check script is /tmp-only: extract the two functions from
  feeds.py and run them against the clone's board and the mirror's games.csv (8 checks) - worth keeping if this is touched again.
- **Sunday Slate:** the owner's answer on the three legs that miss the matchup rule is "Leave as posted".
- **Daily Sweep 11/22:** none drafted (one leg in the price range had the model above FanDuel). Asked at 7:35 AM, the owner got two
  options: Cook TD + Nix 200+ pass + G. Wilson 60+ rec (about +308, every leg passes all four checks, model 22% vs 24.5% implied) or
  Allen 2+ pass TDs in place of Wilson (about +328, model 26% vs 23%, against Sweep says "go to the ground"), or skip.
  The four-check scripts are in the repo now: research/slipcheck/statcheck.py (yardage and catch legs) and tdcheck.py (TD legs).
- **Daily Sweep 11/22 posted: "Let Him Cook", +308** (owner 10:14 AM: "Option 1 for the daily sweep"). PROMO row 64, w11-7: Cook
  anytime TD -185, Nix 200+ pass yds -172, G. Wilson 60+ rec yds -148; three games, so +308 is the leg prices multiplied (6:34 AM
  pull; the 10:12 price check showed no moves; FanDuel's slip price not read). Published 10:29 AM, before the noon kickoff.
- **A wrong "passes matchup", caught after posting.** The owner was told every leg passed the matchup rule. For Cook that came from
  tdcheck.py's own rank, which counted EVERY touchdown by the position against the defense: Miami had allowed 9 TDs to backs (10th
  most), but 4 were catches; against rushing TDs by backs it was 25th on the season (13th last three), and all nine of Cook's TDs
  were runs. The site's card printed "MIA #25 vs RB TDs" on the slip I had just called a clean matchup. Told the owner at 10:32 AM,
  with the offer to swap before kickoff. **Both check scripts now take the matchup verdict from the board's own rank for the leg's
  role (`dr` = [season, last 3], 1 = allows the most) and print their own rank beside it.** On that measure Cook, Emmett Johnson
  (ARI #22) and McCaffrey (MIN #20) fail matchup among the day's posted TD legs. Rule for next time: when a script and the board
  disagree about a matchup, the board's number is what the public sees - check it before calling a leg clean.
- **tests/today_hunch.py serves its own pages now.** It expected a server already up on :8802; in the pre-publish set that had been a
  server left running on the working tree's site, so when the set ran on a COPY of the tree this one test was looking at the wrong
  build, and once that server stopped it could only fail (connection refused, 8:20 AM). Ten other tests outside the pre-publish set
  still take BASE the same way (beat_leagues, deepdive_pages, home_compact, pairs_page, risk_notout, menu_ask, survivor_plan,
  simple_view, slip_verdict, sweep_hero) - start a server for them, or give them the same few lines, before trusting a result.

## 11/22 11:40 AM-12:20 PM CT: the buttons on a Social slip card (owner 11:40 AM, with a phone screenshot of his own post)
Owner: "Make these buttons on the slip on social just look a little better. They look like they're onto of each other and can be organized better".
What was wrong: every action of a card sat in one wrapping row (social.py `.post .pf`, a flex row with 8px gaps), so on a phone the six
controls broke into ragged lines of different widths, 38px tall, in the body font: Tail on FanDuel + Save slip, then Load into my slip +
Delete + Open slip, then the kickoff on a line of its own.
What it is now (social.py card(): `tailB fdB saveB loadB modB stS`, then three rows inside `.pf`):
- `.pa` row 1: **Tail on FanDuel**, the one filled button, the full width of the card. On somebody else's slip **I'm tailing** sits
  beside it (`.pa.two`, 1.55fr / 1fr). With no FanDuel link, I'm tailing takes the row.
- `.pa` row 2: **Save slip** and **Load into my slip**, two equal buttons.
- `.pm` last line, under a hairline: the kickoff / "Live - 1/3 hit" / Cashed / Busted on the left; Delete or Report, then **Open slip**, on
  the right, as quiet text links (40px tall to tap, 18px apart). Delete still asks first ("Delete? tap again"); on a phone that longer
  text takes the line's second row for its three seconds.
- A row with nothing in it is not written (a live slip has no Save / Load; a settled slip has only the last line).
- Buttons wear the site's control face (the `.bsbtn` look: Barlow Condensed, 14.5px, 8px corners, 1.5px outline), 42px tall (46 on a
  phone after the 1.1x zoom). A pressed button (Tailing, Saved) wears the reaction pills' pressed look - ink outline and a light tint -
  so the blue button stays the only filled one.
- Desktop (761px+): the buttons keep a button's width (150px min) and share one row; the last line is the same.
- Smallest phones (320px): "Load into my slip" takes two lines and the last line takes two rows; nothing collides.
Nothing about what a button does changed: same `data-*` hooks, same handlers.
Test: tests/social_card.py (149 checks: 390x844 light and dark, desktop, 320px; my slip, their slip, no FanDuel link, live, cashed,
busted, and Delete after its first tap). It is in tests/prepublish.sh.

## 11/22 11:42 AM-1:00 PM CT: Stock Market, more to look at (owner 11:42 AM: "Anything else you can do to the stock market page to make it a little more interesting? Added stats?")
Three additions to /stocks/ (build_stocks.py; its header comment has the rules). Nothing here changes a projection or a list.
1. **Market movers**: a row of cards under the search box, each the leader in one count among players who could make a list (played one of
   their team's last two games, not out or doubtful). Biggest riser, Biggest faller, Breakout (the biggest riser whose earlier average was
   under the mark a riser has to reach), Season high (the best latest game that was also his best of four or more), Top-12 streak, Most
   top-12 weeks, Highest floor (the best worst game of a starter with 6+ games), On the climb (most games running with more points than the
   game before). A swipe row on a phone (two cards and the edge of a third), four to a row on a wide screen. A card nobody qualifies for is
   left out. A tap opens that player wherever his tile is: his list, the Falling list (the switch moves), or a search for his name.
   The cards hide while a search is on.
2. **The numbers at the top of a player's box**: Rank now (his last-3 average among players at his position who played lately; "was" is his
   earlier average among the same players), Season (points a game and his rank among players with 4+ games), Top-12 weeks (and the run, or
   the top-24 count for a back or receiver), then his season's range as a bar: low and high with their weeks, a tick at his average and a
   dot at his last game, and one line saying so in words ("Last game: 23.9 in Week 10. Average: 15.6. Dropped in 2 straight games.").
   Ranks count the players on the page; the first player without a page is 72nd at his position, so the ranks people look at are exact.
3. **Rates**, graphable like every other stat: yards per attempt and completion rate (quarterbacks), yards per carry (backs), yards per
   target and catch rate (receivers and tight ends). An average over several games is total over total, never the average of the games'
   own rates; a game with too few chances (under 10 attempts, 5 carries, 3 targets) is left off the graph and the graph says how many.
New data column: `fr`, where each game finished at his position that week among EVERY player, pages or not (a week still being played
has none). That is what "top-12 week" counts. It is the one number the test cannot redo from the page alone; it checks the finishes stay
in step with the shipped scores and that a no-page player moves a top-24 finish by at most a place or two (2 at most today).
The subtitle is one sentence shorter so the first list still starts on the first phone screen (593px down of 844).
Test: tests/stocks_page.py, 135 checks (was 105): every card, every number in a box (five kinds of player), a rate's tile and graph, and a
tap on each of the eight cards are redone from the game logs the page ships.
Ideas held back, not built: a volume strip under the fantasy-points graph (touches by game, the way a price chart carries volume);
team "sectors" (which offenses are heating up); a watch list.

## 11/22 12:15 PM CT: a page test that failed on the clock (tests/new_markets.py)
The full set for the Social buttons ran 46 of 47: new_markets stopped with "Cannot read properties of null (reading 'click')". It opens a
game's Player legs for the first quarterback on the board, and a game that has kicked off has no such button; the first quarterback was in
a noon game and the run was at 12:15 PM on a Sunday. The same build passed once the test took a quarterback whose game is at least 15
minutes away (and it now says so in words when every game has kicked off, instead of failing).
Rule for page tests: a test that opens a game, or needs a leg that can still be bet, must pick one whose kickoff is still to come - the
board keeps started games' legs in its data but the pages close them. A failure in the set on a Sunday afternoon is worth one rerun of
that test alone before it is read as a regression.
Both publishes today: Social buttons 12:31 PM CT (site 0bcdb176), Stock Market additions 1:09 PM CT (site bace1169). MASTER rows 648, 649.

## 11/22 3:30-5:00 PM CT: other sports begin - the NBA preview page, /nba/ (owner 3:27 PM)

Owner: "Let's start adding nba, college football, and epl. I want each sport to basically look exactly like everything we've built
for NFL." His answers the same hour: prices - "I will upgrade but start without prices"; the data jobs - "Yes add them"; college
football - "Post season game lines". Order agreed in chat: NBA, then EPL, then college football (title games, bowls, playoff: game
lines only - Tennessee bans college player props). Each sport goes up first at its own address, NOT in the menu, for him to look at.
New sports' numbers start **tracked, not a lead**: nothing is a pick until it has been graded.

**How the data gets to the page**

1. `feeds-sports` workflow on main (`.github/workflows/feeds-sports.yml`, every 15 minutes at :04 :19 :34 :49, reads no secrets):
   `.github/feeds_sports.py` mirrors ESPN and the FPL feed to the orphan branch `feeds-sports`:
   `nba/scoreboard.json` (yesterday to tomorrow), `nba/injuries.json`, `nba/box-<id>.json` (finals kept from run to run),
   `epl/scoreboard.json`, `epl/lineups.json`, `epl/fpl.json`, `cfb/scoreboard.json` (two days back, sixteen ahead, FBS), `meta.json`.
   ESPN refuses a date range on these scoreboards (HTTP 400), so each is fetched one day at a time after two tries that fail.
2. The same job checks out `gen-overrides`, installs pandas/numpy/scipy and runs `python3 -m sports.nba.publish`: the NBA model
   (`sports/`, the 11/15 groundwork brought over from the `multisport` branch) writes **`nba/board.json`** to the same branch.
   If the model step fails the job keeps the last board and prints a warning.
3. The hourly site build (reprice.py BUILD: "nba boards (preview)", soft) runs `build_nba.py {clone}`: it reads
   `origin/feeds-sports:nba/board.json` through the clone with git and writes `out/nba-boards.html` in pure Python - the reprice job
   needs no pandas. `build_site.py` places it at `/nba/` with `board.json` and `sig.json` beside it.

**Publishing.** A full publish carries `/nba/` like any page. On an hour when fewer than 3 NFL prices moved, the build still checks
`reprice.nba_changed(clone)` (the build's `out/nba_sig.json` against the live `nba/sig.json`: the day, each game's state and posted
line, who is out, each player's points to the whole number) and, if it changed, `reprice.copy_only(clone, ["nba"])` replaces `/nba/`
alone and adds only the `/s/` files that page links and the live site lacks. Nothing else is touched, nothing is pruned.

**The board file** (`sports/nba/publish.py`, `FORMAT = 2`; `build_nba.py` has the same number and refuses any other):
day = the Central date four hours ago, or the next day with games; per game the model's points for each team, tip time, ESPN's posted
line with the book named; per team who is out (ESPN's report: Out and Doubtful are out, Questionable / Probable / Day-to-day stay in
and are tagged), who is back (played 3 of the previous 9 games at 15+ minutes, sat out the last one, not listed out), what the
opponent allows to guards / forwards / centers (rank of 30); per player minutes, projections for points, rebounds, assists and
threes, season and last-10 averages, a ladder of chances, warnings, his last five games.

**Which boards are drawn** (`build_nba.usable`): the right format, at least one game, and not for a day already over. The feed job
keeps its last good board when a run fails, so an old one can sit on the branch; the build then writes no page and removes the three
files it would have written. Because a page already live stays until the next publish, the page also checks its own date in the
browser and shows "This board is for Sun 11/22. A newer one is not up yet..." above the cards when it is read on a later day.
`python3 build_nba.py --board FILE` draws any board file whatever its day (tests, local work).

**The page** wears the NFL boards' own stylesheet (the `<style>` of template.html, read at build time) and the same markup
(section.card, header.hd, div.ginfo, .vbtns, ul.col, li.pl > button.prow + div.pdetail, span.sc chips). New things are `.nb*`
classes in `NB_CSS` on the site's colour variables, and a small script `NB_JS` (template.html's own script is not loaded: it reads
NFL data). Scorecards first; two buttons a card, Projections and Who's out; tap a player for his four stat chips (coloured by what
the opponent allows to his position), the chance of each line, his last five games; a Slate card (tonight's games, top projected
scorers, whose minutes go up); an NFL | NBA switch beside "How to read the board"; a dashed "NBA preview" note. No FanDuel prices,
no edges, no best parlay, no betslip buttons, no picks, and the page says so. Not in the menu, not in the sitemap.

**Tests** (both in tests/prepublish.sh):
- `tests/nba_board.py` (port 8882): the publish rule on made-up folders; the stale-board rule; then the page redone from the
  `board.json` it ships - every score, line, out, back, player row, chip, chance and last game - at 390x844 light and dark and on a
  desktop, plus the old-board note with the clock moved three days on. With no /nba/ page in the build it says so and passes.
- `tests/header_scroll.py` (port 8883): see the next section.

**Not built yet:** NBA prices (the owner will upgrade The Odds API plan; `sports/snapshot_prices.py` is a draft that has never run
live), nightly grading of the projections, NBA Stock Market / player pages / Today / Builder / Live, a sport switch on the NFL pages
(only after he approves the preview), EPL pages, college football postseason game lines. The hourly workflow's own browser check does
not open /nba/ (that list lives in the NFL job on main and was left alone).

**When the job runs.** GitHub's own schedule cannot be trusted in this repo (see "GitHub's own schedule cannot be trusted here", 11/16):
in the job's first hour its `schedule:` did not fire once. The other jobs are started by the database timer (sql/github_timers.sql),
which is the owner's to run. So that nothing waits on him, `feeds-sports.yml` also has
`workflow_run: {workflows: [sheet-mirror, price-moves], types: [completed]}`: it starts whenever one of those two timer-started jobs
finishes - about :07, :12, :37 and :42 every hour, seen working from 22:37 UTC on 11/22. It reads nothing from them and changes
nothing in them. By hand: `gh api repos/joeymccarrick1/betsweep-site/actions/workflows/feeds-sports.yml/dispatches -X POST -f ref=main`.
If the job ever needs its own exact times, add a row to sql/github_timers.sql and ask the owner to run the file again.

## 11/22 4:15 PM CT: the page header flickered on a desktop (found by the NBA page's test, fixed for every page)

On every page with the big masthead (Boards, Builder, Live, Trade, Season, now /nba/) the header keeps its place at the top on a
desktop and gets shorter once you scroll down (`body.bs-scrolled`, build_site.py). The browser answers a change of height above the
reader by moving the scroll position to hold his place (scroll anchoring); the scroll handler read that move as "he scrolled back
up" and reopened the header; the browser moved the page again. Measured on the live copy at 1280x900: after a mouse wheel the header
changed 9 or 10 times before it settled; after a jump made by a script (`scrollTo`, `scrollIntoView`) it changed about 60 times a
second and never stopped, and nothing on the page could be clicked. Jumps to a game from a chip were not affected (landOnHash sets
`lastY` itself), and phones were not affected (there the title scrolls away and only the chip row sticks).

Fix (build_site.py, the site-wide script): after the header changes, the scroll events of the next quarter second only record where
the page is; they cannot change the header back. One change per scroll, and the reader's place does not move.

`tests/header_scroll.py`: on each of those pages, desktop and phone - scroll down to 200, 460 and 900 and a little back up from each,
three notches of a mouse wheel, and an element that scrolls itself into view from above and from below; the header may change once
per scroll and the page must come to rest. 44 of 44 on the fixed build; against the live copy before the fix it failed on every
desktop page (75 changes in the second it watched).

## 11/22 4:25-5:15 PM CT: a posted slip lost its kickoff once its games started (found by the full set, fixed)

**What was wrong (live, every game day until now).** build_promo.py took a slip's first and last kickoff only from the legs still on
FanDuel's board, and FanDuel takes a game's player markets down at kickoff (the 4:20 PM build: 812 legs gone, only game lines left for
the ten games under way or final). So:
- 1:22-3:05 PM: every Week 11 slip's "first kickoff" was the 3:05 PM window, and the cards on Today read **Pregame** with early legs in play.
- From 4:22 PM: Best TDs and the Daily Sweep had no kickoff at all, the other two had Sunday night's, and all four read Pregame with
  seven games final. A card with no kickoff can never leave Pregame and is never put away.
- The Daily Sweep finds its day by its first kickoff (sweep.py `day_of`), so once its games started it was drawn as an ordinary
  "Side action" card, not as the Sweep.
(Seen in the published history: `git log -- index.html` on main, the promo cards' `data-first-ko`.)

**Fix.** `build_promo.kickoff_of(who)`: a leg that is off the board gets the kickoff of the game its player is in - his team from the
projection tabs (in/proj_qb|rb|wr|te.json, there all week), the game from builder_data.json, which keeps every game of the week.
"A or B" and "A / B" legs use either name. Only `ko` and `kick` are filled in: no price and no game id, so to every check and every
price the leg is still "not on the board". A player on a bye, a name the tabs do not have, or a game line FanDuel no longer lists
gets nothing rather than a guess.

**Tests.** `tests/promo_kickoff.py` (new, no browser): the function on made-up tabs and games, compiled from build_promo.py's own
text (the script builds when it loads, so it cannot be imported); then the slips this tree built - every leg that can be placed has
its game's kickoff, on the board or off it, and each slip's first and last kickoff are the earliest and latest of ALL its legs.
`tests/promo_clock.py` now also requires every ungraded slip on the page to carry its kickoff times, and checks "an hour before the
first kickoff" card by card against the label each card was built with (it was all-or-nothing, and wrong for a page with slips in
play beside a Sunday-night slip).

## 11/22 4:45 PM CT: two Stock Market checks that failed on the clock (tests/stocks_page.py), not on the page

The 4:20 PM full set ran with seven games final and three under way, and two checks that passed at 1 PM failed:
- "'This week' gives N players a projection" wanted at least 100 and found 87. A player whose game is played gets a line about that
  game, not a projection, so the count falls all Sunday. The check now redoes the page's own rule: a game still to come, not out or
  doubtful, and Start / Sit lists him active with points - every such player must have a projection, and nobody whose game is played
  or who is off may have one. (At 4:20 PM: 106 with a game to come, 87 due, 87 shown.)
- "the same numbers hold for every kind of player": Kenneth Walker III's season average is 24.55; the page (JavaScript) showed 24.5
  and the test (Python) 24.6. `same()` allowed 0.051, which lets nothing through at one decimal. It now allows one unit of the last
  digit for numbers with decimals and nothing for whole numbers (ranks, counts, weeks).
Rule kept from this morning: a Sunday-afternoon failure gets looked at before it is called a regression - one of these three was a
real defect (the kickoffs, above), two were the tests.

**The gate on ./site** said HOLD in that set for /season/ and /receipts/week9|10/ ("404 /s/tpl-....css"). Those are the live site's
frozen pages, copied into ./site without the old stylesheet files the live site still holds; the template's stylesheet hash has
moved on since they were made. It is not a fault of the build: the gate that counts is the one on a copy of the live clone
(top of tests/prepublish.sh), where those files exist.

## 11/22 5:43 PM CT: the NBA preview does not claim a nightly grading that is not built

The note at the top of /nba/ first said every projection "is being graded". The model has been graded in a walk-forward test (the
stamp at the foot of the page gives the result), but grading what the page shows, night by night, is not built. The note now reads
"Nothing here is a pick: the projections have to be graded against results first", and tests/nba_board.py fails if "being graded"
comes back before the grader exists.

**The grader is the next NBA step** (it is what makes "tracked, not a lead" real):
- lock each game's projections at tip - the last board built before the tip, from `prev/` in the feeds-sports job;
- grade them the next morning from the mirrored box scores (`nba/box-<id>.json`): model against the player's season average, by
  stat, and the chance ladders against how often each line was reached;
- keep a running record on the feeds-sports branch (the job must carry it forward each run: the branch is rebuilt from nothing).
Tonight's boards are not lost: every board that was published is in main's history (`git log -- nba/board.json`).

State at 5:45 PM: site faefad74 (the page, the header fix, the kickoff fix), generators d53ac454, MASTER rows 651-654.

## 11/22 7:15-8:15 PM CT: the NBA nightly grader (owner 7:14 PM: "Alright get to what's next!")

What "tracked, not a lead" means for the NBA board, running since the 7:37 PM run of the feeds-sports job on 11/22.

**Where it runs.** Inside `python3 -m sports.nba.publish` (the model step of feeds-sports), right after the board is written:
`sports/nba/grade.py run()`. Plain Python, no pandas. A failure in it is printed and skipped - the board is still written and the
grading files stay as the last run left them.

**Lock.** Once a game's tip has passed, its players' numbers are copied from the LAST board built BEFORE the tip into
`nba/locks/<day>.json` and never touched again: model minutes and the four projections, season averages, the chance ladders, the
game's model score and posted line, which board it came from and how many minutes before the tip that board was built. The boards
in reach are the feed's own previous board (`prev/nba/board.json`, at most half an hour old) and the one the site has published
(`nba/board.json` in the main checkout). If neither was built before the tip the game is marked **missed** with the reason and
is never graded: a number written down after the ball went up is not a projection.

**Grade.** When the mirrored box score of a locked game is final (`nba/box-<id>.json`, `done` and `state == "post"`):
- model and season average are each compared with the result, on the same player-stats (a stat counts only when the lock has
  both numbers), for points, rebounds, assists and threes; minutes are graded for everyone who played;
- every rung of every chance ladder goes into the band of the chance it was given (under 20%, 20-40, 40-60, 60-80, 80 and up)
  with whether the player reached it;
- a locked player who did not play is counted on his own line (`dnp`), not in the averages.

**Record.** `nba/record.json`: one row of sums a night (`nights`), `total` = the sum of the rows, the ids graded and missed in
the last two weeks, how many locked games are waiting. `nba/graded-<day>.json`: the last four nights player by player (model,
season average, result). `grade.summary(record)` turns the sums into mean misses for the page.

**Staying alive on a branch that is rebuilt every run.** `.github/feeds_sports.py carry()` (main) copies `nba/locks/*.json`,
`nba/record.json` and `nba/graded-*.json` from the last run into the new one FIRST, before any fetch or the model step can fail.
Files are written whole or not at all (`save()`), and a record that cannot be read is left exactly as it is and nothing is graded
into a new one. The page build also ships the record at `/nba/record.json`, so every change of it is in main's history.

**Tonight (11/22), started by hand.** The grader went live at about 7:35 PM, after most tips. Tonight's lock file was built with
the same `lock()` from the boards the site had already published: the three 6:00 PM games from the board built 5:36 PM (published
5:43 PM), IND-NY from the board built 6:42 PM (published 6:59 PM). DET-ATL (2:30 PM) and OKC-MIA (5:00 PM) tipped before the first
board existed and are missed. BOS-GS (7:30 PM) was left for the job. The file's `note` says all this.

**On the page** (`build_nba.record_block`): nothing while no record is in reach; "Grading has started... N games locked and
waiting" while nothing is graded; then a closed strip "Graded so far - N games, M player-games, points off by X (season average
Y)" that opens to the four stats (model beside season average, the closer one named), minutes, did-not-play, missed games, the
chance table and the last five nights. Under 30 games it says "Early days... too few to judge a model by". The preview note says
"locked at tip and graded against the box score first" only when the record is in reach. The record's size is in the page's
signature, so a newly graded game is enough for the NBA-only publish.

**Tests.** `tests/nba_grade.py` (27 checks, made-up data, in the pre-publish set). `tests/nba_board.py` checks the block in its
three states from the builder and against the `record.json` the page ships.

**Still to do for grading:** a results page (last night player by player from `graded-<day>.json`); grading the game totals and
margins against the posted line; a by-position and by-minutes-change breakdown (who is out is the model's lead signal - is that
where it wins?); price snapshots once the Odds API plan is upgraded, so chances can be graded against prices, not only results.

## 11/22 7:40-9:00 PM CT: the NBA Stock Market, /nba/stocks/ (a preview beside /nba/)

Next on the owner's list after the grader ("then NBA Stock Market and Today"). The NFL Stock Market's question - who is up and who
is down on his recent games - asked of NBA games instead of weeks, in the NFL page's own stylesheet.

**The numbers** (`sports/nba/stocks.py`, pandas, inside the feeds-sports job after the board and the grading; writes
`nba/stocks.json` on the feeds-sports branch; if it fails the last run's file is kept):
- fantasy points = FanDuel's NBA scoring: points 1, rebounds 1.2, assists 1.5, steals 3, blocks 3, turnovers -1;
- recent = his last 5 games played; before = the up-to-10 played before those (at least 3); move = recent average - before;
- **rising** = up 6.0 or more AND 22+ a game over the recent five; **falling** = down 6.0 or more AND 22+ before;
  6.0 because five games against ten is noisy (a starter swings 9-10 fantasy points game to game): at 4.0 a quarter of the league
  was "rising" on 11/22, at 6.0 it was 48 of 279, two thirds of them with minutes up by 2+;
- listed: 8+ games played this season and a rotation role (15+ minutes a game, or 18+ over the recent five);
- per player: season / recent / before averages for fantasy points and minutes, the seven stats (season and recent), how many of
  his team's last five he sat out, and his last 15 listings game by game (a did-not-play row keeps its reason).

**The page** (`build_nba_stocks.py`, plain Python, reprice.py BUILD "nba stocks (preview)", before the boards step):
reads `nba/stocks.json` and tonight's board through the clone. Styles: `account._base_css()` (fonts, theme colours) + the NFL page's
`CSS = """..."""` block read out of build_stocks.py's text (that script builds when it loads, so it is not imported) + build_nba's
`NB_CSS` + a few `.nsk*` rules. Markup is the NFL page's: `.skm`, search box, six mover cards (biggest riser, biggest faller,
hottest, best game, minutes up, minutes down), Rising / Falling, G F C jumps, tiles with the two-stroke sparkline (first 8 a
position, "Show all N"), and a player's panel under his row: three key numbers, "What moved" (fantasy points and minutes, in
sentences), "His next game" (from tonight's board: where and when, the model's numbers, or listed out / team off / not in the
rotation), seven stat tiles (recent beside season), and his games newest first with fantasy points in the first number column.
Search finds any listed player by name, team name or team letters. Its own small script (`NSK_JS`); the NFL page's script is not
used. A stocks file in another shape, with under 50 players, or whose games stop more than five days back is not drawn.

`build_site.py` places it at `/nba/stocks/` with `stocks.json` (the stocks numbers, which board was used, the movers) - only beside
the boards page, and `/nba/` is rebuilt whole each time. Both NBA pages now carry a bar: NFL | NBA, Boards | Stocks, and on the boards
page a "?" for "How to read the board" (words on a wide screen). The stocks day and its rising / falling counts are in the NBA
signature, so a new day of games publishes `/nba/` on its own.

**Tests:** `tests/nba_stocks.py` (port 8884, 56 checks): the builder's rules on made-up data; then the page redone from the file it
ships - every tile of every position in both modes, the movers, a panel field by field, Show all, Falling, mover cards, search - phone
light and dark and desktop. `tests/nba_board.py` checks the new bar.

**Not yet:** a graph in the panel like the NFL's, per-stat graphs, a "this week's schedule" line (games in the next 7 days - the
thing fantasy players set line-ups by), rank at position, and anything priced.

## 11/22 8:45 PM CT: where the NBA stands, and what is next

**Live (previews, not in the menu or sitemap):** `/nba/` (boards + the grading record) and `/nba/stocks/` (Stock Market). Site
76c2cba7, generators 4ad66274 (+ this note), data job on main 521dd415. Full set 52 of 52 at 8:11 PM; gate on a copy of the live
site 551 pages, 0 problems.

**First real grading.** Published 8:44 PM with 2 games / 39 player-games (points 4.5 for the model and 4.5 for a season average);
by the 8:42 PM job run 3 games / 56 player-games: points 5.22 vs 5.56, rebounds 1.91 vs 2.02, assists 1.47 vs 1.54, threes 1.19 vs
1.25, minutes off by 4.71 (DEN-CHI went to overtime, 151-145). ORL-WSH was re-graded by hand from the branch's lock and box score:
every result equals the box score, rows identical to `graded-2026-11-22.json`. Three games is nothing to judge by.

**MASTER log:** rows 676 (grader) and 677 (Stock Market, first results). The sheet's log now has two writers' blocks back to
back, so `append_values` on A1 lands after the scheduled sessions' rows; last row 677.

**Sunday-night tests.** Two more tests assumed a game still to kick off (page_tight: two games with player props; social_feed: a
saved slip stays "open" after its player's real game is final). Fixed in the tests; with promo_clock and stocks_page from the
afternoon that is four clock-dependent tests found in one Sunday. A full set run between the late kickoffs and Tuesday is the one
that finds these.

**Decisions taken without asking, to tell the owner:** NBA Today is held until prices are in - without picks it would repeat the
boards' Slate card. Order from here: Premier League boards (sports/epl has the team model - goal rates, home/draw/away, totals,
both-to-score - and player chances; the feed already mirrors fixtures, line-ups and the FPL availability list), then college
postseason game lines.

**Open on the NBA side:** the hourly build is every 3 hours on Tue/Wed/Fri/Sat (offered to the owner, a job change needs his
yes); grading game totals and margins against the posted line; a results page from `graded-<day>.json`; price snapshots after the
Odds API upgrade.

## 11/22 9:35 PM CT: on NBA nights the site rebuilds every hour (owner 9:32 PM: "On nba nights it should refresh hourly")

**What was wrong.** The site is rebuilt by the owner's database timer: every hour on Thu/Sun/Mon, and only at 6:20 and 9:20 AM,
12:20, 3:20, 6:20 and 9:20 PM Central on the other days. So on a Tuesday, Wednesday, Friday or Saturday the NBA boards, the record
and the Stock Market were up to three hours behind the feed.

**The fix needs no new timer and no new SQL.** The feeds-sports job already runs about four times an hour (it is started when
sheet-mirror and price-moves finish, about :07, :12, :37 and :42). Its last step now asks GitHub for a site rebuild when one is due:
`python3 .github/feeds_sports.py --rebuild`, on main (fb044c7b). The rebuild it asks for is the ordinary one with `publish=changed`,
so nothing goes out unless three prices moved or a preview folder's signature changed - on a quiet NFL day that is /nba/ alone.

**When a rebuild is due** (`rebuild_due(now, board, record, runs)`, every line has a self-test case):
- between noon and midnight Central, and in the second half of the hour (the :20 timer run has had its turn);
- today's NBA board is on the feed branch and has games (an NBA day is the Central date of four hours ago);
- no rebuild is queued or running, and none started in the last 40 minutes;
- not when every game is final, nothing is waiting to be graded, and a rebuild has started since the record was last written.

**What it may touch.** The workflow has `actions: write` beside `contents: write`, and the step uses the run's own token
(`github.token`) to list and start `reprice.yml`. No secret is read. A failure in the step is a warning, never a failed job.

**Checking it.** `python3 .github/feeds_sports.py --selftest` (16 checks); `--rebuild --dry` prints the decision and starts
nothing; `--rebuild --force` starts one whatever the clock says. In the job's log the line begins `nba rebuild:`. Sunday night it
read "not asked for - a rebuild started 19 minutes ago", which is right on a timer hour. **The first real one is due on an hour the
timer skips: Tuesday 11/24, about 12:38 PM Central.** Look for a `workflow_dispatch` run of the hourly job at that time.

**Known edge.** The window closes at midnight Central, so a West-coast game that ends after it is graded by the job but reaches
the site with the 6:20 AM run.

**`sports/job.py`** (generators 4142f948) is what the job runs now: `python3 -m sports.job --feeds ../out --out ../out`. It runs
each sport's publisher in turn (`STEPS`: the NBA, then the Premier League), each on its own, so one sport's fault cannot take
another's file with it. A sport whose module is missing is skipped. Only an NBA failure fails the step; any other sport keeps the
file the last run wrote.

## 11/22 9:40-10:30 PM CT: the Premier League preview, /epl/ (owner 9:32 PM: "Get to what's next")

**The board file** - `sports/epl/publish.py` (generators 2d596674), run by `sports/job.py` inside the feeds-sports job, writes
`epl/board.json` on the feed branch (FORMAT 1). First written 9:43 PM: 11 matches (one left over from gameweek 11 and gameweek
12), 356 player rows, 20 clubs, no check notes.

| What | From |
|---|---|
| matches, goals, expected goals, shots, every player's minutes and shots | the public FPL-Elo-Insights data set, cloned shallow in the job (`<data>/fplei`, about 18 MB to fetch) |
| kickoff, venue, score, the posted line, confirmed line-ups | ESPN, from the job's own mirror (`epl/scoreboard.json`, `epl/lineups.json`) |
| injured, suspended, doubtful | the official Fantasy Premier League list (`epl/fpl.json`) |

- **Every fixture is checked against ESPN.** A match ESPN does not list for those two clubs within 36 hours is left off and named
  in the board's `checks`; so is one ESPN calls postponed. ESPN's kickoff is the one shown. Club short names are the Fantasy
  Premier League's; ESPN's differ for two (`ESPN_ABBR`: MUN is MAN, MCI is MNC).
- **The model is the 11/15 groundwork, unchanged** (`sports/epl/model.py`): an attack and a defence factor per club on a blend of
  expected goals and goals -> each side's goal rate -> every score's chance -> home/draw/away, totals, both to score. Players:
  minutes when he starts x per-90 rates x what the opponent allows -> to score, an assist, shots, shots on target.
- **Every player number is "if he starts".** The model does not pick line-ups. A player listed Out or Suspended gets no row.
  Once ESPN posts the eleven, each row carries `xi`: start, bench or no.
- **It is not rebuilt on every run.** A board under 100 minutes old is carried forward (`keep_last`), unless a match on it kicks
  off within 100 minutes or kicked off in the last half hour - that is when the line-ups land. `--always` overrides.
- Local run: `BS_SPORTS_DATA=<folder> python3 -W ignore -m sports.epl.publish --feeds <feed folder> --out <out folder>`.

**The page** - `build_epl.py` reads the board through the clone with git, in plain Python, and writes `out/epl-boards.html`,
`out/epl_board.json` and `out/epl_sig.json`; `build_site.py` places them at `/epl/` (index, `board.json`, `sig.json`), out of the
sitemap and the menu. It borrows the NBA page's rules and script, so it is the NFL boards' look.
- A card a match, home side first. The big numbers are each side's expected goals; under them home / draw / away. Four tiles: over
  2.5 goals, both teams to score, the likeliest score, shots. ESPN's posted line is shown as posted, with the book named.
- Each club's column: what the opponent allows in goals and shots (1 allows the most, as on the NFL cards - the board file ranks
  the best defence 1, the page turns it over), record and form, who is out, who is doubtful, then the players.
- **Regulars first:** in the confirmed eleven, or - before it is posted - three or more starts in the club's last five. Everyone
  else sits under "Others who have played lately". A tap opens a player: to score, an assist, shots, on target, the chance of each
  number of shots, his last five.
- No prices, no edges, no betslip buttons, no picks. The stamp says how thin the test evidence is.
- **When it draws nothing:** no board in reach, another FORMAT, a board more than 26 hours old, or every match kicked off more
  than 6 hours ago. Then the page files are removed from the build; the published folder is left as it was and says it is old.

**The hourly job.** `reprice.py` builds it before the two NBA steps ("epl boards (preview)", soft), so the NBA pages know whether
to show EPL in the sport switch (NFL | NBA | EPL). `PREVIEWS = ("nba", "epl")` and `preview_changed(clone, name)` make the small
publish work for any preview folder: a run where too few prices moved still copies whichever preview folders changed.

**Test:** `tests/epl_board.py` (50 checks, port 8885), in the pre-publish set. It redoes the page from the board file it ships,
at 390x844 light and dark and on a desktop, and checks the board itself, the draw rules and the small publish.
`tests/nba_board.py` follows the three-sport switch.

**Not built yet:** grading (results, totals and player chances against what happened - until then nothing here is a pick),
FanDuel prices (after the Odds API upgrade), a place in the menu and sitemap (the owner's call). Next: college postseason game
lines.

## 11/22 10:25 PM CT: the small publish deleted a data file a cached page still named (found at /epl/'s first publish, fixed)

**What happened.** The 10:22 PM run was the first small (preview-only) publish with `/nba/stocks/` in it. `copy_only` removed the
folder and copied the new one, so the Stock Market's previous `data-<hash>.js` was gone while a copy of the page cached for a few
minutes (GitHub Pages, a phone) still named it: that visitor's page draws nothing until refreshed. The full publish has kept one
earlier data file since 11/15 (owner: "Live page blank"), but looked only at the top of a folder, so a page one folder down was
not covered there either.

**The fix.** `reprice.replace_folder(src, dst)` is now the one way a folder is replaced, for both publishes: the data files the
OUTGOING pages link are kept, beside the pages that link them, exactly one generation back. `tests/nba_board.py` has five more
checks on made-up folders (kept beside the new file; gone one run later; top of a folder and one down; a dropped page folder; a
first copy). On an NBA night the small publish runs every hour, which is why this mattered.

## 11/22 10:35-11:20 PM CT: the Premier League board is graded - lock, grade, record (`sports/epl/grade.py`)

The page went up saying "Nothing here is a pick". This is what has to happen before anything on it is one: the owner's standing
rule is "tracked, not a lead". Same three steps as the NBA's, inside the feeds-sports job on every run, after the board is
written or carried forward (`sports/epl/publish.py main`).

**LOCK.** When a match's kickoff has passed, its numbers - result chances, each side's expected goals, and every player row of
the two clubs - are copied from the LAST BOARD BUILT BEFORE KICKOFF and never touched again (`epl/locks/<kickoff date>.json`).
The board is rebuilt on every run in the 100 minutes before a kickoff, so that board is a few minutes old and carries the
confirmed elevens. Boards in reach: this run's, the feed's from one run earlier, and the one the site has published. None from
before kickoff: the match is MISSED and never graded.

**GRADE, in two parts,** because the two answers arrive at different times.
- **The match**, as soon as ESPN's mirrored fixture list calls it final: home / draw / away, over 2.5, both to score, each
  side's goals. Scored for the model and for **"every match alike"** - the same model given two average sides (the board's
  `base`: about 42 / 28 / 30). It is the low bar: what you would say knowing nothing about the clubs. ESPN's posted line cannot
  be a bar yet: the mirror carries only the favorite's price, not all three. A match ESPN calls postponed or abandoned is set
  aside (`void`), not graded.
- **The players**, when the data set has the match (hours later, sometimes the next day; it is looked for whenever the board is
  rebuilt, at most 100 minutes apart). **Only players who started**, because every player number is "if he starts": chance to
  score, chance of an assist, shots, shots on target, the shot ladders, minutes. Beside each, his own **season average** over the
  same minutes (season totals scaled to one start; none under 270 minutes played). Players who came on or did not play are
  counted, not graded. If the data set's score is not ESPN's, the players are left ungraded and the run's log line says so. A
  match is handed over only when the data set has it finished with at least 20 starters on file.

**RECORD.** `epl/record.json`: one row of sums per gameweek, totals always the sum of the rows, plus `waiting` (locked, no final
yet) and `pwaiting` (final, players still to come). `epl/graded-gwNN.json`: the last four gameweeks match by match and player by
player. Locks are dropped after 10 days. The job copies all of these forward first on every run (main 69baac6d: `GRADING` in
`.github/feeds_sports.py`), because its branch is rebuilt from nothing each time.

**Scores, in plain words.** A "miss score" is the squared gap between the chance given and what happened (0 is perfect; for
home/draw/away it runs 0 to 2). The chance tables put every stated chance in a band and show how often it happened.

**On the page** (`build_epl.record_block`): nothing while there is no record; "Grading has started" with how many matches are
locked and waiting; then a closed strip, "Graded so far - N matches - likeliest result right X of N (the home side every time:
Y)", that opens to the model beside every-match-alike, the chance table, the starters beside their season averages, the
chance-to-score table, what was not graded, the gameweeks. Under 60 matches it says the record is too small to judge by. A
newly graded match changes the page's signature, so the small publish sends it out.

**Tests.** `tests/epl_grade.py` (29 checks, made-up data, every number worked by hand in the test); `tests/epl_board.py` 60 to 64
checks depending on the record's state (all three states were run locally). The job's self-test: 16 of 16.

**A replay used to try the grader on real data, and why it is NOT a record.** Last weekend's nine matches were run through it by
refitting the model without them (`/tmp/epl/replay.py`, scratch). It exercised every path on real shapes - 189 starters graded,
63 who came on, 44 who did not play - but those numbers were made after the matches were played and nothing had been locked.
They are not on the page, not in the record and not in the log as results. **The first real lock is BRE-EVE, Monday 11/23
2:00 PM Central.**

**Also:** a check note said "within a day" where the rule is 36 hours; the note now says a day and a half.

## 11/22 11:05 PM CT: a sixth test that failed on the clock (tests/builder_save_pop.py), not on the page

The full set at 10:46 PM had one failure: the Save-box test wanted a two-leg slip whose second leg came from ANOTHER game. At
9:49 PM Sunday night's game was still open and it passed; by 11:05 PM only Monday night's was, so the slip had one leg and the
"2 legs" checks failed. The page was right (the box opened in the middle and saved the slip). Fixed in the test: the second leg is
another player, from another game while there is one and from the same game when there is not; with no game left to kick off it
says so and passes. Run on the same build: 14 of 14. With new_markets, promo_clock, stocks_page, page_tight and social_feed that is
six clock-dependent tests found on one Sunday; the rule stands - a test that needs an open leg must not assume which games are
still to kick off.

## 11/22 11:45 PM CT: where the Premier League stands, and what is next

**Live (a preview, not in the menu or sitemap):** `/epl/` with the grading note ("Grading has started"). Site afb9eb6d,
generators 2eee0e8f (+ this note), data job on main 69baac6d. The job's 11:37 PM run was the first with the grader: "epl grade:
locked 0, missed 0, graded 0", `epl/record.json` on the feed branch, `base` on the board. Published copy: tests/epl_board.py 60
of 60, tests/nba_board.py 95 of 95. MASTER rows 678 (hourly NBA rebuild), 679 (the page), 680 (the grader).

**To watch on Monday 11/23:** Brentford v Everton kicks off 2:00 PM Central - the first real lock. Expect, in the job's log:
about 2:07 PM "locked 1" (from a board a few minutes old, line-ups in it); about 4:07 PM "graded 1 match(es)"; the players
whenever the data set has the match. On the page: "1 match is locked and waiting" from the 2:20 PM build, "Graded so far - 1
match" from 4:20 PM. A "missed 1" there would mean no board from before kickoff was in reach - look at why before the weekend.

**Not done:** Tuesday 11/24 about 12:38 PM is still the first hour the NBA-night rebuild should be asked for by the job (see
the 9:35 PM note). College postseason game lines are next; nothing to show until the conference title games are set (12/4-5).
Premier League later: FanDuel prices after the Odds API upgrade, then the posted line as the bar to beat instead of "every
match alike"; a results page from `graded-gwNN.json`.

**A mistake of mine, for whoever works here next.** While simulating the job I ran the model from a symlinked folder, so
`../out` resolved beside the repos, to `/home/claude/work/out` - an existing scratch folder of earlier deliverables (a
multi-sport plan document, screenshots, two SQL drafts that are also in `sql/`). I took it for a folder the simulation had made
and removed it. Nothing in the repos, the site, the sheet or `owner_send/` was touched, and the owner has the copies that were
sent to him. Two rules from it: simulate with absolute paths in a folder made for the purpose (`/tmp/epl/job`), and look inside
a folder before removing it.

## 11/23 1:10-1:25 AM CT: a background for each sport (owner: court lines for the NBA, ball and goal for soccer)

Owner 1:10 AM: "On the nfl backgrounds we have xs and os. On the nba backgrounds can we have courtlines and basketball themed
backgrounds. Epl can we have soccer ball and goal. Maybe other soccer related things."

- **Where the texture lives.** `template.html` defines `--plays` (the chalk Xs and Os, a 360 x 130 tile) three times - dark,
  light by the system's choice, light by the visitor's - and draws it across every card head (`.hd`).
- **A sport sets its own tile** with `build_nba.plays_css(svg)`, which writes the same three rules after the template's, so each
  theme gets the right ink (`INK` in the drawing is the stroke). The tile keeps the NFL's size, stroke weight and 16% opacity.
- **NBA (`build_nba.COURT`)**: one end of the court from above (baseline, lane with hash marks, free-throw circle, three-point
  arc, backboard and rim), a ball on a dashed arc toward a hoop and net, the centre circle on the half-court line, a second ball
  off a bounce. On `/nba/`; the Stock Market page has no card heads, as the NFL's has none.
- **Soccer (`build_epl.PITCH`)**: a goal with its net, a ball on a dashed line toward it, the centre circle and spot, a corner arc
  with its flag, the penalty area with its arc and spot. One tile for every soccer league.
- **College football** keeps the NFL's Xs and Os.
- Every mark sits inside the tile, so it repeats without a seam. Tests: `tests/nba_board.py` and `tests/epl_board.py` check the
  card heads wear their sport's tile in each theme's ink and not another sport's.

## 11/23 1:25-2:10 AM CT: college football postseason game lines, /cfb/ (a preview), and one sport switch for every page

Owner 11/22: college football means "Post season game lines". 11/23 1:10 AM: "get to work on the next thing which I suppose is
college football". Game lines only: Tennessee does not allow bets on individual college athletes.

**The line leads, on the evidence** (`sports/backtests/RESULTS.md`, 2026, 751 games): DraftKings' spread missed the final margin
by 11.89 points on average and our rating by 13.29; taking the rating's side against the spread went 352-389. So a card's big
numbers are what the posted spread and total imply each side scores, and our rating sits beside the line as a second opinion that
is tracked. The page says so in its note and prints those numbers in its stamp. With no line posted yet the score is our rating's,
marked as ours.

**The board file** - `sports/cfb/publish.py`, run by `sports/job.py` in the feeds-sports job, writes `cfb/board.json` (FORMAT 1).
- Games: the ones ESPN marks postseason or names as a championship, bowl or playoff game. A game with a side not decided is
  listed apart (`tbd`) by name, date and site, with the side that is known.
- The line, kickoff, site, ranks, records: the job's own ESPN mirror (`cfb/scoreboard.json`). **The mirrored spread is the home
  side's: minus means the home side is favored.** Implied score: home = (total - spread) / 2, away = (total + spread) / 2.
- Every final this season: sportsdataverse's public ESPN schedule file (`cfb_schedule_<season>.csv`, 130 KB, fetched on every
  run with curl; through Saturday's games by Sunday night), plus any final the mirror has that the file does not.
- Our rating: `sports/cfb/model.py`, unchanged from the 11/15 groundwork (the schedule-adjusted grid on points). A team with
  fewer than six games is rated as an average lower-division side and the board says so. The home edge is not given at a
  neutral site.
- First run on real data (1:28 AM): 3 title games with both teams known (2 with a line: Boise State -15.5 / 57.5 and Miami
  -2.5 / 56.5), 7 still to be decided, 822 finals through 11/22, 138 teams rated.

**The page** - `build_cfb.py` -> `/cfb/` (index, `board.json`, `sig.json`), out of the menu and sitemap. Visiting side first, as
on the NFL boards. Tiles: Spread, Total, Our rating, Our total; a sentence on how far the rating sits from the line (3 points on
the spread, 4 on the total before it is called apart) that always ends "tracked, not a pick". "How they got here" opens the two
teams: record, points scored and allowed, schedule-adjusted offense and defense ranks, last five. The Slate card lists the games
and the title games whose teams are not set. Background: the NFL's Xs and Os.

**One sport switch** - `sport_nav.py`: NFL | CFB | NBA | EPL, the same row on every sport page, linking only to sports whose
page is going out in the same build (each builder's own `usable()` is asked, on the same feed branch). Which links a page shows
is part of its signature, so a sport appearing or leaving sends the others out with the small publish. Local builds:
`--with nba,epl,cfb`, plus any sport whose page already sits in `out/`.

**Wired in:** `reprice.py` builds "cfb boards (preview)" first of the previews, `PREVIEWS = ("nba", "epl", "cfb")`;
`build_site.py` places `/cfb/`; `sports/job.py` runs the college step last (its failure keeps the last board).

**Tests:** `tests/cfb_board.py` (38 checks): the board builder on a made-up season and mirror, the page's rules, and the page
redone from the board it ships in both themes and on a desktop. In the pre-publish set.

**Not built yet:** lock-and-grade for college games (wanted before the title games on 12/4), FanDuel prices, bowl and playoff
names when ESPN posts them on 12/6 (the page reads whatever ESPN names).

## 11/23 2:05-3:45 AM CT: the Bundesliga, La Liga, Serie A and MLS (previews), and Soccer as one sport with a league row

Owner 1:10 AM: "If college football isn't much work, get to building Bundesliga, La Liga, Serie A, and MLS. We'd have NFL,
College Football, NBA and Soccer (with these different leagues)."

**The data - on main, in the feeds-sports job** (`.github/feeds_sports.py`, commits a674cab3a and 0cf226c27). For each league
(`SOCCER`: ESPN's `ger.1` -> `bun/`, `esp.1` -> `lal/`, `ita.1` -> `sea/`, `usa.1` -> `mls/`):
- `scoreboard.json` - fixtures three days back to ten ahead, one request a day (ESPN answers 400 to a date range), with ESPN's
  posted three-way prices and total (`odds`: `details`, `total`, `home_ml`, `draw_ml`, `away_ml`, `over`, `under`, book named).
- `lineups.json` - the confirmed elevens, from 100 minutes before kickoff.
- `season.json` - every finished match of the season: date, sides, score, each side's shots and shots on target, and a line for
  every player who took the field (`[team, player, name, place, started, minutes, goals, assists, shots, on target, yellow,
  red]`). Results come from each club's schedule (read again every six hours) and from finals on the scoreboard; the player
  lines come from each match's summary, at most 110 summaries a run over all leagues (`SUMMARY_BUDGET`), newest first, carried
  forward. Filled by 2:20 AM for the three European leagues (90, 128 and 119 matches); MLS (518) fills over about an hour.
- The grading files of each league are carried forward (`GRADING`), as the NBA's and the Premier League's are. **That went to
  main before the generators that write them**: the branch is rebuilt from nothing on every run.
- Nothing is scraped: these are the same public ESPN endpoints the job already reads. No secrets.

**The model** - `sports/soccer/publish.py`, the last step of `sports/job.py`. It is the Premier League's model (a grid of attack
and defence ratings, players by minutes and per-90 rates against what the opponent allows) with one honest difference: **there
are no expected goals for these leagues.** A shot-based stand-in takes their place: a shot on target counts three times a shot
off target, scaled so the league's stand-in total equals its goals (about 0.19 a shot on target, 0.065 off). The grid is fitted
on half stand-in, half goals. This has NOT been tested on past seasons, and every page says so. No injury list is read, so nobody
is marked out; the page says that in the note, in the key, in each club's column and in the stamp.
- A league needs 30 finished matches to be rated at all. A club with no finished match, or a match ESPN calls postponed, is left
  off with a note. Listed: matches from three hours ago to eight days ahead.
- A player belongs to the club he last played for; he is listed if he started one of its last five or played 45 minutes in them.
- These leagues have no gameweek number, so a match's round is its week, Tuesday to Monday on the Central clock, named by its
  Tuesday (`week_key`: 20261124). The page calls it "Week of Nov 24".
- Board format: the Premier League's (`FORMAT 1`), with `sport` = the feed folder, `league`, `no_availability`, `standin`,
  `with_players`, `gameweeks: []`. One league failing keeps its last board and does not stop the next.
- Local run: `python3 -W ignore -m sports.soccer.publish --feeds DIR --out DIR [--only bun,lal] [--no-grade] [--now ISO]`.

**The grading** - the Premier League's grader (`sports/epl/grade.py`), run per league in its own folder (`run(..., sport="bun")`):
lock at kickoff from the last board built before it, the match graded from ESPN's final, the starters from the season file
(usually in the same run). One rule is new and applies to every league: **a knockout match that went to extra time or penalties
(the MLS playoffs; ESPN's "AET", "FT-Pens") was a draw at ninety minutes, and is graded as one - on home / draw / away alone.**
Its totals, both-to-score, goals and players are left out, because the final score is not a ninety-minute score. The record
names those matches (`beyond`) and the page says how many. Before this they were to be set aside altogether, which would have
taken every draw out of a playoff record.

**The pages** - `build_soccer.py` -> `/bundesliga/`, `/laliga/`, `/seriea/`, `/mls/` (each: index, `board.json`, `sig.json`,
`record.json` once there is one), drawn by `build_epl.page()` with the league's name. Previews: out of the menu and sitemap. A
league's page is written only when its board is in reach, was built in the last day and has a match not long over - the
Premier League page's own rule - so a league out of season simply has no page in the build (its last page stays on the site
with the "every match has kicked off" note, and nothing links to it).

**Soccer is one sport** - `sport_nav.py`: the row is NFL | CFB | NBA | Soccer. From another sport's page Soccer goes to the
first league that has a page (the Premier League when it is there); on a soccer page it is the current pill, and a second row
lists the leagues that have a page in this build, this one marked. On a phone that row scrolls sideways on its own and the
page brings the current league into view (`LG_JS`). With four sports the first row fills a phone's width, so on the NBA page
the NBA's own pages (Boards | Stocks) take a second row on a phone too (`.nbtwo`), and the key stays beside the sports. Checked
at 320, 360, 375, 390 and 414 pixels wide.

**Wired in:** `reprice.py` builds "soccer leagues (preview)" after the Premier League; `PREVIEWS` gains the four folders (the
small publish sends a league out on its own when its signature moves); `build_site.py` places the four folders and keeps them
out of the sitemap; `sports/job.py` runs the soccer step last and keeps each league's last board if the whole step fails.

**Tests:** `tests/soccer_leagues.py` - the board builder on a made-up league, the step run as the job runs it (board, lock,
grade, players), the page builder, the wiring; then every league page in the build read by the Premier League page's own test
(`LEAGUE=laliga python3 tests/epl_board.py`, ports 8887-8890). `tests/switch_want.py` is not a test: it is the switch every
sport page must show, worked out from the site's folders, shared by the NBA, college and soccer page tests.
`tests/epl_grade.py` gains the second league, the week rounds and the past-ninety rule. In the pre-publish set.

**Known limits, said on the pages or here:** the stand-in is weaker than expected goals and untested; no injury list; the MLS
ratings include playoff matches at their final score (a handful, some with extra-time goals); ESPN's three-way prices are on
the board (`line`) but the cards show only the favorite's price and the total - showing all three, and using the posted line as
the bar the model has to beat, is next for soccer. A league's first weeks (under 30 finished matches) have no page.

**A failed run to know about (1:53 AM):** GitHub's own schedule started a rebuild at 07:53Z, two minutes after one I had
dispatched; it failed on a rebase conflict when both tried to push. Nothing was lost and nothing was published by it. Check
`gh api .../reprice.yml/runs?per_page=2` before dispatching, as the standing rule says.

## 11/23 3:05 AM CT: five soccer pages must not send themselves out every hour - and the site's repository is 1.76 GB

Found while wiring the leagues in. Every publish stays in the site repository's history for good, and a soccer page is about
1.3 MB (about 0.15 MB once git has packed it, with its board). Three things made a league page look "changed" on every run:
- **The model moved with the clock.** Matches were weighed by their age as of *now*, so every number drifted a hair each run.
  Now they are weighed as of the latest result (`asof` in `sports/soccer/publish.py build()`): between two results the board
  is exactly the same from run to run. Tested: two boards built thirty minutes apart are identical, stamps aside.
- **The board was rewritten every run.** Now `same_board()` writes the last run's file again byte for byte when the new one
  says the same thing (stamps aside) and the last is under six hours old (`KEEP_HOURS`; the page wants a board built in the
  last day). Same idea on main for each league's `season.json` (stamped only when it changed, commit fd4149327): the MLS season
  file alone is over a megabyte and was a new file on the branch four times an hour.
- **A ticking price counted as news.** `build_epl.signature()` now carries each posted line's favorite and total
  (`line_sig`), not the price itself, so -145 becoming -150 does not send a page out on its own. The page still shows the
  price as of its stamp, and any real change (a result, the elevens, a match kicking off, a new favorite or total) sends it.
  This applies to the Premier League page too.

**The larger finding, for the owner:** GitHub reports the site repository at **1,757,915 KB (1.76 GB)** 40 days after it was
created (main: 1,187 commits). Measured from the last day's commits: a full publish adds about 1 to 2.3 MB to history, a
one-folder publish 0.1 to 0.5 MB; the orphan data branches (feeds-sports, sheet-mirror) are force-pushed many times an hour
and their old copies count until GitHub collects them. Nothing is broken and pages publish normally, but GitHub recommends
keeping a repository under 1 GB (5 GB strongly), and at this rate that matters within months. Two ways to stop the growth,
both changes to how the site is published and so **the owner's call, not done**: (a) publish from a build artifact instead of
committing the built pages to main (GitHub Pages' Actions deploy), so history holds only source and data; (b) keep committing
but squash main's history on a schedule. Until then: previews go out only when their signature moves, and the three rules
above keep the leagues quiet.

## 11/23 3:45 AM CT: the four leagues are live, and what to watch today

**Published 3:45 AM** (site `0f4e92417`, generators `de46ad62`, pushed in two steps: the data side `dff0a954` first, so the job
had built real boards before the full set ran on the pages). Full set: 57 page tests, both importer checks, the gate (519 pages),
and the gate on a copy of the live site with the build laid over it (557 pages, 0 problems). Published copy read again:
`soccer_leagues` 249/249, `epl_board` 70/70, `nba_board` 98/98, `cfb_board` 41/41. Pages deploy succeeded. The live pages were
not read directly.

First data-job run on the final code (3:42 AM): every league's season complete with player lines (MLS 518 of 518), all four
boards "unchanged since 09:40:17Z, kept as it is", 8 grading files carried forward, each league's record started at zero.

**Today's first kickoffs to check (Central):** Serie A Monza v Fiorentina 1:45 PM; La Liga Levante v Elche and the Premier
League's Brentford v Everton 2:00 PM; MLS St. Louis v LAFC 7:00 PM. For each: a lock file under `<league>/locks/` on the
feeds-sports branch taken from a board built before kickoff, the match graded once ESPN calls it final, its starters graded
from the season file, and the page's record block moving from "Grading has started" to numbers on the next rebuild.

**Next, in order:** college football lock-and-grade (before the title games on 12/4); ESPN's three-way prices on the soccer
cards and the posted line as the bar the model has to beat; the repository-size decision (the owner's).

## 11/23 7:40-8:20 AM CT: specific positions - the NBA's five, and where each soccer player lines up

Owner 7:37 AM: "Can we get more specific with positions in nba and soccer? I want forward/striker, Right wing/Right mid, center
mid/center attacking mid, right back, ect. For nba we can have all 5 standard positions SG, PG, PF, SF, C."

**For the pages alone.** A position here is what a visitor reads beside a name and whom a player is ranked among. No model
number moved: the NBA model still uses guards / forwards / centers (what it was tested on) and so do the "allowed to" ranks;
the soccer models' priors still use the four groups. Changing those is a model change and would have to beat what is there.

**NBA - where the five come from.** ESPN's box scores and rosters list only G, F or C this season (checked: 225 / 189 / 76,
nothing else). Its depth charts name each team's PG, SG, SF, PF and C, first choice first. The job mirrors all 30 every six
hours (`nba/depth.json`; written byte for byte in between; a read where under 25 teams answer keeps the last good file).
`sports/nba/positions.py`: a player gets the position where he stands highest on his team's chart; a tie goes to one that fits
ESPN's own G / F / C for him, then PG-SG-SF-PF-C order; a player on no chart gets none, and the page shows ESPN's letter and
no rank rather than a guess. First board: 189 of 190 players on a chart (PG 39, SG 35, SF 41, PF 36, C 38); all 281 on the
Stocks page. Board rows carry `pos` beside `grp`; the board and the stocks file carry `positions_at`.
- `/nba/`: the row tag and the rank ("#4 PG") use it; the key and the stamp say where it comes from.
- `/nba/stocks/`: the sections are Point guards, Shooting guards, Small forwards, Power forwards, Centers. A guard or forward
  on no chart would sit in a section named "Guards on no depth chart" - never under a guessed position.

**Soccer - where a role comes from.** ESPN draws every eleven with a place per starter ("G", "CD-L", "LM", "AM-R", "CF-L").
The same code means different jobs in different shapes, so `sports/soccer/roles.py` reads a place with the other ten. Checked
against all 1,710 elevens of the four leagues' seasons (18 shapes, every place read, one keeper each) and against players
whose job is not in doubt (Kimmich and Tchouameni CDM, Olise and Yamal RW, Vinicius LW, Bellingham CAM, Pedri CM, Dimarco LWB,
Kane ST). The labels: GK, CB, LB, RB, LWB, RWB, CDM, CM, LM, RM, CAM, LW, RW, ST. The traps, all in the module's header:
ESPN's LM / RM are the holding pair in a 4-2-3-1, the outer two of a midfield three in a 4-3-3, wing-backs behind three
centre-backs, and wide midfielders only otherwise; CF-L / CF-R are wings beside a central F and two strikers without one.
- A player's usual role = the one he started most in his last ten starts (a tie to the more recent). With a match's elevens
  in, a starter's row shows where he lines up in that match.
- The four leagues: from their own season files. A player who has only come off the bench is marked SUB (before this he was
  shown as MID, which was a guess).
- The Premier League: its data set and the fantasy list know four groups, so the job now also keeps the season as ESPN has it
  (`epl/season.json`, 109 matches, collected in one run) for this one purpose; the numbers stay on the data set. Players are
  matched by name within a club (`roles.find`: the same name, spaces closed, one name inside the other, a surname or one-word
  name only one man has): 318 of 327 matched, every loose match checked by eye, no ESPN name claimed twice; the 9 unmatched
  have no start this season and keep the fantasy group. The same matcher now decides who is in a confirmed eleven: the old
  rule left a starter under "Not in the eleven" when the two sources spelled him differently (Groß, Kadıoğlu, Chema Andrés).
- The page ranks a player among the regulars at his role ("#2 LW") and has a Position entry in its key.

**On main (the job):** `nba_depth()`, `soccer_season()` (the season archive, split out so the Premier League can use it
alone), the probe that showed ESPN's depth-chart shape added and removed again (5b6c39454, 34ee257c5). Self-test 32/32.

**Also this morning:** the 7:30 AM NBA check - all 5 games locked on 11/22 graded (93 player-games: points off by 4.69 against
4.93 for a season average), the day rolled to Mon 11/23 (10 games), stocks through 11/22. `tests/nba_board.py` failed 3 checks
on the live page for a reason that was the test's: it read the first row's bar as the game's top scorer, true only when he
plays for the side listed first. Fixed (9d767484); the page was right.

## 11/23 8:35-8:45 AM CT: the positions are live, and a seventh test that failed on the calendar (tests/sgp_price.py)

Full pre-publish set on the positions commit (9356a08c): 55 of 56 page tests clean, both importer checks, the gate (517 pages, 0
problems). The one failure was `tests/sgp_price.py`, "a second game with a priced leg": on a Monday one game is left in the week, so
there is no second game to pair a leg with. That is the calendar, not the page (it passed at 3:30 AM, when Sunday's games were still
on the price list, and failed at 8:17 AM once only CIN-WSH was left). Test-only fix,
67ec5330: with priced legs in one game only, the two-game checks are skipped and the run says so; with legs in several games and no
second one found it is still a failure. Re-run on the tested copy: 40 of 40. Tested copy = commit (headcheck), clone-copy gate, pushed
by SHA, `publish=all` at 14:37Z, on the site at 14:42Z, Pages run green.
- Published copy: nba_board 103, nba_stocks 59, epl_board 71, soccer_leagues 259, cfb_board 41 - all pass.
- On the pages: /nba/ rows PG 39, SG 35, SF 41, PF 36, C 38 (one forward on no depth chart keeps F); /epl/ and the four leagues
  carry CB, LB, RB, LWB, RWB, CDM, CM, LM, RM, CAM, LW, RW, ST, GK (and SUB in the leagues, the fantasy group in the Premier League,
  for a player with no start on file).

## 11/23 7:35-8:50 AM CT: the site repository's size - main's history replaced by one snapshot, the old history in a private archive

Owner 7:31 AM: "How can we get our storage down on GitHub without affecting what we've built?" 8:01 AM: "Yeah do what you think is
best to get the storage down without affecting the day to day user experience." 8:13 AM, on the backup: "Archive ready".

**What was measured (a full mirror, 1.68 GiB, 96,477 objects).** main held 1,712 of 1,727 MB (1,201 commits then). 89% of it was
PNG: `boards/img/` 939-956 MB (1,971 versions added Oct 15 - Nov 5; not in today's tree, no page points at it), promo graphics
306 MB (each saved again 15-20 times while its games play), receipts and slip cards 281 MB. Pages and data: 182 MB. The tree
itself: 174 MB. Growth over the last week: about 25 MB a day. No job reads history (they stage, `git pull --rebase`, push), no
forks, no pull requests, no tags, no releases, main not protected.

**What was done.**
1. The archive: `joeymccarrick1/betsweep-site-archive`, private, created by the owner. Its default branch `main` holds a note and
   nothing else, ON PURPOSE: the site's main carries the scheduled jobs, and GitHub runs a scheduled job from a repository's
   default branch - a plain mirror would have started every job there. The old history is on `archive/2026-11-23/main` (sent in
   pieces of 20-100 commits; 1.7 GB is too much for one push). Checked: private, default branch `main`, 0 Actions runs.
2. The swap, 14:47:25Z, in a quiet window with no run in progress: main went from 044d033fc (1,208 commits) to 5a94f63c8, ONE
   commit with the SAME tree (b51628c9, 1,091 files), pushed with `--force-with-lease` so it could only land if main had not moved.
3. Checked after: a fresh clone is identical file for file to the site as published before the swap; the Pages run on the snapshot
   is green; the archive's branch ends at 044d033fc. The session's site clone was moved onto the snapshot (old tip kept there as the
   local branch `before-snapshot-2026-11-23`).

**NOT finished: the `promo-studio` branch.** The 11/3 Promo Studio draft (three commits, never published; the studio lives in
assets/studio) was cut from main on 11/2 and so still carries 1,266 MB of the old history. It is archived
(`archive/2026-11-23/promo-studio`, same commit 6da1f7f8f), but removing it from the site repository was refused for this session
(it is a deletion). Until it is removed the repository still needs 1,327 MB; with it gone, 136 MB. It is the owner's to delete
(GitHub, Branches) or to ask for in so many words. Nothing uses it: no job, no generator, no page.

**11/23 9:46 AM CT, the owner: "Yeah remove the old promo studio."** Tried again with his word: the push that deletes the branch
is answered 403 by this session's git proxy (a policy refusal; `git push --force-with-lease ... :refs/heads/promo-studio`). Not
retried and not routed around (no API call either). It is the owner's to delete on github.com (the repository's Branches page,
the bin beside `promo-studio`). The archive copy is checked: archive/2026-11-23/promo-studio = 6da1f7f8f = the site's branch.

**After the swap, the jobs:** feeds (14:50, 15:00, 15:10Z), risk-notes (15:00Z, nothing to save), sheet-mirror (15:05Z) and
feeds-sports (15:07Z) all green on the snapshot; price-moves at 15:12Z saved the first new commit on top of it (1b37cde18, main =
2 commits) and Pages rebuilt. Nothing on the site or in the generators points at a commit id: every link is by branch name.
- Reminders set: Wed 11/25 10:30 AM CT (is the promo-studio branch gone, GitHub's number, any failed run:
  trig_01DhRGYD5yvRnTn3GAchx9Bg) and Wed 12/16 10:30 AM CT (the next snapshot: prepare without `--go`, then ask the owner:
  trig_01UvGh2eUwyi3YkWv3BDATy9). The swap waits for his word each time.

**GitHub's own number** (API `size`): 1,759,961 KB at the swap, 1,359,143 KB at 15:13Z, twenty-five minutes later. That is the
401 MB the swap alone could free; GitHub cleaned up by itself, quickly. The rest, about 1.2 GB, is what the promo-studio branch
still holds. If the number ever lags after a snapshot, GitHub Support can run the cleanup on request.

**The tool:** `tools/snapshot_site_history.sh MIRROR SITE_URL ARCHIVE_URL [--go]`. Without `--go` it does everything but the swap
(bring the mirror up to date, fsck, send what the archive lacks, build the snapshot, compare trees) and says what it would push.
It refuses to go on if the archive's default branch is not the note. Rehearsed on a local copy first (/tmp/snap1): identical
tree, and a job that had committed before the swap still landed its own change with its usual `git pull --rebase` and push.
- When to run it again: about 25 MB a day comes back, so about once a month. Run it on a Wednesday, in a quiet window (about :26
  to :40 past the hour; check that no run is in progress), so Tuesday's research has already read the past week.
- A new archive is a new branch, `archive/<day>/main`; it starts at the snapshot before it.

**Who reads the site's history by hand - they now read the archive for anything before a snapshot:**
- `flag_grade.py` (Tuesdays): the last build before Sunday's first kickoff. Week 11's was pulled before the swap
  (build/data-07cceba8a80d.js at b117c2515, saved as /tmp/fg/boards/w11.js; in a new sandbox take it from the archive branch).
- `research/value_board.py`: every Tuesday's Trade calculator. `research/freeze_scripts.py`: done once, not needed again.
- Diagnoses such as `git log -- index.html` or `git log -- nba/board.json`: from 11/23 14:47Z on in the site repository, before
  that in the archive.
  `git clone --filter=blob:none --no-checkout --branch archive/2026-11-23/main https://github.com/joeymccarrick1/betsweep-site-archive hist`

## 11/23 8:10-8:45 AM CT: Week 11 Sunday read from the final box scores, and four more slip rules

Owner 8:09 AM, with his FanDuel screenshots: "The Parker Washington td is very controversial ... Otherwise we didn't do great. What
can we do to improve? We do still have the either or alive which would be a great win". 8:39 AM: "Yes let's make 1-4 the rules. As
for 1 though, I may still want all games with a +300 parlay just to test with the other rules potentially affecting how we'll make
the parlays. But you can flag the lower rated ones from the higher rated ones."

**Where the numbers come from:** `finals.json` on the `feeds` branch (ESPN's final box, the same nine numbers the site grades
with) for Week 11, the game log for Weeks 1-10, slip log rows 63-79 and the promo tab. Tuesday's grader fills the Result cells;
it should agree with this.
- Legs: 41 different lines on Sunday's slips, 26 hit (63%); their prices implied 61% on average. Leg-picking was as priced.
- The ten game-by-game three-leggers (rows 63-72): 2-8 (ARI-KC +197, BAL-CAR +274). Five of the eight lost by one leg (Allen 2+
  pass TDs, Pollard TD, Egbuka 4+ catches, McCarthy 200+, Nix 2+ pass TDs). By the model % written on each: the top three (33, 28,
  26) went 2-1, the other seven (23-25) went 0-7. With the two earlier weeks' rated short slips: under 26% is 0-10, 26%+ is 2-4.
- TD scorers: 6 of 8 (Cook, Hubbard, E. Johnson, Lamb, Coleman, McCaffrey; not Pollard, not Parker Washington, whose catch in the
  end zone was ruled incomplete and upheld on review). Best TDs (promo w11-4): 5 of 6, a miss on the record.
- Either or TD Parlay (promo w11-5, +4392): 11 of 11 pairs through Sunday; Higgins or Chase, CIN at WSH Monday 7:15 PM CT, is the last.
- Sunday Slate 7 of 9 (Williams 181, Wilson 39); Favorite 6: 4 of 6 (Nix 1 TD pass, McCaffrey 62); late-window six 3 of 6; Daily
  Sweep 2 of 3 (Wilson 39 against 60+).
- 2+ passing TDs: 2 of 5 (Mahomes 3, Goff 2; Allen 1, Nix 1, Lawrence 1). Allen and Nix each sat in a slip with their own back's TD;
  Cook scored once and Coleman three times on the ground. League, Weeks 1-10, 297 team-games (starter with 15+ attempts): two or
  more TD passes in 44%; 49% (70 of 142) when his backs ran in none, 39% (60 of 155) when they ran in at least one.
- Repeats: Garrett Wilson on four slips (rows 70, 73, 76, 79; the only miss on the Daily Sweep), Nix on six, Cook on five. The
  note on Wilson before kickoff: weakest leg, needs Geno Smith, who had been under 170 two straight (he threw for 176).
- The log by price, every logged slip at one unit (not all were bet; versions of one slip count each): under +600, 11-27, about
  +8.5 units; +600 to +999, 1-2; +1000 and longer, 0-31.

**The four rules (saved; they add to the 11/15 and 11/21 rules):**
1. Rate every slip and flag the lower-rated ones apart from the higher-rated ones. When he asks for a +300 from every game he still
   gets one from every game (his test of the other rules); the list is ranked and the low ones are marked.
2. No quarterback "2+ passing TDs" leg in a slip that also has his own running back's TD.
3. One player, one slip a day. And a receiver's leg is out when his quarterback fails the trend check.
4. Six TDs are bet as two three-leg slips plus a small six. With exactly one miss, one of the threes always cashes (Sunday's six:
   +243 to +374 depending on the split).
- Not built yet: the builder's script check still does not price passing-TD legs. Next: the chance of 2+ TD passes by ending, and the
  "his back ran one in" split on Tuesday's passing-TD scorecard. Scratch for this read: /tmp/slips1 (legs.py, legs_w11.json).

## 11/23 9:46-11:05 AM CT: Monday night's two promos (owner: "Make me a couple promos for tonight including the piss missile")

Posted 11:00 AM CT on his word ("I like em both. Let's make them promos"), CIN at WAS, 7:15 PM CT. PROMO rows 65-66, slip log 80-81.
- **w11-8 Daily Sweep: Dig a Burrow:** Burrow 275+ pass yds, Higgins 60+ rec yds, Diggs 5+ catches (the Sweep says leg).
- **w11-9 Piss Missile Monday:** Chase 100+ rec yds, Chase TD, Brown 77+ rush + rec, Daniels 225+ pass yds, Okonkwo 4+ catches,
  Williams 3+ catches, Over 54.5, WAS +5.5. The shootout build (shootout 30%, total 54.5 the week's highest).
- Built with `research/slipcheck` on a fresh local build in a copy (`/tmp/gpS1`): the four checks on every leg of the game, a
  search of every three-leg slip (9,699) for the model's best against FanDuel's estimated same-game price. **Nothing in this game
  rates above its price** with low-risk legs that pass matchup and script; the owner was told so (rule 1 of 11/23: rate and flag).
- The new rules as applied: no player on both slips (rule 3; Chase and Higgins are also the last pair of the live either-or, said);
  no passing-TD leg beside a back's TD (rule 2); Diggs misses the matchup rule by one board rank (#17) - flagged, he kept it.
- **Both are same-game slips, so column E is blank** until FanDuel's own price comes off his betslip (the card shows a dash;
  build_promo warns "no FanDuel price in column E"). Estimates: about +250 and about +3600.

What to carry forward:
1. **Re-read every leg's price in `links.json` right before writing the row.** FanDuel's 10:35 AM pull landed between his yes
   and the post and moved six legs a little; column D was corrected before the publish. The builder's own leg prices lagged that
   pull for these legs (they still read 6:34 AM), so the links tab is the one to read.
2. **Quote the card's number.** The tool's joint for the Sweep was 24%; the card prints the graded chance, "About 20% to hit,
   fair +412". He was told 24% at the draft and 20% at the post. Next time give the card's number first.
3. **The trial shape says no leg at -200 or shorter.** Tonight's Sweep has two (-245, -230) because no leg in the -130 to -199
   band passed the checks with the model above its price. It is marked "not the trial shape" on the row; he saw the prices.
4. **The Rain flag fires on a forecast typed 'rain' at ANY chance** (flags.py: `pt.startswith("rain") or pch >= 50`; feeds.py
   types rain from 0.01 of forecast precipitation). At 10:40 AM that was a 4% chance: every player in the game got a Rain watch
   flag, Higgins 60+ became "Some risk" and Okonkwo "High risk" on the build, and build_promo printed a risky-leg warning for a
   Sweep that had none when drafted. Not changed (it moves risk tags site-wide: the owner's call); a chance floor would fix it.
5. **`tests/promo_kickoff.py` checks the tree's own `out/promos.json`**, not SITE. Run from the working tree, whose `out/` was a
   day old, it "failed" twice on Thursday's slips; from the fresh copy it passed 8 of 8. Run it where the build is fresh.
6. Posting steps that worked: write the rows, read them back, dispatch sheet-mirror, poll the mirror for the row, build in a
   copy, run `build_promo.py` there to read its own lines, promo tests and the gate (519 pages), `publish=all`, promo tests on
   the published copy, Pages run. About 20 minutes.

Open for tonight: Croskey-Merritt (WAS RB) is officially questionable and reported set to come off injured reserve before
kickoff; the availability tab still has him OUT (not a desk row, so avail_auto leaves it). Burks' row says QUESTIONABLE but the
final report gave him no designation. Both to be set from the inactives (5:45 PM CT), then a rebuild. No promo leg depends on them.

## 11/23 12:12-1:20 PM CT: a posted slip comes off the site once a leg loses (owner: "please take the slip off the site")

Owner, 12:12 PM: "Once a leg from a slip that someone posted on social loses please take the slip off the site". On 11/16 he had
offered two ways ("off the pages or put into a lost tab") and the Lost tab was built; on 11/22 he asked for no records on Social.
This is the first way, everywhere. He was not asked anything; the choices below were made and told to him, each easy to turn back.

**The rule (social.py, fate()):** a user's posted slip is drawn only while it is **open or live**, or once it has **cashed**.
Everything that used to sit under Lost is drawn nowhere: a dead leg on the live grade, a stored result of lost or push, and a slip
whose games are all over without every leg hit ("Final · n graded hits"). Nothing is deleted and no SQL was needed: the rows stay in
the database and the daily grade job is unchanged. House slips (promos) are not part of this - they already left the pin, and Today's
Lost fold is the house's own record. The Terms have said since 10/26 that a post leaves the feed "once a leg loses or every game in
them is over", so no wording there changed.

**Where a lost slip used to show, and now does not:**
- Social: the **Lost tab is gone** (five tabs). Top / New / Following never had it; the one-game view (`#g=`) listed it with "1 lost"
  and now lists open then cashed; a saved tab of "lost" falls back to Top. A game link now always opens on that game's slips
  (a reader whose saved tab was Cashed or Sharps used to land there instead).
- Profiles (`#u=`): this week's slips follow fate(); an **earlier week's slip is listed only when it is on record as a winner**
  (an old slip the grade job left open used to show as if it had not kicked off). The header counts the slips listed
  ("2 slips on Social"), not every slip ever posted: with the losers gone, a total beside a short list gave the record away.
  **The poster's own page hides his lost slip too**; when one is hidden he alone sees one line, "A slip comes off Social once a leg
  loses or its games end without a win." If the owner wants the poster to keep his own view, it is one condition in profile().
  My BetSweep still says "N slips posted to Social" (a private card, unchanged).
- Today, "Top on Social": it listed the three most-upvoted slips with a game still to play **without grading anything**, so a slip
  that lost a leg on Sunday was listed as "live" through Monday night. It now lists a slip only when it is known to be alive.
- Boards, "N slips on Social": counted every post with a leg in the game; a lost slip is no longer counted, so the count is what
  the link shows.
- The slip's own link (`/b/?p=<id>`, shortlinks.py): it showed any post for ever. A slip lost on record, or with a leg known to
  have lost, now says "This slip is off Social - one of its legs lost." with a link to what is open.

**How a page knows (two shared blocks in social.py, used by all four pages - one copy of the code):**
- `GRADE_JS`: the leg grader, moved out of the Social page's script without a character changed (norm, parseBox, gradeLeg,
  stateOf). The including script declares G, BOX, FIRST, SUMOK first.
- `READ_JS`: `fileRead(w)` reads the week's box file (`/data/weeks.json` first, so a week with no file is not asked for; then
  `/data/box-w<w>.json`, which the hourly build writes from the finals feed) and `liveRead(legs, cap, cut)` makes one bounded read
  of ESPN (scoreboard, then at most `cap` box scores, `cut` ms to answer, never rejects). `legRead(l)` says whether a leg's game
  has been read; `unsure(l)` marks what the file alone cannot settle - a first touchdown, and a touchdown leg it calls dead (the
  file has rushing and receiving touchdowns only; "it can confirm a TD leg but never take one away", as on the Live page).
- The **Social page** reads the file at once and ESPN as before (every started game; a game known only from the file has no event
  id and is not asked for). The **strip** reads the file, then ESPN for the games the first eight candidates still need (four box
  scores, four seconds) - and asks for neither when no candidate has kicked off, which is most of the week. The **Boards count**
  reads the file only (no ESPN on Boards): a game that ended inside the last hour can be counted one too many until the next
  build. The **slip page** reads the file and ESPN only when a leg has kicked off.
- Where the pages differ on a touchdown leg only the file calls dead: Social waits for ESPN (see the hold), the slip page shows the
  slip, the strip and the count take the file's word (they only pick three and count).

**No flash of a dead slip (the hold):** the Social page used to draw every slip as open and re-sort when the scores arrived a second
or three later; with the new rule that would show a lost slip, looking alive, on every load. For 6 seconds after the feed first
answers (HOLD_MS, counted on performance.now) a slip with a leg whose game has kicked off but has not been read is **held**: not
drawn, not counted, a placeholder in its place. Each read re-renders (sig() carries the held flag) and one timer re-renders when the
wait is up. If neither the file nor ESPN answers in six seconds the slips show as they always did, so a dead feed never empties the
page. The strip is stricter: a slip it cannot check is simply not listed (it is still on Social).

**Tests.** `tests/social_gone.py` (new, 57 checks, in the pre-publish set): made-up games, a faked account client, score feed and box
file; a MutationObserver records every slip card ever drawn, so "never on the page, not even for a moment" is measured. Scenarios:
scores slow, scores down with the file up, neither, the slip's own link (with a stub of the database library), Today's strip.
`social_feed.py`, `social_card.py`, `social_elsewhere.py`: Lost-tab checks became "not there"; `social_elsewhere.py` gained three
posts (lost early / alive early / nobody can check) for the strip, the Boards count and the one-game view. **All four fake
`/data/weeks.json` (and the box file where they use one)** - the pages now read those, and a test must not pick up the real
week's finals. Lesson kept from 11/22: a page clock that a test freezes (`Date.now`) must not be what an elapsed wait is counted on.

**Weight.** The two blocks add about 10 KB of script to Today and to Boards (4 KB gzipped). The box file (43 KB this week) is only
fetched there when a posted slip has a leg that has kicked off.

## 11/23 12:25-1:40 PM CT: protecting what is built - what is exposed, what was changed, what waits for the owner

Owner, 12:25 PM: "How do I go about protecting everything we've built if somebody were to try to pull all of our data and recreate
something like what we've done with bet sweep ... Are we able to block people from stealing our data?" Then 1:00 PM: "if we can have a
log of anyone (IPs) that have tried to pull data from our account too that'd be helpful. Get started on all steps you don't need me for."

**What was found (checked 11/23, nothing assumed):**
- `joeymccarrick1/betsweep-site` is **public**: every generator, this RUNBOOK, the SQL layouts (placeholders, no secrets), the tests and
  the sheet mirror (45 files: every projection, multipliers, correlations, settings; no e-mail addresses; the MASTER log and the Slip
  Log are not mirrored). 0 forks, 0 stars, 0 watchers. GitHub's 14-day traffic: 15 page views by one visitor, all on 11/16, front page
  and Actions page, arriving from github.com (most likely the owner); 22,233 clones by 2,698 "unique" cloners, which is our own
  jobs (about 600 runs a day, each a fresh checkout) and cannot be told apart from an outsider. **GitHub never gives names or IPs.**
- GitHub Pages keeps no visitor log for us. The database's API log does carry client IPs, kept about a day on the free plan.
- What only works because the repository is public: Pages on a free plan; free Actions minutes (about 17,000 a month at last week's
  pace); visitors' browsers reading `raw.githubusercontent.com/.../feeds/{changes,weather,q,notout}.json` (build_live.py, risk.py);
  the alert Edge Function reading FEEDS_URL and MIRROR_URL from the same host (push/slip-alerts.ts, both overridable by env);
  several job steps that curl raw URLs (some with a git fall-back). **Do not flip the repository to private as it stands**: on a
  free plan the site is unpublished at once, and GitHub warns of a domain take-over if the custom domain's records are left as they are.
- The trademark application is already on file (Terms: Serial No. 50169404) - the first chat answer listed it as still to do; corrected.

**Changed 11/23 (no owner step needed):**
- `/api/` no longer lists the data files. It had said "Read it from anything - a spreadsheet, a bot, your own page. No key, no
  sign-up" and printed every JSON and feed address, while Terms section 6 forbids scraping, reselling and a competing service. The
  address stays (no 404), quotes that section word for word, says where to ask (support@betsweep.co), is noindex and out of the
  sitemap. No new legal wording was written. The page had also never carried the site's base styles (Times on white, in dark mode
  too, since 11/5); it takes them the way /social/ does now. The data files themselves are unchanged - the pages need them.
- `robots.txt` asks the AI **training** crawlers to stay out (GPTBot, ClaudeBot, anthropic-ai, Google-Extended, Applebot-Extended,
  meta-externalagent, CCBot, Bytespider, Amazonbot, cohere-ai, cohere-training-data-crawler, AI2Bot). Search engines and the
  assistants' search / answer fetchers are not listed. It is a request, not a lock. One line in build_site.py (_AI_TRAIN) undoes it.
- Sheet tab **'ADMIN - Access Watch'** (new, last tab; not mirrored): one row per day of what GitHub does give - visitors, views,
  days with a visit, referring sites, pages opened, forks, stars, clones. First row 11/23. A daily scheduled task to add the row was
  written and **refused by the session's permission check** (creating a scheduled task needs the owner's say-so); until he gives it
  the row is added by hand in a session: `gh api repos/joeymccarrick1/betsweep-site/traffic/{views,clones,popular/referrers,popular/paths}`.

**Waiting for the owner (each needs his hands or his yes):** the private-engine switch (a private repository for the generators, docs
and sheet mirror; the public one keeps the built site, the feeds and the job files, whose runs pull the engine with a read-only key,
so the free minutes stay); Cloudflare in front of betsweep.co (the only way to an IP-level log of who pulls the data files); the
Terms wording (his document); two-step sign-in on every account; database backups (free plan has none); the daily watch task.
**Not started on purpose:** hidden markers in the data (they touch the numbers every page runs on; to be designed, not rushed).
Findings as first written down: /tmp/protect1/FINDINGS.md in the session that did the check.


## 11/23 2:17-3:20 PM CT: alerts that stay on (owner: "I keep having to turn on alerts. Why won't it just stay on?")

**What the code did before.** My BetSweep's "Slip alerts" card called alerts "on" when the browser itself still held a push sign-up
and permission was granted, and showed "Turn on alerts" otherwise. Nothing ever made a sign-up again or saved it again. The choices
(live, weekly, slip posts, big-name news, favorite team) live on the `push_subs` row keyed by that sign-up's address, so a new
sign-up meant a new row and the choices back at their defaults. A choice was saved with `update().eq(endpoint)` and no check that
a row had changed: with the row missing the card said "On - ..." and saved nothing. The alert function deletes a device when its
push service answers 404 or 410 (right), and nothing put it back.

**Why it bites on an iPhone.** The owner uses the home-screen app. Reported there, and not ours to fix: a sign-up that goes missing,
`getSubscription()` answering "none" right after the app opens while the sign-up still works (WebKit bug 273063, Apple developer
forum threads), no `pushsubscriptionchange` event, and the rule that three pushes which show no notification remove the sign-up
(WebKit "Enforce silent push quota"). **Not known: which of these hit his phone.** The session cannot see the phone or the database.

**What changed (account.py KEEP_JS, PUSH_JS; build_site.py SW).**
- `window.bsPushKeep` - one small engine. account.js carries it to every page; My BetSweep carries its own copy inline (the inline
  script runs before the deferred account.js, so a fresh page never leans on an older cached account.js; the two never both define it).
- The device keeps a note, localStorage `bs_push_dev` = {on, u (whose), ep (address), c (choices), t (last database check), rn / re
  (how often it was put back, last time), h (background sign-up times), f (last refused try), su / st (leftover look-up)}. It is NOT
  one of the SYNC keys: it never follows the account to another device.
- `keep(force)`, run on every page after sign-in is known, when the app comes back to the front, and forced on My BetSweep:
  signed in + permission still "granted" + the note says this reader has alerts on -> a missing sign-up is asked for again after
  1.2 s (the "none right after opening" case) and then made again without a tap; a missing row is saved again; a row that had to be
  made again gets the remembered choices; the row of the address it replaces is deleted (no double alerts).
- It never acts: after "Turn off on this device" (note on:0, choices forgotten); for another account's note; when permission is no
  longer "granted" (asking takes a tap - the button comes back and one tap restores the choices too); for a leftover sign-up with no
  note and no row (the button is shown instead - nobody is signed up unasked).
- Limits: off My BetSweep the database is asked at most every 30 minutes; a refused sign-up rests 10 minutes; at most three
  background sign-ups an hour (a browser that keeps answering "none" must not be signed up on every page).
- `save(ep, vals)`: update + select. No row changed -> the row is put back and the save tried again; still none -> an error.
  "Saved" now means saved.
- A second account on the same device: its tap on "Turn on alerts" replaces the device's sign-up with one of its own (the first
  account's row is not readable or writable by it; the alert function clears that row when the push service reports it gone).
- The card: no "Sign in" flash before the account script has answered; when the device had lost its sign-up the line reads
  "Alerts are on for this device. It lost its sign-up 3 times and was switched back on each time (last Nov 23, 2:41 PM)."
  **That line is the only count of how often a phone drops it** - ask the owner what his says.
- sw.js `push`: a payload that is not an object, unreadable text, or a first `showNotification` that is refused still ends in a
  notification (three silent ones would cost an iPhone its sign-up).
- A device from before this change is taken as on when the browser holds a sign-up AND this account has its row. If the owner's
  phone shows the button after the publish, one more tap is needed; from then on it keeps itself.

**Live 3:32 PM CT** (generators 49680ba5, site commit 8163dfe41): the published copy passes tests/alerts_keep.py 63 of 63; the live
page itself was not read. Owner told: open My BetSweep once; if the button shows, one last tap.
**If the card's count keeps climbing** (the phone keeps dropping the sign-up), the next thing to try - a guess, not a finding: sw.js
carries the build minute, so after every publish the phone installs a new service worker (skipWaiting + claim) on its next open, about
hourly on a game day. Nothing read today ties that to lost sign-ups, but it is the one thing this site does to the phone's push set-up
that most sites do not. The test would be a worker file that only changes when its own code or the shell list changes (the cache name
can still move with the build through a tiny version file the worker fetches), then watch the count for a week.
**Not changed:** the alert function (the owner deploys it; no change needed), any SQL, the privacy page (the same push address,
keys and settings as before, for a feature the reader switched on; the device's note is a setting kept in the browser, which the
page already says the site does). Told the owner as an FYI.
**Not covered:** a phone that wipes the whole app's storage (the note goes too, and so does the sign-in), and anything between the
moment a phone drops the sign-up and the next time the app is opened - alerts sent in that gap do not arrive.
**Test:** `tests/alerts_keep.py` (port 8889, in tests/prepublish.sh): a made-up account client with the owner-only rule, a made-up
push service, and the service worker's push handler run under node. `SITE=<the old build> python3 tests/alerts_keep.py` fails,
as it should. tests/promo_up.py and tests/news_up.py read the new save calls.

## 11/23 3:20-3:40 PM CT: a Slate name opened the wrong match once a soccer board held two rounds

Found by the full pre-publish set run for the alert change (epl_board, 3 failures; the change itself did not touch the boards, and the
same failure was on the published copy). Between 2:05 and 2:52 PM the EPL feed's board grew to two rounds (Gameweeks 11 and 13,
12 matches; 64 player ids in more than one match). The shared tap handler (build_nba.py NB_JS, used by /nba/, the soccer leagues and
/cfb/) opened `document.querySelector('.pl[data-pid=...]')` - the FIRST card holding the player - so "Awoniyi 54% COV v IPS" opened his
row under LEE v COV, a different match with different numbers. Now it opens his row inside the card the line links to (`href="#COV-IPS"`),
and falls back to the first card only when that card does not hold him. No number changed; only which card a tap opens.
tests/epl_board.py gained a check that does not depend on the day's data: the player's row is copied into the page's first match card
before the tap, so the first card that holds him is always the wrong one. It fails on the build from before the fix.
The alert change was pushed and published with this one known, unrelated failure on record (49680ba5); this fix followed with its own
full set.

## 11/23 3:57 PM CT: calib_floor's ladder check is red by the day's data - found, NOT fixed (model rule; Tuesday's list)

The board fix's full set failed one check that has nothing to do with it: tests/calib_floor.py "the cut turns no ladder upside down"
(Stefon Diggs receiving yards: 50+ shows 0.5133, 51+ shows 0.5146). It passed at 2:51 PM and is on the published copy since the
3:28 PM build (out/builder_data.json and the live /build/ data file carry the same two numbers). Both read 51% on the page, so no
reader can see it. **Nothing was changed.**
- Why: FanDuel lists an alternate 50+ rung and the main line Over 50.5 (51+), one yard apart, and his projection is 57.2, so both sit
  in the floor cut's upper taper (calib.FLOOR_BAND, 85-90% of the projection). There the cut falls by c / (0.05 x projection) a yard,
  0.79 points a yard for him, and the blended ladder before the cut fell only 0.65 points over that yard (0.5290 -> 0.5225; the raw
  model alone has the two rungs the other way round, 0.466 and 0.497, because the main line and the alternates are priced by different
  sheet steps). 0.65 - 0.79 = the 0.13-point flip. The 11/18 note's "tapers so a one-yard move cannot jump the number" holds; "cannot
  turn a ladder upside down" does not hold for two rungs a yard apart inside the upper taper with a projection under about 70.
- Options for Tuesday (floor_depth.py day), none adopted: (a) a ladder pass after the cut - a higher rung never shows more than the
  rung under it (touches only flipped pairs, by at most the taper's step; every caller of calib.shown must agree, so it belongs in one
  place the builder, boards, home, face-off and swap pages all read); (b) a longer upper taper (changes every leg at 85-100% of the
  projection - a model change, needs the leave-one-week-out check and the owner's rule); (c) leave it and let the check allow a flip
  smaller than the page can show. (a) is the honest one.
- Until then the check stays red whenever the day's lines produce it. It is not a reason to hold an unrelated publish; say so in the
  log each time, as here.

## 11/23 5:05 PM CT: first soccer locks and grades (scheduled checks) - all three worked
- EPL BRE-EVE, Serie A MON-FIO, La Liga LEV-ELC: each locked from the 19:43Z board ("the feed, one run earlier"), 17, 1 and 16 minutes
  before kickoff, and graded: record.json shows 1 match in each league. Serie A and La Liga graded their starters too (players 1; 20 and 22
  player rows); EPL players still waiting (pmatches 0) until the season file has the match - expected. Serie A's lock was 1 minute
  before kickoff: fine today, thin margin; watch it on the weekend slate. One match proves the plumbing, not the model.

## 11/23 5:30-6:10 PM CT: passing TDs get a + on the matchup boards (owner: "How come I can't add passing TDs from the matchup boards")
Why they were missing: the boards are built from the sheet's leg board, which has no Passing TDs market; FanDuel's passing-TD legs
(11/19) are priced only inside build_builder.py (newmkt.Pricer with the team total). So the QB "pass TD" box had no FanDuel note and no +.
Now build_boards.py prices them the builder's way right after the game blocks are read (newmkt.Pricer, the team's projected points as
the team total, raw rounded to 4 places, calib.shown) into PTD_LEGS: the QB box shows "FD 3 -0.6 -128 +" like the yards boxes (the
difference to one decimal), and every rung rides in the page's slip data. PTD_LEGS is kept OUT of LEGS, so the boards' listed parlays,
script plays and picks do not change. tests/boards_ptd.py (port 8891, in the pre-publish set): the embedded rungs equal the builder's
chance and price exactly, the + is on screen in the Projections view (phone light/dark, desktop) and a tap puts the rung in the betslip.
Not covered: the builder's questionable translator (it re-prices a questionable player's legs; the test would show the gap).

## 11/23 7:21-8:10 PM CT: the boards' weather label (owner: "It's raining in DC why does it say clear night" / "It's literally pissing down rain. I'm pissed.")
The game card's weather is Open-Meteo's KICKOFF-HOUR FORECAST (the weather step, hourly). For CIN-WAS it gave 3-15% chance all day and
it rained hard. Our label made it worse: "Rain likely" at 4-7% whenever the forecast typed the precipitation as rain, "Clear night" at
6-8%, "Cloudy" at 15% - it flipped five times through the day - and after kickoff the card kept showing the forecast as if it were the
weather. build_boards.wx_block now: chance alone decides (dry forecast under 5%, "N% chance of rain" to 30%, Rain possible 30-59%,
Rain likely 60%+, Windy, Snow possible/likely when typed snow at 30%+), never "Clear", and a card built after kickoff reads
"Pre-game forecast: ...". tests/wx_label.py (no port; in the pre-publish set). NOT done: live conditions after kickoff (the ESPN game
feed may carry them - look before wiring), the Rain watch risk flag's own thresholds (risk side; check where the flag reads the forecast).

## 11/24 ~9:10 AM CT: IR players no longer get an "out this week" push every week (owner: "I don't think we need all the push notifications from players that are already on IR that they'll be out this week. Only if there's a player going on IR or returning from IR")
- Why it happened: the Tuesday roll re-dates every Weekly Availability row to the roll day, so newsFinds / teamFinds (rows dated today or
  yesterday) pushed "X is out this week" for every big name already on IR. On this morning's real mirror the old code would push 14 names
  (Jalen Hurts, Lamar Jackson, Davante Adams, Terry McLaurin ...); the new code pushes 3 (Drake Maye, Daniel Jones, A.J. Brown - none an IR row).
- push/slip-alerts.ts: `irRow(r)` - a row whose reason or source says IR / injured reserve / reserve / status RES / PUP / NFI / out for the
  season / season-ending is never an "out this week" push (big-name or favorite team). Plain ruled-out rows (no IR) are unchanged.
- `irEvents()` (called from newsFinds): from the news feed on the release bar (one ESPN or RotoWire item, or two from anywhere, 36 h,
  prominent players): "X is going on IR" (placed on / headed to / lands on IR, "Name: Injured Reserve (Hand)") and "X is back from IR"
  (activated / reinstated off IR). Hedged or negative sentences (expected, could, may, don't place, avoids, designated to return) are not
  the event. Keys `__news__irin|<name>|<W>` / `__news__irback|<name>|<W>`; newsUp also skips a device told the same event last week.
- Not covered: a favorite-team device gets IR news only through ESPN's tagged stories (as before), not irEvents; a long non-IR absence
  (e.g. "out at least six weeks") still pushes once each week it rolls.
- OWNER STEP: redeploy push/slip-alerts.ts as the slip-alerts Edge Function. Until then the old behaviour continues.
- tests/news_up.py 23 (4 new IR checks).

## 11/23 9:40 PM CT: first MLS lock and grade (scheduled check) - worked
St. Louis v LAFC (playoff Round One, game 1 of a best-of-three; ESPN event 401933728) kicked off 01:15Z (7:15 PM CT, not 7:00 as the
check expected). Locked 8 minutes before kickoff from the 01:07Z board ("the feed, one run earlier"), lineups true, 40 player rows.
Settled in regular time 3-2 STL: ESPN state "post", detail "FT", period 2, clock "90'+13'", stype 13837 for the playoffs; so no
"FT-Pens" case yet and nothing under "beyond" (the record's beyond list is empty, as it should be). record.json: 1 match, players graded
(21). The series' later games (11/29 at LAFC, 12/3 at STL if needed) are on the scoreboard as "Scheduled". The penalties rule is still
untested on real data - watch the first match that goes to penalties.

## 11/24 2:05-3:40 PM CT: Week 12 clean-up and "weather we can trust" (owner 11/23 7:41 PM: "do all of that"; 11/24 2:02 PM: "do everything you can do")

**Health check (two FAILs this morning).** (1) "IR players still projected" - the 'AUTO - IR Registry' tab is the owner's 10/8 list and is
never refreshed; Legette, Sampson, Ja'Kobi Lane, Savion Williams and Demarcus Robinson are all ACT on nflverse roster_weekly Week 12, so
their rows (22, 26, 30, 33, 75) were marked ACTIVATED with the roster weeks as the source. Check passes. To do it again: download
roster_weekly_2026.csv with curl (gh release download is refused here), read each flagged name's status by week. (2) "One starter per
role" - this morning's depth-chart rows left SEA with no RB1 (Wilson moved down, nobody up: added Charbonnet forced RB1), GB with two
(Kaleb Johnson forced RB1 while Jacobs stayed RB1: added Jacobs QUESTIONABLE, finger, forced RB2 - officially questionable for Wednesday,
coach said unlikely), ARI with two QB1s (Beck forced QB1 from ESPN's chart, Josh Johnson by auto succession after starting 11/22).
ARI is NOT resolved: no starter is named for 11/29; Beck's row now says QUESTIONABLE (back). Re-check on the first practice report.
Lesson for the depth desk: a forced-role row that moves one player must leave the team with exactly one starter - check the health tab
after writing depth rows. Croskey-Merritt's OUT row (from a roster file read before his activation posted) was set ACTIVE - he played Monday.
**Slip log rows 63-81 graded by hand** (grade_assist cannot read "(-182)" price suffixes): 3 won, 16 lost; column K carries the reason;
"weather" is now a fourth reason tag beside thin role / wrong script / bad luck.

**Weather.** The single kickoff-hour Open-Meteo forecast is replaced, per open-air game, by `.github/wx_multi.py` (on main; feeds job,
every 10 minutes; far-off games are re-asked hourly):
- Five readings: Open-Meteo's default, ECMWF, ICON and GEM (one request, `models=`), and the National Weather Service's hourly forecast
  (api.weather.gov, two requests, needs a User-Agent; re-asked every 50 minutes, 20 inside six hours of kickoff). GFS was dropped after
  the first live run: the default gave identical numbers. All five answered on the first live runs (2:22 and 2:27 PM CT).
- The wettest chance over kickoff to +3 h is what column M ("Precipitation Chance %") carries; rain amount is the largest sum of any run.
  Wind / gust stay with the default forecast (window max) so the Wind flags do not multiply.
- Inside 3 hours of kickoff and during the game: Open-Meteo `current` + `minutely_15` - column N ("Field Condition") says "rain now" or
  "rain within 2 hours". Column P carries "forecasts LO-HI%". Column G says how many forecasts the row stands on.
- Risk tier: HIGH = wind 15+ / gust 28+ / snow / 60%+ in any forecast / rain now / 0.10 in+ with 40%+ behind it / 25F or colder;
  MODERATE = wind 12+ / 30%+ / rain within 2 hours / 0.10 in+. If the module fails the old single-forecast row is written (feeds.py).
- weather.json gained "detail" (per game "T1|T2": pops by source, look, missing). `wx_score.json` (feeds branch): the last forecast before
  kickoff, then four hours after kickoff what the nearest NWS station reported (wet reports, mm) - `python3 wx_score.py <clone> [week]`
  prints the scorecard (caught / missed / false alarms). **Add it to the Tuesday run's summary.** The file is never restarted after a
  failed read.
- Generators: flags.py Rain flags follow the chance (60%+ or rain now = bad for QB/WR/TE, good for RB; 30%+ or rain within 2 hours =
  watch) - never the forecast's rain "type" alone (that put "Rain watch" on every CIN-WAS player at 4%). build_boards.wx_block:
  "Raining at the stadium now" / "Rain moving in", "forecasts disagree: 8% to 70%" at a 25-point spread, the title names the sources;
  the feed's MODERATE now maps to the card's MED style (it never matched before).
- Alerts (push/slip-alerts.ts - OWNER MUST REDEPLOY, together with this morning's IR change): its own forecast is merged with the feed's
  detail (the worse of the two), "rain possible" from 30% (was 40), and rain seen on the last look is its own one-time push
  (`wxnow|<gid>`), also to the owner's promo watch. Until the redeploy the alerts still go by the old single forecast.
- Tests: tests/wx_multi.py (module on made-up answers, the feed's fallback, the alert merge under node), tests/wx_label.py.
- Not done: nothing reads ESPN's in-game weather; the scorecard has no page yet; soccer boards have no weather at all.

## 11/24 7:55 PM CT: THE ENGINE IS PRIVATE (switch set by the owner)
The owner made the token and set ENGINE_TOKEN / ENGINE_REPO (and, he reports, MIRROR_URL / MIRROR_TOKEN on the alert function - not
verifiable from here). Verified: the 01:54Z sheet-mirror run wrote only to the archive repository; the 01:57Z reprice run checked the
generators and the mirror out of `joeymccarrick1/betsweep-site-archive` (log: "Syncing repository"), published, and no token text is in
the log; price-moves and feeds-sports succeeded.
**From now on:** generators are pushed to the ARCHIVE repository's `gen-overrides` (that is what the jobs build with):
`git push -q https://github.com/joeymccarrick1/betsweep-site-archive.git <SHA>:refs/heads/gen-overrides`, and - until the scheduled tasks
are repointed and the public branches deleted - ALSO to origin `gen-overrides` so those tasks do not work from an old copy. The sheet
mirror is read from the archive: `git -C /home/claude/work/sm fetch -q https://github.com/joeymccarrick1/betsweep-site-archive.git sheet-mirror && git -C /home/claude/work/sm reset -q --hard FETCH_HEAD`.
The public `sheet-mirror` branch is frozen at 01:36Z 11/25 and goes stale. Still open: repoint the scheduled tasks (owner's OK needed),
then the owner deletes the public branches (tools/engine_move/README.md steps 7-8). Undo: delete the variable ENGINE_REPO.

## 11/24 8:50-10:30 PM CT: six items the owner approved ("1. Probably Beck but he's questionable. 2. Do it 3. Do it 4. Yeah fix that. 5. Yes please work on this. 6. Yes.")

**1. Arizona's quarterback.** 'AUTO - Weekly Availability' row 92: Josh Johnson, Forced Role "DEPTH / CONTEXT" (owner: Beck is probably the
starter at WAS 11/29, questionable). Row 80 keeps Carson Beck QUESTIONABLE + forced QB1. Health check "One starter per role": 32 teams OK.
**If Beck is ruled OUT, remove row 92** (Johnson then starts by succession). The only FAIL left tonight is "FanDuel odds fresh" (14 hours
old - the sheet's own refresh; nothing to fix from here).

**2. Weather scorecard on Tuesdays.** Step 5 has a "Weather scorecard" paragraph: `python3 wx_score.py <clone> <GRADED WEEK>` and the season
run; both tally lines go in the dev-log row and the summary, and a "<-- MISSED" game is said first. Tonight: 0 graded, 12 waiting (the
file starts with Week 12).

**3. Passing TDs in the builder's game-ending check.** scenario.py: a "Passing TDs" leg now gets l["sc"] (its chance under each of the
game's four endings) from the sheet's tested row `QB1|passing_tds` in 'AUTO - Script Multipliers' (1,752 quarterback games 2022-25:
x1.341 leading by 10+, x0.749 close and low, x1.47 shootout, x0.706 trailing by 10+). The leg is a binomial count (newmkt.PTD["n"] = 8),
so each ending scales its mean (`_bin_q`, `_bin_ge`) and the four are mixed back to the shown number like every other leg. No row on
the sheet, or no role for the player = no ending numbers. Completions / interceptions / rush attempts have no tested row and stay
without. tests/new_markets.py part 1b (6 checks) and one built-board check (80%+ of passing-TD legs carry sc and mix back).
Still open from the 11/23 note: the "his back ran one in" split on Tuesday's passing-TD scorecard.

**4. The ladder flip (calib_floor, found 11/23).** calib.ladder(rungs, market) + calib.ladder_legs(...): after the floor cut, a rung the
CUT lifted above the rung under it is brought down to it (only pairs whose plain blend was in order; a pair the blend itself has the
other way round is not this rule's). Called once after each shown-% pass in build_builder.py (prints "ladder pass: N rung(s) ...") and
in build_boards.py - one rule in calib.py. The move is at most the taper's step (Diggs 11/23: 51+ 0.5146 -> 0.5133; both read 51%).
Unders are not touched (one main line each). home.py already skips rungs above 85% of the projection; faceoff.py's 80 / 100 rungs are
20 yards apart; hrswap.py prices another book's single line. tests/calib_floor.py: 7 new checks; the builder check now expects the
formula THEN the ladder rule, and the "no ladder upside down" check can no longer go red by the day's data.

**5. College football lock-and-grade (before the title games 12/4).** `sports/cfb/grade.py`, run from sports/cfb/publish.py main on every
feeds-sports run (new args --prev, --site, --no-grade, as the soccer step has).
- LOCK at kickoff from the last board built before it: the posted spread and total, what they imply, our rating (cfb/locks/<day>.json).
  No board from before kickoff = MISSED, never graded. A game locked with no line is graded on our rating alone.
- GRADE on ESPN's final, overtime included: each margin's and total's miss (line and ours), who had the winner, each win chance's
  squared error, and our rating's side against the spread and the total - every game, and only where the rating sat apart (3+ / 4+
  points: build_cfb.NEAR / NEAR_TOTAL = grade.APART / APART_TOTAL - keep them equal). Postponed / canceled = set aside.
- RECORD cfb/record.json: every graded game as a row; totals always re-added from the rows (grade.totals).
- **On main:** `.github/feeds_sports.py` GRADING carries "cfb/locks/*.json" and "cfb/record.json" forward (site commit 95713855d,
  selftest 32/32). It went to main BEFORE the generators, as the soccer note says it must.
- The page (build_cfb.py record_block): nothing with no record; "Grading has started" with how many are waiting; then "Graded so far" -
  the line beside our rating (margin, total, winner), our side against the spread and total, the games, what was left out, and "Too
  small to judge by" under 30 games. A newly graded game moves the page's signature (|rec:...).
- tests/cfb_board.py grader(): 13 checks. Watch the first real lock on 12/4 (feeds-sports log line "cfb grade: locked N ...").

**6. Three-way soccer prices.** ESPN's posted home / draw / away prices were already on every board (`line`) and in every lock.
- sports/epl/grade.py `market(line)`: the three prices as chances with the book's cut taken out evenly (plus over 2.5 when the posted
  total is 2.5 and both sides are priced); None unless all three are there and they add up to a book's cut (100-135%).
- grade_match: a match locked with a price is scored on the result for the model AND the price (S["mkt"]: n, model, price, mll, pll,
  mtop, ptop, and on / omodel / oprice for over 2.5). Older rows gain the sums at zero (norm), so the comparison counts only matches
  that had a price at the lock. summary()["mkt"].
- The page (build_epl.py, all five leagues): `price_strip` under the four tiles - each price, "price N%" (cut removed) and "model N%";
  the book named, "not FanDuel", "Not a pick". The record block gains "Against the posted price" (model vs the price, who is closer)
  and says the price is the bar the model has to beat. The signature still ignores a price ticking (line_sig), so the strip says
  "when this board was built".
- tests/epl_grade.py (+5), tests/epl_board.py (+3).

## 11/24 9:51-10:20 PM CT: "-20u or -25u" on My BetSweep, and two cards with one id on the MLS page

**Units (owner 9:51 PM: "On week 11 for a lot of my bets it's saying a lot of the bets were -20u or -25u. That shouldn't be the case").**
A saved slip's `stake` field has two writers that mean DOLLARS - the Live page's "stake $" box (build_live.py slipstake) and an imported
FanDuel screenshot's "TOTAL WAGER" (slipimport.py) - and one that means a unit (the builder saves `stake: 1`). /me/ read all of them as
units, so a $20 loss was -20u, the weekly profit bars and the bankroll tracker (units x the week's unit) with it. account.py ME_JS now has
one rule, `wagerOf(s)` / `stakeU(s)` / `unitNow()`: a stake that is not the builder's default 1 (or any imported slip, or a `wager` field)
is dollars; units = dollars / the bankroll tracker's unit (bankroll now x its percent), and with no tracker the slip counts 1 unit. The
row shows "1u ($20 bet)". Nothing stored is changed - the fix is in how the page reads it, so old weeks correct themselves on load.
tests/stake_units.py (4 checks, node; in the pre-publish set). Not done: the Live page still labels the builder's default as "$1.00".

**MLS: two cards, one id.** San Jose v Houston twice on one board (11/24 and 12/2, same home side) gave two matches the key SJ-HOU:
tests/soccer_leagues.py failed "ships its board" on tonight's feed, rightly. build_epl.unique_keys(B) (called by build_epl.py and
build_soccer.py before the page and the shipped board are written): the later match's key gains its US Central date (SJ-HOU-1202).
**tests/page_tight.py:** "one line on most cards" was a dry-week fact (9 of 16 Week 12 games carry a weather risk tag); the rule is now
two lines at most and one line on every card without a HIGH / MED tag.
**The 8:38 PM reprice failure** was nflverse's snap-count file answering an error for a minute (curl 22 in "role rising"); the 9:20 PM run
passed. An outside file missing for one run fails that run and the next one publishes - nothing was changed.

## 11/24 11:39 PM CT: the boards' slip showed +8204 for a slip FanDuel pays +2924 (owner: "What can we do to better predict parlay odds")

Eight legs, all GB-LA (Watson 70+, Stafford 200+, Love 250+, Golden 60+ and anytime TD, CJ Daniels 15+, Kyren Williams anytime TD and
20+ rec). +8204 is exactly the eight prices multiplied: **the boards page's own slip panel (template.html, "Target FanDuel price" /
"FanDuel price ... legs multiplied") never got the same-game estimate the builder has had since 11/17** (sgp.py, build_builder.py
slipPrice). FanDuel's +2924 is 36% of the multiplied payout - inside what we have measured for 7+ legs (median 29%, range 6-61%).
- Saved as a quote: research/sgp_quotes_owner.json (15th owner quote, week 12). The fit files were NOT refitted tonight (this tree's
  in/ and out/ are stale); Tuesday's step e2 picks it up.
- Proposed, waiting for the owner's word: (1) give the boards' slip the builder's same-game estimate and "about" mark, one shared
  function; (2) fit the discount by what the legs ARE, not only how many: same-player pairs (yards + TD), a QB with his own receivers,
  both QBs' overs with receivers on both sides - the long slips are where the error is (14% median at 5+ legs against 4% at 2-4);
  (3) keep every price typed into the builder's "Type FanDuel's price" box as a quote (today it lasts one visit) so the fit grows by
  itself; (4) show a range, not one number, at 7+ legs.

## 11/24 11:42 PM - 11/25 12:30 AM CT: two lines of one bet on a slip; the boards' slip gets the same-game estimate

**Slip clash (owner: "Matt Stafford +200 from the builder and then ... +275 from the today page ... those 2 legs conflict and won't
work on FanDuel").** Every page writes the same slip key (bs_slipk_w<W>, "player|market|line") without looking at the others.
`slipclash.py` CLASH_JS is appended to /account.js (build_site.py), which every page loads: when the slip holds two or more keys with
the same player and market (an Under counts as its Over's market; Total / Spread / Moneyline are not judged), a bar above the bottom
tabs names them, says FanDuel takes one line per player and market, and offers "Keep <line>" for each and "Leave both". Keep rewrites
the key without the other line(s) and reloads the page; nothing is removed without a tap. It watches every write of the key
(Storage.prototype.setItem is wrapped), the storage event, and pageshow. tests/slip_clash.py (17 checks, port 8896).

**The boards' slip (owner 11:44 PM: "Okay we can do your suggestions for the odds fix").** template.html `slipDec(ls)` = the builder's
slipPrice: per game with 2+ legs, exp(-c (n-1)^p) / FanDuel's implied chances joined with our correlations; `SLIP_DATA.sgp` carries c
and p from sgp.py. The price cell reads "FanDuel price (about) ≈ +N - same-game estimate - FanDuel pays less than the legs multiplied
(+M); its betslip has the real price"; the slider is labeled "Target price (legs multiplied)" on a same-game slip; saved-slip rows
and the share text use the estimate too. **The owner's eight-leg GB-LA slip now reads ≈ +2782 against FanDuel's +2924 (it showed
+8204).** tests/boards_sgp.py (10 checks, port 8897).
- Still to build from his yes: fit the discount by leg type (same-player pairs, a QB with his receivers), keep every typed FanDuel
  price as a quote, a range at 7+ legs. The estimate's own error is the remaining math: 4% median at 2-4 legs, 14% at 5+ (13 quotes).

## 11/25 10 AM CT: the same-game price - better math, a range, typed prices kept (owner 9:52 AM: "Do it")

**What the quotes say (35 of them, each slip priced by a fit that never saw it).** Tried and NOT better than the formula in use
(exp(-c (n-1)^p) / FanDuel's chances joined with our links): a term for same-player pairs, one for a QB with his own receivers, one
for other teammates (all three fit to zero); our links scaled 0.6x to 2x (better median, worse on long slips); a cut that grows with
the price itself (worse everywhere). One thing is in the misses: the formula says too long a price on slips full of long shots and too
short on slips of heavy favorites (miss vs count of legs under 45%: r = +0.40). "Count + a cut per long-shot leg" has a better median
(0.059 v 0.068), mean and 7+ error but a worse 5+ median (0.190 v 0.118) - so it is NOT in use. Scratch: /tmp/sgpx1.
- **research/sgp_discount.py now tests that candidate on every refit** and promotes it only if it is no worse on all four measures
  (median, mean, 2-4 legs, 5+ legs) and better on two, with 30+ quotes. Output: "dog" (0 until promoted), "dog_under" 0.45, "variants".
  sgp.py price(n, joint, s, books) and both pages' JS already apply "dog", so a promotion needs no code.
- **A range beside the estimate.** The fit writes "spread": the 80th percentile of the left-out misses by the slip's longest same-game
  group (today x/÷ 1.10 at 2-4 legs, 1.27 at 5-6, 1.57 at 7+). sgp.SHOW_RANGE = 0.20: where the miss has been that big, the builder and
  the boards' slip print "likely +A to +B" (groups' misses add in quadrature). The owner's eight-leg GB-LA slip: about +2820, likely
  +1757 to +4494 (FanDuel +2924). The owner agreed to 7+; the rule is by measured miss, which today also covers 5-6.
- Refit today on week 12 data: c 0.00343, p 2.5, 35 quotes.

**Typed prices kept.** build_builder.py sgqSend: when a signed-in reader types FanDuel's price, the slip's legs, FanDuel's leg prices,
the typed price and our estimate go to the database (`fd_quote_add`), once per slip and price. Signed out = nothing is sent.
- **sql/fd_quotes.sql - the owner runs it** (no secret in the file; `fd_quotes_dump` checks the cron secret already in feed_private).
  Until he does, the page's call fails quietly and the job step writes no file.
- **UPDATE 11/25 12:03 PM CT: the step IS on main now** (site commit 83bac5a5b, after the owner's "Yes push the job step"; he also ran the fd_quotes SQL). Verified: the mirror carries `in/fd_quotes.json` (0 rows so far). The note below is history.
- **Drafted, NOT on main yet (11/25 10:25 AM: the push of a job change was refused for the session; it waits for the owner's plain
  yes):** tools/fd_quotes_job/fd_quotes.py (goes to `.github/fd_quotes.py`) + sheet-mirror.patch (one step in sheet-mirror.yml, env
  FEED_GRADE_SECRET): asks the database for the rows and writes in/fd_quotes.json into the mirror. Never fails the job, prints no
  secret and no row. Until it is on main, typed prices collect in the database and wait.
- research/sgp_discount.py site_quotes(IN): merges the mirror's rows into research/sgp_quotes_site.json (kept only if it can be a
  same-game price: 2-12 legs, real prices, two legs in one game, 3%-160% of the legs multiplied, not the legs multiplied itself; newest
  per identical slip) and fits them as "typed on the site". **Tuesday step e2: commit research/sgp_quotes_site.json with the refit.**
- Imported FanDuel screenshots are NOT used as quotes: a betslip shows no leg prices, and ours may have moved since the bet.
- The row keeps the account (daily cap of 60, and deleting an account deletes its rows); the dump never returns it. Privacy Policy
  wording is the owner's: asked 11/25.
- tests/sgp_fit.py (9), tests/sgp_price.py (+1), tests/boards_sgp.py (+1 per theme).
- **Found by the full set on Wednesday's data (11/25 11 AM), not by this work:** (1) hunches.py eng_qb never asked the builder about its
  leg, so "Kirk Cousins against a defense that gives up passing TDs" was Backed with a leg flagged "Backup QB". It now adds the same
  "The builder flags this leg" case against as every other engine (verdict Mixed). (2) tests/new_markets.py: the passing-TD column is
  written only for games with 15+ pass attempts, so the check is "one such game, and none with 150+ passing yards without it".

## 11/25, 1:00 PM CT: Week 12 WR-CB chart loaded; owner's Packers read
- **Loaded** (owner upload NFL26_CS_WRCB_Week_12.pdf, 2 pages): 'AUTO - WR CB Matchups' rows 503-598, 96 receivers, 32 offenses, no
  byes, 3 shadows (Olave by D.J. Turner, Metcalf by Surtain, Carnell Tate by Travis Hunter). `wrcb_load.py ... --check` on the
  mirror: 0 mismatched cells. Column G text was hand-set to "full slate; no byes" (the loader prints "full slate;  on bye" when
  there are no byes - cosmetic, fix in the loader when next touched). **The tab is at row 598 of the mirror's 2500.**
- Clay coverage edges: London, Lamb, St. Brown, Golden, Collins, Parker Washington, Jefferson, Smith-Njigba, Evans. Tough coverage:
  Zay Jones, Fehoko, Iosivas, CJ Daniels, Atwell, Chris Bell, Jennings, Malachi Fields, Tez Johnson, Godwin.
- Slip read: GB wideouts carry the sheet flag DIFFICULT (LAR ranks 31st v left WRs) though Clay's own delta favors Golden and
  Watson; all three Rams wideouts have negative deltas. Thursday receiver legs in the logged slips pass the corner check (Burden
  FAVORABLE; Pickens, Flournoy, Lamb NEUTRAL). research/slipcheck/statcheck.py reads the corner from the BUILD's evidence, so it says
  "not on chart" until a build made after the load - read in/wrcb.json directly, or rebuild first.
- Slip log rows 85-94 hold the Thanksgiving-week chat slips (93-94 are the owner's-read Packers slips). None posted as a promo.

## 11/25 late: saved-slip rows on My BetSweep, and the FanDuel share link on an imported slip
- **Slip rows** (owner screenshot 11:19 PM, "Make this look better"; account.py ME_JS + its CSS): name and result chip on one line, the
  meta line under it (price with thousands separators via `oddsC`, units won or lost colored in `.pl.up` / `.pl.dn`), "One leg away" in
  a quiet box, then one action row (`.sla`: Bet / Load into betslip / Post to Social, with the Legs button at its right - the Legs
  button now lives INSIDE `.sla`, and its handler toggles `closest('li')`). Legs open one per row (`.legs .lg`: icon, label `.ln`,
  result `em.ra` on the right, no brackets). Tests still read the first `<b>` as the name and `.res` as the result.
- **"not played yet"**: while a week is read live from ESPN (`d.live`), a leg with no stat line says "not played yet" when its game
  (the slip's game map) is not among the finished ones, or, with no game on record, while any game of the week is still open
  (`d.open` = scoreboard events not final). "no stat line yet" when his game is final. Tuesday's file keeps "no box score (did not
  play?)". `noBox(d, gid)` in gradeKey. Before this every Thursday leg under a Wednesday-night slip read "did not play?".
- **FanDuel share link on import** (owner 11:22 PM: "people can add the fanduel link when they import a slip ... use directly to
  fanduel from people's slips on socials ... each legs url as a backup"): each screenshot block has an optional box (`.implink`).
  `fdCode()` (slipimport.py, also `BSImport.fdCode`) accepts ONLY https://[xx.]sportsbook.fanduel.com/addToBetslip?...shareCode=<4-16
  letters/digits> and keeps the code; anything else typed stops the save with a note naming the screenshot. The slip is saved with
  `sc` (the code) and `fd` (the link rebuilt on FanDuel's address), so its row gets Bet on FanDuel. Posting the WHOLE slip to Social
  puts the code on the first leg of the post (`legs[0].sc`; no new column, the post guard does not check leg keys). The feed's
  `shareUrl(ls)` rebuilds the link from a code that passes the same pattern and uses it while no leg has kicked off; otherwise the
  leg-by-leg link (`fdUrl`) as before. Save slip on a card stores the same link. A share link is the poster's word for what is on
  his slip - the card's legs are still what we grade. Tests: fd_share (new, in the prepublish list), import_batch, me_livebox.
- Not done: a share-link box on builder saves or on the post form itself; ask before adding.

## 11/25 11:40 PM: Parlay Builder - position folders in an open game, tighter cards
- Owner: "There's too much scrolling on the parlay builder ... go by position group as folders and also make everything more compact."
  An open game was one card per player in a single run: CHI-DET had 18 players and stood about 6,900px tall on a phone.
- **Folders** (build_builder.py `renderGames`): under each team an open game lists a folder per position - Quarterbacks, Running backs,
  Wide receivers, Tight ends (`.pgrp` > `button.pgb[data-pg="game|team|pos"]`), each naming who is inside by last name. All start
  shut; a folder's cards are drawn only while it is open (`openPos`, kept across re-draws; the click handler sits just above the
  game-header one). The same game is about 760px with the folders shut. `pgMarks()` (called from `renderSlip`) keeps an "N in slip"
  pill on each folder without re-drawing the games.
- **Tighter cards** (`.gbody.cmp` only - the Search list keeps the old card): the matchup pill, player page link and snaps chip run
  across the full card width under the name (`.pcn{display:contents}` on a three-column grid), the "TEAM vs OPP · kickoff" text is
  dropped there (the game card already says it; `st.view === 'games'` in `card()`), smaller paddings.
- **Fixed on the way**: on phones the prop box ran past its card - `.pc .pcb` was a grid with an auto column, so a long chip row
  ("best rung", "proven zone") widened the box and cut off the 3+ button and half of "+ Add". Now `minmax(0,1fr)` up to 900px, the
  segment row wraps, and the chips wrap inside the model column.
- Tests that open a game now open its folders first (builder_fold, inactive_block, new_markets); builder_fold carries the folder
  checks. Anything new that looks for `li.pc` inside `#games` must open a folder (`.pgb[aria-expanded="false"]`) first.

## 11/26 late: team helmets (owner: "Use this all over the site to represent the NFL teams")
- **The pictures are the owner's**, 32 phone screenshots sent in chat in alphabetical order (the second batch ran Raiders, Rams, Chargers -
  read by the art, mapping sent to him). They are cropped to the helmet and resized, nothing else: `assets/hm/<team>.webp` (100 px) and
  `<team>-l.webp` (220 px), 344 KB for all 64, named by the site's own codes (`la`, `was`). Originals: /home/claude/helmets1/src.
  They have a dark studio backdrop, so each shows as a dark tile. Never redraw or flip one (LV and SF carry letters).
- **How it works:** `helmets.py` holds the team list, `hm(t)` (a small labelled helmet, empty for a non-NFL name) and `css()`.
  build_site.py copies assets/hm to /s/hm/ and adds the rules to the shared stylesheet. Any element with `data-hm="<TEAM>"` gets the
  helmet as its background, the abbreviation stays in the markup, and its width follows its height at 5:4. So the old colour badges
  became helmets by gaining one attribute: brand.py `badge()` (boards, receipts, First TD), build_teams, build_dossier, build_players,
  and the JS `badge()` in build_builder and build_live. NBA / CFB / soccer badges are untouched.
- **New spots on Today:** a helmet before each team on the slate rows, a row of both helmets per game on a promo card (`_phm`), and a
  helmet before a leg's player when the leg knows his team. A game that has kicked off has no game id on the card, so its helmets drop.
- **Not done yet:** helmets beside legs in My BetSweep and Social slip rows, share images and promo posters, promo pages' own header.
- tests/helmets.py (no browser) is in the prepublish list.
- **Also 11/26 (not in the book until now):** scheduled tasks cannot clone the private archive (no credentials in task sessions) and
  stop, by design - the owner has to attach the repo to the 12 tasks. PROMO rows 68 and 70 were set to Missed by hand because
  home.built_state grades player legs only (moneyline / spread / total legs are not graded at build time); fix offered, not approved.
  Promos w12-5 (Turkey Day Geemer) and w12-6 (Daily Sweep: Pass the Stuffing, price is our estimate) posted.

## 11/27 1:00 AM: helmets cut out, away left / home right, facing each other
- Owner: "Take the black background out of the photos ... away team on the left with the home team on the right ... flip the logo so that
  the helmet faces the other way on the right side ... make that whole section look better." Then, mid-build: "just use these in case we
  ever have to change to these. In the mean time use the actual NFL logos where it makes sense." **Official logos: not sourced or drawn
  by me.** He was told to send the 32 files; they would be used as given. Until then his helmet set stays up.
- **Cut-outs:** /home/claude/helmets1/cut.py + cut2.py (OpenCV GrabCut for the shell; the facemask outline is one template taken from the
  Cowboys picture - silver mask, separates cleanly - and fitted to each picture by scale and shift, because a black facemask cannot be told
  from the backdrop). The space between the bars stays dark. Output assets/hm/*.webp with alpha, 110 and 240 px, 573 KB for 64.
- **Logos lifted from the shells** (logo.py, /home/claude/helmets1/logo/*.png, transparent with a thin white edge): made, not shipped.
  About a third carry a stray piece of stripe. Kept as backup material.
- **Layout:** helmets.css() - no tile, drop shadow, `.tm.b` / `.gteam.r` / `.ghd2 .t.r` helmets mirrored (never LV or SF: lettering).
  Board header (`.hd.hmh`): helmet above the abbreviation, outside edges, "· away" / "· home" after the nickname (`.ah`, schedule only).
- **Away left, home right, header only:** build_boards (game_for), build_builder (`sides(g)`, g.home), build_live (`sides(g, s)`,
  g.info.home - Live's data was already home-first, so its header now turns). A neutral site keeps the data's order. The columns and
  script bar under a board header are still in a-b order.

## 11/27 9:45 AM: official team logos up, the helmet set kept as the fallback
- Owner sent 32 official logo files in chat (alphabetical; second batch ran LV, Chargers, Rams) and asked for the white backgrounds out.
  **They are his files, used as given:** /home/claude/nfl1/prep.py removes white only where a file was not already transparent (ATL, CHI,
  CIN - plus the two see-through holes in the Bengals B), trims the empty margin, resizes. Nothing redrawn. The Titans file is a round
  T-and-stars mark, not the usual one - used as sent. Output `assets/nfl/<team>.webp` (120 px longest side) and `-l` (260), 494 KB.
- **`helmets.SET`** is the one switch: `"nfl"` (logos, up now) or `"hm"` (his helmet set). build_site ships only the set that is up, to
  /s/<set>/. Logos are never mirrored and carry a thin light edge so navy marks read on the dark theme; the helmet set mirrors the
  right-hand side. To go back to helmets: set SET = "hm", full set, publish.
- I did not source or draw any official logo. If he asks for more official marks (NBA, colleges, the league shield), same rule: his files.

## 11/27 11:00 AM: all-time winners on Social; Black Friday house slips; wordmarks staged
- **All-time winners** (owner: "anyone who's posted a slip no matter who's tailed gets saved on social"): under the Cashed tab, below this
  week's winners, every open post whose stored `result` is `won`, any week, newest first, up to 300 (`loadAllWon` / `allWonHtml` in
  social.py). It reads the grading job's stored result, so no box file and no new SQL: the "read open" policy already allows it. A
  winner only appears once the social-grade job has written `won`. This week's slips and the five shown as last week's are skipped.
- PROMO rows 73 (w12-7 Daily Sweep: Doorbuster) and 74 (w12-8 Rain Check) posted on the owner's word, both at OUR ESTIMATE; row 72 set
  to Hit at FanDuel's +259 from his settled slip.
- **Wordmarks:** 32 files from the owner in /home/claude/nfl1/wm_src, white removed by wm.py into wm_out (letter counters included; the
  Rams and Commanders files were already clear). He chose a thin light outline for dark mode. Not on the site: placement not agreed.

## 11/27 noon: team wordmarks on the site (owner: "I like it add them! I definitely want them on the phone")
- `assets/wm/<team>.webp` (owner's files, white removed, up to 360 px wide, 432 KB for 32), shipped to /s/wm/ by build_site.
  `helmets.wm(t, text)` writes `<span class="wm" data-wm="GB">Packers</span>`: the picture is a background, the name stays as text.
  A thin light edge (two 1px drop shadows) keeps black and navy marks readable on the dark theme - his choice.
- **Where:** board headers in place of the nickname (phone: own row under the logo and abbreviation, 112 x 20; wide: 190 x 34);
  team page title (and that header's badge is now the logo too); a promo page for a one-game slip gets logo + wordmark for both teams
  under its title (shortlinks `_mu`; "@" only if the promo row carries `home`, else a dot).
- The away / home tags moved from after the nickname to beside the abbreviation (`b::after` / `b::before`).
- The Rams file is a logo-and-name lockup and reads small; the two-line marks (Browns, Panthers, Vikings, Colts) are small on a phone.
  He offered to find other files if sizing needs them.
- 11/27 12:20 PM: the owner sent replacement wordmarks for the Rams (name-only), Browns, Colts (one line), Panthers and Vikings - all
  already transparent. Swapped into assets/wm (first versions kept in /home/claude/nfl1/wm_src_v1). wm.py no longer drops pieces that
  touch the picture's edge on an already-clear file: that rule is for stray screenshot bits and it ate letters on these tight crops.
- 11/27 12:45 PM (owner, with a phone screenshot: "I love how the raiders word mark fits under the logo and LV ... Can every word
  mark fit like that?"): in a board header every wordmark now has the same width (118 px on a phone, 190 wide) and its height follows
  its own shape (`helmets.WM_AR`, written as `--war` per team), capped at 42 / 64 px so the two-line marks do not make the card tall.
  WM_AR must be refreshed when a wordmark file is replaced. page_tight passed on the patched build (68 of 68).

## 11/27 1:15 PM: logo sizing pass and more places (owner: "make sizing all over fit better ... Figure out where else we need to put the logos")
- Audit by phone screenshots of Today, Builder, Live, Social, Teams, a team page, First TD, Receipts, Stock Market, Fantasy, My BetSweep.
- **Added:** a small logo before the player's name on Parlay Builder cards (best-legs strip `.bqc`, player cards `.pcn`; JS `hmI(t)`),
  before each leg on a Social slip (posted slips via `hmI(l.tm)`, house cards via helmets.hm), and the Stock Market tile's team chip is
  now the logo (`i.sktb[data-hm]`). **Bigger:** Live header logos 30 -> 36 px tall on a phone, 40 wide.
- **Bug found and fixed:** the wordmark base rule was `.wm{...}` and Social's house cards use `img.wm` for the BetSweep wordmark, so
  from the noon publish that image was stretched to 118 px with a white edge. The rule is now `.wm[data-wm]` (tests/helmets.py checks it).
- **Left as they are:** My BetSweep slip rows (saved legs do not carry a team), Receipts (slip titles, no teams), Fantasy tools,
  share images and posters (drawn on a canvas, need their own pass), the Builder's game header (no room for a wordmark beside the score).

## 11/27 1:40 PM: outlines off; the tab bar came loose on an iPhone
- Owner 1:08 PM: "I don't think I love the light outline. It like neons too much." All drop-shadow filters are off the logos. Wordmarks
  with colour of their own have none; the black / navy ones (`helmets.WM_DARK`) keep one faint hairline on the dark theme only, or
  they vanish. If he wants that gone too, the honest alternative is a light chip behind those marks.
- Owner 1:26 PM, screenshot of Today in the installed app: the bottom tab bar sitting mid-screen while scrolling. The bar is a direct
  child of body and `position:fixed; bottom:0`, nothing in the markup moves it. NOT reproduced here (desktop Chromium). Best
  explanation: a `filter` on every logo made hundreds of composited layers (334 on First TD) and iOS dropped the fixed bar while
  scrolling. Two changes: the filters are gone, and `.apptabs` gets its own layer (`transform:translateZ(0)`). Unconfirmed until he
  says it holds on his phone. If it comes back: look at the game sheet on Today and at `env(safe-area-inset-bottom)` in standalone.

## 11/27 2:30 PM: wordmarks blanked for 30 minutes; logos on My BetSweep legs, promo posters and the Sweep says card
- **My mistake:** scoping the wordmark base rule to `.wm[data-wm]` (1:35 PM publish) made it outrank the per-team `[data-wm='GB']`
  rule, and its `background:` shorthand cleared every picture. Owner 1:57 PM: "I'm not seeing any wordmarks on the site now." Fixed in
  0ae8d3e7 (per-team rule is now `.wm[data-wm='GB']`). Lesson: tests/helmets.py checks the text of the rules, not what a browser
  paints - a painted-picture check (computed background-image on a board header) belongs in a page test.
- **My BetSweep:** build_site writes /data/pteam.json (player -> team from this week's builder data); account.py `hmFill()` puts a small
  logo before each saved leg. A spread / moneyline leg reads its own abbreviation; a player not playing this week gets none.
- **Promo posters** (posters.py `_logo`, `leg_row`): the team's logo replaces the colour bar, embedded from assets/<SET>.
- **Sweep says share card** (build_boards SWEEPCARD_JS): both logos top right, drawn when loaded; `__HMSET__` is filled from helmets.SET.
- 11/27 2:15 PM, owner: "maybe we take the word mark off the matchup boards. It just makes everything a little long." Board headers
  are back to the plain nickname (the header CSS for `.hd.hmh .tm .wm` stays, unused). Wordmarks remain on team pages and one-game
  promo pages. With the wordmarks painting again, page_tight had gone over its 600 px card limit (617) - this removes that too.

## 11/27 3:40 PM: board header is logo + abbreviation; wordmarks moved to headings
- Owner 3:14 PM: no team names on the boards ("fine with just the logo and abbreviations. Condense the sizing"), and yes to the four
  wordmark spots. Board header: nickname gone (kept as the abbreviation's title), tighter padding; wide screens put logo and
  abbreviation on one row. Wordmarks now: Parlay Builder team headings (`.gteamlist h3 .wm`), First TD game headings (`h2.wmh`),
  the team link on a player page (`a.wma`), and a one-game promo card on Today (`.wmrow.l`, home._phm), plus team pages and promo pages.
- Known weak spot: black / navy / dark-green marks are faint on the dark theme with only the hairline (his choice over the glow).

## 11/27 4:30 PM: five "liven it up" pieces (owner: "Do all of the ones you can do without me")
- **Team colour wash** behind game headers: boards (`.hd.wash`, `--wa` / `--wb` from TEAMCOL), Parlay Builder (`.ghd.wash`), Live (`.ghd2.wash`).
- **Live strip on Today:** `home.strip_js(games)`, included by build_today. Its own ESPN scoreboard read every 30 s inside a game window,
  page visible only; draws `#lstrip` (logos, score, clock, pulsing dot; that day's finals ride along) only after a live score is read.
  Today does NOT load BSLive (live.py) - home_js's `apply()` never runs there - so the strip is separate on purpose.
- **Weather picture** on slate rows (`home._wx_icons`, emoji with a label: dome, rain, snow, wind, roof can close, dry). The slate
  section is not on Today right now, so this shows wherever the slate is drawn. Boards already had weather icons.
- **Progress bar** on a Social slip leg whose game has started (`legPct`): 3 px line along the bottom of the row, no height change.
  Site accent colour, green when hit - not the team colour (the page has no colour table).
- **Cashed moment** on Social (`cashPop`): gold edge on every cashed card; the first time this browser sees a winner, one confetti
  burst (off for reduced motion). Seen ids in localStorage `bs_cashseen`.
- Needs the owner: player headshots (a source he has rights to) and stadium line art.

## 11/27 5:10 PM: one-line wordmarks, team colour on the dark theme
- Owner 4:52 PM: "edit some of the wordmarks so they just fit on one line ... get rid of the Denver and just have the Broncos", and
  on dark mode use the team's bright colour ("instead of Denver's dark blue can it be their orange"). Both are edits to HIS files:
  a crop and a tint, nothing drawn. 16 marks lost their city line (a row-gap split, keep the nickname line: /home/claude/nfl1/wm_one);
  the Vikings and Buccaneers marks have no clean gap between lines and stay as sent. `helmets.WM_AR` refreshed.
- Dark theme: `helmets.WM_DARK` maps 20 one-colour dark marks to a bright team colour; the file is the CSS mask, the colour shows
  through. Light theme shows the file itself. A surface that is dark on both themes (First TD cards) passes `dark=True` to `wm()`
  (class `dk`) and keeps the bright version. The Ravens mark (own gold outline) is untouched. The hairline filter is gone.
- 11/27 5:40 PM: the owner sent one-line Buccaneers and Vikings wordmarks (both already transparent); swapped in, WM_AR refreshed. The new
  Vikings mark is purple with its own gold outline, so it left WM_DARK (shown as the file on both themes). Older versions in
  /home/claude/nfl1/wm_src_v2. PROMO rows 73 and 74 set to Missed on the owner's word ("They both lost").
- 11/27 6:20 PM: side-by-side wordmarks fill one box (promo matchup row, First TD heading) so a pair matches - owner asked to
  "stretch or shrink" them; team page header puts the logo and wordmark on one row (`.pp header:has(h1 .wm[data-wm])`).

## 11/27 6:20 PM: wordmark pairs "meet in the middle"; defensive-TD check (numbers only, nothing changed in the model)
- Paired wordmarks: same width, height from `--wmid` = sqrt(own shape x 4.2) per team (helmets.css), after the owner found the full
  stretch wrong on the Broncos mark.
- **Defensive TD check** (owner: two defensive TDs in the DEN-PIT rain game, "something we probably could've thought of"; "run check
  and bring numbers then we can change slips"). Data: nflverse weekly team stats 2022-2026 (github.com/nflverse/nflverse-data release
  `stats_team`, files in /home/claude/dtd1, NOT in the repo) joined to in/games.csv (roof, wind, temp, starting QBs). 2,508 team-games.
  "Backup" = the opposing starter is not that team's most frequent starter that season (hindsight; it includes late-season changes).
  A defense scores a TD in 5.9% of games. Against the usual starter 5.2%; against a backup 8.9% (higher in each of the five seasons:
  7.5/6.7, 10.2/7.6, 8.0/4.1, 8.7/4.3, 11.4/2.4). Wind 12+ mph alone 6.1% (no real lift). Backup + wind 12+: 11.7% (n=60, thin).
  Per game, either defense: 11.3% overall, 13.3% with a backup starting, 17.3% backup + wind (n=52). No rain in the history file,
  so rain itself is untested. Not done: whether FanDuel's price already carries it (our feed has no D/ST TD market).

## 11/27 6:45 PM: turnover-risk flag (owner: "Build 1 and 2"); wordmark pairs centred
- `flags.Engine.backup_qb(team, struggling=False)` = any stand-in quarterback (same test as the Backup QB rule without the bottom-12
  scoring condition). New 'watch' flag **Turnover risk** on Anytime / First / 2+ TD legs of a team with a stand-in (skipped where
  Backup QB already sits). One watch point: it shows on the leg everywhere and counts toward the risk score; it does not by itself
  make a leg "Some risk". Board card: a "Turnover risk" line in the confidence flags (wind sentence only with a stand-in and 12+ mph);
  the confidence grade is not changed. **No probability was changed** - trimming the model's TD numbers needs its own graded check.
- Week 12 as built: ten teams carry it (BAL, NE, LAC, SF, MIN, IND, MIA, LV, ARI, PIT; PHI on the board line) - checked against the
  availability tab, the usual starters are OUT. Evidence in the 7:00 PM section and in flags.py.
- Paired wordmarks are centred on each other (`align-self:center`, picture centred in its box).

## 11/27 7:30 PM: the Live field wears the teams (owner: "home teams logo in the center and wordmarks in the endzone")
- build_live.py `gamecast()`: each end zone shows its team's wordmark (assets/wm), turned along the goal line and laid down as a
  one-colour silhouette through an SVG filter - white on a dark end zone, near-black on a light one (the Saints' gold); the home
  team's logo (assets/<SET>, `-l`) sits at midfield over the 50 and under the ball. `tcode()` maps ESPN's WSH / LAR; a team with no
  file keeps the rotated abbreviation. `__HMSET__` / `__HMTEAMS__` are filled from helmets.py where the page writes the script.
- The field only exists while a game is in play, so it was checked with a faked ESPN feed (/home/claude/helmets1/field.py), not live.
- He could not find stadium line art; this replaces that idea for now.
- Full set on c3a85077 (turnover flag): 63 of 66 - page_fold /news/ at 5.3 screens (a news note arrived; the page was at 4.99 of
  5.0 before, no Turnover-risk text on it), the Season card picture, new_markets QB log. stocks_page passes again.

## 11/27 8:00 PM: the Live field faces the way the header does
- Found while checking the published field: the header has the away team on the left and the home team on the right (owner 11/27,
  "away team on the left with the home team on the right"), but the field under it still had the home end zone on the left, so the
  team on the left of the header drove left. With a wordmark in each end zone the mismatch showed.
- build_live.py `gamecast()`: `X(y) = 1100 - y * 10` (the feed's yard line counts from the home goal line, so it now runs right to
  left); the left end zone takes the away team's paint and wordmark, the right one the home team's; the ball's arrow is
  `homePoss ? -1 : 1`; the win-chance line reads away then home with the likelier side in bold, and its bar is split the same way.
  Nothing else moves: the yard numbers are symmetric and the drive bar and line to gain are worked out in yards.
- tests/live_field.py (new, in the prepublish list, port 8898, 26 checks): a game from the page's own data with a faked feed -
  header order, end-zone paint, wordmark files (the feed's LAR / WSH still find la / was), the home logo at midfield, the picture
  files load, ball / arrow / line to gain / drive bar with the away team and then the home team on offense, win chance, both themes.
- Published with the Live tests, helmets, header_scroll, me_livebox and the clone-copy gate; the full set was not re-run for this
  step or for 06adf198 / 98611daf (all three touch only `gamecast()`); it runs with the next change.
- The five headings above this one said times about an hour late (5:30, 6:30, 7:00, 7:45, 8:15 PM); corrected from the commit times.
- Still unverified against a real game: the field only exists while a game is in play. First real look is Sunday 11/29.

## 11/27 9:15 PM: leg cards get three pictures; logos on the News desk (owner 8:31 PM: "I love all 8. Let's do it all")
Pass 1 of three. The shared leg card (`home.play_card`: Today's looks, every tab of /best/) now reads top to bottom: shirt + name,
the leg and its price, Model vs FanDuel as one bar, his last five games against the line with the slip button, the book buttons.
- **Jersey number.** `helmets.jersey(team, number)` draws one plain shirt shape (a CSS clip-path, the same for all 32 teams) in the
  team's two colours; `helmets.COL` holds the colours (the same pairs as brand.py's TEAMCOL - tests/helmets.py fails if they
  drift). `helmets.num(IN, name, team)` reads the number from in/roster_2026.csv (nflverse season roster, already read by flags.py,
  build_players.py, build_boards.py), keyed by name AND team, so a traded player or a shared name cannot get the wrong shirt. No
  number or no team = no shirt. The roster's headshot_url column is NOT used (photos need a licence; owner holds).
- **Model vs FanDuel.** `home.meter(x)`: `.nums.mtr` keeps the numbers as text (Model, Edge, "FanDuel needs") and draws `.mvb` from
  `--lo / --hi / --b` (the two rounded percentages and FanDuel's): grey to the lower one, the gap painted green (model higher) or
  hatched red (price asks for more), a tick at FanDuel's. The pieces are `.mv0 / .mv1 / .mv2` on purpose: I first called them
  .base / .gap / .tick and the live ticker's own `.tick` rule (live.py, padding and a border) turned the tick into a 30px block.
  The game-line card uses the same bar.
- **Last five games.** `home.leg_h5(x, season)` draws up to five bars, oldest first, from builder data `gl[player]` and the leg's
  stat key `sk` with the same hit rule as the builder's histBlock() (unders stay under, 2+ / 3+ TD need 2 / 3) - one log, one rule,
  so the card and the builder cannot disagree. Fewer than two games, a first-TD leg or a game line: no bars, the plain pill stays.
  The "4/9 this season" pill rides under the caption; any other pill (a matchup record) keeps its own place above the buttons.
  `h5(l)` in build_builder.py draws the same bars on the best-legs strip. The `.jn` and `.h5` rules are in helmets.css() (site-wide).
- **Logos.** Each card's matchup line, the Model's Best rows on Today, the next-man-up cards, and every News desk note (the logo
  sits under the status word; `data-team` already carried the team).
- tests/leg_card.py (new, in the prepublish list, port 8899, 28 checks): every expectation is recomputed from the build's own
  builder data and the roster file - numbers and bar geometry, bars and counts, shirt numbers, logos, News notes, the builder strip,
  390x844 in both themes. It taps through every /best/ tab (23 cards this week). tests/helmets.py: 58.
- Measuring: `main.wk` (the week pages) is zoomed 1.1 on phones, so getBoundingClientRect() reads 10% large there; the test uses
  offsetWidth / ratios.
- page_fold still fails on /news/ (5.6 phone screens against 5.0): the page is the same 4,712px with the logos hidden, so it is the
  31 OUT notes, not this change. Capping that list is on the list for pass 2.
- Found on the way, fixed in pass 2: "/" (Today) calls `BSLive.start()` but never loads live.py's script, so home.py's kickoff
  state (`apply()`: hide a started game's plays, mark promos in play) has not run there since the 11/5 merge. Tonight's finished
  DEN-PIT card still showed three "Add to FanDuel" buttons at 8:20 PM.

## 11/27 10:15 PM: a saved slip is put away the moment it is decided (owner 8:48 PM)
Owner: "Whenever saved slips bust or win they need to be immediately archived. Muddies up a users betslip". Before, the betslip's
Saved list (Boards and Builder) kept every slip of the week - won, lost, in play - with dead prices and Load / FanDuel buttons, and
My BetSweep listed open and settled slips mixed together.
- **The mark.** A decided slip carries `res` on the saved slip itself in `bs_slips_w<W>` (`'W'` every leg hit, `'L'` a leg is dead,
  `'V'` every leg void) plus `resAt`. It syncs with the rest of the slip. Two pages write it, because only they can grade:
  the Live page the moment its grader says so, in play (`slipCard()`: `rz`; a slip that comes back to life - its dead leg taken
  out - loses the mark; a slip with a leg the page cannot follow is never marked won; the builder's working slip is never marked),
  and My BetSweep when the box scores decide a slip (`render()`: it only adds or corrects a mark, it never clears one the Live page
  set while a game was still on - that slip reads "Busted" there until the final confirms it).
- **The betslip (template.html, build_builder.py).** `slipShut(s)`: marked, OR its first game has kicked off (`slipKo`: the kickoff of
  each leg on the page; a leg that has left the board is placed by its player's team from /data/pteam.json; a total by the game on
  record in `s.g`). Shut slips leave the Saved list; one line under it says how many moved, with links to Live and My BetSweep.
  The list re-reads every minute and on a storage event, so a slip leaves at its kickoff without a reload. A leg nobody can place
  never shuts a slip (no guessing). Nothing is deleted: the slips stay in storage, on Live and on My BetSweep.
- **/data/pteam.json** now starts from every player with a projection this week (in/proj_*.json), so a player whose game is over
  and whose props have left the board still has a team; the builder's legs still win where both have him.
- **My BetSweep.** This week: open slips first, then one "Settled" line (count, cashed, missed) with the decided slips folded under
  it; earlier weeks are their own folds as before and show everything. The top counters (open slips, record, units) are unchanged;
  a slip marked busted in play no longer counts as open and loses its Bet / Load / Post buttons.
- **Live.** Inside "Your slips": open slips, then a "Settled" button (cashed / dead / void counts) that opens the decided ones;
  `bs_live_setlopen` remembers it. The overlap note looks at open slips only.
- Social's "Post a saved slip" list and Today's "your legs today" count skip marked slips.
- Tests: tests/slip_archive.py (new, port 8900: the two betslips, the empty list, before any kickoff, no team list, My BetSweep's
  fold, marks and counters); live_finals.py case 0 (mark W / L, the fold, an open slip untouched); live_finals / live_gamemap open
  the fold (`bs_live_setlopen`) for the cases that read a decided slip's card.
- Not covered: a slip made only of game-line legs for a game that is over, opened on the Boards page before any grading page -
  Boards does not carry those legs, so it stays listed there until Live or My BetSweep has graded it (the Builder does carry them).

## 11/27 10:30 PM: the script strip reads the way the header does (owner 10:19 PM)
Owner, on TEN @ JAX: "we need to swap the side that the Script Strip is reading. Titans on the left should read like their 4% chance
to win by 10 first. Close game under next. Shootout and then jags by 10+". Since the 11/27 header change (away left, home right) the
strip under it still ran in the scripts tab's own a-b order, so on every card whose home team is the tab's first team the right-hand
team's blowout came first.
- build_boards.py `sc_order(a, b)` returns the script indexes in display order - `[3, 1, 2, 0]` when the header is turned, else
  `[0, 1, 2, 3]` - by the header's own rule (schedule's home team on the right; neutral site or unknown game keeps a-b). The strip,
  the legend line under it and both small strips in the confidence block (`.mscripts`) are drawn in that order.
- A slice is coloured by its place (`s1..s4` left to right) and still carries its own script in `data-sc`, so a tap opens the same
  plays and slip as before. On a turned card (`section.card.scf`) template.html swaps the edge colour of the two blowout endings'
  play / slip blocks so a block always matches its slice.
- Nothing else is reordered: the scripts tab, the frozen scripts file, the builder's scenario rows and every number are a-b as before.
- Live header (build_live.py `modelLine`): the Model and FanDuel score lines read away first too ("ATL 18.0 – 21.0 MIN" under an
  ATL @ MIN header); they were home first.
- tests/board_strip.py (new, port 8901): every board - strip order against the header's two teams, colours by place, each slice's
  script, the legend's order and numbers, the small strips, and a tap on the left slice of a turned card.


## 11/27 11:00 PM: Trend check, a why line on every leg card, opponents under the bars (owner 10:34 PM, FanDuel's "Trends")
Owner, with two screen recordings of FanDuel's app: "Fanduel updated a lot just recently. They've started adding a lot of what we're
doing ... I want to make sure we're beating fanduels user experience as much as possible. The goal is always to make the best most
efficient legs and show them why as quickly and as best as it can." What the recordings show: a "Trends" sheet per game (per stat, a
card per player: "L5 hit rate 80%", five bars against an alt line with the opponents' logos, one tap to add - seven legs in about 40
seconds), a player sheet (season stats, last five against the line, game log, his prices under the chart), popular parlays with a
"bets placed" count, and a betslip that re-prices as legs are tapped. The streak is their whole argument.
- **The check that sets the tone (research, 11/27).** Their rule run over our graded pre-kickoff snapshots, Weeks 6-11: 938 legs
  whose player had cleared the line in 4 or 5 of his last 5 (one per player, market and week: the highest such line) hit 56.3%.
  The streak said 83.6%; FanDuel's prices needed 62.7%; a unit on each returned -10.5%; 5-of-5 streaks hit 54.7% (170 legs).
  The sheet model's average on them was 57.8%. The model does NOT turn them into winners: where it was 3+ points over the price
  they hit 52.0% against 55.6% needed (-5.7%, 177 legs), where it was 3+ under, 58.1% against 65.6% (-12.4%, 587 legs); it ran hot
  at the top (said 74%, got 65%). So nothing on the site may call a streak leg safe. Scripts: fdvideo1/research (not in the repo).
- **why.py (new).** `reasons(leg, pf)` picks the model's strongest flag FOR a leg and the strongest AGAINST it (leg flags "fh" +
  player flags "pf") and says each in a line - a shortening of the model's own sentence, never new text. Order of importance is the
  two lists at the top of the file. Not used as reasons: tags the graded record demoted (sweep.TAG_W weight 0), "News: ..." tags
  (their text is a headline), bare role signals, "Reliable" (its own sentence says it has not carried over). A player-level sentence
  about one stat (a rushing trend, a script note about carries, rain for the passing game) is only used on a leg priced on that stat.
  `html()` is the `<ul class="why">` block; `css()` rides in the shared sheet (build_site.py).
- **Leg card (home.play_card).** The why block sits under the bars; the loose matchup pill is only kept on a card with no reason.
  `leg_h5()` puts each game's opponent logo under its bar; a game against THIS week's opponent is ringed (`li.same`) and said in
  the caption ("vs JAX in Week 10: 33"). No logo row when any of the five opponents is not one of the 32 codes. The dashed line's
  position now adds the logo row's height (`--lg`). `play_card(x, cls, badge)` takes an optional badge for the top row.
- **build_trends.py (new step "trend check", soft, before the first Today pass) -> /trends/.** Streak leg = a FanDuel over or TD
  leg priced now whose player has five logged games and cleared this line in 4+ of the last 5; one per player and market (highest
  line still on the run); games not kicked off. Groups: Clears (no builder risk tag and edge >= 0), Priced in (no tag, edge < 0),
  Flagged (sweep.risk_tag gives Some risk / High risk; the badge says which). Cards are home.play_card. Filters: stat chips, game
  chips (`?g=<gid>&s=<stat>` in the address pre-sets them); twelve cards per group until "Show all N". The banner's three numbers
  come from `record()` at every build (legsnaps + nflverse weekly stats; under 100 legs or a missing file = no banner).
  Writes out/trends.json (inner HTML, script, styles, counts, record, Today's door). build_site.py wraps it as a week page with
  the same tail as /best/ (betslip bar, kickoff state); no file or another week = no page. Menu: Betting > Trend check.
- **Today.** One line to the page under today's games (`#trdoor`). And the kickoff state script was never on "/": home_js waits
  for `window.BSLive`, which only the week pages loaded, so a look for a game that was over still showed "Add to FanDuel" (seen
  on DEN-PIT Friday night). build_today.py now loads live.LIVE_JS before home_js; a card whose kickoff has passed gets `.ko`
  (its parlay block and "Build a slip" link go), and Today's looks skip games that have kicked off.
- home_js fires a `bs-live` event after each kickoff-state pass; the Trend check tabs re-count on it.
- Tests: tests/trend_check.py (new, port 8903: the legs and groups worked out again from the builder data, tab counts, order,
  reasons and logos against why.py and the game log, twelve-at-a-time, both filters, + Slip, a kickoff, the banner re-counted from
  the two files, Today's door, the menu); tests/leg_card.py (opponent logos, ringed game, reasons, the price button and its tap, the name's link; card limit 352 -> 430).
- **The price is the add button (11:25 PM).** On FanDuel a tap on a price adds the leg; ours needed a separate "+ Slip" link. The
  card's price is now `a.more.px` in the `.what` row (`data-px` = the price): HOME_SLIP_JS keeps the price on it and shows + or a
  tick, `aria-pressed` says which, and with no script it is still a link into the builder with the leg added. The caption beside
  the bars has the row to itself ("4 of 5 cleared 60+" on one line). A single player's name on a leg card opens his player page
  (an either-or pair is not linked). Today's game cards link to their own streak legs (`/trends/?g=<gid>`) when they have any.
- Not done yet (said to the owner): a player sheet that opens in place (the name opens his page for now); opponent logos on the
  builder's best-legs bars; a betslip bar that shows the slip's chance on every page.

## 11/28 12:00 AM: Today opens with the next game; Final cards; weather across headers; numbers on player pages (owner 11/27 8:31 PM)
The second pass of "I love all 8. Let's do it all ... I also love the idea of weather in the header."
- **The opener (`#tdhero`, build_today.py).** Straight under the head: the next game by kickoff - or the first one in play - with
  both logos, a wash of the two teams' colours, the countdown (or the score and clock), the model's score and FanDuel's line, and a
  row of the other games at the same kickoff ("Same kickoff" / "Also live"). A tap goes to the board before kickoff and to Live
  during the game. No game left this week = no opener. It is drawn by the page from `window.__TD.games`, which now also carries
  each game's model score (`pa`, `pb`), FanDuel's home spread and total (`sp`, `tot`), its weather kind (`wx`) and its frozen copy (`fz`).
- **A game card's three states.** `bs-live` (home.js fires it with the live feed's state; until the first one the clock and the
  build's own finals stand in) sets `.live` or `.fin` on each card. In play: the header chip says LIVE with the score, the main
  button becomes "Follow live", and the looks, the parlay and the builder link are gone (`.started`, `.ko`). Over: a Final card -
  the score with the winner marked, how the model's call did (winner, its side of the spread, its side of the total), the looks it
  showed before kickoff, and a button to the box score. On a day with more than five games the cards re-sort: in play, still to
  come, finished (finished games fall under "Show all").
- **The frozen copy (`data/looks-w<W>.json`).** After kickoff FanDuel's line and props leave the sheet, so the build keeps the last
  pre-kickoff copy of each card: model score, home spread, total, the looks shown. `freeze()` takes this build's entry for a game
  that has not kicked off (keeping the last spread / total / looks when this build has none - FanDuel pulls markets just before
  kickoff) and never touches a game that has. The three Today steps now get `{clone}`: an earlier pass's out/ file wins, else the
  copy the site is serving (data/ is a MERGE folder). build_site.py copies the file to site/data/. A game with no frozen copy
  (anything that kicked off before this shipped) shows its score and nothing about the model: nothing is graded after the fact.
- **The looks are graded in the browser, on demand.** One ESPN box score per game, read when the reader opens "The model's N looks"
  (at once on a day with one or two games). Yardage, receptions and passing TDs against the line; anytime / 2+ / 3+ TD from rushing
  + receiving TDs; a player with no stat line stays "no stat line" (he may not have played). Not read from nflverse: its stat file
  arrives hours later and the card is only on screen the same day.
- **Weather (wxfx.py, new).** `kind()` gives rain / snow / wind / nothing from a game's forecast by the SAME thresholds as the
  board's weather words ("Rain likely" 60%+, the last-look "raining now / moving in", "Snow likely" 60%+, "Windy" 15+ mph or gusts
  30+ when the chance is under 30%), and nothing for a dome or a roof that can close. `tag()` is one empty element; `css()` (shared
  sheet) draws each kind as two masked layers of inline marks moved by a transform, faint, behind the header's words, still for
  reduced motion, gone on a finished board. On: board headers, Live headers (dropped when the game is final), the opener (before
  kickoff). Not on the builder's game headers yet (its data carries no forecast).
- **Player pages.** The header says the number ("#20") in the line under the name and draws it large and faint behind the
  header over a wash of the team's colour (helmets.num; no number on the roster = neither).
- The scoreboard strip no longer asks ESPN on its own when the page has the live feed (it listens for `bs-live`).
- Tests: tests/today_states.py (new, port 8904: the freeze rule; the opener before, during and after; the card's three states with
  ESPN played by the test; every line of the Final card worked out from the frozen copy; looks graded from a fake box score);
  tests/wx_fx.py (new, port 8905: the rule, each board's layer against its own weather words, behind the words, reduced motion,
  finished boards, the Live headers, player numbers against the roster).

## 11/28 12:15 AM: Live gets a drive strip and a win-chance line (owner 11/27 8:31 PM, "I love all 8")
Under the field of a game in play (build_live.py `gamecast()`), from the summary the page already reads every 30 seconds:
- **Drive strip (`.gc-drv`).** Every drive as a chip, newest first (the block is redrawn, so the newest has to sit where the eye
  lands): the team's logo, how it ended (the feed's short word: TD, FG, PUNT, INT ...), plays and yards from the drive's own
  description. A scoring drive is `.dvs`, a giveaway / missed kick / downs is `.dvt`, the drive on the field is `.dvc` and reads
  "On the field". Own class names on purpose: plain ones (.sc, .to, .cur) are styled elsewhere on the site and bled in.
- **Win-chance line (`.gc-wpl`).** The feed's home win chance after every play as one line, home at the top; the area above the
  50% rule in the home colour and below it in the away colour (each mixed toward the page's ink so a black or navy team still
  shows on the dark theme), a faint rule where a new quarter's first play falls, a dot at now. Fewer than eight readings: no line.
- Neither shows in the drill-down view (`#lvdrill`), which stays the height it was.
- tests/live_flow.py (new, port 8906; ESPN played by the test): the five chips in order with their marks, logos by the site's own
  team codes, the line's point count, end point, labels, quarter rule and its agreement with the figures above it; five readings
  = no line; no drives = no strip.
- Not verified against a real game: the feed's field names (`shortDisplayResult`, `isScore`, `description`, `playId`) are as
  ESPN's summary has had them; the first live game is the check. A missing field shows less (a chip without plays and yards, a
  line without quarter rules), never a wrong word.

## 11/28 1:15 AM: the player sheet; the Live strip reads the feed's own counts; a consensus note stays on its own stat (owner 11/27 10:34 PM, FanDuel's "Player Props")
Not published yet when written: built and tested on a scratch build, waiting for the next publish.
- **The player sheet (psheet.py, new; step "player sheets", soft, after the last "players" step).** FanDuel opens a sheet on a tap
  of a name: last five against the line, prices under the chart. Ours opens from the name on any leg card (Today, Model's Best,
  Trend check) and adds what a price list leaves out. One file a player, `out/psheet/<slug>.json` = `{v, week, name, slug, ko,
  html}`, copied by build_site.py to `/player/<slug>/sheet.json` (only beside an existing player page; the `player/` folder is
  replaced whole at publish, so an old sheet cannot linger). A player gets one when the cards link his name: single player, game
  log in the builder's data, at least one over or touchdown leg. Unders are left to his full page (why.py gives them no reasons).
  - A chip a stat he is priced in (`STATS`; order by position in `ORDER`), a panel a chip. The panel: the heading names the rung
    on the chart, with the projection and the builder's risk tag; `home.leg_h5` draws his last five (the card's own chart, so the
    two agree); `why.html` gives the reasons; then the ladder - every rung with the model's chance, the win rate the price needs,
    the edge in whole points (a rounded zero reads "0", uncoloured), and the price as the add button (the cards' own
    `a.more.px` link, so the slip script handles it).
  - A panel opens on the rung priced nearest even money (`default_rung`); opened from a card, on that card's stat and rung.
  - First TD is listed with its price but is not a rung for the chart (no game log grades it).
- **The script and styles are in home.py** (`HOME_SLIP_JS`, second block; `HOME_CSS`, the `psh...` rules), which every page with
  leg cards loads. The name stays a plain link: a click with a key held, a missing sheet or a failed load lands on his page
  (`location.replace`, so Back does not stop on a dead step). Opening adds one history entry, so the phone's back gesture shuts
  the sheet; the X, Escape and a tap on the page behind do the same; focus returns to the name. A tap on a rung (`rung()`)
  re-scales the bars, moves the line, recounts the five games, and swaps in that rung's reasons, risk tag and season count - all
  from attributes on the row, no second request. After kickoff (`data-ko`) the price buttons go and one line says why.
  The slip script now looks its links up at every paint (`links()`), because the sheet adds price buttons after load, and
  exposes `window.bsSlipPaint`.
- **Sizes.** 207 sheets this week, 3.3 MB in all, median 17 KB (about 3 KB over the wire).
- **tests/player_sheet.py** (new, port 8907, in the prepublish list): which players have a sheet and that each lists exactly his
  rungs; from Trend check, a card with a real ladder - the sheet opens in place (page not moved, address unchanged), chips,
  the card's own rung, every ladder row against the builder's data, the chart's bars and line by this file's own arithmetic,
  the risk tag and the reasons; another rung; the price adds and removes, and the card behind agrees; another chip; shut four
  ways; the full-page link and Back; after kickoff; no sheet to load; the same tap on Today (at a game-day clock) and on Model's
  Best; a wide screen; a click with Ctrl held.
- **Live drive strip (build_live.py).** Plays and yards now come from the feed's own two numbers (`offensivePlays`, `yards`), the
  drive's sentence only when they are missing. A drive that ended in a giveaway is marked as one even when points came of it (a
  pick-six is the defense's score); a feed with no `isScore` is read from the result's words. The drive fields were checked
  against an open-source ESPN parser's field list (espnscrapeR: `drives.previous[]` with `yards`, `isScore`, `offensivePlays`,
  `result`, `shortDisplayResult`, `displayResult`), still not against a real game. tests/live_flow.py plays that second shape.
- **why.py: a consensus note stays on its own stat.** "Model disagrees with consensus" names one stat ("...Sleeper + ESPN: pass TD
  1.3 vs 1.9 consensus"). It was showing on any of the player's legs (a pass-TD note against a passing-yards leg, a rush-TD note
  against catches: 15 legs this week). `CONS` maps the named stat to the markets it bears on; his yards and catches still speak
  to his touchdown legs, his passing numbers do not.

## 11/28 1:30 AM: three fixes from the owner's phone (1:17, 1:19 and 1:21 AM)
- **"Spacing is messed up here" (Parlay Builder, Flags on this leg).** Mine, shipped 12:13 AM: the leg cards' reasons list was
  `<ul class="why">` with site-wide rules (`why.css()`), and the builder's flags block, the boards' slip flags and two captions on
  Today are `.why` too. Every flag became a two-column grid with a 16px column for its label. The list is `<ul class="legwhy">`
  now (why.py; tests read `.legwhy`). **Rule: a site-wide rule never starts with a plain, short class name.**
  - tests/css_clash.py (new, no browser, first in the prepublish list): fails when a rule in helmets.css(), why.css() or
    wxfx.css() starts with a class name another generator also uses, unless the name is on its written list of shared names.
    Run against the old name it fails, naming build_builder.py, home.py and template.html.
  - tests/leg_card.py opens a game and two position folders in the builder, opens the flags, and checks no flag is a grid and no
    label is cut.
- **"On the chart spacing is wrong too" (the five bars; iPhone only).** The bars were flex items sized by `flex-basis` alone inside
  a shrink-to-fit plot. Chrome adds up the flex-basis; Safari adds up the items' content (the little numbers), so on an iPhone the
  plot came out about three bars wide with five bars in it and the caption sat on the last two. The row is a grid of fixed columns
  now (`grid-auto-columns: var(--bw, 18px)`), and each bar carries the width too. A bigger chart sets `--bw`, never a flex-basis.
  There is no Safari engine on the build machine: tests/leg_card.py checks the structure (grid, fixed columns, plot as wide as its
  bars, caption clear of the last bar), and the owner's phone is the real check.
- **"Make the countdown time a little more subtle" (Today's opener).** Before kickoff the countdown is 19px (17px on a phone),
  weight 600, in the quiet colour; the two teams lead. A live score keeps the full weight (`.thl[data-st="pre"] .thc b`).

## 11/28 2:00 AM: one-size board tops, rain that never runs out, the depth chart rule, Model's Best folded (owner 1:15-1:27 AM)
- **The top of a board keeps one size on a phone** (owner 1:24 AM, a screen recording: "make it so the headers don't change size when
  you click one of the projection/game line buttons ... I like the more condensed header"). A shut board had the taller header and a
  one-line kickoff line; a tap on Game Script or Projections shrank the header and grew the line to two. Now (build_site.py, with
  the `bstidy` rules the phone script switches on): the header is the condensed one in both states (4px under the score, 44px
  logos, 32px names), the kickoff line is the short one in both (the stadium's name and a market line that AGREES with the model
  stay folded on a phone; a line that disagrees still shows; pictures of a card still carry everything), and the button row keeps
  its padding. tests/board_top.py (new, port 8908): at 360, 390 and 428px the header, the line and the buttons are measured shut,
  with each view open, and shut again - identical, and the header is the condensed one.
- **Rain, snow and wind loop without a break** (owner 1:27 AM: "be on a continual loop and never stop"). The moving sheets were
  turned with rotate() and sized as a share of the header; by the last quarter of every pass the sheet's corner had slid into the
  header, leaving a strip with no rain that snapped back each loop. Now each sheet is skewed (its top and bottom edges stay level)
  and oversized in pixels by what one pass needs (wxfx.py). tests/wx_fx.py works the sheet's four corners out at five moments of
  every layer's loop and requires the header to lie inside it each time; run against the old layers it fails at 75% and 100% of a
  pass. Also: a board card wearing weather is always drawn (`.card:has(> .hd > .wxfx){content-visibility:visible}`), so the loop is
  not parked and restarted as the page scrolls. Not seen on an iPhone from here.
- **The depth chart rule** (owner 1:15 AM: "Yes keep players like Emanuel Wilson off"; his anytime TD at +2000 led Model's Best
  while ESPN's depth chart listed him third behind two backs who had come back). build_builder.py: a player whose flags include
  "Depth chart: demoted" (a back ESPN lists behind others while our numbers still treat him as the lead) or "Depth chart: not the
  starter" (a quarterback) gets no tier and is not in the short-priced pool; a flag the owner's notes overrule does not count. Every
  pick list reads the tier (Model's Best, Today's looks, the home teaser). His legs stay in the builder, on the boards and on his
  page with the flag. The receiver note ("Depth chart: lower than our numbers") is NOT part of the rule: ESPN's receiver order is
  loose, and it stays a reason line. This week: one player, one leg. tests/depth_rule.py (new, no browser).
- **Model's Best opens on five cards a list** (owner 1:15 AM: "keep trimming where it makes sense site wide"). The why lines had
  taken the page from 4.5 to 5.3 phone screens. A list of more than six leg cards shows its first five that can still be bet and a
  "Show all N" button (BEST_TABS_JS `cap()`); the tab's number still counts every card. 3.9 screens; the limit in
  tests/page_fold.py is back to 4.5. The phone menu was left alone: its groups are folded, so Betting's ten links show only when
  that group is opened.
- Next trimming candidates, by the page-length test: First TD 5.1 screens, Teams 4.9, News desk 4.8, Season 4.6.

## 11/28 3:00 AM: a tap on Live shows at once; favorite team; share your winner; books on the player sheet; two trims (owner 1:29 and 1:38 AM)
- **A tap on the Live page waited a full second on every phone.** build_live.py holds a redraw back for 900 ms after any scroll or
  touch ("never re-render under a finger: iOS kills the scroll"), and `touchstart` counts - so the touch that makes a TAP set the
  hold, and every tap whose handler calls `render()` without force (open a game, the Settled fold, a slip's row, a star, a quarter
  filter) showed a second late. A mouse click showed at once, and every Live test clicked (`element.click()`), so none saw it. Found
  while testing "share your winner" with a real touch tap. Fix: a capture-phase `click` listener on the window sets `LASTSCROLL = 0`
  before any tap handler runs (a click only arrives once the finger is up); an update that lands while a finger is really moving
  is still held. tests/live_tap.py (new, port 8911) taps the way a phone does and times click-to-change inside the page: on the
  copy published before this, 1,010 to 1,030 ms; after, about 20 ms; and it checks the hold still holds. **Rule: a test of a
  tap-driven control taps (`page.tap`) at least once - a click skips the touch events.**
- **Favorite team** (the seventh of the eight ideas, owner 11/27 8:31 PM "I love all 8"). Today: a chip beside Short view and Live
  ("+ Your team", then the logo and code) opens the list of 32; the choice is kept on the device only (`localStorage.bs_fav` - no
  new data leaves the device, so the Privacy Policy, the owner's document, is untouched). With a team chosen: a "Your team" row
  under the opener (kickoff, live score or final; it links to the board, Live or the box score; "X is off this week" on a bye; no
  row when the opener IS its game - the kicker says so instead), and its game card comes first within its state and is marked.
  The alerts card's team list (account.py) writes the same key, and a signed-in profile's team seeds it when the device has none.
  tests/fav_team.py (new, port 8909). Not done: the same on Boards, Live and the News desk.
- **Share your winner** (the eighth). Since a decided slip folds away under Settled the moment it is graded (11/27), a cashed
  slip's "Share the win" button was out of sight. Live now gives the newest two winners a line of their own above the shut fold:
  "Cashed +600", the slip's name and legs, and the button. The picture (`winCard`) carries each leg's team logo after its tick - a
  player's team, the side of a moneyline or spread, none for a total - in one column so the words line up. Checked in
  tests/live_finals.py's "settled-fold" case (the line, the share sheet's one 1080 x 1350 file, the logos, the fold open).
- **The player sheet sends the rung on the chart straight to a book** (owner 1:38 AM: "other ways we can beat fanduel"). Under the
  reasons: FanDuel, DK and HR buttons, each with that book's own price for THAT rung, the best one marked - the leg cards' own
  buttons and rule (booklinks.best: exact rungs only, ties to FanDuel; a nearest-line substitute shows the approximate mark and no price).
  FanDuel's sheet shows one price; this week another book pays more on 830 of 1,419 priced over legs. psheet.py `.pshbks` (one
  hidden group a rung, the script shows the chosen rung's); gone after kickoff. A sheet is about 3 KB compressed.
- **Opponent logos under the Parlay Builder's best-legs bars** (said to the owner 11/27 as not done yet). build_builder.py `h5()`
  mirrors home.leg_h5: a logo under each bar, a ring on a game against this week's opponent, no logo row unless all five
  opponents are among the 32 codes (`HMT`, filled from helmets.TEAMS at build). tests/leg_card.py checks them against the log.
- **Two trims** (owner 1:15 AM: "keep trimming where it makes sense site wide"). First TD: a game that has kicked off moves to
  the foot of the page under one row ("5 games have kicked off"); a tap on the row, on its chip or a link to it shows it. On a
  Saturday the page opened with five finished games; now Sunday's come first (5.3 -> 4.2 screens; 1.4 once every game has
  started). tests/week_end.py. News desk: a group opens on 12 notes, the count Usage and Trend check open on (24 since 11/27;
  4.8 -> 3.4 screens; tests/page_fold.py limit 5.0 -> 4.0).
- **tests/page_tight.py** still expected an open board to bring the stadium back onto its kickoff line, which the 1:24 AM rule
  ended; the first full set of the 2:00 AM batch failed on it and that batch went out with this one. **Before a full set, grep
  the tests for the selector whose behaviour changed (here `.bsx`).**
- Not built, said to the owner: the slip's chance on the home pages' betslip bar (it must be the builder's own same-game
  estimate, not a second one); the player sheet from the site search; favorite team beyond Today.

## 11/28 3:30 AM: the builder's adds and the Trend check page answer faster (owner 1:18 AM: "anything else ... for a user anywhere on the site")
Found by timing real taps and page loads the way a phone does them (scripts kept outside the repo: a touch tap, the browser's own
script / style / layout counters before and after, the processor slowed four times). The Live page's one-second tap is the 3:00 AM
section; these are the next two.
- **An add on the Parlay Builder redrew the whole best-legs strip.** `renderSlip()` fires `bs-slip`, and the strip's listener was
  its full `paint()`: about 150 cards, each with bars, logos and matchup pills, rebuilt on every add or remove anywhere on the
  page. On the copy live before this an add cost about 100-120 ms of the browser's time on a desktop processor (script 15-26,
  style 10-20, layout 28-36); now 30-55 (script 4-10, style 1-2, layout 3-9) - on a phone, roughly half a second down to under a
  quarter. build_builder.py: the listener is `sync()`, which flips only the cards whose leg changed (`flip()`), and draws the strip
  whole (`paint(true)`, scroll place kept) only if a card on it has kicked off or been ruled out since it was drawn.
- **The strip is drawn six cards at once and the rest in batches of 24 straight after** (`FIRST`, `BATCH`; `#bql` is `aria-busy`
  until the last batch; a batch checks the slip again as it lands). A sideways scroller with two cards in sight was built whole:
  a quarter of the page's work at load, and one 110-160 ms block after a tap on a filter (most of a second on a phone). The work
  is the same in total; it no longer stands between a tap and its answer. **A test that reads the strip waits for `aria-busy`
  to clear** (tests/leg_card.py does; tests/builder_tap.py, new, port 8912, holds all of it: same nodes after an add, a leg added
  from elsewhere flips its card, a filter and a kickoff still redraw, every card arrives in the builder's order, a leg added
  before its card has arrived is marked when it does). Not done: skipping the layout of cards out of sight
  (`content-visibility`) - the cards stretch to the tallest one in the row, so a placeholder height would make the strip jump.
- **Trend check is built the way it opens.** Every card of every group (172 this week) was in the page un-hidden and the script
  then put all but twelve away: the browser laid out and painted the lot first - about 200 ms of layout and 90 of style on a
  desktop processor, a long page that jumped shut on a phone. build_trends.py now builds the first group that has a card on
  screen and the others with `fxoff` (the tab helper's own convention, fantasy_nav.panels), and marks the cards past the twelfth
  `trw` (waiting; the script's first pass drops the mark and takes over; with scripts off everything shows). Load: about 550 ms of
  main-thread time down to about 280. `PAGE` in the build must equal the script's (build() asserts it).
- Measured and left alone: Boards (about 450 ms, 64,000 nodes; its cards already skip layout out of sight), Today, Live, First TD
  (360), every other page under 300. The weather rule that keeps a board wearing rain always drawn costs 10-25 ms with three
  such boards.

## 11/28 10:00 AM: your team beyond Today, the player sheet from search, the slip's price on the bar, Trends and Preview on every game, the menu in seven folders
Two sets of asks in one batch. 8:34 AM, of four things offered: "Yes all of them" (three are here; Share the win on My BetSweep for
past weeks is next). Then 9:13 AM: "Lines to check and under of the day can be a lot lower on the today page. Trend check is
awesome. We need to make it more plain and obvious to get to like how Fanduel does it. Maybe on the boards and the builder we have
a trends button that just takes it to that games trends." 9:15 AM: "Also get to game previews on boards and builder quicker."
9:25 AM: "Can we make the menu organization a little better. Add folders if you have to just make everything optimized a bit better."

- **Your team on Boards, Live, the News desk and My BetSweep.** The team picked on Today (`localStorage.bs_fav`, this device only:
  it is not in the account sync list, so the Privacy Policy needs no new line - keep it that way) now leads everywhere a list of
  games is shown. Boards (template.html `sinkPlayed()`): his board first among the games still to play, a "Your team" tag on its
  kickoff line (`.bsfavt`; build_site's `tidyBoards` leaves it out of the pieces it folds), a star on its chip, and a link that
  arrived at another game still lands on that game. Live (build_live.py `favFirst`): his game first in its group, and not put away
  under "Later this week". News desk: his team's chip first. My BetSweep: a "Your team" row (`#mefav`) that reads and writes the same
  key; the alerts card's team picker and this one tell each other (`bs-fav`). Every page listens for `storage`, so a change in one
  tab shows in the others. tests/fav_pages.py (new, port 8913).
- **The player sheet opens from the site search.** psheet.py now owns the sheet's styles and script (`SHEET_CSS`, `SHEET_JS`), and
  build_site.py puts them in the site's stylesheet and script, so the sheet is on every page instead of the three home pages.
  A search result for a player with lines this week carries `data-psh`; a tap (or Enter) opens his sheet over the page he is on,
  `window.bsPsheet.open(link, slug, wanted market, element to give focus back to)`. A price tap in the sheet adds the leg to the
  one shared slip (`bs_slipk_w<W>`) and tells the page's own slip: the home pages' bar, the builder (`bsSlipToggle`), and a
  `storage` event for the rest; a line under the ladder says how many legs the slip holds. A modified click still opens his page.
  home.py lost its copy. tests/sheet_search.py (new, port 8914) opens it on six pages and compares its look part for part with
  Model's Best; tests/css_clash.py reads psheet.SHEET_CSS (**a site-wide rule never starts with a plain, short class name**).
- **The betslip bar says what the slip pays and its chance.** "3 legs in your slip" is now "3 legs · ≈ +197" over "32% to hit",
  repriced at each tap. The numbers are the Parlay Builder's, not a second estimate: build_builder.py marks its slip maths
  (`/*SLIPMATH<*/ ... /*>SLIPMATH*/`: `joint()`, `slipPrice()` and what they call - keep that stretch free of the page's own
  state) and `home.slipmath_js()` lifts the text as it stands into `window.bsSlipMath(D)`. The builder also writes
  out/slip_legs.json (-> /b/slip.json, 53 KB zipped, fetched once a slip has a leg): each leg under its slip key (the first with
  that key, as `KEYIDX` has it), the correlation tables, the same-game fit, kickoffs and the games' sort key. **The chance is a
  seeded simulation, so the order of the legs is part of the answer**: the bar sorts them the way the builder's `slipLegs()` does
  (game, then leg). A slip it cannot price - a key this build does not know, a game that has kicked off, the file not in yet -
  shows the count alone, as before. tests/slip_bar.py (new, port 8915) builds the same slips in the builder and compares to the
  character.
- **Trends and Preview on every game.** Each board's button row is Game Script, Projections, Trends, Preview; each builder game
  card's is Game lines, Player legs, Trends, Preview. Trends goes to `/trends/?g=<game>`, Preview to `/dossier/<game>/`; a link
  carries a red chevron, a button that opens in place does not. Trends shows only for a game with streak legs and leaves at
  kickoff (boards: `.card.started .vtr`; builder: no links on a started game). Both chip rows lead with the other tool and then a
  **Trends** chip. On a phone the four sit on one line in 12px type from 350px up (the builder's two openers lose their carets
  under 420px, the links their chevrons under 380px), two rows of two below that; a desktop builder shows the two links alone.
  - **The boards and the builder are built before the Trend check page and the previews** (reprice.py order), so they cannot
    know which games have streak legs or a preview. They leave marks and build_site.py, which runs last, fills them
    (`game_links()`, called first thing in `wrap()`): `<!--bs:gl:GID-->` in a board's row, `<!--bs:trl-->` in both chip rows,
    `/*bs:gmap*/null` in the builder (`window.__BSG = {tr: {game: legs}, pv: {game: 1}}`, read by `renderGames()`). A mark nobody
    fills is a comment or null and the page works without the links.
  - **Arriving for one game** (build_trends.py): a game the page has no chip for is no filter; the first group with one of its
    legs opens whatever tab was open earlier in the visit; its chip is centered in its row (again when the type and logos are
    in); the page is scrolled so the tab row sits where it pins and the first card is on the first screen (not on the way back to
    the page, not once the reader has touched the screen); a game with nothing left gives way to every game with a line that
    says so. **The tab row is sticky: its own rectangle says where it is pinned, not where it lives. Scroll by the helper's
    place-holder (`.fxanchor`, the element before the row), as a tap on a tab does.** A `#wktabs` hash was tried first and
    landed the page 90px low, or at its foot when the filter made the page short.
- **Today.** The Trend check door is under the promos and above the day's games (it was under them); Lines to check and the
  Under of the day close the page, under the track record. landing_merge.py put the doors, the posts and the footer "before the
  first script after the track record" - which, with two cards that bring their own scripts sitting there, was between them; it
  now uses the betslip bar (`.hsbar`) as the place when there is one.
- **The menu.** Betting was one folder of ten. Seven folders now, none longer than six (the build fails past that): Games
  (boards, previews, news, live), Picks (Model's Best, Trend check, First TD, Either-or TDs, Hunches), Slip tools (Parlay Builder,
  Sweep my slip, line shop, boost and teaser finders, import), Players, Fantasy, Play, Results. On a phone a shut folder shows
  one line of what is inside (`NAV_SUM`, beside `NAV_GROUPS`; the folder's name is now `.ddb .ddl b`), My BetSweep is the second
  line instead of the last (a static `.mme` link; account.py still removes it for a signed-in visitor and CSS `order` keeps its
  old place on a desktop), and with every folder shut the whole menu fits a 390x844 screen. "Every page" and the older pages'
  menus follow from the same list. tests/menu_folders.py (new, port 8917) holds the list, the phone menu, the desktop row at
  four widths with and without the signed-in pill, and the older pages; tests/menu_ask.py and tests/home_compact.py (neither in
  the set) read the new markup.
- tests/game_links.py (new, port 8916) holds the links, their addresses, the fit at 320 to 428px, kickoff, arriving, Preview and
  the Today order; tests/trend_check.py expects the door above the games. All three new tests are in tests/prepublish.sh.
- **In a test, `:nth-of-type` counts tags, not classes** (the Ask box is a div too): pick an element by what it says.

## 11/28 afternoon: the six after "What else can we do to ... best fanduel as a user", and Share the win for any week
Owner 9:54 AM: "What else can we do to optimize workflow and best fanduel as a user". Six things were offered; 9:59 AM: "Please do
1-6. I like all of that". Share the win on My BetSweep was the last of the morning's four ("Yes all of them", 8:34 AM).

- **Share the win, any week (wincard.py, new).** The "CASHED" picture was the Live page's own code and could only be made while the
  slip was on Live. The drawing is now `window.bsWin.card(o, btn)` in wincard.py, loaded by Live and by My BetSweep; a row My
  BetSweep grades a winner from the week's box score carries **Share the win**. The picture says what the row says: the legs that
  hit, the ticket's price, the week, the bet and its return when the row has a dollar stake. **A winner with a pushed leg did not
  pay its ticket price, so the picture reads "2 FOR 2" instead of a price.** Legs are worded by `bsWin.words(key)` on both pages
  (the builder's short market names, read from build_builder.py's `SHORT` at build - one table); all legs are set in one size of
  type (each used to be fitted alone). A leg's logo is the team the row shows (`legTeam()`: this week's player list, a spread's
  code, a moneyline's nickname). tests/me_win.py (new, port 8918) builds its slips from a finished week's real box score.
- **Trend check is one list (build_trends.py).** It opened on Clears, which held one card while 170 sat behind two tabs. Now one
  list in the old tabs' order - clears, priced in, flagged - each run under a heading with its count, every card wearing a tag
  (the builder's risk tag, or Clears / Priced in); the tab row is All and the three groups as filters of that list (no
  `[data-tab]` sections any more - the script hides cards; a filter that leaves the open tab empty goes back to All). Arriving
  for a game shows all of the game's legs, best first. **Four tabs have to fit a phone**: at the tab row's usual spacing they
  ran 67px past a 390px screen and "Flagged" - the fullest - was cut; the page tightens its own row (`#trends > #wktabs`: 6px
  of padding, 5px gaps), and tests/trend_check.py holds the row to the screen. (The first tightening, 8px, fit the scratch
  tree's stale counts and ran 2px over on the day's real ones: the full set caught it and was restarted. Measure on fresh data.) Still built the way it opens: the first twelve cards, the rest `trw`, a
  run's heading hidden while its first card waits. tests/trend_check.py, game_links.py and player_sheet.py read the new markup.
- **Your book first.** `bs_book` ('dk' or 'hr'; FanDuel is no entry), picked on My BetSweep ("Your book", under Your team), kept
  on this device only (not in the account's sync list - the Privacy Policy needs no new line; keep it that way). A page's <head>
  puts it on `<html data-book>` before the first paint (the site script does it for a page built earlier and follows other tabs)
  and the site stylesheet does the rest: that book's button comes first wherever the three are offered (`.bks`, the slips'
  `.acts.books3`, the betslip sheet); on a single leg's row it takes the wide place and reads "Add to DK ...", FanDuel becomes
  "FD" - only on a leg that book prices (`:has()`), others keep FanDuel as it was. **FanDuel's price stays the reference on every
  card.** tests/book_first.py (new, port 8919).
- **Faster page to page.** The bottom tab under the finger lights on finger-down (`.apptabs a.go`), and the page behind a bottom
  tab or a menu line is fetched on finger-down - a head start of the length of the tap, which the browser's cache hands to the
  navigation (GitHub Pages serves a page with ten minutes of cache). Only those links: a touch there is never the start of a
  scroll, so nothing is fetched that is not about to be opened. Not on save-data or 2G. tests/quick_nav.py (new, port 8920) taps
  with a real held touch and prints the measured times on a slowed line (its server zips text, as the live host does - unzipped,
  the times were five times a reader's). **Measured 11/28, Chromium, 1.6 Mbit and 150 ms away, a 110 ms tap, Today to Boards:
  first content 0.56 s after the finger went down against 0.68 s without the head start; the whole page read after 4.3 s
  against 4.4 s. The gain is the length of the tap and no more.** What costs the four seconds is the Boards page itself: 2.4 MB
  as written, 0.4 MB zipped. Loading Boards ahead of the tap (while Today is read) would make that tab instant at 0.4 MB of data
  a visit - not built, the owner's call. Safari was not measured (no Safari engine here). **Playwright's request routing switches the browser's
  cache off: a test of caching cuts the outside world off at the resolver (`--host-resolver-rules`) instead.**
- **The betslip opens where you are (slipdrawer.py, new).** `window.bsSlip` is the one shared slip for every page (get / put /
  `quote(keys)`: the builder's maths, the SLIPMATH marks, on /b/slip.json, legs in the builder's own order) and `window.bsDrawer`
  is the slip as a sheet: legs with team, FanDuel price, the model's chance and the builder's risk tag, a x on each, the price and
  the chance, the three book buttons. **The tag is the builder's own at that moment, not the build's**: slip.json carries what the
  page's `riskScore()` starts from - per slip key `[10]` the plain sum of the leg's flag weights and `[12]` whether it has a tag
  that never washes out (`sweep.risk_parts`, new; `risk_score` is built on it) - and the sheet's `riskNow()` adds what is live step
  for step as the page does (a drifted price, the injury / weather / owner list in risk.js; it repaints on `bs-risk`). Beside the
  tag is the name of what is against the leg: the live reason when there is one ("Ruled out"), else the label of the first
  "against" line on its card (`[11]`, a number into the file's `why` list; why.py). Keep riskNow in step with riskScore. The book
  buttons' links are made by the
  builder's own functions (`bookPick`, `dkUrl`, `hrUrl`, `fdUrl`, the **SLIPLINK** marks in build_builder.py: keep them free of
  the page's state; `started` is the one outside name) from /b/slipbk.json (the keys' ids at each book, 85 KB zipped, fetched when
  the sheet first opens). The home pages' bar opens it ("Open betslip" is still a link to the builder without scripts) and now
  reads its numbers from `bsSlip.quote` (home.py lost `slipmath_js`). A page in `slipdrawer.BARS` with no slip of its own gets a
  bar of the same look once the slip holds a leg. A leg that has kicked off or left the board is struck through, there is no
  price until it is out, one tap takes it out. The boards' and the builder's own slips are unchanged.
- **"Did you place it?"** A tap on a book button - in the sheet, on the builder's slip, on a board's - is remembered for the
  visit (`sessionStorage.bs_went`). Back on the page (visible again, at least 2.5 s later, the slip unchanged) the sheet asks
  once. Yes writes the slip to `bs_slips_w<W>` with the builder's own Save fields plus `placed`, at the price typed (ours is
  offered; under 100 keeps ours), the dollars typed in `stake` (what Live reads: "$10.00 wins ...") and `wager` (what My
  BetSweep reads first) - both fields the list already had - and empties the open slip. **Which book the reader went to is
  not written down**: that list goes to the account when signed in, and the book would be a new kind of fact in it (same
  reasoning as `bs_fav` and `bs_book`; the Privacy Policy is the owner's document). The builder answers "Already saved" for
  the same legs afterwards; Live and My BetSweep pick it up from the
  list as they do any saved slip. Nothing is sent anywhere new. **The slip's own sheet is usually still open when the reader
  comes back - the book button is in it - and the question takes its place** (`mount()` keeps the one history entry and the
  opener; the first draft only asked when no sheet was open, which is the path nobody takes). tests/slip_sheet.py (new, port
  8921) holds the sheet to the builder (price, chance, all three links) and the saved record to the builder's own Save.
- **A game in one place (peek.py, new).** A board's Trends and Preview (and the builder's, and the Today card's) open in a sheet
  over the page: the page itself in a frame. The framed page puts the site's furniture away (`html.bsembed`, set in <head> only
  when the frame's parent is this same site) and pins its tabs to the top; a link in it to another page takes the whole window;
  its betslip bar stays and writes the one shared slip, which the board's own slip hears through `storage`. Closing leaves the
  board exactly as it was. The links are still links (long press, new tab, no scripts). **The site zooms what sits in <body>
  (BIGGER_CSS, 1.1 on a phone) and a zoomed box zooms the page in a frame inside it: the sheet is `zoom:1`, or the page in it
  comes out a tenth bigger and a tenth narrower than on its own address** (found because the test's taps inside the frame
  landed on the wrong element; the test now compares a card's size in the sheet with the same card on the page). A link in the
  sheet to the page it lies over (a preview's "Matchup board", opened from the boards) closes the sheet instead of reloading
  the page; it goes to that place on the page only when it is another game's. tests/game_peek.py (new, port 8922);
  tests/game_links.py now opens the buttons' addresses directly. **Not checked: an iPhone** - the sheet is the player sheet's
  shape, which the owner's phone has had since 11/28.
- **A short-priced pick is 65% or better on the number the card shows (build_builder.py).** Found by tests/calib_floor.py in
  the 10 AM full set: J.J. McCarthy 200+ passing yards wore the short-priced tier at a shown 64.45%. The tier was given on the
  number before the last adjustments (the blend toward the market, the ladder pass, the defense-vs-role nudge). After those,
  a leg under 0.65 loses the tier (and its `sp` mark unless it qualifies on its own), and its row leaves out/best_rows.json;
  the build prints how many. The rule itself has not moved.
- **NBA Stock Market: rising and falling follow the numbers as shown (sports/nba/stocks.py).** tests/nba_stocks.py failed in the
  same full set on two players at the edge: 5.98 shown as "+6.0" beside the rule "6+" and not marked rising; 21.96 shown as 22.0
  beside "22+ a game". The direction is now decided on the one-decimal numbers the page prints. The file is written by the
  feeds-sports job from the engine's head, so the page follows on that job's next run after the push (it runs every ten
  minutes); until then the test keeps failing on the old file.
- **tests/css_clash.py reads the two new site-wide blocks** (slipdrawer.DRAWER_CSS, peek.PEEK_CSS). One name is on the shared
  list with its reason: `pshov`, which peek.py's script names only to ask whether a player's sheet is open.
- **Two older tests brought back to life (not in the pre-publish list; they need `python3 -m http.server 8802 --directory
  <site>` beside them).** tests/home_compact.py had stopped at a NameError since the morning's menu change (a comment had
  swallowed the next statement) and expected Today's sections as they were two weeks ago; tests/menu_ask.py expected a unique
  last name, a player whose game had not kicked off, and Theme near the top of My BetSweep (it moved under the hub on 11/16).
  Both pass on the published copy now.
- **The legs file is fetched only where a bar needs it.** The site script asked for /b/slip.json on every page that loaded with
  a leg in the slip, the builder and the boards included (they price their own slips from their own data): tests/slip_bar.py
  counted five requests where it expects one. Only a page with the home bar asks at load now; the sheet and the small bar ask
  when they are shown.
- **Two standing failures of the full set closed, both by saying what is true.** tests/page_fold.py asked the Season card's
  picture to have a phone card's shape; the Season page is built on Tuesdays with its pictures already made
  (render_images.py), from the wide page, and offers that file - the check now holds that the offered picture loads whole.
  tests/new_markets.py asked every quarterback's game log to carry passing TDs for any game of 150+ yards; the builder writes
  the column for games of 15+ pass attempts (the games the price counts), and Trevor Lawrence's Week 8 was 14 attempts, 210
  yards, 3 TDs - four legs failed for four days. The check reads the attempts from the same game log the builder reads
  (in/gamelog.json). **Left as it is: that game is not on his passing-TD chart and not in his price's count. Whether 14
  attempts and 210 yards is a cameo is a model question for a Tuesday, not a test's.**
- **Publish path, unchanged.** New tests in tests/prepublish.sh: game_peek, slip_sheet, book_first, quick_nav, me_win. Ports
  8918-8922 are theirs; the next free one is 8923. A fresh full-set folder is also the place for a quick rebuild on the
  day's data (copy the changed files in, run the steps) once its own set is over - /tmp/gpT1's inputs are days old.

## 11/28 1:15 PM: the player page's Stats tab shows this week's projection, and every box charts its stat
Owner 1:12 PM: "Stats tab should actually have the projected stats tab along with the usage stats. When you click on a box, snap share,
carries, passing yards, ect., the chart graph should adjust accordingly."
- build_players.usage_block: a "Week N projection" row first - QB pass yds, pass TD, INT, rush yds; RB carries, rush yds, receptions,
  rec yds; WR/TE receptions (WR), rec yds - each beside his season average. The number is the one the site prices with: his leg's
  `proj` in that market when he has a leg, else his position's projection tab (in/proj_<pos>.json: Proj Pass Yds, Proj Carries,
  Projected Receptions (Audit), ...). The tabs' Proj Fantasy Pts are **left out**: they are not on the PPR scale the average uses.
- Every box (projection and usage) is a button; player.js redraws the chart (`#ubars`) for its stat from the page's `#usedata` JSON
  (one value per team week, a projection where there is one, drawn as a dashed line). Bars sit in a fixed 80px plot (`em.pl`) so a
  bar's height is its value over the largest; the first draft let flex shrink them and every bar looked alike. Starts on snap share.
- tests/stats_tab.py (new, port 8923; next free 8924), in the pre-publish list.

## 11/28 1:40 PM: player cards get a status band, age / height / weight / experience, and a favorite star
Owner 1:20 PM, with Sleeper player cards: "I like being able to add the players as favorites, I like seeing OUT if a players out, or IR or
Questionable ... I like the other descriptions too age height weight experience." He also sent Sleeper's cards "to test" headshots:
**the photos were not cut out of them** - they are the league's licensed images (headshots stay on hold until there is a licensed source).
- build_players.bio_row: Age (from birth_date), Height, Weight, Exp (Rookie for 0) from in/roster_2026.csv (nflverse; the jersey-number
  file). 403 of 425 pages have it; a player not on the roster gets none.
- status_band: across the top of the card - IR (roster status RES), else this week's report Out / Doubtful / Questionable with the body part
  (pulled out of the availability note: "AUTO HOURLY: X: Out (Ankle) - ..." -> "Ankle"). The small badge in the sub-line is not repeated.
- The star (`button.pfav`) keeps a player in "your players" on this device only (`bs_favp`, [{s, n, t}]; not in account.py's SYNC list -
  same reasoning as bs_fav and bs_book). The Players list shows a "Your players" row above it.
- tests/player_card.py (new, port 8924; next free 8925), in the pre-publish list.

## 11/28 2:20 PM: Teams page - All / AFC / NFC
Owner 2:18 PM: "Make it so you can sort between afc/nfc." build_teams.py: a three-button switch above the Standings / League table tabs
(`.confsw`); divisions and table rows carry `data-conf`, the switch hides the other conference in both tabs and is kept for the visit
(sessionStorage `bs_conf`). Column sorting works on what is shown. tests/teams_conf.py (new, port 8925; next free 8926).

## 11/28 2:40 PM: the board, tidied (owner 2:23-2:32 PM)
- Best parlay: the numbers line (`.bpnum`: graded %, fair, EV, "does best if") and the "no +EV build lands..." note (`.bpwarn`) are hidden
  on a board (CSS; the markup stays for the record and the empty-state note "no build this run" still shows). "Too much to look at."
- Its legs are grid rows of one width - star, name, price, chance, edge, + in fixed columns; the name sits in `.bpn` (build_boards
  leg_html) and wraps rather than cut a line off.
- Your team: no "Your team" tag on the kickoff line - the BetSweep sweep (ring + arrow, red SVG) under that team's logo in the header
  (`.tm.bsmine .badge::after`). Under the name it ran into the AWAY / HOME word.
- No First TD strip on a board (the First TD page has every player). Sweep says moved to right above the best parlay; Coverage now
  follows the receiver face-off (they read the same matchups).
- tests/boards_tidy.py (new, port 8926; next free 8927); tests/fav_pages.py reads the mark under the name.

- 4:22 PM: the "+ Add N legs" button centres its words (`.fdgo` was align-items:baseline with a min-height, so the words sat high); tests/boards_tidy.py checks it.

## 11/28 4:40 PM: the sweep curves like the logo's, everywhere
Owner 4:23 PM: "can the sweep go around TEN like it does to the BS on our logo?" and 4:27 PM: "everywhere we had a sweep if it could
curve around like that".
- Your team on a board: the sweep is drawn round the name itself (template.html `fitSweep`): an inline SVG inside the name, fitted by
  script to the letters' own box (the AWAY / HOME word is part of the same element, so plain CSS sized it to both) - ring left of the
  first letter, line under them, rising past the last into the arrow. Refitted after fonts load and on resize. AWAY / HOME step aside.
- brand.SWOOSH (and build_nba's copy; CFB reads NBA's): the same shape - a flat run that climbs at its end into the arrow - in a
  220x30 box; `.swoosh` 26px tall (was 20), the Slate card's 18px (was 12). Every board, results, Slate, NBA and CFB header use it.

## 11/28 4:50 PM: board headers after the owner's mock-up (4:43 and 4:45 PM)
- The sweep goes round the team the model projects to win (build_boards `NAMESWEEP` inside its name, `.tm.win`; fitted to the letters by
  template.html `fitSweep`), mirrored when that team is on the left (the away side): ring on the right, arrow climbing left. Under half a
  point, no winner is marked. The sweep under the score is gone from game boards (the Slate card and other headers keep brand.SWOOSH).
- The line under the score: "TOTAL 41.5 / MIN BY 7.0" - a red slash between, the winner's margin in bold italic with a red stroke under.
- Your team: a gold star in front of its name (`.bsstar`, inside the name) instead of the sweep; tests/fav_pages.py reads the star.
- The kickoff line's separators are red.
- tests/boards_tidy.py checks the winner sweep, its mirroring and that no sweep is left under the score.
- 5:01 PM ("The picture I gave you looks a lot better"): closer to the mock-up. The sweep is a loop round the winner's name (ring lower
  left, run under the letters climbing into the arrow, a thin brush arc over the top into the same arrow), fitted to the letters' cap
  height (fitSweep: drawing has the letters at x 20-130, y 10-55 of 160 x 70); the winner's logo steps 14px away to leave the arrow room.
  Score in italic with a red bar between; AWAY / HOME italic; "TOTAL 41.5" italic and spaced, a tall red slash, the winner's margin bigger
  over a brushed red stroke; the kickoff line's separators are red bars and the Social link sits at its right end. The kickoff line keeps
  its type size: at 13px five more cards wrapped to two lines (tests/page_tight.py).
- 5:13 PM (his 32-team sheet): the sweep always runs left to right, on either side; an away winner's name steps 10px from its logo and AWAY 22px from the arrow.
- 5:24 PM ("doesn't look enough like what I sent"): the sweep is bold - a thick run, a big ring, a big open arrow, a tapered brush arc over the top - and a tall loop round the letters (drawing: letters at y 15-51 of 70).

## 7:33 PM (11/28): header sweep traced from the owner's 32 team tiles
- The owner sent 32 tiles (team abbreviation, red sweep, logo). They are NOT used as images (iPhone Live Text button and a stray arrow baked in, fixed dark backgrounds, flattened text). The sweep was traced from the BAL tile (the cleanest one) into one filled SVG path: `NAMESWEEP` in build_boards.py, viewBox 653 x 304, with the letters at x 108-523, y 60-229. The sweep is the same on every tile, so one path covers all 32 teams.
- template.html `fitSweep(b)`: maps that box onto the text node (cap height ≈ 70% of the line box, from 16% down). The horizontal scale never drops below 0.8 of the vertical one, so two-letter names keep most of the loop. The room needed either side goes into `--swl` / `--swr`, which the header uses as margins (ring off the logo, arrow off the AWAY / HOME word).
- `bsTight(h)`: on a phone a three-letter away winner can push AWAY into HOME (this already happened before this change). If the two names' boxes come within 6px, the card gets `.bstight` and drops the two small words on that card only. Order: fitSweep → bsTight → fitSweep again.
- tests/boards_tidy.py now also checks that the names never touch on a 390px phone and that the traced path is used and stays off the logos.

## 8:15 PM (11/28): the owner's name stickers; 8:36 PM: Today header, Short view removed
- assets/sw/<team>.webp: his 32 stickers. Cut from his 4 transparent sheets, with the small enclosed holes and the light-gray letter centers (DAL, DEN, DET, GB, HOU, IND) made black so the set matches. All are scaled by one factor (132/310), so the letters are the same size even though his last sheet is drawn flatter. LAR is shipped as la.webp (the site uses LA). build_site copies them to /s/sw/.
- build_boards.py `win_name(t)`: the projected winner's `<b data-t="TEAM" class="bsstkb">` holds a hidden `<span class="bsvh">TEAM</span>` (for screen readers and the star) plus `<img class="bsstk">`, height 42px × --k (file height / 132). A team without a sticker falls back to the traced NAMESWEEP. Every header `<b>` now carries data-t, which the favorite-star code reads.
- On a phone, AWAY / HOME drops on a card when the two names would touch (bsTight). With the stickers this happens on more cards (star + sticker, e.g. TEN @ JAX).
- Today (build_today.py): the Short view and Live buttons are gone, and the favorite-team picker (favPick, in .tdact) sits top right on the "Next up" line. Phone title is 32px so "Next up: Sunday" fits on one line. The early script now clears bs_view.
- Short view removed: /short/ and /simple/ are small pages that send to "/" (old bookmarks and saved app icons). build_simple still writes out/simple.json; the page itself is no longer placed. reprice.py no longer requires short/index.html ≥ 8 KB.
- Tests: menu_ask (no Short view / Live button; picker on the title line; /short/ and /simple/ redirect), boards_tidy (the sticker loads and stays off the logos), fav_pages (reads data-t); inactive_block, risk_notout and deepdive_pages dropped their /short/ parts.
- 8:52 PM: "remove the black outline" and "make the font color match". Each sticker is now two files. `<team>.webp` is the red sweep only (black dropped, its edge alpha taken from how red each pixel is). `<team>-l.webp` is the letters as a white cut-out, used as a CSS mask over `currentColor`, so the letters are cream on dark and ink on light, like every other name. Markup: `<span class="bsstk" style="--k;--ar;--m:url(...-l.webp)"><img><i></i></span>`. The span needs `color:inherit !important`, because a header rule greys spans inside .tm. Height is 50px × --k.

## 9:12 PM (11/28): one betslip look on every page
- Owner: "I want the betslip to look consistent on all pages ... The parlay builder still has a lot that needs to be kept ... The betslip on the parlay builder had way too much scrolling."
- The look is the betslip sheet's (slipdrawer.py). The Parlay Builder's slip (build_builder.py) and a board's slip (template.html #bslip) now draw the same parts. Shared CSS: template.html `/*SLIP2*/`, scoped `:is(.slipwrap .panel.slip, aside.bslip)`. The parts:
  - two tiles in `.price`: FanDuel price, and the model's chance with fair odds and edge
  - leg rows `ul.legs2 > li.l2`: helmet, the leg with its risk tag and the ! reasons, a `.ln2` line fader under it when it has a ladder, matchup · model vs book · edge, the price `em.o2`, ✕
  - the book buttons on one line (`.acts.books3`)
  - one row of tools `.acts.tools2`
- Builder tools, all kept with their old ids and code: Save (#savesl), Sweep this slip (#sweepbtn), Post to Social (#postsl, now a plain button), Copy, Short link, Clear. The target-price fader sits under the tiles; its long hint is hidden. The phone-only pinned red Save (#savepin) is hidden (Save is in the tools row), and the 1.1 zoom on the phone sheet is off.
- Folded under `details.more2`: More numbers (the full table, #priceMore / #bslipPriceMore, plus Take it at, the scenario block, the warnings and the typed same-game quote #sgq), Build a slip for me, Saved slips, How the slip is priced (or, on a board, Other books and how it is priced). A typed quote keeps "our estimate was ≈" in the price tile; a same-game estimate keeps "legs multiply to".
- A 3-leg Builder slip on a phone: ~1,250px tall (was ~3,100).
- tests/slip_look.py (port 8927, in prepublish): the tiles, rows, faders, book line, every tool, the folds and the height, on the Builder and on a board. slip_bar, slip_sheet and sgp_price now read the tiles and #priceMore.

## 10:31 PM (11/28): AWAY / HOME on one line; 10:39 PM: Best Parlay only with no card button pressed
- Board headers on a phone (≤560px): AWAY sits under the away team's logo and HOME under the home team's, both in row 2 of their `.tm` grid, so the two words are always on one line. They no longer sit beside the names, where a sticker and a logo left no room and pushed the logo off the card. The home name sits against its logo (justify-self:end). Wider screens keep the words beside the names, with every header `<b>` an inline-flex centred the same way. bsTight now also counts a logo pushed off the card.
- `.card.expanded[data-view] > .bestslip{display:none}`: while Game Script or Projections is pressed, the card's Best Parlay is hidden; letting go of the button brings it back.
- tests/boards_tidy.py checks both.

## 10:45 PM (11/28): a roof that can close means no weather
- Owner: IND-NYG said "Rain likely · HIGH, 100% precip" with no rain on the header. Lucas Oil (and Houston's stadium) have retractable roofs, which are shut in rain or wind. The header effect was right to stay off (wxfx), but the board line still read Rain likely / HIGH, and flags.py gave every player in those games Rain / Wind flags ("Rain = run game" on backs, "Rain"/"Wind" against passers). 152 legs in IND-NYG were affected and the BAL-HOU legs too, which made their risk tags worse.
- flags.py: no weather flags when the roof is dome, retractable or closed (an "open" roof counts as outdoors).
- build_boards.py weather line: a retractable or closed roof with weather outside (30%+ precip, 15+ mph wind or 30+ gusts) says "Roof likely closed · rain outside (100%)" or "· windy outside", with the dome icon and no HIGH/MED tag.
- tests/wx_fx.py checks both on the live inputs.

## 11:05 PM-11:44 PM (11/28): Best Parlay leans on the projections (steps 1-3, option C)
- Owner: "Are we sure that jags -14.5 is a good leg ... Surprised there's a lot of game lines ... I want our model projections to be better and utilized more", then "Go ahead with steps 1-3" and "C".
- Game lines' chances come from FanDuel's own spread and total, so a game line is the market's coin flip. build_boards.best_parlay now leaves game lines out unless Sweep says calls that side or total. Only when no player-leg slip comes out at any bar does it retry with game lines (`allow_gl`, rec["gl_fallback"]), so every card still has a parlay.
- Projection gates: a yardage / catches leg needs the model's projection to clear the line by 10% of the line and at least 5 yards (half a catch); unders are measured the other way. A second way in, besides the price route: the projection clears the line by 20%+ at -199 to +150, or by 25%+ at -200 to -250 (option C). Ranking adds up to 6 points for the cushion.
- Option C, risk: "Some risk" (score 2-3) legs may ride with a "Some risk" tag on the card (.bprk) and a 5% ranking haircut. High risk (4+) stays out. The matchup rule: no leg with a "(hurts)" flag.
- Each leg shows "proj N" beside the line (.bpproj).
- Week 12 Sunday cards with player-only slips: BAL-HOU, IND-NYG, MIA-NYJ, LAC-NE, ARI-WAS, CAR-TB. Still game lines (no qualifying player legs): ATL-MIN, CIN-NO, JAX-TEN, SEA-SF, CLE-LV.
- Weather line under a closable roof: "Roof likely closed", with the weather outside in the tooltip (one line on a phone). page_tight counts a posted Daily Sweep as a game-day block.
- 11/29 12:40 AM: on a phone the Builder's pinned Save (#savepin) is back in the sticky row under the book buttons, styled like the sheet, and the tools-row Save hides on phones (owner 11/14 rule, tests/builder_save_pop.py). Box scores: `window.bsSummary(eventId)` is one shared fetch per game per minute, used by the home page's Daily Sweep grader (home.py), the Today cards (build_today.py) and the social strip (social.py). tests/today_states.py counts requests for its own game only, because a posted Daily Sweep reads the other games' box scores too.
- 11/29 12:56 AM (owner: "I want that link to carry over when I post it on social. EVEN if we don't have the line available on Betsweep" - Dulcich 2+ catches): social.py `offBoard(key, BS, odds)`. A saved or screenshot-read leg with no exact line on our board still posts when the same player has any line this week: game, team, opponent and kickoff come from that line, and the leg is marked `ob: 1` with no model price. It is graded from the box score like any leg (social_grade.py reads player, market and line). A saved slip whose every leg now posts is "whole", so its FanDuel share code rides along. The Social screenshot panel posts such a slip straight through the post form (the builder only knows board legs). The post form asks for the whole slip's FanDuel price when a leg has none of its own. Either-player and First TD legs still are not posted.

## Folded promo cards keep the helmet row to one line (11/29)
- A folded promo card shows its helmet row (.phm) as one swipeable line, so an 11-game slip no longer stacks five rows of helmets (the card was 486px; it is now about 257px). Opening the card ("Show the legs") shows every helmet wrapped as before.
- Rule: home.py, `.promo.fold > .phm`. Checked by tests/page_tight.py (a folded card is at most 280px).

## Builder: "Bet by market" row (owner 11/29 1:30 AM)
- A row of market buttons sits right under "Best legs near -110" on the Parlay Builder: TDs, Pass Yards, Pass TDs, Completions, Rush Yards, Rush Attempts, Rec Yards, Receptions, Longest Rec, Rush + Rec, INTs - only the markets with a leg still to bet are shown.
- One tap opens every game still to come with just that market: each player who has it, under his team, sorted by the line (TDs: most likely first), each with the usual box and line slider starting on his line. TDs add a second row: Anytime / First / 2+ / 3+ (only the ones FanDuel posts); picking one switches every touchdown box, and a player's own switch still works.
- While a market is on, each card's Game lines and Player legs buttons are grayed out and disabled, the price grid is hidden, and a tap on a card header does nothing. A second tap on the market, or "Clear market", puts the cards back as they were.
- Code: build_builder.py - `MKF`/`MKTD` state, `MKL` list, `mkPlayers`, `mkBody`, `mkRowInit` (run at start-up after the best-legs strip), the `MKF` branches in renderGames' `one()`. `window.bsMarketRow(k, td)` sets it from a test. CSS `.mkf`, `.gcard.mkon`.
- Test: tests/mkt_row.py (port 8928), in prepublish TESTS.

## Bet by market: short cards, position order; Daily Sweep short link (owner 11/29 7:36-7:37 AM)
- In the market view a player card is the short kind (`card(..., compact=true)`, class `.pc.mkc`): no All props button, no snaps / player-page line, no book % column, FanDuel price only, the extra model notes hidden; Over / Under sits at the top right of the box beside the line and slider (TD cards drop the per-player TD switch - the TD row above picks it). A box with one rung keeps the row height so Over / Under never covers the dots.
- Each team's players run QB, RB, WR, TE, then by the line (TDs: most likely first) - `mkPlayers`.
- The Daily Sweep card on the home page shows its "Short link betsweep.co/b/w<wk>-<slot> · Copy · open" row again (home.py promo_card hero branch no longer strips `.slink`); Share stays.
- Test: tests/mkt_row.py (short cards, no All props, order, no overlap, the sweep's short link).

## The betslip sheet on every page is the builder's slip (owner 11/29 11:23 AM)
- Owner: "Love the new betslip on board and builder. Can this same betslip be on all pages? Tried opening on today page and I can't adjust sliders or anything."
- slipdrawer.py paint() now draws the SLIP2 parts inside the sheet (`.bsdr .bsdr2`): the two tiles (FanDuel price; model chance, fair odds, edge), leg rows `ul.legs2 > li.l2` with a line fader (`.lad`, ‹ N+ ›, dots) on any leg that has other lines of the same player and market on the board, the book buttons in one row (`.acts.books3`), and one row of tools (`.acts.tools2`).
- The fader moves the leg to the next rung in the shared slip (`bs_slipk_w<W>`), so the price, the bar and the Parlay Builder all follow. The ladder comes from /b/slip.json (keys `player|market|line`, unders, game lines and TDs left out).
- Tools: Save (written straight to `bs_slips_w<W>`, the same fields as the builder's Save; the same slip is not saved twice), Copy (the builder's text), Clear, and three that run in the Parlay Builder with the same slip: Sweep this slip, Post to Social, Short link - links to `/build/#do=sweep|post|short`; build_builder.py opens the slip and clicks that button, then drops the hash.
- CSS: `slipdrawer.slip2_css()` lifts template.html's `/*SLIP2*/` block at build and scopes it to `.bsdr .bsdr2` (build_site.py adds it after DRAWER_CSS), so the sheet keeps the boards' and builder's look when that block changes.
- Tests: tests/sheet_look.py (port 8929, in prepublish): Today, the home page and a player page, both themes - tiles, rows, faders, one book line, the six tools, the fader moving the leg and the price, Save once, and the Sweep hand-off. tests/slip_sheet.py reads the new markup.

## Builder player cards: team-color banner on the top line (owner 11/29 11:32 AM)
- Owner: "Can we add a background banner on just the top line of each card? ... behind WR 'logo' Justin Jefferson 'flags marker'. Can it be gradient in their teams colors?"
- build_builder.py `tband(tm, g)`: the card header `.pch` gets class `tband` and `--tc1` / `--tc2` = the team's primary and secondary colors (the game's `ca` / `cb`, TEAMCOL). CSS paints a gradient that starts clear on the left and deepens to the team color on the right (clear → secondary 28% → primary 62%; owner 11:46 AM: "lighter and then go more red") sized to the top line only (`--tbh`: 44px wide screens, 53px phones; the whole header on the short Bet by market cards), so the matchup / snaps line under it stays plain. Both card kinds (All props cards and the short market cards).
- Checked by tests/mkt_row.py (every card header carries its team's colors).

## Today: your team's game takes the opener when it shares the moment (owner 11/29 1:44 PM)
- Owner: "when there's multiple games that are live, your favorite team is on the Today screen. Same pre game too if there's multiple games that start at the same time and your favorite team's part of that".
- build_today.py hero(): with games live, the opener is your team's game when it is one of them (else the first live game, as before); with nothing live, it is your team's game when it kicks off at the next kickoff time (else the first). The other games go under "Also live" / "Same kickoff" as before, and the opener says "Live now · your team" / "Next up · your team".
- tests/fav_team.py: both cases (six games kicking off together; six live at once). Its clock now opens three hours before the first kickoff of the day among games not yet final, so a run during the early games still checks the morning view.

## Live: red zone strip and banner; touchdown celebration (owner 11/29 1:57 PM and 1:59 PM)
- Owner: "On the live page can we have a banner or flag when there's a team in the red zone?" and "can we add an animation or something for a little when a touchdown happens on the live page?"
- Red zone (build_live.py render): ESPN's situation (live.py `rz`, `poss`, `dd`). A red strip at the top of the page (`.lvrz`, part key `rz`) names every game with a team inside the 20 - the team's badge and the down and distance, a tap goes to the game. The game's card (`.lg2.inrz`) carries a red banner over its header (`.rzban`): "<team> in the red zone", the down and distance, and how many touchdown legs on the card are still live. The dot pulses unless the reader asks for less motion.
- Touchdown: between two live updates less than three minutes apart, a team's score going up by 6 to 9 is a touchdown (`tdCheck`). The card gets a four-second celebration in the scoring team's colors (`.tdcel`: "Touchdown", the badge, falling confetti) and a toast drops in at the top of the screen (`#tdtoast`, "Touchdown GB · GB 24–13 LA", a tap goes to the game). Nothing on the first update after the page opens (its remembered scores may be old); field goals and safeties show nothing; reduced motion keeps the banner and toast without motion. `window.bsCelebrate(gid, team)` shows it from a test.
- Test: tests/live_rz.py (port 8930, in prepublish): the strip, the banner, no strip outside the 20, 17 -> 24 celebrates and clears after ~4 s, 24 -> 27 does not.

## Parlay Builder: games in play go under the ones to come (owner 11/29 2:03 PM)
- Owner: "Once a game starts, on the parlay builder can we make those game cards go down to the bottom of the screen and just leave upcoming games on the top".
- build_builder.py renderGames: games not yet kicked off first (kickoff order), then an "In progress · N games already kicked off" heading (`h3.ginp`) with the games in play, then the finals' fold as before. The page re-draws at each kickoff, so a game moves down as it starts.
- Test: tests/builder_order.py (port 8931, in prepublish).
- 11/29: tests/today_states.py and tests/fav_team.py start their faked clock from the first game of the day not yet final, so a run during the early games still checks the morning view (both failed only on the time of day).

## Promo cards: a logo beside every leg, no helmet row; FanDuel's "Over 35.5" wording (owner 11/29 2:14-2:15 PM)
- Owner: "We don't need all the logos under the Sunday floors. Just logos next to the players. Why isn't jets logo next to Breece and falcons logo next to Bijan?" and, on Favorite 6, "Same with this. This one's messy".
- home.py `_phm`: a slip across several games no longer shows every game's helmets under its title (a one-game slip keeps its two wordmarks). Each leg keeps its team's logo; an either-or pair across two teams shows both logos.
- build_promo.py: a leg on a line the board does not carry (Hall 70+ / Bijan 80+ rush + rec - alternate lines) now still gets its player's game, team, opponent and kickoff from any of his lines this week (`_ctx`), so it has its logo and kickoff; no price comes with it. FanDuel's own wording on a share-code slip, "Receiving Yards Over 35.5", is read as the board's "Receiving Yards 36+" (`norm_mk`) - it had matched nothing, so Favorite 6 found one game and wore ATL @ MIN's wordmarks. A name the board spells differently ("Kenneth" / "Kenny" Gainwell) is matched on last name + first three letters when exactly one board player fits (`_name`); the card keeps the slip's spelling.

## Slate header: "GAMES ON THE BOARD" art (owner 11/29 2:10 PM)
- Owner: "Can you add this to the Slate on the matchup board. You can take away the black outline." and "We can also add graphics for any other scores as well".
- His art was split with the black outline taken out: assets/sw/gob.webp (the red arrow, as drawn) and gob-l.webp (the letters' shape, painted in the site's text color through a mask, like the team stickers). build_boards.py's Slate header shows the live game count above it in the site's italic display type (so 13, 14 or any count works without a new graphic); "games on the board" stays as hidden text. CSS: template.html `.card.summary > .hd .score .bsgob`.

## 11/29 2:38 PM: team stickers stay as they were
- Owner tried a second sticker look (the sweep under the letters, built for all 32 from his MIN drawing) and said "I don't like your mocks. Keep it how we had it" - it was never published, and the generator and files were taken back out. The stickers are his first set (assets/sw/<t>.webp, <t>-l.webp).
- 11/29 3 PM: a game in play under "In progress" loses its Game lines button (its prices are locked at kickoff), which keeps the page inside page_tight's 6 screens with nine games live. tests/wx_fx.py's roof check counts only games still to come (a game in play shows the game, not the forecast line).

## Live: a football beside the team with the ball (owner 11/29 3:56 PM)
- "Can we also add a marker on the live page of when a team has possession. Maybe a little football next to their logo." build_live.py: while a game is in play, `pball(t)` puts a small football (inline SVG, `.ghd2 .pball`) beside the logo of the team ESPN says has the ball (live.py `poss`), labelled "<team> has the ball". tests/live_rz.py checks it.

## Today: live scores first in the score strip (owner 11/29 4:00 PM)
- "have live games show up first on the top of the screen on the Today page instead of the finals of games that have already played. Those can be at the end of the scrolling ticker". home.py's score strip (`#lstrip`, `order()`): games in play first (your team's first among them), the day's finals after, each group in kickoff order.

## Builder player cards on a phone: matchup and snaps on one line (owner 11/29 4:23 PM)
- "When I just hit player legs, this looks a little messy. Maybe put the leg matchup on the same line as the Snaps percentage". build_builder.py card(): the line under the name is the matchup pill, then the snaps chip; on a phone (≤560px) the last-three-games numbers (`.sn3`) and the "player page" link step aside (the name itself opens the player page), the position, logo, name, flag and All props stay on the top line (the flag no longer wraps under the logo; a long name ends in "…"), and the team-color banner is a grid row-1 layer so it covers exactly the top line.
- Tests (time of day, 11/29 afternoon): tests/fav_team.py picks a team whose game is not final; tests/week_end.py reads "two hours before kickoff" without the finals.

## Builder: player cards in the Player legs folders open from an arrow (owner 11/29 4:42 PM)
- "how about we don't have the Touchdown open on every player card when we hit player legs. What if there's just an arrow on every player card and when you hit that arrow it opens all of the potential legs for that player".
- build_builder.py: the position folders call `cards(rs, true)`; `card(..., fold)` then draws the header only (position, logo, name, flag, team-color banner, the matchup + snaps line) with a round arrow button (`.pcall.pcarr`) in place of "All props". The arrow opens every market for that player (the same OPENP state All props used) and turns to ▴. The search list and Bet by market are unchanged.
- tests/builder_fold.py: a card in a folder has its arrow and no boxes; the slip-count check opens the arrow first.

## 11/29 6:07 PM: no red-zone strip; a football on every live game; last three snap shares back on phones
- Owner: "I don't think we need the red zone tracker ... that shows all the games in the red zone. But I like what you did on the score card. I'm only seeing one game that has a football ... It should be all games ... On the parlay builder ... I like seeing the last 3 snap shares too".
- build_live.py: the top strip (`.lvrz`, part `rz`) is off; the card banner stays. Possession: ESPN's scoreboard leaves `situation.possession` out between plays, after scores and on kickoffs, so a game in play keeps the last team it named (`POSS[gid]`), else the team on the last play (live.py `lpt`); none at halftime.
- build_builder.py phone rules: the snaps chip shows its last three games again ("Snaps ~97% (100·100·100)") in slightly smaller type, and the stat label drops its position ("PASS YDS" - the position is on the top line) so matchup and snaps share one line on a 390px phone; narrower phones wrap the snaps under it.
- tests/live_rz.py: no strip; the football stays when the feed leaves possession out.

## Builder game cards wear the header weather (owner 11/29 6:23 PM)
- "Can we have the rain animation on the parlay builder too". build_builder.py gives each game `wx` (wxfx.kind on the flags engine's forecast, the same thresholds as the boards, Today and Live: rain, snow or wind only when plainly forecast, nothing under a roof that can close) and the card header (`.ghd.wash`) carries `<i class="wxfx r|s|w">` until the game is final. The animation's CSS is the shared site sheet's (wxfx.css()).

## 11/29 evening: weather for every sky, FanDuel link on a Social post, Send from Social, away name nearer the middle
- Weather (owner 6:50 PM: "Sunny, snow, windy, cloudy. Snow and Rain ... more in your face like it is now. But the others can be subtle."): wxfx.kind(w, ko) adds `c` cloudy (a 20-59% chance of rain or snow) and `u` sunny (under 20%, calm, kickoff 9 AM-3:30 PM CT; a night game gets none - the feed has no sky field). Snow is bolder (bigger flakes, .42/.30), wind quieter (.11/.06), cloudy is two soft clouds drifting by at .08, sunny a warm corner glow with slow rays (the only layer not in the ink colour). Every caller passes the kickoff (boards, builder, Today, Live). tests/wx_fx.py: the rule's new cases, cloudy/sunny under their own words, and the coverage check for the sheets only (r/s/w).
- Social post form (owner 6:49 PM): a "FanDuel link" box. Only FanDuel's share link is taken (https://[xx.]sportsbook.fanduel.com/addToBetslip?...shareCode=<4-16 letters/digits>) and only the code is kept (on the first leg, as a saved slip's code is); anything else is refused in plain words. A saved slip that already has a code shows it in the box. tests/saved_post.py.
- Send (owner 6:58 PM: "send betslips from social ... the short link for the bet ... IG X or text iMessage"): a round share button at the top right of every Social card opens the phone's share sheet (text, iMessage, Instagram, X...) with the slip's own page betsweep.co/b/?p=<id> and a line like "Tonight - @handle's slip (+301) on BetSweep"; without a share sheet the link is copied. tests/social_feed.py.
- Boards on a phone (owner 7:06 PM: "the abbreviations are too far apart ... move the away abbreviation a little to the right"): the away name (or sticker) is centred in its column instead of hugging its logo.

## Builder: docked market row (owner 11/29 10:29 PM)
Once the reader scrolls past "Bet by market", the same buttons show in a strip fixed under the header (`#mkdock`, `.top.mkdk`). On phones `.top` is `display:contents`, so the strip is placed under `nav.nav`'s bottom and corrected by where it actually lands. A tap there sets the market and scrolls back to the full row (TD choices, Clear). Test: mkt_row.py.

## Player pages: snap chart opponents, tappable bars, teammates (owner 11/29 10:33-10:35 PM)
Each bar in the usage chart is a button with that week's opponent under the week (`small.uo`, data `o`). A tap opens `#ugame` with that game's line (data `d`, per position); a second tap or the x closes it. The projection line's offset counts the extra label row (4px + 33px). Teammates are grouped QB/RB/WR/TE as cards: last-3 snap share bar, target share or carries, PPR per game. Test: stats_tab.py.

## Betslip: player names open the player page (owner 11/29 10:57 PM)
In all three slips (builder `#slipLegs`, boards template `#bslipLegs`, the sheet in slipdrawer.py) a player leg's name is `<a class="pnl" href="/player/<slug>/">`; game lines stay plain text. Slug rule = plydata.slugify (`plSlug` in the builder, `pnSlug` in template and drawer). Style `a.pnl` in template.html: inherits color, faint underline.

## Messages (owner 11/29 11:42 PM) and sweeper101, the AI picks account
- /messages/ (messages.py): DMs, invite-only group chats (25, owner/admins, invite links), the Lounge (BetSweep's open room, 10 s slowmode). Text and betslips only. A shared slip is a card with Tail it (loads the legs into the reader's slip). Message requests for people you don't follow (links plain until accepted, 3 messages max), a first-DM safety note, block, report (3 hide), who-can-DM-me, mute, replies, reactions. 21+ gate (msg_age) on top of the sign-in attestation.
- Database: sql/messages_v1.sql - every write is a security-definer function; RLS only reads. One placeholder: __OWNER_EMAIL__ (feed_private owner_email = moderator). Realtime: msg_messages and msg_reactions added to supabase_realtime; the page also polls (5 s room without realtime, 15 s with, 20 s inbox).
- sweeper101: sql/bot_v1.sql (run after the owner makes the account and names it sweeper101): is_bot flag (AI badge on Social and Messages), feed_posts.take (a line under the title), feed_bot_post / msg_bot_send gated by the cron secret, duplicate-safe. bot_post.py + bot/queue.json (written ahead, times UTC; make_row() builds a Social row from builder_data.json). Workflow bot-post.yml (site repo) every half hour at :07/:37 with FEED_GRADE_SECRET.
- Social shows the AI badge and the take through a separate read, so the feed keeps working before bot_v1.sql runs.
- Test: tests/msg_ui.py (port 8932) - offline, the Supabase client faked in the page.
- Policy wording for Messages and the AI account is a DRAFT for the owner (owner_send/policy-draft-messages.md); the Privacy Policy and Terms are his documents - not changed until he approves.

## 11/30 1:42-1:49 AM
- Player names in slips (a.pnl) take the text color (no browser purple), underlined; red only while pressed. The rule is in template.html and slipdrawer DRAWER_CSS.
- Builder "Player legs": the position folders are gone - each team lists every player's shut card, QB, RB, WR, TE, then the rest (cards(rows, true), ul.legs.pall). builder_fold.py checks the order and that no folder remains.
- Privacy Policy (updated Nov 30) and Terms carry the owner-approved Messages / AI-account wording (build_legal.py: privacy items Messages and sweeper101, Terms 5b, one sentence in 5a).
- Social: the Messages link sits in the lede line, not in the button bar (a link in .bar broke the profile editor's clicks in social_feed).

## Mismatch Board, /mismatches/ (owner 11/30 9:11-9:33 AM)
build_mismatch.py (reprice step "mismatch board", soft) -> out/mismatch.html (placed by build_site.py) + out/mismatch.json. Research (Weeks 6-11, one line per player and stat, the rung nearest even): soft-defense overs and WR/CB-"favorable" overs lose to the price; overs that win: QUIET (receiving-yards over, model edge >= +1 pt, chart not favorable: 56% vs 52%, +15 units over 220) and BUY LOW (0 for last 3 at the line, model edge >= 0, rec yds / catches: 52% vs 48%); FADE (under on chart-favorable WRs where the model leans under: 68% vs 54%, 28 legs). Rushing- and passing-yards overs are never backed. Order: Quiet overs, Buy low, Hyped (mismatch score + priced-in bar = line vs his average), Fade it. Each section's record is recounted from in/legsnaps.json and in/undersnaps.json on every build with the same rules; weeks before LAUNCH (13) are labelled backtest. + Slip writes bs_slipk_w<W> and fires a storage event (the sheet's bar shows; /mismatches/ is in slipdrawer BARS). Test: tests/mismatch_page.py (port 8934).
- 11/30 11:39 AM: "Share the board" draws the whole board on one 1080-wide canvas (logo, sections with records, team logos from /s/<helmets.SET>/, legs, mismatch scores, prices; up to 6 quiet, 5 buy low, 10 hyped, 4 fades) and shares it as a PNG file (download where file sharing is not offered); "Share as text" keeps the old text list. window.bsMismatchDraw() returns the canvas (used by the test).
- 11/30 11:48-11:49 AM: the mismatch score is labelled (cards: "mismatch score 67/99"; the Hyped lede says it rates the matchup on paper - defense rank, WR/CB chart, hit rate - not a chance to cash; the picture has column heads PLAYER / LINE / MODEL PROJ / MISMATCH / FD ODDS and a footnote). Every leg carries the model's projection (cards "Proj 17.6"; picture column MODEL PROJ).

## Header Messages button (owner 11/30 11:55 AM)
build_site.py puts <a class="srch msgb" id="bsmsgbtn" href="/messages/"> between search and menu, with <b class="mbd" id="bsmsgn"> as the unread count. account.py (ACCOUNT_JS) counts: on bs-account, every 60 s while visible and on return to the tab - signed in and Messages turned on (msg_age) -> msg_inbox, unread in chats not muted + each request (at least 1). window.bsMsgBadge(n) sets it; /messages/ calls it after each inbox load and when a chat is read. Fits at 360 px with the signed-in My BetSweep pill.
- 11/30 2:20 PM (owner: "I like hype score"): the Hyped list's 0-99 number is called the hype score on the cards and the picture.

## 11/30 2:47-2:55 PM
- Today's game links (hero card, the strip, Your team) go to /boards/#at-g-<game>: template.html expandHash scrolls to that card without expanding it ("everything collapsed"); build_site.py's landOnHash ignores the at- form. #g-<game> links elsewhere still open the card.
- Board player dropdown restyled (template.html block after .pdetail .leg; chip() in build_boards.py): stat tiles in an even 2-up grid, label + matchup pill on the top line, the projection large with "proj", FanDuel line / gap pill / price / round + on a bottom rule; flags as round pills; best leg in its own box.
- Board card footers show the real wordmark (/wordmark.png on dark, /wordmark-ink.png on light) instead of the BS badge and typed name.

## In the trenches: pressure, blitz, boxes, tendencies, personnel (owner 12/2: "That limit about pressure man/zone personnel groupings. I really want. Let's figure out how to get it")
scheme.py (reprice step "trenches and tendencies", soft, right after the red-zone model) -> out/scheme.json. build_dossier.py puts `scheme.block()` on each offense's tab of every game preview; build_teams.py puts `scheme.team_block()` under a fourth tab, Trenches (#trenches). No block is drawn when the file is missing or is for another week.
- Sources, all in season: nflverse play-by-play (sacks, hits, scrambles, successful plays, neutral pass rate); the weekly charting, FTN Data via nflverse, CC BY-SA 4.0 (blitzers, box, play action, motion, shotgun, screens, RPO, no huddle; in/ftn_charting_2026.csv, re-downloaded when older than 6 hours); nflverse snap counts (receivers / tight ends / backs / defensive backs on the field per snap). **The credit line "Charting: FTN Data via nflverse (CC BY-SA 4.0)" is a condition of the licence and must stay under the block** (tests/trench_block.py checks it).
- NOT available in season, from any free source: charted pressure (hurries), man or zone, coverage shells. FTN's file with those (nflverse `pbp_participation`) is published after the season; 2026's answers 404 until then. In season they need a paid licence (FTN Data's API, PFF's business tiers) - the owner's decision. Pro Football Reference's advanced stats are not to be wired in (its data-use terms); nflverse's snap counts come from the same site, an open question the owner has been asked.
- "Sacked, hit or flushed" = a sack, a QB hit or a scramble per dropback. On 2025 it tracked the charted pressure rate at r = 0.76 (offenses) and 0.85 (defenses) by team; adding "out of pocket" made it worse (designed rollouts). research/pressure_proxy.py.
- Personnel from snaps: a team's snaps at a position over (all its snaps / 11). On 2025 it matched the charted averages at r = 0.999 by team and 0.98-0.99 by game; it tracks the 3+ receiver rate at 0.92 and the nickel-or-lighter rate at 0.90. research/personnel_from_snaps.py.
- Nothing here moves a projection. research/scheme_legs.py tries every rate the block shows against the frozen projections, Weeks 5-12, held out by week: 168 rate-and-stat pairs, none steady (largest 2.6%, in 4 of 8 weeks). Tuesday watch list: quarterbacks' rushing yards with more backs on the field (-1.4%, 8 of 8 weeks, 181 player-weeks - one result of 168). Last season's charted man/zone, Cover 1/3, two-high, nickel/dime and 11/12 personnel did no better against a plain projection (research/manzone_personnel_2025.py: nothing past 0.5%).
- Last season's man/zone numbers are not shown as a stand-in: the two charted files disagree on level (49% man in 2024's, 32% in 2025's) and a team's rate carried over at only r = 0.46 (research/manzone_stability.py). Within a season a defense's first three games already track the rest at r = 0.7, so an in-season feed would be usable from Week 4.
- Tests: tests/trench_block.py (numbers, both pages, phone and wide, the credit line, no block instead of a wrong one); tests/page_fold.py knows the fourth team tab and the fourth section.

## 12/2, page speed: the first lab baselines, and two load jumps removed
`tests/web_vitals.py` loads the pages people land on (Today, Boards, Builder, Model's Best, Live, the largest player page, a game preview, a team page, the Premier League and NBA boards, the sport picker) in a phone-sized Chrome with the CPU slowed 4x on a slow-4G line (the Lighthouse mobile preset), against a local gzip server, three times each, and keeps the median: largest paint (LCP), layout shift (CLS), blocking time, and the latency of one real tap. It writes `research/vitals.json`; `--check` fails when a page is past Google's "good" line AND a quarter worse than its own baseline. It is not in the publish job (it takes about five minutes); run it after any change to a page's first screen.
- First run found: Boards CLS 0.76, Premier League boards 0.25, Builder CLS 0.19 and LCP 4.2 s, Live LCP 2.7 s ("good" is CLS under 0.10, LCP under 2.5 s). Everything else was inside the lines; taps 40-190 ms everywhere.
- Boards (all eight board pages): scorecards-only mode ('compact' on <body>) was set by a script at the end of the page, so on a slow phone the cards drew full length and then all collapsed. build_site.py now writes one line at the top of <body> when the page has two or more game cards (`_compact_first`, the scripts' own rule). tests/compact_first.py holds the build's choice to the scripts' on every page that carries either script, and checks under the same slow-phone settings that no single shift passes 0.15. What is left on the NFL boards is the phone-only tidy pass (0.10, at DOMContentLoaded): to remove it the tidy has to run per card before the first paint - not done in a game week.
- Builder: the best-legs strip and the market row are drawn above the grid when the data file lands, pushing the grid down 514px. build_builder.py keeps that room from the first paint (`#bqhold`, the two strips' height at each width: 559 / 543 / 514 / 484 / 467px by breakpoint) and the script removes it in the same task that draws the strips; the grid is a screen tall while it waits so the footer is not in sight to be pushed. If the strips' height changes (another row in a card), re-measure and change the five numbers. CLS 0.19 -> 0.01.
- Not fixed: the Builder's largest paint on a slow phone is 4.2 s because nothing can be drawn until its 311 KB (gzip; 2.7 MB raw) data file is in - `fh` (731 KB raw), `bks` and the defense tables are the weight. The fix is a small first-screen file (games, the best-legs strip, counts) with the full file behind it; the Live page (2.7 s) wants the same look.

## 12/2: /status/ - the machine's health on one screen
reprice.py records each step's result and seconds (`STEPS`) and writes `site/data/build-status.json` after the checks (`write_status`): when the build ran, how old the sheet copy was, the steps, the checks, how far the play-by-play / charting / snap counts reach. Names, times and counts only - tests/status_page.py refuses an address, key, e-mail or path in it. build_site.py writes `/status/` (noindex, out of the sitemap, not in the menu), which reads that file and `data/price-moves.json` in the browser: green / amber / red by age (a build older than 24 h amber, 48 h red - a scheduled rebuild is published only when three or more props or main lines moved, so a published build several hours old is normal on a quiet day; a price check older than 90 min amber, 6 h red), failed steps by name, and "kept" for a soft step whose page is still the older copy. Anyone with the address can read it. (An owner-only page is not a small step: the record is a public file beside the site, so it would mean moving the build record into the database behind a signed-in read.) Since the afternoon it also shows `held`: a concept page the publish gate kept back (see the Game Desk section below).

## 12/2: the tests read the build under test
50 test scripts took at least one input from the repo's own `out/`, `in/` or `site/` folder whatever SITE / OUT said (9 of them never looked at the environment). Those folders held old builds (site from 11/23, out from a Week 11 experiment of 12/1, inputs from 11/22), so a "pass" could be about a page nobody serves - builder_fold failed on a Week 12 page while the real page was fine. In a cloud session the three folders are now links to the build being tested (`ln -s /tmp/<build>/site site`, same for out and in; they are in .git/info/exclude). After that every one of them passed on today's build. When writing a test, take SITE and OUT from the environment and fall back to the repo's folders.
- Later the same morning, the boards' tidy pass as well: measured on the published page the pass moved 0.20 (its best parlays carry more than the local copy's, which showed 0.10). The page now wears `bspre` on <body> from the first paint (phones only, written by build_site `_TIDY_FIRST` when the page has four or more cards with a best parlay - tidyBoards' own gate), and "pre-tidy" rules in the stylesheet (right under the `.card.bstidy` rules they mirror - change them together) give an untidied card the tidied card's geometry: condensed header, fine print and stray dots off the kickoff line, the best parlay's order, the work folded, a drawn "Show the work" where the real button will be. tidyDone() takes the class off when the pass has run; without the app script the page takes it off four seconds after load. Boards CLS 0.76 -> 0.00. tests/compact_first.py holds the app script back and compares every card's geometry with the tidied page at 360, 390 and 430px; it also checks the pass runs exactly where the build marked. The frozen weekly receipts are not re-written and still collapse late.

## 12/2: a full publish held by the old concept page, and the gate's one stated exception
A `publish = all` run at 14:50Z was held: "HEAVY PAGE /lab/merged/ 57836 elements". That page is the 'Game Desk' concept of 11/9 (lab/merged/make.py in the site repo stitches it at every publish; noindex, in no menu, waiting on the owner's decision). It draws every game's board and every player's legs on one page, so it grows with the board: FanDuel posted 338 more legs that morning (2,201 -> 2,535) and it crossed the 40,000 ceiling. Scheduled runs were never affected (they crawl a fixed list of pages); only a full publish crawls it. tests/gate.py now prints a heavy page under /lab/ as a NOTE and does not hold for it - the size rule only; a script error, missing file, broken picture or empty value there still holds. tests/gate_rules.py pins every rule with made-up crawl results (no browser). Owner asked whether to retire the concept or keep it (it would need lazy rows to be usable on a phone at this size).

## 12/2: the Game Desk rebuilt - a page a game, from the boards' own card and the builder's own script (owner 9:11 AM)
Owner, asked whether to retire the 11/9 concept or keep it: "Keep it and make it lighter. I do want the game desk to be updated to moreso how everything else looks on the site aesthetically."
- **What it was.** lab/merged/desk.html in the SITE repo, stitched into index.html by lab/merged/make.py, which reprice.py ran inside the clone after every copy (lab/ was on reprice's PROTECTED list). In the browser it fetched /build/index.html to find the week's data file (3.4 MB), fetched /boards/index.html (2 MB) and cut the cards out of it, then drew every game's every player and rung: 57,858 elements with 2,535 legs, its own boxes, colour squares for teams, its own check boxes and slip bar. Today's game cards have linked it since 11/9 ("Game Desk", /lab/merged/?g=<game>) - it was never unlinked, only out of the menu - and the old page did not read ?g=, so that link opened the all-games view.
- **What it is.** desk.py, called by build_site.py right after the Parlay Builder page is placed (`_DESK.place(OUT, SITE, wrap, externalize)`; any failure is printed as "game desk: skipped" and the site goes on). It reads three things the build has already made - out/builder.html, out/builder_data.json, out/matchup-boards.html - and writes site/lab/merged/: the slate (index.html: each game's scorecard, Sweep says, four links in) and one page a game (<GAME>/index.html).
  - A game's page is the builder's raw page with (1) the title, masthead words and chip row changed (chips = All games + each game; the open game's chip is pressed and, tapped, goes back to the top of its card), (2) the game's board card from the boards page put in front of the builder's block, (3) `window.__BS` cut to that game (`slice_data`: its legs renumbered from 0 - the builder finds a leg by its place in the list - its players' flags and logs, the two defenses; no best-legs strip), (4) the builder's slip marked `<aside class="slipwrap" data-desk>`, (5) the Desk's CSS and its joining script (desk.CSS / desk.JS), (6) the boards' Share-this-take script from out/sweepcards.json.
  - The card (`desk_card`): class `gdsk bstidy expanded`, the kickoff line pre-tidied the way tidyBoards would (`_tidy_ginfo`, same rule - change them together), the board's two view buttons replaced by four (`data-dv` = script, proj, lines, legs), a last row of links (Trends, Preview from the usual `<!--bs:gl:GAME-->` mark, Boards, Builder).
  - Views are CSS on `section.card.gdsk[data-dv]`: each rule only says what a view leaves out, so the board's own rules still decide how a shown part looks. No data-dv = the read (confidence, Sweep says, best parlay). lines / legs hide the card's body and show `.gdskb`, the builder's block, as the card's lower half; the builder's header, openers, search, market row, best-legs strip and slip panel are `display:none`.
  - The builder's script is NOT changed and not told it is on a Desk. The joining script presses its two openers for the game once, while `.gdskb` is still out of sight (pressed in sight the builder scrolls the page to its own card), and after that only shows or hides. Everything else on the lines and legs is the builder's own.
  - The slip is the site's (slipdrawer.py): "/lab/" is in BARS and the bar's test for "this page has its own slip" is `.slipwrap:not([data-desk])`. The builder's slip panel stays in the page because its script needs it, hidden: on one game's data it cannot price a slip that also holds another game's leg (it keeps such keys as `extraKeys`, unseen) and its Bet button would send part of the slip. The builder saves the slip without an event, so the joining script compares the stored slip after every tap / slide and dispatches a `storage` event when it changed - the bar, the sheet and the builder all listen for that already. The board card's Add buttons go through the builder's own `window.bsSlipToggle(key)`.
  - Kickoff: template.html's applyLive is not at work on these pages (its script stands down where `.slipwrap` exists, and BSLive answers to one page script). The joining script sets `started` / `done` / `live` on the card, the Live / Final pill, and copies the builder's own `#tk-<GAME>` strip under the card's header each time the builder re-draws; the bet views then carry one line and the link to Live.
  - Shared files: `desk.share` moves every inline stylesheet over 20 KB and every inline script over 5 KB (not `window.__` data) into lab/merged/c-<hash>.css / j-<hash>.js and links them in place (plain `<script src>`, same order). 14 game pages + the slate carry one copy of the builder's script (182 KB) between them; `externalize` then gives each game its data-<hash>.js.
- **Where the old one went.** "lab" is off reprice's PROTECTED list and the make.py call is gone: a full copy replaces the clone's lab/ with the build's (desk.html and make.py leave the site repo with the first publish; they are in its history). A build that could not make the Desk writes no site/lab and the clone's copy stays.
- **Links in.** build_today.py still writes /lab/merged/?g=<game>; wrap() turns that into /lab/merged/<GAME>/ for the games `_DESK_GAMES` says this build made (so a skipped Desk leaves the old form, which the slate sends on). The slate's first script sends ?g=<game> and #<game> to the game's page before it draws; 404.html sends a missing /lab/merged/<GAME>/ to the slate. Out of the sitemap (the "/lab/" prefix), noindex, not in the menu or /all/.
- **The gate (tests/gate.py), finished.** A page under /lab/ never holds the real site, whatever is wrong with it, and is never published broken: the gate runs inside the site clone after the copy and before the commit, so on a concept problem it runs `git checkout HEAD -- lab` + `git clean -fd -- lab` (the last publish's copy stays up), prints NOTE lines, and writes `held: [{page, why}]` into data/build-status.json, which /status/ shows as one amber line. It only does this in a git checkout with CNAME and sitemap.xml at its top; `GATE_RESTORE=0` leaves the folder as built. tests/gate_rules.py pins it with a made-up clone.
- **Measured** (Week 13 board, 2,201 legs in the local copy; slow-phone lab profile of tests/web_vitals.py): first Desk as published - LCP 3.4 s, main thread blocked 527 ms, 58,017 elements. New, heaviest game (KC-LA, 364 legs) - LCP 1.3 s, 14 ms, 3,130 elements (3,999 with lines and legs drawn), 210 KB compressed for the page, its legs and the shared files. The game's data is 19% of the week's file at most.
- **Tests.** tests/desk_page.py (40 checks: pages and slices, shared files, weight, both themes, the four views, the board's own handlers, one slip across the board half / builder half / bar / sheet / a second game, 320-430 px, kickoff and final with the clock moved, old links). tests/web_vitals.py measures the slate and the heaviest game (`--only 'Desk'` prints without touching the baseline).
- **Not done.** The view buttons do not stay on screen while a long list of legs scrolls (the open game's chip is the way back up). On a desktop it is one 820px column. The slate is the template's own scorecard page, so the template's page slip is on it (as on Fantasy or Trade); the game pages use the site's bar.

## 12/2: the literal matchup on every sport's cards - position against position, and Matchup by stat (owner 10:28-10:29 AM)
Owner: "NBA also needs to be fixed with matchups. Needs to be that teams position stats ranking vs opponent defensive ranking against that positions stats" and "Can we do matchup by stat for the other sports like we do with NFL".
- **What an NBA chip said before.** "IND #5 vs guards": the opponent's rank against one of ESPN's three groups, per minute, and nothing for the player's own team. The team's line was three chips (G / F / C). The NFL boards say "KC #7 vs LA #29" - his offense's rank in the stat against the defense's rank against it - and list every stat in a fold.
- **The NBA board** (sports/nba/model.py `position_grid`, called in publish.py): for every team and position, what its own players at the position produce a game and what it allows the other side's players at the position, in points, rebounds, assists and threes - `teams[x]["pos"] = {"off": {pos: {stat: [rank, per game, rank over the last 10 games]}}, "def": {...}}`, and `board["mu"] = {"by", "order", "last", "n"}`. Rank 1 = produces / allows the most. By the five depth-chart positions when the charts cover 95% of the season's minutes (99.9% on 12/2; a player on no chart is left out of the rows), else by ESPN's G / F / C. Per game, not per minute; a position nobody played in a game is a zero for that game. `opp_def` and FORMAT are unchanged - the fields are additions, and a board without them draws the page it drew before (tests build that page too).
- **The NBA page** (build_nba.py): a player's four tiles read "MIN SG #1 vs LAC #4" (`mu_pill`; the note on the tile gives both per-game numbers and both last-10 ranks); his closed row carries the points pair; the team's line is a small table, the team's own rank at PG SG SF PF C over what the other side allows each, last-10 ranks under them (`.nbmg` - not `.nbpg`, which is the page switch's class and broke the top bar for a few minutes of local work); above the two teams, the **Matchup by stat** fold. The key ("How to read the board") says what the ranks are, that the projection itself is still adjusted by guard / forward / center, and that a season rank can rest on a player who is out tonight. "Who's out" shows none of it.
- **NBA Mismatch Board and Hunches** (build_sport_pages.py `nba_mu`): the same rows - a soft spot is a defense ranked 1-4 in what it allows his position; the card's tag is the pair and the sentence names his own team's rank too.
- **Soccer, all five leagues.** sports/soccer/roles.py: `GRID` (strikers; wingers and wide midfielders; central midfielders; full-backs and wing-backs; center backs - the widest sets the per-player pill of 12/1 falls back to, so every outfield starter is in exactly one), `RoleRanks.grid(club)` and `grid_meta()`. Both publishers add `teams[x]["pos"]` and `board["mu"]`; a board keeps saying it tried (`mu.order` empty) so the Premier League's kept-board rule does not rebuild every run for want of rows, and that rule now also rebuilds a kept board from before the rows. The cards' fold (build_epl.py `mbs_block`): each set by goals, assists, shots, on target - the club's starters beside what the other side allows theirs; the small number is the figure per 90 minutes (a season has too few starts a position for a last-N rank). Clubs with under 5 starts in a set have no row.
- **College football.** The board is built from final scores, so its stats are points. sports/cfb/publish.py adds `teams[x]["sc"] = {"pf": [rank, a game, rank over the last 4, a game over them], "pa": [...]}` (rank 1 = scores / allows the most, among the rated teams) and `board["mu"] = {"last": 4, "n"}`. The card's table (build_cfb.py `mbs_block`) has two rows - "points, rated" (our rating: the defense's place turned round, so 1 = allows the most) and "points a game" - is open, not folded, and its heads say "scores" / "allows" because the tiles under it rank a defense the usual way (#1 allows the least). A yardage matchup needs a team-stats feed the job does not read (the play-by-play is 500 MB a season).
- **Whose numbers a rank rests on (added the same afternoon).** A rank is the team's season at the position, so it can describe players who are not playing. sports/nba/model.py `position_absent`: for each team, the share of its season points at a position scored by players out tonight (the injury report's names matched to box-score ids within the team); a fifth or more goes on the board as `teams[x]["pos"]["miss"] = {pos: {"share", "names"}}`. The page puts a dagger after that team's own rank wherever it shows (the team's table, the pills, the fold's cells - `.nbx::after`, so the rank's own text is unchanged), names the players in a line under the team's table and in the fold's group row, and the Mismatch Board adds the clause to its sentence. On 12/2: 15 team-positions on an 11-game night - Detroit's point guards 92% (Cunningham, Okorie), Memphis's power forwards 75%, Philadelphia's small forwards 72% (Jaylen Brown), Sacramento's shooting guards 70% (LaVine). **A correction:** before the numbers were run I told the owner that Minnesota's "SG #1" was mostly Anthony Edwards, who is out. It is not: he has played 4 games (133 points, about 17% of that row, under the line); the row is Dosunmu and Hyland, who play. Minnesota's marked position is point guard (LaMelo Ball, 57%).
- **One renderer.** build_nba.py `rk_cell` and `mbs_fold` (the NFL fold's markup, styled by template.html's `.mbsg`); soccer and college football call them. A long table waits in a `<template>` until the fold is first opened (NB_JS catches `toggle` on the way down), by the 12/1 rule for a player's fold-out.
- **What it is not.** A display. No projection or chance moved: the NBA model's matchup step is still the G / F / C per-minute grid, the one the tests scored (it moved the points error by about 0.003 - sports/README.md); a five-position step has not been tested. The soccer rows are starters only.
- **Weight** (same boards drawn both ways; slow-phone lab profile of tests/web_vitals.py, median of 3, 11-game NBA night): the NBA page 107 -> 135 KB compressed and 4,639 -> 6,777 elements at load (the tiles and the fold are in templates: 37,500 with them); largest paint 1.29 -> 1.24 s (no change), a tap on Projections 112 -> 176 ms (the opened card draws two small tables and a pill a row; the good line is 200). Premier League 257 -> 272 KB and 12,593 elements at load (the folds add none until opened); the other leagues +3 to +9 KB; college football +0.
- **Tests.** tests/nba_board.py (122: the board's rows and their order, the team line, the pair on every row and tile against the board, the fold closed / opened / hidden in Who's out, the key, and the page a board without the rows makes); tests/epl_board.py, run for each league by tests/soccer_leagues.py (the club rows, their agreement with each player's own pill, the fold; a board that lists only some of a league's clubs - MLS in its playoffs, 8 of 30 - has gaps in its ranks and the check says so); tests/cfb_board.py (the ranks redone from the made-up season's results, the table's cells, older boards); tests/sport_pages.py (every NBA Mismatch card against the board); sports/tests/test_groundwork.py (`position_grid` and `RoleRanks.grid` on leagues small enough to add up by hand). All were also run with the new code on the boards published before it (the state between a push and the next feeds-sports run): every page falls back to what it drew before, college football to the rated row alone.
- **A correction found on the way.** tests/epl_board.py's "the record block is the record file's" check had been failing whenever the panel's FanDuel rows were on the page - the live page included - because the rows added on 12/1 (93d34eac) were never added to the list it compares with. The page was right; the check now reads them from the shipped record.

## 12/2: the Parlay Builder's first paint, measured part by part (roadmap: builder and Live first paint) - analysis only, nothing changed
The slow-phone lab profile (CPU 4x slower, 1.6 Mbps) on the published page, read with a probe that lists every largest-paint entry and each file's start and end:
- **The timeline.** First paint 1.20 s (the menu button); the title "Parlay Builder" at 1.34 s; then nothing until 4.87 s, when the script has the week's data and draws the strips and the games. The page's HTML (118 KB compressed, mostly the builder's own 177 KB script) finishes at 1.98 s because it shares the line with the data file; the data file (385 KB compressed, 3.4 MB as text) runs from 0.29 s to 4.25 s; the script then needs about 0.6 s. The "largest paint" the baseline reports (4.3-4.9 s) is the best-legs strip's caption, a hair larger than the title - so the number is honest: that is when content appears.
- **The data file by part** (compressed cost, measured by leaving each part out of the whole): the legs are 273 of 378 KB. Inside them: the other books' prices and link ids `bks` 61, the flags `fh` 58 (nearly all of it the sentences), the per-ending chances `sc` 24, FanDuel ids `fd` 22, the warning text `w` 11. Beside them: the defense game logs `def` 60, game lines `gl` 21, player flags `pf` 16.
- **What the browser never reads.** `bks[book].u` (the script uses `.o` and `.s`; the Python consumers - Line shop, booklinks - read out/builder_data.json, not the page's copy): 9 KB. `fd.u` is read in one place, for a one-leg link, and is always either empty (1,464 legs) or exactly `addToBetslip?marketId=<m>&selectionId=<s>` (1,059): with the script building that form itself, another 7 KB.
- **What would move the number**, in order of gain for risk: (1) the first screen drawn at build time by the builder's own script in the build's own browser (the publish job already has one for the crawl) and shipped as HTML that the script replaces when it runs - content at about 1.3 s instead of 4.9, taps answered once the data is in; desk.py cuts the builder's page, so it must drop that part. (2) A second data file, asked for AFTER the first draw (asked for in parallel it does not help: the big file still finishes last): `def`, the flag sentences, the book link ids and `fd` - the first file falls to about 185 KB, roughly a second sooner on this profile; every use site needs a guard and a re-draw on arrival (`def` has one, `bks` eight, `fd` eleven; the flags are merged into `l.fl` at start-up and read in many). (3) The page copy without what the browser never reads: 16 KB, 0.1 s.
- **Why it was not started the same day.** It is the flagship page and its script is the one the Game Desk runs unchanged; the work wants its own cycle with builder_fold, builder_save_pop, the six slip suites, builder_slip_totals and desk_page run before and after. The Live page (2.7 s) has the same shape and should follow the builder's fix, not precede it.
- **12/2 evening: option (1) is in (first_screen.py, a build step after the site step).** The built /build/ page is opened in the build's headless Chromium at phone width with nothing stored, and what its own script drew is copied into the page as plain HTML: the best-legs strip with its first four cards and the market row (inside `#bqhold`, which the script already removes as it draws its own), and every game's folded card (inside `#games`, which the script already overwrites). No card is made by this step, so it cannot drift from the script. Local slow-phone lab: largest paint 4.72 s -> 1.26 s; layout shift 0.011 -> 0.000 (with the real strips in the hold its min-height is switched off, so the strips' own height is exact - the five numbers under "Builder" above now only matter for a build without this step). The page is +44 KB as text, about +7 KB compressed. What it does NOT change: the script is still ready only when the data file is in (about 4.7 s on that profile).
- **A tap on the first copy is handed over.** The first copy has no script behind it. A one-line listener written with it notes the last tap on one of its buttons (the button's own data- attribute and its place among the buttons that share it: `window.__bsTap`); the builder's script presses the real button right after it removes the hold, if the tap is under ten seconds old, and sets `window.__bsUp` so the listener stops. Links in the first copy (Trends, Preview) are ordinary links and work at once.
- **When it does not run.** No Chromium, the page drew no games, a game open on a first visit, a script tag inside the drawn part, or the two marks (`<div id="bqhold" class="bqhold" aria-hidden="true"></div>`, `<div class="games" id="games"></div>`) not where they were: the step prints "first screen: skipped - why" and the page is as it was before this change. The step is "soft" in reprice.py. The Game Desk is cut from out/builder.html, which this step never touches, so Desk pages carry no first copy.
- **Tests.** tests/builder_first.py (44 checks): the first copy is on screen while the data file is held back; nothing moves when the script takes over at 390 and 1280px; the copy is gone and no id is on the page twice; a game header, an Add on a best-legs card, a market button and the third game's header tapped on the copy are each pressed for real; an old tap is dropped; a returning visitor's slip is drawn as before. Passes on a page built without the step (it says so).
- **Still open:** options (2) and (3) - the second data file and the fields nobody reads - which are what would bring the script itself up sooner; and the Live page, which has the same shape (its list is drawn from data).

## 12/2: soccer line-ups are news - the price pull follows the elevens and the site rebuilds for them (owner 12:41-12:45 PM)
Owner: "our soccer pages need to update immediately once lineups come out" and "once lineups come out a lot of Fanduel lines get updated too. That's when people mostly make bets on soccer".
- **What happened that day.** The elevens for the four 1:30 PM matches reached the feeds-sports branch at 12:39 PM and nothing told the site: no rebuild is due on a Wednesday afternoon (reprice's timer is three-hourly off game days) and the price job's second pull had been taken three hours before kickoff, before the elevens. Both windows were done by hand that day (sport-prices `again=4`, then reprice `publish=all`): 1:30 kickoffs live 12:53 PM, 2:15 kickoffs' elevens live 1:24 PM and their prices pulled 1:27 PM.
- **How late the feed is.** The clubs named their teams at 1:00 PM for the 2:15 kickoffs; ESPN had none at 1:06 or 1:11, one match at 1:15:49 and all four at 1:17:30. So ESPN is about a quarter of an hour behind the team news, and everything below starts from ESPN's time. Before kickoff ESPN lists each starter as G / D / M / F with a formation; the detailed places (CD-L, AM-R ...) arrive between then and kickoff, match by match (Hull v Forest had them 13 minutes out, the other three 1:30 matches did not).
- **The price job** (sports/snapshot_prices.py `due`, `posted_for`, `lineups`): still two pulls a match. The first is unchanged (inside 30 hours, none yet). The second is now owed once the match's elevens have been on the feed for `--settle` (1) minute (no longer: the feed is already a quarter of an hour behind the clubs) - read from the branch itself with a blob-less git fetch (public, no token; the raw file address can serve a copy five minutes old) and matched to the odds service's event by both clubs' names (`same_club`: 'Bournemouth' ~ 'AFC Bournemouth', 'Brighton and Hove Albion' ~ 'Brighton & Hove Albion', never City ~ United) - or, when the feed is out of reach or never shows them, inside the last `--late` (0.75) hours. A snapshot taken inside the last 54 minutes counts as after the team news whatever the feed says. One retry ("again") only when the pull after the elevens came back with fewer markets than an earlier one, 15 minutes on. index.json now keeps each snapshot's market count (`mk`, beside `snaps`). Each snapshot's `pull` says which rule took it: early / lineups / late / again / hand.
- **The page hears of new prices.** build_sport_pages.py `fd_sig`: a league's signature ends with each match's newest snapshot time, so reprice `publish=changed` sends the league's folder when a newer pull is on the page (before, only the elevens flag was in the signature, so a price pull alone published nothing).
- **Credits.** Unchanged by design: the three-hour pull was replaced, not added to. December so far 259 of the job's 1,200 (it includes 59 from the two hand pulls on 12/2 and a re-pull on 12/1). The month has about 60 more matches at about 15 credits each, so the cap is close: about 1,160 by the 31st if nothing else is pulled by hand.
- **Tests.** tests/sport_prices.py (55 checks, no network and no key: every timing rule, the name matching against the odds service's and ESPN's real spellings, the link ids, and whole runs with the odds service and the feed stood in for - what is written, what is counted, that the cap still stops a pull and that the key reaches no file or log line).
- **Who starts what** (.github/feeds_sports.py on the site repo, `lineups_step` with `lineup_plan`, the last step of the feeds-sports job). Each match's lineups.json row now carries `posted_at`, the stamp of the run that first saw its elevens (and each starter's `fp`, ESPN's formationPlace, when ESPN gives one). In a league whose prices are saved (`PRICED`, the Premier League): a minute after `posted_at` the step starts sport-prices.yml, waits for it (about twenty seconds; it polls for a minute and a half) and then asks reprice for `publish=changed`, so the elevens and the prices go out in one publish. In any other league it asks for the rebuild in the run that first carries the elevens. Nothing is remembered between runs: what is owed is worked out from the run's own files and the two jobs' lists of runs (a price run created after the elevens were ready; a rebuild created after that price run finished; cancelled runs do not count), so a run GitHub cancels half way loses nothing. The NBA night rule runs after it and does not ask twice.
- **What it does not do.** It does not ask ESPN between runs. The job runs about four times an hour (after sheet-mirror and price-moves) but unevenly: over the 100 runs of 12/1 20:42Z to 12/2 20:42Z the gaps had a median of 8 minutes, a mean of 14.5 and a longest of 48.5, so an eleven posted at a random moment waits 11 minutes on average for the run that sees it (a tenth of the gaps are over 25 minutes). The published page then follows in about seven minutes (the run itself, the price job, the rebuild, Pages): about 18 minutes after ESPN on average. (The comment in .github/feeds_sports.py still says eight and twenty-three; it is wrong and is to be corrected with that file's next change.) The cure is a wait inside the job, and it is in the file but OFF (site main b1c605479, `lineups_watch`, `watch_ok`): while a match is 30 to 78 minutes from kickoff with no eleven on the branch it asks ESPN about each such match once a minute and starts the job again the moment one has its eleven, or when its 330 seconds are up and a match is still waiting (never when a run is already queued behind it). It is off because the workflow says `cancel-in-progress: true`: a new run would CANCEL the run that asked for it, and GitHub tells the person who started a cancelled run - the owner, whose timer starts most of these. `watch_ok()` reads `.github/workflows/feeds-sports.yml` and turns the wait on only when that line says `false`; then a run queues behind the one that asked. Changing that word is the owner's (a session does not push workflow files): Actions jobs are free on this public repository, and the cost is one small ESPN request a waiting match a minute. The page itself does not wait for any of this: it asks ESPN in the visitor's browser (below).
- **Order of shipping that matters.** The generators' half went out first (a5f5448d, then the one-minute settle): were the feed job to start the price job before the price job knew the new rule, the pull would find nothing owed.

## 12/2: the line-ups on a pitch, on the soccer boards and builders, and drawn the moment ESPN has them (owner 12:41 PM)
Owner, with a picture of another app's line-up screen (a pitch, each eleven by its formation, a photo, shirt number and name a player): "On our soccer pages, can boards and builder look like this? You'll see stats by clicking on a player. Also our soccer pages need to update immediately once lineups come out."
- **What is drawn** (sport_pitch.py: `XI_CSS`, `XI_JS`, one script for boards and builders). Both elevens on one pitch, the home side at the top playing down (so its right back is on the viewer's left, as on the picture), each row a line of the formation. A player is his shirt number on his club's colour, his name and his chance to score or assist; the best of each side wears a white number. Under the pitch: both benches, and a note that says when the elevens came in and where the places come from. No photographs and no crests - BetSweep has no licence for either, the same reason the boards wear lettered badges. `kit()`: the away side wears its second colour when the two first colours are close (Brentford v Arsenal: two reds), and nobody wears the turf's green.
- **A tap on a player.** On a board his own row - the one in the list - is carried into a sheet over the page and put back where it was when the sheet closes (`show` / `close`), so every chip, every + and every rule the row has is the one already on the page; nothing is drawn twice. In a builder the sheet holds his markets (`pcard(pi, '*')`), each with its slider and its Add. A starter the model has no numbers for (he has not played in his club's last five) says so. The sheet is a dialog: the keyboard goes into it, Escape or a tap outside closes it, the keyboard goes back to his disc.
- **Where a card opens.** A match still to start has a Line-ups button (hidden until it has an eleven) in front of Projections and Who's out; a card with line-ups carries `data-defview="pitch"` and its header opens to them (build_nba.py NB_JS reads the attribute; every other card opens to its projections as before). In a builder the game's tabs gain Line-ups in front and the game opens to it.
- **Where a starter stands** - one rule, written in Python for the boards (sports/soccer/roles.py `detailed`, `fine`, `PLACES`) and again in the page (`role`, `fine`, `layout`), and tests/soccer_pitch.py holds the two together. (1) ESPN's drawn places ("CD-L", "AM-R") once it has drawn them. (2) Before that ESPN gives a line (G / D / M / F), a formation and each starter's `formationPlace`, 1 to 11 - which the feed did not keep until 12/2 (`fp`). Set side by side on every eleven that had both that day, a formation's numbers always meant the same places: ten elevens in three formations, 4-2-3-1, 3-4-2-1 and 5-4-1, all exact (`PLACES`). sports/places.py (first step of sports/job.py) adds every formation the feed's line-ups show both for to feeds-sports `places.json` and notes, without changing anything, an eleven drawn differently. (3) A formation not in the table yet (Atletico's 4-4-2 that night): each starter is put on ESPN's line by his usual role and the pitch SAYS "exactly where is our reading". `layout`: sort by how deep the role plays, cut into rows by the formation's numbers, order each row left to right by the place's side.
- **A fix found on the way.** The boards took tonight's role from ESPN's place as soon as an eleven was posted - but before ESPN draws the places every midfielder is "M" and every forward "F", so for the hour that matters every M read as a centre midfielder and every F as a striker, and the position-against-position pills used those. Now tonight's role comes from `fine()` (drawn places, or the formation's numbers); with neither a starter keeps his usual role.
- **What the boards carry** (both publishers): `matches[i]["xi"] = {"at", "home": {"f", "p": [[name, shirt, place, formation number, board id or None] x 11], "b": [[name, shirt, board id or None]]}, "away": ...}` for a match still to start with a posted eleven (RL.xi_rows), and `board["places"]`, the table. The Premier League's board ids are not ESPN's, so its publisher keeps the id it found each ESPN name under (RL.find).
- **Immediately.** The page does not wait for a rebuild: while a match is 95 minutes or less from kickoff and the page has no eleven for it (or one ESPN has not drawn yet), `watch()` asks ESPN's public summary for that match in the visitor's browser - the address the live pages already read - and `take()` draws what comes back: the Line-ups button, the pitch, XI / Bench beside the names in the list, and "read from ESPN just now". A minute apart for the game the visitor has open, three minutes for the others, five once an eleven is on the page, never when the tab is hidden, and no more once ESPN's own drawing is in. A starter is tied to his row by ESPN's id in the four leagues whose rows carry it; in the Premier League by name - roles.find, written again in the page - for which a row of a match inside 30 hours carries its player's folded full name (`data-fn`; a builder's player `fn`).
- **Weight.** Premier League board 265 -> 289 KB compressed (the page carries the script, the styles, each row's chance to score or assist, the names for the near matches and the new tile below); La Liga 206 -> 230, MLS 80 -> 93; a league's builder 22 -> 36 KB.
- **Tests.** tests/soccer_pitch.py: the rules with no browser (the real elevens of 12/2 are in tests/fixtures/lineups_2026-12-02.json); the page's copy of each rule against the Python (role on 28 elevens, fine, fold, find on 286 board players against the real squads, the short names); every board with an eleven at a phone in both themes and at a desktop - the pitch is the board's eleven in its formation the right way up, values, benches, the sheet in and out, the other views; the page's own check with ESPN stood in for, with the clock an hour before kickoff, in every league; and each builder. tests/epl_board.py reads the third button and the fifth tile.

- **Kept after kickoff (the same evening).** The Line-ups view used to vanish at the whistle: boards carried `xi` for matches still to start only, so a pitch someone was looking at ten minutes before kickoff was gone a minute after it. Both publishers now write `xi` for any match the feed has a posted line-up for (the feed keeps a match through play and after), `sport_pitch.data` carries those matches marked `"s"` (their state), and the card keeps its Line-ups button - but opens to the projections, as a started match always has. `roles.xi_rows` adds a sixth item (1) to a starter who has gone off and a fourth (1) to a substitute who has come on; the pitch dims the first with a ↓ and rings the second with a ↑, and its note says "The elevens that kicked off ... as of this page's last build" (the numbers under the names are the chances he was given before kickoff). The page never asks ESPN about a started match. **A trap in the feed:** before kickoff ESPN's `subbedIn` / `subbedOut` are not yes-or-no values, and the feed's `bool()` stores `on` and `off` as true for EVERY player of a match still to start (all eight elevens of 12/2) - so `xi_rows` reads them only when the line-up's own state is `in` or `post`, and only when they are exactly true. Anything else that reads `on` / `off` from `lineups.json` must do the same. Tests: `tests/soccer_pitch.py` (217 on the local build: a match in play with eight substitutions marked, one with none).

- **The first line-up that went through by itself (MLS, New England v Philadelphia, 12/2 evening) - and the two faults it showed.** Feed run 46991802016 started 23:08:27Z on its usual trigger, read both elevens at 23:08:38Z, built the board and logged `line-ups: rebuild asked for - mls 401933719` at 23:09:16Z; the publish it asked for went out at 23:11:28Z (site a2b0908c1) - 2 minutes 50 seconds from the feed's first sight of the elevens to the live page, nobody touching anything. The run before it was at 22:42Z, so when ESPN first had them is not known closer than that 26-minute hole. **Fault 1, ESPN's data:** at that first read every New England starter had the position `SUB` (Philadelphia had G / D / M / F), beside a formation and formation numbers 1-11. `detailed()` took any code outside G/D/M/F for a drawn place, so the page drew New England as one row of eleven. Now a code counts only when `role()` reads it (Python and the page's script alike), and `learn()` skips such an eleven - New England then resolves through the 4-2-3-1 table. Four minutes later ESPN had drawn both sides properly: all 22 places the table gave from the 5:08 numbers were the places ESPN drew at 5:12 (4-2-3-1 built in; 4-4-2 learned from Brentford that afternoon) - the first check of the table on a league it was not made from. **Fault 2, mine:** a side's best player wore the class `top`, which is the site's sticky header bar (`.top{position:sticky;top:...}` in the template's stylesheet). It did nothing until `.pp` became `position:relative` for the went-off badge at 22:55Z; from then the header's offset moved the best player's disc 48px down the pitch on every pitch on the site. The class is `best`, `.pp` sets `top:auto`, and `tests/soccer_pitch.py` checks every row of a pitch is level. Both fixed and live 23:22:41Z (site aa1ba507a): the broken New England half was live for 11 minutes, the shifted disc for 27. **Rule for new markup:** a class name on anything inside the site's shell must not be a bare word the template styles - check the two stylesheets under `/s/` (`top` is the one that bit; `on`, `off`, `half`, `mid`, `dot` were checked and are free).
- **When the feed job really runs.** Its own schedule (`4,19,34,49`) fired once in fourteen runs that evening; what drives it is the two jobs it follows - sheet-mirror at :05/:35 and price-moves at :12/:42 - so it runs at about :08, :12, :37 and :42 and leaves two holes of about 25 minutes an hour. That is where the 11-minute average wait comes from. The in-job wait (off until the workflow's `cancel-in-progress` reads `false`) closes it; nothing else in a session's reach does.

## 12/2: "to score or assist" - what was built and what is still closed (owner 12:46 PM)
Owner: "'To score or assist' is a major leg we can bet on. I personally like adding it. Let's figure it out".
- **The number.** The model's chance of either is 1 - (no goal)(no assist), the two taken as separate events (build_sport_pages.py `s_legs`, there since 12/1 with two seasons of calibration). Checked again on 12/2 over the four leagues' season files: 14,672 starts of 60 minutes or more by players with eight or more starts - a starter scored AND assisted in one match 227 times against 226.1 expected if the two were separate (lift 1.00; by scoring band 0.91 to 1.10, all inside the noise). So the formula needs no correction.
- **On the boards** (build_epl.py `player_li`): a fifth tile in a player's fold-out, between An assist and Shots - the chance, its fair price and a + that puts the same leg on the slip the builder's does (`~ga|1`).
- **FanDuel's price.** The odds service carries no key for this FanDuel market (its list of markets read 12/1 and 12/2), and a FanDuel link needs the market's own number, which is never guessed. What is shown instead, in words and never as a price in the slip's sums: what FanDuel's own anytime-scorer and assist prices for the player work out to (`sport_pitch.either_price`, the book's cut left in both), and that FanDuel prices the market itself on the match page.
- **Two things the price job now does toward it** (sports/snapshot_prices.py). `probe`: ONE look, the first run after 12/2, at which FanDuel markets the odds service lists for a match (one credit, not repeated; `epl/markets.json` on the sport-prices branch; the log shouts if a key looks like score-or-assist). `ev_path`: each snapshot keeps FanDuel's page for the match as a path, only when the link is exactly sportsbook.fanduel.com/soccer/<league>/<match>-<number> (another shape is logged as an outline and not kept); with it the tile and the builder's box gain "Open the match on FanDuel".
- **Opened the same evening.** The one look paid: at 21:06Z the service's list of FanDuel's markets for Tottenham v Fulham (`epl/markets.json` on the sport-prices branch, 24 keys) held `player_to_score_or_assist` - a key its documentation page does not show. The price job now asks for it in place of `totals` (which no page read, and which FanDuel returned for three matches in ten, so a pull costs what it did or one credit more), and the pages read it like any other player leg: `fd_prices` files it as `ga`, `fd_leg` / `fd_leg_ids` give its price and its market and selection numbers, so the board's tile says "FanDuel +125", the + carries the link, the builder's box shows model, book and edge, and the slip can send the leg to FanDuel. The estimate from the scorer and assist prices is shown only where the leg's own price is not saved. Other keys the list shows that the job does not pull: alternate_spreads, alternate_totals, corners markets, btts_h1, draw_no_bet, h2h_3_way, h2h_h1, halftime_fulltime, player_first_goal_scorer, player_goals_alternate, spreads, totals_h1.
- **Not done.** The Best legs strip still leaves the leg out (it would lead every player's list); the FanDuel grading panel (sports/epl/fd_grade.py) does not grade it yet.

## 12/2: FanDuel's names against the board's - one pairing per match (found the same evening, on the first score-or-assist prices)
- **What was wrong.** With the new price on the page, Tottenham v Fulham showed no FanDuel price at all for Rodrigo Muniz or Dominic Solanke, although FanDuel prices both. The pages looked a player up by the same name only - the board's full name or its short one, folded - and FanDuel writes "Rodrigo Muniz" and "Dominic Solanke" where the Premier League's data has "Rodrigo Muniz Carvalho" and "Dominic Solanke-Mitchell". Measured over the nine matches with saved prices: 149 of 288 board players had a price. It had been true of every player leg since 12/1, not only the new one.
- **Why not the squad rule.** `roles.find` (the lineup matcher) places 184 - and gets two wrong: Dean Henderson, Palace's keeper, took Jordan Henderson's prices, and Daniel James took James Justin's. It was written for one club's whole squad, where "the only Henderson" means something. A book lists some players of both clubs and gives no club. A wrong price with a bet link is worse than no price.
- **The rule.** `roles.pair_listed(squad, pool)`, one pairing per match with both clubs together: (1) the same name, full then known-as; (2) the same with spaces closed, or the same words in another order (the data has "Tanaka Ao"); (3) FanDuel's name carries the player's known-as name AND something else that is his - another word of his full name, or a first name that is his first name ("Joseph" for Joe, "Oliver" for Oli, one letter apart at five letters, a short table `NICK`) - and an initial in the known-as name ("B.Fernandes") has to start one of the other words. Rules run strictest first, a name taken is out of reach of the next rule, a name two players could take goes to neither, and a rule runs again while it places anyone. `fd_prices` keeps the result as `who` per match; `fd_leg` and `fd_leg_ids` read it - nothing looks a FanDuel name up by itself any more.
- **Measured.** 183 of 288 (from 149), no pair wrong on a read of all 34 that are not the same name, and every one of FanDuel's names that has a player on the board found him; the 17 left over are players the board does not carry (out, or not in the squad it projects). Tests: `tests/sport_prices.py` sections 10 and 11 (the real spellings, the two wrong pairs, namesakes, three Gabriels at one club, and the pages' own reader).
- **The weekly grade uses the same pairing, and grades the new leg (format 2).** `sports/epl/fd_grade.py` had its own rule - any FanDuel name ENDING in a player's short name - so a goalkeeper called Henderson who played would have been graded on Jordan Henderson's prices, and kept: a match is graded once. It now pairs with `roles.pair_listed` on full names from the mirrored Premier League file (`epl/fpl.json`, by player number; the board's `full` as a second source), every row of the match in the pairing whether or not the man played. "To score or assist" is graded from the day its price is saved: the model's chance is `1 - (1 - p_goal)(1 - p_assist)` from the lock, a hit is a goal or an assist. A match kept under format 1 is graded again while its gameweek file, lock and snapshot are still on hand (its entry then carries `"f": 2`) and left as it was once they are gone. On the one match in the record that evening (Coventry v Ipswich): 105 legs for 15 players became 132 for 18, none lost, none wrong. The board's record table gains a "To score or assist" row when there are legs. Tests: `tests/fd_grade.py` (23).
- **Limits.** A player FanDuel lists under a name that shares no word with his known-as name gets no price. The pairing is per match, so a transfer or a new spelling needs no table - but `NICK` is a table, and a short form missing from it costs that player his price until it is added.

## 12/2: a publish run that waited behind another starts from main as it is now (found the same afternoon)
- **What failed.** Run 46966040221 (publish=all) was asked for at 20:40:59Z while the feed job's own rebuild (the NBA night's hourly one) was running. It built, passed the crawl and the gate (736 pages, 0 problems) and then failed at the push: "could not apply ... Merge conflict in nba/sig.json, seriea/index.html ...". Nothing went out; the run in front had already published the same generators' pages, so the site was not left behind.
- **Why.** actions/checkout gives a run the commit main had when the run was ASKED for, not when it starts. A run that waits behind another therefore builds on the commit from before the other's publish, and where both changed the same files (any sport folder) its commit cannot be put on top. Two runs in a row were rare; with soccer line-ups asking for rebuilds beside the NBA night's hourly ones they are ordinary.
- **The fix** (reprice.py `fresh_base`, first thing in `main`): on the job's runner only (`GITHUB_ACTIONS=true`), a clean checkout is fetched and moved to origin/main before anything is read from it; the log line starts `[base]`. A checkout with changes in it, a folder that is not a checkout, a session's clone, or a fetch that fails: used as it is. tests/fresh_base.py makes the collision with real git (an origin, the job's shallow checkout, a second publish landing while it waits) and shows the same publish going through after the step.

## 12/2 evening: player pages - every line against his season (roadmap: hit-rate chart per line)
- **What it is.** Under each props group on a player page (Receiving, Rushing, Passing - not Touchdowns, not Unders), one small chart a market (build_players.py `ladder_chart`): a bar a FanDuel line, lowest to highest, its height the share of his games this season that cleared it (the same count the table's "This season" cell shows, from `cleared()`), and a tick across the bar at the chance the FanDuel price implies. A bar five points or more above its tick is green and carries a mark (`HRL_GAP`); the caption names the line with the widest gap when it is ten points or more, and says there is none otherwise.
- **What it is not.** It is not a model number and not a pick: the model's % stays in the table, the legend says "his N games", and the section note says it is history over a handful of games. It is not used by Best legs, the risk check or any slip.
- **Rules.** At least four games and three lines (`HRL_MIN_GAMES`, `HRL_MIN_RUNGS`); a ladder longer than twelve keeps the twelve lines priced nearest even money. Quarterback markets count only his starts (`_games_for`, as the table does).
- **Tests.** tests/player_hitrate.py reads the built pages: every bar against the table row under it (count, height, tick from the row's price), the mark's rule, the caption's rule, no chart where there should be none, and on 360 / 390 / 1280px that nothing is cut or scrolls sideways. First run: 197 charts, 974 bars on 97 pages, 6,961 checks.

## 12/2 8:46 PM: builder game lines under the wrong logo (owner screenshot, ATL-DET)
- Owner: "Game lines need to be on opposite side so they're under the correct logo". The card's header takes left and right from `sides(g)` (away team left); the game-lines grid, the alternate spreads and the two player lists took `g.a` then `g.b`, which is the id's order. In every game whose home team comes first in the id (ATL-DET, DEN-MIA and five more that week) the prices sat under the other team's logo. All four now read `sides(g)`. The Game Desk runs the same script. tests/builder_sides.py opens every game and checks each side's moneyline and spread, the alternates and the player lists against the header (34 failures before, 111 passes after).

## 12/2 evening: season page - where the projections miss, and a model-version log
- **Where the projections miss** (build_season.py `miss_block`): from the frozen legs, one row a player, week and stat (projection before kickoff against what he did). By stat: player-games, projected, actual, average miss, his season average's miss beside it, bias. Teams and defenses on rushing + receiving yards together: listed only with 12+ player-games and a bias two standard errors from zero, five a list; the footnote says how many would pass by chance. First read (weeks 6-12, 2,888 player-games): no team stands out; three defenses do (players facing DET and BUF run under the projection, facing TEN over it). Nothing here changes a projection.
- **Model versions** (model_version.py, a soft step before the season page): a fingerprint of 'AUTO - Settings' by section and of calib.py's constants by name. A new line is added the day a part changes, naming the part and never a value; the log is read back from the published /data/model-versions.json because the build keeps nothing of its own. Sections with under four values are pooled so a digest cannot be guessed back into a number. Plain words for a version go in model_notes.json ({"<id>": "sentence"}). First entry 12/2 (3a50fba): earlier changes are in the development log only.
- **The season page is now built by every publish** (reprice.py: "season page", soft). It was a hand-run Tuesday step; the page it makes from the same tabs was compared with the published one (only the build stamp and a pending promo differed).
- **Trap:** a second `section.card` with an `id` on a page makes the site script treat the page as a board of games and fold it to scorecards (the season page went blank locally). The two new blocks carry `data-bk`, not an id.
- tests/season_miss.py recomputes the block from in/legsnaps.json and runs model_version.py in a scratch folder (first run, unchanged, a constant changed, a sheet setting changed, no value written).

## 12/2 9:20 PM: the strip of page between the builder's chip row and the market dock (owner's 8:45 PM screenshot)
- The dock ("Bet by market", shown once the market row scrolls away) is `position:fixed` and placed by script under the chip row. On an iPhone the bars above slide while the page scrolls and the dock can sit a few pixels low for a moment: the page showed through the gap. On phones the dock now sits one layer under the chip row (z-index 4) and reaches 16px up behind it (`.mkdock::before`), so a gap shows the dock's own background. Not reproducible in headless Chrome without forcing the gap; tests/builder_sides.py forces 8px and reads the pixels (fails on the build before, passes after). Not seen on a real iPhone.

## 12/2 night: the builder's data in two files (owner 9:25 PM: "Get to work on it now")
- **Why.** After the first screen was written into the page, the script was still ready only when the whole data file was in. With the odds tab repaired the file had grown to about 530 KB compressed; on the slow-phone profile the page answered a tap at 7.5 s.
- **The split** (build_builder.py `_page_split`). `DATA` and out/builder_data.json stay whole (the Game Desk, Live, Line shop and the slip files read that). The PAGE's copy drops what its script only ever shows: each flag's sentence (kind and label stay - the risk score, the filters and every pick read only those two), the defense game tables (`def`), and two link fields the script never read (`bks[book].u`, `fd.u`; links are built from the ids). Those go to out/builder_more.js, published as /build/data-<hash>.js; the page names it in a one-line script (`window.__BSM`), after the first file's tag.
- **In the page.** At start every flag gets an empty sentence and `D.def = {}`. After the first draw the script adds a script tag for the second file (three tries); the file hands itself to `window.__bsMore`, which checks it is this page's (build stamp and leg count), writes the sentences into the same arrays the flags already are, sets `D.def`, and draws the view and the slip again (every drawn leg carries its flags as a hidden block). If it never comes, flags stay labels.
- **Who else reads the file.** Ask (ask.py, every page) follows /b/ask.json, which now has `more` beside `src`, and merges the two itself. The Game Desk cuts the pointer out of the builder page (desk.py `_shell`) and carries its game's slice whole. The build's "keep what outgoing pages link" rule (reprice.py) finds both names in the page because both are spelled there. Tests read the pair through tests/bsdata.py.
- **Numbers** (slow-phone lab, local build against the published page of the same evening): ready for a tap 7.54 s -> 6.61 s; everything in at 7.94 s; first file 346 KB + second 140 KB compressed (was 527 KB in one). Largest paint unchanged at 1.3 s (the first screen is in the page).
- **Tests.** tests/builder_split.py (24 checks): the two files' contents and pairing; with the second held back three seconds the page is up, a game opens, a leg adds and the FanDuel link is made; when it lands the cards, order, risk tags, slip price and link are unchanged and only sentences appear (also in a game opened before); blocked, the page still works; a Desk page never asks for it.
- **Left for later:** the other books' prices (`bks`, about 85 KB) and the ending chances (`sc`, 35 KB) are still in the first file; the script reads them in about forty places, so moving them is a bigger change.

## 12/2 late: the publish gate runs a short list of suites and reports them (roadmap: "the gate runs the page crawl only")
- tests/gate.py `suites()`: once the crawl says "ok to publish", nine suites run on the site clone, three at a time: builder_first, builder_sides, builder_split, builder_tap on every publish (about 30 s); plus builder_fold, player_hitrate, season_miss, move_chip, slip_parity on a full one (about 100 s). Each needs only the built site (and the sheet mirror for season_miss) - a suite that compares with a session's local build (desk_page, menu_ask with BASE) does not belong on the list.
- **Reported, never held.** The owner's rule is that a publish is not held up, and a browser test can fail for its own reasons. A failure prints `NOTE suite <name> failed, not held`, is written to data/build-status.json (`suites`: n, secs, failed[{n, why}]) and shows on /status/ as an amber line naming the suite. A session should read /status/ (or that file) at its start.
- To add a suite: put its name in `SUITES_FAST` or `SUITES_FULL`; it must exit non-zero on failure, print its failures with the word FAIL, and finish inside 150 s. `GATE_SUITES=0` skips them; `GATE_SUITES=1` runs them outside the clone.

## 12/3 12:28 AM: the best-legs strip follows the market row (owner: "When I press a prop like TD or pass yards or whatever. Can you make it so that the best legs also get filtered?")
- With a market on in "Bet by market", the strip above it shows that market only (build_builder.py, the strip's `mkList`). The week's list (`D.sug`, about 135 legs) holds few TDs and no rushing overs, so in a market the strip builds its own list from every leg in it, by the strip's rules: one card a player, the rung nearest -110 (among -250..+200), the model 50% or better, the model's most likely first, at most 40. TDs: every player's leg in the TD market chosen under the row, most likely scorers first, no 50% floor. When nothing in a market clears 50% (rushing overs on 12/3) the twelve closest show and the heading says "none near -110 clears 50% right now · the closest". Over/Under and positions still apply (the position before the cut); TD + Under says "Touchdown legs have no unders". Matchup pills: the week list's own when the leg is on it, else the leg's own season ranks (`or[0]`, `dr[0]`). The row calls `window.bsBqPaint()` on every change; Clear puts the week's list back.
- tests/builder_mkstrip.py (58 checks; 37 failures on the build before) is on the gate's every-publish list.

## 12/3 1:50 AM: legs on players who played but recorded nothing are left out of every record (found grading slip-log rows 88 and 124)
- The two ungraded slips each died on a receiver who played (Flournoy and Nailor, 71% of snaps in Week 12) and had no catch. The week's stats have no row for a player with no stats, so 'V2 - FanDuel Leg Snapshots' marks those legs "NO STAT ROW" and they never become HIT or MISS. Rows 88 and 124 are now graded LOST (2 of 3 legs each), reason "thin role"; G88 read "#ERROR!" (text starting with "+"), rewritten.
- Across Weeks 6-12, 257 latest-snapshot legs are like that: 39 player-weeks where nflverse snap counts show offensive snaps (several left injured early: Ferguson 5%, Skattebo 8%). All 257 are overs; at a sportsbook a player who takes a snap has action, so every one is a loss. Left out, the season's leg record reads 48.7% hit (5,616 of 11,539); counted, 47.6% (of 11,796) - next to the model's own average of 47.4%. Short-priced floor legs (book 65%+): 65.8% -> 64.7%; receptions and receiving yards at 65%+: 64.6% -> 63.1%.
- (superseded the same night, see below) Not changed at first: the grader is in the sheet (no script in this repo writes "NO STAT ROW"), and the records the site shows (season page, the builder's "+" and tier phrases, calibration fits) read its results. Asked the owner 12/3 whether to count these as losses - in the sheet's grader, or in the site's readers by checking snap counts (a player with offensive snaps and no stat row = 0 in every stat).

## 12/3 2:30 AM: played-no-stats legs are graded at zero in the build (owner 1:44 AM: "Cool do that")
- **zerostat.py**, the first BUILD step in reprice.py ("zero-stat grades", soft): in the build's own copies of in/legsnaps.json and in/results_legs.json (never the sheet or the mirror) a "NO STAT ROW" leg whose player has offensive snaps that week in in/snap_counts_<season>.csv (regular season; name normalised; his team must be among the teams that name played for, or the name played for one team only) gets Actual 0, MISS for an over of any line (HIT for an under), -1 unit (an under: its price), Brier (p - y)^2, and "Has stat row" = "PLAYED, NO STATS". No offensive snaps (inactive or special teams only) = a void at the book: left as it was. No snap counts file: nothing changes. out/zerostat.json lists every row graded this way. It needs the snap counts the desk's "snap trends" step fetches; with --skip-desk it uses whatever file in/ holds.
- **The graders**: slipgrade.py (the slip log, grade_assist.py) and grade_promos.py read a player with offensive snaps and no stat row as a row of zeros (zerostat.played_names); a player who did not play stays PENDING.
- **What moved** (12/3 data): 285 frozen legs on 42 player-weeks (legsnaps) and 59 on 8 (results feed), all MISS. Season page: FanDuel legs 5,616-5,923 (49%) -> 5,616-6,208 (47%); the floor rule's anchors 65% -> 62% hit against the model's 76%; deep floors (line at 70% of the projection or less) 62% -> 59% against 67%. Flags learned from the graded legs: "Losing zone" on 57 more of this week's legs, "Team hitting its prices" off 55, "Proven zone" off 26; risk tags: 23 legs Some -> High, 9 clean -> Some, 6 clean -> High, 1 High -> Some. The model's shown % moved by about 0.05 points on 199 legs. The posted Week 13 Daily Sweep's three legs keep their tags (Emmett Johnson 15+ receiving yards stays clean; his 10+ and 20+ rungs go High).
- **Not done** (asked the owner): the game log (in/gamelog.json, 'AUTO - Player Game Log') has no row for the same games, so every "cleared X of Y" count, the last-five bars, the near-zero games count and the sheet's own season averages skip them. 609 skill-position player-games this season (TE 287, WR 157, FB 106, RB 49, QB 9); 175 of them at 30%+ of snaps; 107 belong to 45 players on the Week 13 board.
- tests/zerostat.py (14 checks: made-up rows plus the build's own in/) is on the gate's full-publish list.

## 12/3 3 AM: how fresh each source is, in one list on /status/ (brief: "data freshness in one place", "stale-data alarms in one place")
- **freshness.py**, called by reprice.py's write_status: data/build-status.json gains `fresh` (one row a source) and `data.gamelog_through`. /status/ shows a "How fresh the data is" section under "Right now", and one line up top: "All 16 data sources are fresh", or "N data sources are behind" (amber) / "are stale" (red) with their names. Names, times and counts only (the record is about 5.9 KB; the status test still holds it to 12 KB and no address, path or key).
- **Graded on the reader's clock** (`g`: [ok, warn] minutes): the sheet's FanDuel tabs (props = 'AUTO - FanDuel Links' "Updated", first TD, unders, DraftKings/Hard Rock) and the trade values: amber at 26 h, red at 50 h (the full pull runs daily at 6 AM Central, FanDuelOdds.gs setupTrigger); game lines amber at 7 h, red at 13 h (every 6 h, FanDuelGameLines.gs). Their time is the newest stamp in the column, read as Central (zoneinfo, so daylight saving is right). Why the reader's clock: when a pull stalls, prices stop moving, the hourly build stops publishing, and nothing else would say so.
- **One pull, four tabs**: a FanDuel tab more than 3 h older than the newest of the four is held at amber at least, with "older than the newest pull (...): that run stopped before this tab". On 12/3 this flags the unders tab (Tue 6:34 AM; the others Wed 6:34 AM) - the 12/2 6:34 AM run stopped before the unders and odds tabs (the reason for the owner's 12/2 script, which writes the odds tab first).
- **The Leg Board against the newest pull**: share of the Leg Board's priced rows with the same price in the links tab (player, market, line). Healthy 12/3: 1,360 of 1,385 (98%). Amber under 85%, red under 50%. This is the check that would have caught 12/2 (the board priced 32 receivers against 93 in the links).
- **Graded at the build** (`l` minutes behind when the build started, `lv`): the availability job (AVAIL_AUTO.json: its outcome cut to fixed words - "nothing to change", "held: too many changes at once, left for a person", "it may not write to the sheet"...; never its error text), the ESPN/forecast mirror (origin/feeds news.json "mirrored"; amber at 1 h, red at 4 h) and the seven sports boards (site/<sport>/board.json "built", else the clone's; amber at 3 h, red at 12 h; the Premier League board is kept up to 100 min by design). "results through <date>" is shown, not graded (an off-season or a break is not a fault).
- **Known limit**: a row graded at the build cannot go stale on the page by itself - if the sports job stops and no build goes out, those rows keep their last grade; the "Site rebuilt" line up top says how old that is. The props rows will turn red once the NFL season ends and the pulls stop; add an out-of-season rule then.
- "How far the data reaches" adds the player game log's newest week (the sheet's 'AUTO - Player Game Log').
- Tests: tests/freshness.py (15 checks on made-up tabs: Central time, the skipped-tab rule, the Leg Board match, the availability words, board lags, no names or paths in the list) and tests/status_page.py (24 checks; 6 new: the list shown whole and summed up top, a pull 30 h old amber on the reader's clock, 60 h red, a skipped tab amber whatever its own stamp, an explanation only when not green). Both are on the gate's full-publish list.

## 12/3: research, nothing adopted - soccer rest across every competition (roadmap #10), and the shown % after the zero-stat grades
- **Rest with cups and European matches** (research/epl_rest.py; FPL-Elo-Insights "By Tournament": Champions League 104 club-matches, Europa 54, Conference 19, EFL Cup 106, Community Shield 2, Super Cup 1; friendlies left out). 242 of 1,520 league matches came after a cup or European match; counted that way, 477 league matches were on 4.5 days' rest or less (272 on league dates alone). Same protocol as epl_upgrades.py (fit on 2025-26, judged on 2026-27): every short-rest multiplier, league-only or all competitions, at 3.5 or 4.5 days, left the 2026-27 scorer log loss the same or worse (0.29589 -> 0.29591..0.29598; Brier within 0.00004; shots MAE within 0.0005) - not adopted. Rotation: a club's regular starters (70%+ of earlier league starts) started 81-85% of matches whatever the rest; after a cup or European match within 4.5 days 81.9% (2025-26) and 83.8% (2026-27), against 83.8% and 81.2% after a week or more. The 12/1 answer stands with the other competitions counted: rest does not move the soccer model.
- **The shown % after the zero-stat grades** (research/audit_shown.py on the build's regraded copy, 11,824 graded frozen legs, Weeks 6-12): shown 49.3% against 47.5% hit (1.8 points high; 0.6 on the sheet's grades before the regrade), still ahead of FanDuel alone on log loss (0.6561 v 0.6621) and Brier (0.2322 v 0.2349), ahead in 6 of 7 weeks. The 70-80% bucket (657 legs, the floor legs) shows 72.3% and hits 64.5% (67.1% before the regrade). By market the gap is receiving yards -3.1 and receptions -3.4 (the same in Weeks 11-12), anytime TD -2.0; rushing, longest reception and passing are within a point.
- **Tested, not adopted**: a per-market recalibration for receiving yards and receptions (research/recal.py's fit, each week held out) brings the shown number to the hit rate but improves log loss in only 4 of 7 weeks (receiving yards) and 5 of 7 (receptions); the 50/50 blend still beats FanDuel alone in Weeks 11 and 12 for both, so calib.py's own trigger (losing to the price two weeks running) is not met. research/blend_weight.py on the same legs: best pooled model weight 0.2 (log loss 0.6573 book only, 0.6570 at 0.3, 0.6593 at the live 0.5); per-market weights stay the owner's decision (see the 10/20 note). research/floor_depth.py reconfirms the live receiving-yards floor cut (better in 7 of 7 weeks, 0.6846 -> 0.6816); the receptions cut is better in 6 of 7 (not adopted unless all), rushing 2 of 7, passing 3 of 7; no deeper squeeze passes.
- What it means for slips today: a floor leg the site shows at 70-80% has hit about 64-65% this season; the -130 to -199 Daily Sweep zone (shown 58-68%) hits about 4 points under what it shows. Re-run all four on Tuesday (audit_shown.py, recal.py, blend_weight.py, floor_depth.py) on the build's in/legsnaps.json (zerostat-regraded).

## 12/3 3:30 AM: the masthead logo no longer loads on phones (Live first paint), and the share image's title gets its space
- Every page made from template.html carries `<img src="/logo.png">` (240x240, 97 KB) in `.mast`. Under 700 px the masthead logo is `display:none`; Chrome fetched it anyway, at the same moment as the page's data. On Live (lab: slow 4G, CPU 4x) it took the line from 254 to 2,642 ms beside the 120 KB data file. build_site.py's inline-image pass now writes it `loading="lazy" decoding="async"`: a hidden lazy image is never fetched (0 requests at 390 px), a shown one (desktop, 42 px) loads once laid out. Live: largest paint 3,184 -> 2,688 ms, 670 -> 576 KB. The share-image renderer copies the logo's src into a new image, which html2canvas fetches when a picture is made (Week 12 receipt picture checked: identical with and without).
- The share image's header read "WEEK 12RECEIPT" (the title's `<small>` and `<b>` joined by textContent); template.html now joins them with a space.
- **Next, after Thursday night's game** (measured, not built): Live's data file is 1,045 KB (123 KB gzipped), 55% of it `extra` - 2,292 legs not tracked on the page, read only to resolve saved slips, imports, the week log and a game's drill-down. Loaded first without `extra`, the largest paint is 2,200 ms (under Google's 2.5 s line). The page reads `legs.concat(D.extra)` in six places, three of them at start (the slip index LEGIDX/KEYG, PLAYERS for imports, the week log): a second file needs those rebuilt and the slips redrawn when it lands, the way the builder's `window.__bsMore` does.

## 12/3 4 AM: opening a game or a player on the builder redraws that game alone (performance: tap latency)
- A tap on a game's header / Player legs, its Game lines or Alt game lines (legsClick) called renderGames(): all 14 cards rebuilt, about 1,700 elements with one game open. A tap on a player's arrow inside a game (cardsClick, `.pcall`) called renderList(): renderGames() and then the list view hidden under it. Now `renderGame(gid)` writes that card with renderGames's own card writer (`gOne`, kept by every full draw) and swaps the one `<section class="gcard">`; it falls back to the full draw when the market row is on, the card is not on the page, or the writer gives back anything but that one card. The list view is drawn when it is opened (setView), as before.
- Lab (CPU 4x, median of 3, published copy -> this build): open a game 272 -> 168 ms; open a player 344 -> 120; shut the player 280 -> 120; shut the game 176 -> 72. Google's line is 200 ms.
- tests/builder_gtap.py (12 checks; 4 failed on the build before): each tap changes the tapped card as before and every other card is the same node with what the reader left on it; the card drawn alone equals the same card in a full draw (market row on, then off); a leg added from the opened card goes into the slip; the market row still draws every card. On the gate's every-publish list. slip_parity failed 3 checks on a local build only because the local Premier League page was hours old (8/8 with the published one beside it).

## 12/3 4:30 AM: player pages - BetSweep's projection on each past game (brief: "projection history against actual")
- build_players.py: `PASTPJ` (player, week, market) -> the model's projection, from in/legsnaps.json's latest frozen copy of each leg (every rung of a market carries the same projection). The "Last 10" charts draw it as a short ink mark on each bar (`.pj`, a grid item sharing the bar's row; `.b` now names its row, `grid-row:2`, or auto-placement would push it down), the bar's title adds "BetSweep projected N", and with two marks or more the caption adds "BetSweep's projection before the game: off by N a game[, N too low/high on average] (N games)". The lean is named only when it is a quarter of the miss or more (and 3 yards / half a catch). Games with no frozen projection (before Week 6, weeks his legs were not frozen) get no mark. Counts (catches, passing TDs) to one decimal, yards whole.
- First build: 2,864 marks on 951 charts, 407 player pages; 587 captions. Example: Ja'Marr Chase receiving yards off by 74 a game, 27 too low (62, 141, 155, 231, 31, 15 against 65-95).
- tests/player_pastpj.py (5 checks: every mark equals the frozen number and its title says so, no mark without one, the caption's "off by" and lean recomputed from the bars, marks on their columns on a phone in both themes); on the full-publish list. tests/new_markets.py had failed since the 12/2 data split (it rewrote every /build/data-*.js as if it held the legs); it now passes the second file through with its leg count raised by the legs it adds (52/52 on the published copy).

## 12/3 4:45 AM: /status/ names FanDuel players the site does not price (brief: "player-mapping checks")
- freshness.py `unpriced(in, out)`: players with yards or catch props in FanDuel's newest pull (links.json rows within a day of its newest stamp; touchdown-only props and defenses left out) that out/builder_data.json prices no leg for, matched with the site's own name rule (plydata.norm: "Travis Etienne Jr." is "Travis Etienne"), with the team from the projection tabs when they have him. reprice.py passes `out_dir=OUT`. /status/ gives it its own amber line up top ("3 FanDuel players are not priced: ...") and a row in the freshness list; it is not counted as a stale source.
- First reading (12/3, the 6:34 AM Wednesday pull): Spencer Rattler (NO; on the QB tab with Team NO but projected 0 - one game - and "CHECK NAME / MARKET" on the Leg Board), Max Klare (LA TE; on no projection tab) and Xavier Smith (LA WR; projected 0 receiving yards from about one target a game, "NO MODEL % - CHECK ROLE" on the Leg Board) - two of them play Thursday night, with Puka Nacua on injured reserve. The projections are the sheet's: flagged to the owner, nothing changed.
- Note: the Leg Board's "CHECK NAME / MARKET" verdict also sits on some rows of Mahomes, Lawrence, Darnold and other starting quarterbacks whose legs the builder prices anyway, so the check reads the builder, not that column.
- tests/freshness.py (17 checks; 2 new) and tests/status_page.py (25; 1 new).

## 12/3 late morning: games a player played with no stats count as zeros everywhere; Live's data in two files
- **Game log** (owner: "Can we look at snap % to determine whether they played or not"): zerostat.py `fill_gamelog` (first build step) adds a zero line to the build's copy of 'AUTO - Player Game Log' for every regular-season game a player had offensive snaps in (nflverse snap counts) and no row - only players already in the log (blocking tight ends and fullbacks who never record a stat stay out), weeks the log has loaded, the team and opponent from the snap counts. Source/Notes: "PLAYED, NO STATS: nflverse snap counts (N offensive snaps, P%)". The sheet itself is not written; its season averages are the sheet's. First build: 463 games (TE 248, WR 142, RB 66, QB 7), 136 of them at 30%+ of the snaps. Any offensive snap counts as played; a minimum share is one line if wanted.
- Effect, measured on two local builds of the same copy: hit rates, "cleared X of Y", near-zero counts and last-5/last-10 bars now count those games (337 leg notes reworded, e.g. Darnell Washington "4 of 11 games with one catch or none", was 3 of 10); the defense-allowed tables gain the weeks a position got nothing against a defense (they had been missing, not zero); 98 of 3,293 shown chances moved, by 0.8 points on average (most 3.5), all on low-usage players.
- **Live** (owner: "As long as the live page still functions the same then go for it"): build_live.py puts the 2,297 untracked legs in a second file (window.__LV2, named by window.__LVM; build_site.py places it). The app is `lvApp()` behind a gate: a visitor with anything saved for the week (bs_slipk_w, bs_slips_w, bs_livestar_w) waits for both files before the first draw, exactly as before; anyone else is drawn at once and `window.__lvMerge` rebuilds LEGIDX/KEYG/PLAYERS and redraws when the second file lands; if it never comes the page starts after 6 s. Lab largest paint 2.7 s -> 2.0 s. Live tests that rebuild the data from disk read both files (tests/lvdata.py). tests/live_split.py (8 checks, every publish): drawn before the second file with nothing saved, merged after; a saved slip with a leg from the second file waits and then reads the same as from one file; imports find second-file legs; a missing second file still starts.

## 12/3 1 PM: a page-weight budget in the publish job (brief: "a budget check in the publish job")
- tests/budget.py (full-publish list): for /, /build/, /live/, /boards/, /best/, /epl/, /nba/ it adds up what a phone fetches before the first draw - the page, stylesheets, scripts without async/defer, images not marked lazy - gzipped, and fails a page over its budget, naming the three largest parts. Bytes, not timings: the same on any runner. 12/3 weights: 160, 604, 238, 667, 90, 256, 125 KB; budgets are those +20% (EPL 420 and NBA 300 KB, since those pages swing with the slate). Raise a budget only with a reason written here.
- What it shows today: the builder's first data file is 404 KB gzipped and the boards' page plus data 444 KB - both draw early anyway (the builder's first screen is in the HTML, the boards draw before their data), so these are the next weight to cut (builder data split phase 2: books and scenarios).

## 12/3 4 PM: player pages - move the line on the Last 10 charts (brief: "adjustable-threshold chart")
- Each Last 10 chart carries `data-top/data-line/data-step/data-fd`, each bar `data-v`, and a − / + pair (and Reset) in its caption. player.js moves the line by the market's step (5 yards; 10 passing yards; 1 catch or passing TD), recolours every bar (green at or over), redraws the ticks and the dashed line's label, and writes "Cleared N+ in H of M · your line"; Reset brings back the chart as drawn (FanDuel's line, or his average when FanDuel has none). The line stops at one step and at the chart's top. No new data: the bars already carried the values.
- tests/player_l10adj.py (full publish): every chart on the page with the most charts - moves, counts against the bars, the floor, Reset restores the drawn caption byte for byte. player_pastpj's patterns now allow the new attributes.

## 12/3 4:30 PM: structured data for search engines (brief: SEO "structured data")
- Home page (build_site.py `_SITE_LD`, only on "/"): WebSite + Organization (logo, the X account). Game previews (build_dossier.py): SportsEvent - both teams by full name (account.TEAMS32, LA = Los Angeles Rams), kickoff in UTC from the builder's `ko`, stadium from the nflverse schedule, its own address - and a BreadcrumbList. Team pages (build_teams.py): SportsTeam (member of the NFL) and a BreadcrumbList. Player pages already had ProfilePage.
- tests/seo_ld.py (full publish): every preview and team page parses and names what it should; moved player pages (redirect stubs) are skipped.
- 12/3 note: slip_parity failed once on the 4 PM publish only because no Premier League leg with a FanDuel link was on the board after Tottenham-Fulham kicked off (the test needs one); it passes again when the weekend's links are posted.

## /scripts/ Game Script Explorer (12/3, brief #10)
build_scripts.py (soft reprice step after usage) reads out/builder_data.json (game `probs` = [away by 10+, close low, shootout, home by 10+] in percent; leg `sc` = the leg's chance in each of those endings, game order, not team order) and out/players/slugs.json, and writes out/scripts.html, placed at /scripts/ by build_site's plain-page loop and listed under Games in the menu. Nothing is computed here: every number is the builder's. Legs kept: priced 4-96%, not First TD / 2+ / 3+ TD, and some ending moves them 3+ points. Client: pick a game (kept in the address hash), pick an ending (likeliest by default), the 12 legs it lifts most and the 12 it sinks most against their overall %, one row per player+market (per market+side for game lines) so ladders do not fill the list. ~50 KB gz. Test: tests/scripts_page.py (in SUITES_FULL).

## 12/4 early: builder data split phase 2 (roadmap, held until after TNF)
- **What moved** (build_builder.py `_page_split`): the other books' prices (`bks`: DraftKings / Hard Rock at our rung, `ba`: their nearest line) go to the second file as two arrays, one slot per leg (`M.bks`, `M.ba`); `__bsMore` puts them on the same leg objects and redraws. Ten leg fields the page's script never reads (`_PAGE_UNUSED`: raw_p, bnd, dv, trl, nzr, p_model, bko, nz, rzs, flat - checked by name against every script on the page, Ask and the slip import) are left out of the page's copy; out/builder_data.json keeps everything for the pages that read it.
- **Warnings** (`w`) are read by the filters, so they stay in the first file but are written as numbers into one table of their "; "-separated parts (`A.wt`); an inline script right after the data turns them back into the same strings before any other script runs. Ask (reading the file as text on other pages) and tests/bsdata.py decode the same way. Desk pages carry their slice whole (strings, books) and the inline script does nothing there.
- **Until the second file lands** a card shows FanDuel's price only and the DraftKings / Hard Rock buttons stay hidden (bookPick finds nothing); the slip price, the FanDuel link, the risk tags and the order of the cards never read the books. The Short link button waits up to three seconds for the file so its record still carries DK / HR ids (shortlinks.py `booksIn`).
- **Numbers** (Dec 2 data, 3,319 legs): first file 329 -> 206 KB compressed, second 128 -> 202 KB. Slow-phone lab (CPU 4x, 1.6 Mbps, gzip, median of 3, same page and data in the old and new format): ready for a tap 6.73 -> 5.60 s; everything in 7.82 -> 7.24 s.
- **Tests**: tests/builder_split.py 31 checks (adds: no books or unused fields in the first file; books in the second, one slot per leg; every warning is numbers into the table and reads back to the Game Desk's own string; before the file the warnings are strings, no book prices, DK / HR buttons hidden; after, the slip's legs carry the books' ids and the buttons show). tests/player_sheet.py reads the pair through bsdata.
- **12/3 Walker 4+ catches on the owner's slip** (asked to check the ids): the data is consistent - market 42.630046077 is Walker's MAIN receptions market (the unders tab lists it at 2.5 at the 6:34 PM pull) and FanDuel's alt ladder (42.630046079) skips the main line's rung, so 3+ is only on the main market. The owner's slip already held 4+ (raised on my own suggestion) and FanDuel keeps one receptions leg per player, so the new link's 3+ was not added. Standing caution: a MAIN-line market's link is not pinned to a line - if FanDuel moves the line, the same ids load the new line (alt-ladder ids are pinned rungs).

## 12/4 morning: the slip's notes in plain words, and the Daily Sweep template (brief #9: "Templates; plainer conflict explanations")
- **Notes** (build_builder.py renderSlip): every note is written twice - the old line stays in `flags` (sweepBlock's verdict and the "cannot win" line read those words), and a plain one goes in `notes` with a kind: **fix** (the slip cannot win or cannot be placed: two first TDs in one game, over and under together, a first TD with the same player's anytime TD, a leg from a started game), **fight** (legs working against each other: a back's catches with his team's moneyline or spread, his rushing with his receiving, legs needing an offense the model sees blown out, a moneyline with its own spread), **risk** (legs that fall together: a player more than once, one passing game, a slip that acts like fewer bets, the history check, high-risk legs) and **info** (how it is priced). Fix / fight / risk show under the legs in #snotes, grouped with plain headings ("Fix before you bet", "Legs working against each other", "Legs that fall together"); info stays under "More numbers" as "Worth knowing". Two fixes have a button: "Remove it / them" (started legs) and "Remove his anytime TD" (`data-ntdrop` = the leg indexes; one click takes exactly those legs out). Names are listed once however many of a player's legs a note covers.
- **Daily Sweep 3** (quick build, first in the "Build a slip for me" row): three player overs priced -130 to -199, the shown edge no worse than -3 points (most low-risk legs in the band sit a few points under the price), low risk by riskScore (< 2), no touchdown markets (passing TDs included), game lines or unders, best edge first, one per player (and one per game on "All games"), each holding up in the game's likeliest ending (its chance there no more than 3 points under its overall chance); picked from every rung the filters keep (not only each player's best-edge rung), likeliest first. Fewer than three -> a toast says how many meet the rules and what they are.
- **Test**: tests/slip_notes.py (15 checks, full-publish list): a clash slip built from the week's board (two first TDs, one's anytime TD, a back's catches + team moneyline + his rushing) shows fix, fight, risk in that order with the plain sentences, "cannot win as built", More numbers keeps only info, the button takes out exactly the anytime TD; a started leg's note and "Remove it"; Daily Sweep 3 legs all in the band, no TD / game line / under, one per player and game, each sweep.risk_score < 2.

## 12/4 morning: automatic storylines on the NFL matchup cards (brief #7 gap: "Automatic storylines")
- storylines.py `lines(S, a, b, qb, flags, wx, fd, slate)`: up to three one-line storylines a card, one per kind, by weight. Kinds: a stand-in quarterback (flags.Engine.backup_qb - the card's Turnover risk flag; both sides -> one line), who is newly out with a real role (the card's "<T> missing pieces" flag), a line that moved 1.5+ points since our number (the "News since our number" flag), weather (wind 15+, rain or snow likely) only when the schedule says outdoors or open - a retractable roof not yet decided (Atlanta, Arizona: roof "") is left out, a rematch inside the season (else "a division game"), streaks from this season's nflverse results (3+ straight wins or losses, 4+ straight covers or misses against the closing spread - nflverse spread_line is the home side's margin, positive = home favored - and 4+ straight overs or unders against the closing total; a push ends a streak), a rest edge of 3+ days (a bye, Thanksgiving), and the week's lowest or highest total or biggest spread (6+) from FanDuel's main lines. Nothing is estimated; build_boards.py puts the block under the kickoff line (`.story` in template.html: the Sweep says label style in ink, the lines as a short list).
- Test: tests/storylines.py (full-publish list): the module on made-up seasons (a tie ends a streak, a 3-point home favorite's cover and push), and on the built page: at most three a card, plain sentences, each agreeing with its own card (Turnover risk names the same two quarterbacks, missing-pieces names the same players, the forecast shows the wind / rain, the O/U is the page's lowest / highest) or, when in/games.csv is beside the tests, with this season's results recomputed.

## 12/4 morning: /watch/ Watchlist (brief #16 gap: "Watchlists")
- build_watch.py (soft reprice step after game scripts; build_site places watch.html at /watch/; menu: Players -> Watchlist; the /player/ list's "Your players" row ends with a Watchlist link). A static page: the browser reads the reader's starred players (bs_favp - the ☆ on player pages, this device only, never in the account sync list) and the Parlay Builder's first data file through /b/ask.json, as Ask does. One card per starred player in starred order: team, opponent and kickoff (or "kicked off"), then per market (pass yds, pass TDs, rush yds, rush + rec, rec yds, catches, anytime TD, longest catch; no unders, no first TD) the rung FanDuel prices nearest -115 with its price, the model's chance (hidden under 520 px) and the edge; + toggles the leg in bs_slipk_w<W> (refused for a started game or a ruled-out player via BSRisk.blockAdd) and fires a storage event so the betslip bar follows; ★ takes the player off. risk.js marks ruled-out players (data-rk) and price moves (data-k) as on every page. noindex.
- Test: tests/watchlist.py (full-publish list): empty state; two starred players with open games and one with no line: three cards in order, every row the builder's rung nearest -115 with its price, model % and edge (JavaScript rounding), "nothing to show" for the third; + puts the key in the week's slip; ★ removes the player from the page and bs_favp; no sideways scroll; no script error.
- Not done (brief #16's other half, "notification choices in one place"): the push choices (live, weekly, promo, news, team) live in the alerts box on My BetSweep and the team box on Today; moving them touches the push sign-up code the owner-deployed alert function reads - left for a session with the owner.
- 12/4 (move_chip suite, failing since 12/3 night): on a phone the tile header's matchup pills ran 2-4 px past the tile when the stat label and both pills did not fit on one line (`.sc .mu` is flex:none). `.pl .pdetail .sc .sch` now wraps (row-gap 3px): the pills drop under the label. 147 tiles measured at 360 / 390 / 430 px, none outside.

## 12/4 midday: error by position on the Season page; how this week's numbers moved (brief #6 and #12 gaps)
- **Season page** ("Where the projections miss", build_season.py): a "By position" column - QB passing and rushing yards, RB rushing / receiving yards and receptions, WR and TE receiving yards and receptions - bias, average miss and player-games, same red rule (two standard errors over 12+). Position from the projection tabs' player lists (in/proj_*.json). Weeks 2-12 on 12/4: every position within two standard errors; RB receiving yards ran 2.3 low (1.9 SE) and QB passing yards 6.6 low.
- **projtrail.py** (brief #12: "Projection-movement timeline"): build_builder.py, after writing builder_data.json, appends one point per player|market (six yardage / catch / pass-TD markets) when the MAIN line (rung nearest -115), its FanDuel price or the projection changed since the last point: data/projtrail-w<W>.json `{"week", "k": {"Player|Market": [[minutes, line, odds, projection], ...]}}`. Read from the published copy (BS_SITE) first, so the trail grows across builds; no points after a game's kickoff; 30 points a key, the first kept. Shown as "since Wed 9 AM: main line 87+ → 91+, projection 113.9 → 117.1" on the market's row of the player page's props (build_players.py, `.mvt`) and under the row on /watch/ (fetched after the board; no file -> no line). The first build of a week has one point, so nothing shows until a second build changes something.
- Tests: tests/projtrail.py (full-publish list): the module on made-up builds (main rung, no-change, started game, 30-point cap, note text) and the published file / player-page rows.

## 12/4 midday: the week's recap image on the Receipt (brief #17 gap: "Weekly recap graphics from graded data")
- build_results.py collects `RECAP` from the tiles it already draws - the Daily Sweep, the slips we posted, the Model's Best tier, clean legs with edge +5, the week's best market (30+ legs, most units), every leg we priced (always shown, so the card cannot show only the good half), best parlays when the calls archive is there - and the scorecard footer gets "Share the week": a canvas image drawn in the browser like the boards' Sweep says cards (navy, chalk lines, red bar, the official wordmark image unchanged, "betsweep.co/receipts · 21+ · gamble responsibly"), feed size 1080 x 1350 or story size 1080 x 1920, shared with the phone's share sheet or downloaded. Labels shrink, then truncate, to fit beside the record; row height fits the room above the footer.
- It appears on a receipt when that receipt is next built: Tuesday's run (step a, build_results.py) - the reprice job does not rebuild receipts. Checked on a local Week 12 build in headless Chrome (both sizes); the fonts there were the fallbacks, the live page draws in Barlow Condensed.

## 12/4 midday: Odds API credits on /status/ (brief #20 gap: "errors and credits")
- freshness.py `credits(clone)`: reads usage.json on the sport-prices branch (the soccer price job saves the account's remaining count from every answer's x-requests-remaining header, and its own spend by month). A row in "How fresh the data is": "17,839 left on the account · the NFL pulls need about 16,800 for the 28 days to the month's end · soccer has used 331 of its 1,200" - ok when what is left covers about 600 a day to the month's end (FanDuelOdds.gs CORE_PER_DAY x 1.15), amber under that, red under 60% of it. It is not a data source: it is left out of the "All N data sources are fresh" count, and when amber or red it gets a line of its own at the top ("Odds API credits are running low"). The count is as fresh as the soccer job's last run (it runs through the day); nothing here spends a credit. Raising the soccer cap stays the owner's call.

## 12/4 9:15 AM: the game-card best parlay skips what the page calls a losing zone (owner, with a picture of TEN-WAS)
- The owner's picture: Jayden Daniels passing yards 175+ (-158) on the TEN-WAS best parlay under risk.js's amber "this kind of leg sits in a losing zone - consider a swap". Owner: "How about instead of saying this we just find a better leg".
- Cause: two chances. risk.js reads data/zones.json, written by build_builder.py from ITS chance, and for Passing / Rushing Yards the builder replaces the model's % with the graded-ratio chance (11/4 audit, "per-market recalibration from the graded legs"; Daniels 175 vs a 197.65 projection: about 70%, 5+ points over FanDuel's 61% -> zoned, band -199..-120 = -16% -> losing). build_boards.py checked the edge map with the Leg Board's raw % (60.8%: no edge, so no zone) and kept him.
- Fix: ratiocal.py holds the builder's ratio arithmetic as a module (same rows, same 150-ratio floor, same rounding); best_parlay() checks `_EMB.zone(market, odds, ratiocal.p(market, line, proj))` for those two markets after its own check and passes the leg over (BP_ZONE_OUT, printed at the end of the build: 7 legs on 12/4, all passing yards but one). The builder itself is unchanged. The amber note stays in risk.js as the safety net.
- 12/4 local build: TEN-WAS went from Daniels 175+ / Diggs 40+ to Cam Ward 150+ / Diggs 40+; all 14 cards still have a best parlay.
- Test: tests/bp_zones.py (in SUITES_FULL): no .bestslip leg key is "r" in data/zones.json (the live page before the fix failed on exactly 'Jayden Daniels|Passing Yards|175'); ratiocal equals the builder's raw_p on every passing / rushing leg the questionable translator left alone (285 on 12/4); the module on made-up ratios.

## 12/4 9:27 AM: iPhone text autosizing off on every page (owner, picture of GB-NO)
- Owner: "These best parlay legs are a lot bigger than all the other games" - the GB-NO Best Parlay header and leg names came out about 1.4x the other cards on his iPhone (the odds / % / edge columns were not). Same markup as every other card: WebKit's text autosizing inflating one block (the game-confidence block got the same fix on 10/31: `.conf{-webkit-text-size-adjust:100%}` + the max-height trick).
- Now `html{-webkit-text-size-adjust:100%;text-size-adjust:100%}` leads the shared stylesheet (build_site.py site_css) and the board template (template.html), so a CSS size is the phone's size everywhere. Headless Chrome never autosizes: this is checked by the rule being there (tests/bp_zones.py: boards, home, builder, game scripts), not by a picture.

## 12/4 9:20 AM: sweeper101 posts its own card (owner: "How come our AI bot hasn't posted anything?")
- Why it never posted: it only sent what a session wrote into bot/queue.json. One queue was written (MNF 11/30: six slips + a Lounge line); GitHub ran the half-hourly bot-post job about once a day (8 runs 11/30-12/4), so the posts missed kickoff and were skipped ("skipped: kicked off" in public.bot_queue, sent 12/2 11:20Z once the owner's sql/bot_queue_v1.sql was in). Nothing was queued after that. Account: feed_profiles sweeper101, is_bot true, 0 posts (12/4).
- Now: bot_make.py (reprice step "sweeper101 picks", soft, after the builder) writes out/data/bot-picks.json -> /data/bot-picks.json: for every game day still ahead this week, ranked candidates per slot - 🪜 <Day> Ladder (a post a rung: the base -125..-220 with model 56%+ and the projection 8%+ over it, the longest rung at +100 or more, one between), 🌙 <Day> Moonshot (anytime TD +170..+600, 12%+ red-zone share, a QB 20%+, model within 1.5 pts of FanDuel or over), 🐾 <Day> Upset Special (moneyline +120 or longer, model 2+ pts over), and the 🎲 <Day> Long Shot pool (low-risk legs -160..+160 at or over FanDuel). Every player leg: over, sweep.risk_score < 2, not a losing zone, no "(hurts)" matchup flag, not Q/D/out, no passing/receiving leg behind a stand-in QB (Turnover risk) or in a game in/weather.json rates HIGH/MODERATE under an open sky, a FanDuel id. Upper ladder rungs ignore only the "N/M this season" count flags. Takes say "AI pick, not a lock".
- bot_post.auto_queue(): reads /data/bot-picks.json (raw.githubusercontent.com first, then betsweep.co) and public.risk_feed (injury / note rows at block or warn = out; weather rows = no passing/receiving leg), takes per slot the best candidate with no such player and no player used earlier that day, builds the long shot (one leg a game, 3-5 legs, +500 or longer) and hands it all to rpc/bot_queue_add. Posts go up at 10 AM Central on the game day, or 2 h before the slip's first kickoff if earlier, at once if that time has passed; the day's Lounge line 3 minutes after the first post. Days whose posting time is more than 30 h away wait.
- Who runs it: the bot-post job (as before, plus the card) and social_grade.py after its grading when run with --write - the social-grade job is started every morning at 9:40 AM Central by the database's scheduler (betsweep-gh-social-grade), so each game day's card is queued (or refreshed) 20 minutes before it goes up. Titles name the slot, not the player: bot_queue_add updates an unsent row with the same kind + time + title, and feed_bot_post never posts a title twice in a week - a fresher pick replaces the queued one, nothing posts twice.
- 12/4 local run: Sunday = St. Brown receiving yards ladder 70+/76+/80+ (-152/-114/+102) and a 3-leg long shot (Cook, Goff, Olave ~+850); Monday nothing passes. 7 of 13 Sunday games have HIGH/MODERATE weather; most legs fail the low-risk bar. An empty slot is left empty.
- Turn it off: Actions > bot-post > Disable workflow stops that job's half; the grading job's half needs the `--write` hook in social_grade.py removed (or the database job unscheduled).
- Test: tests/bot_card.py (in SUITES_FULL).

## 12/4: /playoffs/ fantasy playoff schedule (brief #11 gap "playoff schedule")
- build_playoffs.py (reprice step "playoff schedule", soft, after game scripts) -> out/playoffs.html, placed by build_site's plain-page loop; Fantasy menu "Playoff schedule" (between Trade desk and DFS); WHERE links to My team, Trade desk, Trade calculator.
- Each cell: the opponent and how much that defense gives up to the position against an average one, from the strength-of-schedule step's opponent-adjusted factors (out/sos_debug.json "factors", b[defense]; 1.00 = average): QB pass yds; RB 60% rush yds + 40% rec yds; WR rec yds; TE rec yds; (mix - 1) x 100. Window switch Weeks 14-16 / 15-17 (default) / 16-18, position switch QB/RB/WR/TE (default RB), both kept in the address (#WR-16-17-18). Teams ranked by the window's average, a bye counted as zero; green 5%+ softer, red 5%+ tougher (by the rounded number shown). Under each team its top two at the position by this week's projection (above zero), linked to their pages. Display only - no projection moves.
- 12/4 (factors through Week 12): RB 15-17 softest TEN +10%, JAX +8%, ARI +7%; WR 15-17 PIT +12%.
- Test: tests/playoffs_page.py (in SUITES_FULL): schedule vs in/games.csv, numbers vs sos_debug factors, ranking, switches, address, fits 390 px, no errors.
- 12/4 later: the card's risk tag now agrees with the builder's on the two side-of-the-ending flags. The builder flags a yardage over on the team the likeliest ending (scripts row s[9]) has losing by 10+ ("Losing side") and a running back's catches / receiving yards when it has his own team winning by 10+ ("Blowout script"); both are in sweep.HARD_RISK, so at least "Some risk" there - but they are not among the board's own flags, so GB-NO showed Chris Olave 50+ clean while the builder tagged him. best_parlay() applies the same two rules to `_rsk` (max 2): under option C the leg may still ride, now shown with its Some risk tag and the 0.95 ranking cost (BP_SIDE_TAG, printed: 27 legs on 12/4). tests/bp_zones.py checks every such best-parlay leg carries the tag (the live page failed on Olave 50+ and James Cook receiving yards 5+ before).

## 12/4: user-posted content review (brief #21 "review of user-posted content")
- Anyone signed in can write their own Social row with their own client (RLS checks who, not what): title, take and every field of every leg (player, market, line, price, game, teams, FanDuel ids, the share code) are theirs; the database checks only the handle's shape, lengths, legs 1-15 (25 once the owner runs sql/social_legs25.sql), fd_odds range.
- tests/social_xss.py (in SUITES_FULL) feeds /social/, /b/?p= and the home page's Social strip a post whose every text field carries an <img onerror>, an attribute break-out ('" onmouseover=... data-x="'), a <script> and a javascript: address, hovers everything, and checks nothing ran, no element took an on* handler or attribute, no javascript: link, the markup shows as text, no page errors.
- Found: the profile colour went into the avatar's class name as stored (social.py hcol() and the home strip; messages.py hcol(); account.py hcol()). feed_profiles.color is smallint, so the database refuses a string there today - not exploitable - but each now takes ((+c|0)%8+8)%8. Every other field was already escaped. The /b/ page's own Supabase client is faked in the test (window.supabase with a signed-out auth).

## 12/4: kickoff forecasts are kept (for a future weather study)
- A weather study (passing / receiving legs vs projection by wind and rain) had nothing to measure: the feeds branch keeps one commit, the sheet's 'AUTO - Game Weather' is overwritten weekly, the graded legs carry no weather, and nflverse's games.csv has wind/temp for only 45 of 180 games (and is not a source to wire in). build_boards.py now stores the board's kickoff forecast with each game's last read before kickoff (SC_FROZEN[gid]["wx"]: roof, temp, wind, gust, ptype, pch, risk, updated -> data/scripts-w<W>.json; past games keep the entry on file). After about four weeks (Weeks 13-16) compare actual / projection for passing and receiving yards in HIGH / MODERATE open-air games against the rest; until a test shows a gain, the model takes no weather input (brief rule: an input is added only when history shows it helps).

## 12/4: My team scored quarterbacks from the wrong base (brief #11 "check scoring formats")
- The sheet's QB 'Proj Fantasy Pts' is in the sheet's own scoring ('AUTO - Settings': Pass Yds / FP 25, Pass TD FP 6, INT FP -2; research/model_port/port.py fp_qb matches all 74 rows). build_team.py scorePlayer() re-scored it as if it were 4-point TDs with no INTs: `(pass_td - 4) * ptd + pass_int * int`. In a Sleeper-default league (4 / -1) every QB came out 2 x TDs - 2 x INTs high (Aaron Rodgers 17.0 instead of 15.1; Anthony Richardson 14.4 instead of 15.2 - so QB-vs-QB calls moved too, and superflex QB-vs-RB/WR calls tilted to QBs); a 6-point league counted 8 a TD.
- Fix: build_team.py reads the base from in/settings.json into DATA.qb0 ({py, ptd, int}); scorePlayer() re-scores `(league - base)` for pass yards, TDs and INTs. RB/WR/TE were right (full-PPR base). The start/sit page (/team/compare/) shows the model's own scoring (it has no league import) and DFS scores from the stat lines - both unchanged.
- Test: tests/team_scoring.py (in SUITES_FULL) runs the page's own scorePlayer() for 85 players under seven league settings against points worked out from the stat line (QBs) or the full-PPR total (others); the page before the fix failed all seven.

## 12/4 10:09 AM: HIGH-weather games use different legs (owner: "Yes use different legs")
- Asked whether games whose kickoff forecast is HIGH (TEN-WAS: rain, gusts to 42) should swap their Best Parlay's passing / receiving legs the way losing zones now are. build_boards.py best_parlay(): under an open sky (roof not dome / closed / retractable) with WX risk HIGH, no over in Passing Yards, Passing TDs, Receiving Yards, Receptions or Longest Reception rides the card, and - because the cards then fell back to game lines and picked the Over (TEN-WAS, CHI-JAX, CIN-CLE, DEN-MIA) - no game-total Over either (gl side "OVER", upper case). MODERATE, roofed and dome games are unchanged. BP_WX_OUT printed: 276 legs in 5 games on 12/4.
- When nothing else clean agrees with Sweep says, the card says why: "none this run: the kickoff forecast is HIGH (wind 25 mph, gusts 48, 98% rain), so passing and receiving legs and the Over sit out, and nothing else clean agrees with Sweep says" (12/4: CHI-JAX, CIN-CLE, DEN-MIA - each Sweep says calls the favorite by 10+, the Under fades that ending, and the favorite's ML and spread do not pair). TEN-WAS became TEN +3.5 / Under 42.5; HOU-PIT kept Texans ML / Under 37.5.
- Test: tests/bp_zones.py reads the forecast the card used from data/scripts-w<W>.json (SC_FROZEN wx) and checks those cards.
- Not done (owner's call): Sweep says itself does not read the weather - it can still call a blowout or a total the forecast argues against.

## 12/4 10:22 AM: Sweep says reads the weather (owner: "Yes make sweep says better")
- Week 13 lines rewritten (voice/voice-w13.json, built 12/4 16:29Z - newest, so ensure_voice() takes it over the published 12/1 copy): current spreads and totals, the right venues (the 12/1 line had JAX @ CHI as "Bears on the road ... Jacksonville forecast"), this week's QB changes (Shedeur Sanders for CLE, from the builder's Turnover-risk flags), and the kickoff forecast in each open-air HIGH game. No leans and no picks this time: an under lean on CIN-CLE / TEN-WAS left both cards with no agreeing slip (the lean's fade rule drops TEN +3.5), so those lines describe the weather instead of calling the total; KC-LA's pick (played) dropped.
- build_boards.py voice_line(): when a game's kickoff forecast is HIGH under an open sky (wx_high(): the boards' WX, roof not dome / closed / retractable) and its line has no weather word, the card's line gets " Kickoff forecast: wind 25 mph, gusts 48, 98% rain." (feed facts only) - lines are written early in the week and the forecast moves after. sweep_lean(): an Over lean is set aside for such a game (the card already drops the Over). The shown line goes to out/sweepcards.json "lines", and build_today.py uses it, so Today and the card read the same. Printed: "sweep says weather: forecast added to N line(s) ...; over lean set aside in M".
- Test: tests/bp_zones.py - every Sweep says line in an open-air HIGH game talks about the weather.

## 12/4 4:30 PM: the rebuild's pulse on /status/ (roadmap #20, "a pulse for rebuilds that ran and left the site alone")
- A scheduled rebuild (reprice.py, --publish changed) publishes only when 3+ props or main lines moved; on a quiet afternoon /status/ showed "Site rebuilt 3 hours ago" and nothing said the hourly run had happened (the "0 prices moved" commits only carried the NBA pages).
- reprice.write_pulse(): every run the job will publish (exit 0, publish not none) leaves data/pulse.json in the clone - {at, started, publish, week, result, moved (props or main lines), bar, copied, previews, gen}. The workflow commits it even when nothing else changed ("Week N reprice ... (0 prices moved)"). Skips (exit 2 mirror too old, 3 week rolled) and failures publish nothing, so no pulse - the age of the last one shows them.
- The crawl and the gate step aside when data/pulse.json is the clone's only change (only_pulse() in tests/site_crawl.py and tests/gate.py: `git status --porcelain --untracked-files=all` in the clone) - a pulse-only run costs a commit, not a browser check. Any other change runs both as before.
- /status/ "Right now": "Rebuild checked 12 min ago: nothing to publish" / "refreshed /nba/ only" / "published a new build", with "N props or main lines had moved (3 needed to publish)"; green to 4 hours, amber to 12, red after (the overnight gap is about 3).
- Test: tests/status_pulse.py (in SUITES_FULL).

## 12/4 5 PM: silent cutoffs - Leg Board QB lookups, the sheet copy's ranges (owner OK'd both)
- V2 - Leg Board looked QBs up in 'AUTO - QB Projections'!$A$2:$A$60 (and $B/$C/$M/$O/$P to row 60). The QB tab runs to row 75, so every QB alphabetically after Michael Penix Jr. was NOT FOUND: Trevor Lawrence, Sam Darnold, Tommy DeVito, Shedeur Sanders, Spencer Rattler had no passing or rushing yards on the site (Lawrence out of the leg snapshots since about Week 10). Widened to row 300 by find/replace in columns E, F, H, P of the Leg Board (1,601 rows), the Alt Line Checker (E, F, H, the code column) and the Slip Builder (B12's QB test). Formula logic unchanged. The batch of six replacements over the whole Leg Board timed out ("service unavailable", nothing applied); one replacement per call, 400 rows at a time, went through.
- The sheet mirror (.github/sheets_pull.py, on main) pulled each tab through a fixed range. 'AUTO - Game Day Status' had reached row 268 against A1:F200, so Week 12's afternoon and night inactives (Drake Maye, Brock Purdy, Carson Beck) never reached the site and no Week 13 row would have; 'AUTO - Book Odds' had 15,252 rows against A1:L15000. 28 growing tabs are now open-ended (A1:F etc.); the fixed-size tables (projections, Leg Board, boards, ranks, scripts, multipliers, correlations, kicker/DST, team points) keep their ranges.
- /status/ has two new lines (freshness.py): lookup_misses() - Leg Board rows NOT FOUND for a player a projection tab has (a sheet formula that misses him; defenses and either-or pairs left out); cut_off() - a copy that fills a fixed range of 150+ rows with data in its last row (ranges parsed from the clone's sheets_pull.py, counts from MIRROR.json since weekgate trims ./in). The unpriced line now checks Passing/Rushing/Receiving Yards and Receptions one by one: "Trevor Lawrence (JAX: Passing Yards, Rushing Yards)".
- projtrail.load(built=True): player pages read this build's trail (out/data) - they showed the published copy one point behind ("28.8 -> 28.3" under "proj 29.1").
- Tests: tests/freshness.py (20), tests/projtrail.py (5 + site checks).

## 12/4 6 PM: caching and race conditions (brief #3 "caching, race conditions"; roadmap #11)
Caching - what the site does: GitHub Pages serves every file with a 10-minute browser cache (the shell cannot reach betsweep.co to read the headers; this is Pages' documented behavior). The service worker (sw.js, written by build_site.py, version bumped every publish) is network-first for pages and /data/, cache-first for everything else, and drops its whole cache when a new version activates. Shared CSS/JS under /s/ and the per-page data-<hash>.js files carry content hashes in their names (replace_folder keeps one generation back for cached pages).
- Found: (1) build JSON outside /data/ - /b/slip.json and /b/slipbk.json (the betslip's prices and book links, fetched by 16 pages), /nba/board.json, /player/<x>/sheet.json, /b/books.json - went cache-first through the worker. A phone kept the first copy until the worker was replaced, and the page that found the new worker still drew from the old copy: a fresh page beside old prices. A page asking to revalidate ({cache: 'no-cache'}, e.g. /b/books.json) was served from the cache anyway. (2) six shared files had no hash in their names - /account.js and /risk.js (every page; 712 pages with no version, 15 with a hand-written ?v=1106 from November), /player/player.css and player.js, /teams/teams.js, /import.js - so after a publish that changed one, a phone could run the old script under the new page (10 minutes from the browser cache, longer through the worker). account.py already inlined one script on My BetSweep to dodge this.
- Fixed: sw.js sends every same-origin .json and every no-cache request to the network first (cache as the offline fallback). assetver.py stamps every reference to the six files with the file's content hash (src="/account.js?v=201d6d506a"): reprice.copy_into_clone runs it over the whole clone (older receipts too; posts/ and promo-slips/ left alone), copy_only over the folders it copies. Unchanged files leave pages byte-for-byte alone; the first run touched all 727 pages once.
Races - what was checked:
- Workflows writing main (reprice, price-moves, risk-notes): each commits only its own files (price-moves: data/price-moves.json, closing-w*.json, news-edge, offmarket; risk-notes: data/risk-notes.json; reprice: the build) and pushes with `pull --rebase` + three tries; no file is written by two of them, so a rebase cannot conflict. feeds / feeds-sports / sheet-mirror force-push their own single-commit branches. Nothing to change.
- The mirror reading a tab while the Apps Script rewrites it: reprice.board_shrank() holds a publish whose board for games still to be played falls under 60% of the live one, so a half-written odds tab cannot go out. Nothing to change.
- Database: the check-then-write functions (username taken, reaction toggle, DM room, follow) all sit on unique keys (feed_profiles lower(handle), msg_reactions, feed_reactions, feed_follows, msg_rooms.dm_key, msg_members, push_subs, bot_queue.uk - read-only check 12/4), so a double tap or two people at once get an error, not a duplicate. The Social post and message send buttons are disabled while their request is out.
- Found and fixed in the browser: BSLive (live.py, the score feed behind /live/, the boards and the builder) had no limit on requests in flight - a slow ESPN answer (up to the 12 s cut-off, or the second host after the first failed) could land after a newer one, put old scores back and, when the newer scores came again, fire the touchdown celebration a second time. Now one request at a time and an older answer is dropped. The messages page (inbox and room loads: timer, live channel and every send) and the live page's sweat room number their answers the same way.
- Test: tests/cache_race.py (in SUITES_FULL) - the worker's routes run in Node with fake caches, assetver on made-up pages, every stamped reference on the built site, BSLive in Chromium with a fake fetch and clock (the old code showed ['14-10', '7-10']), the guards in messages and the sweat room.

## 12/4 7 PM: Data sources section (licensing review; the owner chose only "Add a Data sources section")
- /how/#data (how_body.html) names every outside source the site uses, what it supplies, and the license where one applies: nflverse (CC BY 4.0),
  FTN Data via nflverse (the required line "Charting: FTN Data via nflverse (CC BY-SA 4.0)"), ESPN, the news desk's wires (RotoWire, ESPN, CBS Sports,
  Yahoo Sports, ProFootballTalk, NFL.com), Sleeper, The Odds API, FantasyCalc, Mike Clay's WR-vs-CB chart (the pages already credit it), Open-Meteo
  ("Weather data by Open-Meteo.com", CC BY 4.0), the National Weather Service, SportsDataverse, Fantasy Premier League and FPL-Elo-Insights (its README
  asks for a link back). CollegeFootballData is listed in sports/cfb/data.py but nothing calls it, so it is not credited; add it the day a job uses it.
- Links: every wrap() page's footer and the legal pages' footer ("Data sources"), the home footer (landing_merge.FOOT), and the menu line for /how/
  ("Method, record, data sources"). Results already has six lines, the menu cap, so there is no seventh line for it.
- A new outside source means a new line here (and a row in the licensing review doc). Do not add an affiliation or permission claim for any source.
- Still the owner's decisions (declined for now on 12/4): quoting RotoWire and the other wires' text, publishing the ESPN/Sleeper projection tables,
  moving the feeds branches to the private repo, deleting stale public branches.

## 12/4 8 PM: the alternate overs above the projection, and extreme games (brief section 5, "distribution check on alternate lines")
- research/ladder_tail.py <legsnaps.json> - the other half of research/floor_depth.py: rungs at or above the projection, by line / projection, per
  market, Weeks 6-12 (11,539 graded legs). Re-run it on Tuesdays next to floor_depth.py.
- What it found: the SHOWN % holds up there (receiving yards 1.15-1.80x: shown 45/43/41 vs hit 42/38/41; receptions within 2-4 points; rushing
  noisy both ways) and beats FanDuel's price on log loss in every receiving-yards and receptions band and 3 of 5 rushing bands (passing: none
  of 4, on 52 legs or fewer above 1.15x). The sheet's RAW ladder ('AUTO - OU Calibration' looked up at
  z = (line - 0.5 - proj) / sqrt(proj)) runs 5-15 points LOW on every market's upper rungs (receiving yards 1.80x+: raw 21% vs hit 35%) - its
  tails are too thin, and the blend with FanDuel's price is what corrects it. faceoff.py already prices its ceilings with its own curve for
  the same reason. Anything new that shows a raw upper-rung % must go through calib.shown.
- A tail cut on the shown % (half the off-week bias per band, leave-one-week-out) was better in only 2-3 of 7 held-out weeks: NOT adopted.
- Extreme games (one row per player-week): receiving yards reached 1.5x the projection in 26% of games and 2x in 15%; rushing 23% / 13%;
  receptions 22% / 9%; passing 11% / 1%. Duds (0.25x or less): receiving 19%, rushing 20%, receptions 13%, passing 2%.
- WATCH (Tuesday): plus-money legs with the shown % 5+ over FanDuel (the Model's Best pool, 90 legs, +10.7% a leg but -36% and -42% in Weeks
  11-12): right at the projection (1.00-1.15x) they hit 32% vs a 34% price (37 legs); further out 43% vs 28% (21 legs) - samples too small to
  act on. Quarterbacks we project lowest cleared rungs 15-50% over our number 72% of the time (39 legs) against ~50% shown and FanDuel: a
  projection question, not the curve (passing yards' model weight is 0.1).

## 12/4 8:30 PM: Who should I start? - one QB scoring (brief #11 "check scoring formats")
- /team/compare/ showed three QB scorings at once: the projection in the sheet's base (6-pt pass TD, -2 INT; build_team.QB0), the FanDuel swap
  in 4-pt TDs on top of it, and the last-four games / season average / floor-ceiling band at 4 / -2. A 1.6-TD QB's projection sat ~3 points over
  his own recent games, and a QB against a flex player (superflex) ran ~2.5 points high in a Sleeper-default league.
- Now one base, build_startsit.QBS = 4-pt pass TD, -1 INT (Sleeper's default and My team's manual default): data.json carries qb0 (the sheet's)
  and qbs (the page's); the page re-scores fp in the browser (qbAdj); the game log is scored with QBS in Python. The page's note says so.
  My team keeps the league's exact rules (tests/team_scoring.py part 1-2). Brock Purdy's 25.7 reads 21.6; Joe Burrow's 24.0 reads 20.4.
- Test: tests/team_scoring.py part 3 - the page's own pts() in Chromium at full / half / no PPR against the stat line, and every QB's recent
  games re-scored from in/gamelog.json.
- Not done (would need UI): a 4 / 6-pt pass TD and TE-premium switch on the compare page. TE premium still only on My team and the trade page.

## 12/4 11 PM CT: Week 13 WR-CB chart loaded from screenshots; IR returns lifted by the hourly job
- **Loaded** (owner upload 10:50 PM: three screenshots of ESPN Fantasy's "Wide Receiver Matchup Cheatsheet", served from g.espncdn.com):
  'AUTO - WR CB Matchups' rows 599-682, 84 receivers, 28 offenses (BLT, IND, LV, NYJ on bye), 1 shadow (Denzel Boston by D.J. Turner).
  Transcribed by hand into the PDF's own line format (/tmp/wrcb13/page1.txt, page2.txt; every matchup delta checked on both halves of the
  page); `wrcb_load.py` now takes `<page1.txt>,<page2.txt>` in place of a PDF (column F says SCREENSHOTS, --name sets G's file name).
  `--check` on the refreshed mirror: 84 rows, 0 mismatched cells. Sheet flags: 16 FAVORABLE, 14 DIFFICULT, 54 NEUTRAL.
- Clay coverage edges: DJ Moore, CeeDee Lamb, Nico Collins, Josh Cameron, Malik Nabers, DeVonta Smith, Jaxon Smith-Njigba, Mike Evans.
  Tough coverage: Jerry Jeudy, CJ Daniels, Tutu Atwell, Tai Felton, Darnell Mooney, Rashid Shaheed. (voice-w13.json "legs" still holds
  notes for CJ Daniels and Tutu Atwell; no page prints the "legs" notes - build_today loads them and uses nothing.)
- Source, for the licensing review: the owner's chart is ESPN's own page (g.espncdn.com), so it sits under ESPN's terms like the rest.
- avail_auto.py (main fdd8dc19e, owner OK'd): an OUT row written for a reserve stint by a session / model run / news desk is lifted once
  ESPN's own status is off reserve (activated); OWNER rows and non-reserve OUT rows never. On 12/4 RJ Harvey, Romeo Doubs, Jalen McMillan
  and Dyami Brown (questionable for Sunday) were still tagged Injured Reserve by ESPN, so nothing lifted yet - it happens on activation.

## 12/5 12:15 AM CT: Joe Milton III is the Eagles' starter (owner)
- Owner 12/4 11:59 PM: "Joe Milton looked good and will be the starter rest of season." The house rule on stand-in quarterbacks (flags.py
  backup_qb: Backup QB on the passing game's overs, Turnover risk on TD legs) had him as a stand-in for Hurts (3 starts, PHI #28 in points).
  flags.OWNER_STARTERS now holds the owner's word per team (quarterback, first week): that quarterback is the starter, anyone else who starts
  for the team is still judged by the rule. tests/backup_qb.py covers both. Add a line there when the owner names another starter.
- Sweep says for ARI-PHI (voice-w13.json) no longer calls Milton a backup.

## 12/5 12:45 AM CT: NBA board no longer waits on the history release (owner: "Work on the other sports")
- /status/ said "NBA board: results through Dec 1" on 12/5: SportsDataverse's player box score release had not moved since Dec 1, so every
  NBA projection (minutes, rates, last five games) was three days stale. The feeds-sports job already kept ESPN's final box scores for a
  day or two (nba/box-<id>.json). sports/nba/publish.recent_store() now rolls them forward three weeks in nba/recent_box.json on the job's
  branch (prev/ -> out/), and sports/nba/data.add_recent() adds the final games the history file does not hold yet - same source (ESPN),
  same columns, only final games with both teams known. The board says how many came from the feed ("recent_games"); the job log prints
  "data through <day> (N game(s) from the feed's box scores)". When the release catches up, its rows win (a game it holds is never added).
- Dec 1-2's box scores had already rolled off the feed, so those games stay missing until the release catches up. Tested on the branch's
  five box files: history through Nov 30 -> Dec 4, 127 rows. tests/nba_recent.py (in SUITES_FULL).
- 12/5 1 AM: the board also counts the played games neither the history release nor the feed holds ("missing_games": schedule games
  since Oct 1 before the board's day). The page's stamp says "(N earlier games not in the data yet)"; 14 on 12/5 (Dec 2-3).

## 12/5 1:30 AM CT: /cfb/ finals keep the line they kicked off with (owner: "Work on the other sports")
- Championship weekend showed two faults on /cfb/: Friday's five finals read "Final - no line yet" on the Slate, and each final's card
  said "no line posted yet" with our rating as the score. ESPN takes a game's line off its scoreboard once it is over, and the board
  refits our rating with every final in it, so the board's own numbers for a finished game already include that game's score.
- build_cfb.apply_locks(): a game that has kicked off (in play or final) is drawn with the numbers sports/cfb/grade.py locked at
  kickoff (cfb/locks/<UTC kickoff day>.json on the feeds-sports branch): the posted line, what it implied, our pre-game rating and the
  gap. The card says "as of kickoff"; the Slate shows each final's score ("Final 27-30"). A game with no lock keeps the board's numbers;
  a final with no line on record says "no line on record", never "no line yet". The board copy shipped at /cfb/board.json carries the
  locked numbers too, so the page test redraws what the page shows.
- build_cfb.order(): the 12/5 slate order (still to play first, finals newest first) is one function the page and its test share. The
  reorder had broken tests/cfb_board.py (6 fails, it compared cards in feed order) without anyone seeing it: cfb_board and nba_board were
  not in the publish gate. Both are in SUITES_FULL now (8 s and 19 s). Local work: build_cfb.py --board FILE --record FILE --locks a,b.
- The CFB Game previews page (build_sport_pages.c_previews) showed a bare dash for every final: it looked the score up by team code, the
  board keys it "home"/"away". Fixed; it reads out/cfb_board.json, so it also gets the kickoff numbers, and a game under way or over now
  reads them in the past tense ("At kickoff the book had LIB by 11.5 ... BetSweep's rating said LIB 28-16"). tests/cfb_board.py checks
  the built previews page for both.

## 12/5 2 AM CT: the NBA store fills its own gaps (owner: "Work on the other sports")
- The board said "14 earlier games not in the data yet": Dec 2-3's finals were in neither the history release (stuck at Dec 1) nor the
  feed's box scores (kept 36 hours, gone before the store existed on 12/5). sports/nba/publish.backfill() now reads each such game from
  ESPN's summary for that game - the same source as the feed's box scores, read the same way (box_from_summary mirrors the feed job's
  nba_box) - 12 a run, newest first, into nba/recent_box.json. Only games tipped 4+ hours ago, regular season, within the store's
  21 days. A summary that is not a final is asked again after 6 hours ("tried" in the store file); two unanswered summaries in a row end
  the run's backfill. It runs only in the job (not with --no-grade) and can never cost the board. Job log: "nba backfill: N played
  game(s) in neither ...; read R from ESPN's summaries, added A". .github/feeds_sports.py is unchanged (owner's file).
- tests/nba_recent.py: 17 checks (summary reading, newest first, budget, retry, ESPN silent).

## 12/5 2:30 AM CT: the EPL pages say what the FanDuel grade shows
- The Premier League's player legs have been graded against FanDuel's saved prices since 12/2 (sports/epl/fd_grade.py; 10 matches,
  1,409 legs on 12/5). The model rated 80 legs above the price; 9 hit, -46.7 units at a unit each. The goal legs it liked were 28
  defenders and holding midfielders at long prices, and none scored. Yet Model's Best still said "nothing here has been graded against
  FanDuel", and the Boost finder said the legs "are not graded against FanDuel's price yet".
- build_sport_pages.fd_said(): one sentence from out/epl_record.json "fd" (build_epl puts fd_record's totals there). Model's Best now
  gives the record and says that, while the liked legs are behind, a gap above the price is a question to check (a role, a line-up),
  not an edge. The Boost finder gives the record as the reason a leg's chance is the lower of the model's and FanDuel's break-even.
  Nothing in either page's method changed.
- tests/epl_board.py expected the record block's FanDuel rows without "ga" (to score or assist, priced since 12/2) and failed once the
  record had such legs. It now expects that row too (102 passed) and is in SUITES_FULL (24 s).
- For a later look (not changed): the liked legs point at the model rating low-volume players (centre backs, holding midfielders) too
  high on goals and shots. More matches are needed before touching the soccer model's shrinkage.

## 12/5 3 AM CT: CFB games with an FCS side show the line alone
- Our CFB rating covers FBS teams; any other side is rated as "an average lower-division side". The Celebration Bowl (12/12, MEAC v
  SWAC) would have had two such sides: our rating "even" on the card, a gap sentence against the line, and a side taken against the
  spread in the public record.
- sports/cfb/publish.build marks each game "rated" (both teams FBS). A game with rated false: the card shows the line (or dashes) with
  "—" for our rating and total and says why ("Our rating covers FBS teams only, and X is not one ... It is not graded"); the previews
  page drops the rating sentence; sports/cfb/grade.lock never locks it, so it never enters the record. A board from before the flag reads
  as rated. tests/cfb_board.py 63 passed.

## 12/5 2:45 AM CT: "Every matchup is saying L3 #1" (owner) - the sheet's rank tab stopped at row 3000
- Cause: every formula in 'AUTO - Defensive Stat Matchup Ranks' read 'AUTO - Player Game Log' rows 2-3000 only. The log had reached
  row 4006 (Week 12); row 3000 is mid-Week 9. The last-3 block (Weeks 10-12 for Week 13) saw no games, every team tied, all #1 - since
  the Week 13 rollover (12/1 ~11 AM CT). Quieter and older: the season ranks have left out the newest weeks since Week 10's rows went
  past row 3000 (Week 11 boards), so the matchup ranks on boards, flags, the builder's pills and risk checks (the matchup rule) ran on
  Weeks 1 to mid-9 for Weeks 11-13. On the full log 426 of 480 season ranks differ, 33 by 10+ spots.
- Fix (owner 12/5 ~1:45 AM, "Yes, fix the sheet tab"): the tab's game-log ranges are open-ended ($A$2:$A ...): 6,738 range ends in the
  480 season cells and the last-3 formula, nothing else changed. A copy of the old formulas: work/sheet_backup/defstat_ranks_formulas_2026-12-05.json
  (local, not committed). The mirror after the fix matched an independent recomputation from the log: 480 of 480 season, 480 of 480
  last 3 (32 different ranks). Published 12/5 2:09 AM CT; LA reads "#30 ... #32 last 3 weeks".
- Same owner answer, second question ("Yes, widen them too"): '2026 Player Props Edge Finder' (not mirrored; the owner's own tool) had
  the same game-log limit and read 'AUTO - WR CB Matchups' only to row 300 (Week 13's chart is rows 599-682). Both open-ended now, 1,499
  rows. The batch API answered "service unavailable" to large find-and-replace calls: done in 300-400 row chunks, each chunk's
  replacements in one call so no formula is left with ranges of two sizes. ('BET - WR CB Review'!...$250 in that tab: not touched.)
- Guards: rank_check.py recomputes the whole tab from the mirrored log (the sheet's own rule) and is a soft desk step ("defense ranks
  check" on /status/) and a fast suite (tests/rank_check.py, with the live mirror when IN is set). build_boards, build_builder and
  flags drop a last-3 block that is all one rank (rank_check.degenerate), so a broken window shows no L3 rank instead of "L3 #1".
- V2 - Alt Line Checker's player list (Z2) still read AUTO - QB Projections only to row 60, which the owner's 12/4 OK (QB ranges 60 ->
  300 in that tab) covered and the 12/4 pass missed. Widened to row 300 at 2:30 AM; Tanner McKee and Tyler Shough are in the list now.
- Still capped elsewhere, fine today: V2 - Slip Builder reads V2 - Leg Board to row 1604 (1,591 rows used); AUTO - TD Opportunity Model
  reads AUTO - Weekly Availability to row 547 (its grid end). Ask before changing either.

## 12/5 10 AM CT: "I feel like we're missing some available legs" (owner) - the rungs the Leg Board has no room for
- Two causes. (1) Jayden Daniels rushing: FanDuel had not posted it at the 6:35 AM pull (DraftKings and Hard Rock had; every other
  starting QB's rushing line was there). Saturday has one pull (6 AM); Sunday 6, 10, 11 AM, 1, 2, 6 PM. A manual "Refresh FanDuel odds
  now" from the sheet menu costs ~250 credits (17,470 left on 12/5, ~1,900 beyond the fixed schedule). (2) The Leg Board scores 1,600
  rows (FanDuelOdds.gs BOARD_ROWS), so each pull trims the deepest ladders: 12/5 6:35 AM, 687 of 2,138 yardage/catch rungs in
  [-350, +350] never reached the site (619 plus money, 62 at -200..-350, none in -130..-199).
- extra_rungs.py prices those rungs for the builder the Leg Board's own way: H from the board's own row for the player-market (the
  trim never takes a ladder below two rungs), AD = 1 - 'AUTO - OU Calibration'[z] with z = ROUND((X - 0.5 - H)/SQRT(H), 1), the
  history columns (this season's log before the projection week + 'AUTO - Prior Games 2025', shrunk with Settings!B251), K = the
  Settings!B244:B250 logistic when AD is 0.50-0.97. The two tables the mirror lacks are copied in sheetcopy/ (read 12/5). Each build
  prices every yardage/catch rung on the board first and compares shown % and fair odds: one off and none are added (re-copy the
  tables). 12/5: 1,065 of 1,065; 653 rungs added (Receiving 425, Rushing 153, Passing 48, Receptions 27).
- Builder only (build_builder.py; the boards, Best, Today and the graded tabs still read the sheet's Leg Board). Each extra leg
  carries "xr": 1 and an info flag saying how it is priced, then runs through the same calibration and risk rules as every leg: on
  12/5, 192 of 653 showed a positive edge after calibration, 37 over 3 points; most carry a bad flag (losing side / zone, backup QB).
- tests/extra_rungs.py (in SUITES_FULL): the rounding, the board reproduced, each extra rung's provenance, a stale copy adding nothing,
  and the builder's legs with FanDuel links.
- First live publish (10:18 AM): the check held the rungs back (974 of 1,065): the build's zerostat.py adds a zero line to its copy of
  the game log for each game a player was on the field for and recorded nothing in, and the sheet's Leg Board never sees those lines.
  extra_rungs.py now leaves "PLAYED, NO STATS" lines out; with them in the log, 1,065 of 1,065 again.

## 12/5 10:30 AM CT: sheet range audit, and "When I adjust the slider, the betslip freezes" (owner, 10:13 AM)
- Audit: formulas in rows 1-60 of the 96 live tabs (22,024 cells) hold 163 capped references to 45 tabs; each was set against the
  referenced tab's used rows (mirror counts where mirrored, row probes through the connector otherwise) and its grid size.
- Fixed with the owner's OK (12/5, "Yes, all of it"):
  - 'V2 - Game Scripts' players-by-script block (E, G, L, rows 25-248) found each team's starting QB in 'AUTO - QB Projections' rows
    2-60 only. The QB tab runs to row 75, so KC, SEA, NE, JAX and NO had no QB row (Mahomes 62, Darnold 64, DeVito 69, Lawrence 70,
    Shough 73). $A/$B/$M/$P/$V $60 -> $300 (2,016 references), all 28 QB1 rows read back with a name and pass yards.
  - 'V2 - Leg Board'!AK5 (the sheet-name list for FanDuel name matching) read QB rows to 60: -> 300.
  - 'AUTO - Player Game Log' grid 4,500 -> 7,500 rows (4,006 used, ~315 a week: the Week 14 load, Tue 12/15, would have run past it).
  - 'V2 - FanDuel Leg Snapshots' grid 20,000 -> 30,000 (12,138 used, ~1,700-1,900 a week: full during Week 17). Its readers now run to
    the end of the tab: 'V2 - Boards Results Feed'!AJ2 (the graded legs the receipt reads, 3 references), 'V2 - FanDuel Leg
    Scorecard' (138 formulas, 2,001 references) and 'V2 - Health Check'!B20:C20. Values unchanged: the scorecard's E4:H29 read the same
    before and after, the feed still ends at row 1,877, B20 still says 1,876 frozen legs for Week 12.
- 'AUTO - IR Registry': Jonathon Brooks (row 21) and Eli Stowers (row 84) marked "ACTIVATED" with the ESPN source (AP: Brooks active
  vs MIN; Stowers played Week 12 without a target). The Health Check skips ACTIVATED rows; it reads ALL CLEAR again.
- Watch (not changed): 'AUTO - SOS Adjust' 583 of 700 rows (the Leg Board reads to 700); the IR Registry's 96 rows against the Health
  Check's MAP to row 120; 'AUTO - Snap Trends' 507 of 700 (its grid and its readers); 'AUTO - TD Opportunity Model' 467 of 800; the
  position tabs (the Health Check's "Position tabs have room" row); the Leg Board's and Alt Line Checker's hit-rate history reads the
  game log to row 6,500 (~5,650 rows by the Week 18 projections); 'AUTO - Team Game Log' is the 2025 + 2026 schedule (1,089 rows,
  weeks 1-18) and 'V2 - Snapshot Staging' reads it to row 1,100, so playoff rows would need room. The workbook holds 12.9 million
  cells of Google's 20 million (doubled from 10 million in September 2026); 'AUTO - NFLverse Raw' is 3.6 million of them.
- /status/ "Sheet row limits" (freshness.sheet_limits): the growing logs the mirror copies whole (game log, leg snapshots, WR CB chart)
  against the limits in freshness.SHEET_LIMITS, with rows a week from their week column (the median of the four weeks before the newest,
  which may still be filling): red under 2 weeks or at the limit, amber under 4; tables rebuilt each week (availability, first TD odds,
  snap trends) amber at 90%. When a limit moves in the sheet, move it in SHEET_LIMITS. tests/freshness.py covers it.
- The slider: retarget() tried every mix of rungs (8 a ladder; 8^13 = 550 billion on the owner's 13-leg slip), so past about 8 legs the
  page never came back. slipSearch() walks the legs keeping, per 0.3% price step, the mix with the best edge that reaches it: 14 ms on
  13 legs, every rung (the old 8-rung cap left the slider's own "longest" end out of reach), same rule (nearest price, within 8% the
  best edge). tests/target_slider.py (fast gate) reported the old page still frozen after 8 s; published 10:31 AM, 39 suites, 0 failed.

## 12/5 afternoon (owner: "Keep working on roadmap items" / "Keep working on whatever you can")
- /cfb/teasers/ (roadmap 9): sports/cfb/teaser_hist.json = 2,796 college games 2023-2025 (the book's spread and total from the cfbfastR
  play-by-play, finals from the ESPN schedules; research/cfb_teaser_hist.py rebuilds it, ~1.5 GB streamed). By kind of move
  (build_sport_pages.cfb_tease_kind: k2 through 3 and 7, k1 through one, z past zero, big a double-digit line, k0 neither, tot): a 6-point
  leg wins 65.7%, k2 71.2%; -130 needs 75.2% a leg. The page says plainly that nothing clears. tests/cfb_teasers.py (full gate).
- FanDuelOdds.gs (repo copy; the owner pastes it): bookOddsMerge_() - the props refresh and the DK/HR game-line job take a script lock,
  read what they keep inside it, write over the old rows, then clear the rest. A game-line run with no rows keeps the tab's. FDO_VERSION
  stays '2026-11-19b' on purpose (it keys a ~30-credit market check). /status/ "DraftKings and Hard Rock game lines" (freshness.py):
  red with none in the copy, amber past 30 hours.
- Game Desk (desk.py): when the card's row of views has scrolled under the top bars with Player legs or Game lines open, #gdskfloat (a
  copy of the row) rides under the games bar; a tap switches the view and brings the card back. tests/desk_float.py (full gate).
- EPL model (sports/epl/model.py PARAMS def_pull_a/c/m): defenders' projected xG pulled toward the defenders' average,
  x' = 0.925 * 0.0446 * (x / 0.0446) ** 0.55. research/epl_defenders.py: picked on 2025-26, 2026-27 log loss 0.29589 -> 0.29508, Brier
  0.08560 -> 0.08543; defenders 0.14833 -> 0.14639. Forwards and midfielders tested the same way and left alone (no hold-out gain).
  Why: the FanDuel-liked goal legs went 0 for 28 (fd_record 12/1-12/5), nearly all defenders at +1300 to +2500.
- /team/compare/ (build_startsit.py): "Passing TDs and tight end premium" fold under the scoring row - 4 or 6 a passing TD, +0.5 / +1 a
  TE catch; projection, recent games, season average and the FanDuel props line move together; kept in bs_ss. The season average now
  follows the PPR switch too. tests/team_scoring.py covers both switches.
- research/rank_cap_regrade.py: the defense-rank tab's row-3000 cap against the Weeks 10-12 slip legs (199 player legs): season ranks
  wrong in 398-418 of 480 cells in Weeks 11-12, but the soft / tough call flipped on only 19 legs (10-9), and hit rates by the
  opponent's rank third were the same shown or true (soft third 64%, tough third 57% shown / 55% true).
- Weekly Availability: the hourly job lifts IR rows when ESPN lists a player Active (Brooks, Raheim Sanders this week). ESPN on 12/5
  3 PM: Doubs (NE), McMillan (TB) and Dyami Brown (WAS) "expected to be activated Saturday"; RJ Harvey (DEN) questionable, full Friday.
- 4:30 PM: betslip speed on big slips. joint() (SLIPMATH block, also lifted by slipdrawer) splits the legs by game and multiplies each
  game's own chance (corr0 is 0 across games); each game's result is kept in JMEMO by its legs and chances (emptied past 400). An
  18-leg slip: a ladder tap 0.46-0.51 s -> 0.06-0.15 s, removing five legs 1.66 s -> 0.14 s (desktop headless Chrome, live site).
- /status/: the books row reads only the prop rows' stamp (freshness._props_only), so a DK/HR game-line run no longer makes the props,
  first-TD and unders rows read "that run stopped before this tab". Off-season rule: freshness.nfl_quiet / quiet (no NFL game in the
  next 8 days and none in the last 36 hours -> the NFL odds rows say "No NFL game until ...", no age check).
- research/nba_five_pos.py: the NBA matchup step by depth-chart slot instead of G/F/C - under 0.2% either way on 2026-27; kept by group.
- research/epl_def_shots.py: the defender pull extended to shots (0.75, 1.05, 0.549) and shots on target (0.30, 1.10, 0.164).
- Unpriced FanDuel players on 12/5 (owner-side, not changed): Travis Hunter (JAX) and Greg Desrosiers Jr. (NYG; the RB tab has
  "Gregory Desrosiers") are NOT FOUND on the Leg Board; Dohnte Meyers, Elijah Moore, Xavier Restrepo, and Mitchell Evans / Charlie
  Kolar receiving yards, Audric Estime rushing yards have a 0 projection for the market ("NO MODEL % - CHECK ROLE").

## 12/5 4:45 PM CT: price-only legs ("no model read") - owner 4:07 PM: "Yes we'll want them"
- nmlegs.py builds them. Sources: Leg Board rows with a FanDuel price and no model % ("NO MODEL % - CHECK ROLE", "CHECK NAME / MARKET"), the rest of those players' FanDuel ladders from the Links tab (odds window -350..+260; anytime TD at any price), and FanDuel players with yards or catch props who have no Leg Board row and no model leg. Never included: team defenses, players ruled OUT/IR/DOUBTFUL, First TD and 2+/3+ TD, Links rows more than 26 hours older than the newest pull.
- Team resolution: the row's team; otherwise the boards, then the projection tabs, then in/roster_2026.csv, and only a team playing in the row's game. The name the leg carries is the model's or the roster's: "Greg Desrosiers Jr." becomes "Gregory Desrosiers" (same last name, same team, same first three letters of the first name).
- What each leg carries: p = FanDuel implied, e = 0, proj None, nm = 1, the flags engine's flags (a flag naming the player as his own teammate is dropped - the sheet spells Estime two ways), and a "No model read" watch flag. That flag is in sweep.HARD_RISK and in the page's riskScore list, so every leg is at least Some risk. Its text is also in w, so the clean filter excludes them.
- Where they go: builder_data.json "nm" only, NOT "legs" (pickers, graders and records read legs). The page splits LEGS + NM with the nm legs numbered after the model's. They are merged into desk.py slices, build_live.py extra (with the nm flag kept; after kickoff the frozen copy comes from data/nmlegs-w<W>.json, BS_SITE first, like projtrail), slip_legs.json (element [13] = 1), slipdrawer (shows "no model read"), and ask.py ("Model: no read").
- Page behavior: smartLeg() returns false (quick slips, the Daily Sweep, Build me a +N); excluded from mkList and from a game's "best edge"; sorted last on edge or model %; the shown rung is the one nearest -114. Cards show a dash for the model % and edge. A slip note ("No model read") says the slip's chance counts FanDuel's own price for that leg.
- /status/ unpriced row: still names them (they are the model's gap) and adds "(N of them on the builder at FanDuel's price, no model read)".
- Week 13: 67 legs / 9 players. tests/nm_legs.py is in the fast gate (27 checks).
- Sheet-side name gaps for the owner (sheet is the owner's call): "Audric Estime" vs "Audric Estimé" (the sheet counts him as his own returning teammate - the likely cause of his 0 projection); "Greg Desrosiers Jr." vs "Gregory Desrosiers"; Travis Hunter NOT FOUND (nflverse lists him as a CB).

## 12/5 5 PM CT: Market moves - owner 4:36 PM: "just a general notification rather than 100 notifications ... a section about the market moving on the site"
- /moves/ is built in build_site.py; the menu entry is under Games. It reads /data/price-moves.json on every visit; the price job writes that file every 30 minutes.
- Sections: On your slips (bs_slipk_w<W> plus bs_slips_w<W> keys); Moving our way, where toward = (p - imp(built)) * (imp(now) - imp(built)) > 0, or SHORTENED when there is no p; Better price now (value); Moving away from the model; News the prices haven't caught. Games that have kicked off drop out. + Add toggles the shared slip. The page is in slipdrawer BARS.
- push/slip-alerts.ts (THE OWNER DEPLOYS IT; the owner_send copy matches):
  - The owner's per-leg "Market moving our way" and "Better price" pushes are replaced by ONE digest: "📈 Market moves: N legs", the counts, the 3 biggest new legs, url /moves/, tag bs-moves-<W>.
  - The digest goes out at most once per CT window (6-12, 12-18, 18-24; nothing midnight-6 AM), and only when a leg is new. push_sent keys: movedigest|<date>|<win> and mvd|<key> (status MVD).
  - Readers' moved slip legs: one push per run (the single-leg wording when there is one leg, a count when there are more; url /moves/). Each leg is still dedup'd once per direction (__mv__<key>|<dir>).
  - The news-edge pushes are unchanged.
- risk.py move chip: "market moving our way" only when the move is toward the model's number. Otherwise "price shorter · model disagrees", "price longer · model agrees" or "market drifted". With no p it falls back to the old wording.
- tests/moves_page.py is in the full gate (11 checks, fixture served in place of the data file).
- 12/5 5:05 PM: the status alert (owner 4:07 PM: "Sure that'd be helpful") is in the same alert function. It reads data/build-status.json, data/pulse.json and data/price-moves.json and pushes the owner RED lines only: build > 48h, pulse > 12h, price check > 6h, a failed non-soft step, checks not ok, or a fresh row graded bad (graded on the clock when it carries g, as /status/ does). One push a run; push_sent status|<what>|<date> (STATUS); nothing midnight-7 AM CT; url /status/, tag bs-status. No SQL. Owner redeploys slip-alerts.ts (owner_send copy matches gp/push).

## 12/5 5:20 PM CT: alert function crash, price-only lines on player pages, Travis Hunter as a two-way player
- Alert function crash: from 18:00 UTC, every slip-alerts run logged "risk Error: risk_feed: 400 PGRST102 All object keys must match". Found with the Supabase query_logs connector (read-only).
  - Cause: weather rows carry `players` and injury rows did not, and a bulk PostgREST insert needs the same keys on every object. The first Sunday game with a bad forecast inside 24 hours put both kinds in one batch.
  - Effect: the throw skipped the rest of the "live risk list + promo watch" block - the risk_feed upsert and cleanup, promo watch, the price-move digest, the news edge and the status alert.
  - Fix: rows are normalized to the union of keys (null fill) before the write. Owner redeploy needed (sent 5:12 PM).
  - Check after the redeploy: function_logs show no PGRST102, and the run summary's "risk" is above 0.
- Player pages (owner 5:02 PM "Yes add them there"):
  - plydata attaches builder_data "nm" legs as p["nm"]. Only build_players reads them; build_usage, home and the others still see p["legs"] only.
  - build_players uses allp(p) for page selection, props, the last-10 line, flags, buttons, the directory and index.json. A price-only row has class mp nmr / e nmr with a dash; the group summary says "no model read"; a note goes under the props.
  - A player whose lines are all price-only gets the builder's PF flags at the top of "What the model sees".
- Two-way players (owner: "Hunter is a CB but is a 2 way player. He also plays wr some"):
  - plydata builds a price-only player's games from nflverse rows at any position (`other`), and p["listed"] (e.g. CB) shows in the header as "also CB".
  - nmlegs.two_way() reads the snap counts: 30%+ defensive snaps on average over the last 4 games plus some offensive snaps gives an info flag "Two-way player" with the shares and snap counts.
  - Hunter is still priced FanDuel-only: the sheet has no projection for him. Putting him in the WR projection tab is the owner's call (sheet).
- tests/nm_legs.py: 28 checks, including each price-only player's page.
