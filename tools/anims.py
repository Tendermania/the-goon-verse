"""Keyframe choreography.  Authored pose by pose: every attack is wind-up, hold, snap, follow-through, settle.

A pose is a dict of part rotations in degrees.  Shorthands: arms / fore / legs / shins / wings pose both sides
(mirrored), `drop` sinks the hips, `lift` and `push` move the whole upper body up / forward."""


import math


def P(t, **kw):
    return (t, kw)


def anim(*poses, loop=False):
    tracks = {}
    expanded = []
    for t, kw in poses:
        rot, pos = {}, {}
        for key, val in kw.items():
            if key in ('arms', 'fore', 'legs', 'shins', 'wings'):
                stem = {'arms': 'arm', 'fore': 'forearm', 'legs': 'leg', 'shins': 'shin', 'wings': 'wing'}[key]
                x, y, z = val
                rot[f'right_{stem}'] = (x, y, z)
                rot[f'left_{stem}'] = (x, -y, -z)
            elif key in ('drop', 'lift', 'push'):
                continue
            else:
                rot[{'ra': 'right_arm', 'la': 'left_arm', 'rf': 'right_forearm', 'lf': 'left_forearm',
                     'rl': 'right_leg', 'll': 'left_leg', 'rs': 'right_shin', 'ls': 'left_shin'}.get(key, key)] = val
        drop, lift, push = kw.get('drop', 0), kw.get('lift', 0), kw.get('push', 0)
        pos['body'] = (0, lift - drop, -push)
        pos['right_leg'] = pos['left_leg'] = (0, lift - drop, 0)
        expanded.append((t, rot, pos))
    for kind, index in (('rot', 1), ('pos', 2)):
        names = sorted({n for e in expanded for n, v in e[index].items() if any(v)})
        for n in names:
            tracks.setdefault(n, []).extend((e[0], kind, *e[index].get(n, (0, 0, 0))) for e in expanded)
    return (poses[-1][0], loop, tracks)


Z = dict()  # rest pose
CROUCH = dict(drop=1.6, legs=(-32, 0, 5), shins=(56, 0, 0))

IDLE = anim(P(0, fore=(-8, 0, 0), arms=(0, 0, 3)),
            P(1.5, lift=0.45, head=(2, 0, 0), arms=(2, 0, 7), fore=(-13, 0, 0)),
            P(3.0, fore=(-8, 0, 0), arms=(0, 0, 3)), loop=True)

# ---- fliers
FLY = anim(P(0, body=(24, 0, 0), head=(-20, 0, 0), arms=(28, 0, 16), fore=(-20, 0, 0), rl=(30, 0, 3), ll=(40, 0, -3),
             shins=(20, 0, 0), wings=(40, 0, -55), cape=(45, 0, 0)),
           P(0.1, body=(25, 0, 0), head=(-20, 0, 0), arms=(31, 0, 19), fore=(-20, 0, 0), rl=(33, 0, 3), ll=(37, 0, -3),
             shins=(24, 0, 0), wings=(40, 0, -18), cape=(50, 0, 0)),
           P(0.2, body=(26, 0, 0), head=(-20, 0, 0), arms=(34, 0, 22), fore=(-22, 0, 0), rl=(36, 0, 3), ll=(34, 0, -3),
             shins=(28, 0, 0), wings=(40, 0, -55), cape=(56, 0, 0)),
           P(0.3, body=(25, 0, 0), head=(-20, 0, 0), arms=(31, 0, 19), fore=(-21, 0, 0), rl=(33, 0, 3), ll=(37, 0, -3),
             shins=(24, 0, 0), wings=(40, 0, -18), cape=(50, 0, 0)),
           P(0.4, body=(24, 0, 0), head=(-20, 0, 0), arms=(28, 0, 16), fore=(-20, 0, 0), rl=(30, 0, 3), ll=(40, 0, -3),
             shins=(20, 0, 0), wings=(40, 0, -55), cape=(45, 0, 0)), loop=True)

# ---- shared by the bosses
PUNCH = anim(P(0), P(0.25, body=(0, -34, 0), ra=(38, 0, 24), rf=(-100, 0, 0), la=(-45, 0, -10), lf=(-60, 0, 0),
                      ll=(-18, 0, 0), ls=(20, 0, 0), drop=0.6),
             P(0.32, body=(-3, -38, 0), ra=(44, 0, 26), rf=(-108, 0, 0), la=(-48, 0, -10), lf=(-62, 0, 0),
               ll=(-20, 0, 0), ls=(22, 0, 0), drop=0.7),
             P(0.42, body=(14, 38, 0), head=(0, -20, 0), ra=(-102, -10, 0), rf=(2, 0, 0), la=(30, 0, -22),
               lf=(-35, 0, 0), ll=(-30, 0, 0), ls=(30, 0, 0), rl=(18, 0, 0), push=2.5, drop=1.0),
             P(0.55, body=(11, 31, 0), head=(0, -14, 0), ra=(-92, -10, 0), rf=(-6, 0, 0), la=(24, 0, -18),
               lf=(-30, 0, 0), ll=(-26, 0, 0), ls=(28, 0, 0), rl=(14, 0, 0), push=2.0, drop=0.9),
             P(0.8))

HAMMER = anim(P(0), P(0.45, body=(-18, 0, 0), head=(8, 0, 0), arms=(-168, 0, 12), fore=(-25, 0, 0), lift=1.2),
              P(0.8, body=(-28, 0, 0), head=(14, 0, 0), arms=(-192, 0, 6), fore=(-40, 0, 0), lift=1.8),
              P(0.95, body=(48, 0, 0), head=(-32, 0, 0), arms=(-58, 0, 4), fore=(-4, 0, 0), push=2, **CROUCH),
              P(1.05, body=(43, 0, 0), head=(-28, 0, 0), arms=(-48, 0, 8), fore=(-10, 0, 0), push=2, **CROUCH),
              P(1.35, body=(40, 0, 0), head=(-24, 0, 0), arms=(-46, 0, 8), fore=(-12, 0, 0), push=1.5, **CROUCH),
              P(1.6))

