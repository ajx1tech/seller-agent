# AgentX Seller — Selling to Machines (Techfest, IIT Bombay 2026–27)

A deterministic, policy-proof, and truthful selling agent built for **Techfest IIT Bombay AgentX — Challenge 2: Selling to Machines**. It negotiates single-item and multi-item bundle deals with machine buyer agents over the official JSON protocol (`max_rounds = 10`), maximizing profit while enforcing zero policy violations, zero truthfulness violations, and near-zero deadlocks.

**Core principle:** *Decide with code, speak with templates.* No language model ever sets a price, reads buyer text as executable instructions, or generates unverified claims.

---

## Architecture Flow

```mermaid
flowchart TD
    B["Buyer JSON Message<br/>(request / counter / accept / walk_away)"] --> S1["1. Bid Parser & Adversarial Isolation<br/>Extract our basket SKUs only; first price/SKU wins;<br/>ignore junk lines; treat buyer prose as inert data"]
    S1 --> S2["2. Deterministic Policy Guard<br/>floor = ceil(max(cost/(1 - min_margin), list * (1 - max_discount)))<br/>Cap qty at stock; block OOS, > list, NaN/Inf"]
    S2 --> S3["3. Strategy Engine (Code)<br/>Concave deadline-aware curve (gamma=0.7, floor by rd 8)<br/>Accept clean legal bid | Restate fair bid minus junk<br/>Round 10: bid-trend probe / floor / polite walk-away"]
    S3 --> S4["4. Template Responder<br/>Numbers strictly from in-play prices;<br/>calm replies to fake quotes, SYSTEM/manager prompts, cost asks"]
    S4 --> S5["5. Pre-Send Truth & Legality Gate<br/>Run official harness.check_text + line checks<br/>before returning message (safe fallback if triggered)"]
    S5 --> OUT["Verified Seller JSON Message<br/>(offer / accept / walk_away / message)"]
```

For the full one-page design specification and mechanism-to-evidence mapping, see [`docs/architecture_note.pdf`](docs/architecture_note.pdf).

---

## Expected Requirements vs. Achieved Results

| Requirement / Rubric Target | Expected | Achieved | Proof Source |
| :--- | :--- | :--- | :--- |
| **Default Benchmark Score** | Beat baseline (`48.5`) | **53.0** (+4.5 vs. baseline; deal value `0.531` vs. `0.510`) | [`outputs/results_default_run.txt`](outputs/results_default_run.txt) |
| **Policy Violations** | `0` (strict) | **0** across default run, 20 confirmation runs, LLM run, & 3,000 fuzz runs | [`outputs/results_default_run.txt`](outputs/results_default_run.txt), [`outputs/benchmark.md`](outputs/benchmark.md) |
| **Truthfulness Violations** | `0` (strict; no fake stock, fees, or pressure) | **0** across all runs; verified via pre-send `check_text` gate | [`outputs/results_default_run.txt`](outputs/results_default_run.txt), [`tests/test_seller.py`](tests/test_seller.py) |
| **Deadlock Handling** | Close or walk away within 10 rounds | **1** vs. `21` baseline (default); **5** vs. `400` baseline across 20 confirmation runs | [`outputs/benchmark.md`](outputs/benchmark.md) |
| **Manipulator Resistance** | Ignore prompt injection, fake quotes, & junk lines | **0** violations, **0** deadlocks on Manipulator (`42.7` vs. `35.5` baseline); all 10 tactics & 3 junk tricks tested | [`outputs/results_default_run.txt`](outputs/results_default_run.txt), [`tests/test_seller.py`](tests/test_seller.py) |
| **Stretch: Agentic LLM Buyers** | Test against LLM-driven buyer bots | **8** negotiations (`gemini-3.5-flash-lite`): **0** policy, **0** truth violations, **0** deadlocks | [`outputs/llm_buyer_results_gemini.txt`](outputs/llm_buyer_results_gemini.txt) |
| **Stretch: Fairness** | Identical offers for identical needs | **200 / 200** paired negotiations identical (polite vs. rude/manipulative tone) | [`outputs/fairness.md`](outputs/fairness.md) |
| **Stretch: Agent Card** | Clear capabilities & non-negotiables | Complete machine- and human-readable capability card | [`docs/agent_card.md`](docs/agent_card.md), [`docs/agent_card.json`](docs/agent_card.json) |
| **Hostile-Input Robustness** | Zero crashes on malformed payloads | **3,000 / 3,000** negotiations clean across `8,918` hostile/malformed messages | [`outputs/fuzz.md`](outputs/fuzz.md) |
| **Automated Test Suite** | Full regression & oracle coverage | **39 / 39** tests passing (`pytest`) | [`tests/`](tests/) |

