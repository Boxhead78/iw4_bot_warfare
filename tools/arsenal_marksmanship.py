"""Long-range class artwork. Fit optics to the measured shoulder position."""
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_actions import Action, FINISH  # noqa: E402


FINISH.update({
    "granite": ((.076,.074,.065), .35, .458),
    "blasted": ((.044,.048,.052), .43, .481),
    "graphite": ((.029,.032,.036), .314, .492),
    "khaki": ((.169,.126,.083), .213, .557),
    "dune": ((.241,.183,.107), .154, .619),
    "bark": ((.09,.071,.047), .174, .593),
    "plum": ((.151,.054,.021), .153, .563),
    "sable": ((.059,.063,.045), .13, .629),
    "spruce": ((.029,.035,.027), .179, .627),
    "pearl": ((.412,.414,.376), .184, .396),
    "optical": ((.011,.023,.027), .79, .085),
    "tinted": ((.028,.018,.036), .754, .124),
})


class Marksman(Action):
    """Common sockets, independent actions and an adjustable scope assembly."""

    def __init__(self, track, tip, shell, inset, *, bolt=False):
        super().__init__()
        self.tip, self.shell, self.inset = tip, shell, inset
        self.track = track
        self.parents = {"tag_xmags": "tag_clip"}
        if track == "wa2000":
            self.axis, self.aim, self.feed = 2.33, 7.294, -6.4
            self.socket("tag_clip",(-6.40,0,2.01))
            self.socket("tag_brass",(-6.4,-.92,2.6))
            self.socket("j_reload",(9.12,0,1.44))
        elif track == "m14ebr":
            self.axis, self.aim, self.feed = 2.42, 5.243, 8
            self.socket("tag_clip",(8,0,.34))
            self.socket("tag_brass",(8.82,-.79,2.13))
            self.socket("j_reload",(8.8,-1.07,2.42))
        elif track == "barrett":
            self.axis, self.aim, self.feed = 2.36, 6.09, 4.21
            self.socket("tag_clip",(4.21,.02,1.52))
            self.socket("tag_brass",(4.99,-1.13,2.63))
            self.socket("j_bolt",(6.57,-1.09,2.32))
            self.socket("j_recoil",(23.96,0,2.36))
            self.parents.update(tag_flash="j_recoil", tag_silencer="j_recoil")
        elif track == "cheytac":
            self.axis, self.aim, self.feed = 1.836, 5.234, 4.624
            self.socket("tag_clip",(4.624,0,-.585))
            self.socket("tag_brass",(4.672,-.683,1.761))
        else:
            raise ValueError(track)
        if bolt:
            self.socket("j_bolt",(1.395,0,self.axis))
        self.socket("tag_flash",(tip,0,self.axis))
        self.socket("tag_silencer",(tip,0,self.axis))
        self.socket("tag_xmags",(self.feed,0,-3.04))

    def fixed_scope(self):
        """Short fixed-power tube, rubber eyecup and saddle on the stamped receiver."""
        h = self.aim
        eye = .193
        self.box((5.091,0,3.226),(9.511,1.116,.342),"blasted",.118)
        self.shroud(eye+.574,12.049,h,.709,"blued",n=42)
        self.shroud(eye+.24,eye+2.189,h,.918,"graphite",.756,44)
        self.ring(eye+.274,h,.96,.723,.264,"rubber",54)
        self.shroud(eye+.126,eye+.286,h,.751,"optical",n=52)
        self.ring(eye+.102,h,.803,.699,.045,"blued",56)
        # Recessed, flared eyepiece with a rolled edge.
        for j in range(5):
            x = eye-.138-.168*j
            self.ring(x,h,.941+.044*j,.812+.041*j,.102,"rubber",54)
        self.ring(eye-.874,h,1.156,.966,.128,"charcoal",52)
        for x in (eye+.514,eye+.803,eye+1.084,eye+1.369):
            self.shroud(x,x+.112,h,.936,"blasted",n=44)
        for x in (2.996,8.212):
            self.box((x,0,3.752),(1.389,1.252,.991),"blasted",.116)
            self.shroud(x-.472,x+.472,h,.968,"graphite",n=36)
            for s in (-1,1):
                self.box((x,s*.766,h-.103),(.983,.597,.199),"graphite",.037)
                self.tube((x,s*.902,h-.03),(x,s*.902,h+.213),.16,"oil",8,bevel=.026)
                self.box((x,s*.671,3.107),(1.329,.287,.66),"graphite",.091)
                self.disc(x,.824*s,3.162,.166,s,"oil")
        self.shroud(4.684,6.704,h,.866,"graphite",n=28)
        self.tube((5.657,0,h+.591),(5.657,0,h+1.349),.788,"blued",34,bevel=.046)
        self.tube((5.657,0,h+1.217),(5.657,0,h+1.649),.89,"graphite",36,bevel=.079)
        for j in range(20):
            x = 5.657+.887*cos(tau*j/20)
            y = .887*sin(tau*j/20)
            self.tube((x,y,h+1.232),(x,y,h+1.558),.087,"charcoal",9)
            if j%2==0:
                self.tube((x,y,h+1.099),(x,y,h+1.184),.022,"pearl",8)
        self.tube((5.659,-.615,h),(5.659,-1.322,h),.636,"blasted",28,bevel=.082)
        self.disc(5.658,-1.356,h,.316,-1,"oil")
        self.shroud(9.176,11.219,h,.741,"blasted",1.276,40)
        self.shroud(11.13,13.2,h,1.266,"graphite",n=44)
        self.shroud(13.167,13.267,h,1.173,"optical",n=42)
        self.ring(13.457,h,1.334,1.141,.387,"rubber",46)
        self.ring(13.831,h,1.386,1.166,.075,"charcoal",46)

    def scope(self, eye, end, base, size=1, *, hood=False, mount=None):
        h = self.aim
        jacket = mount or self.inset
        # The eyecup is in the foreground on the unscoped shoulder.
        r = 1.137 * size
        self.shroud(eye+.189,end-1.719,h,.793,"graphite",n=42)
        self.shroud(eye+.502,eye+3.696,h,r*.994,"charcoal",.799,36)
        self.shroud(eye+.053,eye+1.972,h,r,"blasted",n=48)
        self.ring(eye,h,r*1.059,r*.932,.275,"rubber",54)
        self.ring(eye-.183,h,r*.943,r*.86,.115,"blued",54)
        self.shroud(eye-.109,eye+.242,h,r*.879,"tinted" if hood else "optical",n=54)
        self.ring(eye-.142,h,r*.849,r*.817,.014,"black",54)
        for i,k in enumerate(("black",jacket,"charcoal")):
            x = eye+.439+.226*i
            self.shroud(x,x+.107,h,r*1.021,k,n=46)
        self.shroud(eye+1.095,eye+1.968,h,r*1.041,"rubber",n=44)
        for j in range(39):
            a = tau*j/39
            y,z = cos(a)*r*1.047, h+sin(a)*r*1.047
            self.tube((eye+1.137,y,z),(eye+1.901,y,z),.063,"charcoal",7)
        if hood:
            self.tube((eye+1.58,.78*r,h+.542*r),(eye+1.58,1.309*r,h+1.018*r),.145,"black",18)
            self.tube((eye+1.58,1.178*r,h+.899*r),(eye+1.58,1.411*r,h+1.123*r),.206,"blasted",16)
        # Separate clamping shoes and through-bolts on the rail.
        for x in (eye+4.433, eye+10.679):
            self.box((x,0,base),(1.682,1.58,.332),"charcoal",.067)
            self.box((x,0,(base+h-.517)/2),(1.203,1.183,h-base-.513),jacket,.105)
            self.shroud(x-.538,x+.538,h,1.049,jacket,n=36)
            for s in (-1,1):
                self.box((x,s*.99,h+.03),(1.122,.561,.244),jacket,.058)
                self.disc(x,.826*s,base,.179,s)
                for dx in (-.351,0,.351):
                    self.tube((x+dx,s*1.1,h+.094),(x+dx,s*1.1,h+.233),.124,"oil",8,bevel=.023)
        center = eye+7.318
        self.shroud(center-.927,center+.933,h,1.058,"blued",n=40)
        self.tube((center,0,h+.576),(center,0,h+1.449),.728,"charcoal",32,bevel=.05)
        self.tube((center,0,h+1.342),(center,0,h+1.884),.832,jacket,36,bevel=.064)
        self.tube((center,0,h+1.79),(center,0,h+1.932),.594,"black",34,bevel=.037)
        self.tube((center,-.642,h),(center,-1.84,h),.717,"charcoal",32,bevel=.051)
        self.tube((center,-1.389,h),(center,-1.973,h),.786,jacket,34,bevel=.058)
        self.tube((center,.583,h),(center,1.339,h),.659,"shadow",28,bevel=.063)
        self.disc(center,-1.969,h,.339,-1,"oil")
        for j in range(32):
            a=tau*j/32
            c,s=cos(a),sin(a)
            x,y = center+.835*c,.835*s
            self.tube((x,y,h+1.438),(x,y,h+1.827),.052,"graphite",7)
            self.tube((center+c*.792,-1.461,h+s*.792),(center+c*.792,-1.908,h+s*.792),.058,"blasted",7)
            x,y = center+c*.731,.731*s
            self.tube((x,y,h+(1.042 if j%4 else .951)),(x,y,h+1.31),.015,"pearl",7)
        # Recessed objective, metal lip, optional sunshade.
        start = eye+12.218
        bell = 1.47*size
        self.shroud(start,start+2.831,h,.814,"blasted",bell,40)
        self.shroud(start+2.7,end-.973,h,bell,"graphite",n=40)
        for i in range(4):
            x = start+2.849+i*.159
            self.shroud(x,x+.087,h,bell+.063,"blued",n=40)
        self.ring(end-.981,h,bell+.034,bell-.153,1.112,jacket if hood else "shadow",42)
        self.shroud(end-1.12,end-.995,h,bell-.141,"optical",n=44)
        self.ring(end+.076,h,bell+.096,bell-.179,.094,"black",46)

    def wrap_grip(self, x, z, color="rubber", *, shelf=False):
        points = [(-.817,.209),(.687,.263),(.721,-.29),(.473,-.912),(-.21,-3.552),
                  (-.156,-3.894),(-.378,-4.165),(-1.917,-4.052),(-2.044,-3.657),
                  (-1.104,-1.034),(-.934,-.614)]
        self.side([(x+a,z+b)for a,b in points],1.372,color)
        self.bow(x+.504,z,2.41)
        for s in (-1,1):
            self.side([(x-.791,z-.907),(x+.266,z-.843),(x-.44,z-3.579),(x-1.667,z-3.558)],
                      .095,"recess" if shelf else "black",.686*s)
            for i in range(10):
                dx, dz = x-.877-.081*i, z-1.203-.239*i
                self.ribbon((dx,dz),(dx+.98,dz+.107),.068,.045,color,.737*s)
            self.disc(x-.426,.708*s,z-.544,.113,s)
        if shelf:
            self.box((x-1.033,0,z-3.987),(3.001,2.642,.479),"plum",.178)
            self.box((x-1.055,0,z-4.178),(2.929,2.501,.267),"recess",.113)
        else:
            self.box((x-1.103,0,z-4.001),(1.872,1.48,.318),"shadow",.112)

    def brake(self, start, span=2.6, slots=3, *, broad=False):
        h = self.axis
        front = self.tip
        radius = .674 if not broad else .811
        self.shroud(start,front-span+.269,h,radius-.069,"blued",n=34)
        self.shroud(front-span-.355,front-span+.132,h,radius,"blasted",n=32)
        self.shroud(front-span,front-.303,h,radius*.739,"dark",n=30)
        for j in range(slots+1):
            x = front-span+.209+(span-.476)*j/slots
            self.box((x,0,h),(.292,1.91 if broad else 1.573,2*radius),"blasted",.069)
        for s in (-1,1):
            self.box((front-.501*span,0,h+(radius-.117)*s),(span,1.83 if broad else 1.542,.255),
                     "graphite",.061)
        self.breech(front-.477,front,0,h,radius-.01,.25 if broad else .202,"oil",30)
        self.quiet(front,h)

    def legs(self, x, z, *, direction=1, color="graphite"):
        self.box((x-.237,0,z+.225),(1.974,1.26,.594),"charcoal",.091)
        self.tube((x,-1.228,z),(x,1.228,z),.352,color,18)
        for s in (-1,1):
            self.disc(x,s*1.214,z,.238,s)
            y = s*1.079
            def span(a, b, r, key, end=None):
                self.tube((x+a*direction,y,z-a*.047),(x+b*direction,y,z-b*.047),r,key,14,end,.024)
            span(.108,4.981,.364,color,.302)
            span(4.743,7.823,.228,"blued")
            span(4.331,4.973,.367,"rubber")
            for j in range(6):
                a = 5.073+j*.319
                span(a,a+.114,.251,"graphite")
            span(7.429,7.918,.314,"black",.423)
            span(7.831,8.084,.438,"rubber")


    def turn_bolt(self, x, *, fluted=True):
        h = self.axis
        self.box((x+4.537,-.822,h),(4.136,.139,.904),"dark",.061)
        self.bind("j_bolt")
        self.shroud(x-1.282,x+1.489,h,.663,"graphite",n=28)
        self.shroud(x-1.343,x-.379,h,.602,"blued",n=26)
        self.box((x+4.517,-.883,h),(3.957,.164,.702),"machined",.049)
        self.tube((x+.187,-.386,h+.064),(x+.076,-1.298,h-.016),.329,"oil",20,.312)
        self.tube((x+.079,-1.266,h+.053),(x-.275,-2.433,h-1.589),.275,"blued",18,.216)
        y = -2.418
        self.tube((x-.172,y+.16,h-1.051),(x-.417,y-.193,h-1.979),.404,"black",26,.529,.069)
        self.tube((x-.409,y-.18,h-1.926),(x-.502,y-.278,h-2.214),.531,"graphite",24,.463,.051)
        for j in range(5 if fluted else 2):
            t = j*.148 if fluted else j*.675
            self.tube((x-.218-.249*t,y+.09-.38*t,h-1.237-t),
                      (x-.235-.249*t,y+.062-.38*t,h-1.309-t),
                      .458+t*.136,"blasted" if fluted else "rubber",18)
        self.bind()
        self.disc(x-1.137,-.898,h-.39,.222,-1)
        self.ribbon((x-1.128,h-.368),(x-.784,h+.412),.182,.243,"blued",-.938)
        self.box((x-.787,-.941,h+.421),(.498,.362,.246),"graphite",.084)
        self.box((x-.785,-1.131,h+.419),(.136,.028,.115),"red")

    def hinge(self, x, h):
        self.box((x,0,h),(.838,1.685,2.284),self.inset,.118)
        self.tube((x,.816,h-1.099),(x,.816,h+1.228),.272,"graphite",18)
        for dz in (-1.023,-.219,.672):
            self.tube((x,.816,h+dz),(x,.816,h+dz+.356),.316,self.shell,18)
        self.box((x,-.847,h),(.864,.228,.706),"blasted",.069)
        for off in (-.187,0,.187):
            self.box((x,-.957,h+off),(.591,.085,.075),"oil",.033)

    def cut_barrel(self, start, end):
        h = self.axis
        self.shroud(start-.679,start+.239,h,.716,"graphite",n=28)
        self.shroud(start,end,h,.636,"blasted",.564,32)
        for i in range(10):
            a = tau*i/10
            self.tube((start+.164,.625*cos(a),h+.625*sin(a)),(end-.438,.562*cos(a),h+.562*sin(a)),
                      .049,"charcoal",8)

    def pad(self, x, h, depth, width=1.896):
        self.box((x,0,h),(1.008,width,depth),self.inset,.126)
        self.box((x-.456,0,h),(.683,width+.174,depth+.172),"rubber",.166)
        for j in range(3):
            self.box((x+.019+j*.142,0,h),(.089,width+.123,depth+.049),"shadow",.035)
        for side in (-1, 1):
            for dz in (.299*depth,-.307*depth):
                self.disc(x+.317,side*.531*width,h+dz,.143,side)
        self.swivel(x+.694,h-.455*depth)

    def windows(self, a, b, z, w, n, slope=.03, height=.422):
        for s in (-1,1):
            for j in range(n):
                x = a+(b-a)*j/n
                k = (b-a)*.717/n
                self.ribbon((x,z),(x+k,z+slope),height,.096,"charcoal",s*w)
                self.ribbon((x+.071,z-.014),(x+k-.051,z+slope-.018),height*.536,.071,"dark",s*(w+.026))


