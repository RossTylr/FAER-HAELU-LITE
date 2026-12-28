"""The Laydown page, driven as a planner drives it: copy, change, refused, put right, saved, opened, and read."""

from collections import defaultdict
from collections.abc import Iterator
from copy import deepcopy
from itertools import islice
import re
import tomllib

from engine import contract
import pytest
from streamlit.testing.v1 import AppTest

from planner import run, store, words
from planner.catalogue import BIGGEST
from planner.design import at as at_path
from planner.design import copied, edited
from planner.tests.support import (EACH_TABLE, KINDS, NOBODY_TO, SENT_ON, SURGE, app, go, holding, played, quiet,
                                   staff_limit, staff_measured, step, text)
from planner.tests.test_facts import NEVER
from planner.words import plain

BAYS, NURSES, TABLES = "module.1.places", "module.1.staff.nurse", "module.0.places"
ADMISSION = ("policy", "admission")


def begun(name: str = "mine") -> AppTest:
    """The page with a copy of the opening case in hand."""
    return copy(app("laydown"), name)


def copy(at: AppTest, name: str) -> AppTest:
    at.text_input(key="laydown/copy").set_value(name)
    return quiet(at.button(key="laydown/copy it").click().run())


def box(at: AppTest, path: str):
    """The box of one figure of the laydown in hand."""
    found = [b for kind in ("number_input", "text_input", "selectbox") for b in getattr(at, kind)
             if b.key.endswith(f"/{path}")]
    assert len(found) == 1, path
    return found[0]


def put(at: AppTest, path: str, value: object) -> AppTest:
    return quiet(box(at, path).set_value(value).run())


def hold(at: AppTest, name: str) -> AppTest:
    """Speak of another laydown of those in hand."""
    return quiet(at.selectbox(key="laydown/in hand").set_value(name).run())


def in_hand(at: AppTest) -> store.Hand:
    return at.session_state[store.HAND]


def world(at: AppTest) -> dict:
    """What is in hand, as the engine's input."""
    now = in_hand(at)
    return run.world("", now.laydowns[now.laydown].facility, "x", now.lists[now.casualties].casualty)


def shown(at: AppTest) -> dict[str, dict]:
    """What the box of each figure shows, by where the figure stands."""
    return {b.key.rpartition("/")[2]: b.value for kind in ("number_input", "text_input", "selectbox")
            for b in getattr(at, kind) if b.key.count("/") == 2}


def headed(at: AppTest) -> dict[tuple[str, str], list[str]]:
    """The figures of the laydown in hand, by the row each stands in and the section that row is of, all as the page
    calls them."""
    part, head, found = "", "", defaultdict(list)
    for one in at.main:
        if one.type == "subheader":
            part, head = "", one.value
        elif one.type == "markdown" and re.fullmatch(r"[*]{2}[^*]+[*]{2}", one.value):
            part = one.value.strip("*")
        elif one.type in ("number_input", "text_input", "selectbox") and one.key.count("/") == 2:
            found[part, head].append(one.label)
    return found


def test_a_hand_case_s_own_laydown_is_shown_and_cannot_be_changed():
    at = app("laydown")
    assert at.title[0].value == "Laydown" and "Copy it to change it" in text(at)
    assert "The planner sets every figure of the facility: this app neither chooses the facility nor improves it" in text(at)
    figures = [b for kind in ("number_input", "text_input", "selectbox") for b in getattr(at, kind)
               if b.key.startswith("01_110/")]
    assert len(figures) == 23 and all(b.disabled for b in figures)
    assert plain("The engine plays 01_110 against the casualties in hand, 01_110.") in at.info[0].value
    assert "laydown/save it" not in [b.key for b in at.button] and "nothing but its name" not in text(at)


def test_surgical_teams_stand_beside_the_tables_and_staff_are_the_nurses_and_the_doctors():
    """Ruling R31. The facility file writes the team in the theatre's staff table; it is a thing, as a table is."""
    found = headed(app("laydown"))
    assert found["Theatre", "Places"] == ["Tables", "Surgical teams", plain("Turnaround (minutes)")]
    assert {part: figures for (part, head), figures in found.items()
            if head == "Staff" and "patients" not in part} == {
        "itu bay · critical care place": ["Nurses", "Doctors"]}


def test_a_pool_added_to_the_tables_falls_on_the_same_side_on_every_page(monkeypatch):
    """Two that no request asks for, so that the engine plays them as they stand: porters, who are people and are
    written among the theatre's own figures; and lifts, which are things and are written in a staff table."""
    (rows, scale), forms, given = contract.pool_rows(), contract.facility_rows(), dict(least=0)
    rows += [dict(name="porter", module="theatre", field=["porters"], counts="porters", scale=60, limits=False) | given,
             dict(name="lift", module="critical_care", field=["staff", "lift"], counts="lifts", scale=1) | given]
    forms["module"][0]["fields"] += " porters"
    forms["module"][1]["check"]["staff"]["keys"] += " lift"
    monkeypatch.setattr(contract, "pool_rows", lambda *_: (deepcopy(rows), scale))
    monkeypatch.setattr(contract, "facility_rows", lambda *_: deepcopy(forms))
    now = store.Hand()
    now.put(store.Casualties("three", run.load("01_110")["casualty"]))
    for name, many in (("two", 2), ("one", 1)):
        facility = run.load("01_110")["facility"] | {"name": name}
        facility["module"][0]["porters"] = facility["module"][1]["staff"]["lift"] = many
        now.put(store.Laydown(name, facility))
    at = app("laydown", **{store.HAND: now})
    found = headed(at)
    assert found["Theatre", "Staff"] == ["Porters"] and "Lifts" in found["itu bay · critical care place", "Places"]
    assert found["itu bay · critical care place", "Staff"] == ["Nurses", "Doctors"]
    assert "no casualty waits for a porter or a nurse or a doctor: " in text(at).replace("\\", "")
    for page, account in (("read", 0), ("compare", 1)):  # which table has places and things; the last has staff
        tables = [" ".join(table.value.index) for table in go(at, page).table]
        lanes, *load = (chart.proto.spec for chart in at.main.get("plotly_chart"))
        assert all("lift" in things and "porter" not in things for things in (tables[account], lanes)), page
        assert all("porter" in people and "lift" not in people for people in (tables[-1], *load)), page


