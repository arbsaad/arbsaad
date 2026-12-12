"""The header, the ornaments, the work cards, and the chronicle: an astrolabe
of the year's commits with a plain contribution grid fading in beneath it."""

from __future__ import annotations

import base64
import datetime as dt
from pathlib import Path

from data import Day, Stats, levels
from svgkit import Scene, arc_d, f, frame, measure, polar, wrap

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DIES = ["SOLIS", "LVNAE", "MARTIS", "MERCVRII", "IOVIS", "VENERIS", "SATVRNI"]  # Sunday first


def roman(n: int) -> str:
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                 (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def rosette(cx: float, cy: float, r: float, color: str, petals: int = 8) -> str:
    """Small engraved compass star."""
    pts = " ".join("%s,%s" % tuple(map(f, polar(cx, cy, r if i % 2 == 0 else r * 0.38, -90 + i * 180 / petals)))
                   for i in range(petals * 2))
    return f'<polygon points="{pts}" fill="none" stroke="{color}" stroke-width=".8"/>'


# ================================================================== chronicle


def chronicle(days: list[Day], st: Stats, theme: str) -> Scene:
    sc = Scene(880, 820, theme, title="Commit history: an astrolabe where each ring is a week, and the contribution grid below it")
    c = sc.c
    frame(sc)
    lv = levels(days)
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    n = len(weeks)
    sc.add(sc.rise(sc.text(34, 44, "Astrolabivm opervm", size=10, fill=c["muted"]), 0.4))
    sc.add(sc.rise(sc.text(sc.width - 34, 44, f"Anno {roman(days[-1].date.year)}", size=10, fill=c["muted"], anchor="end"), 0.4))

    # ---- the astrolabe
    cx, cy, r0, r1, R = 440.0, 300.0, 52.0, 196.0, 214.0

    def ring(w: int) -> float:
        return r0 + w * (r1 - r0) / max(1, n - 1)

    sc.add(sc.arc(cx, cy, R, -90, 270, 0.2, 2.2, stroke=c["gold_lo"], stroke_width=0.9))
    sc.add(sc.arc(cx, cy, R + 16, -90, 270, 0.35, 2.2, stroke=c["line2"], stroke_width=0.75))
    ticks = "".join("M%s %sL%s %s" % (*map(f, polar(cx, cy, R, -90 + i * 2)), *map(f, polar(cx, cy, R + (9 if i % 5 == 0 else 4.5), -90 + i * 2)))
                    for i in range(180))
    sc.add(sc.fade(f'<path d="{ticks}" stroke="{c["gold_lo"]}" stroke-width=".6"/>', 0.9, 1.6))

    # weekday spokes and their Latin names on the limb
    for d in range(7):
        a = -90 + d * 360 / 7
        sc.add(sc.line(*polar(cx, cy, r0 - 10, a), *polar(cx, cy, R, a), 0.8 + d * 0.08, 1.6, stroke=c["line2"], stroke_width=0.6))
        lx, ly = polar(cx, cy, R + 30, a)
        rot = a + 90 if -90 <= a <= 90 else a - 90
        sc.add(sc.rise(sc.text(lx, ly + 3, DIES[d], size=7.5, fill=c["muted"], anchor="middle",
                               extra=f'transform="rotate({f(rot)} {f(lx)} {f(ly)})"'), 1.3 + d * 0.06))

    rings = "".join(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(ring(w))}" fill="none" stroke="{c["line"]}" stroke-width=".45"/>'
                    for w in range(n))
    sc.add(sc.fade(rings, 1.2, 2.4))

    # month numerals in the gap between Sunday and Monday
    for w, week in enumerate(weeks):
        first = next((d for d in week if d.date.day == 1), None)
        if first:
            x, y = polar(cx, cy, ring(w), -90 + 360 / 14)
            sc.add(sc.fade(sc.text(x, y + 2.5, roman(first.date.month), font="serif", size=8, fill=c["muted"], anchor="middle"),
                           1.8 + w * 0.02, 1.0))

    # engraved marks: one arc per active day, longer for busier days
    marks = []
    for w, week in enumerate(weeks):
        for d_i, day in enumerate(week):
            level = lv[day.date]
            if level:
                a, half, sw = -90 + d_i * 360 / 7, 1.2 + level * 1.9, 1.1 + 0.25 * level
                sc.add(sc.arc(cx, cy, ring(w), a - half, a + half, 2.2 + w * 0.075 + d_i * 0.02, 0.9,
                              stroke=c["gold_top"] if level == 4 else c["gold"], stroke_width=f(sw), stroke_linecap="round"))
                marks.append(f'<path d="{arc_d(cx, cy, ring(w), a - half, a + half)}" fill="none" stroke-width="{f(sw)}" stroke-linecap="round"/>')

    # alidade: the sighting rule sweeps once round as the year is engraved
    ax = cx + R + 8
    alidade = (
        f'<path d="M{f(cx - R - 8)} {f(cy)}H{f(ax)}" stroke="{c["gold"]}" stroke-width=".9" opacity=".75"/>'
        f'<path d="M{f(cx + 40)} {f(cy - 3)}L{f(ax)} {f(cy - 0.6)}V{f(cy + 0.6)}L{f(cx + 40)} {f(cy + 3)}Z" fill="{c["gold"]}" opacity=".35"/>'
        f'<circle cx="{f(cx)}" cy="{f(cy)}" r="5" fill="{c["bg"]}" stroke="{c["gold"]}" stroke-width=".9"/>'
    )
    sc.add(sc.fade(sc.spin(alidade, cx, cy, -90, 270, 2.0, 5.2), 1.6, 0.8))
    sc.add(sc.fade(rosette(cx, cy, 22, c["gold_lo"]), 1.0, 1.4))
    sc.add(sc.sheen("".join(marks), 7.6))

    # ---- the contribution grid, one column per week, fading in left to right
    x0, step, cell, top = 62.0, 14.3, 11.0, 610.0
    start = 6.2
    sc.add(sc.line(60, 572, 820, 572, start - 0.6, 1.4, stroke=c["line"], stroke_width=0.75))
    for w, week in enumerate(weeks):
        x = x0 + w * step
        delay = start + w * 0.045
        cells = "".join(f'<rect x="{f(x)}" y="{f(top + d_i * step)}" width="{f(cell)}" height="{f(cell)}" rx="2" '
                        f'fill="{c["grid"][lv[day.date]]}"/>' for d_i, day in enumerate(week))
        first = next((d for d in week if d.date.day == 1), None)
        if first and w < n - 2:
            cells += sc.text(x, top - 10, MONTHS[first.date.month - 1], size=8, fill=c["muted"], spacing=0.6)
        sc.add(sc.fade(cells, delay, 0.7))

    # ---- three real totals
    y, span = 772.0, (880 - 120) / 3
    labels = [(f"{st.total:,}", "contributions this year"),
              (str(st.longest), "day longest streak" if st.longest == 1 else "days longest streak"),
              (str(st.current), "day current streak" if st.current == 1 else "days current streak")]
    sc.add(sc.line(60, y - 40, 820, y - 40, start + 2.2, 1.4, stroke=c["line"], stroke_width=0.75))
    for i, (num, label) in enumerate(labels):
        x = 60 + span * i + span / 2
        sc.add(sc.rise(sc.text(x, y, num, font="serif", size=30, fill=c["gold"], anchor="middle")
                       + sc.text(x, y + 18, label, size=8, fill=c["muted"], anchor="middle"), start + 2.6 + 0.15 * i))
    return sc


