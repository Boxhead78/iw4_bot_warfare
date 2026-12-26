"""Original short, vented and heavy cylinder sidearms for the IW4 rig."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_pistols import Rifle, FINISH  # noqa: E402

FINISH.update({
    "burnished": ((.083, .089, .096), .663, .285),
    "blackened": ((.044, .044, .046), .431, .407),
    "walnut": ((.201, .068, .031), .196, .441),
    "grain": ((.11, .036, .015), .222, .497),
    "case": ((.201, .027, .014), .142, .593),
})


class Wheel(Rifle):
    """Swing-out carrier with an independent indexing drum and speedloader."""

    def __init__(self, tip, bore, slots, radius, case, length):
        super().__init__()
        self.tip = tip
        self.bore = bore
        self.holes = slots
        self.radius = radius
        self.case = case
        self.length = length
        for tag,pos in (
            ("tag_flash", (tip,0,bore)), ("tag_brass", (2,0,.98)),
            ("tag_clip", (2.76,0,-.79)), ("j_hammer", (-.47,0,1.13)),
            ("j_cylinder_rot", (4.2,0,-.43)), ("j_cylinder", (2,0,.99)),
            ("j_cylinder_ammo", (2,-3.15,.98)), ("j_speed_loader", (.98,-3.15,.98)),
        ):
            self.socket(tag,pos)
        self.parents = {"j_cylinder":"j_cylinder_rot"}
        self.view_only = {"j_cylinder_ammo","j_speed_loader"}

    def solid(self, rows, key, smooth=False, close=True):
        base=len(self.vertices)
        super().solid(rows,key,smooth,close)
        if rows[0][0][0] < 1:
            for i in range(base,len(self.vertices)):
                self.density[i]=max(3.21,self.density[i])

    def grip(self, depth, width, lean, base, face, hatch, cut=False):
        heel=-1.145-depth*lean
        self.side([(-1.981,1.419),(-.694,1.298),(.137,.186),(-.194,-.744),
                   (heel+.819,-depth+.718),(heel+.859,-depth+.399),(heel+.783,-depth+.148),
                   (heel+.617,-depth+.045),(heel+.355,-depth),(heel-.559,-depth+.019),
                   (heel-.839,-depth+.088),(heel-1.024,-depth+.263),
                   (heel-1.144,-depth+.507),(heel-1.126,-depth+.876),(-2.187,-.329),
                   (-2.141,.507)],width*1.721,base)
        self.ribbon((-2.126,-.341),(heel-.928,-depth+.418),.296,width*1.52,base)
        for s in (-1,1):
            self.side([(-2.069,.316),(-1.457,.473),(-.651,.034),(-.48,-.729),
                       (heel+.802,-depth+.467),(heel+.489,-depth+.195),
                       (heel-.773,-depth+.199),(heel-1.057,-depth+.518),(-2.198,-.51)],
                      .238,face,s*width*.879)
            for i in range(17):
                z=-.551-i*(depth-.981)/17
                x=-1.439+z*lean
                self.ribbon((x-.576,z+.137),(x+.564,z-.135),.036,.025,hatch,s*(width*.879+.123))
                if not cut:
                    self.ribbon((x-.498,z-.086),(x+.513,z+.098),.027,.023,hatch,s*(width*.879+.126))
            self.disc(-1.481,s*(width*.879+.117),-.402,.237,s,"brass" if not cut else "oil")
            self.disc(heel+.267,s*(width*.879+.131),-depth+.941,.176,s)
        if cut:
            for i in range(3):
                z=-1.192-.718*i
                self.box((-.462+z*lean,0,z),(.271,1.486*width,.344),face,.113)
            self.box((heel,0,-depth+.129),(1.739,1.997*width,.331),hatch,.112)

    def recoil_shield(self, rear, top, key, accent):
        # Horizontal slices include the rounded heel and the shoulders of
        # the hammer channel. Keep the notch clear all the way to the post.
        def layer(z, heel, breadth, bow):
            width = breadth * .5
            edge = rear - .044
            return [(heel+bow*x,width*y,z) for x,y in (
                (1,-1),(.653,-.963),(.351,-.843),(.109,-.619),(.011,-.312),
                (0,0),(.011,.312),(.109,.619),(.351,.843),(.653,.963),(1,1))]+[
                (edge-.122,width,z),(edge,width-.083,z),(edge,.077-width,z),
                (edge-.119,-width,z)]
        self.solid([layer(-.019,-1.89,1.083,.469),layer(.108,-2.131,1.254,.578),
                    layer(.392,-2.244,1.298,.632),layer(.661,-2.318,1.293,.674),
                    layer(.842,-2.282,1.271,.631),layer(1.115,-2.113,1.246,.578),
                    layer(1.569,-1.88,1.229,.617),layer(1.795,-1.712,1.182,.567),
                    layer(2.033,-1.144,1.091,.403),layer(top+.123,-.393,1.037,.205)],key,True)
        # Discrete ratchet cover, latch plate and the gap around the spur.
        self.shroud(rear-.379,rear-.141,1.023,self.radius*.896,key,n=32)
        self.shroud(rear-.184,rear-.117,1.023,self.radius*.908,accent,n=32)
        self.ribbon((-2.142,1.074),(-1.673,1.826),.028,.432,"deep")
        self.ribbon((-1.677,1.826),(-1.014,2.095),.071,.413,"deep")
        for s in (-1,1):
            self.ribbon((-2.131,.987),(-1.702,1.725),.074,.133,key,s*.269)
            self.ribbon((-1.706,1.727),(-1.067,2.029),.092,.133,key,s*.271)
            self.ribbon((-2.309,.329),(-2.358,.726),.081,.084,accent,s*.119)
        strap="burnished" if key=="burnished" else "blackened"
        self.tube((-2.289,0,.681),(-2.247,0,-.452),.282,strap,20,bevel=.049)
        for i in range(-2,3):
            y=i*.078
            back=-2.562+.044*abs(i*.75)
            self.tube((back,y,.513),(back+.021,y,-.372),.017,accent,10)
        self.bind("j_hammer")
        self.side([(-.457,1.079),(-1.103,1.973),(-1.519,2.094),(-1.944,2.077),
                   (-2.464,2.277),(-2.57,2.046),(-1.907,1.679),(-1.589,1.302),
                   (-1.038,1.077)],.307,accent)
        self.ribbon((-2.523,2.195),(-1.837,2.021),.202,.495,accent)
        for i in range(10):
            self.box((-2.568+.074*i,0,2.273-.018*i),(.038,.485,.081),"machined",.014)
        for s in (-1,1):
            self.disc(-1.668,s*.154,1.917,.115,s,"blackened")
            self.ribbon((-2.523,2.051),(-1.935,1.859),.058,.064,key,s*.191)
        self.bind()

    def frame(self, key, accent, lead, rounded=True):
        bottom=.99-self.radius-.086
        top=.99+self.radius+.088
        rear=2-self.length*.5
        front=2+self.length*.5
        self.recoil_shield(rear,top,key,accent)
        self.box((rear-.227,0,1.056),(.375,1.585,2.169),key,.149)
        self.box(((front-.318)*.5,0,top),(front+.419,1.019,.271),key,.087)
        self.box((front+.331,0,1.113),(.557,1.096,2.123),key,.093)
        self.side([(-1.443,.616),(rear-.042,.355),(rear+.139,bottom+.062),
                   (front+.162,bottom+.078),(front+.766,bottom+.526),
                   (front+1.106,bottom+.263),(front+.329,bottom-.316),
                   (1.666,bottom-.248),(.735,bottom-.031),(-.821,.026)],1.032,key)
        self.box((1.031,0,bottom-.191),(2.723,.977,.334),key,.087)
        for s in (-1,1):
            self.disc(-1.201,.593*s,.932,.149,s)
            self.disc(.231,.608*s,.407,.124,s)
            self.ribbon((-1.837,.809),(-.851,1.827),.104,.043,accent,s*.62)
        self.box((-.436,.696,1.212),(.894,.214,.492),accent,.069)
        self.disc(-.574,.787,1.201,.179,1)
        for i in range(4):
            self.box((-.261+i*.071,.826,1.214),(.027,.039,.334),key,.011)
        self.ribbon((.307,-.15),(.183,-.726),.187,.26,"machined")
        self.ribbon((.179,-.708),(.511,-1.029),.181,.27,"machined")
        self.ribbon((.517,-1.022),(.701,-1.068),.113,.268,"machined")
        outline=[(-.421,-.876),(.019,-1.313),(lead-.656,-1.325)]
        if rounded:
            outline+=[(lead-.224,-1.173),(lead,-.875),(lead-.073,-.5)]
        else:
            outline+=[(lead-.082,-1.304),(lead,-.96),(lead,-.573)]
        outline.append((lead-.265,bottom-.048))
        for a,b in zip(outline,outline[1:]):
            self.ribbon(a,b,.148,.499,key)

    def cylinder(self, key, accent):
        a,b = 2-self.length*.5,2+self.length*.5
        self.bind("j_cylinder_rot")
        self.ribbon((b+.526,-.302),(b+.176,.966),.381,.515,key)
        self.tube((b+.253,0,-.247),(b+.681,0,-.247),.162,accent,16)
        self.tube((b+.16,0,.986),(b+2.227,0,.986),.14,"blackened",18)
        for i in range(5):
            self.shroud(b+1.842+.083*i,b+1.878+.083*i,.986,.163,accent)
        self.bind("j_cylinder")
        r=self.radius
        mid=.99
        pitch=.588*r
        # Hollow horizontal flutes run between the cartridges.
        def section(x,k):
            points=[]
            for j in range(self.holes):
                for f,depth in [(-.5,.207),(-.384,.148),(-.297,.03),
                                (-.258,0),(-.129,0),(0,0),(.129,0),(.258,0),
                                (.297,.03),(.384,.148)]:
                    angle=tau*(j+f)/self.holes
                    radius=r*(1-depth*k)
                    points.append((x,-radius*sin(angle),mid+radius*cos(angle)))
            return points
        self.solid([section(a+.027,0),section(a+.486,0),section(a+.73,.68),
                    section(a+.877,1),section(b-.14,1),section(b-.1,.94)],key,True)
        self.shroud(a-.056,a+.127,mid,r,accent,n=36)
        self.shroud(a+.111,a+.153,mid,r+.007,"burnished",n=36)
        self.shroud(b-.109,b-.012,mid,r*.886,accent,n=36)
        self.shroud(a-.103,a+.097,mid,.188,"oil")
        for j in range(self.holes):
            angle=tau*j/self.holes
            y,z=-sin(angle),cos(angle)
            radius=self.case
            for sign,x in ((-1,a-.062),(1,b-.003)):
                self.tube((x-sign*.079,y*pitch,mid+z*pitch),
                          (x+sign*.012,y*pitch,mid+z*pitch),radius+.037,"dark",20)
            self.tube((a+.162,y*r,mid+z*r),(a+.477,y*r,mid+z*r),.068,"blackened",8)
        self.bind()

    def rounds(self, brass):
        r=self.case
        pitch=.588*self.radius
        self.bind("j_speed_loader")
        axis=-3.15
        h=.98
        self.tube((.084,axis,h),(1.222,axis,h),.362,"dark",16,bevel=.047)
        self.tube((.549,axis,h),(1.042,axis,h),self.radius*.741,"blackened",24)
        self.tube((.943,axis,h),(1.279,axis,h),self.radius*.936,"black",30)
        for i in range(4):
            x=.187+i*.073
            self.tube((x,axis,h),(x+.044,axis,h),.394,"machined",16)
        self.bind("j_cylinder_ammo")
        for j in range(self.holes):
            angle=tau*j/self.holes
            y=axis-pitch*sin(angle)
            z=h+pitch*cos(angle)
            self.tube((1.232,y,z),(2.53,y,z),r,"brass" if brass else "case",16)
            self.tube((1.202,y,z),(1.403,y,z),r+.019,"brass",16)
            self.tube((2.494,y,z),(2.689,y,z),r*.917,"walnut",14,bevel=.068)
            self.tube((1.19,y,z),(1.218,y,z),.083,"machined",12)
        self.bind()

    def notch(self, rear, front, low, width, blade, mark):
        a,b = (2.884+.00712*x for x in (rear,front))
        self.box((rear+.529,0,low), (1.987,1.103,.249),"graphite",.063)
        self.ribbon((rear+.078,low+.058),(rear+1.91,low-.161),.122,.702,"black",.0)
        self.tube((rear+.284,-.498,low+.129),(rear+.284,.498,low+.129),
                  .11,"burnished",20)
        self.disc(rear+.284,.489,low+.129,.091,1)
        for s in (-1,1):
            self.side([(rear-.104,low-.032),(rear-.031,a),(rear+.11,a),
                       (rear+.523,low+.029)],.536-width,"blackened",s*(.536+width)*.5)
            self.ribbon((rear-.043,a-.159),(rear-.03,a-.029),.025,.038,mark,s*(width+.037))
            self.box((rear-.044,s*(width+.062),a-.169),(.063,.172,.051),mark,.011)
        self.tube((rear-.102,0,low+.049),(rear-.204,0,low+.049),.083,"oxide",16)
        self.tube((rear-.201,0,low+.049),(rear-.233,0,low+.049),.067,"machined",16)
        self.box((rear-.236,0,low+.049),(.014,.099,.022),"black")
        for i in range(5):
            self.box((rear-.465+i*.162,0,low-.117),(.074,.908,.074),"oil",.016)
        for s in (-1,1):
            self.box((rear-.091,.376*s,low+.019),(.074,.227,.162),"graphite",.029)
            for i in range(3):
                self.box((rear-.119,.376*s,low-.012+.039*i),(.037,.187,.021),"oil")
        self.box((front+.019,0,low),(.956,.412,.154),"graphite",.043)
        self.side([(front-.333,low-.127),(front-.071,b),(front+.088,b),
                   (front+.541,low-.062)],.139,"deep")
        self.ribbon((front-.187,b-.181),(front-.062,b-.027),.047,.098,blade)

    def muzzle(self, ring, key):
        p,h = self.tip,self.bore
        self.breech(p-.289,p,0,h,ring,ring*.484,key,32)
        self.breech(p-.314,p-.045,0,h,ring*.496,ring*.388,"oil",28)


def python(out):
    """Vent rib, full-length lug, warm wood and blued metal."""
    p=Wheel(10.764,1.602,6,1.063,.237,2.351)
    p.grip(3.606,.704,.303,"walnut","walnut","grain")
    p.frame("burnished","blued",1.723)
    p.cylinder("burnished","oxide")
    p.rounds(True)
    p.shroud(3.508,10.631,p.bore,.547,"burnished",n=28)
    p.shroud(3.882,10.563,.854,.451,"blued",.432)
    p.side([(3.344,.936),(4.874,1.08),(5.093,.509),(4.317,.24),
            (3.844,-.252),(3.541,-.255),(3.421,.191)],.923,"burnished")
    p.box((7.212,0,1.207),(6.606,.901,.948),"burnished",.211)
    p.box((7.042,0,2.407),(6.943,.652,.193),"blued",.044)
    p.box((7.072,0,2.533),(6.799,.444,.076),"oil",.024)
    for i in range(6):
        x=3.967+1.23*i
        p.box((x,0,2.143),(.381,.653,.475),"burnished",.056)
    for s in (-1,1):
        p.ribbon((5.138,1.634),(9.726,1.661),.068,.011,"blued",s*.55)
        p.disc(3.889,s*.527,.604,.112,s)
    for i in range(45):
        p.box((4.117+i*.126,0,2.571),(.035,.394,.021),"graphite",.008)
    p.notch(-.326,9.948,2.477,.123,"red","mark")
    p.muzzle(.544,"machined")
    p.skin(out,"bw_python",.806,(-8.672,0,-1.092))


def mp412(out):
    """Square hinge block, dark synthetic grip and slab-sided shroud."""
    p=Wheel(9.643,1.677,6,1.104,.254,2.512)
    p.grip(3.819,.714,.237,"blackened","graphite","nylon",True)
    p.frame("petrol","oil",1.993,False)
    p.cylinder("graphite","oxide")
    p.rounds(True)
    p.side([(3.461,2.361),(8.929,2.412),(9.413,2.036),(9.455,.673),
            (8.976,.247),(5.213,.201),(4.572,-.026),(3.616,-.051)],
           1.272,"petrol")
    p.box((6.41,0,2.369),(5.737,1.056,.291),"graphite",.061)
    p.shroud(3.886,9.52,p.bore,.568,"oxide")
    p.shroud(5.301,9.322,.873,.441,"blackened")
    for s in (-1,1):
        p.side([(4.218,1.901),(8.693,1.93),(9.06,1.49),
                (5.099,1.47)],.043,"blackened",s*.653)
        for i in range(7):
            x=5.341+.471*i
            p.ribbon((x,.426),(x+.293,1.179),.127,.059,"oxide",s*.644)
        p.tube((3.963,s*.492,.324),(3.963,s*.741,.324),.368,"graphite",24,bevel=.049)
        p.disc(3.963,s*.734,.324,.204,s,"oil")
        p.disc(7.522,s*.637,2.193,.089,s)
    p.ribbon((-.87,1.828),(.05,2.181),.296,1.419,"nylon")
    for i in range(7):
        p.box((-.789+i*.106,0,2.043+i*.04),(.074,1.412,.104),"blackened",.023)
    p.notch(.035,8.897,2.461,.148,"light","light")
    p.muzzle(.546,"burnished")
    p.skin(out,"bw_mp412",.814,(-8.494,0,-1.003))


def executioner(out):
    """Five-shot cylinder and short, heavy barrel with stepped shoulders."""
    p=Wheel(7.339,1.736,5,1.217,.331,2.937)
    p.grip(3.822,.735,.296,"shadow","nylon","braid",True)
    p.frame("blackened","petrol",1.906,True)
    p.cylinder("blackened","burnished")
    p.rounds(False)
    p.side([(3.611,2.454),(6.681,2.462),(7.086,2.068),(7.021,.441),
            (6.589,.013),(4.953,.002),(4.284,-.319),(3.712,-.222)],
            1.347,"graphite")
    p.shroud(3.814,7.27,p.bore,.717,"blackened",n=28)
    p.shroud(4.151,6.998,.904,.572,"oxide",.454)
    p.box((4.256,0,2.428),(5.09,.951,.241),"blackened",.071)
    for s in (-1,1):
        p.ribbon((3.947,1.323),(6.757,1.297),.241,.074,"blackened",s*.664)
        for i in range(4):
            x=5.092+i*.474
            p.ribbon((x,.422),(x+.142,1.08),.237,.063,"nylon",s*.663)
        p.disc(4.537,s*.673,.462,.218,s,"graphite")
        p.disc(4.537,s*.716,.462,.128,s,"machined")
    p.notch(.071,6.593,2.507,.165,"amber","mark")
    p.muzzle(.642,"burnished")
    p.skin(out,"bw_executioner",.827,(-8.55,0,-1.025))


if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (python, mp412, executioner,):
        design(destination)
