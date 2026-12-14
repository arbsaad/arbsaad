"""Small SVG toolkit: the OLED palette and text set in Inter, the saad.services font.

Inter is embedded as base64 so it renders inside GitHub's image proxy, which
loads no web fonts. The terminal text uses the viewer's own monospace font:
its columns are placed one by one, so the face's widths do not matter.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

FONT_DIR = Path(__file__).parent / "fonts"
INTER = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
STACKS = {"label": INTER, "body": INTER, "mono": "ui-monospace, Menlo, Consolas, 'DejaVu Sans Mono', monospace"}

METRICS = json.loads((FONT_DIR / "metrics.json").read_text())["label"]  # Inter advance widths per character, in em

# Black first, white text, dark green for highlights. ART and GRID run darkest to brightest.
C = {
    "bg": "#000000", "ink": "#f2f2f2", "muted": "#8a8a8a", "dim": "#3a3a3a",
    "green": "#1f8f4a", "green_hi": "#3ddc7a",
    "art": ("#06210f", "#0b3a1b", "#0f5226", "#156b31", "#1f8f4a", "#2bb35e"),
    "grid": ("#0d0d0d", "#0b3a1b", "#11602c", "#1a8f42", "#2bc45f"),
}


def measure(s: str, font: str = "label", size: float = 11, spacing: float | None = None) -> float:
    """Width of a line as text() draws it, from Inter's own advance widths."""
    if font == "label":
        s = s.upper()
    ls = spacing if spacing is not None else (0.14 * size if font == "label" else 0)
    return sum(METRICS.get(ch, 0.55) * size + ls for ch in s) - (ls if s else 0)


def wrap(s: str, width: float, font: str, size: float, max_lines: int) -> list[str]:
    """Greedy word wrap; the last allowed line ends in an ellipsis if text is left over."""
    lines: list[str] = []
    words = s.split()
    while words and len(lines) < max_lines:
        line = words.pop(0)
        while words and measure(f"{line} {words[0]}", font, size, 0) <= width:
            line = f"{line} {words.pop(0)}"
        lines.append(line)
    if words:
        last = lines[-1]
        while last and measure(last + "…", font, size, 0) > width:
            last = last.rsplit(" ", 1)[0] if " " in last else last[:-1]
        lines[-1] = last.rstrip(",.;:") + "…"
    return lines


def f(x: float) -> str:
    """Compact number formatting for coordinates."""
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


@dataclass
class Scene:
    width: float
    height: float
    title: str = ""
    defs: list[str] = field(default_factory=list)
    body: list[str] = field(default_factory=list)
    inter: bool = False

    def add(self, s: str) -> None:
        self.body.append(s)

    def text(self, x: float, y: float, s: str, *, font: str = "body", size: float = 11, fill: str | None = None,
             anchor: str = "start", spacing: float | None = None, weight: int = 400) -> str:
        """Labels are Inter capitals with open tracking; body is plain Inter; mono is the viewer's terminal face."""
        self.inter |= font != "mono"
        if font == "label":
            s = s.upper()
        ls = spacing if spacing is not None else (0.14 * size if font == "label" else 0)
        return (f'<text x="{f(x)}" y="{f(y)}" font-family="{STACKS[font]}" font-size="{f(size)}" font-weight="{weight}" '
                f'letter-spacing="{f(ls)}" text-anchor="{anchor}" fill="{fill or C["ink"]}" xml:space="preserve">{escape(s)}</text>')

    def render(self) -> str:
        face = ("@font-face{font-family:'Inter';font-weight:100 900;src:url(data:font/woff2;base64,%s) format('woff2')}"
                % base64.b64encode((FONT_DIR / "inter-variable.woff2").read_bytes()).decode()) if self.inter else ""
        title = escape(self.title)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(self.width)} {f(self.height)}" width="{f(self.width)}" '
                f'height="{f(self.height)}" role="img" aria-label="{title}"><title>{title}</title>'
                f"<defs><style>{face}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{''.join(self.defs)}</defs>"
                f'<rect width="100%" height="100%" fill="{C["bg"]}"/>{"".join(self.body)}</svg>')
