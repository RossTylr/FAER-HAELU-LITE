"""The HAELU-lite planner app. Run it from the repository root:

    .venv/bin/streamlit run planner/app.py
"""

from pathlib import Path
import sys

import streamlit as st

ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:  # Streamlit puts planner/ itself on the path; the packages are imported from the root
    sys.path.insert(0, ROOT)

st.set_page_config(page_title="HAELU-lite planner", layout="wide")
page = st.navigation([st.Page("pages/read.py", title="Read", default=True),
                      st.Page("pages/laydown.py", title="Laydown"),
                      st.Page("pages/casualties.py", title="Casualties"),
                      st.Page("pages/compare.py", title="Compare")], position="hidden")  # each page draws the menu in its masthead
asked = st.session_state.get("asked for")
st.session_state["asked for"] = ""
if asked:  # a page opened at its own address before this file had run sent the reader here: go on to it
    st.switch_page(asked)
page.run()
st.session_state.pop("declined", None)  # what this page had no place to say is not said later, over something else
