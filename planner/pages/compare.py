"""Compare: two or three laydowns against the one list of casualties in hand, and what differs between their runs.
Widgets and layout only: what is said and counted comes from compare, and what is drawn from charts."""

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/compare.py"
    st.switch_page("app.py")

from planner import account, charts, chain, compare, design, facts, store, words
from planner.compare import Line, Side
from planner.pages.shared import REFUSED, framed, in_hand, key_to_states, labelled, meanings, own_words, played, told
from planner.ui import blocks as ui
from planner.words import count, number, plain

PICKED, MOST = "compare/laydowns", 3


def chosen() -> None:
    """Which laydowns are put side by side, and the one list all of them are played against."""
    now = store.hand()
    name, laydowns, casualties = st.columns([1, 2, 1], vertical_alignment="bottom")
    with name:
        ui.title("Compare")
    if st.session_state.get(PICKED) != now.compared():
        st.session_state[PICKED] = now.compared()

    def picked() -> None:
        now.beside = tuple(st.session_state[PICKED])

    laydowns.multiselect("Laydowns, in the order you pick them", [*now.laydowns], key=PICKED, max_selections=MOST,
                         on_change=picked, placeholder="two or three of those in hand")
    in_hand(casualties, "Casualties", "compare/casualties", store.casualties)
    rows = store.casualties().casualty
    ui.note(plain(f"The casualties are the same for every laydown here: the list {now.casualties}, "
                     f"{count(len(rows), 'casualty')}, digest {design.digest(rows)}. Differences are the later laydown's "
                     "figure less the first's."))


def runs() -> tuple[list[Side], bool]:
    """Each laydown's run; and, for one the engine refuses, why, in its place. None if fewer than two are played; and
    whether any was refused."""
    found, now = [], store.hand()
    for name in now.compared():
        raw, record, why = played(now.laydowns[name])
        if record:
            teller = store.teller(raw)
            found.append(Side(name, teller.reading, teller.names))
        else:
            ui.notice("warning", f"**{plain(name)} is not compared: it is not played against these casualties.** "
                       f"{plain(why.sentence)}", icon=REFUSED)
            ui.note(own_words(why))
    return compare.beside(found) if len(found) > 1 else [], len(found) < len(now.compared())


def designs(sides: list[Side]) -> None:
    """What differs between the laydowns, figure by figure."""
    ui.section("What differs between the laydowns")
    names = [side.name for side in sides]
    facilities = [store.hand().laydowns[name].facility for name in names]
    if routes := compare.routed(names, facilities):
        ui.body(plain(routes))
    found, same = store.catalogue().beside(facilities)
    if not found:
        ui.body("No figure that can change a run differs between these laydowns.")
        return
    ui.ledger({figure: dict(zip(map(plain, names), map(plain, values))) for figure, values in found},
          "Each figure that differs")
    ui.body(plain(compare.apart(names, found, same)))


def tabled(sides: list[Side], title: str, lines: list[Line], unit: str) -> None:
    """The figures that are not the same in every design, with the differences; and those that are, named under them."""
    differ, same = compare.split(lines)
    names = [side.name for side in sides]
    heads = [plain(head) for head in [*names, *compare.less(names)]]

    def label(x: Line) -> str:
        return ", ".join(filter(None, [compare.called(sides, x.of) if x.of else "", x.what]))

    ui.section(title)
    if not lines:  # which only the staff can be without
        ui.body("No place in these laydowns has staff.")
        return
    if differ:
        ui.ledger({label(x): dict(zip(heads, [*x.figures, *x.differences])) for x in differ}, title)
    else:
        ui.body("Every figure is the same in every design.")
    left_out = "; ".join(f"{label(x)} ({number(x.figures[0])})" for x in same)
    ui.note(plain(f"In {unit}."))
    labelled(*(facts.growing(side.reading, side.name) for side in sides))
    if left_out:
        with st.expander("What is the same in every design"):
            ui.note(plain(f"In {unit}. The same in every design, and left out: {left_out}."))


