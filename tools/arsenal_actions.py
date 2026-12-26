"""Pump and bolt action class weapons in the mounted hand animation space."""
from pathlib import Path
from math import cos, sin, tau
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_vintage import Rifle, FINISH  # noqa: E402


FINISH.update({
    "hull": ((.356, .032, .016), .144, .589),
    "crimp": ((.154, .021, .014), .101, .616),
    "jacket": ((.318, .114, .044), .507, .314),
    "stock": ((0.067, 0.079, 0.053), 0.146, 0.64),
    "pecan": ((0.15, 0.065, 0.027), 0.162, 0.55),
    "recess": ((0.04, 0.015, 0.006), 0.082, 0.68),
    "lens": ((0.008, 0.023, 0.031), 0.66, 0.18),
    "enamel": ((0.032, 0.033, 0.032), 0.26, 0.45),
    "charcoal": ((0.019, 0.022, 0.021), 0.21, 0.41),
})


class Action(Rifle):
    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        # Keep the near ocular, turret and bolt readable from the shoulder.
        if all(v[0] < -4 for v in rows[0]) and any(v[0] > -12.1 for v in rows[0]):
            for i in range(base, len(self.vertices)):
                self.density[i] *= 3.63

    def insert_round(self, bolt=False):
        """One cartridge in the loading hand, never in the dropped item."""
        joint = "bullet_joint" if bolt else "tag_clip"
        self.view_only = {joint}
        self.bind(joint)
        x,y,z = self.slots[joint]
        start = len(self.vertices)

        def band(a, b, r, key, end=None, bevel=0):
            self.tube((x+a,y,z), (x+b,y,z), r, key, 24, end, bevel)

        if bolt:
            band(-1.382,-1.296,.24,"brass",bevel=.014)
            band(-1.303,-1.243,.209,"brass")
            band(-1.251,.139,.24,"brass",.222)
            band(.131,.415,.222,"brass",.167)
            band(.409,.635,.167,"brass")
            band(.618,.941,.153,"jacket",.145)
            band(.935,1.203,.145,"jacket",.088)
            band(1.195,1.404,.088,"jacket",.023)
            band(-1.391,-1.373,.103,"jacket")
        else:
            band(-1.213,-1.137,.408,"brass",bevel=.013)
            band(-1.147,-.687,.387,"brass")
            band(-.703,1.214,.369,"hull",bevel=.029)
            band(-1.222,-1.204,.154,"shadow")
            band(-1.227,-1.215,.13,"machined")
            band(1.209,1.217,.308,"crimp")
            for j in range(8):
                t = j*tau/8
                self.tube((x+1.215,y,z), (x+1.215,y+.312*cos(t),z+.312*sin(t)), .014,"hull",6)
        for i in range(start,len(self.vertices)):
            self.density[i] *= 2.45
        self.bind()

    def stock(self, sections, key):
        def loop(x, width, top, lower):
            center = (lower+top)*0.5
            height = (top-lower)*0.5
            return [(x, y*width, center+z*height) for y,z in (
                (0.32, 1), (-0.32, 1), (-0.69, 0.956), (-0.895, 0.847),
                (-1, 0.675), (-1, -0.622), (-0.894, -0.853), (-0.63, -0.975),
                (-0.312, -1), (0.34, -1), (0.655, -0.983), (0.891, -0.853),
                (1, -0.608), (1, 0.691), (0.902, 0.845), (0.689, 0.952))]

        self.solid([loop(*v) for v in sections], key, True)

    def bow(self, x, z, width, side=0.41):
        # A rounded trigger guard with an open centre.
        points = [(x, z), (x+.133, z-1.024), (x+.463, z-1.346),
                  (x+width-.297, z-1.358), (x+width, z-1.097), (x+width+.137, z)]
        for a,b in zip(points, points[1:]):
            self.ribbon(a, b, 0.183, side, "blued")
        self.ribbon((x+.984,z+.12), (x+.673,z-.551), 0.211, 0.222, "machined")
        self.ribbon((x+.674,z-.531), (x+.911,z-.948), 0.197, 0.21, "machined")
        self.tube((x+.326, -.417, z-.308), (x+.326, .47, z-.308), .126, "shadow", 16)
        self.tube((x+.326, -.496, z-.308), (x+.326, -.423, z-.308), .111, "red", 16)

    def swivel(self, x, z):
        self.tube((x,0,z), (x,0,z-.347), .18, "blued", 16, bevel=.052)
        self.tube((x,-.331,z-.248), (x,.331,z-.248), .099, "panel", 12)
        for s in (-1, 1):
            self.tube((x,s*.269,z-.25), (x-.324,s*.581,z-.689), .071, "panel", 10)
        self.tube((x-.324,-.58,z-.689), (x-.324,.58,z-.689), .075, "slate", 10)


