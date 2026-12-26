"""Compact IW4 rigs with front magazines and distinct folded shoulder fittings."""
from pathlib import Path
from math import cos, sin, tau
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_machine import CompactGrip, Compact, FINISH  # noqa: E402

FINISH.update({
    "parker": ((.074, .081, .079), .411, .36),
    "blacked": ((.018, .021, .023), .25, .495),
    "resin": ((.029, .028, .023), .106, .61),
    "cord": ((.048, .052, .042), .081, .722),
    "tex": ((.085, .092, .081), .27, .478),
    "slab": ((.059, .059, .055), .15, .55),
    "veil": ((.083, .069, .047), .153, .47),
    "tire": ((.018, .018, .017), .142, .741),
})


class Folded(CompactGrip):
    """Use a forward reload well. Each iron has its own rear and front radius."""

    def __init__(self, tip, bore, eject):
        Compact.__init__(self)
        self.tip = tip
        self.bore = bore
        self.hands((tip,0,bore), (eject,-.877,bore+.163), (4.71,0,.47),
                   "j_reload", (9.217,0,3.456), (5.074,0,5.438))

    def action(self, start, end, depth, bolt, raised=False):
        h = self.bore
        mid = (start+end)*.5
        self.box((mid,-depth,h),(end-start,.148,.829),"black",.081)
        self.box((mid,-depth-.067,h+.441),(end-start+.185,.137,.108),"blued",.034)
        self.box((mid,-depth-.067,h-.441),(end-start+.185,.137,.146),"slate",.035)
        self.bind("j_reload")
        self.box((mid+.04,-depth-.067,h),(end-start-.158,.093,.691),"machined",.049)
        self.box((start+.356,-depth-.102,h),(.311,.065,.601),"deep",.054)
        self.box((mid,-depth-.12,h+.114),(end-start-.39,.065,.093),"blued",.013)
        s = 1 if raised else -1
        height = h+.457 if raised else h
        self.tube((bolt,s*.434,height),(bolt,s*1.527,height),.151,"oil",14)
        self.tube((bolt,s*1.193,height),(bolt,s*1.778,height+.094),.213,"shadow",14,bevel=.049)
        for k in range(5):
            self.tube((bolt,s*(1.245+.086*k),height+.073),(bolt,s*(1.29+.086*k),height+.08),
                      .227,"slate",18)
        self.bind()

    def station(self, rear, front, top, ledge, mount, kind, aperture=.283):
        rear_z = 4.836+rear*.00657
        front_z = 4.836+front*.00657
        self.bind("tag_sight_on")
        if kind=="leaf":
            self.leaf(rear,top,rear_z,.204)
        elif kind=="notch":
            self.notch(rear,top,rear_z,.221)
        else:
            self.box((rear,0,top+.137),(1.49,1.383,.362),"slate",.093)
            seat = rear_z-aperture-.039
            self.box((rear,0,(top+seat)*.5),(.636,.643,seat-top),"blued",.047)
            self.back_pin(rear-.315,0,seat-.179,.093)
            for s in (-1,1):
                self.back_pin(rear-.743,.438*s,top+.139,.081)
            self.ring(rear,rear_z,aperture+.124,aperture,.104,"blacked",44)
            self.ring(rear-.122,rear_z,aperture+.096,aperture,.022,"parker",44)
            for s in (-1,1):
                self.ribbon((rear+.321,top+.166),(rear-.031,rear_z+.115),
                            .408,.112,"oil",.681*s)
                self.disc(rear,.675*s,top+.232,.121,s)
                self.box((rear-.216,.607*s,rear_z-.075),(.073,.092,.057),"mark",.011)
        self.bind("tag_sight_on")
        if kind=="notch" or kind=="hood":
            self.cap(front,ledge,front_z,.41)
        else:
            self.closed_post(front,front_z,ledge,.579)
        self.bind()
        self.reflex(mount,top,5.436+mount*.00073)
        self.quiet(self.tip,self.bore)

    def muzzle(self, start, length=.817):
        h = self.bore
        self.shroud(start,self.tip-.171,h,.446,"machined",n=22)
        self.shroud(start-.011,start+.271,h,.697,"blued",n=22)
        for i in range(5):
            x=start+.148+i*.09
            self.shroud(x,x+.046,h,.532,"parker",n=20)
        self.shroud(self.tip-length-.173,self.tip-length+.037,h,.534,"blacked",n=24)
        self.breech(self.tip-length,self.tip,0,h,.469,.223,"oil",26)

    def controls(self, front, back, width, mid, key, tilt, heel, fine=False, z=.137):
        butt = -1.032-tilt
        self.side([(-1.969,z+.127),(-.21,z+.127),(-.248,z-.878),
                   (butt+heel,z-3.85),(butt+heel*.664,z-4.061),(butt-heel,z-4.063),
                   (butt-heel-.086,z-3.728),(-1.901,z-1.132)],1.351,key)
        self.ribbon((-.287,z-1.591),(1.618,z-1.48),.163,.463,key)
        self.ribbon((1.526,z-1.488),(1.608,z+.026),.216,.564,key)
        self.ribbon((.458,z+.041),(.155,z-.617),.246,.221,"oil")
        self.ribbon((.155,z-.604),(.391,z-1.014),.141,.186,"oil")
        for s in (-1,1):
            self.side([(-1.784,z-.754),(-.618,z-.701),(-.535,z-1.14),
                       (butt+.644,z-3.626),(butt-.671,z-3.719)],
                      .129,"tire" if fine else "slab",.688*s)
            self.disc(-1.203-.238*tilt,.75*s,z-1.113,.122,s,"oil")
            self.disc(butt+.042,.75*s,z-3.356,.089,s,"oil")
            for n in range(13 if fine else 6):
                back = n/(12 if fine else 5)
                a = -1.047-(.388+.397*back)*tilt
                b = z-1.586-back*1.461
                self.ribbon((a-.398,b-.098),(a+.397,b+.101),.046 if fine else .111,
                            .039,"resin" if fine else "groove",s*.758)
        self.side([(back,mid+.68),(front,mid+.686),(front-.115,z-.266),(2.62,z-.529),
                   (1.598,z-.115),(-2.086,z-.148),(back,z+.717)],width*2,key)
        self.selector(-.052,mid-.014,width+.072)
        self.box((4.728,0,.927),(3.263,1.686,2.079),key,.112)
        self.box((4.728,0,.062),(3.437,1.835,.41),"shadow",.088)
        self.ribbon((3.109,.201),(2.765,-.562),.248,.618,"slate")
        for s in (-1,1):
            self.disc(-1.927,width*s,mid+.251,.158,s)
            self.disc(2.506,width*s,mid+.159,.113,s,"oil")
            self.disc(5.849,width*s,.433,.088,s,"blued")
            self.ribbon((-1.738,-.258),(-2.473,-3.589),.258,.132,"blacked",.627*s)
        self.box((butt,0,-3.952+z),(2*heel+.25,1.574,.408),"tire",.139)

    def perforation(self, a, end, radius, count, h):
        # A continuous liner, stamped webs and clear gaps between them.
        self.shroud(a,end,h,radius*.663,"deep",n=32)
        length=(end-a)/count
        for n in range(count+1):
            x=a+n*length
            self.shroud(x-.153,x+.153,h,radius,"parker",n=36)
        for k in range(12):
            phi=tau*(k+.5)/12
            y,z=cos(phi)*radius*.95,h+sin(phi)*radius*.95
            self.tube((a,y,z),(end,y,z),.114,"parker",10)

    def wire(self, pivot, clip, top, position, reach, floor, key):
        for s in (-1,1):
            self.disc(pivot,1.017*s,top,.289,s,key)
            self.disc(pivot,1.139*s,top,.139,s,"oil")
            y=position*s
            self.cable([(pivot,1.101*s,top),(pivot-.229,y,top+.068),
                        (clip+.413,y,top+.273),(clip,y,top+.114),(clip-.278,y,top-.271),
                        (clip-.283,y,floor+.237),(clip,y,floor),(clip+reach,y,floor+.369),
                        (pivot-.369,y,top-.374),(pivot,1.14*s,top)],.113,key)
            self.ribbon((pivot-.361,top+.096),(pivot-.034,top-.233),.5,.179,"blued",1.103*s)
            self.tube((clip-.278,y,top-.24),(clip-.283,y,floor+.233),.168,"black",14)
        self.tube((clip-.26,-position,top-.331),(clip-.26,position,top-.331),.153,key,16)
        self.tube((clip,-position,floor),(clip,position,floor),.156,key,14)


