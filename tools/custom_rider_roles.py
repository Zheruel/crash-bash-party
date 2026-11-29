"""Keyed rider performances for Top G on every vehicle variant.

Each disc animation group of a vehicle donor is a state of its mini-game (STATES). A state keeps the group's frame
count and loop. The vehicle's disc motion, the seat, the grips on held props and the footrests come from the donor
(custom_rider_motion.anchors); the rider's acting here replaces Cortex's.

Conventions (custom_rider_motion.perform): rotation keys are XYZ Euler degrees relative to the parent (+X pitches
forward, +Y turns toward the actor's left, +Z rolls toward the actor's right). Hand targets are (space, offset) in
donor units, authored for the left arm and mirrored for the right: 'S' is the shoulder in the jacket frame, 'H' is the head frame.
Elbow and knee hints are directions in the jacket and pelvis frames.
"""
import math
import re

# Donor animation group -> (role, loops, hands). Loops follow the donor: a group whose last frame meets its first
# (the script wraps it) gets keys that wrap too. Hands: 'held' keeps both hands on the prop or controls the disc
# animates; 'reins' keeps them on the grips unless the performance lets go; 'free' has nothing to hold.
POLAR = {1: ('jolt', False, 'reins'), 2: ('idle', True, 'reins'), 3: ('thrown', False, 'free'),
         4: ('push', False, 'reins'), 5: ('steer', True, 'reins'), 6: ('win', False, 'free'), 0: ('stun', True, 'free')}
STATES = {
    970: {0: ('hop', True, 'free'), 1: ('bighop', True, 'free'), 2: ('idle', True, 'free'),
          3: ('win', False, 'free'), 4: ('stun', True, 'free')},
    954: POLAR,
    922: POLAR,
    890: {0: ('win', True, 'free'), 1: ('scan', True, 'reins'), 2: ('smoke', True, 'reins'),
          3: ('duck', True, 'free'), 4: ('idle', True, 'reins'), 5: ('fire', True, 'reins')},
    828: {0: ('push', False, 'reins'), 1: ('drive', True, 'reins'), 2: ('spinout', False, 'reins'),
          3: ('thrown', False, 'free'), 4: ('win', True, 'free')},
    812: {0: ('idle', True, 'reins'), 1: ('drive', True, 'reins'), 2: ('push', False, 'reins'),
          3: ('jolt', True, 'reins'), 4: ('thrown', False, 'free')},
    844: {0: ('fly', True, 'reins'), 1: ('idle', True, 'reins'), 2: ('bucked', False, 'free'),
          3: ('win', False, 'free'), 4: ('throw', True, 'reins')},
    938: {0: ('idle', True, 'free'), 1: ('fall', False, 'free'), 2: ('idle', True, 'free'),
          3: ('bighop', False, 'free'), 4: ('win', False, 'free')},
    858: {0: ('idle', True, 'held'), 1: ('run', True, 'held'), 2: ('jolt', False, 'held'),
          3: ('swing', True, 'held'), 4: ('win', True, 'held'), 5: ('charge', False, 'held')},
    874: {0: ('idle', True, 'held'), 1: ('bighop', False, 'held'), 2: ('jolt', True, 'held'),
          3: ('run', True, 'held'), 4: ('throw', False, 'held')},
    906: {0: ('idle', True, 'held'), 1: ('win', True, 'free'), 2: ('fire', True, 'held'),
          3: ('jolt', True, 'held'), 4: ('drive', True, 'held'), 5: ('lose', False, 'free')},
}
# Riders standing on their own feet: the performance keys the footwork as well.
ON_FOOT = {858, 874, 938}
# How far the seat frame is pulled level, off Cortex's own lean: the tank is drawn apart from its bust, and Cortex
# hunches flat over the shark's fin.
UPRIGHT = {890: .65, 812: .55}
# Rough base frames: follow the donor's frame closely where the vehicle throws the rider.
UNSMOOTHED = {'thrown', 'fall', 'bucked', 'duck', 'spinout'}


