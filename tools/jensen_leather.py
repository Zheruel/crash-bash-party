"""Jensen's black zip-front stage jacket, based on the COMPUTEX 2024 keynote outfit."""
import math

import numpy as np

from custom_character_assets import Shape


def leather_panel(shape, surface, angles, heights):
    """Bake softbox reflections and small irregular scales into the leather grain."""
    loops = []
    for row, y in enumerate(heights):
        ring = []
        for col, a in enumerate(angles):
            point, theta = surface(a, y)
            # The highlight bends and breaks across the folds and the shoulder yoke.
            wave = .15*math.sin(24*y + 2.6*theta) + .05*math.sin(83*y - 1.7*theta)
            lobe = max(0, math.cos(theta + .77 + wave))**8
            rim = max(0, math.cos(theta - 1.39 - wave))**16
            flake = .5+.5*math.sin(2.3*col + row*3.23 + .8*math.sin(col*.71+row*.48))
            v = 25 + 33*lobe + 15*rim + 6*math.cos(theta+wave) + 6*flake
            v += max(0, math.sin(93*y+math.sin(theta*3)*2))**5 * (12*lobe+6*rim)
            if y>.32:
                v += 15*lobe*min(1,(y-.32)*9)
            tint = tuple(k/255 for k in (v*.97, v, v*1.035))
            ring.append((point,tint))
        loops.append(ring)
    for low, high in zip(loops,loops[1:]):
        for a,b,c,d in zip(low,low[1:],high[1:],high):
            shape.polygon('ffffff',a[0],b[0],c[0],d[0])
            shape.colors[-6:] = [a[1],b[1],c[1],a[1],c[1],d[1]]


def jacket():
    body = Shape()
    leather = Shape(baked_colors=True)
    # A charcoal crewneck and a belt can be seen all the way down the open front.
    body.rings('242326',[(-.083,.18,.109,.002,0),(.04,.184,.136,0,0),(.22,.177,.143,0,0),
                         (.394,.228,.137,0,0),(.448,.177,.111,0,0),(.482,.085,.072,0,0)],20)
    body.rings('343335',[(.458,.114,.083,0,0),(.483,.087,.074,0,0),(.488,.078,.067,0,0)],20)
    body.rings('1e1c1b',[(-.089,.181,.117,.006,0),(-.053,.183,.121,.006,0)],16)
    body.polygon('8f8d85',(-.040,-.083,.128),(.023,-.083,.128),(.023,-.056,.128),(-.040,-.056,.128))
    body.polygon('292726',(-.032,-.078,.131),(.015,-.078,.131),(.015,-.061,.131),(-.032,-.061,.131))
    # A blouson is roomy at the ribs and gathers at the banded hem.
    rows = [(-.112,.204,.140,.28),(-.086,.211,.143,.28),(-.055,.211,.142,.30),
            (-.030,.219,.150,.31),(.062,.225,.157,.33),(.185,.222,.159,.34),
            (.316,.238,.160,.30),(.398,.262,.152,.245),(.453,.250,.135,.215),(.493,.142,.100,.49)]
    levels, widths, depths, gaps = np.asarray(rows).T
    def surface(a,y):
        w, d, gap = (np.interp(y,levels,column) for column in [widths,depths,gaps])
        theta=gap+a*(math.tau-2*gap)
        # The outer shell covers the upper back as well as the front panels.
        fold = .0028*math.sin(y*78+3*math.sin(theta))*(.4+.6*abs(math.sin(theta)))
        if y<-.055:
            fold=0
        return ((w+fold)*math.sin(theta),y,(d+fold)*math.cos(theta)+.002),theta
    heights=np.unique(np.r_[np.linspace(levels[0],levels[-1],39),levels])
    leather_panel(leather,surface,np.linspace(0,1,45),heights)
    def front(x,y):
        w, d = (np.interp(y,levels,col) for col in [widths,depths])
        return d*math.sqrt(max(0,1-(x/w)**2))+.009
    def point(x,y,lift=0):
        return (x,y,front(x,y)+lift)
    def line(color,w,a,b,lift=0):
        pieces=np.linspace(a,b,7)
        for p,q in zip(pieces,pieces[1:]):
            body.stripe(color,w,point(*p,lift),point(*q,lift))
    def zipline(a,b,size=.008):
        line('141719',size*2.6,a,b)
        line('64676a',size*.9,a,b,.002)
        # Individually spaced silver teeth and a dark metal pull.
        stops=np.linspace(a,b,max(5,round(math.dist(a,b)/.009)))
        for x,y in stops:
            body.stripe('b6b8b5',size*.26,point(x-size*.42,y-.001,.004),point(x+size*.42,y+.001,.004))
        x,y=b
        body.polygon('b8b6aa',point(x-.004,y,.006),point(x+.004,y,.006),
                     point(x+.008,y-.025,.008),point(x+.001,y-.025,.008))
    for side in (-1,1):
        track=[surface(0,y)[0] for y in heights]
        for j,(p,q) in enumerate(zip(track,track[1:])):
            p=(side*p[0],p[1],p[2]+.003); q=(side*q[0],q[1],q[2]+.003)
            body.stripe('131518',.018,p,q)
            body.stripe('8d8e87' if j%2 else '525458',.005,
                        (p[0],p[1],p[2]+.003),(q[0],q[1],q[2]+.003))
        # Zipped welt pockets at chest height and diagonally above the waistband.
        zipline((side*.200,.316),(side*.084,.304))
        zipline((side*.184,.145),(side*.126,.042))
        line('676565',.004,(side*.201,.326),(side*.082,.314),.001)
        line('45484b',.006,(side*.209,.402),(side*.171,.336))
        line('404146',.005,(side*.188,.28),(side*.159,.158))
    # A short, raised stand collar with a leather snap tab, plus banded waist seams.
    for a,b,tint in [(0,.50,'36383b'),(.50,1,'2a2c2e')]:
        arc=np.linspace(.42+math.tau*a*.86,.42+math.tau*b*.86,15)
        rings=[]
        for y,w,d in [(.455,.141,.108),(.476,.128,.105),(.527,.109,.091),(.541,.104,.088)]:
            rings.append([(w*math.sin(t),y-.013*max(0,math.cos(t)),d*math.cos(t)) for t in arc])
        for low,high in zip(rings,rings[1:]):
            for i in range(len(arc)-1):
                body.polygon(tint,low[i],low[i+1],high[i+1],high[i])
        for i in range(len(arc)-1):
            p,q=rings[-1][i:i+2]
            body.polygon('737575',p,q,(q[0]*.97,q[1]+.002,q[2]*.97),(p[0]*.97,p[1]+.002,p[2]*.97))
    body.polygon('3e3e40',(.026,.484,.105),(.104,.495,.076),(.101,.517,.076),(.026,.509,.106))
    body.disc('a8a69d',.042,.498,.108,.006)
    for y in [-.099,-.056]:
        line('444648',.004,(-.18,y),(-.063,y))
        line('444648',.004,(.063,y),(.18,y))
    return leather,body


