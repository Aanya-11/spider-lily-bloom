#!/usr/bin/env python3
"""
Red Spider Lily (Higanbana) blooming in ASCII art.
Pure Python 3, no external libraries. Needs a terminal with truecolor (24-bit)
support: Windows Terminal, VS Code terminal, iTerm2, GNOME Terminal, etc.

Run:    python lily_ascii_terminal.py
Stop:   Ctrl+C
Flags:  --fps 30   --once   --no-butterfly
"""
import argparse
import math
import os
import random
import shutil
import sys
import time
from dataclasses import dataclass

ASPECT = 2.0          # a terminal cell is ~2x taller than wide
RAMP = "@%#*+=-:."    # dense -> light, used to shade petals

# ---- timeline (seconds) ------------------------------------------------
STEM_T = 1.8          # stem rises
BUD_T = 1.8           # bud forms after the stem
BLOOM_T = 3.4         # petals start opening
T_HOLD = 18.0         # fully bloomed until here, then it closes again
CLOSE_SPEED = 4.0
CYCLE = T_HOLD + T_HOLD / CLOSE_SPEED + 1.2


# ---- small math helpers -----------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x, s=0.7):
    """Eases out with a tiny overshoot: feels like a living flower opening."""
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def dir_char(dc, dr):
    """Pick - | / \\ for a step of (dc columns, dr rows)."""
    vx, vy = dc, dr * 2.0            # rows are twice as tall as columns
    ax, ay = abs(vx), abs(vy)
    if ay > 2 * ax:
        return "|"
    if ax > 2 * ay:
        return "-"
    return "/" if vx * vy < 0 else "\\"


# ---- canvas ------------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.clear()

    def clear(self):
        self.ch = [[" "] * self.w for _ in range(self.h)]
        self.co = [[None] * self.w for _ in range(self.h)]

    def put(self, col, row, ch, color):
        if 0 <= col < self.w and 0 <= row < self.h:
            self.ch[row][col] = ch
            self.co[row][col] = color

    def frame(self, plain=False):
        rows = []
        for r in range(self.h):
            line, last = [], None
            for c in range(self.w):
                ch, co = self.ch[r][c], self.co[r][c]
                if ch == " ":
                    line.append(" ")
                    continue
                if not plain and co != last:
                    line.append("\x1b[38;2;%d;%d;%dm" % co)
                    last = co
                line.append(ch)
            rows.append("".join(line) + ("" if plain else "\x1b[0m"))
        return ("" if plain else "\x1b[H") + "\n".join(rows)


# ---- flower parts ------------------------------------------------------
@dataclass
class Part:
    angle: float     # final direction (radians, 0 = right, pi/2 = up)
    length: float    # relative to base size
    curl: float      # how much the tip curls upward (radians)
    delay: float     # bloom delay (s)
    dur: float       # opening time (s)
    width: float     # ribbon half-width (0 = thin stamen)
    phase: float     # wobble phase


class Scene:
    def __init__(self, seed=7):
        r = random.Random(seed)
        self.petals = []
        for i, a in enumerate([8, 38, 66, 94, 122, 150, 176]):
            a += r.uniform(-6, 6)
            self.petals.append(Part(
                math.radians(a), r.uniform(0.85, 1.05), r.uniform(1.0, 1.8),
                0.05 + i * 0.11 + r.uniform(0, 0.12), 1.7,
                r.uniform(1.0, 1.3), r.uniform(0, 6.28)))
        self.stamens = []
        for _ in range(14):
            a = r.uniform(-5, 185)
            self.stamens.append(Part(
                math.radians(a), r.uniform(1.1, 1.5), r.uniform(1.2, 2.4),
                0.9 + r.random() * 0.9, 1.8, 0.0, r.uniform(0, 6.28)))
        self.motes = [(r.random(), r.random(), r.uniform(0.6, 1.8),
                       r.uniform(0, 6.28)) for _ in range(28)]


