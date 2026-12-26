"""Two compact bullpups in the IW4 top-load and rear-load hand poses."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_folded import Compact, FINISH  # noqa: E402

FINISH.update({
    "palm": ((.101, .088, .057), .192, .59),
    "clay": ((.147, .112, .073), .229, .549),
    "graphite": ((.039, .035, .031), .23, .548),
    "carbon": ((.025, .028, .029), .174, .618),
    "phosphate": ((.062, .068, .076), .443, .432),
    "amber_glass": ((.102, .065, .038), .441, .337),
    "amber_case": ((.154, .107, .052), .333, .374),
})


class Bullpup(Compact):
    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        if all(-9 < v[0] < -1.92 for v in rows[0]):
            for i in range(base, len(self.vertices)):
                self.density[i] = max(3.75, self.density[i])

    def vent(self, x, z, y, width, height, s, trim="slate"):
        self.box((x,y*s,z), (width+.094,.067,height+.101), trim, .032)
        self.box((x,(y+.032)*s,z), (width,.048,height), "shadow", .022)
        self.box((x,(y+.054)*s,z), (width-.104,.033,height-.097), "black", .016)

    def track(self, x, end, z, n):
        step = (end-x)/n
        self.box(((x+end)*.5,0,z-.188), (end-x+.277,1.121,.347), "blued", .065)
        for i in range(n):
            pos = x+step*(i+.5)
            self.box((pos,0,z), (step*.618,1.407,.204), "phosphate", .058)
            self.box((pos,0,z+.059), (step*.414,1.102,.115), "slate", .042)

    def spigot(self, base, tip, bore):
        self.shroud(base,tip-.362,bore,.494,"oil",n=28)
        self.shroud(base+.121,base+.496,bore,.632,"parker",n=24)
        self.shroud(tip-1.583,tip-1.229,bore,.595,"blued",n=26)
        self.breech(tip-1.313,tip,0,bore,.568,.337,"phosphate",32)
        for j in range(7):
            a = tau*j/7
            y,z = cos(a)*.564,bore+sin(a)*.564
            self.tube((tip-1.128,y,z),(tip-.233,y,z),.067,"black",8,bevel=.034)
        self.quiet(tip,bore)

    def peep(self, x, top, height, radius):
        self.bind("tag_sight_on")
        self.box((x,0,top+.123), (1.304,1.419,.321), "blued",.072)
        self.box((x,0,(height+top-radius)*.5), (.387,.843,height-top-radius), "oil", .057)
        self.ring(x,height,radius+.126,radius,.126,"carbon",44)
        self.ring(x-.128,height,radius+.113,radius+.019,.038,"phosphate",44)
        for s in (-1,1):
            self.ribbon((x+.313,top+.181),(x-.031,height+.128),.411,.15,"slate",s*.571)
            y = .477*s
            self.tube((x-.633,y,top+.137),(x-.693,y,top+.137),.102,"phosphate",18,bevel=.014)
            self.tube((x-.686,y,top+.137),(x-.702,y,top+.137),.058,"black",6)
            self.box((x-.186,.267*s,height-radius-.119),(.04,.087,.148),"carbon",.014)
            self.disc(x,.694*s,top+.153,.147,s)
            self.box((x-.187,.582*s,height-.039), (.055,.085,.077), "mark", .018)
        self.bind()


def horizontal(out):
    """Low bore, elevated rail and a long magazine with a lateral witness strip."""
    p = Bullpup()
    p.hands((12.617,0,.736), (-1.79,0,-2.945), (7.8,0,1.28),
            "j_bolt",(7.02,.98,.63),(5.12,0,4.05))
    p.side([(-12.728,2.067),(-10.114,2.285),(-7.614,2.087),(-6.105,1.094),
            (8.185,1.12),(9.944,.412),(9.916,-1.34),(9.362,-1.94),(7.443,-2.332),
            (4.463,-.972),(2.413,-.306),(-3.014,-.206),(-5.539,-1.429),
            (-7.586,-1.606),(-9.978,-2.123),(-12.718,-2.934)], 1.973, "palm")
    p.side([(-13.314,1.773),(-12.684,2.159),(-12.193,1.962),(-12.187,-2.946),
            (-12.867,-3.237),(-13.401,-3.097)],2.041,"rubber")
    for j in range(9):
        p.box((-13.322,0,-2.777+j*.478), (.236,1.976,.181),"graphite",.048)
    p.box((-9.414,0,1.951), (6.211,2.061,.898),"graphite",.238)
    p.box((-6.19,0,1.545), (1.033,2.088,1.883),"frame",.176)
    p.box((1.779,0,.846),(15.879,2.029,.727),"graphite",.172)
    # Open thumbhole, trigger, knuckle bow and front hand stop.
    p.grip(-1.102,-.019,key="graphite")
    p.side([(-9.452,-1.246),(-7.383,-1.046),(-5.932,-2.568),(-4.276,-3.203),
            (-2.359,-3.549),(-1.644,-4.191),(-2.272,-4.614),(-5.615,-4.001),
            (-7.241,-3.483)], 1.378,"palm")
    p.side([(1.347,-.213),(3.497,-.582),(5.363,-1.098),(6.738,-1.293),
            (7.844,-2.209),(6.977,-3.268),(6.408,-3.781),(5.766,-3.964),
            (5.412,-3.513),(5.787,-2.387),(4.674,-1.792),(1.218,-1.451)],1.627,"graphite")
    p.ribbon((-2.257,-4.233),(4.725,-3.983),.615,1.267,"graphite")
    p.ribbon((4.55,-4.038),(6.496,-3.226),.599,1.237,"graphite")
    for k in range(11):
        p.box((-1.12+k*.525,0,-4.439+.019*k),(.215,1.31,.122),"rubber",.051)
    p.box((8.341,0,-1.563),(2.598,2.06,1.462),"clay",.288)
    p.ribbon((8.862,-1.929),(8.641,-2.891),.794,1.753,"rubber")
    p.selector(.624,.083,1.026)
    for s in (-1,1):
        p.side([(-11.977,1.461),(-6.574,1.524),(-4.213,.031),(-6.043,-1.05),
                (-9.201,-1.394),(-11.977,-2.262)],.157,"clay",.971*s)
        p.vent(-10.02,-.342,1.062,2.431,.388,s)
        for i in range(6):
            p.ribbon((-8.411+i*.442,.877),(-7.963+i*.442,.126),.221,.133,"graphite",1.046*s)
        for x,z in [(-11.586,1.037),(-11.563,-1.413),(-5.955,-.236),(-3.731,.293),
                    (2.653,.049),(8.848,-1.429)]:
            p.disc(x,1.044*s,z,.149,s)
        for i in range(7):
            p.vent(3.622+i*.713,-.064-.132*i,1.003,.459,.417,s,"graphite")
        p.box((6.347,1.042*s,.692),(5.594,.151,.608),"shadow",.062)
    p.bind("j_bolt")
    for s in (-1,1):
        p.box((7.076,1.162*s,.653),(2.542,.258,.514),"oil",.071)
        p.box((7.097,1.477*s,.638),(.876,.734,.521),"phosphate",.132)
        for i in range(5):
            p.box((6.797+i*.152,1.848*s,.644),(.071,.077,.367),"graphite",.025)
    p.bind("tag_clip")
    start = len(p.vertices)
    p.box((.869,0,1.811),(13.159,1.853,1.367),"amber_glass",.214)
    p.box((-5.468,0,1.777),(.705,1.926,1.438),"graphite",.113)
    p.box((7.051,0,1.848),(.978,1.933,1.457),"phosphate",.097)
    p.box((.784,0,2.397),(11.512,1.619,.283),"oxide",.103)
    for s in (-1,1):
        p.box((.763,.925*s,1.853),(11.515,.059,.618),"carbon",.029)
        for i in range(22):
            x=-4.504+i*.504
            p.tube((x,.954*s,1.781),(x,.954*s,1.939),.146,"amber_case",12)
            if i%5==1:
                p.box((x,.823*s,2.334),(.085,.124,.136),"mark",.02)
        p.box((.776,.97*s,2.147),(11.779,.082,.113),"trim",.018)
        p.box((.746,.959*s,1.509),(11.882,.089,.129),"graphite",.021)
    for i in range(start,len(p.vertices)):
        p.density[i]*=1.844
    p.bind("tag_xmags")
    p.box((.598,0,2.445),(12.218,1.974,.554),"amber_glass",.146)
    for j in range(9):
        p.box((-4.796+j*1.356,0,2.51),(.264,2.011,.545),"graphite",.075)
    p.bind()
    # The optic bridge sits ahead of the release and stays put on reload.
    p.box((8.682,0,1.546),(2.198,2.027,3.456),"carbon",.19)
    for s in (-1,1):
        p.ribbon((8.696,2.739),(7.961,3.802),.982,.29,"oil",.694*s)
        p.ribbon((8.714,2.266),(5.549,3.734),.472,.215,"frame",.762*s)
        p.vent(8.713,1.861,1.015,1.269,.637,s)
    p.box((5.347,0,3.657),(8.003,1.247,.362),"slab",.108)
    p.track(1.598,9.278,3.911,14)
    p.peep(2.124,3.971,4.961,.343)
    p.cap(8.712,3.982,5.096,.504)
    p.reflex(5.117,3.965,5.198)
    p.spigot(9.281,12.617,.736)
    p.skin(out,"bw_pdw57",.97,(-10.209,0,-2.252))


def rear_feed(out):
    """High carry rail, ribbed hand stop, rear magazine and narrow butt."""
    p = Bullpup()
    p.hands((13.26,0,.865),(-10.258,-.367,1.02),(-9.75,0,-.041),
            "j_reload",(5.92,.687,1.767),(-2.537,0,3.027))
    p.side([(-14.691,1.885),(-12.002,2.528),(-6.057,2.528),(-3.957,1.831),
            (8.286,1.836),(9.837,1.187),(9.024,-.861),(6.988,-1.34),
            (3.104,-.819),(1.331,-.085),(-2.339,-.163),(-4.754,-.752),
            (-6.752,-1.409),(-8.281,-.962),(-11.336,-1.101),(-14.843,-2.649)],
           1.878,"resin")
    p.side([(-15.377,1.716),(-14.632,2.043),(-14.169,1.849),(-14.368,-2.897),
            (-14.864,-3.228),(-15.471,-2.918)],2.041,"rubber")
    for j in range(10):
        p.box((-15.329,0,-2.602+j*.437),(.312,2.064,.185),"carbon",.068)
    p.grip(-1.123,-.019,key="graphite")
    for s in (-1,1):
        p.ribbon((-2.414,-3.772),(-1.722,-.319),.641,.106,"carbon",.671*s)
        for j in range(7):
            p.ribbon((-2.621+.102*j,-3.493+.416*j),(-1.479+.102*j,-3.68+.416*j),
                     .132,.096,"slab",.737*s)
    p.box((-1.904,0,-4.149),(1.857,1.667,.375),"carbon",.121)
    p.selector(-.711,.579,.968)
    p.box((-9.733,0,-.396),(3.477,1.94,1.682),"frame",.161)
    p.box((-9.726,0,-1.143),(3.714,1.969,.358),"slab",.082)
    p.well(-9.766,-1.154,2.743,"carbon","parker",.327,.742,3,4.557)
    p.box((-9.691,0,2.331),(7.559,2.03,.718),"carbon",.178)
    for s in (-1,1):
        p.band(-9.291,-.429,.984,2.775,s)
        p.box((-12.557,1.027*s,.747),(.494,.256,1.382),"slab",.067)
        p.vent(-13.611,-.277,.963,.582,1.263,s)
        p.disc(-8.445,.977*s,.223,.132,s)
        p.disc(-12.617,1.145*s,.893,.126,s)
        p.side([(-7.339,.692),(-6.243,1.157),(-1.863,1.157),(-2.219,.263),
                (-4.78,-.079),(-6.763,-.961)],.194,"frame",.952*s)
        for i in range(5):
            x=-6.796+i*.506
            p.ribbon((x,.772),(x+.418,.034),.253,.075,"groove",1.046*s)
        p.disc(-3.533,1.038*s,.585,.137,s)
    p.box((-10.339,-1.016,1.159),(3.544,.207,1.073),"black",.101)
    p.box((4.568,0,1.463),(10.519,1.884,1.048),"groove",.211)
    p.box((6.358,0,-.213),(6.373,2.022,1.926),"frame",.211)
    for s in (-1,1):
        p.box((4.895,.906*s,1.384),(7.705,.284,.56),"black",.091)
        p.box((6.517,.991*s,-.073),(5.901,.271,1.449),"slab",.117)
        for j in range(9):
            p.vent(4.118+.606*j,.082,1.129,.341,.714,s,"groove")
    p.bind("j_reload")
    p.box((-10.293,-1.136,1.135),(3.101,.13,.742),"phosphate",.063)
    p.box((-10.618,-1.217,1.149),(1.932,.067,.153),"blued",.028)
    p.tube((5.942,-.861,1.436),(5.942,1.621,1.436),.154,"phosphate",16)
    p.box((6.414,1.524,1.452),(1.342,.393,.493),"blued",.144)
    for i in range(6):
        p.ribbon((5.984+i*.147,1.627),(6.134+i*.147,1.279),.057,.07,"oil",1.711)
    p.bind()
    p.box((6.047,0,-1.093),(5.493,1.803,.601),"groove",.137)
    for j in range(11):
        p.box((3.776+j*.449,0,-1.349),(.23,1.856,.344),"resin",.055)
    p.ribbon((8.531,-1.306),(8.218,-2.601),.924,1.83,"carbon")
    p.ribbon((8.023,-1.417),(7.868,-2.442),.224,1.757,"resin")
    p.side([(-6.003,2.258),(-5.511,2.858),(-3.498,2.895),(-2.284,1.933),
            (-1.615,1.422),(-2.717,1.271)],1.721,"frame")
    p.box((-4.102,0,1.529),(4.638,1.761,.966),"carbon",.164)
    for s in (-1,1):
        p.ribbon((3.728,2.74),(4.976,1.833),.847,.374,"resin",.648*s)
        p.vent(-3.887,1.889,.867,2.055,.665,s)
        p.disc(4.532,.942*s,2.003,.138,s)
    p.box((.602,0,2.666),(10.291,1.576,.347),"carbon",.086)
    p.track(-4.41,5.668,2.939,22)
    p.box((9.247,0,1.912),(1.521,1.816,.911),"frame",.149)
    p.box((9.288,0,2.558),(1.113,1.18,.789),"phosphate",.103)
    p.peep(-3.581,2.992,3.876,.279)
    p.bind("tag_sight_on")
    p.closed_post(9.344,3.877,2.874,.626)
    p.bind()
    p.reflex(.181,3.036,4.835,tube=True)
    p.spigot(9.655,13.26,.865)
    p.skin(out,"bw_chicom",.951,(-10.198,0,-2.162))


if __name__ == "__main__":
    root = Path(sys.argv[sys.argv.index("--")+1])
    horizontal(root)
    rear_feed(root)