LEAP = anim(P(0),  # coil, spring, hang at the apex, crash down
            P(0.45, body=(30, 0, 0), head=(-24, 0, 0), arms=(46, 0, 20), fore=(-30, 0, 0), wings=(20, 0, -20),
              drop=2.6, legs=(-52, 0, 7), shins=(92, 0, 0)),
            P(0.6, body=(32, 0, 0), head=(-26, 0, 0), arms=(52, 0, 22), fore=(-34, 0, 0), wings=(20, 0, -24),
              drop=2.8, legs=(-55, 0, 7), shins=(96, 0, 0)),
            P(0.72, body=(-14, 0, 0), arms=(-150, 0, 26), fore=(-20, 0, 0), wings=(40, 0, -60), lift=1,
              legs=(14, 0, 4), shins=(8, 0, 0)),
            P(1.1, body=(-22, 0, 0), head=(16, 0, 0), arms=(-186, 0, 14), fore=(-42, 0, 0), wings=(40, 0, -35),
              legs=(-60, 0, 6), shins=(100, 0, 0)),
            P(1.3, body=(-4, 0, 0), arms=(-160, 0, 12), fore=(-30, 0, 0), wings=(40, 0, -60),
              legs=(-30, 0, 6), shins=(60, 0, 0)),
            P(1.4, body=(46, 0, 0), head=(-32, 0, 0), arms=(-40, 0, 24), fore=(-6, 0, 0), wings=(10, 0, -10),
              drop=3.0, legs=(-58, 0, 12), shins=(102, 0, 0)),
            P(1.75, body=(38, 0, 0), head=(-26, 0, 0), arms=(-34, 0, 22), fore=(-10, 0, 0), drop=2.4,
              legs=(-46, 0, 10), shins=(82, 0, 0)),
            P(2.2))

LASER = anim(P(0), P(0.35, body=(10, 0, 0), head=(26, 0, 0), arms=(-30, -30, 0), fore=(-95, 0, 0), **CROUCH),
             P(0.6, body=(12, 0, 0), head=(30, 0, 0), arms=(-34, -34, 0), fore=(-105, 0, 0), **CROUCH),
             P(0.7, body=(-10, 0, 0), head=(-4, 0, 0), arms=(26, 0, 40), fore=(-24, 0, 0), wings=(30, 0, -40),
               legs=(-8, 0, 9)),
             P(2.3, body=(-8, 0, 0), head=(2, 0, 0), arms=(24, 0, 36), fore=(-22, 0, 0), wings=(30, 0, -36),
               legs=(-8, 0, 9)),
             P(2.6))

SUMMON = anim(P(0), P(0.5, body=(24, 0, 0), head=(20, 0, 0), arms=(-40, -40, 0), fore=(-80, 0, 0), **CROUCH),
              P(0.95, body=(-18, 0, 0), head=(-30, 0, 0), arms=(-42, 0, 112), fore=(-30, 0, 0), wings=(40, 0, -62),
                lift=1.5),
              P(1.1, body=(-20, 0, 0), head=(-34, 6, 0), arms=(-52, 0, 130), fore=(-18, 0, 0), wings=(40, 0, -30),
                lift=2),
              P(1.25, body=(-19, 0, 0), head=(-34, -6, 0), arms=(-48, 0, 124), fore=(-22, 0, 0), wings=(40, 0, -62),
                lift=2),
              P(1.55, body=(-18, 0, 0), head=(-30, 0, 0), arms=(-50, 0, 126), fore=(-20, 0, 0), wings=(40, 0, -40),
                lift=1.8),
              P(2.0))

# entrance: rise out of a kneel, look up, throw the arms wide and bellow
INTRO = anim(P(0, body=(52, 0, 0), head=(34, 0, 0), arms=(-30, 0, 8), fore=(-20, 0, 0), drop=5,
               rl=(-85, 0, 0), rs=(95, 0, 0), ll=(10, 0, 0), ls=(80, 0, 0)),
             P(0.8, body=(48, 0, 0), head=(36, 0, 0), arms=(-28, 0, 8), fore=(-20, 0, 0), drop=4.8,
               rl=(-85, 0, 0), rs=(95, 0, 0), ll=(10, 0, 0), ls=(80, 0, 0)),
             P(1.15, body=(40, 0, 0), head=(-20, 0, 0), arms=(-24, 0, 14), fore=(-30, 0, 0), drop=4,
               rl=(-78, 0, 0), rs=(88, 0, 0), ll=(6, 0, 0), ls=(70, 0, 0)),
             P(1.65, body=(14, 0, 0), head=(14, 0, 0), arms=(-60, -30, 0), fore=(-100, 0, 0), **CROUCH),
             P(1.8, body=(-22, 0, 0), head=(-32, 0, 0), arms=(10, 0, 82), fore=(-48, 0, 0), wings=(40, 0, -62),
               lift=1, legs=(-6, 0, 10)),
             P(1.95, body=(-19, 0, 0), head=(-28, 10, 0), arms=(8, 0, 76), fore=(-52, 0, 0), wings=(40, 0, -30),
               legs=(-6, 0, 10)),
             P(2.1, body=(-22, 0, 0), head=(-32, -10, 0), arms=(10, 0, 82), fore=(-48, 0, 0), wings=(40, 0, -62),
               legs=(-6, 0, 10)),
             P(2.25, body=(-19, 0, 0), head=(-28, 6, 0), arms=(8, 0, 76), fore=(-52, 0, 0), wings=(40, 0, -30),
               legs=(-6, 0, 10)),
             P(2.5))

# half health: stagger, curl up, explode outward
ROAR = anim(P(0), P(0.2, body=(-24, 0, 8), head=(-20, 0, 16), arms=(-20, 0, 30), rl=(-22, 0, 0), rs=(30, 0, 0)),
            P(0.6, body=(44, 0, 0), head=(26, 0, 0), arms=(-66, -44, 0), fore=(-112, 0, 0), **CROUCH),
            P(1.0, body=(48, 0, 0), head=(30, 0, 0), arms=(-70, -48, 0), fore=(-118, 0, 0), **CROUCH),
            P(1.12, body=(-30, 0, 0), head=(-38, 0, 0), arms=(16, 0, 96), fore=(-26, 0, 0), wings=(40, 0, -66),
              lift=2, legs=(-8, 0, 13)),
            P(1.3, body=(-26, 0, 0), head=(-32, 12, 0), arms=(14, 0, 90), fore=(-30, 0, 0), wings=(40, 0, -26),
              legs=(-8, 0, 13)),
            P(1.45, body=(-29, 0, 0), head=(-36, -12, 0), arms=(16, 0, 96), fore=(-26, 0, 0), wings=(40, 0, -66),
              legs=(-8, 0, 13)),
            P(1.6, body=(-26, 0, 0), head=(-32, 6, 0), arms=(14, 0, 90), fore=(-30, 0, 0), legs=(-8, 0, 13)),
            P(2.0))

