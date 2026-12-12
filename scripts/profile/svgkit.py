"""Small SVG toolkit: animated helpers and text set in the saad.services fonts.

The fonts (Inter and EB Garamond, the two faces saad.services loads) are
embedded as base64 so they render inside GitHub's image proxy, which loads no
web fonts. Only the faces a scene actually uses are embedded.
"""

from __future__ import annotations

import base64
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

FONT_DIR = Path(__file__).parent / "fonts"
FONTS = {  # name used in text(): (CSS family, file, weight range)
    "label": ("Inter", "inter-variable.woff2", "100 900"),
    "serif": ("EB Garamond", "eb-garamond-400.woff2", "400"),
}
STACKS = {
    "label": "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif",
    "serif": "'EB Garamond', Garamond, Georgia, serif",
}

METRICS = json.loads((FONT_DIR / "metrics.json").read_text())  # advance widths per character, in em


def measure(s: str, font: str = "label", size: float = 11, spacing: float | None = None) -> float:
    """Width of a line as text() draws it, from the font's own advance widths."""
    if font == "label":
        s = s.upper()
    ls = spacing if spacing is not None else (0.14 * size if font == "label" else 0)
    widths = METRICS["label" if font == "body" else font]
    return sum(widths.get(ch, 0.55) * size + ls for ch in s) - (ls if s else 0)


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


# Palettes from saad.services and Bibliotheca. grid is the contribution ramp, level 0 to 4.
THEMES: dict[str, dict] = {
    "dark": {
        "bg": "#0f0f0d", "ink": "#f0ebe1", "muted": "#7a7468", "line": "#2a2825", "line2": "#3d3a35",
        "gold": "#c4a882", "gold_hi": "#ecdcbc", "gold_top": "#ecdcbc", "gold_lo": "#7d6a4f",
        "grid": ("#1c1b18", "#4a3f30", "#7d6a4f", "#c4a882", "#ecdcbc"),
    },
    "light": {
        "bg": "#f4efe7", "ink": "#111111", "muted": "#666666", "line": "#d8d2c8", "line2": "#b0a898",
        "gold": "#a89070", "gold_hi": "#d9c49c", "gold_top": "#5e4a2e", "gold_lo": "#7d6a4f",
        "grid": ("#e5dfd5", "#d9c49c", "#b8a07a", "#8a7150", "#5e4a2e"),
    },
}

EASE = "cubic-bezier(.33,1,.68,1)"
CSS = (
    "@keyframes fa{from{opacity:0}to{opacity:1}}"
    "@keyframes ri{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}"
    "@keyframes dr{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    f".fa{{animation:fa 1s {EASE} both}}.ri{{animation:ri 1s {EASE} both}}"
    f".dr{{stroke-dasharray:1;animation:dr 1s {EASE} both}}"
    "@media (prefers-reduced-motion:reduce){.fa,.ri,.dr{animation:none}}"
)


def f(x: float) -> str:
    """Compact number formatting for coordinates."""
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def polar(cx: float, cy: float, r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def arc_d(cx: float, cy: float, r: float, a0: float, a1: float) -> str:
    """Arc of any span up to a full circle, split in halves so large spans draw correctly."""
    if abs(a1 - a0) >= 359.99:
        a1 = a0 + math.copysign(359.99, a1 - a0)
    sweep = 1 if a1 > a0 else 0
    x0, y0 = polar(cx, cy, r, a0)
    if abs(a1 - a0) <= 180:
        x1, y1 = polar(cx, cy, r, a1)
        return f"M{f(x0)} {f(y0)}A{f(r)} {f(r)} 0 0 {sweep} {f(x1)} {f(y1)}"
    (xm, ym), (x1, y1) = polar(cx, cy, r, (a0 + a1) / 2), polar(cx, cy, r, a1)
    return f"M{f(x0)} {f(y0)}A{f(r)} {f(r)} 0 0 {sweep} {f(xm)} {f(ym)}A{f(r)} {f(r)} 0 0 {sweep} {f(x1)} {f(y1)}"


def attrs(**kw: object) -> str:
    return " ".join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in kw.items())


def timing(delay: float, dur: float) -> str:
    return f'style="animation-delay:{f(delay)}s;animation-duration:{f(dur)}s"'


