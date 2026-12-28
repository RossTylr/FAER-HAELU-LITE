"""The files: where a laydown is kept and nowhere else, that none is lost or left half written, and what is opened."""

from copy import deepcopy
from dataclasses import replace
import os
from pathlib import Path
import shutil
from string import ascii_letters, digits
import tomllib

from engine import case
import pytest

from planner import run, store, stream
from planner.catalogue import BIGGEST, Catalogue
from planner.design import Casualties, Laydown, at, copied, edited
from planner.store import Declined
from planner.tests.support import EACH_TABLE, KINDS, NOBODY_TO, SURGE, app, go, holding, staff_limit, text, told
from planner.tomlio import dumps, same
from planner.words import number

CATALOGUE = Catalogue(run.forms(), run.pools(), run.routes())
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


@pytest.mark.parametrize(**EACH_TABLE)
@pytest.mark.parametrize("value", ["coverage", "packaging_margin"])
def test_a_design_with_either_admission_setting_is_opened_played_and_saved_back_byte_for_byte(
        value, limits, can, cannot, designs, monkeypatch):
    """Whether or not a box is offered for it, which the pool table decides."""
    staff_limit(monkeypatch, **limits)
    one, people = edited(MINE, ("policy", "admission"), value), run.load("01_110")["casualty"]
    path = store.save(one)
    before, back = path.read_bytes(), store.opened(path.name, Laydown)
    path.unlink()
    assert back.facility["policy"]["admission"] == value and store.save(back).read_bytes() == before
    assert run.play(run.world("a", back.facility, "b", people)) == run.play(run.world("a", one.facility, "b", people))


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
    (("policy", "admission"), None, "admission"),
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
    assert "x.toml" in str(said.value) and figure in str(said.value) and "and it takes" in str(said.value)


@pytest.mark.parametrize(**EACH_TABLE)
@pytest.mark.parametrize("value", ["never", "the staff needed at that moment"])
def test_a_setting_written_wrongly_is_refused_by_what_a_file_writes_for_each_whether_or_not_it_has_a_box(
        value, limits, can, cannot, designs, monkeypatch):
    """The words of a box are no more what a file writes than anything else."""
    staff_limit(monkeypatch, **limits)
    written(designs, edited(MINE, ("policy", "admission"), value).facility)
    with pytest.raises(Declined) as said:
        store.opened("x.toml", Laydown)
    assert str(said.value).endswith(
        f': "{value}" is written there, and it takes one of these: "coverage" (the staff needed at that moment); '
        '"packaging_margin" (the staff needed for packaging to leave).')


@pytest.mark.parametrize("value, wrote", [([240], "[240]"), ("240", '"240"')])
def test_a_figure_written_as_a_list_or_a_text_is_told_as_the_file_writes_it(value, wrote, designs):
    """240 is a figure the box takes, and the file does not say 240."""
    written(designs, edited(MINE, ("policy", "fit_to_move_min"), value).facility)
    with pytest.raises(Declined) as said:
        store.opened("x.toml", Laydown)
    assert f": {wrote} is written there, and it takes a whole number" in str(said.value)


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


def test_the_app_opens_with_the_worked_examples_that_are_kept_and_each_is_played(
        designs, streams, monkeypatch, tmp_path):
    """The laydowns in the repository's own designs/, and the laydown and the list that come with the app, copied to where a
    test may look for them, and take each away in turn."""
    shutil.copytree(run.ROOT / "designs", designs)
    supplied = shutil.copytree(store.SUPPLIED, tmp_path / "examples")
    monkeypatch.setattr(store, "SUPPLIED", supplied)
    now = app().session_state[store.HAND]
    assert [*now.laydowns] == ["one bay", "two bays", "two bays, one ambulance", "one bay and a ward"]
    assert [*now.lists] == ["three days, seed 18"] and not streams.exists()  # and it is read in no other folder
    assert now.laydown == "one bay" and now.compared() == ["one bay", "two bays"]
    assert not any(one.own for one in (*now.laydowns.values(), *now.lists.values()))
    people = now.lists["three days, seed 18"].casualty
    for name, one in now.laydowns.items():
        assert run.play(run.world(name, one.facility, "three days", people))["state"]["status"] == "drained"
    *kept, ward = store.EXAMPLES[0]
    for path in [designs / file for file in kept] + [supplied / ward, supplied / store.EXAMPLES[1]]:
        there = path.read_bytes()
        path.unlink()  # with any of them gone, the app opens on the hand case, as it did
        gone = app().session_state[store.HAND]
        assert [*gone.laydowns] == [*gone.lists] == [store.OPENS_ON], path
        path.write_bytes(there)


