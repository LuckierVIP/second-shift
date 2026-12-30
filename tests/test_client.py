import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.meko_client import MekoClient, _parse_mcp_body

def fake_transport(payload):
    if payload.get("method") == "tools/call":
        return {"result": {"content": [{"type": "text",
                "text": '{"results": [{"memory": "DECISION: never pay"}]}'}]}}
    return {"result": {}}

def test_memory_search_unwraps():
    c = MekoClient(api_key="mko_tkn_test", datapack_id="dp1",
                   transport=fake_transport)
    out = c.memory_search("budget", agent_id="a1")
    assert out["results"][0]["memory"].startswith("DECISION")

def test_sse_parse():
    assert _parse_mcp_body('data: {"a": 1}\n') == {"a": 1}
