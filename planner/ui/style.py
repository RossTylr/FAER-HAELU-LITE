"""The one style sheet, written from the tokens. It is all the styling there is beyond the theme's own settings."""

from planner.ui import tokens as t


def keyed(name: str) -> str:
    """What finds a container of this key, or whose key begins so."""
    return f'[class*="st-key-ui-{name}"]'


PAGE = f"""
[data-testid="stHeader"] {{ background: transparent; height: 0; min-height: 0; }}
[data-testid="stMainBlockContainer"] {{ max-width: {t.WIDTH}px; padding: 0 {t.PAGE}px {t.PAGE}px; }}
[data-testid="stVerticalBlock"] {{ gap: {t.MID}px; }}
[data-testid="stHorizontalBlock"] {{ gap: {t.MID}px {t.WIDE}px; }}
[data-testid="stMain"] {{ font-variant-numeric: tabular-nums; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h3 {{ padding: 0; letter-spacing: 0; line-height: 1.3; }}
[data-testid="stMain"] h3 {{ margin-top: {t.SECTIONS - t.MID}px; padding: {t.SMALL}px 0 {t.HAIR}px; border-top: 1px solid {t.INK}; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :is(p, li) {{ font-size: {t.BODY}px; line-height: 1.5;
  max-width: 100ch; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p {{ margin: 0 0 {t.HAIR}px; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] > :last-child {{ margin-bottom: 0; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] ul {{ margin: 0; padding-left: {t.WIDE}px; }}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] li {{ margin: 0 0 {t.HAIR}px; padding: 0; }}
[data-testid="stMain"] [data-testid="stCaptionContainer"] :is(p, li) {{ font-size: {t.CAPTION}px; color: {t.MUTED};
  max-width: 120ch; }}
[data-testid="stMain"] [data-testid="stCaptionContainer"] {{ color: {t.MUTED}; opacity: 1; }}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p {{ font-size: {t.CAPTION}px; color: {t.MUTED}; line-height: 1.35; }}
"""

NOTICE = f"""
[data-testid="stAlertContainer"] {{ background: transparent; border: solid {t.INK}; border-width: 1px 0 0;
  padding: {t.SMALL}px 0; min-height: 0; border-radius: 0; }}
[data-testid="stMain"] [data-testid="stAlertContainer"] :is(p, li) {{ max-width: none; }}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {{ border-color: {t.HOT};
  border-width: 3px 0 0; }}
[data-testid="stExpander"] details {{ border: 0; border-top: 1px solid {t.RULE}; border-radius: 0; }}
[data-testid="stExpander"] summary {{ padding: {t.HAIR}px 0; }}
[data-testid="stMain"] [data-testid="stExpander"] summary p {{ font-size: {t.CAPTION}px; color: {t.SEA}; }}
[data-testid="stExpanderDetails"] {{ padding: {t.HAIR}px 0 {t.SMALL}px; }}
"""

# Where a table would be wider than the page its heads wrap, at a space or where the parts of a name are joined; its
# figures and the names of its rows do not. Streamlit lets text be broken within a word, and a head would be while there
# was still room for it whole; "normal" stops that, and so would "keep-all", but Safari then ends no line at a hyphen.
# The lines are balanced: filled one after another they would part "X less Y" within Y.
TABLE = f"""
[data-testid="stMain"] [data-testid="stTable"] :is(td, th) {{ padding: {t.HAIR}px {t.SMALL}px; color: {t.INK};
  font-size: {t.BODY}px; }}
[data-testid="stMain"] [data-testid="stTable"] thead th {{ border-bottom: 1px solid {t.INK}; vertical-align: bottom; }}
[data-testid="stMain"] [data-testid="stTable"] thead th, [data-testid="stMain"] [data-testid="stTable"] thead th p {{
  font-size: {t.CAPTION}px; color: {t.MUTED}; font-weight: {t.MEDIUM}; text-align: right !important;
  white-space: normal; word-break: normal; text-wrap: balance; }}
[data-testid="stMain"] [data-testid="stTable"] tbody td, [data-testid="stMain"] [data-testid="stTable"] tbody td p {{
  font-family: {t.MONO}; text-align: right !important; }}
[data-testid="stMain"] [data-testid="stTable"] tbody th p {{ font-weight: {t.MEDIUM}; }}
"""

