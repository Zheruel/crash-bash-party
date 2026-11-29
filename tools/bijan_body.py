"""Fit the segmented game rig to the front and rear drawings of Bijan's green outfit."""

import math
import subprocess
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from custom_character_assets import Shape

ART = Path(__file__).resolve().parents[1] / 'designs/bijan-bowen/concept.png'
UNIT = .00265  # sketch pixels to ground rig units
GROUND = 678
# Each row traces the garment at one height in the 1254 x 706 turnaround.
# Front centre, front half-width, centre height, edge height, rear centre,
# rear half-width, rear height, positive depth, negative depth.
TORSO = [
    (241,62,233,208,1000,58,207,.106,-.105),
    (241,78,244,214,1002,74,220,.141,-.131),
    (241,105,250,224,1004,93,230,.170,-.151),
    (241,112,277,248,1005,97,253,.211,-.178),
    (241,109,310,282,1007,98,282,.260,-.198),
    (241,109,337,314,1009,101,308,.307,-.221),
    (241,125,364,345,1010,109,337,.347,-.236),
    (241,135,398,369,1013,119,366,.374,-.246),
    (241,132,421,392,1016,123,389,.368,-.243),
    (241,129,443,413,1018,127,405,.348,-.233),
    (241,138,449,418,1019,127,412,.354,-.232),
    (241,143,478,440,1019,130,439,.322,-.216),
    (241,134,480,441,1019,125,440,.302,-.210),
]
# Sleeve and jeans sections. Source centres follow the arm and leg angles
# in the illustration. Geometry centres follow the live game's joint axes.
SLEEVE = [
    (346,8,225,225,1074,9,219,.038,-.044),
    (350,24,236,235,1085,23,233,.082,-.096),
    (359,28,251,248,1094,29,245,.113,-.122),
    (369,28,269,266,1102,31,265,.123,-.125),
    (375,27,288,289,1112,32,284,.119,-.118),
    (381,26,306,309,1120,33,305,.105,-.099),
    (387,25,318,318,1125,31,314,.101,-.102),
]
FOREARM = [
    (391,23,301,301,1125,24,297,.097,-.095),
    (397,28,314,314,1132,29,311,.109,-.111),
    (405,32,333,334,1144,35,330,.121,-.122),
    (413,35,353,353,1156,39,348,.119,-.117),
    (419,33,369,365,1167,34,365,.100,-.100),
    (422,28,372,371,1173,29,372,.088,-.085),
    (425,27,390,388,1182,27,390,.081,-.079),
]
THIGH = [
    (307,59,443,443,1066,54,442,.141,-.155),
    (311,67,463,464,1072,62,461,.161,-.173),
    (312,68,481,481,1073,60,477,.178,-.183),
    (315,60,504,506,1071,59,499,.161,-.170),
    (316,49,530,530,1066,53,523,.140,-.148),
    (318,43,551,549,1064,46,545,.129,-.132),
    (319,42,562,560,1062,43,557,.119,-.123),
]
SHIN = [
    (318,42,538,540,1061,43,541,.121,-.124),
    (320,48,557,557,1064,50,558,.149,-.138),
    (322,49,573,571,1067,53,575,.148,-.156),
    (324,45,593,591,1067,47,592,.130,-.145),
    (325,41,613,612,1066,45,612,.110,-.129),
    (325,42,620,616,1065,43,624,.108,-.119),
    (326,37,635,626,1064,40,638,.100,-.115),
]
SNEAKER = [
    (327,27,622,621,1065,28,623,.090,-.094),
    (329,34,630,627,1067,38,633,.122,-.109),
    (332,40,639,633,1072,43,640,.164,-.112),
    (336,43,649,643,1077,46,647,.202,-.116),
    (339,46,658,654,1080,49,655,.220,-.117),
    (339,47,672,668,1081,50,670,.222,-.118),
    (339,43,677,673,1081,48,674,.214,-.112),
]
# Patches occupy the lower half of the shared 1024-square atlas.
PATCHES = {
    'torso': (0,0,560,320,TORSO), 'sleeve': (560,0,226,182,SLEEVE),
    'forearm': (786,0,238,182,FOREARM), 'thigh': (560,182,300,210,THIGH),
    'shin': (0,320,360,192,SHIN), 'shoe': (360,393,300,119,SNEAKER),
    'pelvis': (660,393,260,119,[
        (241,106,465,445,1016,106,440,.153,-.145),
        (241,123,478,452,1018,119,450,.171,-.158),
        (241,116,492,465,1018,115,466,.170,-.168),
        (241,90,508,487,1018,100,481,.142,-.143),
        (241,60,516,492,1018,60,498,.104,-.095),
    ]),
}


