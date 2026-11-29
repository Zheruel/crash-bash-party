"""Build Top G's character, equipment variants, podium model and HUD portrait.

Run with Python, NumPy, SciPy and ImageMagick 7.
"""

import copy
import math
import subprocess
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay

from custom_rider_variants import DONORS, body_vertices, build, portrait_texture
from top_g_ground import ground_clips, podium_shrug, quaternion, rig
from custom_character_assets import GltfBuffer, add_group_clips, Shape, replace_kart, tint_barrel_bands, tint_equipment

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
BASE = 9101
PODIUM = 9112
PORTRAIT = ASSETS / 'portraits/top-g.png'
PORTRAIT_SIZE = 1254

SKIN = 'e6a36f'
BEARD = '41332f'
SHIRT = '292830'
HEM = '353039'
PANTS = '653c32'
SHOES = '25232a'
SILVER = 'cdc9be'
GOLD = 'cfaa6a'
Z = (0, 0, 0)
CIGAR_BITE = (.048, .080, .182)
CIGAR_EMBER = (.255, .054, .365)


class Model(GltfBuffer):
    def __init__(self, portrait=PORTRAIT, name="Top G", generator="tools/build_top_g.py", texture_size=128):
        super().__init__({
            'asset': {'version': '2.0', 'generator': generator},
            'scene': 0,
            'scenes': [{'nodes': [0]}],
            'nodes': rig(),
            'materials': [{'name': 'Facets', 'doubleSided': True,
                           'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}],
            'meshes': [],
            'animations': [],
            'bufferViews': [],
            'accessors': [],
        })
        self.nodes = {node['name']: i for i, node in enumerate(self.doc['nodes'])}
        atlas = subprocess.check_output([
            'magick', str(portrait), '-background', '#c0744a', '-alpha', 'remove', *portrait_texture(texture_size),
        ])
        self.doc['images'] = [{'name': f'{name} portrait', 'mimeType': 'image/png',
                               'bufferView': self.buffer_view(atlas)}]
        self.doc['samplers'] = [{'magFilter': 9728, 'minFilter': 9728, 'wrapS': 33071, 'wrapT': 33071}]
        self.doc['textures'] = [{'source': 0, 'sampler': 0}]
        self.doc['materials'].append({
            'name': 'Portrait', 'doubleSided': True,
            'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': 1},
        })

    def mesh(self, part, *shapes):
        self.doc['nodes'][self.nodes[part]]['mesh'] = len(self.doc['meshes'])
        self.doc['meshes'].append({'primitives': [self.primitive(shape, int(bool(shape.uvs))) for shape in shapes]})

    def clip(self, name, frames, rotations):
        return self.timed_clip(name, [frame / 30 for frame in frames], rotations)

    def timed_clip(self, name, times, rotations):
        time = self.accessor([(t,) for t in times], 1)
        animation = {'name': name, 'channels': [], 'samplers': []}
        for part, angles in rotations.items():
            if part == 'lift':
                output = self.accessor([(0, .67 + v, 0) for v in angles], 3)
                target = {'node': self.nodes['Hips'], 'path': 'translation'}
            elif part == 'CrateGrip':
                output = self.accessor(angles, 3)
                target = {'node': self.nodes[part], 'path': 'translation'}
            else:
                output = self.accessor([quaternion(*a) for a in angles], 4)
                target = {'node': self.nodes[part], 'path': 'rotation'}
            animation['channels'].append({'sampler': len(animation['samplers']), 'target': target})
            animation['samplers'].append({'input': time, 'output': output, 'interpolation': 'LINEAR'})
        return animation


def head():
    # Trace the portrait's skull and jaw, then give the forehead, shades, nose
    # and lips depth. Each landmark is x, y in the generated portrait and Z in
    # local model space. The UVs keep the likeness registered on the mesh.
    rim = [
        (580,33,.004), (630,30,-.01), (680,36,.001), (738,70,-.011),
        (813,145,-.029), (845,247,-.04), (840,296,-.036), (829,354,-.028),
        (822,420,-.022), (812,482,-.026), (812,550,-.016), (795,604,.003),
        (759,671,.025), (705,725,.076), (674,743,.098), (583,743,.098),
        (549,725,.076), (498,674,.025), (462,615,.003), (444,556,-.016),
        (443,483,-.026), (433,418,-.022), (425,353,-.028), (414,291,-.035),
        (412,242,-.043), (437,145,-.029), (500,82,-.013), (548,50,-.003),
    ]
    relief = [
        (630,64,.073), (550,116,.094), (625,126,.128), (706,115,.095),
        (474,190,.084), (554,196,.138), (631,206,.168), (699,199,.145), (790,204,.069),
        (464,278,.078), (536,279,.152), (624,278,.183), (725,278,.153), (788,281,.081),
        (455,359,.097),(487,340,.146),(548,338,.189),(590,347,.204),(626,347,.211),
        (663,345,.212),(706,338,.183),(770,343,.148),(806,359,.097),
        (456,410,.095),(501,450,.154),(551,450,.183),(585,425,.178),
        (673,425,.181),(708,452,.183),(763,447,.151),(799,410,.097),
        (597,411,.201),(625,392,.217),(653,412,.201),
        (589,486,.201),(607,491,.237),(632,506,.259),(655,488,.238),(678,480,.199),
        (621,536,.200),(514,516,.117),(559,541,.160),(707,542,.162),(757,515,.117),
        (555,589,.170),(593,582,.197),(631,581,.218),(669,579,.198),(704,588,.176),
        (587,620,.191),(631,631,.204),(677,620,.192),(500,601,.092),(749,605,.096),
        (557,667,.130),(623,675,.167),(690,668,.136),(622,719,.135),
    ]

    def register(u, v, depth):
        return ((u-628)*.00096, .616-(v-30)*.000817, depth)

    # Register the amber frames, nose, mouth and shorter beard to the updated portrait.
    old_y = (30, 205, 348, 452, 506, 581, 620, 670, 743)
    new_y = (28, 205, 349, 451, 494, 570, 600, 646, 714)
    samples = [(u, float(np.interp(v, old_y, new_y)), depth) for u, v, depth in rim + relief]
    points = [register(*p) for p in samples]
    uv = [(u/PORTRAIT_SIZE, v/PORTRAIT_SIZE) for u,v,_ in samples]
    face = Shape()
    for triangle in Delaunay([(u,v) for u,v,_ in samples]).simplices:
        # Delaunay gives counterclockwise pixels. Registration reverses Y.
        a,b,c = triangle[::-1]
        face.polygon('ffffff', points[a], points[b], points[c], uv=(uv[a], uv[b], uv[c]))

    skull = Shape()
    outline = points[:len(rim)]
    # Round the occiput into the nape. The back of the jaw rises below the ears,
    # while the crown rolls continuously into the rear of the skull.
    # The portrait already contains its light. Sample its rim and continue that
    # colour around the cranium instead of putting a second light on the seam.
    atlas = np.frombuffer(subprocess.check_output([
        'magick', str(PORTRAIT), '-background', '#ce8555', '-alpha', 'remove',
        '-depth', '8', 'rgb:-',
    ]), dtype=np.uint8).reshape(PORTRAIT_SIZE,PORTRAIT_SIZE,3)
    painted = Shape(baked_colors=True)
    def skin_sample(u,v):
        return atlas[round(v)-2:round(v)+3,round(u)-2:round(u)+3].mean(axis=(0,1))/255
    rim_colors = [skin_sample(628+(u-628)*.96, 360+(v-360)*.97) for u,v,_ in samples[:len(rim)]]
    previous, previous_colors = outline, rim_colors
    for angle in (9, 24, 45, 65, 80, 90):
        sn, cs = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        ring = [(x*cs, .335+(y-.335)*cs + max(0,.24-y)*sn*.24,
                 z*cs - (.214 if y>.23 else .168)*sn) for x,y,z in outline]
        colors = []
        for (x,y,z), old in zip(outline,rim_colors):
            # Warm scalp above the ear. Blend the sideburn into the lower nape.
            scalp = np.array([.85,.54,.32]) * (.63+.28*(y/.62)-.30*x+.11*cs)
            weight = sn**1.3 * (.6 if y<.23 else .95)
            colors.append(old*(1-weight) + scalp*weight)
        for i in range(len(ring)):
            j=(i+1)%len(ring)
            if angle == 9:
                u,v,_=samples[i]
                uj,vj,_=samples[j]
                def inside(px,py):
                    return ((628+(px-628)*.96)/PORTRAIT_SIZE,(360+(py-360)*.97)/PORTRAIT_SIZE)
                face.polygon('ffffff',previous[i],previous[j],ring[j],ring[i],
                             uv=(uv[i],uv[j],inside(uj,vj),inside(u,v)))
                continue
            for coords,tints in [
                ((previous[i],previous[j],ring[j]),(previous_colors[i],previous_colors[j],colors[j])),
                ((previous[i],ring[j],ring[i]),(previous_colors[i],colors[j],colors[i])),
            ]:
                count=len(painted.colors)
                painted.polygon('ffffff',*coords)
                if len(painted.colors)>count:
                    painted.colors[count:]=[tuple(tint) for tint in tints]
        previous,previous_colors=ring,colors

    # A real lens plane projects in front of each cheek. Use the same UVs as the
    # painted face so raising the glasses off the face does not double the frame.
    lens_rim = [(652,367),(661,350),(684,344),(783,344),(799,350),
                (804,362),(800,423),(792,443),(779,450),(678,450),(665,442)]
    for side in (-1, 1):
        def lens_pixel(u,v):
            return (u if side>0 else 1256-u, v)
        def lens_point(u,v,offset=0):
            px,py=lens_pixel(u,v)
            depth=.231 - .105*((u-652)/152)**1.55 + .007*(1-abs(v-392)/64)
            return register(px,py,depth+offset)
        border = [lens_point(u,v) for u,v in lens_rim]
        inner_pixels = [(730+(u-730)*.95,397+(v-397)*.93) for u,v in lens_rim]
        inner = [lens_point(u,v,.001) for u,v in inner_pixels]
        center = lens_point(730,397,.004)
        def tex(u,v):
            px,py=lens_pixel(u,v)
            return px/PORTRAIT_SIZE,py/PORTRAIT_SIZE
        for i, (u,v) in enumerate(inner_pixels):
            j=(i+1)%len(inner)
            skull.polygon('ffcc79',border[i],border[j],inner[j],inner[i])
            deep = lambda p: (p[0],p[1],p[2]-.009)
            skull.polygon('80522f',border[i],deep(border[i]),deep(border[j]),border[j])
            face.polygon('ffffff',center,inner[i],inner[j],uv=(tex(730,397),tex(u,v),tex(*inner_pixels[j])))
        # Long temple arm with a hinge and a hooked earpiece, visible in profile.
        for x0,y0,z0,x1,y1,z1 in [
                (.168,.344,.133,.200,.349,.074),(.200,.349,.074,.224,.359,-.023),
                (.224,.359,-.023,.225,.345,-.050)]:
            skull.polygon(GOLD,(side*x0,y0,z0),(side*x1,y1,z1),
                          (side*x1,y1+.005,z1),(side*x0,y0+.005,z0))
        # The helix is a swept rim around the recessed concha, rather than a block on either side.
        ear_outline=[(.388,.006),(.375,-.023),(.341,-.039),(.277,-.026),
                     (.246,-.001),(.250,.020),(.284,.039),(.338,.042),(.370,.031)]
        ear_width = (.208,.218,.228,.221,.199,.201,.218,.230,.222)
        ear_edge=[(side*x,y,z) for x,(y,z) in zip(ear_width,ear_outline)]
        bowl=[(side*.216,.318+(y-.318)*.70,.005+(z-.005)*.59) for y,z in ear_outline]
        for i in range(len(ear_edge)):
            j=(i+1)%len(ear_edge)
            y,z=ear_outline[i]; yj,zj=ear_outline[j]
            skull.polygon('d68c5c',(side*.181,y,z),(side*.181,yj,zj),ear_edge[j],ear_edge[i])
            skull.polygon('f5ac72',ear_edge[i],ear_edge[j],bowl[j],bowl[i])
            skull.polygon('cb865e',bowl[i],bowl[j],(side*.202,.316,.005))
        skull.polygon('f1ab78',(side*.226,.346,.019),(side*.222,.322,.006),
                      (side*.220,.293,.005),(side*.215,.310,.017))
        skull.polygon('e8a473',(side*.216,.308,.031),(side*.224,.322,.028),(side*.221,.318,.012))
    skull.stripe('ffd18b',.005,(-.024,.349,.234),(.024,.349,.234))
    # Carry the throat texture under the chin and sweep the nape back into
    # the skull. The bottom section stays inside the shirt through head turns.
    neck_rows = [
        # height, half-width, front and back depth, portrait scanline
        (-.072, .071, .052, -.078, 797),
        (.012, .103, .068, -.121, 786),
        (.061, .114, .074, -.125, 771),
        (.104, .109, .088, -.117, 751),
        (.164, .119, .101, -.138, 731),
        (.241, .116, .077, -.168, 720),
        (.292, .091, .044, -.171, 720),
    ]
    neck_sections = []
    for y, width, front, back, scanline in neck_rows:
        section = []
        for i in range(16):
            angle = i * math.tau / 16
            side, forward = math.sin(angle), math.cos(angle)
            z = (front + back + (front - back) * forward) / 2
            # The throat runs from the forward edge of the collar to the
            # underside of the chin. Keep beard pixels off the nape.
            u = 628 + (133 if forward >= 0 else 110) * side
            v = scanline + max(0, -forward) * (765 - scanline)
            section.append(((width * side, y, z), (u / PORTRAIT_SIZE, v / PORTRAIT_SIZE)))
        neck_sections.append(section)
    for row, (lower, upper) in enumerate(zip(neck_sections, neck_sections[1:])):
        for i in range(len(lower)):
            j = (i + 1) % len(lower)
            points, texcoords = zip(lower[i], lower[j], upper[j], upper[i])
            # The face texture contains the beard's shadow, but its neck
            # highlight needs to fall off toward the underside of the jaw.
            light = round(178 - 4 * row + 10 * math.cos((i+.5)*math.tau/16))
            face.polygon(f'{light:02x}' * 3, *points, uv=texcoords)
    for surface in (skull, painted, face):
        surface.positions = [(x*.96, -.032+(y-.05)*.92, .012+z*.96) for x,y,z in surface.positions]
    return skull, painted, face


def cuban_cigar():
    """A tapered tobacco wrapper, oxblood and gold band, and lit ash cap."""
    shape = Shape()
    bite, tip = np.array(CIGAR_BITE), np.array(CIGAR_EMBER)
    axis = (tip - bite) / np.linalg.norm(tip - bite)
    side = np.cross((0, 1, 0), axis)
    side /= np.linalg.norm(side)
    up = np.cross(axis, side)
    spokes = [side * math.cos(i*math.tau/8) + up * math.sin(i*math.tau/8) for i in range(8)]
    # Each row is the end of one coloured section along the cigar.
    sections = [
        (0, .011, '593025'), (.10, .018, '67392b'), (.34, .023, '875037'),
        (.36, .0245, 'f7c35f'), (.40, .025, 'ac2429'), (.44, .025, 'f3d083'),
        (.49, .025, '972730'), (.51, .0245, 'f7c35f'), (.87, .023, '80442f'),
        (.92, .023, '432d25'), (.96, .022, 'c4a68c'), (1, .020, 'ff6226'),
    ]
    previous = []
    for fraction, radius, color in sections:
        ring = [tuple(bite + (tip-bite)*fraction + spoke*radius) for spoke in spokes]
        for i in range(len(previous)):
            j = (i+1) % len(ring)
            shape.polygon(color, previous[i], previous[j], ring[j], ring[i])
        previous = ring
    for i, color in enumerate(('ff9331', 'ffbf64', 'ff7630', 'cc4b27') * 2):
        shape.polygon(color, previous[i], previous[(i+1) % len(previous)], tuple(tip))
    return shape


def add_cigar_markers(model):
    children = model.doc['nodes'][model.nodes['Head']].setdefault('children', [])
    for name, point in [('CigarEmber', CIGAR_EMBER), ('CigarSmokeScale', CIGAR_BITE)]:
        children.append(len(model.doc['nodes']))
        model.doc['nodes'].append(dict(name=name, translation=list(point)))


def build_body(model):
    waist = Shape()
    waist.rings(PANTS, [(-.078,.183,.118,0,0), (.007,.154,.102,0,0), (.044,.129,.087,0,0)])
    model.mesh('Hips', waist)

    torso = Shape()
    # The shirt follows the ribcage into the waist. Its crew neck sits against the neck on all sides.
    torso_sections = []
    for y, width, depth, offset, cleft in [
        (-.059,.198,.14,0,.0), (.048,.185,.137,0,.0), (.15,.198,.145,0,.0),
        (.26,.248,.157,.001,.005), (.32,.278,.171,.006,.015),
        (.374,.292,.189,.009,.019), (.434,.301,.162,0,.011),
        (.475,.263,.145,-.010,.003), (.508,.191,.131,-.011,0),
        (.528,.145,.112,-.010,0), (.536,.126,.104,-.010,0),
        (.539,.115,.098,-.010,0)
    ]:
        section = []
        for i in range(16):
            angle = i*math.tau/16
            x = width*math.sin(angle)
            z = depth*math.cos(angle)+offset
            if math.cos(angle)>0:
                z -= cleft*max(0,1-abs(x)/.12)
            # Lower at the hollow of the throat, higher over the trapezius.
            collar_rise = max(0, y-.434) * (.20-.21*math.cos(angle))
            section.append((x,y+collar_rise,z))
        torso_sections.append(section)
    torso.loft([SHIRT]*16,torso_sections[:-2])
    torso.loft([HEM]*16,torso_sections[-3:])
    torso.rings(HEM, [(-.060,.200,.143,0,0), (-.038,.198,.146,0,0)], 10)
    model.mesh('Jacket', torso)
    model.mesh('Head', *head(), cuban_cigar())

    for side, label in [(-1, 'R'), (1, 'L')]:
        arm = Shape()
        arm.rings(SKIN, [(-.26,.077,.074,.003,side*.045), (-.207,.09,.084,.008,side*.049),
                         (-.146,.103,.093,.009,side*.045), (-.077,.091,.089,0,side*.033)])
        arm.rings(SHIRT, [(-.132,.103,.099,.002,side*.041), (-.052,.117,.112,0,side*.029),
                          (.027,.105,.103,0,side*.010), (.056,.075,.079,0,0)])
        arm.rings(HEM, [(-.139,.104,.099,.002,side*.041), (-.126,.105,.101,.002,side*.041)])
        if label == 'R':
            # Wrap the net motif over the faceted bicep. Sample the same
            # octagon as the skin so no strokes float off the arm in profile.
            def ink_point(u,v):
                y=-.145-.088*v
                rows=[(-.26,.077,.074,.003,.045),(-.207,.09,.084,.008,.049),(-.146,.103,.093,.009,.045),(-.077,.091,.089,0,.033)]
                rx,rz,cz,cx=(np.interp(y,[r[0] for r in rows],[r[k] for r in rows]) for k in range(1,5))
                theta=math.radians(-10+u*111+(v-.5)*17)
                edge=theta/(math.tau/8)-.5
                a=(math.floor(edge)+.5)*math.tau/8
                f=edge-math.floor(edge)
                dx=(1-f)*math.sin(a)+f*math.sin(a+math.tau/8)
                dz=(1-f)*math.cos(a)+f*math.cos(a+math.tau/8)
                return side*(cx+dx*(rx+.0018)),y,cz+dz*(rz+.0018)
            for direction in (-1,1):
                for start in np.linspace(-.8,1.8,11):
                    for row in range(8):
                        v0,v1=row/8,(row+1)/8
                        u0,u1=start+direction*v0*.52,start+direction*v1*.52
                        if not (0<u0<1 and 0<u1<1): continue
                        w=.012
                        arm.polygon('70573d',ink_point(u0-w,v0),ink_point(u0+w,v0),
                                    ink_point(u1+w,v1),ink_point(u1-w,v1))
        model.mesh('Shoulder'+label, arm)

        forearm = Shape()
        forearm.rings(SKIN, [(-.235,.055,.060,.032,0), (-.174,.066,.07,.024,side*.004),
                             (-.083,.084,.078,.016,side*.009), (-.03,.084,.078,.008,side*.005),
                             (.035,.074,.074,0,0)])
        if label == 'R':
            forearm.rings('474047', [(-.222,.060,.064,.031,0), (-.19,.066,.069,.027,0)])
            forearm.disc(SILVER, -.017, -.204, .098, .029)
            forearm.disc('e6d8ad', -.017, -.204, .100, .020)
            forearm.stripe('544b49', .0035, (-.017,-.204,.102), (-.007,-.194,.102))
            forearm.polygon('665447', (.020,-.178,.094), (.037,-.138,.099), (.040,-.116,.099),
                            (.033,-.099,.099), (.014,-.078,.101), (.027,-.105,.101),
                            (.028,-.129,.100))
        # Compact palm and curled fingers share the existing grip joint. Stagger
        # the knuckles so the fingertip pose and steering wheel read in profile.
        forearm.rings(SKIN, [(-.300,.054,.046,.065,0),(-.279,.069,.056,.059,0),
                             (-.248,.065,.058,.047,0),(-.218,.053,.054,.032,0)])
        for digit, length in enumerate((.051,.058,.054,.043)):
            x=side*(digit-1.5)*.029
            forearm.rings('e6a36f', [(-.28-length,.012,.022,.087,x*.90),
                                    (-.278-length*.62,.016,.027,.085,x),
                                    (-.282,.017,.029,.071,x)],6)
        forearm.rings('dfa175', [(-.303,.020,.024,.099,-side*.038),(-.284,.029,.032,.094,-side*.050),
                                (-.249,.028,.033,.068,-side*.047)],6)
        model.mesh('Elbow'+label, forearm)

        thigh = Shape()
        thigh.rings(PANTS, [(-.296,.081,.084,0,0), (-.18,.095,.099,-.006,0), (-.09,.105,.109,.0,0), (.011,.097,.107,0,0)])
        thigh.stripe('795046',.005,(side*.055,-.045,.088),(side*.079,-.110,.067))
        model.mesh('Hip'+label, thigh)
        calf = Shape()
        calf.rings(PANTS, [(-.286,.079,.081,-.004,0), (-.194,.069,.078,-.014,0),
                          (-.075,.088,.091,-.012,0), (.017,.082,.085,.002,0)])
        calf.rings(SHOES, [(-.38,.093,.15,.056,0), (-.356,.101,.155,.056,0),
                          (-.325,.096,.15,.05,0), (-.28,.076,.108,.002,0), (-.25,.07,.073,0,0)])
        calf.rings('51453e', [(-.38,.093,.151,.056,0), (-.367,.099,.155,.056,0)])
        model.mesh('Knee'+label, calf)


def build_character():
    model = Model()
    build_body(model)
    geometry = copy.deepcopy(model)
    # Match the fingertip diamond from the reference while the player idles.
    composure = {
        'Jacket': [(-1,-5,0),(-2,-6,-1),(-3,-5,-1),(-2,-4,0),(-1,-5,0)],
        'Head': [(-3,5,0),(-3,3,1),(-4,5,1),(-2,7,0),(-3,5,0)],
        'ShoulderR': [(-22,3,9),(-23,3,9),(-24,3,9),(-23,3,9),(-22,3,9)],
        'ShoulderL': [(-22,-3,-9),(-23,-3,-9),(-24,-3,-9),(-23,-3,-9),(-22,-3,-9)],
        'ElbowR': [(-12,3,37),(-12,3,37),(-14,3,37),(-12,3,37),(-12,3,37)],
        'ElbowL': [(-12,-3,-37),(-12,-3,-37),(-14,-3,-37),(-12,-3,-37),(-12,-3,-37)],
    }
    idle = model.clip('idle', [0, 20, 40, 60, 80], composure)
    # Raise both fists into a compact kickboxing guard before the salute.
    guard = (-36,0,-23), (-43,0,22), (-113,0,5), (-104,0,-10)
    victory = {
        'Hips': [Z,(3,3,-2),(-2,-3,1),(-1,-4,2),(-2,-3,1)],
        'KneeR': [Z,(10,0,0),(3,0,0),(2,0,0),(3,0,0)],
        'Jacket': [Z, (9,-8,0), (-5,9,5), (-8,8,5), (-5,9,5)],
        'Head': [Z, (8,6,0), (-6,1,-6), (-9,-5,-3), (-6,1,-6)],
        'ShoulderR': [Z, guard[0], (-22,0,-110), (-29,0,-126), (-22,0,-110)],
        'ShoulderL': [Z, guard[1], (-19,0,24), (-15,0,22), (-19,0,24)],
        'ElbowR': [Z, guard[2], (-40,0,4), (-30,0,5), (-40,0,4)],
        'ElbowL': [Z, guard[3], (-85,0,0), (-75,0,0), (-85,0,0)],
    }
    win = model.clip('win', [0, 6, 12, 21, 33, 43], {k: v+[Z] for k,v in victory.items()})
    # Triangle: tip the sunglasses, hold eye contact, and lower the hand.
    taunt = model.clip('taunt', [0, 6, 13, 21, 31, 39], {
        'Jacket': [Z, (1,3,-1), (6,4,-4), (5,7,-4), (2,2,-1), Z],
        'Head': [Z, (-3,0,0), (10,-7,4), (-3,-3,2), (-1,3,0), Z],
        'ShoulderR': [Z, (-60,-8,-18), (-97,1,-1), (-108,3,2), (-42,-5,-15), Z],
        'ElbowR': [Z, (-52,0,-12), (-83,-1,13), (-77,1,11), (-48,0,-15), Z],
    })
    model.doc['animations'].extend(ground_clips(model, idle, win, taunt))
    for clip in on_foot_groups(model, composure):
        model.doc['animations'].append(clip)
    add_group_clips(model.doc, model.data, model.accessor)
    add_cigar_markers(model)
    model.write(BASE)

    # Animation indices and hold frames follow the podium VM's existing scripts.
    podium = geometry
    podium.doc['buffers'] = [model.doc['buffers'][0]]
    podium.data.clear()
    grip = podium.nodes['CrateGrip']
    podium.doc['nodes'][podium.nodes['Jacket']]['children'].remove(grip)
    podium.doc['nodes'].pop()
    add_cigar_markers(podium)
    salute = podium.clip('Guard and salute', [0, 4, 9, 16, 24, 31], {
        name: [keys[0], keys[1], keys[2], keys[3], keys[2], keys[2]] for name, keys in victory.items()
    })
    podium_idle = podium.clip('Podium idle', [0, 8, 16, 24, 31], composure)
    podium.doc['animations'].extend([salute, podium_shrug(podium), podium_idle])
    podium.write(PODIUM)


def on_foot_groups(model, composure):
    """Top G's on-foot animations at the original Cortex group frame counts."""
    def group(number, frames, keys, rotations):
        clip = model.clip(f'group{number}_part0', keys, rotations)
        clip['extras'] = {'frames': frames}
        return clip

    clips = []
    # Idle (32-frame loop): the fingertip composure, chin up, shoulders rolling.
    idle = {name: keys for name, keys in composure.items()}
    idle['Head'] = [(-8,-4,0), (-11,0,2), (-8,4,0), (-11,0,-2), (-8,-4,0)]
    idle['Jacket'] = [(-4,-3,2), (-5,0,0), (-4,3,-2), (-5,0,0), (-4,-3,2)]
    for number in (1, 9):
        clips.append(group(number, 32, [0, 8, 16, 24, 31], idle))
    # Run (22-frame loop): an upright strut, elbows wide, shoulders swinging.
    run = {'Jacket': [(3,-12,4), (5,0,0), (3,12,-4), (5,0,0), (3,-12,4)],
           'Head': [(-10,8,-2), (-12,0,0), (-10,-8,2), (-12,0,0), (-10,8,-2)]}
    for side, i in (('R', 0), ('L', 1)):
        s = 1 if side == 'L' else -1
        def stride(angles, roll=0):
            return [(angles[(k + 2*i) % 4], 0, roll) for k in range(5)]
        run['Hip'+side] = stride([-40, 0, 33, -6])
        run['Knee'+side] = stride([12, 8, 56, 72])
        run['Shoulder'+side] = stride([30, 0, -34, 0], s*18)
        run['Elbow'+side] = stride([-70, -82, -92, -78])
    clips.append(group(2, 22, [0, 5.5, 11, 16.5, 21], run))
    # Hit (26 frames): rocked back on his heels, a hard head shake, then up into a guard.
    clips.append(group(0, 26, [0, 3, 7, 11, 15, 19, 25], {
        'Jacket': [Z, (-34,10,-10), (-20,-6,8), (-8,0,0), (4,0,0), (2,0,0), Z],
        'Head': [Z, (-30,-14,12), (-6,22,-6), (-4,-22,6), (-2,14,0), (-12,0,0), (-8,0,0)],
        'ShoulderR': [Z, (-60,0,-70), (-40,0,-40), (-70,0,-20), (-96,0,-12), (-96,0,-12), Z],
        'ShoulderL': [Z, (-56,0,66), (-36,0,40), (-70,0,20), (-96,0,12), (-96,0,12), Z],
        'ElbowR': [Z, (-20,0,0), (-40,0,0), (-110,0,0), (-128,0,0), (-128,0,0), Z],
        'ElbowL': [Z, (-20,0,0), (-40,0,0), (-110,0,0), (-128,0,0), (-128,0,0), Z],
        'HipR': [Z, (-24,0,0), (-10,0,0), (-6,0,0), Z, Z, Z],
        'KneeR': [Z, (30,0,0), (14,0,0), (8,0,0), Z, Z, Z],
        'lift': [0, -.04, -.02, 0, 0, 0, 0],
    }))
    # Lose (21 frames, then held): staggers, sinks to a crouch with both hands on his head.
    hold = {'Jacket': (26,0,0), 'Head': (20,0,0), 'ShoulderR': (-150,0,-30), 'ShoulderL': (-150,0,30),
            'ElbowR': (-118,0,0), 'ElbowL': (-118,0,0), 'HipR': (-70,0,-6), 'HipL': (-64,0,6),
            'KneeR': (110,0,0), 'KneeL': (104,0,0)}
    clips.append(group(11, 21, [0, 6, 12, 20, 90], {
        'Jacket': [Z, (-14,0,0), (10,0,0), hold['Jacket'], hold['Jacket']],
        'Head': [Z, (-20,10,0), (6,-10,0), hold['Head'], hold['Head']],
        'ShoulderR': [Z, (-60,0,-50), (-130,0,-36), hold['ShoulderR'], hold['ShoulderR']],
        'ShoulderL': [Z, (-60,0,50), (-130,0,36), hold['ShoulderL'], hold['ShoulderL']],
        'ElbowR': [Z, (-30,0,0), (-100,0,0), hold['ElbowR'], hold['ElbowR']],
        'ElbowL': [Z, (-30,0,0), (-100,0,0), hold['ElbowL'], hold['ElbowL']],
        'HipR': [Z, (-8,0,0), (-40,0,-4), hold['HipR'], hold['HipR']],
        'HipL': [Z, (-4,0,0), (-36,0,4), hold['HipL'], hold['HipL']],
        'KneeR': [Z, (10,0,0), (70,0,0), hold['KneeR'], hold['KneeR']],
        'KneeL': [Z, (8,0,0), (64,0,0), hold['KneeL'], hold['KneeL']],
        'lift': [0, -.02, -.2, -.33, -.33],
    }))
    return clips


def build_hud():
    subprocess.run([
        'magick', str(PORTRAIT), '-crop', '570x735+340+20', '+repage',
        '-filter', 'Lanczos', '-resize', '52x25!', '-channel', 'A', '-threshold', '50%',
        '+channel', '-background', 'none', '-gravity', 'North', '-extent', '64x32',
        '+dither', '-colors', '248', '-channel', 'RGB', '-fx', 'round(u*31)/31', '+channel',
        '-strip', '-define', 'png:exclude-chunk=time,date', str(ASSETS / 'hud/top-g-ps1.png'),
    ], check=True)


COPPER = 'cf8354'
COPPER_EDGE = 'f0ad73'
CARBON = '302930'


def kart_body():
    car = Shape()

    def deck(sections, color=COPPER):
        def section(z, width, low, high):
            return [(-width*.84,low,z), (width*.84,low,z), (width,low+18,z),
                    (width*.82,high,z), (-width*.82,high,z), (-width,low+18,z)]
        car.loft([CARBON, '704837', color, color, color, '704837'],
                 [section(*s) for s in sections])

    # Keep the short, wide footprint of the disc's hover kart.
    deck([(-254,142,-39,13),(-200,190,-53,72),(-90,192,-51,60),(33,183,-51,58),
          (139,190,-48,63),(218,157,-36,49),(229,142,-22,29)], '935539')
    deck([(40,128,44,87),(98,165,43,118),(155,185,38,104),(209,159,35,88),(222,140,31,70)])
    deck([(-249,137,22,58),(-222,181,38,103),(-162,182,45,105),(-100,143,49,87)])
    car.polygon(CARBON, (-108,63,41),(108,63,41),(130,65,-107),(-130,65,-107))
    car.polygon('19171d', (-80,69,-81),(80,69,-81),(68,127,-112),(-68,127,-112))

    # Horseshoe grille and the horizontal four-block lights read from the
    # game's high follow camera as well as from the front.
    grille = [(-48,31), (48,31), (53,48), (49,77), (37,90),
              (21,96), (-21,96), (-37,90), (-49,77), (-53,48)]
    def grille_point(x, y, offset=0):
        return x, y, 232 - .27*(y-32) + offset
    car.polygon(COPPER_EDGE, *(grille_point(x,y) for x,y in grille))
    car.polygon('19171a', *(grille_point(x*.85, 60+(y-60)*.84, 1.4) for x,y in grille))
    car.disc('b54333', 0, 90, 218, 6)
    car.polygon('2a2329', (-146,-18,230),(146,-18,230),(150,-33,225),(-150,-33,225))

    for side in (-1, 1):
        def panel(color, points):
            corners = [(side*x,y,z) for x,y,z in points]
            car.polygon(color, *corners if side > 0 else corners[::-1])

        panel('35272b', [(60,67,222),(145,67,212),(154,81,210),(67,84,219)])
        for i in range(4):
            x, z = 72+18*i, 222-2.15*i
            panel('fff2cb', [(x,73,z),(x+13,72,z-1.9),(x+14,80,z-2),(x+1,81,z)])

        panel(COPPER, [(110,54,103),(176,37,121),(191,52,69),(192,79,-111),
                       (166,104,-149),(119,86,-96),(108,66,45)])
        panel('49312d', [(189,38,74),(192,-14,92),(195,-14,-149),(188,54,-156),(183,83,-105)])
        # The side intake has the Chiron's open C picked out in lighter copper.
        trim = [(68,55),(78,7),(72,-56),(54,-100),(28,-121),(6,-114),(-10,-78),(-10,40)]
        for (y0,z0),(y1,z1) in zip(trim,trim[1:]):
            dy,dz = y1-y0,z1-z0
            norm = math.hypot(dy,dz)
            off_y,off_z = -dz*5/norm,dy*5/norm
            panel(COPPER_EDGE, [(197,y0-off_y,z0-off_z),(197,y1-off_y,z1-off_z),
                                (197,y1+off_y,z1+off_z),(197,y0+off_y,z0+off_z)])

        for z in (139,-154):
            def wheel_ring(x, r):
                ring = [(side*x, 19+r*math.cos(a), z+r*math.sin(a))
                        for a in (i*math.tau/10 for i in range(10))]
                return ring if side > 0 else ring[::-1]
            car.loft([CARBON]*10, [wheel_ring(x,r) for x,r in ((144,49),(152,63),(194,64),(211,49))])
            car.polygon('635452', *wheel_ring(212, 31))
            car.polygon('29252b', *wheel_ring(213, 23))
            car.polygon(COPPER, *wheel_ring(214, 10))

        panel(CARBON, [(88,83,-187),(102,82,-227),(125,140,-242),(112,140,-212)])

    # Fixed rear wing and one red strip across the tail between the vents.
    deck([(-263,174,135,149),(-227,194,134,147),(-204,181,132,142)], '5a3b31')
    car.polygon('d95244', (148,61,-251),(-148,61,-251),(-140,72,-250),(140,72,-250))
    car.polygon('1d181d', (53,2,-256),(-53,2,-256),(-47,30,-256),(47,30,-256))
    car.polygon('715048', (24,8,-258),(-24,8,-258),(-22,22,-258),(22,22,-258))
    # Low steering rim. It sits in the existing hand poses' space.
    for i in range(10):
        a,b = i*math.tau/10,(i+1)*math.tau/10
        def wheel_point(angle, radius):
            return math.cos(angle)*radius, 115+math.sin(angle)*radius*.75, 53-math.sin(angle)*radius*.5
        car.polygon(CARBON, wheel_point(a,36),wheel_point(b,36),wheel_point(b,27),wheel_point(a,27))
    car.stripe(COPPER, 7, (-27,115,53),(27,115,53))
    return car


def paint_variants():
    polished = (.45,-.09,-.38)
    dark = (.12,-.20,-.26)
    saddle = {2: dark, 3: dark, 5: polished}
    for number in (9102, 9103, 9108, 9113):
        # Trim on the pogo hardware, saddle and foot gear. Leave the bear's
        # face and the Melt variant's frozen meshes on the disc palettes.
        tint_equipment(number, saddle)
    tint_equipment(9106, {6: (.48,.01,-.29)}, lambda p: np.clip((p[:,1]+100)/230, 0, 1))
    # Warm accent on the dragon's back while keeping its green body and face.
    tint_equipment(9107, {2: (.26,-.10,-.23)},
                   lambda p: np.clip((p[:,1]-175)/200,0,1) * np.clip((65-p[:,2])/143,0,1))
    tint_equipment(9109, {0: (.17,-.07,-.16), 7: dark, 8: polished})
    tint_barrel_bands(9110, 'Copper-banded barrel', (.28,-.10,-.29))
    tint_equipment(9111, {1: dark, 5: polished})


if __name__ == '__main__':
    build_character()
    build_hud()
    reference = body_vertices()
    for i, donor in enumerate(DONORS, BASE + 1):
        build(donor, i, reference, base_model=BASE)
    build(922, PODIUM + 1, reference, base_model=BASE)
    replace_kart(9105, kart_body(), 'Copper and carbon')
    paint_variants()