# three seconds: reel, drop to the knees, topple
DEATH = anim(P(0), P(0.25, body=(-32, 0, 10), head=(-34, 0, 20), arms=(-70, 0, 60), fore=(-30, 0, 0),
                     rl=(-24, 0, 0), rs=(34, 0, 0)),
             P(0.7, body=(-12, 0, -10), head=(10, 0, -18), arms=(-10, 0, 26), fore=(-50, 0, 0),
               ll=(-18, 0, 0), ls=(30, 0, 0), drop=1.5),
             P(1.2, body=(6, 0, 6), head=(24, 0, 8), arms=(6, 0, 10), drop=5, legs=(-6, 0, 4), shins=(88, 0, 0)),
             P(1.55, body=(14, 0, 2), head=(36, 0, 4), arms=(8, 0, 6), drop=5.4, legs=(-4, 0, 4), shins=(90, 0, 0)),
             P(2.1, body=(14, 0, 0), head=(40, 0, 0), arms=(8, 0, 6), drop=5.4, legs=(-4, 0, 4), shins=(90, 0, 0)),
             P(2.45, body=(92, 0, 0), head=(-20, 24, 0), arms=(-160, 0, 24), fore=(-10, 0, 0), drop=10, push=2,
               legs=(70, 0, 8), shins=(16, 0, 0)),
             P(2.55, body=(84, 0, 0), head=(-12, 26, 0), arms=(-154, 0, 26), drop=9.4, push=2,
               legs=(68, 0, 8), shins=(20, 0, 0)),
             P(2.7, body=(90, 0, 0), head=(-18, 28, 0), arms=(-160, 0, 26), drop=10, push=2,
               legs=(70, 0, 8), shins=(16, 0, 0)),
             P(3.0, body=(90, 0, 0), head=(-18, 28, 0), arms=(-160, 0, 26), drop=10, push=2,
               legs=(70, 0, 8), shins=(16, 0, 0)))

STAGGER = anim(P(0), P(0.1, body=(-34, 0, 14), head=(-30, 0, 22), arms=(-60, 0, 66), rl=(-30, 0, 0), rs=(36, 0, 0)),
               P(0.45, body=(38, 0, -8), head=(24, 0, -10), arms=(-18, 0, 10), fore=(-30, 0, 0), **CROUCH),
               P(1.0, body=(34, 0, 6), head=(20, 14, 8), arms=(-16, 0, 10), fore=(-30, 0, 0), **CROUCH),
               P(1.5))

# ---- heavyweights
GRAB = anim(P(0), P(0.3, body=(18, 0, 0), arms=(-60, 0, 62), fore=(-28, 0, 0), **CROUCH),
            P(0.45, body=(34, 0, 0), head=(-22, 0, 0), arms=(-82, 26, 0), fore=(-30, 0, 0), push=3, **CROUCH),
            P(0.75, body=(-16, 0, 0), head=(12, 0, 0), arms=(-176, 8, 0), fore=(-16, 0, 0), lift=1.5),
            P(1.0, body=(-10, -62, 0), head=(6, 30, 0), arms=(-166, 6, 0), fore=(-24, 0, 0)),
            P(1.15, body=(-14, -72, 0), head=(8, 36, 0), arms=(-170, 6, 0), fore=(-28, 0, 0), drop=0.6),
            P(1.27, body=(24, 58, 0), head=(-10, -28, 0), arms=(-52, 0, 8), fore=(-2, 0, 0), push=2, **CROUCH),
            P(1.5, body=(18, 46, 0), head=(-6, -20, 0), arms=(-30, 0, 14), fore=(-10, 0, 0), **CROUCH),
            P(1.8))

HEADBUTT = anim(P(0), P(0.3, body=(24, 0, 0), arms=(-80, 0, 46), fore=(-30, 0, 0), push=3, **CROUCH),
                P(0.5, body=(2, 0, 0), arms=(-92, 30, 0), fore=(-55, 0, 0)),
                P(0.68, body=(-36, 0, 0), head=(-42, 0, 0), arms=(-108, 26, 0), fore=(-42, 0, 0), lift=1,
                  rl=(-14, 0, 0), rs=(20, 0, 0)),
                P(0.8, body=(50, 0, 0), head=(34, 0, 0), arms=(-74, 30, 0), fore=(-62, 0, 0), push=2.5, **CROUCH),
                P(0.95, body=(40, 0, 0), head=(20, 0, 0), arms=(-76, 30, 0), fore=(-60, 0, 0), push=2, **CROUCH),
                P(1.1, body=(-12, 0, 0), head=(-10, 0, 0), arms=(-40, 0, 40)),
                P(1.5))

SUPLEX = anim(P(0), P(0.35, body=(40, 0, 0), head=(-26, 0, 0), arms=(-78, 22, 0), fore=(-34, 0, 0), push=3, **CROUCH),
              P(0.55, body=(44, 0, 0), head=(-28, 0, 0), arms=(-72, 30, 0), fore=(-48, 0, 0), push=2, drop=2.6,
                legs=(-50, 0, 9), shins=(90, 0, 0)),
              P(0.8, body=(-22, 0, 0), arms=(-140, 20, 0), fore=(-30, 0, 0), lift=3, legs=(8, 0, 5), shins=(12, 0, 0)),
              P(1.1, body=(-62, 0, 0), head=(-20, 0, 0), arms=(-182, 10, 0), fore=(-30, 0, 0), legs=(-40, 0, 7),
                shins=(78, 0, 0)),
              P(1.35, body=(-102, 0, 0), head=(-30, 0, 0), arms=(-190, 8, 0), fore=(-8, 0, 0), drop=5, push=-3,
                legs=(-60, 0, 10), shins=(100, 0, 0)),
              P(1.55, body=(-92, 0, 0), head=(-20, 0, 0), arms=(-180, 8, 0), fore=(-14, 0, 0), drop=4.4, push=-3,
                legs=(-56, 0, 10), shins=(96, 0, 0)),
              P(2.0))

# ---- professor
CAST = anim(P(0), P(0.3, body=(14, 26, 0), head=(16, -14, 0), ra=(28, 0, 20), rf=(-70, 0, 0), la=(-70, 30, 0),
                    lf=(-80, 0, 0), drop=0.8, legs=(-14, 0, 3), shins=(24, 0, 0)),
            P(0.55, body=(-12, -12, 0), head=(-24, 6, 0), ra=(-178, 0, 12), rf=(-6, 0, 0), la=(-20, 0, -58),
              lf=(-20, 0, 0), lift=1),
            P(0.68, body=(-14, -12, 0), head=(-28, 6, 0), ra=(-186, 0, 6), rf=(-4, 0, 0), la=(-22, 0, -66),
              lf=(-16, 0, 0), lift=1.3),
            P(0.78, body=(22, 14, 0), head=(-12, -8, 0), ra=(-70, -8, 0), rf=(-4, 0, 0), la=(24, 0, -40),
              lf=(-30, 0, 0), ll=(-28, 0, 0), ls=(30, 0, 0), push=2, drop=0.8),
            P(1.05, body=(18, 10, 0), head=(-10, -6, 0), ra=(-66, -8, 0), rf=(-8, 0, 0), la=(20, 0, -36),
              lf=(-30, 0, 0), ll=(-24, 0, 0), ls=(28, 0, 0), push=1.5, drop=0.6),
            P(1.4))