def paint_outfit(head_texture, output):
    """Bake continuous cylindrical garment maps from the two painted views."""
    def read(path, width, height):
        raw = subprocess.check_output(['magick', str(path), '-resize', f'{width}x{height}!',
                                       '-depth','8','rgb:-'])
        return np.frombuffer(raw, np.uint8).reshape(height,width,3)

    art = read(ART,1254,706)
    atlas = np.zeros((1024,1024,3),np.uint8)
    atlas[:512] = read(head_texture,1024,1024)[:512]
    for name,(x,y,w,h,rows) in PATCHES.items():
        angles = np.linspace(-math.pi,math.pi,w)[None,:]
        lateral = np.sin(angles)
        forward = np.cos(angles)
        # The two views meet at the side seams where the arms meet the body.
        mix = np.clip((forward+.35)/.70,0,1)
        table = np.asarray(rows)
        heights = np.linspace(0,len(rows)-1,h)
        cx,rx,centre,edge,bx,br,by,_,_ = [
            np.interp(heights,np.arange(len(rows)),column)[:,None] for column in table.T]
        # Keep samples just inside the outline. The trim and side panels share
        # the underlying fabric colour even when the next pixel is background.
        fx = np.rint(cx + lateral*(rx-3)).astype(int)
        fy = np.rint(centre + (edge-centre)*abs(lateral)**1.6).astype(int)
        rear_x = np.rint(bx - lateral*(br-4)).astype(int)
        rear_y = np.rint(by + np.zeros_like(lateral)).astype(int)
        front = art[fy,fx].astype(float)
        rear = art[rear_y,rear_x].astype(float)
        if name in ('torso','sleeve','forearm','pelvis'):
            # Extend the yarn across the hidden shoulder and collar margins.
            # Those pixels belong to the face or the backdrop in the turnaround.
            for paint in (front,rear):
                for line in paint:
                    yarn = (line[:,1] > line[:,0]*1.14) & (line[:,1] > line[:,2]*1.45)
                    fabric = line[:,2] > line[:,1]*1.04 if name=='pelvis' else yarn
                    valid = np.flatnonzero(fabric)
                    if len(valid):
                        for channel in range(3):
                            line[:,channel] = np.interp(np.arange(w),valid,line[valid,channel])
                    else:
                        line[:] = (43,48,61) if name=='pelvis' else (38,90,24)
        paint = front*mix[:,:,None] + rear*(1-mix[:,:,None])
        if name in ('torso','sleeve','forearm'):
            # Keep the illustrated stitch highlights in the studio photo's
            # cooler emerald colour, which stays readable against green arenas.
            paint *= [.78,.87,1.30]
            paint += [1,3,6]
        atlas[512+y:512+y+h,x:x+w] = np.uint8(np.clip(paint,0,255))
    # The last unused patch is the back of his relaxed hand. Bleed the skin
    # beyond its outline to keep green cuffs and the background off the mesh.
    hand = art[381:479,391:469].copy()
    red,green,blue = hand.astype(float).transpose(2,0,1)
    skin = (red>green*1.2) & (green>blue*1.08)
    nearest = distance_transform_edt(~skin,return_distances=False,return_indices=True)
    atlas[905:1003,932:1010] = hand[tuple(nearest)]
    output.write_bytes(b'P6\n1024 1024\n255\n' + atlas.tobytes())


def garment(name, joint_y, centre_x=0, sign=1, drift=0):
    """Build cross sections on the bone, mapping every ring to its painted row."""
    x,y,w,h,rows = PATCHES[name]
    shape = Shape()
    count = 24 if name=='torso' else 12
    rings = []
    for k,(cx,radius,front_y,edge_y,bx,br,by,front,back) in enumerate(rows):
        row=[]
        for i in range(count+1):
            a=(i/count*2-1)*math.pi
            lateral,forward=math.sin(a),math.cos(a)
            depth = (front+back)/2+(front-back)*forward/2
            edge = abs(lateral)**1.6
            py = front_y+(edge_y-front_y)*edge
            # Shape the side wall of the belly and tailor the hem up at the back.
            if name=='torso':
                py -= max(0,-forward)*(front_y-by)
            # Fit the illustrated clothes to the studio reference. The cable
            # knit hangs almost straight below his chest. Keep the shoulder
            # line, bringing in the flared hem and the exaggerated side view
            # of the early character concept.
            half_width = radius*UNIT
            if name=='torso':
                waist = np.clip((front_y-270)/125,0,1)
                half_width *= 1-.115*waist
                depth *= 1-(.27 if depth>0 else .11)*waist
            elif name in ('pelvis','thigh','shin'):
                half_width *= .94
                depth *= .94
            px=(half_width*lateral + centre_x + drift*k/(len(rows)-1))*sign
            uv=((x+1+(w-2)*i/count)/1024,
                (512+y+1+(h-2)*k/(len(rows)-1))/1024)
            row.append(((px,(GROUND-py)*UNIT-joint_y,depth),uv))
        rings.append(row)
    for upper,lower in zip(rings,rings[1:]):
        for i in range(count):
            pts,uv=zip(upper[i],lower[i],lower[i+1],upper[i+1])
            shape.polygon('ffffff',*pts,uv=uv)
    for ring in (rings[0],rings[-1]):
        pts,uv=zip(*ring[:-1])
        shape.polygon('ffffff',*pts,uv=uv)
    return shape


