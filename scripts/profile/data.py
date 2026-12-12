"""Contribution calendar from GitHub's GraphQL API. Standard library only.

Uses the GITHUB_TOKEN that Actions provides. When the API cannot be reached,
the last saved copy in data/calendar.json is used, so a build never fails only
because the network did.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path

SAVED = Path(__file__).parent / "data" / "calendar.json"
USER = os.environ.get("PROFILE_USER", "exfps")
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount}}}}}}"""


@dataclass(frozen=True)
class Day:
    date: dt.date
    count: int


@dataclass(frozen=True)
class Stats:
    total: int
    longest: int
    current: int  # run ending today, or yesterday if today has none yet


def fetch_calendar() -> list[Day]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("no GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.load(resp)
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    weeks = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [Day(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def load_calendar() -> tuple[list[Day], str]:
    """Return the calendar and where it came from."""
    try:
        days = fetch_calendar()
        SAVED.parent.mkdir(exist_ok=True)
        SAVED.write_text(json.dumps({"source": "graphql", "days": [[d.date.isoformat(), d.count] for d in days]}) + "\n")
        return days, "graphql"
    except Exception as exc:  # noqa: BLE001 - any API failure falls back to the saved copy
        print(f"calendar: API unavailable ({exc}); using {SAVED.name}")
        saved = json.loads(SAVED.read_text())
        return [Day(dt.date.fromisoformat(d), c) for d, c in saved["days"]], saved.get("source", "saved")


def stats(days: list[Day]) -> Stats:
    longest = run = 0
    for d in days:
        run = run + 1 if d.count else 0
        longest = max(longest, run)
    tail = days[::-1]
    if tail and not tail[0].count:
        tail = tail[1:]  # today may simply not have started yet
    current = next((i for i, d in enumerate(tail) if not d.count), len(tail))
    return Stats(sum(d.count for d in days), longest, current)


def levels(days: list[Day]) -> dict[dt.date, int]:
    """0 to 4, by quartiles of the active days, the way GitHub shades its graph."""
    active = sorted(d.count for d in days if d.count)
    if not active:
        return {d.date: 0 for d in days}
    q1, q2, q3 = (active[min(len(active) - 1, int(p * len(active)))] for p in (0.25, 0.5, 0.75))
    return {d.date: 0 if not d.count else 1 if d.count <= q1 else 2 if d.count <= q2 else 3 if d.count <= q3 else 4
            for d in days}