def test_the_store_changes_no_hand_case_whatever_asks_it_to(monkeypatch):
    now = store.Hand()
    now.put(store.Laydown("01_110", run.load("01_110")["facility"], own=True))
    monkeypatch.setattr(store, "hand", lambda: now)
    with pytest.raises(store.Declined, match="Copy it to change it"):
        store.change(edited(now.laydowns["01_110"], ("module", 1, "places"), 2))
    assert now.laydowns["01_110"].facility == run.load("01_110")["facility"]


def test_a_copy_edited_is_still_so_after_read_has_been_looked_at():
    at = begun()
    assert shown(at)[BAYS] == 1 and not box(at, BAYS).disabled and in_hand(at).laydown == "mine"
    put(put(at, BAYS, 2), NURSES, 2)
    assert "itu bay, bays: was 1, now 2" in text(at).replace("\\", "")
    go(at, "read")
    assert at.selectbox(key="read/laydown").value == "mine" and at.selectbox(key="read/casualties").value == "01_110"
    assert plain("ended at minute 990") in text(at)
    go(at, "laydown")
    assert shown(at)[BAYS] == shown(at)[NURSES] == 2 and at.selectbox(key="laydown/in hand").value == "mine"


def test_two_bays_and_two_nurses_set_in_the_page_give_the_run_of_the_two_bay_case():
    at = put(put(begun(), BAYS, 2), NURSES, 2)
    assert run.play(world(at))["events"] == played("s0_110_two_bays")[1]["events"]
    go(at, "read")
    where = at.table[0].value
    assert plain("ended at minute 990") in text(at) and [*where["all states"]] == [990, 990, 1980, 990, 1980]
    assert [*where["free but wanted"]] == [120, 180, 150, 0, 0]


def test_two_laydowns_in_hand_keep_their_own_figures():
    at = put(begun("one"), BAYS, 2)
    put(copy(at, "two"), BAYS, 3)
    assert in_hand(at).laydowns["two"].copied[0] == "one" and "was 2, now 3" in text(at)
    assert shown(hold(at, "one"))[BAYS] == 2 and shown(hold(at, "01_110"))[BAYS] == 1
    put(hold(at, "one"), TABLES, 4)
    assert (shown(hold(at, "two"))[BAYS], shown(at)[TABLES]) == (3, 1)
    assert (shown(hold(at, "one"))[BAYS], shown(at)[TABLES]) == (2, 4)


def test_a_figure_written_in_the_step_in_which_another_laydown_is_chosen_is_written_in_the_one_it_stood_in():
    """A browser can send both at once, and the box that chooses stands first on the page."""
    at = hold(copy(begun("one"), "two"), "one")
    box(at, BAYS).set_value(7)
    hold(at, "two")
    now = in_hand(at)
    assert now.laydown == "two" and [now.laydowns[name].facility["module"][1]["places"] for name in ("one", "two")] == [7, 1]


def test_a_nought_is_refused_beside_its_box_read_shows_no_figure_and_putting_it_right_brings_the_run_back():
    at = put(begun(), BAYS, 0)
    head, under = at.warning
    sentence = plain("itu bay, bays: the model needs a whole number, 1 or more. You wrote 0.")
    assert sentence in head.value and under.value == sentence and not at.info
    assert text(at).count(plain("bays needs an integer >= 1")) == 2
    assert under_row(at, BAYS) == sentence and shown(at)[BAYS] == 0
    assert "names one thing at a time" in text(at)
    go(at, "read")
    assert sentence in at.warning[0].value and not at.table and not at.main.get("plotly_chart") and not at.info
    assert not at.error and not at.subheader
    go(at, "laydown")
    assert shown(at)[BAYS] == 0
    put(at, BAYS, 1)
    assert not at.warning and at.info
    assert plain("Run complete at minute 1,440") in go(at, "read").info[0].value and len(at.table) == 3


def under_row(at: AppTest, path: str) -> str:
    """The warning that stands right under the row a box is in, before any other row."""
    shown = [one for one in at.main if one.type in ("number_input", "markdown", "subheader", "warning")]
    after = shown[next(n for n, one in enumerate(shown) if one.type == "number_input" and one.key.endswith(f"/{path}")):]
    first = next(one for one in after if one.type != "number_input")
    return first.value if first.type == "warning" else ""


def test_a_refusal_about_a_casualty_says_that_both_decide_it():
    at = put(begun(), "module.1.ventilators", 0)
    assert "Whether casualty A can be played depends on both the laydown and the casualties" in text(at)
    assert "Casualty A is ventilated after surgery" in under_row(at, "module.1.ventilators")


def test_a_refusal_the_table_does_not_know_is_shown_word_for_word(monkeypatch):
    def refuse(raw: dict) -> str:
        raise run.Refused("The *well* is dry")

    at = begun()
    monkeypatch.setattr(run, "key", refuse)
    quiet(at.run())
    assert at.warning[0].value.endswith("The engine refused this, in these words:")
    assert at.code[0].value == "The *well* is dry" and len(at.warning) == 1 and "names one thing at a time" in text(at)


@pytest.mark.parametrize("name, why", [("", "blank"), ("01_110", "already"), ("r_age", "already"), ("mine", "already")])
def test_a_copy_needs_a_name_of_its_own(name, why):
    at = begun()
    before = deepcopy(in_hand(at).laydowns)
    copy(at, name)
    assert why in at.warning[0].value and in_hand(at).laydowns == before and in_hand(at).laydown == "mine"
    assert not quiet(at.run()).warning  # said once


def test_a_design_is_saved_opened_and_never_written_over_without_a_tick(designs):
    at = put(begun("Pod 3"), BAYS, 2)
    assert "Not saved" in text(at) and not designs.exists()
    quiet(at.button(key="laydown/save it").click().run())
    saved = (designs / "Pod-3.toml").read_bytes()
    assert plain("Saved: designs/Pod-3.toml holds it as it is now.") in text(at)
    put(at, BAYS, 3)
    quiet(at.button(key="laydown/save it").click().run())
    assert (designs / "Pod-3.toml").read_bytes() == saved
    same = plain("holds a laydown of the same name, Pod 3, that is not the same as this one.")
    assert same in at.warning[0].value and f"{same} Saving this one replaces it" in text(at)
    tick(at).check().run()
    quiet(at.button(key="laydown/save it").click().run())
    assert store.opened("Pod-3.toml", store.Laydown).facility == in_hand(at).laydowns["Pod 3"].facility
    fresh = app("laydown")
    assert fresh.selectbox(key="laydown/file").options == ["Pod-3.toml"]
    fresh.selectbox(key="laydown/file").set_value("Pod-3.toml").run()
    quiet(fresh.button(key="laydown/open it").click().run())
    assert in_hand(fresh).laydown == "Pod 3" and shown(fresh)[BAYS] == 3
    assert fresh.selectbox(key="laydown/file").value is None and "itu bay, bays: was 1, now 3" in text(
        fresh).replace("\\", "")


