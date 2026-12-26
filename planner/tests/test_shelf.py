"""Save and Open it beside what else one step can carry. A browser may send two changes together, in either order, before
the page is drawn again: here one of the two is pressed, on both pages that have them, in the step in which another is
put in hand or another file is chosen."""

from dataclasses import replace
import shutil

import pytest
from streamlit.runtime.pages_manager import PagesManager
from streamlit.testing.v1 import AppTest

from planner import run, store, tomlio
from planner.design import Casualties, Laydown, copied, edited
from planner.store import Kept
from planner.tests.support import app, go, quiet, step, text

BAYS = ("module", 1, "places")
RAW = run.load("01_110")
OWN = {"laydown": Laydown("01_110", RAW["facility"], own=True),
       "casualties": Casualties("01_110", RAW["casualty"], own=True)}


@pytest.fixture(autouse=True)
def served(monkeypatch):
    """Have app.py run at every step, as a server does. AppTest runs it as the app opens, and after that the file of
    each page gone to, alone."""
    monkeypatch.setattr(PagesManager, "is_pages_directory_enabled", False)


def with_(one: Kept, name: str, figure: int) -> Kept:
    """A copy of one by this name, with a figure of its own to know it by."""
    made = copied(one, name)
    return edited(made, BAYS, figure) if isinstance(made, Laydown) else replace(
        made, casualty=[made.casualty[0] | {"surgery_min": figure}, *made.casualty[1:]])


def figure(one: Kept) -> int:
    return one.facility["module"][1]["places"] if isinstance(one, Laydown) else one.casualty[0]["surgery_min"]


def begun(page: str) -> AppTest:
    """The page with a hand case's own and three unsaved copies in hand, and "mine", the last of them, shown."""
    now = store.Hand()
    for one in OWN.values():
        now.put(one)
    for name, n in (("日本", 80), ("other", 70), ("mine", 50)):
        now.put(with_(OWN[page], name, n))
    return app(page, **{store.HAND: now})


def there(at: AppTest, page: str) -> tuple[dict[str, tuple[str, int]], str]:
    """What is in hand under each name, by what it calls itself and the figure it is known by; and which is shown."""
    now = at.session_state[store.HAND]
    return ({name: (one.name, figure(one)) for name, one in now.named(OWN[page]).items()},
            now.laydown if page == "laydown" else now.casualties)


def write(at: AppTest, page: str, n: int) -> None:
    """Write a figure in what is shown, to be sent with whatever is pressed next."""
    if page == "laydown":
        next(b for b in at.number_input if b.key.endswith("/module.1.places")).set_value(n)
    else:
        at.session_state[at.session_state["casualties/base"][0]] = {
            "edited_rows": {0: {"surgery_min": n}}, "added_rows": [], "deleted_rows": []}


def ask(at: AppTest, page: str, what: str) -> str:
    """Ask for another to be put in hand. The key of the widget that does it."""
    if what not in ("a copy", "a file"):
        at.selectbox(key=f"{page}/in hand").set_value(what)
        return f"{page}/in hand"
    if what == "a copy":
        at.text_input(key=f"{page}/copy").set_value(what)
    at.button(key=f"{page}/{'copy' if what == 'a copy' else 'open'} it").click()
    return f"{page}/{'copy' if what == 'a copy' else 'open'} it"


