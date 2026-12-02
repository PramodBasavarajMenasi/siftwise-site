# Search engines and AI assistants

Steps to get the siftwise page found, verified and indexed. This file is not deployed (only
`site/` is). Search consoles change their menus from time to time; the names below are
current as of December 2026.

Page: <https://pramodbasavarajmenasi.github.io/siftwise-site/>

## What the site already has

- `site/sitemap.xml`: the page's canonical URL and a `lastmod` date. Update the date when
  the page changes in a way worth re-crawling.
- `site/llms.txt`: a short Markdown summary for AI tools, linked from the footer.
  llms.txt is an emerging convention (<https://llmstxt.org/>), not a standard; tools that
  look for it usually look at the domain root, so it helps most when a tool or person is
  pointed at it.
- A JSON-LD `SoftwareApplication` (and `SoftwareSourceCode`) block in the page head, a
  canonical link, a meta description, and Open Graph and Twitter card tags. The page has no
  share image (`og:image`); a 1200×630 PNG in `site/img/` would add one to link previews.
- Commented-out placeholders for the Google and Bing verification tags, in the page head.

## robots.txt

Crawlers read `robots.txt` only at the domain root:
`https://pramodbasavarajmenasi.github.io/robots.txt`. A project site such as `siftwise-site`
can't serve that file; only a repository named `pramodbasavarajmenasi.github.io` (a user
site) could. Today that URL returns 404, and a missing robots.txt means **every crawler is
allowed**, search engines and AI crawlers alike. Nothing needs doing. If you ever create a
user site, either leave robots.txt out or keep it permissive (`User-agent: *` with
`Allow: /`), and you may add `Sitemap: https://pramodbasavarajmenasi.github.io/siftwise-site/sitemap.xml`.

## Google Search Console

1. Open <https://search.google.com/search-console> and sign in with your Google account.
2. **Add property** > **URL prefix** (not Domain: you don't control the `github.io` DNS) >
   enter `https://pramodbasavarajmenasi.github.io/siftwise-site/` exactly, with the
   trailing slash > **Continue**.
3. Under **Other verification methods**, choose **HTML tag** and copy only the `content`
   value from the tag Google shows.
4. In `site/index.html`, in the comment that starts "Search engine verification", paste the
   value in place of `PASTE-GOOGLE-CODE-HERE`, move that `<meta>` line out of the comment,
   commit and push. Wait for the Pages workflow to deploy.
5. Back in Search Console, click **Verify**. Keep the tag in the page: removing it un-verifies
   the property.
6. **Sitemaps** (left menu) > enter `sitemap.xml` (the full URL is
   `https://pramodbasavarajmenasi.github.io/siftwise-site/sitemap.xml`) > **Submit**. The
   status should turn to "Success" within a day or so.
7. **URL inspection** (top search bar) > paste the page URL > **Request indexing**. It can
   take from days to a few weeks to appear in results.

## Bing Webmaster Tools

1. Open <https://www.bing.com/webmasters> and sign in.
2. Easiest: **Import from Google Search Console** (after step 5 above). Bing imports the
   verified site and its sitemap; nothing else to verify.
3. Or add it by hand: **Add a site** > the page URL > verification **HTML Meta Tag** > paste
   the code in place of `PASTE-BING-CODE-HERE` in `site/index.html` (outside the comment, as
   for Google), deploy, **Verify**.
4. **Sitemaps** > **Submit sitemap** > the sitemap URL above.
5. **URL Inspection** > the page URL > **Request indexing**. Bing's index also feeds other
   search tools and assistants that use it.

## The siftwise repository's About box

On <https://github.com/PramodBasavarajMenasi/siftwise>, click the gear next to **About**:

- **Description:** "Self-hosted test selection and failure triage for agent-driven CI. Run
  only the tests your change needs, safely." (the README's own tagline)
- **Website:** `https://pramodbasavarajmenasi.github.io/siftwise-site/`
- **Topics:** `test-selection`, `test-impact-analysis`, `continuous-integration`, `ci`,
  `flaky-tests`, `github-actions`, `gitlab-ci`, `mcp`, `pytest`, `jest`, `go`, `java`,
  `kotlin`, `self-hosted`, `developer-tools`
- Tick **Releases** and **Packages** so the v0.4.0 release and the container image show.

A link from the repository (which search engines already crawl) to the page is the fastest
way for the page to be discovered, before any console submission.
