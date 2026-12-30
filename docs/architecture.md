# Architecture

## Datapack design (one datapack per fleet/project)
- **Memory (private by default)**: working notes, progress, gate verdicts.
  `agent_id` attributes authorship; it does not partition memory within an account.
- **Shared knowledge (promoted)**: binding decisions and charter docs.
  Promotion is one-way and deliberate — fleet law is never accidental.
- **Knowledge base**: charter, ADRs, conventions; hybrid search.
- **Conversations + decision traces**: what each agent read, did, and why;
  the Reviewer audits traces instead of re-litigating from scratch.
- **Artifacts**: plans, reports, benchmark output stored whole.

## Promotion policy
Promote only: binding decisions, hard constraints, verified learnings.
Never promote: speculation, one-off task state, anything sensitive.
Rule of thumb: if violating it next month would be a bug, promote it.

## Contradiction gate
1. Executor proposes an action.
2. Reviewer `memory_search`es the decision ledger for relevant constraints.
3. An LLM judge may block ONLY by quoting the ledger entry verbatim;
   no quote, no block (prevents hallucinated governance).
4. Verdict + evidence are written back as a trace.

## Failure modes
- Empty search bucket != nothing stored: check per-source status in
  `context_search` results before concluding.
- `memory_add` has no dedup: the ledger writer hashes decision text locally
  and skips exact repeats.
- Free-tier quotas (conversations / memory adds / searches) are metered;
  batch progress reports instead of logging every step.
