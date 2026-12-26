"""Use MLB_CACHE to run with the two checksum-pinned source archives. No downloads."""

from datetime import date, timedelta
from dataclasses import replace
import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import archive as a
from checks import reference, verify

CACHE = Path(os.environ.get("MLB_CACHE", "cache"))


class TestPage(unittest.TestCase):
    """Archive checks that need no network or separately supplied game logs."""

    @classmethod
    def setUpClass(cls):
        cls.raw = (a.ROOT / "site/index.html").read_bytes()
        cls.data, cls.revision = verify.extract_html(cls.raw)
        cls.events = cls.data["events"]

    def test_portable_site(self):
        site = a.ROOT / "site"
        self.assertEqual([p.name for p in site.iterdir()], ["index.html"])
        self.assertFalse((site / "index.html").is_symlink())
        self.assertLess(len(self.raw), 100000)
        self.assertEqual(a.page(self.data), (self.raw, self.revision))
        self.assertEqual(self.data["clubs"], a.CLUBS)
        self.assertEqual(self.data["venues"], a.VENUES)
        self.assertEqual(self.data["version"], a.VERSION)

    def test_attribution_and_scope(self):
        import re

        readme = (a.ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(a.NOTICE, readme)
        self.assertIn("26 regular-season meetings", readme)
        self.assertIn(b"26 regular-season meetings", self.raw)
        self.assertIn(b"Full season", self.raw)
        self.assertNotRegex(self.raw, rb"<(?:script|iframe|link)\b[^>]*(?:src|href)=")
        self.assertEqual(re.findall(rb'<img [^>]*src="([^:]+):', self.raw), [b"data"])
        self.assertIn(b"default-src 'none'", self.raw)

    def test_reference_series(self):
        self.assertEqual(len(verify.validate(self.events)), 9)
        self.assertEqual(len({e["id"] for e in self.events}), 26)
        self.assertEqual({e["season"] for e in self.events}, {2024, 2025})
        for event in self.events:
            self.assertEqual({t["team"] for t in event["observed"]["teams"]}, {"BOS", "NYA"})
            self.assertEqual(event["leg"], "0")

    def test_documented_results(self):
        july = self.events[3]
        self.assertEqual(july["id"], "MLB:2024:R:20240705:NYA:BOS:0")
        self.assertEqual(july["cutoff"], "2024-07-03")
        self.assertEqual([(x["wins"], x["losses"]) for x in july["history"]], [(46, 39), (54, 34)])
        self.assertEqual([t["runs"] for t in july["observed"]["teams"]], [5, 3])
        self.assertEqual(len(july["observed"]["teams"][0]["line"]), 10)
        final = self.events[-1]
        self.assertEqual(final["id"], "MLB:2025:R:20250914:BOS:NYA:0")
        self.assertEqual(final["observed"]["park"], "BOS07")
        self.assertEqual([t["runs"] for t in final["observed"]["teams"]], [4, 6])
        self.assertEqual(final["observed"]["teams"][1]["line"][0], 6)
        self.assertEqual(
            [t["starter"][1] for t in final["observed"]["teams"]],
            ["Will Warren", "Garrett Crochet"],
        )
        for season, w in [(2024, 6), (2025, 9)]:
            games = [e for e in self.events if e["season"] == season]
            self.assertEqual(len(games), 13)
            self.assertEqual(
                sum(
                    max(g["observed"]["teams"], key=lambda t: t["runs"])["team"] == "BOS"
                    for g in games
                ),
                w,
            )

    def test_inconsistent_artifact_rejected(self):
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            verify.extract_html(self.raw.replace(b"Fenway Park", b"changed", 1))


@unittest.skipUnless(
    "MLB_CACHE" in os.environ or CACHE.exists(), "Supply the two pinned game logs with MLB_CACHE"
)
class TestArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {y: a.load(CACHE, y) for y in a.SEASONS}
        cls.history = {y: [a.parse(row, y) for row in rows] for y, rows in cls.raw.items()}
        cls.events = [e for y, rows in cls.raw.items() for e in a.season(rows, y)]

    def test_all_stats_against_independent_reader(self):
        self.assertEqual(verify.series(self.events), reference.collect(CACHE))
        self.assertEqual(len(verify.validate(self.events)), 9)

    def test_club_wins_and_coverage(self):
        for y, bos_wins in [(2024, 6), (2025, 9)]:
            rows = [e for e in self.events if e["season"] == y]
            self.assertEqual(len(rows), 13)
            winners = [max(e["observed"]["teams"], key=lambda t: t["runs"])["team"] for e in rows]
            self.assertEqual(winners.count("BOS"), bos_wins)
            self.assertTrue(all(v["vsWins"] + v["vsLosses"] == 0 for v in rows[0]["history"]))
        self.assertEqual(
            sum(len(t["order"]) for e in self.events for t in e["observed"]["teams"]), 468
        )

    def test_input_order_and_identifiers(self):
        self.assertEqual(a.season(self.raw[2024][::-1], 2024), self.events[:13])
        self.assertEqual(self.events[-1]["id"], "MLB:2025:R:20250914:BOS:NYA:0")
        row = self.raw[2024][0][:]
        row[1] = "1"
        one = a.parse(row, 2024)
        row[1] = "2"
        self.assertNotEqual(one.key, a.parse(row, 2024).key)

    def test_no_current_previous_or_later_day_leak(self):
        for e in self.events:
            games = self.history[e["season"]]
            cutoff = date.fromisoformat(e["cutoff"])
            self.assertEqual(cutoff, date.fromisoformat(e["day"]) - timedelta(days=2))
            # Change every not-yet-eligible result and erase its order.
            changed = [
                replace(g, runs=g.runs[::-1], orders=((), ())) if g.end > cutoff else g
                for g in games
            ]
            for t, summary in zip(e["observed"]["teams"], e["history"]):
                self.assertEqual(a.prior(changed, e["season"], cutoff, t["team"]), summary)
                self.assertFalse(
                    {"starter", "plate", "manager", "order", "attendance", "park"} & set(summary)
                )

    def test_suspensions(self):
        for y, day, end in [(2024, "20240626", "20240826"), (2025, "20250701", "20250702")]:
            g = next(
                g
                for g in self.history[y]
                if "BOS" in g.teams and g.start == date.fromisoformat(day) and g.start != g.end
            )
            self.assertEqual(g.end, date.fromisoformat(end))
            self.assertEqual(a.prior([g], y, g.start, "BOS")["form"], "")
            self.assertEqual(len(a.prior([g], y, g.end, "BOS")["form"]), 1)
        july = self.events[3]["history"][0]
        self.assertEqual([july["wins"], july["losses"], july["form"]], [46, 39, "LWWWLLLWWW"])

    def test_no_cross_year_state(self):
        x = self.history[2024] + self.history[2025]
        for g in self.events[13:]:
            self.assertEqual(
                a.prior(x, 2025, date.fromisoformat(g["cutoff"]), "BOS"),
                g["history"][int(g["observed"]["teams"][1]["team"] == "BOS")],
            )

    def test_missing_fields(self):
        row = next(r[:] for r in self.raw[2025] if r[0] == "20250914" and r[6] == "BOS")
        for i in [101, 102, 105, 106, 107, 30]:
            row[i] = ""
        g = a.parse(row, 2025)
        team = a.observed_side(row, g, 0)
        self.assertEqual(team["starter"], [None, None])
        self.assertEqual(team["order"][0], [None, None, None])
        self.assertIsNone(team["walks"])
        self.assertIsNone(a.prior([g], 2025, g.end, "NYA")["shared"])
        self.assertIsNone(a.prior([self.history[2025][0], g], 2025, g.end, "NYA")["shared"])

    def test_prior_overlap_fails_closed(self):
        a1, a2 = [g for g in self.history[2025] if "NYA" in g.teams][:2]
        latest = replace(a2, orders=(tuple([""] * 9), tuple([""] * 9)))
        self.assertIsNone(a.prior([a1, latest], 2025, a2.end, "NYA")["shared"])

    def test_review_artifact_and_tamper_detection(self):
        content = (a.ROOT / "site/index.html").read_bytes()
        data, revision = verify.extract_html(content)
        self.assertEqual(len(revision), 64)
        self.assertEqual(self.events, data["events"])
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            verify.extract_html(content.replace(b"Fenway Park", b"changed", 1))

    def test_administrative_outcomes_excluded(self):
        for i, v in [(14, "T"), (14, "V"), (15, "X"), (9, ""), (9, self.raw[2024][0][10])]:
            row = self.raw[2024][0][:]
            row[i] = v
            g = a.parse(row, 2024)
            self.assertFalse(g.eligible)
            self.assertFalse(a.prior([g], 2024, g.end, g.teams[0])["form"])

    def test_bad_record_rejected(self):
        for idx, val in [
            (0, "20250213"),
            (1, "9"),
            (3, "?"),
            (9, "-1"),
            (13, "20240101,BOS07,0,0,0"),
            (13, "unknown"),
        ]:
            row = self.raw[2024][0][:]
            row[idx] = val
            with self.assertRaises(ValueError):
                a.parse(row, 2024)
        with self.assertRaises(ValueError):
            a.parse(row[:-1], 2024)
        with self.assertRaises(ValueError):
            a.season(self.raw[2024][1:], 2024)
        with self.assertRaises(ValueError):
            a.season(self.raw[2024][1:] + [self.raw[2024][1]], 2024)
        with self.assertRaises(ValueError):
            a.load(CACHE, 2026)

    def test_reject_changed_source_without_extraction(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "gl2024.zip").write_bytes(bytes(a.SOURCES["2024"]["bytes"]))
            with patch("archive.ZipFile", side_effect=AssertionError("Opened invalid file")):
                with self.assertRaisesRegex(ValueError, "revision"):
                    a.load(d, 2024)

    def test_park_validation_and_observed_only(self):
        ix = next(i for i, r in enumerate(self.raw[2024]) if r[3] == "NYA" and r[6] == "BOS")
        for field, value in [(16, ""), (12, "?"), (14, "H"), (160, "N"), (19, "1"), (159, "HTBF")]:
            rows = self.raw[2024][:]
            rows[ix] = rows[ix][:]
            rows[ix][field] = value
            with self.assertRaises(ValueError):
                a.season(rows, 2024)

    def test_special_innings(self):
        self.assertEqual(a.innings("1(12)0x", 13), [1, 12, 0, None])
        for s in ["3?", "x3", "4", ""]:
            with self.assertRaises(ValueError):
                a.innings(s, 3)
        self.assertTrue(any(len(e["observed"]["teams"][0]["line"]) > 9 for e in self.events))

    def test_sources_and_missingness(self):
        self.assertEqual(set(a.SOURCES), {"2024", "2025"})
        self.assertTrue(all(e["observed"]["firstPitch"] is None for e in self.events))
        self.assertTrue(all(e["observed"]["park"] in a.VENUES for e in self.events))
        for k, m in a.SOURCES.items():
            self.assertEqual(m["url"], f"https://www.retrosheet.org/gamelogs/gl{k}.zip")
            self.assertTrue(m["retrieved"].endswith("+00:00"))
        self.assertNotIn('"probability"', json.dumps(self.events))


if __name__ == "__main__":
    unittest.main()
