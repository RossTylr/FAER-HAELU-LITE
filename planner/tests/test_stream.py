"""The generator: the same question gives the same list, one figure of the question moves one thing, and what is drawn
lies in what was asked."""

from collections import Counter
from copy import deepcopy

import pytest

from planner import design, run, stream

OPENING = run.load("01_110")["casualty"]
FIRST = [("01", 293, "T2", 60), ("02", 382, "T3", 60), ("03", 388, "T2", 60), ("04", 489, "T2", 150)]
WHOLE = (55, "1bc721411ffe")


def spec(**changes: object) -> dict:
    """The kinds and the mix of the opening case, twenty a day for three days."""
    return stream.begun(OPENING) | {"seed": 7, "per_day": 20, "days": 3, "priority": {"T1": 1, "T2": 2, "T3": 1}} | changes


def without(rows: list[dict], *fields: str) -> list[dict]:
    return [{k: v for k, v in row.items() if k not in fields} for row in rows]


def test_the_same_specification_draws_the_same_list_and_another_seed_another():
    assert stream.draw(spec()) == stream.draw(deepcopy(spec()))
    assert stream.draw(spec()) != stream.draw(spec(seed=8))


def test_a_specification_draws_the_list_it_has_always_drawn():
    """A saved specification has to draw its list again in years to come, so the order of the draw is fixed here."""
    rows = stream.draw(spec())
    assert [(r["id"], r["arrives_min"], r["priority"], r["surgery_min"]) for r in rows[:4]] == FIRST
    assert (len(rows), design.digest(rows)) == WHOLE


def test_changing_the_mix_by_priority_moves_nothing_but_the_priorities():
    rows, others = stream.draw(spec()), stream.draw(spec(priority={"T1": 9, "T2": 0, "T3": 0}))
    assert without(rows, "priority") == without(others, "priority")
    assert {r["priority"] for r in others} == {"T1"} != {r["priority"] for r in rows}


def test_turning_one_figure_into_a_draw_moves_that_figure_alone():
    asked = spec()
    asked["kind"] = deepcopy(asked["kind"])
    asked["kind"][0]["packaging_min"] = {"least": 30, "greatest": 60}
    rows, others = stream.draw(spec()), stream.draw(asked)
    assert without(rows, "packaging_min") == without(others, "packaging_min") and rows != others


@pytest.mark.parametrize("asked", [{"least": 1, "greatest": 6}, {"least": 10, "greatest": 10},
                                   {"least": 0, "likeliest": 0, "greatest": 9},
                                   {"least": 30, "likeliest": 45, "greatest": 50}])
def test_a_drawn_figure_lies_in_what_was_asked_and_reaches_both_ends(asked):
    found = [stream.figure(asked, n / 10000) for n in range(10000)]
    assert (min(found), max(found)) == (asked["least"], asked["greatest"]) and {type(n) for n in found} == {int}
    if "likeliest" not in asked:
        assert len({round(n, -2) for n in Counter(found).values()}) == 1  # each as likely
    elif asked["greatest"] > asked["least"]:
        assert abs(sum(found) / 10000 - (asked["least"] + asked["likeliest"] + asked["greatest"]) / 3) < 0.1


def test_over_a_long_draw_the_shares_come_near_those_asked_for():
    asked = spec(per_day=200, days=100, kind=[kind | {"weight": w} for kind, w in zip(spec()["kind"], (1, 3, 0))])
    rows = stream.draw(asked)
    assert abs(len(rows) - 20000) < 500
    assert all(abs(n / len(rows) - share) < 0.02 for n, share in zip(
        (Counter(r["priority"] for r in rows)[p] for p in stream.PRIORITIES), (0.25, 0.5, 0.25)))
    assert abs(sum(r["ventilated_after_surgery"] for r in rows) / len(rows) - 0.25) < 0.02
    assert all("return_to_theatre_due_min" in r for r in rows if r["ventilated_after_surgery"])


def test_priority_and_kind_are_drawn_apart():
    found = {(r["priority"], r["critical_care_need_min"] > 0) for r in stream.draw(spec(per_day=60))}
    assert found == {(p, critical) for p in stream.PRIORITIES for critical in (True, False)}


def test_ids_are_counted_in_order_of_arrival_and_padded_so_that_they_sort_so():
    rows = stream.draw(spec(per_day=60))
    ids = [r["id"] for r in rows]
    assert len(rows) > 100 and ids == sorted(ids) and [int(i) for i in ids] == [*range(1, len(rows) + 1)]
    minutes = [r["arrives_min"] for r in rows]
    assert minutes == sorted(minutes) and 0 <= minutes[0] and minutes[-1] < 3 * stream.DAY


def test_every_drawn_row_is_one_the_engine_plays():
    raw = run.world("x", run.load("01_110")["facility"], "y", stream.draw(spec()))
    assert not run.refusal(raw) and run.play(raw)["state"]["status"] == "drained"


def test_the_kinds_of_a_list_are_its_different_casualties_weighted_by_how_often_they_occur():
    kinds = stream.kinds([*OPENING, OPENING[1] | {"id": "Z", "arrives_min": 9, "priority": "T3"}])
    assert [(k["type"], k["ventilated_after_surgery"], k["weight"]) for k in kinds] == [
        ("D1 blast polytrauma", True, 1), ("D3 limb gunshot wound", False, 2), ("D1 blast polytrauma", False, 1)]
    assert not any(field in kind for kind in kinds for field in stream.SELF)


