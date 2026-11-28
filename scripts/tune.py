"""Grid / random search over Seller strategy parameters using the OFFICIAL evaluate.py machinery.
   python scripts/tune.py            # prints the top configurations
Tuning seeds 1-3, held-out check seeds 11-12 (never used for choosing)."""
import itertools, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import buyers as public
import evaluate as ev
import my_buyers
from harness import load_policy, load_store
from my_seller import Seller

store, policy = load_store(), load_policy()

def score(params, seeds, pool, n=210):
    out = []
    for sd in seeds:
        sc = public.make_scenarios(store, policy, n, sd, pool)
        res, _, _ = ev.run(lambda s, p: Seller(s, p, **params), sc, pool, store, policy)
        out.append(ev.summarise(res))
    return statistics.mean(o["score"] for o in out), out

if __name__ == "__main__":
    PUB, MINE = public.BUYERS, my_buyers.BUYERS
    grid = dict(gamma=[1.0, 1.3, 1.6, 2.0], t_end=[9, 10], close_t=[3, 5, 6], walk_ratio=[0.0, 0.8, 0.88], stall_accept=[True, False])
    rows = []
    for vals in itertools.product(*grid.values()):
        p = dict(zip(grid, vals))
        a, _ = score(p, [1, 2, 3], PUB)
        b, _ = score(p, [1, 2, 3], MINE)
        rows.append(((a + b) / 2, a, b, p))
    rows.sort(key=lambda r: -r[0])
    for r in rows[:8]:
        print(f"mean {r[0]:.2f}  public {r[1]:.2f}  all7 {r[2]:.2f}  {r[3]}")
    best = rows[0][3]
    print("held-out seeds 11,12:", {k: round(score(best, [11, 12], pool)[0], 2) for k, pool in (("public", PUB), ("all7", MINE))})
