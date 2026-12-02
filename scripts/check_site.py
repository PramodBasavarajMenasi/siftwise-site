"""Static checks on site/ and a secret scan of the repo.

- Links: every #fragment and aria reference resolves; every local file exists; external links
  are https with rel="noopener noreferrer"; links into the siftwise repo point at headings that
  exist (checked against the siftwise checkout). With --online, every external URL is fetched.
- Security: a Content-Security-Policy and referrer <meta> on every page; no inline scripts,
  <style> elements, style attributes, event-handler attributes or javascript: URLs.
- Weight: what one visit downloads in each theme, and site/ in total (limit 1 MB).
- Images: PNGs keep only image chunks (no EXIF, text or time).
- Secrets: no tokens, private keys, IP addresses, local paths or a plain-text email address in
  the repo (design/ excepted: it is never committed or deployed).

Usage: python scripts/check_site.py [--online]
Exit 1 on any failure. Standard library only.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from _page import ROOT, SITE, Page, siftwise_dir

LIMIT = 1_000_000
REPO = "https://github.com/PramodBasavarajMenasi/siftwise"
BASE_PATH = "/siftwise-site/"
SCAN_DIRS = ["site", "scripts", ".github"]
SCAN_FILES = ["README.md", ".gitignore", "SECURITY-REVIEW.md", "SEO.md"]
SECRET_PATTERNS = [
    (r"\bsw_[A-Za-z0-9_-]{20,}", "siftwise token"),
    (r"\bgh[pousr]_[A-Za-z0-9]{20,}", "GitHub token"),
    (r"\bgithub_pat_[A-Za-z0-9_]{20,}", "GitHub token"),
    (r"\bglpat-[A-Za-z0-9_-]{20,}", "GitLab token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "IP address"),
    (r"[A-Za-z]:\\\\?Users\\\\?", "local Windows path"),
    (r"/(?:home|Users)/[a-z][\w.-]+/", "local home path"),
    (r"[\w.+-]+@(?:gmail|outlook|hotmail|yahoo)\.com", "plain-text email address"),
]
# Allowed matches: (file suffix, text). 127.0.0.1 never appears; keep the list short and explained.
SECRET_ALLOW = [
    ("scripts/check_site.py", None),   # this file holds the patterns themselves
]


def slug(heading):
    """GitHub's heading anchor: lower case, punctuation dropped (not - or _), spaces to -."""
    h = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return h.replace(" ", "-")


def anchors_of(path):
    out, fence = set(), False
    for line in open(path, encoding="utf-8"):
        if line.startswith("```"):
            fence = not fence
            continue
        if not fence and re.match(r"#{1,6} ", line):
            out.add(slug(re.sub(r"^#+ ", "", line.rstrip("\n"))))
    return out


