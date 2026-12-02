# Security review: siftwise-site

Reviewed 2026-12-02, before the first commit. Scope: everything in the repo (`site/`,
`scripts/`, `.github/`, `README.md`, `LICENSE`, `.gitignore`). `design/` is ignored by git and never
published, so it is out of scope.

## Result

No high or medium findings. Three low and five informational items, below. Everything the
brief asked for is in place, with one platform limit (`frame-ancestors`).

## What was checked, and how

| Area | Check | Result |
|---|---|---|
| Static only | No `<form>`, `<iframe>`, `<object>`, `<base>`, meta refresh or `target=` in `site/`; JS has no `fetch`, XHR, WebSocket, `sendBeacon`, `postMessage`, cookies or `window.open` | none found |
| Third parties | Headless Edge loaded the page in dark and light at 1440 and 390 px and logged every request's host | only the site's own host |
| Content-Security-Policy | `<meta>` on both pages: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'` | `check_site.py` enforces it; the browser audit saw 0 violations |
| Inline code | No inline `<script>` code, `<style>`, `style=` or `on*=` attributes, no `javascript:` URLs (CSP blocks them anyway). The one inline `<script>` is a JSON-LD data block (`type="application/ld+json"`): browsers never execute it, so `script-src 'self'` doesn't apply; Chromium, WebKit and Firefox read it with 0 CSP violations | `check_site.py` allows only JSON-LD and checks it parses |
| JS sinks | No `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `new Function` or string timers; text is set with `textContent`. The two animations use the Web Animations API and a CSS class (no inline styles); the clipboard is written only on a click, with text already on the page | none |
| Storage | One `localStorage` key, `siftwise-theme` (`light` or `dark`), read and written inside try/catch; only those two values are applied | functional only; works without storage |
| Referrer | `<meta name="referrer" content="strict-origin-when-cross-origin">` on both pages | present |
| External links | 61 distinct URLs, all https, all fetched with 200 (LinkedIn answers bots with 999: checked by hand); every `<a>` to another site has `rel="noopener noreferrer"` (only the 404 page's link to this site has none); every link into the siftwise repo names a file and heading that exist | `check_site.py --online` |
| Secrets | Regex scan of every committed file: siftwise, GitHub, GitLab and AWS tokens, private keys, IP addresses, local paths, plain-text email | 0 findings; the scan was shown to catch a planted token, IP and path |
| Screenshots | All 5 checked by eye: no tokens, hostnames, IPs or local paths; where the dashboard header shows, it is a token's *label* ("admin token · write", "dashboard · read"), never a value. Sources: `v4-02-substrate-run-ranked-1440-light.png` (post-#85, 2026-11-20 22:10; cropped, and a full copy cut above the footer), `v4-23-rdflib-replay-overview-all-1440-light.png`, and the 0.4.0 run-verdicts shots taken on a scratch copy of the database | clean |
| Image metadata | Each PNG keeps only image chunks (no EXIF, text or time) | `strip_png.py --check` |
| Email | `mailto:` link and text are HTML-entity encoded; never in plain text in the repo | `check_site.py` |
| Dependencies | None at runtime; no build step; `scripts/` use only the Python standard library | none to update |
| Workflow | actionlint 1.7.12: clean. zizmor 1.33.1, pedantic persona, offline audits: no findings | clean |
| Action pins | Each SHA resolved from its release tag through the GitHub API (not copied from a listing): checkout v7.0.1, upload-pages-artifact v5.0.0, deploy-pages v5.0.1. upload-pages-artifact pins its own `actions/upload-artifact` by SHA | verified |

## The workflow (`.github/workflows/pages.yml`)

- Triggers: `push` to `main` and `workflow_dispatch`. No `pull_request` or `pull_request_target`.
- Permissions: `contents: read` at the top. The `check` job has `contents: read`; only the
  `deploy` job has `pages: write` and `id-token: write`, and it runs no repo code.
- No secrets. Both checkouts use `persist-credentials: false`. The second checkout reads three
  public siftwise files at a pinned commit (`09340f24af38e335d8af212b08b36e83a9aaeec1`, main on
  2026-12-02, byte-identical to the files the page was written from).
- `deploy` runs only if every check passes. Concurrency is `pages`, without cancelling a running
  deployment. Both jobs time out after 10 minutes.
- Dependabot proposes action updates weekly, after a 7-day cooldown.

## Findings

| # | Severity | Finding | Why it stays, or what to do |
|---|---|---|---|
| 1 | Low | **No `frame-ancestors`.** A `<meta>` CSP can't set it and GitHub Pages can't send headers, so other sites can frame the page. | The page has no forms, logins or actions: clickjacking gains nothing. Fixing it needs a host that sets headers (or a CDN in front). |
| 2 | Low | **The email address is public.** Entity encoding stops naive scrapers, not ones that decode HTML. | Accepted trade-off (see the end of this file). |
| 3 | Low | **No CI check fetches external links** (`check_site.py --online` is manual), so a link that breaks later goes unnoticed until someone runs it. | Run it before releases; LinkedIn answers bots with 999, so it is listed as a warning to check by hand. |
| 4 | Info | `img-src` allows `data:` (as the brief asked), but the page uses no data: URLs. | Could be narrowed to `'self'`. |
| 5 | Info | GitHub Pages logs visitors' IP addresses (GitHub's privacy statement applies). The page itself sets no cookies and loads no trackers. | Inherent to hosting on Pages. |
| 6 | Info | The siftwise README this page links to embeds a third-party visitor counter (`visitor-badge.laobi.icu`). | Not on this page; consider removing it from the siftwise README. |
| 7 | Info | `404.html` uses absolute `/siftwise-site/` paths, so it depends on the repo name. | Update it if the repo is renamed or moves to a custom domain. |
| 8 | Info | Review tools ran outside the repo, in a throwaway scratch folder: vnu.jar (SHA-1 checked), actionlint (SHA-256 checked), axe-core 4.14.1 (exact version, install scripts off), zizmor (latest from PyPI in a throwaway venv). | Nothing from them is committed. |

## Repository settings to turn on (step by step)

On github.com, in the `siftwise-site` repository:

1. **Pages from Actions:** Settings > Pages > Build and deployment > Source: **GitHub Actions**.
2. **Enforce HTTPS:** same page, tick **Enforce HTTPS** (it appears once the first deployment
   is live; `*.github.io` is also on the HSTS preload list).
3. **Restrict deployments to `main`:** Settings > Environments > `github-pages` (created by the
   first run) > Deployment branches and tags: **Selected branches and tags**, add `main` only.
4. **Secret scanning and push protection:** Settings > Code security > **Secret Protection**:
   enable it (free for public repositories), then **Push protection**: enable.
5. **Dependabot:** Settings > Code security > **Dependabot alerts**: enable, and
   **Dependabot security updates**: enable. (Version updates come from `.github/dependabot.yml`.)
6. **Protect `main`:** Settings > Rules > Rulesets > New branch ruleset: name `main`,
   enforcement **Active**, target **Include default branch**; turn on **Restrict deletions**,
   **Block force pushes** and **Require a pull request before merging** (with 0 approvals if
   you work alone: it still stops direct pushes). Optionally **Require status checks to pass**:
   `Check and build`.
7. **Actions:** Settings > Actions > General: **Allow ... actions and reusable workflows** limited
   to GitHub-authored actions (all this workflow uses), tick **Require actions to be pinned to a
   full-length commit SHA** where offered, and set **Workflow permissions** to **Read repository
   contents and packages permissions** (the workflow asks for more only where it needs it).
   Leave **Allow GitHub Actions to create and approve pull requests** off.
8. **First deploy:** Actions > Pages > **Run workflow** on `main` (or push to `main`), then open
   <https://pramodbasavarajmenasi.github.io/siftwise-site/>.

## The email trade-off

The address is written as HTML entities (`&#112;&#114;...`) in both the `mailto:` link and its
text, so it renders and works normally for people. Simple scrapers that regex the raw HTML miss
it. Scrapers that parse HTML (most modern ones) decode entities and get it anyway. Stronger
options are assembling it with JavaScript (stops more bots; no address without JavaScript) or
publishing no address and pointing to LinkedIn and GitHub. Whichever you choose, expect some spam
and keep a filter on that inbox.
