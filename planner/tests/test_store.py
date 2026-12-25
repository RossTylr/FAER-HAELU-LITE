"""The files: where a laydown is kept and nowhere else, that none is lost or left half written, and what is opened."""

from copy import deepcopy
from dataclasses import replace
import os
from pathlib import Path
import shutil
from string import ascii_letters, digits
import tomllib

import pytest

from planner import run, store
from planner.catalogue import BIGGEST, Catalogue
from planner.design import Casualties, Laydown, at, copied, edited
from planner.store import Declined
from planner.tests.support import app
from planner.tomlio import dumps, same

CATALOGUE = Catalogue(run.forms(), run.pools())
OWN = Laydown("01_110", run.load("01_110")["facility"], own=True, assumed=(("policy", "queue"),))
MINE = edited(copied(OWN, "two bays"), ("module", 1, "places"), 2)


def held(folder: Path) -> dict[str, bytes]:
    """Every file under a folder, by its path in it, with what it holds."""
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_a_laydown_saved_and_opened_is_the_same_and_plays_to_an_equal_record(designs):
    assert store.kept(MINE) == store.There(designs / "two-bays.toml", "nothing") and not designs.exists()
    assert store.save(MINE) == designs / "two-bays.toml" and store.files(designs) == ["two-bays.toml"]
    back = store.opened("two-bays.toml", Laydown)
    assert back == MINE and same(back.facility, MINE.facility) and store.kept(MINE).holds == "this"
    people = run.load("01_110")["casualty"]
    assert run.play(run.world("a", back.facility, "b", people)) == run.play(run.world("a", MINE.facility, "b", people))


WRITTEN = ["ICU\u00a02", "ICU\u200b", "a\tb", "\u2028\u0085", "\x00\x1b\x7f", "", "  ", "\u202egnp", "病院 \U0001f691", "\"\\'",
           "a\nb", "a\r\nb", "\ud800", 0, BIGGEST, BIGGEST + 1, -1, 1.5, True, [], ["ward"], ["theatre"], None]


@pytest.mark.parametrize("box", CATALOGUE.boxes("critical_care", ("module", 1)) + CATALOGUE.boxes(
    "platform", ("platform", 0)), ids=lambda box: box.field)
def test_whatever_is_saved_is_opened_again_as_it_was(box, designs):
    """Whether or not the engine plays it. What could not be opened again is not saved, and the planner is told so."""
    for value in WRITTEN:
        one, before = edited(MINE, box.path, value), held(designs)
        try:
            back = store.opened(store.save(one, over=store.kept(one).mark).name, Laydown)
        except Declined as said:
            assert str(said).startswith("two bays was not saved") and held(designs) == before, value
            assert box.takes(value) or value == "\ud800", value  # half a character, which no text file can hold
        else:
            assert back == one and same(back.facility, one.facility) and not box.takes(value), value


def test_a_file_holds_the_name_what_it_was_copied_from_and_the_facility_exactly_as_in_hand(designs):
    doc = tomllib.loads(store.save(MINE).read_text(encoding="utf-8"))
    assert [*doc] == ["name", "planner", "facility"] and doc["name"] == doc["facility"]["name"] == "two bays"
    assert same(doc["facility"], MINE.facility)
    assert doc["planner"] == {"assumed": ["policy.queue"], "copied": {"name": "01_110", "facility": OWN.facility}}


@pytest.mark.parametrize("name", ["../../etc/hosts", "/tmp/x", "..\\up", "a/b", "C:\\x", ".hidden", "~/x"])
def test_a_name_that_would_leave_the_folder_makes_a_plain_file_in_it(name, designs, tmp_path):
    path = store.save(copied(OWN, name))
    assert path.parent == designs and set(path.stem) <= {*ascii_letters, *digits, "-", "_"}
    assert [*held(tmp_path)] == [f"designs/{path.name}"] and store.opened(path.name, Laydown).name == name


@pytest.mark.parametrize("name", ["???", "...", "/", "--", "病院", "\U0001f691"])
def test_a_name_that_leaves_nothing_for_a_file_is_refused_in_a_sentence(name, designs):
    with pytest.raises(Declined, match="A to Z") as said:
        store.save(copied(OWN, name))
    assert name in str(said.value) and not designs.exists()


PEOPLE = Casualties("01_110", run.load("01_110")["casualty"], own=True)
SORTS = pytest.mark.parametrize("own, what", [(OWN, "laydown"), (PEOPLE, "list")], ids=["laydown", "list"])


