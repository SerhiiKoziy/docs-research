#!/usr/bin/env python3
"""Render a Markdown report into a themed docs/ page.

Usage: python3 scripts/build_report.py reports/<title>.md docs/<folder>/index.html
Needs: pip install markdown pymdown-extensions
"""
import html
import re
import sys
from pathlib import Path

import markdown
import markdown.extensions.toc

PAGE = """<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — docs-research</title>
<script src="../assets/theme.js"></script>
<link rel="stylesheet" href="../assets/site.css">
</head>
<body>
<header class="top"><div class="top-inner">
  <a class="brand" href="../index.html">docs<span>-research</span></a>
  <nav class="top-links">
    <a href="../index.html">Усі дослідження</a>
    <a class="active" href="index.html">Звіт</a>
    <a href="strategy.html">Стратегія заявки</a>
    <a href="autonomo-roadmap.html">Autónomo + R&amp;D</a>
  </nav>
  <button class="theme-btn" type="button" aria-label="Змінити тему">◐ Тема</button>
</div></header>
<main class="page"><div class="layout">
<aside class="toc"><div class="t">Зміст</div>{toc}</aside>
<article>
<div class="kicker">Дослідження · {date}</div>
{body}
<p class="disclaimer">Звіт має інформаційний характер і не є юридичною чи податковою консультацією. Перед поданням звіряйте кожну вимогу з офіційними базами конкурсу та asesor fiscal.</p>
</article>
</div></main>
</body>
</html>
"""


LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")


def loosen_lists(text: str) -> str:
    """Python-Markdown needs a blank line before a list; GitHub-style reports often omit it."""
    out, in_fence, prev = [], False, ""
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        nested = re.match(r"^ {2,3}([-*+] .*)$", line)
        if not in_fence and nested:
            # GitHub nests at 2-3 spaces, Python-Markdown needs 4 and a blank line after a paragraph
            if prev.strip() and not LIST_ITEM.match(prev):
                out.append("")
            line = "    " + nested.group(1)
        if (not in_fence and LIST_ITEM.match(line) and not line.startswith((" ", "\t"))
                and prev.strip() and not LIST_ITEM.match(prev) and not prev.startswith((" ", "\t", "|", "<"))):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out) + "\n"


def main(src: str, dst: str) -> None:
    text = loosen_lists(Path(src).read_text(encoding="utf-8"))
    md = markdown.Markdown(extensions=["tables", "toc", "pymdownx.superfences", "sane_lists", "md_in_html"],
                           extension_configs={"toc": {"toc_depth": "2-2",
                                                      "slugify": markdown.extensions.toc.slugify_unicode}})
    body = md.convert(text)
    # wrap tables so they scroll on mobile
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    # open external links in a new tab
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = re.sub(r"<[^>]+>", "", m.group(1)) if m else Path(src).stem
    date = sys.argv[3] if len(sys.argv) > 3 else ""
    out = PAGE.format(title=html.escape(title), toc=md.toc.replace('<div class="toc">', "").rsplit("</div>", 1)[0],
                      body=body, date=html.escape(date))
    Path(dst).write_text(out, encoding="utf-8")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
