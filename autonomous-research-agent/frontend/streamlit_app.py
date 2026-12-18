"""Streamlit UI. Run with: streamlit run frontend/streamlit_app.py"""

import sys
from pathlib import Path

# Let "frontend..." and "backend..." imports work however Streamlit is started.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from frontend.api_client import ApiError, stream_research
from frontend.components.render import show_result

st.set_page_config(page_title="AI Web Research Agent", page_icon="🔎", layout="wide")
st.title("🔎 Autonomous AI Web Research Agent")
st.caption(
    "Searches the web, checks claims against the pages it read and links every finding to a source. "
    "Always verify important points yourself."
)

with st.form("research"):
    topic = st.text_area("Research topic", max_chars=500, placeholder="e.g. Benefits and risks of ...")
    left, right = st.columns(2)
    depth = left.selectbox(
        "Depth", ["basic", "medium", "deep"], index=1, help="3, 5 or 7 research questions"
    )
    max_sources = right.slider("Maximum sources", min_value=3, max_value=15, value=8)
    submitted = st.form_submit_button("Start Research", type="primary")

if submitted:
    st.session_state.pop("result", None)
    if len(topic.strip()) < 3:
        st.error("Please enter a topic of at least 3 characters.")
    else:
        with st.status("Starting research...", expanded=True) as status:
            try:
                for event in stream_research(topic.strip(), depth, max_sources):
                    if event["type"] == "result":
                        st.session_state["result"] = event["result"]
                    elif event["status"] == "started":
                        status.update(label=event["message"] + "...")
                    else:
                        st.write(f"✔ {event['message']}")
                status.update(label="Research finished", state="complete", expanded=False)
            except ApiError as exc:
                status.update(label="Research failed", state="error")
                st.error(str(exc))

# Kept in session_state so the page survives reruns (for example after a download).
if "result" in st.session_state:
    show_result(st.session_state["result"])
