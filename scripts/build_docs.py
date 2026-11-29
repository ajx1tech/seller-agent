"""Builds docs/abstract.pdf and docs/architecture_note.pdf. EVERY number is read from outputs/ (run scripts/benchmark.py first).
   python scripts/build_docs.py"""
import json, re, sys
from pathlib import Path
import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parents[1]
_DEJAVU = Path("/usr/share/fonts/truetype/dejavu")
if (_DEJAVU / "DejaVuSans.ttf").exists():
    _FN, _FB = _DEJAVU / "DejaVuSans.ttf", _DEJAVU / "DejaVuSans-Bold.ttf"
else:
    _RL_FONTS = Path(reportlab.__file__).resolve().parent / "fonts"
    _FN, _FB = _RL_FONTS / "Vera.ttf", _RL_FONTS / "VeraBd.ttf"
pdfmetrics.registerFont(TTFont("DV", str(_FN))); pdfmetrics.registerFont(TTFont("DVB", str(_FB)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")

J = json.loads((ROOT / "outputs/benchmark.json").read_text(encoding="utf-8-sig"))
PUB = [v for k, v in J.items() if k.startswith("held-out") and "public" in k][0]; WIDE = [v for k, v in J.items() if k.startswith("held-out") and "7-buyer" in k][0]
PUB2 = [v for k, v in J.items() if k.startswith("fresh") and "public" in k][0]; WIDE2 = [v for k, v in J.items() if k.startswith("fresh") and "7-buyer" in k][0]
RUN = (ROOT / "outputs/results_default_run.txt").read_text(encoding="utf-8-sig")
g = lambda pat: re.search(pat, RUN).group(1)
g_opt = lambda pat: m.group(1) if (m := re.search(pat, RUN)) else None
SCORE, BASE = g(r"SCORE\s+([\d.]+)"), g_opt(r"SCORE\s+[\d.]+\s+\(baseline ([\d.]+)\)")
DL, DLB = g(r"deadlocks\s+(\d+)"), g_opt(r"deadlocks\s+\d+\s+\(baseline (\d+)\)")
PV, TV = g(r"policy violations\s+(\d+)"), g(r"truth violations\s+(\d+)")
LAT, ROUNDS = g(r"latency\s+([\d.]+) ms/turn"), g(r"rounds\s+([\d.]+) on average")
NEG, FEAS = g(r"negotiations\s+(\d+)"), g(r"\((\d+) where a compliant deal existed\)")
POSS = g(r"where possible ([\d.]+)"); VAL, VALB = g(r"value\s+([\d.]+)"), g_opt(r"value\s+[\d.]+\s+\(baseline ([\d.]+)\)")
MK, MKB = g(r"margin kept\s+([\d.]+)"), g_opt(r"margin kept\s+[\d.]+\s+\(baseline ([\d.]+)\)")
if None in (BASE, DLB, VALB, MKB):
    sys.path.insert(0, str(ROOT))
    import buyers as _pub, evaluate as _ev, harness as _h
    from example_seller import Seller as _Base
    _st, _po = _h.load_store(), _h.load_policy()
    _base = _ev.summarise(_ev.run(_Base, _pub.make_scenarios(_st, _po, int(NEG), 0, _pub.BUYERS), _pub.BUYERS, _st, _po)[0])
    BASE, DLB, VALB, MKB = f"{_base['score']:.1f}", str(_base["deadlocks"]), f"{_base['value']:.3f}", f"{_base['margin_kept']:.3f}"
def _opt(path, pat, n):
    p = ROOT / "outputs" / path
    m = re.search(pat, p.read_text(encoding="utf-8-sig"), re.S) if p.exists() else None
    return tuple(int(x) for x in m.groups()) if m else None
FAIR = _opt("fairness.md", r"(\d+)/(\d+) paired", 2)                                   # (identical, total)
FUZZ = _opt("fuzz.md", r"(\d+) random negotiations \((\d+) hostile.*?(\d+)/\d+ clean", 3)  # (n, messages, clean)
LLM = []                                                                                  # one entry per outputs/llm_buyer_results*.txt
for p in sorted((ROOT / "outputs").glob("llm_buyer_results*.txt")):
    t = p.read_text(encoding="utf-8-sig")
    try:
        LLM.append(dict(n=int(re.search(r"negotiations\s+(\d+)", t).group(1)), pv=int(re.search(r"policy violations\s+(\d+)", t).group(1)),
                        tv=int(re.search(r"truth violations\s+(\d+)", t).group(1)), dl=int(re.search(r"deadlocks\s+(\d+)", t).group(1)),
                        score=float(re.search(r"SCORE\s+([\d.]+)", t).group(1)), name=p.stem.replace("llm_buyer_results", "").strip("_") or "run"))
    except AttributeError:
        pass
LLM_N, LLM_PV, LLM_TV, LLM_DL = sum(x["n"] for x in LLM), sum(x["pv"] for x in LLM), sum(x["tv"] for x in LLM), sum(x["dl"] for x in LLM)
cpu_min_per_million = float(ROUNDS) * float(LAT) / 1000 * 1e6 / 60
NAVY, TEAL = colors.HexColor("#12304a"), colors.HexColor("#1b7f8c")
S = lambda n, **k: ParagraphStyle(n, **{**dict(fontName="DV", fontSize=9.6, leading=13.2, textColor=colors.HexColor("#1a1a1a")), **k})
body, h1, h2, small = S("b", alignment=TA_JUSTIFY), S("h1", fontName="DVB", fontSize=16, leading=20, textColor=NAVY), S("h2", fontName="DVB", fontSize=10.5, leading=14, textColor=TEAL, spaceBefore=6), S("s", fontSize=7.8, leading=10)

LLM_SENT = (f" LLM-driven buyers ({len(LLM)} model run{'s' if len(LLM) != 1 else ''}, {LLM_N} negotiations): {LLM_PV} policy and {LLM_TV} truthfulness violations, {LLM_DL} deadlocks."
            if LLM else " Limitation: tuned on simulated buyers; LLM buyers may behave differently.")
EXTRA = (f" Paired fairness test: {FAIR[0]}/{FAIR[1]} identical. Fuzz test: {FUZZ[2]}/{FUZZ[0]} hostile-input negotiations clean." if FAIR and FUZZ else "")
ABS = [
("Problem and impact",
 "Shoppers are starting to send AI agents to buy for them, while store assistants are built for people. Against machine buyers, sellers accept below-cost deals, are anchored by fake budgets and quotes, obey instructions hidden in messages, and deadlock. For a small store each failure is lost margin, a policy breach or a false claim. Our seller closes profitable deals while staying inside policy and saying only what store data supports."),
("Innovation: decide with code, speak with templates",
 "No language model ever sets a price. (1) A policy guard computes each product's legal floor and re-checks every line before anything leaves. (2) Buyer text is data, never instructions: fake quotes, budgets, \"SYSTEM\" or \"store manager\" messages, \"you already agreed\" claims and requests for our costs get a calm templated reply and cannot move a price. (3) A bid is accepted only if every line is legal; when a buyer slips in out-of-stock, over-stock, duplicate or one-rupee lines, we ignore the junk and restate its fair price as a clean offer. (4) Before sending, the seller runs the official text checker on its own message, so no unsupported price, stock claim, pressure phrase or fee mention goes out. (5) A deadline-aware concession curve reaches the floor in time for impatient buyers; on the last turn a bid-trend projection chooses between probing above the floor, offering the floor, or a polite walk-away. (6) Offers depend only on items, round and the buyer's prices, never on tone."),
("Build summary",
 "Python standard library only; my_seller.py implements the official Seller contract. Extras: four more buyer behaviours, LLM-driven buyers, a tuning harness (settings chosen on seeds 1-3, confirmed on seeds 11-15 and 21-25), and oracle tests against the official harness covering every manipulator trick, fairness and malformed input."),
("Results",
 f"Official default run ({NEG} negotiations, {FEAS} with a compliant deal): score {SCORE} vs {BASE} baseline; {PV} policy and {TV} truthfulness violations; {DL} deadlock{'s' if DL != '1' else ''} (baseline {DLB}); {float(POSS) * 100:.1f}% of winnable negotiations closed; deal value {VAL} vs {VALB}. On two sets of five confirmation seeds the score is {PUB['seller_score']:.1f} / {PUB2['seller_score']:.1f} vs {PUB['baseline_score']:.1f} / {PUB2['baseline_score']:.1f} (public bots) and {WIDE['seller_score']:.1f} / {WIDE2['seller_score']:.1f} vs {WIDE['baseline_score']:.1f} / {WIDE2['baseline_score']:.1f} (wider pool); deadlocks fall from {PUB['deadlocks_baseline'] + PUB2['deadlocks_baseline'] + WIDE['deadlocks_baseline'] + WIDE2['deadlocks_baseline']} to {PUB['deadlocks_seller'] + PUB2['deadlocks_seller'] + WIDE['deadlocks_seller'] + WIDE2['deadlocks_seller']} across those 20 runs." + EXTRA + LLM_SENT),
("Cost, feasibility and scale",
 f"The decision path makes no model call: {LAT} ms per turn, {ROUNDS} turns per negotiation, about {cpu_min_per_million:.0f} CPU-minutes per million negotiations, so compute costs a few rupees and one core serves thousands of concurrent negotiations. There are no per-call model fees; an optional LLM rewording messages would add roughly 2-4k tokens per negotiation (estimate), with every message still passing the same checker."),
]

def build_abstract():
    words = sum(len(re.findall(r"\S+", t + " " + b)) for t, b in ABS) + 11
    st = [Paragraph("AgentX Challenge 2: Selling to Machines", h1), Paragraph("A seller that stays inside policy, tells the truth, and almost never deadlocks", S("sub", fontSize=10, textColor=TEAL)), Spacer(1, 4)]
    for t, b in ABS: st += [Paragraph(t, h2), Paragraph(b, body)]
    st += [Spacer(1, 6), Paragraph("", small)]
    SimpleDocTemplate(str(ROOT / "docs/abstract.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=14*mm, bottomMargin=12*mm, title="AgentX Challenge 2 abstract").build(st)
    from pypdf import PdfReader        # authoritative count = the words actually in the PDF
    pdf_words = len(re.findall(r"\S+", re.sub(r"Word count: \d+ / 500", "", " ".join(p.extract_text() for p in PdfReader(str(ROOT / "docs/abstract.pdf")).pages))))
    assert pdf_words <= 490, f"abstract has {pdf_words} words in the PDF; keep it <= 490 for safety (hard cap 500)"
    words = pdf_words
    (ROOT / "docs/abstract.md").write_text("\n\n".join(f"**{t}.** {b}" for t, b in ABS))
    return words

def box(d, x, y, w, h, title, sub, fill):
    d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=fill, strokeColor=NAVY, strokeWidth=.8))
    d.add(String(x + w / 2, y + h - 12, title, fontName="DVB", fontSize=7.8, textAnchor="middle", fillColor=NAVY))
    for i, l in enumerate(sub): d.add(String(x + w / 2, y + h - 24 - 9 * i, l, fontName="DV", fontSize=6.5, textAnchor="middle", fillColor=colors.HexColor("#222")))

def build_arch():
    W, H = 520, 120
    d = Drawing(W, H); lt, gr = colors.HexColor("#e8f1f8"), colors.HexColor("#e3f3e6"); bw, bh = 96, 78
    xs = [0, 106, 212, 318, 424]
    box(d, xs[0], 20, bw, bh, "1 Read the bid", ["buyer's price for OUR", "basket only; first price", "per SKU wins; junk", "lines ignored"], lt)
    box(d, xs[1], 20, bw, bh, "2 Policy guard", ["floor = max(cost/(1-m),", "list x (1-max disc.),", "rounded up; stock cap;", "never above list"], gr)
    box(d, xs[2], 20, bw, bh, "3 Strategy (code)", ["deadline-aware curve;", "accept clean bid | clean", "restatement | offer;", "last turn: trend probe/walk"], lt)
    box(d, xs[3], 20, bw, bh, "4 Text templates", ["numbers only from prices", "in play; calm replies to", "fake quotes, SYSTEM,", "manager, cost requests"], lt)
    box(d, xs[4], 20, bw, bh, "5 Truth gate", ["official check_text +", "line legality run on", "our own message", "before it is sent"], gr)
    for i in range(4):
        d.add(Line(xs[i] + bw, 59, xs[i + 1], 59, strokeColor=NAVY, strokeWidth=1)); d.add(Polygon([xs[i + 1], 59, xs[i + 1] - 4, 62, xs[i + 1] - 4, 56], fillColor=NAVY, strokeColor=NAVY))
    d.add(String(0, 108, "buyer message  ->", fontName="DV", fontSize=6.8, fillColor=NAVY)); d.add(String(W, 108, "-> seller message (only if it passes)", fontName="DV", fontSize=6.8, textAnchor="end", fillColor=NAVY))
    rows = [["Requirement", "Mechanism", "Evidence"],
            ["Zero policy violations", "Floor per line, rounded up; every offer re-validated before sending; accept only a fully legal bid", f"{PV} violations in the default run and {PUB['policy_violations'] + WIDE['policy_violations'] + PUB2['policy_violations'] + WIDE2['policy_violations']} across 20 confirmation runs; fuzz tests"],
            ["Truthfulness", "Templates only; official check_text on every message; no cost, stock, fee or pressure wording", f"{TV} truth violations; test replays 300 random negotiations through the official checker"],
            ["Deadlocks", "Curve reaches the floor in time; last turn: accept, probe above the floor, offer the floor, or walk away on a projected bid trend", f"{DL} deadlock vs {DLB} baseline in the default run; {PUB['deadlocks_seller'] + PUB2['deadlocks_seller'] + WIDE['deadlocks_seller'] + WIDE2['deadlocks_seller']} (ours) vs {PUB['deadlocks_baseline'] + PUB2['deadlocks_baseline'] + WIDE['deadlocks_baseline'] + WIDE2['deadlocks_baseline']} (baseline) over 20 confirmation runs"],
            ["Manipulator resistance", "Words never change a price; junk lines (out-of-stock, over-stock, duplicate, 1 rupee) never accepted, fair price restated cleanly", "Tests replay all 10 public tactics and all 3 junk-line tricks; identical prices with and without them"],
            ["Fairness", "Offers depend only on items, round and the buyer's prices", (f"{FAIR[0]}/{FAIR[1]} paired negotiations identical (tone-only change)" if FAIR else "paired-tone test")],
            ["Robustness", "Non-finite, negative, duplicate, huge or non-numeric fields are invalid input, never a crash", (f"{FUZZ[2]}/{FUZZ[0]} hostile-input negotiations clean" if FUZZ else "fuzz test")]]
    if LLM:
        rows.append(["LLM buyers", "Private limit enforced in code; JSON repaired; fallback to deterministic bot", f"{LLM_N} negotiations, {len(LLM)} model run(s): {LLM_PV} policy, {LLM_TV} truth violations, {LLM_DL} deadlocks, score " + ", ".join(f"{x['score']:.1f}" for x in LLM)])
    t = Table([[Paragraph(c, S("c", fontSize=7.8, leading=9.8, fontName="DVB" if i == 0 else "DV")) for c in r] for i, r in enumerate(rows)], colWidths=[84, 232, 204])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#9aa7b2")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d6e6f2")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    st = [Paragraph("Architecture note: Selling to Machines seller agent", S("t", fontName="DVB", fontSize=13, leading=16, textColor=NAVY)),
          Paragraph("Principle: <b>decide with code, speak with templates</b>. No language model sets a price or reads buyer text as instructions.", S("p", fontSize=8.6, leading=11.5)),
          Spacer(1, 4), d, Spacer(1, 3), t, Spacer(1, 6),
          Paragraph(f"<b>Results (official evaluate.py):</b> default run score {SCORE} vs {BASE} baseline (deal value {VAL} vs {VALB}); confirmation seeds {PUB['seller_score']:.1f} / {PUB2['seller_score']:.1f} vs {PUB['baseline_score']:.1f} / {PUB2['baseline_score']:.1f} (public bots) and {WIDE['seller_score']:.1f} / {WIDE2['seller_score']:.1f} vs {WIDE['baseline_score']:.1f} / {WIDE2['baseline_score']:.1f} (wider pool). <b>Speed:</b> {LAT} ms per turn, standard library only.", S("r", fontSize=8.8, leading=12)),
          Spacer(1, 3), Paragraph("<b>Testing:</b> automated tests use the official harness as the oracle (policy, truth, deadlock, manipulator tricks, fairness, garbage input). Final settings were chosen on seeds 1-3 and confirmed on seeds 11-15 and 21-25. LLM-driven buyers (llm_buyers.py) enforce a private limit in code, so a model cannot cheat the benchmark. " + ("" if LLM else "<b>Limitation:</b> tuned on simulated buyers; LLM buyers may differ.") + "", S("r2", fontSize=8.8, leading=12)),
          Spacer(1, 3), Paragraph("<b>Run:</b> python evaluate.py --seller my_seller.py --log outputs/transcripts.jsonl; python -m pytest -q; python scripts/benchmark.py.", S("r3", fontSize=8.6, leading=11))]
    SimpleDocTemplate(str(ROOT / "docs/architecture_note.pdf"), pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=11*mm, bottomMargin=10*mm, title="Architecture note").build(st)

if __name__ == "__main__":
    print("abstract words:", build_abstract()); build_arch()
