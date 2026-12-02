"""Refresh every <code data-readme="spec"> block in site/index.html from the siftwise README.

spec is comma-separated README line numbers or ranges (e.g. 710-713,768,719-736): the lines
are joined in that order, so a snippet can skip parts of a README block while every line it
shows is a README line. The text is HTML-escaped. Run it after changing a spec, or when the
README changes; check_snippets.py verifies the result.

Usage: python scripts/fill_snippets.py [--check]
       (siftwise checkout: $SIFTWISE_DIR or ../siftwise; --check changes nothing, exit 1 if stale)
Standard library only.
"""
import html
import os
import re
import sys

from _page import SITE, readme_lines, siftwise_dir

BLOCK = re.compile(r'(<code data-readme="([\d,-]+)">)(.*?)(</code>)', re.S)


def main(check):
    lines = open(os.path.join(siftwise_dir(), "README.md"), encoding="utf-8").read().split("\n")
    path = os.path.join(SITE, "index.html")
    page = open(path, encoding="utf-8").read()
    n = 0

    def fill(m):
        nonlocal n
        n += 1
        return m.group(1) + html.escape(readme_lines(lines, m.group(2)), quote=False) + m.group(4)

    new = BLOCK.sub(fill, page)
    if check:
        print(f"{n} blocks: {'up to date' if new == page else 'STALE'}")
        return 0 if new == page else 1
    if new != page:
        open(path, "w", encoding="utf-8", newline="\n").write(new)
    print(f"{n} blocks: {'updated' if new != page else 'already up to date'}")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
