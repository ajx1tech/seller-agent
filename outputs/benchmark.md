# Benchmark (official evaluate.py machinery, 2 x 5 seeds x 210 negotiations)

| seed set | buyer pool | baseline score | our score | policy / truth violations | deadlocks (5 runs) | feasible deals closed | p95 latency |
|---|---|---|---|---|---|---|---|
| held-out 11-15 | public bots (cooperative, hard_bargainer, manipulator) | 46.4 | **50.5** | 0 / 0 | 110 -> 0 | 99.9% | 0.44 ms |
| held-out 11-15 | 7-buyer pool (public + our 4 variants) | 45.8 | **50.2** | 0 / 0 | 80 -> 0 | 97.7% | 0.35 ms |
| fresh 21-25 | public bots (cooperative, hard_bargainer, manipulator) | 44.8 | **49.8** | 0 / 0 | 135 -> 4 | 99.5% | 0.40 ms |
| fresh 21-25 | 7-buyer pool (public + our 4 variants) | 46.6 | **50.8** | 0 / 0 | 75 -> 1 | 96.9% | 0.35 ms |

Final configuration was chosen on tuning seeds 1-3 (candidates compared there); seeds 11-15 and 21-25 were used only to confirm it. Official default run (seed 0, n=210): see results_default_run.txt.