def msr(out):
    p = Marksman("cheytac",36.918,"khaki","bark",bolt=True)
    # Suspended cheek riser and a triangulated folding shoulder piece.
    p.pad(-15.198,-.745,5.17)
    p.hinge(-3.431,1.064)
    p.stock([(-14.862,.844,1.634,.532),(-13.545,.833,1.804,.426),
             (-8.119,.764,1.692,.389),(-4.543,.786,1.718,.114),
             (-3.681,.819,1.799,.021)],"khaki")
    p.side([(-14.827,.774),(-13.431,.682),(-12.191,-1.291),(-11.723,-2.081),
            (-12.631,-2.574),(-14.819,-2.964)],1.566,"khaki")
    p.ribbon((-12.678,-2.031),(-4.037,.213),.749,1.273,"khaki")
    p.ribbon((-6.88,.689),(-4.381,-.329),.713,1.482,"bark")
    for x in (-12.912,-8.712):
        p.tube((x,0,1.51),(x,0,2.498),.291,"graphite",16)
    p.stock([(-13.986,.728,2.312,2.009),(-13.548,.951,2.789,1.939),
             (-7.764,.974,2.815,1.952),(-6.846,.763,2.354,1.999)],"shadow")
    p.stock([(-3.318,.795,1.971,.139),(-2.427,.865,2.187,-.215),
             (-1.115,.933,1.665,-.439),(1.631,1.049,1.282,-.374),
             (2.498,1.086,1.315,-.599),(6.834,1.075,1.283,-.676),
             (8.131,1.141,1.284,-.269),(9.231,1.046,1.414,-.19)],"khaki")
    p.wrap_grip(-.844,-.231)
    p.box((4.648,0,-.661),(4.661,1.846,.669),"bark",.099)
    p.well(4.626,-.859,3.717,"blasted","graphite",.039,.021,3,2.781)
    p.shroud(-.42,10.718,p.axis,.859,"granite",n=28)
    p.turn_bolt(.037)
    p.shroud(8.212,22.641,p.axis,1.216,"khaki",1.148,12)
    p.ladder(11.107,22.713,2.999,1.15)
    p.box((15.311,0,.548),(13.516,1.483,.576),"bark",.079)
    p.windows(9.294,18.447,2.063,1.124,7)
    p.windows(9.009,17.955,1.353,1.105,7)
    for s in (-1,1):
        p.ribbon((-12.647,-2.087),(-5.898,-.296),.194,.058,"bark",s*.644)
        p.ribbon((-13.754,.986),(-5.539,.933),.197,.038,"bark",s*.802)
        for x,z,w in ((-13.731,-1.964,.79),(-8.668,1.138,.781),(-4.306,.672,.803),
                      (1.826,.54,1.045),(7.242,.343,1.136),(8.604,1.731,1.158)):
            p.disc(x,s*w,z,.202,s,"graphite")
        p.box((20.122,s*1.164,p.axis),(4.596,.211,.956),"graphite",.057)
        for k in range(11):
            p.box((18.091+k*.406,s*1.345,p.axis),(.231,.24,1.063),"blasted",.037)
    p.cut_barrel(22.401,33.639)
    p.brake(33.061,3.121,3)
    p.legs(21.316,.064)
    p.scope(-4.627,13.811,3.267,1.018,hood=True,mount="bark")
    p.skin(out,"bw_msr",.902,(-9.885,0,-2.127),ratio=4)