def mpl(out):
    p = Folded(15.281,2.792,4.257)
    p.controls(6.294,-4.952,.791,1.226,"blacked",.711,.861)
    p.side([(-5.641,3.51),(6.894,3.51),(6.531,1.318),(-4.717,1.273),(-5.665,1.627)],
           1.917,"parker")
    p.shroud(-5.364,7.57,p.bore,1.122,"parker",n=34)
    p.shroud(-5.911,-5.452,p.bore,1.196,"blacked",n=36)
    p.shroud(-5.529,-5.314,p.bore,1.147,"oil",n=34)
    p.ring(-5.933,p.bore,.933,.747,.061,"slate",38)
    p.shroud(-5.976,-5.873,p.bore,.779,"deep",n=28)
    p.perforation(7.128,12.668,.989,7,p.bore)
    for s in (-1,1):
        p.box((1.019,s*.958,1.851),(11.082,.141,.231),"blacked",.037)
        p.box((4.67,s*.866,.787),(2.31,.102,.473),"blued",.066)
        p.tube((5.547,s*.898,2.041),(5.547,s*1.418,1.89),.103,"blacked",12)
        for i in range(3):
            p.disc(-3.64+i*.372,.973*s,1.729,.082,s,"oil")
        p.box((-1.758,s*1.127,3.147),(5.281,.118,.185),"blacked",.049)
    p.action(2.921,5.511,1.105,3.981)
    p.well(4.723,-.093,2.342,"blued","oil",.041,.079,2,5.147)
    p.box((9.293,0,1.471),(5.161,1.993,.992),"blacked",.231)
    for n in range(11):
        p.box((7.061+.428*n,0,1.163),(.174,2.041,.528),"resin",.079)
    p.box((6.568,0,1.304),(.441,1.894,1.426),"parker",.154)
    p.wire(-4.915,-14.169,2.657,1.113,1.526,-.778,"blued")
    p.muzzle(12.668)
    p.station(-3.691,11.91,3.848,3.661,2.903,"peep")
    p.skin(out,"bw_mpl",.925,(-9.846,0,-2.067))


