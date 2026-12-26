"""One offline historical slice. No network, fitting or in-game calculations."""

import argparse
from base64 import b64encode
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
import html
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
SOURCES = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
NOTICE = (ROOT / "NOTICE.txt").read_text(encoding="utf-8").strip()
SEASONS = {2024: 2429, 2025: 2430}
CLUBS = {"BOS": "Boston Red Sox", "NYA": "New York Yankees"}
VENUES = {"BOS07": "Fenway Park", "NYC21": "Yankee Stadium II"}
VERSION = "rivalry-2"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(cache, year):
    require(year in SEASONS, "Unreviewed season")
    meta = SOURCES[str(year)]
    path = Path(cache) / f"gl{year}.zip"
    require(
        meta["year"] == year
        and not path.is_symlink()
        and path.stat().st_size == meta["bytes"] < 500_000,
        "Missing or wrong archive size",
    )
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == meta["sha256"], "Unrecognized archive revision")
    with ZipFile(io.BytesIO(raw)) as z:
        require(len(z.infolist()) == 1, "Expected one game log")
        f = z.infolist()[0]
        require(
            f.filename.upper() == f"GL{year}.TXT" and f.file_size < 6_000_000, "Wrong ZIP member"
        )
        with z.open(f) as fp:
            rows = [
                r for r in csv.reader(io.TextIOWrapper(fp, encoding="latin-1", newline="")) if r
            ]
    require(len(rows) == SEASONS[year], "Incomplete season")
    return rows


def stamp(value, year):
    require(re.fullmatch(r"[0-9]{8}", value), "Invalid date")
    d = date.fromisoformat(value)
    require(d.year == year, "Season mismatch")
    return d


def number(x):
    if not x:
        return None
    require(re.fullmatch(r"[0-9]+", x), "Invalid count")
    return int(x)


@dataclass(frozen=True)
class Final:
    start: date
    end: date
    leg: str
    teams: tuple
    runs: tuple
    eligible: bool
    # Only the earlier games' batter IDs can contribute to continuity.
    orders: tuple

    @property
    def key(self):
        return f"MLB:{self.start.year}:R:{self.start:%Y%m%d}:{self.teams[1]}:{self.teams[0]}:{self.leg}"

    @property
    def winner(self):
        return self.teams[int(self.runs[1] > self.runs[0])]


def parse(r, year):
    require(year in SEASONS and len(r) == 161, "Unknown season or schema")
    require(r[1] in ("0", "1", "2", "3", "A", "B"), "Invalid game number")
    teams = (r[3], r[6])
    require(
        teams[0] != teams[1] and all(re.fullmatch("[A-Z]{3}", t) for t in teams), "Invalid clubs"
    )
    require(
        all(r[j + 1] in ("AL", "NL") and (r[j] not in CLUBS or r[j + 1] == "AL") for j in (3, 6)),
        "Invalid league",
    )
    day = stamp(r[0], year)
    completion = r[13].split(",") if r[13] else []
    require(not completion or len(completion) == 5, "Ambiguous completion")
    end = stamp(completion[0], year) if completion else day
    require(end >= day, "Completion precedes start")
    runs = (number(r[9]), number(r[10]))
    ok = not (r[14] or r[15]) and None not in runs and runs[0] != runs[1]
    orders = tuple(tuple(r[i : i + 27 : 3]) for i in (105, 132))
    return Final(day, end, r[1], teams, runs, ok, orders)


def prior(history, year, cutoff, team):
    earlier = sorted(
        (
            g
            for g in history
            if team in g.teams and g.eligible and g.start.year == year and g.end <= cutoff
        ),
        key=lambda g: (g.end, g.start, g.leg, g.key),
    )
    wins = sum(g.winner == team for g in earlier)
    meetings = [g for g in earlier if set(g.teams) == CLUBS.keys()]
    h2h = sum(g.winner == team for g in meetings)
    pairs = [set(g.orders[g.teams.index(team)]) for g in earlier[-2:]]
    shared = (
        len(pairs[0] & pairs[1])
        if len(pairs) == 2 and all(len(s) == 9 and "" not in s for s in pairs)
        else None
    )
    return dict(
        wins=wins,
        losses=len(earlier) - wins,
        vsWins=h2h,
        vsLosses=len(meetings) - h2h,
        form="".join("W" if g.winner == team else "L" for g in earlier[-10:]),
        shared=shared,
        previous=[g.key for g in earlier[-2:]],
    )


