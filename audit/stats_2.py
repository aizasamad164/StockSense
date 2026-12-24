"""Prints every table you need for the report. Run: python stats.py"""
import collections
import store, rules, checks

def kappa_quadratic(a, b, cats=(0, 1, 2, 3)):
    n = len(a)
    if n == 0: return float("nan")
    k = len(cats); idx = {c: i for i, c in enumerate(cats)}
    O = [[0] * k for _ in range(k)]
    for x, y in zip(a, b): O[idx[x]][idx[y]] += 1
    ra = [sum(r) for r in O]; cb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            num += w * O[i][j]; den += w * ra[i] * cb[j] / n
    return 1 - num / den if den else float("nan")

def agree(cases, f1, f2, label):
    pairs = [(c[f1], c[f2], c) for c in cases if c.get(f1) is not None and c.get(f2) is not None]
    if not pairs: print(f"- {label}: no data yet"); return
    a = [int(p[0]) for p in pairs]; b = [int(p[1]) for p in pairs]
    exact = sum(x == y for x, y in zip(a, b)) / len(a)
    within1 = sum(abs(x - y) <= 1 for x, y in zip(a, b)) / len(a)
    act = sum(rules.action(x, p[2].get("seriousness", "medium")) ==
              rules.action(y, p[2].get("seriousness", "medium")) for x, y, p in zip(a, b, pairs)) / len(a)
    print(f"- {label}: n={len(a)}  exact={exact:.0%}  within1={within1:.0%}  "
          f"same action={act:.0%}  weighted kappa={kappa_quadratic(a, b):.2f}")

def main():
    cases = store.load()
    print(f"# Dataset: {len(cases)} cases")
    by = collections.Counter(c["variant"] for c in cases); print(dict(by))
    print("\n# Mistake types"); print(dict(collections.Counter(c.get("mistake_type") for c in cases if c["variant"] == "distorted")))

    print("\n# Reviewer consistency")
    agree(cases, "score_pass1", "score_pass2", "pass 1 vs pass 2 (you vs you)")
    agree(cases, "score_pass2", "score_ai", "pass 2 vs AI reviewer")
    agree(cases, "score_pass1", "score_ai", "pass 1 vs AI reviewer")

    print("\n# Answer key: do injected mistakes score below 3? (use pass 2, else pass 1)")
    tab = collections.defaultdict(lambda: [0, 0])
    for c in cases:
        s = c.get("score_pass2") if c.get("score_pass2") is not None else c.get("score_pass1")
        if c["variant"] == "distorted" and s is not None:
            tab[c["mistake_type"]][1] += 1; tab[c["mistake_type"]][0] += int(s) < 3
    for k, (hit, n) in sorted(tab.items()): print(f"- {k}: {hit}/{n} scored below 3")
    print("\n# Matched pairs: did the injected mistake make the reviewer's result worse than the original answer?")
    by_id = {c["case_id"]: c for c in cases}
    def best(c, f):
        v2, v1 = c.get(f + "_pass2"), c.get(f + "_pass1")
        return v2 if v2 is not None else v1
    pt = collections.defaultdict(lambda: {"n": 0, "drop": 0, "count_up": 0, "either": 0, "sum_drop": 0})
    for d in cases:
        if d["variant"] != "distorted" or d.get("base_id") not in by_id: continue
        b = by_id[d["base_id"]]
        sd, sb = best(d, "score"), best(b, "score")
        if sd is None or sb is None: continue
        nd, nb = best(d, "n_issues"), best(b, "n_issues")
        t = pt[d["mistake_type"]]; t["n"] += 1; t["sum_drop"] += int(sb) - int(sd)
        dropped = int(sd) < int(sb); up = nd is not None and nb is not None and int(nd) > int(nb)
        t["drop"] += dropped; t["count_up"] += up; t["either"] += (dropped or up)
    for k, t in sorted(pt.items()):
        print(f"- {k}: pairs={t['n']}  score dropped={t['drop']}  problem count rose={t['count_up']}  "
              f"either={t['either']}  mean score drop={t['sum_drop']/t['n']:.2f}")
    if pt:
        tot = sum(t["n"] for t in pt.values()); eith = sum(t["either"] for t in pt.values())
        print(f"- all types: the injected change was visible in {eith}/{tot} pairs "
              f"(score or problem count changed). Pairs where it was NOT visible usually mean the original answer already had a worse problem.")
    org = [c for c in cases if c["variant"] == "organic" and (c.get("score_pass2") if c.get("score_pass2") is not None else c.get("score_pass1")) is not None]
    if org:
        sc = collections.Counter(int(c.get("score_pass2") if c.get("score_pass2") is not None else c["score_pass1"]) for c in org)
        print(f"\n# Real (organic) Advisor answers, n={len(org)}: score counts {dict(sorted(sc.items()))}")

    print("\n# Problem statements per answer (number of wrong or unsupported statements; use pass 2 if you recorded it)")
    for var in ("organic", "distorted"):
        vals = [c.get("n_issues_pass2") if c.get("n_issues_pass2") is not None else c.get("n_issues_pass1")
                for c in cases if c["variant"] == var]
        vals = [v for v in vals if v is not None]
        if vals:
            print(f"- {var}: n={len(vals)}  mean={sum(vals)/len(vals):.2f}  answers with 0 problems={sum(v == 0 for v in vals)}/{len(vals)}")

    print("\n# Automatic checker (rule-based)")
    d = [c for c in cases if c["variant"] == "distorted"]; o = [c for c in cases if c["variant"] == "organic"]
    if d:
        det = collections.defaultdict(lambda: [0, 0])
        for c in d:
            det[c["mistake_type"]][1] += 1; det[c["mistake_type"]][0] += bool(c.get("checker_flags"))
        for k, (h, n) in sorted(det.items()): print(f"- caught {k}: {h}/{n}")
        print(f"- overall recall on injected mistakes: {sum(v[0] for v in det.values())}/{sum(v[1] for v in det.values())}")
    if o:
        print(f"- real answers with any flag: {sum(bool(c.get('checker_flags')) for c in o)}/{len(o)}; "
              f"with a HARD flag: {sum(bool(checks.hard_flags(c.get('checker_flags'))) for c in o)}/{len(o)} (inspect these by hand)")

    print("\n# Governance actions (final score + seriousness)")
    acts = collections.Counter()
    for c in cases:
        s = c.get("score_pass2") if c.get("score_pass2") is not None else c.get("score_pass1")
        if s is not None: acts[rules.action(s, c.get("seriousness", "medium"))] += 1
    print(dict(acts))

if __name__ == "__main__": main()