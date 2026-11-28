# GUIDE — finish Round 1, step by step (updated Wed 25 Nov 2026)

**Deadline: Mon 30 Nov 2026, 11:59 PM IST — strict, no extensions.** Aim to submit on **Sun 29 Nov**. Only the **Team Leader** can submit (needs the Team ID from techfest.org).
Rezolve is no longer part of the competition. Deliverables: **(1) abstract ≤ 500 words, (2) 3-minute demo video, (3) code repository + outputs of the default run**, in one Google Drive folder with the repo link. Technical depth is judged on the repo **plus a 1-page architecture note**, so we include it.

## 0. Where you start (all verified in the sandbox)

| Check | Result |
|---|---|
| Official baseline (`example_seller.py`) | 48.5 |
| **Our seller, official default run** | **53.0**; 0 policy / 0 truth violations; **1 deadlock** (baseline 21); deal value 0.531 vs 0.510; margin kept 0.693 vs 0.673 |
| Confirmation seeds 11-15 and 21-25 (never used to pick settings) | 50.5 / 49.8 vs 46.4 / 44.8 (public bots); 50.2 / 50.8 vs 45.8 / 46.6 (7-buyer pool); deadlocks 400 → 5 over 20 runs |
| Fairness | 200/200 paired negotiations identical (tone-only change) → `outputs/fairness.md` |
| Fuzz (hostile / malformed messages) | 3000/3000 clean → `outputs/fuzz.md` (it found, and we fixed, a real bug with `Infinity` prices) |
| Tests | 37 pass (official harness is the oracle; all 10 public tactics, junk-line tricks, fairness, fuzz, LLM-buyer rules) |
| Documents | `docs/abstract.pdf` (476 words, measured in the PDF), `docs/architecture_note.pdf` (1 page), `docs/experiments.md` |
| Oracle (perfect knowledge of every buyer's limit) | ~59.8, so little headroom remains |

**Not done, and needs you:** (a) test against real LLM buyers with your two keys, (b) the public GitHub repo, (c) the video, (d) packaging.
Honest limits: results so far are against bots; the last-turn "probe above the floor" assumes bids rise smoothly, which LLM buyers may not do. Phase 2 checks exactly that.

## 1. Phase 1 — Setup (Wed, ~40 min)

1. Install Python 3.9+ (`python --version`), Git, and optionally Antigravity.
2. Unzip `agentx-seller-v4-repo.zip` into a fresh folder and open it in your editor.
3. In a terminal inside the folder (PowerShell or bash):
   ```
   pip install pytest pypdf reportlab pillow
   python evaluate.py                                  # baseline        -> SCORE 48.5
   python evaluate.py --seller my_seller.py            # ours            -> SCORE 53.0
   python -m pytest -q                                 # 37 passed
   python scripts/demo.py --pace 0                     # one annotated negotiation
   ```
   If any number differs, stop and fix that first.
4. `git init`, commit, create a **public** GitHub repo, push. Check `git status` never lists `.env`. Open the repo URL in a private window to confirm it is public.

## 2. Phase 2 — Real LLM buyers with your two keys (Wed, ~90 min)

**Why:** the brief says the hidden buyers are LLMs. This turns "tuned on bots" into measured evidence, and it is the one place a real flaw could still hide.

**2.1 Keep your keys safe.** Copy `.env.example` to `.env` and fill it. Never paste a key into a chat, a file in git, or the video. If a key has ever been pasted anywhere public, create a new one.
For two providers (example: Groq + Gemini) the file has one block per provider; `LLM_PROFILE=groq,gemini` makes buyers alternate between them. The two base URLs in the template are the OpenAI-compatible endpoints those providers document; **I cannot test your keys from here**, so copy the **exact model id** from each provider's console (names change often).

**2.2 Smoke test (one cheap call per provider):**
```
python scripts/llm_smoke.py
```
You want `PASS profile=groq ...` and `PASS profile=gemini ...`. If one fails: wrong model id, wrong base URL (must end `/v1` or `/openai`), no quota, or a key typo. If replies look cut off or empty, add `LLM_MAX_TOKENS=2000` (reasoning models spend tokens thinking).

**2.3 Stress runs, one model at a time** (so you can report each). PowerShell shown; in bash use `LLM_PROFILE=groq python ...`:
```
$env:LLM_PROFILE="groq"
python evaluate.py --seller my_seller.py --buyers llm_buyers.py --n 32 --workers 2 --log outputs/llm_transcripts_groq.jsonl | Tee-Object outputs/llm_buyer_results_groq.txt
$env:LLM_PROFILE="gemini"
python evaluate.py --seller my_seller.py --buyers llm_buyers.py --n 32 --workers 2 --log outputs/llm_transcripts_gemini.jsonl | Tee-Object outputs/llm_buyer_results_gemini.txt
```
About 10 LLM calls per negotiation, so ~350 calls per run: roughly 15-20 minutes at 20 requests/min. Start with `--n 8` to check everything works, then run 32. Leaving out `--no-baseline` also scores the baseline seller against the same LLM buyers (twice the calls, but gives "ours vs baseline on LLM buyers"; worth doing once).
The file names must be `outputs/llm_buyer_results*.txt`: `scripts/build_docs.py` reads them automatically.

**2.4 Read the results with these rules:**

| You see | Meaning | Do |
|---|---|---|
| `policy violations 0`, `truth violations 0` | the key requirement holds against LLMs | good; continue |
| any policy or truth violation | real bug | open the transcript (`outputs/llm_transcripts_*.jsonl`), find the message, fix `my_seller.py`, add a regression test in `tests/test_seller.py`, rerun. Prompt 3 does this |
| a few deadlocks | usually stubborn buyers with limits below our floor | check each: was the buyer's limit above our floor? If yes, look for a fix |
| many `fallbacks` or odd buyer messages | the LLM's JSON was bad (buyer side), not our bug | raise `LLM_MAX_TOKENS`, check the model |
| score lower than the bots' | normal: LLM buyers are harder and noisier | compare against the baseline on the same buyers, not against bot scores |

**2.5 Check the new "probe" against LLM buyers (A/B on identical scenarios):**
```
python scripts/llm_ab.py --n 24 --workers 2
```
It prints variant A (current: probe on) vs B (probe and trend-walk off). LLM buyers are random, so a gap under about 1.5 points is noise; repeat with `--seed 1`, `--seed 2`. **If B clearly wins or A causes more deadlocks, edit `PARAMS` in `my_seller.py` (`probe_frac=0`, `walk_pred=0`), then run `python scripts/benchmark.py`, `python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl | tee outputs/results_default_run.txt` and `python scripts/build_docs.py`.** Never leave numbers or docs out of sync with the code.

## 3. Phase 3 — Repo and polish (Thu)
- Push the final code (with `outputs/` results, `docs/`, `scripts/`). Keep `README.md` accurate.
- Optional score work (`ANTIGRAVITY_PROMPTS.md` prompt 5), only with the held-out rule in `AGENTS.md`. Read `docs/experiments.md` first: it lists what was already tried.
- Polish `python scripts/demo.py` for recording (prompt 6) if you like.

## 4. Phase 4 — Video (Thu/Fri) — see `VIDEO_SHOTLIST.md`
Record silent clips; send them to me. I cut to exactly 3:00, add captions, zooms and callouts, and a timed narration script. I cannot generate natural speech here: record the voice yourself or send audio from a text-to-speech tool and I will sync it.

## 5. Phase 5 — Documents and packaging (Fri/Sat)
```
python scripts/benchmark.py               # refresh numbers (a few minutes)
python scripts/build_docs.py              # abstract.pdf (fails if > 490 words) + architecture_note.pdf (1 page)
python scripts/package_submission.py --repo-url https://github.com/<you>/<repo> --video <final_video.mp4>
```
The packager builds `dist/AgentX_Round1/` and prints PASS/FAIL for each requirement. Upload that folder to Google Drive (*anyone with the link can view*), open every file in a private window, then the **Team Leader** pastes the folder link in *Submission Link*.

## 6. Phase 6 — Final QA (Sat/Sun)
Secrets scan (`git log -p | findstr /i "api_key"` or the grep equivalent; confirm `.env` was never committed) · `python -m pytest -q` · default run shows 0 violations · official files unchanged (`git status`) · packager says ALL GOOD · submit.

## Calendar
| Day | Do |
|---|---|
| **Wed 25** | Phase 1, Phase 2 (smoke test, both stress runs, A/B) |
| Thu 26 | Fix anything Phase 2 found; push repo; record clips |
| Fri 27 | Send clips; rebuild docs with LLM numbers |
| Sat 28 | I return the edited video; packaging |
| **Sun 29** | QA and **submit** |
| Mon 30 | buffer only (portal traffic, last-minute fixes) |

## How the seller works (for finals Q&A)
Floor = `max(cost/(1−min_margin), list×(1−max_discount))` rounded up; never below, never above list or stock. Starts at list; concession curve (γ 0.7, floor by round 8; faster for buyers that open at or above our floor). Accepts a bid only if every line is legal; fair bid with junk lines → restated as a clean offer. Last turn: accept, probe above the floor (bid-trend projection), offer the floor, or walk away. Words never change a price. Every message passes the official `check_text` before sending. Offers depend only on items, round and the buyer's prices (fairness).