def ballista(out):
    p = Marksman("cheytac",35.822,"dune","khaki",bolt=True)
    p.pad(-15.711,-.754,5.321)
    p.hinge(-4.356,.925)
    for z in (1.319,-1.84):
        p.shroud(-15.392,-12.734,z,.451,"graphite")
        for j in range(3):
            x=-14.724+j*.299
            p.shroud(x,x+.172,z,.493,"blasted")
    p.side([(-13.461,1.878),(-5.193,1.886),(-4.319,1.712),(-4.267,.128),
            (-5.783,-.288),(-7.771,-.372),(-11.124,-1.154),(-11.982,-2.419),
            (-13.722,-2.621),(-13.964,-1.738),(-13.82,.794)],1.743,"dune")
    p.ribbon((-12.886,-2.136),(-4.932,.067),.594,1.251,"khaki")
    p.stock([(-13.642,.873,2.243,1.651),(-12.381,.975,2.461,1.52),
             (-7.837,.978,2.452,1.593),(-6.334,.885,1.942,1.637)],"bark")
    p.tube((-12.291,0,-1.996),(-12.291,0,-3.551),.293,"oil",16)
    p.tube((-12.291,0,-3.413),(-12.291,0,-3.809),.45,"rubber",16,bevel=.097)
    p.side([(-4.108,1.719),(-2.062,1.802),(-1.628,1.196),(7.631,1.396),
            (10.681,1.235),(10.117,.114),(7.165,-.521),(6.824,-1.036),
            (2.513,-1.02),(1.842,-.263),(-2.138,-.239),(-2.942,-.004),(-3.99,.224)],
           2.043,"dune")
    p.wrap_grip(-.813,-.143,"bark")
    p.well(4.616,-.914,3.657,"graphite","blasted",.089,.084,2,2.849)
    p.box((4.662,0,-.923),(4.533,1.967,.376),"khaki",.071)
    p.shroud(-.551,8.666,p.axis,.873,"granite",n=28)
    p.turn_bolt(.034,fluted=False)
    p.stock([(7.329,1.097,2.66,-.398),(9.365,1.161,2.828,-.231),
             (14.792,1.099,2.859,-.077),(20.471,1.068,2.807,.141),
             (20.966,.979,2.674,.324)],"dune")
    p.ladder(10.075,20.894,2.769,1.317)
    p.windows(8.793,20.249,1.952,1.085,7,.2,.386)
    for s in (-1,1):
        p.ribbon((-11.891,.256),(-6.761,.487),1.196,.106,"khaki",s*.871)
        p.box((-9.31,.933*s,.666),(4.431,.044,.249),"graphite",.02)
        p.disc(-12.831,.892*s,-1.069,.382,s,"bark")
        p.disc(-12.831,.937*s,-1.069,.263,s,"blasted")
        p.ribbon((1.323,.649),(6.443,.613),.394,.077,"khaki",s*1.021)
        for x,z,w in ((-6.02,1.061,.879),(-3.241,.674,1.022),(1.381,.665,1.069),
                      (6.348,.628,1.078),(8.112,1.252,1.152),(19.873,1.202,1.084)):
            p.disc(x,s*w,z,.214,s,"graphite")
        p.box((15.178,1.094*s,.864),(10.72,.121,.996),"khaki",.047)
        for i in range(22):
            p.box((10.254+i*.462,1.226*s,.862),(.302,.281,1.097),"dune",.062)
    p.cut_barrel(20.746,32.294)
    p.brake(32.021,3.441,3,broad=True)
    p.legs(19.513,-.231,color="bark")
    p.scope(-4.144,14.517,3.008,1.053,mount="granite")
    p.skin(out,"bw_ballista",.904,(-9.798,0,-2.163),ratio=4)


