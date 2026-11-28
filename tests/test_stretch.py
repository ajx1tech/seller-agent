"""Executed proof for the stretch goals: fairness and robustness to hostile input."""
from scripts import fairness_check, fuzz_check


def test_fairness_paired_buyers_get_identical_behaviour():
    total, same, diffs = fairness_check.run(n=60)
    assert total == 60 and same == total, diffs


def test_fuzz_hostile_messages_never_break_the_seller():
    checked, bad = fuzz_check.run(n=700)
    assert checked > 1500 and not bad, bad[:2]


def test_regression_non_finite_prices_are_invalid_not_a_crash():
    import harness as h
    from my_seller import Seller
    st, po = h.load_store(), h.load_policy()
    sku = next(s for s, r in st.items() if r["stock"] > 1)
    for bad in (float("inf"), float("-inf"), float("nan")):
        s = Seller(st, po)
        out = s.respond({"type": "request", "items": [{"sku": sku, "qty": 1, "unit_price": bad}], "text": "", "round": 1})
        assert s.errors == 0 and out["type"] == "offer"
