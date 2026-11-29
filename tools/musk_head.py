"""Reproject Musk's orthographic turnaround onto the head and clothing meshes."""
import math
import subprocess

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates

from custom_character_assets import Shape

# Front scanline, horizontal centre and radius, profile scanline, occiput and
# face outline in the 768x512 artwork. The prominent forehead, orbital notch,
# nose, mouth and chin each have their own depth and cross-section.
RINGS=np.array([
    (5,139,2,5,390,392),(8,142,23,8,358,404),(14,137,37,14,338,406),
    (23,136,44,23,325,407),(32,137,46,32,321,411),(39,140,58,39,312,416),
    (47,139,64,47,307,421),(56,139,60,56,303,424),(65,139,55,65,301,429),
    (72,140,54,71,302,433),(78,140,52,77,302,432),(83,140,51,82,303,429),
    (88,140,51,88,306,434),(94,140,50,95,308,443),(100,140,51,100,310,451),
    (105,139,52,105,314,448),(110,139,52,110,316,435),(116,139,51,116,318,436),
    (122,139,50,122,321,444),(127,139,50,128,324,440),(133,139,49,134,327,444),
    (139,139,49,140,332,445),(146,139,47,146,350,446),(151,139,36,152,372,443),
    (157,139,26,157,388,434),(162,139,14,161,399,422),(165,139,3,162,409,413)],
 dtype=float)
MID=356
angles=np.linspace(-math.pi,math.pi,65)


def properties(v):
    return [np.interp(v,RINGS[:,0],col) for col in RINGS.T[1:]]


def surface(v,angle):
    cx,w,sy,back,tip=properties(v)
    sn,cs=np.sin(angle),np.cos(angle)
    # Keep the nose narrow and allow the cheek/forehead planes beside it
    # to carry on underneath the eyes all the way to the temples.
    nose=np.interp(v,[5,62,77,89,99,104,110,116,165],[0,0,3,11,20,20,6,0,0])
    # The centre plane fades toward the very top and tip of the chin.
    center_z=np.clip(MID,back+.5,tip-.5)
    z=np.where(cs>=0,center_z+(tip-nose-center_z)*np.maximum(cs,0)**.74+
               nose*np.exp(-(sn/.16)**2)*np.maximum(cs,0),center_z+(center_z-back)*cs)
    return cx+w*sn,sy,z


def make_head(source, texture):
    # Retain the full source resolution; all registration coordinates are
    # expressed in the half-size drawing for easy review.
    pixels=np.frombuffer(subprocess.check_output(['magick',str(source),'-resize','1536x1024!','-depth','8','rgb:-']),
                         dtype=np.uint8).reshape(1024,1536,3)
    def region(lo,hi):
        rgb=pixels[:370,lo*2:hi*2,:].astype(float)
        hi_ch=rgb.max(2); lo_ch=rgb.min(2)
        # The backdrop is neutral midgray; extend through it only, so no
        # gray leaks into the swept locks or the edges of the ear and chin.
        mask=(hi_ch-lo_ch>18)|(hi_ch<77)
        indices=distance_transform_edt(~mask,return_distances=False,return_indices=True)
        return rgb[tuple(indices)].transpose(2,0,1)
    front,profile,rear=region(68,210),region(296,455),region(560,701)
    def sample(p,u,v,lo):
        u,v=np.broadcast_arrays(u,v)
        return np.stack([map_coordinates(ch,[(v*2).ravel(),((u-lo)*2).ravel()],order=1,mode='nearest').reshape(u.shape)
                         for ch in p],axis=-1)
    theta=np.linspace(-math.pi,math.pi,1024)[None,:]
    v=np.linspace(5,165,510)[:,None]
    u,sy,z=surface(v,theta)
    f=sample(front,u,v,68)
    temple=np.interp(v,[5,32,47,68,82,94,165],[0,6,21,21,12,0,0])
    s=sample(profile,z-temple*np.sin(theta)**2,sy,296)
    # The crown is asymmetric. Rear paint is registered to the back-view
    # centre and mirrored across the model for the rear camera.
    bx=630-(u-139)*.98
    r=sample(rear,bx,np.minimum(v,151),560)
    def blend(a,b,t):
        t=np.clip(t,0,1);t=(t*t*(3-2*t))[...,None]
        return a*(1-t)+b*t
    turn=abs(theta)
    face_rgb=blend(blend(f,s,(turn-.91)/.63),r,(turn-2.03)/.60)
    atlas=np.empty((1024,1024,3),np.uint8)
    atlas[:510]=face_rgb
    atlas[510:512]=face_rgb[-1]
    clothes=np.frombuffer(subprocess.check_output(['magick',str(source),'-resize','1024x512!','-depth','8','rgb:-']),np.uint8).reshape(512,1024,3)
    # Extend the jacket and trousers into margins hidden by the illustrator's
    # bent arm. Side-facing triangles must sample fabric all the way to the seam.
    fabric=(clothes.max(2)<112)&(clothes.min(2)<82)&(clothes[:,:,0].astype(float)<clothes[:,:,2]*1.30+6)
    fabric[:158]=False
    nearest=distance_transform_edt(~fabric,return_distances=False,return_indices=True)
    atlas[512:]=clothes[tuple(nearest)]
    subprocess.run(['magick','-size','1024x1024','-depth','8','rgb:-',str(texture)],input=atlas.tobytes(),check=True)

    mesh=Shape()
    def vertex(v,a):
        u,_,z=surface(v,a)
        return ((u-139)*.00363,.536-(v-5)*.00329,(z-369)*.00312)
    def uv(v,a):
        return ((a+math.pi)/math.tau,((v-5)/160*509+.5)/1024)
    for v,w in zip(RINGS[:-1,0],RINGS[1:,0]):
        for a,b in zip(angles[:-1],angles[1:]):
            points=[(w,a),(w,b),(v,b),(v,a)]
            mesh.polygon('ffffff',*(vertex(y,t) for y,t in points),uv=[uv(y,t) for y,t in points])
    for end in [5,165]:
        mesh.polygon('ffffff',*(vertex(end,a) for a in angles[:-1]),uv=[uv(end,a) for a in angles[:-1]])
    # The throat meets the head on its own moving joint. Sample under the
    # jaw; allow the collar to hide its lower end on a raised chin.
    bands=[(-.11,.071,.066),(-.054,.090,.085),(.025,.106,.098),(.072,.116,.106)]
    for (y0,w0,d0),(y1,w1,d1) in zip(bands,bands[1:]):
        for a,b in zip(angles[::4][:-1],angles[::4][1:]):
            points=[(y0,w0,d0,a),(y0,w0,d0,b),(y1,w1,d1,b),(y1,w1,d1,a)]
            coords=[(w*math.sin(t),y,-.018+d*math.cos(t)) for y,w,d,t in points]
            tex=[(.5+math.sin(t)*.046,(.480+.008*math.cos(t))) for _,_,_,t in points]
            mesh.polygon('d9c7ba',*coords,uv=tex)
    return mesh


