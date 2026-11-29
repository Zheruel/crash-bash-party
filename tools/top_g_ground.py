"""Skeleton and keyed on-foot and podium animations for Top G."""

import math


def rig():
    nodes = []

    def joint(name, translation, parent=None):
        index = len(nodes)
        nodes.append(dict(name=name, translation=translation))
        if parent is not None:
            nodes[parent].setdefault('children', []).append(index)
        return index

    hips = joint('Hips', [0, 0.67, 0])
    chest = joint('Jacket', [0, 0.025, 0], hips)
    joint('Head', [0, 0.577, 0.012], chest)
    for sign, side in [(-1, 'R'), (1, 'L')]:
        shoulder = joint('Shoulder' + side, [sign * 0.259, 0.45, 0], chest)
        joint('Elbow' + side, [sign * 0.046, -0.231, 0.004], shoulder)
        hip = joint('Hip' + side, [sign * 0.104, -0.012, 0], hips)
        joint('Knee' + side, [0, -0.278, 0], hip)
    joint('CrateGrip', [0, 0, 0], chest)
    return nodes


def quaternion(x, y, z):
    x, y, z = [math.radians(a) / 2 for a in (x, y, z)]
    a, b, c = map(math.cos, (x, y, z))
    d, e, f = map(math.sin, (x, y, z))
    return d * b * c + a * e * f, a * e * c - d * b * f, a * b * f + d * e * c, a * b * c - d * e * f


def rotated(point, angles):
    x, y, z, w = quaternion(*angles)
    a, b, c = point
    u, v, k = 2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)
    return (a + w * u + y * k - z * v, b + w * v + z * u - x * k, c + w * k + x * v - y * u)


