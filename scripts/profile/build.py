"""Build every profile SVG into assets/, in a light and a dark version.

    python scripts/profile/build.py

Needs only the Python standard library and, for live data, GITHUB_TOKEN.
Also rewrites the Works grid in README.md between its works markers, so the
cards always link to the three newest public repositories.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from data import load_calendar, load_works, stats  # noqa: E402
from pieces import chronicle, divider, header, work_card, work_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
START, END = "<!-- works:start -->", "<!-- works:end -->"
DIVIDERS = {"": "divider", "Works": "divider-works", "Chronicle": "divider-chronicle"}


def main() -> None:
    days, source = load_calendar()
    st = stats(days)
    print(f"calendar from {source}: {st.total} contributions, longest streak {st.longest}, current {st.current}")
    works, source = load_works()
    print(f"works from {source}: {', '.join(w['name'] for w in works)}")
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("work-*.svg"):
        old.unlink()
    for theme in ("dark", "light"):
        for i, work in enumerate(works):
            (ASSETS / f"work-{i + 1}-{theme}.svg").write_text(work_card(work, i, theme).render())
        (ASSETS / f"header-{theme}.svg").write_text(header(theme).render())
        (ASSETS / f"chronicle-{theme}.svg").write_text(chronicle(days, st, theme).render())
        for label, name in DIVIDERS.items():
            (ASSETS / f"{name}-{theme}.svg").write_text(divider(theme, label).render())

    write_works(works)


def write_works(works: list[dict]) -> None:
    """Linked cards side by side, each a light and a dark picture. No space between them,
    so the row runs the full width like the panels above and below it."""
    cards = []
    for i, work in enumerate(works, start=1):
        title, _, blurb, _ = work_text(work)
        alt = f"{title}: {blurb}".replace('"', "&quot;")
        cards.append(
            f'<a href="{work["url"]}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/work-{i}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/work-{i}-light.svg">'
            f'<img alt="{alt}" src="./assets/work-{i}-dark.svg" width="33.3%"></picture></a>'
        )
    block = f'{START}\n<p align="center">\n' + "".join(cards) + f"\n</p>\n{END}"
    text = README.read_text()
    head, rest = text.split(START, 1)
    README.write_text(head + block + rest.split(END, 1)[1])


if __name__ == "__main__":
    main()
