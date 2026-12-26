"""Original rear-magazine rifle models in IW4 hand space."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_bullpups import Bullpup, FINISH  # noqa: E402
from arsenal_apertures import aperture  # noqa: E402

FINISH.update({
    "nylon": ((.041, .043, .04), .142, .596),
    "jasper": ((.093, .099, .071), .204, .583),
    "evergreen": ((.052, .068, .034), .171, .681),
    "field": ((.124, .106, .072), .252, .558),
    "mica": ((.096, .095, .097), .694, .336),
    "brushed": ((.073, .082, .087), .622, .418),
    "magwell": ((.028, .031, .034), .293, .571),
    "keel": ((.061, .055, .048), .166, .633),
    "umber": ((.137, .078, .04), .199, .521),
})


class Service(Bullpup):
    """Rear-feed magazine joint and common axis of the mounted hand pose."""

    def __init__(self, tip, bore=.91, *, carry=False):
        super().__init__()
        self.tip = tip
        self.bore = bore
        self.carry = carry
        if carry:
            self.hands((tip,0,bore),(-6.17,-.483,1.694),(-6.167,0,.718),
                       "j_bolt",(3.14,0,2.502),(-.773,0,4.573))
        else:
            self.hands((tip,0,bore),(-10.25,-.361,1.021),(-9.75,0,-.041),
                       "j_reload",(5.92,.687,1.767),(-1.377,0,3.051))

    def stock(self, x, upper, lower, span, key):
        def row(dx,r,z0,z1):
            return [(x+dx,y*r,z0+(z1-z0)*z) for y,z in (
                (-.998,.797),(-.968,.893),(-.775,.963),(-.497,.996),
                (0,1),(.497,.996),(.775,.963),(.968,.893),(.998,.797),
                (.956,.148),(.834,.038),(.419,.006),(0,0),
                (-.419,.006),(-.834,.038),(-.956,.148))]
        w=span*.5
        self.solid([row(1.158,w,lower+.326,upper-.106),row(.627,w+.027,lower,upper),
                    row(.248,w+.07,lower-.119,upper+.042),row(.187,w+.043,lower-.104,upper)],key,True)
        self.solid([row(.25,w+.058,lower-.079,upper+.04),row(.032,w+.071,lower-.168,upper+.067),
                    row(-.164,w,lower-.126,upper-.029)],"rubber",True)
        for i in range(13):
            z=lower+.351+i*(upper-lower-.783)/12
            self.box((x-.156,0,z),(.149,span*.812,.09),"nylon",.043)
        for s in (-1,1):
            for z in (lower+.517,upper-.579):
                self.disc(x+.689,s*(w+.013),z,.161,s,"oil")

    def handle(self, key, inset, drop, tilt, *, bridge=False, stops=7):
        heel=-1.613-drop*tilt
        self.side([(-1.971,.437),(-.251,.163),(-.219,-.831),
                   (heel+.942,-drop+.594),(heel+1.046,-drop+.243),
                   (heel+.787,-drop),(heel-.817,-drop+.098),(heel-.983,-drop+.321),
                   (-2.364,-.851),(-2.569,-.027)],1.425,key)
        self.box((heel,0,.178-drop),(2.177,1.593,.34),inset,.131)
        for s in (-1,1):
            self.ribbon((-1.672,-.713),(heel-.053,.56-drop),1.187,.139,inset,.706*s)
            for i in range(stops):
                z=-.917-i*(drop-1.742)/(stops-1)
                x=-1.658+z*tilt
                self.ribbon((x-.466,z+.114),(x+.476,z-.081),.091,.081,key,.78*s)
            self.disc(heel,.739*s,.469-drop,.108,s)
        self.ribbon((.087,.131),(-.178,-.636),.16,.33,"mica")
        self.ribbon((-.184,-.617),(.179,-.99),.169,.336,"brushed")
        self.ribbon((.163,-.985),(.537,-1.082),.11,.343,"phosphate")
        if bridge:
            self.ribbon((heel+.634,.257-drop),(1.359,-3.117),.288,.912,key)
            self.ribbon((1.343,-3.143),(2.88,-1.015),.395,.977,key)
            self.ribbon((2.862,-1.19),(2.594,.125),.568,1.119,inset)
        else:
            chain=[(-.921,-1.182),(-.387,-1.347),(1.394,-1.332),
                   (1.971,-1.061),(2.115,-.659),(1.98,.123)]
            for a,b in zip(chain,chain[1:]):
                self.ribbon(a,b,.161,.711,inset)

    def breech_cover(self, y, x, key, accent, *, ribs=6, offset=0):
        self.box((x,-y,1.204+offset),(3.818,.177,1.147),"magwell",.082)
        self.vent(x+.049,1.228+offset,y+.091,3.116,.877,-1,"oil")
        self.bind("j_bolt" if self.carry else "j_reload")
        self.box((x+.036,-y-.157,1.251+offset),(2.861,.059,.67),accent,.026)
        self.box((x+.559,-y-.193,1.224+offset),(1.222,.036,.166),key,.017)
        self.bind()
        for i in range(ribs):
            self.ribbon((x-1.326+.497*i,.339+offset),(x-1.107+.497*i,.872+offset),
                        .161,.075,accent,y+.028)
        self.band(x,-.004+offset,y+.039,3.324,1)
        for s in (-1,1):
            self.disc(x-2.248,s*(y+.017),.624+offset,.124,s)
            self.disc(x+2.033,s*(y+.013),.897+offset,.133,s)

    def side_catch(self, x, height, sign=1):
        self.box((x-1.54,sign*.948,height),(4.59,.204,.531),"oil",.068)
        self.box((x-1.54,sign*1.059,height),(4.141,.089,.256),"black",.033)
        self.bind("j_bolt" if self.carry else "j_reload")
        self.tube((x,sign*.422,height),(x,sign*1.517,height),.133,"brushed",18)
        self.box((x+.132,1.581*sign,height),(.886,.362,.462),"phosphate",.107)
        for i in range(6):
            self.box((x-.094+i*.095,sign*1.756,height),(.039,.039,.282),"nylon",.012)
        self.bind()

    def rear_well(self, key, rib, h, curve, tilt=.163, ribs=3):
        at=-6.166 if self.carry else -9.751
        deck=-.673 if self.carry else -1.099
        self.box((at,0,deck+.433),(3.668,1.861,1.251),key,.149)
        self.box((at-.032,0,deck),(3.881,1.922,.331),rib,.081)
        for s in (-1,1):
            self.band(at,deck+.366,.929,3.126,s)
            self.disc(at-1.653,.927*s,deck+.624,.114,s)
        self.well(at,deck-.081,3.056,"phosphate",rib,tilt,curve,ribs,h)
        self.ribbon((at+1.723,deck+.181),(at+2.057,deck-.664),.33,1.009,"magwell")

    def fit(self, rear, front, foot, first, last, sight, h, *, tube=False, open_top=False, family=None):
        if self.carry:
            axis,slope,glass=5.7384,-.00014,5.6489+.00089*sight
        else:
            axis,slope,glass=3.876,.00012,4.8347+.00086*sight
        aperture(self,family,rear,foot,axis+slope*rear)
        self.bind("tag_sight_on")
        point=axis+slope*front
        if open_top:
            self.box((front,0,first+.147),(1.116,1.281,.403),"oil",.072)
            for s in (-1,1):
                self.tube((front,.339*s,first+.142),(front,.629*s,point+.101),
                          .142,"phosphate",16,.077,.022)
                self.disc(front,.661*s,first+.147,.123,s)
            self.tube((front,0,first+.136),(front,0,point),.101,"black",16,.063)
            self.tube((front-.051,0,point-.076),(front-.071,0,point-.076),.063,"light",14)
        else:
            self.closed_post(front,point,first,last)
        self.bind()
        self.reflex(sight,h,glass,tube=tube)


def enfield(out):
    """Stamped upper, forest-green furniture and a long front gas block."""
    p=Service(18.64,1.288)
    p.stock(-16.337,2.246,-2.613,1.91,"evergreen")
    p.side([(-15.783,2.104),(-7.878,2.282),(-1.693,2.069),(5.282,2.041),
            (5.326,.383),(.411,-.366),(-4.312,-.224),(-6.601,-.391),
            (-11.183,-.802),(-15.753,-2.316)],1.773,"jasper")
    p.box((-5.018,0,1.439),(20.678,1.807,1.556),"brushed",.164)
    p.box((-11.128,0,2.159),(8.929,2.034,.664),"evergreen",.215)
    p.box((-12.152,0,2.391),(6.671,1.861,.277),"forest",.124)
    p.box((-5.398,0,.264),(5.641,1.893,.633),"brushed",.081)
    for s in (-1,1):
        p.ribbon((-14.861,-1.944),(-12.172,-.622),.248,.103,"forest",.891*s)
        p.ribbon((-14.522,-.857),(-12.43,.347),.402,.074,"evergreen",.903*s)
        p.disc(-14.35,s*.925,.488,.241,s)
        p.disc(-4.534,s*.946,1.428,.155,s)
        p.box((-4.904,s*.908,.414),(4.241,.109,.131),"oil",.04)
        p.box((-3.984,s*.977,.196),(1.891,.136,.331),"evergreen",.054)
        p.box((-.789,s*.927,.731),(1.396,.211,.671),"forest",.067)
    p.handle("evergreen","forest",4.013,.231,stops=9)
    p.selector(-.81,.743,1.046)
    p.rear_well("forest","oil",4.321,.638)
    p.breech_cover(.902,-10.07,"forest","mica",ribs=4)
    p.side_catch(-1.514,1.389,-1)
    p.box((2.412,0,2.327),(10.217,1.23,.531),"phosphate",.103)
    p.box((-.917,0,2.151),(6.276,1.655,.51),"carbon",.092)
    p.box((-1.117,0,2.623),(5.79,1.312,.226),"oil",.07)
    p.box((7.483,0,.709),(9.224,2.026,2.923),"evergreen",.391)
    p.box((7.534,0,.874),(9.671,2.13,.263),"forest",.094)
    p.box((7.236,0,-.742),(8.729,1.776,.432),"forest",.159)
    for s in (-1,1):
        p.box((7.418,1.021*s,.125),(7.941,.091,.702),"jasper",.04)
        for i in range(6):
            p.vent(4.787+1.055*i,1.526,1.018,.737,.446,s,"forest")
        for i in range(3):
            p.vent(4.886+i*2.559,.148,1.072,2.051,.353,s,"forest")
        for x in (3.381,11.337):
            p.disc(x,1.026*s,1.303,.158,s)
            p.disc(x,1.021*s,.217,.117,s)
    for i in range(16):
        p.box((3.936+i*.463,0,-.907),(.202,1.526,.181),"evergreen",.058)
    p.shroud(6.139,12.589,2.026,.317,"phosphate")
    p.box((12.239,0,1.842),(1.19,1.526,1.773),"oil",.167)
    p.box((12.49,0,2.616),(.781,1.036,.501),"brushed",.102)
    p.shroud(11.522,14.438,2.331,.32,"brushed")
    for x in (12.998,13.269,13.54,13.811):
        p.shroud(x,x+.112,2.331,.353,"oil")
    p.fit(-3.304,12.407,2.636,2.607,.652,-.519,2.731,open_top=True,family="enfield")
    p.spigot(11.797,p.tip,p.bore)
    p.shroud(12.725,13.592,p.bore,.651,"brushed")
    p.skin(out,"bw_enfield",.884,(-10.098,0,-1.831),ratio=4)


def type25(out):
    """Short squared forend, vented cover and two-tone molded butt."""
    p=Service(14.381,.934)
    p.stock(-15.796,2.1,-2.636,1.914,"carbon")
    p.side([(-15.493,1.938),(-13.637,2.217),(-6.577,2.093),(-5.001,2.36),
            (9.231,2.143),(10.991,1.326),(10.829,-.334),(8.793,-1.167),
            (4.791,-1.261),(2.84,-.191),(.198,-.236),(-3.188,-.587),
            (-6.044,-1.538),(-7.821,-.426),(-11.728,-.908),(-13.087,-1.823),
            (-15.525,-2.236)],1.906,"field")
    p.box((-9.128,0,1.919),(10.552,1.984,1.014),"jasper",.183)
    p.ribbon((-14.899,2.108),(-11.274,2.418),.274,1.789,"carbon")
    p.box((-8.335,0,2.4),(6.169,1.746,.471),"nylon",.147)
    p.handle("jasper","carbon",4.392,.185,bridge=True,stops=9)
    p.rear_well("carbon","nylon",4.425,.994,.346,5)
    p.breech_cover(.952,-10.325,"brushed","nylon",ribs=7)
    for s in (-1,1):
        p.side([(-15.001,.361),(-13.434,.522),(-11.927,-.381),(-12.016,-.914),
                (-14.69,-1.543)],.088,"clay",.963*s)
        p.disc(-14.372,s*.998,-.429,.236,s)
        p.side([(-7.123,1.061),(-4.091,1.779),(-1.248,1.326),(-1.246,.061),
                (-5.891,-1.113),(-7.228,-.603)],.187,"clay",.952*s)
        for i in range(5):
            x=-6.684+i*.627
            p.ribbon((x,.224+.148*i),(x+.813,-.786+.179*i),.264,.086,
                     "jasper",1.034*s)
        p.disc(-2.87,.991*s,1.067,.184,s)
        p.box((.012,.967*s,.807),(1.913,.149,.843),"graphite",.063)
        p.box((.271,1.013*s,.75),(1.804,.089,.147),"phosphate",.039)
    p.selector(-.617,.714,1.08)
    p.box((4.338,0,1.831),(13.409,1.823,1.267),"jasper",.245)
    p.box((5.819,0,2.203),(11.021,1.491,.461),"graphite",.075)
    p.box((7.201,0,.108),(7.329,2.134,2.387),"clay",.272)
    p.box((7.836,0,-.897),(6.111,1.896,.57),"field",.122)
    p.side_catch(4.385,1.772)
    for s in (-1,1):
        p.box((7.487,1.047*s,.971),(6.262,.232,.528),"carbon",.092)
        p.box((7.237,1.151*s,.962),(4.493,.061,.215),"black",.016)
        for i in range(8):
            x=4.859+i*.598
            p.ribbon((x,.397),(x+.359,-.557),.301,.143,"jasper",1.086*s)
            p.ribbon((x+.087,.324),(x+.36,-.358),.122,.053,"oil",1.156*s)
        for i in range(4):
            p.vent(6.32+i*1.019,1.891,.952,.738,.376,s)
        p.disc(10.251,s*1.159,.906,.131,s)
        p.disc(4.703,s*1.161,.964,.102,s)
    for i in range(10):
        p.box((5.056+i*.473,0,-1.204),(.256,1.759,.263),"carbon",.041)
    p.box((1.478,0,2.427),(12.822,1.682,.547),"carbon",.133)
    p.track(-4.653,6.901,2.76,24)
    p.box((10.489,0,1.937),(1.382,1.639,1.887),"nylon",.18)
    p.track(9.743,11.148,2.838,3)
    p.fit(-4.017,10.447,2.784,2.866,.547,.684,2.844,family="type25")
    p.spigot(10.573,p.tip,p.bore)
    p.shroud(11.411,12.192,p.bore,.657,"carbon")
    p.skin(out,"bw_type25",.897,(-10.221,0,-1.967),ratio=4)


def smr(out):
    """Semiautomatic, heavy rear pad, tapered barrel and straight magazine."""
    p=Service(20.441,1.061)
    p.stock(-16.764,2.573,-3.106,2.106,"keel")
    p.side([(-16.011,2.293),(-11.821,2.454),(-6.261,2.209),(10.762,2.259),
            (11.962,1.907),(12.147,-.163),(9.138,-1.292),(7.657,-1.669),
            (5.633,-1.441),(2.987,.046),(1.054,-.252),(-4.962,-.331),
            (-6.947,-.838),(-7.703,-.981),(-11.726,-1.13),(-13.89,-1.639),
            (-15.981,-2.947)],2.03,"keel")
    p.box((-5.069,0,1.401),(20.661,2.154,1.698),"carbon",.212)
    p.box((-10.118,0,2.221),(9.657,2.226,1.214),"keel",.314)
    p.ribbon((-14.121,2.671),(-6.162,2.595),.373,1.877,"nylon")
    p.box((-14.987,0,-.061),(1.279,2.123,3.892),"brushed",.191)
    p.handle("carbon","nylon",4.222,.201,stops=11)
    p.rear_well("carbon","brushed",3.016,.031,.083,2)
    p.breech_cover(1.09,-9.736,"carbon","brushed",ribs=5,offset=.13)
    for s in (-1,1):
        p.box((-12.179,1.056*s,.057),(1.125,.278,1.364),"carbon",.103)
        p.disc(-12.173,1.183*s,.351,.246,s)
        p.vent(-14.921,.196,1.084,.417,1.881,s)
        p.ribbon((-5.617,1.58),(-3.728,.073),.744,.166,"brushed",s*1.082)
        p.side([(-3.422,1.489),(-2.828,1.859),(.67,1.278),(.407,.089),
                (-2.391,-.347)],.136,"jasper",s*1.043)
        p.disc(-4.396,1.148*s,.598,.174,s)
        p.disc(-2.772,1.121*s,1.463,.172,s)
        p.disc(1.196,1.079*s,.357,.151,s)
        p.box((2.633,1.046*s,.997),(1.631,.202,1.107),"keel",.091)
        for i in range(5):
            p.box((2.109+i*.251,1.159*s,.996),(.082,.083,.796),"carbon",.036)
    p.selector(-.89,.784,1.121)
    p.box((5.942,0,1.429),(15.004,2.171,1.701),"brushed",.249)
    p.box((9.059,0,.053),(9.317,2.283,2.25),"jasper",.303)
    p.box((9.374,0,-.882),(9.411,1.881,.557),"carbon",.141)
    p.side_catch(4.036,1.743)
    for s in (-1,1):
        p.box((9.794,1.086*s,.997),(7.442,.159,1.976),"carbon",.071)
        p.box((9.714,1.167*s,.814),(7.188,.132,.69),"brushed",.05)
        for i in range(7):
            x=6.874+.931*i
            p.vent(x,1.623,1.174,.659,.389,s)
            p.vent(x,-.145,1.129,.617,.38,s,"jasper")
        for i in range(14):
            p.box((6.565+i*.477,1.247*s,.809),(.226,.167,.849),"magwell",.046)
        for x in (4.897,5.664,13.418):
            p.disc(x,1.1*s,1.233,.149,s)
    p.side([(4.409,-.537),(5.618,-.944),(7.122,-1.124),(7.611,-1.646),
            (6.704,-2.437),(5.29,-2.669),(4.931,-2.386)],1.879,"carbon")
    p.ribbon((5.623,-2.599),(7.717,-1.507),.324,1.94,"keel")
    for j in range(11):
        p.box((7.844+j*.488,0,-1.21),(.278,1.623,.201),"nylon",.038)
    p.box((3.93,0,2.308),(18.684,1.738,.627),"magwell",.13)
    p.track(-5.123,13.359,2.842,38)
    p.fit(-4.313,12.623,2.927,2.894,.607,.846,2.911,tube=True,family="smr")
    p.spigot(12.688,p.tip,p.bore)
    p.shroud(13.517,14.971,p.bore,.754,"brushed",.627)
    for i in range(7):
        p.shroud(15.09+i*.379,15.284+i*.379,p.bore,.556,"carbon")
    p.skin(out,"bw_smr",.851,(-10.218,0,-1.824),ratio=4)


def fad(out):
    """Low swept spine, segmented front handguard and inclined magazine."""
    p=Service(15.624,.854)
    p.stock(-16.041,2.067,-2.631,1.857,"carbon")
    p.side([(-15.377,1.874),(-11.659,2.008),(-6.557,2.128),(-4.937,2.329),
            (8.474,2.292),(11.366,1.647),(11.646,.068),(9.996,-1.318),
            (5.996,-1.284),(3.069,-.709),(1.916,.061),(-.547,-.133),
            (-4.084,-1.289),(-6.243,-1.967),(-9.516,-.643),
            (-13.443,-.911),(-15.679,-2.142)],1.937,"resin")
    p.box((-9.323,0,1.692),(11.077,2.014,1.291),"jasper",.234)
    p.ribbon((-14.432,2.087),(-5.614,2.316),.328,1.892,"carbon")
    p.box((-4.036,0,1.255),(6.172,2.055,1.306),"field",.169)
    p.handle("carbon","nylon",4.113,.201,bridge=True)
    p.rear_well("carbon","graphite",4.863,1.108,.684,4)
    p.breech_cover(1.014,-10.141,"phosphate","magwell",ribs=5)
    for s in (-1,1):
        p.ribbon((-15.123,-1.571),(-11.783,.041),.614,.213,"carbon",.956*s)
        p.ribbon((-14.375,-1.158),(-12.038,.052),.269,.091,"nylon",1.046*s)
        p.disc(-14.475,s*1.034,.718,.301,s)
        p.side([(-8.017,.054),(-6.107,1.513),(-3.724,1.439),
                (-1.769,.209),(-5.981,-1.753)],.227,"field",.962*s)
        for i in range(5):
            x=-7.293+i*.562
            p.ribbon((x,.267+i*.138),(x+.878,-1.109+.184*i),.209,.128,"keel",1.078*s)
            p.ribbon((x+.056,.097+i*.138),(x+.778,-.979+.184*i),.057,.069,"graphite",1.133*s)
        p.disc(-5.203,s*1.083,1.027,.127,s)
        p.box((1.002,s*.932,.887),(2.134,.197,.387),"field",.079)
    p.selector(-.777,.714,1.043)
    p.box((5.477,0,1.519),(12.343,1.937,1.187),"carbon",.185)
    p.box((6.901,0,.332),(8.684,2.138,1.975),"field",.264)
    p.box((7.125,0,-.565),(8.16,1.986,.895),"jasper",.147)
    p.side_catch(5.038,1.719,-1)
    for i in range(12):
        x=3.429+i*.576
        p.box((x+.335,0,-1.074),(.316,2.266,.512),"resin",.093)
        for s in (-1,1):
            p.ribbon((x-.249,.859),(x+.428,-.998),.314,.263,"resin",1.091*s)
            p.ribbon((x-.183,.694),(x+.211,-.411),.142,.092,"carbon",1.204*s)
    for s in (-1,1):
        p.ribbon((3.059,.827),(10.667,.827),.282,.11,"graphite",s*1.226)
        for j in range(4):
            p.vent(6.361+j*1.273,1.572,1.041,.953,.391,s)
        p.box((10.961,s*1.052,.137),(.812,.419,1.827),"carbon",.119)
        p.disc(10.937,1.239*s,.391,.181,s)
    p.side([(-4.91,2.161),(-4.074,2.679),(1.689,2.701),(3.308,2.361),
            (7.896,2.422),(8.347,1.946),(-4.568,1.789)],1.483,"field")
    p.track(-3.845,5.113,2.881,19)
    p.box((11.365,0,1.967),(1.711,1.639,1.619),"nylon",.183)
    p.fit(-3.196,11.548,2.931,2.688,.629,1.232,2.967,open_top=True,family="fad")
    p.spigot(11.714,p.tip,p.bore)
    for i in range(5):
        p.shroud(12.217+i*.328,12.386+i*.328,p.bore,.702-.028*i,"magwell")
    p.skin(out,"bw_fad",.913,(-10.371,0,-1.878),ratio=4)


def type95(out):
    """Forward hook ahead of the guard, triangular carry handle and hood."""
    p=Service(18.162,1.419,carry=True)
    p.stock(-13.314,2.392,-2.891,2.144,"keel")
    p.side([(-12.618,2.092),(-10.022,2.4),(.346,2.262),
            (8.993,2.523),(10.017,1.777),(10.089,.091),(8.987,-.718),
            (3.119,-.432),(.621,.254),(-.164,.144),(-2.772,-.963),
            (-5.672,-.613),(-8.236,-.317),(-10.926,-1.762),(-12.61,-2.512)],
           2.013,"keel")
    p.box((-6.012,0,1.769),(12.506,2.214,1.579),"carbon",.348)
    p.box((-9.024,0,2.262),(6.367,2.239,.725),"magwell",.276)
    p.handle("magwell","graphite",4.199,.204,stops=6)
    p.selector(-.948,.851,1.068)
    p.rear_well("magwell","oil",4.512,.971,.464,4)
    p.breech_cover(1.08,-6.276,"oil","brushed",ribs=4,offset=.415)
    p.box((4.925,0,1.114),(10.534,2.138,2.163),"keel",.259)
    p.box((6.471,0,.656),(7.488,2.253,1.587),"magwell",.252)
    p.ribbon((3.018,-.044),(2.181,-2.911),1.197,1.593,"carbon")
    p.ribbon((2.163,-2.756),(2.794,-3.101),.419,1.608,"magwell")
    p.bind("j_bolt")
    p.box((3.149,0,2.391),(3.101,1.149,.507),"brushed",.11)
    p.box((2.98,0,3.096),(.472,.677,1.243),"magwell",.137)
    p.box((3.275,0,3.533),(.977,1.128,.399),"phosphate",.126)
    p.bind()
    for s in (-1,1):
        p.ribbon((-11.946,-.757),(-9.411,.794),.264,.114,"carbon",1.021*s)
        p.disc(-10.548,s*1.113,1.13,.263,s)
        p.disc(-2.67,s*1.097,1.16,.19,s)
        p.box((5.98,s*1.114,1.153),(7.86,.096,.233),"brushed",.04)
        for j in range(9):
            x=3.209+j*.738
            p.vent(x,1.749,1.086,.424,.359,s,"graphite")
            p.ribbon((x,.916),(x-.293,-.249),.273,.186,"keel",1.139*s)
        for j in range(4):
            p.ribbon((2.315+j*.119,-2.711+j*.505),(2.74+j*.114,-2.471+j*.521),
                     .167,.129,"keel",.819*s)
        p.disc(9.696,1.084*s,1.775,.177,s)
    p.box((5.529,0,2.115),(8.779,1.686,.398),"carbon",.119)
    p.side([(-4.309,2.118),(-3.137,4.478),(.249,4.479),(-.968,2.311),
            (-1.682,1.872)],1.607,"magwell")
    p.ribbon((6.171,4.236),(9.197,1.943),.906,1.528,"magwell")
    p.box((1.825,0,4.393),(10.511,1.412,.521),"carbon",.136)
    p.box((1.834,0,4.647),(10.257,.943,.169),"brushed",.043)
    for s in (-1,1):
        p.vent(-1.986,3.627,.819,1.239,.62,s,"graphite")
        p.disc(-2.496,.812*s,2.893,.117,s)
        p.ribbon((6.656,4.092),(8.473,2.731),.186,.071,"keel",.779*s)
        p.disc(8.421,.826*s,2.519,.161,s)
    p.spigot(9.673,p.tip,p.bore)
    p.shroud(9.044,13.338,2.018,.397,"brushed")
    p.box((12.796,0,2.076),(1.041,1.279,2.241),"carbon",.157)
    p.bind("tag_sight_on")
    p.ribbon((12.71,2.828),(12.482,4.789),.671,.949,"magwell")
    p.box((12.441,0,4.673),(1.088,1.15,.496),"brushed",.143)
    p.bind()
    p.fit(-2.432,12.468,4.708,4.807,.732,1.357,4.641,family="type95")
    p.shroud(13.266,14.167,p.bore,.666,"brushed")
    p.skin(out,"bw_type95",.908,(-10.793,0,-2.132),ratio=4)


def g11(out):
    """Enclosed receiver with a top-feed cassette and forward tubular sight."""
    p=Bullpup()
    # The long cassette travels with the P90 hand. Clear the vertical
    # extraction path between the cheek piece and the front sight support.
    p.hands((18.829,0,.717),(-4.366,0,-1.741),(7.8,0,1.28),
            "j_bolt",(7.02,.98,.63),(10.912,0,4.676))
    Service.stock(p,-15.678,2.553,-2.636,2.307,"graphite")
    p.side([(-14.869,2.234),(-8.933,2.293),(-7.329,1.058),(8.135,1.004),
            (8.647,2.22),(15.061,2.22),(16.12,1.49),(16.19,-1.219),
            (15.917,-1.759),(11.041,-1.751),(10.232,-2.146),(4.721,-2.172),
            (2.711,-.481),(.04,-.234),(-2.379,-.512),(-4.265,-1.089),
            (-5.893,-1.892),(-12.654,-2.073),(-14.822,-2.353)],2.194,"jasper")
    p.box((-10.823,0,1.747),(7.804,2.391,1.49),"forest",.264)
    p.box((-10.614,0,2.236),(6.449,2.233,.777),"carbon",.166)
    p.box((4.796,0,-.076),(21.555,2.271,1.988),"forest",.157)
    p.box((-1.164,0,.814),(15.581,2.307,.538),"graphite",.116)
    p.box((11.879,0,.491),(8.299,2.311,2.998),"jasper",.201)
    p.box((-5.429,0,-.551),(3.221,2.212,1.711),"forest",.136)
    Service.handle(p,"graphite","magwell",4.783,.155,stops=9)
    p.selector(-1.346,.072,1.172)
    # Opposed manual cocking wheels and the folding lever.
    for s in (-1,1):
        p.box((-9.321,s*1.077,.063),(10.288,.216,1.902),"forest",.072)
        p.box((-10.382,s*1.19,.261),(5.391,.058,.937),"graphite",.029)
        p.box((-10.384,s*1.235,.282),(4.821,.052,.628),"jasper",.024)
        for i in range(3):
            p.disc(-12.133+i*1.613,1.247*s,.292,.137,s)
        p.tube((-5.519,1.081*s,.164),(-5.519,1.449*s,.164),1.048,"graphite",36,bevel=.097)
        p.tube((-5.519,1.392*s,.164),(-5.519,1.483*s,.164),.792,"keel",32,bevel=.043)
        p.disc(-5.519,s*1.479,.164,.362,s,"brushed")
        p.ribbon((-5.493,.124),(-3.001,.438),.382,.216,"oil",1.607*s)
        p.disc(-3.003,s*1.674,.426,.171,s)
        p.disc(-14.234,1.179*s,-.056,.226,s)
        p.vent(12.436,1.114,1.15,5.246,.731,s,"carbon")
        p.box((2.969,1.111*s,.234),(6.099,.129,.538),"graphite",.062)
        p.box((3.241,1.186*s,.217),(4.273,.071,.178),"black",.034)
        for i in range(8):
            p.vent(10.429+.641*i,-.911,1.111,.342,.64,s,"forest")
        for i in range(7):
            p.ribbon((5.306+.641*i,-.851),(5.53+.641*i,-1.944),.288,.12,"resin",1.106*s)
        p.disc(3.028,s*1.152,-.38,.127,s)
        p.disc(15.348,s*1.113,-.532,.149,s)
    p.box((7.496,0,-1.944),(5.637,2.156,.406),"graphite",.13)
    for i in range(9):
        p.box((5.022+i*.634,0,-2.184),(.352,1.929,.168),"carbon",.073)
    p.bind("j_bolt")
    p.tube((7.214,-1.422,.488),(7.214,1.604,.488),.254,"oil",18)
    p.box((6.839,1.639,.496),(1.322,.382,.664),"carbon",.083)
    p.bind("tag_clip")
    p.box((.514,0,1.722),(13.873,1.638,1.293),"graphite",.133)
    p.box((-6.012,0,1.689),(.864,1.778,1.441),"magwell",.122)
    p.box((6.883,0,1.703),(1.131,1.786,1.408),"magwell",.101)
    p.box((.428,0,2.291),(11.998,1.425,.318),"resin",.074)
    for s in (-1,1):
        p.box((.449,s*.801,1.714),(11.965,.11,.986),"resin",.043)
        p.box((.349,s*.858,1.484),(10.865,.087,.134),"graphite",.029)
        for i in range(4):
            x=-4.171+i*2.881
            p.box((x,s*.879,1.856),(.237,.06,.432),"oil",.026)
            p.box((x,s*.912,1.879),(.132,.043,.251),"amber_case",.017)
        for i in range(6):
            p.box((-6.044+.144*i,.841*s,1.984),(.072,.144,.527),"keel",.022)
    p.bind()
    p.side([(8.049,1.907),(8.253,3.376),(9.132,3.819),(12.462,3.793),
            (14.671,2.102)],1.796,"forest")
    p.box((10.212,0,3.591),(6.467,1.483,.496),"graphite",.122)
    for s in (-1,1):
        p.disc(8.879,.926*s,2.766,.164,s)
        p.vent(10.682,2.678,.914,2.217,.658,s,"jasper")
    p.bind("tag_sight_on")
    # Keep both ends concentric with the pitched iron-sight animation.
    for x,outer,cut,width in ((6.381,1.199,.898,.683),(6.256,1.236,.947,.232),
                              (8.242,1.096,.857,1.196),(10.459,1.061,.841,1.131),
                              (12.817,1.183,.928,1.282),(14.303,1.206,.949,.29)):
        z=4.9176+.02049*x
        p.ring(x,z,outer,cut,width,"graphite",44)
        p.ring(x-width,z,outer+.049,outer-.066,.062,"brushed",40)
    for j in range(9):
        x=6.874+j*.367
        p.ring(x,4.9176+.02049*x,1.102,1.041,.051,"oil",36)
    p.box((10.723,0,4.016),(4.118,1.316,.533),"carbon",.084)
    p.box((13.227,0,4.783),(.117,.086,.847),"black",.021)
    p.box((13.158,0,5.135),(.048,.074,.112),"amber",.019)
    for s in (-1,1):
        p.box((12.633,s*.648,5.178),(.054,.641,.037),"black")
        p.box((12.58,s*.474,5.188),(.051,.046,.078),"light")
        p.tube((11.471,.93*s,5.148),(11.471,1.354*s,5.148),
               .409,"graphite",18,bevel=.076)
    p.bind()
    p.reflex(9.83,3.803,5.202,tube=False)
    p.shroud(15.981,18.028,.717,.451,"graphite")
    p.shroud(16.184,16.96,.717,.581,"brushed")
    p.breech(17.982,18.836,0,.717,.516,.208,"oil",24)
    p.skin(out,"bw_g11",.876,(-9.814,0,-1.77),ratio=4)


if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (enfield, type25, smr, fad, type95, g11,):
        design(destination)
