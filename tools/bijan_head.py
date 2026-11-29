"""Bijan's sculpt, registered to the green turnaround's front and profile drawings."""
import math
from functools import lru_cache
from pathlib import Path
import subprocess

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import Delaunay

from custom_character_assets import Shape

ART = Path(__file__).resolve().parents[1] / 'designs/bijan-bowen/concept.png'
# Working coordinates in the 800 × 450 sheet. The source image is sampled at its
# original resolution. Each vertex records front X/Y and profile X/Y.
CENTER = 152
SIDE_CENTER = 388
SCALE = (.00460, .00435, .00418)


def point(u, v, depth, side_v=None):
    if side_v is None:
        side_v = np.interp(v, [27, 45, 78, 86, 100, 114, 130, 141, 148],
                              [24, 42, 75, 82, 94, 108, 124, 135, 143])
    return np.array([u, v, depth, side_v], dtype=float)


def world(v):
    return ((v[0]-CENTER)*SCALE[0], .475-(v[1]-27)*SCALE[1], (v[2]-SIDE_CENTER)*SCALE[2])


@lru_cache
def sculpt():
    # Follow both ends of the lower jaw, the temples and the swept-back
    # hairline. The rim connects the face to the sides of the cranium.
    rim = [(152,28,387),(164,29,387),(177,34,388),(185,40,390),
           (192,49,392),(196,61,393),(198,74,394),(199,86,393),
           (197,98,392),(194,108,392),(194,119,395),(191,129,399),
           (184,136,404),(175,141,410),(165,145,415),(152,147,420),
           (139,146,416),(128,142,411),(120,137,405),(114,130,399),
           (111,121,396),(110,111,393),(108,102,392),(106,93,392),
           (105,84,393),(105,72,394),(106,60,392),(110,50,391),
           (116,42,390),(125,35,388),(137,30,387)]
    samples = [point(*p) for p in rim]
    # The top of the nose, philtrum, vermilion border and chin apex are
    # visible points on the side silhouette. Their depths are measured there.
    samples.extend(point(*p) for p in [
        (152,34,407),(152,43,425),(152,54,437),(152,66,443),(152,75,445),
        (152,80,443),(152,87,441),(152,92,445),(152,97,451),(152,99,452),
        (152,101,449),(152,103,444),(152,105,442),(152,109,444),(152,112,447),
        (152,114,444),(152,116,448),(152,119,445),(152,123,447),
        (152,129,452),(152,133,451),(152,138,447),(152,142,439)])
    # Build bilateral orbital rims, eyelids, inner and outer canthi, malar
    # eminences, nasal alae, nasolabial folds and the fleshy lower cheeks.
    feature = [(17,38,410),(29,46,409),(37,54,404),(16,51,431),(29,61,425),
        (39,69,408),(16,65,438),(28,71,431),
        (5,78,442),(11,77,443),(17,75,444),(24,75,440),(29,78,433),
        (31,81,429),(24,81,434),(16,80,438),(9,81,436),
        (7,85,435),(11,83,437),(17,82,439),(22,83,436),(26,85,431),
        (21,87,434),(16,88,437),(11,87,435),(17,85,439),
        (8,90,435),(16,92,436),(24,91,434),(30,88,430),
        (36,84,420),(40,90,414),(34,97,426),(26,98,436),(17,100,438),
        (8,93,439),(5,95,445),(4,98,449),(6,100,448),(9,100,445),
        (9,102,441),(6,102,443),(4,101,445),
        (4,106,444),(8,107,441),(12,109,439),(17,109,438),
        (7,111,445),(12,112,443),(14,114,440),(10,114,443),
        (5,114,444),(5,116,447),(10,116,444),(8,119,443),
        (18,116,439),(24,112,438),(33,108,428),(38,112,418),
        (35,121,422),(27,126,435),(20,120,439),(12,123,443),
        (11,129,448),(19,132,443),(28,132,433),(18,138,436),
        (9,140,440),(8,144,432)]
    for dx, y, depth in feature:
        for sign in (-1,1):
            samples.append(point(CENTER+sign*dx,y,depth))
    triangles = [tuple(samples[i] for i in indices[::-1])
                 for indices in Delaunay([(p[0],p[1]) for p in samples]).simplices]

    # Roll the crown into the occiput and nape. The jaw folds smoothly
    # underneath into the neck. Profile samples capture the longer back hair.
    outline = samples[:len(rim)]
    last = outline
    for angle in (10,22,36,52,68,80,89):
        sn,cs = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        current=[]
        for x,y,z,sy in outline:
            new_y=87+(y-87)*cs + .11*max(0,y-106)*sn
            new_depth=SIDE_CENTER+(z-SIDE_CENTER)*cs-(52 if y<114 else 46)*sn
            current.append(point(CENTER+(x-CENTER)*cs,new_y,new_depth,
                                 83+(sy-83)*cs+.15*max(0,sy-111)*sn))
        for i in range(len(outline)):
            j=(i+1)%len(outline)
            triangles.extend([(last[i],last[j],current[j]),(last[i],current[j],current[i])])
        last=current
    for i in range(1,len(last)-1):
        triangles.append((last[0],last[i],last[i+1]))

    # Ear relief follows the profile drawing. A closed, folded helix projects
    # in front of the recessed concha. Its lobe tapers back into the cheek.
    ear_edge=[(381,79),(385,79),(388,83),(389,89),(388,97),(386,102),
              (381,101),(377,97),(375,91),(375,85),(378,81)]
    for s in (-1,1):
        def ear(radius, offset):
            return [point(CENTER+s*offset,94+(y-91)*radius,382+(x-382)*radius,
                          91+(y-91)*radius) for x,y in ear_edge]
        shell,rim3,inner=ear(1,43),ear(.89,47),ear(.55,46.6)
        bowl=point(CENTER+s*44.2,95,382,92)
        for i in range(len(shell)):
            j=(i+1)%len(shell)
            triangles.extend([(shell[i],shell[j],rim3[j]),(shell[i],rim3[j],rim3[i]),
                              (rim3[i],rim3[j],inner[j]),(rim3[i],inner[j],inner[i]),
                              (inner[i],inner[j],bowl)])

    # Extend the jaw and the nape into the crewneck. The back of the collar
    # sits higher than the chin, particularly when he looks down or turns.
    prev=None
    for y,w,d,cz in [(111,22,27,388),(125,31,33,391),(139,32,31,393),(151,31,30,392),(158,26,27,391)]:
        ring=[]
        for i in range(28):
            a=i*math.tau/28
            rise=max(0,-math.cos(a))*12
            ring.append(point(CENTER+w*math.sin(a),y-rise,cz+d*math.cos(a),
                              min(140,y-7-rise)))
        if prev:
            for i in range(len(ring)):
                j=(i+1)%len(ring)
                triangles.extend([(prev[i],prev[j],ring[j]),(prev[i],ring[j],ring[i])])
        prev=ring
    return np.array(triangles)


