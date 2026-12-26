"""Original long-gun artwork in IW4 hand-animation space. Run via Blender.

Forward is +X in this scene. The animation skeleton drives the moving
surfaces. The portrait represents the same mesh with standard iron sights.
"""
from pathlib import Path
import sys
from math import cos, sin, tau

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_sidearms import Equipment, FINISH  # noqa: E402

FINISH.update({
    "forest": ((0.054, 0.065, 0.038), 0.13, 0.69),
    "shadow": ((0.024, 0.028, 0.030), 0.22, 0.51),
    "slate": ((0.042, 0.046, 0.048), 0.34, 0.53),
    "mark": ((0.43, 0.4, 0.36), 0.16, 0.58),
    "ruby": ((1, 0.012, 0.004), 0.2, 0.3),
    "emitter": ((.019, .032, .046), .46, .22),
})


class Rifle(Equipment):
    optional = Equipment.optional | {"tag_sight_on"}
    visible = {"tag_sight_on"}

    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        if self.markers[-1][1] in self.visible | {"tag_red_dot"}:
            for i in range(base, len(self.density)):
                self.density[i] *= 3.8 if self.vertices[i][0] < 8 else 1.5
        elif all(v[0] < -4 for v in rows[0]):
            for i in range(base, len(self.density)):
                self.density[i] *= 0.42

    def hands(self, flash, brass, clip, socket, pivot, optic):
        self.parents = {"tag_xmags": "tag_clip"}
        for label, place in (
            ("tag_flash", flash), ("tag_brass", brass), ("tag_clip", clip),
            (socket, pivot), ("tag_xmags", (clip[0], 0, clip[2]-5)),
            ("tag_silencer", flash), ("tag_red_dot", optic), ("tag_sight_on", optic),
        ):
            self.socket(label, place)

    def shroud(self, left, right, z, radius, key="panel", end=None, n=24):
        self.tube((left, 0, z), (right, 0, z), radius, key, n, end, min(0.055, abs(right-left)/4))

    def band(self, x, z, y, span, sign=1):
        self.box((x, sign*y, z), (span, 0.06, 0.22), "dark", 0.023)
        self.box((x+0.094, sign*(y+0.034), z-0.037), (span-0.25, 0.038, 0.055), "blued", 0.014)

    def well(self, x, z, width, body, panel, tilt=0.1, swing=0.24, ribs=3, h=2.8):
        # The lower surface and its optional extension are children of the
        # action hand's magazine joint. Avoid z-fighting at the contour.
        self.bind("tag_clip")
        tip = x+tilt
        toe = tip+swing
        mid = z-h*0.49
        base = z-h
        w = width/2
        outline = [(x-w,z+0.33), (x+w,z+0.33), (tip+w,mid), (toe+w,base+0.16),
                   (toe-w,base-0.1), (tip-w,mid)]
        self.side(outline, 1.14, body)
        for side in (-1, 1):
            for i in range(ribs):
                k = -w+0.44+(width-0.88)*i/max(1, ribs-1)
                for a,b in [((x+k,z-0.14), (tip+k,mid)), ((tip+k,mid), (toe+k,base+0.32))]:
                    self.ribbon(a,b,0.241,0.044,panel,side*0.581)
                    self.ribbon((a[0]+0.065,a[1]),(b[0]+0.065,b[1]),0.034,0.03,body,side*0.605)
            self.ribbon((x-w+0.155,z),(tip-w+0.15,mid),0.072,0.05,panel,side*0.583)
            self.ribbon((tip-w+0.15,mid),(toe-w+0.15,base+0.14),0.072,0.05,panel,side*0.583)
        self.ribbon((toe-w-0.039,base-0.07),(toe+w+0.039,base+0.174),0.154,1.255,"shadow")
        self.bind("tag_xmags")
        self.side([(toe-w,base+0.012),(toe+w,base+0.211),(toe+w+0.343,base-1.436),
                   (toe-w+0.304,base-1.807)],1.178,body)
        self.ribbon((toe-w+0.239,base-1.729),(toe+w+0.42,base-1.347),0.319,1.275,"rubber")
        for a in range(3):
            self.ribbon((toe-w+0.11+a*0.071, base-0.34-a*0.4),
                        (toe+w+0.14+a*0.076, base-0.11-a*0.35), 0.068,1.223,panel)
        self.bind()

    def selector(self, x, z, w):
        for sign in (-1,1):
            self.disc(x,sign*w,z,0.244,sign)
            self.ribbon((x,z),(x-0.71,z-0.18),0.183,0.137,"blued",sign*(w+0.031))
            for i in range(4):
                self.box((x-0.624+0.097*i,sign*(w+0.107),z-0.147+i*0.021),
                         (0.023,0.042,0.119),"alloy")
            for i in range(2):
                self.box((x+0.473,sign*(w+0.013),z+0.23-0.36*i),
                         (0.136,0.026,0.092),"mark" if not i else "red",0.011)

    def quiet(self, x, z):
        self.bind("tag_silencer")
        for a,b,r,key in [(-0.88,0.17,0.628,"alloy"),(-0.11,4.873,0.749,"shadow"),
                          (4.791,5.08,0.733,"panel"),(4.99,5.19,0.561,"black")]:
            self.shroud(x+a,x+b,z,r,key)
        for i in range(7):
            a = x+0.11+i*0.131
            self.shroud(a,a+0.077,z,0.801,"rubber")
        self.shroud(x+4.3,x+4.48,z,0.771,"blued")
        self.bind()

    def ring(self, x, z, radius, cut, thickness, key, n=36):
        def loop(offset,r):
            return [(x+offset, cos(tau*i/n)*r, z+sin(tau*i/n)*r) for i in range(n)]
        self.solid([loop(-thickness,radius),loop(thickness,radius),
                    loop(thickness,cut),loop(-thickness,cut),loop(-thickness,radius)],
                   key, True, False)

    def closed_post(self, x, high, base, spread=0.68):
        self.box((x,0,base+0.15),(0.96,1.25,0.362),"alloy",0.12)
        for side in (-1,1):
            self.tube((x,0.456*side,base+0.154),(x,0.24*side,high-0.354),0.177,"shadow",10,0.115)
            self.disc(x,0.621*side,base+0.143,0.13,side)
        self.ring(x,high,spread,spread-0.103,0.169,"blued")
        self.tube((x,0,high-spread),(x,0,high),0.091,"black",12,0.062)
        self.tube((x-0.053,0,high-0.063),(x-0.078,0,high-0.063),0.053,"light",14)

    def reflex(self, x, base, high, *, tube=False):
        self.bind("tag_red_dot")
        self.box((x,0,base+0.137),(3.86,1.711,0.31),"shadow",0.078)
        mid = max((high+base-0.46)*0.5, base+0.317)
        self.box((x-0.093,0,mid),(2.876,1.599,max(0.27,high-base-0.905)),"panel",0.099)
        if tube:
            self.ring(x+0.767,high,1.031,0.865,0.401,"black")
            self.ring(x+0.369,high,1.002,0.905,0.049,"alloy")
        else:
            # Thin open reflex hood with an arched brow and a recessed rim.
            # Form the aperture as one shell so no end caps cross the sight.
            edge = [(1.076,-.896),(1.05,.458),(1.035,.584),(.979,.653),
                    (.758,.762),(.478,.841),(.216,.875),(0,.883)]
            path = edge + [(-y,z) for y,z in edge[-2::-1]]
            def lip(u, inset):
                return [(x+u, y*(1-inset),high+z*(1-inset)) for y,z in path]
            self.solid([lip(.248,.018),lip(.282,0),lip(.684,0),
                        lip(.705,.088),lip(.246,.102),lip(.248,.018)],
                       "black",True,False)
            self.solid([lip(.308,.097),lip(.388,.096),lip(.398,.112),
                        lip(.317,.116),lip(.308,.097)],"slate",True,False)
            # Tie both sides into the platform. Keep a clear sightline even
            # on a shallow rail and protect the emitter with two shoulders.
            for side in (-1,1):
                self.box((x+.48,.957*side,high-.829),(.564,.323,.34),"black",.084)
                self.box((x+.395,.827*side,high-.923),(.711,.339,.251),"slate",.046)
                self.tube((x+.098,.93*side,high-.779),(x+.19,.93*side,high-.779),
                          .081,"alloy",12,bevel=.014)
            self.box((x+.494,0,high-.872),(.625,2.035,.294),"shadow",.081)
            self.box((x-.068,0,high-.853),(1.44,.714,.358),"black",.117)
            self.box((x-.333,0,high-.654),(.188,.317,.045),"emitter",.011)
        for side in (-1,1):
            self.tube((x-0.84,side*0.798,base+0.264),(x-0.84,side*0.976,base+0.264),
                      0.186,"alloy",12,bevel=0.021)
            self.box((x-0.34,0.641*side,mid),(1.269,0.27,0.329),"black",0.043)
        for s in (-1,1):
            self.tube((x-1.534,s*0.586,mid),(x-1.626,s*0.586,mid),0.113,"alloy",14)
            self.tube((x-1.598,s*0.586,mid),(x-1.636,s*0.586,mid),0.069,"dark",8)
        self.box((x-1.54,0,mid),(0.081,0.731,min(0.43,high-base-0.49)),"rubber",0.048)
        self.box((x-1.589,0,mid),(0.037,0.602,0.333),"shadow",0.038)
        for y in (-0.145,0.145):
            self.box((x-1.617,y,mid),(0.024,0.16,0.03),"mark")
        self.box((x-1.617,0.145,mid),(0.024,0.03,0.16),"mark")
        self.dot = (x+.697, high)
        self.bind()


