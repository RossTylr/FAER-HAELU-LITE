"""Lists of casualties in files: kept in streams/ and nowhere else, opened as they were saved, and played from their
rows with no generator."""

from copy import deepcopy
from dataclasses import replace
import re
import tomllib

import pytest

from planner import run, store, stream, words
from planner.catalogue import BIGGEST
from planner.design import Casualties, copied, digest
from planner.store import Declined
from planner.tomlio import dumps, same

OPENING = run.load("01_110")
OWN = Casualties("01_110", OPENING["casualty"], own=True)
MINE = copied(OWN, "mass casualty / 1")
ASKED = stream.begun(OPENING["casualty"]) | {"seed": 3, "per_day": 9, "days": 2}
ASKED["kind"][0]["packaging_min"] = {"least": 30, "greatest": 60, "likeliest": 45}
DRAWN = Casualties("drawn", rows := stream.draw(ASKED), asked=ASKED, drawn=digest(rows))


@pytest.mark.parametrize("one", [MINE, DRAWN, copied(DRAWN, "again")], ids=["copied", "drawn", "a copy of a drawn one"])
def test_a_list_saved_and_opened_is_the_same(one, streams, designs):
    path = store.save(one)
    assert path.parent == streams and store.files(streams) == [path.name] and not designs.exists()
    assert store.opened(path.name, Casualties) == one and store.kept(one) == store.There(path, "this")


WRITTEN = ["ICU\u00a02", "\u200b", "a\tb", "a\nb", "\u2028", "\x00\x1b", "", "  ", "\ud800", "yes", "T4", 0, BIGGEST, BIGGEST + 1, -1,
           1.5, True, [], {}]


@pytest.mark.parametrize("field", [*words.CASUALTY, "lamps"])
def test_whatever_is_saved_is_opened_again_as_it_was(field, streams):
    """Whether or not the engine plays it. What could not be opened again is not saved, and the planner is told so."""
    for value in WRITTEN:
        one = replace(MINE, casualty=[MINE.casualty[0] | {field: value}, *MINE.casualty[1:]])
        try:
            name = store.save(one, over=store.kept(one).mark).name
        except Declined as said:
            assert str(said).startswith(f"{MINE.name} was not saved"), value
        else:
            back = store.opened(name, Casualties)
            assert back == one and same(back.casualty, one.casualty), value


def test_a_copy_of_a_list_with_a_figure_that_no_file_holds_is_saved_once_its_own_is_put_right(streams):
    """What it was copied from is kept beside it as it then stood, in the words that a page has for the figure."""
    first, *rest = MINE.casualty
    source = replace(MINE, casualty=[first | {"surgery_min": 1.5}, *rest])
    one = replace(copied(source, "b"), casualty=MINE.casualty)
    path = store.save(one)
    back = store.opened(path.name, Casualties)
    assert same(back.casualty, MINE.casualty) and store.kept(one).holds == store.kept(back).holds == "this"
    assert back.copied == (MINE.name, [first | {"surgery_min": "1.5"}, *rest])


def test_a_drawn_list_s_file_holds_its_seed_all_that_was_asked_for_and_its_rows(streams):
    doc = tomllib.loads(store.save(DRAWN).read_text(encoding="utf-8"))
    assert [*doc] == ["name", "planner", "casualty"] and same(doc["planner"]["asked"], ASKED)
    assert same(doc["casualty"], DRAWN.casualty) and same(stream.draw(doc["planner"]["asked"]), doc["casualty"])


def test_a_saved_list_is_opened_and_played_with_no_generator(streams, monkeypatch):
    name = store.save(DRAWN).name
    before = run.play(run.world("x", OPENING["facility"], "y", DRAWN.casualty))
    monkeypatch.setattr(stream, "draw", lambda spec: pytest.fail("the generator was called"))
    assert run.play(run.world("x", OPENING["facility"], "y", store.opened(name, Casualties).casualty)) == before


def test_a_list_changed_since_it_was_drawn_is_known_by_its_digest(streams):
    rows = deepcopy(DRAWN.casualty)
    rows[0]["surgery_min"] += 1
    path = store.save(changed := replace(DRAWN, casualty=rows))
    back = store.opened(path.name, Casualties)
    assert digest(back.casualty) != back.drawn == digest(DRAWN.casualty) and back.changed and not DRAWN.changed
    assert tomllib.loads(path.read_text(encoding="utf-8"))["planner"]["changed_since_drawn"] is True
    assert digest([dict(reversed(row.items())) for row in DRAWN.casualty]) == DRAWN.drawn and not MINE.changed
    path.write_text(path.read_text(encoding="utf-8").replace("changed_since_drawn = true", ""), encoding="utf-8")
    assert store.opened(path.name, Casualties).changed  # the digest is what tells it
    assert store.kept(changed).holds == "this"


