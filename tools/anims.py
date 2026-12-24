"""Keyframe choreography.  Authored pose by pose: every attack is wind-up, hold, snap, follow-through, settle.

A pose is a dict of part rotations in degrees.  Shorthands: arms / fore / legs / shins / wings pose both sides
(mirrored), `drop` sinks the hips, `lift` and `push` move the whole upper body up / forward."""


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