def ground_clips(model, idle, win, taunt):
    hips, chest, head = 'Hips', 'Jacket', 'Head'
    arms, elbows = ('ShoulderR', 'ShoulderL'), ('ElbowR', 'ElbowL')
    thighs, knees = ('HipR', 'HipL'), ('KneeR', 'KneeL')
    Z = (0, 0, 0)
    clips = [idle]

    def clip(name, times, pose):
        clips.append(model.timed_clip(name, times, pose))

    def offset(joint):
        return model.doc['nodes'][model.nodes[joint]]['translation']

    def crate_clip(name, times, pose):
        # Track the crate between the actor's palms throughout each animation.
        pivots = []
        for frame in range(len(times)):
            palms = []
            for arm, elbow in zip(arms, elbows):
                palm = rotated((0, -0.272, 0.045), pose[elbow][frame])
                wrist = rotated(tuple(a + b for a, b in zip(palm, offset(elbow))), pose[arm][frame])
                palms.append(tuple(a + b for a, b in zip(wrist, offset(arm))))
            pivots.append(tuple((a + b) / 2 + d for a, b, d in zip(*palms, (0, -0.29, 0.39))))
        if name == 'carry':
            model.doc['nodes'][model.nodes['CrateGrip']]['translation'] = pivots[0]
        clip(name, times, {**pose, 'CrateGrip': pivots})

    run = {'lift': [0, 0.033, 0, 0.033, 0], chest: [(10, -7, 1), (13, 0, 0), (10, 7, -1), (13, 0, 0), (10, -7, 1)]}
    for i in range(2):
        for joint, angles in [
            (thighs[i], [-38, 0, 31, -6]),
            (knees[i], [12, 8, 53, 70]),
            (arms[i], [35, 0, -39, 0]),
            (elbows[i], [-36, -52, -62, -48]),
        ]:
            run[joint] = [(angles[(k + 2 * i) % 4], 0, 0) for k in range(5)]
    # Counter the chest yaw to keep his gaze on the lane as the arms pump.
    run[head] = [(-7, 5, -1), (-9, 1, 0), (-7, -5, 1), (-9, -1, 0), (-7, 5, -1)]
    clip('run', [0, 0.14, 0.28, 0.42, 0.56], run)
    clip(
        'action',
        [0, 0.16, 0.28, 0.44, 0.67],
        {
            hips: [Z, (2, -7, 1), (-2, 9, -2), (0, 5, -1), Z],
            head: [Z, (-2, 13, -2), (-4, -16, 3), (-3, -9, 2), Z],
            knees[0]: [Z, (12, 0, 0), (3, 0, 0), (6, 0, 0), Z],
            chest: [Z, (3, -24, 5), (11, 27, -8), (9, 19, -5), Z],
            arms[0]: [Z, (-41, -18, -22), (-94, -4, -8), (-88, 0, -9), Z],
            elbows[0]: [Z, (-86, 0, 0), (-5, 0, 0), (-10, 0, 0), Z],
            arms[1]: [Z, (-25, 0, 9), (29, 0, 13), (22, 0, 11), Z],
        },
    )
    # A hit knocks him flat on his back and he sits up again, as Cortex's group 0 does in 26 frames.
    clip(
        'hit',
        [f / 30 for f in (0, 4, 9, 15, 20, 25)],
        {
            hips: [Z, (-14, 0, 3), (-52, 0, -4), (-80, 0, 2), (-34, 0, 0), Z],
            'lift': [0, 0.05, -0.12, -0.52, -0.36, 0],
            chest: [Z, (-28, 9, -12), (-12, 4, -6), (-6, 0, 0), (26, 0, 0), Z],
            head: [Z, (-24, -12, 10), (-10, -6, 4), (18, 8, 0), (12, 0, 0), Z],
            arms[0]: [Z, (-70, 0, -62), (-40, 0, -84), (14, 0, -48), (-18, 0, -22), Z],
            arms[1]: [Z, (-64, 0, 66), (-36, 0, 88), (12, 0, 44), (-16, 0, 20), Z],
            elbows[0]: [Z, (-30, 0, 0), (-12, 0, 0), (-8, 0, 0), (-24, 0, 0), Z],
            elbows[1]: [Z, (-30, 0, 0), (-12, 0, 0), (-8, 0, 0), (-24, 0, 0), Z],
            thighs[0]: [Z, (-12, 0, 0), (-48, 0, -6), (-4, 0, -8), (-92, 0, -6), Z],
            thighs[1]: [Z, (-20, 0, 0), (-36, 0, 6), (-10, 0, 8), (-88, 0, 6), Z],
            knees[0]: [Z, (18, 0, 0), (52, 0, 0), (10, 0, 0), (98, 0, 0), Z],
            knees[1]: [Z, (24, 0, 0), (40, 0, 0), (16, 0, 0), (92, 0, 0), Z],
        },
    )
    clips.append(win)
    # Defeat: his shoulders drop, his knees give way and he kneels with his head bowed, held like the end of Cortex's
    # group 11 collapse (21 frames). The last key holds the pose for a looped role.
    kneel = {
        hips: (12, 0, 0),
        'lift': -0.36,
        chest: (30, 0, 2),
        head: (34, 0, -4),
        arms[0]: (-12, 0, -6),
        arms[1]: (-10, 0, 6),
        elbows[0]: (-16, 0, 0),
        elbows[1]: (-14, 0, 0),
        thighs[0]: (-14, 0, -4),
        thighs[1]: (-10, 0, 4),
        knees[0]: (100, 0, 0),
        knees[1]: (96, 0, 0),
    }
    clip(
        'lose',
        [f / 30 for f in (0, 6, 12, 20, 90)],
        {
            hips: [Z, (4, 0, 0), (20, 0, 0), kneel[hips], kneel[hips]],
            'lift': [0, -0.02, -0.22, -0.36, -0.36],
            chest: [Z, (18, 0, 0), (34, 0, 3), kneel[chest], kneel[chest]],
            head: [Z, (16, 6, -3), (30, -4, -4), kneel[head], kneel[head]],
            arms[0]: [Z, (-6, 0, -8), (-24, 0, -12), kneel[arms[0]], kneel[arms[0]]],
            arms[1]: [Z, (-6, 0, 8), (-22, 0, 12), kneel[arms[1]], kneel[arms[1]]],
            elbows[0]: [Z, (-20, 0, 0), (-30, 0, 0), kneel[elbows[0]], kneel[elbows[0]]],
            elbows[1]: [Z, (-20, 0, 0), (-28, 0, 0), kneel[elbows[1]], kneel[elbows[1]]],
            thighs[0]: [Z, (-6, 0, 0), (-48, 0, -4), kneel[thighs[0]], kneel[thighs[0]]],
            thighs[1]: [Z, (-4, 0, 0), (-44, 0, 4), kneel[thighs[1]], kneel[thighs[1]]],
            knees[0]: [Z, (10, 0, 0), (84, 0, 0), kneel[knees[0]], kneel[knees[0]]],
            knees[1]: [Z, (8, 0, 0), (80, 0, 0), kneel[knees[1]], kneel[knees[1]]],
        },
    )
    # Crate Crush holds the box in front of the chest. Keep that grip through each stride.
    grip = {arms[i]: [(-62, 0, (1 if i else -1) * 12)] * 5 for i in range(2)}
    grip.update({elbows[i]: [(-45, 0, 0)] * 5 for i in range(2)})
    crate_clip('carry', [0, 0.25, 0.5, 0.75, 1], {**grip, chest: [Z, (-2, 0, 0), Z, (-2, 0, 0), Z]})
    crate_clip(
        'carryRun',
        [0, 0.15, 0.3, 0.45, 0.6],
        {**run, **grip, chest: [(4, -3, 0), (6, 0, 0), (4, 3, 0), (6, 0, 0), (4, -3, 0)]},
    )
    # Crate Crush samples the Cortex-family pickup (8 ticks), throw (13 ticks,
    # release at tick 2) and spin (19 ticks) on the simulation counters.
    for name, frames, reach, bend, lean, lift in [
        ('lift', [0, 2, 4, 7], [-5, -25, -51, -62], [-7, -15, -34, -45], [16, 42, 21, 0], [-0.08, -0.23, -0.1, 0]),
        (
            'throw',
            [0, 1, 2, 6, 12],
            [-62, -72, -96, -50, 0],
            [-45, -51, -14, -16, -12],
            [0, -6, 12, 11, 0],
            [0, -0.03, 0.04, 0.02, 0],
        ),
    ]:
        pose = {chest: [(x, 0, 0) for x in lean], 'lift': lift}
        for i in range(2):
            pose[arms[i]] = [(x, 0, (1 if i else -1) * 12) for x in reach]
            pose[elbows[i]] = [(x, 0, 0) for x in bend]
            pose[thighs[i]] = [(v * 152, 0, 0) for v in lift]
            pose[knees[i]] = [(-v * 245, 0, 0) for v in lift]
        crate_clip(name, [f / 30 for f in frames], pose)
    jump_times = [0, 0.15, 0.4, 0.65]
    jump = {
        chest: [Z, (7, 0, 0), (5, 0, 0), Z],
        thighs[0]: [Z, (-42, 0, 0), (-31, 0, 0), Z],
        thighs[1]: [Z, (-29, 0, 0), (-37, 0, 0), Z],
        knees[0]: [Z, (58, 0, 0), (48, 0, 0), Z],
        knees[1]: [Z, (50, 0, 0), (54, 0, 0), Z],
    }
    clip('jump', jump_times, jump)
    clip(
        'spin',
        [f / 30 for f in (0, 3, 6, 10, 15, 18)],
        {
            'lift': [0, -0.08, 0.055, 0.02, -0.055, 0],
            chest: [Z, (12, 24, -6), (9, -10, 9), (6, -16, 7), (16, -8, -3), Z],
            head: [Z, (4, 16, -3), (-5, -12, 0), (-4, -8, 1), (6, -8, 1), Z],
            arms[0]: [Z, (-32, 0, -23), (-30, 0, -70), (-12, 0, -53), (-9, 0, -16), Z],
            arms[1]: [Z, (-20, 0, 13), (8, 0, 46), (19, 0, 57), (-13, 0, 20), Z],
            elbows[0]: [Z, (-65, 0, 0), (-10, 0, 0), (-25, 0, 0), (-39, 0, 0), Z],
            elbows[1]: [Z, (-50, 0, 0), (-24, 0, 0), (-38, 0, 0), (-33, 0, 0), Z],
            thighs[0]: [Z, (-18, 0, 0), (-14, -5, -25), (-16, -5, -19), (-12, 0, -8), Z],
            thighs[1]: [Z, (-18, 0, 0), (-42, 9, 48), (-28, 15, 36), (-13, 3, 6), Z],
            knees[0]: [Z, (33, 0, 0), (14, 0, 0), (16, 0, 0), (23, 0, 0), Z],
            knees[1]: [Z, (33, 0, 0), (9, 0, 0), (23, 0, 0), (23, 0, 0), Z],
        },
    )
    crate_clip('carryJump', jump_times, {**jump, **{part: angles[:4] for part, angles in grip.items()}})
    clips.append(taunt)
    return clips


