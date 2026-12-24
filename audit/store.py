"""Tiny local store: one JSON object per line in data/cases.jsonl."""
import json, os
PATH = os.path.join(os.path.dirname(__file__), "data", "cases.jsonl")

def load():
    if not os.path.exists(PATH): return []
    with open(PATH, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def save(cases):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")

def update(case_id, **fields):
    cases = load()
    for c in cases:
        if c["case_id"] == case_id: c.update(fields)
    save(cases)
