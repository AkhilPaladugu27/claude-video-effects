"""One-time setup: installs what is needed and adds one command per effect to Claude Code.

  python scripts/setup.py                  everything
  python scripts/setup.py --skills-only    only (re)add the commands
"""
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = Path.home() / ".claude" / "skills"
MARK = "<!-- claude-video-effects -->"
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
MODEL = REPO / "models" / "u2net_human_seg.onnx"

SKILL = """---
name: {name}
description: "Video effect: {what}. Use when the user types /{name} or asks for this effect on their video."
---
{mark}

Add the "{name}" effect to the user's talking-head video. {what}. Keep replies short.

1. Get the video path. Get the time in seconds (default 0); if they name a spoken word, find that second or ask.
2. Their words go in --text, parts split by |. Example parts: {example}
   Never put the example words in their video as fact. Use English letters only.
3. Check one picture first and look at it. The face must not be covered and no text may be cut off:
   python "{fx}" {name} VIDEO --start S --text "..." --still check.jpg
4. Render: the same command without --still, adding -o OUT.mp4. --dur sets the length (10 at most).{extra}
"""


def add_commands():
    sys.path.insert(0, str(REPO / "scripts"))
    import fx
    added, skipped = [], []
    for name, (_, default, what) in fx.EFFECTS.items():
        file = SKILLS / name / "SKILL.md"
        if file.exists() and MARK not in file.read_text(encoding="utf-8", errors="ignore"):
            skipped.append(name)  # the user already has a skill with this name; leave it alone
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        extra = "\n   For the number, add --to 18000." if name == "count-up" else ""
        file.write_text(SKILL.format(name=name, what=what, mark=MARK, example=default or "no words needed",
                                     fx=(REPO / "scripts" / "fx.py").as_posix(), extra=extra), encoding="utf-8")
        added.append(name)
    print("Commands ready: " + " ".join("/" + n for n in added))
    if skipped:
        print("Skipped, you already have a skill with this name: " + " ".join(skipped))


if "--skills-only" not in sys.argv:
    if not shutil.which("ffmpeg"):
        sys.exit("NEED_FFMPEG: install ffmpeg first, then run this again")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(REPO / "requirements.txt")], check=True)
    if not MODEL.exists():
        print("Downloading the cut-out model (about 170 MB)...")
        part = MODEL.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        part.replace(MODEL)
add_commands()
print("READY. Restart Claude Code.")
