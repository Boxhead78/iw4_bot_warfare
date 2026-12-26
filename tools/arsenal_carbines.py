"""Game artwork for the compact polymer carbine and its squad variant."""
from pathlib import Path
import sys
from math import cos, sin, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_longarms import Rifle, FINISH  # noqa: E402

FINISH.update({
    "basalt": ((0.039, 0.043, 0.044), 0.105, 0.645),
    "pebble": ((0.066, 0.071, 0.072), 0.122, 0.725),
    "smoked": ((0.044, 0.038, 0.025), 0.152, 0.464),
    "rim": ((0.091, 0.09, 0.071), 0.171, 0.386),
})


def shell(p):
    p.grip(-0.927, 0.144, key="basalt")
    p.side([(-3.137, 1.337), (7.564, 1.38), (6.914, 0.69),
            (2.828, -0.024), (1.869, -0.081), (-0.31, 0.018),
            (-1.396, -0.148), (-2.772, 0.315)], 1.335, "basalt")
    p.box((2.434, 0, 1.749), (11.24, 1.687, 1.5), "basalt", 0.128)
    p.box((4.111, 0, 2.635), (14.773, 1.778, 0.994), "pebble", 0.212)
    p.box((4.289, 0, 3.072), (14.179, 1.08, 0.19), "black", 0.091)
    # Molded shoulders, a recessed ejection panel and selector lettering.
    for sign in (-1, 1):
        p.ribbon((-2.461, 1.904), (8.52, 1.943), 0.197, 0.183, "pebble", sign*0.861)
        p.ribbon((-2.442, 1.775), (8.48, 1.809), 0.045, 0.133, "black", sign*0.858)
        p.ribbon((1.325, 0.778), (7.424, 0.808), 0.529, 0.143, "pebble", sign*0.76)
        p.ribbon((1.17, 0.488), (7.304, 0.522), 0.074, 0.136, "rubber", sign*0.746)
        for x, z, y, r in ((-2.013, 1.387, 0.847, 0.169), (1.949, 0.749, 0.834, 0.116),
                           (7.138, 1.221, 0.848, 0.169), (8.962, 2.565, 0.887, 0.157)):
            p.disc(x, sign*y, z, r, sign)
        for i in range(3):
            p.ribbon((-1.352+i*0.105, 0.823), (-1.461+i*0.105, 1.005),
                     0.042, 0.037, "red", sign*0.689)
        p.box((1.518, sign*0.858, 1.441), (1.611, 0.045, 0.401), "black", 0.032)
        for j in range(17):
            p.box((0.79+0.091*j, sign*0.885, 1.478), (0.026, 0.015, 0.081+(j%3)*0.061), "mark")
    p.selector(-0.412, 0.476, 0.684)
    p.box((4.871, -0.885, 2.554), (4.031, 0.132, 0.659), "dark", 0.084)
    p.box((4.871, -0.941, 2.55), (3.566, 0.056, 0.492), "blued", 0.04)
    p.box((4.865, -0.968, 2.391), (3.341, 0.031, 0.052), "machined", 0.012)
    p.box((3.225, -0.978, 2.567), (0.225, 0.104, 0.401), "alloy", 0.037)
    p.box((1.897, -0.93, 2.55), (0.869, 0.489, 0.825), "basalt", 0.146, -0.31)
    p.box((4.64, 0.874, 2.564), (4.119, 0.083, 0.559), "basalt", 0.041)
    for i in range(4):
        p.ribbon((3.041+i*0.139, 2.389), (2.924+i*0.139, 2.676), 0.079, 0.029, "pebble", 0.92)
    p.box((4.52, 0, 0.488), (3.938, 1.71, 2.136), "pebble", 0.158)
    p.box((4.517, 0, -0.445), (4.16, 1.844, 0.366), "basalt", 0.07)
    for s in (-1, 1):
        p.box((4.576, 0.876*s, 0.43), (3.183, 0.058, 0.728), "basalt", 0.044)
        p.box((4.56, 0.91*s, 0.431), (2.612, 0.017, 0.42), "panel", 0.013)
    # Folding open frame. A clear cutout runs between the two rails.
    p.box((-3.347, 0, 1.911), (1.986, 1.889, 2.223), "basalt", 0.243)
    p.tube((-3.748, -0.809, 0.686), (-3.748, -0.809, 2.884), 0.302, "panel", 16, bevel=0.057)
    p.tube((-3.748, -0.809, 0.907), (-3.748, -0.809, 2.307), 0.339, "basalt", 16)
    p.box((-3.492, 0.954, 1.833), (0.841, 0.269, 0.721), "shadow", 0.085)
    for i in range(5):
        p.box((-3.752+i*0.135, 1.095, 1.833), (0.058, 0.067, 0.57), "panel", 0.023)
    p.ribbon((-3.728, 2.266), (-14.049, 1.948), 1.284, 1.563, "basalt")
    p.ribbon((-4.351, 2.843), (-13.937, 2.524), 0.313, 1.237, "rubber")
    p.ribbon((-3.831, 1.114), (-13.995, -1.754), 0.823, 1.227, "basalt")
    p.box((-14.126, 0, 0.041), (1.542, 1.581, 5.302), "basalt", 0.224, -0.073)
    p.box((-14.988, 0, 0.091), (0.671, 1.663, 5.303), "rubber", 0.21, -0.073)
    p.ribbon((-4.181, 2.117), (-5.672, 0.768), 0.885, 1.117, "basalt")
    for s in (-1, 1):
        p.ribbon((-4.53, 2.057), (-12.867, 1.798), 0.354, 0.04, "black", s*0.781)
        p.ribbon((-12.111, 1.627), (-13.947, 0.755), 0.582, 0.06, "pebble", s*0.735)
        p.ribbon((-13.969, 1.39), (-14.161, -0.752), 0.344, 0.061, "black", s*0.781)
        p.disc(-5.058, s*0.784, 2.08, 0.115, s)
        p.disc(-14.3, s*0.794, -1.78, 0.123, s)
    p.bind("j_reload")
    p.shroud(1.863, 7.728, 3.211, 0.17, "alloy")
    p.box((6.277, 0.036, 3.275), (2.99, 0.478, 0.375), "black", 0.113)
    for j in range(6):
        p.box((6.361+j*0.228, 0, 3.389), (0.114, 0.519, 0.176), "basalt", 0.049)
    p.bind()


