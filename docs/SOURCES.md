# Source and chronology

> The information used here was obtained free of charge from and is copyrighted by Retrosheet.  Interested parties may contact Retrosheet at "www.retrosheet.org".

## Rights and scope

The [Retrosheet notice](https://www.retrosheet.org/notice.txt) checked on 26 December 2026 permits transfer and product use of the data with the prominent credit above. Source corrections remain possible. Preserve the wording in any later distribution. The data permission does not grant rights to photos, uniforms, team or league marks. This view uses the project's own emblem and factual names. See [MLB’s legal notices](https://www.mlb.com/official-information/legal-notices). The project has no team or league affiliation.

[Chadwick retrosplits](https://github.com/chadwickbureau/retrosplits) was reviewed for terms only. Its README blob `32aefa422cc1d14635f06fcb9dc2ad8bb1e942a0` specifies the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and [Database Contents License 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) alongside Retrosheet attribution. No Chadwick rows, mappings or derived statistics enter the app. Reassess attribution, derivative-database access and share-alike obligations separately before using that source.

## Input snapshot

The app uses only the two [Retrosheet regular-season game logs](https://www.retrosheet.org/gamelogs/index.html) below. The records span the entire league because a team's prior form depends on games against other opponents.

| ZIP | Retrieved UTC on 26 December 2026 | Bytes | Rows | Shown |
|---|---|---:|---:|---:|
| [2024](https://www.retrosheet.org/gamelogs/gl2024.zip) | 01:42:34.331140 | 465,919 | 2,429 | 13 |
| [2025](https://www.retrosheet.org/gamelogs/gl2025.zip) | 01:42:34.826388 | 466,325 | 2,430 | 13 |

The [input manifest](../src/sources.json) pins the two ZIP digests. Both HTTP Last-Modified timestamps were 19 December 2026 at 04:06:34 GMT. These describe archive versions. They provide no per-game publication or initial observation times. The app records the historical start date and day/night code, elapsed minutes and explicit absence of a first-pitch clock time. No time zone or weather estimate is inferred.

Retrosheet’s park profiles identify [BOS07 as Fenway Park](https://www.retrosheet.org/boxesetc/B/PK_BOS07.htm) and [NYC21 as Yankee Stadium II](https://www.retrosheet.org/boxesetc/N/PK_NYC21.htm). No separate venue dataset was imported. The score header uses Yankee Stadium. Sources retains the distinguishing suffix and park code. BOS is Boston Red Sox and NYA is New York Yankees, displayed as NYY. Both clubs are in the American League. These four labels apply only to the reviewed years. No venue is inferred from home status.

## Reading each row

The adapter checks exact archive size and digest before opening the single bounded member. It expects 161 columns, date/season agreement, distinct teams, unique contest identities, both clubs' 162-game histories, 13 meetings per season and consistent line scores. No fallback data is generated. [Retrosheet's field guide](https://www.retrosheet.org/gamelogs/glfields.txt) numbers fields from one.

| Data | Fields |
|---|---|
| Original date, leg, visitors and home identifiers | 1, 2, 4–5, 7–8 |
| Final runs, day or night, completion and administrative flags | 10–11, 13–16 |
| Park, attendance, duration and innings | 17–21 |
| Hits, errors, HR, walks and strikeouts, away then home | 23/46/26/31/33 and 51/74/54/59/61 |
| Home plate umpire, managers and starters | 78–79, 90–93, 102–105 |
| Batting order, player IDs and defensive positions | 106–132 and 133–159 |
| Exceptions and acquisition status | 160–161 |

Every featured game has complete coverage flag Y. The adapter stops on a featured game with administrative ambiguity, later completion, special notes or incomplete outcome. In the line score, x means the team did not bat. Blank optional values remain unavailable. Names follow the supplied spelling. There are 52 starting lineups, 468 batting slots, 52 distinct starting batters and 20 distinct starting pitchers. These are appearances and starters in these games only.

## Two separate views of time

The key `MLB:season:R:originalDate:home:away:leg` identifies a regular-season contest, with the archive version and ZIP digest kept separately. Multiple legs retain their own game numbers. Both games of a doubleheader would use the same history cutoff. The app never treats a postseason result as a regular-season meeting.

**Observed.** The season summary, game selector, final score, inning totals, batting order, starters, staff, venue, attendance and duration describe completed games. They remain visible when viewing earlier form. No field is presented as an archived pregame announcement.

**Prior form.** For date D, use only same-season decisive outcomes completed by D minus two calendar days inclusive. The Boston–Toronto game that began June 26, 2024 was completed August 26 and counts in summaries with an August 26 or later cutoff. A July 1, 2025 Boston suspension was completed July 2. Omit forfeits, protests, unresolved records and ties. Sort by completion date, original date, leg and ID. Within a date that is a deterministic convention because the logs lack exact finish times. Count team wins and losses, those against the other club, and the last ten results, oldest first. Count the intersection of starting-batter IDs across the two latest eligible orders only if both have nine distinct known IDs. No selected-game lineup or result contributes to its own summary. The two-day rule limits leakage but cannot certify real-time availability or exclude later scoring corrections.

Exact first pitches, assignment announcements, injury updates, roof state and weather forecasts as issued were unavailable for all 26 games. No proxy was substituted. No forecasts were fitted, issued or scored.
