"""How the app looks: one place for every colour and size, and no page that styles itself."""

import ast
import re
import tomllib

import pytest

from planner import charts, run
from planner.ui import tokens
from planner.ui.style import SHEET

HERE = run.ROOT / "planner"
THEME = tomllib.loads((HERE / ".streamlit" / "config.toml").read_text())
PAGES = [*sorted((HERE / "pages").glob("*.py")), HERE / "app.py"]
ELSEWHERE = [p for p in [*HERE.glob("*.py"), *(HERE / "pages").glob("*.py"), *(HERE / "ui").glob("*.py")]
             if p.name != "tokens.py"]
# what a page may ask of Streamlit for text only through planner/ui
TEXT = {"markdown", "html", "write", "title", "header", "subheader", "caption", "text", "info", "warning", "error",
        "success", "table", "dataframe", "metric", "plotly_chart", "divider", "iframe"}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_no_page_writes_html_or_a_style_or_text_but_through_the_building_blocks(page):
    tree = ast.parse(page.read_text())
    calls = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and not (isinstance(node.func.value, ast.Name)
                                                               and node.func.value.id in ("ui", "charts"))]
    assert not TEXT & {*calls}
    for node in ast.walk(tree):
        assert not (isinstance(node, ast.keyword) and node.arg in ("unsafe_allow_html", "style", "border"))
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert not re.search(r"</?[a-z]+[ >]|#[0-9a-fA-F]{6}\b|\d(px|rem)\b", node.value), node.value


@pytest.mark.parametrize("path", ELSEWHERE, ids=lambda p: p.name)
def test_no_colour_and_no_font_is_written_but_in_the_tokens(path):
    assert not re.search(r"#[0-9a-fA-F]{6}\b|rgba?\(|system-ui|Georgia|IBM Plex", path.read_text())


def test_the_theme_writes_what_the_tokens_do():
    theme = THEME["theme"]
    assert [theme[k] for k in ("primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor", "borderColor",
                               "font", "codeFont", "baseFontSize")] == [
        tokens.SEA, tokens.PAPER, tokens.PANEL, tokens.INK, tokens.RULE, tokens.SANS, tokens.MONO, tokens.BODY]
    assert theme["headingFontSizes"] == [f"{n}px" for n in (tokens.TITLE, tokens.SECTION, tokens.SECTION)]
    assert theme["baseRadius"] == theme["buttonRadius"] == f"{tokens.RADIUS}px" and tokens.RADIUS <= 2
    known = {v for v in vars(tokens).values() if isinstance(v, str)}
    assert {v for v in theme.values() if isinstance(v, str) and v.startswith("#")} <= known


def test_the_fonts_are_the_app_s_own_and_come_from_no_other_place():
    faces = THEME["theme"]["fontFaces"]
    assert THEME["server"]["enableStaticServing"]
    assert {(f["family"], f["weight"]) for f in faces} == {
        ("IBM Plex Sans", "400"), ("IBM Plex Sans", "500"), ("IBM Plex Sans", "600"),
        ("IBM Plex Mono", "400"), ("IBM Plex Mono", "500")}
    for face in faces:
        file = HERE / face["url"].removeprefix("app/")
        assert file.read_bytes()[:4] == b"wOF2", face
    assert "SIL Open Font License" in (HERE / "static" / "fonts" / "LICENSE.txt").read_text()
    assert "http" not in SHEET


def test_the_sheet_has_no_shadow_no_gradient_no_side_border_and_only_the_five_sizes():
    assert not re.search(r"shadow(?!: none)|gradient|border-(left|right)", SHEET)
    sizes = {int(n) for n in re.findall(r"(?:font-size: |font: \d+ )(\d+)px", SHEET)}
    assert sizes <= {tokens.HEADLINE, tokens.TITLE, tokens.SECTION, tokens.BODY, tokens.CAPTION}
    assert {int(n) for n in re.findall(r"border-radius: (\d+)", SHEET)} <= {0, tokens.RADIUS}


@pytest.mark.parametrize("state", charts.LOOKS)
def test_a_bar_of_shares_and_the_key_are_drawn_from_the_look_the_lanes_have(state):
    from base64 import b64decode
    for address in (charts.tile(state), charts.swatch(state).partition('src="')[2].partition('"')[0]):
        svg = b64decode(address.partition(",")[2]).decode()
        look = charts.LOOKS[state]
        assert look.fill in svg and (look.ink in svg and "<path" in svg if look.shape else "<path" not in svg)