def main(online):
    bad = []
    pages = {f: Page(os.path.join(SITE, f)) for f in ("index.html", "404.html")}
    externals = {}

    for name, page in pages.items():
        ids = [a["id"] for _, a, _ in page.elements if "id" in a]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            bad.append(f"{name}: duplicate ids {sorted(dup)}")
        idset = set(ids)
        metas = {a.get("http-equiv", a.get("name", "")).lower(): a.get("content", "")
                 for t, a, _ in page.elements if t == "meta"}
        csp = metas.get("content-security-policy", "")
        for need in ("default-src 'self'", "script-src 'self'", "img-src 'self' data:", "object-src 'none'", "base-uri 'none'"):
            if need not in csp:
                bad.append(f"{name}: CSP lacks {need!r}")
        if "unsafe-inline" in csp or "unsafe-eval" in csp:
            bad.append(f"{name}: CSP allows unsafe-inline or unsafe-eval")
        if metas.get("referrer") != "strict-origin-when-cross-origin":
            bad.append(f"{name}: referrer meta missing or different")

        for tag, a, line in page.elements:
            where = f"{name}:{line}"
            if tag == "style":
                bad.append(f"{where}: <style> element (blocked by the CSP)")
            if "style" in a:
                bad.append(f"{where}: style attribute (blocked by the CSP)")
            for k in a:
                if k.startswith("on"):
                    bad.append(f"{where}: event-handler attribute {k}")
            for k in ("aria-controls", "aria-labelledby", "aria-describedby", "for"):
                for ref in a.get(k, "").split():
                    if ref not in idset:
                        bad.append(f"{where}: {k}={ref!r} has no element")
            if tag == "script" and "src" not in a and a.get("type") != "application/ld+json":
                bad.append(f"{where}: inline <script> (only JSON-LD data blocks are allowed)")
            for k in ("href", "src"):
                url = a.get(k)
                if not url:
                    continue
                if url.lower().startswith("javascript:"):
                    bad.append(f"{where}: javascript: URL")
                elif url.startswith("#"):
                    if url != "#" and url[1:] not in idset:
                        bad.append(f"{where}: {url} has no element")
                elif url.startswith("mailto:"):
                    pass
                elif url.startswith("http://"):
                    bad.append(f"{where}: plain http link {url}")
                elif url.startswith("https://"):
                    if tag == "a" and not url.startswith("https://pramodbasavarajmenasi.github.io/"):
                        rel = set(a.get("rel", "").split())
                        if not {"noopener", "noreferrer"} <= rel:
                            bad.append(f"{where}: {url} lacks rel=\"noopener noreferrer\"")
                    externals.setdefault(url, f"{name}:{line}")
                else:
                    local = url[len(BASE_PATH):] if url.startswith(BASE_PATH) else url
                    if not os.path.isfile(os.path.join(SITE, local.split("#")[0])):
                        bad.append(f"{where}: missing file {url}")

    # JSON-LD data blocks must be valid JSON; the canonical URL, og:url and sitemap agree
    raw = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S):
        try:
            data = json.loads(block)
            print(f"JSON-LD: valid, @type {data.get('@type')}, version {data.get('softwareVersion')}")
        except ValueError as e:
            bad.append(f"index.html: JSON-LD doesn't parse: {e}")
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', raw).group(1)
    og = re.search(r'<meta property="og:url" content="([^"]+)"', raw)
    if not og or og.group(1) != canonical:
        bad.append("og:url differs from the canonical URL")
    # the share image: og:image points into this site, at a real PNG of the declared size
    ogi = re.search(r'<meta property="og:image" content="([^"]+)"', raw)
    if ogi:
        rel = ogi.group(1).replace(canonical, "")
        path = os.path.join(SITE, rel)
        if not os.path.isfile(path):
            bad.append(f"og:image {ogi.group(1)} has no file site/{rel}")
        else:
            import struct
            head = open(path, "rb").read(24)
            w, h = struct.unpack(">II", head[16:24])
            dw = re.search(r'og:image:width" content="(\d+)"', raw); dh = re.search(r'og:image:height" content="(\d+)"', raw)
            if not (dw and dh and (int(dw.group(1)), int(dh.group(1))) == (w, h)):
                bad.append(f"og:image is {w}x{h}, declared otherwise")
            if os.path.getsize(path) > 150_000:
                bad.append(f"og:image is {os.path.getsize(path)} bytes (over 150 KB)")
            if 'twitter:card" content="summary_large_image"' not in raw:
                bad.append("twitter:card is not summary_large_image")
            print(f"og:image: site/{rel}, {w}x{h}, {os.path.getsize(path) / 1000:.1f} KB")
    import xml.etree.ElementTree as ET
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    try:
        locs = ET.parse(os.path.join(SITE, "sitemap.xml")).getroot().findall("s:url", ns)
        if [u.findtext("s:loc", namespaces=ns) for u in locs] != [canonical]:
            bad.append("sitemap.xml must list exactly the canonical URL")
        for u in locs:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", u.findtext("s:lastmod", "", ns)):
                bad.append("sitemap.xml lastmod is not a YYYY-MM-DD date")
        print(f"sitemap.xml: well-formed, {len(locs)} URL = canonical")
    except (OSError, ET.ParseError) as e:
        bad.append(f"sitemap.xml: {e}")
    # llms.txt: its links are checked like the page's
    llms = open(os.path.join(SITE, "llms.txt"), encoding="utf-8").read()
    for url in re.findall(r"https://[^\s)>\]]+", llms):
        externals.setdefault(url.rstrip(".,"), "llms.txt")

    # links into the siftwise repo: the file or folder must exist in the checkout, and a
    # #fragment must be a heading of that file (README.md for links to the repo itself)
    sw = siftwise_dir()
    checked_frag = checked_path = 0
    for url in externals:
        if not url.startswith(REPO):
            continue
        path, _, frag = url.partition("#")
        rest = path[len(REPO):].strip("/")
        m = re.match(r"(?:blob|tree)/[^/]+/(.+)$", rest)
        if m:
            rel = m.group(1)
            checked_path += 1
            if not os.path.exists(os.path.join(sw, rel)):
                bad.append(f"{externals[url]}: siftwise has no {rel}")
                continue
        elif rest == "":
            rel = "README.md"
        else:
            continue  # releases, issues, packages: checked online
        if not frag or frag == "readme":
            continue
        checked_frag += 1
        if frag not in anchors_of(os.path.join(sw, rel)):
            bad.append(f"{externals[url]}: no heading #{frag} in siftwise {rel}")
    print(f"links: {len(externals)} external; {checked_path} siftwise paths and {checked_frag} #anchors checked against the checkout")

    # weight per theme: everything one visit downloads with the other theme's images hidden
    index = pages["index.html"]
    always, by_theme = set(), {"dark": set(), "light": set()}
    for tag, a, _ in index.elements:
        if tag in ("link", "script") and (a.get("src") or a.get("href", "")).split("/")[0] in ("css", "js", "img"):
            always.add(a.get("src") or a["href"])
    links = [(a.get("class", ""), a.get("href", "")) for t, a, _ in index.elements if t == "a"]
    for tag, a, _ in index.elements:
        if tag == "img":
            theme = next((c for c, h in links if h == a["src"]), "")
            for th in by_theme:
                if f"for-{'light' if th == 'dark' else 'dark'}" not in theme:
                    by_theme[th].add(a["src"])
    size = lambda f: os.path.getsize(os.path.join(SITE, f))
    for th, imgs in by_theme.items():
        total = size("index.html") + sum(size(f) for f in always | imgs)
        print(f"weight, {th} theme: {total / 1000:.0f} KB ({len(imgs)} images)")
        if total > LIMIT:
            bad.append(f"page weight {th} {total} > {LIMIT}")
    site_total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(SITE) for f in fs)
    print(f"site/ in total: {site_total / 1000:.0f} KB")
    if site_total > LIMIT:
        bad.append(f"site/ is {site_total} bytes > {LIMIT}")

    # PNG chunks
    sys.path.insert(0, os.path.dirname(__file__))
    import strip_png
    pngs = [os.path.join(d, f) for d, _, fs in os.walk(SITE) for f in fs if f.endswith(".png")]
    if strip_png.main(["--check"] + pngs):
        bad.append("a PNG has metadata chunks")
    print(f"images: {len(pngs)} PNGs, only image chunks")

    # secrets
    files = [os.path.join(ROOT, f) for f in SCAN_FILES if os.path.isfile(os.path.join(ROOT, f))]
    for d in SCAN_DIRS:
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            files += [os.path.join(dp, f) for f in fs if not f.endswith((".png", ".pyc"))]
    hits = 0
    for f in files:
        relf = os.path.relpath(f, ROOT).replace("\\", "/")
        if any(relf.endswith(s) and t is None for s, t in SECRET_ALLOW):
            continue
        text = open(f, encoding="utf-8", errors="replace").read()
        for pat, what in SECRET_PATTERNS:
            for m in re.finditer(pat, text):
                hits += 1
                bad.append(f"{relf}: {what}: {m.group(0)[:40]!r}")
    print(f"secret scan: {len(files)} files, {hits} findings")

    if online:
        failed = 0
        for url, where in sorted(externals.items()):
            req = urllib.request.Request(url.split("#")[0], headers={"User-Agent": "Mozilla/5.0 (compatible; link-check)"})
            for attempt in range(4):  # retry throttling and server errors: 2, 4, 8 s
                try:
                    with urllib.request.urlopen(req, timeout=20) as r:
                        status = r.status
                except urllib.error.HTTPError as e:
                    status = e.code
                except Exception as e:  # network errors
                    status = f"error {e.__class__.__name__}"
                if not (status == 429 or (isinstance(status, int) and status >= 500) or isinstance(status, str)):
                    break
                time.sleep(2 ** (attempt + 1))
            if url.startswith("https://pramodbasavarajmenasi.github.io/"):
                print(f"  note: {url} -> {status} (this site itself: fine before the first deploy)")
            elif status == 999 and "linkedin.com" in url:
                print(f"  warn: {url} answered 999 (LinkedIn refuses automated requests; check by hand)")
            elif status != 200:
                failed += 1
                bad.append(f"{where}: {url} -> {status}")
        print(f"online: {len(externals)} external URLs fetched, {failed} failed")

    for b in bad:
        print("FAIL:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main("--online" in sys.argv))
