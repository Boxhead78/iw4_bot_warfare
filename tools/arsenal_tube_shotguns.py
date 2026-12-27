"""Receiver-specific tube-fed shotguns and a hinged over-and-under action."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_actions import Action  # noqa: E402
from arsenal_patrol import FINISH  # noqa: E402
from arsenal_bullpups import Bullpup  # noqa: E402

FINISH.update({
    "forest": ((.074,.089,.057), .151, .664),
    "blonde": ((.164,.077,.034), .297, .476),
    "richwood": ((.127,.041,.016), .314, .413),
    "nickel": ((.278,.273,.257), .721, .319),
    "flat": ((.092,.078,.064), .145, .721),
    "caseblue": ((.057,.069,.083), .361, .472),
    "serrated": ((.052,.052,.044), .111, .767),
    "fiber": ((.981,.123,.039), .279, .193),
    "lime": ((.503,.728,.196), .166, .239),
})


class Tube(Action):
    track = Bullpup.track
    vent = Bullpup.vent

    def shoulder(self, end, hi, low, width):
        self.stock([(end-.528,width*.889,hi-.163,low+.046),
                    (end-.292,width,hi,low-.096),(end+.034,width,hi,low)],"pad")
        self.stock([(end,width*.962,hi-.07,low+.071),
                    (end+.156,width*.983,hi-.047,low+.05)],"blacked")
        for i in range(10):
            z=low+.232+i*(hi-low-.711)/9
            self.box((end-.513,0,z),(.101,width*1.613,.13),"serrated",.044)

    def ejection(self, x, z, width):
        self.box((x,0,z),(3.339,width,.143),"black",.039)
        self.bind("j_reload_plate")
        self.box((x+.161,0,z-.074),(2.743,width*.674,.112),"blued",.034)
        self.box((x+.928,0,z-.13),(.977,width*.169,.039),"dark",.018)
        self.bind()
        for s in (-1,1):
            self.box((x,s*width*.511,z-.016),(3.414,.138,.222),"caseblue",.055)

    def back_sight(self, x, z, y, narrow):
        self.bind("tag_sight_on")
        self.box((x,0,z+.118),(1.286,1.496,.29),"blacked",.087)
        self.box((x,0,z+.327),(1.088,1.281,.253),"caseblue",.06)
        if narrow:
            self.ring(x-.039,y,.498,.31,.234,"caseblue",34)
            self.ring(x-.185,y,.419,.319,.082,"charcoal",32)
        for s in (-1,1):
            center=s*(.624 if narrow else .506)
            self.ribbon((x+.229,z+.236),(x-.094,y+.231),.29,.211,"carbon",center)
            self.disc(x+.127,center+.124*s,z+.408,.131,s)
            if not narrow:
                self.box((x-.178,.496*s,y-.025),(.52,.56,.361),"blacked",.072)
                self.tube((x-.454,.428*s,y-.07),(x-.413,.428*s,y-.07),.077,"lime",16)
        self.bind()

    def post(self, x, bottom, top, color):
        self.bind("tag_sight_on")
        self.box((x,0,bottom+.127),(.876,1.44,.334),"caseblue",.082)
        self.box((x,0,bottom+.316),(.582,1.173,.215),"blacked",.054)
        for s in (-1,1):
            self.tube((x,.431*s,bottom+.259),(x-.041,.639*s,top+.292),.112,"blacked",12,.084)
        self.tube((x,0,bottom+.245),(x,0,top),.098,"charcoal",16,.058)
        self.tube((x-.167,0,top-.073),(x+.173,0,top-.073),.073,color,16)
        self.bind()


def twin(out, slug):
    """Same twin-tube platform with two handguards, rail layouts and sight sets."""
    p=Tube()
    tip=18.962 if slug else 18.21
    tone="flat" if slug else "forest"
    for name,pos in (
        ("tag_flash",(tip,0,1.316)),("tag_brass",(-6.841,-.082,-.941)),
        ("tag_clip",(-6.978,.016,-2.36)),("j_reload",(-6.881,0,.532)),
        ("j_pump",(14.459,0,0)),("tag_xmags",(17.24,0,.056)),
        ("tag_silencer",(tip,0,1.316)),("tag_red_dot",(4.176,0,2.658)),
        ("tag_sight_on",(.772,0,2.312)),("j_reload_plate",(-8.409,0,-.469)),
    ):
        p.socket(name,pos)
    p.insert_round()
    p.stock([(-12.844,1.16,1.879,-2.037),(-12.201,1.369,2.048,-2.175),
             (-10.161,1.288,2.036,-1.829),(-5.278,1.266,2.026,-1.055),
             (-2.706,1.276,2.069,-.796),(-.249,1.203,1.939,-.782),
             (4.303,1.177,1.818,-.841),(5.567,1.101,1.667,-.711)],tone)
    p.shoulder(-12.804,1.981,-2.126,1.376)
    p.stock([(-12.548,1.25,2.003,.067),(-11.767,1.401,2.306,-.423),
             (-4.174,1.377,2.297,.113),(-2.528,1.167,1.912,.883)],"caseblue")
    p.box((-5.921,0,2.041),(9.543,1.888,.515),"carbon",.18)
    p.box((1.421,0,1.223),(8.669,2.414,1.445),"charcoal",.251)
    for s in (-1,1):
        p.ribbon((-11.738,.32),(-4.336,.696),.607,.121,"blacked",s*1.341)
        p.box((-7.912,1.316*s,1.217),(5.786,.19,.413),"graphite",.084)
        for i in range(5):
            p.ribbon((-3.496+i*.576,-.321),(-3.212+i*.576,.202),.116,.134,"serrated",s*1.261)
        p.disc(-10.776,s*1.372,.663,.197,s)
        p.disc(-4.029,s*1.326,1.004,.137,s)
        p.disc(-1.338,s*1.273,.884,.164,s)
        p.disc(3.261,s*1.199,.507,.178,s)
        p.disc(4.624,s*1.186,.775,.188,s)
        p.box((.839,1.213*s,.021),(2.252,.184,.728),"graphite",.083)
        p.box((-11.307,1.237*s,-1.096),(1.411,.174,.548),"pad",.072)
        p.box((-11.356,1.324*s,-1.11),(.889,.214,.214),"shadow",.075)
        p.tube((-1.767,.985*s,-.376),(-1.767,1.41*s,-.376),.181,"blued",16)
    p.ejection(-6.827,-1.373,1.758)
    p.box((-9.552,0,-1.874),(1.312,2.078,.465),"carbon",.071)
    p.grip(-2.844,-.381,key="graphite")
    p.box((-2.916,0,-1.069),(2.076,1.693,.441),tone,.114)
    for s in (-1,1):
        p.tube((-2.439,1.21*s,-.628),(-.364,1.206*s,-.017),
               .124,"pad",14)
    # The two under-barrel cylinders are separate from the moving slide.
    p.shroud(4.02,tip-.584,1.316,.593,"caseblue",.472,n=28)
    p.breech(tip-.799,tip,0,1.316,.618,.381,"charcoal",24)
    if slug:
        for i in range(4):
            p.shroud(tip-1.602+i*.216,tip-1.469+i*.216,1.316,.659,"water")
    for s in (-1,1):
        y=.708*s
        p.tube((3.258,y,.029),(17.235,y,.029),.632,"blacked",24)
        p.tube((14.813,y,.029),(16.971,y,.029),.66,"caseblue",24,bevel=.049)
        p.tube((16.953,y,.029),(17.471,y,.029),.668,"graphite",24,bevel=.068)
        p.tube((17.447,y,.029),(17.581,y,.029),.438,"blacked",18,bevel=.048)
        p.bind("tag_xmags")
        p.tube((17.449,y,.029),(19.213,y,.029),.626,"graphite",20)
        p.tube((19.14,y,.029),(19.624,y,.029),.667,"blacked",20,bevel=.069)
        p.bind()
    p.box((16.685,0,.517),(.78,2.95,2.467),"carbon",.335)
    p.box((4.181,0,1.928),(12.577,1.417,.522),"graphite",.138)
    p.box((10.755,0,2.046),(10.519,.783,.263),"caseblue",.066)
    for x in (-1.516,4.441,10.155,15.524):
        p.box((x,0,1.884),(.84,1.691,.628),"blacked",.079)
    p.track(-1.943,15.883,2.47,34)
    p.bind("j_pump")
    p.box((12.372,0,.097),(6.836,3.257,1.736),"carbon",.466)
    for s in (-1,1):
        p.box((12.621,1.461*s,.441),(6.696,.549,1.783),tone,.24)
        for j in range(7):
            x=9.962+j*.863
            p.vent(x,.853,1.749,.509,.459,s,"charcoal")
            p.ribbon((x-.056,-.389),(x+.117,.223),.317,.164,"serrated",1.723*s)
    if slug:
        p.box((12.127,0,-1.044),(6.556,1.392,.441),"blacked",.108)
        for j in range(11):
            p.box((9.58+.514*j,0,-1.226),(.276,1.565,.23),"graphite",.054)
        p.box((14.777,0,-1.439),(.625,2.711,1.354),"charcoal",.174)
    else:
        for j in range(12):
            p.box((9.617+.478*j,0,-.709),(.208,3.282,.486),"pad",.101)
    p.bind()
    p.rest_pose={"j_pump":(11.423,0,0)}
    p.back_sight(.048,2.559,3.223,slug)
    p.post(15.442,2.546,3.221,"fiber" if slug else "lime")
    p.reflex(4.212,2.568,3.712)
    p.quiet(tip,1.316)
    p.skin(out,"bw_ksg" if slug else "bw_ksg12",.927,(-8.126,0,-1.882),ratio=4)


def ksg(out):
    twin(out, True)


def ksg12(out):
    twin(out, False)


def hs10(out):
    """Semi-automatic bullpup with a curved butt cup and offset inspection lamp."""
    p=Tube()
    tip=13.834
    for name,pos in (
        ("tag_flash",(tip,0,.795)),("tag_brass",(-10.784,-.836,.692)),
        ("tag_clip",(-11.258,0,-2.953)),("j_bolt",(-10.063,-1.335,.365)),
        ("j_load",(-12.2,0,-1.191)),("tag_xmags",(10.233,0,-.624)),
        ("tag_silencer",(tip,0,.795)),("tag_red_dot",(-2.963,0,1.621)),
        ("tag_sight_on",(-3.326,0,1.561)),
    ):
        p.socket(name,pos)
    p.insert_round()
    # Pivoting shoulder cup, tubular recoil shield and the locking cap.
    p.shroud(-16.244,-12.501,.488,1.007,"caseblue",1.229,n=28)
    p.shroud(-16.033,-15.611,.488,1.129,"blacked")
    p.shroud(-16.671,-15.911,.488,.796,"machined")
    p.stock([(-17.16,.633,1.631,-2.214),(-16.669,.868,1.682,-2.323),
             (-16.337,.828,1.418,-2.09),(-16.023,.65,1.107,-.763)],"graphite")
    for a,b in [((-17.471,1.679),(-16.931,1.342)),((-16.948,1.374),(-16.874,-1.379)),
                ((-16.874,-1.379),(-17.532,-2.606))]:
        p.ribbon(a,b,.517,1.607,"pad")
    p.stock([(-13.778,1.062,1.373,-.894),(-12.432,1.208,1.489,-1.408),
             (-8.769,1.201,1.482,-1.43),(-6.151,1.072,1.411,-1.398),
             (-4.976,1.115,1.401,-1.132)],"caseblue")
    p.box((-10.241,0,-1.411),(3.73,1.501,.161),"shadow",.061)
    p.bind("j_load")
    p.box((-10.383,0,-1.516),(3.286,1.039,.109),"blued",.028)
    p.box((-9.552,0,-1.584),(.946,.166,.054),"shadow",.024)
    p.bind()
    p.box((-10.444,-1.174,.36),(4.617,.214,1.066),"shadow",.076)
    p.box((-8.27,-1.113,.361),(.697,.168,.52),"blacked",.108)
    p.bind("j_bolt")
    p.box((-10.396,-1.219,.374),(4.093,.205,.824),"machined",.104)
    for s in (-1,1):
        p.tube((-10.141,.732*s,.35),(-10.141,1.71*s,.35),.143,"blacked",14)
        p.box((-10.218,1.715*s,.351),(.686,.227,.437),"graphite",.09)
        for i in range(5):
            p.ribbon((-10.453+i*.117,.204),(-10.382+i*.117,.493),.045,.04,"blued",1.839*s)
    p.bind()
    # One continuous thermoplastic lower with a suspended grip.
    p.stock([(-8.701,.821,1.012,-1.282),(-7.281,1.166,1.42,-1.984),
             (-5.672,1.233,1.429,-1.831),(-3.971,1.337,1.389,-1.222),
             (.396,1.351,1.331,-1.381),(2.341,1.257,1.254,-1.519),
             (3.851,1.224,1.177,-1.437),(4.391,.966,1.002,-1.43)],"graphite")
    p.stock([(-8.113,.642,-.896,-1.754),(-7.776,.812,-1.101,-3.491),
             (-7.149,.873,-1.01,-3.932),(-6.067,.872,-1.042,-2.59),
             (-5.342,.761,-.897,-1.933)],"charcoal")
    p.grip(-6.518,-1.695,key="charcoal")
    p.ribbon((-5.923,-3.324),(-4.029,-3.154),.214,.597,"pad")
    p.ribbon((-4.086,-3.231),(-3.419,-.982),.325,.614,"graphite")
    for s in (-1,1):
        for x,z,w in ((-12.951,-.335,1.101),(-8.194,-.751,1.164),
                      (-5.344,-.353,1.212),(-2.561,.171,1.317),(1.741,-.644,1.284)):
            p.disc(x,s*w,z,.158,s)
        p.box((-.901,1.334*s,.351),(4.895,.105,.587),"blacked",.073)
        for k in range(8):
            x=-3.282+k*.666
            p.vent(x,.319,1.382,.397,.189,s,"caseblue")
        p.ribbon((-7.289,-1.123),(-4.849,-.741),.183,.147,"carbon",1.219*s)
    # Parallel barrel and receiver extension. Broad, scalloped lower.
    p.shroud(2.404,tip-.418,.795,.683,"blacked",.527,32)
    p.shroud(11.733,tip-.144,.795,.56,"caseblue",.552,28)
    p.breech(tip-.304,tip,0,.795,.569,.388,"machined",28)
    p.shroud(2.337,10.156,-.569,.614,"blued")
    p.shroud(9.338,10.581,-.569,.737,"caseblue",.694)
    for j in range(6):
        x=9.575+j*.143
        p.shroud(x,x+.061,-.569,.748,"graphite")
    p.bind("tag_xmags")
    p.shroud(10.49,13.139,-.569,.618,"blued")
    p.shroud(12.831,13.284,-.569,.654,"blacked")
    p.bind()
    p.stock([(2.214,1.187,.782,-1.459),(2.862,1.322,1.059,-1.842),
             (4.456,1.388,.723,-1.967),(8.945,1.352,.428,-1.884),
             (9.777,1.18,.118,-1.617)],"charcoal")
    for i in range(12):
        x=3.14+i*.526
        p.stock([(x-.088,1.412,.296,-1.982),(x+.088,1.402,.326,-1.966)],"graphite")
    # Lamp on the left of the sight axis, with a recessed reflector.
    for x in (-3.146,.84):
        p.tube((x,.884,.662),(x,1.608,1.117),.274,"blued",16)
        p.tube((x-.244,1.531,1.484),(x+.239,1.531,1.484),.662,"blacked",24)
    p.tube((-4.691,1.531,1.484),(1.97,1.531,1.484),.552,"caseblue",28)
    p.tube((1.946,1.531,1.484),(2.649,1.531,1.484),.548,"blacked",28,.85)
    p.breech(2.611,3.409,1.531,1.484,.878,.739,"blacked",28)
    p.tube((2.686,1.531,1.484),(3.319,1.531,1.484),.33,"nickel",24,.747)
    p.tube((3.311,1.531,1.484),(3.329,1.531,1.484),.727,"water",24)
    for j in range(6):
        x=-4.781+j*.089
        p.tube((x,1.531,1.484),(x+.052,1.531,1.484),.579,"charcoal",20)
    # Folding wire handle parks alongside the barrel. Open blade and notch.
    p.cable([(-2.169,-.829,1.112),(-2.296,-1.651,.128),(-1.628,-1.718,-.991),
             (1.182,-1.718,-.991),(1.707,-1.644,.087),(1.476,-.828,1.084)],.124,"machined")
    p.tube((-1.659,-1.718,-.996),(1.232,-1.718,-.996),.218,"pad",18)
    p.box((-2.933,0,1.392),(2.988,1.217,.393),"carbon",.083)
    p.bind("tag_sight_on")
    p.box((-3.033,0,1.742),(1.769,1.267,.47),"caseblue",.093)
    for s in (-1,1):
        p.box((-3.471,s*.389,2.093),(.642,.436,.436),"blacked",.043)
        p.tube((-3.81,s*.34,2.149),(-3.775,s*.34,2.149),.056,"mark",14)
    p.shroud(11.341,12.286,.795,.731,"carbon")
    p.ribbon((11.66,1.226),(11.927,2.266),.443,.191,"blacked")
    p.tube((11.583,0,2.194),(12.133,0,2.194),.068,"mark",16)
    p.bind()
    p.reflex(-2.829,1.564,2.777)
    p.quiet(tip,.795)
    p.skin(out,"bw_hs10",.938,(-6.521,0,-.757),ratio=4)

def olympia(out):
    """Walnut, a scalloped box lock and two full-length barrels on one pivot."""
    p=Tube()
    tip=30.553
    upper,lower=2.561,1.416
    for name,pos in (
        ("j_reload",(5.474,0,-.07)),("j_back_lock",(.319,0,1.585)),
        ("j_back_switch",(-2.576,0,.452)),("tag_flash",(tip,0,upper)),
        ("tag_brass",(2.385,0,1.43)),("j_pump",(10.175,0,.337)),
        ("j_le_bullet",(2.503,0,upper)),("j_ri_bullet",(2.506,0,lower)),
        ("tag_sight_on",(3.611,0,3.319)),
    ):
        p.socket(name,pos)
    p.parents={k:"j_reload" for k in ("j_le_bullet","j_ri_bullet","j_pump","tag_flash","tag_sight_on")}
    p.view_only={"j_le_bullet","j_ri_bullet"}
    p.optional=p.optional | p.view_only
    p.stock([(-16.547,.934,.966,-3.596),(-15.657,1.083,1.217,-3.228),
             (-10.121,1.332,1.389,-2.523),(-8.97,1.299,1.337,-2.135),
             (-7.944,1.213,.885,-1.685),(-6.224,.964,.974,-1.167),
             (-4.741,.927,1.238,-1.241),(-3.258,.858,1.719,-1.897),
             (-2.461,.842,2.117,-1.773),(-1.623,.907,2.291,-.326),
             (-.45,.866,2.481,-.073)],"richwood")
    p.shoulder(-16.552,1.009,-3.561,.991)
    p.stock([(-16.437,1.012,1.044,-3.568),(-16.351,1.018,1.052,-3.531)],"blonde")
    p.stock([(-10.584,1.227,1.353,-.696),(-8.949,1.251,1.292,-1.197),
             (-7.511,1.149,.914,-.349),(-6.474,1.014,.997,-.033)],"blonde")
    for s in (-1,1):
        for i in range(14):
            x=-6.688+.321*i
            y=(.977 if x<-4.456 else .899)*s
            z=(x+6.317)*.127
            p.ribbon((x-.165,z-.672),(x+.206,z+.579),.038,.052,"blonde",y)
            p.ribbon((x+.164,z-.586),(x-.166,z+.536),.034,.051,"caseblue",y)
        p.ribbon((-4.191,-.581),(-1.536,.281),.043,.044,"blued",s*.923)
        p.ribbon((-6.241,.632),(-1.541,1.741),.059,.063,"blonde",s*.917)
    p.ribbon((-4.138,-1.288),(-2.781,-2.235),.292,1.782,"blacked")
    p.bow(-1.971,-.105,3.251,.507)
    p.box((.176,0,.164),(4.811,1.727,.478),"caseblue",.126)
    # A silver receiver, engraved side plates and a transverse hinge.
    p.stock([(-2.074,.796,1.956,-.298),(-1.081,.991,2.513,-.207),
             (.088,1.101,2.927,-.099),(1.582,1.156,3.135,-.051),
             (2.454,1.106,3.176,-.032)],"nickel")
    p.box((3.759,0,.158),(3.886,2.041,.762),"nickel",.119)
    p.tube((5.476,-1.186,-.07),(5.476,1.186,-.07),.558,"caseblue",28)
    for s in (-1,1):
        p.box((3.993,.974*s,.662),(3.998,.271,1.693),"nickel",.123)
        p.disc(5.472,1.193*s,-.071,.421,s)
        p.disc(.092,s*1.083,2.324,.135,s)
        p.disc(-1.281,s,1.184,.176,s)
        for x,z,r in ((.673,1.201,.793),(1.777,1.727,.524),(3.679,.635,.544)):
            y=(1.174 if x<2 else 1.126)*s
            for i in range(19):
                a=tau*i/19
                b=tau*(i+1)/19
                radius=r*(1+.068*cos(6*a))
                end=r*(1+.068*cos(6*b))
                p.tube((x+radius*cos(a),y,z+radius*sin(a)),
                       (x+end*cos(b),y,z+end*sin(b)),.022,"caseblue",6)
            p.tube((x,y-.031*s,z),(x,y+.011*s,z),r*.179,"blacked",14)
        p.ribbon((-1.547,.407),(2.271,.333),.057,.039,"caseblue",s*1.121)
    p.bind("j_back_lock")
    p.box((.823,0,3.022),(1.867,.702,.331),"blued",.129)
    p.ribbon((-.11,2.946),(-2.516,2.301),.234,.514,"caseblue")
    p.box((-2.15,0,2.477),(1.002,.833,.221),"graphite",.097)
    for k in range(6):
        x=-2.626+.147*k
        p.box((x,0,2.588),(.078,.792,.072),"machined",.018)
    p.bind("j_back_switch")
    p.box((-3.421,0,1.899),(1.158,.469,.246),"blacked",.087)
    p.box((-3.283,0,2.01),(.152,.299,.114),"red",.032)
    p.bind("j_reload")
    for height in (upper,lower):
        p.breech(2.592,5.818,0,height,.616,.435,"machined",32)
        p.breech(2.558,2.772,0,height,.618,.43,"carbon",30)
        p.shroud(5.664,12.919,height,.614,"blued",.537,32)
        p.shroud(12.829,tip-.726,height,.541,"caseblue",.492,28)
        p.breech(tip-.789,tip,0,height,.51,.387,"blued",30)
        p.breech(tip-.084,tip+.018,0,height,.514,.395,"machined",30)
        for i in range(3):
            p.shroud(5.728+i*.134,5.812+i*.134,height,.637,"blacked")
    for s in (-1,1):
        p.box((4.831,s*.611,1.994),(4.569,.283,2.117),"blued",.117)
        p.box((3.228,s*.744,1.958),(1.247,.104,1.122),"caseblue",.092)
        p.ribbon((6.257,2.011),(tip-.467,1.99),.189,.137,"blacked",.307*s)
    p.box((16.466,0,3.308),(27.713,.448,.097),"caseblue",.034)
    for k in range(13):
        x=3.12+2.218*k
        p.box((x,0,3.139),(.531,.378,.297),"carbon",.029)
    for s in (-1,1):
        p.box((4.101,s*.211,3.333),(2.881,.048,.118),"machined",.018)
    p.bind("tag_sight_on")
    p.box((3.991,0,3.337),(.475,.961,.152),"carbon",.05)
    for s in (-1,1):
        p.box((3.826,.305*s,3.525),(.329,.248,.347),"blacked",.041)
        p.tube((3.648,.284*s,3.629),(3.676,.284*s,3.629),.063,"mark",14)
    p.box((29.558,0,3.439),(1.273,.339,.267),"blacked",.046)
    p.tube((28.783,0,3.599),(30.101,0,3.599),.085,"fiber",18)
    p.bind("j_pump")
    p.stock([(6.011,1.106,.624,-.811),(6.453,1.236,1.234,-1.017),
             (8.657,1.354,1.208,-1.018),(12.439,1.254,1.257,-.892),
             (14.098,1.221,1.138,-.678),(15.878,.941,.992,-.316),
             (16.447,.633,.776,.181)],"richwood")
    for s in (-1,1):
        p.ribbon((6.771,.887),(14.944,.839),.078,.081,"blonde",1.192*s)
        for j in range(21):
            x=7.186+j*.298
            y=(1.313 if x<10.479 else 1.382-.025*(x-9))*s
            p.ribbon((x-.16,-.501),(x+.195,.66),.056,.06,"blonde",y)
            p.ribbon((x+.16,-.478),(x-.193,.643),.046,.049,"blacked",y)
    p.box((11.843,0,-.993),(3.16,.464,.161),"blued",.055)
    for tag in ("j_le_bullet","j_ri_bullet"):
        p.bind(tag)
        x,y,h=p.slots[tag]
        p.shroud(x-.062,x+.019,h,.411,"brass")
        p.shroud(x+.02,x+.59,h,.391,"brass")
        p.shroud(x+.57,x+2.378,h,.371,"hull")
        p.shroud(x-.075,x-.05,h,.147,"shadow")
        p.shroud(x-.091,x-.071,h,.105,"machined")
        p.shroud(x+2.367,x+2.393,h,.337,"crimp")
    p.bind()
    p.skin(out,"bw_olympia",.983,(-4.783,0,-1.334),ratio=4)

if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    hs10(target)
    olympia(target)
    ksg(target)
    ksg12(target)
