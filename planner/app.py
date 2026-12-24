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
st.navigation([st.Page("pages/read.py", title="Read", default=True)], position="top").run()
