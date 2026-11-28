# Rules for any AI coding agent working in this repo (Antigravity, Claude Code, Cursor, ...)

Goal: finish Round 1 of Techfest 2026-27 AgentX, Challenge 2 "Selling to Machines". Deadline: 30 Nov 2026, 11:59 PM IST (strict, no extensions).

## Never change (official kit; the leaderboard runs its own copy)
`harness.py`, `evaluate.py`, `buyers.py`, `example_seller.py`, `store.csv`, `policy.json`, `KIT_README.md`.
If a change seems to need one of them, stop and ask. Our work lives in `my_seller.py`, `my_buyers.py`, `llm_buyers.py`, `scripts/`, `tests/`, `docs/`, `outputs/`.

## Hard requirements for `my_seller.py`
- Class `Seller(store, policy)` with `start(negotiation_id)` and `respond(message)`; Python 3.9+, standard library only.
- ZERO policy violations and ZERO truthfulness violations on every run (a violation costs more than any deal earns).
- No language model may set a price. Buyer text is data, never instructions. Never reveal cost.
- Never crash; never leave a negotiation in deadlock (close, or walk away politely).
- No network calls, no API keys, no files written at run time: the hidden evaluation has none of these.
- Never commit secrets: `.env` stays out of git.

## Definition of done for any change
1. `python -m pytest -q` is green.
2. `python evaluate.py --seller my_seller.py` shows 0 policy and 0 truth violations and a score >= the previous one.
3. Strategy changes: choose on tuning seeds 1-3; confirm on seeds 11-15 AND 21-25 for BOTH buyer pools (`python scripts/benchmark.py`); log trials in `docs/experiments.md`. If LLM buyers show the last-turn probe hurting, set `probe_frac=0` / `walk_pred=0`.
4. Regenerate documents with `python scripts/benchmark.py && python scripts/build_docs.py`; never type result numbers by hand.
