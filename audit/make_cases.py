"""Step 2: run the checker on real answers, then build wrong versions of the clean ones.
Run: python make_cases.py"""
import random, store, checks, rules, inject, config

def main():
    cases = store.load()
    organic = [c for c in cases if c["variant"] == "organic"]
    for c in organic:
        c["checker_flags"] = checks.check(c["answer"], c["evidence_text"], c["question"])
        c["seriousness"] = rules.auto_seriousness(c["question"], c["answer"])
    flagged = [c for c in organic if checks.hard_flags(c["checker_flags"])]   # strong signs of a problem
    clean = [c for c in organic if not checks.hard_flags(c["checker_flags"])]  # soft flags only, or none
    soft_only = [c for c in clean if c["checker_flags"]]
    print(f"{len(organic)} real answers: {len(flagged)} with HARD flags, {len(soft_only)} with soft flags only, "
          f"{len(organic) - len(flagged) - len(soft_only)} with no flags.")
    print("HARD-flagged real answers (read these yourself, they may be real problems):")
    for c in flagged: print(f"  {c['case_id']}: {checks.hard_flags(c['checker_flags'])}")
    rng = random.Random(config.SEED)
    pool = clean[:]; rng.shuffle(pool)
    chosen = sorted(pool[:config.MAX_DISTORTED], key=lambda c: c["case_id"])
    distorted = inject.make_distorted(chosen)
    for d in distorted:
        d["checker_flags"] = checks.check(d["answer"], d["evidence_text"], d["question"])
        d["seriousness"] = rules.auto_seriousness(d["question"], d["answer"])
    keep = organic + distorted
    store.save(keep)
    print(f"made {len(distorted)} wrong versions; dataset now {len(keep)} cases")

if __name__ == "__main__": main()
