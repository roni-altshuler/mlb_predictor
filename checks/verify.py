"""Check a self-contained HTML artifact without running its JS or using the source ZIPs."""

import sys
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from datetime import date, timedelta
import re, json

BASE = Path(__file__).resolve().parents[1]


def insist(ok, why):
    if not ok:
        raise ValueError(why)


def extract_html(b):
    marker = b'<meta name="revision" content="'
    rev = b.split(marker)[1].split(b'"')[0]
    insist(len(rev) == 64 and b.count(rev) == 1, "Ambiguous revision")
    insist(
        sha256(b.replace(rev, b"REVISION_SHA256")).hexdigest().encode() == rev, "Wrong fingerprint"
    )
    text = b.decode()
    for tag in ("script", "style"):
        scripts = re.findall(f"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
        insist(len(scripts) == 1, "Unexpected executable content")
        digest = b64encode(sha256(scripts[0].encode()).digest()).decode()
        insist(f"{tag}-src 'sha256-{digest}'" in text, "Content security policy mismatch")
    data = json.loads(text.split("<script>const archive = ")[1].split(";\n")[0])
    credit = (BASE / "NOTICE.txt").read_text(encoding="utf-8").strip()
    insist(credit == data["notice"] and "<p>" + credit + "</p>" in text, "Missing attribution")
    insist(
        data["sources"] == json.loads((BASE / "src/sources.json").read_text(encoding="utf-8")),
        "Wrong inputs",
    )
    return data, rev.decode()


def series(events):
    def line(values):
        return "".join("x" if x is None else str(x) if x < 10 else f"({x})" for x in values)

    rows = {
        k: []
        for k in ("ids", "rhe", "staff", "lineup", "prior", "lines", "venue", "batting", "overlap")
    }
    for e in events:
        o = e["observed"]
        teams = o["teams"]
        hist = e["history"]
        rows["ids"].append(e["id"])
        rows["rhe"].append([[t[k] for k in ("runs", "hits", "errors")] for t in teams])
        rows["staff"].append([t[k] for k in ("starter", "manager") for t in teams] + [o["plate"]])
        rows["lineup"].append([t["order"] for t in teams])
        rows["prior"].append(
            [[h[k] for k in ("wins", "losses", "vsWins", "vsLosses", "form")] for h in hist]
        )
        rows["lines"].append([line(t["line"]) for t in teams])
        rows["venue"].append([o["park"], o["gameType"][0], o["attendance"], o["minutes"]])
        rows["batting"].append([[t[k] for k in ("homers", "walks", "strikeouts")] for t in teams])
        rows["overlap"].append([h["shared"] for h in hist])
        start = date.fromisoformat(e["day"])
        cut = date.fromisoformat(e["cutoff"])
        insist(
            cut == start - timedelta(days=2)
            and o["firstPitch"] is None
            and o["complete"] == e["day"],
            e["id"],
        )
        insist(
            e["id"]
            == f"MLB:{start.year}:R:{start:%Y%m%d}:{teams[1]['team']}:{teams[0]['team']}:{e['leg']}"
            and e["season"] == start.year,
            "Mismatched keys",
        )
        insist(
            all(date.fromisoformat(i.split(":")[3]) <= cut for h in hist for i in h["previous"]),
            "Future date",
        )
    return rows


def validate(events):
    saved = json.loads((BASE / "checks/expected.json").read_text(encoding="utf-8"))
    rows = series(events)
    seen = {
        k: sha256(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        for k, v in rows.items()
    }
    insist(
        seen == saved,
        "Independent reference mismatch in " + str([k for k in seen if seen[k] != saved.get(k)]),
    )
    return seen


if __name__ == "__main__":
    b = Path(sys.argv[1]).read_bytes()
    data, rev = extract_html(b)
    print(data["notice"])
    print("Checked independent series", ", ".join(validate(data["events"])))
    print("Games", len(data["events"]), "revision", rev)
    print("Artifact SHA-256", sha256(b).hexdigest(), "bytes", len(b))