def kiparis(out):
    p = Folded(13.328,2.681,4.175)
    p.controls(6.335,-3.731,.73,1.145,"tex",1.318,.799,True)
    p.box((3.081,0,2.448),(14.105,1.839,2.291),"parker",.246)
    p.shroud(-3.68,9.713,3.066,.764,"parker",n=26)
    p.side([(-4.11,2.972),(-3.195,3.676),(7.22,3.761),(8.365,3.291),
            (7.603,3.09),(-3.75,2.619)],1.716,"oil")
    p.box((10.001,0,2.386),(2.735,1.692,1.969),"blued",.221)
    p.box((8.725,0,1.127),(5.031,1.784,.922),"resin",.168)
    p.ribbon((6.415,1.348),(6.656,.215),.397,1.853,"slate")
    for s in (-1,1):
        p.box((1.056,.918*s,1.716),(9.287,.155,.216),"blued",.048)
        p.box((4.701,.867*s,.819),(1.755,.146,.707),"oil",.133)
        p.disc(1.225,s*.955,2.408,.126,s)
        p.disc(-3.152,s*.909,2.274,.201,s,"shadow")
        for i in range(5):
            p.box((7.461+i*.651,s*.872,2.136),(.41,.174,.724),"black",.106)
        for i in range(11):
            p.ribbon((6.942+.363*i,1.57),(7.036+.363*i,.783),.132,.061,"cord",s*.869)
        y = s*1.107
        p.disc(-3.685,s*.977,2.899,.301,s,"blued")
        p.cable([(-3.675,s*.966,2.907),(-3.804,y,3.539),(-3.323,y,3.947),
                 (5.502,y,3.989),(8.197,y,3.731),(8.919,y,3.166),(10.021,y,3.041),
                 (10.121,s*.961,2.507),(10.148,s*.781,1.805)],.114,"blued")
        p.disc(-3.647,s*1.092,2.901,.119,s)
    p.tube((10.148,-.891,1.848),(10.148,.891,1.848),.192,"tire",16)
    p.action(2.737,5.526,.943,3.09)
    p.well(4.682,-.092,2.209,"oil","parker",.331,.371,2,4.132)
    p.muzzle(11.029)
    # Curved rear cap with a separate takedown pin and folded stock joint.
    p.shroud(-4.068,-3.596,3.066,.795,"slate")
    p.shroud(-4.131,-4.025,3.066,.587,"oil")
    p.back_pin(-4.134,0,3.106,.227)
    p.station(-1.666,9.748,3.801,3.337,3.487,"notch")
    p.skin(out,"bw_kiparis",.947,(-10.141,0,-1.837))


