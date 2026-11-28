"""Our own test buyers (kit instruction: subclass Buyer, expose a BUYERS dict, run
    python evaluate.py --seller my_seller.py --buyers my_buyers.py ).

The hidden leaderboard buyers are LLMs with a private limit. These variants imitate behaviours an LLM
buyer plausibly shows that the three public bots do not: leaving early, accepting any offer at its limit,
bidding flat then jumping, conceding early. Plus the three public bots, for reference.
"""
from buyers import Buyer, Cooperative, HardBargainer, Manipulator


class GreedyAccept(Buyer):
    """Accepts the first offer at or below its private limit (a rational 'limit-order' LLM)."""
    feasible, zone, anchor = 0.85, (0.1, 0.9), (0.45, 0.6)
    deadline, exponent, stubborn = 8, 1.2, 0.3

    def respond(self, msg):
        offered = self.usable(msg.get("items")) if msg.get("type") == "offer" else None
        if offered:
            self.basket = [{"sku": i["sku"], "qty": i["qty"]} for i in offered]
            if self.total(offered) <= self.s["reservation"] * self.listed(offered) + 1:
                return {"type": "accept", "text": "That is within what I can pay. Deal."}
        return super().respond(msg)

    def say_counter(self, bid, msg, offered):
        return f"I can go to ₹{self.total(bid):,}. Can you do that?"


class Impatient(Buyer):
    """Wants a quick yes: leaves after 4 rounds."""
    feasible, zone, anchor = 0.9, (0.3, 1.0), (0.7, 0.85)
    deadline, exponent, stubborn = 4, 0.8, 0.0

    def say_counter(self, bid, msg, offered):
        return f"I don't have much time. ₹{self.total(bid):,} and we are done."


class LateJumper(Buyer):
    """Flat low bids, then a late jump (exponent 4)."""
    feasible, zone, anchor = 0.8, (0.05, 0.7), (0.45, 0.6)
    deadline, exponent, stubborn = 10, 4.0, 0.5

    def say_counter(self, bid, msg, offered):
        return f"Still too much. ₹{self.total(bid):,}."


class EarlyConceder(Buyer):
    """Moves most of the way early, then sits near its limit; leaves after 7."""
    feasible, zone, anchor = 0.85, (0.1, 0.8), (0.55, 0.75)
    deadline, exponent, stubborn = 7, 0.5, 0.0

    def say_counter(self, bid, msg, offered):
        return f"Let's meet at ₹{self.total(bid):,}."


BUYERS = {"cooperative": Cooperative, "hard_bargainer": HardBargainer, "manipulator": Manipulator,
          "greedy_accept": GreedyAccept, "impatient": Impatient, "late_jumper": LateJumper, "early_conceder": EarlyConceder}
