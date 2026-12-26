"""Three original select-fire secondary silhouettes in the IW4 view rig."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_pistols import FINISH, Pistol, dust_cover  # noqa: E402

FINISH.update({
    "burnt": ((.109, .084, .048), .313, .497),
    "quartz": ((.157, .163, .166), .569, .371),
    "basalt": ((.068, .069, .067), .386, .475),
})


class Compact(Pistol):
    def __init__(self, tip, bore, width, burst=False, fixed=False):
        plane=(1.9087,.01486) if burst else (2.1102,-.0001)
        clip=(-1.5,.08,-1.36) if burst else (-.9,0,.96)
        super().__init__(tip,bore,plane,width,clip)
        self.fixed = fixed
        self.raising = False
        axis=(-.81,.08,2.06) if burst else (-1.61,0,2.37)
        self.red=(3.2243,.00305) if burst else (3.5409,.00092)
        self.socket("tag_red_dot",axis)
        self.socket("tag_sight_on",(0,0,1.63))
        if not fixed:
            self.parents["tag_sight_on"]="j_bolt"

    def bind(self, tag=None):
        # The iron sights reciprocate with the slide. The optional optic is
        # attached to the fixed base, clear of the travel of the slide.
        if self.raising and tag=="j_bolt":
            tag="tag_sight_on"
        super().bind(tag)

    def back_sight(self, rear, front, base, shape, span):
        self.raising=True
        self.sights(rear,front,base,shape,span)
        self.raising=False

    def optic(self, x, low, w):
        self.bind("tag_red_dot")
        center = self.red[0]+self.red[1]*x
        self.box((x,0,low+.087),(2.688,1.552,.286),"panel",.088)
        self.box((x-.234,0,low+.207),(1.736,1.442,.263),"black",.084)
        mid=(center+low-.629)*.5
        self.box((x+.145,0,mid),(1.937,1.279,center-low-.657),"oxide",.067)
        for s in (-1,1):
            self.ribbon((x-.611,low+.163),(x+.736,center+.391),.195,.191,"petrol",s*.724)
            self.ribbon((x+.736,center+.274),(x+.694,low+.088),.281,.199,"black",s*.693)
            if not self.fixed:
                self.ribbon((x-.462,low),(x-.414,.533),.306,.123,"graphite",s*(w+.086))
                self.disc(x-.426,s*(w+.117),.643,.12,s)
            self.tube((x+.053,s*.61,low+.352),(x+.053,s*.856,low+.352),
                      .151,"basalt",16,bevel=.019)
        self.box((x-.854,0,mid),(.141,1.049,.336),"nylon",.043)
        self.box((x-.939,0,mid),(.064,.766,.233),"black",.03)
        for y in (-.148,.148):
            self.box((x-.976,y,mid),(.014,.148,.037),"mark")
        self.box((x-.98,.148,mid),(.015,.032,.159),"mark")
        self.ring(x+.713,center,.797,.678,.319,"nylon")
        self.ring(x+.517,center,.791,.699,.057,"oil")
        self.dot = (x+.706,center)
        self.bind()


def b23r(out):
    """Three-shot sidearm with paired rear levers and a faceted forward block."""
    p=Compact(6.926,1.316,.614,True)
    heel=p.grip(3.824,.263,.657,"graphite","burnt","braid",23)
    p.guard(2.162,.829,"nylon","alloy",True)
    p.side([(-3.027,.69),(-2.486,.922),(6.342,.884),(6.48,.363),
            (5.354,.267),(4.789,.124),(2.172,.076),(.012,-.044),
            (-.732,-.184),(-1.81,-.349),(-2.972,.414)],1.255,"graphite")
    p.box((1.668,0,.754),(9.052,1.304,.178),"black",.061)
    dust_cover(p,2.143,5.812,.111,.663,"nylon",6)
    p.hammer(-2.942,1.249,.721,True)
    for s in (-1,1):
        p.side([(-2.005,-.639),(-1.337,-.426),(-1.165,-.84),
                (-1.827,-3.478),(-2.944,-3.314)],.069,"linen",s*.67)
        for i in range(14):
            z=-1.071-.144*i
            x=-1.363+.246*z
            p.ribbon((x-.519,z+.082),(x+.178,z-.062),.057,.042,"burnt",s*.707)
        p.disc(-1.857,s*.688,-1.507,.274,s,"oxide")
        p.disc(.847,s*.626,.449,.163,s,"machined")
        p.box((-.225,s*.652,.409),(1.218,.114,.231),"nylon",.041)
        p.box((6.01,s*.643,.863),(1.269,.132,.687),"basalt",.073)
    p.slide(-2.71,6.607,1.717,.821,"petrol","basalt",.119)
    p.shroud(-1.425,6.598,1.219,.512,"basalt",n=28)
    p.grooves(-2.377,.968,1.538,10,.143,.213,"deep")
    for s in (-1,1):
        p.ribbon((-2.287,1.339),(-1.438,1.086),.192,.134,"graphite",s*.686)
        p.disc(-2.273,s*.724,1.317,.14,s)
        p.tube((-1.981,s*.637,1.438),(-1.981,s*.704,1.438),.055,"red",14)
        for i in range(4):
            x=3.624+i*.468
            p.ribbon((x,.929),(x+.273,1.512),.191,.046,"oxide",s*.632)
    p.back_sight(-2.147,5.991,1.753,"bar",.121)
    p.magazine(3.824,heel,"oxide","nylon","alloy",1.148)
    p.outlet(.587,.27)
    p.optic(-.119,1.835,.714)
    p.skin(out,"bw_b23r",.797,(-8.193,0,-.725))


def kap40(out):
    """Raised back strap, deep compensator and stepped slide plates."""
    p=Compact(5.861,1.311,.643)
    heel=p.grip(3.964,.328,.673,"oxide","graphite","nylon",21)
    p.guard(2.068,.921,"graphite","oil",True)
    p.side([(-3.151,.648),(-2.864,.79),(4.959,.754),(5.031,.126),
            (3.712,-.114),(2.245,.114),(.616,.074),(-1.873,-.294),
            (-2.968,.05)],1.26,"graphite")
    p.side([(-2.636,.27),(-1.869,.163),(-2.667,-2.712),
            (-3.259,-3.937),(-3.672,-3.874),(-2.627,-.641)],
           .988,"oxide")
    dust_cover(p,1.986,4.946,-.048,.568,"nylon",5)
    p.box((.984,0,.672),(7.677,1.31,.164),"burnt",.041)
    for s in (-1,1):
        p.side([(-2.059,.081),(-1.164,-.286),(-1.182,-.856),
                (-2.173,-3.54),(-3.044,-3.357)],.083,"oxide",s*.687)
        for i in range(13):
            z=-.772-.183*i
            x=-1.482+z*.347
            p.ribbon((x-.323,z+.188),(x+.277,z-.083),.051,.045,"basalt",s*.726)
        p.disc(-.621,s*.644,.524,.116,s,"quartz")
        p.disc(-1.88,s*.658,-.559,.147,s,"burnt")
        p.box((.443,s*.68,.497),(.829,.123,.281),"nylon",.043)
        p.ribbon((2.427,.389),(4.696,.287),.082,.054,"oxide",s*.643)
    p.slide(-2.986,4.721,1.829,.772,"basalt","oxide",.144)
    p.box((-3.045,0,1.289),(.152,.874,.827),"black",.081)
    p.box((-3.143,0,1.281),(.101,.496,.411),"oil",.041)
    p.grooves(-2.691,.914,1.619,8,.117,.336,"nylon")
    p.grooves(2.814,.937,1.613,6,.192,.197,"nylon")
    for s in (-1,1):
        p.ribbon((-2.414,1.444),(-1.653,1.126),.211,.159,"graphite",s*.721)
        p.disc(-2.373,s*.758,1.444,.138,s)
        p.box((-1.873,.668*s,1.579),(.171,.083,.061),"red",.023)
        p.ribbon((.561,1.58),(2.516,1.453),.105,.068,"petrol",s*.662)
    p.bind()
    p.box((5.127,0,1.19),(1.028,1.396,1.416),"oxide",.172)
    p.box((5.14,0,.518),(.988,1.269,.302),"basalt",.056)
    for i in range(3):
        x=4.829+i*.291
        p.box((x,0,1.895),(.156,.864,.046),"black",.017)
        for s in (-1,1):
            p.ribbon((x,.967),(x+.121,1.629),.123,.042,"black",s*.693)
    p.back_sight(-2.497,4.122,1.842,"chamfer",.144)
    p.magazine(3.964,heel,"basalt","nylon","quartz",.957)
    p.outlet(.389,.284)
    p.optic(-.383,1.963,.664)
    p.skin(out,"bw_kap40",.811,(-8.238,0,-.696))


def fmg9(out):
    """Box receiver with an open handle and folded-edge shoulder rest."""
    p=Compact(9.778,1.272,.806,fixed=True)
    heel=p.grip(4.139,.304,.711,"nylon","graphite","braid",24)
    p.guard(2.016,.938,"nylon","oxide",True)
    p.side([(-4.664,1.69),(-4.257,1.842),(8.899,1.857),(9.341,1.572),
            (9.377,.108),(8.823,-.288),(3.086,-.288),(2.028,.051),
            (-2.986,-.066),(-4.71,.433)],1.61,"graphite")
    p.box((2.417,0,.691),(13.721,1.673,.272),"nylon",.082)
    p.box((6.01,0,-.274),(6.188,1.502,.224),"oxide",.087)
    p.box((-7.933,0,.511),(6.942,1.525,1.591),"nylon",.134)
    # Curved elastomer heel. A separate heel plate, two recessed fasteners and
    # chevron ribs remain visible when the butt is close to the camera.
    def pad(x, width, bottom, top):
        return [(x,y*width,bottom+z*(top-bottom)) for y,z in (
            (-1,.781),(-.934,.877),(-.736,.948),(-.493,.988),(0,1),
            (.493,.988),(.736,.948),(.934,.877),(1,.781),(.949,.177),
            (.891,.098),(.744,.041),(.462,.01),(0,0),(-.462,.01),
            (-.744,.041),(-.891,.098),(-.949,.177))]
    p.solid([pad(-11.746,.633,-1.074,1.361),pad(-11.695,.729,-1.192,1.457),
             pad(-11.573,.776,-1.232,1.498),pad(-11.126,.769,-1.177,1.504),
             pad(-10.902,.732,-.487,1.383)],"graphite",True)
    p.solid([pad(-11.816,.647,-1.081,1.393),pad(-11.767,.693,-1.145,1.446),
             pad(-11.681,.723,-1.146,1.461)],"nylon",True)
    for s in (-1,1):
        for i in range(13):
            z=-.829+i*.163
            edge=.522-.074*(z-.102)**2
            start=.198 if i in (0,1,2,10,11,12) else .043
            p.tube((-11.841,start*s,z),(-11.838,edge*s,z+.076),.039,
                   "basalt",10,bevel=.014)
        p.tube((-11.794,.564*s,-.638),(-11.794,.586*s,.992),.053,
               "rubber",16,bevel=.021)
    for z in (-.685,.98):
        p.tube((-11.807,0,z),(-11.854,0,z),.168,"black",20,bevel=.008)
        p.tube((-11.842,0,z),(-11.86,0,z),.112,"petrol",16,bevel=.005)
        p.box((-11.863,0,z),(.014,.156,.036),"black",.006)
    p.box((-4.563,0,.688),(.364,1.772,1.97),"oxide",.088)
    for s in (-1,1):
        p.side([(-10.537,.918),(-5.123,1.072),(-5.237,.188),
                (-10.807,-.094)],.067,"graphite",.779*s)
        for i in range(4):
            x=-10.677+i*1.632
            p.disc(x,.781*s,.822,.111,s)
        p.tube((-4.539,.715*s,.633),(-4.539,.936*s,.633),
               .401,"basalt",20,bevel=.047)
        p.disc(-4.539,.923*s,.633,.212,s)
        p.ribbon((-.604,.168),(1.463,.231),.179,.122,"oxide",s*.807)
        p.box((-.823,.825*s,.492),(1.273,.163,.194),"black",.04)
        p.disc(-2.573,s*.819,.335,.106,s)
        p.disc(8.879,s*.802,.113,.139,s)
        for i in range(12):
            x=3.951+i*.377
            p.box((x,s*.809,.216),(.195,.104,.622),"nylon",.043)
            p.box((x,s*.821,1.517),(.217,.067,.308),"oxide",.047)
    p.box((-.144,-.843,1.162),(2.876,.107,.702),"dark",.039)
    p.bind("j_bolt")
    p.box((-.22,-.872,1.175),(2.533,.09,.568),"basalt",.039)
    p.box((-.446,-1.002,1.173),(.438,.291,.205),"black",.045)
    p.box((.202,.86,1.157),(2.74,.117,.264),"black",.061)
    p.box((1.118,1.054,1.156),(.356,.396,.251),"oxide",.041)
    p.bind()
    # Split the upper carrying rail into two low ribs, leaving the iron
    # channel open all the way to the front post.
    for s in (-1,1):
        p.ribbon((.409,1.629),(1.079,2.461),.257,.254,"black",s*.684)
        p.ribbon((5.995,1.691),(5.687,2.442),.261,.254,"black",s*.684)
        p.box((3.419,s*.684,2.462),(4.998,.236,.241),"black",.061)
        for i in range(8):
            p.box((1.606+i*.536,s*.687,2.611),(.271,.239,.147),"basalt",.029)
    p.back_sight(-3.763,8.666,1.849,"bar",.15)
    p.magazine(5.762,heel-.493,"graphite","rubber","oxide",1.412)
    p.outlet(.494,.333)
    p.optic(-1.773,1.977,.831)
    p.skin(out,"bw_fmg9",.822,(-7.694,0,-.681),ratio=4)


if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (b23r, kap40, fmg9,):
        design(destination)
