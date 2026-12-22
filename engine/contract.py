"""Resolve only the declared post-operative workflow. Reject everything else by field."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import tomllib

POOLS = Path(__file__).resolve().parent.parent / "data" / "pools.toml"


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def encode(x: object) -> bytes:
    return json.dumps(
        x, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def digest(x: object) -> str:
    return sha256(encode(x)).hexdigest()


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
    require(
        not missing and not extra,
        f"{label}: missing {sorted(missing)}, unsupported {sorted(extra)}",
    )


def number(value: int, name: str, low: int = 1) -> int:
    require(type(value) is int and value >= low, f"{name} needs an integer >= {low}")
    return value


def label(value: str, name: str) -> str:
    require(type(value) is str and bool(value.strip()) and value.isprintable(), f"Invalid {name}")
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
    table_reset: int
    bay_reset: int
    settle: int
    ready: int
    trip: int
    queue: str
    admission: str
    pack_points: int
    nursing: tuple[int, int, int]
    medical: tuple[int, int]
    capacities: tuple[tuple[str, int], ...]
    people: tuple[Person, ...]
    configuration: str

    def key(self) -> str:
        return digest(asdict(self))


def pool_rows(path: Path = POOLS) -> tuple[list[dict], dict[str, int]]:
    """The rows of data/pools.toml, each checked; and by each figure of the facility drawn in a pool, its scale."""
    raw = read(path)
    schema(raw, "pool", "pools")
    require(isinstance(raw["pool"], list) and len(raw["pool"]) > 0, "Expected a list of pools")
    for row in raw["pool"]:
        schema(row, "name module field counts least scale", "pool", "ventilated drawn")
        name, drawn = label(row["name"], "pool"), row.get("drawn", [])
        require([r.get("name") for r in raw["pool"]].count(name) == 1, f"The pool {name} is in two rows")
        require(isinstance(row["field"], list), f"The pool {name} needs field = [name, ...]")
        require(isinstance(row.get("ventilated", False), bool), f"The pool {name} needs ventilated = true or false")
        require(isinstance(drawn, list) and all(type(k) is str for k in drawn), f"The pool {name} needs drawn = [...]")
        number(row["least"], "least", 0), number(row["scale"], "scale"), label(row["counts"], "counts")
    scale = {k: row["scale"] for row in raw["pool"] for k in row.get("drawn", [])}
    require(len(scale) == sum(len(row.get("drawn", [])) for row in raw["pool"]), "A figure is drawn in two pools")
    return raw["pool"], scale


def pools(given: dict[str, dict], rows: list[dict], without: str = "") -> tuple[dict[str, int], tuple[str, ...]]:
    """The facility's capacities by pool: what one field of one module (given holds them by kind, with the platform)
    counts, or nought for the pool named without, times the pool's scale; and the pools a ventilated casualty needs."""
    capacities = {}
    for row in rows:
        name, part = row["name"], given
        for key in [row["module"], *row["field"]]:
            require(isinstance(part, dict) and label(key, "module or field") in part, f"The pool {name} has no {key}")
            part = part[key]
        capacities[name] = row["scale"] * number(0 if name == without else part, row["counts"], row["least"])
    return capacities, tuple(row["name"] for row in rows if row.get("ventilated", False))


