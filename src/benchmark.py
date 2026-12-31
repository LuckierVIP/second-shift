"""Token-efficiency A/B: re-briefing baseline vs. shared Meko datapack.

Baseline: every handoff pastes the full briefing pack (README + architecture
+ demo script) into the next agent's prompt. Meko: the next agent runs one
context_search per handoff question and gets only the relevant slice.
Same questions, same quality bar; we count context tokens (~4 chars/token,
stated openly). Live mode measures the real datapack; offline mode keeps
the pure arithmetic unit-testable.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

HANDOFF_QUESTIONS = [
    "What is the project goal and who are the agent roles?",
    "Which binding decisions constrain dependencies and budget?",
    "What is the current progress and what remains before submission?",
    "How does the contradiction gate decide to block a proposal?",
    "What must never be committed to the public repository?",
]


def approx_tokens(text: str) -> int:
    return max(1, len(text) // 4)  # ~4 chars/token, stated openly


def run(charter: str, decisions: list[str], retrieved_slice: str) -> dict:
    baseline = approx_tokens(charter + "\n".join(decisions))
    with_meko = approx_tokens(retrieved_slice)
    return {
        "baseline_context_tokens": baseline,
        "meko_context_tokens": with_meko,
        "saved_pct": round(100 * (1 - with_meko / baseline), 1) if baseline else 0,
    }


def briefing_pack(root: Path) -> str:
    parts = []
    for rel in ("README.md", "docs/architecture.md", "demo/script.md"):
        f = root / rel
        if f.exists():
            parts.append(f.read_text())
    return "\n".join(parts)


def run_live(root: Path) -> dict:
    from src.meko_client import MekoClient

    client = MekoClient()
    client.initialize()
    baseline = approx_tokens(briefing_pack(root))
    rows = []
    for q in HANDOFF_QUESTIONS:
        result = client.context_search(q, agent_id="benchmark", limit=5)
        slice_text = json.dumps(result, ensure_ascii=False)
        rows.append({"question": q, "meko_context_tokens": approx_tokens(slice_text)})
    meko_tokens = [r["meko_context_tokens"] for r in rows]
    median = int(statistics.median(meko_tokens))
    return {
        "method": "baseline = full briefing pack pasted per handoff; "
                  "meko = one context_search slice (limit=5) per question; "
                  "tokens approx chars/4",
        "baseline_context_tokens": baseline,
        "meko_median_context_tokens": median,
        "meko_min_context_tokens": min(meko_tokens),
        "meko_max_context_tokens": max(meko_tokens),
        "saved_pct_median": round(100 * (1 - median / baseline), 1),
        "questions": rows,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--live", action="store_true",
                    help="measure the real datapack (needs MEKO_API_KEY)")
    args = ap.parse_args()
    if args.live:
        print(json.dumps(run_live(Path(__file__).resolve().parent.parent),
                         indent=2, ensure_ascii=False))
    else:
        print(json.dumps({"runs": args.runs,
                          "note": "pass --live to measure the datapack"}, indent=2))
