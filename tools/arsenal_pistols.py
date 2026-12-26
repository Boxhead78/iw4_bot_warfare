"""Six original fixed-finish sidearms for the mounted IW4 hand animations."""
import sys
from pathlib import Path
from math import cos, sin, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_vintage import Rifle, FINISH  # noqa: E402

FINISH.update({
    "tanned": ((.164, .056, .025), .231, .486),
    "henna": ((.094, .023, .013), .217, .514),
    "oxide": ((.034, .04, .045), .437, .388),
    "flake": ((.088, .096, .101), .497, .346),
    "graphite": ((.042, .046, .044), .31, .495),
    "nylon": ((.028, .028, .027), .132, .627),
    "braid": ((.019, .019, .018), .107, .706),
    "sandstone": ((.178, .134, .081), .212, .506),
    "linen": ((.096, .071, .044), .122, .567),
    "moss": ((.064, .074, .054), .152, .654),
    "petrol": ((.037, .046, .055), .365, .412),
    "mica": ((.112, .11, .103), .473, .392),
})


class Pistol(Rifle):
    def __init__(self, tip, bore, plane=(1.8324, .00205), width=.57,
                 clip=(-1.47, .08, -1.36), extension=True):
        super().__init__()
        self.tip = tip
        self.bore = bore
        self.axis, self.tilt = plane
        self.width = width
        self.socket("tag_flash", (tip, 0, bore))
        self.socket("tag_brass", (-.41, -.249, bore+.221))
        self.socket("j_bolt", (-1.23, .074, 1.676))
        self.socket("tag_clip", clip)
        self.socket("tag_silencer", (tip-.211, 0, bore))
        if extension:
            self.socket("tag_xmags", (-2.03, 0, -3.39))
            self.parents = {"tag_xmags": "tag_clip"}

    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        if all(v[0] < -1.694 for v in rows[0]) and any(v[0] > -4.31 for v in rows[0]):
            for i in range(base, len(self.vertices)):
                self.density[i] = max(3.606, self.density[i])

    def grip(self, depth, lean, w, base, face, edge, ribs, rounded=False):
        heel = -1.148 - lean*depth
        self.side([(-2.482,.582),(.021,.345),(-.319,-.317),(-.486,-.74),
                   (heel+.886,-depth+.137),(heel+.796,-depth),
                   (heel-.833,-depth),(heel-1.071,-depth+.25),
                   (-2.241,-.438),(-2.458,-.06)],w*1.83,base)
        self.ribbon((-2.207,-.462),(heel-.976,-depth+.216),.198,w*1.536,edge)
        self.ribbon((-.483,-.621),(heel+.86,-depth+.021),.221,w*1.395,base)
        for s in (-1,1):
            self.side([(-2.164,-.214),(-1.007,-.234),(-.658,-.643),
                       (heel+.745,-depth+.329),(heel+.515,-depth+.149),
                       (heel-.719,-depth+.133),(heel-.939,-depth+.298)],
                      .166,face,s*w*.895)
            for i in range(ribs):
                z = -.798-i*(depth-1.199)/ribs
                x = -1.254+lean*z
                self.ribbon((x-.59,z+.045),(x+.572,z-.044),.037,.018,edge,s*(w*.895+.086))
            if rounded:
                self.disc(-1.352-.749*lean, s*(w*.895+.076),-.637,.105,s)
                self.disc(heel-.156,s*(w*.895+.072),-depth+.484,.114,s)
        if not rounded:
            for i in range(3):
                z=-.946-.706*i
                x=-.318+lean*z
                self.box((x,0,z),(.247,1.412*w,.243),edge,.079)
        for i in range(11):
            z=-1.477-.123*i
            self.box((-2.119+lean*z,0,z),(.126,1.341*w,.055),face,.023)
        return heel

    def magazine(self, depth, heel, key, lip, body, addition=.61):
        self.bind("tag_clip")
        self.ribbon((-1.194,.229),(heel,-depth),1.376,.713,body)
        self.box((heel,0,-depth+.089),(1.754,.89,.147),key,.046)
        self.box((heel-.013,0,-depth-.073),(1.859,.974,.194),lip,.059)
        for side in (-1,1):
            for i in range(4):
                z=-depth+.54+i*.626
                x=heel+(-1.194-heel)*(z+depth)/depth-.422
                self.tube((x,.34*side,z),(x,.369*side,z),.083,"dark",12)
                self.tube((x,.354*side,z),(x,.371*side,z),.042,"brass",10)
            self.box((heel,side*.482,-depth-.074),(1.343,.062,.058),key,.022)
        if addition:
            self.bind("tag_xmags")
            self.ribbon((heel,-depth-.048),(heel-addition*.247,-depth-addition),
                        1.697,.942,key)
            self.box((heel-addition*.247,0,-depth-addition-.023),(1.929,1.096,.218),lip,.052)
            for i in range(3):
                z=-depth-.122-addition*i*.263
                self.box((heel-.074,0,z),(1.772,.997,.065),lip,.016)
        self.bind()

    def guard(self, lead, h, metal, key, raked=False):
        # The inside edge follows the index finger through both firing poses.
        tail = lead - (.213 if raked else -.091)
        self.ribbon((-.486,-h),(tail-.162,-h),.146,.422,metal)
        self.ribbon((tail-.199,-h),(tail,-h+.168),.144,.422,metal)
        self.ribbon((tail,-h+.142),(lead,.179),.157,.421,metal)
        self.ribbon((.284,.232),(.148,-.211),.183,.253,key)
        self.ribbon((.167,-.216),(.419,-h+.152),.179,.261,key)
        self.ribbon((.435,-h+.158),(.602,-h+.132),.132,.262,key)
        self.box((-.461,.557,-.339),(.356,.138,.255),key,.054)
        for i in range(4):
            self.box((-.574+.077*i,.629,-.343),(.028,.035,.149),metal,.014)
        if raked:
            for i in range(4):
                self.box((lead-.011-i*.031,0,-.074-i*.126),(.116,.398,.056),key,.013)

    def back(self, rear, center, r, color):
        self.tube((rear+.096,0,center),(rear-.031,0,center),r,color,26,bevel=.021)
        self.tube((rear-.021,0,center),(rear-.038,0,center),r*.697,"dark",24)
        self.tube((rear-.037,0,center),(rear-.063,0,center),r*.285,"flake",16)

    def slide(self, tail, nose, top, base, tone, stripe, roundness=.126):
        self.bind("j_bolt")
        span = self.width
        self.box(((nose+tail)*.5,0,(top+base)*.5),(nose-tail,2*span,top-base),tone,roundness)
        self.box(((nose+tail)*.5,0,base+.051),(nose-tail-.093,span*2+.024,.106),
                 stripe,.038)
        self.box((tail-.012,0,(top+base)*.5),(.094,span*1.406,(top-base)*.89),
                 stripe,.041)
        self.back(tail-.062,self.bore+.062,.191,tone)
        for s in (-1,1):
            self.ribbon((tail+.208,base+.237),(nose-.173,base+.235),.037,.019,stripe,s*span)
            self.box((.013,s*span,base-.17),(1.314,.121,.194),"oil",.045)
            self.disc(-.447,s*(span+.035),base-.169,.099,s)
        x = -.07
        self.box((x,-span,top-.182),(1.338,.263,.408),"dark",.039)
        self.box((x,-span-.022,top-.196),(1.16,.258,.321),"flake",.069)
        self.box((x,0,top-.014),(1.206,.581,.069),"machined",.018)
        self.box((x-.119,-span-.128,top-.222),(.933,.067,.058),stripe,.018)

    def grooves(self, x, low, top, n, gap, slant, key, rise=.021):
        for s in (-1,1):
            for i in range(n):
                b=x+i*gap
                self.ribbon((b,low),(b+slant,top),gap*.557,rise*2,key,s*self.width)
                self.ribbon((b+.029,low+.014),(b+slant+.029,top-.023),
                            .013,rise*2+.006,"flake",s*self.width)

    def sights(self, rear, front, base, style, span=.087):
        a,b = (self.axis+self.tilt*x for x in (rear,front))
        self.bind("j_bolt")
        low = min(a-.147,base)
        if style == "gutter":
            for s in (-1,1):
                self.side([(rear-.107,low-.042),(rear-.062,a+.084),
                           (rear+.286,a+.057),(front-.141,b-.095),
                           (front+.127,low-.067)],
                          .081,"black",s*.221)
                self.ribbon((rear-.059,low+.051),(rear-.04,a+.025),.044,.092,"mark",s*.218)
        else:
            width = .461 if style in {"chamfer","bar"} else .365
            self.box((rear+.092,0,low),(.659,width*2+.058,.139),"deep",.035)
            for s in (-1,1):
                y=s*(span+width)*.5
                if style == "chamfer":
                    self.side([(rear-.166,low-.028),(rear-.146,a-.006),
                               (rear+.072,a+.013),(rear+.385,low+.01)],width-span,"oxide",y)
                else:
                    self.box((rear+.029,y,(a+low)*.5),(.334,width-span,a-low+.01),
                             "deep",.029)
                if style == "bar":
                    self.box((rear-.144,s*(span+.116),a-.073),(.046,.137,.033),
                             "light",.01)
                elif style != "thin":
                    self.tube((rear-.121,s*(span+.08),a-.07),
                              (rear-.187,s*(span+.08),a-.07),.039,"light",14)
        self.box((front+.048,0,base),(.634,.294,.098),"black",.027)
        self.side([(front-.097,base-.035),(front-.067,b),(front+.132,b),
                   (front+.29,base-.01)],.093 if style=="thin" else .116,"black")
        self.tube((front-.019,0,b-.073),(front-.099,0,b-.073),
                  .034 if style=="thin" else .041,"light",18)
        self.bind()

    def hammer(self, x, height, bottom, hollow=False):
        self.ribbon((x+.317,bottom),(x,height-.043),.266,.201,"panel")
        if hollow:
            for i in range(16):
                a=tau*i/16
                b=tau*(i+1)/16
                self.ribbon((x-.146+.139*cos(a),height+.139*sin(a)),
                            (x-.146+.139*cos(b),height+.139*sin(b)),.088,.243,"machined")
        else:
            self.ribbon((x+.016,height-.025),(x-.279,height+.022),.141,.267,"flake")
            for i in range(5):
                self.box((x-.271+i*.062,0,height+.083),(.026,.256,.052),"panel",.01)
        self.disc(x+.306,.119,bottom+.047,.093,1)

    def outlet(self, overlap=.406, tip_radius=.288, dark="blued"):
        h=self.bore
        start=self.tip-overlap
        self.shroud(start,self.tip-.092,h,tip_radius+.088,dark,n=24)
        self.breech(self.tip-.167,self.tip,0,h,tip_radius,.159,"machined",28)
        self.shroud(start,self.tip-.186,h-.386,.201,"oil")
        self.bind("tag_silencer")
        self.shroud(start+.065,self.tip+.51,h,.382,"machined")
        self.shroud(self.tip+.316,self.tip+4.384,h,.615,"black",n=28)
        self.shroud(self.tip+4.25,self.tip+4.49,h,.596,"panel")
        for i in range(7):
            x=self.tip+.47+i*.126
            self.shroud(x,x+.061,h,.632,"rubber")
        self.bind()


