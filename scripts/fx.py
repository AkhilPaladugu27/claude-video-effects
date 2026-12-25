"""15 single video effects for a talking-head clip.

  python scripts/fx.py NAME video.mp4 [-o out.mp4] [--start 3] [--dur 3]
                       [--text "a|b|c"] [--to 18000] [--still check.jpg]
  python scripts/fx.py list
"""
import argparse, math, subprocess, sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent.parent
FONTS = HERE / "fonts"
SEG = HERE / "models" / "u2net_human_seg.onnx"
YUNET = HERE / "models" / "yunet.onnx"
W, H, FPS = 1080, 1920, 25
LIME, INK, WHITE = (200, 255, 40), (14, 16, 18), (255, 255, 255)
ANTON, SANS, SERIF = "Anton-Regular.ttf", "ArchivoBlack-Regular.ttf", "InstrumentSerif-Italic.ttf"


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def fit(text, name, width, size):
    """Largest font up to `size` that keeps `text` within `width`."""
    f = font(name, size)
    return f if f.getlength(text) <= width else font(name, max(10, int(size * width / f.getlength(text))))


def clamp(x):
    return max(0.0, min(1.0, x))


def out_back(x):
    x = clamp(x) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


def ease(x):
    return 1 - (1 - clamp(x)) ** 3


