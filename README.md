# docs-research

Статичний сайт з дослідженнями (GitHub Pages, гілка `develop`, папка `/docs`).

- `docs/` — опублікований сайт (`index.html` — хаб, по папці на дослідження).
- `research_notes/<тема>/` — сирі нотатки досліджень з джерелами.
- `reports/<тема>.md` — підсумковий звіт у Markdown; `scripts/build_report.py` (pip install markdown pymdown-extensions) рендерить його в `docs/<папка>/index.html`.
