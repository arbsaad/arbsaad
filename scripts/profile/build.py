"""Build every profile SVG into assets/.

    python scripts/profile/build.py

Needs only the Python standard library and, for live data, GITHUB_TOKEN.
Also rewrites the Recent works row in README.md between its works markers, so the
cards always link to the three newest public repositories.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from data import load_calendar, load_works, stats  # noqa: E402
from pieces import chronicle, header, link_tile, work_card, work_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
START, END = "<!-- works:start -->", "<!-- works:end -->"
# The links row: icon and label. Their addresses are in README.md, where the links live.
LINKS = [("globe", "saad.services"), ("tiktok", "TikTok"), ("instagram", "Instagram"), ("substack", "Substack")]
# Private projects shown first in the Recent works row. Their repos are private, so the card links to saad.services.
PINNED = [{"name": "RallyVision", "url": "https://www.saad.services/", "description": "", "language": "Python",
           "topics": [], "updated": "2026-12-15"}]


def main() -> None:
    days, source = load_calendar()
    st = stats(days)
    print(f"calendar from {source}: {st.total} contributions, longest streak {st.longest}, current {st.current}")
    works, source = load_works()
    print(f"works from {source}: {', '.join(w['name'] for w in works)}")
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    pieces = {"header": header(), "chronicle": chronicle(days, st, works)}
    pieces |= {f"link-{i + 1}": link_tile(slug, label) for i, (slug, label) in enumerate(LINKS)}
    cards = (PINNED + works)[:3]
    pieces |= {f"work-{i + 1}": work_card(work, i) for i, work in enumerate(cards)}
    for name, scene in pieces.items():
        (ASSETS / f"{name}.svg").write_text(scene.render())
    write_works(cards)


def write_works(works: list[dict]) -> None:
    """Linked cards side by side with no space between them, so the row is one black band."""
    cards = []
    for i, work in enumerate(works, start=1):
        title, _, blurb, _ = work_text(work)
        alt = f"{title}: {blurb}".replace('"', "&quot;")
        cards.append(f'<a href="{work["url"]}"><img alt="{alt}" src="./assets/work-{i}.svg" width="33.3%"></a>')
    block = f"{START}\n" + "".join(cards) + f"<br>\n{END}"
    text = README.read_text()
    head, rest = text.split(START, 1)
    README.write_text(head + block + rest.split(END, 1)[1])


if __name__ == "__main__":
    main()