def test_the_app_opens_with_the_list_as_it_was_last_saved_under_that_name_and_the_page_says_it_is_saved(designs):
    """And with the one that comes with the app, which stays as it was, until one has been. One that cannot be opened is
    as any other of the files it opens with: it opens on the hand case."""
    shutil.copytree(run.ROOT / "designs", designs)
    before, one = held(store.SUPPLIED), app().session_state[store.HAND].lists["three days, seed 18"]
    path = store.save(replace(one, casualty=one.casualty[1:]))
    at = go(app(), "casualties")
    now = at.session_state[store.HAND]
    assert now.laydown == "one bay" and [x.casualty for x in now.lists.values()] == [one.casualty[1:]]
    assert "Saved: streams/three-days-seed-18.toml holds it as it is now." in text(at).replace("\\", "")
    path.write_bytes(b"not toml =")
    assert [*app().session_state[store.HAND].lists] == [store.OPENS_ON] and held(store.SUPPLIED) == before


def test_the_laydown_that_comes_with_the_app_opens_as_it_was_last_saved_under_that_name(designs):
    shutil.copytree(run.ROOT / "designs", designs)
    before, now = held(store.SUPPLIED), app().session_state[store.HAND]
    path = store.save(edited(now.laydowns["one bay and a ward"], ("module", 2, "beds"), 2))
    assert path == designs / store.EXAMPLES[0][3] and held(store.SUPPLIED) == before
    now = app().session_state[store.HAND]
    assert now.laydowns["one bay and a ward"].facility["module"][2]["beds"] == 2 and now.laydown == "one bay"


def test_the_app_opens_on_a_run_whose_capacity_was_exceeded_and_compare_sets_it_beside_one_that_kept_up(designs):
    shutil.copytree(run.ROOT / "designs", designs)
    at = app()
    head, = (one.value.replace("\\", "") for one in at.warning)
    assert head.startswith("**Capacity exceeded from minute 2,305: arrivals outran the facility.") and not at.info
    go(at, "compare")
    assert [one.value.replace("\\", "").partition(" minute ")[0] for one in (*at.warning, *at.info)] == [
        "**one bay. Capacity exceeded from", "**two bays. Run complete at"]


def test_the_list_the_app_opens_with_is_as_its_own_draw_and_its_own_save_make_it_and_is_saved_to_streams(streams):
    """It was drawn and saved by the app, and not typed; and the folder it comes in is written in by nothing."""
    before, one = held(store.SUPPLIED), store.opened(store.EXAMPLES[1], Casualties, store.SUPPLIED)
    assert same(stream.draw(one.asked), one.casualty) and not one.changed
    path = store.save(one)
    assert path.parent == streams and path.read_bytes() == before[path.name] and held(store.SUPPLIED) == before


def supplied() -> list[Laydown]:
    """The laydowns that a session begins with, as the repository has them: three kept in designs/, and one that comes with
    the app."""
    *kept, ward = store.EXAMPLES[0]
    return [*(store.opened(file, Laydown, run.ROOT / "designs") for file in kept), store.opened(ward, Laydown, store.SUPPLIED)]


@pytest.fixture
def in_hand(monkeypatch) -> store.Hand:
    """What is in hand, with nothing in it yet and no page drawn."""
    now = store.Hand()
    monkeypatch.setattr(store, "hand", lambda: now)
    return now


