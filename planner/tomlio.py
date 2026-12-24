"""Plain data written as TOML, and never a file. Pure: a table in, its text out.

It writes strings, whole numbers, true and false, lists, tables and lists of tables, which is all that a case file
holds. Anything else is refused by the name of the place it stands in, never written as something near it. What it wrote
is read back before it is given out, and must be equal to what it was given, type for type.
"""

from __future__ import annotations

import re
import tomllib

BARE = re.compile(r"[A-Za-z0-9_-]+")  # a key that needs no quotes
SHORT = {'"': '\\"', "\\": "\\\\", "\n": "\\n", "\t": "\\t", "\r": "\\r", "\b": "\\b", "\f": "\\f"}


class Unwritable(ValueError):
    """There is no TOML for this that reads back equal. str() names what it is and where it stands."""


def dumps(doc: dict) -> str:
    """A table as TOML."""
    if not isinstance(doc, dict):
        raise Unwritable(f"a {type(doc).__name__} is not a table")
    text = "\n".join(table(doc, ())).lstrip("\n") + "\n"
    try:
        back = tomllib.loads(text)
    except (ValueError, RecursionError) as exc:
        raise Unwritable(f"what was written does not read back: {exc}") from exc
    if not same(back, doc):
        raise Unwritable("what was written does not read back equal")
    return text


def same(one: object, other: object) -> bool:
    """Equal, and of the same types all through: true is not 1, and 1.0 is not 1."""
    if type(one) is not type(other):
        return False
    if isinstance(one, dict):
        return one.keys() == other.keys() and all(same(v, other[k]) for k, v in one.items())
    if isinstance(one, list):
        return len(one) == len(other) and all(map(same, one, other))
    return one == other


def tables(value: object) -> bool:
    """Whether a value is a list of tables, which TOML writes under a heading to each."""
    return isinstance(value, list) and bool(value) and all(isinstance(row, dict) for row in value)


def table(doc: dict, path: tuple) -> list[str]:
    """A table's lines: its own figures first, then the tables in it, each under its heading, as TOML needs. A table
    within a row of a list is written on one line, as the hand cases write it."""
    below = {k: v for k, v in doc.items() if tables(v) or isinstance(v, dict)}
    out = [f"{key(k, path)} = {value(v, (*path, k))}" for k, v in doc.items() if k not in below]
    for k, v in below.items():
        name = ".".join(key(step, path) for step in (*path, k))
        if isinstance(v, dict):
            out += ["", f"[{name}]", *table(v, (*path, k))]
        else:
            for n, row in enumerate(v):
                out += ["", f"[[{name}]]", *(f"{key(q, path)} = {value(w, (*path, k, n, q))}" for q, w in row.items())]
    return out


def key(name: object, path: tuple) -> str:
    if not isinstance(name, str):
        raise Unwritable(f"{where(path)}: a key has to be text, and {name!r} is not")
    return name if BARE.fullmatch(name) else text(name, path)


def value(v: object, path: tuple) -> str:
    """One value on one line."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        try:
            return str(v)
        except ValueError as exc:  # Python will not write out a number of thousands of digits
            raise Unwritable(f"{where(path)}: {exc}") from exc
    if isinstance(v, str):
        return text(v, path)
    if isinstance(v, list):
        return f"[{', '.join(value(x, (*path, n)) for n, x in enumerate(v))}]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{key(k, path)} = {value(x, (*path, k))}" for k, x in v.items()) + " }" if v else "{}"
    raise Unwritable(f"{where(path)}: a {type(v).__name__} ({v!r}) cannot be written")


def text(s: str, path: tuple) -> str:
    """A string in quotes, what TOML does not take as it stands written as its escape."""
    if any("\ud800" <= c <= "\udfff" for c in s):
        raise Unwritable(f"{where(path)}: {s!r} holds half a character, which no text file can")
    return '"' + "".join(SHORT.get(c) or (f"\\u{ord(c):04X}" if c < " " or c == "\x7f" else c) for c in s) + '"'


def where(path: tuple) -> str:
    return ".".join(map(str, path)) or "the table itself"
