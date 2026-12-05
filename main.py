#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast - procedural food photo entry.

Stdlib only. No external imaging libraries, no network, deterministic.
Writes a single 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- framebuffer
fb = [bytearray(W * 3) for _ in range(H)]


def h2(x, y):
    """Deterministic integer hash in [0, 1)."""
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n ^= (n >> 13) & 0xFFFFFFFF
    n = (n * 1274126177) & 0xFFFFFFFF
    n ^= (n >> 16) & 0xFFFFFFFF
    return (n & 0xFFFFFF) / 16777216.0


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


def px(x, y, r, g, b):
    if 0 <= x < W and 0 <= y < H:
        i = x * 3
        row = fb[y]
        row[i] = clamp(int(r))
        row[i + 1] = clamp(int(g))
        row[i + 2] = clamp(int(b))


def blend(x, y, r, g, b, a):
    """Alpha-blend a color over the pixel at (x, y). a in [0, 1]."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        if a >= 1.0:
            px(x, y, r, g, b)
            return
        i = x * 3
        row = fb[y]
        row[i] = clamp(int(row[i] + (r - row[i]) * a))
        row[i + 1] = clamp(int(row[i + 1] + (g - row[i + 1]) * a))
        row[i + 2] = clamp(int(row[i + 2] + (b - row[i + 2]) * a))


def lerp(a, b, t):
    return a + (b - a) * t


def ellipse_fill(cx, cy, rx, ry, color_fn):
    """Fill an axis-aligned ellipse; color_fn(x, y) -> (r, g, b) or None."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0.0:
            continue
        dx = rx * math.sqrt(rem)
        for x in range(max(x0, int(cx - dx)), min(x1, int(cx + dx)) + 1):
            c = color_fn(x, y)
            if c is not None:
                px(x, y, c[0], c[1], c[2])