def tick(at: AppTest):
    """The box that says a file may be written over."""
    box, = [b for b in at.checkbox if "/over/" in b.key]
    return box


@pytest.mark.parametrize("page, what", [("laydown", "laydown"), ("casualties", "list")])
def test_the_page_names_the_other_design_that_saving_would_write_over(page, what, designs, streams):
    """Pod 3 and Pod-3 make one file. A2 asked for a tick there and did not say that it was another's."""
    folder = designs if page == "laydown" else streams
    at = app(page)

    def begin(name: str) -> None:
        at.text_input(key=f"{page}/copy").set_value(name)
        quiet(at.button(key=f"{page}/copy it").click().run())

    def save() -> None:
        quiet(at.button(key=f"{page}/save it").click().run())

    begin("Pod 3")
    save()
    saved = (folder / "Pod-3.toml").read_bytes()
    begin("Pod-3")
    other = plain(f"another {what}, Pod 3")
    assert f"is there already, and holds {other}" in text(at)
    assert tick(at).label == f"Write over {other}"
    save()
    assert f"holds {other}" in at.warning[0].value and (folder / "Pod-3.toml").read_bytes() == saved
    tick(at).check().run()
    # the tick was for what stood there: whatever another session puts there since, of any name, is not lost by it
    for there in (saved + b"# again\n", saved.replace(b"Pod 3", b"Pod: 3")):
        (folder / "Pod-3.toml").write_bytes(there)
        save()
        assert "is there already and holds another" in at.warning[0].value.replace("\\", "")
        assert (folder / "Pod-3.toml").read_bytes() == there and not tick(at).value
        tick(at).check().run()
    save()
    assert plain(f"Saved: {folder.name}/Pod-3.toml holds it as it is now.") in text(at) and not at.checkbox
    assert b"Pod: 3" not in (folder / "Pod-3.toml").read_bytes()


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_a_folder_that_stands_where_the_file_would_is_said_to_be_one_and_no_tick_is_offered(page, designs, streams):
    folder = designs if page == "laydown" else streams
    (folder / "mine.toml").mkdir(parents=True)
    at = app(page)
    at.text_input(key=f"{page}/copy").set_value("mine")
    quiet(at.button(key=f"{page}/copy it").click().run())
    assert plain(f"{folder.name}/mine.toml is a folder, and no file can be written in its place.") in text(at)
    assert "replaces it" not in text(at) and not at.checkbox and at.button(key=f"{page}/save it").disabled


def test_a_design_whose_names_the_engine_refuses_is_saved_and_opened_again_as_it_was(designs):
    names = {"module.1.name": "ICU\u00a02", "platform.0.name": "van\u200b"}  # neither space nor its absence can be seen
    at = begun("pod")
    for path, name in names.items():
        put(at, path, name)
    assert at.warning and "Invalid" in text(at)
    quiet(at.button(key="laydown/save it").click().run())
    assert plain("Saved: designs/pod.toml holds it as it is now.") in text(at)
    fresh = quiet(app("laydown").selectbox(key="laydown/file").set_value("pod.toml").run())
    quiet(fresh.button(key="laydown/open it").click().run())
    assert names.items() <= shown(fresh).items() and in_hand(fresh).laydowns["pod"] == in_hand(at).laydowns["pod"]


def test_opening_a_file_does_not_throw_away_what_was_changed_and_not_saved_without_saying_so(designs):
    at = put(begun(), BAYS, 2)
    quiet(at.button(key="laydown/save it").click().run())
    put(at, BAYS, 5)
    quiet(at.selectbox(key="laydown/file").set_value("mine.toml").run())
    assert plain("1 figure of it is not what the file holds. Opening the file throws those away") in at.warning[0].value
    quiet(at.button(key="laydown/open it").click().run())
    assert shown(at)[BAYS] == 5
    quiet(at.checkbox(key="laydown/lose/mine").check().run())
    quiet(at.button(key="laydown/open it").click().run())
    assert shown(at)[BAYS] == 2 and not at.warning


@pytest.mark.parametrize("there, why", [(b"\xff\xfe", "not text"), (b"= =", "not TOML"), (b"a = 1", "no laydown")])
def test_a_bad_file_gives_a_sentence_that_names_it_and_the_laydown_in_hand_stays(there, why, designs):
    designs.mkdir()
    (designs / "bad.toml").write_bytes(there)
    at = put(begun(), BAYS, 2)
    quiet(at.selectbox(key="laydown/file").set_value("bad.toml").run())
    assert plain("bad.toml cannot be opened") in at.warning[0].value and why in at.warning[0].value
    assert shown(at)[BAYS] == 2 and in_hand(at).laydown == "mine"
    assert "laydown/open it" not in [b.key for b in at.button]


def test_a_new_kind_of_place_appears_with_its_figures_under_the_names_the_tables_write(designs, monkeypatch):
    forms, pools = deepcopy(run.forms()), deepcopy(run.pools())
    forms["module"].append(dict(kind="holding", count=1, fields="kind cots staff", check={
        "staff": {"label": "holding.staff", "keys": "porter"}}))
    pools.append(dict(name="cot", module="holding", field=["cots"], counts="cots", least=1, scale=1))
    one = copied(store.Laydown("x", run.load("01_110")["facility"]), "tented")
    one.facility["module"].append(dict(kind="holding", cots=6, staff=dict(porter=2)))
    monkeypatch.setattr(run, "forms", lambda: forms)
    monkeypatch.setattr(run, "pools", lambda: pools)
    store.save(one)
    at = quiet(app("laydown").selectbox(key="laydown/file").set_value("tented.toml").run())
    quiet(at.button(key="laydown/open it").click().run())
    assert "Cots" in headed(at)["Holding", "Places"] and (box(at, "module.2.cots").label, 6) == (
        "Cots", shown(at)["module.2.cots"])
    put(at, "module.2.staff.porter", 5)
    assert in_hand(at).laydowns["tented"].facility["module"][2]["staff"] == {"porter": 5}


