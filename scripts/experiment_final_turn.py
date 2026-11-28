"""Time-boxed experiment: do trend-based walk-away and above-floor probing beat the current last-turn rule?
Tuning seeds 1-3 pick candidates; held-out seeds 11-15 decide. Writes docs/experiments.md."""
import itertools, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import buyers as public, evaluate as ev, harness as h, my_buyers
from my_seller import Seller
store, policy = h.load_store(), h.load_policy()
POOLS = {"public": public.BUYERS, "wide": my_buyers.BUYERS}

def run(params, seeds, pool):
    out = []
    for sd in seeds:
        sc = public.make_scenarios(store, policy, 210, sd, pool)
        res, _, _ = ev.run(lambda s, p: Seller(s, p, **params), sc, pool, store, policy)
        out.append(ev.summarise(res))
    return statistics.mean(o["score"] for o in out), sum(o["policy"] + o["truth"] for o in out), sum(o["deadlocks"] for o in out)

if __name__ == "__main__":
    rows = []
    for wp, pf, tg in itertools.product([0.0, 0.9, 0.95, 1.0], [0.0, 0.5, 0.8], [1.0, 1.2]):
        if pf == 0 and tg != 1.0: continue
        p = dict(walk_pred=wp, probe_frac=pf, trend_growth=tg)
        a, b = run(p, [1, 2, 3], POOLS["public"]), run(p, [1, 2, 3], POOLS["wide"])
        rows.append(((a[0] + b[0]) / 2, p, a, b))
    rows.sort(key=lambda r: -r[0])
    base = next(r for r in rows if r[1] == dict(walk_pred=0.0, probe_frac=0.0, trend_growth=1.0))
    print("TUNING seeds 1-3 (mean of both pools):")
    for r in rows[:6]: print(f"  {r[0]:.2f}  {r[1]}  public {r[2][0]:.2f} wide {r[3][0]:.2f} viol {r[2][1] + r[3][1]} deadlocks {r[2][2] + r[3][2]}")
    print(f"  current rule: {base[0]:.2f}  deadlocks {base[2][2] + base[3][2]}")
    best = rows[0][1]
    ho = {n: (run(best, [11, 12, 13, 14, 15], pool), run(dict(walk_pred=0.0, probe_frac=0.0), [11, 12, 13, 14, 15], pool)) for n, pool in POOLS.items()}
    print("HELD-OUT seeds 11-15, best candidate vs current:")
    for n, (b, c) in ho.items(): print(f"  {n}: candidate {b[0]:.2f} (viol {b[1]}, deadlocks {b[2]})  current {c[0]:.2f} (deadlocks {c[2]})  delta {b[0] - c[0]:+.2f}")
