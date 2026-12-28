"""The lightning from MurphyQuest's eyes: thin white pixel bolts that start in the whited-out lenses, cross in front
of the frames and leave sideways into open air, a new shape every frame. They are never drawn over his skin."""
import os
import numpy as np
from PIL import Image

FRAMES = 8
PPU = 4                                              # pixels per model pixel, as fine as his face
LEFT, TOP, WIDTH, HEIGHT = -7.0, -8.5, 14.0, 6.5     # the sheet on the head, -y up (GogglesArcLayer matches)
OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'main', 'resources', 'assets', 'nicoverse',
                   'textures', 'entity', 'murphyquest_arc.png')
EYE = (2.1, -4.9)                                    # the middle of the right-hand lens (mirrored for the left)
# where a bolt heading out of the eye ends up, past the frame
TIPS = ((6.4, -7.6), (6.8, -5.6), (6.7, -4.0), (5.9, -2.6))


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
        tip = TIPS[(f * 3 + n * 2) % len(TIPS)]                   # one bolt from each eye, a new way out each frame
        tip = (tip[0] + rng.uniform(-0.4, 0.4), tip[1] + rng.uniform(-0.4, 0.4))
        pts = bolt(rng, (EYE[0] * side, EYE[1]), (tip[0] * side, tip[1]), 7, 0.55)
        draw(alpha, pts, 255)
        start = pts[4]                                            # with one short fork once it is over the frame
        end = start + np.array((side * rng.uniform(0.6, 1.2), rng.choice((-1, 1)) * rng.uniform(0.6, 1.1)))
        draw(alpha, bolt(rng, start, end, 3, 0.3), 190)
    alpha[(np.abs(x) < 3.75) & ~glasses(x, y)] = 0              # off the face: only on the glasses or out past them
    rgba = np.zeros((h, w, 4), np.uint8) + 255
    # on the white of the lenses a white bolt would vanish, so there (only) it gets a one-pixel grey edge
    lit = alpha > 0
    beside = np.zeros_like(lit)
    beside[1:] |= lit[:-1]
    beside[:-1] |= lit[1:]
    beside[:, 1:] |= lit[:, :-1]
    beside[:, :-1] |= lit[:, 1:]
    lens = (np.abs(x) >= 0.9) & (np.abs(x) <= 3.35) & (y >= -5.75) & (y <= -4.0)
    edge = beside & ~lit & lens
    rgba[edge, :3] = (146, 150, 164)
    rgba[..., 3] = np.where(edge, 235, alpha).astype(np.uint8)
    return rgba


if __name__ == '__main__':
    Image.fromarray(np.concatenate([frame(f) for f in range(FRAMES)]), 'RGBA').save(OUT)
