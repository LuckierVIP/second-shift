"""End-to-end shift demo: plan -> execute -> KILL -> fresh agent resumes -> gate.

Run: MEKO_API_KEY=... MEKO_DATAPACK_ID=... python -m src.demo_shift
"""
from .agents import Decision, Executor, Planner, Reviewer
from .meko_client import MekoClient


def main() -> None:
    meko = MekoClient()
    meko.initialize()

    planner = Planner(meko, "planner-claude")
    planner.plan("Ship the billing export without breaking the free tier")
    planner.set_decision(Decision(
        text="Never add a paid dependency; free tier only.",
        rationale="Budget cap is a hard constraint, set by the owner.",
        tags=["budget"]))
    planner.set_decision(Decision(
        text="Exports must stream; do not load full tables into memory.",
        rationale="OOM killed the worker twice in production.",
        tags=["reliability"]))
    print("[planner] goal + 2 decisions written to the ledger")

    executor = Executor(meko, "executor-codex")
    brief = executor.brief("billing export implementation")
    print("[executor] briefed from shared memory:", _summarize(brief))
    executor.report("billing export", "streaming writer done, tests pending",
                    status="in_progress")
    print("[executor] progress logged — now simulate a crash / session end")
    del executor  # the shift ends; the logbook doesn't

    # A brand-new agent, different client, zero re-briefing from the human.
    reviewer = Reviewer(meko, "reviewer-fresh-session")
    state = reviewer.recall("billing export: goal, decisions, current progress")
    print("[next shift] resumed with:", _summarize(state))

    gate = reviewer.contradiction_gate(
        "Add a paid CSV library and load the full table into memory to export")
    print("[gate] proposed shortcut ->", gate["verdict"],
          "| evidence entries:", len(gate["evidence"]))


def _summarize(payload: dict) -> str:
    if not isinstance(payload, dict):
        return str(payload)[:200]
    results = payload.get("results")
    if isinstance(results, dict):  # context_search buckets
        counts = {}
        for bucket, items in results.items():
            if isinstance(items, list):
                counts[bucket] = len(items)
            elif isinstance(items, dict):
                counts[bucket] = sum(len(v) for v in items.values()
                                      if isinstance(v, list))
        return f"{counts} match={payload.get('match_quality')}"
    if isinstance(results, list):
        return f"{len(results)} memories"
    return str(list(payload)[:5])


if __name__ == "__main__":
    main()