def psg1(out):
    p = Marksman("m14ebr",37.871,"graphite","blasted")
    h = p.axis
    p.stock([(-15.329,.852,1.932,-3.276),(-14.97,.934,2.053,-3.267),
             (-10.107,.889,2.091,-2.433),(-7.651,.814,2.14,-1.232),
             (-5.553,.813,2.243,.17),(-2.828,.792,2.61,.835),
             (-2.174,.835,2.733,.656)],"graphite")
    p.pad(-15.714,-.654,5.17)
    for x in (-12.712,-7.414):
        p.tube((x,0,1.841),(x,0,2.688),.268,"blued",18)
    p.stock([(-14.3,.926,2.542,2.257),(-13.764,1.032,2.895,2.182),
             (-6.488,1.036,2.93,2.19),(-5.726,.924,2.552,2.229)],"rubber")
    p.shroud(-2.806,11.132,h,.824,"blasted",n=28)
    p.shroud(-2.819,-1.702,h,.926,"graphite")
    p.shroud(10.731,23.087,h,.822,"granite",.657)
    p.side([(-1.819,1.863),(10.962,2.188),(10.966,.433),(10.339,-.342),
            (5.616,-.451),(4.805,.257),(2.414,.263),(1.953,-.047),
            (-.562,-.215),(-1.736,.752)],1.586,"blasted")
    p.wrap_grip(-.247,-.012,"plum",shelf=True)
    p.box((4.038,0,.524),(3.442,1.611,.862),"graphite",.145)
    p.ribbon((1.638,-1.041),(2.544,.249),.296,.557,"black")
    p.box((7.935,0,-.196),(4.887,1.759,.519),"graphite",.118)
    p.well(8.017,-.281,3.713,"graphite","blasted",.029,.043,4,1.175)
    p.selector(1.448,.784,.813)
    p.stock([(10.633,.799,2.421,.706),(11.376,.929,2.557,.294),
             (17.668,.963,2.526,.39),(23.352,.825,2.613,.761),(23.774,.779,2.533,.846)],"graphite")
    p.shroud(10.379,22.422,h+.469,.367,"blasted",n=18)
    for s in (-1,1):
        p.ribbon((-13.534,-1.799),(-8.955,-1.133),.198,.054,"black",s*.831)
        p.disc(-10.662,.897*s,.244,.446,s,"shadow")
        p.disc(-10.662,.943*s,.244,.277,s,"granite")
        p.ribbon((2.179,1.489),(10.437,1.492),.267,.067,"graphite",s*.803)
        for x,z,w in ((-2.197,2.555,.869),(-.389,.727,.807),(4.954,1.022,.817),
                      (10.557,1.196,.824),(11.923,.888,.946),(21.71,1.506,.89)):
            p.disc(x,s*w,z,.176,s,"blued")
        for i in range(14):
            x = 12.137+i*.691
            p.ribbon((x,.823+.012*i),(x+.162,2.079),.273,.092,"charcoal",s*(.931-.0039*i))
            p.ribbon((x-.093,.821+.012*i),(x+.067,2.057),.065,.104,"blasted",s*(.942-.0039*i))
    p.box((8.112,-.749,h),(4.156,.22,.871),"black",.109)
    p.bind("j_reload")
    p.box((8.376,-.888,h),(3.553,.132,.583),"machined",.049)
    p.tube((14.079,.246,h+.574),(14.416,1.432,h+.599),.139,"oil",14)
    p.box((14.261,1.493,h+.598),(1.211,.419,.483),"shadow",.186)
    p.bind()
    p.shroud(22.651,36.926,h,.648,"blasted",.541,28)
    p.shroud(23.23,23.921,h,.891,"graphite")
    p.breech(36.643,p.tip,0,h,.558,.181,"blued",28)
    p.quiet(p.tip,h)
    p.box((4.555,0,3.133),(9.974,1.253,.373),"graphite",.069)
    p.fixed_scope()
    p.skin(out,"bw_psg1",.889,(-10.413,0,-2.124),ratio=4)