@dataclass
class Scene:
    width: int
    height: int
    theme: str
    title: str = ""
    defs: list[str] = field(default_factory=list)
    body: list[str] = field(default_factory=list)
    used: set[str] = field(default_factory=set)

    @property
    def c(self) -> dict:
        return THEMES[self.theme]

    def add(self, s: str) -> None:
        self.body.append(s)

    def fade(self, inner: str, delay: float, dur: float = 1.2) -> str:
        return f'<g class="fa" {timing(delay, dur)}>{inner}</g>'

    def rise(self, inner: str, delay: float, dur: float = 1.1) -> str:
        return f'<g class="ri" {timing(delay, dur)}>{inner}</g>'

    def line(self, x1: float, y1: float, x2: float, y2: float, delay: float, dur: float, **kw: object) -> str:
        return (f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" {attrs(**kw)} pathLength="1" '
                f'class="dr" {timing(delay, dur)}/>')

    def arc(self, cx: float, cy: float, r: float, a0: float, a1: float, delay: float, dur: float, **kw: object) -> str:
        return f'<path d="{arc_d(cx, cy, r, a0, a1)}" {attrs(fill="none", **kw)} pathLength="1" class="dr" {timing(delay, dur)}/>'

    def spin(self, inner: str, cx: float, cy: float, deg0: float, deg1: float, delay: float, dur: float) -> str:
        """Rotate once from deg0 to deg1 and stay."""
        name = f"sp{len(self.defs)}"
        self.defs.append(f"<style>@keyframes {name}{{from{{transform:rotate({f(deg0)}deg)}}to{{transform:rotate({f(deg1)}deg)}}}}</style>")
        return (f'<g style="transform-origin:{f(cx)}px {f(cy)}px;transform:rotate({f(deg1)}deg);'
                f'animation:{name} {f(dur)}s {EASE} {f(delay)}s both">{inner}</g>')

    def sheen(self, shapes: str, start: float, period: float = 5.5, band: float = 190) -> str:
        """Gilding shimmer: a bright band sweeps across ``shapes`` (drawn again on top)."""
        gid = f"sh{len(self.defs)}"
        w, h = self.width, self.height
        x0, x1 = -band * 2, w + band
        anim = "".join(
            f'<animate attributeName="{n}" values="{f(x0 + o)};{f(x1 + o)};{f(x1 + o)}" keyTimes="0;.55;1" '
            f'dur="{f(period)}s" begin="{f(start)}s" repeatCount="indefinite"/>'
            for n, o in (("x1", 0), ("x2", band))
        )
        stops = "".join(f'<stop offset="{o}" stop-color="{self.c["gold_hi"]}" stop-opacity="{a}"/>'
                        for o, a in (("0", "0"), (".5", ".85"), ("1", "0")))
        self.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{f(x0)}" y1="0" x2="{f(x0 + band)}" '
                         f'y2="0" gradientTransform="rotate(18 {f(w / 2)} {f(h / 2)})">{stops}{anim}</linearGradient>')
        blend = 'style="mix-blend-mode:screen"' if self.theme == "dark" else 'opacity=".35"'
        return f'<g fill="url(#{gid})" stroke="url(#{gid})" {blend}>{shapes}</g>'

    def text(self, x: float, y: float, s: str, *, font: str = "label", size: float = 11, fill: str | None = None,
             anchor: str = "start", spacing: float | None = None, weight: int = 400, extra: str = "") -> str:
        """Labels are Inter capitals with open tracking, as on saad.services; body is plain Inter; serif is EB Garamond."""
        face = "label" if font == "body" else font
        self.used.add(face)
        if font == "label":
            s = s.upper()
        ls = spacing if spacing is not None else (0.14 * size if font == "label" else 0)
        return (f'<text x="{f(x)}" y="{f(y)}" font-family="{STACKS[face]}" font-size="{f(size)}" font-weight="{weight}" '
                f'letter-spacing="{f(ls)}" text-anchor="{anchor}" fill="{fill or self.c["ink"]}" {extra}>{escape(s)}</text>')

    def render(self) -> str:
        faces = "".join(
            "@font-face{font-family:'%s';font-weight:%s;src:url(data:font/woff2;base64,%s) format('woff2')}"
            % (FONTS[k][0], FONTS[k][2], base64.b64encode((FONT_DIR / FONTS[k][1]).read_bytes()).decode())
            for k in sorted(self.used)
        )
        animated = any('class="' in b or "animate" in b for b in self.body)
        style = f"<style>{faces}{CSS if animated else ''}</style>" if faces or animated else ""
        title = escape(self.title)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" width="{self.width}" '
                f'height="{self.height}" role="img" aria-label="{title}"><title>{title}</title>'
                f"<defs>{style}{''.join(self.defs)}</defs>{''.join(self.body)}</svg>")


def frame(sc: Scene) -> None:
    """Square-cornered double rule with small corner crosses, like a printed plate."""
    c, w, h = sc.c, sc.width, sc.height
    sc.add(f'<rect width="{w}" height="{h}" fill="{c["bg"]}"/>')
    for i, col, sw in ((10, c["line2"], 1), (15, c["line"], 0.75)):
        for k, (x0, y0, x1, y1) in enumerate(((i, i, w - i, i), (w - i, i, w - i, h - i), (w - i, h - i, i, h - i), (i, h - i, i, i))):
            sc.add(sc.line(x0, y0, x1, y1, 0.2 * (k % 2), 1.6, stroke=col, stroke_width=sw))
    crosses = "".join(f"M{x - 4} {y}h8M{x} {y - 4}v8" for x in (10, w - 10) for y in (10, h - 10))
    sc.add(sc.fade(f'<path d="{crosses}" stroke="{c["gold"]}" stroke-width="1"/>', 0.8, 1.0))
