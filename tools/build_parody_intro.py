"""Render the NTSC-style boot reel, reduced-motion poster and menu logo.

Run with Pillow, NumPy, fontTools, Brotli, ffmpeg, and either macOS supplemental or DejaVu fonts.
The isolated disc title reveal and custom voice takes live beside this script.
"""

import functools
import math
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools/intro"
OUT = ROOT / "web/client/ui/img"
SIZE = (640, 464)
FPS = 25
# Cuts measured on the linked 40-second NTSC startup. The playable menu is the last shot.
PUBLISHER, DEVELOPER, TITLE, LOADING, MENU = 3.6, 8.5, 12.5, 17.7, 24.2
SUBTITLE = "ARTIFICIAL BELLIGERENCE"


@functools.lru_cache(None)
def font(size, style="bold"):
    names = {
        "bold": ("Arial Bold.ttf", "DejaVuSans-Bold.ttf"),
        "black": ("Arial Black.ttf", "DejaVuSans-Bold.ttf"),
        "serif": ("Times New Roman Bold.ttf", "DejaVuSerif-Bold.ttf"),
    }
    for base, name in zip(
        ("/System/Library/Fonts/Supplemental", "/usr/share/fonts/truetype/dejavu"),
        names[style],
    ):
        path = Path(base, name)
        if path.exists():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError("Install DejaVu fonts before rendering the intro.")


def line(im, y, words, size, fill, style="bold", **kwargs):
    ImageDraw.Draw(im).text(
        (320, y), words, font=font(size, style), fill=fill, anchor="mm", **kwargs
    )


@functools.lru_cache(None)
def game_font(size):
    data = BytesIO()
    source = TTFont(ROOT / "web/client/ui/crash-bash-menu.woff2")
    source.flavor = None
    source.save(data)
    data.seek(0)
    return ImageFont.truetype(data, size)


@functools.lru_cache(None)
def letters(word, size, top, bottom):
    face = game_font(size)
    mask = Image.new("L", (round(face.getlength(word)) + 32, size * 2))
    ImageDraw.Draw(mask).text((10, 0), word, fill=255, font=face)
    mask = mask.crop(mask.getbbox())
    slab = Image.new("RGBA", (mask.width + 13, mask.height + 13))
    for z in range(8, -1, -1):
        slab.paste("#462022" if z > 3 else "#973d26", (9 - z, 2 + z), mask)
    gradient = Image.new("RGB", mask.size)
    gd = ImageDraw.Draw(gradient)
    for y in range(mask.height):
        k = y / max(1, mask.height - 1)
        color = tuple(round(v) for v in np.array(top) * (1 - k) + np.array(bottom) * k)
        gd.line((0, y, mask.width, y), fill=color)
    slab.paste("#fff2bb", (8, 0), mask)
    slab.paste(gradient, (9, 2), mask)
    return slab


@functools.lru_cache(None)
def continents():
    earth = Image.new("L", (360, 180))
    draw = ImageDraw.Draw(earth)
    for polygon in [
        [
            (-166, 66),
            (-132, 72),
            (-64, 60),
            (-54, 49),
            (-81, 27),
            (-96, 18),
            (-115, 29),
            (-124, 48),
        ],
        [(-82, 12), (-54, 10), (-36, -6), (-50, -29), (-70, -55), (-79, -11)],
        [
            (-17, 34),
            (8, 37),
            (35, 31),
            (52, 11),
            (31, -29),
            (18, -35),
            (8, -6),
            (-15, 10),
        ],
        [
            (-11, 36),
            (0, 56),
            (30, 71),
            (87, 75),
            (163, 60),
            (143, 40),
            (109, 15),
            (88, 23),
            (77, 8),
            (58, 25),
            (34, 33),
        ],
        [(111, -22), (132, -12), (154, -26), (147, -39), (117, -34)],
        [(-54, 60), (-28, 70), (-28, 82), (-62, 82)],
    ]:
        draw.polygon([(x + 180, 90 - y) for x, y in polygon], fill=1)
    return np.asarray(earth)


def publisher(t):
    im = Image.new("RGB", SIZE, "#f7f5ed")
    y, x = np.mgrid[-75:76, -75:76] / 75
    z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    lon = (np.degrees(np.arctan2(x, z)) + t * 25 - 32 + 180) % 360
    lat = np.degrees(np.arcsin(-y))
    land = continents()[(90 - lat).astype(int).clip(0, 179), lon.astype(int)]
    light = np.clip(0.48 - 0.26 * x - 0.38 * y + 0.24 * z, 0, 1)
    value = np.where(land, 75 + 166 * light, 15 + 51 * light)
    grid = ((lon % 30 < 1.6) | (lat % 20 < 1.2)) & (land == 0)
    value[grid] += 65
    value = (np.floor(value.clip(0, 255) / 12) * 12).astype("uint8")
    globe = (
        Image.fromarray(value)
        .convert("RGB")
        .resize((188, 188), Image.Resampling.NEAREST)
    )
    alpha = Image.fromarray(((x * x + y * y <= 1) * 255).astype("uint8")).resize(
        globe.size, Image.Resampling.NEAREST
    )
    im.paste(globe, (226, 42), alpha)
    line(
        im,
        133,
        "UNSUPERVISED",
        55,
        "#101119",
        "serif",
        stroke_width=4,
        stroke_fill="#f7f5ed",
    )
    line(im, 252, "I N T E R A C T I V E   S T U D I O S", 19, "#1c2026")
    d = ImageDraw.Draw(im)
    d.line((118, 279, 522, 279), fill="#353338", width=2)
    line(im, 317, "Every fighter passed our safety benchmark.", 21, "#20212a", "serif")
    line(im, 349, "The benchmark was opening a crate.", 20, "#20212a", "serif")
    return im


