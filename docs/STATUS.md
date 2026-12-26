# Validation and release status

**Local historical archive only.** The app covers the 26 Yankees–Red Sox regular-season meetings in 2024 and 2025. It does not provide a league schedule, forecasts or a deployed service.

> The information used here was obtained free of charge from and is copyrighted by Retrosheet.  Interested parties may contact Retrosheet at "www.retrosheet.org".

## What the checks establish

The single self-contained file in `site/` is the only publication candidate. The offline tests compare the page with its template, JavaScript, styles and project emblem. They verify the release fingerprint and the nine independent reference digests for game IDs, box scores, staff, batting orders, historical records, innings, venues, batting statistics and lineup overlap. The Sources panel displays a SHA-256 fingerprint computed with the revision field set to the placeholder `REVISION_SHA256`. The verification command separately prints the SHA-256 of the final HTML.

The pull request check uses one standard Linux runner to verify the exact public head with no token permissions. It runs syntax and offline checks only. It does not retrieve baseball data, save caches, upload artifacts or publish the site. No automatic deployment is configured.

## Reproduce from the original logs

Use Python 3.11 or later. Supply the two private working copies of `gl2024.zip` and `gl2025.zip` in an untracked `cache/` directory. Obtain them from the publisher links in [Sources](SOURCES.md) and compare with the exact manifest hashes. The builder refuses a changed snapshot. If the publisher revises a file, review the changes and update the manifest and reference checks together before using it. No automated download is required.

```sh
MLB_CACHE=cache python3 -m unittest -v
python3 archive.py --cache cache --out replay.html
python3 checks/verify.py replay.html
cmp site/index.html replay.html
```

Use a new output path for each intentional replay. Keep source ZIPs and diagnostic files outside the publication directory.

## Browser checks

The optional local test needs Python Playwright, Chromium and an axe-core script. The review environment used Playwright 1.62.0, Chromium 156 and axe-core 4.11.4. Set both paths to your local installations.

```sh
python3 checks/visitor.py --chromium /path/to/chromium --axe /path/to/axe.min.js
```

It exercises root and project paths in fresh browser contexts. On the project path it also visits all 26 games across all four views on desktop and mobile, checks invalid fragments and scans a representative game for accessibility. Automated checks cannot replace assistive-technology testing.

## Manual release gate

1. Require a separate maintainer decision for publication. Check current [source terms](SOURCES.md), the exact revision, scope, hosted check results, resource limits and rollback. Keep the Website field empty while the site is unavailable.
2. Test the proposed release commit with the source, browser and keyboard checks. If merging changes the commit ID, confirm the resulting tree and rerun the release checks on that commit. Record the tested commit, internal fingerprint, byte count and final HTML SHA-256. Stop for any mismatch or unreviewed output.
3. Only after explicit approval use a separately reviewed Pages publication method. Publish only the verified `site/index.html` at the project path. Preserve the previous known-good artifact or, for a first release, plan to withdraw the site and restore documentation-only links. Changing GitHub permissions or enabling deployment requires separate review.
4. Verify the signed-out HTTPS response and served bytes before adding a live link. Check the credit, both seasons, scores, sources, deep links, refresh, keyboard and mobile navigation. Update About and README to the verified canonical URL and test both paths again, starting at the portfolio if listed. Correct stale links without redeploying a matching artifact. Keep publication open until these checks pass.