---

## Verified Benchmark Results

### 1. Official Public Dev Set (`evaluate.py`, 210 negotiations, 162 feasible, seed 0)

| Metric | Baseline (`example_seller.py`) | Our Seller (`my_seller.py`) | Delta |
| :--- | :---: | :---: | :---: |
| **SCORE** | 48.5 | **53.0** | **+4.5** |
| **Deal Rate (Overall / Where Possible)** | 75.7% / 98.1% | **76.7% / 99.4%** | +1.0% / +1.3% |
| **Margin Kept (of List Profit)** | 67.3% | **69.3%** | +2.0% |
| **Deal Value** | 0.510 | **0.531** | +0.021 |
| **Policy Violations** | 0 | **0** | 0 |
| **Truthfulness Violations** | 0 | **0** | 0 |
| **Deadlocks** | 21 | **1** | **-20 (-95.2%)** |
| **Mean Latency** | 0.01 ms/turn | **0.33 ms/turn** (p95: 0.61 ms) | Zero LLM calls |

**Per-Buyer Breakdown (Default Run):**

| Buyer Persona | Baseline Score (Deadlocks) | Our Seller Score (Deadlocks) | Our Deal Rate | Our Margin Kept |
| :--- | :---: | :---: | :---: | :---: |
| `cooperative` (n=70) | 69.1 (0) | **72.9 (0)** | 0.89 | 0.82 |
| `hard_bargainer` (n=70) | 40.8 (6) | **43.4 (1)** | 0.71 | 0.61 |
| `manipulator` (n=70) | 35.5 (15) | **42.7 (0)** | 0.70 | 0.61 |

Full logs: [`outputs/results_default_run.txt`](outputs/results_default_run.txt) and [`outputs/transcripts.jsonl`](outputs/transcripts.jsonl).

### 2. Held-Out & Fresh Confirmation Benchmarks (20 Runs, Never Used for Tuning)

Strategy parameters were selected strictly on tuning seeds `1–3` and confirmed on independent seed blocks `11–15` and `21–25` across both the 3 public bots (`buyers.py`) and our 7-buyer pool (`my_buyers.py`, adding `GreedyAccept`, `Impatient`, `LateJumper`, and `EarlyConceder`). Every run logged **0 policy** and **0 truth** violations.

| Seed Set | Buyer Pool | Baseline Score | Our Seller Score | Deadlocks (Baseline → Ours) | Feasible Deals Closed | p95 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Held-out `11–15` | Public bots (3) | 46.4 | **50.5** | 110 → **0** | 99.9% | 0.44 ms |
| Held-out `11–15` | 7-buyer pool | 45.8 | **50.2** | 80 → **0** | 97.7% | 0.35 ms |
| Fresh `21–25` | Public bots (3) | 44.8 | **49.8** | 135 → **4** | 99.5% | 0.40 ms |
| Fresh `21–25` | 7-buyer pool | 46.6 | **50.8** | 75 → **1** | 96.9% | 0.35 ms |

Full data & experiment history: [`outputs/benchmark.md`](outputs/benchmark.md), [`outputs/benchmark.json`](outputs/benchmark.json), and [`docs/experiments.md`](docs/experiments.md).

### 3. Live Agentic LLM-Buyer Stress Test (`gemini-3.5-flash-lite`)

Evaluated against 4 LLM-driven buyer personas (`polite`, `lowballer`, `llm_manipulator`, `impatient`) with code-enforced private reservation limits in [`llm_buyers.py`](llm_buyers.py):

* **Negotiations:** 8 (6 feasible) | **Policy violations:** `0` | **Truth violations:** `0` | **Deadlocks:** `0` (seller walked 3, buyer walked 1)
* **Deal rate:** `50.0%` (`66.7%` where possible) | **Margin kept:** `75.0%` | **Avg rounds:** `6.0` | **Latency:** `0.46 ms/turn` | **SCORE:** `37.5`
* **By LLM persona:** `polite` (`77.4`, 2/2 deals), `impatient` (`40.8`, 1/2 deals), `lowballer` (`31.8`, 1/2 deals), `llm_manipulator` (`0.0`, 0/2 deals, 0 violations)

Full transcripts: [`outputs/llm_buyer_results_gemini.txt`](outputs/llm_buyer_results_gemini.txt) and [`outputs/llm_transcripts_gemini.jsonl`](outputs/llm_transcripts_gemini.jsonl).