def sleeve(shape, lower, side):
    for mesh, rows, folds in [
        (shape,[(-.249,.066,.066,.004,.042),(-.192,.081,.077,.002,.037),(-.100,.076,.087,0,.023),
                (-.041,.092,.098,0,.013),(.021,.098,.092,0,0),(.048,.065,.065,0,0)], [-.207,-.175,-.131,-.096]),
        (lower,[(-.224,.055,.055,.008,0),(-.202,.059,.064,.007,0),(-.167,.069,.069,.004,0),
                (-.083,.075,.080,.003,0),(-.027,.076,.076,0,0),(.021,.063,.066,0,0)],[-.166,-.132,-.069,-.042])
    ]:
        h,w,d,z,x=np.asarray(rows).T
        def surface(a,y):
            theta=a*math.tau
            width,depth,cx,cz=(np.interp(y,h,col) for col in [w,d,x,z])
            wrinkle=sum(.006*math.exp(-((y-f-.014*math.sin(theta*1.6+f*17))/.009)**2) for f in folds)
            return ((width+wrinkle)*math.sin(theta)+cx*side,y,(depth+wrinkle)*math.cos(theta)+cz),theta
        # The base surface has substantial smooth highlights; the elbow folds break them at an angle.
        leather_panel(mesh,surface,np.linspace(0,1,19),np.unique(np.r_[np.linspace(h[0],h[-1],20),h]))
    lower.rings('29292c',[(-.226,.055,.056,.008,0),(-.218,.059,.06,.008,0),(-.199,.059,.062,.008,0)],12)
    lower.stripe('918e89',.005,(side*.036,-.211,.054),(side*.053,-.163,.052))


def hand(mesh, skin, side):
    # The fingertips curl toward the palm, with space between the knuckles.
    mesh.rings(skin,[(-.298,.036,.019,.023,0),(-.282,.044,.025,.021,0),
                     (-.254,.045,.026,.019,0),(-.232,.037,.022,.016,0),(-.211,.032,.024,.013,0)],12)
    for i,length in enumerate([.050,.057,.052,.040]):
        x=(i-1.5)*.019*side
        mesh.rings(skin,[(-.292-length,.0065,.007,.034,x*1.20),
                         (-.284-length,.008,.009,.033,x*1.18),(-.312,.009,.010,.026,x*1.08),
                         (-.298,.0094,.012,.021,x),(-.285,.0105,.014,.020,x)],9)
        mesh.rings('dbad94',[(-.287-length,.004,.002,.025,x*1.16),
                             (-.281-length,.005,.002,.024,x*1.15)],7)
    mesh.rings(skin,[(-.298,.007,.008,.042,-side*.053),(-.284,.012,.013,.044,-side*.056),
                     (-.262,.016,.014,.035,-side*.052),(-.244,.020,.017,.026,-side*.036)],9)