class Keys:
    """Collects keyed tracks with times in clip fractions (0..1)."""

    def __init__(self, n, loop):
        self.n, self.loop = n, loop
        self.tracks = {}

    def frame(self, u):
        return u * (self.n if self.loop else self.n - 1)

    def __call__(self, u, ease='smooth', **tracks):
        for name, value in tracks.items():
            self.tracks.setdefault(name, []).append((self.frame(u), value, ease))
        return self

    def wave(self, name, amplitude, cycles=1, phase=0.0, steps=8, start=0.0, end=1.0):
        """A sine layer added onto `name`; whole cycles keep loops seamless."""
        layer = f'{name}+{len([k for k in self.tracks if k.startswith(name + "+")])}'
        for i in range(steps * cycles + 1):
            u = start + (end - start) * i / (steps * cycles)
            v = math.sin(2 * math.pi * (cycles * (u - start) / (end - start) + phase))
            self.tracks.setdefault(layer, []).append((self.frame(u), tuple(a * v for a in amplitude), 'lin'))
        if self.loop and start == 0 and end == 1:
            self.tracks[layer].pop()
        return self



# Hand and elbow targets.

HANG = ('S', (14, -200, 18))        # arm hanging loose
FLAIL_UP = ('S', (70, 120, 20))
FLAIL_OUT = ('S', (150, 20, -20))
TEMPLE = ('H', (67, 80, 47))        # outer hinge of the amber glasses
MOUTH = ('H', (14, 40, 108))        # cigar at the lips
CIGAR_OUT = ('S', (44, -70, 92))
BICEP = ('S', (58, 98, 6))          # double-biceps fist beside the head
POINT = ('S', (-16, 18, 230))       # arm straight out at the camera
GUARD = ('H', (44, 38, 100))         # fist at the jaw

ELBOW_OUT = (1, -.25, -.15)
ELBOW_FWD = (1, -.5, .45)
ELBOW_TUCK = (.55, -1, -.25)
ELBOW_WIDE = (1, -.05, -.35)


def grips(k, u, left=None, right=None, ease='smooth'):
    if left is not None:
        k(u, ease, gripL=left)
    if right is not None:
        k(u, ease, gripR=right)


