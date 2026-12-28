"""What the engine refuses, told to a planner beside the engine's own words. Pure: words and an input in, words out.

planner/messages.toml is the table: the engine's words as a pattern, the figures they are about, and the sentence. What
fills a sentence is read here from the laydown and the casualties the engine refused, and from the catalogue. The
engine's refusal is the authority on what can be played, and one the table does not know is told by its own words alone.
Two refusals are the app's: it does not ask the engine to play such an input, and says why itself (see unasked).
"""

from __future__ import annotations

from collections import Counter
from contextlib import suppress
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path as File
import re
import tomllib
from types import SimpleNamespace

from planner import words
from planner.catalogue import BIGGEST, Box, Catalogue, Part, kinds
from planner.design import Path, at
from planner.words import capital, count, filed, listed, number, written

TABLE = tomllib.loads(File(__file__).with_name("messages.toml").read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Told:
    """One refusal, told."""

    words: str  # what the engine said, word for word; "" for what the app refuses before the engine plays it
    sentence: str = ""  # the same to a planner; "" if the table has nothing for it
    about: tuple[Path, ...] = ()  # the figures of the laydown it is about
    casualty: str = ""  # the casualty it names, if it names one: the laydown and the casualties decide it together


def explain(said: str, raw: dict, catalogue: Catalogue) -> Told:
    """What the engine said of an input, for a planner to read."""
    for row in TABLE["refusal"]:
        if found := re.fullmatch(row["says"], said, re.DOTALL):
            with suppress(KeyError):  # this input has nothing that a slot speaks of, so the row does not fit
                fill = slots(found.groupdict(), raw, catalogue, row.get("figure", "{figure}"))
                return Told(said, row["sentence"].format_map(fill), fill[row.get("about", "paths")],
                            fill.get("id", ""))
    return Told(said, casualty=next((str(c.get("id")) for c in people(raw) if said.startswith(f"{c.get('id')} ")), ""))


def unasked(raw: dict, catalogue: Catalogue) -> Told | None:
    """Why this app does not ask the engine to play an input, told as a refusal is; None if it does ask. A laydown whose
    route is the app's to choose goes by the one that uses its places, or is not played. By another the engine would
    refuse it, or whoever asks for a place that it lacks, and would not say which route plays its places. A figure over
    its last minute the engine does not refuse: it plays to that minute and stops there, with the run still going."""
    if catalogue.chooses(raw["facility"]) and (why := unrouted(raw["facility"], catalogue)):
        return Told("", why)
    found = [(f"{part.name}, {box.name}", at(raw["facility"], box.path), (box.path,))
             for part in catalogue.parts(raw["facility"]) for box in part.boxes]
    found += [(f"Casualty {who}, {words.CASUALTY[field]}", value, ())
              for who, c in zip(called(raw), people(raw)) for field, value in c.items()]
    for figure, value, about in found:
        if type(value) is int and value > BIGGEST:
            return Told("", f"{figure}: the model takes no figure over {number(BIGGEST)}, the last minute it plays to. "
                        f"You wrote {number(value)}.", about)
    return None


def unrouted(facility: dict, catalogue: Catalogue) -> str:
    """Why a laydown goes by no route that plays the kinds of place it holds, by the name of each; "" if it does. The
    app writes the route in every laydown of the planner's, and in no hand case's."""
    if (route := catalogue.route(facility)) is not None:
        return "" if route == facility.get("route", "") else (
            f"{capital(words.route(route))} plays the kinds of place this laydown holds, and its file goes by "
            f"{words.route(facility.get('route', ''))}. The app changes nothing in a hand case; a copy of it goes by "
            f"{words.route(route)}.")
    order, uses = [row["kind"] for row in catalogue.forms["module"]], catalogue.uses
    lacks = [k for k in order if k not in kinds(facility) and all(k in used for used in uses.values())]
    spare = [k for k in order if k in kinds(facility) and not any(k in used for used in uses.values())]
    why = [f"it has no {' and no '.join(words.KINDS[k] for k in lacks)}, which every route uses"] if lacks else []
    why += [f"no route uses its {listed(words.KINDS[k] for k in spare)}"] if spare else []
    played = "; ".join(f"{listed(words.KINDS[k] for k in order if k in used)}, by {words.route(name)}"
                       for name, used in uses.items())
    return (f"No route plays this laydown{': ' if why else ''}{', and '.join(why)}. These kinds of place are played "
            f"together, and no others: {played}.")


def people(raw: dict) -> list[dict]:
    """The casualties of an input that are written as tables."""
    given = raw.get("casualty")
    return [c for c in given if isinstance(c, dict)] if isinstance(given, list) else []


def called(raw: dict) -> list[str]:
    """What each of them goes by: its id, or, if it has none yet, where it stands in the list."""
    return [written(c["id"]) if "id" in c else f"number {n} in the list" for n, c in enumerate(people(raw), 1)]


# ---- what fills the slots of a sentence: planner/messages.toml says what each is


def slots(said: dict[str, str], raw: dict, catalogue: Catalogue, about: str) -> dict[str, object]:
    """What there is to fill a sentence with, by slot: the named parts of the engine's words, and what follows from them
    and from the input it refused. What this input has nothing for is not there. about names the figure the sentence is
    about, which the slots without a name of their own speak of."""
    figures = [figure(part, box, raw) for part in catalogue.parts(raw.get("facility")) for box in part.boxes]
    named = {name: one for one in reversed(figures) for name in (one.called, one.field)}
    fill = {"figure": "", "unfit": unfit(named, catalogue)} | said | named | laid_out(raw, catalogue)
    if "label" in said:
        fill |= tabled(said["label"], raw, figures, catalogue)
    if "missing" in said:
        fill |= left_out(said, raw, figures)
    if "unvisited" in said:
        fill["idle"] = listed(f"the {words.KINDS[k]}" for k in re.findall(r"'([^']+)'", said["unvisited"]))
    if who := next((c for c in people(raw) if "id" in said and c.get("id") == said["id"]), None):
        fill |= placed(who, figures, catalogue)
    name = about.format_map(fill)
    name = next((m.expand(row["field"]) for row in TABLE["called"] if (m := re.fullmatch(row["says"], name))), name)
    if name.startswith("casualty."):
        fill |= amiss(name.removeprefix("casualty."), said.get("least"), people(raw))
    if who and name in named and sooner(who.get("return_to_theatre_due_min"), named[name].value):
        fill["due"] = fill["minutes"]["return_to_theatre_due_min"]
    return fill | (vars(named[name]) if name in named else {"paths": ()})


def sooner(due: object, until: object) -> bool:
    """Whether one number of minutes is less than another, where both are written as whole numbers."""
    return type(due) is int and type(until) is int and due < until


def figure(part: Part, box: Box, raw: dict) -> SimpleNamespace:
    """One figure of the laydown: all that its box says of it, and what else a sentence may."""
    value = at(raw, ("facility", *box.path))
    return SimpleNamespace(**vars(box) | dict(
        paths=(box.path,), place=part.name, kind=part.kind, value=value, wrote=box.written(value), under=box.under,
        fits=listed(str(n) for n in range(1, 1 + box.scale) if box.scale % n == 0), choices="; ".join(box.choices)))


def unfit(named: dict[str, SimpleNamespace], catalogue: Catalogue) -> tuple[Path, ...]:
    """The figures of staff time that do not fit together by data/facility.toml's [[figure]] rows: one worth more
    points than a person gives, or two of a figure that has to rise, the second worth less than the first."""
    out, ratios = [], {row.get("ratios") for row in catalogue.forms["module"]}
    for row in catalogue.forms["figure"]:
        items = [named[k] for k in row["items"] if k in named and type(named[k].value) is int]
        worth = [(one, one.scale / one.value if one.group in ratios and one.value else one.value) for one in items]
        out += [one.path for one, points in worth if points > one.scale]
        if row.get("rising"):
            out += [one.path for was, now in pairwise(worth) if now[1] < was[1] for one in (was[0], now[0])]
    return tuple(dict.fromkeys(out))


def laid_out(raw: dict, catalogue: Catalogue) -> dict[str, object]:
    """Of the input as a whole: the laydown's name, route, policy, places and platforms, and the casualties' ids."""
    name, route, rows, platforms, policy = (
        at(raw, ("facility", k)) for k in ("name", "route", "module", "platform", "policy"))
    here = [row.get("kind") if isinstance(row, dict) else row for row in (rows if isinstance(rows, list) else [rows])]
    ids, kinds = Counter(written(c.get("id")) for c in people(raw)), [row["kind"] for row in catalogue.forms["module"]]
    return {"laydown": written(name), "route": filed(route), "same": listed(one for one, n in ids.items() if n > 1),
            "setting": {k: filed(v) for k, v in policy.items()} if isinstance(policy, dict) else {},
            "kinds": listed(f"{filed(k)} ({words.KINDS[k]})" for k in kinds),
            "holds": listed(f"a {words.KINDS[k]}" for k in kinds if k in here),
            "strange": listed(dict.fromkeys(filed(k) for k in here if k not in kinds)),
            "twice": listed(words.KINDS[k] for k in kinds if here.count(k) > 1),
            "platforms": count(len(platforms), "platform") if isinstance(platforms, list) else written(platforms)}


def tabled(label: str, raw: dict, figures: list[SimpleNamespace], catalogue: Catalogue) -> dict[str, str]:
    """Of the table of the file that the engine names by a label: what it is called, and what is written there. A table
    within a part goes by what its figures stand under, or by their own names if that is nothing. Any other, as each of a
    route the laydown writes out is, goes by the label alone: what is written there is not known here."""
    found = {"world": ("the case", raw), "facility": ("the laydown", raw.get("facility")),
             "policy": ("policy", at(raw, ("facility", "policy")))}
    for one in figures:
        found[one.kind] = one.place, None  # which is a table, or it would have no figures
        if one.group:
            holds = dict.fromkeys(x.under or x.name for x in figures if x.path[:-1] == one.path[:-1])
            found[catalogue.form(one.kind)["check"][one.group]["label"]] = (
                f"{one.place}, {listed(holds)}", at(raw["facility"], one.path[:-1]))
    if label not in found:
        return {"part": label}
    part, there = found[label]
    return {"part": part, "there": written(there)}


def left_out(said: dict[str, str], raw: dict, figures: list[SimpleNamespace]) -> dict[str, str]:
    """Of the fields the engine says are missing, and those it does not read: of the first casualty to have the fault,
    unless a label says of which table."""
    missing, extra = (re.findall(r"'([^']+)'", said[k]) for k in ("missing", "extra"))
    label = said.get("label", "casualty")
    names = {one.field: one.name for one in figures} | {f"casualty.{f}": name for f, name in words.CASUALTY.items()}
    bare = "the file leaves out" if label != "casualty" else "nothing is written for"  # which a blank cell is
    who = [name for name, c in zip(called(raw), people(raw)) if not {*missing} & c.keys() and {*extra} <= c.keys()]
    return {"rows": f"{'Casualty' if len(who) == 1 else 'Casualties'} {listed(who)}",
            "lacks": " and ".join(f"{how} {listed(names.get(f'{label}.{f}', f) for f in fields)}" for how, fields in (
                (bare, missing), ("the engine does not read", extra)) if fields)}


def placed(who: dict, figures: list[SimpleNamespace], catalogue: Catalogue) -> dict[str, object]:
    """Of the casualty the refusal names, and what of the laydown is for one like it: nothing is there of a kind of
    place that the laydown lacks. The engine has read the laydown by then, so every count in that is a whole number."""
    minutes = {field: f"{written(n)} minute{'' if n == 1 else 's'}" for field, n in who.items()}
    carers = [one for one in figures if one.field == f"{one.kind}.{catalogue.form(one.kind).get('also')}"]
    ventilated = {row["name"]: words.KINDS[row["module"]] for row in catalogue.pools if row.get("ventilated")}
    needed = [one for one in figures if one.counts in ventilated]
    fill = {"casualty": {field: written(value) for field, value in who.items()}, "minutes": minutes,
            "needs": listed(f"{minutes[n['field']]} of {words.LEVELS[n['kind']]}" for n in catalogue.forms["need"]),
            "care": tuple(one.path for one in carers), "ventilates": listed(dict.fromkeys(ventilated.values())),
            "ventilation": tuple(one.path for one in needed if not one.value)}
    if carers:
        fill["gives"] = listed(f"{one.place}, {one.name}: {one.wrote}" for one in carers)
    if needed:
        fill |= {"equipment": listed(one.name for one in needed),
                 "has": listed(count(one.value, words.RESOURCES[one.counts]) for one in needed)}
    if care := catalogue.level(who):
        fill |= {"level": words.LEVELS[care["kind"]], "needed": minutes[care["field"]],
                 "seat": f"platform.places.{care['place']}"}
    return fill


def amiss(field: str, least: str | None, listing: list[dict]) -> dict[str, str]:
    """Of a figure of the casualties that the engine refuses: what is written there for each it would refuse it of."""

    def fits(v: object) -> bool:
        if least is not None:
            return type(v) is int and v >= int(least)
        named = isinstance(v, str) and bool(v.strip()) and v.isprintable()
        return named and (field != "id" or bool(re.fullmatch("[A-Za-z0-9_.-]{1,64}", v)))

    wrong = [f"{written(c[field])} for casualty {written(c.get('id')) if field != 'id' else n}"
             for n, c in enumerate(listing, 1) if field in c and not fits(c[field])]
    return {"field": words.CASUALTY[field]} | ({"each": listed(wrong)} if wrong else {})