@pytest.mark.parametrize("text, figure", [
    ("45", 45), (" 45 ", 45), ("30 to 60", {"least": 30, "greatest": 60}),
    ("30  to 60,likeliest 45", {"least": 30, "greatest": 60, "likeliest": 45}),
    ("", None), ("-3", None), ("4.5", None), ("30-60", None), ("30 to", None), ("a", None), ("٤٥", None),
    ("30, likeliest 45", None), ("9" * 16, None)])
def test_a_figure_is_read_as_a_planner_writes_it_and_written_as_it_is_read(text, figure):
    assert stream.asked(text) == figure
    assert figure is None or stream.asked(stream.written(figure)) == figure


@pytest.mark.parametrize("changes, words", [
    ({"per_day": 0}, "Casualties a day: 1 or more is asked for. You wrote 0."),
    ({"days": 0}, "Days: 1 or more is asked for. You wrote 0."),
    ({"per_day": 1.5}, "Casualties a day: a whole number is asked for. You wrote 1.5."),
    ({"days": -2}, "Days: 1 or more is asked for. You wrote -2."),
    ({"seed": 5 * 10**9}, "Seed: no figure over 1,000,000,000 is taken. You wrote 5,000,000,000."),
    ({"seed": float("inf")}, "Seed: a whole number is asked for. You wrote inf."),
    ({"priority": {"T1": 0.5, "T2": 1}}, "Weight of T1: a whole number is asked for. You wrote 0.5."),
    ({"kind": [{"weight": 2.5, "type": "x"}]}, "Kind 1, weight: a whole number is asked for. You wrote 2.5."),
    ({"kind": [{"weight": 1, "type": "x", "a": {"least": 1, "greatest": 10**9 + 1}}]},
     "Kind 1, a: no figure over 1,000,000,000 is taken. You wrote 1,000,000,001."),
    ({"kind": [{"weight": 1, "type": "x", "a": 10**9 + 1}]}, "Kind 1, a: no figure over 1,000,000,000 is taken."),
    ({"per_day": 101}, "You wrote 101 casualties a day and 3 for the days. That is 303 casualties, and a draw asks for 300"),
    ({"per_day": 1500}, "You wrote 1500 casualties a day and 3 for the days. That is 4,500 casualties"),
    ({"priority": {"T1": 0, "T2": 0, "T3": 0}}, "The mix by priority: every weight is 0"),
    ({"kind": [{"weight": 0, "type": "x"}]}, "The kinds of casualty: every weight is 0"),
    ({"kind": []}, "there is none in it to draw"),
    ({"kind": [{"weight": 1, "type": "x", "a": {"least": 9, "greatest": 3}}]},
     "Kind 1, a: the least, 9, is more than the greatest, 3."),
    ({"kind": [{"weight": 1, "type": "x", "a": {"least": 1440, "greatest": 1439}}]}, "the least, 1440, is more than"),
    ({"kind": [{"weight": 1, "type": "x", "a": {"least": 1, "likeliest": 9, "greatest": 3}}]},
     "Kind 1, a: the likeliest, 9, is not between the least, 1, and the greatest, 3.")])
def test_what_cannot_be_drawn_is_refused_in_a_sentence_that_repeats_what_was_written(changes, words):
    found, = stream.faults(spec(**changes))
    assert words in found


def test_a_draw_of_as_many_as_may_be_asked_for_is_not_refused():
    assert not stream.faults(spec(per_day=stream.MOST, days=1)) and not stream.faults(spec())


@pytest.mark.parametrize("bad", [None, [], {}, spec(seed="7"), spec(per_day=2.5), spec(priority=[1, 2, 3]),
                                 spec(kind=[]), spec(kind=[{"weight": 1}]), spec(kind=[{"weight": True, "type": "x"}]),
                                 spec(kind=[{"weight": 1, "type": "x", "a": {"least": 1}}]), spec(days=0),
                                 spec(kind=[{"weight": 1, "type": "x", "a": {"least": 1, "greatest": 2, "most": 3}}]),
                                 spec(kind=[{"weight": 1, "type": "x", "a": {"least": 1, "greatest": 2,
                                                                             "likeliest": "1"}}]),
                                 spec(priority={"T1": 1, "T9": 1}), spec(kind=[{"weight": 1, "type": "x", "id": "A"}]),
                                 {k: v for k, v in spec().items() if k != "seed"}])
def test_a_table_that_is_no_specification_is_told_from_one(bad):
    assert stream.sound(spec()) and not stream.sound(bad)


def test_asked_against_drawn_tells_the_list_it_is_given():
    rows = [{"priority": "T1", "type": "D3 limb gunshot wound"}] * 3 + [{"priority": "T3", "type": "other"}]
    assert stream.against(spec(), rows, {"critical care": 1, "ward care": 3}) == [
        ("casualties", "60 (20 a day for 3 days)", "4"), ("priority T1", "25%", "3, 75%"),
        ("priority T2", "50%", "0, 0%"), ("priority T3", "25%", "1, 25%"), ("type D1 blast polytrauma", "67%", "0, 0%"),
        ("type D3 limb gunshot wound", "33%", "3, 75%"), ("type other", "0%", "1, 25%"),
        ("level of care: critical care", "as the kinds need", "1, 25%"),
        ("level of care: ward care", "as the kinds need", "3, 75%")]
    unsaid = stream.against(spec(), [{"type": "T1"}], {})
    assert ("no priority yet", "0%", "1, 100%") in unsaid and ("type T1", "0%", "1, 100%") in unsaid
