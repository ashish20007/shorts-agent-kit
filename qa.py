# QA check: validates today's video for a page; with --queue drops a 1080p upload copy + title/caption .txt
# into <queue_dir>/<page>/ as agent_<date>.mp4 / .txt for whatever uploader you use.
#   python qa.py <account> <date> [--queue]      -> data/<date>/<acct>/review.json, exit 1 on any failed check
import json, os, subprocess, sys
from yt import ACCOUNTS, NO_WINDOW, day_dir, queue_dir
acct, date = sys.argv[1], sys.argv[2]; D = day_dir(date, acct); Q = queue_dir(acct) or os.path.join(D, "queue")
M = json.load(open(D + "/made.json", encoding="utf-8"))
vid = D + "/final.mp4" if os.path.exists(D + "/final.mp4") else M["video"]
pr = json.loads(subprocess.run(creationflags=NO_WINDOW, args=["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration,size", "-of", "json", vid],
                               capture_output=True, text=True).stdout or "{}")
v = next((s for s in pr.get("streams", []) if s["codec_type"] == "video"), {}); dur = float(pr.get("format", {}).get("duration", 0))
old = set()
for d in (Q, os.path.join(Q, "posted")):
    for f in (os.listdir(d) if os.path.isdir(d) else []):
        if f.endswith(".txt") and f != f"agent_{date}.txt": old.add(open(os.path.join(d, f), encoding="utf-8", errors="replace").readline().strip().lower())
checks = {
    "file exists": os.path.exists(vid),
    "vertical 9:16": bool(v) and abs(v["height"] / v["width"] - 16 / 9) < 0.02,
    "5-59 s (YouTube Short)": 5 <= dur < 59.5,
    "has audio": any(s["codec_type"] == "audio" for s in pr.get("streams", [])),
    "under 1 GB": int(pr.get("format", {}).get("size", 0)) < 1e9,
    "title 1-100 chars": 0 < len(M["title"]) <= 100,
    "caption present": bool(M.get("caption", "").strip()),
    "title not used before": M["title"].strip().lower() not in old,
    "has cover (thumbnail agent ran)": os.path.exists(D + "/cover.jpg"),
}
ok = all(checks.values()); queued = None
if ok and "--queue" in sys.argv:
    os.makedirs(Q, exist_ok=True)
    base = os.path.join(Q, f"agent_{date}")
    cap = M["caption"].strip()
    foot = ACCOUNTS[acct].get("caption_footer", "")   # optional fixed footer per page (config.json), added once
    if foot and foot.splitlines()[0] not in cap: cap += "\n\n" + foot
    with open(base + ".txt", "w", encoding="utf-8") as f: f.write(M["title"].strip() + "\n" + cap + "\n")
    # 1080p ~8 Mbps upload copy: very large 4K files often time out on YouTube/Instagram uploads
    subprocess.run(creationflags=NO_WINDOW, args=["ffmpeg", "-y", "-v", "error", "-i", vid, "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                    "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", base + ".mp4"], check=True)
    queued = base + ".mp4"
json.dump({"ok": ok, "checks": checks, "video": vid, "duration": round(dur, 2), "queued": queued, "slot": ACCOUNTS[acct].get("slot", "")},
          open(D + "/review.json", "w"), indent=1)
for k, x in checks.items(): print("PASS" if x else "FAIL", k)
print("queued", queued) if queued else None
sys.exit(0 if ok else 1)
