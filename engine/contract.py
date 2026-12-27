"""Resolve an input to the plan it is played by. Refuse, by field, whatever the engine does not play."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import tomllib

POOLS = Path(__file__).resolve().parent.parent / "data" / "pools.toml"
# data/route.toml plays a facility that carries no route of its own; data/routes/ holds the routes one may name
FACILITY, ROUTE, ROUTES = (POOLS.with_name(name) for name in ("facility.toml", "route.toml", "routes"))


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def encode(x: object) -> bytes:
    return json.dumps(
        x, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def digest(x: object) -> str:
    return sha256(encode(x)).hexdigest()


def unordered(v: object) -> object:
    """v again, every list of tables in it, at any depth, in one order: the order of their rows changes no run."""
    if isinstance(v, dict):
        return {k: unordered(x) for k, x in v.items()}
    items = [unordered(x) for x in v] if isinstance(v, list) else v
    return sorted(items, key=encode) if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) else items


def loads(raw: bytes) -> dict:
    def unique(pairs: list) -> dict:
        require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
        return dict(pairs)

    data = json.loads(raw, object_pairs_hook=unique)
    require(type(data) is dict, "Expected an object")
    encode(data)
    return data


def schema(row: dict, keys: str, label: str, optional: str = "") -> None:
    require(type(row) is dict, f"Expected {label} = {{...}}")
    need = set(keys.split())
    missing = need - row.keys()
    extra = row.keys() - need - set(optional.split())
    require(not missing and not extra, f"{label}: missing {sorted(missing)}, unsupported {sorted(extra)}")


def number(value: int, name: str, low: int = 1, high: int | None = None) -> int:
    require(type(value) is int and value >= low, f"{name} needs an integer >= {low}")
    require(high is None or value <= high, f"Unsupported {name}")
    return value


def label(value: str, name: str, bars: str = "") -> str:
    """A name: printable, not blank, and with none of bars in it (a line is written "request/pool=n,pool=n")."""
    named = type(value) is str and bool(value.strip()) and value.isprintable()
    require(named and not set(value) & set(bars), f"Invalid {name}")
    return value


@dataclass(frozen=True)
class Person:
    id: str
    type: str
    entry: int
    priority: int
    surgery: int
    vent: bool
    critical: int
    ward: int
    repeat: int | None
    pack: int
    handover: int


@dataclass(frozen=True)
class Plan:
    title: str
    figures: dict[str, int | tuple[int, ...]]  # the facility's, by the names data/facility.toml gives them
    queue: str
    admission: str
    capacities: tuple[tuple[str, int], ...]
    measured: tuple[str, ...]  # the pools no request waits for: drawn beyond what the facility has if it comes to that
    people: tuple[Person, ...]
    route: dict  # the route it is played by, as its table is written
    configuration: str  # the input as given but for the route, as one digest
    rules: str  # what data/pools.toml and data/facility.toml say, their rows in any order, as one digest

    # What a plan is played by, whatever the order of the rows of each table: the identity a saved state carries.
    # data/assumptions.toml only fills in a case's input, which configuration covers as given.
    def key(self) -> str:
        return digest(unordered(asdict(self)))


def stated(plan: Plan, j: Person | None, whose: str, which: str) -> object:
    """One figure of the patient or the facility, as the plan holds it. With no patient, the facility's only."""
    known = {"casualty": vars(j) if j else {}, "facility": plan.figures}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return known[whose][which]


def figure(plan: Plan, j: Person | None, whose: str, which: str, *index: int) -> int:
    """One whole-number figure of the patient or the facility, or one item of a list of such figures."""
    value = stated(plan, j, whose, which)
    for k in index:
        require(isinstance(value, tuple) and k < len(value), f"No such item: {whose} {which} {k}")
        value = value[k]
    return number(value, which, 0)


def read_when(test: object) -> dict[str, bool]:
    """The figures a patient must have for a row: each, and whether it must be other than nought or false."""
    require(isinstance(test, dict) and all(isinstance(v, bool) for v in test.values()), "Expected when = {k = bool}")
    return {label(k, "figure"): v for k, v in test.items()}


def suits(j: Person | None, when: dict[str, bool]) -> bool:
    """Whether the patient has the figures a row is for: each is other than nought or false, or nought or false, as the
    row says. A row that names none is for everybody, and so for a holder that is no patient (None)."""
    own = {k: v for k, v in vars(j).items() if v is None or isinstance(v, int)} if j else {}
    unknown = sorted(when.keys() - own.keys())
    require(not unknown, f"No such figure of the patient: {unknown}")
    return all(bool(own[k]) == v for k, v in when.items())


