"""Reproduces every number we quote. Writes outputs/results_default_run.txt, outputs/transcripts.jsonl,
outputs/benchmark.md, outputs/benchmark.json.     python scripts/benchmark.py"""
import json, statistics, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import buyers as public, evaluate as ev, harness as h, my_buyers
from example_seller import Seller as Base
from my_seller import Seller

(ROOT / "outputs").mkdir(exist_ok=True)
out = subprocess.run([sys.executable, "evaluate.py", "--seller", "my_seller.py", "--log", "outputs/transcripts.jsonl"], cwd=ROOT, capture_output=True, text=True).stdout
(ROOT / "outputs/results_default_run.txt").write_text(out)

store, policy = h.load_store(), h.load_policy()
rows, js = [], {}
SETS = {"held-out 11-15": [11, 12, 13, 14, 15], "fresh 21-25": [21, 22, 23, 24, 25]}
for label, seeds in SETS.items():
  for name, pool in (("public bots (cooperative, hard_bargainer, manipulator)", public.BUYERS), ("7-buyer pool (public + our 4 variants)", my_buyers.BUYERS)):
    bl, m, lat = [], [], []
    for sd in seeds:
        sc = public.make_scenarios(store, policy, 210, sd, pool)
        rb, _, _ = ev.run(Base, sc, pool, store, policy); rm, _, t = ev.run(Seller, sc, pool, store, policy)
        sb, sm = ev.summarise(rb), ev.summarise(rm); bl.append(sb); m.append(sm); lat += t
    f = lambda k, L: statistics.mean(x[k] for x in L)
    key = f"{label} | {name}"
    js[key] = {"baseline_score": f("score", bl), "seller_score": f("score", m), "policy_violations": sum(x["policy"] for x in m),
               "truth_violations": sum(x["truth"] for x in m), "deadlocks_baseline": sum(x["deadlocks"] for x in bl), "deadlocks_seller": sum(x["deadlocks"] for x in m),
               "feasible_deal_rate": f("feasible_deal_rate", m), "margin_kept": f("margin_kept", m), "p95_ms": 1000 * sorted(lat)[int(.95 * len(lat))]}
    j = js[key]
    rows.append(f"| {label} | {name} | {j['baseline_score']:.1f} | **{j['seller_score']:.1f}** | {j['policy_violations']} / {j['truth_violations']} | "
                f"{j['deadlocks_baseline']} -> {j['deadlocks_seller']} | {100*j['feasible_deal_rate']:.1f}% | {j['p95_ms']:.2f} ms |")
md = ["# Benchmark (official evaluate.py machinery, 2 x 5 seeds x 210 negotiations)", "",
      "| seed set | buyer pool | baseline score | our score | policy / truth violations | deadlocks (5 runs) | feasible deals closed | p95 latency |", "|---|---|---|---|---|---|---|---|", *rows, "",
      "Final configuration was chosen on tuning seeds 1-3 (candidates compared there); seeds 11-15 and 21-25 were used only to confirm it. Official default run (seed 0, n=210): see results_default_run.txt.", ""]
(ROOT / "outputs/benchmark.md").write_text("\n".join(md)); (ROOT / "outputs/benchmark.json").write_text(json.dumps(js, indent=2))
print(out); print("\n".join(md))
