"""What the engine refuses, told to a planner: every refusal a box or a file can reach, and one nobody has seen."""

from copy import deepcopy
from functools import cache
import re
import tomllib

import pytest

from planner import catalogue, messages, run, words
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
        ("policy", "admission"): "never", ("module", 1, "staff"): 3, ("route",): "nowhere"}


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


@pytest.mark.parametrize("row", ROWS, ids=lambda row: str(row["says"]))
def test_every_refusal_the_engine_is_held_to_has_a_sentence(row):
    """A row gives the words, or a list of which any will do."""
    raw, says = merged(BASE, row["put"]), row["says"]
    said = run.refusal(raw)
    assert said.endswith(tuple(says) if isinstance(says, list) else says) and explain(said, raw, CATALOGUE).sentence


def told(raw: dict) -> messages.Told:
    """What a planner reads of an input that is not played: the app's own refusal, or the engine's."""
    return messages.unasked(raw, CATALOGUE) or explain(run.refusal(raw), raw, CATALOGUE)


@pytest.mark.parametrize("typed, wrote", [(1.5, "1.5"), (-1, "-1"), (BIGGEST + 1, "1,000,000,001"),
                                          (5 * 10**9, "5,000,000,000"), (1e300, None)])
def test_a_figure_typed_with_a_fraction_below_nought_or_too_large_is_refused_by_name_and_as_it_was_typed(typed, wrote):
    """In every box that takes a number and every cell that takes one, whichever of the two refuses it."""
    typed = catalogue.typed(typed)
    boxes = [(part, box) for part in CATALOGUE.parts(BASE["facility"]) for box in part.boxes if box.kind == "number"]
    assert len(boxes) == 20
    for part, box in boxes:
        found = told(BASE | {"facility": put(BASE["facility"], box.path, typed)})
        assert box.path in found.about and f"{part.name}, {box.name}" in found.sentence, box.name
        assert wrote is None or wrote in found.sentence.replace("you wrote", "You wrote"), found.sentence
    fields = [f for f, v in BASE["casualty"][0].items() if type(v) is int]
    assert len(fields) == 7
    for field in fields:
        found = told(put(BASE, ("casualty", 0, field), typed))
        assert words.CASUALTY[field] in found.sentence and "asualty A" in found.sentence, field
        assert wrote is None or wrote in found.sentence, found.sentence


def test_a_figure_over_the_engine_s_last_minute_is_not_played_and_told_why_and_every_other_is_left_to_the_engine():
    """The engine would play it: only to that minute, and stop there with the run still going."""
    ready = BASE | {"facility": put(BASE["facility"], ("platform", 0, "ready_min"), 5 * 10**9)}
    assert run.refusal(ready) == "" and run.play(ready)["state"]["status"] == "pending"
    found = messages.unasked(ready, CATALOGUE)
    assert found == messages.Told("", "ambulance, ready from (minute): the model takes no figure over 1,000,000,000, the "
                                  "last minute it plays to. You wrote 5,000,000,000.", (("platform", 0, "ready_min"),))
    assert messages.unasked(put(BASE, ("casualty", 1, "surgery_min"), BIGGEST + 1), CATALOGUE).sentence == (
        "Casualty B, surgery (minutes): the model takes no figure over 1,000,000,000, the last minute it plays to. You "
        "wrote 1,000,000,001.")
    for raw in (BASE, put(BASE, ("casualty", 1, "surgery_min"), BIGGEST), put(BASE, ("casualty", 1, "surgery_min"), 1.5)):
        assert messages.unasked(raw, CATALOGUE) is None


@pytest.mark.parametrize("route, wrote", [("nowhere", '"nowhere"'), (["standard"], '["standard"]'), (True, "true")])
def test_a_route_neither_written_out_nor_kept_is_told_as_the_file_writes_it(route, wrote):
    found = told(BASE | {"facility": BASE["facility"] | {"route": route}})
    assert found.words.startswith("No route ") and f"The file says {wrote}, and no route in" in found.sentence


def test_a_kind_of_place_written_twice_is_named_with_how_many_of_a_kind_the_engine_plays():
    theatre, critical = BASE["facility"]["module"]
    assert told(BASE | {"facility": BASE["facility"] | {"module": [theatre, critical, theatre]}}).sentence == (
        "This laydown writes one kind of place twice: theatre. The engine plays no more than one place of each kind, with "
        "any number of units in it.")


def test_a_table_within_a_part_goes_by_what_stands_in_it_and_that_of_a_surgical_team_is_not_called_staff():
    """Ruling R31. The facility file calls both of these tables staff."""
    for n, part in enumerate(("theatre, surgical teams", "itu bay, staff")):
        raw = BASE | {"facility": put(BASE["facility"], ("module", n, "staff"), 3)}
        assert explain(run.refusal(raw), raw, CATALOGUE).sentence == (
            f"{part}: the model needs a table of figures there. What is written there is 3.")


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
