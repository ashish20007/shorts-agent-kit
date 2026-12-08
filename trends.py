# TREND SCOUT: Shorts uploaded in the last 24 h that already pull views (rising formats), across niche queries.
#   python trends.py <account|all> [date]
import sys, collections, re
from yt import ACCOUNTS, many, row, day_dir, today, TODAY
date = sys.argv[2] if len(sys.argv) > 2 else today()
SKIP = {"#shorts", "#short", "#viral", "#fyp", "#trending"}
for acct in (ACCOUNTS if sys.argv[1] == "all" else [sys.argv[1]]):
    A = ACCOUNTS[acct]; vids, errs = many(A["queries"] + [q.replace(" shorts", " trending") for q in A["queries"][:3]], TODAY)
    tags = collections.Counter(t.lower() for v in vids[:30] for t in re.findall(r"#\w+", v["title"]) if t.lower() not in SKIP)
    L = [f"# Trends {acct} {date} (uploaded last 24 h)", "", f"## Rising now: top 12 of {len(vids)}"] + [row(v) for v in vids[:12]]
    L += ["", "## Hashtags in the top 30: " + ", ".join(f"{t} ({n})" for t, n in tags.most_common(10))] + [f"(search failed: {e})" for e in errs]
    p = day_dir(date, acct) + "/trends.md"; open(p, "w", encoding="utf-8").write("\n".join(L) + "\n"); print(p, len(vids))
