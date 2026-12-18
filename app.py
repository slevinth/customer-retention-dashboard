import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Customer Retention Analytics",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
# Support the three locations used during GitHub uploads.
# Preferred: analysis/output (inside the analysis folder)
# Also support: repository root (where the first upload placed the CSV files)
# and data/output (the original app layout).
CANDIDATE_DIRS = [
    BASE_DIR / "analysis" / "output",
    BASE_DIR,
    BASE_DIR / "data" / "output",
]
OUT_DIR = next(
    (folder for folder in CANDIDATE_DIRS if (folder / "skor_pelanggan.csv").exists()),
    BASE_DIR / "analysis" / "output",
)

def load_csv(filename):
    path = OUT_DIR / filename
    if not path.exists():
        return None
    return pd.read_csv(path)

def load_json(filename):
    path = OUT_DIR / filename
    if not path.exists():
