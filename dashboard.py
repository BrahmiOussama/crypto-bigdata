# dashboard.py
"""
Dashboard Streamlit pour le projet Crypto (BTC/USDT).
- Par défaut lit 'trades.csv' dans le même dossier.
- Option : décommenter la section MongoDB pour lire depuis Atlas.
Exécution : streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import os

st.set_page_config(page_title="Crypto Dashboard", layout="wide")

# -----------------------------
# Configuration : changer si besoin
# -----------------------------
CSV_PATH = "trades.csv"   # fichier local par défaut
USE_MONGODB = False       # passe à True si tu veux lire depuis MongoDB (et configurer la section plus bas)

# -----------------------------
# (Optionnel) Connexion MongoDB - à activer quand Atlas fonctionne
# -----------------------------
# from pymongo import MongoClient
# import certifi
# MONGO_URI = "mongodb+srv://<user>:<password>@cluster0.example.mongodb.net/crypto_db?retryWrites=true&w=majority"
# def load_from_mongo():
#     client = MongoClient(MONGO_URI, tls=True, tlsCAFile=certifi.where(), serverSelectionTimeoutMS=10000)
#     db = client.crypto_db
#     docs = list(db.trades.find().limit(10000))
#     if not docs:
#         return pd.DataFrame()
#     df = pd.DataFrame(docs)
#     return df

# -----------------------------
# Chargement des données
# -----------------------------
@st.cache_data
def load_data_from_csv(path):
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path)

    # Tentative de conversion du temps
    if "time" in df.columns:
        try:
            df["time"] = pd.to_datetime(df["time"], errors="coerce")
        except Exception:
            df["time"] = pd.to_datetime(df["time"], unit="ms", errors="coerce")

    # Harmonisation des noms
    for c in ["price", "p", "price_usd"]:
        if c in df.columns and "price" not in df.columns:
            df = df.rename(columns={c: "price"})
            break

    for c in ["qty", "quantity", "q"]:
        if c in df.columns and "qty" not in df.columns:
            df = df.rename(columns={c: "qty"})
            break

    return df

def load_data():
    if USE_MONGODB:
        st.warning("MongoDB usage is enabled but the MongoDB loader is commented out. Edit the script to activate.")
        return pd.DataFrame()
    else:
        return load_data_from_csv(CSV_PATH)

df = load_data()

# -----------------------------
# Page header
# -----------------------------
st.title("📊 Crypto Dashboard — BTC/USDT (simulation / CSV)")
st.markdown("Dashboard interactif pour analyser les trades. Par défaut: lecture depuis `trades.csv`.")

if df.empty:
    st.warning("Aucune donnée trouvée. Placez un fichier 'trades.csv' dans le dossier, ou activez MongoDB.")
    st.stop()

# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filtres")

# ✅ Filtre temporel corrigé
if "time" in df.columns:
    min_time = df["time"].min()
    max_time = df["time"].max()
    if pd.notna(min_time) and pd.notna(max_time):
        # Conversion pandas.Timestamp -> datetime
        min_time = min_time.to_pydatetime()
        max_time = max_time.to_pydatetime()
        time_range = st.sidebar.slider(
            "Période",
            min_value=min_time,
            max_value=max_time,
            value=(min_time, max_time),
            format="YYYY-MM-DD HH:mm:ss"
        )
        df = df[(df["time"] >= time_range[0]) & (df["time"] <= time_range[1])]

# buyer maker filter
if "isBuyerMaker" in df.columns:
    unique_types = list(df["isBuyerMaker"].unique())
    selected_types = st.sidebar.multiselect("Type (isBuyerMaker)", options=unique_types, default=unique_types)
    df = df[df["isBuyerMaker"].isin(selected_types)]

# price filter
if "price" in df.columns:
    pmin = float(df["price"].min())
    pmax = float(df["price"].max())
    price_sel = st.sidebar.slider("Prix (USD)", min_value=pmin, max_value=pmax, value=(pmin, pmax))
    df = df[(df["price"] >= price_sel[0]) & (df["price"] <= price_sel[1])]

# qty filter
if "qty" in df.columns:
    qmin = float(df["qty"].min())
    qmax = float(df["qty"].max())
    qty_sel = st.sidebar.slider("Quantité (qty)", min_value=qmin, max_value=qmax, value=(qmin, qmax))
    df = df[(df["qty"] >= qty_sel[0]) & (df["qty"] <= qty_sel[1])]

# -----------------------------
# Main KPIs
# -----------------------------
col1, col2, col3, col4 = st.columns(4)
col1.metric("Trades affichés", len(df))
col2.metric("Prix moyen", f"{df['price'].mean():.2f}" if "price" in df.columns else "N/A")
col3.metric("Volume total", f"{df['qty'].sum():.6f}" if "qty" in df.columns else "N/A")
if "time" in df.columns:
    col4.metric("Période", f"{df['time'].min()} → {df['time'].max()}")

# -----------------------------
# Plots
# -----------------------------
df_display = df.sort_values("time").tail(1000) if "time" in df.columns else df.tail(1000)

st.subheader("Évolution du prix (dernier échantillon)")
if "time" in df.columns:
    fig_price = px.line(df_display, x="time", y="price", title="Prix vs Temps")
else:
    fig_price = px.line(df_display.reset_index(), x="index", y="price", title="Prix (index)")
st.plotly_chart(fig_price, use_container_width=True)

st.subheader("Volume par trade (dernier échantillon)")
if "time" in df.columns:
    fig_vol = px.bar(df_display, x="time", y="qty", title="Volume vs Temps")
else:
    fig_vol = px.bar(df_display.reset_index(), x="index", y="qty", title="Volume (index)")
st.plotly_chart(fig_vol, use_container_width=True)

st.subheader("Prix vs Volume")
color_arg = df["isBuyerMaker"].astype(str) if "isBuyerMaker" in df.columns else None
fig_scatter = px.scatter(df_display, x="price", y="qty", color=color_arg, title="Prix vs Qty", size="qty" if "qty" in df.columns else None)
st.plotly_chart(fig_scatter, use_container_width=True)

# -----------------------------
# Données brutes
# -----------------------------
with st.expander("Voir données brutes (filtrées)"):
    st.dataframe(df.head(200))
