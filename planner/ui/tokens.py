"""Every colour, size, space and radius of the app, each written once. Pure: names and values, and no Streamlit.

planner/.streamlit/config.toml cannot read Python, so it writes some of these again; a test holds the two together.
"""

SANS = "'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace"

INK = "#153438"
MUTED = "#476266"
FAINT = "#66797d"  # a nought in a table
RULE = "#d4dedb"
PAPER = "#f4f5ef"  # the ground of the page
PANEL = "#ffffff"  # the ground of what is drawn or written in
SEA = "#006c67"
HOT = "#973519"  # a lock, or an account that does not add up
QUEUE = "#7d8f92"  # how many waited, over the lanes
ARRIVAL = "rgba(11, 95, 90, 0.45)"

# Each state's ground, and the ink of its pattern and its outline
STATES = {
    "working": ("#0b5f5a", "#0b5f5a"),
    "blocked": ("#e58a69", "#7a2a10"),
    "reserved": ("#e6e8f6", "#4a4f9a"),
    "turnaround": ("#f1e3bd", "#8a6a1c"),
    "off": ("#dfe4e6", "#5c6b72"),
    "free": (PANEL, RULE),
    "wanted": (PANEL, HOT),
    "surge": ("#f0dcea", "#7d2a63"),
}

# The five sizes, in pixels, and no other: of the pages and of what the charts write
HEADLINE, TITLE, SECTION, BODY, CAPTION = 28, 20, 16, 14, 12
REGULAR, MEDIUM, BOLD = 400, 500, 600

# The scale every gap is taken from, in pixels
HAIR, SMALL, MID, WIDE, SECTIONS, PAGE = 4, 8, 12, 16, 28, 40
RADIUS = 2
WIDTH = 1280  # the widest a page is laid out
NARROW = 760  # a window of this width or less has things under one another
