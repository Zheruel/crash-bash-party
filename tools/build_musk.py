"""Bake Elon Musk's ground rig, equipment riders, podium gesture and UI portraits.

Run with uv run --with numpy --with scipy tools/build_musk.py and ImageMagick 7.
"""
from copy import deepcopy
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from scipy.spatial.transform import Rotation

from build_top_g import ASSETS, Model
from custom_character_assets import Shape, add_group_clips
from custom_rider_roles import Keys, UPRIGHT
from custom_rider_variants import DONORS, body_vertices, build
from musk_head import make_head, garment_uvs
from top_g_ground import ground_clips, podium_shrug

ART = ASSETS.parent / 'designs/elon-musk'
BASE, PODIUM = 9301, 9312
Z = (0, 0, 0)


def body(model):
    waist = Shape()
    waist.rings('202330', [(-.097,.192,.141,0,0),(-.041,.216,.152,0,0),(.08,.201,.138,0,0)], 12)
    garment_uvs(waist,'Hips')
    model.mesh('Hips', waist)
    chest = Shape()
    # Register the painted lapels and open front to the barrel-shaped torso.
    sections = [
        (-.074,.242,.172,.018),(-.039,.254,.183,.016),(.110,.245,.188,.020),
        (.228,.252,.194,.020),(.335,.283,.176,.013),(.428,.299,.151,-.003),
        (.473,.267,.139,-.010),(.511,.197,.121,-.005),(.530,.126,.104,-.005)]
    chest.rings('333339',[(y,w,d,z,0) for y,w,d,z in sections],24)
    garment_uvs(chest,'Jacket')
    model.mesh('Jacket',chest)
    for side,label in [(-1,'R'),(1,'L')]:
        arm=Shape()
        arm.rings('38383e',[(-.264,.080,.080,.002,side*.044),(-.191,.092,.089,-.006,side*.043),
                            (-.093,.109,.102,0,side*.026),(-.009,.109,.099,.002,side*.012),(.045,.084,.081,-.004,0)],12)
        garment_uvs(arm,'Shoulder',side)
        model.mesh('Shoulder'+label,arm)
        forearm=Shape()
        forearm.rings('38383e',[(-.210,.063,.061,.007,0),(-.183,.070,.064,.007,0),(-.085,.082,.082,.003,0),(.01,.080,.079,.004,0)],12)
        forearm.rings('48484e',[(-.214,.064,.060,.006,0),(-.204,.066,.063,.006,0)],12)
        garment_uvs(forearm,'Elbow',side)
        sleeve, forearm = forearm, Shape()
        forearm.rings('cc9c86',[(-.285,.053,.021,.017,0),(-.26,.056,.028,.016,0),(-.22,.043,.031,.015,0),(-.199,.042,.034,.008,0)],10)
        for i,length in enumerate([.054,.065,.060,.047]):
            x=(i-1.5)*.025*side
            forearm.rings('d2a48d',[(-.28-length,.009,.012,.022,x),(-.296,.013,.016,.019,x),(-.277,.014,.019,.015,x)],8)
        forearm.rings('c79882',[(-.283,.015,.014,.032,-side*.061),(-.254,.020,.023,.033,-side*.053),(-.231,.018,.029,.017,-side*.040)],8)
        model.mesh('Elbow'+label,sleeve,forearm)
        thigh=Shape()
        thigh.rings('303442',[(-.306,.086,.087,.001,0),(-.205,.099,.109,0,0),(-.09,.116,.127,.002,0),(.035,.111,.127,0,0)],12)
        thigh.stripe('444752',.005,(side*.044,-.038,.117),(side*.091,-.103,.074))
        garment_uvs(thigh,'Hip',side)
        model.mesh('Hip'+label,thigh)
        calf=Shape()
        calf.rings('2d313c',[(-.307,.083,.079,0,0),(-.224,.081,.086,-.009,0),(-.097,.095,.100,-.009,0),(.017,.086,.091,.001,0)],12)
        calf.rings('242429',[(-.379,.095,.151,.049,0),(-.361,.101,.154,.052,0),(-.331,.097,.142,.043,0),(-.294,.081,.104,.016,0),(-.277,.076,.075,.002,0)],12)
        calf.rings('45454a',[(-.381,.094,.149,.049,0),(-.369,.101,.154,.052,0)],12)
        garment_uvs(calf,'Knee',side)
        model.mesh('Knee'+label,calf)


def arm_rotation(direction, palm):
    y=-direction/np.linalg.norm(direction)
    x=np.cross(y,palm); x/=np.linalg.norm(x)
    return Rotation.from_matrix(np.stack([x,y,np.cross(x,y)],axis=1))


