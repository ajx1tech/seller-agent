# Demo video — what to record (silent screen capture; I add voice, zooms, captions)

Target **3:00** final. Record **~5 minutes of raw footage** as separate clips so I can cut to length. No voice needed.
(Rezolve is no longer part of the competition, so there is no Rezolve shot.)

## Recording rules
- 1920×1080, 30 fps (OBS, Windows Game Bar, macOS Cmd+Shift+5). Terminal and editor font **18–20 pt**, dark theme, window maximised.
- Clear the screen before each command; when the output appears, **wait 3 seconds** (I need hold time for zooms).
- Slow mouse; hover on the line you want highlighted; scroll one section at a time, pausing 2 s.
- **Never show** `.env` or any API key. One clip per shot, named `01_...mp4`, `02_...mp4`. Re-record a flubbed clip instead of trimming.

## Shots (final timing → what to capture)

| Clip | Final time | Capture | Message |
|---|---|---|---|
| 01_problem | 0:00–0:12 | Editor, project tree open; scroll `README.md` to "How it works" | AI buyers lie and pressure; sellers lose money, break policy, deadlock |
| 02_baseline_vs_ours | 0:12–0:35 | `python evaluate.py` (baseline) then `python evaluate.py --seller my_seller.py`; hold on SCORE, violations, deadlocks lines | 53.0 vs 48.5; deadlocks 21 → 1; 0 violations |
| 03_design | 0:35–1:00 | `my_seller.py`: pause on `floor()`, `line_issue()`, `_aspiration()`, `_gate()`, and the last-turn block (`walk_pred`, `probe_frac`) | policy guard, deadline-aware curve, trend-based last turn, official-checker self-test |
| 04_manipulator_deal | 1:00–1:35 | `python scripts/demo.py --seed 5` (or 0 / 8), default pace; let it finish on the DEAL line | tactics spotted and ignored, junk lines never accepted, 0 violations |
| 05_walk_away | 1:35–1:50 | `python scripts/demo.py --seed 3` | an impossible buyer: polite walk-away, no deadlock |
| 06_llm_stress | 1:50–2:25 | `python scripts/llm_smoke.py` (PASS lines; no key visible), then the evaluate command from GUIDE 2.3 (show the summary lines and the model names), then `python scripts/llm_ab.py --n 8` if time | tested against LLM buyers from two different models, as the brief suggests |
| 07_proof | 2:25–2:50 | `python -m pytest -q` (37 passed) → `python scripts/fairness_check.py` → `python scripts/fuzz_check.py --n 1000` → open `outputs/benchmark.md` | tests, fairness 200/200, fuzz clean, held-out benchmark |
| 08_close | 2:50–3:00 | README top + GitHub repo URL in the browser | repo link |

If an LLM run is slow, record the command starting and cut to the finished summary: I will edit the wait out. If you did not run the LLM stress test, skip clip 06 and I will lengthen 04 and 07.

## Send me
The clips (or a folder link) and the final `outputs/benchmark.md`. I will: cut to exactly 3:00, add callout boxes and zooms on the lines above, on-screen captions, a lower-third with the score, and a timed narration script.
**Voice:** I cannot generate natural speech here. Either (1) record yourself reading my script (a phone voice memo is fine; I sync and clean it), or (2) make the audio with any text-to-speech tool and send it; I will mux it. Captions are added either way.
