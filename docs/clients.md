# Two real clients, one datapack

Second Shift is not tied to one agent client. Every client below connects to
the same Meko MCP endpoint (`https://mcp.mekodata.ai/mcp`) and targets the
same datapack by passing `datapack_id` (or the datapack name) on each tool
call. The custom Python agents in `src/` are one client; Claude Code, Codex,
or Cursor are others. A decision written by any of them is readable by all.

Configs below follow Meko's official connect guide
(https://docs.mekodata.ai/use-meko/connect/connect-to-ai-agent). Keep both
the `Authorization: Bearer ...` prefix and the `User-Agent` header — Meko
rejects requests without either. Never commit a real key.

## Fastest: the official installer

```bash
npx @yugabytedb/meko-mcp@latest --client claude-code --url "https://mcp.mekodata.ai/mcp"
npx @yugabytedb/meko-mcp@latest --client codex --url "https://mcp.mekodata.ai/mcp"
# also: cursor, claude-desktop, kiro, opencode, all
```

## Claude Code (manual)

```bash
claude mcp add --scope user --transport http meko https://mcp.mekodata.ai/mcp \
  --header "Authorization: Bearer <paste-your-api-key>" \
  --header "User-Agent: meko-mcp-installer/1.0"
```

Verify inside Claude Code: `List my datapacks in Meko`.

## Cursor (manual, `mcp.json`)

```json
{
  "mcpServers": {
    "meko": {
      "url": "https://mcp.mekodata.ai/mcp",
      "headers": {
        "Authorization": "Bearer <paste-your-api-key>",
        "User-Agent": "meko-mcp-installer/1.0"
      }
    }
  }
}
```

## Codex (manual)

Codex Desktop → Settings → MCP servers → Add server → Streamable HTTP:
name `meko`, URL `https://mcp.mekodata.ai/mcp`, bearer token environment
variable e.g. `MEKO_MCP_TOKEN`, then Save. Or use the installer above.

## Cross-client handoff check (what the demo proves)

1. Client A (e.g. Claude Code) writes a binding decision with `memory_add`
   into the `second-shift` datapack and promotes it to shared knowledge.
2. Client B (e.g. the Python executor, `python -m src.demo_shift`, or Codex)
   starts cold and calls `context_search` before acting. It must recall the
   decision with zero human re-briefing.
3. Client B proposes an action that violates the decision; the reviewer gate
   blocks it and cites the exact ledger entry.

If step 2 recalls nothing, check in order: same datapack name/id on both
clients, key belongs to the datapack owner, `User-Agent` header present.
