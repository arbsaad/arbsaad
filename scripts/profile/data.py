"""Contribution calendar and recent public works from GitHub's GraphQL API. Standard library only.

Uses the GITHUB_TOKEN that Actions provides. When the API cannot be reached,
the last saved copy in data/ is used, so a build never fails only because the
network did.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data"
SAVED = DATA / "calendar.json"
SAVED_WORKS = DATA / "works.json"
USER = os.environ.get("PROFILE_USER", "arbsaad")
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount}}}}}}"""


WORKS_QUERY = """query($login:String!){user(login:$login){repositories(first:30,privacy:PUBLIC,isFork:false,
ownerAffiliations:OWNER,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name url description isArchived
primaryLanguage{name} repositoryTopics(first:6){nodes{topic{name}}}
defaultBranchRef{target{... on Commit{committedDate}}}}}}}"""


@dataclass(frozen=True)
class Day:
    date: dt.date
    count: int


@dataclass(frozen=True)
class Stats:
    total: int
    longest: int
    current: int  # run ending today, or yesterday if today has none yet


def graphql(query: str) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("no GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.load(resp)
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    return res["data"]["user"]


def fetch_calendar() -> list[Day]:
    weeks = graphql(QUERY)["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [Day(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def load_calendar() -> tuple[list[Day], str]:
    """Return the calendar and where it came from."""
    try:
        days = fetch_calendar()
        DATA.mkdir(exist_ok=True)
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


def fetch_works(count: int = 3) -> list[dict]:
    """The newest public repositories by last commit on their default branch, the profile repo left out."""
    works = []
    for n in graphql(WORKS_QUERY)["repositories"]["nodes"]:
        target = (n.get("defaultBranchRef") or {}).get("target") or {}
        if n["name"].lower() == USER.lower() or n["isArchived"] or not target.get("committedDate"):
            continue
        works.append({
            "name": n["name"], "url": n["url"], "description": n["description"] or "",
            "language": (n.get("primaryLanguage") or {}).get("name", ""),
            "topics": [t["topic"]["name"] for t in n["repositoryTopics"]["nodes"]],
            "updated": target["committedDate"][:10],
        })
    works.sort(key=lambda w: w["updated"], reverse=True)
    return works[:count]


def load_works() -> tuple[list[dict], str]:
    try:
        works = fetch_works()
        SAVED_WORKS.write_text(json.dumps({"source": "graphql", "works": works}, indent=1) + "\n")
        return works, "graphql"
    except Exception as exc:  # noqa: BLE001 - same fallback as the calendar
        print(f"works: API unavailable ({exc}); using {SAVED_WORKS.name}")
        saved = json.loads(SAVED_WORKS.read_text())
        return saved["works"], saved.get("source", "saved")
