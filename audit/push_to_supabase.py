"""Optional: copy the finished dataset into the audit_cases table. Run: python push_to_supabase.py"""
import json, requests, config, store
COLS = ["case_id","variant","base_id","portfolio_label","question_type","question","answer","evidence_text",
        "mistake_type","injection_note","diff","seriousness","checker_flags","score_pass1","score_pass2","score_ai","ai_reason"]
rows = []
for c in store.load():
    r = {k: c.get(k) for k in COLS}
    r["checker_flags"] = "; ".join(c.get("checker_flags") or [])
    rows.append(r)
h = {"apikey": config.SUPABASE_SERVICE_KEY, "Authorization": f"Bearer {config.SUPABASE_SERVICE_KEY}",
     "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}
res = requests.post(f"{config.SUPABASE_URL}/rest/v1/audit_cases?on_conflict=case_id", headers=h, data=json.dumps(rows))
print(res.status_code, res.text[:300])