def pump(out):
    """Fixed wood stock, individually ribbed slide and tubular magazine."""
    p = Action()
    for tag, point in (
        ("tag_flash", (23.556, 0, 1.325)), ("tag_brass", (3.093, 0, 1.407)),
        ("tag_clip", (3.189, 0, -2.112)), ("j_reload", (3.851, 0, 1.171)),
        ("j_pump", (14.459, 0, 0)), ("tag_xmags", (18.728, 0, 0)),
        ("tag_silencer", (23.556, 0, 1.325)), ("tag_red_dot", (2.041, 0, 2.118)),
        ("tag_sight_on", (1.123, 0, 2.153)),
    ):
        p.socket(tag, point)
    p.socket("j_reload_plate", (1.61, 0, -.27))
    p.insert_round()
    p.stock([(-15.409, .854, .963, -3.437), (-14.987, .936, 1.078, -3.471),
             (-12.4, .947, 1.143, -2.872), (-9.12, .891, 1.217, -2.201),
             (-6.758, .854, 1.281, -1.924), (-5.984, .819, 1.287, -1.842),
             (-5.342, .768, .894, -1.853), (-4.741, .723, .608, -1.958),
             (-3.81, .675, .502, -2.189), (-3.41, .655, .549, -2.315),
             (-2.742, .672, .918, -2.531), (-2.29, .657, 1.125, -2.383),
             (-1.88, .662, 1.304, -1.584), (-1.52, .681, 1.449, -.773),
             (-.868, .759, 1.763, -.416), (-.249, .863, 1.938, -.299)], "pecan")
    p.stock([(-15.992, .851, .745, -3.227), (-15.819, .948, 1.06, -3.491),
             (-15.321, .936, 1.092, -3.537)], "rubber")
    p.stock([(-15.395,.933,1.077,-3.512),(-15.241,.941,1.099,-3.503)], "oil")
    p.stock([(-.677, .817, 1.918, -.382), (-.216, .927, 2.07, -.421),
             (.799, .942, 2.17, -.469), (5.879, .936, 2.17, -.462),
             (6.216, .925, 2.113, -.416), (6.411, .817, 2.054, -.362)], "blued")
    p.bow(-.597, -.364, 2.338)
    p.swivel(-12.979, -2.947)
    for s in (-1, 1):
        for j in range(10):
            x = -4.734+j*.229
            p.ribbon((x,-1.317-j*.051), (x+.804,.224+j*.042), .043, .064, "recess", s*.668)
            p.ribbon((x,-.017+j*.031), (x+.819,-1.538-j*.025), .041, .064, "brunette", s*.671)
        for x,z,r in ((.058,.362,.158), (1.326,.371,.181), (5.932,.332,.092)):
            p.disc(x, s*.915, z, r, s)
        p.band(3.627, .377, .94, 3.414, s)
        p.tube((4.564,s*.924,.75), (4.564,s*.954,.75), .089, "slate", 20)
        p.tube((2.644, s*.995, .034), (10.681, s*.732, .023), .095, "machined", 10)
    p.box((3.849,0,-.469), (3.39,1.084,.093), "black", .044)
    p.bind("j_reload_plate")
    p.box((3.871,0,-.519), (3.024,.876,.059), "alloy", .027)
    p.bind()
    p.box((3.067,-.899,1.364), (3.694,.121,1.134), "dark", .057)
    p.bind("j_reload")
    p.box((3.469,-.952,1.404), (3.102,.089,.849), "machined", .038)
    p.box((3.659,-1.013,1.172), (2.517,.058,.081), "shadow", .016)
    p.bind()
    p.shroud(6.141, 23.019, 1.325, .712, "oil", .556, 30)
    p.shroud(6.141, 18.642, .061, .536, "black")
    p.shroud(6.299, 7.463, 1.325, .774, "blued")
    p.shroud(18.066, 18.687, .061, .639, "panel")
    p.shroud(18.177, 18.584, 1.325, .659, "enamel")
    p.box((18.383,0,.643), (.427,1.138,1.13), "panel", .131)
    p.swivel(18.389,-.49)
    p.shroud(18.556,18.897,.061,.581,"enamel")
    p.breech(22.945, 23.556, 0, 1.325, .569, .401, "panel", 30)
    p.bind("tag_xmags")
    p.shroud(18.782,22.298,.061,.502,"blued")
    p.shroud(22.02,22.586,.061,.579,"oil")
    for i in range(4):
        x = 22.094+i*.104
        p.shroud(x,x+.046,.061,.603,"charcoal")
    p.bind("j_pump")
    p.shroud(9.877, 17.517, .061, .742, "rubber")
    p.stock([(9.722,.921,.847,-.746), (10.14,1.079,1.091,-.986),
             (16.753,1.086,1.081,-.982), (17.46,.913,.717,-.81)], "brunette")
    for j in range(14):
        x = 10.064+j*.476
        p.stock([(x,1.063,1.106,-.986), (x+.048,1.123,1.118,-1.033),
                 (x+.326,1.124,1.119,-1.034), (x+.393,1.07,1.077,-.972)], "pecan")
    for s in (-1,1):
        p.box((13.402,s*1.127,.211), (5.906,.051,.23), "brunette", .023)
        p.ribbon((10.491,-.083),(16.468,-.082),.058,.052,"carved",s*1.13)
    p.bind()
    p.quiet(23.556,1.325)
    p.bind("tag_sight_on")
    p.box((.988,0,2.214), (2.635,1.202,.294), "black", .078)
    p.box((.658,0,2.478), (1.036,1.249,.418), "panel", .073)
    p.box((.512,0,2.773), (.544,1.344,.271), "oil", .045)
    for s in (-1,1):
        p.ribbon((.532,2.883),(.621,3.271),.379,.361,"charcoal",s*.459)
        p.tube((.382,s*.449,3.128),(.341,s*.449,3.128),.065,"mark",16)
        p.disc(.763,s*.602,2.446,.133,s)
    p.shroud(21.532,22.578,1.325,.614,"blued")
    p.ribbon((21.893,1.566),(21.991,2.948),.45,.464,"panel")
    p.ribbon((21.973,2.872),(22.686,1.734),.178,.378,"enamel")
    p.tube((21.878,0,2.916), (21.878,0,3.247), .108,"panel",16,.072)
    p.tube((21.788,0,3.23),(22.061,0,3.23),.061,"amber",14)
    p.bind()
    p.reflex(2.101,2.154,3.712)
    # The third-person support hand closes about three units behind the view grip.
    p.rest_pose = {"j_pump": (11.441, 0, 0)}
    p.skin(out, "bw_w1200", .912, (-9.336,0,-2.163), ratio=4)


