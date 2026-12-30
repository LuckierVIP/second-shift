"""Token-efficiency A/B: re-briefing baseline vs. shared Meko datapack.

Baseline: every handoff pastes the full charter + decision history into the
next agent's prompt. Meko: the next agent runs one context_search and gets
only the relevant slice. Same task, same quality bar; we count context tokens.
"""
from __future__ import annotations

import argparse
import json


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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    args = ap.parse_args()
    # TODO(submission): replace fixtures with live datapack measurements.
    print(json.dumps({"runs": args.runs, "note": "wire to live datapack"}, indent=2))