def asp(out):
    """Short slide, narrow gutter sight and inset grip windows."""
    p=Pistol(3.964,1.076,width=.491)
    heel=p.grip(3.128,.285,.502,"graphite","nylon","braid",12,True)
    p.guard(1.33,.68,"oxide","flake")
    p.side([(-2.605,.514),(-2.28,.627),(2.931,.618),(3.277,.417),
            (3.125,.229),(1.322,.113),(-.28,.075),(-2.601,.283)],.916,"oxide")
    p.box((.55,0,.574),(5.476,1.036,.19),"alloy",.055)
    for s in (-1,1):
        p.side([(-1.884,-.782),(-1.229,-.795),(-1.845,-2.691),(-2.541,-2.623)],
               .076,"flake",s*.549)
        p.ribbon((-1.54,-.891),(-2.186,-2.544),.461,.051,"dark",s*.579)
        for i in range(5):
            x=-1.52-.101*i
            z=-1.028-.333*i
            p.ribbon((x-.181,z),(x+.174,z+.075),.136,.055,"brass",s*.594)
            p.box((x-.131,s*.616,z+.024),(.061,.042,.163),"tanned",.019)
        for x,z in [(-.195,.372),(-2.131,.403)]:
            p.disc(x,.481*s,z,.121,s)
    p.ribbon((-2.384,.431),(-2.874,.657),.294,.579,"graphite")
    p.shroud(2.799,3.686,.659,.276,"oil",.23)
    p.slide(-2.459,3.747,1.617,.645,"oxide","graphite",.194)
    p.grooves(-2.164,.827,1.41,12,.112,.129,"deep")
    p.box((-1.81,.49,1.308),(.47,.135,.226),"oil",.049)
    p.disc(-1.728,.556,1.309,.091,1)
    p.box((-1.371,.544,1.243),(.643,.111,.139),"panel",.041)
    p.sights(-1.913,3.229,1.626,"gutter")
    p.magazine(3.128,heel,"oxide","rubber","alloy")
    p.outlet(.395,.241)
    p.skin(out,"bw_asp",.869,(-8.391,0,-.619))