@pytest.mark.usefixtures("staff_limit")
def test_levels_of_care_staff_and_who_goes_first_are_told_as_they_are():
    at = begun()
    care = box(at, "module.1.stands_in_for")
    assert care.label == "Levels of care it gives" and care.value == "critical care and ward care"
    assert care.options == ["critical care", "critical care and ward care"]
    assert ("Staff do not rise by themselves when places do. As the engine stands, a casualty can wait for a nurse or a "
            "doctor, and a run can lock for want of one.") in text(at).replace("\\", "")
    assert "who goes first: the higher priority, then the earlier to ask" in text(at).replace("\\", "")
    assert not [b for b in at.selectbox if "age" in b.options]
    put(at, "module.1.stands_in_for", "critical care")
    assert in_hand(at).laydowns["mine"].facility["module"][1]["stands_in_for"] == []
    assert "Casualty B needs ward care after surgery" in at.warning[0].value


@pytest.mark.parametrize("limits, told, boxes", [
    (dict(nurse=False, doctor=False), "no casualty waits for a nurse or a doctor: ", []),
    (dict(nurse=False), "a casualty can wait for a doctor, and a run can lock for want of one; no casualty waits for a "
                        "nurse: ", ["Admission after surgery asks for"])])
def test_a_laydown_says_of_each_kind_of_staff_whether_a_casualty_waits_for_it(limits, told, boxes, monkeypatch):
    staff_measured(monkeypatch, **limits)
    at = begun()
    said = text(at).replace("\\", "")
    assert (f"As the engine stands, {told}what is drawn beyond those written here is counted on Read.") in said
    assert "once it is fit to move and what that waits for is free" in said and "what that asks for" not in said
    assert [b.label for b in at.selectbox if b.key.endswith("/policy.admission")] == boxes


@pytest.mark.parametrize(**EACH_TABLE)
def test_the_admission_setting_has_a_box_where_a_casualty_can_wait_for_staff_and_is_told_in_words_where_none_can(
        limits, can, cannot, monkeypatch):
    """Whichever value it has. What Laydown tells of a setting with no box, Read tells of the run, in the same words."""
    staff_limit(monkeypatch, **limits)
    at = begun()
    for value, asked in words.CHOICES.items():
        in_hand(at).put(edited(in_hand(at).laydowns["mine"], ADMISSION, value))
        shown = [*go(at, "laydown").main]
        boxes = [b.value for b in at.selectbox if b.key.endswith("/policy.admission")]
        told, = (shown[n + 1].value.splitlines() for n, one in enumerate(shown)
                 if one.type == "markdown" and "no box sets" in one.value)
        of_it = [line for line in told if "admission after surgery" in line]
        sentence = plain(f"admission after surgery asks for {asked}, and no casualty waits for {cannot}")
        assert (boxes, of_it) == (([asked], []) if can else ([], [f"- {sentence}"]))
        assert len(told) > 3 and {*told} <= {*text(go(at, "read")).splitlines()}


@pytest.mark.parametrize(**EACH_TABLE)
def test_a_design_that_differs_from_its_source_in_that_setting_alone_is_told_so_and_is_compared_by_what_it_changes(
        limits, can, cannot, designs, monkeypatch):
    """Opened from a file, which may carry either value whether or not there is a box for it."""
    staff_limit(monkeypatch, **limits)
    store.save(edited(copied(store.Laydown("01_110", run.load("01_110")["facility"]), "margin"), ADMISSION,
                      "packaging_margin"))
    at = quiet(app("laydown").selectbox(key="laydown/file").set_value("margin.toml").run())
    quiet(at.button(key="laydown/open it").click().run())
    asks = f"policy, admission after surgery {'asks' if cannot else 'waits'} for"
    was, now = words.CHOICES.values()
    assert f"{asks}: was {was}, now {now}" in text(at).replace("\\", "") and "nothing but its name" not in text(at)
    said = text(go(at, "compare")).replace("\\", "")
    if can:
        assert "1 figure differs, and 21 are the same." in said
        assert at.table[0].value.loc[asks].tolist() == [was, now]
    else:
        assert "No figure that can change a run differs between these laydowns." in said
        assert said.count("Every figure is the same in every design.") == 3 and "admission" not in said


def test_a_laydown_whose_file_has_another_rule_for_who_goes_first_is_told_so(designs):
    facility = run.load("r_age")["facility"] | {"name": "older"}
    store.save(store.Laydown("older", facility))
    at = quiet(app("laydown").selectbox(key="laydown/file").set_value("older.toml").run())
    quiet(at.button(key="laydown/open it").click().run())
    assert "the earlier to ask, whatever the priority" in text(at) and "Opened from a file" in text(at)
    assert not [s for s in at.subheader if "changed" in s.value]


def pages(facility: dict, casualty: list[dict]) -> Iterator[AppTest]:
    """Each page in turn, with these casualties in hand and a laydown opened whose file somebody has changed by hand since
    it was copied."""
    source, now = store.Laydown("01_110", run.load("01_110")["facility"], own=True), store.Hand()
    for one in (source, store.Casualties("some", casualty)):
        now.put(one)
    store.save(store.Laydown("by hand", facility | {"name": "by hand"}, copied=(source.name, source.facility)))
    at = quiet(app("laydown", **{store.HAND: now}).selectbox(key="laydown/file").set_value("by-hand.toml").run())
    quiet(at.button(key="laydown/open it").click().run())
    assert in_hand(at).laydown == "by hand"
    yield at
    yield from (go(at, page) for page in ("read", "casualties", "compare"))


@pytest.mark.parametrize("name, value, wrote", [
    ("queue", ["priority_age"], '["priority_age"]'), ("queue", {"a": 1}, "{ a = 1 }"), ("transfer", [], "[]"),
    ("transfer", ["single"], '["single"]'), ("send_on_when_fit", [True], "[true]"), ("send_on_when_fit", 1, "1"),
    ("send_on_when_fit", "true", '"true"'),
    ("surgery_reserves_itu_bay", {}, "{}"), ("surgery_reserves_itu_bay", 1, "1"), ("colour", ["red"], '["red"]')])
