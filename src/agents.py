"""Shift roles: Planner, Executor, Reviewer — one datapack, three agents.

Every binding decision is written once (memory_add) and promoted to shared
knowledge; every agent reads before it acts (context_search); the Reviewer
runs a contradiction gate against the decision ledger before anything ships.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .meko_client import MekoClient


@dataclass
class Decision:
    text: str
    rationale: str
    scope: str = "fleet"          # fleet = promoted/shared, private = agent-only
    tags: list[str] = field(default_factory=list)


class ShiftAgent:
    role = "agent"

    def __init__(self, meko: MekoClient, agent_id: str):
        self.meko = meko
        self.agent_id = agent_id

    def recall(self, query: str) -> dict:
        return self.meko.context_search(query, agent_id=self.agent_id)

    def remember(self, text: str, kind: str, **meta) -> dict:
        return self.meko.memory_add(
            text, agent_id=self.agent_id,
            metadata={"kind": kind, "role": self.role, **meta})


class Planner(ShiftAgent):
    role = "planner"

    def set_decision(self, decision: Decision) -> dict:
        """Write a binding decision to the ledger (promote to shared after)."""
        return self.remember(
            f"DECISION: {decision.text} RATIONALE: {decision.rationale}",
            kind="decision", scope=decision.scope, tags=decision.tags)

    def plan(self, goal: str) -> dict:
        prior = self.recall(f"decisions and constraints relevant to: {goal}")
        self.remember(f"GOAL: {goal}", kind="goal")
        return {"goal": goal, "prior_context": prior}


class Executor(ShiftAgent):
    role = "executor"

    def brief(self, task: str) -> dict:
        """Read the rules BEFORE acting — the whole point of the logbook."""
        return self.recall(f"rules, decisions, banned approaches for: {task}")

    def report(self, task: str, outcome: str, status: str = "done") -> dict:
        return self.remember(
            f"PROGRESS [{status}]: {task} -> {outcome}", kind="progress")


class Reviewer(ShiftAgent):
    role = "reviewer"

    def contradiction_gate(self, proposed_action: str) -> dict:
        """Check a proposed action against promoted decisions.

        Returns {verdict: pass|block, evidence: [...]}. The gate cites the
        exact ledger entries it found, so a block is auditable in seconds.
        """
        hits = self.meko.memory_search(
            f"DECISION constraints relevant to: {proposed_action}",
            agent_id=self.agent_id)
        results = hits.get("results", []) if isinstance(hits, dict) else []
        conflicts = [r for r in results if _looks_conflicting(r, proposed_action)]
        verdict = "block" if conflicts else "pass"
        self.remember(
            f"GATE [{verdict}]: {proposed_action}", kind="gate_verdict")
        return {"verdict": verdict, "evidence": conflicts or results}


def _looks_conflicting(memory: dict, action: str) -> bool:
    """Cheap lexical pre-filter; production swaps in an LLM judge that must
    quote the ledger entry verbatim before it may block (no quote, no block).
    """
    text = str(memory.get("memory") or memory.get("text") or "").lower()
    banned = ("never", "must not", "banned", "do not", "forbidden")
    if not any(b in text for b in banned):
        return False
    action_words = {w for w in action.lower().split() if len(w) > 3}
    return bool(action_words & set(text.split()))