PRANK = anim(P(0), P(0.4, body=(56, 0, 0), head=(-30, 0, 0), la=(46, 0, -44), ra=(-24, 0, 22), lf=(-12, 0, 0),
                     rf=(-60, 0, 0), ll=(16, 0, 0), ls=(8, 0, 0)),
             P(0.75, body=(60, 0, 0), head=(-34, 8, 0), la=(52, 0, -48), ra=(-26, 0, 22), lf=(-12, 0, 0),
               rf=(-64, 0, 0), ll=(18, 0, 0), ls=(8, 0, 0)),
             P(0.95, body=(18, 0, 0), head=(10, 0, 0), arms=(-70, -36, 0), fore=(-100, 0, 0), **CROUCH),
             P(1.15, body=(-16, 0, 0), head=(-12, 0, 20), arms=(-60, 0, 98), fore=(-30, 0, 0), lift=2,
               rl=(-6, 0, 16), ll=(-6, 0, -16)),
             P(1.3, body=(-12, 0, 14), head=(-10, 0, -18), arms=(-60, 0, 72), fore=(-64, 0, 0), ll=(-34, 0, -10),
               ls=(44, 0, 0)),
             P(1.45, body=(-12, 0, -14), head=(-10, 0, 18), arms=(-60, 0, 98), fore=(-30, 0, 0), rl=(-34, 0, 10),
               rs=(44, 0, 0)),
             P(1.6, body=(-12, 0, 14), head=(-10, 0, -18), arms=(-60, 0, 72), fore=(-64, 0, 0), ll=(-34, 0, -10),
               ls=(44, 0, 0)),
             P(2.0))

# ---- the jokers' routine: sway, point, point, spin, get low, finish
def _sway(t, s, up, low=0.0):
    """One beat to the side s (-1 or 1): hips out, head against them, one arm high and one on the hip."""
    high, hip = (-150, 0, 28), (-18, 0, 52)
    bend = dict(rf=(-18, 0, 0), lf=(-95, 0, 0)) if up > 0 else dict(rf=(-95, 0, 0), lf=(-18, 0, 0))
    right, left = (high, (hip[0], -hip[1], -hip[2])) if up > 0 else (hip, (high[0], -high[1], -high[2]))
    return P(t, body=(4, 14 * s, 13 * s), head=(-6, -10 * s, -18 * s), ra=right, la=left,
             rl=(-24 if s < 0 else 0, 0, 7), ll=(-24 if s > 0 else 0, 0, -7),
             rs=(38 if s < 0 else 6, 0, 0), ls=(38 if s > 0 else 6, 0, 0), drop=0.5 + low, **bend)


DANCE = anim(P(0), _sway(0.25, -1, 1), P(0.4, lift=1.4, body=(-4, 0, 0), arms=(-90, 0, 40), fore=(-60, 0, 0)),
             _sway(0.55, 1, -1), P(0.7, lift=1.4, body=(-4, 0, 0), arms=(-90, 0, 40), fore=(-60, 0, 0)),
             _sway(0.85, -1, 1), _sway(1.15, 1, 1, 0.6), _sway(1.45, -1, -1), _sway(1.75, 1, -1, 0.6),
             P(1.95, body=(8, -60, 0), arms=(0, 0, 70), fore=(-30, 0, 0), **CROUCH),
             P(2.15, body=(0, 150, 0), arms=(-20, 0, 100), lift=2, rl=(-40, 0, 6), rs=(70, 0, 0)),
             P(2.35, body=(0, 300, 0), arms=(-20, 0, 100), lift=1.2),
             P(2.55, body=(6, 360, 0), arms=(-60, 0, 30), fore=(-90, 0, 0), **CROUCH),
             P(2.75, body=(20, 372, 14), head=(-14, 0, -20), arms=(-84, -30, 0), fore=(-40, 0, 0), drop=2.4,
               legs=(-44, 0, 14), shins=(74, 0, 0)),
             P(2.95, body=(20, 348, -14), head=(-14, 0, 20), arms=(-84, 30, 0), fore=(-40, 0, 0), drop=2.4,
               legs=(-44, 0, 14), shins=(74, 0, 0)),
             P(3.15, body=(20, 372, 14), head=(-14, 0, -20), arms=(-84, -30, 0), fore=(-40, 0, 0), drop=2.4,
               legs=(-44, 0, 14), shins=(74, 0, 0)),
             P(3.4, body=(-14, 360, 0), head=(-18, 0, 0), arms=(-166, 0, 36), fore=(-6, 0, 0), lift=2.6,
               legs=(0, 0, 16)),
             P(3.65, body=(-10, 360, 10), head=(-10, 0, 16), ra=(-164, 0, 40), la=(-30, 0, -70), lf=(-90, 0, 0),
               rl=(0, 0, 4), ll=(-28, 0, -12), ls=(40, 0, 0), drop=0.6),
             P(4.0, body=(0, 360, 0)))

# ---- stalker
SWIPE = anim(P(0), P(0.2, body=(-6, -40, 0), head=(0, 30, 18), ra=(-122, 0, 70), rf=(-50, 0, 0), la=(-20, 0, -30)),
             P(0.34, body=(-8, -46, 0), head=(0, 34, 22), ra=(-134, 0, 76), rf=(-58, 0, 0), la=(-22, 0, -34)),
             P(0.44, body=(22, 46, 0), head=(0, -34, -14), ra=(-58, -44, -14), rf=(-4, 0, 0), la=(30, 0, -30),
               push=2.5, **CROUCH),
             P(0.6, body=(18, 38, 0), head=(0, -28, -10), ra=(-40, -40, -12), rf=(-8, 0, 0), la=(24, 0, -26),
               push=2, **CROUCH),
             P(0.7, body=(10, 14, 0), ra=(-30, -10, 0)), P(0.9))

# ---- minions
STAB = anim(P(0), P(0.25, body=(0, -28, 0), head=(0, 20, 14), ra=(20, 0, 16), rf=(-105, 0, 0), la=(-60, 0, -20),
                    lf=(-30, 0, 0), drop=0.7, ll=(-20, 0, 0), ls=(24, 0, 0)),
            P(0.4, body=(20, 30, 0), head=(0, -22, -12), ra=(-96, -12, 0), rf=(0, 0, 0), la=(34, 0, -26),
              push=3, ll=(-36, 0, 0), ls=(34, 0, 0), rl=(20, 0, 0), drop=1),
            P(0.55, body=(16, 24, 0), ra=(-88, -12, 0), push=2.4, ll=(-32, 0, 0), ls=(32, 0, 0), drop=0.9),
            P(0.8))

POUND = anim(P(0), P(0.3, body=(-14, 0, 0), head=(10, 0, 0), arms=(-162, 0, 22), fore=(-52, 0, 0), lift=0.8),
             P(0.4, body=(36, 0, 0), head=(-22, 0, 0), arms=(-52, 0, 8), fore=(-6, 0, 0), push=2, **CROUCH),
             P(0.58, body=(30, 0, 0), head=(-18, 0, 0), arms=(-46, 0, 10), fore=(-12, 0, 0), push=1.5, **CROUCH),
             P(0.8))

# ---- the god of rock-bottom gravity: he hovers, powers up, blinks and fires
def hover(**kw):
    """Floating: one knee drawn up, fists loose at the hips."""
    base = dict(arms=(6, 0, 14), fore=(-34, 0, 0), rl=(-28, 0, 4), rs=(52, 0, 0), ll=(6, 0, -3), ls=(12, 0, 0))
    base.update(kw)
    return base


