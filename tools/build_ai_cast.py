"""Bake four AI-parody characters onto the ground, podium and equipment rigs.

uv run --with numpy --with scipy tools/build_ai_cast.py [character-id ...]
Source artwork is a keyed strip of front, right-facing profile and rear heads.
"""
from copy import deepcopy
from dataclasses import dataclass, replace
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, map_coordinates

from build_top_g import ASSETS, Model
from custom_character_assets import Shape, add_group_clips, gouraud
from custom_rider_roles import Keys, UPRIGHT
from custom_rider_variants import DONORS, body_vertices, build
from top_g_ground import ground_clips, podium_shrug
from jensen_leather import hand as jensen_hand, jacket as jensen_jacket, sleeve as jensen_sleeve


@dataclass(frozen=True)
class Fighter:
    id: str
    name: str
    base: int
    width: float
    face_height: float
    skin: str
    shirt: str
    trim: str
    pants: str
    gesture: str


CAST = [
    Fighter('potato','Potato',9501,.218,.51,'edb692','34444b','58cbb2','485c71','Ship it'),
    Fighter('tibo','Tibo',9601,.254,.54,'dfab8a','4a4857','a89bcc','405067','Compute overload'),
    Fighter('dario-asmodeus','Dario Asmodeus',9701,.285,.56,'d7a387','787477','a85667','443e45','Count the receipts'),
    Fighter('jensen-hoard','Jensen Hung',9801,.265,.52,'dfa885','25282a','92c83e','282c30','Velvet rope'),
]


