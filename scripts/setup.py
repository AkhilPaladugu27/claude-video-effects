"""Downloads the person cut-out model once."""
import shutil
import sys
import urllib.request
from pathlib import Path

URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
out = Path(__file__).resolve().parent.parent / "models" / "u2net_human_seg.onnx"

if not shutil.which("ffmpeg"):
    sys.exit("NEED_FFMPEG: install ffmpeg first")
if not out.exists():
    print("Downloading the cut-out model (about 170 MB)...")
    part = out.with_suffix(".part")
    urllib.request.urlretrieve(URL, part)
    part.replace(out)
print("READY")