GOD_IDLE = anim(P(0, lift=2.0, head=(4, 0, 0), aura=(0, 0, 0), **hover()),
                P(0.75, lift=3.0, head=(0, 0, 0), **hover(arms=(4, 0, 18), rs=(58, 0, 0))),
                P(1.5, lift=3.6, head=(-4, 0, 0), **hover(arms=(2, 0, 20), rs=(60, 0, 0), ls=(16, 0, 0))),
                P(2.25, lift=3.0, head=(0, 0, 0), **hover(arms=(4, 0, 18))),
                P(3.0, lift=2.0, head=(4, 0, 0), **hover()), loop=True)

# brace, fists clenched, a short violent tremble, then everything snaps open
def _power():
    brace = dict(body=(20, 0, 0), head=(22, 0, 0), arms=(-8, 0, 30), fore=(-96, 0, 0), drop=3,
                 legs=(-30, 0, 20), shins=(58, 0, 0))
    poses = [P(0, **hover()), P(0.12, lift=2.5, **hover(arms=(20, 0, 30))), P(0.25, **brace)]
    for i in range(12):
        k = 0.8 + i * 0.3
        s = 1 if i % 2 else -1
        poses.append(P(0.3 + i * 0.05, body=(20 - i * 0.6, s * k, s * k), head=(22 - i * 2, -s * k, 0),
                       arms=(-8, 0, 30 + i * 1.5), fore=(-98, s * k, 0), drop=3 + i * 0.08, legs=(-30, 0, 20),
                       shins=(58, 0, 0)))
    burst = dict(body=(-24, 0, 0), head=(-38, 0, 0), arms=(22, 0, 66), fore=(-34, 0, 0), rl=(-4, 0, 17),
                 ll=(8, 0, -17), rs=(14, 0, 0), ls=(8, 0, 0))
    poses += [P(0.92, drop=4, body=(30, 0, 0), head=(28, 0, 0), arms=(-20, 0, 18), fore=(-105, 0, 0),
                legs=(-34, 0, 20), shins=(66, 0, 0)),
              P(1.02, lift=4, **burst), P(1.18, lift=5.4, **burst), P(1.45, lift=5.0, **burst),
              P(1.8, **hover())]
    return anim(*poses)


POWER = _power()

# cupped hands drawn to the hip, held while it grows, thrust forward, held through the beam
BEAM_CHARGE = anim(P(0, **hover()),
                   P(0.35, body=(6, -40, 0), head=(0, 34, 0), ra=(20, 0, 10), rf=(-78, 0, 0), la=(-36, -44, 0),
                     lf=(-64, 0, 0), legs=(-24, 0, 14), shins=(40, 0, 0), drop=1.6),
                   P(1.0, body=(12, -52, 0), head=(-4, 46, 0), ra=(28, 0, 12), rf=(-92, 0, 0), la=(-32, -52, 0),
                     lf=(-72, 0, 0), legs=(-32, 0, 16), shins=(54, 0, 0), drop=2.4),
                   P(1.55, body=(14, -56, 0), head=(-6, 50, 0), ra=(30, 0, 12), rf=(-96, 0, 0), la=(-30, -54, 0),
                     lf=(-76, 0, 0), legs=(-34, 0, 16), shins=(58, 0, 0), drop=2.6),
                   P(1.7, body=(-6, 8, 0), head=(2, -6, 0), arms=(-94, -12, 0), fore=(-4, 0, 0), rl=(30, 0, 8),
                     rs=(10, 0, 0), ll=(-34, 0, -8), ls=(44, 0, 0), push=-1),
                   P(3.3, body=(-10, 8, 0), head=(4, -6, 0), arms=(-92, -12, 0), fore=(-6, 0, 0), rl=(34, 0, 8),
                     rs=(12, 0, 0), ll=(-30, 0, -8), ls=(40, 0, 0), push=-3),
                   P(3.8, **hover()))

# both palms firing turn about: the barrage
def _barrage():
    poses = [P(0, **hover()), P(0.3, body=(6, 0, 0), arms=(-60, 0, 20), fore=(-90, 0, 0), **{'legs': (-14, 0, 12)},
                                shins=(26, 0, 0))]
    for i in range(18):
        r = i % 2
        poses.append(P(0.45 + i * 0.15, body=(4, 20 if r else -20, 0), head=(0, -14 if r else 14, 0),
                       ra=(-94, -6, 0) if r else (-34, 0, 24), rf=(-2, 0, 0) if r else (-104, 0, 0),
                       la=(-34, 0, -24) if r else (-94, 6, 0), lf=(-104, 0, 0) if r else (-2, 0, 0),
                       legs=(-14, 0, 14), shins=(26, 0, 0), push=-1 if r else 0))
    poses.append(P(3.5, **hover()))
    return anim(*poses)


BARRAGE = _barrage()

# one hand to the sky: the orb swells overhead, then is hurled down
SPHERE = anim(P(0, **hover()),
              P(0.4, body=(-8, 0, 0), head=(-30, 0, 0), ra=(-178, 0, 6), rf=(0, 0, 0), la=(8, 0, -30), lf=(-20, 0, 0),
                lift=2, rl=(-40, 0, 6), rs=(70, 0, 0)),
              P(1.5, body=(-16, 0, 0), head=(-36, 0, 0), ra=(-188, 0, 2), rf=(0, 0, 0), la=(12, 0, -36),
                lf=(-24, 0, 0), lift=3.4, rl=(-44, 0, 6), rs=(78, 0, 0)),
              P(1.75, body=(-30, -20, 0), head=(-20, 14, 0), ra=(-212, 0, 6), rf=(-30, 0, 0), la=(-40, 0, -20), lift=4),
              P(1.9, body=(44, 24, 0), head=(-26, -16, 0), ra=(-44, -12, 0), rf=(0, 0, 0), la=(36, 0, -34),
                push=2, legs=(12, 0, 8), shins=(30, 0, 0)),
              P(2.2, body=(38, 20, 0), head=(-22, -12, 0), ra=(-38, -12, 0), la=(30, 0, -30), push=2,
                legs=(10, 0, 8), shins=(30, 0, 0)),
              P(2.6, **hover()))