@SORTS
@pytest.mark.parametrize("first, second", [("Pod 3", "Pod-3"), ("POD", "pod"), ("病院 1", "薬局 1")])
def test_of_two_names_that_make_one_file_the_one_that_would_be_written_over_is_named(own, what, first, second, tmp_path):
    one, other = copied(own, first), copied(own, second)
    path = store.save(one)
    if not store.kept(other).path.exists():
        pytest.skip("this disk tells the two files apart")
    before, there = held(tmp_path), store.kept(other)
    assert (there.holds, there.lost) == ("another", f"another {what}, {first}") and there.path.samefile(path)
    with pytest.raises(Declined, match=f"{second} was not saved: .* holds another {what}, {first}. It is written over if"):
        store.save(other)
    assert held(tmp_path) == before
    store.save(other, over=store.kept(other).mark)
    assert store.kept(other).holds == "this" and store.kept(one).lost == f"another {what}, {second}"
    assert len(held(tmp_path)) == 1


@SORTS
def test_a_file_that_holds_one_of_the_same_name_is_told_from_one_that_holds_another(own, what, tmp_path):
    """And no more is said of it than the file shows: it may be an earlier save of this one, or have no part in it."""
    one = copied(own, "Pod 3")
    path = store.save(one)
    now = edited(one, ("module", 1, "places"), 7) if what == "laydown" else replace(one, casualty=one.casualty[1:])
    same = f"a {what} of the same name, Pod 3, that is not the same as this one"
    assert (store.kept(now).holds, store.kept(now).lost) == ("namesake", same)
    with pytest.raises(Declined, match=f"holds {same}"):
        store.save(now)
    for there in (b"", b"not toml =", b"\xff\xfe", b"name = 'Pod 3'"):
        path.write_bytes(there)
        assert (store.kept(one).holds, store.kept(one).lost) == (
            "another", f"something this app cannot open as a {what}")
        with pytest.raises(Declined, match=f"holds something this app cannot open as a {what}"):
            store.save(one)


def test_a_file_with_the_same_figures_and_other_notes_does_not_hold_this_one_as_it_is(designs):
    store.save(MINE)
    assert store.kept(replace(MINE, assumed=())).holds == store.kept(
        replace(MINE, copied=None)).holds == "namesake"


@SORTS
def test_leave_to_write_over_a_file_is_for_what_it_held_when_it_was_given(own, what, tmp_path):
    one = copied(own, "Pod 3")
    path = store.save(replace(one, copied=None))
    leave = store.kept(one).mark
    path.write_bytes(there := path.read_bytes() + b"# saved again by another session\n")
    for over in ("", leave):
        with pytest.raises(Declined, match="is there already and holds"):
            store.save(one, over=over)
    assert path.read_bytes() == there and store.save(one, over=store.kept(one).mark) == path
    assert store.kept(one).holds == "this"


@SORTS
def test_a_folder_is_never_written_over_and_is_said_to_be_one(own, what):
    one = copied(own, "mine")
    store.kept(one).path.mkdir(parents=True)
    there = store.kept(one)
    assert (there.holds, there.lost) == ("folder", "")
    with pytest.raises(store.Declined, match="mine.toml is a folder, and no file can be written in its place"):
        store.save(one, there.mark)
    assert [*there.path.parent.iterdir()] == [there.path]


@pytest.mark.parametrize("there", [b"", b"not toml =", b"\xff\xfe\x00", b"name = 'two bays'\n"])
def test_whatever_is_in_the_file_s_place_is_not_written_over_unless_the_planner_says_so(there, designs):
    designs.mkdir()
    (designs / "two-bays.toml").write_bytes(there)
    with pytest.raises(Declined):
        store.save(MINE)
    assert held(designs) == {"two-bays.toml": there}


def test_a_stop_while_saving_leaves_the_old_file_whole_and_nothing_beside_it(designs, monkeypatch):
    store.save(MINE)
    before = held(designs)

    def stop(*_: object) -> None:
        assert len(held(designs)) == 2  # the new one is whole beside it before it takes its place
        raise OSError("the disk is full")

    monkeypatch.setattr(os, "replace", stop)
    now = edited(MINE, ("module", 1, "places"), 5)
    with pytest.raises(Declined, match="the disk is full"):
        store.save(now, over=store.kept(now).mark)
    assert held(designs) == before


def test_what_cannot_be_written_reaches_no_disk(designs):
    with pytest.raises(Declined, match="facility.module.0.lamps"):  # which no form shows, so none can answer for it
        store.save(edited(MINE, ("module", 0, "lamps"), 1.5))
    assert not designs.exists()


@pytest.mark.parametrize("folder", [run.CASES, run.CASES / "mine", run.CASES / ".." / "cases"])
def test_nothing_is_ever_written_in_cases_and_no_hand_case_is_saved(folder, designs, monkeypatch):
    before = held(run.CASES)
    with pytest.raises(Declined, match="writes nothing in cases/"):
        store.save(OWN, over=store.kept(OWN).mark)
    monkeypatch.setattr(store, "DESIGNS", folder)
    with pytest.raises(Declined, match="writes nothing in cases/"):
        store.save(MINE, over="any")
    assert held(run.CASES) == before and not designs.exists()


