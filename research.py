# RESEARCHER: your channel's recent views + what the niche posted this week.  python research.py <account|all> [date]
import sys, re, statistics
from yt import ACCOUNTS, channel, many, row, day_dir, today
date = sys.argv[2] if len(sys.argv) > 2 else today()
for acct in (ACCOUNTS if sys.argv[1] == "all" else [sys.argv[1]]):
    A = ACCOUNTS[acct]; L = [f"# Research {acct} {date}", "", "## Our channel (latest 10, RSS views | views/day)"]
    try: L += [f"- {v:>7,} | {vd:>6.0f}/day | {t[:90]}" for t, _, v, vd in channel(A["yt"])] if A.get("yt") else ["(no channel id set)"]
    except Exception as e: L.append(f"(RSS failed: {e})")
    vids, errs = many(A["queries"]); top = vids[:15]
    L += ["", f"## Niche this week: top 15 of {len(vids)} (views | length | channel | title)"] + [row(v) for v in top]
    secs = [int(m) * 60 + int(s) for v in top if v["len"].count(":") == 1 for m, s in [v["len"].split(":")]]
    num = sum(bool(re.search(r"[0-9]", v["title"])) for v in top); q = sum("?" in v["title"] for v in top)
    emo = sum(bool(re.search("[\U0001F300-\U0001FAFF☀-➿]", v["title"])) for v in top)
    L += ["", "## Auto stats", f"- median length (where known): {statistics.median(secs) if secs else '?'} s",
          f"- titles with a number {num}/{len(top)}, a question {q}/{len(top)}, an emoji {emo}/{len(top)}"]
    L += [f"(search failed: {e})" for e in errs]
    p = day_dir(date, acct) + "/research.md"; open(p, "w", encoding="utf-8").write("\n".join(L) + "\n"); print(p, len(vids))
