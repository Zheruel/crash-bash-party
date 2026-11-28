"""Keyed rider performances for Big Stein and Top G on every vehicle variant.

Each disc animation group of a vehicle donor is a state of its mini-game (STATES). A state keeps the group's frame
count and loop. The vehicle's disc motion, the seat, the grips on held props and the footrests come from the donor
(custom_rider_motion.anchors); the rider's acting here replaces Cortex's.

Mannerisms are from each figure's public persona and stay light slapstick, like the stock cast:
- Big Stein, a caricature financier: a smug tilt of the head, tugging his collar and lapels, shooting his cuffs,
  checking his watch, a dismissive back-hand wave, a phone call, rubbing his fingers over money.
- Top G: a puffed chest and chin-up swagger, flexing, adjusting his aviators, a cigar puff, a cocky point,
  a kickboxer's guard.

Conventions (custom_rider_motion.perform): rotation keys are XYZ Euler degrees relative to the parent (+X pitches
forward, +Y turns toward the actor's left, +Z rolls toward the actor's right). Hand targets are (space, offset) in
donor units, authored for the left arm and mirrored for the right: 'S' shoulder, 'C' collar and 'W' waist in the
jacket frame, 'H' the head frame; a trailing X keeps x unmirrored. Elbow and knee hints are directions in the jacket
and pelvis frames.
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



# ---------------------------------------------------------------- shared shapes

LAPEL = ('C', (34, 2, 46))          # fist on the lapel, below the collar
LAPEL_LOW = ('C', (46, -34, 50))
HIP = ('W', (72, 8, 6))             # back of the hand on the hip
HANG = ('S', (14, -200, 18))        # arm hanging loose
FLAIL_UP = ('S', (70, 120, 20))
FLAIL_OUT = ('S', (150, 20, -20))
EAR = ('H', (78, 100, 14))          # phone held to the ear
WATCH = ('C', (-12, -48, 84))       # left wrist raised in front of the chest
WAVE_IN = ('S', (10, -60, 80))
WAVE_OUT = ('S', (110, -10, 70))
FINGERS = ('C', (16, -60, 76))      # rubbing finger and thumb
TEMPLE = ('H', (50, 140, 70))       # tipping the aviators
MOUTH = ('H', (14, 54, 104))        # cigar at the lips
CIGAR_OUT = ('S', (44, -70, 92))
BICEP = ('S', (58, 98, 6))          # double-biceps fist beside the head
POINT = ('S', (-16, 18, 230))       # arm straight out at the camera
GUARD = ('H', (44, 52, 96))         # fist at the jaw
CHIN = ('H', (26, 30, 92))

ELBOW_OUT = (1, -.25, -.15)
ELBOW_FWD = (1, -.5, .45)
ELBOW_TUCK = (.55, -1, -.25)
ELBOW_WIDE = (1, -.05, -.35)


def grips(k, u, left=None, right=None, ease='smooth'):
    if left is not None:
        k(u, ease, gripL=left)
    if right is not None:
        k(u, ease, gripR=right)


# ---------------------------------------------------------------- Big Stein

def stein(role, k, hands):
    free = hands == 'free'
    reins = hands == 'reins'
    long = k.n >= 30
    if role == 'idle':
        # Smug and unhurried: the chin rides up, the head cocks, a glance at the watch on longer loops.
        k(0, chest=(2, -3, 0), head=(-8, -6, 7))
        k(.5, chest=(3, 4, -1), head=(-4, 8, -3))
        k.wave('lift', (0, 2, 0), 2)
        if free:
            k(0, handL=HIP, handR=LAPEL, elbowL=ELBOW_OUT, elbowR=ELBOW_FWD)
            k(.5, handL=HIP, handR=LAPEL_LOW, elbowL=ELBOW_OUT, elbowR=ELBOW_FWD)
        elif reins and long:
            k(.3, head=(16, 16, 2))
            grips(k, .2, left=1); grips(k, .32, left=0); grips(k, .62, left=0); grips(k, .76, left=1)
            k(.32, handL=WATCH, elbowL=ELBOW_FWD); k(.62, handL=WATCH, elbowL=ELBOW_FWD)
            k(.45, head=(20, 18, 0)); k(.62, head=(14, 12, 4))
        else:
            k.wave('head', (0, 0, 3), 1, .25)
            k(0, elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
    elif role in ('drive', 'fly'):
        # Hunched over the controls like a man late for a meeting, elbows pinned, head jutting.
        k(0, chest=(14, 0, 0), head=(-10, 0, 0), elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k.wave('chest', (2, 3, 0), 1)
        k.wave('head', (3, -4, 2), 2, .2)
        k.wave('lift', (0, 3, 0), 2)
        if role == 'fly':
            k.wave('head', (0, 14, 0), 1, .5)
    elif role == 'push':
        # Coil back, then shove forward and tilt the head as if the result was never in doubt.
        k(0, chest=(4, 0, 0), head=(-4, 0, 0), elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.18, chest=(-12, -6, 3), head=(8, -6, 4), lift=(0, -4, -6))
        k(.42, 'out', chest=(26, 6, -3), head=(-18, 4, -6), lift=(0, 2, 10))
        k(.7, chest=(16, 2, 0), head=(-10, 2, 8))
        k(1, chest=(6, 0, 0), head=(-6, 0, 4), lift=(0, 0, 0))
    elif role == 'steer':
        k(0, chest=(4, -10, 6), head=(-6, -18, 6), elbowL=ELBOW_TUCK, elbowR=ELBOW_TUCK)
        k(.5, chest=(4, 10, -6), head=(-6, 18, -6))
    elif role in ('jolt', 'spinout'):
        # Rocked back, arms up in alarm, then he settles and straightens his collar before taking hold again.
        let_go = reins or free
        k(0, chest=(2, 0, 0), head=(0, 0, 0))
        k(.12, 'out', chest=(-26, 12, -14), head=(-28, -16, 14), lift=(0, 6, -8))
        k(.3, chest=(-14, -10, 10), head=(-6, 18, -10))
        k(.55, chest=(6, 4, -2), head=(10, 0, 4), lift=(0, 0, 0))
        k(.78, chest=(8, 0, 0), head=(-10, -8, 6))
        k(1, chest=(2, 0, 0), head=(-4, 0, 2))
        if role == 'spinout':
            k.wave('head', (0, 18, 0), 2, 0, start=.1, end=.6)
        if let_go:
            grips(k, 0, 1, 1); grips(k, .08, 0, 0, 'out')
            k(.16, handL=FLAIL_UP, handR=FLAIL_OUT, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
            k(.34, handL=FLAIL_OUT, handR=FLAIL_UP)
            k(.58, handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD)
            k(.74, handL=LAPEL_LOW, handR=LAPEL_LOW)
            if free:
                k(1, handL=HIP, handR=LAPEL)
            else:
                grips(k, .78, 0, 0); grips(k, .96, 1, 1)
                k(1, handL=LAPEL_LOW, handR=LAPEL_LOW)
    elif role in ('thrown', 'fall', 'bucked'):
        # Pinwheeling arms and kicking legs, head whipping, until the landing.
        k(0, chest=(0, 0, 0), head=(0, 0, 0), handL=HIP, handR=LAPEL)
        k(.1, 'out', chest=(-20, 10, 8), head=(-24, 10, -10), handL=FLAIL_UP, handR=FLAIL_OUT,
          elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        for i, u in enumerate((.25, .4, .55, .7)):
            a, b = (FLAIL_OUT, FLAIL_UP) if i % 2 == 0 else (FLAIL_UP, FLAIL_OUT)
            k(u, handL=a, handR=b, chest=(-10 + 8 * (i % 2), -8 + 16 * (i % 2), 0), head=(-14, 14 - 28 * (i % 2), 8))
        k(.9, chest=(12, 0, 0), head=(14, 0, 0), handL=HANG, handR=HANG)
        k(1, chest=(16, 0, 0), head=(18, 0, 0), handL=HANG, handR=HANG)
    elif role == 'stun':
        k(0, chest=(10, 0, 4), head=(14, -8, 10), handL=HANG, handR=HANG, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.5, chest=(10, 0, -4), head=(14, 8, -10))
    elif role == 'hop':
        # Bounces with both fists on his lapels, chin up.
        k(0, chest=(-4, 0, 0), head=(-10, -4, 5), handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD)
        k(.5, chest=(6, 0, 0), head=(-2, 4, -4), handL=LAPEL_LOW, handR=LAPEL_LOW)
    elif role == 'bighop':
        k(0, chest=(6, 0, 0), head=(-4, 0, 0), handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD)
        k(.3, chest=(-10, 0, 0), head=(-16, 0, 6), handL=FLAIL_OUT, handR=FLAIL_OUT, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.6, chest=(-4, 0, 0), head=(-12, 6, 4), handL=('S', (120, -40, 10)), handR=('S', (120, -40, 10)))
        k(1, chest=(6, 0, 0), head=(-4, 0, 0), handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD)
    elif role == 'win':
        stein_win(k, free)
    elif role == 'lose':
        # Loosens the collar, shakes his head and waves the whole thing off.
        k(0, chest=(4, 0, 0), head=(0, 0, 0), handL=HANG, handR=HANG)
        k(.2, chest=(14, 0, 0), head=(22, 0, 0), handR=('C', (16, 12, 40)), elbowR=ELBOW_FWD)
        k(.45, head=(18, -16, 4), handR=('C', (26, 6, 44)))
        k(.6, head=(18, 16, -4))
        k(.8, chest=(6, -8, 0), head=(-4, -10, 8), handR=WAVE_OUT, elbowR=ELBOW_OUT)
        k(1, chest=(8, -4, 0), head=(10, -6, 6), handL=HANG, handR=HANG)
    elif role == 'scan':
        # Surveys the field from the hatch, then a long look at the watch.
        k(0, chest=(0, 0, 0), head=(-6, -30, 4))
        k(.3, head=(-8, 30, -4), chest=(0, 10, 0))
        grips(k, .4, left=1); grips(k, .5, left=0); grips(k, .8, left=0); grips(k, .9, left=1)
        k(.5, handL=WATCH, elbowL=ELBOW_FWD, head=(18, 16, 0), chest=(6, 6, 0))
        k(.8, handL=WATCH, head=(16, 14, 4))
        k(1, head=(-6, -30, 4), chest=(0, 0, 0))
    elif role == 'smoke':
        # Coughing in the smoke and fanning it away with his hand.
        k(0, chest=(8, 0, 0), head=(6, 0, 0))
        k.wave('chest', (8, 0, 0), 2, .1)
        k.wave('head', (10, 0, 4), 2, .1)
        grips(k, 0, right=0)
        k(0, handR=WAVE_IN, elbowR=ELBOW_OUT)
        k(.25, handR=('H', (60, 80, 120)))
        k(.5, handR=WAVE_IN)
        k(.75, handR=('H', (60, 80, 120)))
    elif role == 'duck':
        k(0, chest=(6, 0, 0), head=(0, 0, 0), handL=HIP, handR=HIP)
        k(.25, chest=(18, 0, 0), head=(20, 0, 0), handL=('H', (70, 150, 40)), handR=('H', (70, 150, 40)),
          elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
        k(.75, chest=(18, 0, 0), head=(20, 0, 0))
        k(1, chest=(6, 0, 0), head=(0, 0, 0), handL=HIP, handR=HIP)
    elif role == 'fire':
        # Each shot is just another transaction: a little flinch and a dismissive head tilt.
        k(0, chest=(4, 0, 0), head=(-6, 0, 4))
        k(.12, 'out', chest=(-10, 0, 0), head=(-14, 0, 8), lift=(0, 0, -6))
        k(.4, chest=(6, 0, 0), head=(-6, -10, 6), lift=(0, 0, 0))
        k(.7, head=(-8, 8, -2))
        if reins:
            grips(k, .45, right=1); grips(k, .55, right=0); grips(k, .8, right=0); grips(k, .9, right=1)
            k(.55, handR=WAVE_IN, elbowR=ELBOW_OUT); k(.72, handR=WAVE_OUT); k(.8, handR=WAVE_OUT)
    elif role == 'throw':
        k(0, chest=(6, 0, 0), head=(-6, 0, 0))
        k(.3, chest=(-14, -14, 4), head=(-10, -10, 4))
        k(.55, 'out', chest=(22, 12, -4), head=(-16, 8, -6))
        k(.8, chest=(6, 0, 0), head=(-8, 0, 6))
        k(1, chest=(6, 0, 0), head=(-6, 0, 0))
    elif role == 'run':
        on_foot_run(k, swagger=False)
    elif role == 'swing':
        # Mallet: a tight, efficient swing, head kept level, then a glance as if counting the profit.
        k(0, chest=(6, 0, 0), head=(-6, 0, 0))
        k(.3, chest=(-8, -18, 4), head=(-4, 10, 0))
        k(.5, 'out', chest=(26, 16, -6), head=(-12, -8, 4))
        k(.8, chest=(10, 4, 0), head=(-10, 12, 6))
        k(1, chest=(6, 0, 0), head=(-6, 0, 0))
        k(0, footL=(0, 0, 14), footR=(0, 0, -10)); k(.5, footL=(0, 0, 22), footR=(0, 0, -14)); k(1, footL=(0, 0, 14), footR=(0, 0, -10))
    elif role == 'charge':
        # Powering up: leans back with a self-satisfied rock of the head.
        k(0, chest=(6, 0, 0), head=(-6, 0, 0), lift=(0, 0, 0))
        k(.15, chest=(-12, 0, 0), head=(-18, 0, 8), lift=(0, -10, 0))
        k.wave('head', (0, 10, 6), 3, 0, start=.15, end=.85)
        k.wave('chest', (0, 6, 0), 3, .25, start=.15, end=.85)
        k(.85, chest=(-12, 0, 0), head=(-18, 0, 8), lift=(0, -10, 0))
        k(1, chest=(6, 0, 0), head=(-6, 0, 0), lift=(0, 0, 0))
        k(0, footL=(4, 0, 12), footR=(4, 0, -12))
    if k.loop and role in ('idle',) and hands == 'held':
        k(0, footL=(6, 0, 8), footR=(6, 0, -8))
        k.wave('lift', (0, 1.5, 0), 1)


def stein_win(k, free):
    """Collar, cuffs, the watch, a phone call to close the deal, then a wave of the hand. Short wins skip ahead."""
    long = k.n >= 60
    k(0, chest=(2, 0, 0), head=(-6, 0, 4), handL=HIP, handR=HIP, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT)
    if not long:
        k(.15, handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD, chest=(-6, 0, 0), head=(-14, 0, 6))
        k(.35, handL=LAPEL_LOW, handR=LAPEL_LOW, chest=(-10, 0, 0), head=(-18, -6, 8))
        k(.55, handL=HIP, handR=WAVE_IN, elbowL=ELBOW_OUT, elbowR=ELBOW_OUT, head=(-12, 10, 6))
        k(.72, 'out', handR=WAVE_OUT, head=(-16, -8, 8), chest=(-6, -8, 0))
        k(1, handL=HIP, handR=HIP, chest=(-6, 0, 0), head=(-14, 0, 8))
        return
    # 0..15%: tug both lapels.
    k(.06, handL=LAPEL, handR=LAPEL, elbowL=ELBOW_FWD, elbowR=ELBOW_FWD, chest=(-4, 0, 0), head=(-12, 0, 6))
    k(.12, handL=LAPEL_LOW, handR=LAPEL_LOW, chest=(-10, 0, 0), head=(-18, 0, 6))
    k(.16, handL=LAPEL, handR=LAPEL, chest=(-8, 0, 0))
    # 20..40%: shoot the left cuff and check the watch.
    k(.22, handL=('S', (20, -70, 110)), handR=('CX', (40, -50, 100)), elbowL=ELBOW_FWD, elbowR=ELBOW_FWD,
      head=(8, 10, 0), chest=(4, 0, 0))
    k(.27, handR=('CX', (30, -40, 80)))
    k(.32, handL=WATCH, handR=HIP, elbowR=ELBOW_OUT, head=(13, 18, 2), chest=(6, 6, 0))
    k(.4, handL=WATCH, head=(12, 16, 6))
    # 45..75%: the phone call, nodding along, free hand on the hip.
    k(.46, handL=HIP, handR=EAR, elbowL=ELBOW_OUT, elbowR=ELBOW_FWD, head=(-6, -6, -10), chest=(-2, -8, 0))
    for i, u in enumerate((.52, .58, .64, .7)):
        k(u, head=(-2 + 8 * (i % 2), -6 + 4 * (i % 2), -10), chest=(-2, -8 + 6 * (i % 2), 0))
    k(.75, handR=EAR, head=(-10, -4, -8))
    # 80..100%: pockets the phone and waves the camera off.
    k(.8, handR=WAVE_IN, elbowR=ELBOW_OUT, head=(-12, 10, 6), chest=(-4, 0, 0))
    k(.86, 'out', handR=WAVE_OUT, head=(-16, -8, 8), chest=(-6, -10, 0))
    k(.92, handR=WAVE_IN)
    k(1, handL=HIP, handR=HIP, chest=(-6, 0, 0), head=(-14, 0, 8))


# ---------------------------------------------------------------- Top G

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
            # One hand off the grip to tip the aviators.
            grips(k, .2, right=1); grips(k, .3, right=0); grips(k, .6, right=0); grips(k, .72, right=1)
            k(.3, handR=TEMPLE, elbowR=ELBOW_FWD); k(.45, handR=TEMPLE); k(.6, handR=('H', (54, 150, 64)))
            k(.4, head=(4, -6, 0)); k(.58, head=(-14, 4, 0))
        else:
            k(0, elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
    elif role in ('drive', 'fly'):
        # Upright, elbows flared wide, head bobbing on the beat.
        k(0, chest=(-4, 0, 0), head=(-10, 0, 0), elbowL=ELBOW_WIDE, elbowR=ELBOW_WIDE)
        k.wave('head', (8, 0, 0), 2)
        k.wave('chest', (0, 8, 4), 1, .25)
        k.wave('lift', (0, 3, 0), 2)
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
            k(.8, handR=('H', (54, 150, 64)))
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
        on_foot_run(k, swagger=True)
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
    k(.84, handR=('H', (54, 150, 64)), head=(-14, 0, 0))
    k(.9, handR=rest, elbowR=ELBOW_WIDE, chest=(-8, 6, 5))
    k(.95, chest=(-8, -6, -5))
    k(1, handL=rest, handR=rest, chest=(-6, 0, 0), head=(-12, 0, 0))


def on_foot_run(k, swagger):
    """A keyed stride over the clip's cycle. Feet are offsets (x out, lift, z forward) from below the hip sockets."""
    stride, lift, bounce = (36, 26, 5) if swagger else (30, 20, 4)
    k(0, 'lin', footL=(0, 0, stride), footR=(0, lift * .4, -stride))
    k(.25, 'lin', footL=(0, 0, 0), footR=(0, lift, 0))
    k(.5, 'lin', footL=(0, lift * .4, -stride), footR=(0, 0, stride))
    k(.75, 'lin', footL=(0, lift, 0), footR=(0, 0, 0))
    k.wave('lift', (0, bounce, 0), 2, .25)
    if swagger:
        k(0, chest=(2, 0, 0), head=(-10, 0, 0), pelvis=(0, 0, 0))
        k.wave('chest', (0, 12, 6), 1)
        k.wave('pelvis', (0, -8, 0), 1)
        k.wave('head', (4, 0, 0), 2)
    else:
        k(0, chest=(14, 0, 0), head=(-10, 0, 0))
        k.wave('chest', (0, 6, 0), 1)
        k.wave('head', (3, 0, 0), 2, .25)


PERSONAS = {'stein': stein, 'topg': top_g}


def persona_for(name):
    act = PERSONAS[name]

    def perf(donor, clip, n, frames):
        group = int(re.match(r'group(\d+)', clip).group(1)) if clip.startswith('group') else None
        if group is None:  # Melt's static frozen pose.
            return dict(frames=frames, n=n, loop=False, smooth=0, grip=1,
                        chest=[(0, (6, 0, 0))], head=[(0, (10, 0, 0))])
        role, loop, hands = STATES[donor][group]
        k = Keys(n, loop)
        act(role, k, hands)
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
    return perf
