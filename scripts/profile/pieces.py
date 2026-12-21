"""The header, the link tiles, the work cards, and the chronicle:
a terminal readout of the year beside a black hole in green dots, with the contribution grid beneath."""

from __future__ import annotations

import base64
import datetime as dt
import re
import textwrap
from collections import Counter
from pathlib import Path

from data import Day, Stats, levels
from svgkit import C, Scene, f, wrap

ART = Path(__file__).parent / "art"
SHOTS = Path(__file__).parent / "shots"
WIDTH, PAD = 880, 28

LANGUAGES = [("swift", "Swift"), ("rust", "Rust"), ("python", "Python"), ("javascript", "JavaScript"),
             ("typescript", "TypeScript"), ("roblox", "Luau (Roblox)"), ("supabase", "Supabase"),
             ("cloudflareworkers", "Cloudflare Workers")]
GLOBE = ('<circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="2"/>'
         '<ellipse cx="12" cy="12" rx="4.5" ry="10" fill="none" stroke="currentColor" stroke-width="2"/>'
         '<path d="M2 12h20" stroke="currentColor" stroke-width="2"/>')


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def icon(slug: str, x: float, y: float, size: float) -> str:
    """A Simple Icons logo (24 by 24) from art/icons, or the drawn globe, in green."""
    if slug == "globe":
        inner = GLOBE
    else:
        d = re.search(r'<path d="([^"]+)"', (ART / "icons" / f"{slug}.svg").read_text())[1]
        inner = f'<path d="{d}"/>'
    return f'<g transform="translate({f(x)} {f(y)}) scale({f(size / 24)})" fill="{C["green"]}" color="{C["green"]}">{inner}</g>'


# ================================================================== header


