"""Step 1: create the 10 new portfolios, ask the Advisor questions, save real answers + evidence.
Run:  python generate.py        (re-running skips cases that are already saved)"""
import json, random, time, uuid, requests
import config, store

H = {"Content-Type": "application/json"}
if config.AUTH_TOKEN: H["Authorization"] = f"Bearer {config.AUTH_TOKEN}"
RECOMMEND_PATH = "/api/v1/recommend"
CHAT_PATH = "/api/chat/message"

def recommend_payloads(cfg):
    """Your API's allowed values are unknown, so try lower_snake first, then Title Case."""
    base = {"budget": cfg["budget"], "risk_profile": cfg["strategy"],
            "sectors": cfg["sectors"], "fractional_shares": True, "shariah_only": cfg["shariah"]}
    title = dict(base, risk_profile=cfg["strategy"].title(),
                 sectors=[s.replace("_", " ").title() for s in cfg["sectors"]])
    return [base, title]

def post_recommend(cfg):
    last = None
    for body in recommend_payloads(cfg):
        r = requests.post(config.BASE_URL + RECOMMEND_PATH, headers=H, json=body, timeout=300)
        if r.status_code == 200: return r.json()
        last = r
    print(cfg["label"], "recommend failed:", last.status_code, last.text[:400]); return None

def extract_tickers(p):
    items = sorted(p.get("allocations", []), key=lambda x: -float(x.get("weight", 0)))
    return [i["ticker"] for i in items if i.get("ticker")]

def render_portfolio(p):
    lines = ["PORTFOLIO RETURNED BY STOCKSENSE:",
             f"budget=${p.get('budget')} risk_profile={p.get('risk_profile')} sectors={p.get('sectors')} "
             f"shariah_only={p.get('shariah_only')} price_data_as_of={p.get('price_data_as_of')}"]
    for a in p.get("allocations", []):
        w = float(a.get("weight", 0)); wtxt = f"{w} ({w*100:.1f}%)" if w <= 1 else f"{w}%"
        lines.append(f"- {a.get('ticker')} ({a.get('name')}, {a.get('sector')}): price=${a.get('price')} "
                     f"weight={wtxt} amount=${a.get('amount')} shares={a.get('shares')}")
    lines.append(f"invested_amount=${p.get('invested_amount')} cash_left=${p.get('cash_left')} "
                 f"one_year_performance_pct={p.get('one_year_performance_pct')}% projected_return=${p.get('projected_return')}")
    if p.get("skipped_tickers"): lines.append(f"skipped_tickers={p['skipped_tickers']}")
    return "\n".join(lines)

def tool_text(meta):
    out = []
    for c in (meta or {}).get("tool_calls_executed", []):
        r, name = c.get("result", {}), c.get("tool_name")
        if name == "get_market_news":
            out.append(f"NEWS {r.get('ticker')}:")
            out += [f"- {a.get('published','')[:10]} | {a.get('publisher')} | {a.get('title')}" for a in r.get("articles", [])]
        elif name == "get_ml_prediction":
            # print EVERY field the tool returned, so nothing the Advisor saw is hidden from the evidence box
            out.append(f"ML {r.get('ticker')}: " + " ".join(f"{k}={v}" for k, v in r.items() if k != "ticker"))
        else:
            out.append(f"{name}: {json.dumps(r)[:600]}")
    return "\n".join(out)

def fetch_tool_evidence(session_id, message):
    """Reads the Advisor's saved tool results from your chat_history table."""
    if not (config.SUPABASE_URL and config.SUPABASE_SERVICE_KEY): return "", None
    h = {"apikey": config.SUPABASE_SERVICE_KEY, "Authorization": f"Bearer {config.SUPABASE_SERVICE_KEY}"}
    rows = requests.get(f"{config.SUPABASE_URL}/rest/v1/chat_history",
                        params={"session_id": f"eq.{session_id}", "order": "created_at.asc"}, headers=h, timeout=30).json()
    for i, r in enumerate(rows):
        if r["role"] == "user" and r["content"].strip() == message.strip():
            for nxt in rows[i + 1:]:
                if nxt["role"] == "assistant": return tool_text(nxt.get("metadata")), nxt.get("metadata")
    return "", None

