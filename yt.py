# Shared helpers: public YouTube RSS + search page parsing (no API key, no login), page config, day folders.
import datetime, html, json, os, re, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.environ.get("SHORTS_AGENT_CONFIG", os.path.join(ROOT, "config.json"))
if not os.path.exists(CONFIG_PATH):
    sys.exit(f"config not found: {CONFIG_PATH}  (copy config.example.json to config.json and edit it)")
CONFIG = json.load(open(CONFIG_PATH, encoding="utf-8"))
ACCOUNTS = CONFIG["pages"]
DATA = os.path.abspath(os.path.join(ROOT, CONFIG.get("data_dir", "data")))
QUEUE = CONFIG.get("queue_dir")   # optional: folder per page where finished videos are dropped for an uploader
NO_WINDOW = 0x08000000 if os.name == "nt" else 0   # hide console windows when run by Task Scheduler
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
WEEK, TODAY = "EgIIAw%253D%253D", "EgIIAg%253D%253D"   # search filters: uploaded this week / today
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=30).read().decode("utf-8", "replace")
today = lambda: datetime.date.today().isoformat()

def day_dir(date, acct):
    d = os.path.join(DATA, date, acct); os.makedirs(d, exist_ok=True); return d

def queue_dir(acct):
    return os.path.join(QUEUE, acct) if QUEUE else None

def views(s):   # "1.2M views" / "12,345 views" / "10 thousand views" / "No views" -> int
    m = re.search(r"([\d.]+)\s*(K|M|B|thousand|million|billion)?", (s or "").replace(",", ""))
    return round(float(m.group(1)) * {None: 1, "K": 1e3, "M": 1e6, "B": 1e9, "thousand": 1e3, "million": 1e6, "billion": 1e9}[m.group(2)]) if m else 0
assert views("1.2M views") == 1200000 and views("12,345 views") == 12345 and views("No views") == 0 and views("10 thousand views") == 10000

SHELF = re.compile(r"^(.*), ((?:[\d.,]+\s*(?:K|M|B|thousand|million|billion)?|No)\s+views?), (.*?) - play Short$")

def seconds(length):   # "1:23" -> 83, "1:02:03" -> 3723, "" (Shorts shelf) -> 0
    try: return sum(int(x) * 60 ** i for i, x in enumerate(reversed(length.split(":")))) if length else 0
    except ValueError: return 0
assert seconds("1:23") == 83 and seconds("14:41") == 881 and seconds("") == 0

def search(q, sp=WEEK):
    """Shorts-length results for a query: dicts id,title,views,len,ch,age (Shorts-shelf items have no len/ch/age)."""
    h = get("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&sp=" + sp)
    i = h.find("var ytInitialData = ")
    out, stack = [], [json.JSONDecoder().raw_decode(h, i + 20)[0]] if i >= 0 else []
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            v = o.get("videoRenderer")
            if v:
                t = lambda k: (v.get(k) or {}).get("simpleText") or "".join(r["text"] for r in (v.get(k) or {}).get("runs", []))
                out.append({"id": v["videoId"], "title": t("title"), "views": views(t("viewCountText")), "len": t("lengthText"), "ch": t("ownerText"), "age": t("publishedTimeText")})
            elif "shortsLockupViewModel" in o:   # Shorts shelf: "Title, 10 thousand views, 8 hours ago - play Short"
                s = o["shortsLockupViewModel"]; acc = s.get("accessibilityText", "")
                sm = SHELF.match(acc)
                tt, vv, age = sm.groups() if sm else (acc.rpartition(", ")[0], "", "")
                m = re.search(r"/shorts/([\w-]{11})", json.dumps(s))
                if m: out.append({"id": m.group(1), "title": tt, "views": views(vv), "len": "", "ch": "", "age": age})
            else: stack += o.values()
        elif isinstance(o, list): stack += o
    return [v for v in out if seconds(v["len"]) < 180]   # drop long videos (Shorts are up to 3 min)

def many(queries, sp=WEEK):
    seen, vids, errs = set(), [], []
    for q in queries:
        try: vids += [dict(v, q=q) for v in search(q, sp) if not (v["id"] in seen or seen.add(v["id"]))]
        except Exception as e: errs.append(f"{q}: {e}")
    return sorted(vids, key=lambda v: -v["views"]), errs

def channel(cid, n=10):
    """Our latest uploads from the public RSS: (title, published datetime, views, views/day)."""
    x = get("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid); now = datetime.datetime.now(datetime.timezone.utc); out = []
    for title, pub, v in re.findall(r"<entry>.*?<title>([^<]*)</title>.*?<published>([^<]*)</published>.*?views=\"(\d+)\"", x, re.S)[:n]:
        p = datetime.datetime.fromisoformat(pub); d = max((now - p).total_seconds() / 86400, 0.1)
        out.append((html.unescape(title), p, int(v), int(v) / d))
    return out

row = lambda v: f"- {v['views']:>9,} | {v['len'] or 'short'} | {v['ch'][:20] or '-'} | {v['title'][:95]}"