def trace(part, cx, cy, L, spread, grow, t):
    """Walk along the curve; return list of (col_f, row_f, theta, u)."""
    sgn = 1.0 if math.cos(part.angle) >= 0 else -1.0
    ang = lerp(math.pi / 2, part.angle, spread)
    total = part.length * L * grow
    if total < 0.6:
        return []
    n = int(total / 0.3) + 2
    step = total / n
    x = y = 0.0
    pts = []
    for i in range(n):
        u = i / n
        wig = 0.30 * math.sin(u * 8 + part.phase + t * 1.4) * u * spread
        th = ang + sgn * part.curl * spread * u * u + wig
        x += math.cos(th) * step
        y += math.sin(th) * step
        pts.append((cx + x * ASPECT, cy - y, th, u))
    return pts


def draw_petal(cv, p, cx, cy, L, fc, bud, t):
    raw = clamp((fc - BLOOM_T - p.delay) / p.dur)
    if raw <= 0 and bud <= 0:
        return
    spread = ease_out_back(raw)
    grow = bud * 0.22 + 0.78 * smooth(raw)
    pts = trace(p, cx, cy, L, spread, grow, t)
    scale = clamp(L / 8.0, 0.5, 1.6)
    base_c, mid_c, tip_c = (110, 0, 14), (235, 25, 38), (170, 8, 30)
    for col, row, th, u in pts:
        hw = p.width * scale * 0.9 * (0.25 + 0.75 * math.sin(
            math.pi * clamp(u * 0.9 + 0.05)))
        k = max(1, int(hw * 2 / 0.4)) + 1
        for j in range(k):
            off = lerp(-hw, hw, j / (k - 1)) if k > 1 else 0.0
            offn = off / hw if hw > 0 else 0.0
            px = col - math.sin(th) * off * ASPECT
            py = row - math.cos(th) * off
            color = mix(base_c, mid_c, u * 2.5) if u < 0.4 else mix(mid_c, tip_c, (u - 0.4) / 0.6)
            if offn > 0.55 and 0.15 < u < 0.92:
                color = mix(color, (255, 130, 120), 0.55)   # rim highlight
            if abs(offn) > 0.7:
                ch = dir_char(math.cos(th) * ASPECT, -math.sin(th))
            else:
                ch = RAMP[min(len(RAMP) - 1, int(u * (len(RAMP) - 1) * 0.95))]
            cv.put(int(round(px)), int(round(py)), ch, color)


def draw_stamen(cv, s, cx, cy, L, fc, t):
    raw = clamp((fc - BLOOM_T - s.delay) / s.dur)
    if raw <= 0:
        return
    spread = ease_out_back(raw, 0.5)
    pts = trace(s, cx, cy, L, spread, smooth(raw), t)
    prev = None
    for col, row, th, u in pts:
        c0, r0 = int(round(col)), int(round(row))
        if (c0, r0) != prev:
            color = mix((150, 10, 25), (255, 70, 70), u)
            cv.put(c0, r0, dir_char(math.cos(th) * ASPECT, -math.sin(th)), color)
            prev = (c0, r0)
    if pts and raw > 0.6:
        col, row, _, _ = pts[-1]
        cv.put(int(round(col)), int(round(row)), "o", (255, 95, 85))   # anther tip


def draw_stem(cv, cx_top, cx_bot, cy_top, g):
    H = cv.h
    top = lerp(H - 1, cy_top, g)
    prev_col = None
    for row in range(H - 1, int(math.ceil(top)) - 1, -1):
        s = (H - 1 - row) / max(1.0, (H - 1 - cy_top))
        col = int(round(lerp(cx_bot, cx_top, s ** 1.8)))
        ch = "|"
        if prev_col is not None:
            ch = "/" if col > prev_col else "\\" if col < prev_col else "|"
        prev_col = col
        cv.put(col, row, ch, (60, 150, 85))
        cv.put(col + 1, row, ":", (28, 85, 52))
    return top


# ---- butterfly ---------------------------------------------------------
BF_OPEN = ["\\ ^ /", "(\\|/)", "/ ' \\"]
BF_SHUT = [" \\ / ", "  |  ", " / \\ "]


