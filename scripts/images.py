# Makes the files in public/ from the portrait and the icon renders. Needs Pillow.
# usage: python3 scripts/images.py <portrait.png> <folder with the renders from scripts/icons.py>
import sys

from PIL import Image, ImageDraw, ImageFont

portrait, icons = Image.open(sys.argv[1]).convert("RGB"), sys.argv[2]
BG, INK, SOFT, ACCENT = (22, 21, 20), (239, 236, 231), (163, 158, 150), (232, 131, 58)
n = portrait.width
head = portrait.crop([round(n * v) for v in (0.11, 0, 0.91, 0.8)])  # head and collar
face = portrait.crop([round(n * v) for v in (0.21, 0.03, 0.81, 0.63)])


def rounded(im, size, radius):
    big = im.resize((size * 4, size * 4), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius * 4, fill=255)
    big.putalpha(mask)
    return big.resize((size, size), Image.LANCZOS)


head.resize((320, 320), Image.LANCZOS).save("public/portrait.webp", quality=88, method=6)
rounded(face, 96, 21).save("public/favicon.png")

og = Image.new("RGBA", (1200, 630), BG)
og.alpha_composite(rounded(head, 340, 50), (100, 145))
draw = ImageDraw.Draw(og)
font = "/System/Library/Fonts/Helvetica.ttc"
draw.text((500, 245), "Shirish Veerabattini", font=ImageFont.truetype(font, 62, index=1), fill=INK)
draw.text((500, 330), "Engineering manager and staff engineer", font=ImageFont.truetype(font, 32), fill=SOFT)
draw.rectangle((502, 396, 562, 400), fill=ACCENT)
og.convert("RGB").save("public/og.jpg", quality=90)

for name in ("me", "projects", "videos", "contact", "dice", "tv", "dial"):
    im = Image.open(f"{icons}/{name}.png").crop((60, 60, 420, 420))
    im.resize((240, 240), Image.LANCZOS).save(f"public/icons/{name}.webp", quality=88, method=6)