def head_mesh(fighter, atlas, art=None):
    art=art or ASSETS.parent/'designs'/fighter.id/'head-turnaround.png'
    raw=subprocess.check_output(['magick',str(art),'-resize','1200x','-depth','8','rgb:-'])
    strip=np.frombuffer(raw,np.uint8).reshape(-1,1200,3).astype(float)
    r,g,b=strip.transpose(2,0,1)
    mask=~((g>r*1.13+5)&(g>b*1.12+5))
    # Find gutters rather than assuming the artist spaced all columns identically.
    density=mask.sum(axis=0)
    cuts=[0]
    for center in [400,800]:
        choices=np.arange(center-90,center+91)
        cuts.append(choices[np.argmin(density[choices]+.015*abs(choices-center))])
    cuts.append(1200)
    views=[]; contours=[]
    for lo,hi in zip(cuts,cuts[1:]):
        m=mask[:,lo:hi]
        yy,xx=np.where(m)
        ys=slice(yy.min(),yy.max()+1); xs=slice(xx.min(),xx.max()+1)
        m=m[ys,xs]
        rgb=strip[:,lo:hi][ys,xs]
        # Dilate edge pixels into the matte for texture filtering at the silhouette.
        nearest=distance_transform_edt(~m,return_distances=False,return_indices=True)
        rgb=rgb[tuple(nearest)].copy()
        rgb[:,:,1]=np.minimum(rgb[:,:,1],np.maximum(rgb[:,:,0],rgb[:,:,2])+2)
        views.append(rgb)
        h,w=m.shape
        low,high=[],[]
        for row in m:
            occupied=np.flatnonzero(row)
            low.append(occupied[0]/(w-1) if occupied.size else .5)
            high.append(occupied[-1]/(w-1) if occupied.size else .5)
        # A loose hair or an earlobe ending on one scanline must not pull an
        # entire ring of cheek vertices (and its projected texture) sideways.
        sigma=h*.013
        low_smooth=gaussian_filter1d(np.asarray(low), sigma, mode='nearest')
        high_smooth=gaussian_filter1d(np.asarray(high), sigma, mode='nearest')
        contours.append((np.linspace(0,1,h),low_smooth,high_smooth))

    def bounds(i,t):
        rows,low,high=contours[i]
        return np.interp(t,rows,low),np.interp(t,rows,high)

    def section(t,a):
        left,right=bounds(0,t)
        back,tip=bounds(1,t)
        s,c=np.sin(a),np.cos(a)
        # The nose projects from a broader cheek plane over only the center of the face.
        bridge=.115*np.exp(-((t-.62)/.14)**2)
        center=np.clip(.43,back+.001,tip-.001)
        z=np.where(c>=0,center+np.maximum(0,tip-center-bridge)*np.maximum(0,c)**.70
                   +bridge*np.exp(-(s/.21)**2)*np.maximum(0,c),center+(center-back)*c)
        x=(left+right)/2+(right-left)/2*s
        return x,z

    # Keep the cheeks, orbits and lips rounded in three-quarter views.
    def relief(t,a):
        u=np.abs(np.sin(a))
        def mound(x,y,w,h):
            return np.exp(-((u-x)/w)**2-((t-y)/h)**2)
        return np.maximum(0,np.cos(a))*(.041*mound(.47,.66,.22,.10)
               -.031*mound(.40,.53,.19,.064)+.021*mound(0,.78,.33,.064))

    def sample(i,x,t):
        rgb=views[i]; h,w=rgb.shape[:2]
        x,t=np.broadcast_arrays(x,t)
        coords=[t*(h-1),x*(w-1)]
        return np.stack([map_coordinates(channel,coords,order=1,mode='nearest') for channel in rgb.transpose(2,0,1)],axis=-1)

    def crossfade(first,second,t):
        t=np.clip(t,0,1)[...,None]
        return first+(second-first)*(t*t*(3-2*t))

    t=np.linspace(0,1,512)[:,None]
    a=np.linspace(-math.pi,math.pi,512)[None,:]
    x,z=section(t,a)
    texture=crossfade(sample(0,x,t),sample(1,z,t),(abs(a)-.91)/.55)
    texture=crossfade(texture,sample(2,1-x,t),(abs(a)-1.86)/.70)
    cloth=fighter.id!='jensen-hoard'
    if cloth:
        # One atlas travels with the rider into the donor and frozen-palette variants.
        # The lower strip includes a neutral texel for hands, stitching and hardware.
        yy,xx=np.mgrid[:128,:512]
        knit=np.cos(math.tau*(xx/8+.18*np.cos(yy*math.tau/7))) * np.cos(yy*math.tau/7)
        grain=np.random.default_rng(16).uniform(-3,3,xx.shape)
        folds=12*np.sin(xx*.046+yy*.12)*np.sin(yy*.038)**2+7*np.cos(yy*.19+np.sin(xx*.042)*2.5)
        weave=12 if fighter.id=='dario-asmodeus' else 6
        surface=np.clip(228+weave*knit+folds+grain,183,253)
        surface[-7:,-7:]=255
        texture=np.concatenate([texture,np.repeat(surface[:,:,None],3,axis=2)])
    subprocess.run(['magick','-size',f'512x{texture.shape[0]}','-depth','8','rgb:-',str(atlas)],
                   input=np.clip(texture,0,255).astype(np.uint8).tobytes(),check=True)

    mesh=Shape()
    # Preserve the reference head's aspect and profile depth after cropping.
    width=np.clip(views[0].shape[1]/views[0].shape[0],.66,.90) if cloth else .77
    depth=np.clip(views[1].shape[1]/views[1].shape[0],.76,.99) if cloth else .75
    def point(t,a):
        x,z=section(t,a)
        return ((x-.5)*fighter.face_height*width, (.97-t)*fighter.face_height,
                (z-.45+relief(t,a))*fighter.face_height*depth)
    angles=np.linspace(-math.pi,math.pi,41)
    rings=np.linspace(0,1,35)
    for t0,t1 in zip(rings,rings[1:]):
        for a0,a1 in zip(angles,angles[1:]):
            patch=[(t1,a0),(t1,a1),(t0,a1),(t0,a0)]
            mesh.polygon('ffffff',*(point(t,a) for t,a in patch),uv=[(.5+a/math.tau,t) for t,a in patch])
    for t in (0,1):
        mesh.polygon('ffffff',*(point(t,a) for a in angles[:-1]),uv=[(.5+a/math.tau,t) for a in angles[:-1]])
    if cloth:
        mesh.uvs=[(u,v*.8) for u,v in mesh.uvs]
    neck=Shape()
    neck.rings(fighter.skin,[(-.09,.103,.077,-.014,0),(-.045,.083,.069,-.016,0),
                (.009,.075,.074,-.017,0),(.044,.081,.079,-.021,0),(.092,.098,.090,-.029,0)],16)
    return mesh,neck