def makarov(out):
    """Rounded heel, warm grip panels and a compact domed slide."""
    p=Pistol(4.093,1.071,width=.528)
    heel=p.grip(3.241,.212,.527,"oxide","tanned","henna",21,True)
    p.guard(1.567,.759,"oxide","flake")
    p.side([(-2.97,.623),(2.863,.678),(3.573,.573),(3.527,.19),
            (1.415,.117),(.312,.044),(-1.972,-.288),(-2.881,.122)],1.056,"petrol")
    p.box((.456,0,.57),(5.998,1.119,.165),"black",.039)
    p.shroud(1.441,3.781,.549,.276,"oxide",.243)
    for s in (-1,1):
        p.disc(-2.16,.532*s,.266,.12,s)
        p.disc(-.326,.531*s,.369,.125,s)
        for i in range(6):
            x = -1.924+.179*i
            p.ribbon((x,-.762),(x-.415,-2.674),.02,.024,"henna",s*.568)
        p.tube((-1.698,.547*s,-1.647),(-1.698,.614*s,-1.647),.433,"henna",24)
        p.tube((-1.698,.61*s,-1.647),(-1.698,.628*s,-1.647),.343,"tanned",24)
        star=[]
        for i in range(10):
            a=tau*i/10
            radius=.298 if i%2 == 0 else .127
            star.append((-1.698+radius*sin(a),-1.647+radius*cos(a)))
        p.side(star,.039,"henna",s*.636)
    p.hammer(-2.895,1.273,.705)
    p.slide(-2.621,3.862,1.583,.63,"blued","oil",.164)
    p.shroud(-2.57,3.762,1.201,.458,"petrol",n=28)
    p.grooves(-2.268,.767,1.315,14,.109,.138,"deep")
    p.box((-1.936,.548,1.276),(.775,.103,.155),"oil",.047)
    p.disc(-2.148,.572,1.313,.156,1)
    p.tube((-2.21,.526,1.483),(-2.21,.565,1.483),.051,"red",14)
    p.sights(-1.931,3.371,1.67,"thin",.093)
    p.magazine(3.241,heel,"blued","henna","flake",.554)
    p.outlet(.448,.24)
    p.skin(out,"bw_makarov",.892,(-8.449,0,-.604))