def ellipse_blend(cx, cy, rx, ry, r, g, b, a):
    """Blend a flat translucent ellipse."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0.0:
            continue
        dx = rx * math.sqrt(rem)
        for x in range(max(x0, int(cx - dx)), min(x1, int(cx + dx)) + 1):
            blend(x, y, r, g, b, a)


def ring(cx, cy, r_out, r_in, r, g, b):
    x0 = max(0, int(cx - r_out))
    x1 = min(W - 1, int(cx + r_out))
    y0 = max(0, int(cy - r_out))
    y1 = min(H - 1, int(cy + r_out))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, y - cy)
            if r_in <= d <= r_out:
                px(x, y, r, g, b)


# ---------------------------------------------------------------- table
def draw_table():
    for y in range(H):
        t = y / H
        base_r = lerp(126, 92, t)
        base_g = lerp(84, 58, t)
        base_b = lerp(48, 32, t)
        # warm glow from upper-left light
        glow = 26.0 * math.exp(-(((260 - 512) ** 2) / (2 * 620.0 ** 2)
                                 + ((y - 190) ** 2) / (2 * 620.0 ** 2)))
        row = fb[y]
        for x in range(W):
            grain = 9.0 * math.sin(x * 0.018 + y * 0.045 + 2.0 * math.sin(y * 0.011))
            grain += 5.0 * math.sin(x * 0.053 + y * 0.021)
            n = (h2(x // 3, y // 3) - 0.5) * 10.0
            row[x * 3] = clamp(int(base_r + glow + grain + n))
            row[x * 3 + 1] = clamp(int(base_g + glow * 0.8 + grain * 0.8 + n))
            row[x * 3 + 2] = clamp(int(base_b + glow * 0.55 + grain * 0.6 + n))
    # plank seams with a gentle wave
    for seam_y in (170, 470, 780):
        for x in range(W):
            yy = seam_y + int(4.0 * math.sin(x * 0.006))
            for dy in (0, 1):
                blend(x, yy + dy, 52, 32, 16, 0.55)
            blend(x, yy + 2, 150, 104, 62, 0.25)
    # soft vignette
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - 512, y - 512) / 724.0
            if d > 0.55:
                blend(x, y, 30, 18, 8, (d - 0.55) * 0.35)


# ---------------------------------------------------------------- plate + shadow
def draw_plate():
    # contact shadow under the plate
    ellipse_blend(512, 858, 452, 62, 28, 16, 8, 0.38)
    ellipse_blend(512, 852, 430, 52, 28, 16, 8, 0.25)
    # plate body
    ellipse_fill(512, 570, 440, 306, lambda x, y: _plate_color(x, y))


def _plate_color(x, y):
    dx = (x - 512) / 440.0
    dy = (y - 570) / 306.0
    d = math.sqrt(dx * dx + dy * dy)
    # rim: bright outer band, soft inner well
    if d > 0.93:
        t = (d - 0.93) / 0.07
        return (lerp(252, 226, t), lerp(250, 222, t), lerp(244, 212, t))
    if d > 0.86:
        return (248, 246, 240)
    # well: very subtle warm shading toward the bottom
    shade = 1.0 - 0.05 * max(0.0, (y - 570) / 306.0)
    n = (h2(x, y) - 0.5) * 4.0
    return (int(240 * shade + n), int(236 * shade + n), int(228 * shade + n))


def plate_rim_highlight():
    # glossy arc on the upper-left rim
    for a_deg in range(185, 335):
        a = math.radians(a_deg)
        x = int(512 + 415 * math.cos(a))
        y = int(570 + 288 * math.sin(a))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                blend(x + dx, y + dy, 255, 255, 252, 0.5)


# ---------------------------------------------------------------- fried rice mound
def draw_rice():
    def rice_color(x, y):
        dx = (x - 512) / 305.0
        dy = (y - 548) / 168.0
        d2 = dx * dx + dy * dy
        if d2 > 1.0:
            return None
        t = math.sqrt(d2)
        # golden-brown dome, lighter on top where the light hits
        r = lerp(224, 168, t)
        g = lerp(178, 118, t)
        b = lerp(104, 62, t)
        n = (h2(x // 3, y // 3) - 0.5) * 26.0
        hv = h2(x // 2 + 11, y // 2 + 7)
        if hv < 0.055:  # dark toasted grain
            return (128, 84, 40)
        if hv > 0.955:  # pale grain
            return (238, 206, 138)
        if 0.42 < hv < 0.445:  # green fleck (spring onion in the rice)
            return (96, 148, 64)
        if 0.60 < hv < 0.612:  # red fleck (chili in the rice)
            return (186, 58, 36)
        return (int(r + n), int(g + n), int(b + n))
    ellipse_fill(512, 548, 305, 168, rice_color)
    # grain ridges: short darker arcs for texture
    for i in range(90):
        gx = 260 + int(h2(i, 3) * 500)
        gy = 420 + int(h2(i, 9) * 220)
        ln = 8 + int(h2(i, 17) * 14)
        ang = h2(i, 23) * 3.14159
        for s in range(ln):
            xx = int(gx + s * math.cos(ang))
            yy = int(gy + s * math.sin(ang) * 0.4)
            blend(xx, yy, 140, 96, 48, 0.35)


# ---------------------------------------------------------------- omelette drape
def draw_omelette():
    # a rounded golden blanket draped over the rice dome: ellipse with a
    # pale crest, deep-gold folded lower edge, glossy sheen on top
    cx, cy, rx, ry = 515, 482, 276, 102

    def omelette_color(x, y):
        dx = (x - cx) / rx
        dy = (y - cy) / ry
        d2 = dx * dx + dy * dy
        if d2 > 1.0:
            return None
        d = math.sqrt(d2)
        t = (y - (cy - ry)) / (2.0 * ry)  # 0 top -> 1 bottom
        r = lerp(252, 222, t)
        g = lerp(216, 156, t)
        b = lerp(126, 56, t)
        n = (h2(x // 3, y // 3) - 0.5) * 18.0
        if h2(x // 2 + 5, y // 2 + 1) < 0.03:  # toasted spot
            return (178, 110, 42)
        if d > 0.90 and dy > 0.15:  # crisp folded lower rim
            return (172, 106, 36)
        return (int(r + n), int(g + n), int(b + n))

    ellipse_fill(cx, cy, rx, ry, omelette_color)
    # glossy sheen band across the upper dome
    for x in range(cx - rx + 20, cx + rx - 20):
        dy = (1.0 - ((x - cx) / rx) ** 2)
        if dy <= 0:
            continue
        half = ry * math.sqrt(dy)
        yt = int(cy - half)
        for y in range(yt + 6, yt + 32):
            w = 1.0 - abs(y - (yt + 17)) / 17.0
            if w > 0:
                blend(x, y, 255, 240, 190, 0.26 * w)
    # soft shadow where the omelette fold meets the rice
    for a_deg in range(15, 165):
        a = math.radians(a_deg)
        x = int(cx + (rx + 2) * math.cos(a))
        y = int(cy + (ry + 2) * math.sin(a))
        blend(x, y, 120, 76, 30, 0.30)


# ---------------------------------------------------------------- glossy yolk
def draw_yolk():
    cx, cy, r = 545, 452, 64
    ellipse_fill(cx, cy, r, r, lambda x, y: _yolk_color(x, y, cx, cy, r))
    # specular highlight, upper-left
    ellipse_blend(522, 428, 22, 13, 255, 246, 214, 0.85)
    ellipse_blend(516, 422, 9, 6, 255, 255, 250, 0.95)
    # soft shadow where the yolk meets the omelette
    for a_deg in range(20, 165):
        a = math.radians(a_deg)
        x = int(cx + (r + 2) * math.cos(a))
        y = int(cy + (r + 2) * math.sin(a))
        blend(x, y, 150, 90, 26, 0.45)


def _yolk_color(x, y, cx, cy, r):
    d = math.hypot(x - cx, y - cy) / r
    if d > 1.0:
        return None
    # bright orange heart, deep amber rim
    cr = lerp(255, 226, d)
    cg = lerp(196, 128, d)
    cb = lerp(64, 26, d)
    n = (h2(x // 3, y // 3) - 0.5) * 10.0
    return (int(cr + n), int(cg + n), int(cb + n))


# ---------------------------------------------------------------- garnishes
def draw_chili_slice(cx, cy, r):
    ring(cx, cy, r, int(r * 0.55), 198, 42, 30)
    ellipse_fill(cx, cy, int(r * 0.55), int(r * 0.55),
                 lambda x, y: (232, 96, 60) if h2(x, y) > 0.5 else (214, 70, 44))
    # seeds
    for i in range(5):
        sx = cx + int((h2(i, cx) - 0.5) * r)
        sy = cy + int((h2(i, cy) - 0.5) * r)
        ellipse_blend(sx, sy, 3, 2, 250, 226, 170, 0.9)


def draw_spring_onion():
    for i in range(34):
        gx = 300 + int(h2(i, 41) * 430)
        gy = 400 + int(h2(i, 43) * 210)
        ln = 12 + int(h2(i, 47) * 10)
        ang = h2(i, 53) * 3.14159
        for s in range(ln):
            xx = int(gx + s * math.cos(ang))
            yy = int(gy + s * math.sin(ang))
            blend(xx, yy, 52, 158, 66, 0.95)
            blend(xx, yy + 1, 120, 200, 90, 0.6)


def draw_shallots():
    for i in range(10):
        cx = 330 + int(h2(i, 61) * 360)
        cy = 520 + int(h2(i, 67) * 130)
        ellipse_blend(cx, cy, 9, 4, 164, 104, 44, 0.9)
        ellipse_blend(cx, cy - 1, 6, 2, 196, 138, 66, 0.8)


def draw_tomato():
    # small red wedge at the right side of the plate
    cx, cy = 738, 612
    for y in range(cy - 32, cy + 32):
        for x in range(cx - 40, cx + 40):
            dx = (x - cx) / 40.0
            dy = (y - cy) / 32.0
            if dx * dx + dy * dy > 1.0:
                continue
            if x < cx - 6:  # skin side darker
                px(x, y, 178, 34, 26)
            else:
                n = (h2(x // 3, y // 3) - 0.5) * 16.0
                px(x, y, int(224 + n), int(66 + n), int(44 + n))
    # pale flesh stripe
    for y in range(cy - 20, cy + 20):
        for x in range(cx - 4, cx + 16):
            dx = (x - cx) / 40.0
            dy = (y - cy) / 32.0
            if dx * dx + dy * dy <= 0.85:
                blend(x, y, 244, 150, 110, 0.55)


# ---------------------------------------------------------------- steam
def draw_steam():
    for col, base_x, phase in ((0, 420, 0.0), (1, 505, 1.7), (2, 590, 3.4), (3, 668, 5.1)):
        for y in range(120, 400):
            rise = (400 - y) / 280.0
            cx = base_x + 26.0 * math.sin(y * 0.021 + phase) + 10.0 * math.sin(y * 0.047 + phase * 2.0)
            half = 20.0 + 14.0 * rise
            a_peak = 0.22 * rise * (0.65 + 0.35 * math.sin(y * 0.05 + phase))
            x0 = int(cx - half)
            x1 = int(cx + half)
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                w = 1.0 - abs(x - cx) / half
                blend(x, y, 255, 250, 242, a_peak * w * w)


# ---------------------------------------------------------------- render
def render():
    draw_table()
    draw_plate()
    draw_rice()
    draw_omelette()
    draw_yolk()
    draw_chili_slice(382, 512, 17)
    draw_chili_slice(668, 528, 15)
    draw_chili_slice(700, 468, 13)
    draw_spring_onion()
    draw_shallots()
    draw_tomato()
    plate_rim_highlight()
    draw_steam()


# ---------------------------------------------------------------- PNG encoder
def png_chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    # scanlines with filter type 2 (Up): each byte stored as difference
    # from the pixel above, which compresses smooth gradients far better
    rows = []
    prev = bytes(W * 3)
    for row in fb:
        cur = bytes(row)
        filt = bytes((c - p) & 0xFF for c, p in zip(cur, prev))
        rows.append(b"\x02" + filt)
        prev = cur
    raw = b"".join(rows)
    comp = zlib.compress(raw, 9)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", comp)
            + png_chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    render()
    size = write_png(OUT)
    print("wrote %s (%d bytes)" % (OUT, size))


if __name__ == "__main__":
    main()
