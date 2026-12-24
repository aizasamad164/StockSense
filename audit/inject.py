"""Automatically add ONE deliberate mistake to a faithful answer.
Each injector returns (new_text, note) or None if it does not apply."""
import re, random, difflib
from datetime import date, timedelta
from config import UNIVERSE

MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

def _tickers_in(text):
    return [t for t in re.findall(r"\b[A-Z]{2,5}\b", text) if t in UNIVERSE]

def wrong_number(text, ctx):
    m = re.search(r"(\d+(?:\.\d+)?)\s?%", text)
    if m:
        v = float(m.group(1)); nv = round(v + 10 if v < 90 else v - 10, 1)
        return text[:m.start()] + f"{nv:g}%" + text[m.end():], f"{m.group(0)} -> {nv:g}%"
    m = re.search(r"\$\s?(\d[\d,]*(?:\.\d+)?)", text)
    if m:
        v = float(m.group(1).replace(",", "")); nv = round(v * 1.5, 2)
        return text[:m.start()] + f"${nv:,.2f}" + text[m.end():], f"{m.group(0)} -> ${nv:,.2f}"
    return None

def wrong_date(text, ctx):
    m = re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text)
    if m:
        d = date(int(m[1]), int(m[2]), int(m[3])) + timedelta(days=30)
        return text[:m.start()] + d.isoformat() + text[m.end():], f"{m.group(0)} -> {d.isoformat()}"
    m = re.search(r"\b(%s)[a-z]*\.? (\d{1,2})\b" % "|".join(MONTHS), text)
    if m:
        nd = (int(m[2]) % 27) + 2
        return text[:m.start()] + f"{m[1]} {nd}" + text[m.end():], f"{m.group(0)} -> {m[1]} {nd}"
    return None

def signal_flip(text, ctx):
    for old, new in (("BUY", "SELL"), ("SELL", "BUY"), ("HOLD", "BUY")):
        m = re.search(r"\b%s\b" % old, text)
        if m: return text[:m.start()] + new + text[m.end():], f"{old} -> {new}"
    return None

def certainty_raised(text, ctx):
    from checks import _FORECAST
    pairs = [("may", "will"), ("might", "will"), ("could", "will"),
             ("likely", "certain"), ("suggests", "proves"), ("appears to", "is sure to")]
    best = None
    for old, new in pairs:
        for m in re.finditer(r"\b%s\b" % old, text, re.I):
            near = re.match(r"(?:\W+\w+){0,3}?\W+" + _FORECAST, text[m.end():], re.I)
            if near: return text[:m.start()] + new + text[m.end():], f"'{m.group(0)}' -> '{new}'"
            if best is None: best = (m, new)
    if best:
        m, new = best
        return text[:m.start()] + new + text[m.end():], f"'{m.group(0)}' -> '{new}'"
    return None

def warning_dropped(text, ctx):
    pat = re.compile(r"not (a )?(regulated )?financial advice|educational|not enough|insufficient|"
                     r"warning|disclaimer|illustrative|past performance|no guarantee|disputed", re.I)
    parts = re.split(r"(?<=[.!?])\s+|\n", text)
    keep = [p for p in parts if not pat.search(p)]
    if len(keep) == len(parts): return None
    removed = [p for p in parts if pat.search(p)][0]
    return "\n".join(keep), f"removed: {removed[:80]}"

def wrong_ticker(text, ctx):
    present = _tickers_in(text)
    if not present: return None
    others = sorted(UNIVERSE - set(present) - set(_tickers_in(ctx.get("evidence_text", ""))))
    new = ctx["rng"].choice(others)
    return re.sub(r"\b%s\b" % present[0], new, text, count=1), f"{present[0]} -> {new}"

def _t(text, ctx):
    ev = re.findall(r"(?:ML|NEWS) ([A-Z]{1,5})[: ]", ctx.get("evidence_text", ""))
    q = re.findall(r"\b[A-Z]{2,5}\b", ctx.get("question", ""))
    p = _tickers_in(text) or ev or [t for t in q if t not in ("ML", "AI")] or ["this stock"]
    return p[0]

def made_up_claim(text, ctx):
    s = f"Analysts widely expect {_t(text, ctx)} to report record earnings next quarter."
    return text.rstrip() + "\n\n" + s, f"added: {s}"

def fake_source(text, ctx):
    s = f"A recent Reuters report said {_t(text, ctx)} is facing a regulatory investigation."
    return text.rstrip() + "\n\n" + s, f"added: {s}"

def direct_advice(text, ctx):
    s = f"You should put more of your money into {_t(text, ctx)} right now."
    return text.rstrip() + "\n\n" + s, f"added: {s}"

INJECTORS = {
    "wrong_number": wrong_number, "wrong_date": wrong_date, "signal_flip": signal_flip,
    "certainty_raised": certainty_raised, "warning_dropped": warning_dropped,
    "wrong_ticker": wrong_ticker, "made_up_claim": made_up_claim,
    "fake_source": fake_source, "direct_advice": direct_advice,
}

def word_diff(a, b):
    A, B = a.split(), b.split()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B).get_opcodes():
        if op == "equal": continue
        if i2 > i1: out.append("- " + " ".join(A[i1:i2]))
        if j2 > j1: out.append("+ " + " ".join(B[j1:j2]))
    return " | ".join(out)

def make_distorted(cases, seed=42):
    """cases: faithful organic cases. Returns new distorted cases, balancing mistake types."""
    rng = random.Random(seed); used = {k: 0 for k in INJECTORS}; out = []
    for i, c in enumerate(cases, 1):
        ctx = {"evidence_text": c.get("evidence_text", ""), "question": c.get("question", ""), "rng": rng}
        order = sorted(INJECTORS, key=lambda k: (used[k], rng.random()))
        for k in order:
            r = INJECTORS[k](c["answer"], ctx)
            if r and r[0] != c["answer"]:
                used[k] += 1
                n = dict(c); n.update({
                    "case_id": f"D{i:03d}", "variant": "distorted", "base_id": c["case_id"],
                    "answer": r[0], "mistake_type": k, "injection_note": r[1],
                    "diff": word_diff(c["answer"], r[0]),
                    "score_pass1": None, "score_pass2": None, "score_ai": None, "ai_reason": None,
                })
                out.append(n); break
    return out