# Each garment uses the outline on its own two drawings: model height, front
# centre and width, rear centre and width, artwork heights front and rear.
BODY_GUIDES={
    'Jacket':[(-.074,143,57,626,61,325,325),(.11,142,49,626,56,267,267),(.26,141,57,626,61,220,224),(.43,140,76,627,80,177,173),(.53,140,27,628,31,166,152)],
    'Hips':[(-.10,141,48,625,43,355,352),(.07,141,52,625,49,314,314)],
    'Shoulder':[(-.264,240,20,715,23,258,267),(-.12,231,19,702,20,220,225),(.045,216,15,691,13,186,178)],
    'Elbow':[(-.344,247,15,733,12,366,363),(-.277,246,23,732,27,346,346),(-.214,241,17,732,18,305,315),(-.10,240,19,725,21,284,290),(.015,238,18,711,20,249,250)],
    'Hip':[(-.306,184,19,672,21,409,411),(-.15,176,23,660,23,367,369),(.035,165,28,653,27,327,331)],
    'Knee':[(-.38,211,33,690,26,504,502),(-.33,207,31,687,22,484,491),(-.28,197,18,685,18,463,466),(-.15,189,17,679,15,438,437),(.018,183,16,674,16,405,405)]
}


def garment_uvs(shape,part,side=0):
    guide=np.array(BODY_GUIDES[part])
    pts=np.array(shape.positions)
    uv=[]
    # Each height has its own lateral extent; patches hit the lapels, knees,
    # pockets and cuffs even when the game bends the upper and lower limbs.
    levels=np.unique(pts[:,1])
    limits=np.array([(pts[pts[:,1]==y,0].min(),pts[pts[:,1]==y,0].max()) for y in levels])
    for i in range(0,len(pts),3):
        xyz=pts[i:i+3]
        rear=shape.normals[i][2]<0
        for x,y,z in xyz:
            l,r=[np.interp(y,levels,axis) for axis in limits.T]
            t=(2*x-l-r)/max(r-l,.001)
            cx,w,bx,bw,v,bv=[np.interp(y,guide[:,0],g) for g in guide.T[1:]]
            if side<0:
                cx=280-cx;bx=1254-bx
            u=bx-t*bw*.93 if rear else cx+t*w*.93
            uv.append((u/768,.5+(bv if rear else v)/1024))
    shape.uvs=uv
    shape.colors=[(1.,1.,1.)]*len(pts)
