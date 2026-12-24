"""Re-renders the evidence text of every case from the raw data saved with it (no regeneration needed).
Run once:  python rebuild_evidence.py
Then re-check any ML/'model' case you already scored: the evidence box may now show extra fields."""
import store
from generate import render_portfolio, tool_text

cases = store.load(); changed = 0
for c in cases:
    ev = c.get("evidence") or {}
    p, meta = ev.get("portfolio"), ev.get("tool_metadata")
    if not p: continue
    tools = tool_text(meta) if meta else ""
    new = render_portfolio(p) + ("\n\nTOOL RESULTS USED BY ADVISOR:\n" + tools if tools else "\n\n(no tool calls recorded)")
    if new != c.get("evidence_text"):
        c["evidence_text"] = new; changed += 1
store.save(cases)
print(f"re-rendered evidence for {changed} of {len(cases)} cases")
