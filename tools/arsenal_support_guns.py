"""Original support weapons with their own exchangeable box and drum feeds."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_service_rifles import Carbine, Service, eastern, FINISH  # noqa: E402
from arsenal_belts import Belt  # noqa: E402

FINISH.update({
    "bakelite": ((.147,.042,.016), .302, .448),
    "lacquer": ((.204,.077,.023), .406, .385),
    "walnut": ((.126,.049,.015), .287, .417),
    "stipple": ((.079,.077,.057), .118, .656),
    "parker": ((.073,.076,.064), .431, .407),
    "sandcoat": ((.272,.205,.117), .236, .621),
    "enamel": ((.028,.034,.027), .317, .397),
})


class Support(Carbine):
    """The shoulder and feed stay connected to the selected player animation."""
    optional = Carbine.optional | {"tag_box_feed"}
    visible = Carbine.visible | {"tag_box_feed"}
    folded = Belt.folded
    keeper = Belt.keeper

    def offset_track(self, tip, bore, iron, glass, *anchors):
        super(Carbine,self).__init__()
        self.tip=tip
        self.bore=bore
        self.iron=iron
        self.glass=glass
        self.hands((tip,0,bore),*anchors)

    def housing(self, x, y, z, radius, depth, body, rim, *, spin=0, knobs=8, nested=32):
        """Stamped cylinder, two reinforcing rings and a winding key."""
        a=x-depth/2
        b=x+depth/2
        for lo,hi,r,c in ((a,b,radius,body),(a-.038,a+.105,radius+.046,rim),
                          (b-.104,b+.037,radius+.043,rim)):
            self.tube((lo,y,z),(hi,y,z),r,c,36,bevel=.047)
        for side in (-1,1):
            face=x+depth*side*.5
            for scale,band,color in ((.847,.047,rim),(.79,.058,body),
                                    (.413,.103,rim),(.303,.121,body),(.18,.167,"carbon")):
                self.tube((face-.025*side,y,z),(face+band*side,y,z),
                          scale*radius,color,32 if scale>.5 else nested,bevel=.023)
            for i in range(knobs):
                t=i*tau/knobs+spin
                yy=y+cos(t)*radius*.639
                zz=z+sin(t)*radius*.639
                self.tube((face+side*.04,yy,zz),(face+side*.079,yy,zz),
                          .081,rim,10,bevel=.017)
            self.tube((face+.176*side,y-.155,z-.281),(face+.176*side,y+.155,z+.281),
                      .077,"ash",10)
        for i in range(18):
            r=radius+.013
            yy=y+cos(tau*i/18)*r
            zz=z+sin(tau*i/18)*r
            self.tube((a+.159,yy,zz),(b-.163,yy,zz),.048,rim,8)

    def alternative(self, x, top):
        self.socket("tag_box_feed",(x,0,top-1.6))
        self.parents["tag_box_feed"]="tag_clip"

    def plain_or_drum(self, x, top, length, w, bend, color, rib, twins):
        self.alternative(x,top)
        self.bind("tag_clip")
        self.box((x,0,top-.246),(w-.11,1.121,.916),"blacked",.087)
        self.bind("tag_box_feed")
        last=(x,top-.41)
        for j in range(1,5):
            f=j/4
            px=x+f*f*bend
            pz=top-.41-f*(length-.41)
            lx,lz=last
            self.side([(lx-w/2,lz+.046),(lx+w/2,lz+.046),(px+w/2,pz+.106*f),
                       (px-w/2,pz-.123*f)],1.236,color)
            for k in (-1,1):
                for i in range(4):
                    shift=(i-1.5)*(w-.998)/3
                    self.ribbon((lx+shift,lz),(px+shift,pz+.034),.169,.059,rib,k*.628)
            last=(px,pz)
        self.ribbon((last[0]-w/2-.078,last[1]-.086),
                    (last[0]+w/2+.065,last[1]+.101),.226,1.326,"rubber")
        self.bind("tag_xmags")
        self.box((x,0,top-1.184),(w,1.27,1.574),"blacked",.132)
        if twins:
            self.box((x,0,top-1.94),(w-.235,4.041,1.011),"ash",.163)
            for s in (-1,1):
                # Two magazines in the FAL exchange. Keep the outside rims
                # at full detail and reduce only the three recessed hubs.
                self.housing(x,2.104*s,top-2.998,1.963,w-.348,"enamel","carbon",spin=s*.213,nested=18)
        else:
            self.housing(x+.205,0,top-3.604,2.731,w+.297,"graphite","ash")
        self.bind()

    def drums(self, x, top, radius, w, body, rim, *, twins=False):
        self.alternative(x,top)
        self.bind("tag_clip")
        self.box((x,0,top-.73),(w-.291,1.198,1.829),"carbon",.136)
        if twins:
            self.box((x,0,top-1.6),(w-.341,4.352,1.091),"graphite",.116)
        for big,key in enumerate(("tag_box_feed","tag_xmags")):
            r=radius+big*.171
            self.bind(key)
            for s in ((-1,1) if twins else (0,)):
                self.housing(x,(r+.106)*s,top-.892-r,r,w+big*.55,body,rim,spin=s*.167)
        self.bind()

    def peep(self, x, deck, line, hole):
        if self.action != "ak47":
            return super().peep(x,deck,line,hole)
        # Elevation slider on the RPK with its separate rear leaf and pivot.
        self.bind("tag_sight_on")
        self.ribbon((x-.063,line-.404),(x+2.01,deck-.081),.168,1.017,"phosphate")
        self.box((x+.94,0,line-.413),(.556,1.373,.443),"parker",.072)
        for s in (-1,1):
            self.box((x,.414*s,line-.078),(.298,.439,.271),"carbon",.032)
            self.box((x-.141,.374*s,line-.061),(.03,.056,.104),"light",.01)
            self.box((x+.94,.643*s,line-.373),(.635,.243,.271),"blacked",.087)
            for i in range(4):
                self.box((x+.758+.121*i,.773*s,line-.379),(.04,.055,.208),"ash",.011)
            self.disc(x+.967,.819*s,line-.376,.096,s,"parker")
        self.box((x,0,line-.336),(.34,1.22,.25),"enamel",.043)
        self.bind()

    def wood(self, x0, x1, z, r, count):
        self.box(((x0+x1)/2,0,z),(x1-x0,2*r,1.773*r),"walnut",.451)
        for s in (-1,1):
            for i in range(count):
                x=x0+(x1-x0)*(i+.5)/count
                self.box((x,s*r,z+.13),(.253,.087,1.023),"lacquer",.036)
                self.box((x+.094,s*(r+.044),z+.146),(.036,.024,.82),"blackwood",.01)
            self.vent((x0+x1)*.5,z+.423,r-.011,(x1-x0)*.737,.41,s,"blackwood")

    def butt(self, x, height, bottom, width, material):
        self.box((x,0,(height+bottom)/2),(.634,width,height-bottom),material,.174)
        for i in range(12):
            self.box((x-.303,0,bottom+.228+(height-bottom-.458)*i/11),
                     (.124,width-.273,.13),"carbon",.041)


def rpk(out):
    """Long stamped receiver, club stock, laminated grip and forward bipod."""
    p=Support(32.394,1.417,"ak47")
    eastern(p,.92,"graphite","ash","enamel")
    Service.handle(p,"bakelite","blackwood",4.284,.293,stops=7)
    p.plain_or_drum(4.202,-.222,6.311,3.319,1.858,"bakelite","walnut",False)
    p.box((-2.044,0,1.323),(1.209,2.141,2.373),"blacked",.183)
    p.side([(-1.966,2.269),(-9.824,2.018),(-13.616,1.663),(-13.748,-2.581),
            (-10.21,-2.39),(-8.992,-1.371),(-5.677,-.008),(-2.024,.514)],1.913,"walnut")
    p.box((-8.169,0,1.695),(9.358,2.037,.717),"walnut",.231)
    p.butt(-13.671,1.788,-2.783,2.122,"blacked")
    for s in (-1,1):
        p.ribbon((-12.583,1.294),(-3.281,1.748),.191,.102,"lacquer",s*.96)
        p.ribbon((-12.638,-1.592),(-9.877,-1.421),.195,.092,"blackwood",s*.956)
        p.disc(-3.727,s*.971,1.116,.116,s,"graphite")
        p.disc(-11.536,s*.982,.46,.106,s,"brushed")
        p.disc(7.094,s*.944,.579,.133,s)
        p.disc(6.688,s*.944,1.071,.133,s)
        p.disc(6.289,s*.944,.589,.133,s)
    p.keeper(-10.876,-2.317,.127,1)
    p.wood(7.693,14.538,1.009,1.172,9)
    p.shroud(7.438,15.652,2.142,.464,"blackwood")
    p.shroud(8.842,14.291,2.142,.621,"lacquer")
    for j in range(5):
        x=9.212+j*1.059
        for s in (-1,1):
            p.box((x,.596*s,2.062),(.792,.107,.319),"blackwood",.052)
    p.box((7.987,0,1.366),(1.591,2.184,2.315),"blacked",.084)
    p.box((14.861,0,1.244),(.822,2.137,2.049),"enamel",.134)
    p.shroud(15.093,19.508,2.149,.382,"graphite")
    p.muzzle(14.842,.44,21.21)
    p.box((18.976,0,1.786),(1.051,1.319,1.46),"graphite",.114)
    p.ribbon((19.773,1.418),(18.916,2.204),.486,.981,"enamel")
    p.shroud(26.145,27.031,p.bore,.638,"blacked")
    p.folded(26.535,.923,11.31,1.156)
    p.shroud(28.927,30.099,p.bore,.582,"graphite")
    p.box((29.652,0,2.071),(1.019,.939,1.436),"enamel",.081)
    p.box((7.692,0,2.595),(3.063,1.22,.42),"blacked",.084)
    for i in range(6):
        p.box((6.793+.317*i,0,2.834+i*.019),(.196,1.038,.251),"ash",.066)
    p.box((3.569,.154,2.796),(3.442,1.214,.4),"enamel",.129)
    p.bridge(6.896,2.879,29.66,2.532,3.751,2.913,hood=False)
    p.skin(out,"bw_rpk",.821,(-13.016,0,-1.182),ratio=4)


def hk21(out):
    """Fixed butt, pressed receiver, trunnion and full perforated barrel sleeve."""
    p=Support.__new__(Support)
    p.offset_track(35.129,.682,(2.8011,.01477),(3.7267,-.00302),
                   (3.1,-.757,1.274),(6.485,0,-.11),"j_bolt",
                   (9.322,0,.568),(4.065,0,3.705))
    p.grip(-1.06,.023,key="rubber")
    p.side([(-3.532,1.545),(3.115,1.41),(3.478,-.364),
            (1.057,-.159),(-.467,-.538),(-3.561,.128)],1.586,"enamel")
    p.box((4.521,0,.339),(7.802,1.983,1.606),"blacked",.147)
    p.box((6.274,0,-.416),(4.155,2.127,1.714),"parker",.156)
    p.plain_or_drum(6.228,-1.19,3.883,3.779,.194,"ash","blacked",True)
    p.box((1.784,0,1.342),(14.612,1.889,1.343),"enamel",.193)
    p.shroud(-5.146,9.156,1.53,.967,"parker",.937)
    p.box((-5.392,0,1.102),(1.155,2.097,2.828),"blacked",.121)
    p.side([(-5.506,2.071),(-9.851,2.124),(-14.352,1.934),
            (-14.613,-2.627),(-12.39,-2.541),(-7.327,-.597),(-5.497,-.367)],2.041,"enamel")
    p.box((-10.657,0,1.794),(7.454,2.152,.874),"enamel",.248)
    p.butt(-14.393,2.006,-2.75,2.121,"rubber")
    p.keeper(-12.615,-.184,1.055,1)
    p.selector(-.433,.443,.807)
    for s in (-1,1):
        p.box((6.272,s*1.081,-.351),(3.486,.123,.817),"ash",.048)
        p.box((6.198,s*1.147,-.228),(2.871,.052,.372),"enamel",.023)
        p.box((1.737,.981*s,1.121),(13.944,.193,.256),"blacked",.09)
        p.box((1.737,1.037*s,1.362),(13.944,.095,.104),"ash",.032)
        for i in range(3):
            p.ribbon((-12.913+i*.422,-1.273),(-11.893+i*.422,.174),.112,.069,"graphite",s*1.025)
        for x in (-5.703,-5.229,-2.571,.456,3.244,7.672):
            p.disc(x,.988*s,.491,.126,s)
        for x in (-2.667,3.758):
            p.box((x,.796*s,1.937),(1.514,.342,.721),"graphite",.098)
    p.shroud(7.921,17.711,1.925,.531,"blacked")
    p.box((2.833,-.986,1.703),(3.512,.086,.853),"black",.039)
    p.shroud(1.472,4.582,1.564,.497,"ash")
    p.bind("j_bolt")
    p.tube((11.37,0,1.971),(10.912,1.673,2.092),.228,"parker",18)
    p.tube((10.945,1.263,2.094),(10.641,2.683,2.135),.331,"rubber",18,bevel=.134)
    p.bind()
    p.muzzle(8.103,.468,29.869)
    p.shroud(8.081,9.837,.681,1.336,"blacked")
    p.shroud(9.143,26.688,.682,1.213,"parker")
    p.box((16.277,0,-.267),(14.481,2.206,.658),"graphite",.213)
    for i in range(11):
        x=10.294+i*1.394
        for s in (-1,1):
            p.vent(x,.637,1.176,.987,.427,s,"graphite")
            p.vent(x+.207,1.443,.932,.826,.325,s,"graphite")
            p.box((x,.312*s,1.876),(.973,.298,.05),"dark",.022)
    p.shroud(24.184,24.997,.681,1.351,"blacked")
    p.shroud(26.386,27.163,.681,1.326,"blacked")
    p.folded(26.701,.217,11.882,1.333)
    p.shroud(28.768,29.651,.684,.881,"ash")
    p.box((28.996,0,1.479),(.992,1.027,1.157),"blacked",.072)
    p.box((-1.002,0,2.339),(1.522,1.377,.327),"ash",.067)
    p.bridge(-.915,2.327,28.996,1.837,2.341,2.455,tube=True,hood=.605,family="swat556")
    p.skin(out,"bw_hk21",.802,(-13.83,0,-1.02),ratio=4)


def hamr(out):
    """Broad fore-end, hinged polymer stock, heavy barrel and offset drum."""
    p=Support(27.484,1.45,"scar")
    p.receiver(-.64,2.967,1.008,"field","sandcoat",full=False)
    p.catches(4.128,2.131,1.024,under=True)
    p.drums(4.24,-.845,2.223,3.713,"graphite","ash")
    p.box((-2.08,0,1.419),(.866,2.182,3.304),"graphite",.131)
    p.tube((-2.173,1.027,-.17),(-2.173,1.027,3.017),.241,"blacked",18)
    p.side([(-2.34,2.884),(-8.863,2.873),(-9.703,2.27),(-9.672,.614),
            (-6.756,.497),(-4.331,-.097),(-2.395,-.074)],2.107,"sandcoat")
    p.box((-9.321,0,1.297),(5.611,1.884,1.866),"field",.201)
    p.side([(-7.329,2.588),(-10.114,2.614),(-12.736,2.283),
            (-13.092,-2.636),(-11.485,-2.482),(-9.616,.01),(-7.19,.628)],1.999,"jasper")
    p.butt(-13.163,2.184,-2.771,2.237,"rubber")
    p.box((-7.907,0,2.79),(6.988,2.304,.713),"sandcoat",.308)
    for s in (-1,1):
        p.box((-6.19,1.066*s,1.848),(4.113,.211,.967),"jasper",.147)
        p.vent(-6.465,1.874,1.173,2.551,.307,s,"black")
        p.disc(-10.066,.965*s,.414,.206,s)
        p.ribbon((-9.599,1.234),(-8.312,1.642),.222,.137,"graphite",1.002*s)
        p.vent(-11.806,-.127,1.011,.648,.283,s)
        for i in range(3):
            p.disc(1.663+i*.721,1.017*s,1.25,.134,s)
    p.box((8.56,0,2.136),(21.527,2.097,1.637),"sandcoat",.216)
    p.box((8.56,0,2.83),(21.181,1.657,.441),"jasper",.126)
    p.track(-1.773,19.031,3.152,42)
    p.carry=False
    Service.side_catch(p,8.084,2.18)
    p.box((12.597,0,.941),(13.041,2.453,2.117),"field",.226)
    p.box((13.427,0,-.077),(11.293,1.452,.447),"carbon",.092)
    for s in (-1,1):
        for j in range(8):
            x=9.752+j*1.117
            p.vent(x,1.568,1.238,.746,.353,s,"enamel")
            p.vent(x+.257,2.492,1.036,.879,.278,s)
        p.box((14.39,1.193*s,.656),(8.291,.321,.866),"graphite",.087)
        for i in range(16):
            p.box((10.61+i*.51,1.367*s,.616),(.247,.179,.936),"ash",.051)
    p.shroud(18.687,21.208,2.361,.404,"parker")
    p.breech(20.877,21.322,0,2.342,.516,.229,"enamel")
    p.muzzle(18.319,.551,20.892)
    for j in range(6):
        x=21.667+j*.39
        p.shroud(x,x+.184,p.bore,.657,"carbon")
    p.folded(19.461,-.221,7.573,1.312)
    p.bridge(-.108,3.203,18.909,3.161,4.839,3.179,hood=False,family="cm901")
    p.skin(out,"bw_hamr",.872,(-11.219,0,-1.214),ratio=4)

def stoner63(out):
    """Slab-sided action, triangular butt and a short vented handguard."""
    p=Support(27.49,1.893)
    p.receiver(-.582,2.917,.888,"parker","enamel",full=False)
    p.shroud(-1.146,9.151,2.433,.791,"graphite")
    p.box((3.661,0,1.538),(10.823,1.887,1.367),"parker",.116)
    p.catches(4.486,2.182,.916)
    p.well(4.314,-.708,3.067,"ash","blacked",.086,.589,4,4.341)
    p.side([(-1.329,2.935),(-13.016,2.861),(-13.179,-1.919),
            (-12.038,-2.127),(-2.417,.443),(-1.487,.182)],1.967,"enamel")
    p.butt(-13.316,2.906,-2.165,2.136,"rubber")
    p.shroud(-12.92,-1.364,2.461,.711,"enamel")
    p.box((-1.876,0,1.537),(.627,2.113,3.181),"blacked",.129)
    p.keeper(-11.373,-1.686,.304,-1)
    for s in (-1,1):
        p.ribbon((-12.366,-1.508),(-3.143,.98),.262,.093,"stipple",.981*s)
        p.vent(-11.536,.243,.996,1.172,.391,s,"black")
        p.box((1.141,.963*s,1.588),(4.83,.131,.147),"ash",.029)
        p.box((1.141,.961*s,1.189),(4.781,.137,.107),"blacked",.024)
        for x in (-1.799,-.821,2.681,6.111):
            p.disc(x,.97*s,1.047,.113,s,"ash")
    p.bind("j_reload")
    p.tube((-.77,0,2.544),(-1.217,1.69,2.617),.172,"ash",16)
    p.box((-1.356,1.548,2.724),(.74,.595,.232),"graphite",.105)
    p.bind()
    p.box((12.148,0,1.558),(10.031,2.477,2.817),"enamel",.387)
    p.shroud(8.013,17.584,2.729,.472,"parker")
    p.shroud(8.176,22.871,1.148,.423,"blacked")
    p.box((7.783,0,1.441),(1.323,2.564,2.721),"graphite",.129)
    p.box((16.914,0,1.486),(.807,2.32,2.57),"blacked",.15)
    for s in (-1,1):
        for j in range(6):
            p.vent(9.281+j*1.281,2.3,1.214,1.074,.391,s)
        for i in range(13):
            p.box((8.923+i*.564,s*1.241,1.124),(.271,.084,1.283),"graphite",.035)
        p.ribbon((5.899,2.511),(1.217,1.835),.118,.17,"enamel",s*1.016)
    p.muzzle(16.824,.426,22.616)
    p.shroud(19.836,21.071,1.124,.622,"ash")
    p.box((20.465,0,2.319),(1.277,1.357,2.308),"blacked",.141)
    p.box((.176,0,3.373),(2.624,1.371,.476),"parker",.096)
    p.box((3.541,0,3.424),(3.074,1.471,.416),"graphite",.093)
    p.folded(20.362,.631,8.752,1.33)
    p.bridge(.032,3.578,20.547,3.159,3.486,3.669,hood=0,family="galil")
    p.skin(out,"bw_stoner63",.89,(-11.431,0,-1.647),ratio=4)

def mg36(out):
    """Vent slots, folding skeleton butt and paired drum wells."""
    p=Support(29.162,1.682)
    p.receiver(-.461,2.911,.983,"enamel","graphite",full=False)
    p.catches(4.391,2.221,.964)
    p.drums(4.263,-.616,1.914,3.376,"enamel","parker",twins=True)
    p.box((-1.874,0,1.479),(1.141,2.274,3.447),"carbon",.136)
    p.tube((-1.881,-.991,.064),(-1.881,-.991,2.895),.241,"parker",16)
    p.box((-7.712,0,2.232),(10.667,1.697,1.267),"graphite",.183)
    p.box((-6.012,0,2.639),(6.699,1.933,.654),"enamel",.206)
    p.ribbon((-12.594,-1.799),(-2.379,.524),.967,1.494,"graphite")
    p.ribbon((-6.526,-.287),(-5.123,2.317),.823,1.529,"enamel")
    p.box((-12.775,0,.219),(1.134,1.718,4.827),"carbon",.207)
    p.butt(-13.389,2.664,-2.324,1.927,"rubber")
    for s in (-1,1):
        p.box((-8.573,.838*s,2.167),(6.677,.096,.313),"carbon",.043)
        p.disc(-12.684,.887*s,-.897,.184,s)
        p.disc(-1.808,1.131*s,1.739,.187,s)
        p.disc(2.943,.987*s,.744,.171,s)
        p.vent(5.418,1.502,.981,2.09,.308,s)
    p.box((4.474,0,2.546),(11.504,2.164,1.119),"enamel",.22)
    p.bind("j_reload")
    p.box((2.614,0,3.119),(4.953,.949,.332),"ash",.064)
    p.tube((4.619,0,3.193),(4.619,1.576,3.287),.171,"graphite",14)
    p.bind()
    p.side([(6.213,2.935),(19.062,2.772),(20.401,1.968),(20.082,.718),
            (17.256,.112),(8.968,-.224),(6.463,.194)],2.653,"graphite")
    p.box((12.619,0,.554),(10.994,2.759,1.177),"enamel",.237)
    for s in (-1,1):
        for j in range(6):
            x=8.087+j*1.798
            p.vent(x,2.019,1.312,1.437,.718,s,"carbon")
            p.vent(x,.649,1.394,1.201,.413,s,"graphite")
        p.disc(7.094,1.349*s,1.151,.194,s)
        p.disc(18.931,1.371*s,1.879,.14,s)
    p.folded(19.739,.633,11.538,1.482)
    p.muzzle(19.366,.528,23.356)
    p.shroud(19.573,21.443,2.336,.412,"parker")
    p.box((20.622,0,1.874),(1.356,1.472,1.568),"enamel",.157)
    p.ribbon((-.771,2.674),(.247,4.114),1.142,1.65,"carbon")
    p.ribbon((10.194,2.513),(8.646,4.137),.792,1.662,"carbon")
    p.box((4.162,0,3.997),(10.52,1.629,.447),"carbon",.093)
    p.box((4.191,0,4.186),(10.416,1.387,.149),"parker",.047)
    p.bridge(-.592,4.191,8.767,4.193,3.825,4.177,hood=0,family="type95")
    p.skin(out,"bw_mg36",.861,(-11.647,0,-1.311),ratio=4)

def qbb(out):
    """Rear feed with single drum, low rail, forward gas block and long folded bipod."""
    p=Support.__new__(Support)
    p.offset_track(24.99,1.20,(3.2622,-.02039),(3.5772,.00082),
                   (-6.27,0,1.21),(-7.21,0,-1.17),"j_reload",
                   (-6.26,0,1.73),(3.83,0,2.77))
    p.action="sa80"
    p.side([(-14.497,1.804),(-10.017,2.071),(2.786,2.054),(9.841,1.884),
            (10.605,1.403),(10.427,-.272),(9.761,-.793),(5.038,-.946),
            (2.423,-.484),(-.003,-.276),(-2.268,-.79),(-8.963,-1.271),
            (-11.298,-1.457),(-14.537,-2.546)],2.011,"parker")
    p.butt(-14.71,2.186,-2.771,2.234,"carbon")
    p.box((-11.841,0,1.735),(5.768,2.386,1.163),"enamel",.392)
    p.box((-6.998,0,-.741),(4.127,2.243,1.408),"stipple",.173)
    for s in (-1,1):
        p.ribbon((-14.389,-2.081),(-11.472,-.812),.584,.271,"graphite",s*1.014)
        p.disc(-10.751,1.015*s,-.113,.201,s,"carbon")
        p.disc(-8.841,1.126*s,-.592,.129,s)
        p.vent(-6.487,.941,1.021,3.456,.894,s,"carbon")
        p.box((-6.516,1.016*s,1.635),(4.259,.177,.196),"ash",.074)
        p.disc(-4.072,1.043*s,-.227,.162,s)
        p.disc(1.918,1.026*s,.793,.172,s)
    p.drums(-7.214,-1.095,2.494,3.727,"carbon","parker")
    Service.handle(p,"enamel","stipple",4.235,.163,bridge=True,stops=9)
    p.selector(-1.673,.591,1.065)
    p.bind("j_reload")
    p.box((-6.148,-1.054,1.014),(2.816,.091,.784),"ash",.045)
    p.box((-6.858,-1.137,1.006),(1.05,.092,.218),"blacked",.041)
    p.box((-6.39,0,2.274),(2.839,.662,.444),"phosphate",.172)
    p.tube((-5.921,.04,2.297),(-5.747,1.392,2.218),.124,"oil",14)
    p.tube((-5.882,1.237,2.285),(-5.882,1.612,2.291),.239,"blacked",16)
    p.bind()
    p.box((6.864,0,.717),(7.979,2.472,2.451),"stipple",.316)
    p.side([(2.471,-.322),(3.863,-.382),(3.731,-2.213),(3.019,-2.629),
            (2.438,-2.147)],1.552,"enamel")
    p.box((7.151,0,-.476),(6.626,2.422,.751),"carbon",.171)
    p.box((6.189,0,-.887),(4.955,1.41,.295),"parker",.051)
    for s in (-1,1):
        for j in range(6):
            x=4.404+j*.98
            p.vent(x,1.264,1.223,.696,.521,s,"magwell")
            p.vent(x,.412,1.243,.611,.233,s,"enamel")
        p.disc(3.541,1.208*s,1.137,.172,s)
        p.disc(10.169,1.233*s,.412,.153,s)
        for j in range(8):
            x=4.167+j*.72
            p.ribbon((x,-.543),(x+.123,-.134),.242,.119,"enamel",1.219*s)
    p.muzzle(10.138,.531,19.574)
    p.shroud(10.459,11.419,p.bore,.776,"parker")
    p.shroud(10.634,14.234,1.901,.313,"ash")
    p.shroud(13.836,14.886,p.bore,.852,"enamel")
    p.box((14.303,0,1.733),(1.199,1.248,.787),"graphite",.172)
    p.box((14.254,0,.648),(1.341,1.425,.912),"magwell",.183)
    p.folded(14.316,.337,9.592,1.422)
    p.box((-1.274,0,2.102),(5.022,1.408,.469),"graphite",.151)
    p.box((1.277,0,2.151),(3.821,1.217,.544),"graphite",.129)
    p.ladder(-1.047,4.189,2.339,1.031)
    p.bridge(-2.819,2.21,14.343,1.968,1.008,2.417,tube=True,hood=.605,family="type95")
    p.skin(out,"bw_qbb",.946,(-5.124,0,-.14),ratio=4)

if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    rpk(target)
    hk21(target)
    hamr(target)
    stoner63(target)
    mg36(target)
    qbb(target)
