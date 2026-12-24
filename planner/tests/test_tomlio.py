"""The writer: that a file read back is what was in hand, type for type, or that nothing is written at all."""

from datetime import date
import tomllib

import pytest

from planner import run
from planner.tomlio import Unwritable, dumps, same


@pytest.mark.parametrize("case", run.cases())
def test_every_case_file_goes_through_the_writer_and_comes_back_equal(case):
    doc = tomllib.loads((run.CASES / f"{case}.toml").read_text(encoding="utf-8"))
    assert same(tomllib.loads(dumps(doc)), doc)


HARD = ['"quoted"', "back\\slash\\n", "two\nlines\r\nand\ttabs", "\x00\x07\x1b\x1f\x7f\b\f", "'''", '"""', "# not a note",
        "[not.a.table]", " spaces ", "", "Łódź, Ωμέγα, дом, 病院, مستشفى, \U0001f691", "\u2028\u00a0\ufeff", "a = 1"]


@pytest.mark.parametrize("text", HARD)
def test_any_text_comes_back_as_it_was_as_a_value_and_as_a_key(text):
    doc = {"value": text, text: 1, "table": {text: {text: text}}, "rows": [{text: [text, {"in": text}]}]}
    assert same(tomllib.loads(dumps(doc)), doc)


def test_the_shapes_a_file_may_hold_come_back_as_they_were():
    doc = {"empty": {}, "none": [], "yes": True, "no": False, "whole": -7, "large": 2**62, "a.b": {"c d": {"e": 1}},
           "deep": [[1, [2]], []], "mixed": [1, {"a": [{"b": 2}]}], "rows": [{}, {"kind": "x", "in": {"y": {}}}]}
    assert same(tomllib.loads(dumps(doc)), doc)


@pytest.mark.parametrize("doc, where", [
    ({"facility": {"module": [{"places": 1.5}]}}, "facility.module.0.places"), ({"a": {"b": None}}, "a.b"),
    ({"a": [1, date(2026, 12, 24)]}, "a.1"), ({"a": (1, 2)}, "a"), ({"a": {1: 2}}, "a"), ({"a": "\ud800"}, "a"),
    ({"a": {"\udfff": 1}}, "a"), ({"a": 10**5000}, "a"), ({"a": float("nan")}, "a"), ({"a": {1, 2}}, "a")])
def test_what_cannot_be_written_is_refused_by_name_and_not_written_as_something_near_it(doc, where):
    with pytest.raises(Unwritable) as said:
        dumps(doc)
    assert str(said.value).startswith(f"{where}: ")


def test_what_reads_back_as_something_else_is_not_given_out(monkeypatch):
    """The last word is the reader's: a fault in the writer itself is caught before a file is made of it."""
    monkeypatch.setattr("planner.tomlio.text", lambda s, path: '"another"')
    with pytest.raises(Unwritable):
        dumps({"a": "one"})
    with pytest.raises(Unwritable):
        dumps([1])


def test_equal_means_of_one_type_all_through():
    assert same({"a": [1, {"b": True}]}, {"a": [1, {"b": True}]})
    for one, other in ((1, True), (0, False), (1, 1.0), ([1], (1,)), ({"a": 1}, {"a": 1, "b": 2}), ([1], [1, 1])):
        assert not same(one, other) and not same({"in": one}, {"in": other}) and not same([one], [other])
