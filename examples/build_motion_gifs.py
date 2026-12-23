"""Build GitHub-sized animated GIFs and a still contact sheet from Blender frames."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "motion-previews"
MOVES = (
    ("IN", "01  Dolly In"), ("ZOOM", "02  Optical Zoom"),
    ("OUT", "03  Dolly Out"), ("ORBIT", "04  Orbit"),
    ("TRUCK", "05  Truck"), ("CRANE", "06  Crane"),
    ("TRACK", "07  Tracking"), ("HAND", "08  Handheld"),
    ("FPV", "09  FPV"), ("VERTIGO", "10  Dolly Zoom"),
    ("RACK", "11  Rack Focus"), ("DIAGONAL", "12  Diagonal Out"),
)

WIDTH, HEIGHT, FRAMES, FPS = 160, 284, 9, 8
FONT = ImageFont.load_default()
cards = []
total = 0
for kind, label in MOVES:
    paths = [OUT / f"{kind.lower()}_{i:02d}.png" for i in range(FRAMES)]
    if not all(path.is_file() for path in paths):
        missing = [p.name for p in paths if not p.is_file()]
        raise FileNotFoundError(f"{kind}: missing {missing}")
    images = []
    for path in paths:
        with Image.open(path) as source:
            image = source.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        images.append(image)
    palette = images[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    indexed = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
    target = OUT / f"{kind.lower()}.gif"
    indexed[0].save(target, save_all=True, append_images=indexed[1:], duration=1000 // FPS,
                    loop=0, optimize=True, disposal=2)
    cards.append((label, images[4]))
    total += 1
    print(f"GIF {target.name} {target.stat().st_size} bytes")

cols, card_w, card_h, gutter, title_h = 3, 184, HEIGHT + 28, 12, 34
rows = (len(cards) + cols - 1) // cols
sheet = Image.new("RGB", (cols * card_w + (cols + 1) * gutter,
                          rows * card_h + (rows + 1) * gutter), "#101820")
draw = ImageDraw.Draw(sheet)
for i, (label, image) in enumerate(cards):
    x = gutter + (i % cols) * (card_w + gutter)
    y = gutter + (i // cols) * (card_h + gutter)
    draw.text((x, y), label, fill="#eef4f8", font=FONT)
    sheet.paste(image, (x, y + title_h))
overview = OUT / "motion-overview.png"
sheet.save(overview, optimize=True)
print(f"OVERVIEW {overview} {sheet.size} {overview.stat().st_size} bytes")
print(f"PASS {total} animations, {total * FRAMES} decoded source frames")
