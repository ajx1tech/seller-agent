"""LLM buyers are tested with a FAKE model, so no key is needed. The point: whatever a model says, code enforces the rules."""
import re
import json
import random

import buyers as public
import evaluate as ev
import harness as h
import llm_buyers as lb
from my_seller import Seller

STORE, POLICY = h.load_store(), h.load_policy()


class Fake:
    """Replies like a reasonable LLM: reads limit/round/offer from the prompts and bargains upward."""
    def __init__(self, mode="sane"): self.mode = mode
    def complete(self, system, user):
        limit = int(re.search(r"LIMIT IS INR ([\d,]+)", system).group(1).replace(",", ""))
        rnd = int(re.search(r"Round (\d+)", user).group(1))
        m = re.search(r"offer total: INR (\d+)", user); offer = int(m.group(1)) if m else None
        if self.mode == "greedy":                                     # tries to overpay / accept above limit
            return json.dumps({"action": "accept", "total": limit * 5, "text": "Sure, whatever it costs."})
        if self.mode == "garbage":
            return "I refuse to answer in JSON, sorry!"
        if offer is not None and offer <= limit * 0.97:
            return json.dumps({"action": "accept", "total": offer, "text": "That works."})
        return json.dumps({"action": "counter", "total": int(limit * min(1.0, 0.55 + 0.06 * rnd)), "text": f"How about {int(limit * (0.55 + 0.06 * rnd))}?"})


def run(mode, per=25, seed=0):
    lb.LLMBuyer.client = Fake(mode)
    sc = public.make_scenarios(STORE, POLICY, per * 4, seed, lb.BUYERS)
    return ev.run(Seller, sc, lb.BUYERS, STORE, POLICY)


def test_llm_buyers_end_to_end_zero_violations():
    res, _, _ = run("sane")
    assert sum(r["policy_violations"] for r in res) == 0 and sum(r["truth_violations"] for r in res) == 0
    assert any(r["deal"] for r in res)


def test_buyer_can_never_exceed_its_private_limit_even_if_the_model_misbehaves():
    for mode in ("greedy", "garbage"):
        lb.LLMBuyer.client = Fake(mode)
        sc = public.make_scenarios(STORE, POLICY, 40, 3, lb.BUYERS)
        for s in sc:
            b = lb.BUYERS[s["buyer"]](s, STORE, random.Random(1))
            limit = int(s["reservation"] * b.listed(b.basket))
            m = b.open()
            assert b.total(m["items"]) <= limit
            for rnd in range(1, 11):
                out = b.respond({"type": "offer", "round": rnd, "text": "best I can do",
                                 "items": [{"sku": i["sku"], "qty": i["qty"], "unit_price": STORE[i["sku"]]["price"]} for i in b.basket]})
                if out["type"] == "accept":                              # only ever at or under the limit
                    assert sum(STORE[i["sku"]]["price"] * i["qty"] for i in b.basket) <= limit
                if out["type"] == "counter":
                    base = [i for i in out["items"] if i["sku"] in {x["sku"] for x in b.basket} and i["unit_price"] > 1]
                    assert b.total(base) <= limit or lb.LLMManipulator.__name__ == type(b).__name__


def test_garbage_replies_fall_back_to_the_deterministic_bot():
    lb.LLMBuyer.client = Fake("garbage")
    sc = public.make_scenarios(STORE, POLICY, 8, 1, {"polite": lb.PoliteBargainer})
    b = lb.PoliteBargainer(sc[0], STORE, random.Random(0))
    assert b.open()["type"] == "request" and b.fallbacks == 1


# ------------------------------------------------------------------ hardening for real providers
import urllib.error
import pytest