def test_the_laydown_that_comes_with_the_app_is_a_copy_of_one_bay_with_a_ward_added_and_saved_as_a_planner_does_it(
        in_hand, designs):
    """The ward has the figures of hand case 13."""
    in_hand.put(supplied()[0])
    store.copy(store.laydown(), "one bay and a ward")
    store.with_place("one bay and a ward", "ward", there=True)
    _, _, ward = holding(*KINDS)["module"]
    for field, value in ward.items():
        store.change(edited(store.laydown(), ("module", 2, field), value))
    path = store.save(store.laydown())
    assert path.name == store.EXAMPLES[0][3] and path.read_bytes() == (store.SUPPLIED / path.name).read_bytes()


def as_a_case(path: Path, people: list[dict]) -> dict:
    """What the engine's own case runner makes of the file of a laydown with a list of casualties written after it."""
    file = path.with_name("case")
    file.write_text(path.read_text(encoding="utf-8") + dumps({"casualty": people}), encoding="utf-8")
    return case.play(case.world(file))


@pytest.mark.parametrize("n", range(4))
def test_a_laydown_that_is_kept_is_played_by_the_engine_s_own_case_runner_as_the_app_plays_it(n, in_hand):
    in_hand.put(copied(supplied()[n], "mine"))
    people = store.opened(store.EXAMPLES[1], Casualties, store.SUPPLIED).casualty
    record = as_a_case(store.save(store.laydown()), people)
    assert record == run.play(run.world("mine", store.laydown().facility, "mine", people)) and record["until"] > 4000


def test_a_file_that_holds_a_ward_and_names_no_route_is_put_in_hand_and_kept_with_the_one_that_uses_it(in_hand, designs):
    """The engine refuses such a file as it stands, for the standard route takes nobody to a ward. That the app wrote the
    route in is no change of the planner's."""
    designs.mkdir()
    bare, people = holding(*KINDS), run.load(SURGE)["casualty"]
    (designs / "mine.toml").write_text(dumps({"name": "mine", "facility": bare}), encoding="utf-8")
    with pytest.raises(ValueError) as said:
        as_a_case(designs / "mine.toml", people)
    assert str(said.value) == NOBODY_TO.format(["ward"]) and "route" not in bare
    store.take(store.opened("mine.toml", Laydown))
    assert store.laydown().facility == bare | {"route": "ward"}
    assert store.lost(store.opened("mine.toml", Laydown)) == "" and store.kept(store.laydown()).holds == "namesake"
    path = store.save(store.laydown(), over=store.kept(store.laydown()).mark)
    record = as_a_case(path, people)
    assert "ward" in {r for e in record["events"] for r, *_ in e.get("changes", ())}
    assert record == run.play(run.world("mine", store.laydown().facility, "mine", people))
    assert store.kept(store.laydown()).holds == "this"


def test_what_opening_a_file_would_throw_away_is_a_place_as_a_whole_and_each_figure_that_a_planner_wrote(in_hand):
    """Not the kind of a place, nor the name the app gives one, nor the route. A ward that is added and still blank is not
    in the file either, and has no figure to be counted."""
    bare, ward = holding(*KINDS[:2]), holding(*KINDS)
    lost = {}
    for file, there in (("bare", bare), ("ward", ward)):
        in_hand.put(Laydown("mine", bare))
        lost[file, None] = store.lost(Laydown("mine", there))
        store.with_place("mine", "ward", there=True)
        lost[file, 0] = store.lost(Laydown("mine", there))
        for n, field in enumerate(("beds", "surge_places", "turnaround_min", "step_down_after_min"), 1):
            store.change(edited(store.laydown(), ("module", 2, field), ward["module"][2][field]))
            lost[file, n] = store.lost(Laydown("mine", there))
    head = "A laydown called mine is in hand already, and "
    them = "not what the file holds. Opening the file throws those away."
    assert lost == {
        ("bare", None): "", ("bare", 0): f"{head}its ward is not in the file. Opening the file throws it away.",
        ("bare", 1): f"{head}its ward is not in the file and 1 figure of it is {them}",
        **{("bare", n): f"{head}its ward is not in the file and {n} figures of it are {them}" for n in (2, 3, 4)},
        ("ward", None): f"{head}4 figures of it are {them}", ("ward", 0): f"{head}4 figures of it are {them}",
        ("ward", 1): f"{head}3 figures of it are {them}", ("ward", 2): f"{head}2 figures of it are {them}",
        ("ward", 3): f"{head}1 figure of it is {them}", ("ward", 4): ""}


