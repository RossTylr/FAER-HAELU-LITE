"""A laydown and what may be done to it: that nothing is changed where it stands, and that what differs is named."""

from copy import deepcopy

import pytest

from planner import run
from planner.catalogue import Catalogue
from planner.design import Laydown, at, copied, differs, edited, misnamed
from planner.tests.support import PLAYED


def facility(case: str = "01_110") -> dict:
    return run.load(case)["facility"]


def test_an_edit_gives_a_new_laydown_and_leaves_the_one_it_was_made_from_as_it_was():
    source = Laydown("01_110", facility(), own=True)
    design = copied(source, "mine")
    for box in Catalogue(run.forms(), run.pools()).boxes("critical_care", ("module", 1)):
        value = {"number": 9, "text": "pod"}.get(box.kind, [])
        changed = edited(design, box.path, value)
        assert at(changed.facility, box.path) == value != at(design.facility, box.path)
        assert [path for path, *_ in differs(design.facility, changed.facility)] == [box.path]
        assert source.facility == facility() and design.facility == facility() | {"name": "mine"}
        assert design.copied == ("01_110", facility()) == changed.copied


def test_a_copy_goes_by_its_own_name_keeps_what_it_was_copied_from_and_is_the_planner_s_to_change():
    source = Laydown("01_110", facility(), own=True, assumed=(("policy", "queue"), ("policy", "admission")))
    design = copied(source, "mine")
    assert design.name == design.facility["name"] == "mine" and not design.own
    source.facility["module"][0]["places"] = 5  # what it was copied from is kept as it then was
    assert design.copied[1]["module"][0]["places"] == 1
    assert design.assumed == source.assumed
    assert edited(design, ("policy", "admission"), "coverage").assumed == (("policy", "queue"),)  # now it is stated


@pytest.mark.parametrize("case", PLAYED)
def test_a_facility_does_not_differ_from_itself(case):
    assert differs(facility(case), deepcopy(facility(case))) == []


def test_what_differs_is_each_figure_by_where_it_stands_with_what_it_was_and_is():
    assert differs(facility("01_110"), facility("s0_110_two_bays")) == [
        (("name",), "1/1/0", facility("s0_110_two_bays")["name"]), (("module", 1, "places"), 1, 2),
        (("module", 1, "staff", "nurse"), 1, 2)]


@pytest.mark.parametrize("before, after, found", [
    ({"a": 1}, {}, [("a", 1, None)]), ({}, {"a": {"b": 1, "c": 2}}, [("a.b", None, 1), ("a.c", None, 2)]),
    ({"a": 1}, {"a": True}, [("a", 1, True)]), ({"a": []}, {"a": ["ward"]}, [("a", [], ["ward"])]),
    ({"a": {}}, {}, [("a", {}, None)]), ({"a": {"b": 1}}, {"a": 1}, [("a", {"b": 1}, 1)]),
    ({"m": [{"kind": "x", "n": 1}, {"kind": "y", "n": 2}]}, {"m": [{"kind": "y", "n": 3}, {"kind": "x", "n": 1}]},
     [("m.0.n", 2, 3)]),
    ({"m": [{"kind": "x", "n": 1}]}, {"m": [{"kind": "x", "n": 1}, {"kind": "z", "n": 4}]},
     [("m.1.kind", None, "z"), ("m.1.n", None, 4)]),
    ({"p": [{"n": 1}, {"n": 2}]}, {"p": [{"n": 1}]}, [("p.1.n", 2, None)]),
    ({"m": [{"kind": "x", "n": 1}, {"kind": "y", "n": 2}]}, {"m": [{"kind": "y"}]},
     [("m.1.n", 2, None), ("m.0.kind", "x", None), ("m.0.n", 1, None)])])
def test_what_one_of_two_does_not_have_and_the_same_places_in_another_order(before, after, found):
    told = [(".".join(map(str, path)), was, now) for path, was, now in differs(before, after)]
    assert told == found and [type(x) for t in told for x in t] == [type(x) for t in found for x in t]


@pytest.mark.parametrize("name", ["", "   ", "two\nlines", "bell\x07", "01_110"])
def test_a_laydown_goes_by_one_line_that_nothing_else_goes_by(name):
    assert misnamed(name, ["01_110"])
    assert not misnamed("R2E, two bays (Łódź)", ["01_110"])
