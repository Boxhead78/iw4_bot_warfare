"""Rear sights built around the measured eye lines of the mounted IW4 poses.

The geometry lives on the folding sight part. Neither carrier hardware nor
sight markings should obstruct the selected red dot.
"""
from math import cos, sin, tau


def aperture(p, family, x, deck, line):
    """Use a separate profile, aperture, mount and witness marks per receiver."""
    if family is None:
        p.peep(x,deck,line,.334)
        return
    p.bind("tag_sight_on")

    def collar(radius, hole, key="carbon", depth=.086, n=40):
        p.ring(x,line,radius,hole,depth,key,n)
        p.ring(x-depth-.015,line,radius-.026,hole+.018,.025,"blued",n)

    def knob(y,z,r=.182,sign=1,span=.163):
        p.tube((x,y,z),(x,y+sign*span,z),r,"blued",22,bevel=.024)
        for i in range(12):
            dx=cos(tau*i/12)*r
            dz=sin(tau*i/12)*r
            p.tube((x+dx,y+sign*.029,z+dz),(x+dx,y+sign*(span-.035),z+dz),
                   .016,"brushed",6)
        p.disc(x,y+span*sign,z,.064,sign,"graphite")

    def cheeks(width,top,rad=.092,splay=0,paint=False):
        for s in (-1,1):
            foot=width*s
            outer=(width+splay)*s
            p.tube((x+.05,foot,deck+.213),(x-.04,outer,line+top),rad,
                   "blued",12,rad*.884,.014)
            if paint:
                p.box((x-.043-rad*.86,outer,line+top-.057),(.043,.079,.063),"mark",.014)

    def stand(r,width=.481,base=1.28):
        p.box((x,0,deck+.11),(.989,base,.306),"oil",.067)
        tall=line-deck-r
        p.box((x,0,deck+tall*.5),(.264,width,tall+.062),"blued",.041)

    def bar(a,b,width,key="graphite"):
        p.tube((x,a[0],line+a[1]),(x,b[0],line+b[1]),width,key,12,bevel=.017)

    def face(yz,key,deep=.241):
        p.plate([(x-deep*.5,y,line+z) for y,z in yz],(deep,0,0),key)

    def drum(r,foot,rim,mark):
        # Canted elevation drum and its transverse pin.
        high=line-r+.016
        base=line-foot
        p.tube((x+.068,0,base),(x,0,high),rim,"blued",32,rim*.92,.038)
        p.tube((x+.061,0,base-.024),(x+.065,0,base+.113),rim+.048,"brushed",32,bevel=.021)
        for i in range(20):
            dx=cos(tau*i/20)*rim
            dy=sin(tau*i/20)*rim
            p.tube((x+.037+dx,dy,base+.106),(x+.011+dx*.92,dy*.92,high),
                   .023,"graphite",7)
        for s in (-1,1):
            p.box((x-rim+.005,.068*s,base+.18),(.043,.046,.138),mark,.009)

    if family=="m27":
        stand(.313,.444,1.303)
        collar(.412,.314,"blued",.074)
        cheeks(.528,.095,.074,.102)
        knob(-.447,deck+.241,.232,-1,.307)
        p.tube((x,-.472,deck+.237),(x,.615,deck+.237),.159,"phosphate",16)
        p.box((x-.147,0,line-.492),(.066,.077,.124),"mark",.012)
    elif family=="enfield":
        stand(.316,.65)
        collar(.407,.321,"oil",.085)
        for s in (-1,1):
            face([(.639*s,-.742),(.557*s,.225),(.46*s,.159),(.425*s,-.346),
                  (.223*s,-.513),(.239*s,-.742)],"graphite")
            p.tube((x+.313,s*.582,deck+.208),(x,.61*s,line-.288),.101,"blued",14)
            p.box((x-.136,.522*s,line+.034),(.033,.07,.111),"mark",.012)
        knob(.456,deck+.241,.194,1,.225)
    elif family=="type25":
        stand(.408,.482)
        # Chamfered housing with an open upper field and two narrow light bars.
        for s in (-1,1):
            face([(.668*s,-.718),(.666*s,-.214),(.439*s,.175),(.339*s,.134),
                  (.44*s,-.278),(.239*s,-.408),(.19*s,-.718)],"graphite")
            p.box((x-.137,.456*s,line-.121),(.054,.048,.155),"light",.013)
        p.box((x,0,line-.446),(.267,.917,.149),"blued",.052)
        knob(-.522,deck+.163,.162,-1)
    elif family=="type95":
        stand(.289,.78,1.487)
        collar(.37,.291,"carbon",.149)
        cheeks(.516,.202,.084,-.041)
        p.box((x,0,line-.437),(.433,.967,.213),"graphite",.037)
        for s in (-1,1):
            knob(.453*s,line-.463,.183,s,.224)
            p.box((x-.237,.213*s,line-.436),(.063,.093,.05),"mark",.01)
    elif family=="smr":
        stand(.312,.651)
        collar(.406,.314,"graphite",.061,8)
        for s in (-1,1):
            face([(.652*s,-.627),(.568*s,-.014),(.503*s,.043),(.469*s,-.318),
                  (.194*s,-.397),(.221*s,-.627)],"blued",.29)
            p.box((x-.159,.533*s,line-.15),(.045,.054,.123),"light",.013)
        p.box((x+.223,0,deck+.126),(.688,1.613,.277),"carbon",.061)
    elif family=="fad":
        stand(.383,.831,1.496)
        p.box((x,0,line-.421),(.407,1.122,.236),"graphite",.066)
        for s in (-1,1):
            face([(.51*s,-.423),(.739*s,.113),(.578*s,.156),
                  (.351*s,-.133),(.269*s,-.386)],"oil",.38)
            p.box((x-.201,.516*s,line-.049),(.054,.109,.066),"mark",.013)
        knob(.541,deck+.201)
    elif family=="swat556":
        stand(.297,.527)
        collar(.399,.307,"phosphate",.108)
        drum(.374,.971,.464,"mark")
        knob(.467,deck+.191,.211,1,.239)
        knob(-.467,deck+.191,.211,-1,.179)
    elif family=="cm901":
        stand(.312,.423)
        collar(.374,.286,"graphite",.066)
        for s in (-1,1):
            bar((s*.449,-.69),(s*.514,-.243),.096)
            bar((s*.514,-.243),(s*.514,.041),.096)
            bar((s*.514,.041),(s*.58,.141),.074)
            p.box((x-.087,s*.516,line-.071),(.037,.099,.063),"mark",.013)
        p.box((x,0,line-.528),(.333,1.019,.337),"oil",.091)
        knob(.42,line-.531,.186,1,.324)
    elif family=="m8a1":
        stand(.301,.644)
        # Machined open channel on a raised bridge.
        p.box((x,0,line-.339),(.393,1.279,.207),"black",.062)
        for s in (-1,1):
            face([(.287*s,-.344),(.288*s,.017),(.493*s,.121),(.619*s,.118),
                  (.633*s,-.399)],"blued",.397)
            p.box((x-.216,.422*s,line-.062),(.036,.103,.071),"light",.015)
            p.box((x+.183,.508*s,deck+.301),(.624,.189,.49),"oil",.064)
    elif family=="galil":
        stand(.278,.49)
        collar(.373,.28,"blued",.132)
        for s in (-1,1):
            face([(.647*s,-.578),(.633*s,.277),(.472*s,.222),
                  (.431*s,-.209),(.177*s,-.454),(.256*s,-.622)],"phosphate",.296)
            p.tube((x-.111,.546*s,line+.178),(x+.266,.545*s,deck+.21),.071,"oil",12)
            p.box((x-.164,.498*s,line+.026),(.034,.096,.082),"mark",.011)
            p.disc(x,.591*s,deck+.195,.16,s)
    elif family=="an94":
        stand(.305,.618)
        collar(.399,.274,"graphite",.084)
        # Stamped indexing wheel. The active hole stays on the measured sight line.
        z=line-.653
        p.tube((x-.134,0,z),(x+.152,0,z),.382,"graphite",36,bevel=.03)
        for i in (0,1,5):
            angle=tau*i/6
            yy,zz=.555*sin(angle),.555*cos(angle)-.653
            bar((yy,zz),(.15*sin(angle),.15*cos(angle)-.653),.147,"blued")
        for s in (-1,1):
            p.box((x-.101,.49*s,line-.341),(.317,.223,.227),"oil",.037)
            p.box((x-.259,.49*s,line-.341),(.032,.066,.046),"mark",.014)
        p.tube((x-.144,0,z),(x-.231,0,z),.178,"brushed",18,bevel=.016)
        p.tube((x-.214,0,z),(x-.251,0,z),.09,"carbon",6)
    else:
        raise ValueError(family)
    p.bind()
