import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from services.krisflyer_loader import load_redemptions, calculate_metrics

st.set_page_config(page_title="KrisFlyer Redemption Analyser", layout="wide")

st.title("✈️ KrisFlyer Miles Redemption Analyser")
st.caption("Compare Saver award value across routes departing SIN. Higher CPM and higher Hrs/1,000 Miles = better value.")

# ── Load data ──────────────────────────────────────────────────────────────────
try:
    raw_df = load_redemptions()
except (FileNotFoundError, ValueError) as e:
    st.error(f"**Data error:** {e}")
    st.stop()

# ── Controls ───────────────────────────────────────────────────────────────────
col_toggle, col_cabin, col_country, col_show = st.columns([1.2, 2, 2.5, 2.5])

with col_toggle:
    use_peak = st.toggle("Peak fares", value=False, help="Toggle between off-peak and peak reference cash prices")
    fare_label = "Peak" if use_peak else "Off-Peak"

with col_cabin:
    cabin_options = sorted(raw_df["Cabin Class"].unique().tolist())
    selected_cabins = st.multiselect("Cabin Class", cabin_options, default=cabin_options)

with col_country:
    country_options = sorted(raw_df["Destination Country"].unique().tolist())
    selected_countries = st.multiselect("Country", country_options, default=country_options)

with col_show:
    show_option = st.radio(
        "Redemption type",
        ["All", "Standard only", "Promo only"],
        horizontal=True,
    )

# ── Filter ─────────────────────────────────────────────────────────────────────
df = raw_df.copy()
if selected_cabins:
    df = df[df["Cabin Class"].isin(selected_cabins)]
if selected_countries:
    df = df[df["Destination Country"].isin(selected_countries)]
if show_option == "Promo only":
    df = df[df["Miles Promo"].notna() & (df["Miles Promo"] > 0)]

if df.empty:
    st.warning("No data matches the current filters.")
    st.stop()

# ── Metrics ────────────────────────────────────────────────────────────────────
df = calculate_metrics(df, use_peak=use_peak)
df["Route Label"] = df["Route"] + " (" + df["Cabin Class"] + ")"

# ── Summary cards ──────────────────────────────────────────────────────────────
st.divider()
m1, m2, m3, m4 = st.columns(4)

m1.metric("Routes shown", len(df))
m2.metric(
    f"Best CPM — Standard ({fare_label})",
    f"{df['CPM Standard'].max():.2f}¢",
    help="Highest cents per mile on a standard Saver award",
)

promo_cpms = df.loc[df["Has Promo"], "CPM Promo"].dropna().astype(float)
if not promo_cpms.empty:
    m3.metric(f"Best CPM — Promo ({fare_label})", f"{promo_cpms.max():.2f}¢")
else:
    m3.metric("Best CPM — Promo", "—")

best_std_route = df.loc[df["CPM Standard"].idxmax(), "Route Label"]
m4.metric("Best value route", best_std_route)

# ── Data table ─────────────────────────────────────────────────────────────────
st.subheader("Redemption Data")

display_cols = [
    "Route", "Destination City", "Destination Country", "Cabin Class",
    "Flight Duration Hours",
    "Miles Standard", "Active Cash Price SGD", "CPM Standard", "Hrs per 1000 Miles (Std)",
]
if df["Has Promo"].any():
    display_cols += ["Miles Promo", "Promo Name", "CPM Promo", "Hrs per 1000 Miles (Promo)"]

rename_map = {
    "Active Cash Price SGD": f"Cash Price SGD ({fare_label})",
    "Hrs per 1000 Miles (Std)": "Hrs/1,000 Mi (Std)",
    "Hrs per 1000 Miles (Promo)": "Hrs/1,000 Mi (Promo)",
    "Flight Duration Hours": "Duration (hrs)",
}

st.dataframe(
    df[display_cols].rename(columns=rename_map),
    use_container_width=True,
    hide_index=True,
    column_config={
        "CPM Standard": st.column_config.NumberColumn(format="%.3f¢"),
        "CPM Promo": st.column_config.NumberColumn(format="%.3f¢"),
        f"Cash Price SGD ({fare_label})": st.column_config.NumberColumn(format="$%.0f"),
        "Miles Standard": st.column_config.NumberColumn(format="%,.0f"),
        "Miles Promo": st.column_config.NumberColumn(format="%,.0f"),
    },
)

# ── Charts ─────────────────────────────────────────────────────────────────────
st.subheader("Charts")
tab_cpm, tab_hrs, tab_scatter = st.tabs(
    ["CPM Comparison", "Flight Hours / 1,000 Miles", "Efficiency Scatter"]
)

COLOR_STD = "#1f77b4"
COLOR_PROMO = "#ff7f0e"