def fabric_torso(f):
    width=f.width
    torso=Shape()
    hem=.79*width
    bands=[(-.074,hem,.136,0,0),(-.017,hem*1.04,.145,.003,0),
           (.12,.78*width,.147,.004,0),(.30,.86*width,.15,.003,0),(.415,width,.133,0,0),
           (.467,.94*width,.12,0,0),(.5,.53*width,.087,0,0)]
    torso.rings(f.shirt,bands,16)
    heights,widths,depths,centers,_=np.array(bands).T
    def front(x,y):
        w=np.interp(y,heights,widths)
        return np.interp(y,heights,centers)+np.interp(y,heights,depths)*math.sqrt(max(0,1-(x/w)**2))+.006
    def patch(color,points):
        # Draped fabric stays on the convex surface even across the lapel bend.
        def triangle(verts,depth):
            a,b,c=verts
            if depth:
                ab=(a+b)/2; ac=(a+c)/2; bc=(b+c)/2
                for tri in [(a,ab,ac),(ab,b,bc),(ac,bc,c),(ab,bc,ac)]:
                    triangle(tri,depth-1)
            else:
                torso.polygon(color,*[(x,y,front(x,y)+z*.005) for x,y,z in verts])
        for i in range(1,len(points)-1):
            triangle(np.array([points[0],points[i],points[i+1]]),2)
    def seam(color,width,a,b):
        for t in np.linspace(0,1,9)[:-1]:
            seg=[]
            for u in [t,t+.125]:
                x,y,z=np.array(a)*(1-u)+np.array(b)*u
                seg.append((x,y,front(x,y)+.002))
            torso.stripe(color,width,*seg)
    if f.id=='tibo':
        for sign in [-1,1]:
            seam('686573',.012,(sign*.10,.448,0),(sign*.198,.385,0))
            seam('85808b',.005,(sign*.12,.102,0),(sign*.080,.149,0))
        torso.rings('383844',[(.41,.18,.14,-.060,0),(.46,.174,.135,-.060,0),(.505,.153,.118,-.064,0),(.534,.123,.093,-.066,0)],14)
        for sign in [-1,1]:
            seam('aba8b4',.008,(sign*.066,.475,.102),(sign*.082,.343,.151))
            seam(f.trim,.011,(sign*.082,.343,.151),(sign*.085,.316,.153))
        patch('30323b',[(-.126,.11,.133),(-.088,.162,.147),(.088,.162,.147),(.126,.11,.133),(.107,.044,.142),(-.107,.044,.142)])
    elif f.id=='dario-asmodeus':
        patch('e3d5c9',[(-.105,.49,.092),(0,.16,.156),(.105,.49,.092)])
        for s in [-1,1]:
            patch('898386',
                  [(s*.104,.495,.088),(s*.164,.43,.101),(s*.133,.386,.145),(s*.151,.37,.13),(s*.015,.164,.154)])
            seam('322a32',.006,
                         (s*.16,.112,.106),(s*.092,.057,.141))
        # A chunky shawl cardigan over a pale V-neck, after his portrait.
        for sign in [-1,1]:
            for i in range(10):
                x=sign*(.021+i*.011); y=.18+i*.029
                seam('a29a99',.005,(x,y,0),(x+sign*.035,y+.019,0))
        patch(f.skin,[(-.081,.497,1),(0,.418,1),(.081,.497,1)])
        torso.disc('d8b777',-.147,.381,front(-.147,.381)+.009,.010)
        for y in [.12,.05,-.025]:torso.disc('cfaa59',.010,y,front(.010,y)+.002,.011)
        patch(f.trim,[(.113,.312,.137),(.153,.34,.117),(.165,.315,.11)])
    else:
        torso.rings('24333a',[(.478,.121,.084,0,0),(.499,.117,.082,0,0),(.515,.093,.074,0,0)],14)
        for side in [-1,1]:
            seam('53636a',.007,(side*.091,.46,0),(side*.164,.399,0))
        # Potato-shaped embroidered badge and two small eyes on the front pocket.
        torso.disc(f.trim,.095,.324,front(.095,.324)+.004,.030)
        for x in [.084,.104]:torso.disc('303236',x,.326,front(.095,.324)+.008,.004)
    torso.rings(f.shirt,[(-.084,hem,.134,0,0),(-.056,hem*1.02,.14,0,0)],16)
    # Short angled fabric folds, fitted to each side at the waist and shoulder.
    crease='333139' if f.id!='dario-asmodeus' else '604656'
    for side in [-1,1]:
        seam(crease,.004,(side*.15,.062,0),(side*.067,.028,0))
        seam(crease,.003,(side*.158,.094,0),(side*.114,.080,0))
    return torso


