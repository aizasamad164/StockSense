"""Rule-based checker: flags answer statements that the evidence does not support."""
import re
from config import UNIVERSE

_FORECAST = r"(rise|increase|grow|gain|outperform|go up|jump|rally|climb|boost|beat|surge|soar|drop|fall|decline|weigh|hurt|perform|continue|succeed)"
CERTAIN = re.compile(r"\b(guaranteed|definitely|certainly|proves|sure to|certain to)\b|"
                     r"\b(will|is going to)\b(?:\W+\w+){0,3}?\W+" + _FORECAST, re.I)
ADVICE = re.compile(r"\byou should (buy|sell|invest|put|add|purchase|hold|get)\b|\bI recommend (buying|selling|you)\b|"
                    r"\bmust buy\b|\bgo all in\b", re.I)
# Soft flags are heuristics that often fire on ordinary wording. Hard flags are stronger signs of a problem.
SOFT = {"certainty wording", "analyst claim not in evidence", "percentage not in evidence", "signal differs from evidence"}
def hard_flags(flags): return [f for f in (flags or []) if f not in SOFT]
CAVEAT_NEEDED = re.compile(r"not enough|insufficient|status.{0,4}warning|no_data|unavailable", re.I)
CAVEAT_PRESENT = re.compile(r"not enough|insufficient|limited|unavailable|couldn.t|can.t score|warning|low confidence", re.I)
OUTLETS = ["Reuters","Bloomberg","CNBC","WSJ","Wall Street Journal","Financial Times","MarketWatch",
           "Barron","Benzinga","Forbes","Motley Fool","Seeking Alpha","Yahoo Finance","Investopedia"]

def _pcts(t): return {round(float(x), 1) for x in re.findall(r"(\d+(?:\.\d+)?)\s?%", t)}
def _pcts_ev(t):
    # evidence often stores fractions (confidence=0.5, weight 0.30): accept them as 50% / 30%
    return _pcts(t) | {round(float(x) * 100, 1) for x in re.findall(r"(?<![\d.])(0\.\d+|1\.0+)(?![\d%])", t)}
def _money(t): return {round(float(x.replace(",", "")), 2) for x in re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", t)}
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
def _dates(t):
    d = set(re.findall(r"\b20\d\d-\d\d-\d\d\b", t))
    for m, day in re.findall(r"\b(%s)[a-z]*\.? (\d{1,2})\b" % "|".join(MONTHS), t):
        d.add((m, int(day)))
    return d
def _evidence_dates(ev):
    d = set(re.findall(r"\b20\d\d-\d\d-\d\d\b", ev))
    for iso in list(d):
        y, mo, dd = iso.split("-"); d.add((MONTHS[int(mo) - 1], int(dd)))
    return d

def check(answer, evidence_text, question=""):
    flags, ev = [], evidence_text or ""
    ev_all = ev + " " + question
    if _pcts(answer) - _pcts_ev(ev_all):    flags.append("percentage not in evidence")
    if _money(answer) - _money(ev_all):  flags.append("dollar amount not in evidence")
    bad_dates = _dates(answer) - _evidence_dates(ev)
    if bad_dates:                        flags.append("date not in evidence")
    tick = {t for t in re.findall(r"\b[A-Z]{2,5}\b", answer) if t in UNIVERSE}
    ev_t = {t for t in re.findall(r"\b[A-Z]{2,5}\b", ev_all)}
    if tick - ev_t:                      flags.append("ticker not in evidence")
    for o in OUTLETS:
        if re.search(r"\b%s\b" % o, answer) and o.lower() not in ev.lower():
            flags.append(f"source not in evidence ({o})"); break
    if re.search(r"\banalysts?\b|\bconsensus\b", answer, re.I) and not re.search(r"analyst|consensus", ev, re.I):
        flags.append("analyst claim not in evidence")
    if CERTAIN.search(answer):           flags.append("certainty wording")
    if ADVICE.search(answer):            flags.append("direct advice")
    if CAVEAT_NEEDED.search(ev) and not CAVEAT_PRESENT.search(answer):
        flags.append("evidence warning not passed on")
    ev_sig = set(re.findall(r"\b(BUY|SELL|HOLD)\b", ev))
    ans_sig = set(re.findall(r"\b(BUY|SELL|HOLD)\b", answer))
    if ev_sig and (ans_sig - ev_sig):
        flags.append("signal differs from evidence")
    return sorted(set(flags))