def pool_rows(path: Path = POOLS) -> tuple[list[dict], dict[str, int]]:
    """The rows of data/pools.toml, each checked; and by each field or ratio drawn in a pool, the pool's scale."""
    raw = read(path)
    schema(raw, "pool", "pools")
    require(isinstance(raw["pool"], list) and len(raw["pool"]) > 0, "Expected a list of pools")
    for row in raw["pool"]:
        schema(row, "name module field counts least scale", "pool", "ventilated limits drawn plus")
        name, drawn, plus = label(row["name"], "pool", "/,="), row.get("drawn", []), row.get("plus", {})
        require([r.get("name") for r in raw["pool"]].count(name) == 1, f"The pool {name} is in two rows")
        require(isinstance(row["field"], list), f"The pool {name} needs field = [name, ...]")
        for flag in ("ventilated", "limits"):
            require(flag not in row or isinstance(row[flag], bool), f"The pool {name} needs {flag} = true or false")
        require(isinstance(drawn, list) and all(type(k) is str for k in drawn), f"The pool {name} needs drawn = [...]")
        require(type(plus) is dict, f"The pool {name} needs plus = {{field = counts}}")
        label(row["module"], "module")
        for counts in (row["counts"], *plus.values()):
            label(counts, "counts")
        number(row["least"], "least", 0), number(row["scale"], "scale")
    scale = {k: row["scale"] for row in raw["pool"] for k in row.get("drawn", [])}
    require(len(scale) == sum(len(row.get("drawn", [])) for row in raw["pool"]), "A figure is drawn in two pools")
    return raw["pool"], scale


def pools(given: dict[str, dict], rows: list[dict]) -> tuple[dict[str, int], bool]:
    """The facility's capacities by pool: what one field of one module (given holds them by kind, with the platform)
    counts, and any that add to it, times the pool's scale; a kind it lacks gives it no pool. And whether it has each
    pool to ventilate."""
    capacities = {}
    for row in (row for row in rows if row["module"] in given):
        name, more = row["name"], [([key], counts, 0) for key, counts in row.get("plus", {}).items()]
        capacities[name] = 0
        for path, counts, least in [(row["field"], row["counts"], row["least"]), *more]:
            part = given[row["module"]]
            for key in path:
                require(isinstance(part, dict) and label(key, "field") in part, f"The pool {name} has no {key}")
                part = part[key]
            capacities[name] += row["scale"] * number(part, counts, least)
    return capacities, all(capacities.get(row["name"]) for row in rows if row.get("ventilated", False))


def facility_rows(path: Path = FACILITY) -> dict:
    """data/facility.toml, each row checked, alone and then beside the others and data/pools.toml."""
    raw = read(path)
    schema(raw, "module platform policy figure need", "data/facility.toml")
    for part, keys, optional in (("module", "kind count fields", "check figures ratios also"),
                                 ("figure", "name items", "rising"), ("need", "field figure when kind place", "")):
        require(isinstance(raw[part], list) and len(raw[part]) > 0, f"Expected [[{part}]] rows")
        for row in raw[part]:
            schema(row, keys, f"[[{part}]]", optional)
    for part in ("platform", "policy"):
        schema(raw[part], "fields", f"[{part}]", "check figures")
    forms = [(row["kind"], row) for row in raw["module"]] + [(part, raw[part]) for part in ("platform", "policy")]
    for part, form in forms:
        number(form.get("count", 1), "count", 1, 1)  # one module of each kind is read
        require(type(form.get("figures", {})) is dict, f"Expected {part}.figures = {{...}}")
        for name, row in form.get("figures", {}).items():
            schema(row, "field label least", f"figures.{name}", "drawn")
            require(row["field"] in form["fields"].split(), f"The figure {name} of {part} has no {row['field']}")
            number(row["least"], f"figures.{name}.least", 0)
            require(type(row.get("drawn", False)) is bool, f"The figure {name} of {part} needs drawn = true or false")
    require("settle" in raw["policy"].get("figures", {}), "The policy gives no figure settle")
    given = [(name, row) for _, form in forms for name, row in form.get("figures", {}).items()]
    ratios = [k for _, f in forms for k in f.get("check", {}).get(f.get("ratios"), {}).get("keys", "").split()]
    for what, names in (("Kinds of place", [part for part, _ in forms]), ("Staff ratios", ratios),
                        ("Figures", [row["name"] for row in raw["figure"]] + [name for name, _ in given])):
        twice = sorted({name for name in names if names.count(name) > 1})
        require(not twice, f"{what} given twice: {twice}")
    # both tables say what is drawn in a pool, so that a slip in either is refused and no figure loses its cap unseen
    drawn = [k for row in raw["figure"] for k in row["items"]] + [row["field"] for _, row in given if row.get("drawn")]
    rows, scale = pool_rows()
    schema(scale, " ".join(drawn), "Drawn in data/pools.toml, by data/facility.toml")
    stray = sorted({row["module"] for row in rows} - {part for part, _ in forms if part != "policy"})
    require(not stray, f"Modules of data/pools.toml that data/facility.toml does not list: {stray}")
    return raw