def gpu_partner(im, t):
    # A literal stack of graphics cards hiding under a single coat and hat.
    d = ImageDraw.Draw(im)
    for y in [299, 313, 327]:
        d.polygon([(286, y), (337, y - 4), (349, y), (298, y + 6)], fill="#579a78")
        d.polygon([(298, y + 6), (349, y), (349, y + 8), (298, y + 14)], fill="#152b30")
        for j in range(4):
            d.line((305 + j * 7, y + 7, 308 + j * 7, y + 11), fill="#cc9754", width=2)
    d.polygon(
        [(287, 308), (307, 326), (333, 321), (349, 304), (360, 354), (280, 361)],
        fill="#8f6646",
    )
    d.polygon([(286, 308), (309, 326), (319, 350), (300, 335)], fill="#d59a5d")
    d.polygon([(347, 309), (335, 329), (317, 350), (326, 325)], fill="#5f4037")
    d.polygon(
        [
            (286, 293),
            (301, 288),
            (305, 276),
            (325, 270),
            (337, 285),
            (351, 289),
            (332, 299),
            (306, 301),
        ],
        fill="#b28759",
    )
    d.polygon(
        [(286, 293), (316, 292), (351, 289), (339, 298), (301, 304)], fill="#443133"
    )
    d.rectangle((318, 302, 333, 305), fill="#ffce65" if int(t * 4) % 5 else "#c89c51")


def developer(t, sky):
    im = sky.copy()
    colors = [
        (255, 106, 95),
        (255, 167, 72),
        (255, 213, 65),
        (193, 236, 68),
        (93, 229, 135),
        (63, 219, 204),
        (93, 201, 249),
        (146, 157, 252),
        (210, 129, 234),
        (250, 124, 180),
    ]
    for i, (ch, color) in enumerate(zip("OVERCOMMIT", colors)):
        k = min(1, max(0, (t - i * 0.082) / 0.53))
        if not k:
            continue
        glyph = letters(ch, 83, tuple(min(255, c + 65) for c in color), color)
        width = max(2, round(52 * (0.08 + 0.92 * abs(math.cos((1 - k) * 3.3)))))
        glyph = glyph.resize((width, 83), Image.Resampling.NEAREST)
        x = round(61 + i * 52 + (1 - k) ** 2 * (95 if i % 2 else -95))
        y = round(111 + (1 - k) ** 2 * (165 if i % 2 else -165))
        im.paste(glyph, (x, y), glyph)
        if k < 1:
            d = ImageDraw.Draw(im)
            for j in range(4):
                dx, dy = math.cos(j * 1.8 + i) * 14, math.sin(j * 1.8 + i) * 15
                px, py = x + 26 + dx, y + 80 + dy + j * 6
                d.polygon(
                    [
                        (px, py - 4),
                        (px + 2, py - 1),
                        (px + 5, py),
                        (px + 1, py + 1),
                        (px, py + 5),
                        (px - 1, py + 1),
                        (px - 4, py),
                        (px - 1, py - 1),
                    ],
                    fill=color,
                )
    if t > 1.15:
        line(im, 214, "E N T E R T A I N M E N T   S O F T W A R E", 16, "#eadcf7")
    if t > 1.85:
        line(im, 249, "in association with", 16, "#dac9e4", "serif")
        gpu_partner(im, t)
        line(
            im,
            387,
            "THREE GPUS IN A TRENCH COAT",
            23,
            "#ffde99",
            "serif",
            stroke_width=1,
            stroke_fill="#311b34",
        )
    return im


def ribbon(im, y):
    d = ImageDraw.Draw(im)
    d.polygon(
        [
            (25, y + 3),
            (57, y - 26),
            (580, y - 26),
            (617, y),
            (583, y + 32),
            (57, y + 32),
        ],
        fill="#390e2a",
    )
    d.polygon(
        [(25, y), (56, y - 28), (579, y - 28), (613, y), (579, y + 25), (57, y + 25)],
        fill="#e5892c",
    )
    d.polygon(
        [(32, y), (61, y - 23), (575, y - 23), (604, y), (575, y + 19), (61, y + 19)],
        fill="#3f254e",
    )
    d.line((61, y - 22, 575, y - 22), fill="#e9a68e", width=2)
    for cx in (53, 585):
        d.polygon([(cx - 3, y), (cx, y - 4), (cx + 4, y), (cx, y + 4)], fill="#ffcf62")
    typeface = letters(SUBTITLE, 44, (255, 255, 213), (255, 178, 39)).resize(
        (503, 38), Image.Resampling.LANCZOS
    )
    im.paste(typeface, (68, y - 20), typeface)