def resolve(raw: dict, without: str = "") -> Plan:
    # without names a pool the facility is taken to give none of, as engine/case.py asks before a case is played
    rows, scale = pool_rows()
    schema(raw, "name facility casualty", "world")
    title = label(raw["name"], "name")
    f = raw["facility"]
    schema(f, "name module policy platform", "facility")
    label(f["name"], "facility.name")
    modules = f["module"]
    require(type(modules) is list and len(modules) == 2, "Expected theatre + critical_care modules")
    for row in modules:
        require(
            type(row) is dict and row.get("kind") in ("theatre", "critical_care"),
            "Unsupported module kind",
        )
    modules = {row["kind"]: row for row in modules}
    require(len(modules) == 2, "Duplicate module kind")
    op, b = modules["theatre"], modules["critical_care"]
    schema(op, "kind places staff turnaround_min", "theatre")
    schema(op["staff"], "surgical_team", "theatre.staff")
    schema(b, "kind name places ventilators staff patients_per stands_in_for turnaround_min", b["kind"])
    label(b["name"], f"{b['kind']}.name")
    schema(b["staff"], "nurse doctor", f"{b['kind']}.staff")
    require(b["stands_in_for"] in ([], ["ward"]), "Unsupported stands_in_for")
    ratios = b["patients_per"]
    schema(ratios, "nurse_ventilated nurse_not_ventilated doctor_cover doctor_packaging", "ratios")

    def points(k: str) -> int:
        n = number(ratios[k], k)
        require(scale[k] % n == 0, f"Non-integral points for {k}")
        return scale[k] // n

    policy = f["policy"]
    schema(
        policy,
        "fit_to_move_min send_on_when_fit surgery_reserves_itu_bay queue admission ward_nurse_points nonvent_packaging_points transfer",
        "policy",
    )
    for flag in ("send_on_when_fit", "surgery_reserves_itu_bay"):
        require(policy[flag] is True, f"Unsupported policy {flag}")
    require(policy["transfer"] == "single", "Only single-patient missions supported")
    require(policy["queue"] in ("priority_age", "age"), "Unsupported queue")
    require(policy["admission"] in ("coverage", "packaging_margin"), "Unsupported admission policy")
    settle = number(policy["fit_to_move_min"], "settle")
    pack_points = number(policy["nonvent_packaging_points"], "nonvent_packaging_points")
    require(pack_points <= scale["nonvent_packaging_points"], "Unsupported nonvent_packaging_points")
    nursing = (
        number(policy["ward_nurse_points"], "ward_nurse_points"),
        points("nurse_not_ventilated"),
        points("nurse_ventilated"),
    )
    medical = (points("doctor_cover"), points("doctor_packaging"))
    require(nursing[0] <= scale["ward_nurse_points"] and medical[1] >= medical[0], "Unsupported staff ratio")
    require(type(f["platform"]) is list and len(f["platform"]) == 1, "Expected one platform")
    v = f["platform"][0]
    schema(v, "name count ready_min round_trip_min places", "platform")
    label(v["name"], "platform.name")
    schema(v["places"], "critical_care stretcher", "platform.places")
    capacities, ventilation = pools({**modules, "platform": v}, rows, without)
    for k in v["places"]:
        number(v["places"][k], k, 0)
    jobs = []
    require(type(raw["casualty"]) is list and len(raw["casualty"]) > 0, "Expected casualty list")
    for r in raw["casualty"]:
        schema(
            r,
            "id type arrives_min arrives_resuscitated priority surgery_min ventilated_after_surgery critical_care_need_min ward_need_min packaging_min handover_min",
            "casualty",
            "return_to_theatre_due_min",
        )
        pid = label(r["id"], "id")
        require(bool(re.fullmatch("[A-Za-z0-9_.-]{1,64}", pid)), f"Invalid id {pid}")
        require(r["arrives_resuscitated"] is True, f"{pid} needs upstream resuscitation")
        require(r["priority"] in ("T1", "T2", "T3"), f"{pid} priority")
        vent = r["ventilated_after_surgery"]
        require(type(vent) is bool, f"{pid} ventilation flag")
        cc, ward = (
            number(r["critical_care_need_min"], "critical", 0),
            number(r["ward_need_min"], "ward", 0),
        )
        require(cc or (ward and "ward" in b["stands_in_for"]), f"{pid} no supported post-op place")
        require((cc or ward) > settle, f"{pid} next transition would occur before or at settling")
        require(
            not vent or (cc and all(capacities[p] for p in ventilation)),
            f"{pid} unsupported ventilation",
        )
        require(
            v["places"]["critical_care" if cc else "stretcher"] > 0, f"{pid} no suitable transport"
        )
        repeat = None
        if "return_to_theatre_due_min" in r:
            repeat = number(r["return_to_theatre_due_min"], "repeat")
            require(settle < repeat <= cc, f"{pid} local return to theatre unsupported")
        jobs.append(
            Person(
                pid,
                label(r["type"], "type"),
                number(r["arrives_min"], "arrival", 0),
                int(r["priority"][1]),
                number(r["surgery_min"], "surgery"),
                vent,
                cc,
                ward,
                repeat,
                number(r["packaging_min"], "packaging"),
                number(r["handover_min"], "handover"),
            )
        )
    require(len({j.id for j in jobs}) == len(jobs), "Duplicate casualty id")
    return Plan(
        title,
        number(op["turnaround_min"], f"{op['kind']} turnaround"),
        number(b["turnaround_min"], f"{b['kind']} turnaround"),
        settle,
        number(v["ready_min"], "ready", 0),
        number(v["round_trip_min"], "trip"),
        policy["queue"],
        policy["admission"],
        pack_points,
        nursing,
        medical,
        tuple(sorted(capacities.items())),
        tuple(sorted(jobs, key=lambda j: j.id)),
        digest(raw),
    )


def read(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))