def written(designs: Path, facility: object) -> None:
    designs.mkdir()
    (designs / "x.toml").write_text(dumps({"facility": facility}), encoding="utf-8")


@pytest.mark.parametrize("there, why", [
    (b"places = = 1", "not TOML"), (b"\xff\xfe\x00\x01", "not text"), (b"", "no laydown"), (b"facility = 3", "no laydown"),
    (b"a = " + b"[" * 100000, "not TOML"), (b"[facility]\nname = 'x'", "a list of places")])
def test_a_file_that_holds_no_laydown_is_named_in_a_sentence(there, why, designs):
    designs.mkdir()
    (designs / "x.toml").write_bytes(there)
    with pytest.raises(Declined, match=why) as said:
        store.opened("x.toml", Laydown)
    assert str(said.value).startswith("x.toml cannot be ") and "\n" not in str(said.value)


def test_a_file_that_is_not_there_or_is_a_folder_is_named_in_a_sentence(designs):
    (designs / "folder.toml").mkdir(parents=True)
    for file in ("folder.toml", "gone.toml"):
        with pytest.raises(Declined, match=f"{file} cannot be opened"):
            store.opened(file, Laydown)


@pytest.mark.parametrize("path, value, figure", [
    (("module", 1, "places"), -1, "itu bay, bays"), (("module", 1, "places"), "two", "itu bay, bays"),
    (("module", 1, "places"), 2.5, "itu bay, bays"), (("module", 1, "places"), True, "itu bay, bays"),
    (("module", 1, "places"), BIGGEST + 1, "itu bay, bays"), (("module", 1, "stands_in_for"), ["x"], "levels of care"),
    (("module", 0, "turnaround_min"), None, "theatre, turnaround"), (("policy", "admission"), "never", "admission"),
    (("platform", 0, "places"), {}, "critical care places"), (("module", 1, "kind"), 4, "module 2")])
def test_a_figure_no_box_can_hold_is_named_with_the_file_and_never_reaches_a_box(path, value, figure, designs):
    facility = deepcopy(MINE.facility)
    at(facility, path[:-1]).pop(path[-1])
    if value is not None:
        at(facility, path[:-1])[path[-1]] = value
    designs.mkdir()
    text = dumps({"facility": facility}) if not isinstance(value, float) else dumps(
        {"facility": MINE.facility}).replace("places = 2", f"places = {value}", 1)
    (designs / "x.toml").write_text(text, encoding="utf-8")
    with pytest.raises(Declined) as said:
        store.opened("x.toml", Laydown)
    assert "x.toml" in str(said.value) and figure in str(said.value) and "the form takes" in str(said.value)


@pytest.mark.parametrize("name", ["", "two\nlines", "01_110"])
def test_a_file_whose_laydown_cannot_go_by_its_name_is_refused(name, designs):
    written(designs, MINE.facility | {"name": name})
    with pytest.raises(Declined, match="x.toml cannot be opened"):
        store.opened("x.toml", Laydown)


@pytest.mark.parametrize("note", [3, {}, {"copied": 1}, {"copied": {"name": "x"}}, {"assumed": 7},
                                  {"assumed": ["gone.away", "policy", 4, ""], "copied": {"name": 1, "facility": {}}}])
def test_a_note_that_is_not_as_the_app_writes_it_does_not_stop_a_laydown_being_opened(note, designs):
    designs.mkdir()
    (designs / "x.toml").write_text(dumps({"planner": note, "facility": MINE.facility}), encoding="utf-8")
    one = store.opened("x.toml", Laydown)
    assert same(one.facility, MINE.facility) and one.copied is None


def test_the_app_opens_with_the_worked_examples_that_are_kept_and_each_is_played(designs, streams):
    """The files in the repository's own designs/ and streams/, copied to where a test may look for them."""
    for kept, folder in ((run.ROOT / "designs", designs), (run.ROOT / "streams", streams)):
        shutil.copytree(kept, folder)
    at = app()
    now = at.session_state[store.HAND]
    assert [*now.laydowns] == ["one bay", "two bays", "two bays, one ambulance"] and [*now.lists] == ["three days"]
    assert now.laydown == "one bay" and now.compared() == ["one bay", "two bays"]
    assert not any(one.own for one in (*now.laydowns.values(), *now.lists.values()))
    people = now.lists["three days"].casualty
    for name, one in now.laydowns.items():
        assert run.play(run.world(name, one.facility, "three days", people))["state"]["status"] == "drained"
    (streams / "three-days.toml").unlink()  # with any of them gone, the app opens on the hand case, as it did
    assert [*app().session_state[store.HAND].laydowns] == [store.OPENS_ON]