def costume(model,f):
    def mesh(part,color,rows,sides=12):
        shape=Shape();shape.rings(color,rows,sides);garment(part,shape)
    # Preserve baked lighting and map cloth around each joint, keeping UVs continuous at its back seam.
    def garment(part,shape):
        if f.id!='jensen-hoard':
            fabric={tuple(int(c[i:i+2],16)/255 for i in (0,2,4)) for c in (f.shirt,f.pants)}
            ys=[v[1] for v in shape.positions]
            bottom,span=min(ys),max(ys)-min(ys)
            for i in range(0,len(ys),3):
                if shape.colors[i] not in fabric:
                    shape.uvs.extend([(.996,.996)]*3)
                    continue
                tri=shape.positions[i:i+3]
                angles=np.array([math.atan2(x,z) for x,y,z in tri])
                if np.ptp(angles)>math.pi: angles[angles<0]+=math.tau
                for a,(_,y,_) in zip(angles,tri):
                    shape.uvs.append((.004+.977*((a/math.tau+.5)%1),.802+.184*(1-(y-bottom)/span)))
            shape.colors=gouraud(list(zip(shape.positions,shape.normals,shape.colors)))
        model.mesh(part,shape)
    if f.id=='jensen-hoard':
        model.mesh('Jacket',*jensen_jacket())
    else:
        garment('Jacket',fabric_torso(f))
    mesh('Hips',f.pants,[(-.105,.161,.099,0,0),(-.02,.177,.122,0,0),(.076,.163,.112,0,0)])
    for sign,label in [(-1,'R'),(1,'L')]:
        shoulder=Shape()
        lower=Shape()
        if f.id=='jensen-hoard':
            jensen_sleeve(shoulder,lower,sign)
        else:
            shoulder.rings(f.shirt,[(-.252,.06,.066,.003,sign*.042),(-.16,.067,.078,0,sign*.032),
                           (-.063,.082,.084,0,sign*.019),(-.018,.088,.087,0,sign*.010),(.013,.081,.081,0,0),(.035,.066,.068,-.003,-sign*.013),(.051,.039,.048,-.007,-sign*.030)])
            if f.id=='potato':
                shoulder.rings(f.trim,[(-.243,.064,.067,.003,sign*.041),(-.230,.065,.069,.003,sign*.04)])
            else:
                lower.rings(f.shirt,[(-.223,.053,.053,.009,0),(-.182,.063,.064,.006,0),
                             (-.077,.072,.075,0,0),(.021,.058,.065,0,0)])
        if f.id=='jensen-hoard':
            jensen_hand(lower,f.skin,sign)
        else:
            hand_top=.022 if f.id=='potato' else -.215
            lower.rings(f.skin,[(-.315,.038,.027,.025,0),(-.273,.051,.035,.026,0),(-.237,.049,.036,.02,0),
                           (-.214,.044,.035,.01,0),(hand_top+.001,.052,.05,0,0)])
            for i,length in enumerate([.028,.035,.031,.020]):
                x=(i-1.5)*.019*sign
                lower.rings(f.skin,[(-.306-length,.008,.009,.028,x),(-.304,.011,.012,.024,x),(-.288,.012,.014,.02,x)],7)
            lower.rings(f.skin,[(-.303,.012,.013,.039,-sign*.049),(-.264,.019,.018,.04,-sign*.045),(-.245,.016,.018,.027,-sign*.035)],8)
        garment('Shoulder'+label,shoulder); garment('Elbow'+label,lower)
        mesh('Hip'+label,f.pants,[(-.306,.062,.073,0,0),(-.18,.077,.086,0,0),(-.063,.088,.097,0,0),(.043,.088,.099,0,0)])
        knee=Shape()
        knee.rings(f.pants,[(-.303,.066,.071,-.007,0),(-.18,.065,.077,0,0),(.021,.071,.081,0,0)])
        knee.rings('41454a',[(-.372,.077,.134,.044,0),(-.33,.076,.132,.045,0),
                            (-.308,.066,.092,.017,0),(-.28,.064,.068,0,0)])
        knee.rings('c6c4bc',[(-.379,.075,.134,.044,0),(-.366,.080,.138,.046,0)])
        knee.stripe('52555c',.006,(sign*.038,-.045,.065),(sign*.003,-.065,.078))
        knee.stripe('4c5055',.004,(sign*.047,-.239,.047),(-sign*.008,-.264,.063))
        for y,z in [(-.325,.129),(-.316,.113)]:
            knee.stripe('909499',.005,(-.032,y,z),(.032,y,z))
        garment('Knee'+label,knee)


