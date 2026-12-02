# siftwise-site

The one-page showcase for [siftwise](https://github.com/PramodBasavarajMenasi/siftwise),
published at <https://pramodbasavarajmenasi.github.io/siftwise-site/>.

A static page: no backend, no forms, no cookies, no analytics, nothing loaded from another
site. No build step and no runtime dependencies. `site/` is exactly what gets published.

## Layout

```
site/                  the published page
  index.html           the page (snippets filled in from the siftwise README; see below)
  404.html             GitHub Pages' not-found page
  css/site.css         dark first; light from the system setting or the toggle
  js/theme.js          applies the remembered theme before the page paints
  js/site.js           theme toggle, integration tabs, copy buttons, the sieve bars
  img/                 favicon, dashboard screenshots (metadata stripped)
  sitemap.xml          the canonical URL, for search engines
  llms.txt             a short summary for AI tools (an emerging convention)
scripts/               dev and CI checks, Python standard library only; never published
.github/workflows/pages.yml   checks, then deploys site/ to Pages
.github/dependabot.yml        keeps the pinned actions current
SECURITY-REVIEW.md     the security review of this repo
SEO.md                 search console steps, robots.txt, the repo's About box
```

`design/` holds mockups and review screenshots. It is in `.gitignore`: never committed or
published.

## Facts come from siftwise

Every number on the page must appear in siftwise's `docs/eval-results.md` or `CHANGELOG.md`,
and every code snippet must be the siftwise README's text. CI checks both before each deploy,
against siftwise's docs at a pinned commit (`ref:` in `pages.yml`).

```sh
python scripts/check_facts.py      # numbers and headline claims vs eval-results.md / CHANGELOG.md
python scripts/check_snippets.py   # code blocks vs the README lines they name
python scripts/check_site.py       # links, CSP, markup, weight, image metadata, secrets
python scripts/check_site.py --online   # also fetches every external link
```

They read the siftwise checkout from `$SIFTWISE_DIR`, else `../siftwise`.

**Changing a snippet:** each code block is `<code data-readme="710-713,768,...">`: README line
numbers, joined in order. Change the spec, then run `python scripts/fill_snippets.py`, which
refreshes every block's text from the README in place (`--check` only reports stale blocks).

**When siftwise's docs change:** update the page (and line specs, if README lines moved), run
`fill_snippets.py` and the three checks, then update the siftwise `ref:` in `pages.yml`.

**Screenshots:** crop, then `python scripts/strip_png.py site/img/*.png` (keeps only the image
chunks). `check_site.py` fails on any PNG with metadata.

## Security notes

- The Content-Security-Policy is a `<meta>` tag, because GitHub Pages can't set headers. A
  `<meta>` CSP can't carry `frame-ancestors`, so the page can be framed by other sites. It has
  no forms or actions worth clickjacking.
- The email address is HTML-entity encoded: it stops simple scrapers, not ones that decode HTML.
- The workflow pins every action to a full commit SHA, uses no secrets, runs only on pushes to
  `main` and by hand, and grants `pages: write` and `id-token: write` to the deploy job only.

See [SECURITY-REVIEW.md](SECURITY-REVIEW.md) for the full review and the repository settings.

## License

Apache-2.0, like siftwise: see [LICENSE](LICENSE).