def draw_butterfly(cv, c, cx, cy, L):
    land = (cx - 1.5 * L, cy - 0.15 * L)
    start = (cx - cv.w * 0.45, cy - cv.h * 0.45)
    away = (cx + cv.w * 0.45, cy - cv.h * 0.55)
    if c < 8.5 or c > T_HOLD + 3.0:
        return
    if c < 13.0:
        a = smooth((c - 8.5) / 4.5)
        x = lerp(start[0], land[0], a) + 6 * (1 - a) * math.sin(c * 2.3)
        y = lerp(start[1], land[1], a) + 2.5 * (1 - a) * math.sin(c * 3.1)
        flap = int(c * 10) % 2 if a < 0.97 else int(c * 1.6) % 2
    elif c < T_HOLD - 1.5:
        x, y = land
        x += 0.4 * math.sin(c * 0.5)
        flap = int(c * 1.6) % 2
    else:
        a = smooth((c - (T_HOLD - 1.5)) / 4.5)
        x = lerp(land[0], away[0], a) + 5 * a * math.sin(c * 2.3)
        y = lerp(land[1], away[1], a) + 2 * a * math.sin(c * 3.1)
        flap = int(c * 10) % 2
    sprite = BF_OPEN if flap == 0 else BF_SHUT
    for i, line in enumerate(sprite):
        for j, ch in enumerate(line):
            if ch != " ":
                cv.put(int(round(x)) + j - 2, int(round(y)) + i - 1, ch,
                       (245, 235, 245))


# ---- one full frame ----------------------------------------------------
def render(cv, scene, c, butterfly=True):
    cv.clear()
    W, H = cv.w, cv.h
    fc = c if c <= T_HOLD else T_HOLD - (c - T_HOLD) * CLOSE_SPEED
    fc = max(fc, 0.0)

    cx = W // 2
    cy = H * 0.5
    L = max(3.0, min(H * 0.24, W / 9.0))

    sway = 1.3 * math.sin(c * 0.7) * smooth(fc / 6)
    cx_top = cx + sway
    cx_bot = cx - W * 0.06

    # floating embers (after bloom)
    glow = smooth((fc - BLOOM_T - 2.5) / 2.0)
    if glow > 0:
        for x0, y0, sp, ph in scene.motes:
            col = int(x0 * W + 3 * math.sin(c * 0.6 + ph))
            row = int((y0 * H - c * sp) % H)
            cv.put(col, row, ".", mix((20, 5, 8), (170, 45, 45), glow))

    g = smooth(fc / STEM_T)
    top = draw_stem(cv, cx_top, cx_bot, cy, g)
    if g < 0.02:
        return
    bud = smooth((fc - BUD_T) / 1.6)
    fy = top if g < 1 else cy

    # petals: draw from the lowest to the highest so upper ones overlap
    for p in sorted(scene.petals, key=lambda q: math.sin(q.angle)):
        draw_petal(cv, p, cx_top, fy, L, fc, bud, c)
    for s in scene.stamens:
        draw_stamen(cv, s, cx_top, fy, L, fc, c)

    if bud > 0.5:   # small green calyx at the base of the flower
        cv.put(int(round(cx_top)), int(round(fy)), "@", (70, 150, 80))

    if butterfly:
        draw_butterfly(cv, c, cx_top, fy, L)


# ---- main --------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="ASCII spider lily bloom")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--once", action="store_true", help="play a single cycle")
    ap.add_argument("--no-butterfly", action="store_true")
    ap.add_argument("--still", type=float, default=None,
                    help="print one frame at this time (seconds) and exit")
    args = ap.parse_args()

    scene = Scene()
    os.system("")  # enables ANSI escape codes on Windows terminals

    if args.still is not None:
        w, h = shutil.get_terminal_size((100, 32))
        cv = Canvas(w, h - 1)
        render(cv, scene, args.still, not args.no_butterfly)
        print(cv.frame(plain=True))
        return

    out = sys.stdout
    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")    # alt screen, hide cursor
    dt = 1.0 / args.fps
    cv = None
    try:
        t0 = time.perf_counter()
        while True:
            start = time.perf_counter()
            c = start - t0
            if args.once and c > CYCLE:
                break
            c %= CYCLE
            w, h = shutil.get_terminal_size((100, 32))
            if cv is None or (cv.w, cv.h) != (w, h - 1):
                cv = Canvas(w, h - 1)
                out.write("\x1b[2J")
            render(cv, scene, c, not args.no_butterfly)
            out.write(cv.frame())
            out.flush()
            time.sleep(max(0.0, dt - (time.perf_counter() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


if __name__ == "__main__":
    main()
