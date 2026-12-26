"""The Laydown page, driven as a planner drives it: copy, change, refused, put right, saved, opened, and read."""

from collections import defaultdict
from copy import deepcopy
import re

from engine import contract
import pytest
from streamlit.testing.v1 import AppTest

from planner import run, store, words
from planner.catalogue import BIGGEST
from planner.design import copied, edited
from planner.tests.support import EACH_TABLE, app, go, played, quiet, staff_limit, staff_measured, text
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


@pytest.mark.parametrize("typed, wrote, whose", [
    (1.5, "1.5", "The engine's own words: bays needs an integer"), (-1, "-1", "The engine's own words: bays needs"),
    (5e9, "5,000,000,000", "This app refuses it, before the engine plays it")])
def test_a_figure_typed_that_the_model_does_not_take_is_refused_in_words_goes_on_showing_and_nothing_is_played(
        typed, wrote, whose):
    at = put(begun(), BAYS, typed)
    needs = "takes no figure over 1,000,000,000" if typed == 5e9 else "needs a whole number, 1 or more"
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
    said = text(at).replace("neither chooses the facility nor improves it", "")
    labels = [b.label for kind in ("number_input", "text_input", "selectbox", "button", "checkbox")
              for b in getattr(at, kind)]
    assert not NEVER.findall("\n".join([said, *labels]))


def test_a_copy_of_a_hand_case_goes_on_saying_what_nobody_has_stated():
    at = go(begun(), "read")
    said = "does not state queue = priority_age, admission = coverage, {}nonvent_packaging_points = 60"
    assert said.format("ward_nurse_points = 30, ") in text(at).replace("\\", "")
    put(go(at, "laydown"), "policy.ward_nurse_points", 45)
    assert said.format("") in text(go(at, "read")).replace("\\", "")
    assert edited(in_hand(at).laydowns["mine"], ("name",), "x").copied[0] == "01_110"
