"""Long barreled support weapons, in the two mounted IW4 belt animation spaces."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_belts import Belt, FINISH  # noqa: E402
from arsenal_service_rifles import Carbine  # noqa: E402


FINISH.update({
    "oxidized": ((.045, .046, .044), .502, .462),
    "blackpoly": ((.031, .031, .027), .218, .584),
    "greenpoly": ((.073, .081, .053), .22, .527),
    "hardcoat": ((.117, .118, .105), .493, .447),
    "matt": ((.057, .059, .06), .391, .572),
    "coyote": ((.22, .148, .081), .219, .516),
    "sunbleach": ((.269, .227, .163), .212, .479),
    "bronze": ((.112, .098, .066), .502, .451),
    "alloyblack": ((.031, .041, .047), .624, .406),
})


class Automatic(Belt):
    bridge = Carbine.bridge
    vent = Carbine.vent

    def __init__(self, tip, *, short=False):
        super().__init__()
        self.tip=tip
        self.bore=h=1.296 if short else 2.235
        if short:
            self.iron=(3.3152,-.01208)
            self.glass=(3.5519,.00088)
            self.hands((tip,0,h),(6.54,-.437,1.846),(6.706,.896,-3.277),
                       "j_bolt",(4.65,-.551,1.001),(3.667,0,2.134))
            self.socket("j_main_cover",(7.995,0,2.027))
            self.socket("j_bullet_cover",(6.614,2.664,-1.009))
            self.socket("j_lock",(5.475,.385,-.44))
        else:
            self.iron=(4.9145,.00088)
            self.glass=(5.4193,.00244)
            self.hands((tip,0,h),(8.509,0,2.757),(8.681,0,-.341),
                       "j_reload",(3.803,0,1.01),(6.337,0,3.858))
            self.socket("j_handle",(13.514,0,2.333))
            self.socket("j_ammo_cover",(10.883,0,3.662))

    def leaf(self):
        """Upright range leaf, sliding aperture and side drum on the full-stock gun."""
        self.bind("tag_sight_on")
        x=.253
        line=self.iron[0]+x*self.iron[1]
        self.box((x+.073,0,2.245),(1.682,1.701,.324),"phosphate",.076)
        self.tube((x,-.926,2.458),(x,.987,2.458),.223,"alloyblack",18)
        for s in (-1,1):
            self.box((x,.536*s,line-.124),(.362,.19,1.838),"matt",.032)
            self.box((x-.183,.539*s,line-.124),(.051,.091,1.719),"blacked",.015)
            self.disc(x,.948*s,2.461,.162,s)
            for k in range(8):
                size=.103 if k%2==0 else .058
                self.box((x-.217,.536*s,line-.733+k*.193),(.019,size,.021),"ash",.004)
        self.box((x,0,line+.732),(.366,1.246,.16),"oxidized",.051)
        self.box((x,0,line-.563),(.241,1.298,.403),"phosphate",.046)
        self.box((x-.143,0,line-.418),(.211,1.459,.161),"alloyblack",.039)
        self.ring(x-.166,line,.351,.246,.127,"blued",32)
        self.ring(x-.298,line,.311,.256,.021,"matt",32)
        for s in (-1,1):
            self.box((x-.164,.437*s,line-.188),(.284,.421,.124),"alloyblack",.033)
        self.tube((x-.119,-.601,line-.437),(x-.119,-1.041,line-.437),.24,"oxidized",22,bevel=.024)
        for i in range(12):
            a=tau*i/12
            self.tube((x-.119+.243*sin(a),-.713,line-.437+.243*cos(a)),
                      (x-.119+.243*sin(a),-.977,line-.437+.243*cos(a)),.028,"phosphate",8)
        self.box((31.502,0,2.271),(.739,1.114,.424),"alloyblack",.069)
        self.ribbon((31.317,2.297),(31.453,2.943),.394,.167,"matt")
        self.box((31.222,0,2.869),(.047,.105,.127),"mark",.012)
        self.bind()
        self.reflex(4.474,2.413,self.glass[0]+self.glass[1]*4.474)

    def tangent(self):
        """Open tangent leaf with a low centre notch clear of the barrel handle."""
        x=7.588
        line=self.iron[0]+x*self.iron[1]
        self.bind("tag_sight_on")
        self.box((8.502,0,2.562),(2.447,1.261,.164),"oxidized",.053)
        self.box((x,0,line-.429),(.509,1.304,.173),"alloyblack",.039)
        for s in (-1,1):
            self.ribbon((x,2.799),(9.604,2.611),.145,.257,"matt",s*.386)
            self.box((x,.426*s,line-.151),(.408,.472,.314),"phosphate",.034)
            self.box((x-.208,.354*s,line-.061),(.035,.123,.066),"mark",.008)
            self.box((x+.659,s*.521,2.724),(.448,.366,.274),"blacked",.062)
            for j in range(4):
                self.box((x+.525+.091*j,s*.632,2.846),(.04,.152,.073),"matt",.014)
        self.box((29.158,0,2.229),(.921,1.147,.418),"alloyblack",.061)
        for s in (-1,1):
            self.tube((29.171,.447*s,2.191),(29.171,.615*s,3.073),.118,"matt",12,.081)
            self.tube((29.171,.615*s,3.073),(29.171,.422*s,3.319),.09,"matt",12,.076)
        self.tube((29.191,0,2.148),(29.191,0,2.976),.121,"blacked",16,.077)
        self.tube((29.022,0,2.891),(29.136,0,2.891),.077,"mark",16)
        self.bind()
        self.reflex(4.26,2.394,self.glass[0]+self.glass[1]*4.26)

    def fixed_plate(self, rear, top, bottom, key, *, width=2.447):
        self.box((rear,0,(top+bottom)/2),(.71,width,top-bottom),key,.193)
        for i in range(12):
            self.box((rear-.339,0,bottom+.224+i*(top-bottom-.43)/11),
                     (.122,width-.344,.144),"black",.039)
        for z in (top-.53,bottom+.547):
            self.tube((rear-.437,0,z),(rear,0,z),.152,"alloyblack",18)

    def ejection(self, x, height, y, short=False):
        key="j_bolt" if short else "j_reload"
        self.box((x-.017,-y,height),(5.16,.116,.671),"oxidized",.053)
        self.box((x,-y-.057,height),(4.683,.103,.442),"black",.033)
        self.bind(key)
        self.box((x-.437,-y-.137,height),(2.827,.141,.327),"hardcoat",.047)
        self.tube((x,-y-.142,height),(x,-y-1.09,height+.241),.154,"blued",16,.192)
        if short:
            self.tube((x,-y-.766,height+.139),(x,-y-1.365,height+.322),
                      .243,"alloyblack",16,.312,.058)
        else:
            self.box((x-.09,-y-1.26,height+.28),(1.294,.529,.531),"blued",.127)
        self.bind()

    def feed_lip(self,x,port,top):
        self.box((x-.28,port-.236,top-.057),(3.003,1.018,.512),"anodized",.103)
        for side in (-1,1):
            self.box((x-.28,port-.236+side*.461,top+.239),(2.853,.121,.226),"alloy",.053)
        self.box((x-.28,port-.236,top+.205),(2.634,.712,.065),"dark",.027)

    def pressed_can(self):
        # The Pecheneg has a metal can with a folding handle and pressed ribs.
        x,y,h=6.831,.59,-.52
        self.bind("tag_clip")
        self.feed_lip(x,2.533,h)
        self.box((x,y,h-2.453),(4.424,4.145,4.809),"olive",.193)
        self.box((x,y,h-.206),(4.672,4.35,.481),"forest",.129)
        self.box((x,y,h-.53),(4.568,4.25,.134),"greenpoly",.047)
        self.box((x,y,h-4.744),(4.578,4.259,.294),"forest",.094)
        for s in (-1,1):
            yy=y+2.057*s
            for i in range(-1,2):
                k=x+i*1.214
                self.ribbon((k-.22,h-4.295),(k+.22,h-1.189),.26,.152,"forest",yy)
            for i in (-1,1):
                k=x+i*1.93
                self.box((k,yy,h-2.579),(.19,.109,3.913),"greenpoly",.049)
                self.disc(k,yy+.063*s,h-1.145,.094,s,"oxidized")
            self.box((x-.356,yy+.087*s,h-.588),(.891,.184,1.112),"oxidized",.079)
            self.box((x-.356,yy+.206*s,h-.601),(.53,.185,.744),"hardcoat",.061)
            self.box((x-.356,yy+.286*s,h-.846),(.593,.15,.117),"alloy",.036)
        for s in (-1,1):
            k=x+s*2.235
            for dz in (1.891,2.688,3.458):
                self.box((k,y,h-dz),(.133,3.43,.154),"forest",.065)
            for j in (-1,1):
                self.tube((k,y+j*.891,h-.866),(k+s*.278,y+j*.891,h-1.828),.073,"oxidized",12)
            self.tube((k+s*.278,y-.96,h-1.828),(k+s*.278,y+.96,h-1.828),.108,"blackpoly",14)
        self.bind("tag_xmags")
        self.box((x,y,h-5.622),(4.405,4.131,1.691),"olive",.171)
        self.box((x,y,h-6.391),(4.532,4.259,.259),"forest",.075)
        for side in (-1,1):
            self.box((x,y+side*2.05,h-5.59),(3.711,.134,.247),"forest",.079)
        self.bind()

    def composite(self):
        # Rounded lower tray, recessed panels and two external latch bands.
        x,y,h=8.671,.243,-.521
        self.bind("tag_clip")
        self.feed_lip(x,3.285,h)
        self.box((x,y,h-2.075),(4.702,4.432,4.392),"bronze",.72)
        self.box((x,y,h-.158),(4.721,4.651,.607),"blackpoly",.16)
        self.box((x,y,h-.557),(4.644,4.549,.318),"coyote",.11)
        for side in (-1,1):
            yy=y+side*2.223
            self.box((x,yy,h-2.048),(3.501,.251,2.834),"coyote",.121)
            self.box((x,yy+.124*side,h-2.067),(2.741,.117,2.252),"bronze",.056)
            for i in range(4):
                self.box((x,yy+.192*side,h-1.603-i*.392),(2.194,.127,.148),"coyote",.05)
            for j in (-1,1):
                k=x+j*1.643
                self.box((k,yy+.026*side,h-2.059),(.384,.302,3.577),"blackpoly",.098)
                self.box((k,yy+.169*side,h-.687),(.423,.211,.751),"alloyblack",.081)
                self.disc(k,yy+.282*side,h-.702,.102,side,"hardcoat")
            self.box((x,y+side*1.945,h-3.984),(3.581,.52,.535),"alloyblack",.18)
        self.bind("tag_xmags")
        self.box((x,y,h-4.798),(4.525,4.198,1.808),"bronze",.47)
        self.box((x,y,h-5.469),(4.499,4.185,.671),"blackpoly",.25)
        for s in (-1,1):
            for j in (-1,1):
                self.box((x+j*1.643,y+2.058*s,h-4.602),(.384,.302,1.389),"blackpoly",.098)
        self.bind()

    def feed_block(self, upper, trim, *, exposed=False):
        self.box((3.916,0,.544),(11.376,2.249,1.989),"oxidized",.103)
        self.box((4.728,0,1.423),(10.491,2.489,.254),trim,.073)
        self.box((1.731,0,1.771),(4.613,2.317,.581),upper,.141)
        self.box((6.635,.117,1.559),(3.719,3.099,.314),"alloy",.055)
        self.grip(-1.074,-.261)
        self.selector(.829,.286,1.096)
        self.ejection(4.653,.887,1.119,True)
        self.bind("j_lock")
        self.box((5.208,.851,-.441),(.89,.911,.576),"machined",.068)
        self.bind("j_bullet_cover")
        self.box((6.526,2.438,-.881),(3.053,.545,.299),"panel",.071)
        self.bind("j_main_cover")
        self.underside(7.735,2.021,6.398)
        self.box((4.173,0,2.16),(7.81,2.31,.284),upper,.074)
        self.box((4.438,0,2.287),(6.348,1.652,.253),trim,.082)
        for s in (-1,1):
            self.tube((7.981,s*.691,2.071),(7.981,s*1.268,2.071),.268,trim,18,bevel=.049)
            self.disc(7.984,1.273*s,2.076,.134,s)
            self.box((4.487,s*.966,2.286),(4.976,.151,.239),upper,.038)
        if not exposed:
            self.ladder(4.393,4.811,2.393,1.219)
        self.bind()
        for s in (-1,1):
            for x in (-1.132,1.863,5.64,8.514):
                self.disc(x,1.14*s,.083,.162,s,"alloy")
            self.disc(9.053,1.119*s,1.017,.209,s)
        if exposed:
            self.case(6.831,.748,-.52,4.791,3.648,True)
        else:
            self.pressed_can()
        self.feed(False)

    def flash_end(self, start, radius, length, key, *, slots=7):
        tip,h=self.tip,self.bore
        self.shroud(start,tip-length+.2,h,radius,key,radius*.861)
        self.shroud(tip-length-.533,tip-length+.25,h,radius+.082,"phosphate")
        self.breech(tip-length,tip,0,h,radius+.179,.314,"oxidized",30)
        for j in range(slots):
            t=tau*j/slots
            y,z=(radius+.178)*sin(t),h+(radius+.178)*cos(t)
            self.tube((tip-length+.341,y,z),(tip-.323,y,z),.108,"black",12,bevel=.073)
        self.quiet(tip,h)

    def lug(self, x, h, direction=1):
        for s in (-1,1):
            self.ribbon((x,h),(x+.76*direction,h+.94),.303,.363,"oxidized",s*.86)
        self.tube((x+.74*direction,-1.013,h+.941),(x+.74*direction,1.013,h+.941),
                  .151,"alloyblack",14,bevel=.071)

    def tray(self, body, top, inlay, *, telescoped=False, wide=False):
        y = 1.41 if wide else 1.263
        self.box((4.988,0,1.368),(14.622,2*y,2.591),body,.167)
        self.box((5.213,0,2.538),(14.308,y*2.166,.404),inlay,.107)
        self.box((8.553,.104,2.607),(4.923,3.575,.247),"blued",.055)
        self.box((9.025,.075,-.135),(4.569,2*y+.077,.417),"phosphate",.105)
        self.box((.722,0,.108),(6.433,2.042,1.408),"alloyblack",.109)
        self.grip(-1.123,-.336,key="blackpoly")
        self.selector(.728,.256,1.11)
        self.ejection(3.789,1.003,y)
        for s in (-1,1):
            self.vent(8.427,1.401,y,3.571,1.167,s,"anodized")
            self.disc(11.325,s*y,1.014,.263,s,"hardcoat")
            if telescoped:
                self.box((3.473,s*y,1.889),(6.644,.247,.996),inlay,.11)
                for j in range(5):
                    self.ribbon((1.484+j*.773,1.574),(1.593+j*.773,2.217),
                                .372,.191,"oxidized",s*(y+.107))
            else:
                self.box((3.242,s*y,1.92),(6.632,.138,.26),inlay,.043)
                for j in range(4):
                    self.disc(1.027+j*1.748,(y+.028)*s,.372,.113,s,"matt")
            for x in (-1.743,-.834,7.61,9.506):
                self.disc(x,s*y,2.204,.122,s,"alloyblack")
        self.bind("j_ammo_cover")
        self.underside(10.811,2.782,11.46)
        self.box((4.722,0,3.112),(12.348,2*y+.049,.685),top,.132)
        self.box((4.619,0,3.497),(11.667,2*y-.314,.448),inlay,.112)
        self.ladder(5.813,8.314,3.771,1.417)
        for s in (-1,1):
            self.tube((10.833,.587*s,3.581),(10.833,s*1.605,3.581),
                      .332,"oxidized",18,bevel=.047)
            self.disc(10.833,1.606*s,3.581,.214,s,"hardcoat")
            self.box((-.518,y*s,3.157),(1.591,.269,.518),"matt",.083)
            self.box((4.71,s*y,3.229),(6.066,.136,.284),inlay,.041)
            for i in range(6):
                self.box((-1.164+.24*i,(y+.145)*s,3.22),(.109,.079,.297),"panel",.026)
        self.bind()
        if telescoped:
            self.composite()
        else:
            self.case(8.671,.243,-.521,5.132 if wide else 4.549,4.457 if wide else 4.154,False)
        self.feed(True)
        self.box((12.262,0,2.378),(3.217,2.902,2.197),body,.217)

    def keeper_handle(self, start, end, height, main, hook=False):
        self.bind("j_handle")
        self.tube((13.515,.217,2.343),(13.515,1.825,2.343),.368,"phosphate",16)
        self.tube((13.517,1.792,2.299),(start+.071,1.867,height),.227,"blued",16)
        self.tube((start,1.867,height),(end,1.867,height),.323,main,20,bevel=.071)
        for j in range(8):
            x=start+.37+(end-start-.664)*j/8
            self.tube((x,1.867,height),(x+.255,1.867,height),.364,"blackpoly",18,bevel=.051)
        if hook:
            self.tube((end,1.864,height),(end+.48,1.841,height-.48),.205,main,14)
        self.bind()

    def tube_stock(self, rear, h, skin, cap):
        self.shroud(-5.752,-2.083,h,.856,"oxidized",.933)
        self.shroud(-4.045,-3.639,h,1.144,"phosphate")
        self.shroud(rear+.415,-4.961,h,.733,"hardcoat")
        self.shroud(rear+.367,-6.165,h,.956,skin)
        self.box((rear*.5-3.13,0,h+.668),(-rear-5.139,2.173,.887),skin,.341)
        self.side([(rear,h+.741),(-5.868,h+.211),(-6.215,h-.627),
                   (rear+1.663,h-3.227),(rear,h-3.31)],1.587,skin)
        self.fixed_plate(rear,h+1.112,h-3.649,cap)
        self.keeper(rear+.82,h-2.025,1.094,-1)
        for s in (-1,1):
            self.ribbon((rear+.446,h-2.273),(-7.215,h-.11),.395,.247,"phosphate",.824*s)
            self.disc(rear+.682,s*.971,h-.342,.208,s)
            self.disc(-7.719,.957*s,h-.031,.139,s)
            self.box((rear*.5-3.49,s*1.093,h+.676),(-rear-6.718,.079,.227),cap,.019)
        self.box((-6.079,0,h-.981),(2.354,1.59,.316),"alloyblack",.09)
        self.box((-4.88,0,h-1.112),(.776,1.646,.496),"matt",.123)

    def shingled(self, start, span, z, width, n, keys):
        top, side, base=keys
        self.box((start+span/2,0,z),(span,width,2.59),base,.191)
        self.box((start+span/2,0,z+.846),(span+.164,width-.39,.951),top,.252)
        self.ladder(start+span/2,span-.299,z+1.353,1.464)
        for s in (-1,1):
            self.box((start+span/2,s*width/2,z-.299),(span+.049,.271,1.073),side,.057)
            for j in range(n):
                xx=start+span*(j+.5)/n
                self.vent(xx,z+.698,width*.492,.654,.519,s,"shadow")
                self.box((xx,width*.5*s,z-.835),(.392,.441,.204),top,.066)
            for j in range(int(span/.499)):
                self.box((start+.354+j*.481,s*(width*.5+.186),z-.31),
                         (.337,.173,.954),base,.037)
        self.box((start+.632*span,0,z-1.332),(.775*span,1.489,.418),side,.114)
        for j in range(n+6):
            xx=start+span*(.238+.694*j/(n+5))
            self.box((xx,0,z-1.532),(.251,1.344,.194),base,.043)

def m60(out):
    """Early heavy barrel with a clamshell handguard and forward bipod pivot."""
    p=Automatic(37.261,short=True)
    p.feed_block("matt","oxidized",exposed=True)
    p.box((-5.928,0,.667),(8.793,2.243,2.37),"oxidized",.211)
    p.box((-5.161,0,1.633),(8.289,2.327,.537),"hardcoat",.069)
    p.box((-2.269,0,.644),(1.322,2.528,2.681),"blackpoly",.186)
    p.side([(-12.769,2.097),(-7.537,1.981),(-7.934,-.298),(-10.498,-.743),
            (-11.673,-2.259),(-12.853,-2.272)],2.429,"blackpoly")
    p.fixed_plate(-12.984,2.159,-2.413,"phosphate")
    p.keeper(-9.522,.597,1.217,1)
    p.box((-10.373,0,1.849),(4.603,2.461,.399),"blackpoly",.146)
    for s in (-1,1):
        p.box((-5.983,s*1.123,.367),(5.976,.103,1.651),"matt",.046)
        for j in range(3):
            p.box((-6.113,1.172*s,-.144+j*.473),(4.763,.121,.133),"oxidized",.061)
        for x in (-11.692,-8.798,-2.584):
            p.disc(x,1.213*s,.457,.172,s)
        p.disc(-10.77,s*1.217,1.379,.199,s)
    p.box((10.114,0,.695),(2.547,2.378,2.427),"oxidized",.234)
    p.box((15.649,0,.641),(10.433,2.821,2.261),"blackpoly",.391)
    p.box((15.738,0,.002),(10.212,2.639,1.628),"blackpoly",.32)
    p.box((15.769,0,1.746),(10.821,2.588,.738),"matt",.227)
    for s in (-1,1):
        p.ribbon((10.657,1.321),(20.468,1.321),.168,.148,"oxidized",1.389*s)
        for j in range(12):
            x=11.317+j*.769
            p.vent(x,1.74,1.288,.528,.343,s,"shadow")
        for j in range(7):
            x=11.733+j*1.27
            p.box((x,s*1.368,.405),(.315,.199,1.466),"oxidized",.091)
        p.disc(10.731,1.36*s,.438,.164,s)
        p.disc(20.087,1.36*s,.438,.164,s)
    p.shroud(20.417,21.329,.773,1.197,"oxidized",.924)
    p.flash_end(20.589,.544,2.371,"matt",slots=6)
    p.shroud(20.917,29.385,.114,.52,"hardcoat",.427)
    p.shroud(26.899,29.838,.114,.609,"oxidized")
    p.shroud(28.419,29.674,1.296,.771,"oxidized")
    p.box((29.023,0,.897),(1.024,1.376,1.579),"phosphate",.172)
    p.folded(28.853,.119,11.616,1.456)
    p.box((9.811,.069,1.873),(1.33,2.578,.663),"oxidized",.151)
    p.tube((9.754,1.04,1.928),(10.142,1.993,2.322),.265,"oxidized",16)
    p.tube((10.142,1.993,2.322),(15.639,1.993,2.322),.357,"blackpoly",18,bevel=.167)
    for j in range(9):
        x=10.653+j*.523
        p.tube((x,1.993,2.322),(x+.233,1.993,2.322),.394,"matt",16,bevel=.038)
    p.shroud(31.167,31.819,1.296,.662,"phosphate")
    p.box((31.51,0,1.614),(.763,1.142,1.212),"oxidized",.118)
    p.box((-.36,0,1.961),(2.174,1.844,.516),"matt",.131)
    p.leaf()
    p.skin(out,"bw_m60",.872,(-9.979,0,-1.147),ratio=4)

def pkp(out):
    """Pecheneg with an overhead handle, jacketed barrel and front bipod."""
    p=Automatic(35.911,short=True)
    p.feed_block("alloyblack","matt")
    p.box((-1.897,0,.634),(1.571,2.553,2.572),"phosphate",.172)
    p.ribbon((-11.891,1.446),(-2.307,1.049),1.661,1.976,"blackpoly")
    p.ribbon((-11.687,-1.642),(-2.348,.107),1.03,1.553,"blackpoly")
    p.ribbon((-5.742,-.612),(-4.846,1.019),.914,1.623,"oxidized")
    p.ribbon((-10.938,-1.356),(-10.641,1.061),1.014,1.912,"alloyblack")
    p.fixed_plate(-12.195,2.462,-2.337,"blackpoly",width=2.131)
    p.box((-8.335,0,1.975),(5.718,2.161,.516),"matt",.2)
    p.box((-10.772,0,2.343),(2.817,1.297,.14),"oxidized",.036)
    for s in (-1,1):
        p.box((-11.162,1.078*s,1.699),(1.746,.207,.804),"phosphate",.098)
        p.disc(-10.56,1.177*s,1.733,.221,s,"alloy")
        p.disc(-2.043,1.293*s,1.276,.231,s,"matt")
        p.disc(-2.456,1.298*s,.237,.139,s,"alloy")
        p.ribbon((-10.141,1.14),(-6.202,1.096),.196,.053,"matt",1.005*s)
        p.box((4.117,s*1.178,.611),(6.578,.147,.238),"alloyblack",.034)
        for j in range(7):
            p.disc(.057+j*1.036,1.182*s,1.148,.126,s,"matt")
    p.keeper(-7.176,1.067,1.053,1)
    p.shroud(8.463,10.631,p.bore,1.021,"oxidized")
    p.flash_end(10.347,.567,2.383,"oxidized",slots=8)
    p.shroud(10.539,12.919,p.bore,.837,"matt")
    p.shroud(12.858,25.478,p.bore,.915,"alloyblack",.821,32)
    p.shroud(25.449,30.217,p.bore,.824,"matt",.727)
    p.shroud(9.794,17.432,.027,.477,"oxidized")
    p.shroud(17.321,18.651,.028,.574,"alloyblack")
    p.box((18.293,0,.378),(.812,1.019,1.732),"phosphate",.09)
    p.box((10.226,0,1.006),(1.439,2.241,2.181),"blackpoly",.239)
    for i in range(6):
        x=13.034+i*.491
        p.shroud(x,x+.207,p.bore,.99,"oxidized")
    for s in (-1,1):
        for j in range(8):
            x=16.803+j*1.028
            y=(.906-.00825*(x-13))*s
            p.box((x,y,1.36),(.81,.057,.176),"shadow",.022)
            p.box((x+.139,y*.919,1.699),(.687,.056,.159),"black",.019)
    # Keep the grip offset from the sight axis over the barrel jacket.
    for a,b in [((11.868,0,1.791),(13.032,.929,2.633)),
                ((13.032,.929,2.633),(21.613,.929,2.644)),
                ((21.613,.929,2.644),(22.561,0,1.953))]:
        p.tube(a,b,.224,"oxidized",16)
    p.box((17.513,.929,2.644),(6.973,.898,.364),"blackpoly",.113)
    for j in range(9):
        x=14.661+j*.696
        p.box((x,.929,2.64),(.211,.932,.407),"oxidized",.076)
    p.shroud(28.673,29.724,p.bore,.982,"oxidized")
    p.box((29.178,0,1.619),(1.403,1.229,1.174),"blued",.167)
    p.folded(29.054,.924,10.699,1.206)
    p.box((8.872,0,2.011),(2.743,1.428,1.071),"oxidized",.093)
    p.tangent()
    p.skin(out,"bw_pkp",.878,(-10.066,0,-1.142),ratio=4)

def mk46(out):
    """Short 5.56 receiver with a slotted rail sleeve and twin stock rails."""
    p=Automatic(29.477)
    p.tray("oxidized","matt","alloyblack")
    p.box((-2.307,0,1.395),(1.376,2.823,3.519),"matt",.215)
    for s in (-1,1):
        p.box((-2.569,s*1.263,1.115),(1.174,.812,1.065),"oxidized",.19)
        p.disc(-2.586,1.639*s,1.37,.21,s)
        p.tube((-10.991,.934*s,1.293),(-2.391,1.173*s,1.293),.317,"hardcoat",18)
        p.ribbon((-11.279,-.881),(-8.253,1.317),.583,.551,"matt",.951*s)
        p.box((-11.369,.878*s,.279),(1.295,.472,3.628),"alloyblack",.101)
    p.fixed_plate(-11.882,2.271,-2.083,"blackpoly",width=2.328)
    p.shroud(-8.797,-3.026,1.846,.761,"graphite")
    p.box((-7.387,0,2.204),(6.344,2.044,1.259),"blackpoly",.328)
    p.box((-8.772,0,1.511),(1.339,2.431,.927),"oxidized",.112)
    p.keeper(-10.778,-.53,1.129,1)
    p.shingled(12.705,7.359,1.854,2.725,6,("oxidized","matt","alloyblack"))
    p.tube((11.66,0,.307),(19.764,0,.307),.54,"phosphate",18)
    p.shroud(18.053,21.32,.361,.637,"matt")
    p.shroud(20.31,23.618,.361,.495,"matt")
    p.flash_end(19.434,.499,1.823,"hardcoat",slots=6)
    p.shroud(22.198,23.179,p.bore,.768,"oxidized")
    p.box((22.656,0,2.166),(1.086,1.485,3.588),"matt",.216)
    for s in (-1,1):
        p.disc(22.661,.737*s,1.942,.249,s)
        p.ribbon((21.946,.503),(22.716,3.275),.304,.141,"hardcoat",.699*s)
    p.keeper_handle(14.913,19.031,3.236,"shadow")
    p.folded(21.614,-.14,8.071,1.569)
    p.bind("j_ammo_cover")
    p.box((-.128,0,3.814),(2.369,1.676,.534),"matt",.127)
    p.bind()
    p.bridge(-.668,3.937,22.608,3.708,6.293,4.158,hood=0,family="cm901")
    p.skin(out,"bw_mk46",.912,(-9.639,0,-1.288),ratio=4)

def mk48(out):
    """Long 7.62 barrel and heavy trunnion under a wide receiver."""
    p=Automatic(36.271)
    p.tray("bronze","greenpoly","matt",wide=True)
    p.box((-2.133,0,1.539),(1.866,2.968,3.432),"matt",.284)
    p.tube_stock(-12.686,1.823,"greenpoly","blackpoly")
    for s in (-1,1):
        p.disc(-2.123,s*1.518,2.443,.242,s,"oxidized")
        p.disc(-2.273,s*1.537,1.193,.224,s,"hardcoat")
        p.box((-1.833,1.485*s,1.79),(.816,.173,.251),"bronze",.054)
    p.shingled(12.949,9.788,1.653,2.986,8,("greenpoly","blackpoly","greenpoly"))
    p.keeper_handle(15.083,21.601,3.399,"matt",True)
    p.shroud(15.197,27.327,.511,.631,"oxidized")
    p.shroud(23.692,25.156,.511,.783,"matt")
    p.shroud(25.906,27.699,.511,.738,"alloyblack")
    p.flash_end(22.383,.643,2.208,"matt",slots=5)
    for j in range(7):
        x=22.971+j*.409
        p.shroud(x,x+.254,p.bore,.716,"bronze",n=18)
    p.shroud(26.353,27.601,p.bore,.874,"oxidized")
    p.box((26.961,0,1.958),(1.334,1.706,3.179),"blackpoly",.238)
    p.box((26.834,0,3.16),(1.871,1.661,.886),"phosphate",.105)
    p.box((26.819,0,.528),(1.491,1.828,1.217),"oxidized",.241)
    p.keeper(23.714,1.703,1.031,1)
    p.folded(26.819,-.274,10.239,1.741)
    p.shroud(30.832,31.173,p.bore,.739,"bronze")
    for s in (-1,1):
        p.disc(26.928,.871*s,2.508,.197,s)
        p.vent(26.835,1.458,.872,.877,.513,s,"shadow")
    p.bind("j_ammo_cover")
    p.box((-.078,0,3.917),(2.09,1.728,.516),"matt",.128)
    p.bind()
    p.bridge(-.182,3.942,26.895,3.542,6.398,4.054,hood=.654,family="smr")
    p.skin(out,"bw_mk48",.875,(-10.282,0,-1.185),ratio=4)

def lsat(out):
    """Cased telescoped feed housing, carry rail and recessed status display."""
    p=Automatic(32.738)
    p.tray("coyote","hardcoat","sunbleach",telescoped=True)
    p.side([(-3.157,2.966),(-1.78,2.984),(-2.141,.507),(-9.13,-1.422),
            (-11.533,-1.731),(-11.807,.486),(-10.911,2.73)],2.118,"coyote")
    p.fixed_plate(-11.886,2.791,-1.903,"blackpoly",width=2.394)
    p.box((-7.382,0,2.603),(8.42,2.453,.951),"matt",.331)
    p.box((-2.654,0,1.634),(2.28,2.494,2.995),"coyote",.379)
    p.box((-9.323,0,2.835),(4.417,2.508,.731),"blackpoly",.297)
    for s in (-1,1):
        p.box((-8.573,s*1.056,.98),(4.51,.155,.861),"sunbleach",.073)
        p.box((-8.622,s*1.161,1.017),(3.935,.092,.567),"bronze",.041)
        p.disc(-10.402,s*1.177,-.577,.258,s)
        p.disc(-2.831,s*1.249,1.17,.172,s)
        p.ribbon((-9.924,-.76),(-3.409,1.276),.527,.139,"bronze",1.074*s)
        for j in range(5):
            p.ribbon((-6.326+.457*j,1.373),(-6.147+.457*j,2.072),
                     .257,.147,"blackpoly",1.084*s)
    p.keeper(-8.144,-.114,1.073,1)
    p.box((10.657,0,1.284),(3.468,2.997,2.729),"coyote",.169)
    p.box((10.73,0,1.147),(2.8,3.257,2.101),"matt",.157)
    for s in (-1,1):
        p.tube((10.538,s*1.498,1.443),(10.538,s*1.842,1.443),.881,"oxidized",28)
        p.disc(10.538,1.846*s,1.443,.539,s,"hardcoat")
        p.disc(10.538,1.912*s,1.443,.231,s,"bronze")
    p.bind("tag_clip")
    p.box((6.684,1.339,-1.794),(.44,1.721,1.435),"blackpoly",.136)
    p.box((6.449,1.339,-1.794),(.218,1.418,.937),"shadow",.061)
    p.box((6.35,1.339,-1.716),(.08,1.319,.631),"blued",.034)
    for s in (-1,1):
        p.tube((6.44,1.329+s*.587,-2.323),(6.319,1.329+s*.587,-2.323),
               .092,"matt",10)
    p.bind()
    p.side([(11.981,3.138),(18.507,3.339),(22.539,2.651),(23.574,1.761),
            (22.181,.037),(16.093,-.584),(12.787,-.466)],2.818,"coyote")
    p.box((16.887,0,2.843),(10.273,2.549,1.188),"matt",.189)
    p.box((16.668,0,3.324),(11.164,1.68,.735),"oxidized",.124)
    p.ladder(16.24,10.629,3.737,1.629)
    p.box((17.114,0,-.116),(9.248,2.645,1.336),"bronze",.296)
    p.box((17.228,0,-.713),(8.127,1.615,.41),"blackpoly",.079)
    for s in (-1,1):
        for j in range(5):
            x=13.489+1.764*j
            p.vent(x,2.161,1.404,1.286,.479,s,"blued")
            p.vent(x,1.421,1.414,1.447,.333,s,"shadow")
        for j in range(8):
            x=13.992+j*.894
            p.ribbon((x,.193),(x+.293,.846),.318,.249,"bronze",1.394*s)
        p.disc(22.401,1.431*s,1.683,.221,s)
    p.keeper_handle(14.638,19.812,3.133,"coyote")
    p.flash_end(22.571,.563,2.034,"alloyblack",slots=6)
    p.shroud(23.759,24.636,p.bore,.822,"hardcoat")
    p.shroud(25.911,27.643,p.bore,.893,"matt")
    p.box((26.773,0,1.773),(1.532,1.527,2.761),"oxidized",.146)
    p.shroud(21.817,26.914,.984,.578,"matt")
    p.folded(26.633,.421,10.647,1.644)
    p.bind("j_ammo_cover")
    p.ladder(.477,3.483,3.746,1.415)
    p.bind()
    p.box((20.491,0,3.687),(1.092,1.394,.545),"matt",.113)
    p.bridge(-.186,3.842,20.511,3.759,5.864,4.059,hood=0,family="type25")
    p.skin(out,"bw_lsat",.892,(-10.252,0,-1.336),ratio=4)

if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    m60(target)
    pkp(target)
    mk46(target)
    mk48(target)
    lsat(target)
