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
OUT_DIR = BASE_DIR / "analysis" / "output"
if not OUT_DIR.exists():
    OUT_DIR = DATA_DIR / "output"

def load_csv(filename):
    path = OUT_DIR / filename
    if not path.exists():
        return None
    return pd.read_csv(path)

def load_json(filename):
    path = OUT_DIR / filename
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return json.load(f)

scores = load_csv("skor_pelanggan.csv")
metrics = load_csv("metrik_model_uji.csv")
segments = load_csv("segmen_kota.csv")
segment_profile = load_csv("profil_segmen_kota.csv")
scenarios = load_csv("skenario_manfaat_biaya.csv")
monitoring = load_csv("demo_pemantauan_pergeseran.csv")