def cz75(out):
    """Sculpted frame, low narrow slide and skeletonized hammer."""
    p=Pistol(5.604,1.178,(1.8904,.01268),.529)
    heel=p.grip(3.661,.289,.587,"graphite","rubber","nylon",23,True)
    p.guard(1.704,.834,"oxide","flake",True)
    p.side([(-3.064,.767),(-2.381,.889),(3.673,.873),(4.415,.697),
            (4.257,.187),(1.589,.07),(-.521,-.009),(-2.379,-.231),
            (-2.651,.296),(-3.259,.522)],1.141,"oxide")
    p.box((.472,0,.681),(6.273,1.211,.276),"graphite",.065)
    p.shroud(2.511,5.183,.592,.296,"blued",.258)
    p.hammer(-3.136,1.295,.73,True)
    for s in (-1,1):
        p.side([(-1.935,-.452),(-1.16,-.604),(-1.988,-3.276),(-2.814,-3.171)],
               .033,"nylon",s*.614)
        for j in range(9):
            x=-1.887+j*.079
            p.ribbon((x,-.594),(x-.814,-3.166),.035,.039,"braid",s*.636)
        p.disc(-1.73,.637*s,-1.316,.289,s,"mica")
        p.disc(-2.302,.636*s,-2.819,.129,s)
        p.box((.795,.608*s,.637),(1.359,.128,.204),"oil",.03)
        p.disc(.41,.672*s,.603,.137,s)
    p.ribbon((-2.349,.494),(-1.204,.36),.245,.164,"machined",.646)
    p.disc(-2.367,.686,.491,.17,1)
    p.tube((-2.194,.591,.514),(-2.194,.668,.514),.071,"red",14)
    p.slide(-2.698,5.383,1.701,.849,"petrol","oxide",.115)
    p.shroud(-2.629,5.324,1.355,.411,"oxide",n=22)
    p.grooves(-2.454,.961,1.574,11,.111,.174,"black")
    p.grooves(3.582,.993,1.51,8,.159,.219,"black")
    p.sights(-2.301,4.918,1.754,"chamfer",.115)
    p.magazine(3.661,heel,"oxide","rubber","alloy",.84)
    p.outlet(.419,.301)
    p.skin(out,"bw_cz75",.867,(-8.489,0,-.724))