def top_g(role, k, hands):
    free = hands == 'free'
    reins = hands == 'reins'
    long = k.n >= 30
    if role == 'idle':
        # Chest out, chin up, shoulders rolling to a beat only he can hear.
        k(0, chest=(-8, 0, 0), head=(-12, 0, 0))
        k.wave('chest', (0, 6, 5), 1)
        k.wave('head', (5, 0, 0), 2, .1)
        k.wave('lift', (0, 2.5, 0), 2, .1)
        if free:
            k(0, handL=('S', (44, -170, 4)), handR=('S', (44, -170, 4)), elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
            k(.5, handL=('S', (48, -165, 10)), handR=('S', (48, -165, 10)))
        elif reins and long:
            # One hand off the grip to tip the amber glasses.
            grips(k, .2, right=1); grips(k, .3, right=0); grips(k, .6, right=0); grips(k, .72, right=1)
            k(.3, handR=TEMPLE, elbowR=ELBOW_FWD); k(.45, handR=TEMPLE); k(.6, handR=('H', (72, 87, 44)))
            k(.4, head=(4, -6, 0)); k(.58, head=(-14, 4, 0))
        else:
            k(0, elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
    elif role in ('drive', 'fly'):
        # Brace over the controls. The head counters the shoulder roll while the hands stay planted.
        k(0, chest=(6, 0, 0), head=(-7, 0, 0), elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k.wave('head', (2, -3, -2), 1, .25)
        k.wave('chest', (1, 6, 3), 1, .25)
        k.wave('lift', (0, 1.8, 0), 2)
        if role == 'fly':
            k.wave('head', (0, -12, 0), 1, .25)
    elif role == 'push':
        # Head down like a charging bull, then the chin snaps up.
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0), elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
        k(.18, chest=(-14, 0, 0), head=(-18, 0, 0), lift=(0, -4, -6))
        k(.4, 'out', chest=(30, 0, 0), head=(16, 0, 0), lift=(0, 2, 12))
        k(.65, chest=(18, 0, 0), head=(-20, 0, 0))
        k(1, chest=(-2, 0, 0), head=(-12, 0, 0), lift=(0, 0, 0))
    elif role == 'steer':
        # Leans into the turn and checks over his shoulder.
        k(0, chest=(-4, -12, 8), head=(-10, -30, 0), elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
        k(.5, chest=(-4, 12, -8), head=(-10, 30, 0))
    elif role in ('jolt', 'spinout'):
        # Takes the hit, shakes it off with a neck roll and, hands free, sets the aviators straight.
        let_go = reins or free
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0))
        k(.12, 'out', chest=(-24, -14, 14), head=(-30, 18, -12), lift=(0, 6, -8))
        k(.3, chest=(4, 6, -4), head=(10, -16, 6))
        k(.42, head=(4, 20, 10))
        k(.54, head=(-14, -16, -10))
        k(.66, head=(-12, 0, 0), chest=(-6, 0, 0))
        k(1, chest=(-6, 0, 0), head=(-12, 0, 0), lift=(0, 0, 0))
        if role == 'spinout':
            k.wave('chest', (0, 10, 0), 2, 0, start=.1, end=.6)
        if let_go:
            grips(k, 0, 1, 1); grips(k, .08, 0, 0, 'out')
            k(.14, handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
            k(.5, handL=GUARD, handR=GUARD)
            k(.66, handL=('S', (40, -150, 10)), handR=TEMPLE, elbowL=ELBOW_WIDE, elbowR=ELBOW_FWD)
            k(.8, handR=('H', (72, 87, 44)))
            if free:
                k(1, handL=('S', (44, -170, 4)), handR=('S', (44, -170, 4)), elbowR=ELBOW_WIDE)
            else:
                grips(k, .8, 0, 0); grips(k, .96, 1, 1)
    elif role in ('thrown', 'fall', 'bucked'):
        # Tucks into a fighter's guard and rides it out.
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0), handL=('S', (44, -170, 4)), handR=('S', (44, -170, 4)))
        k(.1, 'out', chest=(-18, 0, 10), head=(-20, 0, -10), handL=FLAIL_OUT, handR=FLAIL_UP,
          elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.25, chest=(20, 0, 0), head=(24, 0, 0), handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.75, chest=(24, 0, 0), head=(26, 0, 0), handL=GUARD, handR=GUARD)
        k(.9, chest=(10, 0, 0), head=(0, 0, 0), handL=FLAIL_OUT, handR=FLAIL_OUT, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(1, chest=(8, 0, 0), head=(4, 0, 0), handL=HANG, handR=HANG)
    elif role == 'stun':
        k(0, chest=(8, 0, -4), head=(16, 10, -10), handL=HANG, handR=HANG, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.5, chest=(8, 0, 4), head=(16, -10, 10))
    elif role == 'hop':
        # Bounces on his toes like a kickboxer, jabbing.
        k(0, chest=(6, 10, 0), head=(-4, -6, 0), handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.35, handL=('S', (-10, 40, 190)), chest=(10, -14, 0), head=(-2, 8, 0))
        k(.6, handL=GUARD, chest=(6, 10, 0), head=(-4, -6, 0))
    elif role == 'bighop':
        k(0, chest=(4, 0, 0), head=(-6, 0, 0), handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.3, chest=(-12, 0, 0), head=(-18, 0, 0), handL=BICEP, handR=BICEP, elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
        k(.6, chest=(-10, 0, 0), head=(-16, 0, 0), handL=BICEP, handR=BICEP)
        k(1, chest=(4, 0, 0), head=(-6, 0, 0), handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
    elif role == 'win':
        top_g_win(k)
    elif role == 'lose':
        # Arms out in disbelief, a slow head shake, then he turns his back on it.
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0), handL=HANG, handR=HANG)
        k(.2, chest=(-8, 0, 0), head=(-14, 0, 0), handL=('S', (120, -80, 70)), handR=('S', (120, -80, 70)),
          elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.4, head=(-6, -18, 0)); k(.55, head=(-6, 18, 0)); k(.7, head=(-6, -14, 0))
        k(.85, chest=(10, -16, 0), head=(14, -20, 0), handL=HANG, handR=HANG)
        k(1, chest=(12, -18, 0), head=(18, -22, 0), handL=HANG, handR=HANG)
    elif role == 'scan':
        # Looks the field over with his chin up, then tips the aviators.
        k(0, chest=(-6, 0, 0), head=(-14, -30, 0))
        k(.3, head=(-14, 30, 0), chest=(-6, 10, 0))
        grips(k, .4, right=1); grips(k, .5, right=0); grips(k, .8, right=0); grips(k, .9, right=1)
        k(.5, handR=TEMPLE, elbowR=ELBOW_FWD, head=(4, 0, 0)); k(.7, handR=TEMPLE, head=(-16, 0, 0))
        k(1, head=(-14, -30, 0), chest=(-6, 0, 0))
    elif role == 'smoke':
        # A cigar puff in the smoke: hand to the lips, head back to blow it out.
        grips(k, 0, right=0)
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0), handR=CIGAR_OUT, elbowR=ELBOW_FWD)
        k(.3, handR=MOUTH, head=(2, 0, 0))
        k(.5, handR=MOUTH, head=(4, 0, 0))
        k(.7, handR=CIGAR_OUT, head=(-26, 0, 0), chest=(-10, 0, 0))
        k(.9, head=(-20, 0, 0))
    elif role == 'duck':
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0), handL=GUARD, handR=GUARD, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.25, chest=(20, 0, 0), head=(22, 0, 0))
        k(.75, chest=(20, 0, 0), head=(22, 0, 0))
        k(1, chest=(-4, 0, 0), head=(-8, 0, 0))
    elif role == 'fire':
        # Rides the recoil, then a cocky point down the barrel.
        k(0, chest=(-4, 0, 0), head=(-10, 0, 0))
        k(.12, 'out', chest=(-16, 0, 0), head=(-22, 0, 0), lift=(0, 0, -6))
        k(.4, chest=(0, 0, 0), head=(-10, 0, 0), lift=(0, 0, 0))
        if reins:
            grips(k, .4, right=1); grips(k, .5, right=0); grips(k, .8, right=0); grips(k, .9, right=1)
            k(.5, handR=POINT, elbowR=(1, -1, 0), head=(-14, -6, 0), chest=(-4, -10, 0)); k(.8, handR=POINT)
    elif role == 'throw':
        k(0, chest=(-4, 0, 0), head=(-8, 0, 0))
        k(.3, chest=(-16, -20, 6), head=(-14, -10, 0))
        k(.55, 'out', chest=(26, 16, -6), head=(-8, 6, 0))
        k(.8, chest=(-2, 0, 0), head=(-16, 0, 0))
        k(1, chest=(-4, 0, 0), head=(-8, 0, 0))
    elif role == 'run':
        on_foot_run(k)
    elif role == 'swing':
        # A big haymaker of a swing, full hip turn, chin up after.
        k(0, chest=(-2, 0, 0), head=(-10, 0, 0), pelvis=(0, 0, 0))
        k(.3, chest=(-14, -30, 6), head=(-12, 16, 0), pelvis=(0, -10, 0))
        k(.5, 'out', chest=(30, 26, -8), head=(-6, -12, 0), pelvis=(0, 12, 0))
        k(.8, chest=(4, 6, 0), head=(-16, 0, 0), pelvis=(0, 0, 0))
        k(1, chest=(-2, 0, 0), head=(-10, 0, 0))
        k(0, footL=(0, 0, 18), footR=(0, 0, -14)); k(.5, footL=(-4, 0, 26), footR=(4, 0, -18)); k(1, footL=(0, 0, 18), footR=(0, 0, -14))
    elif role == 'charge':
        # Squares up and rolls his neck while the power builds.
        k(0, chest=(-4, 0, 0), head=(-10, 0, 0), lift=(0, 0, 0))
        k(.15, chest=(-14, 0, 0), head=(-20, 0, 0), lift=(0, -14, 0))
        k(.3, head=(-6, 0, 22)); k(.45, head=(10, 0, 0)); k(.6, head=(-6, 0, -22)); k(.72, head=(-20, 0, 0))
        k(.85, chest=(-14, 0, 0), head=(-20, 0, 0), lift=(0, -14, 0))
        k(1, chest=(-4, 0, 0), head=(-10, 0, 0), lift=(0, 0, 0))
        k(0, footL=(10, 0, 14), footR=(10, 0, -14))
    if k.loop and role in ('idle',) and hands == 'held':
        k(0, footL=(14, 0, 6), footR=(14, 0, -6))