def spectre(out):
    p = Folded(14.03,2.733,4.647)
    p.controls(6.527,-4.237,.842,1.103,"resin",.561,.879)
    p.side([(-4.917,3.546),(-4.229,3.842),(9.633,3.842),(11.396,3.507),
            (11.678,1.513),(7.669,1.107),(2.066,1.248),(-4.797,1.671)],1.997,"blacked")
    p.box((4.679,0,.396),(3.518,2.113,1.179),"blacked",.121)
    p.box((4.647,0,-.077),(3.676,2.14,.287),"parker",.05)
    p.action(3.622,6.037,1.023,1.748,True)
    p.box((1.277,0,3.797),(9.992,1.315,.331),"parker",.102)
    p.box((-4.443,0,2.723),(1.212,2.208,2.323),"oil",.168)
    p.ring(-5.09,2.758,.731,.487,.168,"blued",34)
    p.shroud(-5.198,-4.971,2.758,.511,"oil")
    p.well(4.715,-.148,2.424,"blued","slate",.18,.143,3,4.706)
    p.forward(9.588,1.407,"resin","oil",.307,4.286)
    p.box((9.536,0,1.506),(5.704,2.109,.597),"blued",.186)
    p.shroud(10.633,12.148,p.bore,.946,"blued",n=28)
    for s in (-1,1):
        p.box((8.854,s*.999,2.768),(5.708,.144,1.414),"parker",.081)
        for k in range(7):
            x=6.548+.72*k
            for z in (2.437,3.038):
                p.box((x,s*1.082,z),(.474,.062,.395),"black",.084)
        p.disc(-4.311,s*1.16,2.913,.326,s)
        p.disc(-4.311,s*1.204,2.913,.159,s,"blacked")
        p.box((-1.376,s*.991,2.096),(5.72,.162,.213),"oil",.055)
        p.cable([(-4.29,1.193*s,2.88),(-4.613,1.25*s,3.741),(-4.258,1.189*s,4.015),
                 (5.323,1.163*s,4.026),(6.072,1.235*s,3.766),(7.041,1.247*s,3.694),
                 (7.742,1.244*s,3.251),(7.681,1.253*s,2.657),(6.038,1.146*s,1.847)],
                .132,"slate")
        p.tube((-3.641,1.174*s,4.001),(1.149,1.169*s,4.015),.171,"tire",14)
        p.ribbon((-4.207,2.745),(-1.419,3.331),.381,.144,"oil",s*1.067)
        for i in range(3):
            p.disc(3.958+i*.706,1.031*s,.397,.111,s,"oil")
    p.muzzle(12.133)
    for s in (-1,1):
        p.back_pin(-5.064,.714*s,3.494,.136)
    p.box((-5.063,0,3.606),(.095,1.008,.282),"parker",.04)
    for i in range(8):
        p.box((-5.116,-.407+i*.114,3.606),(.038,.075,.194),"oil",.012)
    p.station(-2.817,10.628,3.923,3.799,3.216,"hood",.245)
    p.skin(out,"bw_spectre",.946,(-9.978,0,-1.942))


