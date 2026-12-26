"""Optional local visitor tests. Supply a local Chromium executable and axe-core script."""

import argparse
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from serve import Local, content, data, revision

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--chromium", required=True)
parser.add_argument("--axe", required=True, type=Path)
parser.add_argument("--screens", action="store_true")
args = parser.parse_args()

if args.screens:
    (root / "evidence").mkdir(exist_ok=True)
print(data["notice"])
print("Verified revision", revision)


def check(p, e, v):
    p.locator('#views [data-focus="' + v + '"][aria-current]').wait_for()
    assert p.locator("#years [aria-current]").inner_text() == str(e["season"])
    assert p.locator("#revision").inner_text() == "Archive " + revision[:12]
    assert p.locator("meta[name=revision]").get_attribute("content") == revision
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert p.locator(".tally b").all_text_contents() == [
        str(x["runs"]) for x in e["observed"]["teams"]
    ]
    assert p.locator(".meet[aria-current]").get_attribute("data-focus") == "game-" + e["id"]
    assert p.locator("#notice p").text_content() == data["notice"]
    if v == "box":
        assert p.locator("tbody tr").count() == 2
        assert (
            p.locator("tbody tr").first.locator("td").count()
            == len(e["observed"]["teams"][0]["line"]) + 3
        )
        assert p.locator(".facts dd").first.inner_text() == e["observed"]["plate"][1]
        assert p.locator(".facts dd").last.inner_text() == "Time unavailable"
    elif v == "lineups":
        assert p.locator("ol li b").all_text_contents() == [
            row[1] for t in e["observed"]["teams"] for row in t["order"]
        ]
    elif v == "form":
        assert p.locator(".streak").all_text_contents() == [h["form"] for h in e["history"]]
        assert p.locator(".cutoff").is_visible()
    else:
        txt = p.locator(".source").inner_text()
        assert (
            e["id"] in txt
            and data["sources"][str(e["season"])]["sha256"] in txt
            and revision in txt
        )