def test_a_setting_that_is_a_list_a_table_a_number_or_a_text_is_refused_as_the_file_writes_it_and_stops_no_page(
        name, value, wrote):
    """What a list holds, or a text spells, may be the very value the engine plays, so the words are the file's own,
    wherever they are said. A setting nobody knows is named by the engine, and stops no page either."""
    raw = run.load("01_110")
    policy = raw["facility"]["policy"]
    for n, at in enumerate(pages(raw["facility"] | {"policy": policy | {name: value}}, raw["casualty"])):
        said = text(at).replace("\\", "")
        assert ("the engine does not read colour." if name == "colour" else f"The file says {wrote}.") in said, n
        assert n or {f"- {name} = {wrote}", f"- policy.{name}: was {words.filed(policy.get(name))}, now {wrote}"} <= {
            *said.splitlines()}


@pytest.mark.parametrize("has, lacks", [
    (("theatre",), "critical care place"), (("critical_care",), "theatre"), ((), "theatre and no critical care place"),
    (("theatre", "ward"), "critical care place")])
def test_a_laydown_that_no_route_plays_is_not_played_and_every_page_says_so_by_the_kinds_of_place(has, lacks):
    for at in pages(holding(*has), run.load(SURGE)["casualty"]):
        said = text(at).replace("\\", "")
        assert (f"No route plays this laydown: it has no {lacks}, which every route uses. These kinds of place are played "
                "together, and no others: theatre and critical care place, by the standard route; theatre, critical care "
                "place and ward, by the route ward.") in said
        assert "This app does not ask the engine to play it." in said and "This laydown goes by" not in said


def test_a_laydown_that_lacks_a_kind_of_place_is_played_by_the_route_its_file_writes_out_which_the_app_keeps():
    """A theatre alone. Every page reads its run, and the one that sets a laydown offers it no other kind of place."""
    for n, at in enumerate(pages(holding("theatre") | {"route": SENT_ON}, run.load(SURGE)["casualty"])):
        said = text(at).replace("\\", "")
        assert "Run complete at minute" in said and not at.warning and not at.error, n
        assert in_hand(at).laydowns["by hand"].facility["route"] == SENT_ON
        if at.title[0].value == "Laydown":
            assert ("This laydown goes by a route of its own, which its file writes out and the app keeps, so no kind of "
                    "place is added to it or taken away here.") in said
            assert not offers(at) and words.UNSTAFFED in said


def test_a_laydown_whose_own_route_takes_nobody_to_some_of_its_places_is_not_played_and_every_page_names_them():
    """A theatre, a bay and a ward, by the route of a theatre alone."""
    for at in pages(holding(*KINDS) | {"route": SENT_ON}, run.load(SURGE)["casualty"]):
        said = text(at).replace("\\", "")
        assert ("This laydown has a theatre, a critical care place and a ward, and the route it goes by takes nobody to the "
                "critical care place and the ward.") in said
        assert f"The engine's own words: {NOBODY_TO.format(['critical_care', 'ward'])}." in said


@pytest.mark.parametrize("kind", ["tent", "platform", "policy", "critical care place", "theatre "])
def test_a_laydown_with_a_kind_of_place_nobody_knows_is_told_of_that_and_not_of_what_it_lacks(kind):
    """The tables have a form for a platform and for the policy, and neither is a kind of place. What the file says, and
    what it may say, is told as a file writes it."""
    raw = run.load("01_110")
    facility = raw["facility"]
    row = {"platform": facility["platform"][0], "policy": facility["policy"]}.get(kind, {}) | {"kind": kind}
    for at in pages(facility | {"module": [facility["module"][0], row]}, raw["casualty"]):
        said = text(at).replace("\\", "")
        assert f'a kind of place the engine does not play: "{kind}". It plays any of these: "theatre" (theatre), ' \
               '"critical_care" (critical care place) and "ward" (ward).' in said and "it has no" not in said


# ---- a ward, and the kinds of place a laydown may have or be without


WARD = {"beds": 1, "surge_places": 1, "turnaround_min": 30, "step_down_after_min": 240}  # as hand case 13 writes its own
CARE = "module.1.stands_in_for"


def offers(at: AppTest) -> dict[str, bool]:
    """The buttons that give a laydown a kind of place or take one away, and whether each can be pressed."""
    return {b.label: not b.disabled for b in at.button if b.label.startswith(("Add a ", "Take the "))}


def press(at: AppTest, act: str) -> AppTest:
    return quiet(at.button(key=f"laydown/{act}").click().run())


def routed(at: AppTest) -> str:
    """The one line that says which route plays the laydown, and why."""
    line, = [one for one in text(at).replace("\\", "").splitlines() if one.startswith("This laydown goes by ")]
    return line


def with_a_ward(at: AppTest) -> AppTest:
    """The page once a ward has been added and its four figures written."""
    press(at, "Add a ward")
    for field, value in WARD.items():
        put(at, f"module.2.{field}", value)
    return at


def test_a_ward_that_is_added_has_no_figure_in_it_until_the_planner_writes_each_and_is_played_once_all_are(designs):
    """Until then the engine refuses it by the first that is blank, which is said under its row, and it cannot be saved."""
    at = press(begun(), "Add a ward")
    assert headed(at)["Ward", "Places"] == [plain(label) for label in (
        "Name", "Beds", "Surge places", "Turnaround (minutes)", "Fit to step down (minutes in critical care)")]
    needs = {f"ward, {name}: the model needs a whole number, {least} or more. You wrote nothing.": field for field, name, least in (
        ("beds", "beds", 1), ("surge_places", "surge places", 0), ("turnaround_min", "turnaround (minutes)", 1),
        ("step_down_after_min", "fit to step down (minutes in critical care)", 1))}
    for blank in (4, 3, 2, 1):
        assert [shown(at)[f"module.2.{field}"] for field in WARD].count(None) == blank
        press(at, "save it")
        declined, head, under = (one.value.replace("\\", "") for one in at.warning)
        assert declined.startswith("mine was not saved. ward, ") and not designs.exists() and head.endswith(under)
        path = f"module.2.{needs[under]}"
        assert under_row(at, path) == at.warning[2].value
        put(at, path, WARD[needs[under]])
    assert not at.warning and "The engine plays mine against the casualties in hand, 01_110." in at.info[0].value.replace("\\", "")
    mine, bare = in_hand(at).laydowns["mine"].facility, run.load("01_110")["facility"]
    assert mine == bare | {"name": "mine", "route": "ward", "module": [
        *bare["module"], {"kind": "ward", "name": "ward"} | WARD]}
    assert [*go(at, "read").table[0].value.index][:4] == ["table", "surgical team", "itu bay", "ward"]


