import pandas as pd
import streamlit as st
from pathlib import Path

EXCEL_PATH = Path(__file__).parent.parent / "krisflyer_data" / "redemptions.xlsx"

REQUIRED_COLUMNS = [
    "Route", "Destination City", "Destination Country", "Airport Code",
    "Cabin Class", "Miles Standard", "Miles Promo", "Promo Name",
    "Cash Price Off-Peak SGD", "Cash Price Peak SGD", "Flight Duration Hours",
]


@st.cache_data
def load_redemptions() -> pd.DataFrame:
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(
            f"Data file not found at {EXCEL_PATH}. "
            "Add krisflyer_data/redemptions.xlsx to the project root."
        )

    df = pd.read_excel(EXCEL_PATH, sheet_name="Redemptions", engine="openpyxl")

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Excel file is missing required columns: {missing}")

    numeric_cols = [
        "Miles Standard", "Miles Promo",
        "Cash Price Off-Peak SGD", "Cash Price Peak SGD",
        "Flight Duration Hours",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["Cabin Class"] = df["Cabin Class"].str.strip().str.title()
    df["Route"] = df["Route"].str.strip()
    df["Promo Name"] = df["Promo Name"].fillna("").str.strip()

    df = df.dropna(
        subset=["Route", "Miles Standard", "Cash Price Off-Peak SGD", "Flight Duration Hours"]
    )

    return df.reset_index(drop=True)


def calculate_metrics(df: pd.DataFrame, use_peak: bool) -> pd.DataFrame:
    df = df.copy()
    price_col = "Cash Price Peak SGD" if use_peak else "Cash Price Off-Peak SGD"
    price = df[price_col]

    df["Active Cash Price SGD"] = price
    df["CPM Standard"] = (price / df["Miles Standard"] * 100).round(3)
    df["Hrs per 1000 Miles (Std)"] = (
        df["Flight Duration Hours"] / df["Miles Standard"] * 1000
    ).round(4)

    has_promo = df["Miles Promo"].notna() & (df["Miles Promo"] > 0)
    df["Has Promo"] = has_promo
    df["CPM Promo"] = pd.NA
    df["Hrs per 1000 Miles (Promo)"] = pd.NA

    if has_promo.any():
        df.loc[has_promo, "CPM Promo"] = (
            price[has_promo] / df.loc[has_promo, "Miles Promo"] * 100
        ).round(3)
        df.loc[has_promo, "Hrs per 1000 Miles (Promo)"] = (
            df.loc[has_promo, "Flight Duration Hours"]
            / df.loc[has_promo, "Miles Promo"]
            * 1000
        ).round(4)

    return df
