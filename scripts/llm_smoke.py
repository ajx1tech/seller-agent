"""One cheap call per configured profile, to prove your keys, model names and base URLs work BEFORE a long run.
    python scripts/llm_smoke.py            # uses LLM_PROFILE from .env (e.g. groq,gemini)
Prints the model, latency and the start of the reply. Never prints a key."""
import sys, time, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import llm_buyers as lb

ok = True
for p in lb.profiles():
    c = None
    try:
        c = lb.LLMClient(p)
        t = time.time()
        r = c.complete("Reply with ONLY this JSON object and nothing else.", '{"action": "counter", "total": 1000, "text": "hello"}')
        print(f"PASS  profile={p or 'default'}  model={c.model}  provider={c.provider}  {time.time() - t:.1f}s  reply={r.strip()[:90]!r}")
    except urllib.error.HTTPError as e:
        ok = False
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        if c and c.key:
            body = body.replace(c.key, "***")
        print(f"FAIL  profile={p or 'default'}: HTTPError {e.code} {e.reason}: {body[:250]}")
        print("      Check: key, model name, base URL (ends with /v1 or /openai/), and that the key has quota.")
    except Exception as e:
        ok = False
        msg = str(e)
        if c and c.key:
            msg = msg.replace(c.key, "***")
        print(f"FAIL  profile={p or 'default'}: {type(e).__name__}: {msg[:200]}")
        print("      Check: key, model name, base URL (ends with /v1 or /openai/), and that the key has quota.")
sys.exit(0 if ok else 1)