def _bar_chart(
    chart_df: pd.DataFrame,
    x_std: str,
    x_promo: str,
    xaxis_title: str,
    show_option: str,
    text_fmt: str,
) -> go.Figure:
    chart_df = chart_df.sort_values(x_std, ascending=True)
    fig = go.Figure()

    if show_option != "Promo only":
        fig.add_trace(
            go.Bar(
                y=chart_df["Route Label"],
                x=chart_df[x_std],
                name="Standard",
                orientation="h",
                marker_color=COLOR_STD,
                text=chart_df[x_std].apply(lambda v: text_fmt.format(v)),
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>" + xaxis_title + ": %{x}<extra>Standard</extra>",
            )
        )

    if show_option != "Standard only":
        promo_rows = chart_df[chart_df["Has Promo"]]
        if not promo_rows.empty:
            vals = promo_rows[x_promo].astype(float)
            fig.add_trace(
                go.Bar(
                    y=promo_rows["Route Label"],
                    x=vals,
                    name="Promo",
                    orientation="h",
                    marker_color=COLOR_PROMO,
                    text=vals.apply(lambda v: text_fmt.format(v)),
                    textposition="outside",
                    customdata=promo_rows["Promo Name"],
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        + xaxis_title
                        + ": %{x}<br>%{customdata}<extra>Promo</extra>"
                    ),
                )
            )

    fig.update_layout(
        barmode="group",
        xaxis_title=xaxis_title,
        yaxis_title=None,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=max(420, len(chart_df) * 44),
        margin=dict(l=10, r=100, t=40, b=40),
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(gridcolor="#e8e8e8"),
    )
    return fig


with tab_cpm:
    st.caption(
        f"Cents per mile redeemed — **higher is better**. "
        f"Fare basis: **{fare_label}**. "
        "Measures money saved relative to miles spent."
    )
    fig1 = _bar_chart(
        df, "CPM Standard", "CPM Promo", "Cents per Mile (¢)", show_option, "{:.2f}¢"
    )
    st.plotly_chart(fig1, use_container_width=True)

with tab_hrs:
    st.caption(
        "Flight hours bought per 1,000 miles spent — **higher is better**. "
        "Not affected by the peak/off-peak toggle (miles vs duration only). "
        "Shows how much air time each mile buys you."
    )
    fig2 = _bar_chart(
        df,
        "Hrs per 1000 Miles (Std)",
        "Hrs per 1000 Miles (Promo)",
        "Flight Hours per 1,000 Miles",
        show_option,
        "{:.4f}",
    )
    st.plotly_chart(fig2, use_container_width=True)

with tab_scatter:
    st.caption(
        f"Each point is one redemption option (Standard = circle, Promo = diamond). "
        f"**Top-right = best overall value** (high CPM *and* long flight per mile). "
        f"Fare basis: **{fare_label}**."
    )

    scatter_rows = []
    for _, row in df.iterrows():
        if show_option != "Promo only":
            scatter_rows.append(
                {
                    "Route Label": row["Route Label"],
                    "Route": row["Route"],
                    "Cabin Class": row["Cabin Class"],
                    "CPM": float(row["CPM Standard"]),
                    "Hrs per 1,000 Miles": float(row["Hrs per 1000 Miles (Std)"]),
                    "Type": "Standard",
                    "Miles": f"{row['Miles Standard']:,.0f}",
                    "Cash Price (SGD)": f"${row['Active Cash Price SGD']:,.0f}",
                    "Duration (hrs)": row["Flight Duration Hours"],
                    "Promo": "",
                }
            )
        if show_option != "Standard only" and row["Has Promo"]:
            scatter_rows.append(
                {
                    "Route Label": row["Route Label"],
                    "Route": row["Route"],
                    "Cabin Class": row["Cabin Class"],
                    "CPM": float(row["CPM Promo"]),
                    "Hrs per 1,000 Miles": float(row["Hrs per 1000 Miles (Promo)"]),
                    "Type": "Promo",
                    "Miles": f"{row['Miles Promo']:,.0f}",
                    "Cash Price (SGD)": f"${row['Active Cash Price SGD']:,.0f}",
                    "Duration (hrs)": row["Flight Duration Hours"],
                    "Promo": row["Promo Name"],
                }
            )

    if not scatter_rows:
        st.info("No data to display for the current filter selection.")
    else:
        scatter_df = pd.DataFrame(scatter_rows)

        fig3 = px.scatter(
            scatter_df,
            x="CPM",
            y="Hrs per 1,000 Miles",
            color="Cabin Class",
            symbol="Type",
            color_discrete_map={"Economy": "#2196F3", "Business": "#FF9800"},
            symbol_map={"Standard": "circle", "Promo": "diamond"},
            hover_name="Route Label",
            hover_data={
                "Miles": True,
                "Cash Price (SGD)": True,
                "Duration (hrs)": ":.1f",
                "Promo": True,
                "CPM": ":.3f",
                "Hrs per 1,000 Miles": ":.4f",
                "Cabin Class": False,
                "Type": False,
            },
            labels={
                "CPM": "CPM (¢ per mile)",
                "Hrs per 1,000 Miles": "Hrs per 1,000 Miles",
            },
            text="Route",
        )
        fig3.update_traces(
            marker=dict(size=11, line=dict(width=1, color="white")),
            textposition="top center",
            textfont=dict(size=9),
        )
        fig3.update_layout(
            height=560,
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor="#e8e8e8", zeroline=False, title="CPM (¢ per mile)"),
            yaxis=dict(gridcolor="#e8e8e8", zeroline=False),
        )
        st.plotly_chart(fig3, use_container_width=True)
