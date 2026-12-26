# Turns the Blender renders into the files in public/. Needs Pillow.
# usage: python3 scripts/avatar-images.py <folder with still.png and f_*.png>
import glob
import sys

from PIL import Image, ImageDraw, ImageFont

src = sys.argv[1]
TILE, BG, INK, SOFT = (236, 232, 224, 255), (251, 250, 248, 255), (28, 27, 26), (102, 98, 92)
still = Image.open(f"{src}/still.png").convert("RGBA")


def on_tile(im, size, radius):
    big = Image.new("RGBA", (size * 4, size * 4), TILE)
    big.alpha_composite(im.resize(big.size, Image.LANCZOS))
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius * 4, fill=255)
    big.putalpha(mask)
    return big.resize((size, size), Image.LANCZOS)


def portrait(im):  # head and shoulders, close
    n = im.width
    return im.crop([round(n * v) for v in (0.12, 0.03, 0.88, 0.79)]).resize((432, 432), Image.LANCZOS)


portrait(still).save("public/avatar.webp", quality=85, method=6)
on_tile(still.crop((190, 40, 630, 480)), 96, 21).save("public/favicon.png")

og = Image.new("RGBA", (1200, 630), BG)
og.alpha_composite(on_tile(portrait(still), 340, 170), (100, 145))
draw = ImageDraw.Draw(og)
font = "/System/Library/Fonts/Helvetica.ttc"
draw.text((500, 255), "Shirish Veerabattini", font=ImageFont.truetype(font, 62, index=1), fill=INK)
draw.text((500, 340), "Engineering manager and staff engineer", font=ImageFont.truetype(font, 32), fill=SOFT)
og.convert("RGB").save("public/og.jpg", quality=88)

frames = [portrait(Image.open(f).convert("RGBA")).resize((352, 352), Image.LANCZOS) for f in sorted(glob.glob(f"{src}/f_*.png"))]
if frames:  # plays once, then rests on the last frame
    frames[0].save("public/avatar-hello.webp", save_all=True, append_images=frames[1:], duration=42, loop=1, quality=55, method=4)
