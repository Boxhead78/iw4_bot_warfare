"""Original compact class models, carried magazines and folding fittings."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_compacts import Compact  # noqa: E402
from arsenal_vintage import FINISH  # noqa: E402


FINISH.update({
    "polymer": ((.041, .046, .044), .175, .614),
    "frame": ((.028, .031, .032), .203, .569),
    "groove": ((.021, .023, .023), .124, .62),
    "trim": ((.083, .089, .087), .346, .476),
    "kiln": ((.19, .069, .026), .202, .494),
    "chestnut": ((.101, .034, .012), .142, .546),
    "pressed": ((.044, .049, .053), .32, .437),
    "zinc": ((.067, .072, .077), .393, .443),
    "stamped": ((.06, .058, .047), .279, .561),
    "oxide": ((.033, .031, .028), .348, .467),
    "dune": ((.142, .109, .069), .156, .565),
    "earth": ((.077, .063, .049), .162, .543),
})


class CompactGrip(Compact):
    """Sights fitted to the measured Uzi pose. The two axes differ slightly."""

    def __init__(self, tip, bore, eject, bolt):
        super().__init__()
        self.tip = tip
        self.bore = bore
        self.hands((tip,0,bore), (eject,-.76,bore+.116), (-.752,0,-1.571),
                   "j_bolt", (bolt,0,bore), (3.292,0,2.073))

    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        # The backplates are near the eye even though the shoulder rests
        # are behind it. Give those small parts their own share of the atlas.
        if self.markers[-1][1] not in self.visible | {"tag_red_dot"}:
            left = min(v[0] for v in rows[0])
            right = max(v[0] for v in rows[0])
            if -8.32 < left and right < -2.74:
                for i in range(base, len(self.vertices)):
                    self.density[i] = max(4.21, self.density[i])

    def back_pin(self, x, y, z, size):
        self.tube((x+.05,y,z), (x-.028,y,z), size, "deep", 20, bevel=.016)
        self.tube((x-.017,y,z), (x-.063,y,z), size*.81, "trim", 20, bevel=.015)
        self.tube((x-.057,y,z), (x-.067,y,z), size*.494, "black", 6)

    def sights(self, rear, front, top, ledge, mount, style):
        # The iron and reflex zeros use the two separate measured poses.
        back = 3.462-.02503*rear
        high = 3.462-.02503*front
        self.bind("tag_sight_on")
        if style in {"fold", "hood"}:
            self.ribbon((rear+.056,top+.137),(rear,back-.454),.394,1.08,"pressed")
            for side in (-1, 1):
                self.ribbon((rear+.498,top+.072),(rear+.081,back-.359),.188,.141,"oil",.536*side)
                self.back_pin(rear-.196,.381*side,back-.664,.088)
            for i in range(3):
                self.box((rear-.178,0,back-.551-i*.11),(.061,.443,.066),"deep",.014)
            self.notch(rear, top, back, .194 if style == "fold" else .244)
        elif style == "ramp":
            self.leaf(rear,top,back,.258)
        elif style == "sheet":
            # Rolled perforation in a broad stamped rear plate.
            self.box((rear,0,top+.033),(.528,1.267,.236),"oxide",.067)
            self.box((rear,0,(back+top-.237)*.5),(.218,1.097,back-top-.237),"stamped",.056)
            self.ring(rear,back,.48,.353,.078,"stamped",44)
            self.ring(rear-.081,back,.447,.352,.023,"oxide",44)
            for side in (-1,1):
                self.ribbon((rear+.057,top+.148),(rear+.069,back-.034),.301,.132,
                            "oxide",.485*side)
                self.back_pin(rear-.113,.337*side,back-.536,.092)
        else:
            self.box((rear,0,top+.063),(1.392,1.409,.34),"slate",.081)
            self.box((rear,0,(top+back-.224)*.5),(.511,.615,back-top-.224),"frame",.071)
            self.ring(rear,back,.407,.288,.128,"frame",44)
            self.ring(rear-.13,back,.381,.289,.039,"trim",44)
            self.back_pin(rear-.257,0,back-.558,.112)
            for side in (-1,1):
                self.ribbon((rear+.141,top+.169),(rear-.037,back+.184),.493,.142,
                            "frame",.635*side)
                self.box((rear-.273,.644*side,back-.024),(.046,.089,.092),"mark",.019)
                self.disc(rear,.694*side,top+.149,.16,side)
        self.bind("tag_sight_on")
        if style == "hood":
            self.closed_post(front,high,ledge,.612)
        elif style in {"sheet", "ramp"}:
            self.box((front,0,ledge+.1),(.829,.831,.227),"oil",.056)
            self.ribbon((front-.089,ledge+.113),(front,high-.169),.248,.193,"oxide")
            self.box((front,0,high-.198),(.173,.118,.414),"black",.016)
            if style == "sheet":
                for side in (-1,1):
                    self.ribbon((front+.062,ledge+.102),(front-.071,high+.369),
                                .389,.079,"stamped",.459*side)
            else:
                self.box((front-.093,0,high-.091),(.028,.087,.07),"mark",.01)
        else:
            self.cap(front, ledge, high, .399 if style == "fold" else .513)
        self.bind()
        self.reflex(mount,top,3.686+mount*.00093)
        self.quiet(self.tip,self.bore)

    def magazine(self, drop, tilt, shell, pad, tall, ribs):
        # The magazine spine continues through the grip. The foot extension
        # follows tag_clip during the empty and tactical reload tracks.
        self.bind("tag_clip")
        x = -.649
        z = -drop
        tail = z-tall
        width = 1.409 if ribs < 3 else 1.525

        def point(d):
            return x+tilt*(-d-.089)

        def casing(a, b, depth, width_y, key):
            p,q = point(a), point(b)
            r = depth*.5
            self.side([(p-r,a), (p+r,a), (q+r,b), (q-r,b)], width_y, key)

        casing(.413,z,width,.949,shell)
        for side in (-1,1):
            for i in range(ribs):
                k = -.425 + i*.849/max(1,ribs-1)
                self.ribbon((point(-.586)+k,-.586),(point(z+.171)+k,z+.171),
                            .103,.04,pad,.486*side)
            for i in range(4):
                t=z+.532+i*.379
                self.tube((point(t)-.524,side*.466,t),(point(t)-.524,side*.508,t),
                          .063,"black",12)
        casing(z+.193,z-.072,width+.148,1.086,pad)
        casing(z+.038,z-.093,width+.178,1.123,"shadow")
        self.bind("tag_xmags")
        casing(z+.058,tail,width+.02,.997,shell)
        for k in range(3):
            y=z-.24-k*tall*.174
            casing(y,y-.071,width+.078,1.046,pad)
        casing(tail+.178,tail-.089,width+.202,1.148,"rubber")
        self.bind()

    def hold(self, tilt, color, grip, rib, lower=4.414):
        bottom = -.659+tilt*(lower-.089)
        self.side([(-1.749,.338),(.614,.183),(.346,-.841),
                   (bottom+1.044,-lower+.22),(bottom+.961,-lower),
                   (bottom-1.026,-lower-.074),(-1.632,-.738)],1.393,color)
        self.box((bottom,0,-lower+.081),(2.078,1.485,.312),color,.071)
        for s in (-1,1):
            self.side([(-1.573,-.574),(-.109,-.673),(bottom+.762,-lower+.431),
                       (bottom-.782,-lower+.294)],.112,grip,s*.704)
            for k in range(11):
                z=-.967-k*.248
                x=-.636-tilt*z
                self.ribbon((x-.678,z),(x+.603,z-.036),.083,.062,rib,.772*s)
            self.disc(-.821+tilt*2.114,.788*s,-2.059,.172,s)
            self.disc(-.634+tilt*3.556,.791*s,-3.563,.108,s)
        self.ribbon((-.071,-1.651),(1.918,-1.557),.147,.559,"blued")
        self.ribbon((1.875,-1.558),(2.143,-1.384),.153,.553,"blued")
        self.ribbon((2.112,-1.433),(2.288,.057),.186,.556,"blued")
        self.ribbon((.795,.104),(.643,-.658),.192,.243,"machined")
        self.ribbon((.637,-.622),(.887,-1.116),.177,.243,"machined")
        self.box((bottom-.877,0,-lower+.38),(.376,1.516,.395),"shadow",.066)

    def nose(self, start, key, ribbed=True):
        h = self.bore
        end = self.tip
        self.shroud(start,end-.47,h,.396,key)
        self.shroud(start-.052,start+.423,h,.593,"oil")
        if ribbed:
            for k in range(6):
                x = start+.074+k*.101
                self.shroud(x,x+.057,h,.609,"shadow")
        self.breech(end-.847,end,0,h,.441,.197,"blued",28)

    def rail(self, start, end, top, key, teeth=23):
        self.box(((start+end)*.5,0,top-.199),(end-start,.984,.278),key,.056)
        step=(end-start)/teeth
        for k in range(teeth):
            x=start+step*(k+.5)
            self.box((x,0,top-.072),(step*.617,1.144,.188),key,.034)

    def port(self, left, right, y):
        h = self.bore+.164
        size=right-left
        center=(left+right)*.5
        self.box((center,-y,h),(size,.143,.856),"black",.062)
        self.bind("j_bolt")
        self.box((center+.054,-y-.052,h-.017),(size-.219,.148,.659),"oil",.059)
        self.box((center+.072,-y-.121,h+.162),(size-.377,.046,.078),"slate",.02)
        self.box((left+.331,-y-.132,h),(.284,.055,.548),"shadow",.021)
        self.bind()

    def forward(self, x, top, color, low, lean, height):
        bottom = x+lean
        self.side([(x-.815,top),(x+.813,top),(bottom+.684,top-height+.17),
                   (bottom+.451,top-height),(bottom-.733,top-height),
                   (bottom-.869,top-height+.473)],1.326,color)
        self.box((x,0,top-.181),(1.895,1.61,.737),"shadow",.111)
        self.tube((x,-.916,top-.247),(x,.916,top-.247),.232,low,18,bevel=.049)
        for side in (-1,1):
            self.disc(x,.898*side,top-.241,.144,side)
            for i in range(10):
                fraction = .24+i*.07
                z=top-height*fraction
                a=x+lean*fraction
                self.ribbon((a-.676,z),(a+.584,z),.084,.055,low,.662*side)
        self.box((bottom,0,top-height+.06),(1.704,1.459,.349),low,.088)

    def telescopic(self, center, back, z, width, finish, tall):
        for s in (-1,1):
            self.box(((center+back)*.5,s*width,z), (center-back,.254,.413), "blued",.055)
            for i in range(5):
                self.box((center-.739-i*.748,s*(width+.126),z),(.219,.048,.161),"black",.016)
        self.box((back-.061,0,z),(1.398,width*2.186,.773),finish,.113)
        self.box((back-.771,0,z-1.304),(.534,1.458,3.892),finish,.126)
        self.box((back-1.029,0,z-1.29),(.394,1.541,4.153),"rubber",.133)
        self.ribbon((back-.531,z-2.65),(back+2.036,z-.287),.528,.773,finish)
        self.ribbon((back-.513,z-2.16),(back+.084,z-1.581),.317,1.03,"shadow")
        for i in range(10):
            self.box((back-1.224,0,z+.378-i*.363),(.092,1.428,.128),"frame",.036)
        for s in (-1,1):
            self.disc(back-.69,s*.733,z-2.537,.18,s)
            self.disc(back-.562,s*width,z,.13,s)
        if tall:
            self.ribbon((back-.59,z+.433),(back+2.442,z+.469),.293,1.271,finish)


def mp7(out):
    """Compact gas-operated profile with a twin-rod shoulder rest and folding grip."""
    p=CompactGrip(11.538,1.266,.721,-2.636)
    p.hold(-.128,"frame","polymer","groove")
    p.magazine(6.869,-.128,"frame","trim",1.852,3)
    p.telescopic(-2.154,-8.948,1.307,.862,"polymer",True)
    p.side([(-4.984,1.975),(-4.436,2.079),(9.052,2.065),(9.735,1.536),
            (9.456,.274),(8.945,-.184),(3.124,-.237),(2.776,-.651),
            (1.977,-.233),(-1.892,-.323),(-2.612,.17),(-4.883,.519)],1.74,"polymer")
    p.box((2.323,0,1.306),(14.568,1.781,1.313),"frame",.133)
    p.rail(-4.929,9.24,2.262,"frame",36)
    p.box((-4.806,0,1.434),(.599,1.941,1.176),"polymer",.117)
    p.box((-5.063,0,1.874),(.48,2.336,.539),"groove",.094)
    for s in (-1,1):
        p.box((-2.937,s*.915,.667),(3.211,.095,.493),"frame",.043)
        p.box((-3.033,s*.946,.772),(2.905,.06,.147),"groove",.021)
        p.box((6.211,s*.932,.912),(5.813,.204,1.233),"groove",.056)
        for k in range(14):
            p.box((3.507+k*.412,s*1.065,.925),(.238,.14,1.293),"frame",.026)
        for x in (4.508,7.838):
            p.disc(x,1.087*s,.89,.179,s)
        for x,z in [(-4.406,.997),(-2.083,.372),(.595,.052),(2.754,.572)]:
            p.disc(x,.868*s,z,.123,s)
        p.ribbon((-1.947,-.079),(-1.086,.373),.317,.198,"groove",s*.934)
        p.box((-1.703,s*1.037,-.004),(.611,.141,.227),"frame",.042)
        p.box((-1.316,s*1.016,.512),(.177,.024,.088),"mark")
        p.box((-1.015,s*1.017,.497),(.127,.024,.095),"red")
        p.ribbon((1.853,.054),(2.136,.349),.188,.055,"trim",s*.885)
        p.box((8.791,s*.882,1.772),(.541,.157,.171),"groove",.048)
    p.port(-.649,2.735,.889)
    p.forward(6.079,-.139,"polymer","frame",-.107,3.738)
    p.tube((8.559,0,-.157),(8.814,0,-.689),.142,"frame",12)
    p.box((6.848,0,-.205),(4.694,1.528,.258),"frame",.048)
    p.nose(9.162,"blued",False)
    p.shroud(10.47,11.353,1.266,.535,"shadow")
    for k in range(5):
        a=tau*k/5
        p.tube((10.682,.492*cos(a),1.266+.492*sin(a)),(11.415,.492*cos(a),1.266+.492*sin(a)),
               .085,"blued",10)
    # Recessed paddle and grip serrations on the T-shaped handle.
    p.box((-5.278,0,1.876),(.168,1.153,.372),"frame",.051)
    p.box((-5.358,0,1.88),(.042,.898,.223),"groove",.019)
    for s in (-1,1):
        for i in range(5):
            p.box((-5.307,(.589+.102*i)*s,1.873),(.071,.064,.369),"trim",.022)
        p.back_pin(-5.122,.673*s,1.298,.122)
    p.sights(-3.251,8.483,2.277,2.243,2.091,"fold")
    p.skin(out,"bw_mp7",.986,(-10.264,0,-2.017),ratio=2)


def pm9(out):
    """Slim pressed shell, hooded front post, twin wood panels and a short muzzle shroud."""
    p=CompactGrip(9.539,1.379,.333,-1.329)
    p.hold(-.068,"pressed","kiln","chestnut",4.482)
    p.magazine(7.295,-.068,"pressed","blued",1.949,2)
    p.box((1.235,0,.345),(12.187,1.602,1.249),"pressed",.195)
    p.box((1.237,0,1.378),(12.367,1.752,1.967),"zinc",.255)
    p.box((1.231,0,2.165),(11.759,1.066,.347),"pressed",.08)
    p.box((-4.828,0,1.227),(.642,1.893,2.324),"oil",.185)
    for s in (-1,1):
        p.ribbon((-4.698,.803),(6.74,.81),.155,.083,"pressed",.896*s)
        p.box((1.626,s*.895,1.097),(9.403,.042,.084),"blued",.016)
        for i in range(3):
            p.box((3.059+i*.96,s*.857,1.798),(.669,.11,.342),"deep",.053)
        p.box((.342,s*.825,.268),(4.492,.176,.663),"pressed",.061)
        p.ribbon((-1.362,.416),(.286,.416),.123,.067,"black",s*.917)
        p.disc(-.583,s*.935,.47,.194,s)
        p.disc(1.659,s*.912,.246,.108,s)
        p.disc(-3.218,s*.879,1.773,.139,s)
        for k in range(5):
            p.ribbon((-1.553+k*.142,-3.824),(-1.141+k*.144,-.931),.055,.052,
                     "kiln" if k%2 else "chestnut",s*.786)
    p.forward(5.036,.081,"kiln","chestnut",.492,4.112)
    p.box((5.494,0,.094),(3.111,1.81,.452),"blued",.081)
    for s in (-1,1):
        p.disc(5.314,s*.695,-2.107,.194,s)
        p.disc(5.477,s*.692,-3.396,.142,s)
    p.port(-1.431,1.985,.902)
    p.bind("j_bolt")
    p.box((-1.585,0,2.455),(1.358,.831,.257),"blued",.088)
    for s in (-1,1):
        p.box((-1.598,.509*s,2.496),(.828,.399,.381),"oil",.079)
    p.bind()
    p.nose(7.052,"pressed")
    p.shroud(7.788,9.333,1.379,.61,"pressed")
    for k in range(6):
        a=tau*k/6
        p.tube((8.195,.546*cos(a),1.379+.546*sin(a)),(8.911,.546*cos(a),1.379+.546*sin(a)),
               .127,"black",10)
    p.box((-5.151,0,1.283),(.164,1.572,1.849),"pressed",.079)
    p.box((-5.21,0,1.539),(.102,1.157,.925),"blued",.045)
    p.tube((-5.232,0,1.562),(-5.329,0,1.562),.394,"pressed",28,bevel=.03)
    p.back_pin(-5.331,0,1.562,.239)
    for s in (-1,1):
        p.back_pin(-5.234,.593*s,.713,.136)
        p.back_pin(-5.236,.62*s,1.969,.087)
    p.sights(-3.997,6.359,2.284,2.245,2.352,"hood")
    p.skin(out,"bw_pm9",1.011,(-10.356,0,-1.983),ratio=2)


def mac11(out):
    """Box-section compact with a sliding wire stock and a loose sling loop."""
    p=CompactGrip(8.457,1.421,.624,-1.617)
    p.hold(-.101,"oxide","rubber","deep",4.327)
    p.magazine(6.649,-.101,"pressed","oxide",1.979,2)
    p.box((.381,0,1.558),(11.816,1.806,1.766),"stamped",.139)
    p.box((.387,0,.393),(11.626,1.991,1.09),"oxide",.083)
    p.box((.462,0,.613),(11.443,2.053,.662),"stamped",.051)
    p.box((-5.478,0,1.079),(.336,1.925,2.186),"pressed",.095)
    for s in (-1,1):
        p.box((-5.34,s*.578,.247),(7.025,.392,.478),"oxide",.098)
        p.tube((-9.547,s*.537,.228),(-4.907,s*.537,.228),.146,"pressed",16)
        p.tube((-9.516,s*.537,.224),(-11.807,s*.741,1.273),.132,"pressed",14)
        p.tube((-11.79,s*.741,1.272),(-12.243,s*.819,-2.61),.148,"pressed",14)
        p.tube((-12.221,s*.819,-2.587),(-9.407,s*.54,.251),.124,"pressed",14)
        p.ribbon((-4.764,.714),(-1.704,.698),.149,.068,"deep",1.022*s)
        p.box((-3.372,s*1.081,.697),(.366,.097,.385),"oxide",.041)
        p.tube((-2.974,s*.998,.081),(-2.974,s*1.226,.075),.254,"oil",16)
        for x,z in [(4.547,.584),(1.54,.608),(-1.763,.521),(-4.114,.394)]:
            p.disc(x,1.037*s,z,.141,s)
        for i in range(7):
            p.box((3.541+i*.266,s*.907,1.606),(.171,.021,.393),"oxide",.008)
        p.box((-3.393,s*.919,1.764),(1.445,.029,.405),"oxide",.012)
        for i in range(8):
            p.box((-3.924+i*.151,s*.941,1.777),(.061,.012,.188),"trim")
    for x,z in [(-12.244,-2.61),(-11.809,1.268)]:
        p.tube((x,-.814,z),(x,.814,z),.154,"oil",18)
    p.port(-.451,2.984,.926)
    p.selector(.699,.325,1.027)
    p.box((-.079,0,2.417),(5.753,.504,.183),"oxide",.078)
    p.bind("j_bolt")
    p.tube((-1.913,0,2.405),(-1.913,0,2.842),.353,"pressed",24)
    p.tube((-1.913,0,2.764),(-1.913,0,2.987),.493,"oxide",24,bevel=.049)
    for k in range(20):
        a=k*tau/20
        x,y=-1.913+.489*cos(a),.489*sin(a)
        p.tube((x,y,2.819),(x,y,2.947),.032,"oil",7)
    p.bind()
    p.tube((6.048,0,.281),(6.169,0,-.469),.179,"oxide",14)
    p.tube((6.167,-.53,-.438),(6.167,.531,-.438),.112,"oil",14)
    for side in (-1,1):
        p.tube((6.18,side*.463,-.464),(6.451,side*.463,-.904),.078,"oil",10)
    p.tube((6.441,-.46,-.897),(6.441,.46,-.897),.07,"oil",10)
    path=[(6.403,-.816),(6.832,-1.817),(7.193,-3.546),(7.559,-4.785),
          (7.468,-4.969),(7.147,-4.736),(6.802,-3.028),(6.461,-2.038),(6.332,-.857)]
    for a,b in zip(path,path[1:]):
        p.ribbon(a,b,.096,.706,"rubber")
    p.box((6.581,0,-1.513),(.381,.754,.463),"black",.081)
    p.nose(6.136,"pressed")
    for i in range(8):
        x=7.082+i*.133
        p.shroud(x,x+.061,1.421,.453,"oxide")
    p.box((-5.655,0,1.076),(.124,1.621,1.903),"oxide",.061)
    p.tube((-5.704,0,1.362),(-5.748,0,1.362),.345,"pressed",24,bevel=.015)
    p.tube((-5.747,0,1.362),(-5.752,0,1.362),.248,"deep",24)
    p.box((-5.75,0,1.373),(.03,.397,.088),"oxide",.012)
    for s in (-1,1):
        p.back_pin(-5.722,.556*s,1.827,.11)
        p.box((-5.6,s*.546,.479),(.336,.549,.342),"oxide",.068)
    p.sights(-4.986,5.637,2.418,2.235,2.239,"sheet")
    p.skin(out,"bw_mac11",.982,(-10.207,0,-2.137),ratio=2)


def pm63(out):
    """Exposed slide, rounded tip and folded sheet-metal shoulder stay."""
    p=CompactGrip(8.401,1.287,.048,-1.361)
    p.hold(-.223,"zinc","chestnut","pressed")
    p.magazine(5.773,-.223,"pressed","oxide",1.556,1)
    p.side([(-5.171,.877),(7.296,.764),(7.833,.389),(7.644,-.198),
            (2.116,-.376),(.359,-.735),(-2.017,-.36),(-5.016,.031)],1.554,"pressed")
    p.bind("j_bolt")
    p.box((.721,0,1.384),(12.758,1.716,1.43),"zinc",.237)
    p.shroud(-5.797,6.531,1.691,.771,"pressed",.738,26)
    p.box((-5.578,0,1.391),(.637,1.806,1.351),"oil",.171)
    for s in (-1,1):
        for i in range(13):
            x=-4.836+i*.172
            p.ribbon((x,1.041),(x+.218,1.884),.073,.089,"shadow",s*.824)
        p.box((2.319,s*.868,1.157),(7.754,.041,.129),"oil",.024)
        p.box((4.416,s*.879,1.572),(3.277,.081,.29),"trim",.034)
        p.box((4.391,s*.921,1.562),(2.816,.033,.128),"deep",.012)
    p.bind()
    for s in (-1,1):
        p.ribbon((-4.827,.396),(-2.22,.325),.327,.161,"oil",.833*s)
        p.ribbon((-4.909,.472),(-9.764,.637),.221,.152,"zinc",.794*s)
        p.ribbon((-9.714,.637),(-11.284,.27),.388,.179,"pressed",.824*s)
        p.ribbon((-11.269,.324),(-11.841,-1.363),.551,.302,"pressed",.807*s)
        p.disc(-10.871,.912*s,.357,.167,s)
        p.disc(-3.931,.936*s,.37,.11,s)
        for x in (-1.657,.358,2.311,5.872):
            p.disc(x,.781*s,.186,.139,s)
    p.box((-11.724,0,-.84),(.417,1.841,1.498),"pressed",.098,.214)
    p.selector(-1.009,.343,.784)
    p.port(-.821,1.825,.836)
    p.forward(5.387,.121,"chestnut","oxide",.828,2.569)
    p.nose(6.827,"zinc",False)
    p.side([(6.529,.952),(7.963,.527),(8.604,.546),(9.061,.876),
            (8.789,.219),(8.342,.073),(6.6,.21)],1.17,"zinc")
    p.bind("j_bolt")
    p.tube((-5.786,0,1.703),(-5.976,0,1.703),.604,"pressed",26,bevel=.037)
    p.tube((-5.957,0,1.703),(-6.017,0,1.703),.416,"oil",26,bevel=.024)
    p.back_pin(-6.016,0,1.703,.227)
    for s in (-1,1):
        p.back_pin(-5.893,.613*s,1.041,.097)
    p.bind()
    p.sights(-4.34,6.303,2.286,2.142,1.947,"ramp")
    p.skin(out,"bw_pm63",.979,(-10.119,0,-2.059),ratio=2)


def msmc(out):
    """Ribbed two-tone shell with a long upper rib and a scalloped fore-end."""
    p=CompactGrip(13.167,1.34,.857,-1.841)
    p.hold(-.179,"frame","earth","dune")
    p.magazine(6.191,-.179,"frame","oxide",1.784,3)
    p.telescopic(-1.591,-9.489,1.236,.881,"earth",False)
    p.side([(-5.257,.328),(-5.184,2.067),(-4.524,2.176),(8.716,2.197),
            (10.47,1.953),(10.908,1.189),(9.837,.725),(2.914,.567),(2.506,-.181),
            (1.773,-.272),(-.686,-.364),(-2.542,.014)],1.893,"dune")
    p.box((2.389,0,1.824),(14.482,1.966,.717),"earth",.166)
    p.box((-5.061,0,1.047),(.692,2.051,1.68),"frame",.133)
    p.rail(-4.399,9.521,2.396,"stamped",32)
    p.side([(2.541,.968),(10.357,1.224),(9.873,-.027),(9.078,-.325),
            (8.489,-.899),(7.865,-.811),(7.456,-.427),(5.647,-.226),
            (3.686,-.463),(2.454,-1.093),(2.127,-.702)],2.047,"earth")
    for s in (-1,1):
        p.box((6.274,s*1.024,.793),(6.796,.143,.633),"dune",.067)
        for k in range(13):
            x=3.485+k*.428
            p.ribbon((x-.184,-.038),(x+.071,.956),.162,.125,"dune",s*1.095)
        for k in range(6):
            p.box((4.157+k*.836,s*.978,1.828),(.473,.066,.243),"black",.031)
        p.box((-2.462,.961*s,.93),(3.948,.124,.574),"frame",.054)
        p.box((-2.457,1.029*s,.931),(2.824,.074,.148),"shadow",.027)
        p.box((-3.126,s*1.071,.956),(.63,.122,.383),"stamped",.058)
        p.disc(-4.357,s*1.033,.948,.183,s)
        p.disc(-.475,s*.948,.312,.139,s)
        p.disc(1.946,s*.949,.271,.151,s)
        p.disc(3.127,s*1.107,.712,.154,s)
        p.ribbon((-2.172,.161),(-1.271,.429),.246,.212,"frame",s*.993)
        for k in range(4):
            p.box((-.841+k*.133,s*.967,.769),(.051,.016,.119),"mark")
    p.port(.288,3.669,1.008)
    p.bind("j_bolt")
    p.box((-1.355,1.278,1.406),(.694,.739,.351),"frame",.062)
    p.bind()
    p.nose(10.429,"shadow")
    p.shroud(11.504,12.891,1.34,.574,"frame")
    for i in range(3):
        p.shroud(11.729+i*.441,11.798+i*.441,1.34,.613,"blued")
    p.box((-5.387,0,1.216),(.164,1.744,1.078),"earth",.073)
    p.box((-5.475,0,1.301),(.144,1.168,.614),"frame",.051)
    for i in range(4):
        p.box((-5.55,0,1.076+i*.146),(.041,.918,.077),"polymer",.015)
    for s in (-1,1):
        p.back_pin(-5.468,.691*s,1.496,.104)
    p.sights(-3.676,9.329,2.354,2.154,2.943,"guard")
    p.skin(out,"bw_msmc",.973,(-10.276,0,-1.941),ratio=2)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    mp7(target)
    pm9(target)
    mac11(target)
    pm63(target)
    msmc(target)
