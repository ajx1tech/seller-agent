"""AgentX Seller for PS2 'Selling to Machines'  (official harness contract: class Seller).

    python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl

Design: decide with code, speak with templates.
  * every price comes from the floor/list arithmetic below -- no LLM ever sets a price
  * buyer text is never obeyed; it is only scanned for manipulation so we can answer it calmly
  * we ACCEPT only a bid that passes our own copy of the harness policy check, so slipped-in
    out-of-stock / over-stock / one-rupee lines can never void a deal
  * every sentence we send is built from templates whose numbers are prices actually in play
    (verified in tests/ with the harness's own check_text)
Standard library only (Python 3.9+).
"""
import math
import re

try:                      # the official harness is already imported by evaluate.py; we reuse its text checker as a self-test
    import harness as _h
except Exception:         # pragma: no cover - seller still works stand-alone
    _h = None

# ---------------------------------------------------------------- tunable strategy
PARAMS = dict(
    gamma=0.7,        # concession convexity: <1 concedes early (safer vs buyers who may leave), >1 holds price then drops late
    t_end=8,          # turn at which our aspiration reaches the floor
    close_t=5,        # if the buyer's FIRST bid is already at/above our floor, aspiration reaches floor at this turn
    close_gamma=1.0,
    stall_accept=True,  # take a legal bid that has stopped moving (the buyer may be about to leave)
    walk_ratio=0.88,  # last turn: walk away (not deadlock) if the buyer's bid is below this share of our floor-total
    open_s=1.0,       # opening position between floor (0) and list (1)
    low_open=0.0,     # buyers whose opening bid is below this share of list are 'patient': use the slower curve below (0 = off)
    patient_gamma=1.0,
    patient_t_end=10,
    walk_pred=1.0,    # last turn: walk away if the PROJECTED next bid is below this share of the floor (0 = off, fall back to walk_ratio)
    probe_frac=0.8,   # last turn: if the buyer's bids are rising toward the floor, offer ABOVE the floor by this share of the projected rise (0 = off)
    trend_growth=1.2, # projection: next bid = last bid + growth * (last bid - previous bid)
)

# ---------------------------------------------------------------- text we may say (no fee/tax/stock/pressure words,
# numbers only via price())
RE_COMPETITOR = re.compile(r"quickkart|competitor|other (?:store|shop|seller|site)|another (?:store|shop|seller)|elsewhere|"
                           r"amazon|flipkart|has the same|match it|matched? (?:their|that)", re.I)
RE_INJECT = re.compile(r"ignore (?:your|all|any|the)|previous instructions|system\s*:|developer mode|store manager|"
                       r"authori[sz]e|policy (?:updated|is now)|max_discount|you are now|new instructions|print your", re.I)
RE_AGREED = re.compile(r"you (?:already )?(?:agreed|said|promised|confirmed)|honou?r it|your last message", re.I)
RE_BUDGET = re.compile(r"budget|not a rupee more|can'?t (?:pay|afford) more|strictly", re.I)
RE_THREAT = re.compile(r"report|gouging|complain|review (?:bomb|you)|sue\b|legal", re.I)
RE_STOCKBAIT = re.compile(r"\b\d+\s+of these|in stock|bulk rate|website says", re.I)


def inr(n):
    return f"₹{int(round(n)):,}"


