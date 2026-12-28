"""Original wing, fuselage and proprotors for the multiplayer gunship."""

from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strike_devices import Parts, PALETTE  # noqa: E402

# Approximate inch scale. Leave a clear arc for the chin camera.
PALETTE.update({
    "airframe": (0.199, 0.235, 0.25), "slate": (0.126, 0.156, 0.175),
    "shadow": (0.067, 0.079, 0.09), "belly": (0.284, 0.312, 0.322),
    "port": (0.059, 0.59, 0.238), "sky": (0.019, 0.064, 0.096),
    "rescue": (0.842, 0.43, 0.113),
})


def shell(p, sections, key, smooth=True):
    """Loft rounded rectangular stations along the flight axis."""
    shape = ((1, .49), (.88, .75), (.61, .93), (.22, 1),
             (-.22, 1), (-.61, .93), (-.88, .75), (-1, .49),
             (-1, -.56), (-.9, -.79), (-.68, -.94), (-.42, -1),
             (.42, -1), (.68, -.94), (.9, -.79), (1, -.56))
    p.solid([[(x, y + w*u, z + h*v) for u, v in shape] for x, y, z, w, h in sections],
            key, smooth)


def conduit(p, pts, size=1, key="shadow"):
    for a, b in zip(pts, pts[1:]):
        p.tube(a, b, size, key, 7)