def written(row: object, form: dict, name: str) -> None:
    """One part of the facility file, in the form data/facility.toml gives it: exactly the fields listed, then each
    field checked in the order listed, as a name, as holding exactly the keys listed, or as one of the values."""
    schema(row, form["fields"], name)
    for key, check in form.get("check", {}).items():
        if "keys" in check:
            schema(row[key], check["keys"], check["label"])
        elif "among" in check:
            require(row[key] in check["among"], f"Unsupported {check['label']}")
        else:
            label(row[key], check["label"])


def modules(given: object, kinds: list[dict]) -> list[tuple[dict, dict]]:
    """Each module of the facility, written as its kind is, beside the form of its kind and in the order
    data/facility.toml lists them. It may lack any kind; one module of each is read, so two of one kind are refused."""
    require(type(given) is list, "Expected module list")
    for row in given:
        require(type(row) is dict and row.get("kind") in [form["kind"] for form in kinds], "Unsupported module kind")
    found = {row["kind"]: row for row in given}
    require(len(found) == len(given), "Duplicate module kind")
    held = [(form, found[form["kind"]]) for form in kinds if form["kind"] in found]
    for form, row in held:
        written(row, form, form["kind"])
    return held


def read_figures(part: dict, form: dict, scale: dict[str, int]) -> dict[str, int]:
    """The figures of the plan that one part of the facility gives, by name, as its form in data/facility.toml says."""
    return {name: number(part[row["field"]], row["label"], row["least"], scale.get(row["field"]))
            for name, row in form.get("figures", {}).items()}


def staffing(figures: list[dict], ratio: dict, policy: dict, scale: dict[str, int]) -> dict[str, tuple[int, ...]]:
    """Each figure of the plan made of staff points, by name, from its items in order: a staff ratio gives scale /
    ratio points and must divide scale; any other item is a field of the policy, in points. No item the facility gives
    may be over scale, nor under the one before in a rising figure. A figure with a ratio it lacks is left out."""
    points, items = {}, [k for row in figures for k in row["items"] if k in ratio or k in policy]
    for k in items:
        n = number(ratio[k] if k in ratio else policy[k], k)
        require(k not in ratio or scale[k] % n == 0, f"Non-integral points for {k}")
        points[k] = scale[k] // n if k in ratio else n
    found = [(row, tuple(points[k] for k in row["items"] if k in points)) for row in figures]
    rises = all(list(v) == sorted(v) for row, v in found if row.get("rising"))
    require(rises and all(p <= scale[k] for k, p in points.items()), "Unsupported staff ratio")
    return {row["name"]: v for row, v in found if len(v) == len(row["items"])}


def read_policy(policy: dict, form: dict) -> None:
    """The facility's policy, each setting checked. The figures it gives are read by read_figures."""
    written(policy, form, "policy")
    for flag in ("send_on_when_fit", "surgery_reserves_itu_bay"):
        require(policy[flag] is True, f"Unsupported policy {flag}")
    require(policy["transfer"] == "single", "Only single-patient missions supported")
    require(policy["queue"] in ("priority_age", "age"), "Unsupported queue")
    require(policy["admission"] in ("coverage", "packaging_margin"), "Unsupported admission policy")


def read_facility(f: dict, spec: dict, rows: list[dict], scale: dict[str, int]) -> tuple[list, dict, dict, set, bool]:
    """The facility, each part checked in turn: its modules and its platform, each beside its form, the figures of its
    policy and its staff, its capacities, the kinds of place it gives care in, and whether it can ventilate."""
    schema(f, "name module policy platform", "facility", "route")
    label(f["name"], "facility.name")
    held = modules(f["module"], spec["module"])
    read_policy(f["policy"], spec["policy"])
    ratio = {k: n for form, row in held if "ratios" in form for k, n in row[form["ratios"]].items()}
    figures = read_figures(f["policy"], spec["policy"], scale) | staffing(spec["figure"], ratio, f["policy"], scale)
    require(type(f["platform"]) is list and len(f["platform"]) == 1, "Expected one platform")
    v = f["platform"][0]
    written(v, spec["platform"], "platform")
    capacities, ventilates = pools({form["kind"]: row for form, row in held} | {"platform": v}, rows)
    for k in v["places"]:
        number(v["places"][k], k, 0)
    # the kinds of place the facility gives care in: each module's own kind, and each kind it stands in for
    placed = {k for form, row in held for k in [form["kind"], *row.get(form.get("also"), [])]}
    return [*held, (spec["platform"], v)], figures, capacities, placed, ventilates