# ================================================================ header etc.


def header(theme: str) -> Scene:
    sc = Scene(880, 300, theme, title="Saad")
    c = sc.c
    frame(sc)
    sc.add(sc.rise(sc.text(46, 186, "Saad", font="serif", size=120, spacing=-2), 0.9, 1.4))
    sc.add(sc.line(52, 218, 236, 218, 1.6, 1.6, stroke=c["gold_lo"], stroke_width=0.75))

    # engraved armillary sphere
    cx, cy, R = 690.0, 150.0, 104.0
    sc.add(sc.arc(cx, cy, R, -90, 270, 0.6, 2.6, stroke=c["gold"], stroke_width=1))
    sc.add(sc.arc(cx, cy, R - 7, -90, 270, 0.8, 2.6, stroke=c["line2"], stroke_width=0.6))
    ticks = "".join("M%s %sL%s %s" % (*map(f, polar(cx, cy, R - 7, i * 5)), *map(f, polar(cx, cy, R - (1 if i % 3 else -3), i * 5)))
                    for i in range(72))
    sc.add(sc.fade(f'<path d="{ticks}" stroke="{c["gold_lo"]}" stroke-width=".6"/>', 1.4, 1.6))
    ell = '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="none" stroke="%s" stroke-width="%s"%s/>'
    rings = "".join(ell % (f(cx), f(cy), f(rx), f(R - 7), c["line2"], ".6", "") for rx in (R - 7, R * 0.42, R * 0.75))
    rings += ell % (f(cx), f(cy), f(R - 7), f(R * 0.28), c["gold_lo"], ".7", f' transform="rotate(-23.4 {f(cx)} {f(cy)})"')
    rings += ell % (f(cx), f(cy), f(R - 7), f(R * 0.12), c["line2"], ".6", "")
    sc.add(sc.fade(rings, 1.2, 2.2))
    sc.add(f'<g><animateTransform attributeName="transform" type="rotate" from="0 {f(cx)} {f(cy)}" to="360 {f(cx)} {f(cy)}" '
           f'dur="240s" repeatCount="indefinite"/>{rosette(cx, cy, 30, c["gold"])}</g>')
    sc.add(sc.fade(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="3" fill="{c["gold"]}"/>', 1.6))
    sc.add(sc.sheen(f'<path d="M{f(cx - R)} {f(cy)}a{f(R)} {f(R)} 0 1 0 {f(2 * R)} 0a{f(R)} {f(R)} 0 1 0 {f(-2 * R)} 0" '
                    f'fill="none" stroke-width="1.4"/>', 4.0, period=7))
    return sc


# ================================================================== works

SHOTS = Path(__file__).parent / "shots"
# Card copy for repos that are also on saad.services, shortened from the cards there.
# A repo not listed here falls back to its GitHub description, language and topics.
COPY = {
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


def work_card(work: dict, index: int, theme: str) -> Scene:
    """One card of the Works grid, laid out like a project card on saad.services."""
    title, kind, blurb, chips = work_text(work)
    sc = Scene(560, 700, theme, title=f"{title}: {blurb}")
    c = sc.c
    t0 = 0.3 + index * 0.35  # cards arrive left to right, like the contribution grid
    sc.add(f'<rect width="560" height="700" fill="{c["bg"]}"/>')
    for k, (x0, y0, x1, y1) in enumerate(((10, 10, 550, 10), (550, 10, 550, 690), (550, 690, 10, 690), (10, 690, 10, 10))):
        sc.add(sc.line(x0, y0, x1, y1, t0 + 0.2 * (k % 2), 1.4, stroke=c["line2"], stroke_width=1))
    crosses = "".join(f"M{x - 5} {y}h10M{x} {y - 5}v10" for x in (10, 550) for y in (10, 690))
    sc.add(sc.fade(f'<path d="{crosses}" stroke="{c["gold"]}" stroke-width="1.2"/>', t0 + 0.6, 1.0))

    # preview: the screenshot from saad.services, or an engraved plate when there is none
    x, y, w, h = 32, 32, 496, 310
    shot = SHOTS / f"{work['name'].lower()}.jpg"
    if shot.exists():
        data = base64.b64encode(shot.read_bytes()).decode()
        img = (f'<image href="data:image/jpeg;base64,{data}" x="{x}" y="{y}" width="{w}" height="{h}" '
               f'preserveAspectRatio="xMidYMin slice"/>')
    else:
        img = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c["line"]}"/>'
               + rosette(x + w / 2, y + h / 2 - 20, 34, c["gold"])
               + sc.text(x + w / 2, y + h / 2 + 52, title, font="serif", size=30, anchor="middle", fill=c["muted"]))
    sc.add(sc.fade(img + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{c["line2"]}"/>', t0 + 0.4, 1.4))

    # topline, title with the saad.services arrow, blurb, chips
    when = dt.date.fromisoformat(work["updated"]).strftime("%b %Y")
    sc.add(sc.rise(sc.text(x, 392, kind, size=16, fill=c["muted"]) +
                   sc.text(x + w, 392, when, size=16, fill=c["gold"], anchor="end"), t0 + 0.8))
    tw = measure(title, "serif", 46)
    ax, ay = x + tw + 14, 432
    arrow = f'<path d="M{f(ax)} {ay}l14-14M{f(ax + 3)} {ay - 14}h11v11" fill="none" stroke="{c["gold"]}" stroke-width="2"/>'
    sc.add(sc.rise(sc.text(x, 446, title, font="serif", size=46) + arrow, t0 + 1.0))
    lines = wrap(blurb, w, "body", 23, 4)
    body = "".join(sc.text(x, 494 + i * 34, ln, font="body", size=23, fill=c["muted"]) for i, ln in enumerate(lines))
    sc.add(sc.rise(body, t0 + 1.2))
    sep = "  /  "
    sc.add(sc.rise(sc.text(x, 654, sep.join(chips), font="body", size=20, fill=c["muted"]), t0 + 1.4))
    return sc


def divider(theme: str, label: str = "") -> Scene:
    sc = Scene(880, 40, theme, title=label or "ornament")
    c, mid = sc.c, 440.0
    gap = 8 + len(label) * 6.2 if label else 14
    sc.add(f'<path d="M80 20H{f(mid - gap - 14)}M{f(mid + gap + 14)} 20H800" stroke="{c["line2"]}" stroke-width=".75"/>')
    for s in (-1, 1):
        sc.add(f'<path d="M{f(mid + s * (gap + 8))} 16.5l3.5 3.5-3.5 3.5-3.5-3.5z" fill="{c["gold"]}"/>')
    if label:
        sc.add(sc.text(mid, 24, label, size=10, anchor="middle", spacing=3))
    else:
        sc.add(f'<path d="M{mid} 14l6 6-6 6-6-6z" fill="none" stroke="{c["gold"]}" stroke-width=".9"/>')
    return sc