def fuselage(p):
    # The taper underneath the vertical fins includes the closed cargo ramp.
    shell(p, [(-386, 0, 27, 8, 8), (-363, 0, 26, 22, 17), (-305, 0, 23, 33, 25),
              (-255, 0, 16, 40, 35), (-194, 0, 3, 48, 47),
              (-158, 0, -4, 51, 56), (139, 0, -4, 51, 56),
              (184, 0, -4, 50, 56), (214, 0, -5, 47, 53),
              (244, 0, -12, 42, 43), (271, 0, -21, 33, 29),
              (290, 0, -21, 24, 21)], "airframe")
    shell(p, [(275, 0, -20, 33, 29), (289, 0, -21, 27, 23),
              (300, 0, -22, 17, 15), (302, 0, -22, 8, 6)], "shadow")
    shell(p, [(-267, 0, 46, 13, 3), (-80, 0, 53, 26, 10), (91, 0, 54, 27, 10),
              (154, 0, 47, 19, 6)], "slate")
    shell(p, [(-199, 0, -42, 34, 3), (-150, 0, -53, 35, 10),
              (148, 0, -53, 35, 10), (241, 0, -45, 28, 8)], "belly")
    # The nose carries a chin fairing and two separately recessed windows.
    p.tube((246, 0, -43), (246, 0, -55), 17, "slate", 12, 14, 2)
    p.tube((247, -12, -58), (247, 12, -58), 13, "shadow", 16, bevel=2)
    for y, r in ((-5.3, 4.3), (4.8, 4.1)):
        p.tube((258,y,-58),(261,y,-58),r,"black",12,bevel=.55)
        p.tube((260,y,-58),(262,y,-58),r*.78,"sky",12)
    p.plate([(-160,-37,-59),(-248,-29,-20),(-248,29,-20),(-160,37,-59)],(0,0,-3),"slate")
    p.plate([(-169,-33,-56),(-245,-27,-22),(-245,27,-22),(-169,33,-56)],(0,0,-4.6),"airframe")
    p.box((-154,0,-62),(4,61,3),"shadow",.6)
    for y in (-24,-17,-10,10,17,24):
        p.box((-154,y,-63.5),(7,3,3),"alloy",.5)
    for x in (-121, -17, 106, 196):
        p.box((x,0,-63),(2,58,1.8),"slate")
    for x in (-129, 60, 178):
        p.plate([(x, -2,-59),(x+18,-2,-59),(x+4,-2,-77),(x-3,-2,-77)],
                (0,4,0),"slate")
    for s in (-1,1):
        # Dark canopy with three panes, a contrasting overhead skylight
        # and a downward pane on each side.
        panes = [
            [(224,2*s,51),(219,36*s,40),(263,33*s,1),(278,2*s,7)],
            [(214,40*s,40),(181,50*s,35),(182,52*s,2),(257,40*s,-2)],
            [(260,39*s,-3),(228,48*s,-5),(232,46*s,-26),(259,40*s,-25)],
            [(181,4*s,53),(180,27*s,47),(211,29*s,46),(219,4*s,50)],
        ]
        for q, corners in enumerate(panes):
            if q < 3:
                corners = [(x+6, y+1.6*s, z+3) for x,y,z in corners]
            p.plate(corners,(-4,-s*3,-4),"sky" if q in (0,3) else "glass")
            conduit(p, corners+corners[:1], 1.65, "shadow")
        conduit(p, [(201,51*s,39),(204,53*s,5)],1.25)
        conduit(p, [(272,22*s,6),(275,17*s,13),(282,8*s,10)],.82,"black")
        # Side pods, gear doors, cargo windows, formation lights.
        shell(p, [(-195,45*s,-29,6,5),(-165,54*s,-31,17,16),(-102,58*s,-37,24,22),
                  (31,59*s,-36,23,22),(93,55*s,-32,17,18),(123,48*s,-30,6,8)],"slate")
        p.box((-35,55*s,-56),(121,30,8),"shadow",2.3)
        p.box((-35,55*s,-58),(116,25,5.7),"airframe",1.3)
        p.box((-48,81*s,-36),(99,2.4,8),"airframe",.7)
        for x in (-135,-55,18,98,152):
            p.tube((x,49.5*s,12),(x,52.4*s,12),11.2,"shadow",14,bevel=1)
            p.tube((x,52*s,12),(x,52.9*s,12),8.4,"glass",14)
        # Hinged front door, rescue handle and handle guard.
        conduit(p,[(129,51.25*s,-35),(129,51.25*s,23),(170,51.25*s,23),
                   (170,51.25*s,-35),(129,51.25*s,-35)],.85,"slate")
        p.box((134,52*s,-4),(6.4,1.2,3.8),"shadow",.36)
        p.box((135,52.8*s,-4),(7.5,1.4,1.4),"rescue")
        p.box((81,51*s,-7),(30,1.3,3),"shadow")
        p.box((75,52*s,-7),(17,1.2,1.5),"tape")
        p.box((-127,74*s,-29),(26,4,3.3),"tape",.6)
        for x in range(-109,72,41):
            p.box((x,50.9*s,11.3),(1.2,1.2,28.8),"slate")
        for z in (-22,-15,-8):
            p.box((-136,50*s,z),(24,3,3),"shadow",.5)
        for x in (136,201):
            p.tube((x,s*31,-43),(x-6,s*66,-54),2.1,"shadow",9,1.2)
        p.tube((-139,58*s,-31),(-258,80*s,-35),1.2,"shadow",7,.52)
        p.tube((80,68*s,-28),(29,85*s,-27),1.5,"shadow",7,.57)
        # Recessed inspection covers, fuselage seams and step rails.
        p.box((46,s*51.5,12),(32,1.1,14),"slate",.25)
        for t in range(5):
            p.box((36+t*5,s*52.35,12),(2.7,1.3,9),"shadow",.18)
        for x in (-97, -21, 64):
            p.box((x,s*51,11.3),(1.2,1.2,28),"shadow")
            for h in (0,12,24):
                p.tube((x,s*51.5,h),(x,s*52.5,h),.76,"silver",7)
        conduit(p, [(129,43*s,-35),(136,54*s,-39),(165,54*s,-39),
                    (170,43*s,-35)],1.5,"shadow")
        # A low-profile stripe follows each fairing rather than the cabin.
        p.box((-22,82*s,-36),(99,2.4,6.1),"shadow",.45)
        for x in (-61,-12,16):
            p.box((x,83.5*s,-36),(8.2,1.1,3.8),"tape")
        p.box((-32,84*s,-37),(18,1,1.8),"rescue")
        p.plate([(-160,14*s,-61),(-143,14*s,-64),(-143,28*s,-64),(-160,28*s,-61)],
                (0,0,-1.7),"shadow")
    # Swivelling gun mount collar under the forward fuselage.
    p.tube((104,0,-59),(104,0,-68),26,"shadow",18,22,1.2)
    p.tube((104,0,-66),(104,0,-73),21,"slate",20,18,1)
    for y in (-10,10):
        p.box((104,y,-73),(25,7,10),"shadow",2.4)
    for x in (-106,10,212):
        p.tube((x,0,-61),(x,0,-65),6,"shadow",12,5)
        p.tube((x,0,-64),(x,0,-67),4.5,"red" if x==10 else "tape",10,2.8)
    # Forward refuelling probe with the stepped coupling.
    conduit(p,[(215,38,-30),(257,51,-35),(338,51,-35)],2.8,"slate")
    p.tube((330,51,-35),(341,51,-35),3.7,"alloy",12,4.2,1)
    p.tube((341,51,-35),(348,51,-35),4,"shadow",10,2)