def classic(out):
    """G3 class silhouette, olive furniture and a hooded front post."""
    p = Rifle()
    p.hands((34.14,0,0.68),(3.1,-0.757,1.274),(6.485,0,-0.11),"j_bolt",
            (9.322,0,0.568),(4.065,0,3.705))
    p.grip(-1.06,0.023,key="forest")
    p.side([(-3.745,1.36),(4.156,1.29),(4.152,-0.29),(2.767,-0.337),
            (2.03,-0.073),(0.14,-0.05),(-0.74,-0.54),(-2.01,-0.459),(-3.745,0.036)],
           1.248,"shadow")
    p.box((4.04,0,0.259),(6.42,1.567,1.287),"alloy",0.146)
    p.box((6.043,0,-0.005),(4.046,1.635,1.74),"blued",0.082)
    p.well(6.16,-0.741,3.717,"machined","blued",ribs=4)
    for sign in (-1,1):
        p.box((6.149,sign*0.822,-0.23),(3.273,0.052,0.627),"panel",0.039)
        p.box((6.149,sign*0.856,-0.251),(2.427,0.017,0.285),"blued",0.012)
        for x in (-2.67,1.342,3.482):
            p.disc(x,sign*0.665,0.217,0.116,sign)
        p.box((2.55,sign*0.727,-0.181),(1.307,0.122,0.32),"blued",0.05)
    p.selector(-0.478,0.479,0.683)

    # Elongated pressed folds, finish breaks, cross pins and a raised spine.
    p.box((2.679,0,1.419),(14.938,1.746,1.309),"slate",0.175)
    p.shroud(-4.84,10.177,1.65,0.992,"blued")
    p.box((1.872,0,2.533),(13.359,0.755,0.308),"blued",0.075)
    for sign in (-1,1):
        y = 0.914*sign
        for x,span in ((-1.383,6.17),(5.493,6.855)):
            p.band(x,1.344,0.929,span,sign)
            p.box((x,y,1.053),(span,0.235,0.169),"blued",0.064)
            p.box((x,y,0.887),(span,0.163,0.063),"panel",0.026)
        for x in (-3.82,-0.93,6.816,8.314):
            p.box((x,0.743*sign,2.148),(0.305,0.278,0.584),"machined",0.075)
            p.box((x,0.8*sign,2.185),(0.18,0.19,0.098),"dark",0.018)
        p.disc(-3.085,y,0.853,0.145,sign)
        p.disc(8.828,y,1.63,0.14,sign)
    for x in (-4.681,-4.331,8.985,9.951):
        p.shroud(x,x+0.151,1.646,1.017,"alloy")
    for x in (-3.738,6.799):
        p.box((x,0,2.661),(0.362,1.004,0.097),"alloy",0.034)
    p.box((3.804,-0.93,1.958),(4.468,0.225,0.825),"dark",0.089)
    p.box((3.781,-1.037,1.956),(4.035,0.074,0.53),"machined",0.042)
    p.box((5.514,-1.081,1.942),(0.339,0.027,0.479),"alloy",0.02)

    # A gently tapered, flat-sided butt and dark rubber pad.
    p.side([(-17.415,1.452),(-9.31,1.94),(-8.66,2.302),(-4.781,2.445),
            (-4.501,0.721),(-6.224,0.633),(-8.042,-0.293),(-11.461,-0.921),
            (-16.946,-3.595),(-17.5,-3.603)],1.688,"forest")
    p.tube((-17.2,0,1.248),(-8.76,0,1.71),0.721,"forest",16,0.657,0.086)
    p.box((-5.302,0,1.295),(0.832,1.946,2.353),"shadow",0.17)
    p.box((-17.359,0,-0.834),(0.731,1.902,5.495),"rubber",0.21)
    for i in range(13):
        p.box((-17.689,0,-3.067+0.378*i),(0.172,1.607,0.125),"rubber",0.039)
    for sign in (-1,1):
        for x in (-5.53,-6.116):
            p.disc(x,sign*0.954,1.51,0.138,sign)
        p.box((-15.284,sign*0.871,-0.544),(0.695,0.072,2.128),"black",0.052)
        p.box((-15.257,sign*0.914,-0.574),(0.404,0.068,1.614),"olive",0.042)
        p.box((-12.78,sign*0.886,0.336),(2.721,0.04,0.507),"olive",0.02)

    # Fluted polymer shroud and left-side charging lever.
    p.shroud(9.46,27.529,1.206,0.574,"shadow")
    p.shroud(8.907,26.004,2.273,0.457,"alloy")
    p.shroud(9.236,25.699,2.525,0.279,"blued")
    p.box((17.552,0,0.536),(15.46,2.253,1.917),"forest",0.224)
    p.shroud(9.864,25.28,0.889,1.045,"forest")
    p.shroud(9.526,10.2,0.87,1.296,"shadow")
    p.shroud(24.993,25.486,0.948,1.125,"shadow")
    for sign in (-1,1):
        p.box((17.443,sign*0.968,1.389),(15.249,0.3,0.604),"forest",0.124)
        for x in (11.48,14.01,16.54,19.07,21.6,24.13):
            p.box((x,sign*1.117,1.432),(1.991,0.07,0.287),"dark",0.035)
            p.box((x+0.017,sign*1.135,1.311),(1.941,0.074,0.063),"olive",0.021)
        for i in range(17):
            p.box((12.12+i*0.721,sign*1.122,0.175),(0.158,0.081,0.941),"forest",0.068)
        p.disc(24.462,sign*1.145,0.264,0.14,sign)
    p.bind("j_bolt")
    p.tube((18.937,0.298,2.347),(19.273,1.65,2.5),0.194,"blued",14)
    p.box((19.376,1.625,2.559),(1.791,0.699,0.618),"black",0.124,0.137)
    for i in range(6):
        p.box((18.833+i*0.23,1.709,2.843),(0.076,0.484,0.076),"panel",0.022)
    p.bind()
    p.shroud(25.254,26.813,1.54,0.85,"alloy")
    p.shroud(26.5,32.277,1.31,0.434,"blued")
    for x in (27.054,27.236,31.546,31.868):
        p.shroud(x,x+0.122,1.31,0.5,"alloy")
    p.breech(31.971,34.138,0,1.31,0.59,0.244,"shadow",22)
    for i in range(6):
        a = i*tau/6
        p.tube((32.717,0.562*cos(a),1.31+0.562*sin(a)),
               (33.984,0.562*cos(a),1.31+0.562*sin(a)),0.057,"dark",8)
    p.quiet(34.15,1.31)
    # Keep the magazine in the animated palm while clearing the eye line
    # of the mounted idle and aim poses. Both exports use the same shape.
    p.vertices = [(x,y,z-min(0.63,max(0,(z+0.63)*0.328))) for x,y,z in p.vertices]
    # Catch highlights along the upper seam and rear locking plate.
    for sign in (-1,1):
        p.box((1.91,sign*0.326,2.061),(12.817,0.037,0.034),"alloy",0.008)
        p.box((-1.092,sign*0.216,2.063),(1.207,0.077,0.032),"panel",0.006)
    p.box((-0.861,0,2.085),(0.588,0.727,0.055),"blued",0.023)
    p.tube((-0.86,0,2.099),(-0.86,0,2.129),0.175,"alloy",18,bevel=0.009)
    p.box((-0.86,0,2.132),(0.047,0.266,0.015),"dark",0.006,0.386)
    p.bind("tag_sight_on")
    p.closed_post(26.18,3.187,1.694,0.706)
    rear, high = 0.59, 2.813
    p.box((rear+0.212,0,2.093),(2.03,1.32,0.237),"blued",0.087)
    p.box((rear+0.157,0,2.201),(1.282,0.997,0.225),"alloy",0.041)
    p.ring(rear,high,0.554,0.402,0.183,"blued")
    p.ring(rear-0.18,high,0.512,0.417,0.042,"machined")
    p.ring(rear-0.228,high,0.47,0.405,0.01,"black")
    for sign in (-1,1):
        p.disc(rear,sign*0.658,2.08,0.102,sign)
        p.tube((rear-0.218,0.469*sign,high),(rear-0.247,0.469*sign,high),0.033,"mark",12)
        for i in range(5):
            p.box((rear-0.624+0.078*i,sign*0.54,2.196),(0.035,0.171,0.028),"panel",0.008)
    p.bind()
    p.reflex(4.065,2.062,3.705)
    p.skin(out, "bw_g3", 0.791, (-11.176,0,-1.691), ratio=4)


if __name__ == "__main__":
    classic(Path(sys.argv[sys.argv.index("--")+1]))