@functools.lru_cache(None)
def tunnel():
    return (
        Image.open(SRC / "loading-tunnel.webp")
        .convert("RGB")
        .resize((820, 820), Image.Resampling.NEAREST)
    )


def loading(t):
    im = (
        tunnel()
        .rotate(math.degrees(t * 1.1), resample=Image.Resampling.NEAREST)
        .crop((90, 178, 730, 642))
    )
    word = "TRAINING" if t < 2.5 else "OVERFITTING" if t < 4.65 else "SHIPPING ANYWAY"
    label = letters(word, 83, (255, 230, 48), (246, 75, 17))
    w = min(458, round(label.width * 0.82))
    label = label.resize(
        (w, round(62 + 10 * math.cos(t * 7.8))), Image.Resampling.NEAREST
    ).rotate(11 * math.sin(t * 2.62), Image.Resampling.NEAREST, expand=True)
    im.paste(
        label,
        (
            round((640 - label.width) / 2 + 11 * math.sin(t * 5.8)),
            round((464 - label.height) / 2 + 8 * math.cos(t * 3.3)),
        ),
        label,
    )
    return im


def render():
    sky = Image.open(SRC / "title-sky.webp").convert("RGB").resize(SIZE)
    logo = Image.open(SRC / "crash-bash.png").convert("RGBA")
    mark = Image.new("RGBA", (640, 289))
    mark.alpha_composite(logo.resize((614, 241), Image.Resampling.LANCZOS), (13, 0))
    ribbon(mark, 257)
    mark.save(OUT / "logo.png")
    with TemporaryDirectory() as folder:
        temp = Path(folder)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(SRC / "title-reveal.mp4"),
                "-vf",
                f"fps={FPS}",
                str(temp / "title-%03d.png"),
            ],
            check=True,
        )
        frames = [
            Image.open(path).convert("RGB") for path in sorted(temp.glob("title-*.png"))
        ]
        presenter = Image.new("RGB", SIZE)
        line(presenter, 218, "The Last Remaining Angel Investor", 25, "white")
        line(presenter, 252, "Regretfully Presents", 19, "white")
        # Master the voice and picture together. The game runs music on its separate slider.
        cues = [
            (SRC / "unsupervised.mp3", PUBLISHER + 0.55),
            (SRC / "overcommit.mp3", DEVELOPER + 1.12),
            (ROOT / "assets/audio/sfx/0273/4.mp3", TITLE + 0.65),
            (SRC / "artificial-belligerence.mp3", TITLE + 2.64),
        ]
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "640x464",
            "-framerate",
            str(FPS),
            "-i",
            "-",
        ]
        filters = []
        for i, (path, seconds) in enumerate(cues, 1):
            cmd += ["-i", str(path)]
            filters.append(
                f"[{i}:a]aresample=44100,adelay={round(seconds * 1000)}:all=1[a{i}]"
            )
        filters.append("[a1][a2][a3][a4]amix=inputs=4:normalize=0,apad[vo]")
        cmd += [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "0:v",
            "-map",
            "[vo]",
            "-t",
            str(MENU),
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            str(OUT / "title-intro.mp4"),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            for n in range(round(MENU * FPS)):
                t = n / FPS
                if t < PUBLISHER:
                    im = Image.blend(
                        Image.new("RGB", SIZE), presenter, min(1, t / 0.48)
                    )
                    if t > 1.5:
                        line(
                            im,
                            348,
                            "He thought this was a pitch deck.",
                            16,
                            "#bababa",
                            "serif",
                        )
                elif t < DEVELOPER:
                    im = publisher(t - PUBLISHER)
                elif t < TITLE:
                    im = developer(t - DEVELOPER, sky)
                elif t < LOADING:
                    age = t - TITLE
                    im = sky.copy()
                    reveal = frames[min(len(frames) - 1, int(age * FPS))].resize(
                        (564, 409), Image.Resampling.NEAREST
                    )
                    im.paste(reveal, (38, 1))
                    if age >= 2.64:
                        ribbon(
                            im, round(401 + 65 * max(0, 1 - (age - 2.64) / 0.18) ** 2)
                        )
                    if n == round((TITLE + 4.3) * FPS):
                        im.save(OUT / "title-intro.webp", quality=94)
                else:
                    im = loading(t - LOADING)
                enc.stdin.write(im.tobytes())
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("ffmpeg failed to encode the opening")


if __name__ == "__main__":
    render()
