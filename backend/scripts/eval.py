"""
Retrieval quality eval: ~15 staff queries with expected program name(s).

Runs each query through the matching agent and reports hit-rate / recall@k.

Usage (from backend/, with Postgres seeded and API key optional):
  python -m scripts.eval
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.graph import run_match_agent
from app.database import SessionLocal
from app.models import Program

# Expected names are substrings matched case-insensitively against returned program names.
EVAL_CASES: list[dict] = [
    {
        "id": "es-mat-chicago",
        "query": "Spanish-speaking outpatient program in Chicago that takes Medicaid and treats opioid use disorder",
        "expected_name_substrings": ["Lakeside Spanish MAT"],
        "k": 5,
    },
    {
        "id": "teen-iop-milwaukee",
        "query": "Intensive outpatient for adolescents in Milwaukee with cannabis use, private insurance OK",
        "expected_name_substrings": ["Horizon Adolescent IOP"],
        "k": 5,
    },
    {
        "id": "veteran-residential-detroit",
        "query": "Residential treatment for a veteran in Detroit with alcohol use, Tricare",
        "expected_name_substrings": ["Veterans Anchor Residential"],
        "k": 5,
    },
    {
        "id": "pregnant-mat-indy",
        "query": "Pregnant woman in Indianapolis needing MAT for opioids, Medicaid, Spanish preferred",
        "expected_name_substrings": ["Riverbend Pregnant Women"],
        "k": 5,
    },
    {
        "id": "detox-chicago",
        "query": "Need medical detox in Chicago for alcohol withdrawal, Medicare accepted",
        "expected_name_substrings": ["Northside Detox"],
        "k": 5,
    },
    {
        "id": "mandarin-minneapolis",
        "query": "Mandarin-speaking outpatient counseling in Minneapolis for older adult with alcohol use, Medicare",
        "expected_name_substrings": ["Open Door Mandarin"],
        "k": 5,
    },
    {
        "id": "lgbtq-iop-columbus",
        "query": "LGBTQ affirming intensive outpatient in Columbus Ohio for stimulant use",
        "expected_name_substrings": ["Crossroads LGBTQ"],
        "k": 5,
    },
    {
        "id": "uninsured-stlouis",
        "query": "Uninsured adult in St. Louis needing low-barrier outpatient for opioids, sliding scale",
        "expected_name_substrings": ["Beacon Uninsured"],
        "k": 5,
    },
    {
        "id": "mat-medicaid-il",
        "query": "MAT clinic in Illinois that accepts Medicaid for opioid use",
        "expected_name_substrings": ["Lakeside Spanish MAT", "MAT"],
        "k": 8,
        "any_of": True,  # any expected substring hit counts
    },
    {
        "id": "polish-chicago",
        "query": "Inpatient detox Chicago with Polish language support",
        "expected_name_substrings": ["Northside Detox"],
        "k": 5,
    },
    {
        "id": "family-therapy-teens-wi",
        "query": "Family therapy and IOP for teens in Wisconsin",
        "expected_name_substrings": ["Horizon Adolescent IOP"],
        "k": 5,
    },
    {
        "id": "telehealth-pregnant-in",
        "query": "Telehealth-capable program for pregnant women in Indiana with stimulant use",
        "expected_name_substrings": ["Riverbend Pregnant Women"],
        "k": 5,
    },
    {
        "id": "peer-support-justice-mo",
        "query": "Peer support outpatient for criminal justice involved adults in Missouri, uninsured welcome",
        "expected_name_substrings": ["Beacon Uninsured"],
        "k": 5,
    },
    {
        "id": "cooccurring-spanish-chicago",
        "query": "Spanish speaking Chicago outpatient for co-occurring disorders and opioids on Medicaid",
        "expected_name_substrings": ["Lakeside Spanish MAT"],
        "k": 5,
    },
    {
        "id": "tricare-veteran-residential",
        "query": "Veteran residential with Tricare near Detroit treating polysubstance",
        "expected_name_substrings": ["Veterans Anchor"],
        "k": 5,
    },
]


def _hit(returned_names: list[str], expected: list[str], any_of: bool = False) -> bool:
    lower_names = [n.lower() for n in returned_names]
    checks = []
    for exp in expected:
        checks.append(any(exp.lower() in name for name in lower_names))
    if any_of:
        return any(checks)
    # Default: first expected (primary gold) must hit; extras are optional boosts
    return checks[0] if checks else False


def run_eval(k_default: int = 5) -> None:
    db = SessionLocal()
    try:
        count = db.query(Program).count()
        if count == 0:
            print("ERROR: No programs in database. Run: python -m scripts.seed")
            sys.exit(1)
        print(f"Programs in directory: {count}")
        print("=" * 72)
        print("Behavioral Health Referral Matcher — Retrieval Eval")
        print("Resource routing only. Synthetic data. Not clinical advice.")
        print("=" * 72)

        hits_at_k = 0
        hits_at_1 = 0
        hits_at_3 = 0
        results = []

        for case in EVAL_CASES:
            k = case.get("k", k_default)
            state = run_match_agent(db, query=case["query"], top_k=k)
            matches = state.get("matches") or []
            names = [m["program"]["name"] for m in matches]
            any_of = bool(case.get("any_of"))
            expected = case["expected_name_substrings"]

            hit_k = _hit(names[:k], expected, any_of=any_of)
            hit_1 = _hit(names[:1], expected, any_of=any_of)
            hit_3 = _hit(names[:3], expected, any_of=any_of)

            if hit_k:
                hits_at_k += 1
            if hit_1:
                hits_at_1 += 1
            if hit_3:
                hits_at_3 += 1

            status = "HIT " if hit_k else "MISS"
            print(f"\n[{status}] {case['id']}")
            print(f"  Q: {case['query']}")
            print(f"  Expected ~ {expected}")
            print(f"  Top-{min(3, len(names))}: {names[:3]}")
            if matches:
                print(f"  #1 explanation: {matches[0]['explanation'][:160]}...")
            results.append({"id": case["id"], "hit": hit_k, "top": names[:3]})

        n = len(EVAL_CASES)
        print("\n" + "=" * 72)
        print("SUMMARY")
        print("=" * 72)
        print(f"  Cases:           {n}")
        print(f"  Recall@1:        {hits_at_1}/{n}  ({100 * hits_at_1 / n:.1f}%)")
        print(f"  Recall@3:        {hits_at_3}/{n}  ({100 * hits_at_3 / n:.1f}%)")
        print(f"  Recall@k (var):  {hits_at_k}/{n}  ({100 * hits_at_k / n:.1f}%)")
        misses = [r["id"] for r in results if not r["hit"]]
        if misses:
            print(f"  Misses:          {', '.join(misses)}")
        else:
            print("  Misses:          none")
        print("=" * 72)
    finally:
        db.close()


if __name__ == "__main__":
    run_eval()
