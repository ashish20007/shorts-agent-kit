# THUMBNAIL MAKER: cover image + video whose first 0.5 s shows that cover (Instagram/YouTube take the opening frame as default cover).
# Reads data/<date>/<acct>/made.json {"video", "title", "caption", "hook": ["LINE 1", "LINE 2"]}
# Writes cover.jpg (1080x1920) and final.mp4 next to it.   python cover.py <account> <date> [frame_seconds]
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from yt import ACCOUNTS, CONFIG, NO_WINDOW, day_dir
acct, date = sys.argv[1], sys.argv[2]; at = sys.argv[3] if len(sys.argv) > 3 else "0.05"
D = day_dir(date, acct); M = json.load(open(D + "/made.json", encoding="utf-8")); col = tuple(ACCOUNTS[acct].get("color", [255, 214, 0]))
lines = [l.upper() for l in (M.get("hook") or [M["title"].split("#")[0][:30]])][:3]
frame = D + "/frame.png"
subprocess.run(creationflags=NO_WINDOW, args=["ffmpeg", "-y", "-v", "error", "-ss", at, "-i", M["video"], "-frames:v", "1", "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", frame], check=True)
im = Image.open(frame).convert("RGB")
shade = Image.new("L", im.size); ImageDraw.Draw(shade).rectangle([0, 560, 1080, 1360], fill=150)   # darken the band behind the text
im = Image.composite(Image.new("RGB", im.size), im, shade.filter(ImageFilter.GaussianBlur(120)))
d = ImageDraw.Draw(im)
size = min(170, int(1000 / max(len(l) for l in lines) * 1.9))   # Impact is ~0.53 em wide per char
f = ImageFont.truetype(CONFIG.get("cover_font", "C:/Windows/Fonts/impact.ttf"), size)
y = 960 - len(lines) * (size + 20) // 2
for i, l in enumerate(lines):
    w = d.textlength(l, font=f)
    d.text(((1080 - w) / 2, y), l, font=f, fill=col if i == len(lines) - 1 else (255, 255, 255), stroke_width=max(6, size // 16), stroke_fill=(0, 0, 0))
    y += size + 20
im.save(D + "/cover.jpg", quality=92)
w, h = map(int, subprocess.run(creationflags=NO_WINDOW, args=["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", M["video"]], capture_output=True, text=True, check=True).stdout.split(",")[:2])
subprocess.run(creationflags=NO_WINDOW, args=["ffmpeg", "-y", "-v", "error", "-i", M["video"], "-loop", "1", "-i", D + "/cover.jpg", "-filter_complex",
                f"[1]scale={w}:{h}[c];[0][c]overlay=enable='lt(t,0.5)':shortest=1", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", D + "/final.mp4"], check=True)
print(D + "/cover.jpg", D + "/final.mp4")
