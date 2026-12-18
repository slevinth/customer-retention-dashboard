from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Customer Retention Analytics", page_icon="📊", layout="wide")

ROOT = Path(__file__).resolve().parent

# Search both locations: the intended analysis/output folder and files uploaded
# accidentally to the repository root.
SEARCH_DIRS = [ROOT / "analysis" / "output", ROOT, ROOT / "data" / "output"]


def find_file(filename):
    for folder in SEARCH_DIRS:
        candidate = folder / filename
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def load_csv(filename):
    path = find_file(filename)
    if path is None:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except Exception as exc:
        st.warning(f"Gagal membaca {filename}: {exc}")
        return pd.DataFrame()


def load_json(filename):
    path = find_file(filename)
    if path is None:
        return {}
