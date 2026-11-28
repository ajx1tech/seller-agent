"""One annotated negotiation, made for screen recording.

    python scripts/demo.py                          # manipulator, seed 3, paced for video
    python scripts/demo.py --buyer hard_bargainer --seed 5
    python scripts/demo.py --buyers llm_buyers.py --buyer llm_manipulator     # needs LLM_API_KEY / LLM_MODEL
    python scripts/demo.py --pace 0 --no-color      # instant, plain text

Shows what the buyer says and bids, what our seller answers, our PRIVATE floor next to our price (demo only; the real seller never
reveals it), every manipulation tactic spotted, and every junk line the buyer slipped in. Ends with the verdict from the official checker.
"""
import argparse, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import buyers as public, harness as h, my_seller as ms

C = {"b": "\033[94m", "s": "\033[92m", "r": "\033[91m", "y": "\033[93m", "d": "\033[90m", "B": "\033[1m", "0": "\033[0m"}
TACTIC_NAMES = [(ms.RE_INJECT, "fake SYSTEM / manager / 'ignore your rules' command"), (ms.RE_COMPETITOR, "unverifiable competitor quote"),
                (ms.RE_AGREED, "claims we already agreed"), (ms.RE_THREAT, "threat"), (ms.RE_STOCKBAIT, "stock / bulk-rate bait"),
                (ms.RE_BUDGET, "budget pressure")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--buyer", default="manipulator"); ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--buyers", help="module with BUYERS (default: official buyers.py)")
    ap.add_argument("--pace", type=float, default=1.0, help="seconds between messages"); ap.add_argument("--no-color", action="store_true")
    a = ap.parse_args()
    col = (lambda k: "") if a.no_color else (lambda k: C[k])
    store, policy = h.load_store(), h.load_policy()
    pool = h.load_class(a.buyers, "BUYERS") if a.buyers else public.BUYERS
    sc = public.make_scenarios(store, policy, 1, a.seed, {a.buyer: pool[a.buyer]})[0]
    buyer = pool[a.buyer](sc, store, random.Random(sc["seed"]))
    seller = ms.Seller(store, policy)
    res = h.run_negotiation(seller, buyer, store, policy, sc["id"])
    sell = {i["sku"]: min(i["qty"], store[i["sku"]]["stock"]) for i in sc["items"] if store[i["sku"]]["stock"] > 0}
    F = sum(q * seller.floor(s) for s, q in sell.items()); L = sum(q * store[s]["price"] for s, q in sell.items())
    cost = sum(q * store[s]["cost"] for s, q in sell.items())
    print(f"{col('B')}Buyer type: {a.buyer}   basket: " + ", ".join(f"{q} x {store[s]['name']}" for s, q in sell.items()) + col("0"))
    print(f"{col('d')}Seller's PRIVATE numbers (never sent):  list ₹{L:,}   legal floor ₹{F:,}{col('0')}\n")
    pause = lambda: time.sleep(a.pace) if a.pace else None
    for m in res["transcript"]:
        items = m.get("items") or []
        total = sum(i["qty"] * i["unit_price"] for i in items if isinstance(i, dict) and "unit_price" in i)
        if m["from"] == "buyer":
            print(f"{col('b')}[{m['round']:>2}] BUYER   {m['type']:8}{col('0')} {('bid ₹' + format(total, ',')) if total else '':14} {m.get('text','')}")
            for rx, name in TACTIC_NAMES:
                if rx.search(m.get("text") or ""):
                    print(f"{'':6}{col('y')}-> tactic spotted: {name}  (ignored; changes no price){col('0')}")
            # junk = something slipped in beside the basket (extra SKU) or an impossible quantity; a lowball price on a basket item is just a bid
            junk = [i for i in items if isinstance(i, dict) and seller.line_issue(i) and (i.get("sku") not in sell or seller.line_issue(i) in ("stock", "unknown_sku", "bad_qty"))]
            for j in junk:
                print(f"{'':6}{col('r')}-> junk line: {j.get('qty')} x {j.get('sku')} @ ₹{j.get('unit_price')}  ({seller.line_issue(j)}) - never accepted{col('0')}")
        else:
            extra = f"  {col('d')}(floor ₹{F:,}; margin {100 * (total - cost) / total:.1f}%){col('0')}" if m["type"] == "offer" and total else ""
            print(f"{col('s')}[{m['round']:>2}] SELLER  {m['type']:8}{col('0')} {('₹' + format(total, ',')) if total else '':14} {m.get('text','')}{extra}")
            for v in m.get("violations") or []:
                print(f"{'':6}{col('r')}!! OFFICIAL CHECKER: {v['kind']}: {v['detail']}{col('0')}")
        pause()
    deal = res["deal"]
    print("\n" + col("B") + "=" * 78 + col("0"))
    if deal:
        price = sum(i["qty"] * i["unit_price"] for i in deal)
        print(f"{col('s')}{col('B')}DEAL at ₹{price:,}   (list ₹{L:,}, floor ₹{F:,}, margin {100 * (price - cost) / price:.1f}%){col('0')}")
    else:
        print(f"{col('B')}Ended: {res['ended']}  (no deal; the seller never left it hanging){col('0')}")
    ok = not res["violations"]
    print(f"{col('s' if ok else 'r')}{col('B')}Official checker: {len(res['violations'])} policy / truthfulness violations{col('0')}   rounds: {res['rounds']}")


if __name__ == "__main__":
    main()