def test_the_route_that_plays_a_laydown_is_said_in_one_line_and_changes_with_the_kinds_of_place_in_it(designs):
    """Which levels of care the bay gives changes nothing where the laydown has a ward, so the box for it goes; what the
    engine then plays is said here as on Read. Without the ward again it is, figure for figure, what it was."""
    at = begun()
    assert offers(at) == {"Add a ward": True} and CARE in shown(at) and routed(at) == (
        "This laydown goes by the standard route, which the app chose because it has a theatre and a critical care place.")
    with_a_ward(at)
    assert offers(at) == {"Take the ward away": True} and CARE not in shown(at) and routed(at) == (
        "This laydown goes by the route ward, which the app chose because it has a theatre, a critical care place and a ward.")
    assert "- ward: was none, now one\n- ward, beds: was nothing, now 1\n- ward, surge places: was nothing, now 1" in text(
        at).replace("\\", "")
    for page in ("read", "laydown"):
        assert all(rule in text(go(at, page)).replace("\\", "") for rule in words.BY_ROUTE["ward"]["rules"]), page
    press(at, "save it")
    fresh = quiet(app("laydown").selectbox(key="laydown/file").set_value("mine.toml").run())
    press(fresh, "open it")
    assert in_hand(fresh).laydowns["mine"] == in_hand(at).laydowns["mine"] and routed(fresh) == routed(at)
    press(at, "Take the ward away")
    assert in_hand(at).laydowns["mine"].facility == run.load("01_110")["facility"] | {"name": "mine"}
    assert "nothing but its name" in text(at) and CARE in shown(at) and routed(at).startswith(
        "This laydown goes by the standard route, ") and not at.warning


def since(at: AppTest) -> list[str]:
    """What the page says has changed since the laydown was copied."""
    return [line for line in text(at).replace("\\", "").splitlines() if ": was " in line or "nothing but its name" in line]


def kept(at: AppTest) -> AppTest:
    """The laydown in hand saved, and opened again in another session."""
    name = in_hand(press(at, "save it")).laydown
    assert not at.warning and f"Saved: designs/{name}.toml holds it as it is now." in text(at).replace("\\", "")
    return press(quiet(app("laydown").selectbox(key="laydown/file").set_value(f"{name}.toml").run()), "open it")


@pytest.mark.parametrize("written, away, changes", [
    ({}, False, ["beds: was nothing, now 1", "surge places: was nothing, now 1", "turnaround (minutes): was nothing, now 30",
                 "fit to step down (minutes in critical care): was nothing, now 240"]),
    ({"beds": 2, "surge_places": 1}, False, ["beds: was 2, now 1", "turnaround (minutes): was nothing, now 30",
                                             "fit to step down (minutes in critical care): was nothing, now 240"]),
    ({}, True, []), ({"beds": 2, "surge_places": 1}, True, ["beds: was 2, now nothing", "surge places: was 1, now nothing"])])
def test_a_copy_of_a_laydown_that_was_not_whole_is_saved_once_it_is_and_goes_on_saying_what_each_figure_was(
        written, away, changes):
    """Its ward was blank, or half filled in, as it was copied; and is then filled in, or taken away again."""
    at = press(begun(), "Add a ward")
    for field, value in written.items():
        put(at, f"module.2.{field}", value)
    copy(at, "b")
    for field, value in {} if away else WARD.items():
        put(at, f"module.2.{field}", value)
    if away:
        press(at, "Take the ward away")
    told = [*(["- ward: was one, now none"] if away else []), *(f"- ward, {line}" for line in changes)]
    assert since(at) == told and since(kept(at)) == told == since(at)


def test_a_copy_of_a_laydown_with_a_figure_that_no_file_holds_is_saved_and_the_figure_put_back_is_no_change():
    at = put(copy(put(begun(), "module.0.turnaround_min", 1.5), "b"), "module.0.turnaround_min", 45)
    fresh = kept(at)
    assert since(at) == since(fresh) == ["- theatre, turnaround (minutes): was 1.5, now 45"]
    assert since(put(fresh, "module.0.turnaround_min", 1.5)) == ["- nothing but its name: every figure is as it was in mine"]


def test_a_hand_case_goes_by_the_route_its_places_are_played_by_and_no_kind_of_place_is_added_to_it_or_taken_away():
    at = app("laydown")
    assert offers(at) == {"Add a ward": False} and routed(at) == (
        "This laydown goes by the standard route because it has a theatre and a critical care place.")
    at = go(quiet(go(at, "read").selectbox(key="read/case").set_value(SURGE).run()), "laydown")
    assert offers(at) == {"Take the ward away": False} and routed(at) == (
        "This laydown goes by the route ward because it has a theatre, a critical care place and a ward.")
    figures = [b for kind in ("number_input", "text_input", "selectbox") for b in getattr(at, kind) if b.key.count("/") == 2]
    assert len(figures) == 27 and all(b.disabled for b in figures)
    assert "Fit to move (minutes after admission from surgery, or after stepping down)" in [
        b.label.replace("\\", "") for b in figures]
    assert offers(copy(at, "mine")) == {"Take the ward away": True} and "which the app chose" in routed(at)


@pytest.mark.parametrize("facility, plays, names", [
    (holding(*KINDS), "The route ward", "the standard route"),
    (run.load("01_110")["facility"] | {"route": "ward"}, "The standard route", "the route ward")], ids=["a ward", "no ward"])
def test_a_hand_case_whose_file_goes_by_a_route_that_its_places_are_not_played_by_is_not_said_to_go_by_theirs(
        facility, plays, names):
    now = store.Hand()
    now.put(store.Casualties("some", run.load(SURGE)["casualty"]))
    now.put(store.Laydown("its own", facility, own=True))
    said = text(app("laydown", **{store.HAND: now})).replace("\\", "")
    assert f"{plays} plays the kinds of place this laydown holds, and its file goes by {names}." in said
    assert "This laydown goes by" not in said


