"""Original thumbhole bolt rifles using the mounted CheyTac hand set."""
from pathlib import Path
from math import cos, sin, tau
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_actions import Action, FINISH  # noqa: E402


FINISH.update({
    "sand": ((0.164, 0.127, 0.078), .157, .62),
    "loam": ((0.091, 0.068, 0.046), .203, .51),
    "moss": ((0.065, 0.084, 0.046), .153, .57),
    "grip": ((0.036, 0.047, 0.028), .114, .69),
    "ceramic": ((0.045, 0.045, 0.043), .21, .53),
    "coated": ((0.012, 0.018, 0.025), .706, .137),
})


class Precision(Action):
    """The rear bridge, guard, grip and both shoulder plates frame open space."""

    def __init__(self, modern):
        super().__init__()
        self.modern = modern
        self.shell, self.inset = ("sand", "loam") if modern else ("moss", "grip")
        self.tip = 34.93 if modern else 32.427
        self.main = 1.836
        self.parents = {"tag_xmags": "tag_clip"}
        for label, place in (
            ("tag_flash", (self.tip, 0, self.main)), ("tag_brass", (4.72, -.572, 1.677)),
            ("tag_clip", (4.408, 0, -.629)), ("j_bolt", (1.395, 0, self.main)),
            ("tag_xmags", (4.408, 0, -3.103)), ("tag_silencer", (self.tip, 0, self.main)),
        ):
            self.socket(label, place)

    def stock_group(self):
        main, low = self.shell, self.inset
        self.stock([(-15.879, .984, 1.37, -3.825), (-15.521, 1.011, 1.487, -3.79),
                    (-14.81, .924, 1.462, -3.736), (-11.134, .899, 1.46, -3.481),
                    (-9.761, .918, 1.464, -3.051), (-8.184, .926, 1.478, -2.825),
                    (-7.319, .865, 1.39, -2.617), (-6.046, .828, 1.169, -2.561),
                    (-5.309, .748, 1.211, -2.486), (-5.094, .693, 1.105, -2.399)], main)
        self.stock([(-5.306,.72,1.161,-.118),(-3.935,.778,1.382,.071),
                    (-2.464,.788,1.443,-.012),(-1.819,.833,1.47,-.13),
                    (-.191,.919,1.42,-.33),(1.862,1.043,1.391,-.29)], main)
        self.side([(-5.635,-1.065),(-5.011,-1.866),(-4.284,-2.14),(-2.358,-2.118),
                   (-2.047,-1.71),(-1.315,-2.179),(-1.879,-3.891),(-2.371,-3.784),
                   (-4.886,-2.873),(-5.821,-2.477)],1.303,main)
        self.side([(-1.706,.145),(-.24,.235),(-.03,-.492),(-.486,-1.757),(-1.224,-3.892),
                   (-1.947,-4.032),(-2.533,-3.506),(-2.287,-2.214),(-1.627,-.647)],1.364,main)
        self.bow(-.314, -.449, 2.413)
        self.box((-16.374,0,-1.227),(.991,2.053,5.276),"black",.163)
        self.box((-16.864,0,-1.223),(.31,1.928,4.982),"rubber",.14)
        for i in range(3):
            self.box((-15.68-i*.204,0,-1.227),(.113,2.086,5.212),"shadow",.047)
        self.box((-10.436,0,1.511),(7.22,1.801,.428),low,.122)
        self.stock([(-14.351,.832,1.713,1.316),(-13.807,.973,2.071,1.424),
                    (-7.876,.964,2.11,1.446),(-6.526,.853,1.733,1.324)],"rubber")
        for s in (-1, 1):
            self.disc(-14.533, .963*s, -.91, .228, s)
            for x in (-12.59, -8.897):
                self.box((x,.91*s,.393),(.671,.052,1.428),low,.025)
                self.disc(x,.94*s,.826,.208,s)
                self.disc(x,.947*s,-.113,.124,s)
            self.side([(-1.459,-.578),(-.474,-.595),(-1.605,-3.721),
                       (-2.139,-3.395),(-1.954,-2.212)],.131,low,.68*s)
            for j in range(10):
                x = -1.353-j*.084
                self.ribbon((x,-.889-j*.238),(x+.561,-.774-j*.239),.051,.045,main,.741*s)
            self.box((-6.241,.862*s,-1.129),(.837,.219,2.976),"ceramic",.114)
            if self.modern:
                self.tube((-6.126,s*.97,-2.388),(-6.126,s*.97,1.224),.249,"shadow",18)
                for z in (-2.311,-1.347,.614,1.138):
                    self.tube((-6.126,s*.97,z),(-6.126,s*.97,z+.166),.294,"oil",18)
                self.disc(-6.121,s*1.173,-.49,.182,s)
                self.disc(-10.393,.903*s,-2.13,.205,s)
            else:
                self.ribbon((-13.29,-1.871),(-8.648,-1.362),.391,.044,low,s*.923)
                self.disc(-6.294,.963*s,-1.674,.191,s)
        self.swivel(-13.806,-3.597)

    def chassis(self):
        main, low = self.shell, self.inset
        self.stock([(-.613,.98,1.312,-.452),(.199,1.04,1.471,-.468),(1.618,1.053,1.391,-.523),
                    (2.449,1.097,1.436,-.694),(6.446,1.089,1.487,-.778),(7.53,1.154,1.534,-.529),
                    (10.893,1.075,1.346,-.319),(15.18,1.064,1.386,-.158),
                    (16.883,1.039,1.199,-.082),(17.12,.949,1.09,.072)],main)
        self.box((4.406,0,-.644),(4.598,1.989,.683),"shadow",.122)
        self.box((4.329,0,-.837),(4.739,1.783,.487),low,.162)
        self.ribbon((2.161,-.742),(2.488,-1.69),.148,.613,"ceramic")
        self.well(4.408,-.891,3.669,"blued","slate",.029,.056,3,2.369 if self.modern else 2.606)
        for side in (-1, 1):
            for x,z in [(1.224,.286),(2.632,.359),(6.378,.553),(9.089,.719),(15.284,.571)]:
                y = 1.074 if x > 2 else 1.061
                self.disc(x,side*y,z,.201,side,"shadow")
                self.disc(x,side*(y+.032),z,.105,side,"oil")
            self.ribbon((7.415,-.251),(15.408,.009),.135,.047,low,side*1.078)
            if self.modern:
                self.box((12.185,side*1.052,.574),(4.89,.116,1.125),low,.047)
                for k in range(12):
                    self.box((10.017+k*.391,side*1.165,.593),(.207,.18,.907),"ceramic",.045)
                for x in (10.178,14.427):
                    self.disc(x,1.26*side,.59,.131,side)
            else:
                for k in range(4):
                    self.ribbon((10.13+k*1.144,.728),(10.765+k*1.144,.737),
                                .267,.039,low,1.073*side)
                self.box((11.722,side*1.069,.265),(2.179,.025,.298),"ceramic")
                for k in range(9):
                    x = 10.909+.17*k
                    self.box((x,side*1.089,.248),(.077,.024,.138),"slate")
        h = self.main
        self.shroud(.098,7.925,h,.861,"ceramic",n=28)
        self.shroud(7.857,10.05,h,.82,"blued",.752,26)
        self.shroud(9.71,12.531,h,.754,"ceramic",.653)
        self.shroud(12.126,self.tip-1.026,h,.656,"blued",.498,32)
        if self.modern:
            self.shroud(18.273,19.293,h,.733,"ceramic")
            self.shroud(self.tip-2.897,self.tip-.849,h,.633,"enamel")
            self.shroud(self.tip-1.841,self.tip-.369,h,.766,"blued")
            for u in (-1.553,-1.141,-.729):
                self.box((self.tip+u,0,h),(.198,1.594,.429),"black",.081)
        else:
            for i in range(12):
                a=tau*i/12
                self.tube((13.068,cos(a)*.646,h+sin(a)*.646),
                          (29.187,cos(a)*.505,h+sin(a)*.505),.029,"enamel",6)
            self.shroud(self.tip-1.983,self.tip-.781,h,.592,"oil",n=28)
        self.breech(self.tip-.958,self.tip,0,h,.612,.205,"blued",32)
        self.quiet(self.tip,h)
        self.box((4.137,0,2.624),(9.714,1.31,.327),"charcoal",.061)
        for k in range(24):
            self.box((-.448+k*.397,0,2.867),(.244,1.487,.296),"ceramic",.051)
        self.box((4.434,-.849,h),(4.381,.152,.966),"black",.057)
        self.bind("j_bolt")
        self.shroud(-1.101,1.318,h,.683,"blued",n=28)
        self.box((4.432,-.927,h),(4.009,.187,.729),"oil",.073)
        self.tube((.156,-.087,h),(-.079,-1.282,h-.143),.34,"enamel",22,.293)
        self.tube((-.072,-1.266,h-.134),(-.376,-2.324,h-1.657),.288,"blued",18,.202)
        for j in range(10):
            ang = (j/10-.5)*3.065
            high = (j/10-.4)*3.065
            self.tube((-.409,-2.532,.118+sin(ang)*.628),
                      (-.409,-2.532,.118+sin(high)*.628),cos(ang)*.619,
                      "ceramic" if not self.modern else "black",20,cos(high)*.619)
        for k in (-.243,0,.243):
            self.tube((-.407,-2.531,k+.099),(-.407,-2.531,k+.156),.638-abs(k)*.339,"slate",18)
        self.bind()
        self.ribbon((-1.687,1.123),(-.833,2.12),.223,.281,"oil",-.839)
        self.box((-.884,-.839,2.108),(.542,.42,.242),"charcoal",.063)
        self.box((-.93,-1.055,2.114),(.103,.024,.093),"red")

    def bipod(self):
        self.box((16.464,0,.074),(2.436,1.21,.548),"charcoal",.118)
        self.tube((16.98,-1.242,-.039),(16.98,1.242,-.039),.349,"oil",20)
        for s in (-1, 1):
            self.disc(16.99,1.218*s,-.033,.239,s)
            y=s*1.084
            self.tube((16.964,y,-.021),(22.694,y,-.274),.341,"charcoal",18,.268,.061)
            self.tube((21.758,y,-.216),(25.283,y,-.409),.223,"slate",18,.199)
            for i in range(5):
                x = 21.504+.151*i
                self.tube((x,y,-.245),(x+.065,y,-.251),.324,"blued",14)
            self.tube((24.827,y,-.374),(25.447,y,-.404),.307,"black",18,.467,.071)
            self.tube((25.288,y,-.406),(25.583,y,-.425),.485,"rubber",18,bevel=.056)
            if self.modern:
                self.tube((18.989,y,-.414),(21.457,y,-.492),.126,"enamel",12)
                for i in range(15):
                    x=19.057+i*.146
                    self.tube((x,y,-.469),(x+.073,y,-.481),.166,"oil",8)

    def sight(self):
        h, eye = 5.232, -4.119 if self.modern else -4.573
        ring = self.inset if self.modern else "shadow"
        for x in (.773, 6.821):
            self.box((x,0,3.126),(1.569,1.681,.387),"enamel",.064)
            self.box((x,0,3.76),(1.23,1.113,1.272),"ceramic",.112)
            self.shroud(x-.598,x+.598,h,1.061,ring,n=40)
            for s in (-1, 1):
                self.box((x,s*.989,h+.018),(1.251,.571,.213),ring,.046)
                self.disc(x,s*.883,3.267,.183,s)
                for dx in (-.386,0,.386):
                    self.tube((x+dx,s*1.099,h+.074),(x+dx,s*1.099,h+.231),
                              .133,"oil",8,bevel=.021)
        self.shroud(eye+.548,8.925,h,.819,"charcoal",n=42)
        self.shroud(eye+.28,-.38,h,1.106,"enamel",.825,42)
        self.shroud(eye,eye+2.214,h,1.187,"black",n=48)
        self.shroud(eye+1.79,eye+2.584,h,1.227,"charcoal",n=48)
        self.shroud(eye+.528,eye+.649,h,1.209,self.shell,n=40)
        for k in range(49):
            a=tau*k/49
            y,z = cos(a)*1.232, h+sin(a)*1.232
            self.tube((eye+1.907,y,z),(eye+2.428,y,z), .053, "ceramic", 7)
        self.ring(eye,h,1.211,1.014,.221,"rubber",54)
        self.ring(eye-.183,h,1.062,.951,.095,"blued",54)
        self.shroud(eye-.118,eye+.04,h,1.024,"coated",n=52)
        self.ring(eye-.144,h,.943,.919,.017,"slate",52)
        if self.modern:
            self.tube((eye+.327,.951,h+.636),(eye+.327,.958,h+1.233),.201,"shadow",18)
            self.tube((eye+.327,.84,h+1.13),(eye+.327,1.175,h+1.13),.154,"oil",16)
        else:
            for i in range(4):
                x = eye+.838+i*.174
                self.shroud(x,x+.086,h,1.211,"ceramic",n=44)
        self.shroud(8.43,11.31,h,.823,"charcoal",1.529,38)
        end = 15.18 if self.modern else 13.306
        self.ring((11.31+end)*.5,h,1.514,1.355,(end-11.31)*.5,ring,42)
        self.shroud(11.255,11.821,h,1.486,"coated",n=40)
        self.ring(end,h,1.546,1.345,.097,"charcoal",46)
        for i in range(5):
            x = 11.322+i*.154
            self.shroud(x,x+.084,h,1.558,"ceramic",n=40)
        self.shroud(2.903,4.653,h,1.052,"blued",n=38)
        self.tube((3.839,0,h+.635),(3.839,0,h+1.529),.644,"ceramic",32,bevel=.066)
        self.tube((3.839,0,h+1.236),(3.839,0,h+1.855),.748,"black",34,bevel=.064)
        self.tube((3.839,-.431,h),(3.839,-1.827,h),.709,"charcoal",32,bevel=.096)
        self.tube((3.839,-1.346,h),(3.839,-1.892,h),.787,"black",34,bevel=.066)
        self.disc(3.839,-1.883,h,.322,-1)
        for k in range(32):
            a = tau*k/32
            x,y = 3.839+cos(a)*.753,sin(a)*.753
            self.tube((x,y,h+1.49),(x,y,h+1.81),.054,"panel",8)
            self.tube((x,-1.452,h+y),(x,-1.802,h+y),.065,"ceramic",8)
            self.tube((x,y,h+1.217),(x,y,h+(1.411 if k%4 else 1.481)),.012,"mark",7)


def rifles(out):
    for modern, name, scale, offset in (
        (True, "bw_l118a", .913, (-10.019, 0, -2.206)),
        (False, "bw_l96a1", .927, (-10.034, 0, -2.211)),
    ):
        p = Precision(modern)
        p.stock_group()
        p.chassis()
        p.sight()
        p.bipod()
        p.skin(out, name, scale, offset, ratio=4)


if __name__ == "__main__":
    rifles(Path(sys.argv[sys.argv.index("--")+1]))
