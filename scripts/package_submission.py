"""Assemble and CHECK the Round 1 Google Drive folder.

    python scripts/package_submission.py --repo-url https://github.com/you/repo --video path/to/final_video.mp4
Creates dist/AgentX_Round1/ and prints PASS / FAIL for every requirement in the brief.
"""
import argparse, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "AgentX_Round1"


def words(pdf):
    try:
        from pypdf import PdfReader
        txt = " ".join(p.extract_text() for p in PdfReader(pdf).pages)
        txt = re.sub(r"Word count: \d+ / 500", "", txt)
        return len(re.findall(r"\S+", txt))
    except Exception:
        return None


def duration(video):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)], capture_output=True, text=True).stdout
        return float(out.strip())
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo-url", default=""); ap.add_argument("--video", default="")
    a = ap.parse_args()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "outputs").mkdir(parents=True)
    checks = []
    def add(name, ok, note=""): checks.append((name, ok, note))

    for src, dst in (("docs/abstract.pdf", "1_Abstract.pdf"), ("docs/architecture_note.pdf", "2_Architecture_Note.pdf"), ("docs/agent_card.md", "agent_card.md")):
        if (ROOT / src).exists(): shutil.copy(ROOT / src, OUT / dst)
    for f in ("results_default_run.txt", "transcripts.jsonl", "benchmark.md"):
        if (ROOT / "outputs" / f).exists(): shutil.copy(ROOT / "outputs" / f, OUT / "outputs" / f)

    w = words(OUT / "1_Abstract.pdf") if (OUT / "1_Abstract.pdf").exists() else None
    add("Abstract PDF present, <= 500 words", w is not None and w <= 500, f"{w} words" if w is not None else "missing")
    add("1-page architecture note present", (OUT / "2_Architecture_Note.pdf").exists())
    try:
        from pypdf import PdfReader
        add("Architecture note is exactly 1 page", len(PdfReader(OUT / "2_Architecture_Note.pdf").pages) == 1)
    except Exception:
        add("Architecture note is exactly 1 page", False, "could not check")
    run = (OUT / "outputs/results_default_run.txt")
    txt = run.read_text() if run.exists() else ""
    add("Default-run output present (evaluate.py)", "SCORE" in txt)
    add("Default run: 0 policy and 0 truth violations", bool(re.search(r"policy violations\s+0", txt)) and bool(re.search(r"truth violations\s+0", txt)))
    add("Transcripts log present", (OUT / "outputs/transcripts.jsonl").exists())
    url_ok = a.repo_url.startswith("https://github.com/") or a.repo_url.startswith("https://")
    (OUT / "3_Code_Repository_Link.txt").write_text((a.repo_url or "PASTE YOUR PUBLIC GITHUB REPOSITORY URL HERE") + "\n")
    add("Repository link filled in", url_ok, a.repo_url or "pass --repo-url")
    if a.video and Path(a.video).exists():
        shutil.copy(a.video, OUT / "4_Demo_Video.mp4")
        d = duration(a.video)
        add("Demo video present", True)
        add("Video length about 3:00 (2:45 - 3:05)", d is not None and 165 <= d <= 185, f"{d:.0f}s" if d else "ffprobe not found: check manually")
    else:
        add("Demo video present", False, "pass --video final.mp4")
    print("\nSubmission check -> " + str(OUT))
    for n, ok, note in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {n}" + (f"   ({note})" if note else ""))
    bad = [c for c in checks if not c[1]]
    print("\nALL GOOD: upload the folder to Google Drive (anyone with the link can view), then the TEAM LEADER pastes the link." if not bad else f"\n{len(bad)} item(s) to fix before submitting.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