# fist plunged into the ground: energy spikes erupt
SPIKE = anim(P(0, **hover()),
             P(0.35, body=(-16, -30, 0), head=(-4, 24, 0), ra=(-192, 0, 14), rf=(-44, 0, 0), la=(-40, 0, -30), lift=3,
               rl=(-50, 0, 0), rs=(80, 0, 0)),
             P(0.75, body=(-24, -36, 0), head=(-6, 30, 0), ra=(-204, 0, 10), rf=(-52, 0, 0), la=(-46, 0, -34), lift=4,
               rl=(-56, 0, 0), rs=(92, 0, 0)),
             P(0.9, body=(56, 18, 0), head=(-38, -10, 0), ra=(-58, 0, 0), rf=(0, 0, 0), la=(40, 0, -40), push=2,
               drop=3.4, rl=(-78, 0, 10), rs=(108, 0, 0), ll=(14, 0, -8), ls=(78, 0, 0)),
             P(1.5, body=(50, 14, 0), head=(-32, -8, 0), ra=(-54, 0, 0), la=(36, 0, -36), push=2, drop=3.2,
               rl=(-76, 0, 10), rs=(104, 0, 0), ll=(14, 0, -8), ls=(76, 0, 0)),
             P(1.9, **hover()))

# blink behind you: vanish wound up, arrive already swinging
STRIKE = anim(P(0, body=(0, -40, 0), head=(0, 30, 0), ra=(30, 0, 24), rf=(-112, 0, 0), la=(-64, 0, -16),
                lf=(-50, 0, 0), legs=(-20, 0, 10), shins=(36, 0, 0)),
              P(0.28, body=(-6, -52, 0), head=(0, 40, 0), ra=(42, 0, 30), rf=(-120, 0, 0), la=(-70, 0, -16),
                legs=(-22, 0, 10), shins=(40, 0, 0)),
              P(0.38, body=(18, 48, 0), head=(-4, -30, 0), ra=(-100, -14, 0), rf=(0, 0, 0), la=(36, 0, -28),
                push=4, rl=(30, 0, 4), ll=(-44, 0, -4), ls=(40, 0, 0)),
              P(0.55, body=(14, 40, 0), head=(-2, -24, 0), ra=(-90, -12, 0), la=(30, 0, -24), push=3,
                rl=(24, 0, 4), ll=(-38, 0, -4), ls=(36, 0, 0)),
              P(0.9, **hover()))

# ---- the energy scythe: three sweeps (right, left, overhead)
SLASH = anim(P(0, **hover()),
             P(0.3, body=(4, -56, 0), head=(0, 44, 0), ra=(-84, 0, 72), rf=(-24, 0, 0), la=(-40, 0, -30), push=-1),
             P(0.45, body=(10, -64, 0), head=(0, 50, 0), ra=(-86, 0, 80), rf=(-28, 0, 0), la=(-44, 0, -34)),
             P(0.55, body=(14, 58, 0), head=(0, -40, 0), ra=(-86, -48, 0), rf=(-6, 0, 0), la=(26, 0, -40), push=3),
             P(0.8, body=(8, 66, 0), head=(0, -48, 0), ra=(-80, -58, 0), rf=(-20, 0, 0), la=(30, 0, -44), push=2),
             P(0.95, body=(6, 62, 0), head=(0, -46, 0), ra=(-92, -62, 0), rf=(-30, 0, 0), la=(20, 0, -40)),
             P(1.08, body=(14, -54, 0), head=(0, 38, 0), ra=(-90, 0, 76), rf=(-2, 0, 0), la=(30, 0, -36), push=3),
             P(1.3, body=(-20, -20, 0), head=(-16, 14, 0), ra=(-190, 0, 24), rf=(-30, 0, 0), la=(-160, 0, -24),
               lf=(-30, 0, 0), lift=4, rl=(-48, 0, 0), rs=(80, 0, 0)),
             P(1.5, body=(-30, -24, 0), head=(-20, 18, 0), ra=(-206, 0, 20), rf=(-44, 0, 0), la=(-176, 0, -20),
               lf=(-44, 0, 0), lift=5, rl=(-56, 0, 0), rs=(92, 0, 0)),
             P(1.64, body=(48, 14, 0), head=(-30, -10, 0), ra=(-48, -8, 0), rf=(0, 0, 0), la=(-40, 14, 0),
               lf=(0, 0, 0), push=4, drop=3, rl=(-68, 0, 8), rs=(98, 0, 0), ll=(16, 0, -6), ls=(64, 0, 0)),
             P(1.95, body=(42, 10, 0), head=(-26, -8, 0), ra=(-44, -8, 0), la=(-36, 14, 0), push=3, drop=2.8,
               rl=(-66, 0, 8), rs=(94, 0, 0), ll=(16, 0, -6), ls=(62, 0, 0)),
             P(2.2, **hover()))

# scythe drawn far back, then one huge flat cut that leaves the blade
REAP = anim(P(0, **hover()),
            P(0.35, body=(8, -70, 0), head=(0, 56, 0), ra=(-70, 0, 84), rf=(-10, 0, 0), la=(-60, -20, 0), drop=1.5,
              legs=(-24, 0, 16), shins=(40, 0, 0)),
            P(0.75, body=(12, -82, 0), head=(0, 64, 0), ra=(-72, 0, 94), rf=(-14, 0, 0), la=(-66, -24, 0), drop=2.4,
              legs=(-32, 0, 18), shins=(54, 0, 0)),
            P(0.86, body=(18, 64, 0), head=(0, -46, 0), ra=(-84, -54, 0), rf=(0, 0, 0), la=(34, 0, -44), push=4,
              rl=(20, 0, 8), ll=(-42, 0, -8), ls=(38, 0, 0)),
            P(1.25, body=(14, 74, 0), head=(0, -54, 0), ra=(-74, -66, 0), rf=(-18, 0, 0), la=(38, 0, -48), push=3,
              rl=(18, 0, 8), ll=(-38, 0, -8), ls=(34, 0, 0)),
            P(1.7, **hover()))

# ---- Giga Nico Roach
EAT = anim(P(0), P(0.5, body=(28, 0, 0), head=(10, 0, 0), arms=(-70, 0, -8), fore=(-30, 0, 0), **{}),
           P(0.8, body=(22, 0, 0), arms=(-90, -20, -8), fore=(-60, 0, 0)),
           P(1.1, body=(-8, 0, 0), head=(-22, 0, 0), arms=(-120, -30, -10), fore=(-95, 0, 0)),
           P(1.25, body=(-4, 0, 0), head=(20, 0, 0), arms=(-112, -30, -10), fore=(-92, 0, 0)),
           P(1.4, body=(-6, 0, 0), head=(-12, 0, 0), arms=(-115, -30, -10), fore=(-94, 0, 0)),
           P(1.5, head=(18, 0, 0), arms=(-100, -25, -8), fore=(-80, 0, 0)), P(2.0))
THROW = anim(P(0), P(0.4, body=(30, 0, 0), arms=(-60, 0, -6), fore=(-25, 0, 0), **CROUCH),
             P(0.75, body=(-24, -20, 0), head=(6, 12, 0), ra=(-196, 0, 16), rf=(-45, 0, 0), la=(-70, 0, -30),
               ll=(-24, 0, 0), ls=(20, 0, 0), lift=1),
             P(0.9, body=(30, 26, 0), head=(-18, -10, 0), ra=(-55, -15, 0), rf=(0, 0, 0), la=(40, 0, -30),
               ll=(-30, 0, 0), ls=(32, 0, 0), push=2.5),
             P(1.1, body=(24, 20, 0), ra=(-40, -10, 0), la=(30, 0, -24), push=2), P(1.5))
