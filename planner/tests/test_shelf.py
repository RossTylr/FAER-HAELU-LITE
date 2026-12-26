"""Save beside what else one step can carry. A browser may send two changes together, in either order, before the page
is drawn again: here Save is pressed, on both pages that have it, in the step in which another is put in hand."""

from dataclasses import replace

import pytest
from streamlit.runtime.pages_manager import PagesManager
from streamlit.testing.v1 import AppTest

from planner import run, store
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
