"""What the app calls things. Pure: names and figures in, plain words out.

A place or a platform goes by the planner's own name for it in the facility file. Other resources, the requests and
the states go by the small tables below. Whatever is in none of them is shown as it is written, so a new resource or a
new request is never hidden, and never guessed at.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import re

RESOURCES = {"team": "surgical team", "vent": "ventilator"}
REQUESTS = {"operate": "surgery", "admit": "admission after surgery", "package": "packaging to leave"}
# each state a unit can be in, and what it means. Free but wanted is part of free, not a seventh state (ruling R23).
STATES = {
    "working": "care or work in progress",
    "blocked": "occupied, and cannot hand on",
    "reserved": "held ahead for a casualty not yet there",
    "turnaround": "being reset, nobody in it",
    "off": "not yet open",
    "free": "available, nobody asking",
}
# The settings a facility file writes under its policy, and what each means for a run: by value, or for any value.
SETTINGS = {
    "queue": {"priority_age": "who goes first: the higher priority, then the earlier to ask; nobody is displaced",
              "age": "who goes first: the earlier to ask, whatever the priority; nobody is displaced"},
    "surgery_reserves_itu_bay": {True: "surgery does not start until a place to go to afterwards is reserved, and a "
                                       "reservation stands"},
    "admission": {"coverage": "admission after surgery waits for the staff the casualty needs at that moment",
                  "packaging_margin": "admission after surgery waits for the staff the casualty will need while it is "
                                      "packaged to leave"},
    "send_on_when_fit": {True: "a casualty is packaged to leave once it is fit to move and what that asks for is free"},
    "transfer": {"single": "each platform takes one casualty on each trip"},
    "fit_to_move_min": "a casualty is fit to move {} minutes after it is admitted from surgery",
    "ward_nurse_points": "nurse points drawn for a casualty whose level of care is the ward: {}",
    "nonvent_packaging_points": "nurse points drawn while a casualty who is not ventilated is packaged: {}",
}
WANTED = "free but wanted"
WANTED_MEANS = "a waiting casualty asks for it and is short of something else"

SYNTHETIC = ("This shows how one planner-designed facility's resources spent their time against one written list of "
             "casualties. Every figure on this page is synthetic model output. It says nothing about what happens to "
             "patients and is not a forecast.")
SATURATION = ("Results describe the facility up to saturation. Beyond it the model shows that capacity is exceeded and "
              "does not model what would then be done.")


def plain(text: object) -> str:
    """Text as Streamlit's Markdown shows it word for word: whatever a name in a case file holds, it is no markup."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|$:~<>&^=])", r"\\\1", str(text))


def number(n: float) -> str:
    """1,440, 0.5 or 86.25: thousands marked, and two decimals at the most."""
    return f"{n:,}" if isinstance(n, int) else f"{n:,.2f}".rstrip("0").rstrip(".")


def count(n: int, thing: str) -> str:
    """1 casualty, 3 casualties: a count with its noun, for the nouns this app counts."""
    many = thing[:-1] + "ies" if thing.endswith("y") else thing + "s"
    return f"{number(n)} {thing if n == 1 else many}"


def listed(things: Iterable[str]) -> str:
    """a, b and c."""
    *most, last = list(things) or ["nothing"]
    return f"{', '.join(most)} and {last}" if most else last


@dataclass(frozen=True)
class Names:
    """What this facility's resources are called, and how many of the engine's units make one of each."""

    resources: dict[str, str]
    scale: dict[str, int]  # 1 for most; a nurse or a doctor is counted in points, so many to a person

    def of(self, resource: str) -> str:
        return self.resources.get(resource, resource)

    def sort(self, resources: Iterable[str]) -> list[str]:
        """Resources in the order the facility's are listed."""
        order = [*self.resources]
        return sorted(resources, key=lambda r: (order.index(r) if r in order else len(order), r))

    def all(self, resources: Iterable[str]) -> str:
        """The names of several resources, in that order."""
        return listed(self.of(r) for r in self.sort(resources))

    def staff(self, resource: str) -> bool:
        """Whether a resource is people counted in points, drawn as a load and not as lanes."""
        return self.scale.get(resource, 1) > 1

    def amount(self, resource: str, units: int) -> str:
        """The engine's units of a resource as a planner counts it: 30 points of a nurse are 0.5."""
        return number(units / self.scale.get(resource, 1))

    def minutes(self, resource: str, unit_minutes: int) -> str:
        """Time spent, in unit-minutes; for staff, in person-minutes."""
        return f"{self.amount(resource, unit_minutes)} {'person' if self.staff(resource) else 'unit'}-minutes"


def names(pools: list[dict], facility: dict) -> Names:
    """The names of a facility's resources, from the rows of data/pools.toml and the facility file."""
    parts = {m["kind"]: m for m in facility["module"]} | {"platform": facility["platform"][0]}
    found = {}
    for row in pools:
        itself = row["field"] in (["places"], ["count"])  # the resource is the place or the platform, not what is in it
        own = parts[row["module"]].get("name") if itself else None
        found[row["name"]] = own or RESOURCES.get(row["name"], row["name"])
    return Names(found, {row["name"]: row["scale"] for row in pools})


def request(line: str) -> str:
    """What a casualty waits for, from the line of its request."""
    name = line.partition("/")[0]
    return REQUESTS.get(name, name)


def setting(name: str, value: object) -> str:
    """One setting of the facility's policy in words, or as the facility file writes it if there are none for it."""
    known = SETTINGS.get(name, {})
    return known.format(value) if isinstance(known, str) else known.get(value, f"{name} = {value}")