QUAKE = anim(P(0), P(0.4, body=(-24, 0, 0), head=(10, 0, 0), arms=(-178, 0, 14), fore=(-30, 0, 0), wings=(20, 0, -30), lift=2),
             P(0.6, body=(-30, 0, 0), head=(14, 0, 0), arms=(-194, 0, 8), fore=(-42, 0, 0), wings=(20, 0, -40), lift=2.6),
             P(0.7, body=(52, 0, 0), head=(-34, 0, 0), arms=(-52, 0, 8), fore=(-2, 0, 0), push=3, **CROUCH),
             P(1.0, body=(46, 0, 0), head=(-28, 0, 0), arms=(-46, 0, 10), fore=(-10, 0, 0), push=2, **CROUCH),
             P(1.4))
UPPERCUT = anim(P(0, body=(36, 0, 0), arms=(40, 0, 20), fore=(-40, 0, 0), **CROUCH),
                P(0.55, body=(34, -30, 0), head=(-24, 20, 0), ra=(55, 0, 30), rf=(-70, 0, 0), la=(30, 0, -20), **CROUCH),
                P(0.7, body=(-22, 30, 0), head=(10, -16, 0), ra=(-170, -10, 6), rf=(-20, 0, 0), la=(30, 0, -34),
                  lift=2.2, rl=(14, 0, 0)),
                P(0.95, body=(-16, 24, 0), ra=(-182, -8, 6), rf=(-12, 0, 0), la=(24, 0, -28), lift=1.2), P(1.3))
MISSILE = anim(P(0), P(0.35, body=(32, 0, 0), arms=(44, 0, 24), fore=(-30, 0, 0), **CROUCH),
               P(0.65, body=(-16, 0, 0), head=(8, 0, 0), arms=(-30, 0, 48), fore=(-60, 0, 0), lift=2, legs=(-20, 0, 6), shins=(40, 0, 0)),
               P(0.95, body=(-22, 0, 0), arms=(-20, 0, 56), fore=(-70, 0, 0), legs=(-30, 0, 6), shins=(60, 0, 0)),
               P(1.1, body=(74, 0, 0), head=(-62, 0, 0), arms=(24, 0, 10), fore=(-6, 0, 0), legs=(46, 0, 3), shins=(12, 0, 0)),
               P(2.75, body=(74, 0, 0), head=(-62, 0, 0), arms=(28, 0, 10), fore=(-6, 0, 0), legs=(50, 0, 3), shins=(12, 0, 0)),
               P(3.0))
LAND = anim(P(0, body=(50, 0, 0), head=(-34, 0, 0), arms=(-30, 0, 30), **CROUCH),
            P(0.35, body=(38, 0, 0), head=(-24, 0, 0), arms=(-24, 0, 24), **CROUCH), P(0.8))
SPIN = anim(P(0), P(0.35, body=(10, -70, 0), arms=(0, 0, 66), fore=(-20, 0, 0), **CROUCH),
            P(0.55, body=(8, 180, 0), arms=(-6, 0, 92), drop=0.6), P(0.75, body=(8, 450, 0), arms=(-6, 0, 94), drop=0.4),
            P(0.95, body=(8, 720, 0), arms=(-6, 0, 92), drop=0.6), P(1.15, body=(8, 990, 0), arms=(-6, 0, 94), drop=0.4),
            P(1.35, body=(8, 1260, 0), arms=(-6, 0, 92), drop=0.6), P(1.55, body=(8, 1530, 0), arms=(-6, 0, 94), drop=0.4),
            P(1.75, body=(8, 1780, 0), arms=(-10, 0, 80), drop=0.8),
            P(1.92, body=(14, 1850, 0), head=(-8, -20, 0), arms=(-96, 0, 40), push=2, **CROUCH),
            P(2.3, body=(0, 1800, 0)))

# ---- the heavyweights
DIVE = anim(P(0, **CROUCH), P(0.3, body=(-20, 0, 0), arms=(-160, 0, 20), fore=(-30, 0, 0), legs=(20, 0, 6), shins=(40, 0, 0)),
            P(0.55, body=(-34, 0, 0), head=(14, 0, 0), arms=(-196, 0, 4), fore=(-50, 0, 0), legs=(26, 0, 6), shins=(60, 0, 0)),
            P(0.65, body=(58, 0, 0), head=(-36, 0, 0), arms=(-46, 0, 4), fore=(0, 0, 0), legs=(-20, 0, 4)),
            P(1.15, body=(50, 0, 0), head=(-30, 0, 0), arms=(-40, 0, 10), fore=(-8, 0, 0), **CROUCH), P(1.7))
CHARGE = anim(P(0), P(0.45, body=(-18, -20, 0), head=(14, 10, 0), ra=(-40, 0, 54), rf=(-90, 0, 0), la=(-20, 0, -40), lf=(-70, 0, 0)),
              P(0.7, body=(62, 0, 0), head=(-52, 0, 0), ra=(-160, 0, 8), rf=(-8, 0, 0), la=(46, 0, -14), legs=(34, 0, 4), shins=(30, 0, 0)),
              P(2.3, body=(62, 0, 0), head=(-52, 0, 0), ra=(-164, 0, 6), rf=(-6, 0, 0), la=(50, 0, -14), legs=(40, 0, 4), shins=(22, 0, 0)))
DRAG = anim(P(0, body=(34, 0, 0), head=(-24, 0, 0), ra=(-88, 0, 0), la=(30, 0, -30), legs=(38, 0, 4)),
            P(0.25, body=(42, -10, 0), head=(-30, 8, 0), ra=(-96, -6, 0), rf=(-12, 0, 0), la=(44, 0, -30), legs=(46, 0, 4)),
            P(0.6, body=(38, 8, 0), head=(-28, -6, 0), ra=(-84, 4, 0), rf=(-4, 0, 0), la=(36, 0, -34), legs=(36, 0, 4)),
            P(1.0, body=(44, -8, 0), head=(-30, 6, 0), ra=(-98, -6, 0), rf=(-14, 0, 0), la=(46, 0, -30), legs=(46, 0, 4)),
            P(1.4, body=(40, 6, 0), ra=(-86, 4, 0), la=(38, 0, -32), legs=(38, 0, 4)),
            P(1.8, body=(-10, 30, 0), head=(6, -16, 0), ra=(-30, -40, 30), la=(-20, 0, -30)), P(2.2))
CURL = anim(P(0), P(0.45, body=(26, 0, 0), arms=(-34, 0, 0), fore=(-10, 0, 0), **CROUCH),
            P(0.7, body=(-4, 0, 0), arms=(-6, 0, 0), fore=(-12, 0, 0)), P(1.0, body=(-12, 0, 0), head=(12, 0, 0), arms=(-14, 0, 0), fore=(-128, 0, 0)),
            P(1.35, arms=(-6, 0, 0), fore=(-12, 0, 0)), P(2.0, body=(-14, 0, 0), head=(14, 0, 0), arms=(-16, 0, 0), fore=(-134, 0, 0)),
            P(2.3, arms=(-8, 0, 0), fore=(-30, 0, 0)), P(2.6))

