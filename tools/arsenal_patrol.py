"""Short and modular pumps. Geometry is authored in the IW4 hand pose."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_actions import Action, FINISH  # noqa: E402


FINISH.update({
    "stock_oak": ((.23, .102, .037), .127, .63),
    "blacked": ((.026, .024, .023), .34, .406),
    "water": ((.055, .066, .068), .32, .382),
    "pad": ((.036, .038, .034), .059, .72),
    "oxide": ((.061, .055, .036), .211, .516),
    "case": ((.32, .041, .021), .124, .683),
    "safety": ((.04, .157, .059), .184, .61),
    "glass": ((.013, .019, .025), .67, .193),
})


class Patrol(Action):
    def __init__(self, modern):
        super().__init__()
        self.modern = modern
        self.end = 23.79 if modern else 19.33
        self.tube_end = 19.417 if modern else 16.733
        # Both sets use the fore-end, reload and brass references of the
        # same hand motions. Barrel length and shell carrier are independent.
        for tag, pos in (
            ("tag_flash", (self.end, 0, 1.316)), ("tag_brass", (3.554, -.1, 1.39)),
            ("tag_clip", (3.148, 0, -2.135)), ("j_reload", (3.812, 0, 1.271)),
            ("j_pump", (14.459, 0, 0)), ("tag_xmags", (self.tube_end, 0, .037)),
            ("tag_silencer", (self.end, 0, 1.316)), ("tag_red_dot", (2.976, 0, 2.163)),
            ("tag_sight_on", (.788, 0, 2.132)),
        ):
            self.socket(tag, pos)

        self.socket("j_reload_plate", (1.61, 0, -.27))
        self.insert_round()

    def breech_group(self):
        if self.modern:
            self.stock([(-.899, .802, 1.515, -.343), (-.397, .956, 1.974, -.421),
                        (.383, 1.034, 2.117, -.535), (5.815, 1.039, 2.129, -.5),
                        (6.371, .989, 2.087, -.473), (6.774, .887, 1.953, -.334)], "water")
            self.ladder(2.781, 5.693, 2.182, 1.27)
        else:
            self.stock([(-.751, .772, 1.714, -.379), (-.247, .941, 2.064, -.475),
                        (5.807, .957, 2.046, -.429), (6.281, .819, 1.983, -.374)], "blacked")
            self.box((2.311, 0, 2.078), (4.879, .393, .102), "panel", .03)
            for x in (.189, 1.926, 3.263, 4.353):
                self.tube((x,0,2.104), (x,0,2.137), .109, "oil", 16)
        self.bow(-.527, -.389, 2.346)
        for s in (-1, 1):
            y = s * (1.016 if self.modern else .938)
            for x,z,r in ((.17, .4, .159), (1.461, .443, .137), (5.588, .308, .109)):
                self.disc(x, y, z, r, s)
            self.band(3.553, .124, abs(y), 2.786, s)
            self.tube((4.871,y,.307), (11.832,s*.786,.061), .102, "alloy", 12)
        self.box((3.868,0,-.488), (3.301,1.176,.126), "shadow", .055)
        self.bind("j_reload_plate")
        self.box((3.904,0,-.571), (2.956,.917,.087), "alloy", .038)
        self.box((5.018,0,-.62), (.873,.183,.027), "dark", .012)
        self.bind()
        edge = -.975 if self.modern else -.899
        self.box((3.151,edge,1.487), (3.854,.18,1.043), "shadow", .087)
        self.bind("j_reload")
        self.box((3.173,edge-.087,1.486), (3.435,.142,.825), "machined", .052)
        self.box((4.329,edge-.151,1.227), (1.183,.044,.093), "shadow", .021)
        self.bind()
        self.shroud(6.009, self.tube_end, .037, .569, "blued", .517)
        self.shroud(self.tube_end-.621, self.tube_end+.216, .037, .626, "oil")
        for i in range(5):
            x = self.tube_end - .318 + .09*i
            self.shroud(x, x+.053, .037, .655, "panel")
        self.bind("tag_xmags")
        self.shroud(self.tube_end+.122, self.end-.587, .037, .516, "blued")
        self.shroud(self.end-.892, self.end-.417, .037, .573, "panel")
        self.bind()
        self.shroud(6.041, self.end-.506, 1.316, .746, "blued", .565, 28)
        self.shroud(6.156, 7.081, 1.316, .781, "oil")
        collar = self.tube_end-.929
        self.shroud(collar-.191, collar+.14, 1.316, .735, "charcoal")
        self.box((collar,0,.699),(.371,1.079,1.374),"charcoal",.097)
        self.swivel(collar, -.471)
        self.breech(self.end-.591, self.end, 0, 1.316, .597, .414, "panel", 32)
        self.quiet(self.end, 1.316)

    def stakeout(self):
        # The short, raked wood furniture leaves the heel of the hand visible.
        self.stock([(-5.019, .741, -1.764, -3.417), (-4.65, .801, -1.179, -3.48),
                    (-4.176, .83, -.487, -3.537), (-3.81, .791, .004, -3.129),
                    (-3.609, .756, .173, -2.874), (-3.17, .718, .38, -2.362),
                    (-2.823, .728, .448, -1.683), (-2.476, .766, .508, -.884),
                    (-1.924, .811, .943, -.412), (-1.053, .849, 1.779, -.274),
                    (-.682, .854, 1.861, -.344), (-.375, .894, 1.991, -.431)], "stock_oak")
        self.stock([(-5.214,.694,-2.083,-3.381),(-5.062,.768,-1.785,-3.497),
                    (-4.716,.807,-1.431,-3.513)], "pad")
        for s in (-1, 1):
            self.disc(-4.091, s*.792, -2.448, .155, s)
            for i in range(7):
                x = -4.206+i*.192
                self.ribbon((x,-1.768+.153*i),(x+.297,-.754+.157*i),.061,.058,"recess",s*.754)
            self.ribbon((-4.34,-2.024),(-3.133,-.883),.118,.062,"carved",s*.788)
            self.ribbon((-4.063,-.401),(-2.885,.29),.076,.071,"carved",s*.74)
        self.tube((-1.101,0,1.804), (-.958,0,1.916), .207, "blued", 16)
        self.box((-1.147,0,1.996),(.698,.518,.185),"shadow",.085)
        for i in range(4):
            self.box((-1.376+i*.142,0,2.073),(.076,.48,.076),"alloy",.022)
        self.bind("j_pump")
        self.stock([(9.702,.929,.896,-.814), (9.931,1.163,1.02,-1.029),
                    (10.532,1.191,1.071,-1.122), (11.009,1.148,1.052,-1.094),
                    (15.916,1.121,1.106,-.996), (16.753,1.173,1.053,-.968),
                    (17.281,1.009,.963,-.879)], "stock_oak")
        for j in range(12):
            x = 10.77+.446*j
            self.stock([(x,1.153,1.101,-1.117), (x+.089,1.165,1.119,-1.134),
                        (x+.119,1.16,1.098,-1.116)], "recess")
        for s in (-1,1):
            for i in range(3):
                self.ribbon((10.396,.291+i*.158),(16.674,.357+i*.153),.064,
                            .094,"brunette",s*1.117)
        # Webbing hangs beneath the slide. It moves with the off-hand.
        for s in (-1,1):
            for j in range(2):
                x = 10.288+j*5.87
                self.disc(x, s*1.177, -.406, .142, s, "blacked")
        for x in (10.29,16.158):
            self.box((x,0,-1.107),(.514,1.738,.147),"pad",.062)
        for a,b in (((10.24,-1.075),(10.61,-1.908)),((10.598,-1.888),(11.419,-2.173)),
                    ((11.39,-2.171),(15.3,-1.97)),((15.253,-1.966),(16.202,-1.063))):
            self.ribbon(a,b,.115,.83,"rubber")
            for s in (-1,1):
                self.ribbon(a,b,.056,.043,"tape",s*.393)
        self.bind()
        self.bind("tag_sight_on")
        self.box((.364,0,2.162), (1.468,1.105,.223), "black", .044)
        self.box((.12,0,2.463), (.657,1.08,.452), "panel", .056)
        for s in (-1,1):
            self.ribbon((.162,2.572),(.07,3.271),.34,.263,"blued",s*.369)
            self.tube((-.011,s*.364,3.127),(-.142,s*.364,3.127),.054,"mark",14)
        self.shroud(17.921,18.542,1.316,.64,"blued")
        self.ribbon((18.041,1.714),(18.313,2.87),.591,.419,"blued")
        self.tube((18.301,0,2.759),(18.301,0,3.254),.111,"black",16,.077)
        self.tube((18.198,0,3.193),(18.418,0,3.193),.073,"ruby",14)
        self.bind()
        self.reflex(2.622,2.113,3.711)

    def modular(self):
        # Short sliding stock, shaped shoulder pad, latch and sight rail.
        self.stock([(-2.268,.938,1.71,-.771),(-1.6,.956,1.791,-1.088),
                    (-.86,.884,1.924,-.625),(-.492,.816,1.94,-.379)], "charcoal")
        self.shroud(-12.796,-1.942,.917,.621,"blued")
        self.shroud(-2.987,-1.969,.917,.783,"panel")
        for i in range(5):
            x = -2.985+.101*i
            self.shroud(x,x+.046,.917,.823,"enamel")
        self.box((-6.051,0,.306), (6.277,.564,.302), "panel", .069)
        self.stock([(-14.721,.872,1.527,-2.628),(-14.317,.942,1.795,-2.826),
                    (-13.497,.921,1.852,-2.646),(-13.078,.913,1.86,-1.179),
                    (-12.303,.93,1.86,-.224),(-11.236,.996,1.892,-.116),
                    (-7.16,.994,1.876,-.13), (-6.682,.953,1.665,-.146)],"pad")
        self.stock([(-15.148,.938,1.465,-2.717),(-14.841,.993,1.676,-2.917),
                    (-14.582,.947,1.704,-2.795)],"black")
        self.ribbon((-13.83,-2.487),(-7.74,-.23),.478,1.04,"charcoal")
        self.ribbon((-11.061,-1.491),(-10.747,-.072),.365,.926,"water")
        self.ribbon((-12.187,-.4),(-8.611,-.663),.221,.75,"blued")
        for s in (-1,1):
            self.disc(-10.866,s*.474,-.718,.17,s)
            self.disc(-13.958,s*.895,-1.808,.162,s)
            self.box((-9.938,s*.99,.885), (5.819,.081,.929), "oxide",.033)
            for i in range(8):
                x = -11.9+i*.683
                self.ribbon((x,.582),(x+.228,1.254),.166,.048,"pad",s*1.034)
        self.side([(-1.506,.16),(-.318,.239),(-1.915,-4.091),(-3.557,-4.028),
                   (-3.652,-3.744),(-2.556,-1.069),(-2.657,-.191)],1.474,"charcoal")
        self.ribbon((-3.592,-4.064),(-1.866,-4.129),.281,1.532,"pad")
        for s in (-1,1):
            self.ribbon((-2.874,-3.758),(-1.863,-.971),1.017,.087,"pad",s*.751)
            for j in range(10):
                x,z = -3.237+j*.1,-3.712+j*.274
                self.ribbon((x,z),(x+.82,z+.178),.084,.055,"rubber",s*.793)
        self.shroud(self.end-1.947,self.end-.375,1.316,.723,"panel")
        for n in range(10):
            a = tau*n/10
            pt = (cos(a)*.631,1.316+sin(a)*.631)
            self.tube((self.end-.835,*pt), (self.end+.118,*pt),.117,"blued",8,.069)
        for i in range(4):
            x = self.end-1.867+i*.231
            self.shroud(x,x+.079,1.316,.763,"charcoal")
        # A shell carrier is fixed to each receiver face. Keep the port clear.
        for s,n in ((1,6),(-1,2)):
            x = .013 if s<0 else .512
            self.box((x+.873*(n-1)/2,s*1.067,1.08), (n*.876,.242,1.633), "pad", .087)
            for j in range(n):
                y = s*1.517
                xx = x+j*.873
                green = s < 0
                low,high = (2.062,-.191) if green else (-.192,2.095)
                d = 1 if high>low else -1
                start = len(self.vertices)
                color = "safety" if green else "case"
                self.tube((xx,y,low),(xx,y,high),.369,color,24,bevel=.036)
                self.tube((xx,y,high-d*.38),(xx,y,high),.379,"brass",24)
                self.tube((xx,y,high),(xx,y,high+.064*d),.408,"brass",24,bevel=.012)
                self.tube((xx,y,high+.053*d),(xx,y,high+.076*d),.152,"shadow",20)
                self.tube((xx,y,high+.064*d),(xx,y,high+.081*d),.129,"machined",20)
                self.tube((xx,y,.304),(xx,y,1.338),.412,"rubber",24,bevel=.047)
                if green:
                    self.tube((xx,y,low-.006),(xx,y,low+.014),.309,"oxide",24)
                    for k in range(8):
                        t = k*tau/8
                        self.tube((xx,y,low+.013), (xx+.313*cos(t),y+.313*sin(t),low+.013),
                                  .022,"safety",7)
                if j < 3:
                    for idx in range(start,len(self.vertices)):
                        self.density[idx] *= 2.15
        self.bind("j_pump")
        self.stock([(9.668,.873,.543,-.828),(9.992,1.151,1.021,-1.061),
                    (11.361,1.112,1.034,-1.085),(16.821,1.107,1.066,-1.048),
                    (17.46,1.081,.928,-.952),(17.642,.91,.799,-.814)], "pad")
        for j in range(10):
            x = 10.186+j*.683
            self.stock([(x,1.083,1.011,-1.053),(x+.144,1.18,1.101,-1.161),
                        (x+.424,1.18,1.101,-1.161),(x+.489,1.085,1.039,-1.077)], "shadow")
        for s in (-1,1):
            self.box((14.274,s*1.173,.133),(5.927,.091,.614),"oxide",.044)
            self.box((14.262,s*1.222,.141),(4.669,.072,.408),"charcoal",.031)
            for x in (11.636,16.911):
                self.disc(x,s*1.219,.163,.147,s)
        self.shroud(14.638,17.607,-1.027,.69,"pad")
        self.shroud(17.372,18.469,-1.027,.625,"blacked")
        self.shroud(18.306,18.539,-1.027,.673,"water")
        self.shroud(18.513,18.569,-1.027,.498,"glass")
        self.bind("tag_sight_on")
        self.box((.421,0,2.528), (1.634,1.318,.411), "charcoal", .094)
        for s in (-1,1):
            self.ribbon((.143,2.583),(.489,3.682),.312,.206,"oil",s*.597)
            self.disc(.264,s*.677,2.656,.147,s)
        self.ring(.031,3.257,.458,.333,.152,"enamel",36)
        self.ring(-.138,3.257,.436,.366,.036,"blacked",32)
        self.shroud(20.621,21.962,1.316,.707,"charcoal")
        self.ribbon((21.215,1.625),(21.426,2.745),.543,.632,"oil")
        for s in (-1,1):
            self.ribbon((21.318,2.509),(21.112,3.514),.321,.152,"blued",s*.435)
        self.box((21.327,0,2.594),(.655,.995,.273),"water",.056)
        self.tube((21.248,0,2.639),(21.248,0,3.26),.11,"shadow",14,.061)
        self.tube((21.221,0,3.197),(21.14,0,3.197),.044,"amber",14)
        self.bind()
        self.reflex(3.616,2.275,3.712)


def patrol(out):
    for modern, name, scale, offset in (
        (False, "bw_stakeout", .893, (-9.385, 0, -2.153)),
        (True, "bw_r870", .893, (-9.385, 0, -2.153)),
    ):
        p = Patrol(modern)
        p.breech_group()
        if modern:
            p.modular()
        else:
            p.stakeout()
        p.rest_pose = {"j_pump": (11.423, 0, 0)}
        p.skin(out, name, scale, offset, ratio=4)


if __name__ == "__main__":
    patrol(Path(sys.argv[sys.argv.index("--")+1]))
