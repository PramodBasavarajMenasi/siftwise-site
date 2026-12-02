"""Check that every code snippet on the page is the siftwise README's text.

- Each <code data-readme="spec"> block must equal the README lines its spec names, exactly.
- Every command in the hero terminal (without its "$ " prompt) and its output lines, and
  every inline install command, must appear in the README as written.
- Every snippet that names a siftwise action or template pins v0.4.0.

Usage: python scripts/check_snippets.py   (siftwise checkout: $SIFTWISE_DIR or ../siftwise)
Exit 1 on any failure. Standard library only.
"""
import os
import re
import sys

from _page import SITE, Page, readme_lines, siftwise_dir

INLINE = [
    "uv tool install --upgrade siftwise",
    "uv tool install --upgrade 'siftwise[mcp]'",
]


def main():
    readme = open(os.path.join(siftwise_dir(), "README.md"), encoding="utf-8").read()
    lines = readme.split("\n")
    page = Page(os.path.join(SITE, "index.html"))
    bad = 0

    for spec, text, line in page.readme_blocks:
        want = readme_lines(lines, spec)
        if text != want:
            bad += 1
            print(f"SNIPPET DIFFERS (page line {line}, README {spec})")
            for i, (a, b) in enumerate(zip(text.split("\n"), want.split("\n"))):
                if a != b:
                    print(f"  first difference, snippet line {i + 1}:\n    page:   {a!r}\n    README: {b!r}")
                    break
        refs = re.findall(r"siftwise(?:/actions/\w+@|/)(v\d+\.\d+\.\d+)", text)
        if any(r != "v0.4.0" for r in refs):
            bad += 1
            print(f"SNIPPET NOT PINNED TO v0.4.0 (page line {line}): {refs}")
    print(f"README blocks: {len(page.readme_blocks)} checked")

    terms = [p for p in page.pre_blocks if "term" in p[2]]
    checked = 0
    for text, line, _ in terms:
        for raw in text.split("\n"):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            s = s[2:] if s.startswith("$ ") else s
            checked += 1
            if s not in readme:
                bad += 1
                print(f"TERMINAL LINE NOT IN README (page line {line}): {s!r}")
    print(f"terminal lines: {checked} checked")

    html = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    for cmd in INLINE:
        if cmd not in readme:
            bad += 1
            print(f"INLINE COMMAND NOT IN README: {cmd!r}")
        if cmd.replace("'", "&#x27;") not in html and cmd not in html:
            bad += 1
            print(f"INLINE COMMAND NOT ON PAGE: {cmd!r}")
    print(f"inline commands: {len(INLINE)} checked")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