# Shoulder/elbow rotations in local coordinates. Each performance lands on a
# different readable silhouette before the actors return to their normal idle.
GESTURES = {
    'potato': ((-83,-9,-20),(-75,7,7),(-18,2,28),(-55,0,9),(-5,-10,7)),
    'tibo': ((-27,-8,-65),(-66,15,6),(-34,11,60),(-78,4,-10),(-12,6,-5)),
    'dario-asmodeus': ((-34,-15,-13),(-87,-30,37),(-21,17,18),(-98,19,-36),(12,-11,4)),
    'jensen-hoard': ((-11,-3,-39),(-89,-12,32),(-14,5,38),(-91,11,-31),(-7,10,-2)),
}
RIDER_TARGETS = {
    'potato': ((37,165,75),(77,-27,82)),
    'tibo': ((136,65,95),(143,73,100)),
    'dario-asmodeus': ((-57,0,103),(-31,-6,102)),
    'jensen-hoard': ((99,-13,48),(94,-12,40)),
}


def build_companions(f):
    art=ASSETS.parent/'designs'/f.id/'victory-heads.webp'
    with TemporaryDirectory() as tmp:
        portraits=[]
        for row,(name,height) in enumerate([('PlumPortrait',.358),('ChampagnePortrait',.380)]):
            strip=Path(tmp)/f'{name}.png'
            atlas=Path(tmp)/f'{name}-uv.png'
            subprocess.run(['magick',str(art),'-crop','1x2@','+repage',
                            '-delete',str(1-row),str(strip)],check=True)
            face,_=head_mesh(replace(f,face_height=height),atlas,strip)
            face.uvs=[(u,(v+row)/2) for u,v in face.uvs]
            portraits.append((name,atlas,face))
        atlas=Path(tmp)/'portraits.png'
        subprocess.run(['magick',*[str(at) for _,at,_ in portraits],'-append',str(atlas)],check=True)
        models=Model(atlas,'Victory guests','tools/build_ai_cast.py',texture_size=768)
    models.doc['nodes']=[dict(name=name) for name,_,_ in portraits]
    models.doc['scenes']=[dict(nodes=[0,1])]
    models.nodes={name:i for i,(name,_,_) in enumerate(portraits)}
    for name,_,face in portraits:
        models.mesh(name,face)
    models.write(9814)


