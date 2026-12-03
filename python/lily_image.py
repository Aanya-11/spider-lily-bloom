#!/usr/bin/env python3
"""
Red spider lily + white butterfly on a dark background, drawn with Python.
Needs:  pip install pillow numpy
Run:    python lily_image.py            -> spider_lily.png
        python lily_image.py --seed 5   -> a different random flower
        python lily_image.py --gif      -> also saves spider_lily_bloom.gif
"""
import argparse
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1400, 1050      # final image size
SS = 2                 # supersampling (2 = smoother edges)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- curves
def curve(x0, y0, angle, length, curl, wig, phase, n=140):
    """Points of a petal/stamen centre line. Angle in radians, 0=right, up=+pi/2.
    Returns [(x, y, theta, u)] in pixel coords (y down)."""
    sgn = 1.0 if math.cos(angle) >= 0 else -1.0
    pts, x, y = [], x0, y0
    step = length / n
    for i in range(n):
        u = i / n
        th = angle + sgn * curl * u * u + wig * math.sin(u * 9 + phase) * u
        x += math.cos(th) * step
        y -= math.sin(th) * step
        pts.append((x, y, th, u))
    return pts


def ribbon(pts, width):
    """Left and right edge polygons of a ribbon following pts."""
    left, right = [], []
    for x, y, th, u in pts:
        # narrow at the base, widest ~35%, long thin pointed tip, slight ripple
        prof = math.sin(math.pi * clamp(u ** 0.65)) ** 0.8
        w = width * (0.15 + 0.85 * prof) * (1 - 0.35 * u)
        w *= 1 + 0.18 * math.sin(u * 22)
        nx, ny = -math.sin(th), -math.cos(th)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left, right


# --------------------------------------------------------------- drawing
def draw_petal(layer, pts, width, rng):
    d = ImageDraw.Draw(layer)
    left, right = ribbon(pts, width)
    poly = left + right[::-1]

    # body: deep red
    d.polygon(poly, fill=(165, 12, 28, 255))
    # inner lighter band for volume
    inner_l = [(lerp(a[0], b[0], 0.3), lerp(a[1], b[1], 0.3)) for a, b in zip(left, right)]
    inner_r = [(lerp(a[0], b[0], 0.7), lerp(a[1], b[1], 0.7)) for a, b in zip(left, right)]
    d.polygon(inner_l + inner_r[::-1], fill=(210, 28, 40, 255))

    # bright rim highlight on one edge (like the painted light in the reference)
    for i in range(6, len(left) - 6):
        u = pts[i][3]
        a = 255 if 0.08 < u < 0.92 else 120
        c = mix((255, 150, 130), (255, 70, 70), u)
        d.line([left[i - 1], left[i]], fill=c + (a,), width=max(2, int(width * 0.16)))
    # dark edge on the other side
    d.line(right, fill=(90, 0, 14, 255), width=max(2, int(width * 0.12)))


def draw_stamen(layer, pts, thick):
    d = ImageDraw.Draw(layer)
    xy = [(p[0], p[1]) for p in pts]
    d.line(xy, fill=(150, 8, 26, 255), width=thick + 2, joint="curve")
    d.line(xy, fill=(235, 55, 55, 255), width=thick, joint="curve")
    # curved dark anther at the tip
    x, y, th, _ = pts[-1]
    tip = [(x, y), (x + math.cos(th) * thick * 5, y - math.sin(th) * thick * 5)]
    d.line(tip, fill=(70, 4, 14, 255), width=thick * 3)
    r = thick * 2.2
    d.ellipse([x - r, y - r, x + r, y + r], fill=(120, 6, 20, 255))


def draw_stem(layer, x_top, y_top, x_bot, y_bot):
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(80):
        s = i / 79
        x = lerp(x_top, x_bot, s ** 1.3) + 22 * math.sin(s * 2.0)
        y = lerp(y_top, y_bot, s)
        pts.append((x, y))
    for k, (col, w) in enumerate([((18, 55, 36, 255), 26 * SS),
                                  ((34, 96, 58, 255), 18 * SS),
                                  ((70, 150, 92, 255), 7 * SS)]):
        off = k * 1.5 * SS
        d.line([(x - off, y) for x, y in pts], fill=col, width=w, joint="curve")


# ------------------------------------------------------------- butterfly
# Outlines traced from the butterfly in the reference photo (pixel coordinates
# of a 4x zoom of that photo). The body sits at BF_ANCHOR; the wings sweep up-left.
BF_ANCHOR = (690, 590)
FAR_WING = [(655, 560), (640, 470), (612, 365), (590, 255), (560, 150), (512, 75),
            (470, 110), (432, 200), (402, 295), (408, 360), (450, 415), (520, 462),
            (595, 520), (645, 568)]
NEAR_WING = [(80, 285), (200, 308), (330, 342), (430, 385), (510, 445), (590, 525),
             (655, 585), (650, 640), (570, 700), (480, 735), (380, 690), (290, 620),
             (215, 565), (185, 545), (205, 520), (232, 488), (182, 400), (130, 335)]

