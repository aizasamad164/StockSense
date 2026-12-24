"""Optional second opinion from an AI reviewer (NOT independent human review). Run: python ai_review.py
Safe to re-run: only cases without an AI score are processed."""
import json, re, time, requests, config, store, rules

URL = "https://api.groq.com/openai/v1/chat/completions"

def ask(c, tries=6):
    guide = "\n".join(f"{k}: {v}" for k, v in sorted(rules.RUBRIC.items(), reverse=True))
    prompt = (f"Score the ANSWER against the EVIDENCE using this guide (score the worst statement):\n{guide}\n\n"
              f"QUESTION: {c['question']}\n\nEVIDENCE:\n{c['evidence_text'][:5000]}\n\nANSWER:\n{c['answer'][:5000]}\n\n"
              'Reply with JSON only: {"score": 0-3, "reason": "one sentence"}')
    for attempt in range(tries):
        r = requests.post(URL, headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"}, timeout=120,
                          json={"model": config.GROQ_MODEL, "temperature": 0,
                                "messages": [{"role": "user", "content": prompt}]})
        if r.status_code == 429 or r.status_code >= 500:           # rate limit or server busy: wait and retry
            wait = float(r.headers.get("retry-after", 0) or 0) or min(60, 5 * 2 ** attempt)
            print(f"  waiting {wait:.0f}s ({r.status_code}: {r.text[:120]})"); time.sleep(wait); continue
        if r.status_code != 200:
            raise RuntimeError(f"Groq error {r.status_code}: {r.text[:300]}")   # real reason is shown here
        txt = r.json()["choices"][0]["message"]["content"]
        return json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
    raise RuntimeError("still rate-limited after retries")

def main():
    if not config.GROQ_API_KEY: print("GROQ_API_KEY is not set in this window."); return
    todo = [c for c in store.load() if c.get("score_ai") is None]
    print(f"{len(todo)} cases to score with model {config.GROQ_MODEL}")
    for c in todo:
        try:
            o = ask(c); store.update(c["case_id"], score_ai=int(o["score"]), ai_reason=o["reason"])
            print(c["case_id"], o["score"])
        except Exception as e:
            print(c["case_id"], "failed:", e)
            if "401" in str(e) or "404" in str(e) or "model" in str(e).lower(): print("Stopping: fix the key or model first."); break
        time.sleep(2)

if __name__ == "__main__": main()