# AgentX · Challenge 2 · Selling to Machines — seller agent

Official starter-kit files (`harness.py`, `evaluate.py`, `buyers.py`, `store.csv`, `policy.json`, `example_seller.py`) are unchanged; see `KIT_README.md`.
Ours: **`my_seller.py`** (the `Seller`), `my_buyers.py`, `llm_buyers.py`, `scripts/`, `tests/`, `docs/`, `outputs/`.

```bash
python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl   # official score ~53.0 vs baseline 48.5
python scripts/demo.py                                                     # one annotated negotiation (good for screen recording)
python evaluate.py --seller my_seller.py --buyers my_buyers.py             # our 7-buyer pool
python -m pytest -q                                                        # 37 tests; the official harness is the oracle
python scripts/fairness_check.py && python scripts/fuzz_check.py            # stretch-goal proofs -> outputs/fairness.md, outputs/fuzz.md
python scripts/llm_smoke.py                                                # check your LLM keys (.env), then run llm_buyers.py (see GUIDE.md)
python scripts/benchmark.py                                                # regenerates outputs/benchmark.md (held-out seeds)
python scripts/build_docs.py                                               # abstract + architecture note PDFs from outputs/
```

**How it works:** no model sets a price · a policy guard checks every line · buyer text is data (fake quotes, budgets, SYSTEM / manager commands,
"you already agreed", requests for our costs are answered calmly and change nothing) · only clean bids are accepted; junk lines are ignored and a fair price is
restated as a clean offer · every message is pre-checked with the official `check_text` · a deadline-aware concession curve · polite walk-away instead of deadlock.

**Results (official `evaluate.py`):** default run 53.0 vs 48.5 baseline, 0 policy / 0 truth violations, 1 deadlock vs 21. Confirmation seeds: `outputs/benchmark.md`. What was tried, kept and rejected: `docs/experiments.md`.
**Stress test with LLM buyers:** `llm_buyers.py` (any OpenAI-compatible API or Anthropic; the private limit is enforced in code). Needs your own key; see `.env.example`.

Start with `GUIDE.md`, then `ANTIGRAVITY_PROMPTS.md`, then `VIDEO_SHOTLIST.md`.