def optic(p):
    """Fixed scope with separated ring feet, knurled focus and elevation drum."""
    h = 3.448
    for x in (-5.893, -.74):
        p.box((x,0,2.284),(1.428,1.428,.412),"blued",.076)
        p.box((x,0,2.6),(1.286,1.126,.31),"charcoal",.064)
        p.shroud(x-.467,x+.467,h,.821,"enamel")
        for s in (-1,1):
            p.box((x,s*.769,h),(.968,.537,.184),"blued",.041)
            for dx in (-.292,.292):
                p.tube((x+dx,s*.861,h+.065), (x+dx,s*.861,h+.183), .097, "alloy", 8)
            p.tube((x,s*.536,2.547), (x,s*.788,2.547), .116, "alloy", 12)
    p.shroud(-9.632,1.685,h,.687,"charcoal")
    p.shroud(-10.547,-8.591,h,.91,"panel",.686,38)
    p.shroud(-12.461,-10.264,h,.931,"black",n=42)
    p.shroud(-11.98,-11.743,h,.974,"olive",n=42)
    p.shroud(-11.452,-10.802,h,1.008,"charcoal",n=42)
    for k in range(48):
        angle = k*tau/48
        y,z = cos(angle)*1.01, h+sin(angle)*1.01
        p.tube((-11.358,y,z), (-10.907,y,z), .043, "panel", 7)
    for i in range(3):
        p.shroud(-12.461+i*.108,-12.394+i*.108,h,.966,"charcoal",n=36)
    p.ring(-12.49,h,.952,.78,.217,"rubber",44)
    p.ring(-12.423,h,.801,.733,.219,"black",44)
    p.shroud(-12.512,-12.4,h,.754,"lens",n=40)
    p.ring(-12.53,h,.739,.714,.016,"slate",40)
    p.shroud(1.46,4.039,h,.679,"black",1.293,36)
    p.ring(4.876,h,1.291,1.119,.887,"charcoal",40)
    for i in range(4):
        x = 4.015+.113*i
        p.shroud(x,x+.061,h,1.313,"panel",n=36)
    p.shroud(4.618,4.682,h,1.169,"lens",n=36)
    p.ring(5.641,h,1.324,1.162,.095,"panel",40)
    p.shroud(-4.031,-2.61,h,.794,"blued")
    p.tube((-3.271,0,h+.514), (-3.271,0,h+1.106), .533,"panel",24,bevel=.054)
    p.tube((-3.271,0,h+1.048), (-3.271,0,h+1.483), .591,"black",28,bevel=.036)
    for i in range(26):
        t = i*tau/26
        x,y = -3.271+cos(t)*.583, sin(t)*.583
        p.tube((x,y,h+1.152), (x,y,h+1.411), .049,"slate",8)
        x,y = -3.271+cos(t)*.537,sin(t)*.537
        p.tube((x,y,h+.88), (x,y,h+(.986 if i%2 else 1.052)), .014,"mark",6)
    p.tube((-3.271,-.532,h),(-3.271,-1.333,h),.468,"panel",24,bevel=.075)
    p.tube((-3.271,-.966,h),(-3.271,-1.291,h),.543,"charcoal",32,bevel=.05)
    p.disc(-3.271,-1.329,h,.267,-1)


