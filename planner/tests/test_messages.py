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
from planner.tests.support import KINDS, NOBODY_TO, ONE_BED, SENT_ON, SURGE, WAYS, holding
from planner.tests.test_facts import NEVER
from planner.words import written

CATALOGUE = Catalogue(run.forms(), run.pools(), run.routes())
BASE = run.load("01_110")
# hand case 13, with B due back in theatre an hour after it is fit to step down to the ward
WARDED = put(run.load(SURGE), ("casualty", 0, "return_to_theatre_due_min"), 300)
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


def says(raw: dict) -> str:
    """What the engine says of an input that it refuses, whether as it reads it or as it begins to play it; "" for one it
    plays."""
    try:
        run.play(raw)
    except run.Refused as said:
        return str(said)
    return ""


@cache
def refused() -> dict[str, tuple[Box | None, object, dict]]:
    """Every refusal reached by one change to the hand case the app opens on, or to the one with a ward: in each box of
    its laydown, in each field of its casualties, in its route, and in what scripts/refusals.toml puts there. Each with the
    box and what was written in it."""
    found = {}

    def ask(raw: dict, box: Box | None = None, value: object = None) -> None:
        if said := says(raw):
            found.setdefault(said, (box, value, raw))

    for base in (BASE, WARDED):
        for box in [box for part in CATALOGUE.parts(base["facility"]) for box in part.boxes]:
            for value in tries(box):
                ask(base | {"facility": put(base["facility"], box.path, value)}, box, value)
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
    ask(WARDED | {"facility": WARDED["facility"] | {"route": CATALOGUE.routes[""]}})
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
    assert len(reached) > 28 and {box.path[1] for box, *_ in reached.values() if box.path[0] == "module"} == {0, 1, 2}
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
    raw, given = merged(BASE, row["put"]), row["says"]
    said = says(raw)
    assert said.endswith(tuple(given) if isinstance(given, list) else given) and explain(said, raw, CATALOGUE).sentence


def told(raw: dict) -> messages.Told:
    """What a planner reads of an input that is not played: the app's own refusal, or the engine's."""
    return messages.unasked(raw, CATALOGUE) or explain(run.refusal(raw), raw, CATALOGUE)


@pytest.mark.parametrize("typed, wrote", [(1.5, "1.5"), (-1, "-1"), (BIGGEST + 1, "1,000,000,001"),
                                          (5 * 10**9, "5,000,000,000"), (1e300, None)])
def test_a_figure_typed_with_a_fraction_below_nought_or_too_large_is_refused_by_name_and_as_it_was_typed(typed, wrote):
    """In every box that takes a number and every cell that takes one, whichever of the two refuses it. A ward has four
    such boxes."""
    typed = catalogue.typed(typed)
    for base, many in ((BASE, 20), (WARDED, 24)):
        boxes = [(part, box) for part in CATALOGUE.parts(base["facility"]) for box in part.boxes if box.kind == "number"]
        assert len(boxes) == many
        for part, box in boxes:
            found = told(base | {"facility": put(base["facility"], box.path, typed)})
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


# ---- a ward, and the route


THEM = ("These kinds of place are played together, and no others: theatre and critical care place, by the standard route; "
        "theatre, critical care place and ward, by the route ward.")


@pytest.mark.parametrize("way", [way for way in WAYS if way not in (KINDS[:2], KINDS)], ids=lambda way: "+".join(way))
def test_a_laydown_that_no_route_plays_is_refused_by_the_kinds_it_lacks_and_no_figure_of_it_is_named(way):
    lacks = [name for kind, name in (("theatre", "theatre"), ("critical_care", "critical care place")) if kind not in way]
    found = messages.unasked(WARDED | {"facility": holding(*way)}, CATALOGUE)
    assert found == messages.Told("", f"No route plays this laydown: it has no {' and no '.join(lacks)}, which every route "
                                      f"uses. {THEM}")


def test_a_laydown_without_a_ward_is_never_refused_for_that_and_one_with_a_ward_is_asked_for_by_its_route():
    for way in (KINDS[:2], KINDS):
        facility = CATALOGUE.composed(holding(*way))
        assert messages.unasked(WARDED | {"facility": facility}, CATALOGUE) is None and not says(
            WARDED | {"facility": facility}), way


def test_a_hand_case_whose_file_goes_by_a_route_that_is_not_its_places_is_not_played_and_what_plays_it_is_said():
    """The engine would refuse each of them too, but it does not say which route plays its places."""
    warded, bare = run.load(ONE_BED), run.load("01_110")
    names_none = warded | {"facility": {k: v for k, v in warded["facility"].items() if k != "route"} | {
        "module": holding(*KINDS)["module"]}}
    changes = "The app changes nothing in a hand case; a copy of it goes by"
    for raw, plays, names, theirs in (
            (names_none, "the route ward", "the standard route", NOBODY_TO.format(["ward"])),
            (bare | {"facility": bare["facility"] | {"route": "ward"}}, "the standard route", "the route ward",
             "B asks for ward, which the facility does not have")):
        assert says(raw) == theirs and messages.unasked(raw, CATALOGUE).sentence == (
            f"{plays[0].upper()}{plays[1:]} plays the kinds of place this laydown holds, and its file goes by {names}. "
            f"{changes} {plays}.")