def rsass(out):
    p = Marksman("m14ebr",35.551,"khaki","bark")
    h = p.axis
    p.pad(-14.334,-.323,5.238)
    p.shroud(-14.131,-.612,1.809,.817,"graphite",n=28)
    p.shroud(-12.841,-3.617,1.83,.994,"khaki",n=22)
    p.side([(-13.979,1.757),(-3.29,1.497),(-3.471,-.136),(-5.911,-.464),
            (-9.701,-1.833),(-10.416,-1.554),(-11.267,-1.964),(-11.959,-2.693),
            (-13.994,-2.682)],1.715,"khaki")
    p.stock([(-12.267,.752,2.693,1.531),(-11.707,1.082,2.856,1.512),
             (-5.772,1.085,2.831,1.513),(-5.201,.984,2.647,1.537)],"dune")
    p.shroud(-3.629,-3.043,1.814,1.052,"bark")
    p.stock([(-1.356,.859,2.791,1.064),(.32,.865,3.007,.21),
             (4.356,.947,3.016,.214),(5.927,.971,3.019,-.642),
             (10.019,.972,2.979,-.441),(10.54,.859,2.977,1.212)],"khaki")
    p.side([(-.626,1.642),(2.941,1.632),(2.892,.073),(1.944,-.144),
            (-.948,-.182),(-1.512,.684)],1.719,"dune")
    p.wrap_grip(-.113,-.053,"bark")
    p.selector(1.002,.644,.893)
    p.ribbon((1.737,-1.211),(3.271,.228),.249,.493,"khaki")
    p.box((4.34,0,.326),(2.449,1.796,.454),"dune",.063)
    p.ribbon((5.596,-.571),(10.157,-.337),.367,2.117,"dune")
    p.well(8,-.374,3.692,"graphite","blasted",.151,.231,4,3.575)
    p.shroud(10.147,11.667,1.874,1.159,"bark",n=24)
    p.shroud(11.053,24.847,1.881,1.149,"khaki",n=10)
    p.ladder(11.721,26.048,3.045,1.171)
    p.windows(11.848,24.211,2.335,1.056,11,.106,.347)
    p.windows(11.767,23.876,1.529,1.092,11,-.021,.336)
    p.box((18.086,0,.638),(13.068,1.289,.356),"bark",.064)
    for s in (-1,1):
        p.box((-8.277,.898*s,.58),(5.427,.091,.558),"bark",.044)
        p.box((-8.276,.945*s,.554),(4.763,.071,.258),"graphite",.036)
        for x,z,w in ((-12.941,-1.498,.883),(-10.906,-.672,.889),(-5.172,.163,.892),
                      (.105,1.268,.894),(5.079,1.148,.955),(9.827,.949,.979)):
            p.disc(x,s*w,z,.21,s,"graphite")
        p.box((22.113,1.049*s,1.867),(4.16,.361,1.037),"bark",.112)
        for j in range(10):
            p.box((20.193+.421*j,1.232*s,1.873),(.249,.203,1.12),"khaki",.068)
        p.box((-1.214,.939*s,2.777),(.589,.912,.279),"graphite",.082)
    p.box((7.522,-.936,2.159),(4.338,.193,.812),"dark",.083)
    p.box((7.571,-1.203,1.518),(4.446,.214,.81),"bark",.067)
    p.bind("j_reload")
    p.box((7.596,-1.026,2.185),(3.816,.113,.561),"machined",.083)
    p.tube((8.23,-.869,2.223),(8.382,-1.664,2.139),.144,"oil",18)
    p.box((8.393,-1.635,2.137),(.644,.352,.354),"graphite",.098)
    p.bind()
    p.cut_barrel(24.691,32.589)
    p.brake(32.207,2.931,3)
    p.legs(22.895,.276)
    p.box((5.352,0,3.048),(12.357,1.188,.329),"khaki",.05)
    p.ladder(5.437,12.246,3.158,1.179)
    p.scope(.223,17.859,3.366,.959,hood=True,mount="khaki")
    p.skin(out,"bw_rsass",.929,(-9.721,0,-2.097),ratio=4)

if __name__ == "__main__":
    destination = Path(sys.argv[sys.argv.index("--")+1])
    for design in (msr, ballista, psg1, rsass,):
        design(destination)