def header() -> Scene:
    sc = Scene(WIDTH, 300, title="Saad / arbsaad. Languages: " + ", ".join(n for _, n in LANGUAGES))
    pw = 522  # the photo at its own aspect ratio, 300 high
    sc.defs.append('<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#000"/>'
                   '<stop offset=".4" stop-color="#000" stop-opacity="0"/></linearGradient>'
                   '<style>@keyframes spin{to{transform:rotate(360deg)}}</style>')
    sc.add(f'<image href="data:image/jpeg;base64,{b64(ART / "photo.jpg")}" x="{WIDTH - pw}" width="{pw}" height="300" '
           f'preserveAspectRatio="xMidYMid slice"/><rect x="{WIDTH - pw}" width="{pw}" height="300" fill="url(#fade)"/>')
    # the ouroboros from saad.services, turning slowly
    sc.add(f'<g style="transform-origin:46px 37px;animation:spin 24s linear infinite">'
           f'<image href="data:image/png;base64,{b64(ART / "ouroboros.png")}" x="22" y="13" width="48" height="48"/></g>')
    sc.add(sc.text(82, 44, "Saad", size=22, weight=600) + sc.text(140, 44, "/ arbsaad", size=22, fill=C["green"]))
    sc.add(sc.text(PAD, 100, "Languages", font="label", size=10.5, fill=C["green"], weight=600, spacing=1.6))
    for i, (slug, name) in enumerate(LANGUAGES):
        x, y = PAD + (i // 4) * 160, 111 + (i % 4) * 28
        sc.add(icon(slug, x, y, 16) + sc.text(x + 26, y + 13, name, size=14))
    return sc


def link_tile(slug: str, label: str) -> Scene:
    """One quarter of the links row; README wraps each in its own link."""
    sc = Scene(WIDTH / 4, 56, title=label)
    sc.add(icon(slug, PAD, 18, 18) + sc.text(PAD + 28, 32, f"{label}  ↗", size=14))
    return sc


# ================================================================== works

# Card copy for repos that are also on saad.services, shortened from the cards there.
# A repo not listed here falls back to its GitHub description, language and topics.
COPY = {
    "rallyvision": ("RallyVision", "In development",
                    "A computer-vision project for sports video. Early days; more to share soon.",
                    ["Python", "Computer vision"]),
    "ballpark": ("Ballpark", "Web app · Finance",
                 "DCF and comparable-company valuation. Every input carries its source and date, "
                 "and exports to Excel keep live formulas.", ["TypeScript", "Finance"]),
    "reformat": ("Reformat", "Desktop app · macOS",
                 "A native macOS workbench for everyday file jobs: images, PDFs, video to GIF and archives. "
                 "Everything runs on the Mac.", ["Tauri", "Rust", "React"]),
    "portfolio-risk-lab": ("Portfolio Risk Lab", "Python library",
                           "Returns, volatility, drawdowns and Value at Risk for multi-asset portfolios, "
                           "with every formula and assumption documented.", ["Python", "Streamlit", "pandas"]),
}


def work_text(work: dict) -> tuple[str, str, str, list[str]]:
    """Title, kind, blurb and chips for a work card."""
    key = work["name"].lower()
    if key in COPY:
        return COPY[key]
    title = work["name"].replace("-", " ").replace("_", " ").title()
    chips = [work["language"]] if work["language"] else []
    chips += [t.replace("-", " ").title() for t in work["topics"] if t.lower() != work["language"].lower()]
    return title, work["language"] or "Repository", work["description"], chips[:3]


def work_card(work: dict, index: int) -> Scene:
    """One third of the Recent works row. The three cards sit edge to edge, so each card offsets
    its content to keep the row's outer margins equal to the page's and the gaps between cards even."""
    title, kind, blurb, _ = work_text(work)
    cell, gap = WIDTH / 3, 17
    cw = (WIDTH - 2 * PAD - 2 * gap) / 3
    x = PAD + index * (cw + gap) - index * cell
    sc = Scene(cell, 374, title=f"{title}: {blurb}")
    # the section heading spans the row: title on the first card, note on the last
    if index == 0:
        sc.add(sc.text(PAD, 44, "Recent works", size=20, weight=600))
    if index == 2:
        sc.add(sc.text(cell - PAD, 44, "In development + newest public repos", size=13, fill=C["green"], anchor="end"))
    sc.add('<g transform="translate(0 64)">')
    # an animated .webp or .gif wins over a still .jpg
    shot = next((p for p in (SHOTS / f"{work['name'].lower()}.{e}" for e in ("webp", "gif", "jpg")) if p.exists()), None)
    if shot:
        mime = {".webp": "image/webp", ".gif": "image/gif"}.get(shot.suffix, "image/jpeg")
        sc.add(f'<image href="data:{mime};base64,{b64(shot)}" x="{f(x)}" width="{f(cw)}" height="169" '
               f'preserveAspectRatio="xMidYMin slice"/>')
    else:
        sc.add(f'<rect x="{f(x)}" width="{f(cw)}" height="169" fill="{C["grid"][0]}"/>'
               + sc.text(x + cw / 2, 92, title, size=17, fill=C["muted"], anchor="middle"))
    when = dt.date.fromisoformat(work["updated"]).strftime("%b %Y")
    sc.add(sc.text(x, 196, kind, size=11.5, fill=C["green"]) + sc.text(x + cw, 196, when, size=11.5, fill=C["muted"], anchor="end"))
    sc.add(sc.text(x, 222, title, size=17, weight=600))
    sc.add("".join(sc.text(x, 246 + k * 18, ln, size=12, fill=C["muted"]) for k, ln in enumerate(wrap(blurb, cw, "body", 12, 3))))
    sc.add("</g>")
    return sc


# ================================================================== chronicle


def blackhole(x0: float, y0: float, pitch: float) -> str:
    """art/blackhole.pgm as green dots sized by brightness, fading out toward the edges.
    The PGM was made once with: ffmpeg -i blackhole.jpg -vf scale=112:63:flags=area,format=gray blackhole.pgm"""
    raw = (ART / "blackhole.pgm").read_bytes()
    _, w, h, _, px = raw.split(maxsplit=4)
    cols, rows = int(w), int(h)
    s = sorted(px)
    lo, hi = s[int(len(s) * 0.3)], s[-len(s) // 300]
    dots = []
    for r in range(rows):
        for c in range(cols):
            k = max(0.0, min(1.0, (px[r * cols + c] - lo) / max(1, hi - lo))) ** 0.85
            e = ((c - (cols - 1) / 2) / (cols / 2)) ** 2 + ((r - (rows - 1) / 2) / (rows / 2)) ** 2
            k *= max(0.0, min(1.0, (1 - e) / 0.45))  # soft elliptical fade, no hard edge
            if k > 0.04:
                dots.append(f'<circle cx="{f(x0 + c * pitch)}" cy="{f(y0 + r * pitch)}" r="{f(0.35 + k * pitch * 0.42)}" '
                            f'fill="{C["art"][min(5, int(k * 6))]}"/>')
    return "".join(dots)


def typing(works: list[dict], x: float, y: float, slot: float = 7.0) -> str:
    """A terminal that types `? <repo>` and prints the repo's blurb, one repo per slot, looping.
    SMIL only, so it runs inside GitHub's image proxy. Each character gets its own x so the
    typing clip lines up whatever monospace face the viewer has."""
    cw, size, total = 8.4, 14, slot * len(works)
    prompt = "saad@github ~ $ "
    px = x + len(prompt) * cw

    def show(a: float, b: float) -> str:  # visible from a to b seconds of each loop
        keys, vals = (["0", f(b / total)], ["1", "0"]) if a == 0 else (["0", f(a / total), f(b / total)], ["0", "1", "0"])
        if b >= total:
            keys, vals = keys[:-1], vals[:-1]
        return (f'<animate attributeName="opacity" values="{";".join(vals)}" keyTimes="{";".join(keys)}" '
                f'calcMode="discrete" dur="{f(total)}s" repeatCount="indefinite"/>')

    def mono(x0: float, yy: float, s: str, fill: str) -> str:
        xs = " ".join(f(x0 + i * cw) for i in range(len(s)))
        return (f'<text x="{xs}" y="{f(yy)}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="{size}" '
                f'fill="{fill}" xml:space="preserve">{s.replace("&", "&amp;").replace("<", "&lt;")}</text>')

    out = []
    for i, work in enumerate(works):
        t0 = i * slot
        cmd = f"? {work['name'].lower()}"
        typed = t0 + 0.4 + 0.08 * len(cmd)  # when the last character lands
        times = [t0 + 0.4 + 0.08 * k for k in range(len(cmd) + 1)]
        widths = ";".join(f(k * cw) for k in range(len(cmd) + 1))
        keys = ";".join(f(t / total) for t in [0] + times[1:])
        clip = f"ty{i}"
        out.append(f'<clipPath id="{clip}"><rect x="{f(px)}" y="{f(y - 14)}" height="20" width="0">'
                   f'<animate attributeName="width" values="{widths}" keyTimes="{keys}" calcMode="discrete" '
                   f'dur="{f(total)}s" repeatCount="indefinite"/></rect></clipPath>')
        lines = textwrap.wrap(work_text(work)[2], 44, max_lines=3, placeholder=" …")
        desc = "".join(mono(x, y + 24 + k * 20, ln, C["ink"]) for k, ln in enumerate(lines))
        cursor = (f'<rect y="{f(y - 11)}" width="8" height="14" fill="{C["green_hi"]}" x="{f(px)}">'
                  f'<animate attributeName="x" values="{";".join(f(px + k * cw) for k in range(len(cmd) + 1))}" keyTimes="{keys}" '
                  f'calcMode="discrete" dur="{f(total)}s" repeatCount="indefinite"/></rect>')
        out.append(f'<g opacity="0">{show(t0, t0 + slot)}{mono(x, y, prompt, C["green"])}'
                   f'<g clip-path="url(#{clip})">{mono(px, y, cmd, C["green_hi"])}</g>{cursor}'
                   f'<g opacity="0">{show(typed + 0.3, t0 + slot)}{desc}</g></g>')
    return "".join(out)


def chronicle(days: list[Day], st: Stats, works: list[dict]) -> Scene:
    latest = works[0]
    sc = Scene(WIDTH, 500, title=f"Commit history: {st.total} contributions in the last year, "
                                 f"longest streak {st.longest} days, current {st.current}, and the contribution grid")
    sc.add(sc.text(PAD, 44, "Chronicle", size=20, weight=600))
    sc.add('<g transform="translate(0 64)">')
    sc.add(blackhole(30, 26, 3.8))

    weekday, month = Counter(), Counter()
    for d in days:
        weekday[d.date.strftime("%A")] += d.count
        month[d.date.strftime("%B")] += d.count
    best = max(days, key=lambda d: d.count)
    rows = [("contributions", f"{st.total:,} in the last year"),
            ("active days", f"{sum(1 for d in days if d.count)} of {len(days)}"),
            ("longest streak", f"{st.longest} day" + ("" if st.longest == 1 else "s")),
            ("current streak", f"{st.current} day" + ("" if st.current == 1 else "s")),
            ("busiest day", weekday.most_common(1)[0][0]),
            ("busiest month", month.most_common(1)[0][0]),
            ("best day", f"{best.count} on {best.date.strftime('%b %d')}"),
            ("latest work", f"{latest['name']} · {dt.date.fromisoformat(latest['updated']).strftime('%b %d')}")]
    x, y = 489, 62
    sc.add(sc.text(x, y, "saad", font="mono", size=15, fill=C["green_hi"]) + sc.text(x + 37, y, "@", font="mono", size=15, fill=C["muted"])
           + sc.text(x + 50, y, "github", font="mono", size=15, fill=C["green_hi"]))
    sc.add(f'<path d="M{x} {y + 13}h120" stroke="{C["dim"]}" stroke-dasharray="6 3"/>')
    for i, (key, value) in enumerate(rows):
        sc.add(sc.text(x, y + 46 + i * 24, key, font="mono", size=14, fill=C["green"])
               + sc.text(x + 135, y + 46 + i * 24, value, font="mono", size=14))
    sc.add(typing(works, x, y + 46 + 8 * 24 + 8))

    # the contribution grid, one column per week
    lv = levels(days)
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    x0, step, cell, top = 56, 14.3, 11, 420
    for w, week in enumerate(weeks):
        sc.add("".join(f'<rect x="{f(x0 + w * step)}" y="{f(top + k * step)}" width="{cell}" height="{cell}" rx="2" '
                       f'fill="{C["grid"][lv[d.date]]}"/>' for k, d in enumerate(week)))
        first = next((d for d in week if d.date.day == 1), None)
        if first and w < len(weeks) - 2:
            sc.add(sc.text(x0 + w * step, top - 10, first.date.strftime("%b"), size=10, fill=C["muted"]))
    for k, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        sc.add(sc.text(x0 - 8, top + k * step + 9, label, size=9.5, fill=C["muted"], anchor="end"))
    y = top + 7 * step + 22
    lx = WIDTH - PAD - 5 * 14 - 34
    sc.add(sc.text(x0, y, f"{st.total:,} contributions in the last year", size=11, fill=C["muted"])
           + sc.text(lx - 8, y, "Less", size=10, fill=C["muted"], anchor="end")
           + "".join(f'<rect x="{lx + i * 14}" y="{f(y - 10)}" width="11" height="11" rx="2" fill="{C["grid"][i]}"/>' for i in range(5))
           + sc.text(lx + 5 * 14 + 4, y, "More", size=10, fill=C["muted"]) + "</g>")
    sc.height = 64 + y + 22
    return sc