@pytest.mark.parametrize("over", [False, True], ids=["a new file", "written over"])
@pytest.mark.parametrize("first", ["save", "the other"])
@pytest.mark.parametrize("what", ["other", "01_110", "a copy", "a file"])
@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_save_saves_the_one_it_was_drawn_for_and_the_page_goes_on_to_the_one_asked_for(page, what, first, over):
    """With what was written in it in that same step, and by the tick that was drawn with it, where its file is there
    already. Nothing in hand is then under another's name, or gone."""
    for name in ["mine"] * over + ["a file"] * (what == "a file"):
        store.save(with_(OWN[page], name, 90))
    at = begun(page)
    before, _ = there(at, page)
    if what == "a file":
        quiet(at.selectbox(key=f"{page}/file").set_value("a-file.toml").run())
    write(at, page, 60)
    for tick in [b for b in at.checkbox if "/over/mine/" in b.key]:
        tick.check()
    keys = [f"{page}/save it", ask(at, page, what)]
    at.button(key=keys[0]).click()
    step(at, *(keys if first == "save" else keys[::-1]))
    put = {"a copy": {what: (what, 60)}, "a file": {what: (what, 90)}}.get(what, {})
    assert there(at, page) == (before | {"mine": ("mine", 60)} | put, what) and not at.warning
    now, folder = at.session_state[store.HAND], store.place(type(OWN[page]))
    assert store.files(folder) == sorted(["mine.toml", *["a-file.toml"] * (what == "a file")])
    assert store.opened("mine.toml", type(OWN[page])) == now.named(OWN[page])["mine"]
    at.selectbox(key=f"{page}/in hand").set_value("mine").run()
    assert f"Saved: {folder.name}/mine.toml holds it as it is now." in text(at).replace("\\", "")


@pytest.mark.parametrize("first", ["save", "the other"])
@pytest.mark.parametrize("what", ["mine", "other", "01_110", "日本", "a copy"])
@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_that_one_was_not_saved_is_said_once_on_the_page_as_it_then_is_whichever_is_shown(page, what, first):
    """It is mine, which may be shown still. A hand case's own has no Save of its own, and the sentence once came up
    later, under a list it was not of. 日本 can name no file, and its Save box says so in place of all else."""
    store.save(with_(OWN[page], "mine", 90))
    at = begun(page)
    keys = [f"{page}/save it", ask(at, page, what)]
    at.button(key=keys[0]).click()
    step(at, *(keys if first == "save" else keys[::-1]))
    held, shown = there(at, page)
    assert shown == what and held["mine"] == ("mine", 50)
    told, = (one.value.replace("\\", "") for one in at.warning if "was not saved" in one.value)
    assert told.startswith("mine was not saved: mine.toml is there already")
    at.selectbox(key=f"{page}/in hand").set_value("mine").run()
    assert not at.warning and figure(store.opened("mine.toml", type(OWN[page]))) == 90


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_what_was_not_done_on_a_page_that_was_left_in_that_step_is_not_said_when_it_is_come_back_to(page):
    """Save is pressed and another page gone to in one step. That page has no place for the sentence."""
    store.save(with_(OWN[page], "mine", 90))
    at = begun(page)
    at.button(key=f"{page}/save it").click()
    assert go(at, "read").title[0].value == "What each resource did" and "was not saved" not in text(at)
    assert there(go(at, page), page)[1] == "mine" and "was not saved" not in text(at)


def begun_to_open(page: str, ticked: bool = False) -> AppTest:
    """The page with mine.toml chosen to be opened, which would throw away what is in hand under that name; and, if
    ticked, with the tick that it may be."""
    for name in ("mine", "other", "a file"):
        store.save(with_(OWN[page], name, 90))
    at = begun(page)
    quiet(at.selectbox(key=f"{page}/file").set_value("mine.toml").run())
    if ticked:
        quiet(at.checkbox(key=f"{page}/lose/mine").check().run())
    return at