def top_g_win(k):
    """A double-biceps flex, a cocky point at the camera, a cigar puff and the aviators. Short wins flex and point."""
    long = k.n >= 60
    rest = ('S', (44, -170, 4))
    k(0, chest=(-6, 0, 0), head=(-10, 0, 0), handL=rest, handR=rest, elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
    if not long:
        k(.2, 'out', handL=BICEP, handR=BICEP, chest=(-14, 0, 0), head=(-18, 0, 0))
        k(.45, handL=BICEP, handR=BICEP, chest=(-12, 6, 0), head=(-16, -6, 0))
        k(.6, handL=rest, handR=POINT, elbowR=(1, -1, 0), chest=(-6, -14, 0), head=(-14, -8, 0))
        k(.85, handR=POINT, chest=(-6, -14, 0), head=(-16, -10, 0))
        k(1, handL=rest, handR=rest, elbowR=ELBOW_WIDE, chest=(-6, 0, 0), head=(-12, 0, 0))
        return
    # 0..22%: double biceps, squeezed twice.
    k(.08, 'out', handL=BICEP, handR=BICEP, chest=(-14, 0, 0), head=(-18, 0, 0))
    k(.13, chest=(-10, 0, 0), lift=(0, -4, 0)); k(.18, chest=(-16, 0, 0), lift=(0, 0, 0))
    k(.22, handL=BICEP, handR=BICEP, head=(-14, 0, 0))
    # 25..42%: points straight at the camera.
    k(.27, 'out', handL=rest, handR=POINT, elbowR=(1, -1, 0), chest=(-6, -14, 0), head=(-14, -8, 0))
    k(.38, handR=POINT, head=(-18, -10, 4))
    k(.42, handR=POINT)
    # 46..70%: cigar to the lips, head back, blows it out.
    k(.47, handR=MOUTH, elbowR=ELBOW_FWD, chest=(-4, 0, 0), head=(0, 0, 0))
    k(.55, handR=MOUTH, head=(4, 0, 0))
    k(.62, handR=CIGAR_OUT, head=(-28, 0, 0), chest=(-12, 0, 0))
    k(.7, handR=CIGAR_OUT, head=(-24, 0, 0))
    # 74..100%: sets the aviators and rolls the shoulders.
    k(.76, handR=TEMPLE, head=(2, 0, 0), chest=(-6, 0, 0))
    k(.84, handR=('H', (72, 87, 44)), head=(-14, 0, 0))
    k(.9, handR=rest, elbowR=ELBOW_WIDE, chest=(-8, 6, 5))
    k(.95, chest=(-8, -6, -5))
    k(1, handL=rest, handR=rest, chest=(-6, 0, 0), head=(-12, 0, 0))


def on_foot_run(k):
    """A keyed stride over the clip's cycle. Feet are offsets (x out, lift, z forward) from below the hip sockets."""
    stride, lift, bounce = 36, 26, 5
    k(0, 'lin', footL=(0, 0, stride), footR=(0, lift * .4, -stride))
    k(.25, 'lin', footL=(0, 0, 0), footR=(0, lift, 0))
    k(.5, 'lin', footL=(0, lift * .4, -stride), footR=(0, 0, stride))
    k(.75, 'lin', footL=(0, lift, 0), footR=(0, 0, 0))
    k.wave('lift', (0, bounce, 0), 2, .25)
    k(0, chest=(2, 0, 0), head=(-10, 0, 0), pelvis=(0, 0, 0))
    k.wave('chest', (0, 12, 6), 1)
    k.wave('pelvis', (0, -8, 0), 1)
    k.wave('head', (4, 0, 0), 2)


def performance(donor, clip, n, frames):
    group = int(re.match(r'group(\d+)', clip).group(1)) if clip.startswith('group') else None
    if group is None:  # Melt's static frozen pose.
        return dict(frames=frames, n=n, loop=False, smooth=0, grip=1,
                    chest=[(0, (6, 0, 0))], head=[(0, (10, 0, 0))])
    role, loop, hands = STATES[donor][group]
    k = Keys(n, loop)
    top_g(role, k, hands)
    tracks = dict(k.tracks)
    if hands == 'held':
        tracks = {name: keys for name, keys in tracks.items() if not name.startswith(('hand', 'grip'))}
    if donor not in ON_FOOT:
        tracks = {name: keys for name, keys in tracks.items() if not name.startswith('foot')}
    if role == 'duck':
        tracks['sink'] = True  # Cortex folds down into the hatch; the rider ducks inside.
    if role not in UNSMOOTHED and donor in UPRIGHT:
        tracks['upright'] = UPRIGHT[donor]
    return dict(frames=frames, n=n, loop=loop, smooth=1 if role in UNSMOOTHED else 3,
                grip={'held': 1, 'reins': 1, 'free': 0}[hands], **tracks)