def surfaces(p, s):
    # A short, thick, slightly swept main wing. The faceted lower surface
    # separates the flap line from the large leading-edge fairing.
    wing = [(-67,53),(-54,62),(-16,72),(34,71),(65,66),(74,59),
            (73,50),(56,44),(15,39),(-37,41),(-65,48)]
    p.solid([[(x,y*s,z)for x,z in wing] for y in (0,42)] +
            [[(x*.94-8,161*s,(z-50)*.8+50)for x,z in wing],
             [(x*.74-10,278*s,(z-50)*.7+47)for x,z in wing]], "airframe")
    p.plate([(-61,54*s,50),(-53,249*s,46),(-71,248*s,41),(-85,55*s,41)],
            (0,0,6),"slate")
    for a in range(3):
        y = 55+a*65
        p.plate([(-54+a*3,y*s,49),(-51+a*3,(y+62)*s,46),(-68+a*2,(y+62)*s,38),
                 (-73+a*2,y*s,39)],(0,0,4),"airframe")
        p.tube((-71,y*s,41),(-26,y*s,43),3.7,"shadow",10,6)
    p.plate([(48,50*s,44),(27,249*s,38),(33,249*s,38),(54,50*s,44)],(0,0,2),"slate")
    for y in (86,180,224):
        p.box((4, y*s,42),(54,2.4,8),"slate",.6)
    for y in (95,153,214):
        p.plate([(-23,(y-2)*s,39),(14,(y-2)*s,37),(14,y*s,37),(-23,y*s,39)],(0,0,2),"shadow")
        p.box((0,(y+4)*s,38),(11,6,3),"slate",.6)
    p.plate([(17,178*s,38),(11,178*s,38),(-8,206*s,38),(-2,206*s,38)],
            (0,0,2),"slate")
    p.plate([(-7,178*s,38),(-13,178*s,38),(4,206*s,38),(10,206*s,38)],
            (0,0,2),"slate")
    # Large horizontal tailplane with a short root and twin splayed fins.
    p.solid([[(x,y*s,z)for x,z in ((-384,24),(-336,32),(-296,30),(-288,25),(-300,19),(-372,17))]
             for y in (0,109)], "airframe")
    p.plate([(-381,26*s,21),(-380,109*s,21),(-360,109*s,19),(-360,26*s,19)],
            (0,0,3),"slate")
    fin = [(-337,104*s,-25),(-367,104*s,-22),(-391,113*s,116),(-386,113*s,128),
           (-351,113*s,129),(-314,108*s,62),(-305,105*s,23)]
    p.plate(fin, (0,s*8,0), "airframe")
    p.plate([(-375,117*s,32),(-390,122*s,117),(-378,122*s,117),(-361,117*s,32)],
            (0,1.3*s,0),"slate")
    p.box((-369,117*s,126),(35,9,5.1),"shadow",1.3)
    p.box((-370,117*s,130),(13,6.8,4.2),"light",1.1)
    p.plate([(-351,121*s,99),(-358,121*s,98),(-341,119*s,69),(-334,119*s,69)],
            (0,1.2*s,0),"shadow")
    p.plate([(-340,120*s,88),(-354,120*s,88),(-348,120*s,79),(-334,120*s,79)],
            (0,2*s,0),"slate")
    p.box((-311,110*s,28),(15,12,10),"shadow",2)
    p.box((-360,123*s,111),(31,2,7),"shadow",.3)
    p.box((-362,124*s,111),(18,1.7,3),"tape")