ATLAS = 1024


def triangle_layout():
    # Each triangle receives a padded patch reprojected from both drawings.
    # Sampling over the diagonal and edges prevents seams under nearest filtering.
    count=len(sculpt())+len(hair_sculpt())
    columns=math.ceil(math.sqrt(2*count))
    pitch=ATLAS//columns
    assert math.ceil(count/columns)*pitch<=ATLAS//2
    return columns,pitch


def face_mesh():
    face=Shape()
    columns,pitch=triangle_layout()
    for i,tri in enumerate(np.concatenate((sculpt(),hair_sculpt()))):
        x,y=(i%columns)*pitch,(i//columns)*pitch
        uv=[((x+du+.5)/ATLAS,(y+dv+.5)/ATLAS)
            for du,dv in [(1,1),(pitch-2,1),(1,pitch-2)]]
        face.polygon('ffffff',*(world(v) for v in tri),uv=uv)
    return (face,)


@lru_cache
def hair_sculpt():
    # Each lock has two changes of direction, a crest that catches the key
    # light and a fine tip. The large sweep over his right temple and the
    # upright off-centre crown tuft distinguish the cut in silhouette.
    hair=[]
    # Connect the swept locks over a convex mass of hair. The cut rises over
    # the brows, clears the rim of the ear, and grows down to the nape.
    levels=[]
    for level in (.025,.18,.34,.53,.73,.88,1):
        ring=[]
        for k in range(40):
            theta=k*math.tau/40
            side,forward=math.sin(theta),math.cos(theta)
            angle=math.acos(forward)
            hairline=np.interp(angle,[0,.42,.64,.82,1.06,1.28,1.44,1.69,1.87,2.1,math.pi],
                               [43,43,45,49,64,89,82,79,99,113,120])
            roundness=math.sin(level*math.pi*.55)
            x=CENTER+side*(47+3*math.sin(3*theta))*roundness
            y=24+(hairline-24)*level**1.6
            depth=SIDE_CENTER+(40 if forward>0 else 53)*forward*roundness
            ring.append(point(x,y,depth))
        levels.append(ring)
    for top,bottom in zip(levels,levels[1:]):
        for i in range(40):
            j=(i+1)%40
            hair.extend([(top[i],bottom[i],bottom[j]),(top[i],bottom[j],top[j])])
    locks=[
        ((133,47,425),(128,36,417),(120,31,405),(110,30,390),8),
        ((141,44,427),(140,33,419),(134,25,408),(126,22,399),7.5),
        ((149,43,426),(147,32,423),(143,27,414),(134,24,401),7),
        ((156,43,426),(155,32,421),(149,25,412),(145,22,403),6.5),
        ((165,42,424),(165,33,418),(162,27,408),(155,25,397),6.5),
        ((176,45,419),(180,38,408),(178,31,399),(175,26,389),7),
        ((181,48,417),(187,45,405),(190,39,395),(187,34,384),6),
        ((119,51,414),(115,42,401),(108,40,390),(100,43,382),7),
        ((111,61,407),(108,52,394),(102,49,385),(96,52,377),6),
        ((135,37,408),(130,28,398),(123,24,388),(113,25,379),8.5),
        ((147,33,406),(145,23,391),(138,17,380),(127,16,375),8.5),
        ((168,36,403),(172,29,389),(172,26,382),(167,22,377),7),
        ((125,42,397),(117,35,386),(109,33,380),(99,36,375),6),
        ((112,59,391),(104,55,381),(98,56,371),(92,62,364),5.5),
        ((109,70,385),(100,72,374),(97,77,365),(92,83,361),4.5),
        ((184,46,392),(189,40,381),(195,40,377),(200,46,371),5.5),
        ((193,59,387),(201,55,378),(204,57,370),(206,63,363),5),
        ((192,85,381),(199,86,369),(202,91,365),(202,97,362),4),
        ((125,109,367),(125,114,354),(123,119,353),(121,124,354),4.5),
        ((175,109,366),(176,114,355),(178,118,353),(179,121,355),4.5),
    ]
    for start,crest,bend,tip,width in locks:
        # Form a swept, ridged wedge transverse to its centre line.
        tangent=np.array([tip[0]-start[0],tip[2]-start[2]])
        normal=np.array([-tangent[1],tangent[0]])/np.linalg.norm(tangent)
        sections=[]
        for center,scale in [(start,1),(crest,.82),(bend,.48)]:
            cx,cy,cz=center
            section=[]
            for sign,rise in [(-1,0),(0,-.52),(1,0),(0,.63)]:
                section.append(point(cx+normal[0]*width*sign*scale,
                                     cy+rise*width*scale,cz+normal[1]*width*sign*scale))
            sections.append(section)
        for a,b in zip(sections,sections[1:]):
            for i in range(4):
                j=(i+1)%4
                hair.extend([(a[i],a[j],b[j]),(a[i],b[j],b[i])])
        for i in range(4):
            hair.append((sections[-1][i],sections[-1][(i+1)%4],point(*tip)))
    return np.array(hair)


def character_texture(path):
    sheet=np.frombuffer(subprocess.check_output(
        ['magick',str(ART),'-resize','1600x900!','-depth','8','rgb:-']),dtype=np.uint8).reshape(900,1600,3)
    # Extend painted skin and hair through the background margin for oblique
    # views. The neckline only takes samples from inside the jaw or bare neck.
    def prepare(left,right,hair_only=False):
        image=sheet[14:306,left*2:right*2].astype(float)
        red,green,blue=image.transpose(2,0,1)
        valid=(red>green*1.29)&(red>blue*1.27) | ((red+green+blue<203)&(red>green*.98))
        if hair_only:
            valid=(red+green+blue<205)&(red>green*.98)
        nearest=distance_transform_edt(~valid,return_distances=False,return_indices=True)
        return image[tuple(nearest)].transpose(2,0,1)
    front,side=prepare(87,213),prepare(316,461)
    hair_front,hair_side=prepare(87,213,True),prepare(316,461,True)
    def project(img,u,v,left):
        coords=[(v-7)*2,(u-left)*2]
        return np.stack([map_coordinates(channel,coords,order=1,mode='nearest')
                         for channel in img],axis=-1)
    atlas=np.zeros((ATLAS,ATLAS,3),dtype=np.uint8)
    columns,pitch=triangle_layout()
    dv,du=np.mgrid[:pitch,:pitch]
    b=(du-1)/(pitch-3)
    c=(dv-1)/(pitch-3)
    for i,tri in enumerate(np.concatenate((sculpt(),hair_sculpt()))):
        p=tri[0]+b[:,:,None]*(tri[1]-tri[0])+c[:,:,None]*(tri[2]-tri[0])
        u,v,z,sy=p.transpose(2,0,1)
        # Use front around nose, eyelids and lips, then blend the side painting
        # across the temples. The apices of nose/chin project farthest forward.
        angle=np.arctan2(np.abs(u-CENTER)*1.08,z-SIDE_CENTER)
        temple=np.clip((68-v)/22,0,1)
        blend=np.clip((angle-(.74+.24*temple))/.52,0,1)
        blend=(blend*blend*(3-2*blend))[:,:,None]
        # Constrain the short cylindrical neck to the skin area in both views.
        head_front=project(front,u,np.minimum(v,145),87)
        head_side=project(side,z,np.minimum(sy,140),316)
        rgb=head_front*(1-blend)+head_side*blend
        if i>=len(sculpt()):
            a=project(hair_front,u,v,87)
            b_side=project(hair_side,z,sy,316)
            rgb=a*(1-blend)+b_side*blend
        elif i>=len(sculpt())-4*28*2:
            # Bare throat below the hanging chin. Sample inside the front
            # jaw contour and keep the lower neckline off the side of the neck.
            neck=project(front,CENTER+(u-CENTER)*.40,139+3*np.sin(angle),87)
            side_neck=project(side,381+np.clip((z-388)*.48,-11,16),
                              113+np.clip((v-125)*.19,-3,5),316)
            turn=np.clip((angle-.72)/1.6,0,1)[:,:,None]
            rgb=(neck*(1-turn)+side_neck*turn)*(.88+.1*np.cos(angle))[:,:,None]
        x,y=(i%columns)*pitch,(i//columns)*pitch
        atlas[y:y+pitch,x:x+pitch]=rgb.clip(0,255).astype(np.uint8)
    path.write_bytes(f'P6\n{ATLAS} {ATLAS}\n255\n'.encode()+atlas.tobytes())
