"""Original forward-feed assault rifles with articulated magazines."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_bullpup_rifles import Bullpup, Service, FINISH  # noqa: E402
from arsenal_apertures import aperture  # noqa: E402

FINISH.update({
    "twill": ((.067, .055, .043), .158, .537),
    "blacked": ((.036, .037, .041), .525, .364),
    "blackwood": ((.082, .041, .018), .253, .473),
    "cork": ((.157, .087, .035), .172, .593),
    "ash": ((.077, .081, .085), .47, .488),
})


class Carbine(Bullpup):
    """Align the service hardware to its specific mounted hand set."""

    def __init__(self, tip, bore, action="m4"):
        super().__init__()
        self.tip=tip
        self.bore=bore
        self.action=action
        flash=(tip,0,bore)
        if action=="m4":
            self.hands(flash,(4.56,-.691,2.227),(4.294,-.008,1.285),"j_reload",
                       (-1.531,0,3.215),(4.293,0,4.809))
            self.iron=(5.0439,.00375)
            self.glass=(5.1117,.0017)
        elif action=="scar":
            self.hands(flash,(4.101,-.41,2.611),(4.251,0,1.003),"j_reload",
                       (8.14,.073,2.622),(3.418,0,3.773))
            self.iron=(4.9864,-.00623)
            self.glass=(4.3226,.00103)
        elif action=="ak47":
            self.hands(flash,(5.971,-.84,2.407),(4.212,.02,.281),"j_trigger",
                       (.069,0,-.013),(4.117,0,3.794))
            self.iron=(3.7358,-.00385)
            self.glass=(4.3313,.00365)
        else:
            raise ValueError(action)

    def catches(self, x, height, y, *, under=False):
        self.box((x,-y,height),(3.414,.083,.792),"magwell",.039)
        self.vent(x-.008,height,y+.063,3.037,.597,-1,"oil")
        if self.action!="ak47":
            self.bind("j_reload")
        elif "j_bolt" in self.slots:
            self.bind("j_bolt")
        self.box((x+.052,-y-.125,height),(2.719,.042,.444),"mica",.021)
        self.box((x-.817,-y-.153,height),(.749,.049,.147),"oil",.022)
        if self.action=="ak47":
            self.tube((x+.592,-.669,height),(x+.592,-1.361,height),.153,"brushed",16)
            if "j_bolt" in self.slots:
                self.tube((x+.592,-1.361,height),(x+.567,-1.612,height+.26),.153,"brushed",16)
                self.tube((x+.567,-1.612,height+.26),(x+.536,-1.612,height+1.062),.181,"brushed",16)
                for i in range(5):
                    h=height+.62+i*.102
                    self.tube((x+.536,-1.612,h),(x+.536,-1.612,h+.052),.219,"graphite",16)
            else:
                self.tube((x+.592,-1.361,height),(x+.424,-1.89,height+.479),
                          .151,"brushed",16,.183,.022)
        self.bind()
        if under:
            self.ribbon((x-1.42,height-.421),(x+1.482,height-.417),
                        .417,.092,"brushed",-y-.071)
            self.tube((x-1.663,-y-.063,height-.212),(x+1.552,-y-.063,height-.212),
                      .089,"graphite",14)
        for s in (-1,1):
            self.disc(x-1.962,s*(y+.017),height-.616,.153,s)
            self.disc(x+1.748,s*(y+.014),height-.692,.123,s)

    def bridge(self, rear, rear_z, front, front_z, glass_x, base, *, hood=.683, tube=False, family=None):
        top=self.iron[0]+self.iron[1]*rear
        peak=self.iron[0]+self.iron[1]*front
        aperture(self,family,rear,rear_z,top)
        self.bind("tag_sight_on")
        if hood:
            self.closed_post(front,peak,front_z,hood)
        else:
            self.box((front,0,front_z+.221),(1.256,1.354,.493),"graphite",.084)
            for s in (-1,1):
                self.tube((front,.436*s,front_z+.167),(front,.572*s,peak-.083),
                          .162,"oil",14,.099,.034)
                self.tube((front,.556*s,peak-.117),(front,.818*s,peak+.23),
                          .09,"phosphate",14,.073,.029)
                self.disc(front,.642*s,front_z+.279,.167,s)
            self.tube((front,0,front_z+.227),(front,0,peak),.104,"black",16,.071)
            self.box((front-.077,0,peak-.117),(.031,.096,.172),"light",.013)
        self.bind()
        self.reflex(glass_x,base,self.glass[0]+self.glass[1]*glass_x,tube=tube)

    def buffer(self, x, y, z, heel, key, rib, angled=False):
        self.shroud(x,-.728,z,.719,"blacked")
        self.shroud(-2.818,-1.929,z,.885,"phosphate")
        for i in range(5):
            self.shroud(-3.286+i*.237,-3.153+i*.237,z,.794,"oil")
        self.box((x+1.856,0,z-.521),(4.392,1.161,.943),"blacked",.086)
        self.shroud(heel+.381,x+3.474,z,.959,key,end=.88)
        Service.stock(self,heel,z+.942,z-4.382,y,rib)
        for s in (-1,1):
            self.ribbon((heel+.748,z+.239),(x+2.656,z+.219),.519,.367,key,.811*s)
            self.ribbon((heel+.943,z-.401),(x+3.129,z-.403),.328,.148,rib,.829*s)
            self.disc(heel+1.121,.916*s,z-.442,.169,s)
        if angled:
            self.side([(heel+.894,z-.244),(x+2.668,z-.457),(x+2.092,z-1.882),
                       (heel+1.208,z-4.052)],1.489,key)
            for s in (-1,1):
                self.ribbon((heel+1.485,z-2.904),(x+.911,z-1.057),.592,.146,rib,.734*s)
                self.vent(heel+1.719,z-1.188,.74,.579,.443,s)
        else:
            self.ribbon((heel+.639,z-3.859),(x+1.763,z-.862),.765,1.417,key)
            self.ribbon((x+.44,z-.608),(x+.876,z-2.092),.637,1.489,rib)
            self.ribbon((x+.267,z-1.817),(x+2.427,z-1.431),.309,1.379,key)
        self.disc(x+1.699,.707,z-1.325,.162,1)

    def receiver(self, base, top, y, main, secondary, *, full=True):
        self.side([(-1.819,top-.187),(-1.353,top),(6.376,top),(7.077,top-.421),
                   (6.981,1.239),(6.521,.47),(5.956,.281),(5.661,base-.273),
                   (2.766,base-.267),(1.784,.037),(-1.362,.037),(-2.069,.588)],
                  y*2,main)
        self.box((4.468,0,.574),(3.692,y*2.091,1.867),secondary,.143)
        self.box((4.394,0,base),(3.918,y*2.151,.409),main,.069)
        Service.handle(self,secondary,"nylon",4.316,.23,stops=9)
        self.selector(-.659,.879,y+.052)
        if full:
            self.shroud(-1.981,6.665,top-.742,.72,secondary)
            self.shroud(-1.469,4.019,top-.741,.767,main)
            self.bind("j_reload")
            self.box((-1.056,0,top-.193),(2.428,.716,.369),"phosphate",.074)
            self.box((-2.123,0,top-.224),(.484,2.827,.328),"magwell",.079)
            for s in (-1,1):
                self.ribbon((-2.195,top-.324),(-2.087,top-.529),.252,.678,"oil",s*1.072)
                for j in range(4):
                    self.box((-2.332,s*(.689+j*.182),top-.23),(.141,.092,.271),secondary,.024)
            self.bind()
        for s in (-1,1):
            self.disc(-1.319,y*s,.341,.144,s)
            self.box((2.122,s*y,.733),(1.212,.236,.422),"blacked",.073)
            for i in range(6):
                self.box((1.836+i*.112,s*(y+.119),.697),(.071,.077,.306),"ash",.027)
            self.band(4.436,.382,y*1.051,2.942,s)
            self.disc(5.526,y*1.038*s,.816,.163,s)

    def quad(self, start, end, axis, depth, base, trim, n=10):
        center=(start+end)*.5
        length=end-start
        self.box((center,0,axis), (length,2.067,depth),base,.277)
        self.track(start+.081,end-.106,axis+depth*.5+.197,n*2)
        for s in (-1,1):
            self.box((center,s*1.038,axis),(length-.138,.201,1.003),trim,.076)
            for i in range(n):
                x=start+length*(i+.524)/n
                for flip in (-1,1):
                    self.vent(x,axis+flip*depth*.303,1.023,length/n*.612,.391,s,"carbon")
            for j in range(2*n):
                x=start+length*(j+.483)/(2*n)
                self.box((x,s*1.165,axis),(.232,.173,1.271),base,.05)
                self.box((x,s*1.239,axis),(.144,.076,.974),trim,.025)
        for j in range(2*n):
            x=start+length*(j+.486)/(2*n)
            self.box((x,0,axis-depth*.5-.093),(.247,1.427,.228),trim,.067)

    def muzzle(self, start, r, collar):
        self.shroud(start,self.tip-.237,self.bore,r,"phosphate",.452)
        self.shroud(collar,collar+.627,self.bore,r+.152,"blacked")
        self.shroud(self.tip-1.833,self.tip-1.576,self.bore,.585,"ash")
        self.breech(self.tip-1.579,self.tip,0,self.bore,.538,.296,"blacked",28)
        for j in range(8):
            a=tau*j/8
            y,z=.537*sin(a),self.bore+.537*cos(a)
            self.tube((self.tip-1.211,y,z),(self.tip-.229,y,z),.084,"black",10,bevel=.043)
        self.quiet(self.tip,self.bore)


def m27(out):
    """Long quad rail, hooded blade, vented gas regulator and padded comb."""
    p=Carbine(25.413,1.972)
    p.receiver(-.364,3.319,.867,"graphite","brushed")
    p.catches(4.048,2.266,.883,under=True)
    p.buffer(-9.984,1.978,2.137,-12.861,"carbon","graphite",True)
    p.well(4.314,-.458,3.152,"brushed","blacked",.169,.641,3,4.177)
    p.box((2.339,0,3.311),(8.918,1.571,.322),"graphite",.063)
    p.track(-1.96,6.717,3.579,17)
    for s in (-1,1):
        p.box((1.019,s*.811,2.309),(1.541,.421,1.72),"brushed",.191)
        p.disc(1.02,s*.988,2.026,.321,s,"oil")
        p.disc(1.02,s*1.036,2.026,.199,s)
        p.box((4.237,s*.931,.836),(1.651,.11,.286),"carbon",.052)
        for j in range(3):
            p.ribbon((1.673+j*.364,1.384),(1.661+j*.365,1.515),.113,.041,
                     "mark" if j<2 else "red",s*.878)
    p.shroud(6.521,7.925,p.bore,1.263,"graphite")
    p.quad(7.389,17.432,1.921,2.947,"brushed","carbon",10)
    p.box((6.984,0,2.948),(.844,1.879,.926),"brushed",.113)
    p.box((16.994,0,2.559),(1.512,1.643,1.886),"graphite",.15)
    p.shroud(16.886,18.935,2.798,.489,"phosphate")
    p.shroud(18.347,19.429,2.798,.54,"blacked")
    p.breech(19.394,19.803,0,2.798,.462,.254,"ash",20)
    p.box((18.636,0,2.119),(.921,1.335,1.512),"phosphate",.171)
    p.bridge(-.327,3.697,16.627,3.673,5.641,3.647,hood=.713,family="m27")
    p.muzzle(16.917,.561,19.018)
    p.shroud(20.939,21.456,p.bore,.489,"blacked")
    p.skin(out,"bw_m27",.808,(-10.988,0,-1.757),ratio=4)


def cm901(out):
    """Tall receiver, heavy bolt, broad magazine and sliding cheek rest."""
    p=Carbine(24.199,1.531,"scar")
    p.receiver(-.612,2.996,.971,"jasper","field",full=False)
    p.catches(4.119,2.244,.967,under=True)
    p.buffer(-11.286,2.123,1.755,-13.843,"field","clay")
    p.box((-9.137,0,2.337),(6.622,2.176,.929),"jasper",.231)
    for s in (-1,1):
        p.box((-8.96,s*1.037,1.903),(6.333,.218,.646),"clay",.095)
        p.disc(-10.997,s*1.149,1.969,.144,s)
        p.vent(-8.118,1.931,1.132,2.818,.34,s)
        p.side([(-1.834,1.31),(-1.144,2.831),(4.371,2.288),(3.897,1.418)],
               .139,"brushed",.994*s)
        p.disc(.743,1.071*s,1.893,.289,s,"carbon")
    p.well(4.468,-.721,3.583,"magwell","phosphate",.127,.254,2,3.867)
    p.shroud(5.916,9.742,p.bore,1.359,"carbon")
    p.box((3.828,0,2.724),(12.748,1.582,.556),"jasper",.129)
    p.track(-2.342,9.064,3.134,23)
    p.quad(8.81,17.76,1.541,2.858,"field","brushed",9)
    p.box((7.391,0,1.196),(3.888,2.091,2.996),"clay",.161)
    p.carry=False
    Service.side_catch(p,8.134,2.473)
    p.box((15.277,0,.074),(5.282,2.027,.743),"jasper",.168)
    for s in (-1,1):
        p.disc(7.167,1.028*s,.428,.216,s,"carbon")
        p.box((12.82,s*1.261,1.521),(3.835,.241,1.232),"carbon",.113)
        for j in range(7):
            x=11.531+j*.393
            p.box((x,s*1.399,1.539),(.203,.098,1.233),"graphite",.039)
    p.box((7.208,0,-.631),(2.941,1.969,.965),"magwell",.163)
    p.ribbon((7.886,-.817),(7.493,-2.628),1.211,1.641,"field")
    p.box((7.456,0,-2.708),(1.467,1.716,.431),"carbon",.081)
    p.bridge(-.267,3.21,17.1,3.213,4.056,3.18,hood=0,family="cm901")
    p.muzzle(16.979,.591,18.517)
    p.box((18.213,0,1.722),(1.073,1.42,1.726),"brushed",.153)
    p.shroud(19.902,20.402,p.bore,.592,"blacked")
    p.skin(out,"bw_cm901",.815,(-10.831,0,-1.696),ratio=4)


def swat556(out):
    """Side-folding skeleton stock and narrow, slotted forearm."""
    p=Carbine(23.843,1.881)
    p.receiver(-.253,3.073,.881,"jasper","graphite")
    p.catches(4.241,2.117,.897)
    p.well(4.443,-.326,3.161,"magwell","brushed",.207,.826,4,4.633)
    p.box((-2.028,0,1.696),(1.322,2.361,2.589),"magwell",.227)
    p.tube((-2.32,.951,.332),(-2.32,.951,3.165),.304,"ash",20,bevel=.049)
    for j in range(3):
        p.tube((-2.32,.951,.515+j*.887),(-2.32,.951,1.021+j*.887),
               .337,"graphite",20,bevel=.056)
    Service.stock(p,-13.327,2.161,-2.951,1.822,"magwell")
    p.ribbon((-12.528,1.448),(-2.507,2.057),1.212,1.804,"jasper")
    p.ribbon((-10.91,1.993),(-3.747,2.42),.672,1.974,"carbon")
    p.ribbon((-12.683,-2.377),(-3.048,1.503),1.112,1.434,"jasper")
    p.ribbon((-10.124,-1.101),(-8.243,1.33),.797,1.433,"jasper")
    for s in (-1,1):
        p.ribbon((-11.809,1.397),(-3.646,1.872),.354,.136,"magwell",s*.909)
        p.ribbon((-11.977,-2.061),(-4.772,.819),.381,.157,"carbon",s*.714)
        p.disc(-10.063,.802*s,-.998,.233,s)
        p.disc(-2.013,1.14*s,2.141,.163,s)
        p.box((4.48,.926*s,.712),(1.924,.117,.803),"carbon",.052)
        p.vent(4.386,.748,.964,1.178,.283,s)
    p.box((2.72,0,3.041),(9.428,1.573,.582),"carbon",.141)
    p.track(-1.772,6.874,3.529,17)
    p.shroud(6.364,7.898,1.939,1.183,"blacked")
    p.side([(7.481,3.029),(14.206,3.011),(16.923,2.578),(17.12,.414),
            (9.628,-.015),(7.329,-.038)],2.007,"jasper")
    p.box((12.095,0,1.338),(9.643,2.203,1.373),"graphite",.38)
    for s in (-1,1):
        p.ribbon((7.654,.918),(16.793,1.098),.159,.18,"brushed",1.046*s)
        for i in range(11):
            x=8.082+i*.761
            p.vent(x,2.394-.011*i,1.006,.511,.428,s,"magwell")
            p.ribbon((x+.317,.197+.022*i),(x,.764+.018*i),
                     .332,.109,"carbon",1.027*s)
        p.disc(7.804,s*1.082,1.576,.155,s)
        p.disc(16.623,s*1.082,1.632,.169,s)
    p.shroud(15.196,18.866,2.567,.441,"magwell")
    p.box((17.511,0,2.438),(1.374,1.859,2.593),"phosphate",.181)
    p.shroud(18.112,18.777,3.303,.314,"ash")
    p.bridge(-.714,3.597,17.432,3.539,5.761,3.592,hood=.766,tube=True,family="swat556")
    p.muzzle(16.751,.478,19.442)
    p.skin(out,"bw_swat556",.812,(-10.974,0,-1.668),ratio=4)


def m8a1(out):
    """Swept buttstock, high arch and a short, fluted front jacket."""
    p=Carbine(21.118,1.714)
    p.receiver(-.386,2.621,.904,"jasper","graphite",full=False)
    p.well(4.341,-.438,3.145,"resin","oil",.192,.801,4,4.362)
    Service.stock(p,-13.88,2.272,-2.809,1.963,"magwell")
    p.side([(-13.282,2.103),(-8.219,2.392),(-6.516,2.201),(-3.023,2.507),
            (-1.011,2.268),(-.98,.869),(-4.129,.814),(-8.903,-.69),
            (-11.259,-1.752),(-13.237,-2.361)],1.779,"field")
    p.ribbon((-12.571,2.051),(-6.691,2.193),.556,1.998,"jasper")
    p.box((-2.605,0,1.835),(1.271,2.044,1.757),"graphite",.243)
    for s in (-1,1):
        p.side([(-12.173,.863),(-8.413,1.512),(-5.448,1.301),(-8.079,.383),
                (-11.559,-1.144)],.146,"jasper",s*.887)
        p.ribbon((-11.932,.55),(-8.773,1.102),.327,.071,"resin",.966*s)
        p.disc(-10.86,.952*s,.039,.194,s)
        p.disc(-2.571,1.001*s,1.953,.208,s)
        p.side([(-1.674,1.739),(1.071,2.333),(6.766,1.993),(6.732,1.212),
                (2.024,.526),(-.986,.398)],.184,"field",.946*s)
        p.disc(2.701,1.043*s,.936,.131,s)
        p.disc(5.629,1.049*s,1.318,.177,s)
    p.catches(4.572,1.817,1.002)
    p.side([(-1.741,2.083),(.143,3.924),(5.981,3.929),(7.993,3.121),
            (9.286,2.501),(7.846,1.839),(5.688,1.994),(5.711,3.071),
            (1.051,3.012),(.479,2.166)],1.826,"resin")
    p.box((3.321,0,3.677),(6.998,1.621,.565),"graphite",.144)
    p.track(-.039,6.5,4.028,13)
    p.bind("j_reload")
    p.box((1.614,0,2.596),(3.299,1.019,.419),"magwell",.158)
    p.ribbon((-.497,2.587),(1.873,2.777),.166,2.561,"carbon")
    p.bind()
    p.side([(6.029,2.717),(11.224,3.209),(14.172,2.988),(16.441,2.314),
            (16.631,.72),(14.443,.108),(12.71,-.313),(7.436,-.503),
            (5.953,.438)],2.232,"field")
    p.box((11.278,0,.316),(9.013,1.972,.942),"jasper",.273)
    for s in (-1,1):
        p.ribbon((7.219,.506),(15.46,.759),.472,.123,"jasper",1.131*s)
        p.ribbon((8.241,.522),(14.71,.738),.138,.061,"graphite",1.19*s)
        p.ribbon((6.696,2.799),(12.735,3.119),.248,.064,"jasper",1.096*s)
        for j in range(7):
            x=8.811+.944*j
            p.vent(x,2.397-.036*j,1.117,.648,.434,s,"resin")
            p.ribbon((x+.446,1.928),(x+.017,.974),.281,.119,"jasper",1.114*s)
        p.disc(7.299,1.141*s,1.911,.174,s)
        p.disc(15.865,1.129*s,1.337,.133,s)
    for j in range(11):
        p.box((7.071+.593*j,0,-.207),(.336,1.834,.327),"resin",.066)
    p.ribbon((15.166,2.308),(14.221,3.737),1.117,1.349,"graphite")
    p.box((14.288,0,3.699),(1.792,1.265,.658),"jasper",.151)
    p.bridge(1.054,4.107,14.313,3.901,4.019,4.04,hood=.576,family="m8a1")
    p.muzzle(16.162,.627,17.667)
    p.shroud(16.09,17.417,p.bore,.864,"carbon",end=.695)
    p.skin(out,"bw_m8a1",.843,(-10.894,0,-1.651),ratio=4)


def eastern(p, width, body, block, cover):
    """Folded steel housing and spring cover below the iron sight line."""
    p.side([(-1.869,2.104),(-1.261,2.354),(7.633,2.341),(7.646,.397),
            (5.71,-.121),(2.928,-.376),(-1.831,.057)],width*2,body)
    p.shroud(-1.891,6.664,1.98,.829,cover,.781,n=28)
    p.shroud(-1.951,-1.233,1.98,.879,block,n=26)
    p.box((4.332,0,.307),(3.477,width*2.114,.947),block,.163)
    p.box((4.318,0,-.071),(3.816,width*2.136,.342),cover,.097)
    p.box((-1.942,0,2.174),(.408,.909,.612),body,.118)
    p.box((-2.123,0,2.203),(.277,.447,.42),"blacked",.067)
    for i in range(5):
        p.box((-2.264,0,2.061+i*.068),(.066,.413,.023),"brushed",.01)
    p.catches(5.376,1.935,width-.01)
    p.ribbon((1.03,1.748),(6.057,.86),.413,.094,cover,-width-.036)
    for s in (-1,1):
        p.disc(-1.576,width*s,1.044,.133,s)
        p.disc(-1.077,width*s,.479,.122,s)
        p.disc(1.947,width*s,.404,.119,s)
        p.disc(6.821,width*s,.853,.147,s)
        p.band(.208,1.256,width+.021,2.446,s)
        p.box((4.353,(width+.016)*s,.601),(1.754,.112,.313),block,.038)
        for i in range(3):
            p.disc(3.233+i*.96,s*width,1.321,.089,s,"ash")
    p.box((2.02,0,-.269),(.432,.82,.629),"graphite",.084)
    p.ribbon((2.212,-.018),(2.139,-1.267),.183,.709,block)
    p.ribbon((2.356,-1.327),(1.294,-1.218),.129,.7,cover)


def galil(out):
    """Skeleton side folder, closed rear sight and long ribbed hand guard."""
    p=Carbine(25.419,1.402,"ak47")
    p.socket("j_bolt", (5.968,-.914,1.935))
    eastern(p,.92,"graphite","brushed","carbon")
    Service.handle(p,"graphite","magwell",4.114,.291,stops=9)
    p.well(4.209,-.237,3.319,"brushed","carbon",.294,1.041,4,4.611)
    p.selector(-.711,.731,.957)
    p.box((-2.307,0,1.209),(1.334,2.093,2.436),"brushed",.178)
    p.box((-13.027,0,-.303),(1.012,1.212,4.746),"graphite",.209)
    p.box((-13.496,0,-.289),(.46,1.393,4.971),"magwell",.192)
    for j in range(13):
        p.box((-13.714,0,-2.283+j*.312),(.107,1.224,.134),"ash",.051)
    p.shroud(-12.841,-2.142,1.328,.486,"brushed")
    p.shroud(-11.707,-4.536,1.328,.59,"carbon")
    p.tube((-12.951,0,-2.049),(-2.346,0,.377),.422,"brushed",18,bevel=.08)
    p.tube((-10.021,0,-1.479),(-10.741,0,1.376),.321,"graphite",16)
    p.tube((-2.543,.844,-.016),(-2.543,.844,2.348),.349,"graphite",20)
    p.box((10.702,0,1.178),(7.994,2.311,2.119),"umber",.362)
    p.shroud(6.941,16.321,2.16,.592,"blacked")
    p.box((7.519,0,1.451),(1.024,2.139,2.194),"carbon",.134)
    p.box((14.474,0,1.283),(.879,2.259,2.197),"graphite",.183)
    p.shroud(15.663,19.01,2.161,.441,"brushed")
    p.box((17.351,0,1.862),(1.236,1.245,1.838),"graphite",.084)
    for s in (-1,1):
        p.vent(11.087,1.763,1.134,5.366,.378,s,"blackwood")
        for i in range(12):
            x=8.036+i*.514
            p.box((x,s*1.179,.847),(.319,.171,1.062),"cork",.064)
            p.box((x,s*1.244,.883),(.193,.083,.977),"umber",.041)
        p.disc(7.389,1.091*s,.76,.116,s)
        p.disc(14.364,1.112*s,1.536,.142,s)
    p.box((3.66,0,2.574),(4.899,1.284,.421),"brushed",.138)
    p.track(1.233,6.033,2.987,9)
    p.bridge(-1.099,2.73,17.356,2.621,3.644,3.058,hood=.692,family="galil")
    p.muzzle(14.511,.472,19.092)
    for j in range(4):
        p.shroud(18.007+j*.292,18.163+j*.292,p.bore,.684,"graphite")
    p.skin(out,"bw_galil",.801,(-10.792,0,-1.214),ratio=4)


def an94(out):
    """High rear diopter and a vented front jacket over the moving action."""
    p=Carbine(24.995,1.428,"ak47")
    eastern(p,.992,"keel","brushed","nylon")
    Service.handle(p,"nylon","keel",4.292,.242,stops=11)
    p.selector(-.786,.743,1.039)
    p.well(4.217,-.237,3.151,"nylon","brushed",.357,.882,4,4.173)
    Service.stock(p,-13.682,2.139,-2.698,1.761,"keel")
    p.side([(-13.007,2.011),(-8.774,2.057),(-6.377,1.706),(-2.127,2.208),
            (-1.633,.883),(-5.112,.014),(-6.721,-1.233),(-11.226,-2.224),
            (-13.138,-2.512)],1.683,"nylon")
    p.box((-9.581,0,1.872),(5.367,1.819,.598),"keel",.199)
    p.box((-2.338,0,1.266),(1.207,2.139,2.036),"brushed",.143)
    p.tube((-2.486,-.948,.092),(-2.486,-.948,2.488),.254,"phosphate",18)
    p.side([(6.353,2.424),(7.086,2.932),(14.269,2.753),(16.711,2.246),
            (17.082,.496),(15.008,-.093),(11.417,-.662),(7.473,-.481),
            (6.417,.024)],2.013,"jasper")
    p.box((10.736,0,-.071),(7.394,2.112,.827),"nylon",.19)
    for s in (-1,1):
        p.side([(-12.724,1.063),(-9.021,1.42),(-5.897,.682),(-7.281,-.807),
                (-11.873,-1.698)],.089,"keel",s*.831)
        p.ribbon((-11.842,-1.199),(-7.212,.812),.668,.072,"nylon",s*.894)
        p.vent(-11.654,.612,.873,1.032,.349,s)
        p.disc(-8.428,.886*s,-.589,.184,s)
        p.disc(-2.241,1.043*s,1.265,.221,s)
        p.box((10.784,s*.997,1.918),(8.064,.126,.722),"brushed",.06)
        for i in range(8):
            x=7.445+.911*i
            p.vent(x,1.908,1.083,.637,.464,s,"graphite")
            p.ribbon((x+.262,.944),(x-.081,-.114),.392,.183,"keel",1.046*s)
        p.disc(15.021,s*1.044,1.519,.173,s)
        p.ribbon((15.536,2.142),(16.328,.348),.367,.179,"phosphate",1.039*s)
    p.shroud(15.478,21.159,.684,.381,"phosphate")
    p.shroud(15.869,17.716,1.513,.861,"graphite")
    p.box((16.759,0,1.772),(.871,1.734,1.822),"brushed",.104)
    p.box((2.427,0,2.687),(8.222,1.467,.446),"keel",.125)
    p.track(-1.459,6.461,2.967,16)
    p.bridge(-.799,2.961,16.757,2.603,3.074,3.03,hood=.601,family="an94")
    p.muzzle(16.468,.492,20.081)
    p.shroud(21.978,22.603,p.bore,.837,"brushed")
    p.shroud(22.727,23.317,p.bore,.804,"blacked")
    p.shroud(23.531,24.644,p.bore,.754,"phosphate")
    for s in (-1,1):
        for i in range(2):
            x=22.684+i*.747
            p.box((x,.782*s,p.bore),(.247,.261,.948),"oil",.073)
    p.skin(out,"bw_an94",.797,(-10.836,0,-1.282),ratio=4)


if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (m27, cm901, swat556, m8a1, galil, an94,):
        design(destination)
