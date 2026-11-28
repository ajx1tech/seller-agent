# Experiments log (every trial, including the ones that failed)

Rule used throughout: candidates are compared on **tuning seeds 1-3**; seeds 11-15 and 21-25 only **confirm** the final choice. A change is adopted only if it raises the score on both buyer pools and keeps 0 policy / 0 truth violations. Scores are the official `evaluate.py` score; "pool" = public bots (3) or our 7-buyer pool.

## 1. Concession curve shape (random search, 70 configurations)
Convex curves (hold the price, concede late) did **worse than the baseline** on the 7-buyer pool (about -4 points): buyers who leave early (4 to 7 rounds) never saw an acceptable price. Concave curves won. Chosen: gamma 0.7, floor reached at round 8, faster for buyers whose first bid is already at or above our floor, walk away on the last turn if the bid is below 0.88 x floor. Result: +2.2 / +2.5 points over the baseline on held-out seeds, deadlocks 110 -> 12 (public pool, 5 runs).

## 2. "Patient mode" for buyers who open very low  -> REJECTED
Hypothesis: low openers are playing a long game, so hold the price longer. Result: mean +0.35 (public +0.7, wide 0.0), which is noise. Left in the code, switched off (`low_open=0`).

## 3. Last-turn bid-trend walk-away and probe  -> ADOPTED (candidate B)
Idea (suggested in review, then tested): on the final turn, project the buyer's next bid from its last two bids; (a) walk away if the projection is below the floor; (b) if the projection is above the floor, offer above the floor by 80% of the projected rise instead of dropping straight to the floor.
Tuning seeds 1-3 (12 configurations): current rule 47.29, 17 deadlocks. Two candidates carried forward:

| candidate | walk_pred | probe_frac | trend_growth |
|---|---|---|---|
| A: best score on tuning | 0.95 | 0.8 | 1.2 |
| **B: fewest deadlocks on tuning (adopted)** | 1.0 | 0.8 | 1.2 |

Confirmation (mean score; deadlocks over 5 runs in brackets; 0 violations everywhere):

| seeds | pool | current rule | A | **B** |
|---|---|---|---|---|
| 11-15 | public | 48.65 (12) | 50.22 (14) | **50.50 (0)** |
| 11-15 | wide | 48.33 (12) | 50.36 (7) | **50.19 (0)** |
| 21-25 | public | 48.06 (17) | 49.44 (20) | **49.82 (4)** |
| 21-25 | wide | 49.24 (16) | 51.05 (10) | **50.82 (1)** |

B was kept because it gives nearly the same score gain with almost no deadlocks. Official default run: 51.0 -> 53.0, deadlocks 3 -> 1, margin kept 0.673 -> 0.693 (baseline 0.673), deal value 0.510 -> 0.531.
**Risk to check:** the probe assumes bids rise smoothly like the bots'. Verify against LLM buyers with `python scripts/llm_ab.py` (probe on vs off). If LLM buyers show the probe losing deals, set `probe_frac=0` in `my_seller.py` PARAMS.

## 4. Bugs found by the tests (not experiments, but worth knowing)
- A buyer can append a **duplicate** line for a SKU already in the basket at 1 rupee. The bid reader let the later line overwrite the real price, so a winnable deal ended in a walk-away. Fixed (first price per SKU wins); regression test added.
- The fuzz test found that an `Infinity` / `NaN` unit price raised an internal exception (swallowed by the safety net, so no crash, but a confused reply). Fixed (non-finite prices are invalid); regression test added.