def innings(value, total):
    tokens = re.findall(r"\([0-9]{2,}\)|[0-9x]", value)
    require(tokens and "".join(tokens) == value and "x" not in value[:-1], "Invalid line score")
    out = [int(t.strip("()")) if t != "x" else None for t in tokens]
    require(sum(v or 0 for v in out) == total, "Line score mismatch")
    return out


def person(r, idx):
    return [r[idx] or None, None if r[idx + 1] in ("", "(none)") else r[idx + 1]]


def observed_side(r, game, side):
    offset = 28 * side
    first = 105 + 27 * side
    order = [person(r, j) + [number(r[j + 2])] for j in range(first, first + 27, 3)]
    require(all(p[2] is None or 1 <= p[2] <= 10 for p in order), "Unknown position")
    return dict(
        team=game.teams[side],
        runs=game.runs[side],
        hits=number(r[22 + offset]),
        errors=number(r[45 + offset]),
        homers=number(r[25 + offset]),
        walks=number(r[30 + offset]),
        strikeouts=number(r[32 + offset]),
        line=innings(r[19 + side], game.runs[side]),
        starter=person(r, 101 + 2 * side),
        manager=person(r, 89 + 2 * side),
        order=order,
    )


def season(rows, year):
    require(len(rows) == SEASONS[year], "Incomplete season")
    games = [parse(r, year) for r in rows]
    require(
        len({g.key for g in games}) == len(games)
        and len({(g.start, g.teams[1], g.leg) for g in games}) == len(games),
        "Duplicate contest",
    )
    for t in CLUBS:
        require(sum(t in g.teams for g in games) == 162, "Incomplete club history")
    scope = [(g, r) for g, r in zip(games, rows) if set(g.teams) == CLUBS.keys()]
    require(len(scope) == 13, "Incomplete head-to-head slice")
    events = []
    for g, r in sorted(scope, key=lambda item: item[0].key):
        require(
            g.eligible and r[160] == "Y" and not r[159] and g.start == g.end,
            "Unreviewed focal game",
        )
        require(r[16] in VENUES and r[12] in ("D", "N", ""), "Unreviewed park or time code")
        cutoff = g.start - timedelta(days=2)
        past = [prior(games, year, cutoff, t) for t in g.teams]
        scores = [observed_side(r, g, s) for s in (0, 1)]
        require(len(scores[0]["line"]) == len(scores[1]["line"]), "Inconsistent inning count")
        events.append(
            dict(
                id=g.key,
                season=year,
                day=g.start.isoformat(),
                leg=g.leg,
                cutoff=cutoff.isoformat(),
                history=past,
                observed=dict(
                    teams=scores,
                    park=r[16],
                    gameType={"D": "Day", "N": "Night", "": None}[r[12]],
                    minutes=number(r[18]),
                    attendance=number(r[17]),
                    plate=person(r, 77),
                    firstPitch=None,
                    complete=g.end.isoformat(),
                ),
            )
        )
    return events


def extract(cache):
    events = [e for y in SEASONS for e in season(load(cache, y), y)]
    return dict(
        notice=NOTICE, version=VERSION, sources=SOURCES, clubs=CLUBS, venues=VENUES, events=events
    )


def digest64(content):
    return b64encode(sha256(content.encode()).digest()).decode()


def page(data):
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    script = "const archive = " + payload + ";\n" + (SRC / "app.js").read_text(encoding="utf-8")
    css = (SRC / "style.css").read_text(encoding="utf-8")
    icon = b64encode((ROOT / "docs/assets/diamond-mlb.png").read_bytes()).decode()
    template = (SRC / "page.html").read_text(encoding="utf-8")
    fields = dict(
        icon=icon,
        style=css,
        js=script,
        jsHash=digest64(script),
        cssHash=digest64(css),
        credit=html.escape(NOTICE, quote=False),
    )
    out = re.sub(r"@@(\w+)@@", lambda m: fields[m[1]], template)
    require(out.count("REVISION_SHA256") == 1, "Missing fingerprint")
    fingerprint = sha256(out.encode()).hexdigest()
    return out.replace("REVISION_SHA256", fingerprint).encode(), fingerprint


def main():
    ap = argparse.ArgumentParser(
        description="Build one offline MLB historical archive from pinned local inputs"
    )
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    require(args.out.suffix == ".html", "Expected a new HTML output")
    b, revision = page(extract(args.cache))
    with args.out.open("xb") as f:
        f.write(b)
    print(NOTICE)
    print("Revision", revision)
    print("HTML", sha256(b).hexdigest(), len(b), "bytes")


if __name__ == "__main__":
    main()
