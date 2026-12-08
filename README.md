# Shorts Agent Kit

A small, free, no-API-key toolkit that runs the daily routine of a YouTube Shorts / Reels page for you, using plain Python scripts on a schedule:

| Step | Script | What it does |
|---|---|---|
| Research | `research.py` | Your channel's latest uploads with views per day (public RSS), plus the top Shorts in your niche this week, with auto stats: median length, and how many titles use numbers, questions or emoji. |
| Trend scout | `trends.py` | Shorts uploaded in the **last 24 hours** that are already pulling views, plus the top hashtags. |
| Brief | `runner.py prompt <page>` | Builds a ready-to-paste prompt from that data, so any LLM (ChatGPT, Claude, a local model) writes today's `brief.json`. |
| Cover | `cover.py` | Thumbnail from the video's opening frame with big hook text, and a `final.mp4` whose first 0.5 s shows the cover, so YouTube and Instagram pick it as the default thumbnail. |
| QA | `qa.py` | Checks for 9:16, 5–59 s, audio, size, title length, caption, no repeated title, and a cover. With `--queue` it drops a 1080p upload copy and a title/caption `.txt` into a queue folder for any uploader (n8n, Make, a script, or by hand). |
| Monitor | `monitor.py` | Per-page status, the queue count, and a stale-channel alert. Alerts go to `alerts.jsonl` once per day. |
| Digest | `runner.py digest` | A one-screen to-do list for every page. |

Everything is local files: `data/<date>/<page>/research.md`, `trends.md`, `brief.json`, `made.json`, `cover.jpg`, `final.mp4`, `review.json`.

## Setup

Requires Python 3.10+, Pillow, and [ffmpeg](https://ffmpeg.org/download.html) on your PATH.

```powershell
git clone https://github.com/ashish20007/shorts-agent-kit
cd shorts-agent-kit
pip install -r requirements.txt
copy config.example.json config.json
```

Edit `config.json`. Add one entry under `pages` for each channel:

| Key | Meaning |
|---|---|
| `yt` | Your channel ID (`UC...`). Leave it empty to skip channel stats. |
| `niche`, `brand` | A short description of the page, used in the brief prompt. |
| `queries` | 3–6 YouTube searches that describe your niche. |
| `color` | Cover accent colour `[r, g, b]`. |
| `slot` | Posting time label (shown in reports). |
| `caption_footer` | Optional text added once at the end of every caption. |

To use a config somewhere else, set `SHORTS_AGENT_CONFIG` to its path.

## Daily flow

```powershell
python runner.py morning                 # 1. research + trends for every page
python runner.py prompt history_shorts   # 2. paste into your LLM, save the answer as brief.json
# 3. make the video your way, then write data/<date>/<page>/made.json:
#    {"video": "C:/path/video.mp4", "title": "...", "caption": "...", "hook": ["LINE 1", "LINE 2"]}
python runner.py hourly                  # 4. monitor + cover/final.mp4
python qa.py history_shorts 2026-12-09 --queue   # 5. check and queue
python runner.py digest                  # what's left today
```

For the video step, see [faceless-video-maker](https://github.com/ashish20007/faceless-video-maker) and [beat-meme-reels](https://github.com/ashish20007/beat-meme-reels).

## Schedule it (Windows)

```powershell
schtasks /Create /TN "shorts morning" /SC DAILY /ST 09:00 /TR "pythonw C:\path\shorts-agent-kit\runner.py morning"
schtasks /Create /TN "shorts hourly" /SC HOURLY /TR "pythonw C:\path\shorts-agent-kit\runner.py hourly"
```

On macOS or Linux, use cron with the same commands.

## Notes

- It reads only public YouTube pages and RSS. There's no login, API key or quota. If YouTube changes its page layout, the search parsing in `yt.py` may need an update. Issues and PRs are welcome.
- Be polite: one run in the morning plus one check an hour is plenty.
- Make original content. Learn formats and hooks from the research, and don't copy other creators' videos, titles or audio.

## License

MIT. See [LICENSE](LICENSE).