FIELDS = f"""
[data-testid="stNumberInput"] input {{ text-align: right; font-family: {t.MONO}; }}
[data-testid="stNumberInput"] button {{ display: none; }}
[data-testid="stCheckbox"] [data-testid="stWidgetLabel"] :is(div, p) {{ white-space: normal; overflow: visible; }}
[data-testid="stElementToolbarButtonContainer"] {{ box-shadow: none; border: 1px solid {t.RULE}; }}
[data-testid="stMain"] [data-testid="stMultiSelect"] * {{ font-size: {t.CAPTION}px; }}
"""

BLOCKS = f"""
{keyed("masthead")} {{ border-bottom: 1px solid {t.INK}; padding: {t.MID}px 0 {t.SMALL}px; row-gap: {t.HAIR}px; }}
{keyed("masthead")} [data-testid="stMarkdownContainer"] p {{ white-space: nowrap; }}
{keyed("name")} p {{ font-size: {t.SECTION}px !important; font-weight: {t.BOLD}; margin-right: {t.WIDE}px; }}
{keyed("nav")} a {{ padding: {t.HAIR}px {t.SMALL}px; background: transparent !important; }}
{keyed("nav-here")} a {{ border-bottom: 2px solid {t.SEA}; border-radius: 0; }}
{keyed("nav-here")} a p {{ font-weight: {t.BOLD}; color: {t.INK}; }}
{keyed("masthead")} > :has(> {keyed("hand")}) {{ margin-left: auto; }}
{keyed("under")} p {{ max-width: none !important; }}
{keyed("hand")} [data-testid="stMarkdownContainer"] p {{ font-size: {t.CAPTION}px; white-space: normal; }}
{keyed("headline")} {{ gap: {t.HAIR}px; margin-top: {t.SMALL}px; }}
{keyed("headline")} [data-testid="stMarkdownContainer"]:not([data-testid="stCaptionContainer"] *) p {{
  font-size: {t.HEADLINE}px; line-height: 1.22; font-weight: {t.MEDIUM}; letter-spacing: -.01em; max-width: 60ch; }}
{keyed("facts")} [data-testid="stColumn"] {{ border-top: 1px solid {t.INK}; padding-top: {t.SMALL}px; }}
{keyed("facts")} p {{ line-height: 1.4 !important; }}
{keyed("facts")} p strong {{ display: block; font: {t.MEDIUM} {t.HEADLINE}px/1.15 {t.MONO}; letter-spacing: -.05em; }}
{keyed("chain")} [data-testid="stColumn"] {{ border-top: 1px solid {t.INK}; padding-top: {t.SMALL}px; }}
{keyed("chain")} [data-testid="stMarkdownContainer"] ul {{ list-style: none; padding: 0; margin: 0; }}
{keyed("lanes")} {{ background: {t.PANEL}; }}
{keyed("row")} {{ border-top: 1px solid {t.RULE}; padding: {t.SMALL}px 0 {t.HAIR}px; }}
{keyed("row")} [data-testid="stColumn"]:first-child [data-testid="stMarkdownContainer"] {{ padding-bottom: {t.SMALL}px; }}
.ui-key {{ display: flex; flex-wrap: wrap; gap: {t.HAIR}px {t.WIDE}px; font-size: {t.CAPTION}px; line-height: 1.35;
  color: {t.INK}; }}
.ui-key b {{ font-weight: {t.MEDIUM}; }}
.ui-key img {{ display: inline; vertical-align: -3px; margin-right: {t.HAIR}px; }}
.ui-bars {{ display: grid; grid-template-columns: max-content 1fr; gap: {t.SMALL}px {t.WIDE}px; align-items: center;
  font-size: {t.BODY}px; font-weight: {t.MEDIUM}; }}
.ui-bar {{ display: flex; height: 20px; border: 1px solid {t.MUTED}; background: {t.PANEL}; }}
.ui-bar i {{ display: block; }}
"""

SMALL = f"""
@media (max-width: {t.NARROW}px) {{
  [data-testid="stMainBlockContainer"] {{ padding: 0 {t.WIDE}px {t.PAGE}px; }}
  {keyed("name")} p {{ margin-right: {t.HAIR}px; }}
  {keyed("masthead")} {{ column-gap: {t.HAIR}px; }}
  {keyed("nav")} a {{ padding: {t.HAIR}px; }}
  {keyed("masthead")} > :has(> {keyed("hand")}) {{ margin-left: 0; }}
  {keyed("headline")} [data-testid="stMarkdownContainer"]:not([data-testid="stCaptionContainer"] *) p {{
    font-size: {t.TITLE}px; }}
  .ui-bars {{ grid-template-columns: 1fr; gap: {t.HAIR}px; }}
}}
"""

SHEET = f"<style>{PAGE}{NOTICE}{TABLE}{FIELDS}{BLOCKS}{SMALL}</style>"
