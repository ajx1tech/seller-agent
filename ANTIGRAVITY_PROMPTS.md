# Antigravity prompts (10) — updated Wed 25 Nov 2026

Setup: open the repo folder, make sure `AGENTS.md` is loaded (or paste it first), use plan-then-execute, one prompt per chat, review every diff to `my_seller.py` yourself. After each task run `python -m pytest -q` and `python evaluate.py --seller my_seller.py` (expect 37 passed, SCORE ≈ 53.0, 0 policy / 0 truth violations).
**Core path: 1 → 2 → 3 → 4 → 7 → 9.** Prompts 5, 6, 8, 10 are optional. Never paste your API keys into a prompt; they live only in `.env`.

### 1 — Orientation and safety net
```
Read AGENTS.md, README.md, GUIDE.md, docs/experiments.md, my_seller.py, harness.py (check_items, check_text, Context, run_negotiation), evaluate.py (score_one, run) and buyers.py.
Run `python evaluate.py`, `python evaluate.py --seller my_seller.py` and `python -m pytest -q`, and report the results.
Explain in 12 lines: how a negotiation ends, how the score is computed, what the last-turn logic in my_seller.py does (walk_pred, probe_frac, trend_growth), and which official files must never be edited. Change no file.
```
**Accept if:** baseline 48.5, ours ≈ 53.0, 37 tests passed, official files listed.

### 2 — Verify the LLM setup (no keys in the chat!)
```
Read llm_buyers.py, tests/test_llm_buyers.py, .env.example and scripts/llm_smoke.py. Confirm, by reading the code, that: (a) .env is loaded but never printed or logged; (b) two profiles (e.g. groq,gemini) are supported through LLM_PROFILE and suffixed variables; (c) HTTP 429/5xx are retried with backoff and 401/403 are not; (d) a buyer can never exceed its private limit whatever the model replies (list the code lines that enforce it); (e) a broken model reply falls back to the deterministic bot.
Then run `python scripts/llm_smoke.py` and tell me, per profile, PASS or FAIL with the error text (never the key). If a profile fails, suggest the likely cause (model id, base URL, quota, token cap) but do not edit files.
```
**Accept if:** both profiles PASS, or you know exactly why one fails.

### 3 — Stress test against LLM buyers and fix real bugs
```
Run, one model at a time (my .env defines the profiles):
  python evaluate.py --seller my_seller.py --buyers llm_buyers.py --n 32 --workers 2 --log outputs/llm_transcripts_<profile>.jsonl
and save each stdout to outputs/llm_buyer_results_<profile>.txt (these exact names: scripts/build_docs.py reads them).
Then inspect EVERY negotiation with a policy or truth violation, a deadlock, a seller exception (Seller.errors > 0), a prose-only counter without unit_price, or a missed deal where the buyer's limit was above our floor.
Fix my_seller.py ONLY for genuine seller bugs (not for LLM-buyer formatting noise), add a regression test in tests/test_seller.py for each fix, rerun pytest and evaluate.py, and report before/after counts. Do not edit official files. Do not print keys.
```
**Accept if:** 0 policy / 0 truth violations against both models; every fix has a test.

### 4 — A/B the last-turn probe against LLM buyers
```
Run `python scripts/llm_ab.py --n 24 --workers 2` three times with --seed 0, 1, 2 (profile as in .env). Summarise the three results in a table (score, deal rate, value, deadlocks for A = current defaults and B = probe and trend-walk off).
Decision rule: if B beats A by more than 1.5 points on average, or A has more deadlocks in at least two of three seeds, set probe_frac=0 and walk_pred=0 in PARAMS (my_seller.py), then run scripts/benchmark.py and report the new held-out numbers; otherwise change nothing. Record the table and decision in docs/experiments.md under a new heading "5. LLM-buyer A/B".
```
**Accept if:** table in `docs/experiments.md` and a clear keep/revert decision.

### 5 — Further score ideas  [OPTIONAL; read docs/experiments.md first]
```
Read docs/experiments.md so you do not repeat what was tried. Test at most two NEW ideas behind PARAMS flags (default off): (a) classify buyer pace from rounds 1-3 bid velocity and hold the price longer for slow, patient buyers; (b) when a legal bid is rising steadily in rounds 6-9, counter at the midpoint between our aspiration and their bid instead of the aspiration. Use scripts/tune.py style evaluation: choose on tuning seeds 1-3, confirm on seeds 11-15 AND 21-25, both pools. Adopt only if both pools improve on both confirmation sets and violations stay 0. Log every result, including failures, in docs/experiments.md. Do not touch official files.
```

### 6 — Make the demo script recording-ready  [OPTIONAL]
```
scripts/demo.py prints an annotated negotiation. Improve it for screen recording at 1920x1080, 18pt font: aligned columns, a 4-line legend at the top, no line wider than 110 characters (wrap long texts), and a one-line summary at the end. Keep --pace, --no-color, --buyers. Do not change what the seller does. Keep tests/test_seller.py::test_demo_script_runs_and_reports_zero_violations passing.
```

### 7 — Rebuild the numbers and documents  [after ANY change to the code]
```
Run, in order: python scripts/benchmark.py ; python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl | tee outputs/results_default_run.txt ; python scripts/fairness_check.py ; python scripts/fuzz_check.py --n 3000 ; python scripts/build_docs.py.
Then read docs/abstract.pdf and docs/architecture_note.pdf (pdftotext is fine) and check every sentence and number against outputs/*.md, outputs/results_default_run.txt, outputs/llm_buyer_results*.txt and the code. Report any claim that is not literally true (for example "never deadlocks", "every deal closed") and fix scripts/build_docs.py so the text is derived from the files. The abstract must stay <= 490 words as extracted from the PDF and the architecture note exactly one page. Never type a result number by hand.
```
**Accept if:** build succeeds; no claim without a source file.

### 8 — Public README for judges  [OPTIONAL]
```
Rewrite README.md for a judge with two minutes: what it is, a results table taken from outputs/benchmark.md and outputs/results_default_run.txt, a six-line design summary, the exact commands to reproduce the default run, the tests, fairness and fuzz checks, and the LLM-buyer stress test, plus a repo map. Under 90 lines, no marketing language, no claim without a file in outputs/ behind it.
```

### 9 — Final QA and packaging
```
Final QA in order: (1) scan the working tree AND git history for API keys, tokens and .env content (also check .gitignore covers .env); (2) python -m pytest -q; (3) python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl | tee outputs/results_default_run.txt (must show 0 policy and 0 truth violations); (4) git status/diff must show harness.py, evaluate.py, buyers.py, store.csv, policy.json, example_seller.py unchanged; (5) remove caches and stale files; (6) run python scripts/package_submission.py --repo-url <MY URL> --video <FINAL VIDEO> and report every PASS/FAIL. Do not push or upload anything.
```
**Accept if:** secrets scan clean, official files untouched, packager prints ALL GOOD.

### 10 — Finals preparation  [only if shortlisted; Round 2 is 16-18 Dec]
```
Prepare for the finals: (1) a 10-minute pitch outline with timings; (2) 15 likely jury questions with 3-line answers drawn from the code and docs/experiments.md (floor formula, why no LLM sets prices, junk lines, the last-turn probe and its risk, fairness, limits); (3) scripts/live_cases.py with 8 jury-style live test cases (changed quantity mid-way, a buyer quoting our own earlier price back, text-only buyer, a new store.csv row) printing pass/fail. Do not change my_seller.py in this task.
```