@pytest.mark.parametrize("ticked", [False, True], ids=["no tick", "a tick for the first"])
@pytest.mark.parametrize("file, shown", [("a-file.toml", "a file"), ("other.toml", "mine"), (None, "mine")])
@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_open_it_opens_the_file_chosen_in_that_step_and_not_the_one_it_was_drawn_for(page, file, shown, ticked):
    """What is in hand and not saved is as it was: under the name of the file chosen before, whether or not it was ticked
    that it may go; and under that of the one now chosen, for which nobody was asked yet. A box that is cleared opens
    nothing."""
    at = begun_to_open(page, ticked)
    before, _ = there(at, page)
    at.selectbox(key=f"{page}/file").set_value(file)
    at.button(key=f"{page}/open it").click()
    step(at)
    put = {"a file": ("a file", 90)} if shown == "a file" else {}
    assert there(at, page) == (before | put, shown)
    assert [box.value for box in at.checkbox if "/lose/" in box.key] == [False] * (file == "other.toml")
    assert ("called other is in hand already" in text(at)) is (file == "other.toml")


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_a_file_that_cannot_be_opened_chosen_in_that_step_is_told_once_and_what_is_in_hand_stays(page):
    at = begun_to_open(page)
    before = there(at, page)
    (store.place(type(OWN[page])) / "bad.toml").write_text("= = =")
    at.run().selectbox(key=f"{page}/file").set_value("bad.toml")
    at.button(key=f"{page}/open it").click()
    step(at)
    assert there(at, page) == before and [w.value.startswith("bad\\.toml cannot be opened") for w in at.warning] == [True]


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_a_tick_that_one_may_be_thrown_away_is_not_for_another_that_its_file_comes_to_hold(page):
    at = begun_to_open(page, True)
    before, _ = there(at, page)
    (store.place(type(OWN[page])) / "mine.toml").write_text(tomlio.dumps(store.document(with_(OWN[page], "other", 90))))
    quiet(at.button(key=f"{page}/open it").click().run())
    assert there(at, page) == (before, "mine") and "called other is in hand already" in text(at)
    assert not at.checkbox(key=f"{page}/lose/other").value
    quiet(at.checkbox(key=f"{page}/lose/other").check().run())
    quiet(at.button(key=f"{page}/open it").click().run())
    assert there(at, page) == (before | {"other": ("other", 90)}, "other")


def hand_case(name: str, bays: int, surgery: int) -> None:
    """Write a hand case. What it calls its facility is not its own name, as in every hand case that names one."""
    (run.CASES / f"{name}.toml").write_text(tomlio.dumps({
        "name": name, "facility": with_(OWN["laydown"], name, bays).facility | {"name": RAW["facility"]["name"]},
        "casualty": with_(OWN["casualties"], name, surgery).casualty}))


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_a_hand_case_that_comes_to_have_the_name_of_what_is_in_hand_does_not_take_its_place(page, monkeypatch, tmp_path):
    """Neither of its two is put in hand, whichever of them would throw something away, and Read says so. A hand case's own
    is read again: nobody has changed it here."""
    monkeypatch.setattr(run, "CASES", shutil.copytree(run.CASES, tmp_path / "cases"))
    at = begun(page)
    before = [there(at, sort) for sort in OWN]
    hand_case("mine", 3, 40)
    hand_case("01_110", 3, 40)
    quiet(go(at, "read").selectbox(key="read/case").set_value("mine").run())
    told, = (one.value.replace("\\", "") for one in at.warning if "hand case" in one.value)
    assert [there(at, sort) for sort in OWN] == before
    assert told.startswith(f"A {store.WHAT[type(OWN[page])]} called mine is in hand already, and 1 figure of it is not")
    assert told.endswith("So the hand case mine is not put in hand, and what was in hand is in hand still.")
    quiet(at.selectbox(key="read/case").set_value("01_110").run())
    assert [there(at, sort)[0]["01_110"][1] for sort in OWN] == [3, 40] and "is not put in hand" not in text(at)


@pytest.mark.parametrize("page", ["laydown", "casualties"])
def test_a_hand_case_whose_every_figure_is_what_is_in_hand_by_its_name_is_put_in_hand(page, monkeypatch, tmp_path):
    monkeypatch.setattr(run, "CASES", shutil.copytree(run.CASES, tmp_path / "cases"))
    at = begun(page)
    hand_case("mine", 50, 50)
    quiet(go(at, "read").selectbox(key="read/case").set_value("mine").run())
    assert "is not put in hand" not in text(at) and [there(at, sort)[0]["mine"][1] for sort in OWN] == [50, 50]