def test_no_hand_case_s_list_is_saved_and_none_is_written_in_cases(streams, monkeypatch):
    for one, folder in ((OWN, streams), (MINE, run.CASES)):
        monkeypatch.setattr(store, "STREAMS", folder)
        with pytest.raises(Declined, match="nothing in cases/"):
            store.save(one)
    assert not streams.exists()


@pytest.mark.parametrize("doc, why", [
    ({"name": "x"}, "no list of casualties"), ({"name": "x", "casualty": [1]}, "no list of casualties"),
    ({"casualty": OPENING["casualty"]}, "gives the list no name"),
    ({"name": "01_110", "casualty": OPENING["casualty"]}, "a list called 01_110 already"),
    ({"name": "x", "casualty": [OPENING["casualty"][0] | {"surgery_min": "60"}]},
     'casualty 1, surgery (minutes): "60" is written there, and the grid takes a whole number'),
    ({"name": "x", "casualty": [OPENING["casualty"][0] | {"blood_units": 4}]}, "blood_units: 4 is written there")])
def test_a_file_that_holds_no_list_the_grid_can_show_is_named_in_a_sentence(doc, why, streams):
    streams.mkdir()
    (streams / "x.toml").write_text(dumps(doc), encoding="utf-8")
    with pytest.raises(Declined) as said:
        store.opened("x.toml", Casualties)
    assert "x.toml cannot be" in str(said.value) and why in str(said.value)


@pytest.mark.parametrize("note", [{}, {"asked": ASKED}, {"asked": ASKED | {"days": 0}, "drawn": "x"}, {"copied": 1},
                                  {"asked": 3, "drawn": "x"},
                                  *({"asked": ASKED | bad, "drawn": "x"} for bad in (
                                      {"seed": 10**400}, {"priority": {"T1": 10**17}},
                                      {"kind": [ASKED["kind"][0] | {"weight": 10**19}]})),
                                  *({"asked": ASKED | {"kind": [ASKED["kind"][0] | bad]}, "drawn": "x"} for bad in (
                                      {"blood_units": 4}, {"ventilated_after_surgery": 3}, {"surgery_min": "x"},
                                      {"ward_need_min": {"least": 1, "greatest": BIGGEST + 1}}, {"priority": "T1"}))])
def test_a_note_that_is_not_as_the_app_writes_it_does_not_stop_a_list_being_opened(note, streams):
    streams.mkdir()
    (streams / "x.toml").write_text(dumps({"name": "x", "planner": note, "casualty": OPENING["casualty"]}))
    one = store.opened("x.toml", Casualties)
    assert one == Casualties("x", OPENING["casualty"])
    assert bool(one.left) == ("asked" in note) and bool(one.left) == bool(
        re.search(" was written there, and .+ is asked for[.]$", one.left))


@pytest.mark.parametrize("bad", [
    {"seed": BIGGEST + 1}, {"per_day": 1000}, {"priority": {}}, {"priority": {"T1": 0, "T2": 0}},
    {"kind": [ASKED["kind"][0] | {"weight": 10**12}]}, {"kind": [ASKED["kind"][0] | {"surgery_min": {
        "least": 90, "greatest": 30}}]}], ids=["seed", "casualties", "no mix", "no weight", "a weight", "least over greatest"])
def test_a_list_whose_draw_the_form_can_show_is_opened_with_it_though_no_draw_goes_by_it(bad, streams):
    """And is played from its rows as any other; what is wrong with the figures is said when a draw is asked for."""
    one = replace(DRAWN, asked=ASKED | bad)
    assert stream.faults(one.asked)
    there = store.opened(store.save(one).name, Casualties)
    assert there == one and same(there.asked, one.asked) and not there.left and not there.changed


def test_a_file_with_a_number_too_long_to_be_written_out_is_declined_as_one_in_the_digits_is(streams):
    """TOML takes 0x1000... of any length, and Python writes no number of more than 4,300 digits in tens."""
    text = store.save(DRAWN).read_text(encoding="utf-8")
    for number in ("1" * 4301, "0x1" + "0" * 4000):
        for field in ("seed = 3", "arrives_min = "):
            (streams / "x.toml").write_text(text.replace(field, f"{field.split(' = ')[0]} = {number} #", 1), encoding="utf-8")
            with pytest.raises(Declined, match="x.toml cannot be opened: .*4300"):
                store.opened("x.toml", Casualties)
