"""What the app calls things. Pure: names and figures in, plain words out.

A place or a platform goes by the planner's own name for it in the facility file. Other resources, the requests, the
states and the figures a planner sets go by the small tables below. Whatever is in none of them is shown as it is
written, so a new resource, a new request or a new figure is never hidden, and never guessed at.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from numbers import Integral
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
# What the engine does at each value of a setting that is a choice.
CHOICES = {"coverage": "the staff needed at that moment", "packaging_margin": "the staff needed for packaging to leave"}
# The settings a facility file writes under its policy, and what each means for a run: by value, or for any value.
SETTINGS = {
    "queue": {"priority_age": "who goes first: the higher priority, then the earlier to ask; nobody is displaced",
              "age": "who goes first: the earlier to ask, whatever the priority; nobody is displaced"},
    "surgery_reserves_itu_bay": {True: "surgery does not start until a place to go to afterwards is reserved, and a "
                                       "reservation stands"},
    "admission": {name: f"admission after surgery waits for {what}" for name, what in CHOICES.items()},
    "send_on_when_fit": {True: "a casualty is packaged to leave once it is fit to move and what that asks for is free"},
    "transfer": {"single": "each platform takes one casualty on each trip"},
    "fit_to_move_min": "a casualty is fit to move {} minutes after it is admitted from surgery",
    "ward_nurse_points": "nurse points drawn for a casualty whose level of care is the ward: {}",
    "nonvent_packaging_points": "nurse points drawn while a casualty who is not ventilated is packaged: {}, or what "
                                "its care draws where that is more",
}
# What is said instead, where any staff are measured and no request waits for them (ruling R18), of the settings that
# speak of waiting for all that is asked for; and of the figure of a laydown that does.
UNWAITED = {
    "admission": {name: f"admission after surgery asks for {what}" for name, what in CHOICES.items()},
    "send_on_when_fit": {True: "a casualty is packaged to leave once it is fit to move and what that waits for is free"},
}
ASKED = {"admission": "admission after surgery asks for"}
# The kinds of place, and the level of care each kind gives. A level of care says which place a casualty needs after
# surgery; its priority says who goes first and is another thing.
KINDS = {"theatre": "theatre", "critical_care": "critical care place"}
LEVELS = {"critical_care": "critical care", "ward": "ward care"}
# The figures of a laydown, by the field that holds each, or for a count by what data/pools.toml says it counts. {scale}
# is the points of one member of staff.
FIGURES = {
    "teams": "surgical teams",
    "turnaround_min": "turnaround (minutes)",
    "stands_in_for": "levels of care it gives",
    "patients_per.nurse_ventilated": "patients to each nurse, for a casualty who is ventilated",
    "patients_per.nurse_not_ventilated": "patients to each nurse, for a critical care casualty who is not ventilated",
    "patients_per.doctor_cover": "patients to each doctor, for a casualty who is ventilated",
    "patients_per.doctor_packaging": "patients to each doctor, while a ventilated casualty is packaged",
    "ready_min": "ready from (minute)",
    "round_trip_min": "round trip (minutes)",
    "places.critical_care": "critical care places on each trip",
    "places.stretcher": "stretcher places on each trip",
    "fit_to_move_min": "fit to move (minutes after admission from surgery)",
    "admission": "admission after surgery waits for",
    "ward_nurse_points": "nurse points for a casualty whose level of care is the ward ({scale} to a nurse)",
    "nonvent_packaging_points": "nurse points while a casualty who is not ventilated is packaged, where its care does "
                                "not draw more ({scale} to a nurse)",
}
# The tables of figures within a part of a laydown, by the field that holds each.
GROUPS = {"staff": "staff", "patients_per": "patients to each member of staff", "places": "places on each trip"}
# What a casualty list writes of each casualty.
CASUALTY = {
    "id": "id", "type": "type", "arrives_min": "arrives (minute)", "arrives_resuscitated": "arrives resuscitated",
    "priority": "priority", "surgery_min": "surgery (minutes)", "ventilated_after_surgery": "ventilated after surgery",
    "critical_care_need_min": "critical care needed after surgery (minutes)",
    "ward_need_min": "ward care needed after surgery (minutes)",
    "return_to_theatre_due_min": "due back in theatre (after minutes of care)", "packaging_min": "packaging (minutes)",
    "handover_min": "handover (minutes)",
}
WANTED = "free but wanted"
TOGETHER = "counted for every waiting casualty together, each free unit once"  # said beside any figure of it (R28)
WANTED_MEANS = f"a waiting casualty asks for it and is short of something else; {TOGETHER}"

SYNTHETIC = ("This shows how {} spent their time against one list of casualties, written or drawn before the run. "
             "Every figure on this page is synthetic model output. It says nothing about what happens to patients and is "
             "not a forecast. When a facility is overwhelmed the model shows blocking and waiting. It does not model "
             "what would then be done.")
FLOW = "Waits are flow in a model: they are not a clinical result and are measured against no time standard."


def plain(text: object) -> str:
    """Text as Streamlit's Markdown shows it letter for letter: whatever a name in a case file holds, it is no markup.
    Streamlit draws >= and six more as one sign of its own, so U+2060, which has no width, parts the letters of each."""
    parted = re.sub(r"(?<!\S)(<->|->|<-|--|>=|<=|~=)(?!\S)", lambda found: "\u2060".join(found[0]), str(text))
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|$:~<>&^=])", r"\\\1", parted)


def number(n: float) -> str:
    """1,440, 0.5 or 86.25: thousands marked, and two decimals at the most."""
    return f"{n:,}" if isinstance(n, Integral) else f"{n:,.2f}".rstrip("0").rstrip(".")


def count(n: int, thing: str) -> str:
    """1 casualty, 3 casualties: a count with its noun, for the nouns this app counts."""
    many = thing[:-1] + "ies" if re.search("[^aeiou]y$", thing) else thing + "s"
    return f"{number(n)} {thing if n == 1 else many}"


def capital(name: str) -> str:
    """A name at the head of a sentence or over a box: its first letter large, and the rest as the planner wrote it."""
    return name[:1].upper() + name[1:]


SPARE = ("Free but wanted is worked out from the record's own lines on what each waiting casualty was short of; it is part "
         "of free.")
MOST = 12  # the names or the lines given in one place, "2 more" counted as one of them


def lanes(step: int, queue: bool) -> str:
    """How the lanes of a figure are read, which are drawn block by block or, if step is a length, by the shares of
    intervals so long; and the bars over them, if they are of how many waited."""
    if not step:
        return ("A lane is a pool, not a bed or a vehicle: the record says how many units are held and by whom, never "
                "which one, so the row a block sits on is a drawing convention. The letters in a block are the casualty "
                "it is held for.")
    above = ("The height of a bar under Casualties waiting is how many of that priority were waiting, on average over the "
             "interval. " if queue else "")
    return (f"There are too many waits or blocks here for each to be drawn, so time is cut into intervals of {number(step)} "
            f"minutes. {above}A lane is a pool, not a bed or a vehicle, and is filled from its foot with the shares of its "
            "unit-minutes in each state.")


def brief(lines: Iterable[str]) -> list[str]:
    """These lines; of more than MOST, the first of them, and how many more there are."""
    lines = [*lines]
    return lines if len(lines) <= MOST else [*lines[:MOST - 1], f"{number(len(lines) - MOST + 1)} more"]


def listed(things: Iterable[str]) -> str:
    """a, b and c; of more than MOST, a, b and 189 more."""
    *most, last = brief(things) or ["nothing"]
    return f"{', '.join(most)} and {last}" if most else last


def figure(field: str, scale: int = 1, measured: Collection[str] = ()) -> str:
    """What a figure of a laydown is called, by its field within its part, and by what staff are measured, if any; the
    last part of the field as written if there is no word for it."""
    known = (FIGURES | ASKED if measured else FIGURES).get(field)
    return known.format(scale=scale) if known else field.rpartition(".")[2]


def care(kinds: Iterable[str]) -> str:
    """The levels of care that kinds of place give: critical care and ward care."""
    return listed(LEVELS.get(kind, kind) for kind in kinds)


def written(value: object) -> str:
    """A figure as the planner wrote it, and as a box shows it: 1440, T4, true, ward and stretcher."""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, list):
        return listed(map(written, value)) if value else "an empty list"
    if isinstance(value, dict):
        return "a table"
    if isinstance(value, str):
        return (value if value.isprintable() else repr(value)[1:-1]) if value.strip() else "a blank"
    return "nothing" if value is None else str(value)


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
    return Names(told_apart(found, RESOURCES), {row["name"]: row["scale"] for row in pools})


def told_apart(found: dict[str, str], known: dict[str, str], unlike: Iterable[str] = ()) -> dict[str, str]:
    """Names, by what each is the name of. A planner may call two alike: each of those has what it is after it, and so
    does each of those that are unlike, whether or not another goes by its name."""
    while twice := {r for r, name in found.items() if r in unlike or [*found.values()].count(name) > 1}:
        found, unlike = {r: f"{name} ({known.get(r, r)})" if r in twice else name for r, name in found.items()}, ()
    return found


def together(names: dict[str, list[str]], known: dict[str, str]) -> dict[str, str]:
    """What each thing goes by where several designs name it: the one name, or, where they do not agree, every name it
    has and then what it is, so that two things whose names are swapped are not taken for each other. A design that
    calls two things alike has said already what each is; it is said here once, after all the names."""
    unlike = {r for r, each in names.items() if len({*each}) > 1}
    bare = {r: [name.removesuffix(f" ({known.get(r, r)})") if r in unlike else name for name in each]
            for r, each in names.items()}
    return told_apart({r: " or ".join(dict.fromkeys(each)) for r, each in bare.items()}, known, unlike)


def request(line: str) -> str:
    """What a casualty waits for, from the line of its request."""
    name = line.partition("/")[0]
    return REQUESTS.get(name, name)


def still(cut: bool) -> str:
    """How what still stands in a run's last minute is told: a run cut short went on from there."""
    return "still so at the last minute read" if cut else "still so at the end"


def setting(name: str, value: object, measured: Collection[str] = ()) -> str:
    """One setting of the facility's policy in words, by what staff are measured, if any; or as the facility file writes
    it if there are none for it."""
    known = (SETTINGS | UNWAITED if measured else SETTINGS).get(name, {})
    return known.format(value) if isinstance(known, str) else known.get(value, f"{name} = {value}")