def bolt(out):
    """Sporting stock with a raised comb, narrow fore-end and hinged floorplate."""
    p = Action()
    for tag, point in (
        ("tag_flash", (24.009, 0, 1.695)), ("tag_brass", (-3.813, -.427, 1.546)),
        ("j_bolt", (-6.779, 0, 1.682)), ("tag_xmags", (-3.452, 0, -.632)),
        ("tag_silencer", (24.009, 0, 1.695)),
    ):
        p.socket(tag, point)
    p.socket("bullet_joint", (-3.71, -.04, 1.81))
    p.insert_round(bolt=True)
    p.stock([(-21.482,.922,1.064,-3.127),(-21.017,.98,1.267,-3.301),
             (-17.438,.97,1.29,-2.614),(-14.418,.873,1.351,-2.114),
             (-13.437,.858,1.348,-2.112),(-12.504,.827,1.289,-2.324),
             (-11.813,.796,.948,-2.491),(-10.97,.791,.591,-2.803),
             (-10.263,.77,.573,-2.863),(-9.673,.741,.726,-2.522),
             (-8.796,.742,1.012,-.993),(-8.069,.769,1.223,-.519),
             (-6.757,.842,1.291,-.346),(-1.833,.993,1.367,-.325),
             (1.828,1.056,1.448,-.289),(6.741,1.098,1.479,-.16),
             (9.151,1.083,1.441,.007),(10.643,1.074,1.386,.154),
             (11.044,.992,1.381,.279),(11.229,.874,1.272,.554)], "stock")
    p.stock([(-22.251,.89,.891,-3.002),(-22.176,.929,1.101,-3.169),
             (-21.987,.985,1.228,-3.337),(-21.36,.988,1.256,-3.332)], "rubber")
    p.stock([(-21.52,.993,1.25,-3.31),(-21.33,.999,1.266,-3.338)], "shadow")
    p.stock([(-20.442,.97,1.384,-.526),(-19.867,1.06,1.52,-.582),
             (-14.212,.994,1.573,-.221),(-13.374,.883,1.518,-.078)], "olive")
    p.swivel(-18.903,-2.866)
    p.swivel(9.341,.091)
    p.bow(-8.229,-.343,2.305,.371)
    p.box((-3.369,0,-.331), (4.675,1.522,.333),"enamel",.106)
    p.box((-3.364,0,-.551), (4.223,1.298,.216),"blued",.08)
    p.bind("tag_xmags")
    p.box((-3.318,0,-1.028), (3.844,1.158,1.438),"shadow",.099)
    for s in (-1,1):
        for j in range(3):
            p.box((-4.34+j*.944,s*.574,-1.18),(.226,.078,.914),"panel",.036)
    p.box((-3.345,0,-1.81),(3.957,1.374,.235),"black",.084)
    p.bind()
    for s in (-1,1):
        p.ribbon((1.772,.413),(8.945,.707),.405,.093,"olive",s*1.069)
        p.ribbon((1.495,.866),(9.396,1.127),.071,.066,"shadow",s*1.061)
        for i in range(31):
            x = 1.933+i*.223
            p.ribbon((x,.235+(x-1.77)*.043), (x+.341,.608+(x-1.77)*.041), .03,.037,"shadow",s*1.111)
        for i in range(8):
            x = -11.987+i*.233
            p.ribbon((x,-1.654), (x+.439,-.261), .051,.048,"forest",s*.78)
        p.disc(-1.956,s*.978,.361,.128,s)
        p.disc(8.534,s*1.083,.511,.129,s)
    p.shroud(-8.133,-5.542,1.682,.737,"blued")
    p.shroud(-5.614,-1.276,1.682,.659,"enamel")
    p.shroud(-1.397,.616,1.682,.783,"panel")
    p.box((-3.578,-.611,1.649), (3.897,.124,.839),"dark",.058)
    p.bind("j_bolt")
    p.shroud(-7.835,-1.605,1.682,.531,"machined")
    p.box((-3.462,-.653,1.68), (3.429,.141,.624),"alloy",.055)
    p.shroud(-8.918,-7.228,1.682,.61,"charcoal")
    p.shroud(-9.141,-8.928,1.682,.462,"slate")
    p.shroud(-9.177,-9.097,1.682,.215,"shadow")
    p.tube((-6.782,-.381,1.721), (-7.084,-1.362,1.531), .273,"blued",20,.195,.065)
    p.tube((-7.027,-1.302,1.581), (-7.851,-1.793,.129), .199,"blued",20,.151,.033)
    p.tube((-7.737,-1.727,.443), (-8.261,-2.079,-.534), .417,"panel",24,.578,.187)
    for i in range(4):
        x,y,z = -7.902-i*.086,-1.838-i*.058,.14-i*.16
        p.tube((x,y,z), (x-.04,y-.026,z-.071), .509+i*.024,"charcoal",18)
    p.bind()
    p.ribbon((-7.655,1.059), (-8.402,1.826), .185, .241, "black", -.939)
    p.box((-8.46,-.947,1.867), (.464,.361,.224),"slate",.081)
    p.shroud(.163,3.713,1.695,.701,"enamel",.631)
    p.shroud(3.606,23.487,1.695,.622,"blued",.472,32)
    p.shroud(.12,.541,1.695,.814,"shadow")
    p.shroud(22.947,23.522,1.695,.505,"panel")
    p.breech(23.361,24.009,0,1.695,.501,.215,"blued",30)
    p.quiet(24.009,1.695)
    optic(p)
    p.skin(out,"bw_r700",.867,(-3.213,0,-2.274),ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    pump(target)
    bolt(target)
