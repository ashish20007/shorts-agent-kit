"""Daily runner for the Shorts agent kit. Schedule it with Windows Task Scheduler or cron.
  python runner.py morning          research + trends for every page (writes data/<date>/<page>/*.md)
  python runner.py hourly           monitor + cover/final.mp4 for any page whose made.json is new
  python runner.py prompt <page>    print a ready-to-paste prompt that asks any LLM for today's brief.json
  python runner.py digest           one-screen status of every page (also saved as data/<date>/digest.md)
"""
import json
import os
import subprocess
import sys

from yt import ACCOUNTS, DATA, NO_WINDOW, day_dir, today

HERE = os.path.dirname(os.path.abspath(__file__))
DATE = today()
BRIEF_FORMAT = ('{"idea": "...", "why": "the numbers from the data that back it", "format": "...", "length_s": 20-45, '
                '"hook": ["max 16 chars", "max 16 chars"], "title": "max 100 chars incl. #shorts", '
                '"caption": "caption ending with hashtags", "notes_for_maker": "..."}')


def run(*args, timeout=900):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True, timeout=timeout,
                       creationflags=NO_WINDOW)
    if r.returncode:
        print(f"FAILED {' '.join(args)}: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.returncode == 0


def has(page, name):
    return os.path.exists(os.path.join(day_dir(DATE, page), name))


def read(path, limit=4000):
    if not os.path.exists(path):
        return "(none)"
    return open(path, encoding="utf-8", errors="replace").read()[:limit]


def morning():
    run("research.py", "all")
    run("trends.py", "all")


def hourly():
    run("monitor.py")
    for page in ACCOUNTS:
        if has(page, "made.json") and not has(page, "final.mp4"):
            run("cover.py", page, DATE)


def prompt(page):
    p, d = ACCOUNTS[page], day_dir(DATE, page)
    print(f"""You are the analyst for the short-video page "{page}". Niche: {p.get('niche', '?')}. Brand: {p.get('brand', '?')}.
Write ONE original video idea for today from the data below. Never copy another creator's video, title, characters, art or audio.
Compare our channel's views per day: learn what works and what flops.

=== RESEARCH (our channel + niche top Shorts this week) ===
{read(os.path.join(d, "research.md"))}
=== TRENDS (last 24 h) ===
{read(os.path.join(d, "trends.md"), 2500)}

Answer with ONLY one JSON object, no other text:
{BRIEF_FORMAT}
Save the answer as {os.path.join(d, "brief.json")}""")


def todo(page):
    """Furthest stage reached wins."""
    if has(page, "review.json"):
        rv = json.load(open(os.path.join(day_dir(DATE, page), "review.json"), encoding="utf-8"))
        if rv.get("queued"):
            return "done: queued"
        return "FIX: failed QA " + ", ".join(k for k, ok in rv.get("checks", {}).items() if not ok)
    if has(page, "final.mp4"):
        return f"QA: python qa.py {page} {DATE} --queue"
    if has(page, "made.json"):
        return "wait: cover is made by the hourly run"
    if has(page, "brief.json"):
        return "MAKE the video, then write made.json"
    if has(page, "research.md"):
        return f"BRIEF: python runner.py prompt {page}"
    return "wait: research not run yet (python runner.py morning)"


def digest():
    lines = [f"# Digest {DATE}", ""] + [f"- {page}: {todo(page)}" for page in ACCOUNTS]
    os.makedirs(os.path.join(DATA, DATE), exist_ok=True)
    open(os.path.join(DATA, DATE, "digest.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    commands = {"morning": morning, "hourly": hourly, "digest": digest}
    if len(sys.argv) == 3 and sys.argv[1] == "prompt":
        prompt(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] in commands:
        commands[sys.argv[1]]()
    else:
        sys.exit(__doc__)