# (polygon, colour, alpha): soft painted patches clipped to each wing
FAR_PATCHES = [
    ([(512, 75), (560, 150), (592, 228), (520, 205), (450, 190), (470, 110)], (150, 148, 168), 200),
    ([(440, 250), (480, 235), (512, 272), (500, 322), (470, 302), (440, 290)], (150, 130, 178), 200),
    ([(500, 285), (540, 300), (546, 345), (515, 372), (495, 332)], (148, 128, 175), 210),
    ([(480, 395), (520, 400), (516, 432), (485, 426)], (150, 140, 165), 190),
    ([(600, 470), (662, 470), (662, 575), (590, 540)], (245, 180, 182), 100),
]
NEAR_PATCHES = [
    ([(80, 285), (200, 308), (226, 346), (170, 396), (130, 335)], (172, 160, 196), 225),
    ([(280, 380), (332, 374), (346, 402), (300, 416)], (168, 148, 186), 170),
    ([(330, 490), (372, 485), (376, 516), (336, 522)], (160, 140, 172), 175),
    ([(200, 560), (300, 590), (420, 640), (500, 690), (420, 692), (300, 622)], (205, 172, 190), 130),
    ([(520, 560), (652, 590), (642, 652), (560, 702), (500, 662)], (240, 160, 162), 110),
]


