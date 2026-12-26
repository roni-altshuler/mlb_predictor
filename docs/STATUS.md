# Validation and release status

**[Diamond is available on GitHub Pages](https://roni-altshuler.github.io/mlb_predictor/).** It covers only the 26 Yankees–Red Sox regular-season meetings in 2024 and 2025. It provides historical results and prior form, with no live scores or forecasts.

> The information used here was obtained free of charge from and is copyrighted by Retrosheet.  Interested parties may contact Retrosheet at "www.retrosheet.org".

## Published release

On 26 December 2026, [workflow run 51980762953](https://github.com/roni-altshuler/mlb_predictor/actions/runs/51980762953) published [commit `2c8231b`](https://github.com/roni-altshuler/mlb_predictor/commit/2c8231ba8807f68070dc3f25f2ab656a1abc951a) as Pages deployment `8865923030`. Preparation, deployment and signed-out validation all passed.

The public URL returned HTTP 200 without a redirect. Its 82,625 bytes matched `site/index.html` at that commit. The HTML SHA-256 is `578ea7df28992dd7074c6c58676a0084c17aeef8ee3d8b56e039038b5f943b81`. The footer shows the fingerprint prefix `469bbc1e0c93`.

## What the checks establish

Only `site/index.html` is published. The offline tests compare the page with its template, JavaScript, styles and project emblem. They verify the release fingerprint and the nine independent reference digests for game IDs, box scores, staff, batting orders, historical records, innings, venues, batting statistics and lineup overlap. The Sources panel displays a SHA-256 fingerprint computed with the revision field set to the placeholder `REVISION_SHA256`. The verification command separately prints the SHA-256 of the final HTML.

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

The [Pages workflow](../.github/workflows/publish-archive.yml) runs only on manual dispatch. A push, pull request or merge cannot publish this site. Deployment defaults to off. Authorization to merge this workflow is separate from authorization to publish the archive.

### Before a release

1. Confirm the [source terms](SOURCES.md), approved scope, rollback owner and a maintainer available to withdraw the site. Verify GitHub Pages uses Actions, the canonical project URL and the existing `github-pages` environment is restricted to `main`. Respect any additional approvals. Stop if permissions, environment rules or settings need changes.
2. Check account-wide storage headroom and [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), including any shared artifact allowance. This public project uses standard Ubuntu runners and one Pages artifact retained for one day only when publishing. Check [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) and any active releases. Do not assume zero account usage from a repository-level count.
3. Test the exact merged `main` commit, including source replay, offline checks and browser paths. Confirm the PR verification and check that the merged site matches the reviewed bytes. Record the full commit SHA, site digest and internal fingerprint. Any changed page needs a separately reviewed digest update.

### Authorized operation

In Actions, choose **Publish historical archive** and **Run workflow** on `main`. Supply the exact tested 40-character `approved_sha`. With `deploy` unchecked, only preparation runs, with no artifact upload or publication. Check that preparation actually passed. A skipped job does not verify a release.

Only after explicit publication approval, start a fresh manual run for the same current commit with `deploy` checked. Reruns cannot deploy. Preparation reads public Git, verifies the approved revision and copies only the committed `site/index.html` to the artifact. Only the deploy job can request a Pages deployment and an OIDC token. It checks that the remote branch still points at the approved SHA before handing off the same run's artifact.

Require **prepare**, **deploy** and **validate** to have succeeded. Record the run, deployment ID and canonical URL. Validation checks the public HTTPS response without credentials or redirects and compares the complete HTML digest. A validation failure can occur after publication. Inspect the actual live state before deciding whether to withdraw. Do not deploy again just to retry a read.

### Visitor acceptance and withdrawal

- Keep the Website field empty while the site is unavailable. After byte verification, check both seasons, the Retrosheet credit, known scores and lineups, keyboard shortcuts, deep links, reload and browser history on desktop and mobile while signed out. Only then update About and the README through a reviewed change. Follow both links again, starting at the portfolio if listed. Fix stale links without redeploying a matching artifact.
- **First release.** There is no prior site to restore. Stop further dispatches and check for in-flight deployments first. With incident authorization, a maintainer can use **Settings → Pages → ⋯ → Unpublish site** beside the live URL. [Unpublishing](https://docs.github.com/en/pages/getting-started-with-github-pages/unpublishing-a-github-pages-site) preserves repository content and configuration. Verify withdrawal signed out and remove any advertised live links. A later deployment can republish the site.
- **Later releases.** Preserve the last known-good page and digest. To restore them, review a revert on `main`, test the new commit and repeat the approval procedure. Do not dispatch a stale SHA.