def evo(out):
    p = Folded(17.961,2.428,4.712)
    p.controls(6.726,-5.64,.844,1.11,"slab",1.192,.881,True)
    p.side([(-5.518,3.631),(-4.941,3.913),(7.919,3.913),(9.197,3.275),
            (9.226,1.172),(5.738,.389),(2.035,.758),(-4.178,1.009),(-5.309,1.293)],2.118,"frame")
    p.box((4.428,0,.307),(3.412,1.869,1.441),"frame",.141)
    p.rail(-4.728,14.585,4.171,"groove",43)
    p.rail(7.85,13.835,1.123,"oil",15)
    p.box((11.596,0,2.453),(6.837,2.201,2.816),"slab",.298)
    p.box((11.28,0,3.129),(7.308,2.071,1.147),"slab",.216)
    p.box((10.961,0,1.153),(6.971,1.462,.452),"blued",.096)
    p.box((13.961,0,.563),(.512,1.442,1.228),"tire",.112)
    p.action(3.025,5.864,1.053,9.52,True)
    p.well(4.729,-.224,2.657,"veil","blacked",.529,.843,3,4.923)
    p.bind("tag_clip")
    for s in (-1,1):
        for j in range(5):
            p.ribbon((3.717+j*.233,-.814-j*.863),(5.853+j*.234,-.841-j*.873),
                     .121,.051,"slate",.614*s)
        p.ribbon((4.56,-.52),(5.823,-4.796),.191,.062,"earth",.638*s)
    p.bind()
    for s in (-1,1):
        p.ribbon((-5.29,2.735),(-2.486,1.408),.349,.166,"slab",s*1.084)
        p.ribbon((-3.688,1.398),(.823,1.297),.126,.066,"blued",s*1.063)
        p.ribbon((-2.284,3.196),(2.761,3.31),.339,.082,"shadow",s*1.069)
        p.ribbon((6.864,2.917),(7.894,1.227),.316,.11,"slab",s*1.069)
        p.box((10.925,s*1.111,2.01),(5.998,.279,.988),"blued",.043)
        for j in range(13):
            p.box((8.227+j*.451,s*1.345,2.011),(.253,.244,1.181),"blacked",.041)
        for j in range(6):
            p.ribbon((9.321+j*.827,2.832),(9.623+j*.827,3.601),.523,.062,"blacked",s*1.059)
        for x,z in [(-4.961,1.534),(-3.672,2.744),(-.926,1.612),(2.076,1.58),
                    (7.871,1.688),(8.899,3.417),(14.561,2.066)]:
            p.disc(x,1.082*s,z,.149,s,"blacked")
            p.disc(x,1.117*s,z,.093,s)
    p.box((-5.477,0,2.389),(1.221,2.038,3.151),"oil",.21)
    p.tube((-5.643,1.027,.997),(-5.643,1.027,3.743),.263,"blacked",16,bevel=.049)
    p.side([(-5.886,3.51),(-15.775,3.419),(-16.334,2.94),(-16.59,-1.208),(-15.519,-1.109),
            (-14.418,1.52),(-6.631,1.722),(-5.751,1.167)],1.667,"frame")
    p.ribbon((-15.482,-.618),(-8.916,1.943),.699,1.196,"frame")
    p.box((-12.677,0,2.848),(6.137,1.911,1.862),"slab",.181)
    p.box((-16.504,0,1.005),(.74,1.88,4.809),"tire",.149)
    for i in range(5):
        p.box((-12.234+i*.741,0,2.334),(.326,1.879,.235),"black",.056)
    p.muzzle(14.872,1.412)
    for i in range(6):
        w=tau*i/6
        p.tube((16.651,.436*cos(w),p.bore+.436*sin(w)),
               (17.928,.436*cos(w),p.bore+.436*sin(w)),.121,"blacked",10)
    p.box((-5.472,0,3.968),(1.079,1.664,.117),"slab",.046)
    for i in range(4):
        p.box((-5.081-i*.234,0,4.027),(.11,1.432,.054),"blacked",.019)
    for s in (-1,1):
        p.back_pin(-6.081,.511*s,3.701,.11)
    p.station(-3.648,13.944,4.14,4.143,4.132,"notch")
    p.skin(out,"bw_evo",.881,(-9.883,0,-2.083))