def podium_shrug(model):
    Z = (0, 0, 0)
    # On defeat he lifts his open arms, looks toward the winner, and lets
    # them drop. Frames 15 and 46 meet at the held shrug in the native script.
    return model.clip(
        'Disbelieving shrug',
        [0, 7, 15, 24, 34, 45, 46, 53],
        {
            'Jacket': [Z, (-5, 0, 0), (7, -6, 0), (10, -9, -2), (9, 6, 1), (7, -6, 0), (7, -6, 0), Z],
            'Head': [Z, (-12, 4, -3), (8, -14, 5), (3, -25, 7), (10, 17, -5), (8, -14, 5), (8, -14, 5), Z],
            'ShoulderR': [Z, (3, 0, -12), (-9, 8, -60), (-14, 6, -69), (-8, 4, -54), (-9, 8, -60), (-9, 8, -60), Z],
            'ShoulderL': [Z, (3, 0, 10), (-8, -6, 57), (-9, -6, 61), (-12, -5, 67), (-8, -6, 57), (-8, -6, 57), Z],
            'ElbowR': [Z, (-18, 0, 0), (-78, 0, -14), (-91, 0, -10), (-70, 0, -12), (-78, 0, -14), (-78, 0, -14), Z],
            'ElbowL': [Z, (-18, 0, 0), (-74, 0, 14), (-80, 0, 12), (-89, 0, 10), (-74, 0, 14), (-74, 0, 14), Z],
        },
    )
