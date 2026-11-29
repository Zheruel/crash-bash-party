"""Build Scam Altman's Cortex-compatible ground, podium and equipment rigs.

Run with uv run --with numpy --with scipy tools/build_altman.py and ImageMagick 7.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import subprocess

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates

from build_top_g import ASSETS, Model
from custom_character_assets import Shape, gouraud, add_group_clips
from custom_rider_roles import Keys, UPRIGHT
from custom_rider_variants import DONORS, body_vertices, build
from top_g_ground import ground_clips, podium_shrug

BASE = 9401
PODIUM = 9412
ART = ASSETS.parent / 'designs/scam-altman/head-turnaround.png'
# Registered scanlines on the 768-wide turnaround: front y / half-width without
# the ears / profile y / back / foremost point / local nose projection.
GUIDES = np.array([
    (55,4,74,361,366,0), (63,20,76,346,405,0), (76,52,81,323,477,0),
    (92,79,90,292,496,0), (115,97,110,274,499,0),(139,108,134,253,494,0),
    (167,105,160,246,475,0),(185,99,181,243,469,0),(199,93,197,246,474,0),
    (209,88,208,246,472,4),(220,86,221,250,470,10),(235,83,235,251,481,22),
    (251,80,250,259,493,35),(266,78,266,263,509,46),(276,76,277,274,499,34),
    (284,75,285,278,481,12),(295,75,296,285,483,3),(308,74,307,288,487,2),
    (319,73,316,293,483,2),(329,71,329,309,477,0),(342,62,344,325,468,0),
    (355,54,356,349,469,0),(367,42,368,377,464,0),(378,32,376,404,458,0),
    (385,15,381,427,445,0),(387,3,382,435,440,0)
], dtype=float)
CENTER = 125
MID = 356


def surface(y, angle):
    width, side_y, back, front, nose = [np.interp(y, GUIDES[:,0], col) for col in GUIDES.T[1:]]
    sin, cos = np.sin(angle), np.cos(angle)
    z0 = np.clip(MID, back + .4, front - .4)
    depth = np.where(cos >= 0, z0+(front-nose-z0)*np.maximum(0,cos)**.70
                     + nose*np.exp(-(sin/.19)**2)*np.maximum(0,cos), z0+(z0-back)*cos)
    return CENTER+width*sin, side_y, depth


def make_head(atlas):
    # De-key and extend each view separately so the angular blend of the three
    # projections retains the hairline and never catches its neighbor's cheek.
    raw = subprocess.check_output(['magick',str(ART),'-resize','1536x1024!','-depth','8','rgb:-'])
    pixels = np.frombuffer(raw,np.uint8).reshape(1024,1536,3)
    def view(lo,hi):
        rgb = pixels[:,lo*2:hi*2].astype(float)
        key = (rgb[:,:,1]-rgb[:,:,0]>2) & (rgb[:,:,1]-rgb[:,:,2]>8)
        nearest = distance_transform_edt(key,return_distances=False,return_indices=True)
        rgb=rgb[tuple(nearest)]
        # The original anti-aliased hair tips mix brown and green. Restore the
        # warm channel ordering of the adjacent dark locks at those boundaries.
        fringe=(rgb[:,:,0]-rgb[:,:,1]<17)&(rgb[:,:,1]-rgb[:,:,2]>16)
        rgb[:,:,1]=np.where(fringe,.68*rgb[:,:,0]+.20*rgb[:,:,2],rgb[:,:,1])
        return rgb.transpose(2,0,1)
    views = [view(0,239),view(240,516),view(518,768)]
    def sample(index,x,y):
        x,y = np.broadcast_arrays(x,y)
        coords = [(y*2).ravel(), ((x-[0,240,518][index])*2).ravel()]
        return np.stack([map_coordinates(ch,coords,order=1,mode='nearest').reshape(x.shape)
                         for ch in views[index]],axis=-1)
    def blend(a,b,t):
        t=np.clip(t,0,1)[...,None]
        return a+(b-a)*t*t*(3-2*t)
    y=np.linspace(55,387,766)[:,None]
    angle=np.linspace(-math.pi,math.pi,1024)[None,:]
    x,sy,z=surface(y,angle)
    theta=abs(angle)
    # The right and left profiles share a side texture. The rear view turns
    # the opposite direction to the front and has a slightly lower hairline.
    face=blend(sample(0,x,y),sample(1,z,sy), (theta-.76)/.66)
    rear_y=np.interp(y,[55,75,167,220,320,387],[62,79,165,221,318,371])
    face=blend(face,sample(2,641-(x-CENTER),rear_y),(theta-1.88)/.53)
    texture=np.empty((1024,1024,3),np.uint8)
    texture[:766]=face
    # Reserve a separate planar patch for the modeled ears.
    ey,ex=np.mgrid[0:256,0:512]
    texture[768:,0:512]=sample(0,12+ex/511*39,219+ey/255*80)
    # Knit wrap. Long diagonal folds originate at the armholes and shorten
    # into ripples above the ribbed hem. The knit itself is deliberately coarse.
    u=(ex/511-.5)*math.tau
    h=1-ey/255
    light=9*np.cos(u+.45)+5*np.sin(math.pi*h)
    for origin,slope,amplitude in [(.055,.045,10),(.13,-.050,7),(.25,.10,9),(.43,-.14,7),(.70,.16,13)]:
        fold=h-origin-slope*np.sin(u*1.6+.5)
        light+=amplitude*(np.exp(-(fold/.029)**2)-np.exp(-((fold+.032)/.025)**2))
    light+=2.4*np.sin(2*math.pi*(ex/7+abs(ey%8-4)/8))+1.9*np.cos(ey*math.pi/3)
    texture[768:,512:]=np.clip(np.array([41,57,77])+light[...,None],0,255)
    texture[766:768]=texture[765]
    subprocess.run(['magick','-size','1024x1024','-depth','8','rgb:-',str(atlas)],
                   input=texture.tobytes(),check=True)
    mesh=Shape()
    def point(y,a):
        x,_,z=surface(y,a)
        return ((x-CENTER)*.00198,.578-(y-55)*.00175,(z-366)*.00170)
    def uv(y,a):
        return ((a+math.pi)/math.tau,((y-55)/332*765+.5)/1024)
    angles=np.linspace(-math.pi,math.pi,49)
    for y0,y1 in zip(GUIDES[:-1,0],GUIDES[1:,0]):
        for a,b in zip(angles[:-1],angles[1:]):
            strip=[(y1,a),(y1,b),(y0,b),(y0,a)]
            mesh.polygon('ffffff',*(point(*p) for p in strip),uv=[uv(*p) for p in strip])
    for y in (55,387):
        mesh.polygon('ffffff',*(point(y,a) for a in angles[:-1]),uv=[uv(y,a) for a in angles[:-1]])
    # Ears have a separate silhouette, tragus and lobe; project their paint
    # from the front view to keep them distinct from the texture on the temple.
    for side in (-1,1):
        outline=[(48,234),(39,225),(27,219),(17,223),(13,237),(14,255),
                 (20,271),(28,289),(37,297),(45,291),(48,275)]
        def ear(p,recess=0):
            x,y=p
            return (side*(CENTER-x)*.00198, .578-(y-55)*.00175,
                    -.047-(47-x)*.0009+(252-y)*.00021+recess)
        def ear_uv(p):
            return ((p[0]-12)/39*.498,.751+(p[1]-219)/80*.247)
        for i,p in enumerate(outline):
            q=outline[(i+1)%len(outline)]
            points=[(32,250),p,q]
            mesh.polygon('ffffff',ear(points[0],.032),ear(p),ear(q),uv=[ear_uv(t) for t in points])
            mesh.polygon('e6b59a',ear(p),ear(q),ear((43,250),-.049),uv=[ear_uv(p),ear_uv(q),ear_uv((43,250))])
    neck=Shape()
    neck.rings('db9c78',[(-.10,.075,.069,-.028,0),(.01,.079,.080,-.029,0),(.086,.103,.095,-.036,0)],16)
    return mesh,neck


def knit(part,y0,y1,width,depth,center=0):
    for first in range(0,len(part.positions),3):
        pts=part.positions[first:first+3]
        angles=np.array([math.atan2((x-center)/width,(z-.007)/depth) for x,y,z in pts])
        if np.ptp(angles)>math.pi: angles[angles<0]+=math.tau
        for a,(_,y,_) in zip(angles,pts):
            part.uvs.append((.501+.497*np.clip(a/math.tau+.5,0,1),.751+.247*(y1-y)/(y1-y0)))
    part.colors=gouraud(list(zip(part.positions,part.normals,[(1.12,1.12,1.12)]*len(part.positions))))


def clothing(model):
    def mesh(name, bands):
        part=Shape()
        for color,rows in bands:
            part.rings(color,rows,12)
        if name.startswith('Shoulder'):
            knit(part,-.249,.045,.085,.085,bands[0][1][1][-1])
        model.mesh(name,part)

    hips=Shape()
    hips.rings('28303b',[(-.11,.162,.108,0,0),(-.025,.181,.121,0,0),(.08,.17,.121,0,0)],14)
    model.mesh('Hips',hips)
    torso=Shape()
    torso.rings('263850',[(-.06,.193,.139,.012,0),(-.01,.196,.143,.01,0),(.06,.197,.144,.01,0),
                          (.18,.185,.133,.005,0),(.31,.209,.14,.006,0),(.414,.249,.13,0,0),
                          (.461,.234,.131,-.003,0),(.49,.19,.105,-.005,0),(.518,.111,.079,0,0)],16)
    sweater=torso
    knit(sweater,-.06,.518,.22,.144)
    torso=Shape()
    torso.rings('1c2a41',[(-.061,.195,.141,.011,0),(-.027,.198,.144,.011,0)],16)
    # A white undershirt peeks over the ribbed navy crew neckline.
    torso.rings('182638',[(.491,.134,.092,-.002,0),(.523,.11,.077,0,0)],16)
    torso.rings('c9c9bd',[(.52,.104,.074,-.003,0),(.531,.091,.071,-.004,0)],16)
    for x in np.arange(-.15,.16,.016):
        z=.011+.145*math.sqrt(1-(x/.20)**2)
        torso.stripe('38475d',.0025,(x,-.059,z),(x+.001,-.03,z))
    model.mesh('Jacket',sweater,torso)
    for side,label in [(-1,'R'),(1,'L')]:
        mesh('Shoulder'+label,[('293b53',[(-.249,.064,.067,.003,side*.04),(-.16,.072,.080,.002,side*.035),
            (-.06,.085,.091,0,side*.023),(-.018,.09,.093,0,side*.01),(.012,.083,.086,-.002,0),(.035,.065,.075,-.004,-side*.013),(.050,.041,.052,-.005,-side*.025)])])
        lower=Shape()
        lower.rings('293a50',[(-.210,.051,.053,.009,0),(-.18,.065,.061,.007,0),
                              (-.12,.071,.076,0,0),(-.035,.071,.076,-.005,0),(.025,.060,.064,.001,0)],12)
        sleeve=lower
        knit(sleeve,-.210,.025,.07,.07)
        lower=Shape()
        lower.rings('1c2c42',[(-.223,.051,.052,.009,0),(-.189,.057,.055,.008,0)],12)
        lower.rings('dba081',[(-.32,.034,.022,.027,0),(-.285,.047,.029,.026,0),
                               (-.253,.050,.032,.019,0),(-.214,.040,.030,.011,0)],10)
        lower.rings('d8a184',[(-.296,.012,.015,.042,-side*.051),(-.267,.021,.020,.042,-side*.049),
                               (-.249,.014,.023,.030,-side*.034)],8)
        for i,l in enumerate([.026,.033,.029,.018]):
            x=(i-1.5)*.019*side
            lower.rings('e0aa89',[(-.309-l,.007,.008,.031,x),(-.313,.011,.012,.027,x),
                                   (-.295,.011,.015,.022,x)],7)
        model.mesh('Elbow'+label,sleeve,lower)
        mesh('Hip'+label,[('38414b',[(-.30,.064,.078,.002,0),(-.21,.073,.084,0,0),
                                      (-.10,.085,.102,0,0),(.04,.091,.107,0,0)])])
        mesh('Knee'+label,[('303942',[(-.299,.063,.063,-.004,0),(-.24,.060,.063,-.005,0),
                                      (-.15,.070,.078,-.006,0),(-.05,.075,.082,0,0),(.022,.068,.078,0,0)]),
                            ('64676a',[(-.368,.073,.128,.046,0),(-.335,.077,.137,.043,0),
                                      (-.304,.068,.094,.02,0),(-.286,.062,.061,-.002,0)]),
                            ('c7c9bf',[(-.378,.075,.134,.046,0),(-.362,.080,.137,.046,0)])])


def build_character():
    with TemporaryDirectory() as tmp:
        atlas=Path(tmp)/'face.png'
        face,neck=make_head(atlas)
        model=Model(atlas,'Scam Altman','tools/build_altman.py',texture_size=512)
    model.doc['nodes'][model.nodes['Head']]['translation']=[0,.547,.014]
    for sign,label in [(-1,'R'),(1,'L')]:
        model.doc['nodes'][model.nodes['Shoulder'+label]]['translation'][0]=sign*.222
    model.mesh('Head',face,neck)
    clothing(model)
    podium=deepcopy(model)
    z=(0,0,0)
    idle={'Head':[(1,-4,0),(-1,1,1),(2,5,-1),(1,-4,0)],
          'Jacket':[z,(-2,1,0),(0,-2,0),z],
          'ShoulderR':[(-6,-4,-9),(-8,0,-10),(-4,-1,-9),(-6,-4,-9)],
          'ShoulderL':[(-10,3,8),(-8,3,9),(-11,3,8),(-10,3,8)],
          'ElbowL':[(-23,0,0)]*4,'ElbowR':[(-30,0,0)]*4}
    # A restrained conference-stage nod, then reveal both open hands to the audience.
    pitch={'Head':[(1,-2,0),(8,-7,0),(-5,6,3),(-3,7,2),z],
           'Jacket':[z,(4,-3,1),(-2,4,0),(-2,4,0),z],
           'ShoulderR':[z,(-15,-4,-14),(-29,-7,-51),(-26,-7,-48),z],
           'ShoulderL':[z,(-9,1,7),(-20,4,45),(-22,5,49),z],
           'ElbowR':[(-18,0,0),(-65,-7,3),(-80,-22,-8),(-76,-18,-8),(-18,0,0)],
           'ElbowL':[(-17,0,0),(-42,9,-1),(-77,22,7),(-72,20,6),(-17,0,0)]}
    model.doc['animations']=ground_clips(model,model.clip('idle',[0,10,21,31],idle),
          model.clip('win',[0,8,16,36,47],pitch),model.clip('taunt',[0,8,14,27,39],pitch))
    add_group_clips(model.doc,model.data,model.accessor)
    model.write(BASE)
    podium.doc['buffers']=list(model.doc['buffers'])
    podium.data.clear()
    podium.doc['nodes'][podium.nodes['Jacket']]['children'].remove(podium.nodes['CrateGrip'])
    podium.doc['nodes'].pop()
    podium.doc['animations']=[podium.clip('Keynote reveal',[0,6,12,23,31],pitch),podium_shrug(podium),
                              podium.clip('Podium idle',[0,10,21,31],idle)]
    podium.write(PODIUM)


def rider_victory(donor):
    # Neutral grips loosen, the palms swing out, and the chin tips up.
    k=Keys(48,False)
    for t,hand,elbow,head,chest in [
        (0,(19,-174,24),(1,-1,0),(1,-2,0),(0,0,0)),
        (.16,(31,-98,100),(.9,-.75,.2),(8,-7,0),(4,-3,1)),
        (.37,(137,5,102),(.8,-.6,-.3),(-5,6,3),(-2,4,0)),
        (.84,(129,12,108),(.8,-.6,-.3),(-3,7,2),(-2,4,0)),
        (1,(124,6,104),(.8,-.6,-.3),(-3,7,2),(-2,4,0))]:
        k(t,handL=('S',hand),handR=('S',hand),elbowL=elbow,elbowR=elbow,
          head=head,chest=chest,gripL=0,gripR=0)
    return dict(name='Keynote reveal',frames=np.arange(48),n=48,loop=False,smooth=1,
                grip=0,upright=UPRIGHT.get(donor,0),**k.tracks)


if __name__=='__main__':
    build_character()
    points=body_vertices()
    for donor,number in zip([*DONORS,922],[*range(BASE+1,PODIUM),PODIUM+1]):
        build(donor,number,points,base_model=BASE,rig_name='ScamAltmanRig',shoulder_x=70,head_height=1.20,victory=rider_victory)