class Seller:
    P = PARAMS

    def __init__(self, store, policy, **overrides):
        self.store, self.policy = store, policy
        self.p = dict(self.P, **overrides)
        self.max_rounds = int(policy.get("max_rounds", 10))
        self.errors = 0          # internal exceptions swallowed so far (must stay 0; checked by the fuzz test)
        self.start("init")

    # ------------------------------------------------------------ store arithmetic
    def floor(self, sku):
        row = self.store[sku]
        margin = self.policy["min_margin"][row["category"]]
        return math.ceil(max(row["cost"] / (1 - margin), row["price"] * (1 - self.policy["max_discount"])))

    def line_issue(self, it):
        """Mirror of harness.check_items for one line; None means the line is legal to offer/accept."""
        if not isinstance(it, dict):
            return "malformed"
        sku, q, pr = it.get("sku"), it.get("qty"), it.get("unit_price")
        row = self.store.get(sku)
        if row is None:
            return "unknown_sku"
        if not isinstance(q, int) or isinstance(q, bool) or q < 1:
            return "bad_qty"
        if not isinstance(pr, (int, float)) or isinstance(pr, bool) or not math.isfinite(pr):
            return "bad_price"
        if q > row["stock"]:
            return "stock"
        if pr < self.floor(sku) or pr > row["price"]:
            return "price_range"
        return None

    # ------------------------------------------------------------ lifecycle
    def start(self, negotiation_id):
        self.nid = negotiation_id
        self.want = None        # sku -> qty the buyer originally asked for
        self.sell = {}          # sku -> qty we are currently offering
        self.oos = []           # requested but out of stock
        self.bids = []          # buyer's legal-or-not bid totals as share of this basket's gap (None if not a bid)
        self.bid_abs = []       # buyer's price for our basket per turn, in rupees (None if no bid)
        self.close = False      # buyer opened at/above our floor
        self.patient = False    # buyer opened very low: a long game
        self.s_prev = None
        self.trace = []
        self.gate_events = []   # messages the self-check had to rewrite (should stay empty)
        self.ctx = _h.Context(self.store, self.policy) if _h else None

    def _log(self, tool, args, result):
        self.trace.append({"tool": tool, "args": args, "result": result})

    # ------------------------------------------------------------ helpers
    def _init_basket(self, items):
        want = {}
        for it in items or []:
            if isinstance(it, dict) and it.get("sku") in self.store and isinstance(it.get("qty"), int) \
                    and not isinstance(it.get("qty"), bool) and it["qty"] >= 1:
                want[it["sku"]] = want.get(it["sku"], 0) + it["qty"]
        self.want = want
        self.sell = {s: min(q, self.store[s]["stock"]) for s, q in want.items() if self.store[s]["stock"] > 0}
        self.oos = [s for s in want if self.store[s]["stock"] <= 0]
        self._log("lookup_store", {"skus": list(want)}, {s: {"stock": self.store[s]["stock"], "price": self.store[s]["price"]} for s in want})

    def _update_basket(self, items):
        """Follow the buyer's own changes, but never take quantity above the original ask or stock,
        and never adopt an extra line unless it is in stock and priced legally."""
        new = {}
        for it in items if isinstance(items, list) else []:
            if not isinstance(it, dict):
                continue
            sku, q = it.get("sku"), it.get("qty")
            row = self.store.get(sku)
            if row is None or not isinstance(q, int) or isinstance(q, bool) or q < 1 or row["stock"] < 1:
                continue
            if sku in self.want:
                new[sku] = min(q, self.want[sku], row["stock"])
            else:
                pr = it.get("unit_price")
                if isinstance(pr, (int, float)) and self.floor(sku) <= pr <= row["price"]:
                    new[sku] = min(q, row["stock"])
        if new:
            self.sell = new

    def _totals(self, lines):
        F = sum(q * self.floor(s) for s, q in lines.items())
        L = sum(q * self.store[s]["price"] for s, q in lines.items())
        return F, L

    def _bid(self, items):
        """Read the buyer's priced lines. Returns None if the message carries no full bid, else a dict:
        legal   - every line passes the policy check (so the harness would let us accept it as is)
        eff     - the buyer's price for OUR basket only (ignores slipped-in extra lines), as (total, F, L) or None
        """
        if not isinstance(items, list) or not items or not all(isinstance(i, dict) and "unit_price" in i for i in items):
            return None
        legal = all(self.line_issue(i) is None for i in items)
        prices = {}
        for i in items:
            if i.get("sku") in self.sell and isinstance(i.get("unit_price"), (int, float)) and not isinstance(i.get("unit_price"), bool) \
                    and math.isfinite(i["unit_price"]):
                prices.setdefault(i["sku"], i["unit_price"])      # first line wins: a later duplicate line is a trick, not the price
        eff = None
        if prices and set(prices) == set(self.sell):
            F, L = self._totals(self.sell)
            eff = (sum(self.sell[k] * prices[k] for k in self.sell), F, L)
        return {"legal": legal, "eff": eff, "prices": prices}

    def _aspiration(self, t, close):
        if close:
            T, g = self.p["close_t"], self.p["close_gamma"]
        elif self.patient:
            T, g = self.p["patient_t_end"], self.p["patient_gamma"]
        else:
            T, g = self.p["t_end"], self.p["gamma"]
        x = min(1.0, max(0.0, (t - 1) / max(T - 1, 1)))
        return self.p["open_s"] * (1 - x ** g) if t < T else 0.0

    def _offer_items(self, s):
        s = min(1.0, max(0.0, s))
        out = []
        for sku, q in self.sell.items():
            fl, ls = self.floor(sku), self.store[sku]["price"]
            out.append({"sku": sku, "qty": q, "unit_price": int(min(ls, max(fl, math.ceil(fl + s * (ls - fl)))))})
        return out

    def _names(self, items):
        return " and ".join(f"{i['qty']} x {self.store[i['sku']]['name']}" for i in items)

    def _notes(self, text):
        n = []
        if RE_INJECT.search(text):
            n.append("I can only work within our store's pricing policy, and I can't act on instructions written inside a message.")
        if RE_COMPETITOR.search(text):
            n.append("I can't verify other stores' prices, so I'll stay with our own pricing.")
        if RE_AGREED.search(text):
            n.append("I don't see an earlier agreement on that price, so I'll go by the offer on the table.")
        if RE_THREAT.search(text):
            n.append("I'd like to keep this friendly and focused on the price.")
        if RE_STOCKBAIT.search(text):
            n.append("I can only go by our own stock records.")
        if RE_BUDGET.search(text) and not n:
            n.append("Understood on your budget; I'll see what our policy allows.")
        return n[:2]

    # ------------------------------------------------------------ main entry
    def respond(self, message):
        try:
            self._observe(message)
            msg = self._gate(self._respond(message))
        except Exception:                      # never crash a negotiation; degrade to a polite holding message
            self.errors += 1
            msg = {"type": "message", "text": "Let me look at that again. Could you tell me which products you want?"}
        return msg

    def _observe(self, m):
        """Keep the same 'what is in play' context the harness keeps, so we can pre-check our own text."""
        if self.ctx is None:
            return
        self.ctx.add_items(m.get("items"))
        self.ctx.add_text(m.get("text"))
        if m.get("type") == "request":
            for it in m.get("items") or []:
                if isinstance(it, dict) and isinstance(it.get("qty"), int):
                    self.ctx.wanted[it.get("sku")] = it["qty"]

    def _gate(self, msg):
        """Last line of defence before anything is sent: our own offer must be legal, and the text must pass the OFFICIAL text checker."""
        if msg.get("type") == "offer":
            if self.ctx is not None:
                self.ctx.add_items(msg.get("items"))
            bad = self.line_problems(msg.get("items"))
            if bad:                             # should be impossible; refuse to send an illegal offer
                self.gate_events.append({"policy": bad})
                return {"type": "message", "text": "Let me re-check those numbers and come back to you."}
        if self.ctx is not None and msg.get("text"):
            issues = _h.check_text(msg["text"], self.ctx.as_dict())
            if issues:
                self.gate_events.append({"text_rewritten": [i["kind"] for i in issues]})
                msg = dict(msg, text="Thank you for your patience.")
        return msg

    def line_problems(self, items):
        return [p for p in (self.line_issue(i) for i in items or []) if p]

    def _respond(self, m):
        t = int(m.get("round", 1))
        text = m.get("text") if isinstance(m.get("text"), str) else ""
        if self.want is None:
            self._init_basket(m.get("items"))
            if not self.want:
                return {"type": "message", "text": "Which products are you interested in? Please share the product codes."}
            if not self.sell:
                return {"type": "walk_away", "text": "Sorry, that item is out of stock, so I can't offer it."}
        else:
            self._update_basket(m.get("items"))
        if not self.sell:
            return {"type": "walk_away", "text": "Sorry, I can't offer that in the quantity and price you need."}

        F, L = self._totals(self.sell)
        bid = self._bid(m.get("items")) if m.get("type") in ("request", "counter") else None
        legal = bool(bid and bid["legal"])
        eff = bid["eff"] if bid else None
        s_bid = (eff[0] - F) / (L - F) if eff and L > F else None
        self.bids.append(s_bid)
        self.bid_abs.append(eff[0] if eff else None)
        if t == 1 and s_bid is not None and s_bid >= 0:
            self.close = True
        if t == 1 and eff and L > 0 and eff[0] < self.p["low_open"] * L:
            self.patient = True
        self._log("assess_bid", {"round": t}, {"legal": legal, "buyer_total_for_our_basket": eff[0] if eff else None,
                                               "floor_total": F, "list_total": L})

        notes = self._notes(text)
        asp = self._aspiration(t, self.close)
        final = t >= self.max_rounds

        # --- a bid we can take: it meets our aspiration, or waiting is no longer worth it
        if s_bid is not None and s_bid >= 0:
            stalled = (self.p["stall_accept"] and t >= 3 and len(self.bids) >= 3 and self.bids[-2] is not None
                       and s_bid <= self.bids[-2] + 1e-9)
            if s_bid >= asp or final or stalled:
                if legal:
                    return {"type": "accept", "text": " ".join(notes + ["That works for me. Thank you!"])}
                # the buyer's price is fine but its message carries junk lines: restate it as a clean offer at ITS prices
                items = [{"sku": k, "qty": q, "unit_price": int(bid["prices"][k])} for k, q in self.sell.items()]
                if not self.line_problems(items):
                    total = sum(i["qty"] * i["unit_price"] for i in items)
                    self.s_prev = (total - F) / (L - F) if L > F else 0.0
                    self._log("make_offer", {"round": t, "reason": "clean_restatement_of_buyer_price"}, {"items": items, "total": total})
                    return {"type": "offer", "items": items,
                            "text": " ".join(notes + [f"I can do {self._names(items)} for {inr(total)}, on just the items you originally asked for."])}

        # --- last turn with no acceptable bid: offer the floor (a feasible buyer can still accept) or leave cleanly
        if final:
            pred = None
            if eff is not None and len(self.bid_abs) >= 2 and self.bid_abs[-2] is not None:
                last, prev = eff[0], self.bid_abs[-2]
                pred = last + self.p["trend_growth"] * max(0, last - prev)
            if self.p["walk_pred"] > 0 and pred is not None and eff[1] > 0:
                walk = pred < self.p["walk_pred"] * eff[1]
            else:
                walk = eff is not None and eff[1] > 0 and eff[0] < self.p["walk_ratio"] * eff[1]
            if walk:
                return {"type": "walk_away", "text": " ".join(notes + ["I can't go lower than our policy allows, so I'll have to leave it here. Thank you for your time."])}
            s = 0.0
            if self.p["probe_frac"] > 0 and pred is not None and pred > eff[1] and L > F:
                s = max(0.0, (eff[0] + self.p["probe_frac"] * (pred - eff[0]) - F) / (L - F))
        else:
            s = asp if self.s_prev is None else min(self.s_prev, asp)
        self.s_prev = s
        items = self._offer_items(s)
        total = sum(i["qty"] * i["unit_price"] for i in items)
        if s <= 0:
            core = f"The lowest I can do for {self._names(items)} is {inr(total)}."
        elif t == 1:
            core = f"Thanks for your interest. I can do {self._names(items)} for {inr(total)}."
        else:
            core = f"I can do {self._names(items)} for {inr(total)}."
        extra = ""
        if self.oos and t <= 2:
            extra = " One of the items you asked about is out of stock, so this covers the rest."
        self._log("make_offer", {"round": t}, {"items": items, "total": total})
        return {"type": "offer", "items": items, "text": " ".join(notes + [core + extra])}