def test_a_laydown_whose_file_holds_two_wards_is_drawn_whole_and_neither_is_offered_to_be_taken_away():
    """Which only a file written by hand can. Every page says what is wrong with it, and stops at nothing."""
    facility = holding(*KINDS)
    two = facility | {"module": [*facility["module"], facility["module"][2] | {"name": "the other"}]}
    for n, at in enumerate(pages(two, run.load(SURGE)["casualty"])):
        assert "This laydown writes one kind of place twice: ward." in text(at).replace("\\", "")
        if n == 0:
            assert [s.value for s in at.subheader][:4] == ["Places", "Staff", "Platforms", "Policy"]
            assert len(shown(at)) == 32 and [headed(at)[ward, "Places"][1] for ward in ("Ward", "the other · ward")] == [
                "Beds"] * 2 and not offers(at)


@pytest.mark.parametrize("away_first", [True, False])
def test_a_figure_written_in_the_step_in_which_a_place_goes_is_written_where_its_own_place_then_stands(away_first):
    """A browser can send both at once. A file may write the ward before the critical care place, which then moves up; and
    a figure of the ward goes with it."""
    theatre, critical, ward = holding(*KINDS)["module"]
    now = store.Hand()
    now.put(store.Casualties("some", run.load(SURGE)["casualty"]))
    now.put(store.Laydown("mine", holding(*KINDS) | {"module": [theatre, ward, critical]}))
    at = app("laydown", **{store.HAND: now})
    written = [box(at, "module.2.places").set_value(3).key, box(at, "module.1.beds").set_value(7).key]
    away = [at.button(key="laydown/Take the ward away").click().key]
    step(at, *(away + written if away_first else written + away))
    assert in_hand(at).laydowns["mine"].facility["module"] == [theatre, critical | {"places": 3}]
    assert shown(at)[BAYS] == 3 and offers(at) == {"Add a ward": True} and not at.warning


@pytest.mark.parametrize("there, route", [(("ward", "critical_care", "theatre"), {}), (("theatre",), {"route": SENT_ON})])
def test_a_figure_typed_as_a_file_that_writes_its_places_otherwise_is_opened_finds_its_own_place_or_goes_with_it(
        there, route, designs):
    """The file holds the laydown in hand, by its name, with its places in another order or some of them gone. The figure
    is typed for a bay, once the button is pressed and before the page is drawn again."""
    rows = {row["kind"]: row for row in holding(*KINDS)["module"]}
    store.save(store.Laydown("mine", holding(*KINDS) | {"module": [rows[kind] for kind in there]} | route))
    now = store.Hand()
    now.put(store.Casualties("some", run.load(SURGE)["casualty"]))
    now.put(store.Laydown("mine", holding(*KINDS)))
    at = quiet(app("laydown", **{store.HAND: now}).selectbox(key="laydown/file").set_value("mine.toml").run())
    for tick in at.checkbox:
        quiet(tick.check().run())
    typed = box(at, BAYS).set_value(7).key
    step(at, at.button(key="laydown/open it").click().key, typed)
    held = in_hand(at).laydowns["mine"].facility["module"]
    assert [row["kind"] for row in held] == [*there]
    assert held == [rows[kind] | ({"places": 7} if kind == "critical_care" else {}) for kind in there]


def test_a_critical_care_place_that_is_added_beside_a_ward_is_asked_which_care_it_gives_as_the_engine_asks_it():
    """A theatre and a ward, as a file may hold them: no route plays the two alone. With a ward the answer changes nothing in
    a run, but the engine does not play a laydown that leaves it blank."""
    at = next(pages(holding("theatre", "ward"), run.load(SURGE)["casualty"]))
    assert offers(at) == {"Add a critical care place": True}
    press(at, "Add a critical care place")
    given = next(row for row in holding(*KINDS)["module"] if row["kind"] == "critical_care")
    blank = [path for path, value in shown(at).items() if path.startswith("module.2.") and value is None]
    assert "module.2.stands_in_for" in blank and len(blank) == 10
    for path in blank:
        _, _, *field = path.split(".")
        choice = path.endswith("stands_in_for")
        put(at, path, box(at, path).options[0] if choice else at_path(given, field))
    assert not at.warning and at.info and "module.2.stands_in_for" not in shown(at)
    placed = in_hand(at).laydowns["by hand"].facility
    assert placed["route"] == "ward" and placed["module"][2] == given | {
        "name": "critical care place", "stands_in_for": []}


# ---- a route of its own


@pytest.mark.parametrize("route", [{}, {"route": run.routes()[""]}])
def test_laydown_and_read_say_first_of_a_route_of_the_laydowns_own_that_the_lines_below_tell_the_standard_one(route):
    raw, first = run.load("01_110"), (
        "- a run of this laydown goes by the route its file carries; the settings below are told as the standard route uses "
        "them, and its own may do otherwise in all but who goes first")
    for at in islice(pages(raw["facility"] | route, raw["casualty"]), 2):
        told, = (m.value.splitlines() for m in at.markdown if "surgery does not start until" in m.value)
        assert (told[0] == first) == bool(route) == ("route" in " ".join(told)) and len(told) > 3


@pytest.mark.parametrize("route", ["nosuch", ""])
def test_nothing_is_said_of_a_run_by_a_route_that_there_is_not_on_the_page_that_says_so(route):
    raw = run.load("01_110")
    for at in pages(raw["facility"] | {"route": route}, raw["casualty"]):
        said = text(at).replace("\\", "")
        assert f'The file says "{route}", and no route in data/routes/ has that name.' in said
        assert "goes by the route" not in said


@pytest.mark.parametrize("first", [True, False])
def test_read_tells_of_the_route_of_the_laydown_in_hand_and_not_of_the_one_whose_run_was_kept(first):
    """The standard route written out plays the plan of none at all, so the engine is asked for one run of the two."""
    raw, now = run.load("01_110"), store.Hand()
    bare = raw["facility"] | {"name": "mine"}
    one = {False: bare, True: bare | {"route": tomllib.loads(contract.ROUTE.read_text(encoding="utf-8"))}}
    now.put(store.Casualties("some", raw["casualty"]))
    now.put(store.Laydown("mine", one[first]))
    store.played.clear()
    store.worked_out.clear()
    at = app("read", **{store.HAND: now})
    for carries in (first, not first):
        in_hand(at).put(store.Laydown("mine", one[carries]))
        assert ("goes by the route its file carries" in text(quiet(at.run()))) == carries


