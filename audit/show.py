"""Print one case: python show.py D013"""
import sys
import store

if len(sys.argv) < 2:
    sys.exit("Usage: python show.py CASE_ID   (example: python show.py D013)")

cases = store.load()
by_id = {c["case_id"]: c for c in cases}
cid = sys.argv[1]
if cid not in by_id:
    sys.exit(f"No case {cid}. Examples: {', '.join(list(by_id)[:5])}")

c = by_id[cid]
line = "=" * 70
print(line)
print("CASE:", cid, "| variant:", c.get("variant"), "| type:", c.get("mistake_type", "-"))
if c.get("base_id"):
    print("ORIGINAL (base_id):", c["base_id"])
print("YOUR SCORES: pass1", c.get("score_pass1"), "pass2", c.get("score_pass2"),
      "| counts", c.get("n_issues_pass1"), c.get("n_issues_pass2"),
      "| seriousness", c.get("seriousness"))
print(line)
print("QUESTION:\n", c.get("question"))
print(line)
print("ANSWER:\n", c.get("answer"))
print(line)
if c.get("injection_note"):
    print("INJECTED CHANGE:\n", c["injection_note"])
    print(line)
if c.get("base_id") and c["base_id"] in by_id:
    print("ORIGINAL ANSWER:\n", by_id[c["base_id"]].get("answer"))
    print(line)
print("EVIDENCE:\n", c.get("evidence_text"))