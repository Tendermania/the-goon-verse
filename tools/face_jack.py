"""Draws Jack's face: flat anime pixel art, 32x32, one texel per quarter of a model unit."""
import os
from PIL import Image, ImageDraw

SKIN, SHADE, LINE = (154, 98, 64), (122, 74, 48), (20, 12, 14)
WHITE, IRIS, DEEP, GLINT = (246, 242, 240), (176, 104, 214), (92, 40, 130), (255, 236, 255)

im = Image.new('RGB', (32, 32), SKIN)
d = ImageDraw.Draw(im)
for x in (0, 31):
    d.line([(x, 0), (x, 31)], fill=SHADE)
d.line([(1, 31), (30, 31)], fill=SHADE)
d.line([(0, 0), (31, 0)], fill=SHADE)


def mirror(points):
    return [(31 - x, y) for x, y in points]


for flip in (False, True):
    m = mirror if flip else (lambda p: p)
    d.polygon(m([(3, 14), (6, 13), (13, 17), (13, 20), (11, 21), (5, 20), (3, 17)]), fill=WHITE)
    d.polygon(m([(8, 15), (12, 17), (12, 20), (8, 20)]), fill=IRIS)
    d.polygon(m([(9, 17), (11, 18), (11, 19), (9, 19)]), fill=DEEP)
    d.point(m([(9, 17)]), fill=GLINT)
    d.line(m([(3, 14), (6, 13), (13, 17)]), fill=LINE)                 # upper lid
    d.polygon(m([(2, 9), (6, 9), (14, 14), (14, 16), (12, 16), (5, 12), (2, 11)]), fill=LINE)  # brow
    d.line(m([(5, 21), (10, 22)]), fill=SHADE)
    d.line(m([(3, 23), (5, 26)]), fill=(140, 88, 58))                  # cheek plane
d.line([(16, 19), (16, 24)], fill=SHADE)
d.line([(14, 24), (16, 24)], fill=SHADE)
d.line([(15, 19), (15, 22)], fill=(172, 114, 76))
d.line([(12, 27), (19, 27)], fill=(70, 30, 28))                       # a tight smirk
d.point([(20, 26)], fill=(70, 30, 28))
d.line([(13, 28), (18, 28)], fill=(176, 108, 92))
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheets', 'jack_black.png'))