def bedded(sides: list[Side]) -> bool:
    """Whether any design has a place with beds, which can be in surge."""
    return any(side.reading.beds for side in sides)


def drawn(sides: list[Side], casualties: str) -> None:
    """The lanes of every design on one time axis."""
    ui.section("The runs, minute by minute")
    key_to_states(set().union(*(side.reading.stood for side in sides)), bedded(sides), "none in these runs")
    left_out = compare.alike(sides)
    things = [r for r in compare.resources(sides, staff=False) if r not in left_out]  # one a design lacks has no lane
    ui.lanes(charts.beside([(side.name, side.stop, side.reading, side.names) for side in sides], things,
                           f"{words.listed(side.name for side in sides)} against casualties {casualties}"),
             "compare/lanes", f"The lanes of {count(len(sides), 'design')} on one time axis")
    step = charts.together([side.reading for side in sides], things)[0].step
    lane = words.lanes(step, any(side.reading.waits for side in sides)) if step else (
        "A lane is a pool, not a bed or a vehicle.")
    ui.note(f"{words.FLOW} {lane} The axis runs to the longest run's last "
               "minute. The dotted line is a design's own last minute, and nothing it did is drawn after that. "
               + (f"{words.STRIP} " if any(r in things for side in sides for r in side.reading.surge_places) else "")
               + (plain("Not drawn, because apart from standing free each did the same in every design, minute by "
                        f"minute: {words.listed(compare.called(sides, r) for r in left_out)}.") if left_out else ""))


def page() -> None:
    chosen()
    try:
        sides, refused = runs()
    except (compare.Unlike, account.Unbalanced) as said:
        ui.notice("wrong", f"**These runs are not compared.** {plain(said)}")
        return
    if not sides:
        ui.body("Two laydowns that are played are needed here. " + (
            "What is said above is to be put right, in the laydown or in the list of casualties, or others picked."
            if refused else "Copy one on the Laydown page and change it, or open another hand case on Read; which of "
                            "those in hand are compared is picked above."))
        return
    for one in sorted(sides, key=lambda side: side.reading.status != "locked"):  # a lock first
        told(chain.Teller(one.reading, one.names), one.name)
    ui.note(plain(f"In each figure, in this order: {' / '.join(side.name for side in sides)}."))
    ui.facts(compare.numerals(sides))
    labelled(*(facts.growing(side.reading, side.name) for side in sides))
    with st.expander("The three facts in full"):
        ui.body(ui.bullets(compare.facts(sides)))
        ui.note("They are always these three: of the minutes blocked or free but wanted, those that differ most between "
                "the designs (if none do, what stands so still); of what the waits were short of, what differs most, the "
                "largest of the others, and what those still waiting lack; and to which minute each run is read.")
    designs(sides)
    drawn(sides, store.hand().casualties)
    ui.note(plain(compare.window(sides)))
    meanings(bedded(sides))
    tabled(sides, "Where the time went", compare.things(sides), "units for how many there are, and unit-minutes")
    ui.note("Each account sums to what the design has times the minutes its run is read for, so where one is read "
               "for longer, part of a difference in the minutes free comes of that. Free but wanted is part of free: "
               "of the unit-minutes free, those in which a waiting casualty asked for the unit and was short of "
               f"something else, {words.TOGETHER}." + (
                   f" {words.capital(words.SURGE)} is {words.OVER_BEDS}." if bedded(sides) else ""))
    lacking = compare.lacking(sides)
    tabled(sides, "What waiting casualties were short of", [*compare.waited(sides), *lacking],
           "casualty-minutes" + (", and casualties for those still waiting" if lacking else ""))
    ui.note("One wait can be short of several things at once, so the rows do not sum.")
    tabled(sides, "Staff drawn", compare.staffed(sides), "people, and person-minutes")
    ui.body("**Not said here:** which design is better, whether a difference is worth having, or what any "
                "casualty's wait means. The planner decides.")


framed("Compare", page)