def salute_pose(wrist, bend, palm):
    # Solve elbow and wrist in shoulder-local space. The palm's normal is
    # specified independently, so the wrist turns as it leaves the chest.
    wrist=np.array(wrist,dtype=float)
    n=wrist/np.linalg.norm(wrist)
    pole=np.array(bend,dtype=float); pole-=n*np.dot(n,pole); pole/=np.linalg.norm(pole)
    upper=np.array([-.046,-.231,.004]); a=np.linalg.norm(upper); b=.325
    reach=min(np.linalg.norm(wrist),a+b-.0001)
    mid=(reach*reach+a*a-b*b)/(2*reach)
    elbow=n*mid+pole*math.sqrt(max(0,a*a-mid*mid))
    shoulder=arm_rotation(elbow,[0,0,1])*arm_rotation(upper,[0,0,1]).inv()
    forearm=arm_rotation(n*reach-elbow,palm)
    return shoulder.as_euler('XYZ',degrees=True).tolist(), (shoulder.inv()*forearm).as_euler('XYZ',degrees=True).tolist()


def ground(model):
    podium=deepcopy(model)
    chest=salute_pose((.241,-.055,.17),(-.7,-1,.4),(0,0,-1))
    extend=salute_pose((-.335,.294,.336),(-1,.1,-.4),(-.2,-1,.35))
    frames=[0,8,13,19,33,47]
    arms=[(Z,Z),chest,chest,extend,extend,(Z,Z)]
    win={'ShoulderR':[a for a,_ in arms],'ElbowR':[b for _,b in arms],
         'Jacket':[Z,(3,5,-2),(3,5,-2),(-6,-10,4),(-6,-10,4),Z],
         'Head':[Z,(5,-4,1),(5,-4,1),(-7,-9,-3),(-7,-9,-3),Z],
         'ShoulderL':[Z,(-7,2,8),(-7,2,8),(-14,0,15),(-14,0,15),Z]}
    idle={'Jacket':[Z,(-1,2,0),(-1,-1,0),Z], 'Head':[(0,-3,0),(-3,-1,1),(1,4,0),(0,-3,0)],
          'ShoulderR':[(-4,0,-8)]*4,'ShoulderL':[(-4,0,8)]*4,'ElbowR':[(-12,0,0)]*4,'ElbowL':[(-14,0,0)]*4}
    taunt={'Head':[Z,(3,9,3),(-6,9,2),Z],'Jacket':[Z,(-4,-3,1),(-3,-3,1),Z],
           'ShoulderR':[Z,(-18,4,-24),(-18,4,-24),Z],'ElbowR':[Z,(-61,-12,14),(-61,-12,14),Z]}
    model.doc['animations']=ground_clips(model,model.clip('idle',[0,10,22,31],idle),
        model.clip('win',frames,win),model.clip('taunt',[0,8,27,39],taunt))
    add_group_clips(model.doc,model.data,model.accessor)
    model.write(BASE)
    podium.doc['buffers']=list(model.doc['buffers'])
    podium.data.clear()
    podium.doc['nodes'][podium.nodes['Jacket']]['children'].remove(podium.nodes['CrateGrip'])
    podium.doc['nodes'].pop()
    # The result camera holds the last podium key.
    pose={node:keys[:5]+[keys[4]] for node,keys in win.items()}
    podium.doc['animations']=[podium.clip('Chest to crowd',[0,5,9,14,25,31],pose),podium_shrug(podium),
                              podium.clip('Podium idle',[0,10,22,31],idle)]
    podium.write(PODIUM)


def rider_victory(donor):
    k=Keys(48,False)
    for t,hand,elbow in [(0,('S',(6,-180,15)),(1,-1,0)),(.18,('S',(-61,-13,46)),(1,-1,.25)),
            (.29,('S',(-61,-13,46)),(1,-1,.25)),(.43,('S',(116,102,114)),(.9,.2,-.3)),
            (.84,('S',(116,102,114)),(.9,.2,-.3)),(1,('S',(116,102,114)),(1,-.6,0))]:
        k(t,handR=hand,elbowR=elbow,gripR=0,handL=('S',(9,-156,18)),gripL=1 if donor in (858,874,906) else 0)
    k(0,chest=Z,head=Z)(.25,chest=(4,5,-2),head=(5,-4,0))(.43,chest=(-5,-10,3),head=(-8,-6,0))
    k(1,chest=(-5,-10,3),head=(-8,-6,0))

    return dict(name='Musk victory', frames=np.arange(48), n=48, loop=False, smooth=1, grip=0,
                upright=UPRIGHT.get(donor,0), **k.tracks)


def portraits():
    for path,size,canvas in [('portraits/elon-musk.png','176x176','256x256'),('hud/elon-musk-ps1.png','54x27!','64x32')]:
        subprocess.run(['magick',str(ART/'icon.png'),'-trim','+repage','-resize',size,'-background','none',
                        '-gravity','north','-extent',canvas,'-strip',str(ASSETS/path)],check=True)


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        atlas=Path(tmp)/'face.png'
        face,neck=make_head(ART/'model.png',atlas)
        model=Model(atlas,'Elon Musk','tools/build_musk.py',texture_size=1024)
    model.doc['nodes'][model.nodes['Head']]['translation'][1]=.546
    body(model)
    model.mesh('Head',face,neck)
    ground(model)
    tree=body_vertices()
    for donor,number in zip([*DONORS,922],[*range(BASE+1,PODIUM),PODIUM+1]):
        build(donor,number,tree,base_model=BASE,rig_name='ElonMuskRig',shoulder_x=78,
              hip_offset=4,head_height=1.18,victory=rider_victory)
    portraits()
