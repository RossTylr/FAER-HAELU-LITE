"""What the engine refuses, told to a planner: every refusal a box or a file can reach, and one nobody has seen."""

from copy import deepcopy
from functools import cache
import re
import tomllib

import pytest

from planner import messages, run
from planner.catalogue import BIGGEST, Box, Catalogue
from planner.design import at, put
from planner.messages import TABLE, explain
from planner.tests.test_facts import NEVER
from planner.words import written

CATALOGUE = Catalogue(run.forms(), run.pools())
BASE = run.load("01_110")
ROWS = tomllib.loads((run.ROOT / "scripts" / "refusals.toml").read_text(encoding="utf-8"))["refusal"]
CASUALTY = {"id": ["", "a b", "é", "x" * 65, "B"], "type": ["", " ", "a\nb"], "arrives_min": [-1, 1.5, "0"],
            "arrives_resuscitated": [False], "priority": ["T4", ""], "surgery_min": [0], "packaging_min": [0],
            "handover_min": [0], "ventilated_after_surgery": ["yes"], "critical_care_need_min": [-1, 0, 200],
            "ward_need_min": [-1, 0, 200], "return_to_theatre_due_min": [0, 7, 100000]}

# what no box can write and a file may
FILE = {("name",): "", ("platform",): BASE["facility"]["platform"] * 2, ("policy", "send_on_when_fit"): False,
        ("policy", "surgery_reserves_itu_bay"): False, ("policy", "transfer"): "convoy", ("policy", "queue"): "lottery",
        ("policy", "admission"): "never", ("module", 1, "staff"): 3}


def tries(box: Box) -> list:
    """A spread of what may be written in a box."""
    return [*box.choices.values()] or ([0, 1, 2, 3, 4, 7, 60, 61, 999, BIGGEST] if box.kind == "number" else ["", "  "])


@cache
def refused() -> dict[str, tuple[Box | None, object, dict]]:
    """Every refusal reached by one change to the hand case the app opens on: in each box of its laydown, in each field
    of its casualties, and in what scripts/refusals.toml puts there. Each with the box and what was written in it."""
    found = {}

    def ask(raw: dict, box: Box | None = None, value: object = None) -> None:
        if said := run.refusal(raw):
            found.setdefault(said, (box, value, raw))

    for box in [box for part in CATALOGUE.parts(BASE["facility"]) for box in part.boxes]:
        for value in tries(box):
            ask(BASE | {"facility": put(BASE["facility"], box.path, value)}, box, value)
    for n in range(2):
        for field, values in CASUALTY.items():
            for value in values:
                ask(put(BASE, ("casualty", n, field), value))
    for raw in changed():
        ask(raw)
    ask(BASE | {"casualty": []})
    ask(BASE | {"casualty": [{k: v for k, v in c.items() if k != "type"} | {"blood": "O"} for c in BASE["casualty"]]})
    for path, value in FILE.items():
        ask(BASE | {"facility": put(BASE["facility"], path, value)})
    return found


def merged(there: object, given: object) -> object:
    """What a row of scripts/refusals.toml puts in place, in the way that file sets out."""
    if isinstance(there, list) and isinstance(given, dict):
        return [merged(row, given) for row in there]
    if isinstance(there, dict) and isinstance(given, dict):
        return {k: merged(v, given[k]) if k in given else v for k, v in there.items()}
    return deepcopy(given)


def changed() -> list[dict]:
    return [merged(BASE, row["put"]) for row in ROWS]


def test_every_refusal_a_box_can_reach_names_its_figure_and_repeats_what_was_written_under_that_box():
    reached = {said: found for said, found in refused().items() if found[0]}
    assert len(reached) > 25
    for said, (box, value, raw) in reached.items():
        told = explain(said, raw, CATALOGUE)
        assert told.words == said and box.path in told.about, said
        assert box.name in told.sentence and box.written(value) in told.sentence, (said, told.sentence)


def test_every_refusal_of_a_casualty_s_own_figure_repeats_what_was_written_and_names_whom_it_is_about():
    for n in range(2):
        for field, values in CASUALTY.items():
            for value in values:
                raw = put(BASE, ("casualty", n, field), value)
                if said := run.refusal(raw):
                    told = explain(said, raw, CATALOGUE)
                    assert told.sentence and written(value) in told.sentence, (said, told.sentence)
                    assert written(raw["casualty"][n]["id"]) in told.sentence or field == "id", told.sentence
                    assert not told.casualty or said.startswith(f"{told.casualty} "), said


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["says"])
def test_every_refusal_the_engine_is_held_to_has_a_sentence(row):
    raw = merged(BASE, row["put"])
    said = run.refusal(raw)
    assert said.endswith(row["says"]) and explain(said, raw, CATALOGUE).sentence


def test_no_row_of_the_table_is_for_words_the_engine_does_not_say():
    for row in TABLE["refusal"]:
        assert [said for said in refused() if re.fullmatch(row["says"], said, re.DOTALL)], row["says"]


def test_a_refusal_two_figures_make_stands_under_both_and_prefers_neither():
    facility = put(BASE["facility"], ("module", 1, "patients_per", "doctor_packaging"), 5)
    raw = BASE | {"facility": facility}
    told = explain(run.refusal(raw), raw, CATALOGUE)
    assert {path[-1] for path in told.about} == {"doctor_cover", "doctor_packaging"}
    assert "you wrote 5 and 4" in told.sentence and "needs both" in told.sentence


def test_a_refusal_that_a_laydown_and_a_casualty_make_together_names_the_casualty_and_the_place():
    raw = BASE | {"facility": put(BASE["facility"], ("platform", 0, "places", "critical_care"), 0)}
    told = explain(run.refusal(raw), raw, CATALOGUE)
    assert told.casualty == "A" and told.about == (("platform", 0, "places", "critical_care"),)
    assert told.sentence == ("Casualty A needs critical care and leaves in a place on the platform for that. ambulance, "
                             "critical care places on each trip: the model needs 1 or more. You wrote 0.")


def test_a_place_that_does_not_give_the_level_of_care_a_casualty_needs():
    raw = BASE | {"facility": put(BASE["facility"], ("module", 1, "stands_in_for"), [])}
    told = explain(run.refusal(raw), raw, CATALOGUE)
    assert told.casualty == "B" and "needs ward care after surgery" in told.sentence
    assert "You wrote itu bay, levels of care it gives: critical care." in told.sentence


@pytest.mark.parametrize("said", ["The well is dry", "A has two left feet", "", "Unsupported moon", "{wrote} needs"])
def test_a_refusal_nobody_has_seen_comes_out_word_for_word(said):
    told = explain(said, BASE, CATALOGUE)
    assert (told.words, told.sentence, told.about) == (said, "", ())
    assert told.casualty == ("A" if said.startswith("A ") else "")


@pytest.mark.parametrize("raw", [{}, {"facility": 3, "casualty": 4}, {"facility": {"module": [7], "platform": {},
                                 "policy": []}, "casualty": [None]}, {"facility": {}, "casualty": [{}]}])
def test_a_file_of_any_shape_gives_a_sentence_or_the_engine_s_words_and_never_a_traceback(raw):
    told = explain(run.refusal(raw), raw, CATALOGUE)
    assert told.words == run.refusal(raw) != ""


def test_no_sentence_gives_advice_a_verdict_or_an_outcome_and_every_slot_is_filled():
    for said, (_, _, raw) in refused().items():
        sentence = explain(said, raw, CATALOGUE).sentence
        assert not NEVER.search(sentence) and not re.search(r"[{}]|\bNone\b", sentence), sentence
    assert messages.TABLE is TABLE