@pytest.mark.parametrize("way, route, has, idle", [
    (KINDS, CATALOGUE.routes[""], "a theatre, a critical care place and a ward", "the ward"),
    (KINDS[:2], SENT_ON, "a theatre and a critical care place", "the critical care place"),
    (KINDS, SENT_ON, "a theatre, a critical care place and a ward", "the critical care place and the ward")])
def test_a_laydown_whose_file_writes_out_a_route_that_goes_past_one_of_its_places_is_told_of_the_place_and_of_each_way_out(
        way, route, has, idle):
    """The app does not choose such a route, so it leaves the laydown to the engine, which refuses it by the kind."""
    raw = WARDED | {"facility": holding(*way) | {"route": route}}
    said = says(raw)
    assert messages.unasked(raw, CATALOGUE) is None and said.startswith(NOBODY_TO.format("["))
    assert explain(said, raw, CATALOGUE) == messages.Told(said, (
        f"This laydown has {has}, and the route it goes by takes nobody to {idle}. The model needs one of these: a route that "
        "takes casualties to every kind of place in the laydown, or a laydown without any kind of place that its route "
        "takes nobody to."))


def test_a_return_to_theatre_that_falls_due_before_the_ward_s_step_down_is_named_with_both_figures():
    """The engine finds it only as it begins to play. On the standard route it cannot happen."""
    raw = put(put(WARDED, ("facility", "module", 2, "step_down_after_min"), 480), ("facility", "module", 2, "name"), "Ward 7")
    assert run.refusal(raw) == "" and says(raw) == "B care still owed needs an integer >= 0"
    told = explain(says(raw), raw, CATALOGUE)
    assert told.casualty == "B" and told.about == (("module", 2, "step_down_after_min"),)
    assert told.sentence == (
        "Casualty B is due back in theatre after 300 minutes of care, before it is fit to step down. The model needs that "
        "to be no less than the minutes until it is. Ward 7, fit to step down (minutes in critical care): you wrote 480.")
    for due, refused_ in ((479, True), (480, False)):
        assert bool(says(put(raw, ("casualty", 0, "return_to_theatre_due_min"), due))) == refused_, due


@pytest.mark.parametrize("raw, moves", [(BASE, "from surgery"), (WARDED, "from surgery, or after stepping down")])
def test_what_a_casualty_s_care_has_to_outlast_is_told_as_the_figure_that_the_model_holds_it_against(raw, moves):
    """The first casualty of each needs critical care. Where there is a ward it is fit to move only once it has stepped
    down, 480 minutes after it is admitted, and the engine plays 241 minutes of care all the same."""
    more = (f"more than the minutes written for fit to move, whoever the casualty is. policy, fit to move (minutes after "
            f"admission {moves}): you wrote 240.")
    who = raw["casualty"][0]["id"]
    for field, sentence in (
            ("critical_care_need_min",
             f"Casualty {who} needs 240 minutes of critical care after surgery. The model needs that to be {more}"),
            ("return_to_theatre_due_min",
             f"Casualty {who} is due back in theatre after 240 minutes of care. The model needs that to be no more than the "
             f"casualty's minutes of critical care, {{}}, and {more}")):
        held = put(raw, ("casualty", 0, "return_to_theatre_due_min"), 241) if field.startswith("critical") else raw
        found = told(put(held, ("casualty", 0, field), 240))
        assert found.sentence == sentence.format(raw["casualty"][0]["critical_care_need_min"])
        assert says(put(held, ("casualty", 0, field), 241)) == ""


def test_a_laydown_without_a_critical_care_place_by_a_route_of_its_own_is_said_to_lack_it_and_not_a_figure_of_it():
    """The app asks the engine to play whatever route a file writes out, and the engine may refuse a casualty of it."""
    for way, said, sentence in (
            (("theatre",), "A unsupported ventilation", "Casualty A is ventilated after surgery. For that the model needs a "
                                                        "critical care place in the laydown, and this one has none."),
            (("theatre", "ward"), "A no supported post-op place", (
                "Casualty A needs critical care after surgery. The model needs a place in the laydown that gives it, and this "
                "one has none."))):
        raw = BASE | {"facility": holding(*way) | {"route": SENT_ON}}
        assert messages.unasked(raw, CATALOGUE) is None and says(raw) == said
        assert explain(said, raw, CATALOGUE) == messages.Told(said, sentence, (), "A")
        needs_ward_care = raw | {"casualty": [c for c in WARDED["casualty"] if c["id"] == "W"]}
        assert says(needs_ward_care) == (NOBODY_TO.format(["ward"]) if "ward" in way else "")


@pytest.mark.parametrize("raw", [WARDED, BASE])
def test_the_same_words_for_another_cause_are_told_word_for_word(raw):
    """Of B in the first, 300 is after it is fit to step down; and in the second there is no such figure. A route that a
    file writes out may make the engine say it all the same."""
    told = explain("B care still owed needs an integer >= 0", raw, CATALOGUE)
    assert (told.sentence, told.about, told.casualty) == ("", (), "B")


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
