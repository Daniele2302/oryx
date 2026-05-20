"""Streamlit interface for the finance news pipeline prototype.

The app is intentionally thin: all pipeline logic stays in `src/`. Streamlit is
used only to run the pipeline, inspect the public DataFrame, and link exports.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import get_settings
from src.pipeline import run_pipeline


PUBLIC_PREVIEW_COLUMNS = [
    "title",
    "source",
    "category",
    "summary",
    "sentiment_label",
    "sentiment_score",
    "alpha_score",
    "risk_flag",
    "risk_reason",
    "url",
]


def latest_export_files(exports_dir: Path) -> dict[str, Path]:
    """Return latest CSV, JSON, and HTML exports if available."""
    latest: dict[str, Path] = {}
    for suffix in ["csv", "json", "html"]:
        files = sorted(
            exports_dir.glob(f"*.{suffix}"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        if files:
            latest[suffix] = files[0]
    return latest


def safe_preview(df: pd.DataFrame) -> pd.DataFrame:
    """Return only public columns that exist in the DataFrame."""
    columns = [column for column in PUBLIC_PREVIEW_COLUMNS if column in df.columns]
    return df[columns].copy() if columns else pd.DataFrame()


st.set_page_config(
    page_title="Finance News Pipeline",
    page_icon="📈",
    layout="wide",
)

st.title("Finance News Pipeline Prototype")
st.caption("Python-first local prototype. Streamlit is only the inspection layer.")

st.warning(
    "Experimental prototype. Not investment advice. Alpha Score is an "
    "experimental news relevance score, not a buy/sell/hold recommendation."
)

settings = get_settings()

with st.sidebar:
    st.header("Settings")
    st.write("Max articles:", settings.max_articles_per_run)
    st.write("Summary method:", settings.summary_method)
    st.write("Cache enabled:", settings.cache_enabled)
    st.write("Exports dir:", str(settings.exports_dir))
    st.divider()
    run_clicked = st.button("Run pipeline", type="primary")

if "pipeline_df" not in st.session_state:
    st.session_state.pipeline_df = pd.DataFrame()
if "export_paths" not in st.session_state:
    st.session_state.export_paths = {}

if run_clicked:
    with st.spinner("Running finance news pipeline..."):
        df = run_pipeline()
    st.session_state.pipeline_df = df
    st.session_state.export_paths = df.attrs.get("export_paths", {})
    st.success(f"Pipeline completed. Final articles: {len(df)}")

df = st.session_state.pipeline_df

if df.empty:
    st.info("Run the pipeline from the sidebar, or inspect the latest existing exports below.")
else:
    metric_cols = st.columns(4)
    metric_cols[0].metric("Final articles", len(df))
    if "alpha_score" in df:
        metric_cols[1].metric("Avg Alpha Score", f"{df['alpha_score'].mean():.2f}")
    if "risk_flag" in df:
        metric_cols[2].metric("Risk alerts", int(df["risk_flag"].sum()))
    if "category" in df:
        metric_cols[3].metric("Categories", df["category"].nunique())

    st.subheader("Public Article Preview")
    st.dataframe(
        safe_preview(df),
        use_container_width=True,
        hide_index=True,
        column_config={
            "url": st.column_config.LinkColumn("Source URL"),
            "summary": st.column_config.TextColumn("Summary", width="large"),
        },
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Category Distribution")
        if "category" in df:
            st.bar_chart(df["category"].value_counts())
    with right:
        st.subheader("Sentiment Distribution")
        if "sentiment_label" in df:
            st.bar_chart(df["sentiment_label"].value_counts())

    st.subheader("Risk Alerts")
    if "risk_flag" in df:
        risk_df = df[df["risk_flag"] == True]
        if risk_df.empty:
            st.write("No risk alerts in this run.")
        else:
            st.dataframe(safe_preview(risk_df), use_container_width=True, hide_index=True)

    st.subheader("Top Articles by Experimental Alpha Score")
    if "alpha_score" in df:
        st.dataframe(
            safe_preview(df.sort_values("alpha_score", ascending=False).head(10)),
            use_container_width=True,
            hide_index=True,
            column_config={"url": st.column_config.LinkColumn("Source URL")},
        )

st.subheader("Export Files")
export_paths = st.session_state.export_paths or {
    key: str(path) for key, path in latest_export_files(Path(settings.exports_dir)).items()
}

if not export_paths:
    st.write("No export files found yet.")
else:
    for output_type, output_path in export_paths.items():
        path = Path(output_path)
        st.write(f"{output_type.upper()}: `{path}`")
        if path.exists():
            if output_type == "html":
                st.link_button("Open latest HTML report", path.resolve().as_uri())
            else:
                st.download_button(
                    label=f"Download {output_type.upper()}",
                    data=path.read_bytes(),
                    file_name=path.name,
                )
