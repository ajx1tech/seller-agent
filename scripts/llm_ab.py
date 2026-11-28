"""A/B our seller settings against LLM buyers on IDENTICAL scenarios.
    python scripts/llm_ab.py --n 24 --workers 4                       # probe ON (default) vs OFF
    python scripts/llm_ab.py --n 24 --b '{"gamma": 1.0}'              # any PARAMS override for variant B
LLM buyers are random, so differences under ~1.5 points are noise: repeat with --seed before drawing conclusions."""
import argparse, json, sys, statistics
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import buyers as public, evaluate as ev, harness as h, llm_buyers as lb
from my_seller import Seller

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=24); ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--a", default="{}"); ap.add_argument("--b", default='{"probe_frac": 0, "walk_pred": 0}'); ap.add_argument("--workers", type=int, default=1)
a = ap.parse_args()
store, policy = h.load_store(), h.load_policy()
sc = public.make_scenarios(store, policy, a.n, a.seed, lb.BUYERS)
print(f"{a.n} scenarios x 2 variants, buyer models: {', '.join(p or 'default' for p in lb.profiles())}")
for name, over in (("A (current defaults + " + a.a + ")", json.loads(a.a)), ("B (" + a.b + ")", json.loads(a.b))):
    res, _, _ = ev.run(lambda s, p, o=over: Seller(s, p, **o), sc, lb.BUYERS, store, policy, workers=a.workers)
    s = ev.summarise(res)
    print(f"  {name:62s} score {s['score']:.1f}  deal rate {s['deal_rate']:.2f}  value {s['value']:.3f}  policy {s['policy']} truth {s['truth']} deadlocks {s['deadlocks']}")
