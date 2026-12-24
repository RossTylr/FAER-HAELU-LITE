"""Spike TOML writer for the subset a case uses: str, int, bool, lists, tables, arrays of tables. Standard library
only. dumps() refuses to return text that tomllib does not read back to exactly the value given."""
from __future__ import annotations
import json
import re
import tomllib

BARE = re.compile(r"[A-Za-z0-9_-]+")


def _key(k: str) -> str:
    return k if BARE.fullmatch(k) else json.dumps(k, ensure_ascii=False)


def _inline(v: object) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)  # a JSON string is a valid TOML basic string for printable text
    if isinstance(v, list):
        return "[" + ", ".join(_inline(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{_key(k)} = {_inline(x)}" for k, x in v.items()) + " }" if v else "{}"
    raise TypeError(f"cannot write {type(v).__name__} to TOML")


def _aot(v: object) -> bool:
    return isinstance(v, list) and bool(v) and all(isinstance(x, dict) for x in v)


def _table(d: dict, path: tuple[str, ...], out: list[str], depth: int) -> None:
    """Scalars and small tables first, then sub-tables, then arrays of tables: the order TOML needs."""
    nested = depth < 2  # below [facility.x] everything is written inline, as the hand cases do
    for k, v in d.items():
        if not ((nested and isinstance(v, dict)) or (nested and _aot(v))):
            out.append(f"{_key(k)} = {_inline(v)}")
    for k, v in d.items():
        if nested and isinstance(v, dict):
            out += ["", "[" + ".".join(map(_key, path + (k,))) + "]"]
            _table(v, path + (k,), out, depth + 1)
    for k, v in d.items():
        if nested and _aot(v):
            for row in v:
                out += ["", "[[" + ".".join(map(_key, path + (k,))) + "]]"]
                _table(row, path + (k,), out, depth + 1)


def dumps(doc: dict, header: str = "") -> str:
    out = [f"# {line}" for line in header.splitlines()]
    _table(doc, (), out, 0)
    text = "\n".join(out) + "\n"
    if tomllib.loads(text) != doc:
        raise ValueError("TOML writer did not round-trip; nothing written")
    return text