def test_a_note_that_nobody_has_stated_the_places_themselves_does_not_stop_one_being_taken_away(in_hand, designs):
    designs.mkdir()
    (designs / "mine.toml").write_text(dumps({"planner": {"assumed": ["module", "module.2.beds"]},
                                              "facility": holding(*KINDS)}), encoding="utf-8")
    store.take(store.opened("mine.toml", Laydown))
    store.with_place("mine", "ward", there=False)
    assert store.laydown() == Laydown("mine", holding(*KINDS[:2]), assumed=(("module",),))


def test_whatever_is_done_to_a_laydown_in_hand_the_route_in_it_is_the_one_that_uses_its_places(in_hand):
    """One that its file writes out is kept, whatever the laydown holds; and a hand case's own is the owner's."""
    in_hand.put(supplied()[0])
    store.copy(store.laydown(), "mine")
    for there, route in ((True, "ward"), (False, None), (True, "ward")):
        store.with_place("mine", "ward", there)
        assert store.laydown().facility.get("route") == route
        store.with_place("mine", "ward", there)  # asked for twice, it is done once
        assert [row["kind"] for row in store.laydown().facility["module"]].count("ward") == there
    store.change(edited(store.laydown(), ("module", 0, "places"), 2))
    assert store.laydown().facility["route"] == "ward" and store.laydown().facility["module"][0]["places"] == 2
    written_out = run.routes()["ward"]
    in_hand.put(Laydown("its own", holding(*KINDS) | {"route": written_out}))
    store.with_place("its own", "ward", there=False)
    assert store.laydown().facility == holding(*KINDS) | {"route": written_out}
    own = Laydown(SURGE, holding(*KINDS), own=True)
    in_hand.put(own)
    assert store.laydown() == own
    with pytest.raises(Declined, match="Copy it to change it"):
        store.with_place(SURGE, "ward", there=False)


def test_the_readme_says_of_the_worked_examples_what_their_runs_say():
    readme = " ".join((run.ROOT / "planner" / "README.md").read_text(encoding="utf-8").split())
    three_days = store.opened(store.EXAMPLES[1], Casualties, store.SUPPLIED)
    assert len(three_days.casualty) == 12 and [three_days.asked[of] for of in ("per_day", "days", "seed")] == [4, 3, 18]
    one, two, lone, ward = (told(run.world("", kept.facility, "x", three_days.casualty)).reading for kept in supplied())
    (half, then), (last, before) = one.queue
    assert (then, before) == (1, 3) and two.queue == [(half, 0), (last, 0)] and lone.exceeded is None
    stood = [h.end - h.start for h in lone.holdings if (h.resource, h.state) == ("bay", "blocked") and h.end > h.start]
    assert len(stood) == 2 and sum(stood) == lone.rows["bay"].states["blocked"]
    assert ward.exceeded is None and ward.queue == two.queue and (ward.beds, ward.surge_places) == ({"ward": 1}, {"ward": 1})
    for said in ("*three days, seed 18*, is twelve casualties drawn at four a day for three days, with seed 18.",
                 f"One casualty is waiting at minute {number(half)}, halfway from the first arrival to the last, and "
                 f"three are waiting just before the last one arrives at minute {number(last)}, so the page says that "
                 f"capacity was exceeded, and from minute {number(one.exceeded)}.",
                 "*Two bays* adds a second bay and a second nurse, and nobody is waiting at either of those two "
                 "minutes.", "twice a casualty is ready to leave while the ambulance is out, and the bay cannot be "
                 f"used until it is back, for {sum(stood)} minutes in all.",
                 "*One bay and a ward* adds to the first of them a ward of one bed and one surge place.", "Nobody is waiting "
                 "at either of those two minutes there, and for "
                 f"{number(ward.rows['ward'].surge)} minutes in all two casualties are in the ward, one of them beyond its bed."):
        assert said in readme, said