def bridge(p, x, end, bed, high, label="basalt"):
    # The lower channel stays open beneath the rail when a sight is attached.
    rear = x+1.317
    fore = end-0.8
    for anchor, delta in ((rear, -0.624), (fore, 0.921)):
        p.ribbon((anchor+delta, bed-0.472), (anchor, high-0.291), 0.792, 1.271, label)
        for side in (-1, 1):
            p.disc(anchor, side*0.661, high-0.427, 0.116, side)
            p.box((anchor+delta*0.58, side*0.683, bed+0.123), (0.719, 0.127, 0.566),
                  "basalt", 0.067, 0.416 if delta < 0 else -0.51)
            p.screw(anchor+delta*0.58, side*0.772, bed+0.123, 0.13, side)
    p.box(((x+end)/2, 0, high-0.275), (end-x, 1.107, 0.531), label, 0.084)
    p.ladder((x+end)/2, end-x-0.193, high-0.12, 1.238)
    for side in (-1, 1):
        p.box(((x+end)/2, 0.542*side, high-0.254), (end-x-0.405, 0.075, 0.139), "shadow", 0.024)


def guard(p, start, end, slots, height):
    p.box(((start+end)/2, 0, height-0.17), (end-start, 2.096, 2.34), "basalt", 0.33)
    p.box(((start+end)/2, 0, height+0.794), (end-start-0.423, 1.357, 1.168), "basalt", 0.194)
    p.box(((start+end)/2, 0, height-1.312), (end-start-0.192, 1.407, 0.341), "black", 0.1)
    for i in range(14):
        a = start+0.733+(end-start-1.469)*i/13
        p.box((a, 0, height-1.549), (0.263, 1.596, 0.185), "panel", 0.041)
    for s in (-1, 1):
        mid = (start+end)/2
        p.box((mid, s*1.019, height-0.429), (end-start-0.219, 0.145, 0.999), "pebble", 0.084)
        p.box((mid, s*1.054, height-0.51), (end-start-0.41, 0.121, 0.389), "basalt", 0.067)
        for k in range(slots):
            x = start+1.647+k*(end-start-3.1)/max(1,slots-1)
            p.tube((x, s*1.002, height+0.486), (x, s*1.084, height+0.486), 0.385, "pebble", 22, bevel=0.034)
            p.tube((x, s*1.069, height+0.486), (x, s*1.115, height+0.486), 0.314, "dark", 22, bevel=0.031)
        for x in (start+0.741, end-0.803):
            p.tube((x, 1.097*s, height-0.484), (x, 1.152*s, height-0.484), 0.245, "panel", 16)
            p.screw(x, 1.15*s, height-0.484, 0.154, s)
        for i in range(7):
            x = start+1.031+(end-start-2.02)*i/6
            p.box((x, s*0.677, height+1.101), (0.524, 0.038, 0.171), "shadow", 0.033)
            p.box((x, s*0.705, height+1.163), (0.364, 0.026, 0.027), "black", 0.009)
        p.box((start+0.593, s*1.071, height+0.407), (0.711, 0.108, 0.864), "black", 0.074)
        p.disc(start+0.6, s*1.122, height+0.407, 0.246, s)


