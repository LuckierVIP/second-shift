# Second Shift

**Agents work in shifts. Memory shouldn't clock out.**

A multi-agent handoff system built on [Meko](https://docs.mekodata.ai/) (YugabyteDB's context engine) for **ContextCon: Remember Everything** — Theme 01, *One Memory, Every Coding Agent*.

## The problem

Real agent fleets are heterogeneous: a planner in one client, an executor in another, a reviewer in a third, each on a different model, each starting every session from zero. The human becomes the context bus — re-briefing, re-pasting rules, re-explaining decisions that were already made and already paid for in tokens. Worse, when an executor quietly violates a decision made last week, nobody notices until the damage ships.

## The idea

Treat the fleet like a team working shifts, and Meko's datapack as the shift logbook that never closes:

| Shift role | Agent | Writes to Meko | Reads from Meko |
|---|---|---|---|
| **Planner** | decomposes goal, sets rules | decisions & constraints via `memory_add`, charter docs via knowledge base | prior decisions via `context_search` |
| **Executor** | implements | progress, failures, artifacts | rules before acting, not after |
| **Reviewer** | audits | verdicts, promoted learnings | decision traces: *why* was this done? |
| **Next shift** | any fresh agent, any client | — | resumes mid-task with zero re-briefing |

Three mechanisms do the work:

1. **Decision ledger** — every binding decision (architecture choice, banned approach, budget cap) is saved once with `memory_add` and promoted to shared knowledge, so every connected agent inherits it. Private working notes stay private; only promoted facts become fleet law.
2. **Kill-and-resume handoff** — kill an agent mid-task. A brand-new agent in a different client calls `context_search`, recovers goal + state + open commitments, and continues. No transcript paste, no human summary.
3. **Contradiction gate** — before the executor commits, the reviewer checks the proposed action against the decision ledger. If it conflicts with a promoted decision, the gate blocks and cites the exact memory. This is the moment shared memory stops being storage and becomes governance.

## Why Meko

- One MCP endpoint (`https://mcp.mekodata.ai/mcp`) for every client — Claude, Codex, Cursor, custom agents share one datapack.
- `context_search` searches memory, knowledge base, and past conversations in parallel, in separate buckets.
- Memory starts private and is **promoted** to shared knowledge — isolation where needed, sharing where valuable.
- Decision traces record what each agent read, did, and why — the reviewer audits traces, not vibes.
- Underneath: YugabyteDB — vector, relational, and full-text search in one database.

## Quick start

```bash
# 1. Get a Meko API key (free tier, no card): https://cloud.mekodata.ai → Settings > API Keys
export MEKO_API_KEY="mko_tkn_..."        # never commit this
export MEKO_DATAPACK_ID="<your datapack id or name>"

# 2. Run the shift demo (planner → executor → kill → reviewer resumes)
python -m src.demo_shift

# 3. Measure token savings: same task, with vs. without shared memory
python -m src.benchmark --live
```

No third-party dependencies: the Meko client is stdlib-only JSON-RPC over MCP streamable HTTP. It auto-creates the `conversation_id` Meko requires on every tool call (override with `MEKO_CONVERSATION_ID`).

## Repo layout

```
src/meko_client.py   # minimal MCP client: context_search, memory_add, memory_search, datapack_list
src/agents.py        # Planner / Executor / Reviewer roles and the contradiction gate
src/demo_shift.py    # end-to-end shift handoff demo
src/benchmark.py     # token-efficiency A/B harness (baseline vs. Meko)
docs/architecture.md # datapack design, promotion policy, trace audit
docs/clients.md      # connect Claude Code / Codex / Cursor to the same datapack
demo/script.md       # 5-minute demo video script
tests/               # offline tests with a fake Meko transport
```

## Measured results

Live validation against Meko Cloud (2026-12-30): `datapack_list` →
`memory_add` (binding decision) → `context_search` from a different
`agent_id` recalled the exact decision (marker hit, semantic score 0.68);
the full `src.demo_shift` run (planner → executor → kill → fresh reviewer)
resumed from shared memory and the contradiction gate **blocked** a
proposed paid-dependency shortcut citing 3 ledger entries.

Token A/B measured live 2026-12-31 (`python -m src.benchmark --live`,
raw data in `docs/benchmark-results.json`): baseline pastes the full
briefing pack (README + architecture + demo script) into every handoff;
Meko answers each of 5 handoff questions with one `context_search` slice
(limit=5), counted as raw JSON including overhead. Tokens approx chars/4.

| Metric | Baseline | With Meko |
|---|---|---|
| Context tokens per handoff | 1,719 | 870 median (819–922) |
| Context saved per handoff | — | 49.4% |
| Re-briefing turns by human | every handoff | 0 |
| Decision violations caught pre-commit | 0 | gate blocked demo violation, citing ledger |
| Resume-after-kill success | n/a | yes, fresh reviewer resumed from datapack |

## License

MIT
