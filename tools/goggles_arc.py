"""The lightning on MurphyQuest's glasses, drawn the way the Pixel Sword's blade is: hard pixel bolts with a white
heart and a coloured skirt, a new shape every frame. It is masked to the lenses and frames, so it never lies on skin."""
import os
import numpy as np
from PIL import Image
from weapons import bolt, hexc

FRAMES = 8
PPU = 5                                              # pixels per model pixel
LEFT, TOP, WIDTH, HEIGHT = -3.75, -6.25, 7.5, 2.75   # the glasses on the head, -y up (GogglesArcLayer matches)
OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'main', 'resources', 'assets', 'nicoverse',
                   'textures', 'entity', 'murphyquest_arc.png')


def frame(f):
    w, h = int(WIDTH * PPU), int(HEIGHT * PPU)
    x = LEFT + (np.arange(w) + 0.5) / PPU + np.zeros((h, 1))
    y = TOP + (np.arange(h)[:, None] + 0.5) / PPU + np.zeros((1, w))
    lenses = (np.abs(x) >= 0.5) & (np.abs(x) <= 3.75) & (y <= -3.55)
    bridge = (np.abs(x) < 0.5) & (y >= -5.7) & (y <= -5.2)
    colour = hexc('1466ff')
    hot = colour + (255 - colour) * 0.88
    rgb = np.zeros((h, w, 3), np.float32) + colour
    alpha = np.zeros((h, w), np.float32)
    # a jagged bolt from temple to temple, and one fork splitting off it on each frame: thin, so both stay legible
    main = -4.9 + bolt(x, 57 * f + 3, 0.65, 0.95)
    near = np.clip(1.7 - np.abs(x), 0, 1)                  # it arcs up to cross on the bridge, not the nose
    main = main * (1 - near) - (5.45 + bolt(x, 57 * f + 21, 0.3, 0.2)) * near
    fork = main + np.where(f % 2, -1, 1) * np.clip(np.abs(x - ((f * 3) % 5 - 2)) * 0.55, 0, 1.0) \
        + bolt(x, 57 * f + 9, 0.45, 0.3)
    for line, width, span in ((main, 1.0, np.ones_like(x, bool)), (fork, 0.6, np.abs(x - ((f * 3) % 5 - 2)) < 2.2)):
        # how far each pixel is from the stroke, counting the steep stretches between kinks
        slope = np.gradient(line, axis=1) * PPU
        d = np.where(span, np.abs(y - line) / np.sqrt(1 + slope ** 2), 99.0) * PPU / width
        d = d * (1 + 0.9 * near)                                # finer across the bridge, or it fills solid
        core = d < 0.62
        edge = (d >= 0.62) & (d < 1.5)
        rgb[core] = hot
        alpha = np.maximum(alpha, np.where(core, 255, np.where(edge, 215, 0)))
    alpha = np.where((lenses | bridge) & (alpha > 0), alpha, 0)
    return np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)


if __name__ == '__main__':
    Image.fromarray(np.concatenate([frame(f) for f in range(FRAMES)]), 'RGBA').save(OUT)