def aperture(p, rear, front, foot, high, tip):
    p.bind("tag_sight_on")
    p.box((front, 0, foot), (0.966, 1.277, 0.307), "shadow", 0.062)
    for side in (-1, 1):
        p.ribbon((front, foot+0.091), (front+0.1, tip+0.56), 0.439, 0.143,
                 "black", side*0.526)
        p.tube((front, side*0.291, foot+0.092), (front, side*0.547, foot+0.57), 0.121, "alloy", 8)
        p.screw(front, side*0.605, foot+0.482, 0.14, side)
    p.tube((front, 0, foot), (front, 0, tip), 0.145, "black", 10, 0.061)
    p.tube((front-0.065, 0, tip-0.065), (front-0.094, 0, tip-0.065), 0.047, "light", 12)
    p.box((rear+0.097, 0, foot), (1.907, 1.734, 0.355), "shadow", 0.081)
    p.box((rear, 0, foot+0.123), (1.487, 1.433, 0.371), "basalt", 0.083)
    p.tube((rear, -0.913, foot+0.313), (rear, 0.917, foot+0.313), 0.15, "alloy", 20, bevel=0.022)
    p.ring(rear, high, 0.533, 0.391, 0.119, "blued")
    p.ring(rear-0.108, high, 0.497, 0.406, 0.032, "alloy")
    for side in (-1, 1):
        p.box((rear+0.082, 0.715*side, high-0.038), (0.632, 0.167, 1.373), "basalt", 0.057)
        p.box((rear+0.283, 0.726*side, high-0.298), (0.569, 0.207, 0.869), "pebble", 0.039, -0.274)
        p.disc(rear, 0.867*side, high-0.423, 0.209, side)
        p.tube((rear-0.211, 0.726*side, high), (rear-0.276, 0.726*side, high), 0.041, "light", 12)
        p.box((rear-0.281, 0.724*side, high-0.247), (0.031, 0.041, 0.247), "panel")
    for i in range(-4, 5):
        h = 0.103 if i == 0 else 0.057
        p.box((rear-0.752, i*0.107, foot+0.171), (0.022, 0.019, h), "mark")
    p.bind()


def compact(out):
    p = Rifle()
    p.hands((20.58, 0, 1.835), (4.651, -0.94, 2.632), (4.294, -0.008, 1.285),
            "j_reload", (-1.531, 0, 3.215), (5.972, 0, 5.126))
    shell(p)
    p.well(4.421, -0.382, 3.377, "smoked", "rim", 0.263, 0.707, ribs=5, h=4.411)
    guard(p, 7.588, 16.769, 2, 1.896)
    bridge(p, -0.047, 11.93, 3.029, 4.152)
    p.shroud(15.592, 18.837, 1.835, 0.502, "panel")
    p.shroud(16.395, 17.45, 1.835, 0.734, "shadow")
    p.shroud(17.516, 18.204, 1.835, 0.662, "panel")
    p.shroud(18.159, 18.597, 1.835, 0.493, "machined")
    p.breech(18.532, 20.605, 0, 1.835, 0.587, 0.337, "black")
    for i in range(7):
        a = tau*i/7
        p.tube((19.14, 0.539*cos(a), 1.835+0.539*sin(a)),
               (20.55, 0.542*cos(a), 1.835+0.542*sin(a)), 0.074, "dark", 8)
    p.quiet(20.497, 1.835)
    aperture(p, 0.961, 11.233, 4.313, 5.076, 5.109)
    p.reflex(5.972, 4.159, 5.128)
    p.skin(out, "bw_g36c", 0.823, (-10.986, 0, -1.594), ratio=4)


if __name__ == "__main__":
    compact(Path(sys.argv[sys.argv.index("--")+1]))
