"""One real end-to-end run (uses your API keys and quota).

    python scripts/real_run.py

Writes docs/SAMPLE_REPORT.md (the report) and real_run_result.json (everything the run
collected, for checking by hand). Neither file contains your keys.
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.api.routes import describe_error
from backend.app.config import get_settings, load_env_file
from backend.app.graph.workflow import build_services, stream_research
from backend.app.schemas import ResearchRequest
from backend.app.utils.text import excerpt_in_text

DEMO_TOPIC = "Applications, benefits, risks, and limitations of generative AI in healthcare"


def count_bad_excerpts(result: dict) -> tuple[int, int]:
    """Check every excerpt again against the saved source text."""
    text = {
        s["source_id"]: s["content"] if s["extraction_status"] == "success" else s["snippet"]
        for s in result["sources"]
    }
    evidence = [e for c in result["claim_checks"] for e in c["evidence"]]
    bad = sum(not excerpt_in_text(e["excerpt"], text.get(e["source_id"], "")) for e in evidence)
    return len(evidence), bad


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--topic", default=DEMO_TOPIC)
    parser.add_argument("--depth", default="medium", choices=["basic", "medium", "deep"])
    parser.add_argument("--max-sources", type=int, default=8)
    args = parser.parse_args()

    load_env_file()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    started = time.monotonic()
    result = None
    try:
        settings = get_settings()
        services = build_services(settings)
        request = ResearchRequest(query=args.topic, depth=args.depth, max_sources=args.max_sources)
        for event in stream_research(services, request):
            if event["type"] == "result":
                result = event["result"]
            elif event["status"] == "done":
                print(f"[{time.monotonic() - started:5.1f}s] {event['message']}")
    except Exception as exc:
        print(f"Run failed: {describe_error(exc)[1]}")
        return 1
    seconds = time.monotonic() - started

    (ROOT / "real_run_result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    total, bad = count_bad_excerpts(result)
    statuses = [c["status"] for c in result["claim_checks"]]
    read = sum(s["extraction_status"] == "success" for s in result["sources"])
    print(f"Status: {result['status']}")
    print(f"Pages read: {read}/{len(result['sources'])}")
    print("Claims: " + ", ".join(f"{statuses.count(s)} {s}" for s in sorted(set(statuses))))
    print(f"Excerpts re-checked: {total}, failed: {bad}")

    if result["status"] != "completed" or bad:
        print("docs/SAMPLE_REPORT.md was NOT written. See real_run_result.json.")
        return 1

    header = (
        "<!-- Real, unedited output of scripts/real_run.py -->\n"
        f"> Real run on {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. Model: "
        f"`{settings.llm_model}`. Depth: {args.depth}. Time: {seconds:.0f} s. Pages read: "
        f"{read}/{len(result['sources'])}. Excerpts verified by code: {total}.\n"
        "> A person still has to open the sources and confirm that they support the claims.\n\n"
    )
    (ROOT / "docs" / "SAMPLE_REPORT.md").write_text(
        header + result["report_markdown"], encoding="utf-8"
    )
    print("Wrote docs/SAMPLE_REPORT.md and real_run_result.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