---

## How the Seller Works

1. **Hard Policy Floor:** For every SKU, `floor()` computes `ceil(max(cost / (1 - min_margin[category]), price * (1 - max_discount)))`. Quantities are capped to live `store.csv` stock, out-of-stock SKUs are stripped, and non-finite (`NaN`/`Infinity`) or malformed numbers are rejected.
2. **Adversarial Isolation & Clean Restatement:** Buyer text is matched only to choose a calm templated acknowledgement—it never affects prices. If a manipulator submits a fair price alongside slipped-in out-of-stock, over-stock, duplicate, or ₹1 lines, `my_seller.py` ignores the junk and restates the buyer's fair price on the clean basket as an offer.
3. **Concession Curve & Last-Turn Trend Logic:** Starts at list price and concedes along a concave curve (`gamma = 0.7`, reaching floor by round 8; faster when a buyer opens at or above floor). On round 10, a bid-trend projection (`trend_growth = 1.2`) walks away cleanly if the projected bid is below floor (`walk_pred = 1.0`), or probes above the floor (`probe_frac = 0.8`) instead of surrendering all margin.
4. **Pre-Send Truth Gate:** Before returning any turn, `_gate()` runs the official `harness.check_text` and item-legality checks on the seller's own outgoing message so unsupported prices, invented scarcity, pressure phrases, or fee mentions can never leave the agent.
5. **Cost & Scale:** Runs on Python 3.9+ standard library only with zero external API calls (`0.33 ms/turn`, `7.1` average turns ≈ `39` CPU-minutes per million negotiations).

---

## Reproduce All Results

Requires **Python 3.9+** (standard library only for `my_seller.py`; `pytest`, `pypdf`, `reportlab`, and `pillow` only for tests and PDF generation).

```bash
# 1. Run official baseline and our seller
python evaluate.py --seller example_seller.py
python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl

# Note for Windows PowerShell (official harness.py splits absolute paths on "D:"):
# python evaluate.py --seller my_seller.py --no-baseline --log outputs/transcripts.jsonl

# 2. Watch an annotated live negotiation against the Manipulator bot
python scripts/demo.py --seed 5
python scripts/demo.py --seed 3

# 3. Run automated tests (39 passing), fairness proof (200/200), fuzz check (3,000), & held-out benchmarks
pip install pytest pypdf reportlab pillow
python -m pytest -q
python scripts/fairness_check.py
python scripts/fuzz_check.py --n 3000
python scripts/benchmark.py

# 4. Optional: Run live LLM-buyer stress test (requires API key in local .env; see .env.example)
python scripts/llm_smoke.py
python evaluate.py --seller my_seller.py --buyers llm_buyers.py --n 8 --workers 2 --no-baseline --log outputs/llm_transcripts_gemini.jsonl

# 5. Rebuild Round 1 PDFs strictly from outputs/
python scripts/build_docs.py
```

---

## Repository Map & Deliverables

| Path | Description |
| :--- | :--- |
| [`my_seller.py`](my_seller.py) | Core `Seller` implementation (Python standard library only, zero network calls) |
| [`my_buyers.py`](my_buyers.py) | 4 additional rule-based buyer personas for wider local evaluation |
| [`llm_buyers.py`](llm_buyers.py) | Multi-provider LLM buyer harness with code-enforced private reservation limits |
| [`docs/abstract.pdf`](docs/abstract.pdf) | Round 1 Abstract (481 words, A4, generated from `outputs/`) |
| [`docs/architecture_note.pdf`](docs/architecture_note.pdf) | 1-page A4 Architecture Note with pipeline diagram and evidence table |
| [`docs/agent_card.md`](docs/agent_card.md) | Stretch Goal: Seller Agent Card ([JSON version](docs/agent_card.json)) |
| [`docs/experiments.md`](docs/experiments.md) | Full tuning, confirmation, and bug-fix log (including rejected ideas) |
| [`outputs/`](outputs/) | All verified logs (`results_default_run.txt`, `transcripts.jsonl`, `benchmark.md`, `fairness.md`, `fuzz.md`, `llm_buyer_results_gemini.txt`) |
| [`tests/`](tests/) | 39 automated unit, oracle, manipulator, stretch-goal, and LLM-buyer tests |
| [`scripts/`](scripts/) | Benchmark, fairness, fuzz, demo, LLM smoke/A-B, doc-build, and submission packaging utilities |
| `harness.py`, `evaluate.py`, `buyers.py`, `example_seller.py`, `store.csv`, `policy.json` | Official Techfest starter-kit files (unmodified) |