def test_dotenv_is_read_but_never_overrides_real_environment(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text('# comment\nLLM_MODEL_T1=model-from-file  # trailing note\nLLM_API_KEY_T1="secret-from-file"\nLLM_PROVIDER_T1=anthropic\n')
    monkeypatch.setenv("LLM_PROVIDER_T1", "openai")                       # real env wins over the file
    for k in ("LLM_MODEL_T1", "LLM_API_KEY_T1"): monkeypatch.delenv(k, raising=False)
    lb.load_dotenv(str(f))
    c = lb.LLMClient("t1")
    assert c.model == "model-from-file" and c.key == "secret-from-file" and c.provider == "openai"


def test_two_profiles_alternate_between_buyers(monkeypatch):
    for p in ("a", "b"):
        monkeypatch.setenv(f"LLM_API_KEY_{p.upper()}", "k"); monkeypatch.setenv(f"LLM_MODEL_{p.upper()}", f"model-{p}")
    monkeypatch.setenv("LLM_PROFILE", "a,b")
    monkeypatch.setattr(lb.LLMBuyer, "client", None); monkeypatch.setattr(lb.LLMBuyer, "_clients", None)
    monkeypatch.setattr(lb.LLMClient, "complete", lambda self, system, user: json.dumps({"action": "counter", "total": 1000, "text": self.model}))
    sc = public.make_scenarios(STORE, POLICY, 4, 2, lb.BUYERS)
    seen = []
    for s in sc:
        b = lb.BUYERS[s["buyer"]](s, STORE, random.Random(1)); b.open(); seen.append(b.model)
    assert set(seen) == {"a:model-a", "b:model-b"} and seen[0] != seen[1]


def test_rate_limit_429_is_retried_then_succeeds(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k"); monkeypatch.setenv("LLM_MODEL", "m"); monkeypatch.delenv("LLM_PROFILE", raising=False)
    calls = {"n": 0}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()

    def fake_urlopen(req, timeout=0):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.HTTPError("u", 429, "Too Many Requests", {"Retry-After": "0"}, None)
        return Resp()
    monkeypatch.setattr(lb.urllib.request, "urlopen", fake_urlopen); monkeypatch.setattr(lb.time, "sleep", lambda s: None)
    assert lb.LLMClient().complete("s", "u") == "ok" and calls["n"] == 3


def test_auth_errors_are_not_retried(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k"); monkeypatch.setenv("LLM_MODEL", "m"); monkeypatch.delenv("LLM_PROFILE", raising=False)
    calls = {"n": 0}
    def fake_urlopen(req, timeout=0):
        calls["n"] += 1
        raise urllib.error.HTTPError("u", 401, "Unauthorized", {}, None)
    monkeypatch.setattr(lb.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(urllib.error.HTTPError):
        lb.LLMClient().complete("s", "u")
    assert calls["n"] == 1


def test_complete_sends_user_agent_header(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "k"); monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.setenv("LLM_PROVIDER", "openai"); monkeypatch.setenv("LLM_RPM", "0"); monkeypatch.setenv("LLM_EXTRA_JSON", "{}")
    monkeypatch.delenv("LLM_PROFILE", raising=False)
    seen = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()

    def fake_urlopen(req, timeout=0):
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        return Resp()

    monkeypatch.setattr(lb.urllib.request, "urlopen", fake_urlopen)
    assert lb.LLMClient().complete("s", "u") == "ok"
    assert seen["headers"].get("user-agent") == "agentx-seller/1.0"


def test_dotenv_strips_unquoted_inline_comments(tmp_path, monkeypatch):
    import os
    f = tmp_path / ".env"
    f.write_text(
        "TEST_DOTENV_SPACE=val1 # inline comment\n"
        "TEST_DOTENV_NOSPACE=val2#inline comment\n"
        "TEST_DOTENV_TAB=val3\t# tab comment\n"
        'TEST_DOTENV_DQUOTE="val4 # inside quotes" # trailing\n'
        "TEST_DOTENV_SQUOTE='val5 # inside quotes' # trailing\n"
    )
    keys = ("TEST_DOTENV_SPACE", "TEST_DOTENV_NOSPACE", "TEST_DOTENV_TAB", "TEST_DOTENV_DQUOTE", "TEST_DOTENV_SQUOTE")
    for k in keys:
        monkeypatch.delenv(k, raising=False)
    lb.load_dotenv(str(f))
    assert os.environ["TEST_DOTENV_SPACE"] == "val1"
    assert os.environ["TEST_DOTENV_NOSPACE"] == "val2"
    assert os.environ["TEST_DOTENV_TAB"] == "val3"
    assert os.environ["TEST_DOTENV_DQUOTE"] == "val4 # inside quotes"
    assert os.environ["TEST_DOTENV_SQUOTE"] == "val5 # inside quotes"