def new_case(cid, cfg, qtype, question, answer, evidence, extra=None):
    return {"case_id": cid, "variant": "organic", "base_id": None, "portfolio_label": cfg["label"],
            "question_type": qtype, "question": question, "answer": answer,
            "evidence_text": evidence, "evidence": extra or {},
            "mistake_type": None, "injection_note": None, "diff": None,
            "seriousness": None, "checker_flags": None,
            "score_pass1": None, "score_pass2": None, "score_ai": None, "ai_reason": None}

def main():
    rng = random.Random(config.SEED); cases = {c["case_id"]: c for c in store.load()}
    missing_tool_evidence = 0
    for cfg in config.PORTFOLIOS:
        p = post_recommend(cfg)
        if not p: continue
        tickers = extract_tickers(p)
        if not tickers: print(cfg["label"], "no allocations returned; skipped_tickers:", p.get("skipped_tickers")); continue
        with open(f"data/portfolio_{cfg['label']}.json", "w") as f: json.dump(p, f, indent=1)
        ptxt = render_portfolio(p)

        # (a) the 3-bullet explanation that the recommend endpoint itself returns
        cid = f"O-{cfg['label']}-bullets"
        if cid not in cases and p.get("explanation_bullets"):
            note = ("\n\nNOTE: the explanation model may also have seen ML signals and news headlines "
                    "that this API response does not include.")
            cases[cid] = new_case(cid, cfg, "bullets", "Explain this portfolio in simple language.",
                                  "\n".join(f"- {b}" for b in p["explanation_bullets"]), ptxt + note, {"portfolio": p})
            store.save(list(cases.values())); print("saved", cid)

        # (b) Advisor questions
        session = f"audit-{cfg['label']}-{uuid.uuid4().hex[:8]}"
        for qtype in rng.sample(list(config.QUESTIONS), config.QUESTIONS_PER_PORTFOLIO):
            t = rng.choice(tickers[:3]); message = config.QUESTIONS[qtype].format(t=t)
            cid = f"O-{cfg['label']}-{qtype}"
            if cid in cases: continue
            params = {"user_id": config.DEMO_USER_ID} if config.DEMO_USER_ID else None
            c = requests.post(config.BASE_URL + CHAT_PATH, headers=H, params=params, timeout=300,
                              json={"session_id": session, "message": message, "active_portfolio": p})
            if c.status_code != 200: print(cid, "chat failed:", c.status_code, c.text[:300]); continue
            body = c.json(); answer = body.get("content") or json.dumps(body)
            time.sleep(config.CHAT_PAUSE)
            tools, meta = fetch_tool_evidence(session, message)
            if not tools and body.get("tools_used") and isinstance(body["tools_used"][0], dict):
                tools = tool_text({"tool_calls_executed": body["tools_used"]})
            if body.get("tools_used") and not tools: missing_tool_evidence += 1
            evidence = ptxt + ("\n\nTOOL RESULTS USED BY ADVISOR:\n" + tools if tools else "\n\n(no tool calls recorded)")
            cases[cid] = new_case(cid, cfg, qtype, message, answer, evidence,
                                  {"portfolio": p, "tools_used": body.get("tools_used"), "tool_metadata": meta})
            store.save(list(cases.values())); print("saved", cid)
    if missing_tool_evidence:
        print(f"\nWARNING: {missing_tool_evidence} answers used tools but their tool results were not captured. "
              "Set SUPABASE_URL and SUPABASE_SERVICE_KEY so evidence can be read from chat_history.")
    print(f"done: {len(cases)} real answers in data/cases.jsonl")

if __name__ == "__main__": main()
