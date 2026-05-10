import os
from typing import Any

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
REQUEST_TIMEOUT = 15.0

COLOR_SEQUENCE = ["#2563eb", "#0f766e", "#f59e0b", "#dc2626", "#7c3aed"]
SENTIMENT_COLORS = {
    "Positive": "#0f766e",
    "Neutral": "#64748b",
    "Negative": "#dc2626",
}


def _request_json(method: str, path: str, **kwargs: Any) -> Any:
    """Call the FastAPI backend and return decoded JSON."""

    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.request(method, f"{API_BASE_URL}{path}", **kwargs)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"API returned {exc.response.status_code}: {exc.response.text}"
        ) from exc
    except httpx.RequestError as exc:
        raise RuntimeError(f"Could not reach API at {API_BASE_URL}.") from exc


@st.cache_data(ttl=30)
def fetch_logs() -> list[dict[str, Any]]:
    return _request_json("GET", "/api/logs?limit=500")


@st.cache_data(ttl=30)
def fetch_analytics() -> dict[str, Any]:
    return _request_json("GET", "/api/analytics")


@st.cache_data(ttl=60)
def fetch_summary() -> str:
    payload = _request_json("GET", "/api/summary")
    return str(payload.get("summary", ""))


def create_log(payload: dict[str, Any]) -> dict[str, Any]:
    return _request_json("POST", "/api/logs", json=payload)


def fetch_csv() -> bytes:
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        response = client.get(f"{API_BASE_URL}/api/export.csv")
        response.raise_for_status()
        return response.content


def clear_cached_data() -> None:
    fetch_logs.clear()
    fetch_analytics.clear()
    fetch_summary.clear()


def render_usage_form() -> None:
    st.subheader("Log AI Usage")
    with st.form("usage_form", clear_on_submit=True):
        tool_name = st.text_input("Tool name", placeholder="ChatGPT, Copilot, Claude")
        task = st.text_input("Task", placeholder="Drafted tests for an API endpoint")
        duration_min = st.number_input(
            "Duration (minutes)",
            min_value=1,
            max_value=1440,
            value=30,
            step=5,
        )
        rating = st.slider("Rating", min_value=1, max_value=5, value=4)
        feedback = st.text_area(
            "Feedback",
            placeholder="The tool helped me move faster, but needed review.",
            max_chars=2000,
        )
        submitted = st.form_submit_button("Save log", use_container_width=True)

    if submitted:
        try:
            created = create_log(
                {
                    "tool_name": tool_name,
                    "task": task,
                    "duration_min": int(duration_min),
                    "rating": int(rating),
                    "feedback": feedback,
                }
            )
        except RuntimeError as exc:
            st.error(str(exc))
            return

        clear_cached_data()
        st.success(f"Saved with {created['sentiment']} sentiment.")


def render_metrics(analytics: dict[str, Any]) -> None:
    metrics = analytics["metrics"]
    columns = st.columns(3)
    columns[0].metric("Total logs", metrics["total_logs"])
    columns[1].metric("Average rating", f"{metrics['avg_rating']:.2f}/5")
    columns[2].metric("Avg duration", f"{metrics['avg_duration_min']:.1f} min")


def render_charts(analytics: dict[str, Any]) -> None:
    trend_df = pd.DataFrame(analytics["usage_trend"])
    rating_df = pd.DataFrame(analytics["avg_ratings_by_tool"])
    sentiment_df = pd.DataFrame(analytics["sentiment_breakdown"])

    trend_col, sentiment_col = st.columns((1.35, 1))
    with trend_col:
        st.subheader("Usage Trend")
        if trend_df.empty:
            st.info("No usage trend data yet.")
        else:
            fig = px.line(
                trend_df,
                x="date",
                y="count",
                markers=True,
                color_discrete_sequence=[COLOR_SEQUENCE[0]],
            )
            fig.update_layout(
                xaxis_title=None,
                yaxis_title="Logs",
                margin=dict(l=12, r=12, t=16, b=12),
                height=320,
            )
            st.plotly_chart(fig, use_container_width=True)

    with sentiment_col:
        st.subheader("Sentiment")
        if sentiment_df.empty or sentiment_df["count"].sum() == 0:
            st.info("No sentiment data yet.")
        else:
            fig = px.pie(
                sentiment_df,
                names="sentiment",
                values="count",
                color="sentiment",
                color_discrete_map=SENTIMENT_COLORS,
                hole=0.42,
            )
            fig.update_layout(margin=dict(l=12, r=12, t=16, b=12), height=320)
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Average Ratings by Tool")
    if rating_df.empty:
        st.info("No tool rating data yet.")
    else:
        fig = px.bar(
            rating_df,
            x="tool_name",
            y="avg_rating",
            color="tool_name",
            text="avg_rating",
            color_discrete_sequence=COLOR_SEQUENCE,
        )
        fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        fig.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title="Average rating",
            yaxis_range=[0, 5],
            margin=dict(l=12, r=12, t=16, b=12),
            height=340,
        )
        st.plotly_chart(fig, use_container_width=True)


def render_recent_logs(logs: list[dict[str, Any]]) -> None:
    st.subheader("Recent Logs")
    if not logs:
        st.info("No logs have been submitted.")
        return

    dataframe = pd.DataFrame(logs)
    ordered_columns = [
        "created_at",
        "tool_name",
        "task",
        "duration_min",
        "rating",
        "sentiment",
        "feedback",
    ]
    st.dataframe(
        dataframe[ordered_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "created_at": "Created",
            "tool_name": "Tool",
            "duration_min": st.column_config.NumberColumn("Minutes"),
        },
    )


def render_export() -> None:
    try:
        csv_bytes = fetch_csv()
        disabled = False
    except Exception:
        csv_bytes = b""
        disabled = True

    st.download_button(
        "Export CSV",
        data=csv_bytes,
        file_name="ai_usage_logs.csv",
        mime="text/csv",
        disabled=disabled,
        use_container_width=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="AI Tool Adoption Insights",
        page_icon="AI",
        layout="wide",
    )
    st.markdown(
        """
        <style>
        .block-container { padding-top: 2rem; padding-bottom: 2rem; }
        div[data-testid="stMetric"] {
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 1rem;
            background: #ffffff;
        }
        div[data-testid="stForm"] {
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("AI Tool Adoption Insights")

    with st.sidebar:
        render_usage_form()
        st.divider()
        render_export()
        if st.button("Refresh data", use_container_width=True):
            clear_cached_data()
            st.rerun()

    try:
        analytics = fetch_analytics()
        logs = fetch_logs()
        summary = fetch_summary()
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()

    render_metrics(analytics)
    st.subheader("AI Summary")
    st.write(summary)

    dashboard_tab, logs_tab = st.tabs(["Dashboard", "Logs"])
    with dashboard_tab:
        render_charts(analytics)
    with logs_tab:
        render_recent_logs(logs)


if __name__ == "__main__":
    main()

