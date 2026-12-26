"""Independent BOS–NYA archive checks. No network. No raw rows are exported.

The information used here was obtained free of charge from and is copyrighted by Retrosheet.  Interested parties may contact Retrosheet at "www.retrosheet.org".
"""

import csv
import hashlib
import io
import json
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

INPUTS = {
    2024: (2429, "e90d38db04f5e5b9a8d62b18a85a2952611c0ac9ce6ace02763e4c5e7d10814e"),
    2025: (2430, "56d4db51f3a73e2122c5a78e0262a661647f6a4b55032ae711e482d875d4771b"),
}
DEFAULT = Path("cache")
TEAMS = {"NYA", "BOS"}


def digest(rows):
    b = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(b).hexdigest()


def load(cache, year):
    size, sha = INPUTS[year]
    raw = (Path(cache) / f"gl{year}.zip").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        records = archive.read(f"gl{year}.txt").decode("latin-1").splitlines()
    # One-based column indexing follows the publisher's glfields.txt directly.
    games = [[None] + r for r in csv.reader(records)]
    assert len(games) == size and all(len(g) == 162 for g in games)
    assert all(date.fromisoformat(g[1]).year == year for g in games)
    return games


def completion(g):
    return (g[14] or g[1]).split(",")[0]


def eligible(g, until):
    return (
        completion(g) <= until
        and not g[15]
        and not g[16]
        and g[10].isdigit()
        and g[11].isdigit()
        and int(g[10]) != int(g[11])
    )


def history(games, team, until):
    prior = sorted(
        (g for g in games if team in (g[4], g[7]) and eligible(g, until)),
        key=lambda g: (completion(g), g[1], g[2]),
    )
    won = lambda g: (team == g[4]) == (int(g[10]) > int(g[11]))

    def totals(rows):
        w = sum(map(won, rows))
        return [w, len(rows) - w]

    meetings = [g for g in prior if {g[4], g[7]} == TEAMS]
    return (
        totals(prior) + totals(meetings) + ["".join("W" if won(g) else "L" for g in prior[-10:])]
    )


def collect(cache=DEFAULT):
    rows = {
        k: []
        for k in ("ids", "rhe", "staff", "lineup", "prior", "lines", "venue", "batting", "overlap")
    }
    for year in INPUTS:
        games = load(cache, year)
        meetings = sorted((g for g in games if {g[4], g[7]} == TEAMS), key=lambda g: (g[1], g[2]))
        assert len(meetings) == 13
        for g in meetings:
            until = (date.fromisoformat(g[1]) - timedelta(days=2)).strftime("%Y%m%d")
            assert eligible(g, g[1]) and g[161] == "Y"
            rows["ids"].append(f"MLB:{year}:R:{g[1]}:{g[7]}:{g[4]}:{g[2]}")
            rows["rhe"].append(
                [[int(g[i]) for i in cols] for cols in ((10, 23, 46), (11, 51, 74))]
            )
            rows["staff"].append([g[i : i + 2] for i in (102, 104, 90, 92, 78)])
            orders = [
                [[g[i], g[i + 1], int(g[i + 2])] for i in range(j, j + 27, 3)] for j in (106, 133)
            ]
            assert all(len({p[0] for p in order if all(p)}) == 9 for order in orders)
            rows["lineup"].append(orders)
            rows["prior"].append([history(games, t, until) for t in (g[4], g[7])])
            rows["lines"].append(g[20:22])
            rows["batting"].append(
                [[int(g[k + shift]) for k in (26, 31, 33)] for shift in [0, 28]]
            )
            shared = []
            for team in (g[4], g[7]):
                completed = sorted(
                    (h for h in games if team in (h[4], h[7]) and eligible(h, until)),
                    key=lambda h: (completion(h), h[1], h[2]),
                )
                batters = []
                for h in completed[-2:]:
                    first = 106 if h[4] == team else 133
                    batters.append(set(h[first : first + 27 : 3]))
                assert all(len(order) == 9 and "" not in order for order in batters)
                shared.append(len(batters[0] & batters[1]))
            rows["overlap"].append(shared)
            rows["venue"].append([g[17], g[13], int(g[18]), int(g[19])])
    assert len(set(rows["ids"])) == 26
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions for verification.")
    print(__doc__)
    series = collect(sys.argv[1] if len(sys.argv) == 2 else DEFAULT)
    print(json.dumps({k: digest(v) for k, v in series.items()}, indent=2))
    for i in (0, 3, 9, 12, 13, 25):
        print(series["ids"][i], series["rhe"][i], series["prior"][i])