def dust_cover(p, start, end, low, top, tone, n):
    """Undercut channel and partial-length accessory rail."""
    mid = (start + end)*.5
    p.box((mid,0,(low+top)*.5),(end-start,.834,top-low),tone,.094)
    p.box((mid,0,low+.012),(end-start-.097,.739,.159),tone,.049)
    for i in range(n):
        step=(end-start-.154)/n
        x=start+.077+step*(.5+i)
        p.box((x,0,low-.063),(step*.719,1.036,.131),tone,.031)
    for s in (-1,1):
        p.ribbon((start+.084,low+.227),(end-.094,low+.224),.062,.056,"braid",s*.426)


def p99(out):
    """Moulded grip, scalloped front strap and fluted slide flats."""
    p=Pistol(4.679,1.197,width=.587)
    heel=p.grip(3.486,.275,.601,"moss","graphite","nylon",19)
    p.guard(1.882,.829,"moss","black",True)
    p.side([(-3.034,.51),(-2.828,.694),(3.923,.671),(4.343,.383),
            (4.257,.258),(1.786,.131),(.058,-.04),(-.637,-.206),(-2.644,.102)],
           1.134,"moss")
    p.ribbon((-2.718,.615),(4.196,.578),.093,1.221,"braid")
    p.box((-1.443,0,.402),(2.771,1.26,.46),"moss",.111)
    dust_cover(p,1.742,4.173,.129,.538,"moss",3)
    for s in (-1,1):
        p.side([(-1.891,-.22),(-1.477,-.296),(-1.342,-.611),
                (-1.953,-2.889),(-2.264,-3.098),(-2.54,-2.954)],
               .055,"moss",s*.631)
        for i in range(13):
            z=-.833-i*.158
            x=-1.372+z*.298
            p.box((x,.668*s,z),(.333,.033,.068),"nylon",.012,.21)
        p.disc(-1.777,s*.627,.282,.112,s)
        p.disc(.08,s*.612,.234,.082,s)
        p.box((.842,s*.592,.297),(.731,.132,.209),"nylon",.046)
        p.ribbon((-.482,-.367),(-.175,-.619),.148,.13,"black",s*.572)
        p.ribbon((1.768,.472),(3.998,.455),.067,.053,"graphite",s*.56)
    p.slide(-2.729,4.449,1.633,.615,"graphite","petrol",.195)
    p.box((-2.813,0,1.207),(.128,.68,.641),"oxide",.047)
    p.tube((-2.821,0,1.32),(-2.902,0,1.32),.125,"dark",18)
    p.tube((-2.883,0,1.32),(-2.919,0,1.32),.067,"red",14)
    p.grooves(-2.433,.811,1.45,7,.166,.224,"deep")
    for s in (-1,1):
        p.side([(.867,1.18),(3.74,1.227),(4.296,.994),
                (4.203,.857),(1.516,.864)],.061,"oxide",s*.58)
        p.ribbon((1.264,1.17),(3.529,1.182),.032,.049,"oil",s*.602)
    p.box((-1.018,.347,1.634),(1.413,.31,.093),"nylon",.031)
    p.sights(-2.13,3.892,1.653,"chamfer",.115)
    p.magazine(3.486,heel,"moss","nylon","alloy",.762)
    p.outlet(.488,.247)
    p.skin(out,"bw_p99",.868,(-8.468,0,-.624))


