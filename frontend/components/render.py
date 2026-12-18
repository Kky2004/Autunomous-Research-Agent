"""Draw a finished research result."""

import streamlit as st

from backend.app.utils.text import escape_markdown
from backend.app.utils.urls import markdown_url

CLAIM_BADGES = {
    "supported": ("✅ Supported", "green"),
    "partially_supported": ("🟡 Partially supported", "yellow"),
    "conflicting": ("🟠 Conflicting", "orange"),
    "unsupported": ("❌ Unsupported", "red"),
    "not_assessed": ("⚪ Not assessed", "gray"),
}
EXTRACTION_BADGES = {
    "success": ("Page read", "green"),
    "blocked": ("Blocked", "orange"),
    "timeout": ("Timed out", "orange"),
    "failed": ("Failed", "red"),
    "not_attempted": ("Not attempted", "gray"),
}


def _link(source: dict) -> str:
    return f"[{escape_markdown(source['title'])}]({markdown_url(source['url'])})"


def show_result(result: dict) -> None:
    sources = {s["source_id"]: s for s in result["sources"]}
    if result["status"] == "insufficient_evidence":
        st.warning("Insufficient evidence: no finding could be backed by the collected sources.")

    st.download_button(
        "Download report (Markdown)",
        data=result["report_markdown"],
        file_name=f"research-report-{result['research_id'][:8]}.md",
        mime="text/markdown",
        on_click="ignore",
    )
    report_tab, findings_tab, sources_tab, plan_tab = st.tabs(
        ["Report", "Findings and claim checks", "Sources", "Research plan"]
    )
    with report_tab:
        st.markdown(result["report_markdown"])
    with findings_tab:
        _show_claims(result, sources)
    with sources_tab:
        _show_sources(result["sources"])
    with plan_tab:
        for number, question in enumerate(result["plan"]["questions"], start=1):
            st.markdown(f"{number}. {escape_markdown(question)}")
        for note in result["plan"]["scope_notes"]:
            st.caption(escape_markdown(note))
        if result["warnings"]:
            with st.expander(f"Run warnings ({len(result['warnings'])})"):
                for warning in result["warnings"]:
                    st.text(warning)


def _show_claims(result: dict, sources: dict) -> None:
    if not result["claim_checks"]:
        st.info("No findings were produced.")
    confidence = {f["finding_id"]: f["confidence"] for f in result["findings"]}
    for check in result["claim_checks"]:
        with st.container(border=True):
            label, colour = CLAIM_BADGES[check["status"]]
            st.badge(label, color=colour)
            st.markdown(f"**{check['finding_id']}.** {escape_markdown(check['claim'])}")
            st.caption(
                f"Confidence: {confidence[check['finding_id']]}. "
                f"Checker's note: {escape_markdown(check['explanation'])}"
            )
            if not check["evidence"]:
                st.caption("No verified excerpt.")
            for item in check["evidence"]:
                note = " (from search snippet)" if item["from_snippet"] else ""
                st.markdown(
                    f"> {escape_markdown(item['excerpt'])}\n>\n"
                    f"> {item['source_id']}: {_link(sources[item['source_id']])}{note}"
                )


def _show_sources(sources: list[dict]) -> None:
    if not sources:
        st.info("No sources were found.")
    for source in sources:
        with st.container(border=True):
            st.markdown(f"**{source['source_id']}** {_link(source)}")
            label, colour = EXTRACTION_BADGES[source["extraction_status"]]
            st.badge(label, color=colour)
            if source["extraction_note"]:
                st.caption(source["extraction_note"])
            with st.expander("Text used as evidence"):
                st.text(source["content"] or source["snippet"] or "(nothing)")