def helix(out):
    p = Folded(16.8,2.88,4.17)
    p.controls(6.042,-4.672,.818,1.41,"blacked",.944,.852)
    p.box((1.895,0,2.681),(13.081,2.013,2.165),"resin",.261)
    p.shroud(-4.199,8.56,2.996,.899,"parker",n=32)
    p.box((11.099,0,2.601),(6.196,1.857,1.651),"parker",.249)
    p.box((10.317,0,1.488),(9.198,1.84,.846),"resin",.199)
    p.side([(-4.937,3.248),(-3.976,3.913),(1.568,3.913),(1.994,3.649),(-4.668,2.745)],
           1.723,"slate")
    for s in (-1,1):
        p.disc(-3.515,1.013*s,1.999,.15,s)
        p.box((.063,1.013*s,3.028),(5.394,.129,.312),"oil",.057)
        for j in range(6):
            p.ribbon((8.821+j*.832,2.174),(9.093+j*.832,2.997),.377,.094,"blacked",s*.923)
        for j in range(4):
            p.ribbon((3.787+j*.625,.466),(3.943+j*.626,1.417),.26,.116,"blued",s*.832)
        p.disc(6.867,1.031*s,1.941,.147,s,"oil")
        p.disc(-4.296,.968*s,2.954,.319,s)
    for s in (-1,1):
        p.ribbon((-4.337,2.834),(-13.411,2.979),.374,.233,"oil",s*.886)
        p.ribbon((-6.113,2.621),(-12.458,.33),.294,.188,"slate",s*.892)
        p.ribbon((-12.383,.296),(-13.616,.159),.284,.223,"slate",s*.892)
        p.tube((-8.411,s*.886,2.897),(-12.863,s*.886,2.973),.257,"cord",16)
    p.box((-13.695,0,1.419),(.672,1.956,3.951),"resin",.237)
    p.box((-14.039,0,1.429),(.337,1.852,3.956),"tire",.104)
    for k in range(8):
        p.box((-14.188,0,.087+k*.393),(.143,1.745,.179),"slate",.046)
    p.action(3.242,5.614,1.02,6.719,True)
    p.bind("tag_clip")
    p.shroud(3.316,13.576,-.429,1.262,"tire",n=42)
    for j in range(11):
        x=3.271+j*.991
        p.shroud(x,x+.135,-.429,1.329,"resin",n=40)
        p.shroud(x+.129,x+.169,-.429,1.279,"parker",n=40)
    for j in range(6):
        phi=tau*(j+.319)/6
        p.tube((3.737,1.217*cos(phi),-.429+1.217*sin(phi)),
               (13.066,1.217*cos(phi),-.429+1.217*sin(phi)),.087,"blacked",10)
    p.shroud(3.069,3.604,-.429,1.367,"blued",n=36)
    p.shroud(13.328,13.792,-.429,1.336,"blued",n=36)
    p.shroud(13.77,13.942,-.429,1.081,"parker",n=32)
    p.shroud(3.008,3.092,-.429,.948,"shadow",n=28)
    p.bind("tag_xmags")
    p.shroud(13.744,15.218,-.429,1.233,"tire",n=36)
    for i in range(4):
        x=13.831+i*.399
        p.shroud(x,x+.181,-.429,1.308,"resin",n=36)
    p.bind()
    p.muzzle(13.998)
    p.box((-4.196,0,3.431),(.178,1.383,.483),"parker",.065)
    p.back_pin(-4.303,0,3.446,.129)
    p.station(-1.853,12.58,3.866,3.335,4.731,"leaf")
    p.skin(out,"bw_pp90m1",.913,(-10.021,0,-2.204))


if __name__ == "__main__":
    root = Path(sys.argv[sys.argv.index("--")+1])
    for build in (mpl, kiparis, spectre, evo, helix):
        build(root)