def fiveseven(out):
    """High swept slide and deep, long sand-coloured polymer grip."""
    p=Pistol(5.491,1.116,width=.571)
    heel=p.grip(3.686,.24,.591,"sandstone","sandstone","linen",25)
    p.guard(2.123,.932,"sandstone","braid",True)
    p.side([(-3.199,.46),(-2.87,.69),(1.481,.716),(4.94,.634),
            (5.186,.381),(5.09,.205),(2.282,.031),(-.019,-.088),
            (-.984,-.241),(-2.224,-.411),(-2.632,.02)],1.201,"sandstone")
    p.side([(-2.343,-.157),(-1.618,-.506),(-2.197,-3.574),
            (-3.119,-3.62),(-3.174,-3.295)],.952,"sandstone")
    p.ribbon((-2.389,-.424),(-3.053,-3.314),.253,1.024,"linen")
    dust_cover(p,2.117,5.047,.096,.568,"sandstone",5)
    p.box((1.064,0,.628),(7.695,1.227,.129),"braid",.04)
    for s in (-1,1):
        for j in range(6):
            z=-.984-j*.391
            p.ribbon((-1.871+.217*z,z),(-.821+.217*z,z-.16),.036,.025,"linen",.627*s)
        p.disc(-2.278,s*.592,.254,.123,s,"graphite")
        p.box((.864,.633*s,.17),(.69,.132,.248),"nylon",.043)
        p.disc(.561,.712*s,.173,.089,s)
        p.tube((.919,.592*s,.395),(.919,.657*s,.395),.067,"red",14)
        p.ribbon((1.94,.25),(4.527,.301),.078,.036,"linen",.608*s)
    p.slide(-2.998,5.255,1.604,.689,"nylon","graphite",.231)
    p.shroud(-2.727,5.179,1.171,.473,"graphite",n=28)
    for s in (-1,1):
        p.side([(-3.199,.701),(-2.88,1.524),(-2.65,1.507),
                (-2.517,.805)],.168,"nylon",s*.504)
        p.side([(.954,1.336),(4.608,1.318),(5.132,.982),
                (5.092,.872),(1.361,.877)],.049,"graphite",s*.561)
        p.ribbon((1.516,1.013),(4.493,1.003),.059,.028,"black",s*.591)
    p.grooves(-2.499,.817,1.426,9,.153,.296,"black")
    p.grooves(3.864,.826,1.294,6,.148,.271,"black")
    p.box((-3.078,0,1.213),(.161,.694,.596),"black",.062)
    p.box((-3.158,0,1.199),(.036,.488,.411),"nylon",.013)
    p.sights(-2.444,4.637,1.642,"bar",.121)
    p.magazine(3.686,heel,"linen","braid","graphite",.817)
    p.outlet(.488,.221)
    p.skin(out,"bw_fiveseven",.821,(-8.476,0,-.789))


def tac45(out):
    """High square sights, slide cuts and a contrasting steel upper."""
    p=Pistol(5.191,1.072,width=.618)
    heel=p.grip(3.721,.201,.643,"nylon","graphite","braid",24)
    p.guard(1.816,.911,"nylon","machined",True)
    p.side([(-3.087,.607),(-2.532,.693),(4.73,.672),(4.887,.478),
            (4.693,.068),(1.96,.122),(.304,-.041),(-.49,-.25),
            (-2.192,-.294),(-2.632,.172),(-2.959,.251)],1.231,"nylon")
    p.box((.829,0,.599),(7.363,1.246,.16),"braid",.037)
    dust_cover(p,1.858,4.817,.129,.505,"nylon",5)
    p.hammer(-2.983,1.185,.632,True)
    for s in (-1,1):
        p.side([(-1.833,-.458),(-.946,-.555),(-.827,-1.039),(-1.258,-3.123),
                (-1.995,-3.375),(-2.536,-3.313)],.072,"nylon",s*.638)
        for i in range(13):
            z=-1.131-i*.144
            x=-1.458+z*.213
            p.ribbon((x-.46,z-.113),(x+.467,z+.127),.053,.043,"graphite",s*.692)
            p.ribbon((x-.46,z+.113),(x+.467,z-.127),.048,.043,"graphite",s*.695)
        p.box((-1.742,.668*s,.314),(1.272,.151,.242),"oxide",.067)
        p.disc(-2.248,s*.73,.314,.144,s)
        p.disc(.827,s*.605,.357,.113,s)
        p.tube((-1.785,.582*s,.518),(-1.785,.647*s,.518),.047,"red",14)
    p.slide(-2.833,4.959,1.556,.631,"mica","oxide",.104)
    p.box((-2.881,0,1.086),(.12,.767,.774),"graphite",.044)
    p.box((-2.954,0,1.145),(.077,.469,.558),"oil",.033)
    p.grooves(-2.63,.744,1.424,11,.112,.033,"graphite")
    p.grooves(3.065,.758,1.371,8,.117,.052,"graphite")
    for s in (-1,1):
        p.ribbon((.597,1.28),(2.887,1.261),.088,.028,"oil",s*.617)
        p.box((-.823,.632*s,1.153),(.511,.049,.147),"oxide",.022)
    p.sights(-2.274,4.444,1.565,"bar",.119)
    p.magazine(3.721,heel,"nylon","rubber","alloy",.676)
    p.outlet(.489,.32)
    p.skin(out,"bw_tac45",.844,(-8.454,0,-.741))


if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (asp, makarov, cz75, p99, fiveseven, tac45,):
        design(destination)
