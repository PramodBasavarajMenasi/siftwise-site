"""Check that the page's numbers come from siftwise's own evidence.

1. Every number in the page's visible text (code blocks excepted: check_snippets.py checks
   those) must appear in docs/eval-results.md or CHANGELOG.md, unless ALLOWED lists it with
   the README line it comes from.
2. Every claim in CLAIMS must appear on the page, and all of its parts must appear in the
   lines of the siftwise file it cites (whitespace and dashes normalised).

Usage: python scripts/check_facts.py   (siftwise checkout: $SIFTWISE_DIR or ../siftwise)
Exit 1 on any failure. Standard library only.
"""
import os
import re
import sys

from _page import SITE, Page, norm, siftwise_dir

# Numbers that are facts about the tool, not results, with their README source.
ALLOWED = {
    "2.0": "Apache-2.0, README 'License'",
    "17.9": "GitLab 17.9+ for include:integrity, README 'GitLab CI' setup step 1",
    "5": "about 5 minutes, README 'Quickstart'",
}

# (what, file, first line, last line, parts that must all be in those lines and on the page)
CLAIMS = [
    ("rdflib replay: failures caught", "eval", 237, 238, ["2,049 of 2,050", "39 failing PR runs", "140 of 141"]),
    ("rdflib replay: the miss was flaky", "eval", 239, 242, ["flaky"]),
    ("ktlint mutants, all", "eval", 1617, 1617, ["28 of 28", "87.9-100%"]),
    ("ktlint narrow selections", "eval", 1618, 1620, ["13 of 13", "77.2-100%", "#3268 6 of 165",
                                                      "#3312 5 of 167", "#3486 7 of 174",
                                                      "#3461 38 of 174", "#3429 136 of 174"]),
    ("ktlint history is one seeded run", "eval", 1590, 1594, ["one full run per base", "ONE full-suite run"]),
    ("substrate replay: selective and all", "eval", 603, 607, ["38 / 39", "2,043 / 2,044"]),
    ("substrate: 72 failing PR runs", "eval", 543, 543, ["72 failing PR runs"]),
    ("substrate: rules for e2e and functional suites", "eval", 546, 551, ["e2e", "functionaltest"]),
    ("triage precision", "eval", 759, 760, ["319 / 319", "2,092 / 2,092"]),
    ("triage: regressions called flaky", "eval", 676, 676, ["0 on rdflib, 5 on substrate"]),
    ("Cirq savings", "eval", 467, 470, ["132 PRs", "37.9%", "79.8%", "20.2%"]),
    ("Cirq has nine packages", "eval", 12, 12, ["nine packages"]),
    ("siftwise on itself", "eval", 1294, 1295, ["14.7% of 23.0 minutes over the 32 runs", "none"]),
    ("rdflib main replay savings", "eval", 402, 405, ["19 commits", "0.6%"]),
    ("rdflib runs about 99%", "eval", 247, 249, ["about 99%"]),
    ("mutation: rdflib", "eval", 1423, 1423, ["26 of 26", "87.1-100%"]),
    ("mutation: Cirq", "eval", 1424, 1424, ["63 of 63", "94.3-100%"]),
    ("mutation: mobx", "eval", 1425, 1425, ["40 of 40", "91.2-100%"]),
    ("mutation: ktlint", "eval", 1426, 1426, ["28 of 28", "87.9-100%"]),
    ("mutation: moshi, partial", "eval", 1427, 1427, ["15 of 15", "79.6-100%", "partial"]),
    ("/select speed", "eval", 252, 252, ["0.3-1.4 s"]),
    ("rdflib known tests", "eval", 8, 9, ["about 18,000 known tests"]),
    ("release", "changelog", 9, 9, ["0.4.0"]),
]
# How each claim reads on the page (normalised), when it differs from the source wording.
ON_PAGE = {
    "#3268 6 of 165": "6 of 165", "#3312 5 of 167": "5 of 167", "#3486 7 of 174": "7 of 174",
    "#3461 38 of 174": "38 of 174", "#3429 136 of 174": "136 of 174",
    "38 / 39": "38/39", "2,043 / 2,044": "2,043 of 2,044", "319 / 319": "319/319",
    "2,092 / 2,092": "2,092 of 2,092", "132 PRs": "132 merged PRs", "nine packages": "9-package",
    "14.7% of 23.0 minutes over the 32 runs": "of 23.0 minutes of test time, over 32 shadow runs",
    "none": "No failures yet", "19 commits": "19 main commits", "one full run per base": "one seeded full run",
    "ONE full-suite run": "at its base", "e2e": "e2e", "functionaltest": "functional suites",
    "0.3-1.4 s": "0.3-1.4 s", "26 of 26": "26 of 26", "flaky": "flaky test",
    "0 on rdflib, 5 on substrate": "0 on rdflib, 5 on substrate",
}