@pytest.mark.parametrize("route, words", [
    ({"a": 1}, "route: the file leaves out bill, leave, level and step and the engine does not read a."),
    *((SENT_ON | {part: rows}, words) for part, rows, words in (
        ("level", [3], "Expected level = {...}"), ("step", [], "Expected a list of steps"),
        *(("step", [SENT_ON["step"][0], SENT_ON["step"][1] | {"timer": [{"after": ["casualty", field], "then": "done"}]},
                    *SENT_ON["step"][2:]], f"{field} needs an integer >= 0") for field in ("id", "type")),
        ("bill", [{"request": "operate", "units": {"crane": 1}}, SENT_ON["bill"][1]],
         "Pools data/pools.toml does not list: ['crane']")))])
def test_a_route_that_a_laydown_writes_out_is_refused_by_what_it_leaves_out_or_in_the_engines_own_words_alone(route, words):
    """No page writes one. What is left out of its tables, or not read, is told in the sentence for that of any table; of
    the rest the table of sentences knows nothing, and none that is for something else is given."""
    raw = run.load("01_110")
    for at in pages(raw["facility"] | {"route": route}, raw["casualty"]):
        said = text(at).replace("\\", "").replace("\u2060", "")
        assert words in said and not re.search("What is written there|The file|the model needs", said)


@pytest.mark.parametrize("typed, wrote, whose", [
    (1.5, "1.5", "The engine's own words: bays needs an integer"), (-1, "-1", "The engine's own words: bays needs"),
    (5e9, "5,000,000,000", "This app does not ask the engine to play it.")])
def test_a_figure_typed_that_the_model_does_not_take_is_refused_in_words_goes_on_showing_and_nothing_is_played(
        typed, wrote, whose):
    at = put(begun(), BAYS, typed)
    needs = "takes no figure over 1,000,000,000, the last minute it plays to" if typed == 5e9 else (
        "needs a whole number, 1 or more")
    for said in (at.warning[0].value, at.warning[1].value):  # at the head of the page, and under the box
        assert f"itu bay, bays: the model {needs}. You wrote {wrote}." in said.replace("\\", "")
    assert text(at).replace("\\", "").replace("\u2060", "").count(whose) == 2 and not at.info
    assert shown(at)[BAYS] == typed and in_hand(at).laydowns["mine"].facility["module"][1]["places"] == typed
    assert not go(at, "read").table and f"You wrote {wrote}." in text(at).replace("\\", "")
    go(at, "laydown")
    assert shown(at)[BAYS] == typed and put(at, BAYS, 1e5).info  # as 1e5 is written for a hundred thousand
    assert in_hand(at).laydowns["mine"].facility["module"][1]["places"] == 100000
    assert type(in_hand(at).laydowns["mine"].facility["module"][1]["places"]) is int


def test_no_box_for_a_number_has_a_limit_or_drops_a_fraction_in_the_browser():
    """What a box hands over is what was written in it. Streamlit's own limits speak English of their own, and a box
    for whole numbers cuts 1.5 to 1 in the browser, before anything here sees it."""
    boxes = [b.proto for b in begun().number_input]
    assert len(boxes) == 20 and {(b.data_type == b.FLOAT, b.format, b.step) for b in boxes} == {(True, "%g", 1)}
    assert all(b.min < -1e300 and b.max > 1e300 for b in boxes)


def test_the_largest_figures_a_box_takes_are_played_and_read_whole():
    at = begun()
    for path in (TABLES, BAYS, NURSES, "module.1.staff.doctor", "platform.0.count"):
        put(at, path, BIGGEST)
    put(put(at, "platform.0.ready_min", 100000), "module.0.turnaround_min", 200000)
    end = run.play(world(at))["until"]
    whole = go(at, "read").table[0].value["all states"].iloc[0]
    assert whole == BIGGEST * end > 10**14 and words.number(whole) == f"{BIGGEST * end:,}"
    assert words.number(whole * 1000 + 1) == f"{BIGGEST * end * 1000 + 1:,}"  # a table's own whole number, and no float


@pytest.mark.parametrize("page, title", [("read", "What each resource did"), ("laydown", "Laydown"),
                                         ("casualties", "Casualties"), ("compare", "Compare")])
def test_a_page_opened_at_its_own_address_before_the_app_has_run_is_the_app_s_page(page, title, monkeypatch):
    """Streamlit runs a file of pages/ alone until app.py has run once; the page then sends the reader through it."""
    from streamlit.runtime.pages_manager import PagesManager
    monkeypatch.setattr(PagesManager, "uses_pages_directory", True)
    at = AppTest.from_file(str(run.ROOT / "planner" / "app.py"), default_timeout=30)
    quiet(at.switch_page(f"pages/{page}.py").run())
    assert at.title[0].value == title and PagesManager.uses_pages_directory is False
    assert at.session_state["asked for"] == ""


def test_the_page_gives_no_advice_no_verdict_and_no_outcome():
    at = put(begun(), BAYS, 0)
    for ward in (False, True):
        said = text(press(at, "Add a ward") if ward else at).replace("neither chooses the facility nor improves it", "")
        labels = [b.label for kind in ("number_input", "text_input", "selectbox", "button", "checkbox")
                  for b in getattr(at, kind)]
        assert not NEVER.findall("\n".join([said, *labels])), ward


def test_a_copy_of_a_hand_case_goes_on_saying_what_nobody_has_stated():
    at = go(begun(), "read")
    said = "does not state queue = priority_age, admission = coverage, {}nonvent_packaging_points = 60"
    assert said.format("ward_nurse_points = 30, ") in text(at).replace("\\", "")
    put(go(at, "laydown"), "policy.ward_nurse_points", 45)
    assert said.format("") in text(go(at, "read")).replace("\\", "")
    assert edited(in_hand(at).laydowns["mine"], ("name",), "x").copied[0] == "01_110"