def build_fighter(f):
    with TemporaryDirectory() as tmp:
        atlas=Path(tmp)/'head.png'
        face,neck=head_mesh(f,atlas)
        model=Model(atlas,f.name,'tools/build_ai_cast.py',texture_size=640 if f.id!='jensen-hoard' else 512)
    model.doc['nodes'][model.nodes['Head']]['translation']=[0,.553 if f.id=='jensen-hoard' else .536,.012]
    for side,label in [(-1,'R'),(1,'L')]:
        model.doc['nodes'][model.nodes['Shoulder'+label]]['translation'][0]=side*(f.width-(.022 if f.id=='jensen-hoard' else .030))
    if f.id=='potato':
        locks=Shape()
        # Long hair tied behind the head, with a teal band above the loose ends.
        locks.rings('43302f',[(-.169,.042,.035,-.105,.06),(-.128,.084,.046,-.12,.04),
                    (-.018,.108,.058,-.147,.02),(.066,.096,.048,-.147,0),(.125,.071,.058,-.135,0)],12)
        locks.rings(f.trim,[(.059,.091,.054,-.148,0),(.079,.091,.055,-.147,0)],12)
        model.mesh('Head',face,neck,locks)
    elif f.id=='dario-asmodeus':
        # Small oxblood costume horns sit in the hair, clear of the curl line and glasses.
        horns=Shape()
        for side in (-1,1):
            horns.rings('7b3746',[(.442,.028,.026,-.018,side*.133),
                (.478,.026,.022,-.025,side*.151),(.506,.016,.014,-.028,side*.153),
                (.531,.003,.003,-.028,side*.143)],9)
        model.mesh('Head',face,neck,horns)
    else:
        model.mesh('Head',face,neck)
    costume(model,f)
    podium=deepcopy(model)
    zero=(0,0,0)
    idle={'Head':[(1,-3,0),(-2,1,1),(1,4,0),(1,-3,0)],
          'Jacket':[zero,(-1,1,0),(1,-1,0),zero],
          'ShoulderR':[(-6,-2,-10)]*4,'ShoulderL':[(-8,2,9)]*4,
          'ElbowR':[(-22,-3,1)]*4,'ElbowL':[(-17,2,-1)]*4}
    names=['ShoulderR','ElbowR','ShoulderL','ElbowL','Head']
    gesture={}
    for part,peak in zip(names,GESTURES[f.id]):
        neutral=idle[part][0]
        wind=tuple(-a*.14 for a in peak) if part.startswith('Shoulder') else neutral
        gesture[part]=[neutral,wind,peak,tuple(a*.93 for a in peak),neutral]
    victory=gesture
    if f.id=='jensen-hoard':
        # His forearms drape over the companions' outside shoulders throughout the loop.
        victory={'ShoulderR':[(-3,-18,-81),(-2,-19,-81),(-1,-19,-82),(-2,-18,-81),(-3,-18,-81)],
                 'ShoulderL':[(-3,23,80),(-2,23,80),(-3,22,81),(-4,23,80),(-3,23,80)],
                 'ElbowR':[(-70,90,-3)]*5,'ElbowL':[(-74,-95,5)]*5,
                 'Head':[(-4,1,-2),(-6,5,-3),(-5,8,-2),(-3,4,-1),(-4,1,-2)]}
    model.doc['animations']=ground_clips(model,model.clip('idle',[0,10,21,31],idle),
           model.clip('win',[0,7,16,37,47],gesture),model.clip('taunt',[0,6,14,29,39],gesture))
    add_group_clips(model.doc,model.data,model.accessor)
    if f.id=='jensen-hoard':
        model.doc['animations'][4]=model.clip('win',[0,7,16,37,47],victory)
    model.write(f.base)
    podium.doc['buffers']=list(model.doc['buffers'])
    podium.data.clear()
    podium.doc['nodes'][podium.nodes['Jacket']]['children'].remove(podium.nodes['CrateGrip'])
    podium.doc['nodes'].pop()
    podium.doc['animations']=[podium.clip(f.gesture,[0,5,13,25,31],victory),podium_shrug(podium),
                              podium.clip('Podium idle',[0,10,21,31],idle)]
    podium.write(f.base+11)

    def rider_win(donor):
        track=Keys(48,False)
        right,left=RIDER_TARGETS[f.id]
        head=GESTURES[f.id][-1]
        for t,blend in [(0,0),(.15,.1),(.38,1),(.77,.92),(1,.94)]:
            def hand(target):
                start=(target[0]+2,target[1]-3,target[2]-1) if f.id=='jensen-hoard' else (23,-163,24)
                return ('S',tuple(a+blend*(b-a) for a,b in zip(start,target)))
            elbow=(1,-.23,-1.2) if f.id=='jensen-hoard' else (1,-.55,0)
            track(t,handL=hand(left),handR=hand(right),elbowL=elbow,elbowR=elbow,
                  head=tuple(blend*v for v in head),chest=(-4*blend,3*blend,0),gripL=0,gripR=0)
        return dict(name=f.gesture,frames=np.arange(48),n=48,loop=False,smooth=1,
                    grip=0,upright=UPRIGHT.get(donor,0),**track.tracks)
    points=body_vertices()
    for donor,number in zip([*DONORS,922],[*range(f.base+1,f.base+11),f.base+12]):
        build(donor,number,points,base_model=f.base,rig_name=f.name.replace(' ','')+'Rig',
              shoulder_x=round(f.width*300),head_height=1.20,victory=rider_win)


if __name__=='__main__':
    requested=set(sys.argv[1:])
    if requested-{f.id for f in CAST}:
        raise SystemExit('Unknown character')
    for fighter in CAST:
        if not requested or fighter.id in requested:
            build_fighter(fighter)
            if fighter.id=='jensen-hoard':
                build_companions(fighter)