NUM = re.compile(r"(?<![\w.])v?\d[\d,]*(?:\.\d+)*(?:\s?-\s?\d[\d,]*(?:\.\d+)?)?%?")


def main():
    sw = siftwise_dir()
    docs = {
        "eval": open(os.path.join(sw, "docs", "eval-results.md"), encoding="utf-8").read().split("\n"),
        "changelog": open(os.path.join(sw, "CHANGELOG.md"), encoding="utf-8").read().split("\n"),
    }
    evidence = norm("\n".join(docs["eval"]) + "\n" + "\n".join(docs["changelog"]))
    page = Page(os.path.join(SITE, "index.html"))
    text = norm(page.visible_text())
    failures = 0

    # 1. every number
    seen = {}
    for m in NUM.finditer(text):
        tok = m.group(0).lstrip("v").rstrip(",")
        tok = re.sub(r"\s?-\s?", "-", tok)
        seen.setdefault(tok, text[max(0, m.start() - 40):m.end() + 20])
    for tok, ctx in sorted(seen.items()):
        if tok in ALLOWED:
            continue
        pat = r"(?<![\d.,])" + re.escape(tok).replace(r"\-", r"\s?-\s?") + r"(?![\d])"
        if not re.search(pat, evidence):
            failures += 1
            print(f"NUMBER NOT IN EVIDENCE: {tok!r}  ...{ctx}...")
    print(f"numbers: {len(seen)} distinct in the page's text, {len(seen) - failures} found "
          f"in eval-results.md or CHANGELOG.md or allowed with a README source")

    # the head's meta content (description, Open Graph, Twitter, image alt): the same rule
    head = open(os.path.join(SITE, "index.html"), encoding="utf-8").read().split("</head>")[0]
    metas = " ".join(re.findall(r'<meta (?:name|property)="(?:description|og:[^"]+|twitter:[^"]+)" content="([^"]+)"', head))
    meta_text = norm(re.sub(r"https?://\S+", " ", metas))
    meta_bad = 0
    for m in NUM.finditer(meta_text):
        tok = re.sub(r"\s?-\s?", "-", m.group(0).lstrip("v").rstrip(",."))
        pat = r"(?<![\d.,])" + re.escape(tok).replace(r"\-", r"\s?-\s?") + r"(?![\d])"
        if tok not in ALLOWED and tok not in ("1200", "630") and not re.search(pat, evidence):
            meta_bad += 1
            print(f"NUMBER IN META NOT IN EVIDENCE: {tok!r}")
    failures += meta_bad
    print(f"meta tags: numbers checked, {meta_bad} problems (1200 and 630 are the image size)")

    # llms.txt: the same rule for its numbers (URLs and `code` spans left out)
    llms = open(os.path.join(SITE, "llms.txt"), encoding="utf-8").read()
    llms_text = norm(re.sub(r"https?://\S+|`[^`]*`|ghcr\.io/\S+", " ", llms))
    llms_seen, llms_bad = set(), 0
    for m in NUM.finditer(llms_text):
        tok = re.sub(r"\s?-\s?", "-", m.group(0).lstrip("v").rstrip(","))
        llms_seen.add(tok)
        pat = r"(?<![\d.,])" + re.escape(tok).replace(r"\-", r"\s?-\s?") + r"(?![\d])"
        if tok not in ALLOWED and not re.search(pat, evidence):
            llms_bad += 1
            print(f"NUMBER IN llms.txt NOT IN EVIDENCE: {tok!r}")
    failures += llms_bad
    print(f"llms.txt: {len(llms_seen)} distinct numbers, {len(llms_seen) - llms_bad} found in the evidence or allowed")

    # 2. the claims
    bad_claims = 0
    for what, doc, a, b, parts in CLAIMS:
        lines = norm(" ".join(docs[doc][a - 1:b]))
        for p in parts:
            if norm(p) not in lines:
                bad_claims += 1
                print(f"CLAIM NOT IN SOURCE: {what}: {p!r} not in {doc} lines {a}-{b}")
            shown = norm(ON_PAGE.get(p, p))
            # numbers split over elements ("38" + "/39") read with a space: compare without spaces
            if shown.replace(" ", "") not in text.replace(" ", ""):
                bad_claims += 1
                print(f"CLAIM NOT ON PAGE: {what}: {shown!r}")
    print(f"claims: {len(CLAIMS)} checked against their cited lines, {bad_claims} problems")
    return 1 if failures or bad_claims else 0


if __name__ == "__main__":
    sys.exit(main())
