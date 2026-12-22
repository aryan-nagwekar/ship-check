"""Render demo.html to a 45-second MP4. Needs playwright, Google Chrome and ffmpeg."""
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS, SECONDS = 30, 45

ffmpeg = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(HERE / "ship-check-demo.mp4")],
    stdin=subprocess.PIPE)
with sync_playwright() as p:
    page = p.chromium.launch(channel="chrome").new_page(viewport={"width": 1920, "height": 1080})
    page.goto(f"file://{HERE}/demo.html?t=0")
    for frame in range(FPS * SECONDS):
        page.evaluate("t => seek(t)", frame / FPS)
        ffmpeg.stdin.write(page.screenshot(type="jpeg", quality=95))
ffmpeg.stdin.close()
raise SystemExit(ffmpeg.wait())