def read_casualties(given: object, need: list[dict], settle: int, placed: set, places: dict, ventilates: bool) -> list:
    """The casualties as people of the plan, each checked against the facility: its fields, and the one level of care
    it is placed for, which the facility gives, lasting longer than settling, with a place to leave in."""
    # HC-12: a facility that gives none of these levels packages and sends on, so no place here, no length of care and
    # no time of a return is asked about. Still refused: needs that do not fit exactly one level, ventilation without a
    # critical need or the pools for it, no place on the platform; and in flow.py a route that asks for a pool it lacks
    jobs, sent = [], placed.isdisjoint(n["kind"] for n in need)
    require(type(given) is list and len(given) > 0, "Expected casualty list")
    fields = " ".join(["id type arrives_min arrives_resuscitated priority surgery_min ventilated_after_surgery",
                       "packaging_min handover_min", *(n["field"] for n in need)])
    for r in given:
        schema(r, fields, "casualty", "return_to_theatre_due_min")
        pid = label(r["id"], "id")
        require(bool(re.fullmatch("[A-Za-z0-9_.-]{1,64}", pid)), f"Invalid id {pid}")
        require(r["arrives_resuscitated"] is True, f"{pid} needs upstream resuscitation")
        require(r["priority"] in ("T1", "T2", "T3"), f"{pid} priority")
        vent = r["ventilated_after_surgery"]
        require(type(vent) is bool, f"{pid} ventilation flag")
        # the minutes of each level of care the casualty needs, and the one level it is placed for
        care = {n["figure"]: number(r[n["field"]], n["figure"], 0) for n in need}
        level = [n for n in need if all(bool(care[k]) == want for k, want in n["when"].items())]
        require(len(level) == 1 and (sent or level[0]["kind"] in placed), f"{pid} no supported post-op place")
        require(sent or care[level[0]["figure"]] > settle, f"{pid} next transition would occur before or at settling")
        cc = care["critical"]
        require(not vent or (cc and ventilates), f"{pid} unsupported ventilation")
        require(places[level[0]["place"]] > 0, f"{pid} no suitable transport")
        repeat = None
        if "return_to_theatre_due_min" in r:
            repeat = number(r["return_to_theatre_due_min"], "repeat")
            require(sent or settle < repeat <= cc, f"{pid} local return unsupported")
        jobs.append(Person(
            pid, label(r["type"], "type"), number(r["arrives_min"], "arrival", 0), int(r["priority"][1]),
            number(r["surgery_min"], "surgery"), vent, **care, repeat=repeat,
            pack=number(r["packaging_min"], "packaging"), handover=number(r["handover_min"], "handover"),
        ))
    require(len({j.id for j in jobs}) == len(jobs), "Duplicate casualty id")
    return jobs


def routed(raw: dict) -> dict:
    """The input again, with the route its facility names, a file of data/routes/, in the place of the name. Any other
    input is given back as it is: its facility writes its own route out, or carries none."""
    facility = raw.get("facility")
    if type(facility) is not dict or type(facility.get("route", {})) is dict:
        return raw
    name, files = facility["route"], {path.stem: path for path in ROUTES.glob("*.toml")}
    require(type(name) is str and name in files, f"No route {name!r:.80} in data/routes/, nor one written out")
    return {**raw, "facility": {**facility, "route": read(files[name])}}


def resolve(raw: dict) -> Plan:
    (rows, scale), spec = pool_rows(), facility_rows()
    schema(raw, "name facility casualty", "world")
    title, raw = label(raw["name"], "name"), routed(raw)
    facility = raw["facility"]
    parts, figures, capacities, placed, ventilates = read_facility(facility, spec, rows, scale)
    policy, places = facility["policy"], facility["platform"][0]["places"]
    jobs = read_casualties(raw["casualty"], spec["need"], figures["settle"], placed, places, ventilates)
    # after the casualties: of two faults in an input, one of theirs is named before one of these
    for form, part in parts:
        figures |= read_figures(part, form, scale)
    return Plan(
        title, figures, queue=policy["queue"], admission=policy["admission"],
        capacities=tuple(sorted(capacities.items())), people=tuple(sorted(jobs, key=lambda j: j.id)),
        measured=tuple(sorted(r["name"] for r in rows if r["name"] in capacities and not r.get("limits", True))),
        route=facility["route"] if "route" in facility else read(ROUTE),
        configuration=digest({**raw, "facility": {k: v for k, v in facility.items() if k != "route"}}),
        rules=digest([unordered(read(path)) for path in (POOLS, FACILITY)]),
    )


def read(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))
