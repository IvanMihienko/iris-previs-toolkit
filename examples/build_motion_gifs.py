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
    ("SPIRAL", "13  Spiral Push"), ("ORBIT_RISE", "14  Orbit Rise"),
    ("ARC_TILT", "15  Arc and Tilt"), ("PASS_BY", "16  Pass By"),
    ("ZIGZAG", "17  Zigzag"), ("REVEAL", "18  Reveal"),
    ("FACE_CUT", "19  Cut to Face"), ("WHIP_PAN", "20  Whip Pan"),
    ("INSERT", "21  Insert Shot"), ("PUSH_ORBIT", "22  Push Orbit"),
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
    for index, path in enumerate(paths):
        with Image.open(path) as source:
            image = source.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        # Preserve every sampled frame, including the intentional hold before a hard cut.
        image.putpixel((0, 0), ((index * 17) % 256, (index * 29) % 256, (index * 43) % 256))
        ImageDraw.Draw(image).rectangle((WIDTH - 12, HEIGHT - 10, WIDTH - 12 + index, HEIGHT - 8), fill=(255, 0, 255))
        images.append(image)
    palette_source = Image.new("RGB", (WIDTH, HEIGHT * len(images)))
    for index, image in enumerate(images):
        palette_source.paste(image, (0, index * HEIGHT))
    palette = palette_source.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    indexed = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
    target = OUT / f"{kind.lower()}.gif"
    indexed[0].save(target, save_all=True, append_images=indexed[1:], duration=1000 // FPS,
                    loop=0, optimize=False, disposal=2)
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