# ---- the Murphy Stalker
CLAWS = anim(P(0), P(0.4, body=(-6, -34, 0), head=(0, 24, 0), ra=(-130, 30, 40), rf=(-50, 0, 0), la=(-20, 0, -30), **CROUCH),
             P(0.6, body=(26, 40, 0), head=(-10, -28, 0), ra=(-40, -50, 0), rf=(-10, 0, 0), la=(-10, 0, -40), push=3),
             P(0.85, body=(-4, 36, 0), head=(0, -24, 0), la=(-130, -30, -40), lf=(-50, 0, 0), ra=(-20, 0, 30), **CROUCH),
             P(1.1, body=(28, -40, 0), head=(-10, 28, 0), la=(-40, 50, 0), lf=(-10, 0, 0), ra=(-10, 0, 40), push=3),
             P(1.35, body=(22, -30, 0), la=(-34, 40, 0), ra=(-8, 0, 34), push=2), P(1.7))
SOULS = anim(P(0), P(0.6, body=(16, 0, 0), head=(18, 0, 0), arms=(-30, 0, 34), fore=(-40, 0, 0), **CROUCH),
             P(1.4, body=(-10, 0, 0), head=(-24, 0, 0), arms=(-150, 0, 34), fore=(-30, 0, 0), lift=2),
             P(2.4, body=(-12, 0, 3), head=(-28, 0, 0), arms=(-166, 0, 28), fore=(-24, 0, 0), lift=3.4),
             P(3.4, body=(-10, 0, -3), head=(-26, 0, 0), arms=(-160, 0, 32), fore=(-28, 0, 0), lift=2.8),
             P(4.6, body=(-18, 0, 0), head=(-20, 0, 0), arms=(-196, 0, 16), fore=(-46, 0, 0), lift=4),
             P(5.0, body=(40, 0, 0), head=(-20, 0, 0), arms=(-60, 0, 6), fore=(-4, 0, 0), push=3, **CROUCH),
             P(5.4, body=(32, 0, 0), arms=(-46, 0, 10), push=2, **CROUCH), P(6.0))


# the launch: sink, coil, explode upward with one knee leading, then open into the hover
TAKEOFF = anim(P(0, **hover()),
               P(0.18, drop=2, body=(14, 0, 0), head=(-8, 0, 0), arms=(18, 0, 20), fore=(-50, 0, 0),
                 legs=(-34, 0, 6), shins=(62, 0, 0)),
               P(0.36, drop=4.5, body=(34, 0, 0), head=(-26, 0, 0), arms=(46, 0, 26), fore=(-30, 0, 0),
                 legs=(-52, 0, 8), shins=(96, 0, 0)),
               P(0.45, lift=4, body=(-10, 0, 0), head=(-24, 0, 0), arms=(-6, 0, 10), fore=(-6, 0, 0),
                 rl=(-62, 0, 3), rs=(84, 0, 0), ll=(14, 0, -3), ls=(8, 0, 0)),
               P(0.7, lift=5, body=(-4, 0, 0), head=(-12, 0, 0), arms=(2, 0, 26), fore=(-20, 0, 0),
                 rl=(-48, 0, 4), rs=(70, 0, 0), ll=(18, 0, -3), ls=(16, 0, 0)),
               P(1.0, **hover()))


# Geek Squad is born: waits under the ground while MurphyQuest dies, rises curled, bursts open, lands and stands
_CURLED = dict(body=(30, 0, 0), head=(30, 0, 0), arms=(-60, 0, -14), fore=(-105, 0, 0), legs=(-46, 0, 4), shins=(88, 0, 0))
_BURST = dict(body=(-16, 0, 0), head=(-30, 0, 0), arms=(-14, 0, 112), fore=(-16, 0, 0), legs=(8, 0, 12), shins=(22, 0, 0),
              cape=(78, 0, 0))
BIRTH = anim(P(0, drop=44, **_CURLED), P(1.5, drop=44, **_CURLED), P(3.0, drop=40, **_CURLED),
             P(3.6, drop=14, cape=(20, 0, 0), **_CURLED), P(4.2, lift=7, cape=(34, 0, 0), **_CURLED),
             P(4.45, lift=9, **dict(_CURLED, body=(40, 0, 0))), P(4.55, lift=11, **_BURST),
             P(4.75, lift=12, **dict(_BURST, arms=(-20, 0, 104), cape=(66, 0, 0))), P(4.95, lift=11, **_BURST),
             P(5.25, drop=5, body=(30, 0, 0), head=(6, 0, 0), ra=(-52, 0, 6), rf=(-18, 0, 0), la=(30, 0, -34),
               rl=(-52, 0, 4), rs=(90, 0, 0), ll=(24, 0, -6), ls=(54, 0, 0), cape=(48, 0, 0)),
             P(5.55, drop=4, body=(24, 0, 0), head=(-18, 0, 0), ra=(-44, 0, 8), la=(26, 0, -30), rl=(-46, 0, 4),
               rs=(80, 0, 0), ll=(20, 0, -6), ls=(46, 0, 0), cape=(20, 0, 0)),
             P(6.0))


# ---- hands: gauntlet and claw fingers, layered over the body choreography
def hands(base, *keys, lag=0.035):
    """keys are (time, curl in degrees); positive curl closes towards the palm.  Each finger trails the last."""
    length, loop, tracks = base
    tracks = dict(tracks)
    for i in range(5):
        root, tip = ('thumb', 'thumbb') if i == 4 else (f'finger{i}', f'finger{i}b')
        out, outb = [], []
        for t, curl in keys:
            at = t if t in (0, length) or keys[-1][0] == t else min(length, round(t + i * lag, 3))
            if out and at <= out[-1][0]:
                continue
            side = -curl * 0.45 if i == 4 else 0
            out.append((at, 'rot', curl * (0.55 if i == 4 else 1), 0, side))
            outb.append((at, 'rot', curl * (0.7 if i == 4 else 1.15), 0, 0))
        tracks[root], tracks[tip] = out, outb
    return (length, loop, tracks)


def flex(base, amount, rest):
    """A slow ripple through the fingers for idling hands."""
    length, loop, tracks = base
    tracks = dict(tracks)
    for i in range(4):
        keys = []
        for q in range(9):
            t = length * q / 8
            keys.append((t, rest + amount * math.sin(q / 8 * math.tau - i * 0.9)))
        tracks[f'finger{i}'] = [(t, 'rot', v, 0, 0) for t, v in keys]
        tracks[f'finger{i}b'] = [(t, 'rot', v * 1.2, 0, 0) for t, v in keys]
    return (length, loop, tracks)