def draw_butterfly(layer, bx, by, k, rot=0.0):
    """Draw the reference-style butterfly. (bx, by) = body position in layer pixels,
    k = layer pixels per reference pixel, rot = small wing flutter angle (radians)."""
    ax, ay = BF_ANCHOR
    m = int(110 * k)
    x0, y0 = int(bx - (ax - 60) * k) - m, int(by - (ay - 60) * k) - m
    x1, y1 = int(bx + (900 - ax) * k) + m, int(by + (760 - ay) * k) + m
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(layer.width, x1), min(layer.height, y1)
    size = (x1 - x0, y1 - y0)
    cr, sr = math.cos(rot), math.sin(rot)

    def P(pts, rotate=False):
        out = []
        for px, py in pts:
            lx, ly = px - ax, py - ay
            if rotate:
                lx, ly = lx * cr - ly * sr, lx * sr + ly * cr
            out.append((bx + lx * k - x0, by + ly * k - y0))
        return out

    def smooth_poly(pts, rounds=2):
        for _ in range(rounds):
            new = []
            for i in range(len(pts)):
                p, q = pts[i], pts[(i + 1) % len(pts)]
                new.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
                new.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
            pts = new
        return pts

    def make_wing(outline, base, patches, veins):
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).polygon(smooth_poly(P(outline, True)), fill=255)
        paint = Image.new("RGBA", size, base + (255,))
        pl = Image.new("RGBA", size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(pl)
        for poly, col, al in patches:
            pd.polygon(smooth_poly(P(poly, True), 3), fill=col + (al,))
        pl = pl.filter(ImageFilter.GaussianBlur(9 * k))          # painted, soft edges
        paint = Image.alpha_composite(paint, pl)
        vd = ImageDraw.Draw(paint)
        for line, col in veins:
            vd.line(P(line, True), fill=col + (150,), width=max(1, int(4 * k)), joint="curve")
        paint.putalpha(mask)
        return paint

    sub = Image.new("RGBA", size, (0, 0, 0, 0))
    far = make_wing(FAR_WING, (240, 228, 236), FAR_PATCHES,
                    [([(650, 570), (600, 420), (545, 235)], (200, 180, 198))])
    near = make_wing(NEAR_WING, (237, 216, 224), NEAR_PATCHES,
                     [([(650, 592), (500, 470), (330, 385)], (205, 170, 186)),
                      ([(640, 610), (480, 580), (260, 530)], (205, 170, 186))])
    sub = Image.alpha_composite(sub, far)
    sub = Image.alpha_composite(sub, near)

    d = ImageDraw.Draw(sub)
    pale, pink = (246, 208, 210, 255), (238, 150, 152, 255)
    # legs and antennae (thin, pale pink like the photo)
    for pts, w in [([(640, 640), (656, 690), (640, 724)], 5), ([(612, 650), (626, 702)], 5),
                   ([(690, 612), (716, 652), (736, 626)], 4),
                   ([(708, 566), (792, 500), (872, 410)], 6),
                   ([(712, 578), (790, 570), (852, 574)], 5)]:
        d.line(P(pts), fill=pale, width=max(1, int(w * k)), joint="curve")
    # body + head
    for (cx_, cy_), (rx, ry), col in [((688, 592), (40, 28), pink), ((708, 568), (20, 17), (250, 205, 205, 255))]:
        d.ellipse([bx + (cx_ - rx - ax) * k - x0, by + (cy_ - ry - ay) * k - y0,
                   bx + (cx_ + rx - ax) * k - x0, by + (cy_ + ry - ay) * k - y0], fill=col)

    # soft white glow behind the wings, like in the photo
    glow = sub.filter(ImageFilter.GaussianBlur(26 * k))
    r_, g_, b_, a_ = glow.split()
    glow = Image.merge("RGBA", (r_, g_, b_, a_.point(lambda v: int(v * 0.45))))
    layer.alpha_composite(glow, dest=(x0, y0))
    layer.alpha_composite(sub, dest=(x0, y0))


# ----------------------------------------------------------------- flower
def build_flower(seed):
    r = random.Random(seed)
    petals, stamens = [], []
    for a in [-5, 22, 50, 78, 104, 132, 160, 188]:
        a += r.uniform(-7, 7)
        petals.append(dict(angle=math.radians(a), length=r.uniform(330, 430),
                           curl=r.uniform(1.0, 1.9), width=r.uniform(20, 28),
                           wig=r.uniform(0.18, 0.32), phase=r.uniform(0, 6.28)))
    for _ in range(18):
        a = r.uniform(-15, 195)
        stamens.append(dict(angle=math.radians(a), length=r.uniform(380, 560),
                            curl=r.uniform(1.0, 2.4), wig=r.uniform(0.10, 0.25),
                            phase=r.uniform(0, 6.28)))
    return petals, stamens


def render(seed=3, bloom=1.0, show_butterfly=False, flutter=0.0):
    """bloom: 0 (closed bud) .. 1 (fully open)."""
    petals, stamens = build_flower(seed)
    w, h = W * SS, H * SS
    cx, cy = int(w * 0.60), int(h * 0.55)          # flower centre
    b = smooth(bloom)

    bg = Image.new("RGBA", (w, h), (7, 7, 9, 255))
    # soft vignette / faint red haze behind the flower
    haze = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(haze).ellipse([cx - 520 * SS, cy - 420 * SS, cx + 520 * SS, cy + 420 * SS],
                                 fill=(70, 6, 14, 70))
    haze = haze.filter(ImageFilter.GaussianBlur(160 * SS))
    bg = Image.alpha_composite(bg, haze)

    flower = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_stem(flower, cx, cy, cx + 40 * SS, h + 40 * SS)

    # petals, back to front (lowest first)
    order = sorted(petals, key=lambda p: math.sin(p["angle"]))
    for p in order:
        ang = lerp(math.pi / 2, p["angle"], b)
        L = p["length"] * SS * (0.22 + 0.78 * b)
        pts = curve(cx, cy, ang, L, p["curl"] * b, p["wig"] * b, p["phase"])
        petal_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw_petal(petal_layer, pts, p["width"] * SS * (0.6 + 0.4 * b), None)
        flower = Image.alpha_composite(flower, petal_layer)

    # stamens appear later in the bloom
    sb = smooth((bloom - 0.35) / 0.65)
    if sb > 0.02:
        st_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for s in stamens:
            ang = lerp(math.pi / 2, s["angle"], sb)
            pts = curve(cx, cy, ang, s["length"] * SS * sb, s["curl"] * sb,
                        s["wig"] * sb, s["phase"])
            draw_stamen(st_layer, pts, 3 * SS)
        flower = Image.alpha_composite(flower, st_layer)

    # centre of the flower (green ovary)
    ImageDraw.Draw(flower).ellipse([cx - 12 * SS, cy - 12 * SS, cx + 12 * SS, cy + 12 * SS],
                                   fill=(70, 130, 70, 255))

    # glow: blurred copy of the flower underneath itself
    glow = flower.filter(ImageFilter.GaussianBlur(26 * SS))
    glow = Image.eval(glow, lambda v: v)  # keep as is
    img = Image.alpha_composite(bg, glow)
    img = Image.alpha_composite(img, flower)

    if show_butterfly and bloom > 0.7:
        # body anchored on the left petals, wings sweeping up-left (as in the photo)
        draw_butterfly(img, int(w * 0.52), int(h * 0.46), 0.65 * SS, rot=flutter)

    # film grain for the painted look
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    noise = np.random.default_rng(1).normal(0, 3.2, arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr).resize((W, H), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default="spider_lily.png")
    ap.add_argument("--gif", action="store_true", help="also save a blooming GIF")
    ap.add_argument("--butterfly", action="store_true", help="add the butterfly")
    args = ap.parse_args()

    render(args.seed, show_butterfly=args.butterfly).save(args.out)
    print("saved", args.out)

    if args.gif:
        frames = []
        for i in range(24):                       # flower opens
            frames.append(render(args.seed, bloom=i / 23, show_butterfly=args.butterfly, flutter=0.05 * math.sin(i * 0.8)))
        for i in range(16):                       # hold, butterfly gently flutters
            frames.append(render(args.seed, bloom=1.0, show_butterfly=args.butterfly, flutter=0.06 * math.sin(i * 0.8)))
        frames = [f.resize((W // 2, H // 2), Image.LANCZOS) for f in frames]
        frames[0].save("spider_lily_bloom.gif", save_all=True, append_images=frames[1:],
                       duration=70, loop=0)
        print("saved spider_lily_bloom.gif")


if __name__ == "__main__":
    main()