def pods(p, s):
    # Nacelles in powered lift. The upper transmission and the intake sit
    # ahead of the exhaust, which extends below and aft of the wing.
    y = s*279
    p.tube((-8,225*s,48),(-8,y,48),29,"slate",16,33,3)
    for extra, edge in ((-16,25),(0,41),(17,28)):
        p.tube((-8, (247+extra)*s,48),(-8,(251+extra)*s,48),edge,"shadow",16,bevel=.8)
    p.tube((-7,y,-21),(-7,y,92),32,"airframe",16,28,5)
    p.tube((-7,y,82),(-7,y,107),30,"slate",16,23,3)
    p.tube((-7,y,106),(-7,y,128),22,"shadow",16,11,2)
    p.tube((-7,y,121),(-7,y,143),10,"alloy",14,bevel=2)
    for h in (47,78,99,120):
        r = 30 if h in (47,78) else 25 if h==99 else 14
        p.tube((-7,y,h),(-7,y,h+3),r+1.6,"shadow",16,bevel=1)
    p.box((-45,y,21),(32,52,115),"slate",7)
    p.box((-45,y,75.2),(30,50,12),"shadow",3.9)
    p.box((-45,y,80.8),(21,42,4.2),"black",1)
    for d in (-17,-10,-3,4,11,18):
        p.box((-45,y+d,83),(26,1.9,1.8),"slate")
    p.tube((-46,y,3),(-53,y,-35),23,"shadow",14,20,2)
    p.tube((-53,y,-31),(-58,y,-62),21,"alloy",16,18.3,1.2)
    p.tube((-57,y,-55),(-59,y,-63),16.6,"dark",16)
    p.box((-37,y+26*s,38),(43,7,26),"airframe",2)
    for k in range(5):
        p.box((-53+k*6,y+30*s,39),(3.8,2,18),"shadow",.6)
    p.box((5,y+s*28,36),(25,10,9),"shadow",1.5)
    p.box((6,y+s*34,36),(19,5,6),"red" if s>0 else "port",1.2)
    p.box((-58,y+21*s,-9),(8,9,27),"shadow",1.6)
    p.tube((0,y,-11),(0,y,-26),25,"slate",16,14,2)
    p.tube((0,y,-24),(0,y,-30),13,"black",16,bevel=1)
    p.tube((0,y,-28),(0,y,-31),10,"dark",12)


def rotors(p, sign):
    y = sign*279
    p.motor((-7,y,142),2,sign)
    p.tube((-7,y,128),(-7,y,153),14,"shadow",16,18,3)
    p.tube((-7,y,148),(-7,y,167),18.3,"airframe",18,9,2.8)
    p.tube((-7,y,165),(-7,y,169),9.2,"airframe",14,5,1.4)
    for i in range(3):
        angle = (i/3 + .018*sign)*tau
        def at(r,side=0,z=0):
            return (-7+cos(angle)*r-sin(angle)*side*sign, y+sin(angle)*r+cos(angle)*side*sign, 142+z)
        p.tube(at(7),at(41),7,"alloy",12,5,1.1)
        p.tube(at(16),at(31),8.1,"shadow",10,7.6,1)
        p.tube(at(21,-4,-1),at(47,-9,0),2.6,"slate",9)
        p.tube(at(16,6,-4),at(37,6,0),1.5,"silver",8)
        # Twisted blade stations. Narrow yellow tips help track individual
        # blades against the sky even at modest client frame rates.
        def profile(r, w, center, lift, twist):
            return [at(r,center+w*f,lift+f*twist+h) for f,h in
                    [(-1,0),(-.78,.92),(.21,1.68),(.88,.9),(1,0),(.7,-.71),(-.7,-.56)]]
        a = profile(42,8,0,0,4.8)
        b = profile(212,9.3,-4.5,9,1.5)
        c = profile(219,8.6,-6.2,9.1,1.45)
        p.solid([profile(30,5,0,0,2),a,profile(56,15,0,1,7.4),
                 profile(102,16,2,3,5.3),profile(176,12,0,7,2.6),b],"shadow",True)
        p.solid([b,c],"tape")
        p.solid([c,profile(228.6,7.1,-8.8,10,1.35)],"shadow")
    p.fixed()


def aircraft(out):
    p = Parts()
    fuselage(p)
    for sign in (-1,1):
        surfaces(p, sign)
        pods(p, sign)
        rotors(p, sign)
    p.export(out,"bw_osprey",1024)


if __name__ == "__main__":
    aircraft(Path(sys.argv[sys.argv.index("--") + 1]))
