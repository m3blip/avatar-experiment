"""Procedurally paint a semi-realistic portrait (no external images)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 1024
out = sys.argv[1]
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)

class _Fill:
    """Proxy that makes every shape draw solid white (255) into the mask."""
    def __init__(self, d): self.d = d
    def __getattr__(self, name):
        f = getattr(self.d, name)
        return lambda *a, **k: f(*a, **{"fill": 255, **k})

def mask_from(draw_fn, blur=0):
    m = Image.new("L", (S, S), 0)
    draw_fn(_Fill(ImageDraw.Draw(m)))
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    return m

def layer(canvas, color_arr, mask, opacity=1.0):
    """Composite an RGB float array onto canvas using an L mask."""
    a = (np.asarray(mask, np.float32) / 255.0 * opacity)[..., None]
    return canvas * (1 - a) + color_arr * a

def solid(rgb):
    return np.broadcast_to(np.array(rgb, np.float32), (S, S, 3))

def lit(base, cx, cy, r, strength):
    """Base color with radial light: brighter near (cx,cy), darker far away."""
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    f = (1 + strength * (0.5 - np.clip(d, 0, 1.4)))[..., None]
    return np.clip(np.array(base, np.float32) * f, 0, 255)

# ---- background: soft studio gradient
bg = np.zeros((S, S, 3), np.float32)
t = (yy / S)[..., None]
bg = np.array([214, 222, 230], np.float32) * (1 - t) + np.array([168, 182, 196], np.float32) * t
d = np.sqrt((xx - 512) ** 2 + (yy - 420) ** 2)[..., None] / 700
c = bg * (1.08 - 0.25 * d)

# ---- shoulders / sweater
sh = mask_from(lambda d: d.ellipse((60, 735, 964, 1460)), 3)
c = layer(c, lit((48, 72, 96), 380, 850, 520, 0.9), sh)
collar = mask_from(lambda d: d.polygon([(410, 748), (512, 850), (614, 748), (590, 740), (512, 815), (434, 740)]), 2)
c = layer(c, solid((236, 236, 232)), collar, 0.95)

skin = (232, 182, 148)
# ---- neck
neck = mask_from(lambda d: d.rounded_rectangle((420, 600, 604, 790), 50), 4)
c = layer(c, lit((205, 155, 124), 470, 720, 220, 0.6), neck)
jaw_shadow = mask_from(lambda d: d.ellipse((410, 620, 614, 740)), 24)
c = layer(c, solid((140, 90, 70)), jaw_shadow, 0.6)

# ---- back hair (behind face)
hair_c = lit((72, 46, 32), 420, 260, 420, 0.8)
hb = mask_from(lambda d: d.ellipse((300, 170, 724, 560)), 6)
c = layer(c, hair_c, hb)

# ---- ears
ears = mask_from(lambda d: (d.ellipse((300, 420, 360, 540)), d.ellipse((664, 420, 724, 540))), 4)
c = layer(c, lit(skin, 330, 470, 200, 0.5) * 0.94, ears)

# ---- face (egg shape: wide forehead, tapered chin)
def face_poly(d):
    pts = []
    for a in np.linspace(0, 2 * np.pi, 200):
        x, y = np.cos(a), np.sin(a)
        w = 180 * (1 - 0.18 * max(y, 0) ** 1.5)
        pts.append((512 + w * x, 450 + 235 * y))
    d.polygon(pts)
face = mask_from(face_poly, 3)
face_col = lit(skin, 440, 390, 330, 0.75)
c = layer(c, face_col, face)

# soft shading: shadow on right side of face, under cheekbones
side = mask_from(lambda d: d.ellipse((560, 260, 760, 700)), 50)
c = layer(c, solid((186, 124, 94)), ImageChops.multiply(side, face), 0.4)
for box in [(370, 520, 470, 590), (556, 520, 656, 590)]:  # cheek blush
    c = layer(c, solid((214, 120, 110)), ImageChops.multiply(mask_from(lambda d, b=box: d.ellipse(b), 25), face), 0.35)
fore = mask_from(lambda d: d.ellipse((380, 250, 560, 380)), 40)  # forehead highlight
c = layer(c, solid((246, 212, 186)), ImageChops.multiply(fore, face), 0.4)

# ---- nose
nshadow = mask_from(lambda d: d.polygon([(522, 430), (548, 540), (520, 560), (530, 530)]), 10)
c = layer(c, solid((175, 118, 92)), nshadow, 0.55)
ntip = mask_from(lambda d: d.ellipse((484, 525, 540, 565)), 10)
c = layer(c, solid((240, 196, 166)), ntip, 0.5)
nostr = mask_from(lambda d: (d.ellipse((480, 552, 500, 564)), d.ellipse((524, 552, 544, 564))), 3)
c = layer(c, solid((120, 70, 55)), nostr, 0.6)
under = mask_from(lambda d: d.ellipse((470, 560, 554, 580)), 8)
c = layer(c, solid((180, 120, 95)), under, 0.35)

# ---- eyes
def eye(c, cx, cy):
    almond = mask_from(lambda d: d.chord((cx - 40, cy - 20, cx + 40, cy + 26), 180, 360), 0)
    low = mask_from(lambda d: d.chord((cx - 40, cy - 22, cx + 40, cy + 16), 0, 180), 0)
    eye_m = ImageChops.add(almond, low).filter(ImageFilter.GaussianBlur(1.5))
    socket = mask_from(lambda d: d.ellipse((cx - 62, cy - 46, cx + 62, cy + 30)), 18)
    c = layer(c, solid((170, 112, 92)), socket, 0.35)
    c = layer(c, solid((244, 240, 236)), eye_m)
    iris_col = lit((92, 60, 38), cx, cy + 6, 20, 1.2)
    iris = ImageChops.multiply(mask_from(lambda d: d.ellipse((cx - 20, cy - 18, cx + 20, cy + 22)), 1), eye_m)
    c = layer(c, iris_col, iris)
    c = layer(c, solid((18, 12, 10)), ImageChops.multiply(mask_from(lambda d: d.ellipse((cx - 8, cy - 6, cx + 8, cy + 10)), 1), eye_m))
    c = layer(c, solid((255, 255, 255)), mask_from(lambda d: d.ellipse((cx - 13, cy - 10, cx - 5, cy - 2)), 1), 0.9)
    # upper lid line + crease
    lid = mask_from(lambda d: d.arc((cx - 42, cy - 20, cx + 42, cy + 26), 190, 350, width=5), 1)
    c = layer(c, solid((40, 25, 20)), lid, 0.9)
    crease = mask_from(lambda d: d.arc((cx - 46, cy - 44, cx + 46, cy + 24), 200, 340, width=3), 2)
    c = layer(c, solid((150, 98, 78)), crease, 0.6)
    return c
c = eye(c, 446, 456)
c = eye(c, 578, 456)

# ---- eyebrows (tapered, many strokes)
def brow(c, x0, x1, y, flip):
    m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    for i in range(40):
        f = i / 39
        x = x0 + (x1 - x0) * f
        yy_ = y - 14 * np.sin(np.pi * (f if not flip else 1 - f) * 0.9)
        h = 12 * (1 - 0.6 * (f if not flip else 1 - f))
        d.line((x, yy_ + h / 2, x + (4 if not flip else -4), yy_ - h / 2), fill=255, width=4)
    return layer(c, solid((62, 40, 28)), m.filter(ImageFilter.GaussianBlur(1.2)), 0.9)
c = brow(c, 400, 488, 410, False)
c = brow(c, 624, 536, 410, False)

# ---- lips (gentle closed smile)
upper = mask_from(lambda d: d.polygon([(458, 612), (490, 600), (512, 606), (534, 600), (566, 612), (512, 620)]), 2)
lower = mask_from(lambda d: d.chord((462, 596, 562, 646), 0, 180), 2)
c = layer(c, lit((176, 96, 90), 500, 612, 60, 0.6), upper)
c = layer(c, lit((196, 112, 104), 500, 628, 60, 0.8), lower)
seam = mask_from(lambda d: d.arc((450, 580, 574, 624), 15, 165, width=3), 1)
c = layer(c, solid((110, 52, 50)), seam, 0.8)
corners = mask_from(lambda d: (d.ellipse((448, 600, 466, 618)), d.ellipse((558, 600, 576, 618))), 4)
c = layer(c, solid((160, 100, 82)), corners, 0.5)
chin = mask_from(lambda d: d.ellipse((470, 650, 554, 690)), 18)
c = layer(c, solid((238, 196, 168)), chin, 0.35)

# ---- front hair: swept fringe with strands
rng = np.random.default_rng(3)
fr = mask_from(lambda d: (d.chord((316, 168, 708, 420), 180, 360),
                          d.polygon([(330, 300), (420, 250), (600, 262), (700, 300), (690, 330), (560, 300), (430, 320), (336, 360)]),
                          d.polygon([(318, 290), (324, 430), (346, 330)]), d.polygon([(706, 290), (700, 430), (680, 330)])), 5)
c = layer(c, hair_c, fr)
strands = Image.new("L", (S, S), 0); d = ImageDraw.Draw(strands)
for _ in range(260):
    x = rng.uniform(330, 690); y = rng.uniform(180, 280)
    pts = [(x + k * 16, y + k * 6 - k * k * 0.4) for k in range(rng.integers(4, 9))]
    d.line(pts, fill=int(rng.uniform(80, 200)), width=2)
hair_vis = ImageChops.add(fr, ImageChops.subtract(hb, face))  # visible hair only, never over the face
strands = ImageChops.multiply(strands.filter(ImageFilter.GaussianBlur(0.8)), hair_vis)
c = layer(c, solid((128, 88, 62)), strands, 0.55)
dark = ImageChops.multiply(Image.fromarray((np.clip((yy - 300) / 160, 0, 1) * 255).astype(np.uint8)), hair_vis)
c = layer(c, solid((36, 22, 16)), dark, 0.35)

# ---- finishing: slight softness + film grain
img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
arr = np.asarray(img, np.float32) + rng.normal(0, 3.2, (S, S, 1))
img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
img = img.crop((112, 100, 912, 900))  # head-and-shoulders framing
img.resize((512, 512), Image.LANCZOS).save(out)
print("ok")
