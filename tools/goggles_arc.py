"""The lightning on MurphyQuest's glasses: thin white pixel bolts that race along the frames and jump off the sides into
open air, a new shape every frame. They never cross the whited-out lenses or lie on his skin."""
import os
import numpy as np
from PIL import Image

FRAMES = 8
PPU = 4                                              # pixels per model pixel, as fine as his face
LEFT, TOP, WIDTH, HEIGHT = -7.0, -8.5, 14.0, 6.5     # the sheet on the head, -y up (GogglesArcLayer matches)
OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'main', 'resources', 'assets', 'nicoverse',
                   'textures', 'entity', 'murphyquest_arc.png')
# routes over the right-hand frame (mirrored for the left): points along the rim, then where the bolt leaps to
ROUTES = ((((0.7, -6.0), (2.1, -6.0), (3.55, -6.0)), (6.4, -7.6)),                  # along the top
          (((0.7, -3.8), (2.1, -3.8), (3.55, -3.8)), (6.2, -2.7)),                  # along the bottom
          (((0.7, -6.0), (2.2, -6.0), (3.55, -5.9), (3.55, -4.9)), (6.8, -4.8)),    # over the top, down the side
          (((1.6, -3.8), (3.55, -3.8), (3.55, -5.0)), (6.7, -5.9)))                 # under, up the side


def glasses(x, y):
    """The lenses, frames and bridge on the head."""
    lens = (np.abs(x) >= 0.5) & (np.abs(x) <= 3.75) & (y >= -6.25) & (y <= -3.55)
    return lens | ((np.abs(x) < 0.5) & (y >= -5.7) & (y <= -5.2))


def bolt(rng, a, b, kinks, sway):
    """Points of a jagged path from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    across = np.array((a[1] - b[1], b[0] - a[0])) / max(np.linalg.norm(b - a), 1e-6)
    pts = [a]
    for i in range(1, kinks):
        side = 1 if i % 2 else -1                    # it zig-zags, never just drifts
        pts.append(a + (b - a) * i / kinks + across * side * rng.uniform(0.35, 1.0) * sway)
    pts.append(b)
    return pts


def draw(sheet, pts, bright):
    """A one-pixel line through the points, thinning out at the very end."""
    cells = []
    for p, q in zip(pts, pts[1:]):
        n = int(max(abs(q - p)) * PPU) + 1
        cells += [p + (q - p) * i / n for i in range(n + 1)]
    h, w = sheet.shape
    for k, (x, y) in enumerate(cells):
        col, row = int((x - LEFT) * PPU), int((y - TOP) * PPU)
        if 0 <= col < w and 0 <= row < h:
            sheet[row, col] = max(sheet[row, col], bright if k < len(cells) * 0.85 else bright * 0.7)


def frame(f):
    w, h = int(WIDTH * PPU), int(HEIGHT * PPU)
    x = LEFT + (np.arange(w) + 0.5) / PPU + np.zeros((h, 1))
    y = TOP + (np.arange(h)[:, None] + 0.5) / PPU + np.zeros((1, w))
    alpha = np.zeros((h, w), np.float32)
    rng = np.random.default_rng(40 + f)
    for n, side in enumerate((1, -1)):
        rim, tip = ROUTES[(f * 3 + n * 2) % len(ROUTES)]          # one bolt a side, a new route each frame
        rim = [np.array((x_ * side, y_)) for x_, y_ in rim]
        path = [rim[0]]
        for p, q in zip(rim, rim[1:]):                            # tight kinks, so it stays on the rim
            path += bolt(rng, p, q, max(2, int(np.linalg.norm(q - p) / 0.45)), 0.24)[1:]
        draw(alpha, path, 255)
        tip = (tip[0] * side + rng.uniform(-0.4, 0.4), tip[1] + rng.uniform(-0.4, 0.4))
        leap = bolt(rng, path[-1], tip, 5, 0.55)
        draw(alpha, leap, 255)
        start = leap[2]                                           # with one short fork in the open air
        end = start + np.array((side * rng.uniform(0.6, 1.2), rng.choice((-1, 1)) * rng.uniform(0.6, 1.1)))
        draw(alpha, bolt(rng, start, end, 3, 0.3), 190)
    if f % 3 == 0:                                                # now and then one snaps across the bridge
        draw(alpha, bolt(rng, (-0.7, -5.45), (0.7, -5.45), 3, 0.2), 255)
    lenses = (np.abs(x) > 0.92) & (np.abs(x) < 3.33) & (y > -5.75) & (y < -4.05)
    alpha[lenses] = 0                                             # the eyes stay clear
    alpha[(np.abs(x) < 3.75) & ~glasses(x, y)] = 0                # and nothing lies on his face
    rgba = np.zeros((h, w, 4), np.uint8) + 255
    rgba[..., 3] = alpha.astype(np.uint8)
    return rgba


if __name__ == '__main__':
    Image.fromarray(np.concatenate([frame(f) for f in range(FRAMES)]), 'RGBA').save(OUT)
