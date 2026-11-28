"""Keyed rider performances for the custom characters' vehicle variants.

build_stein_variants.build() samples Cortex's rider vertices only for what the vehicle dictates: where the seat is,
where the grips are and where the feet rest. Everything else (spine, head, free arms, on-foot legs) comes from the
keyed performances in custom_rider_roles.py, so the rider no longer replays Cortex's acting.

Coordinates are the variant rig's: donor units, Y up, +Z forward, +X the actor's left.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

# Joint offsets in donor units, in the jacket's frame. Shoulders sit on the jacket's .45 line, the head on its
# collar. Hip sockets sit on the pelvis.
SHOULDER_X = 76
HEAD_Y = 1.24
HIP = (28, -8)
SIZE = {'BigStein': 265, 'Jacket': 282, 'Head': 340, 'Shoulder': 260, 'Elbow': 250, 'Hip': 225, 'Knee': 235}
MESH_LENGTH = {'Jacket': .45, 'Shoulder': .231, 'Elbow': .29, 'Hip': .278, 'Knee': .38}


def unit(v):
    return v / np.maximum(1e-8, np.linalg.norm(v, axis=-1, keepdims=True))


def anchors(points, has_legs, on_foot):
    """What the vehicle dictates on one frame set: seat, grips, feet. Mirrors build_stein_variants.poses()."""
    def at(x, y, z):
        return points[(x, y, z)]
    shoulder = [at(s*80, -232, 6) for s in (-1, 1)]
    waist = (at(-40, -89, 0) + at(40, -89, 0)) / 2
    collar = sum(shoulder) / 2
    lateral = shoulder[1] - shoulder[0]
    spine = collar - waist
    rise = unit(spine) * (72 if on_foot else 0)
    a = dict(waist=waist, spine=spine, lateral=lateral,
             hand=[at(s*53, -10, -22) for s in (-1, 1)],
             elbow=[at(s*79, -162, -20) + rise*.5 for s in (-1, 1)])
    if has_legs:
        heels, knees = [], []
        for s in (-1, 1):
            if (s*16, -99, -8) in points:
                stance = unit(lateral)*s*(21 if on_foot else 0)
                knees.append(at(s*18, -68, -21) + rise*.52 + stance)
                heels.append(at(s*13, 0, 10) + stance)
            else:  # The original polar rider ends at the saddle.
                right, up = unit(lateral), unit(spine)
                hip = waist + s*right*34
                knee = hip + s*right*43 + unit(np.cross(right, up))*38 - up*34
                knees.append(knee)
                heels.append(knee - up*70)
        a.update(heel=heels, knee=knees)
    a['frame'] = basis(spine, lateral)
    return a


def basis(up, lateral):
    y = unit(up)
    z = unit(np.cross(lateral, y))
    x = np.cross(y, z)
    return np.stack([x, y, z], axis=-1)


def smooth_rotations(matrices, sigma, loop):
    if sigma <= 0:
        return matrices
    q = Rotation.from_matrix(matrices).as_quat()
    for i in range(1, len(q)):
        if q[i] @ q[i-1] < 0:
            q[i] *= -1
    q = gaussian_filter1d(q, sigma, axis=0, mode='wrap' if loop else 'nearest')
    return Rotation.from_quat(q / np.linalg.norm(q, axis=1, keepdims=True)).as_matrix()


def euler(values):
    return Rotation.from_euler('XYZ', np.asarray(values, float), degrees=True).as_matrix()


def ease(t, kind):
    if kind == 'lin':
        return t
    if kind == 'in':
        return t * t
    if kind == 'out':
        return 1 - (1 - t) ** 2
    return t * t * (3 - 2 * t)


def keyed(keys, frames, n, loop, evaluate=None, default=None):
    """Pose-to-pose interpolation of `keys` [(frame, value[, ease])] at `frames`.

    A value is a number, a tuple, or a key for `evaluate(value) -> (len(frames), k)` array that may move per
    frame (a hand target on the head). Loops wrap from the last key to the first at frame n.
    """
    count = len(frames)
    if not keys:
        return None if default is None else np.broadcast_to(np.asarray(default, float), (count,) + np.shape(default)).copy()
    keys = sorted(keys, key=lambda k: k[0])
    values = [np.asarray(evaluate(k[1]) if evaluate else np.broadcast_to(np.asarray(k[1], float), (count,) + np.shape(k[1])), float)
              for k in keys]
    times = [k[0] for k in keys]
    kinds = [k[2] if len(k) > 2 else 'smooth' for k in keys]
    if loop:
        times = [times[-1] - n] + times + [times[0] + n]
        values = [values[-1]] + values + [values[0]]
        kinds = [kinds[-1]] + kinds + [kinds[0]]
    out = np.empty_like(values[0])
    for i, f in enumerate(frames):
        if f <= times[0]:
            out[i] = values[0][i]
            continue
        if f >= times[-1]:
            out[i] = values[-1][i]
            continue
        j = np.searchsorted(times, f, side='right') - 1
        t = (f - times[j]) / max(1e-9, times[j+1] - times[j])
        w = ease(t, kinds[j+1])
        out[i] = values[j][i] * (1 - w) + values[j+1][i] * w
    return out


def two_bone(root, hint, target, first, second):
    reach = target - root
    direction = unit(reach)
    distance = np.clip(np.linalg.norm(reach, axis=1, keepdims=True), abs(first - second) + .01, first + second - .01)
    along = (distance**2 + first**2 - second**2) / (2 * distance)
    above = np.sqrt(np.maximum(0, first**2 - along**2))
    bend = hint - np.sum(hint * direction, axis=1, keepdims=True) * direction
    return root + along * direction + above * unit(bend), root + distance * direction


def continuous_basis(up, lateral):
    """Limb rotations whose roll follows `lateral` but never flips between frames."""
    y = unit(up)
    x = lateral - np.sum(lateral * y, axis=1, keepdims=True) * y
    for i in range(len(x)):
        if np.linalg.norm(x[i]) < 1e-3:
            x[i] = x[i-1] if i else np.cross(y[i], [0, 0, 1])
    x = unit(x)
    return np.stack([x, y, np.cross(x, y)], axis=-1)


def perform(anchor, perf, lengths, contact, parts):
    """Rider bone transforms {pose name: (origin, quaternion, scale)} for one clip.

    `perf` (custom_rider_roles) holds keyed tracks in clip frames; `contact[side]` is 1 where Cortex's hand is on
    the equipment. Grip tracks default to that contact so held props stay in hand.
    """
    frames = perf['frames']
    n, loop = perf['n'], perf['loop']
    count = len(frames)
    base = smooth_rotations(anchor['frame'], perf.get('smooth', 3), loop)
    if perf.get('upright'):
        # Pull the seat frame toward level, keeping the vehicle's heading.
        level = Rotation.from_matrix(basis(np.broadcast_to([0., 1., 0.], (count, 3)), base[:, :, 0]))
        seat = Rotation.from_matrix(base)
        base = (seat * Rotation.from_rotvec((seat.inv() * level).as_rotvec() * perf['upright'])).as_matrix()
    def track(name, default=(0, 0, 0)):
        # 'chest+sway' style layers add onto 'chest'.
        total = keyed(perf.get(name, []), frames, n, loop, default=default)
        for layer in [k for k in perf if k.startswith(name + '+')]:
            total = total + keyed(perf[layer], frames, n, loop, default=default)
        return total
    lift = track('lift')
    if perf.get('sink'):
        # The donor's torso folds out of sight; lower the rigid rider by the length it loses.
        reach = np.linalg.norm(anchor['spine'], axis=1)
        lift[:, 1] -= (1 - reach / reach.max()) * lengths['Jacket'] * 3.2
        base = basis(np.broadcast_to([0., 1., 0.], (count, 3)), base[:, :, 0])
    waist = anchor['waist'] + np.einsum('fij,fj->fi', base, lift)
    pelvis = base @ euler(track('pelvis'))
    chest = base @ euler(track('chest'))
    # Heads stabilise: pull the neck toward a level gaze along the chest's heading before the keyed acting.
    gaze = perf.get('gaze', .6)
    seat = Rotation.from_matrix(chest)
    level = Rotation.from_matrix(basis(np.broadcast_to([0., 1., 0.], (count, 3)), chest[:, :, 0]))
    neck = (seat * Rotation.from_rotvec((seat.inv() * level).as_rotvec() * gaze)).as_matrix()
    head = neck @ euler(track('head'))
    spine = lengths['Jacket']
    collar = waist + chest[:, :, 1] * spine
    head_origin = waist + chest[:, :, 1] * spine * HEAD_Y + chest[:, :, 2] * 4
    result = {
        'BigStein': (waist, pelvis, np.full((count, 3), SIZE['BigStein'], float)),
        'Jacket': (waist, chest, np.tile([SIZE['Jacket'], spine / MESH_LENGTH['Jacket'], SIZE['Jacket']], (count, 1))),
        'Head': (head_origin, head, np.full((count, 3), SIZE['Head'], float)),
    }
    spaces = {'C': (collar, chest, 1), 'W': (waist, chest, 1), 'H': (head_origin, head, 1), 'B': (waist, base, 1)}

    def limb(name, origin, up, length, lateral):
        rotation = continuous_basis(up, lateral)
        scale = np.tile([SIZE[name], SIZE[name], SIZE[name]], (count, 1)).astype(float)
        scale[:, 1] = np.linalg.norm(up, axis=1) / MESH_LENGTH[name]
        return origin, rotation, scale

    for i, (s, side) in enumerate([(-1, 'R'), (1, 'L')]):
        shoulder = waist + chest[:, :, 1] * spine + chest[:, :, 0] * s * SHOULDER_X

        spaces['S'] = (shoulder, chest, 1)

        def target(value):
            space, (x, y, z) = value
            origin, frame, _ = spaces[space.rstrip('X')]
            mirror = 1 if space.endswith('X') else s
            return origin + np.einsum('fij,j->fi', frame, np.array([mirror * x, y, z], float))
        hand_keys = perf.get('hand' + side, [])
        keyed_hand = keyed(hand_keys, frames, n, loop, evaluate=lambda v: target(v)) if hand_keys else None
        grip = keyed(perf.get('grip' + side, []), frames, n, loop)
        if grip is None:
            grip = contact[i] if perf.get('grip') is None else np.full(count, float(perf['grip']))
        grip = grip.clip(0, 1)
        if keyed_hand is None:
            keyed_hand = anchor['hand'][i]
            grip = np.ones(count)
        hand = keyed_hand * (1 - grip[:, None]) + anchor['hand'][i] * grip[:, None]
        hint_dir = keyed(perf.get('elbow' + side, []), frames, n, loop, default=(1.0, -.6, -.4))
        hint = np.einsum('fij,fj->fi', chest, hint_dir * [s, 1, 1])
        elbow, hand = two_bone(shoulder, hint, hand, lengths['Shoulder'], lengths['Elbow'])
        lateral = chest[:, :, 0]
        result['Shoulder' + side] = limb('Shoulder', shoulder, shoulder - elbow, lengths['Shoulder'], lateral)
        result['Elbow' + side] = limb('Elbow', elbow, elbow - hand, lengths['Elbow'], lateral)
        if 'Hip' + side not in parts:
            continue
        hip = waist + pelvis[:, :, 0] * s * perf.get('hip_width', HIP[0]) + pelvis[:, :, 1] * HIP[1]
        foot_keys = perf.get('foot' + side, [])
        heel = anchor['heel'][i]
        if foot_keys:
            # Keyed footwork: an offset from the point under the hip socket, on the clip's ground.
            plant = keyed(foot_keys, frames, n, loop)
            ground = hip.copy()
            ground[:, 1] = perf.get('ground', min(h[:, 1].min() for h in anchor['heel']))
            yaw = basis(np.broadcast_to([0., 1., 0.], (count, 3)), base[:, :, 0])
            own = ground + np.einsum('fij,fj->fi', yaw, plant * [s, 1, 1])
            plant_weight = keyed(perf.get('plant' + side, []), frames, n, loop, default=1.0)
            heel = own * plant_weight[:, None] + heel * (1 - plant_weight[:, None])
        knee_dir = keyed(perf.get('knee' + side, []), frames, n, loop, default=(.15, 0, 1))
        hint = np.einsum('fij,fj->fi', pelvis, knee_dir * [s, 1, 1])
        if not foot_keys:
            hint = hint * .4 + unit(anchor['knee'][i] - hip) * .6
        knee, heel = two_bone(hip, hint, heel, lengths['Hip'], lengths['Knee'])
        result['Hip' + side] = limb('Hip', hip, hip - knee, lengths['Hip'], pelvis[:, :, 0])
        result['Knee' + side] = limb('Knee', knee, knee - heel, lengths['Knee'], pelvis[:, :, 0])
    return {name: (origin, Rotation.from_matrix(rotation).as_quat(), scale)
            for name, (origin, rotation, scale) in result.items()}


def hand_contact(hands, equipment, radius=26, sigma=1.5, loop=False):
    """Per frame and side, 1 where Cortex's hand rests on a vertex of the disc equipment."""
    out = []
    for hand in hands:
        if equipment is None:
            out.append(np.zeros(len(hand)))
            continue
        d = np.linalg.norm(equipment - hand[:, None, :], axis=2).min(axis=1)
        touch = np.clip((radius * 1.6 - d) / (radius * .6), 0, 1)
        out.append(gaussian_filter1d(touch, sigma, mode='wrap' if loop else 'nearest') if sigma else touch)
    return out
