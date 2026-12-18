"""
tools/make_space.py - Draws VLF's "Lost in Space" background with Pillow.

    python tools/make_space.py          -> writes static/img/space.jpg

A purple-blue galaxy with a bright glowing centre, tilted rings, soft nebula
clouds and stars. Everything is drawn here from random shapes with a FIXED
seed, so running it again gives exactly the same picture and there's no
third-party image (and no licence to worry about).

Want a different photo instead? Put your own picture at static/img/space.jpg
(and credit its source in README.md). The site uses whatever is there.
"""
import os
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

WIDTH, HEIGHT = 2400, 1500
CENTRE = (1200, 640)          # where the galaxy's bright core sits
TILT = -12                    # degrees the galaxy disc and rings are tilted
SEED = 2026

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "static", "img", "space.jpg")


def layer():
    return Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))


def ellipse_box(cx, cy, rx, ry):
    return (cx - rx, cy - ry, cx + rx, cy + ry)


def tilted(img):
    return img.rotate(TILT, resample=Image.BICUBIC, center=CENTRE)


def make_space(rng):
    # 1. Deep space: a dark navy-to-indigo gradient
    gradient = Image.linear_gradient("L").resize((WIDTH, HEIGHT))
    picture = ImageOps.colorize(gradient, (6, 7, 22), (14, 11, 40)).convert("RGBA")

    # 2. Nebula clouds: many soft coloured blobs, heavily blurred
    clouds = layer()
    draw = ImageDraw.Draw(clouds)
    colours = [(98, 70, 220), (60, 90, 230), (150, 70, 210), (40, 60, 160), (120, 100, 255)]
    for _ in range(95):
        x = rng.gauss(CENTRE[0], 650)
        y = rng.gauss(CENTRE[1], 380)
        rx, ry = rng.uniform(80, 360), rng.uniform(50, 220)
        r, g, b = rng.choice(colours)
        draw.ellipse(ellipse_box(x, y, rx, ry), fill=(r, g, b, rng.randint(30, 80)))
    picture = Image.alpha_composite(picture, clouds.filter(ImageFilter.GaussianBlur(90)))

    # 3. Galaxy disc: stacked ellipses, brighter and whiter towards the centre
    disc = layer()
    draw = ImageDraw.Draw(disc)
    steps = 40
    for i in range(steps):
        t = i / (steps - 1)                       # 0 = outer edge, 1 = core
        rx = 980 * (1 - t) + 40
        ry = rx * 0.30
        r = int(110 + 130 * t)
        g = int(60 + 170 * t)
        b = int(230 + 25 * t)
        draw.ellipse(ellipse_box(*CENTRE, rx, ry), fill=(r, g, b, int(16 + 30 * t)))
    picture = Image.alpha_composite(picture, tilted(disc.filter(ImageFilter.GaussianBlur(45))))

    # 4. Rings: thin bright ellipses, slightly blurred, tilted with the disc
    rings = layer()
    draw = ImageDraw.Draw(rings)
    for rx in [430, 560, 690, 820, 960, 1110]:
        ry = rx * 0.27
        width = rng.randint(3, 6)
        colour = rng.choice([(185, 167, 255), (150, 170, 255), (205, 190, 255)])
        draw.ellipse(ellipse_box(*CENTRE, rx, ry), outline=colour + (rng.randint(70, 130),), width=width)
    rings = rings.filter(ImageFilter.GaussianBlur(2.5))
    glow = rings.filter(ImageFilter.GaussianBlur(14))
    picture = Image.alpha_composite(picture, tilted(glow))
    picture = Image.alpha_composite(picture, tilted(rings))

    # 5. The bright glowing core: a wide violet halo, then brighter, whiter
    #    and smaller glows on top of each other
    for rx, ry, colour, blur in [
        (760, 400, (123, 108, 246, 80), 170),
        (420, 260, (150, 125, 255, 120), 120),
        (210, 135, (215, 200, 255, 175), 65),
        (75, 50, (255, 252, 255, 245), 20),
    ]:
        core = layer()
        ImageDraw.Draw(core).ellipse(ellipse_box(*CENTRE, rx, ry), fill=colour)
        picture = Image.alpha_composite(picture, core.filter(ImageFilter.GaussianBlur(blur)))

    # 6. Stars: lots of tiny ones, some brighter ones with a little glow
    stars = layer()
    draw = ImageDraw.Draw(stars)
    for _ in range(2600):
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        tint = rng.choice([(255, 255, 255), (220, 215, 255), (200, 220, 255), (255, 235, 220)])
        draw.point((x, y), fill=tint + (rng.randint(80, 230),))
    bright = layer()
    draw = ImageDraw.Draw(bright)
    for _ in range(120):
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        size = rng.uniform(1.2, 2.6)
        draw.ellipse(ellipse_box(x, y, size, size), fill=(255, 255, 255, 230))
    picture = Image.alpha_composite(picture, stars)
    picture = Image.alpha_composite(picture, bright.filter(ImageFilter.GaussianBlur(3)))
    picture = Image.alpha_composite(picture, bright)
    # The site lays a 55% dark overlay on top, so the picture itself is made
    # bright and colourful enough to still glow through it
    picture = ImageEnhance.Brightness(picture.convert("RGB")).enhance(1.55)
    return ImageEnhance.Color(picture).enhance(1.25)


def main():
    picture = make_space(random.Random(SEED))
    picture.save(OUT, "JPEG", quality=84, optimize=True, progressive=True)
    print(f"Saved {OUT} ({os.path.getsize(OUT) // 1024} KB, {WIDTH}x{HEIGHT})")


if __name__ == "__main__":
    main()