def open_hand(side):
    """Palm, slightly curled fingers and opposing thumb below the ribbed cuff."""
    hand=Shape()
    # Coordinates trace the relaxed, C-shaped silhouette in the front view.
    # The fingers curl in two different planes, overlapping from the front
    # and separating in profile as the forearm turns.
    def section(y,x,half_width,half_depth,z):
        return ((GROUND-y)*UNIT-.914, half_width*UNIT, half_depth*UNIT,
                z*UNIT, side*((x-425)*UNIT+.021))
    def digit(rows):
        hand.rings('ffffff',[section(*r) for r in reversed(rows)],8)
    digit([(380,425,17,17,1),(390,427,20,20,3),(401,431,22,23,5),
           (412,435,22,25,8),(423,441,17,23,10),(429,445,11,20,10)])
    # The thumb leaves the base of the palm and bends in toward the fingers.
    digit([(402,420,11,13,15),(410,415,12,12,19),(421,406,10,10,22),
           (433,402,9,9,22),(437,403,6,7,21)])
    for k in range(4):
        reach=(1,.98,.88,.75)[k]
        depth=25-k*10
        digit([(416,443-k*.6,11,6.5,depth),(426,450-k*.8,11.5,6.5,depth+1),
               (426+23*reach,446-k*.9,9.5,6,depth+1),
               (426+38*reach,436-k,9,5.5,depth+3),
               (426+44*reach,429-k,6,4.5,depth+5)])
    for i,(x,y,z) in enumerate(hand.positions):
        px = 425+(side*x-.021)/UNIT
        py = GROUND-(y+.914)/UNIT
        hand.uvs.append(((932+np.clip(px-391,1,76))/1024,
                         (905+np.clip(py-381,1,96))/1024))
        shade=.80+.20*max(hand.normals[i][2],0)
        hand.colors[i]=(shade,shade,shade)
    return hand


def shoe_sole(side):
    sole=Shape()
    # The dark tread sits just below the painted off-white foxing. Carry the
    # toe forward and leave the heel narrower than the ball of the foot.
    outline=[(-.090,-.107),(.087,-.107),(.107,-.07),(.118,.100),(.103,.174),
             (.069,.210),(-.058,.214),(-.104,.179),(-.118,.102),(-.105,-.066)]
    low=[(side*(.035+x),-.380,z) for x,z in outline]
    high=[(x,-.369,z) for x,_,z in low]
    sole.polygon('484443',*low)
    for i,a in enumerate(low):
        j=(i+1)%len(low)
        sole.polygon('a6a098',a,low[j],high[j],high[i])
    for z,width in [(-.060,.068),(-.013,.074),(.065,.080),(.113,.076),(.154,.061)]:
        sole.polygon('343133',(-width+side*.035,-.381,z),(side*.035,-.381,z+.020),
                     (width+side*.035,-.381,z),(width+side*.035,-.381,z+.008),
                     (side*.035,-.381,z+.030),(-width+side*.035,-.381,z+.008))
    return sole


def build_body(model):
    # Bone sockets stay inside the garments when the shoulder, hip and knee turn.
    def attach(name,*shapes):
        model.mesh(name,*shapes)

    attach('Jacket',garment('torso',.695))
    attach('Hips',garment('pelvis',.67))
    for side,label in [(-1,'R'),(1,'L')]:
        shoulder_y=1.145
        elbow_y=shoulder_y-.231
        # Rigid joints overlap inside the loose sleeves and trouser folds.
        attach('Shoulder'+label,garment('sleeve',shoulder_y,sign=side,drift=.027))
        attach('Elbow'+label,garment('forearm',elbow_y,sign=side,drift=.025),open_hand(side))
        attach('Hip'+label,garment('thigh',.658,sign=side,drift=.016))
        attach('Knee'+label,garment('shin',.380,sign=side,drift=.018),
               garment('shoe',.380,centre_x=.020,sign=side,drift=.014),shoe_sole(side))