# ---------- clip, cut-out, face ----------
def read_frames(path, start, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path,
                          "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    if not len(frames):
        sys.exit("No frames there. Check --start against the video length.")
    return frames


class Person:
    def __init__(self):
        if not SEG.exists():
            sys.exit("Cut-out model missing. Run: python scripts/setup.py")
        self.net = ort.InferenceSession(str(SEG), providers=["CPUExecutionProvider"])
        self.face = cv2.FaceDetectorYN.create(str(YUNET), "", (W // 2, H // 2), 0.6)

    def matte(self, rgb):
        x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
        x /= max(x.max(), 1)
        x = (x - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)
        y = self.net.run(None, {self.net.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
        y = (y - y.min()) / (y.max() - y.min() + 1e-6)
        y = cv2.resize(y, (W, H), interpolation=cv2.INTER_CUBIC)
        return np.clip((y - 0.25) / 0.5, 0, 1)

    def head(self, rgb):
        small = cv2.cvtColor(cv2.resize(rgb, (W // 2, H // 2)), cv2.COLOR_RGB2BGR)
        _, f = self.face.detect(small)
        if f is None:
            return (W / 2, H * 0.3, 320.0)
        x, y, w, h = max(f, key=lambda r: r[2] * r[3])[:4] * 2
        return (x + w / 2, y + h / 2, h)


# ---------- drawing helpers ----------
def blank(size=(W, H), colour=(0, 0, 0, 0)):
    return Image.new("RGBA", size, colour)


def video(rgb):
    return Image.fromarray(rgb).convert("RGBA")


def person_layer(rgb, m):
    return Image.fromarray(np.dstack([rgb, (m * 255).astype(np.uint8)]), "RGBA")


def paste_c(canvas, img, cx, cy, scale=1.0, angle=0.0, alpha=1.0):
    if scale <= 0.02 or alpha <= 0.01:
        return
    if scale != 1:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
    if angle:
        img = img.rotate(angle, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda a: int(a * alpha)))
    full = blank()
    full.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)
    canvas.alpha_composite(full)


def glass(frame, box, radius=40, tint=(14, 16, 18, 165)):
    """Frosted card: the blurred video under a tinted rounded rectangle."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    g = frame.crop(box).filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    g.alpha_composite(blank((w, h), tint))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    g.putalpha(mask)
    ImageDraw.Draw(g).rounded_rectangle((1, 1, w - 2, h - 2), radius, outline=(255, 255, 255, 90), width=3)
    return g


def shadowed(img, blur=30, strength=150, dy=18):
    pad = blur * 2
    out = blank((img.width + pad * 2, img.height + pad * 2))
    sh = Image.new("L", out.size, 0)
    sh.paste(img.getchannel("A").point(lambda a: a * strength // 255), (pad, pad + dy))
    out.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(img, (pad, pad))
    return out


def pill(text, fill, ink=INK, size=46, pad=45, height=112, name=SANS):
    f = fit(text, name, 820, size)
    img = blank((int(f.getlength(text)) + pad * 2, height))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, height - 1), height // 2, fill=fill)
    d.text((img.width / 2, height / 2 + 1), text, font=f, fill=ink, anchor="mm")
    return img


def big_word(text, width=990, height=330, top=WHITE, bottom=LIME):
    """Gradient headline that fits a box, so the head hides only its lower edge."""
    size = 600
    f = font(ANTON, size)
    l, t, r, b = f.getbbox(text)
    size = int(size * min(width / (r - l), height / (b - t)))
    f = font(ANTON, size)
    l, t, r, b = f.getbbox(text)
    mask = Image.new("L", (r - l + 8, b - t + 8), 0)
    ImageDraw.Draw(mask).text((4 - l, 4 - t), text, font=f, fill=255)
    ramp = np.linspace(0, 1, mask.height)[:, None, None]
    grad = (np.array(top) * (1 - ramp) + np.array(bottom) * ramp).astype(np.uint8)
    img = Image.fromarray(np.repeat(grad, mask.width, 1), "RGB").convert("RGBA")
    img.putalpha(mask)
    return shadowed(img, 24, 120, 8)


def room_above(head, top=140):
    """Height for a headline so the head hides only its lower third."""
    hair = head[1] - head[2] * 0.72
    return int(max(210, min(330, (hair - top) / 0.68)))


def shade_top(img, amount, depth=0.55):
    a = np.clip(1 - np.linspace(0, 1, H) / depth, 0, 1)[:, None] * 255 * amount
    s = blank(colour=INK + (0,))
    s.putalpha(Image.fromarray(np.repeat(a, W, 1).astype(np.uint8)))
    return Image.alpha_composite(img, s)


def solid(m):
    """Cut-out with small holes and notches (mic arm, fingers) closed."""
    hard = (m > 0.5).astype(np.uint8) * 255
    return cv2.morphologyEx(hard, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (71, 71)))


def below_chin(cy, fh, height, margin=160):
    return int(min(H - height - margin, cy + fh * 0.95))


# ---------- effects: f(t, rgb, matte, head, o) -> RGBA ----------
def behind_word(t, rgb, m, head, o):
    k = ease(t / 0.55)
    img = shade_top(video(rgb), 0.55 * k)
    word = big_word(o.t[0].upper(), height=room_above(head, 140))
    y = 140 + (word.height - 96) / 2 + (1 - k) * 420
    paste_c(img, word, W / 2, y, scale=1 + 0.04 * t / o.dur, alpha=clamp(t / 0.3))
    if len(o.t) > 1:
        k2 = ease((t - 0.45) / 0.4)
        kick = blank((1000, 140))
        ImageDraw.Draw(kick).text((500, 70), o.t[1], font=fit(o.t[1], SERIF, 940, 112), fill=WHITE, anchor="mm")
        paste_c(img, kick, W / 2, 70 + (1 - k2) * 30, alpha=k2)
    return Image.alpha_composite(img, person_layer(rgb, m))


def count_up(t, rgb, m, head, o):
    cx, cy, fh = head
    img = shade_top(video(rgb), 0.65 * ease(t / 0.4))
    run = o.dur * 0.55
    text = f"{int(o.to * ease(t / run)):,}"
    num = big_word(text, height=room_above(head, 110), top=LIME, bottom=LIME)
    pop = 1 + 0.08 * math.sin(math.pi * clamp((t - run) / 0.3))
    paste_c(img, num, W / 2, 110 + (num.height - 96) / 2, scale=pop, alpha=clamp(t / 0.2))
    img = Image.alpha_composite(img, person_layer(rgb, m))
    paste_c(img, shadowed(pill(o.t[0], WHITE, size=52, height=130)), W / 2, below_chin(cy, fh, 130) + 260,
            scale=out_back((t - run * 0.7) / 0.45))
    return img


def orbit(t, rgb, m, head, o):
    cx, cy, fh = head
    base = Image.alpha_composite(video(rgb), blank(colour=INK + (int(70 * ease(t / 0.4)),)))
    back, front = [], []
    for i, word in enumerate(o.t):
        a = t * 1.7 + i * 2 * math.pi / len(o.t)
        depth = math.sin(a)  # +1 in front of the chest, -1 behind the head
        x = cx + math.cos(a) * max(360, fh * 0.9)
        y = max(130, cy + fh * 0.2 + depth * fh * 1.2)  # the far side passes above the head
        s = (1.0 + 0.12 * depth) * out_back((t - i * 0.08) / 0.45)
        label = pill(word, LIME if i % 2 == 0 else WHITE)
        x = max(label.width * 0.57 + 16, min(W - label.width * 0.57 - 16, x))
        chip = shadowed(label, 22, 130, 14)
        (front if depth > 0 else back).append((depth, chip, x, y, s))
    for _, c, x, y, s in sorted(back, key=lambda v: v[0]):
        paste_c(base, c, x, y, scale=s)
    base = Image.alpha_composite(base, person_layer(rgb, m))
    for _, c, x, y, s in sorted(front, key=lambda v: v[0]):
        paste_c(base, c, x, y, scale=s)
    return base


def float_cards(t, rgb, m, head, o):
    cx, cy, fh = head
    frame = Image.fromarray(rgb)
    img = frame.convert("RGBA")
    spots = [(215, cy - fh * 0.55, -6), (W - 215, cy - fh * 0.9, 5), (W - 215, cy + fh * 1.0, -4), (215, cy + fh * 1.15, 4)]
    for i, (item, (x, y, ang)) in enumerate(zip(o.t, spots)):
        at = 0.1 + i * 0.35
        if t < at:
            continue
        k = out_back((t - at) / 0.5)
        big, _, sub = item.partition(":")
        y = max(200, min(H - 460, y)) + 14 * math.sin(t * 2.4 + i * 2)
        c = glass(frame, (int(x - 180), int(y - 140), int(x + 180), int(y + 140)))
        d = ImageDraw.Draw(c)
        d.text((180, 115), big, font=fit(big, ANTON, 320, 136), fill=LIME, anchor="mm")
        d.text((180, 225), sub, font=fit(sub, SANS, 320, 34), fill=WHITE, anchor="mm")
        paste_c(img, shadowed(c, 40, 170, 26), x, y, scale=k, angle=ang * k)
    return img


def glass_chart(t, rgb, m, head, o):
    """--text "Title|Name:value|Name:value|..." """
    cx, cy, fh = head
    frame = Image.fromarray(rgb)
    img = frame.convert("RGBA")
    rows = [r.rpartition(":") for r in o.t[1:]][:4]
    try:
        bars = [(n, float(v.replace(",", ""))) for n, _, v in rows]
    except ValueError:
        bars = []
    if not bars or min(v for _, v in bars) < 0:
        sys.exit('glass-chart needs --text "Title|Name:number|Name:number"')
    cw, ch = 940, 190 + 112 * len(bars)
    x0, y0 = (W - cw) // 2, below_chin(cy, fh, ch)
    c = glass(frame, (x0, y0, x0 + cw, y0 + ch), 48)
    d = ImageDraw.Draw(c)
    d.text((50, 70), o.t[0], font=fit(o.t[0], SANS, 840, 46), fill=WHITE, anchor="lm")
    top = max(v for _, v in bars) or 1
    low = min(v for _, v in bars)
    for i, (name, v) in enumerate(bars):
        y = 150 + i * 112
        k = ease((t - 0.35 - i * 0.3) / 0.7)
        d.text((50, y + 31), name, font=fit(name, SANS, 230, 36), fill=WHITE, anchor="lm")
        d.rounded_rectangle((300, y, 730, y + 62), 31, fill=(255, 255, 255, 40))
        length = max(62, 430 * v / top) * k
        if length > 4:
            d.rounded_rectangle((300, y, 300 + length, y + 62), 31, fill=LIME if v == low else (255, 255, 255, 235))
        d.text((900, y + 31), f"{int(v * k):,}", font=font(ANTON, 54), fill=LIME if v == low else WHITE, anchor="rm")
    paste_c(img, shadowed(c, 45, 180, 30), W / 2, y0 + ch / 2 + (1 - ease(t / 0.5)) * 160,
            scale=0.85 + 0.15 * out_back(t / 0.55), alpha=clamp(t / 0.25))
    return img


def cutout_sticker(t, rgb, m, head, o):
    cx, cy, fh = head
    k = ease(t / 0.35)
    grey = cv2.cvtColor(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    dark = cv2.GaussianBlur(grey, (0, 0), 1 + 5 * k)
    img = video((dark * (1 - 0.55 * k)).astype(np.uint8))
    shape = solid(m)
    grow = cv2.dilate(shape, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45)))
    noise = cv2.resize(np.random.default_rng(7).random((H // 10, W // 10)).astype(np.float32), (W, H))
    torn = np.where(noise > 0.52, cv2.dilate(grow, np.ones((15, 15), np.uint8)), grow).astype(np.uint8)
    paper = blank(colour=(250, 248, 242, 0))
    paper.putalpha(Image.fromarray(torn))
    img = Image.alpha_composite(img, shadowed(paper, 35, int(180 * k), 20).crop((70, 70, 70 + W, 70 + H)))
    img = Image.alpha_composite(img, person_layer(rgb, np.maximum(m, shape / 255.0)))
    if t > 0.45:
        lab = pill(o.t[0], LIME, size=150, pad=50, height=230, name=ANTON)
        paste_c(img, shadowed(lab), W / 2, below_chin(cy, fh, 230) + 200,
                scale=1.6 - 0.6 * out_back((t - 0.45) / 0.4), angle=-5)
    return img


def magazine_cover(t, rgb, m, head, o):
    """--text "MASTHEAD|line 1|line 2|line 3" """
    cx, cy, fh = head
    k = ease(t / 0.5)
    img = shade_top(video(rgb), 0.5 * k)
    title = big_word(o.t[0].upper(), 1000, 340, WHITE, WHITE)
    paste_c(img, title, W / 2, 100 + (title.height - 96) / 2 - (1 - k) * 200, alpha=clamp(t / 0.3))
    img = Image.alpha_composite(img, person_layer(rgb, m))
    d = ImageDraw.Draw(img)
    top = below_chin(cy, fh, 620) + 60
    for i, line in enumerate(o.t[1:4]):
        a = ease((t - 0.4 - i * 0.2) / 0.4)
        lab = blank((720, 150))
        ld = ImageDraw.Draw(lab)
        ld.rectangle((0, 20, 14, 130), fill=LIME)
        ld.text((42, 75), line, font=fit(line, SERIF, 650, 96), fill=WHITE, anchor="lm")
        paste_c(img, shadowed(lab, 14, 220, 6), 430 - (1 - a) * 200, top + i * 170, alpha=a)
    if t > 1.0:
        bar = blank((250, 130), WHITE + (255,))
        bd, x = ImageDraw.Draw(bar), 14
        for w in np.random.default_rng(3).integers(3, 10, 40):
            if x + w > 236:
                break
            bd.rectangle((x, 14, x + w, 116), fill=INK)
            x += w + 5
        paste_c(img, bar, W - 175, H - 130, alpha=ease((t - 1.0) / 0.3))
    ImageDraw.Draw(img).rectangle((28, 28, W - 29, H - 29), outline=(255, 255, 255, int(220 * k)), width=6)
    return img


def spotlight(t, rgb, m, head, o):
    cx, cy, fh = head
    k = ease(t / 0.35)
    lit = rgb.astype(np.float32)
    keep = m[..., None]
    dark = lit * (1 - 0.86 * k)
    out = (dark * (1 - keep) + lit * keep).astype(np.uint8)
    img = video(out)
    beam = Image.new("L", (W, H), 0)
    ImageDraw.Draw(beam).polygon([(cx - 90, -40), (cx + 90, -40), (cx + 560, H), (cx - 560, H)], fill=int(60 * k))
    light = blank(colour=(255, 236, 200, 0))
    light.putalpha(beam.filter(ImageFilter.GaussianBlur(45)))
    img = Image.alpha_composite(img, light)
    if t > 0.4:
        paste_c(img, shadowed(pill(o.t[0], WHITE, size=60, height=140)), W / 2, below_chin(cy, fh, 140) + 280,
                scale=out_back((t - 0.4) / 0.4))
    return img


def neon_outline(t, rgb, m, head, o):
    img = video((rgb * (1 - 0.35 * ease(t / 0.4))).astype(np.uint8))
    shape = cv2.dilate(solid(m), np.ones((17, 17), np.uint8))
    contours, _ = cv2.findContours(cv2.copyMakeBorder(shape, 0, 40, 0, 0, cv2.BORDER_CONSTANT), cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_NONE)
    line = np.zeros((H, W), np.uint8)
    if contours:
        pts = max(contours, key=cv2.contourArea)
        start = int(np.argmax(pts[:, 0, 1] * 10000 - pts[:, 0, 0]))  # begin at the bottom left
        pts = np.roll(pts, -start, axis=0)
        n = max(2, int(len(pts) * ease(t / 1.2)))
        cv2.polylines(line, [pts[:n]], False, 255, 11, cv2.LINE_AA)
    glow = cv2.GaussianBlur(line, (0, 0), 24)
    halo = blank(colour=LIME + (0,))
    halo.putalpha(Image.fromarray(np.clip(glow * 3.0, 0, 255).astype(np.uint8)))
    core = blank(colour=(244, 255, 220, 0))
    core.putalpha(Image.fromarray(line))
    img = Image.alpha_composite(Image.alpha_composite(img, halo), core)
    return Image.alpha_composite(img, person_layer(rgb, m))


def clone_me(t, rgb, m, head, o):
    cx, cy, fh = head
    k = out_back(t / 0.7)
    img = video((rgb * (1 - 0.45 * ease(t / 0.4))).astype(np.uint8))
    for side, lag in ((-1, 12), (1, 6)):
        past_rgb, past_m = o.past(lag)
        a = past_m.copy()  # fade each copy out below the chest, so no table edges show
        a *= np.clip((cy + fh * 2.1 - np.arange(H)) / (fh * 0.7), 0, 1)[:, None]
        copy = person_layer(past_rgb, a).resize((int(W * 0.82), int(H * 0.82)), Image.LANCZOS)
        x = cx + side * 390 * k - 0.82 * cx
        y = (cy - fh * 0.12) - 0.82 * cy
        paste_c(img, copy, x + copy.width / 2, y + copy.height / 2, alpha=0.88)
    img = Image.alpha_composite(img, person_layer(rgb, m))
    if t > 0.6:
        paste_c(img, shadowed(pill(o.t[0], LIME, size=60, height=140)), W / 2, below_chin(cy, fh, 140) + 330,
                scale=out_back((t - 0.6) / 0.4))
    return img


def pop_out(t, rgb, m, head, o):
    cx, cy, fh = head
    k = ease(t / 0.6)
    top = int((cy - fh * 0.2) * k)
    side, bottom = int(90 * k), H - int(230 * k)
    img = blank(colour=INK + (255,))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((side, top, W - side, bottom), int(56 * k), fill=255)
    img.paste(video(rgb), (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((side, top, W - side, bottom), int(56 * k), outline=WHITE, width=max(1, int(12 * k)))
    who = person_layer(rgb, m)
    above = Image.new("L", (W, H), 0)
    ImageDraw.Draw(above).rectangle((0, 0, W, bottom - 14), fill=255)
    a = np.minimum(np.array(who.getchannel("A")), np.array(above))
    a[top:, :side + 12] = 0
    a[top:, W - side - 12:] = 0
    who.putalpha(Image.fromarray(a))
    img = Image.alpha_composite(img, who)
    if t > 0.6:
        paste_c(img, pill(o.t[0], LIME, size=64, height=140), W / 2, H - 120, scale=out_back((t - 0.6) / 0.4))
    return img


def split_screen(t, rgb, m, head, o):
    """--text "Small line|BIG LINE" """
    cx, cy, fh = head
    k = ease(t / 0.55)
    panel = 800
    push = int(max(0, panel + 40 - (cy - fh * 0.85)) * k)
    img = blank(colour=INK + (255,))
    img.paste(video(rgb), (0, push))
    top = blank((W, panel), LIME + (255,))
    d = ImageDraw.Draw(top)
    for x in range(0, W, 90):
        d.line((x, 0, x, panel), fill=(0, 0, 0, 22), width=2)
    for y in range(0, panel, 90):
        d.line((0, y, W, y), fill=(0, 0, 0, 22), width=2)
    small, big = (o.t + [""])[:2]
    a = ease((t - 0.35) / 0.4)
    d.text((W / 2, 250 + (1 - a) * 60), small, font=fit(small, SERIF, 920, 130), fill=INK, anchor="mm")
    word = big.upper()
    b = ease((t - 0.55) / 0.4)
    d.text((W / 2, 500 + (1 - b) * 90), word, font=fit(word, ANTON, 960, 270),
           fill=INK + (int(255 * b),), anchor="mm")
    img.alpha_composite(top, (0, int(-panel * (1 - k))))
    return img


def glow_card(t, rgb, m, head, o):
    """--text "Small line|BIG WORD" """
    k = ease(t / 0.6)
    img = blank(colour=INK + (255,))
    w, h = int(W - 420 * k), int(H - 820 * k)
    x, y = (W - w) // 2, int(690 * k)
    cx, cy, fh = head
    crop_top = int(max(0, min(H - h, cy - h * 0.34)))
    crop_left = (W - w) // 2
    card = video(rgb).crop((crop_left, crop_top, crop_left + w, crop_top + h))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), int(60 * k), fill=255)
    card.putalpha(mask)
    halo = blank()
    ImageDraw.Draw(halo).rounded_rectangle((x, y, x + w, y + h), int(60 * k), outline=LIME + (255,), width=34)
    img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(40)))
    img.alpha_composite(card, (x, y))
    ImageDraw.Draw(img).rounded_rectangle((x, y, x + w, y + h), int(60 * k), outline=LIME, width=7)
    small, big = (o.t + [""])[:2]
    a = ease((t - 0.4) / 0.4)
    head_line = blank((1000, 170))
    ImageDraw.Draw(head_line).text((500, 85), small, font=fit(small, SERIF, 940, 125), fill=WHITE, anchor="mm")
    paste_c(img, head_line, W / 2, 190, alpha=a)
    word = big_word(big.upper(), 940, 300, LIME, LIME) if big else None
    if word:
        paste_c(img, word, W / 2, 450, scale=out_back((t - 0.55) / 0.45))
    return img


def comment_type(t, rgb, m, head, o):
    """--text "KEYWORD|line under the box" """
    cx, cy, fh = head
    img = video(rgb)
    word = o.t[0]
    y = below_chin(cy, fh, 420) + 200
    box = blank((900, 170))
    d = ImageDraw.Draw(box)
    d.rounded_rectangle((0, 0, 899, 169), 85, fill=WHITE)
    typed = word[:int(clamp((t - 0.6) / 1.0) * len(word) + 0.001)]
    f = fit(word, SANS, 520, 70)
    d.text((70, 86), typed or "Add a comment", font=f if typed else font(SANS, 46),
           fill=INK if typed else (150, 150, 150), anchor="lm")
    if typed and int(t * 3) % 2 == 0:
        x = 70 + f.getlength(typed) + 8
        d.rectangle((x, 46, x + 6, 126), fill=(40, 90, 220))
    pressed = t > 1.9
    d.rounded_rectangle((660, 22, 878, 148), 63, fill=LIME if pressed else (40, 90, 220))
    d.text((769, 86), "Sent" if pressed else "Post", font=font(SANS, 46), fill=INK if pressed else WHITE, anchor="mm")
    k = out_back(t / 0.45)
    paste_c(img, shadowed(box, 35, 180, 24), W / 2, y, scale=k)
    top = blank((900, 190))
    ImageDraw.Draw(top).text((450, 95), "Comment", font=font(SERIF, 160), fill=WHITE, anchor="mm")
    paste_c(img, shadowed(top, 20, 230, 8), W / 2, y - 170, alpha=ease((t - 0.2) / 0.3))
    if len(o.t) > 1 and pressed:
        paste_c(img, shadowed(pill(o.t[1], INK, WHITE, 42, height=100)), W / 2, y + 170,
                scale=out_back((t - 2.0) / 0.4))
    return img


def tick_list(t, rgb, m, head, o):
    """--text "Title|item|item|item" """
    cx, cy, fh = head
    frame = Image.fromarray(rgb)
    img = frame.convert("RGBA")
    items = o.t[1:5]
    cw, ch = 900, 180 + 135 * len(items)
    y0 = below_chin(cy, fh, ch)
    c = glass(frame, ((W - cw) // 2, y0, (W + cw) // 2, y0 + ch), 48)
    d = ImageDraw.Draw(c)
    d.text((50, 72), o.t[0], font=fit(o.t[0], SANS, 800, 48), fill=LIME, anchor="lm")
    for i, item in enumerate(items):
        y = 140 + i * 135
        at = 0.5 + i * (o.dur * 0.6 / max(1, len(items)))
        done = t > at
        d.rounded_rectangle((40, y, cw - 40, y + 112), 28, fill=(255, 255, 255, 235) if done else (255, 255, 255, 36))
        d.ellipse((64, y + 22, 132, y + 90), fill=LIME if done else (255, 255, 255, 60))
        if done:
            p = clamp((t - at) / 0.2)
            d.line([(80, y + 57), (93, y + 71)] + ([(118, y + 42)] if p > 0.5 else []), fill=INK, width=10,
                   joint="curve")
        d.text((165, y + 58), item, font=fit(item, SANS, 620, 42), fill=INK if done else WHITE, anchor="lm")
    paste_c(img, shadowed(c, 45, 180, 30), W / 2, y0 + ch / 2 + (1 - ease(t / 0.5)) * 160, alpha=clamp(t / 0.25))
    return img


# name: (function, default text, one line for the list)
EFFECTS = {
    "behind-word": (behind_word, "VOICE|clone your", "A huge word rises behind your head"),
    "magazine-cover": (magazine_cover, "CREATOR|The free voice tool|600+ languages|Runs on your PC", "You become a magazine cover"),
    "count-up": (count_up, "stars on GitHub", "A giant number counts up behind you"),
    "orbit": (orbit, "Free|Telugu|600+ languages|Open source|Your voice|On your PC", "Words circle around you, behind and in front"),
    "clone-me": (clone_me, "3x the output", "Two copies of you slide out from behind"),
    "pop-out": (pop_out, "Watch this", "Your head breaks out of a frame"),
    "neon-outline": (neon_outline, "", "A glowing line draws around you"),
    "cutout-sticker": (cutout_sticker, "100% FREE", "Black and white room, torn paper outline, a sticker"),
    "spotlight": (spotlight, "Listen to this", "The lights go out, you stay lit"),
    "float-cards": (float_cards, "$0:no monthly fee|600+:languages|18k:GitHub stars", "Glass cards pop in around you"),
    "glass-chart": (glass_chart, "Cost per month (example)|Tool A:22|Tool B:11|This one:0", "A chart grows under your chin"),
    "tick-list": (tick_list, "Setup in 3 steps|Install it|Add your voice|Type your text", "A checklist ticks off"),
    "split-screen": (split_screen, "clone your voice|for free", "A headline panel drops in and you move down"),
    "glow-card": (glow_card, "one tool, every|language", "You shrink into a glowing card"),
    "comment-type": (comment_type, "VOICE|and I will send the link", "A comment box types your keyword"),
}


class Options:
    def __init__(self, name, text, to, dur):
        self.t = [p.strip() for p in (text if text is not None else EFFECTS[name][1]).split("|")]
        self.to, self.dur = to, dur
        self.history = []

    def past(self, frames_ago):
        return self.history[max(0, len(self.history) - 1 - frames_ago)]


def render(name, src, person, out=None, start=0.0, dur=3.0, text=None, to=18000, still=None, poster=None):
    fn = EFFECTS[name][0]
    frames = read_frames(src, start, dur)
    o = Options(name, text, to, len(frames) / FPS)
    head = tuple(np.median(np.array([person.head(f) for f in frames[::5]]), axis=0))  # one steady anchor
    shot = int(len(frames) * 0.78)
    enc = None
    if not still:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-ss", str(start), "-t", str(dur), "-i", src,
                                "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-shortest", str(out)], stdin=subprocess.PIPE)
    prev = None
    wanted = range(max(0, shot - 12), shot + 1) if still else range(len(frames))
    for i in wanted:
        m = person.matte(frames[i])
        prev = m if prev is None else 0.75 * m + 0.25 * prev
        o.history.append((frames[i], prev))
        del o.history[:-20]
        if still and i != shot:
            continue
        img = fn(i / FPS, frames[i], prev, head, o).convert("RGB")
        if still:
            img.save(still, quality=92)
        else:
            if i == shot and poster:
                img.save(poster, quality=92)
            enc.stdin.write(img.tobytes())
    if enc:
        enc.stdin.close()
        if enc.wait():
            sys.exit("ffmpeg could not write the video")


def main():
    ap = argparse.ArgumentParser(description="Single video effects for talking-head clips")
    ap.add_argument("effect", help="effect name, or 'list'")
    ap.add_argument("video", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=3.0)
    ap.add_argument("--text", help="your words, parts split by |")
    ap.add_argument("--to", type=int, default=18000, help="target number for count-up")
    ap.add_argument("--still", help="save one check picture instead of a video")
    a = ap.parse_args()
    if not 0 < a.dur <= 10:
        sys.exit("--dur must be between 0 and 10 seconds; an effect is short")
    if a.effect == "list":
        for n, (_, text, what) in EFFECTS.items():
            print(f"{n:16} {what}. Default text: {text}")
        return
    if a.effect not in EFFECTS or not a.video:
        sys.exit("Use: fx.py NAME video.mp4   (fx.py list shows the names)")
    out = a.out or str(Path(a.video).with_name(f"{Path(a.video).stem}_{a.effect}.mp4"))
    render(a.effect, a.video, Person(), out, a.start, a.dur, a.text, a.to, a.still)
    print(a.still or out)


if __name__ == "__main__":
    main()