def visit(b, url, w, touch, all_games=False):
    p = b.new_page(
        viewport={"width": w, "height": 850},
        is_mobile=touch,
        has_touch=touch,
        timezone_id="Pacific/Honolulu",
        locale="en-US",
        service_workers="block",
    )
    p.set_default_timeout(5500)
    errors = []
    p.on("pageerror", lambda err: errors.append(str(err)))
    p.on(
        "request",
        lambda req: errors.append("External request") if req.url.split("#")[0] != url else None,
    )
    p.on("console", lambda msg: errors.append(msg.text[:180]) if msg.type == "error" else None)
    response = p.goto(url)
    assert response.status == 200 and response.body() == content
    e = data["events"][-1]
    check(p, e, "box")
    assert (
        "September 14, 2025" in p.title()
        and "Boston won 9–4" in p.locator(".schedule").inner_text()
    )
    if args.screens:
        p.screenshot(path=root / "evidence" / f"box-{w}.png", full_page=True)
    assert "26 regular-season meetings" in p.locator(".scope").inner_text()
    assert "Full season" in p.locator(".schedule").inner_text()
    assert p.locator("#notice p").is_visible()
    # First Tab and Enter bypass all fixtures. The second shortcut reaches the season.
    p.keyboard.press("Tab")
    assert p.locator('.skip[href="#views"]').evaluate("x=>x===document.activeElement")
    p.keyboard.press("Enter")
    assert p.locator("#views [aria-current]").evaluate("x=>x===document.activeElement")
    p.reload()
    p.keyboard.press("Tab")
    p.keyboard.press("Tab")
    assert p.locator('.skip[href="#content"]').evaluate("x=>x===document.activeElement")
    p.keyboard.press("Enter")
    p.keyboard.press("Tab")
    assert p.locator('[data-focus="year-2024"]').evaluate("x=>x===document.activeElement")
    p.keyboard.press("Enter")
    p.locator('[data-focus="year-2024"][aria-current]').wait_for()
    check(p, data["events"][12], "box")
    assert "New York won 7–6" in p.locator(".schedule").inner_text()
    assert p.locator('[data-focus="year-2024"]').evaluate("x=>x===document.activeElement")

    def activate(obj):
        obj.tap() if touch else obj.click()

    if touch:
        activate(p.locator('[data-focus="Earlier"]'))
        p.locator(
            '.meet[aria-current][data-focus="game-' + data["events"][11]["id"] + '"]'
        ).wait_for(state="attached")
        activate(p.locator('[data-focus="Later"]'))
        p.locator(
            '.meet[aria-current][data-focus="game-' + data["events"][12]["id"] + '"]'
        ).wait_for(state="attached")
    chosen = data["events"][3]
    if touch:
        p.select_option("#choose", "#" + chosen["id"] + "/box")
    else:
        activate(p.locator('[data-focus="game-' + chosen["id"] + '"]'))
    p.locator('.meet[aria-current][data-focus="game-' + chosen["id"] + '"]').wait_for(
        state="attached"
    )
    check(p, chosen, "box")
    assert "10 innings" in p.locator("#detail").inner_text()
    if all_games:
        p.evaluate(args.axe.read_text(encoding="utf-8"))
    for v in ["box", "lineups", "form", "sources"]:
        if v != "box":
            p.locator('[data-focus="' + v + '"]').focus()
            p.keyboard.press("Enter")
            p.locator('#views [data-focus="' + v + '"][aria-current]').wait_for()
            assert p.locator('[data-focus="' + v + '"]').evaluate("x=>x===document.activeElement")
        check(p, chosen, v)
        if all_games:
            if args.screens and v == "form":
                p.screenshot(path=root / "evidence" / f"prior-{w}.png", full_page=True)
            issues = p.evaluate(
                "async()=> (await axe.run()).violations.map(x=>[x.id,x.nodes[0].target])"
            )
            assert not issues, issues
    # An outbound link disappears on Back. Put focus on the newly active control.
    p.keyboard.press("Tab")
    assert p.locator(".source a").evaluate("x=>x===document.activeElement")
    p.go_back()
    check(p, chosen, "form")
    assert p.locator('#views [data-focus="form"]').evaluate("x=>x===document.activeElement")
    p.go_forward()
    check(p, chosen, "sources")
    assert p.locator('#views [data-focus="sources"]').evaluate("x=>x===document.activeElement")
    p.reload()
    check(p, chosen, "sources")
    p.go_back()
    check(p, chosen, "form")
    p.go_forward()
    check(p, chosen, "sources")
    activate(p.locator(".credit-link"))
    assert p.locator("#notice").evaluate("x=>x===document.activeElement")
    if all_games:
        # Check every hash on the same locally served document.
        for item in data["events"]:
            for v in ("box", "lineups", "form", "sources"):
                p.evaluate("(hash)=>location.hash=hash", item["id"] + "/" + v)
                check(p, item, v)
        for bad in [
            "MLB:2026:R:20250914:BOS:NYA:0/box",
            chosen["id"] + "/missing",
            chosen["id"] + "/box/extra",
            "<invalid>",
        ]:
            p.evaluate("(hash)=>location.hash=hash", bad)
            p.locator("#error").wait_for()
            assert not p.locator("#game").is_visible() and p.locator(".tally").count() == 0
        activate(p.locator("#error a"))
        check(p, e, "box")
    assert not errors, errors
    print(
        w,
        "touch" if touch else "keyboard/mouse",
        "/mlb_predictor/" if url.endswith("/mlb_predictor/") else "/",
        "offline navigation, keyboard, history, hash refresh, fingerprint, no external requests or browser errors passed",
        "104 views + 4 invalid + 4 axe scans passed" if all_games else "",
    )
    p.close()


with ThreadingHTTPServer(("127.0.0.1", 0), Local) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        origin = "http://127.0.0.1:" + str(server.server_port)
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=args.chromium)
            print("Chromium", b.version)
            for i, path in enumerate(("/", "/mlb_predictor/")):
                visit(b, origin + path, 1280, False, i == 1)
                visit(b, origin + path, 320 if i == 0 else 390, True, i == 1)
            b.close()
    finally:
        server.shutdown()
