# MONITOR: what is going on right now, per page. Writes data/<date>/monitor.md and appends new problems to
# data/<date>/alerts.jsonl (each alert once per day); prints ALERT lines.   python monitor.py [date]
import datetime
import json
import os
import sys

from yt import ACCOUNTS, DATA, channel, day_dir, queue_dir, today

STAGES = ["research.md", "trends.md", "brief.json", "made.json", "cover.jpg", "final.mp4", "review.json"]
STALE_HOURS = 30      # alert when a channel has not uploaded for this long
LATE_HOUR = 17        # alert after this local hour if today's video is not queued


def page_report(page, cfg, date, now, alerts):
    d = day_dir(date, page)
    have = [s for s in STAGES if os.path.exists(os.path.join(d, s))]
    q = queue_dir(page)
    waiting = sorted(f for f in os.listdir(q) if f.endswith(".mp4")) if q and os.path.isdir(q) else []
    rss = "no channel id set"
    if cfg.get("yt"):
        try:
            latest = channel(cfg["yt"], 3)[0]
            age = (datetime.datetime.now(datetime.timezone.utc) - latest[1]).total_seconds() / 3600
            rss = f"newest upload {age:.0f} h ago ({latest[2]} views): {latest[0][:60]}"
            if age > STALE_HOURS:
                alerts.append(f"{page}: no new YouTube upload for {age:.0f} h")
        except Exception as e:
            rss = f"RSS failed: {e}"
    rv = json.load(open(os.path.join(d, "review.json"))) if "review.json" in have else {}
    state = "QUEUED" if rv.get("queued") else "failed QA" if rv and not rv["ok"] else "not ready"
    if now.hour >= LATE_HOUR and not rv.get("queued"):
        alerts.append(f"{page}: today's video is not queued yet (stages done: {', '.join(have) or 'none'})")
    if rv and not rv["ok"]:
        alerts.append(f"{page}: video failed QA: " + ", ".join(k for k, ok in rv["checks"].items() if not ok))
    return [f"## {page}", f"- stages done: {', '.join(have) or 'none'}", f"- today's video: {state}",
            f"- queue: {len(waiting)} waiting", f"- {rss}", ""]


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else today()
    now = datetime.datetime.now()
    lines, alerts = [f"# Monitor {now:%Y-%m-%d %H:%M}", ""], []
    for page, cfg in ACCOUNTS.items():
        lines += page_report(page, cfg, date, now, alerts)
    os.makedirs(os.path.join(DATA, date), exist_ok=True)
    open(os.path.join(DATA, date, "monitor.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    path = os.path.join(DATA, date, "alerts.jsonl")
    seen = {json.loads(l)["text"] for l in open(path, encoding="utf-8")} if os.path.exists(path) else set()
    with open(path, "a", encoding="utf-8") as f:
        for a in alerts:
            if a not in seen:
                f.write(json.dumps({"at": now.isoformat(timespec="seconds"), "text": a}) + "\n")
                print("ALERT:", a)
    print("wrote monitor.md;", len(alerts), "problems")


if __name__ == "__main__":
    main()
