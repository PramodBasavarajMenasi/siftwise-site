"""Shared helpers for the check scripts: read a page into elements and visible text.
Standard library only."""
import html.parser
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def siftwise_dir():
    """The siftwise checkout to check against: $SIFTWISE_DIR, else ../siftwise."""
    return os.environ.get("SIFTWISE_DIR") or os.path.join(os.path.dirname(ROOT), "siftwise")


class Page(html.parser.HTMLParser):
    """Elements with their attributes and line, the visible text outside <pre>, <script>,
    <style> and <head>, and every <code data-readme> block."""

    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.elements = []          # (tag, attrs dict, line)
        self.text = []              # (text, line, enclosing classes)
        self.readme_blocks = []     # (spec, text, line)
        self.pre_blocks = []        # (text, line, classes)
        self._stack = []            # (tag, attrs)
        self._capture = None
        self._pre = None
        self.feed(open(path, encoding="utf-8").read())
        self.close()

    def _classes(self):
        out = []
        for _, a in self._stack:
            out.extend((a.get("class") or "").split())
        return out

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        self.elements.append((tag, a, self.getpos()[0]))
        if tag in VOID:
            return
        self._stack.append((tag, a))
        if tag == "code" and "data-readme" in a:
            self._capture = [a["data-readme"], [], self.getpos()[0]]
        if tag == "pre":
            self._pre = [[], self.getpos()[0], self._classes()]

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self._stack:
            t, _ = self._stack.pop()
            if t == tag:
                break
        if tag == "code" and self._capture:
            spec, parts, line = self._capture
            self.readme_blocks.append((spec, "".join(parts), line))
            self._capture = None
        if tag == "pre" and self._pre:
            parts, line, classes = self._pre
            self.pre_blocks.append(("".join(parts), line, classes))
            self._pre = None

    def handle_data(self, data):
        if self._capture:
            self._capture[1].append(data)
        if self._pre:
            self._pre[0].append(data)
        tags = [t for t, _ in self._stack]
        if any(t in ("pre", "script", "style", "head") for t in tags):
            return
        if data.strip():
            self.text.append((data, self.getpos()[0], self._classes()))

    def visible_text(self):
        return " ".join(t for t, _, _ in self.text)


def readme_lines(lines, spec):
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        a = int(a)
        b = int(b) if b else a
        out.extend(lines[a - 1:b])
    return "\n".join(out)


def norm(s):
    """Normalise dashes and spaces so 87.1–100% and 87.1-100% compare equal."""
    s = s.replace("–", "-").replace("—", "-").replace("−", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s)
