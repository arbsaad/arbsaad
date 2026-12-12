"""Build every profile SVG into assets/, in a light and a dark version.

    python scripts/profile/build.py

Needs only the Python standard library and, for live data, GITHUB_TOKEN.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from data import load_calendar, stats  # noqa: E402
from pieces import chronicle, divider, header  # noqa: E402

ASSETS = Path(__file__).resolve().parents[2] / "assets"
DIVIDERS = {"": "divider", "Works": "divider-works", "Chronicle": "divider-chronicle"}


def main() -> None:
    days, source = load_calendar()
    st = stats(days)
    print(f"calendar from {source}: {st.total} contributions, longest streak {st.longest}, current {st.current}")
    ASSETS.mkdir(exist_ok=True)
    for theme in ("dark", "light"):
        (ASSETS / f"header-{theme}.svg").write_text(header(theme).render())
        (ASSETS / f"chronicle-{theme}.svg").write_text(chronicle(days, st, theme).render())
        for label, name in DIVIDERS.items():
            (ASSETS / f"{name}-{theme}.svg").write_text(divider(theme, label).render())


if __name__ == "__main__":
    main()
