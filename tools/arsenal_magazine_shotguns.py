"""Original magazine-fed shotguns built for the IW4 first-person skeleton."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_support_guns import Support, FINISH  # noqa: E402

FINISH.update({
    "tough": ((.052,.058,.061),.151,.733),
    "bluedsteel": ((.064,.077,.089),.55,.381),
    "blonde": ((.17,.102,.049),.186,.561),
    "shell": ((.391,.037,.023),.147,.571),
    "darkgreen": ((.048,.052,.041),.221,.621),
})


class MagazineGun(Support):
    """Both hand sets grasp the box near its top. Length and curvature are independent."""

    def __init__(self, tip, *, box=True):
        self.offset_track(tip,1.969,(6.022,0),(5.207,0),
                          (4.288,-.244,2.058),(5.037,0,.813),"j_reload",
                          (8.268,0,3.937),(-.529,0,4.039))
        self.action = "aa12"
        self.socket("j_reload_end",(8.29,0,4.208))
        self.parents["j_reload_end"] = "j_reload"
        if box:
            self.socket("j_bullet",(5.037,0,.813))
            self.parents["j_bullet"] = "tag_clip"
            self.view_only = {"j_bullet"}
            self.bind("j_bullet")
            self.tube((3.91,0,1.231),(6.162,0,1.231),.369,"shell",20,bevel=.042)
            self.tube((3.697,0,1.231),(4.128,0,1.231),.371,"brass",20,bevel=.027)
            self.tube((3.653,0,1.231),(3.778,0,1.231),.415,"brass",20,bevel=.014)
            self.bind()

    def magbody(self, curve, half, depth, rib, finish, double=False):
        self.bind("tag_clip")
        w=1.479
        self.box((5.037,0,.574),(w*2,half*1.828,.718),"carbon",.136)
        for side in (-1,1):
            self.box((4.982,.862*half*side,1.007),(2.943,.132,.335),"bluedsteel",.057)
        # Both dimensions change toward the foot of the curved body.
        a,b=5.037,.503
        for i in range(1,7):
            t=i/6
            x=5.037+curve*t*t
            z=.503-depth*t
            rake=.43*t if curve<1.6 else .76*t
            self.side([(a-w,b+(.123-rake)),(x-w,z-rake),(x+w,z+rake),
                       (a+w,b+(.1+rake))],2*half,finish)
            for s in (-1,1):
                for j in range(4):
                    offset=(j-1.5)*.696
                    self.ribbon((a+offset,b+.06),(x+offset,z-.051),.112,.073,rib,s*(half+.024))
                if double or not i%2:
                    self.ribbon((x-w+.117,z-rake+.183),(x+w-.144,z+rake+.183),
                                .134,.082,rib,s*(half+.024))
            a,b=x,z
        self.ribbon((x-w-.067,z-rake),(x+w+.071,z+rake),.316,half*2+.128,"blacked")
        self.bind("tag_xmags")
        self.side([(x-w+.03,z-rake),(x+.363*curve-w,z-rake-1.923),
                   (x+.363*curve+w,z+rake-1.938),(x+w-.034,z+rake)],2*half,finish)
        for s in (-1,1):
            for j in range(4):
                offset=(j-1.5)*.696
                self.ribbon((x+offset,z+offset*rake/w),(x+offset+.36*curve,z-1.936+offset*rake/w),
                            .13,.073,rib,s*(half+.024))
        self.ribbon((x-w+.36*curve-.066,z-rake-1.941),(x+w+.36*curve+.085,z+rake-1.943),
                    .343,2*half+.15,"rubber")
        self.bind()

    def tube_group(self, start, wide):
        self.shroud(start,self.tip-.61,self.bore,.57,"bluedsteel",.502)
        self.shroud(start,start+.893,self.bore,.732,"blacked")
        self.shroud(self.tip-1.883,self.tip-.925,self.bore,.563,"ash")
        self.breech(self.tip-.939,self.tip,0,self.bore,.626 if wide else .546,.389,"carbon",28)
        if wide:
            for i in range(7):
                angle=tau*i/7
                self.tube((self.tip-.842,.61*cos(angle),self.bore+.61*sin(angle)),
                          (self.tip-.067,.61*cos(angle),self.bore+.61*sin(angle)),
                          .072,"shadow",10,bevel=.031)
        self.quiet(self.tip,self.bore)

    def receiver_pins(self, half):
        for s in (-1,1):
            for x,z,r in ((-.756,1.462,.124),(.304,1.124,.129),(2.577,1.831,.103),
                          (3.191,.654,.149),(6.679,1.371,.17),(7.81,.928,.143)):
                self.disc(x,half*s,z,r,s,"bluedsteel")
        self.box((4.871,-half-.017,1.964),(3.802,.124,.816),"black",.062)
        self.bind("j_reload")
        self.box((5.067,-half-.076,1.971),(3.145,.077,.635),"ash",.045)
        self.box((3.761,-half-.158,1.878),(.548,.216,.513),"phosphate",.05)
        self.bind()


def s12(out):
    """Stamped upper, straight comb, short ventilated furniture and curved box."""
    p=MagazineGun(27.234)
    p.grip(-.964,.418,key="tough")
    p.side([(-3.646,2.483),(7.996,2.592),(8.469,.422),(7.278,.145),
            (3.263,.188),(2.028,.413),(-3.328,.071)],2.104,"graphite")
    p.box((4.996,0,.181),(3.466,2.12,.744),"phosphate",.1)
    p.box((1.776,0,2.353),(11.014,2.188,1.055),"bluedsteel",.294)
    p.shroud(-3.441,6.918,2.34,.916,"bluedsteel",.764,32)
    p.shroud(-3.616,-3.381,2.341,.825,"graphite")
    for x in (-2.192,1.306,4.718):
        p.shroud(x,x+.104,2.372,.93-.016*x,"ash",n=28)
    p.box((-3.581,0,2.228),(.682,1.849,1.913),"blacked",.178)
    p.box((-3.782,0,2.812),(.433,.61,.298),"brushed",.054)
    # Folding latch and the long selector on the right.
    p.box((-3.592,1.119,1.46),(.419,.411,1.786),"ash",.111)
    for x in (-3.384,-4.117):
        p.tube((x,1.194,.591),(x,1.194,2.891),.196,"bluedsteel",18,bevel=.047)
    p.receiver_pins(1.055)
    p.ribbon((-.771,1.648),(5.071,.863),.301,.143,"blacked",-1.151)
    p.box((4.282,-1.301,.914),(1.282,.403,.256),"bluedsteel",.051)
    p.disc(-.711,-1.251,1.629,.244,-1,"phosphate")
    p.box((.852,1.121,1.483),(4.572,.283,.77),"carbon",.09)
    p.box((.667,1.299,1.472),(3.577,.196,.415),"bluedsteel",.067)
    for i in range(3):
        p.disc(-.57+1.175*i,1.383,1.476,.131,1)
    p.bind("j_reload")
    p.tube((4.211,-1.087,2.284),(3.938,-2.131,2.681),.198,"ash",16,.237,.044)
    p.box((3.873,-2.101,2.654),(.694,.411,.354),"bluedsteel",.115)
    p.bind()
    p.side([(-4.178,2.533),(-9.081,2.281),(-15.437,1.879),
            (-15.556,-2.936),(-13.762,-2.769),(-9.254,-.575),(-6.48,.128),
            (-5.172,-.012),(-4.041,.46)],2.002,"tough")
    p.ribbon((-14.915,1.825),(-5.147,2.498),.474,1.815,"carbon")
    for s in (-1,1):
        p.side([(-13.878,.784),(-8.963,1.302),(-6.067,1.461),
                (-10.068,.056),(-13.794,-1.391)],.067,"graphite",s*1.014)
        p.ribbon((-13.936,.814),(-6.031,1.481),.126,.101,"blacked",s*1.022)
        p.disc(-13.643,s*1.076,.064,.128,s)
        p.disc(-5.518,s*1.018,1.736,.124,s)
    p.butt(-15.367,1.935,-2.884,2.114,"rubber")
    p.keeper(-13.681,-2.365,.143,-1)
    p.magbody(2.189,.859,6.306,"ash","blacked")
    p.box((8.515,0,1.436),(2.116,2.427,2.572),"carbon",.208)
    p.box((12.846,0,1.195),(8.023,2.413,1.995),"tough",.446)
    p.shroud(8.771,17.796,1.963,.616,"bluedsteel")
    p.shroud(8.698,17.879,3.141,.435,"blacked",.411)
    for x in (9.675,10.123,10.662,15.768,16.201):
        p.shroud(x,x+.168,3.152,.531,"phosphate")
    for s in (-1,1):
        p.ribbon((8.945,1.926),(16.417,1.87),.396,.192,"carbon",1.109*s)
        for i in range(7):
            x=9.452+i*.942
            p.box((x,s*1.196,1.806),(.639,.106,.302),"black",.049)
        for i in range(13):
            x=10.063+i*.419
            p.ribbon((x,.284),(x+.31,1.39),.204,.128,"graphite",1.178*s)
        p.disc(8.411,s*1.228,1.472,.187,s)
        p.disc(16.094,s*1.177,.944,.161,s)
    p.box((17.03,0,2.353),(.86,1.644,2.11),"phosphate",.159)
    p.shroud(17.082,18.781,3.12,.481,"graphite")
    p.shroud(18.464,18.883,3.12,.464,"ash")
    p.box((23.487,0,2.58),(1.073,1.153,1.745),"carbon",.126)
    p.tube_group(16.865,False)
    p.box((4.699,0,3.281),(4.353,1.429,.374),"phosphate",.073)
    p.track(2.617,6.784,3.548,9)
    p.side([(6.606,2.899),(7.368,4.534),(9.132,4.256),(9.443,2.529)],
           1.378,"graphite")
    p.bind("tag_sight_on")
    p.ribbon((6.201,4.528),(9.023,4.144),.237,1.158,"blacked")
    p.box((6.038,0,4.441),(.516,1.863,.431),"bluedsteel",.051)
    for s in (-1,1):
        p.ribbon((6.367,4.369),(7.54,4.363),.183,.261,"phosphate",.716*s)
        p.box((6.038,s*.537,4.784),(.425,.67,.465),"phosphate",.05)
        p.box((5.821,s*.402,4.821),(.023,.136,.181),"light",.01)
        p.disc(8.016,s*.714,3.952,.231,s)
    p.closed_post(23.344,4.906,3.224,.648)
    p.bind()
    p.reflex(4.275,3.595,5.207)
    p.skin(out,"bw_s12",.768,(-11.087,0,-1.592),ratio=4)


def usas12(out):
    """Deep cast action with a fixed stock, raised carry channel and flat-sided magazine."""
    p=MagazineGun(25.743)
    p.grip(-.988,.271,key="darkgreen")
    p.side([(-3.302,2.919),(7.816,2.913),(9.677,2.346),(9.012,.011),
            (7.471,-.339),(6.843,-1.156),(3.288,-1.222),
            (2.637,-.12),(-2.082,-.116),(-3.711,.431)],2.395,"phosphate")
    p.box((2.992,0,2.515),(13.258,2.694,1.729),"ash",.247)
    p.box((5.014,0,-.309),(3.897,2.513,2.417),"graphite",.161)
    p.box((5.007,0,-1.313),(4.133,2.746,.471),"blacked",.086)
    p.box((-.461,0,.92),(5.642,2.52,1.416),"graphite",.167)
    p.box((3.103,0,1.447),(12.079,2.683,.437),"blacked",.107)
    p.receiver_pins(1.34)
    p.box((1.342,1.314,2.369),(5.973,.192,1.181),"bluedsteel",.084)
    p.box((1.561,1.415,2.264),(4.991,.097,.695),"black",.034)
    p.bind("j_reload")
    p.box((2.861,1.494,2.241),(1.834,.161,.567),"phosphate",.067)
    p.tube((3.437,1.441,2.253),(3.388,2.266,2.461),.135,"ash",16,.176,.041)
    p.box((3.311,2.357,2.461),(.641,.427,.43),"carbon",.08)
    p.bind()
    for s in (-1,1):
        p.box((4.766,s*1.253,-.239),(2.93,.103,.773),"tough",.041)
        p.ribbon((1.72,.371),(2.826,.988),.23,.109,"carbon",s*1.301)
        p.disc(1.705,1.344*s,.356,.218,s,"graphite")
        p.disc(8.613,1.34*s,2.196,.294,s,"graphite")
        p.box((-1.719,s*1.196,.245),(1.876,.188,.449),"blacked",.061)
        for i in range(5):
            p.ribbon((-2.588+.328*i,.094),(-2.476+.328*i,.409),.1,.047,"ash",1.293*s)
    p.magbody(.843,.916,7.127,"graphite","tough",True)
    p.box((-9.017,0,1.251),(11.866,2.795,3.892),"darkgreen",.505)
    p.side([(-4.293,.786),(-7.467,-.707),(-11.791,-1.682),
            (-13.815,-2.833),(-15.573,-2.769),(-15.331,2.771),(-11.013,3.117)],
           2.532,"darkgreen")
    p.butt(-15.308,3.211,-2.793,2.716,"rubber")
    p.box((-4.33,0,1.43),(1.489,2.96,3.869),"tough",.272)
    p.box((-3.559,0,1.456),(.392,2.858,3.645),"blacked",.08)
    p.box((-10.118,0,2.987),(7.644,2.639,.669),"tough",.255)
    for s in (-1,1):
        p.box((-9.298,1.352*s,1.407),(5.682,.209,1.716),"carbon",.097)
        p.box((-9.284,1.457*s,1.444),(4.988,.091,1.29),"darkgreen",.043)
        p.disc(-5.601,1.383*s,.328,.191,s,"blacked")
        p.disc(-13.764,1.396*s,2.458,.148,s,"graphite")
        p.ribbon((-14.43,-1.838),(-9.821,-.26),.226,.141,"tough",1.274*s)
    p.keeper(-13.771,-1.794,.168,-1)
    # The upper arch belongs to the iron assembly and folds away with it.
    p.box((1.892,0,3.331),(10.693,1.632,.397),"blacked",.114)
    p.track(-3.142,6.943,3.628,19)
    p.bind("tag_sight_on")
    p.side([(-3.031,3.531),(-1.806,5.493),(-.331,5.236),(-1.091,3.44)],
           1.654,"graphite")
    p.side([(3.415,4.931),(5.793,3.543),(7.612,3.376),
            (7.201,3.994),(5.19,5.284),(3.612,5.406)],1.563,"graphite")
    p.box((1.852,0,5.011),(7.219,1.691,.484),"phosphate",.149)
    for s in (-1,1):
        p.box((1.692,.692*s,5.21),(7.263,.29,.238),"ash",.066)
        p.disc(-1.944,.839*s,4.283,.174,s)
        p.disc(5.701,.839*s,4.346,.142,s)
        p.tube((.641,.652*s,5.536),(.641,.963*s,5.536),.223,"blacked",18,bevel=.04)
        p.disc(.641,s*.966,5.536,.142,s,"ash")
    # Keep the aperture ahead of the eye on the carry bridge.
    p.box((.641,0,5.323),(1.27,1.412,.656),"graphite",.087)
    p.ring(.673,6.022,.475,.349,.221,"bluedsteel",32)
    p.ring(.546,6.022,.416,.344,.072,"blacked",32)
    p.bind()
    p.reflex(.196,3.609,5.207)
    p.box((13.358,0,1.843),(9.878,3.114,3.225),"darkgreen",.441)
    p.box((13.373,0,3.251),(9.776,2.598,.681),"tough",.204)
    for i in range(9):
        x=9.60+i*.934
        p.box((x,0,3.534),(.564,1.48,.142),"black",.064)
        for s in (-1,1):
            p.vent(x,2.629,1.53,.496,.587,s,"tough")
            p.vent(x+.044,1.786,1.557,.523,.506,s,"graphite")
    for i in range(17):
        x=9.491+i*.479
        p.box((x,0,.725),(.236,3.189,.967),"tough",.104)
    for x in (9.226,17.963):
        p.box((x,0,1.769),(.608,3.341,3.269),"carbon",.184)
    p.box((18.58,0,2.053),(.976,2.336,2.401),"phosphate",.22)
    p.box((16.609,0,3.58),(2.636,2.082,.679),"graphite",.151)
    p.bind("tag_sight_on")
    p.side([(15.721,3.644),(16.527,5.349),(16.994,5.359),
            (17.787,3.687)],.694,"phosphate")
    p.closed_post(16.733,6.022,4.111,.779)
    p.bind()
    p.shroud(18.921,20.44,2.982,.452,"ash")
    p.shroud(19.699,20.487,2.982,.48,"graphite")
    p.shroud(18.592,21.861,1.019,.48,"bluedsteel")
    p.shroud(21.112,21.972,1.019,.5,"graphite")
    p.box((20.122,0,1.453),(.534,1.347,1.776),"blacked",.084)
    p.tube_group(18.034,True)
    p.skin(out,"bw_usas12",.782,(-10.776,0,-1.687),ratio=4)


def m1216(out):
    """Short skeleton stock. The detachable tube cluster runs below the fore-end."""
    p=MagazineGun(23.943,box=False)
    p.grip(-.961,.513,key="graphite")
    p.side([(-3.137,2.77),(2.59,2.829),(6.318,2.562),(8.631,1.759),
            (7.218,.784),(4.268,.521),(3.389,-.291),(1.796,-.324),(-2.39,.176)],
           2.179,"tough")
    p.box((4.048,0,2.508),(15.898,2.368,1.709),"graphite",.183)
    p.box((-5.29,0,2.432),(6.371,2.358,1.896),"carbon",.388)
    p.box((-7.131,0,2.963),(5.651,2.129,.945),"darkgreen",.313)
    p.side([(-1.493,1.993),(-5.747,.834),(-9.712,.557),(-10.662,.123),
            (-11.154,-1.327),(-12.512,-1.553),(-12.682,2.716),(-8.793,3.257),
            (-4.084,3.086)],2.102,"darkgreen")
    p.box((-11.842,0,.355),(2.619,2.623,4.846),"carbon",.483)
    p.butt(-13.067,2.916,-2.324,2.593,"rubber")
    p.ribbon((-11.299,-1.378),(-3.193,.618),.486,1.656,"graphite")
    p.ribbon((-11.299,-1.277),(-4.626,.743),.289,1.891,"ash")
    p.receiver_pins(1.172)
    # Recessed pins, ambidextrous magazine catch and a stippled selector panel.
    for s in (-1,1):
        p.box((-6.18,1.11*s,1.338),(6.402,.152,.755),"graphite",.072)
        p.box((-2.223,1.116*s,1.239),(1.673,.241,1.496),"phosphate",.1)
        p.disc(-2.171,1.302*s,1.428,.326,s)
        p.ribbon((-2.018,1.478),(-.747,1.902),.201,.114,"carbon",1.366*s)
        p.box((2.693,1.159*s,.532),(1.834,.218,1.058),"tough",.093)
        p.disc(3.043,1.331*s,.542,.284,s,"ash")
        p.disc(-8.371,s*1.193,1.352,.166,s,"phosphate")
        p.disc(-11.49,s*1.316,-.726,.257,s)
        for j in range(5):
            p.ribbon((-7.558+.575*j,1.109),(-7.257+.575*j,1.571),
                     .175,.129,"tough",1.196*s)
    p.box((3.467,0,.172),(1.517,2.691,1.362),"phosphate",.226)
    p.socket("j_reload_plate",(4.832,0,-.224))
    p.slots["tag_xmags"]=p.slots.pop("tag_xmags")
    p.parents.update({"j_reload_plate":"tag_clip","tag_xmags":"j_reload_plate"})
    p.bind("j_reload_plate")
    # Keep four open channels and the collar separately readable at oblique angles.
    p.tube((3.693,0,-.224),(17.413,0,-.224),.498,"blacked",20)
    for i in range(4):
        t=tau*(i+.5)/4
        y,z=.764*cos(t),-.224+.764*sin(t)
        p.tube((4.741,y,z),(17.882,y,z),.526,"tough",20,.515,.067)
        p.tube((16.994,y,z),(17.61,y,z),.545,"bluedsteel",20,bevel=.049)
        p.breech(17.671,18.127,y,z,.519,.344,"graphite",18)
        p.tube((18.038,y,z),(18.082,y,z),.339,"black",18)
        p.tube((18.078,y,z),(18.096,y,z),.081,"ash",12)
        for x in (4.208,6.263,15.813):
            p.tube((x,y,z),(x+.689,y,z),.581,"carbon",16,bevel=.052)
    for x in (4.082,6.278,15.901):
        p.shroud(x,x+.54,-.224,1.324,"blacked",n=24)
        p.shroud(x+.173,x+.334,-.224,1.339,"phosphate",n=24)
    for i in range(8):
        x=7.684+.95*i
        for s in (-1,1):
            p.box((x,s*1.054,.302),(.176,.165,.561),"darkgreen",.042)
            p.box((x,s*1.054,-.754),(.176,.165,.561),"darkgreen",.042)
    p.bind("tag_xmags")
    p.shroud(18.084,18.926,-.224,1.33,"carbon",n=28)
    for i in range(4):
        t=tau*(i+.5)/4
        y,z=.764*cos(t),-.224+.764*sin(t)
        p.tube((18.775,y,z),(20.384,y,z),.525,"tough",18,bevel=.083)
        p.breech(20.116,20.54,y,z,.52,.317,"phosphate",18)
    p.bind()
    p.box((13.622,0,2.468),(10.146,2.11,1.455),"phosphate",.267)
    for x in (9.521,17.356):
        p.box((x,0,1.612),(.972,2.664,1.453),"graphite",.194)
    for s in (-1,1):
        p.box((13.606,1.175*s,1.938),(7.944,.549,1.529),"tough",.188)
        for i in range(8):
            p.vent(10.301+.921*i,2.173,1.436,.567,.311,s,"graphite")
            p.box((10.195+.921*i,1.447*s,1.596),(.49,.136,.346),"carbon",.049)
        p.disc(9.476,1.325*s,1.833,.183,s)
        p.disc(17.31,1.327*s,1.833,.183,s)
    p.box((5.457,0,3.148),(23.381,1.613,.649),"blacked",.139)
    p.track(-5.863,16.775,3.592,43)
    p.tube_group(17.98,True)
    p.iron=(4.926,-.00092)
    p.bridge(-2.873,3.561,16.447,3.557,2.891,3.674,hood=False,family="m27")
    p.skin(out,"bw_m1216",.81,(-10.129,0,-1.435),ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    s12(target)
    usas12(target)
    m1216(target)
