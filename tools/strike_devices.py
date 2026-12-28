"""Original field equipment meshes. Run with the headless Blender build."""

import json
from math import cos, sin, tau
import sys
import struct
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strike_geometry import bake, geometry, save  # noqa: E402

# Reflectance in linear RGB. Paint and metals receive separate surface wear.
PALETTE = {
    "olive": (0.157, 0.166, 0.102), "panel": (0.112, 0.126, 0.101), "sand": (0.39, 0.329, 0.211),
    "black": (0.035, 0.039, 0.041), "rubber": (0.018, 0.019, 0.022), "alloy": (0.182, 0.199, 0.201),
    "silver": (0.51, 0.52, 0.494), "brass": (0.484, 0.335, 0.123), "tape": (0.49, 0.459, 0.348),
    "amber": (0.98, 0.52, 0.028), "red": (0.69, 0.027, 0.011), "glass": (0.015, 0.054, 0.074),
    "optic": (0.035, 0.224, 0.276), "light": (0.67, 0.95, 0.83), "blue": (0.042, 0.066, 0.083),
    "dark": (0.009, 0.009, 0.010), "ceramic": (0.587, 0.569, 0.497),
}


def paint(key):
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    tree = mat.node_tree
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 110
    grain.inputs["Detail"].default_value = 4
    grain.inputs["Roughness"].default_value = 0.66
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tint = PALETTE[key]
    for i, factor in enumerate((0.58, 1.20)):
        stop = ramp.color_ramp.elements[i]
        stop.position = 0.28 + i * 0.44
        stop.color = (*(min(c * factor, 1.0) for c in tint), 1.0)
    tree.links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mat


class Parts:
    def __init__(self):
        self.vertices, self.faces, self.names, self.smooth = [], [], [], []
        self.bodies = []

    def motor(self, center, axis, speed=1):
        self.bodies.append((len(self.vertices), center, axis, speed))

    def fixed(self):
        self.bodies.append((len(self.vertices), None, None, 0))

    def rig(self, out, name):
        if not self.bodies:
            return [], []
        nodes = [dict(name="tag_origin", translation=[0, 0, 0],
                      rotation=[-2**-0.5, 0, 0, 2**-0.5], children=[])]
        bones = [0] * len(self.vertices)
        rotation = [(0, 0)]
        for i, (start, pos, axis, speed) in enumerate(self.bodies):
            if pos is None:
                continue
            end = self.bodies[i+1][0] if i+1 < len(self.bodies) else len(self.vertices)
            slot = len(nodes)
            bones[start:end] = [slot] * (end-start)
            nodes[0]["children"].append(slot)
            x, y, z = pos
            nodes.append(dict(name=f"tag_motor_{slot}", translation=[x, z, -y]))
            rotation.append((axis, speed))
        clips = {"spin": (8, 92, 1)} if name in ("bw_dragon", "bw_scout") else {
            "drive": (10, 88, 1), "reverse": (12, 72, -1), "stop": (2, 20, 0)}
        if name == "bw_osprey":
            clips = {"spin": (14, 89, 1)}
        for clip, (frames, fps, direction) in clips.items():
            track = bytearray(struct.pack("<HHHBBH", 18, frames, len(nodes), 1, 0, fps))
            track.extend(bytes(2 * ((len(nodes) + 7) // 8)))
            for node in nodes:
                track.extend(node["name"].encode("ascii") + b"\0")
            for node, (axis, sign) in zip(nodes, rotation):
                if not sign or not direction:
                    track.extend(struct.pack("<H", 0))
                else:
                    track.extend(struct.pack("<H", frames + 1))
                    for f in range(frames+1):
                        angle = tau * f / (2 * frames)
                        q = [0, 0, 0]
                        q[axis] = round(sin(angle) * 32767) * (-1 if cos(angle) < 0 else 1) * direction * sign
                        track.extend(struct.pack("<3h", *q))
                x, z, ny = node["translation"]
                track.extend(struct.pack("<H3f", 1, x, -ny, z))
            track.extend(b"\0")
            save(out / "raw" / "xanim" / f"{name}_{clip}", track)
        return nodes, bones

    def solid(self, rows, key, smooth=False, close=True):
        start = len(self.vertices)
        n = len(rows[0])
        for ring in rows:
            self.vertices.extend(ring)
        if close:
            self.face(tuple(range(start+n-1, start-1, -1)), key, False)
            self.face(tuple(range(len(self.vertices)-n, len(self.vertices))), key, False)
        for k in range(len(rows)-1):
            for i in range(n):
                a = start + k*n + i
                b = start + k*n + (i+1) % n
                self.face((a, b, b+n, a+n), key, smooth)

    def face(self, ids, key, smooth):
        self.faces.append(ids)
        self.names.append(key)
        self.smooth.append(smooth)

    def box(self, pos, size, key, edge=0, angle=0):
        x, y, z = pos
        w, d, h = (s / 2 for s in size)
        e = min(edge, w*0.65, d*0.65, h*0.65)
        rows = []
        for dz, inset in ((-h, e), (e-h, 0), (h-e, 0), (h, e)) if e else ((-h, 0), (h, 0)):
            dx, dy = w-inset, d-inset
            f = min(e, dx * 0.45, dy * 0.45)
            xy = [(-dx, -dy), (dx, -dy), (dx, dy), (-dx, dy)]
            if e:
                xy = [(-dx+f, -dy), (dx-f, -dy), (dx, -dy+f), (dx, dy-f),
                      (dx-f, dy), (-dx+f, dy), (-dx, dy-f), (-dx, -dy+f)]
            rows.append([(x + i*cos(angle) - j*sin(angle), y + i*sin(angle) + j*cos(angle), z+dz) for i, j in xy])
        self.solid(rows, key)

    def tube(self, a, b, r, key, n=12, end=None, bevel=0):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = axis.cross(Vector((0, 0, 1) if abs(axis.z) < 0.95 else (1, 0, 0))).normalized()
        v = axis.cross(u)
        second = r if end is None else end
        sections = [(a, r), (b, second)]
        e = min(bevel, (b-a).length * 0.35, r * 0.3, second * 0.3)
        if e:
            sections = [(a, r-e), (a+axis*e, r), (b-axis*e, second), (b, second-e)]
        rows = [[tuple(c + (u*cos(tau*i/n) + v*sin(tau*i/n))*s) for i in range(n)] for c, s in sections]
        self.solid(rows, key, n >= 10)

    def plate(self, points, vec, key):
        self.solid([points, [tuple(Vector(p)+Vector(vec)) for p in points]], key)

    def optic(self, x, y, z, r):
        for i, (scale, key) in enumerate(((1, "rubber"), (0.91, "alloy"), (0.83, "black"),
                                          (0.71, "optic"), (0.62, "glass"), (0.36, "dark"))):
            p = x + i*r*0.085
            self.tube((p, y, z), (p+0.12*r, y, z), r*scale, key, 18)
        self.tube((x+0.52*r, y+0.22*r, z+r*0.24), (x+0.57*r, y+0.22*r, z+r*0.24), 0.12*r, "light", 8)

    def antenna(self, x, y, z, height, pitch=0.09):
        self.tube((x,y,z), (x,y,z+1.1), 0.29, "black", 10, 0.21)
        end = (x-pitch*height,y,z+height)
        self.tube((x,y,z+1), end, 0.085, "rubber", 7, 0.045)
        self.tube(end, (end[0], y, end[2]+0.48), 0.09, "alloy", 7)

    def export(self, out, name, size):
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        keys = sorted(set(self.names))
        for key in keys:
            mesh.materials.append(paint(key))
        for face, key, smooth in zip(mesh.polygons, self.names, self.smooth):
            face.material_index = keys.index(key)
            face.use_smooth = smooth
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        bake(obj, out / (name + ".png"), size)
        mesh.calc_loop_triangles()
        mesh.calc_normals_split()
        uv = mesh.uv_layers["field_bake"]
        nodes, bones = self.rig(out, name)
        parts = []
        for tri in mesh.loop_triangles:
            if tri.area <= 1e-8:
                continue
            for index in tri.loops:
                loop = mesh.loops[index]
                x, y, z = mesh.vertices[loop.vertex_index].co
                nx, ny, nz = loop.normal
                u, v = uv.data[index].uv
                skin = ((bones[loop.vertex_index], 1), (0, 0), (0, 0), (0, 0)) if nodes else ()
                parts.append(((x, z, -y), (nx, nz, -ny), (u, 1-v), skin))
        rel = f"model/{name}.glb"
        geometry(out / "raw" / rel, {"mc/" + name: parts}, nodes)
        header = dict(_type="xmodel", _version=2, _game="iw4", type="animated" if nodes else "rigid", flags=0,
                      rootBoneName="tag_origin", collLod=0, lods=[dict(file=rel, distance=7400)])
        save(out / "raw" / "xmodel" / (name + ".json"), json.dumps(header, indent=2).encode("ascii"))


def guardian(p):
    # Three extendable composite legs, hinges, a battery bucket, tilt
    # yoke and a ribbed planar antenna with four slotted emitter panels.
    for i in range(3):
        a = i*tau/3 + 0.1
        def at(r, z):
            return r*cos(a), r*sin(a), z
        p.box(at(14.5, 0.55), (4.5,3.8,1.1), "rubber", 0.3, a)
        p.box(at(14.5, 1.28), (3.4,2.4,0.6), "alloy", 0.1, a)
        p.tube(at(14.5, 1.2), at(8.5, 12.7), 0.79, "silver")
        p.tube(at(9.4, 10.9), at(3.2, 22.4), 1.12, "olive", 10)
        p.tube(at(9.9, 10), at(9.0, 11.6), 1.29, "black", 10, bevel=0.1)
        p.tube(at(9.4, 11), at(1.7, 8.6), 0.34, "alloy", 8)
        p.box(at(3.5, 20.8), (3.4,3.2,4.2), "black", 0.36, a)
    p.tube((0,0,8), (0,0,23), 1.79, "black")
    p.tube((0,0,20), (0,0,24), 4.3, "panel", bevel=0.35)
    p.tube((0,0,23.7), (0,0,25), 3.8, "alloy")
    p.box((-4,0,16.9), (5,10,8.5), "panel", 0.45)
    p.box((-6.6,0,17), (0.32,7.5,6), "black", 0.13)
    for i in range(5):
        p.box((-6.8,0,15+i), (0.3,6.7,0.46), "alloy")
    p.box((0,0,25.5), (5.8,24,2.1), "panel", 0.45)
    for side in (-1, 1):
        p.box((0,side*11.35,29.3), (4.9,1.48,10), "olive", 0.36)
        p.tube((0,side*9.5,32), (0,side*12.7,32), 1.85, "alloy", 16, bevel=0.23)
        p.tube((0,side*12.6,32), (0,side*13.1,32), 1.2, "black", 8)
    p.box((0,0,32.7), (5.8,20.7,12.7), "olive", 0.68)
    p.box((2.9,0,32.7), (0.7,20.2,12.1), "black", 0.2)
    for y in (-4.78,4.78):
        for z in (30,35.42):
            p.box((3.36,y,z), (0.35,9.12,5.1), "brass", 0.12)
            p.box((3.58,y,z), (0.33,8.71,4.74), "blue", 0.07)
            for i in range(6):
                p.box((3.76,y,z-1.89+0.74*i), (0.18,7.9,0.24), "alloy")
    for y in (-9.5,0,9.5):
        for z in (27.4,32.7,38.0):
            p.tube((3.1,y,z), (3.7,y,z), 0.18, "silver", 7)
    for i in range(13):
        p.box((-3.5, -8.7+i*1.17,33), (1.3,0.42,9.8), "black", 0.1)
    p.box((-3.72,7.82,33), (1.8,3.95,9.1), "panel", 0.35)
    p.box((-4.65,7.82,34.9), (0.14,3.05,2), "glass")
    for x in range(3):
        p.tube((-4.55,7+x*0.76,32.7),(-4.93,7+x*0.76,32.7),0.23,("light","amber","red")[x],8)
    p.antenna(-3.1,8.5,37,8.9)
    p.box((1.35,0,39.65), (3.3,7.6,1.44), "black", 0.31)
    p.tube((3.0,0,39.6),(3.22,0,39.6),0.52,"red")
    for side in (-1, 1):
        p.box((1.6,side*2.7,39.63), (3.08,1.55,1.13), "amber", 0.12)


def hunter(p):
    # Compact folding-wing loitering drone, blunt optical seeker and
    # reverse-swept fins. Positive X is the boresight in game.
    p.tube((-13.9,0,0), (9.5,0,0), 1.16, "olive", 16, 1.73, 0.22)
    p.tube((9.3,0,0), (12.6,0,0), 1.72, "black", 16, 1.18, 0.1)
    p.optic(12.54,0,0,1.12)
    for x, r, k in [(-11.5,1.26,"alloy"),(-4,1.52,"black"),(6.7,1.72,"amber"),(8.4,1.78,"alloy")]:
        p.tube((x,0,0), (x+0.56,0,0), r, k, 16)
    p.tube((-14.4,0,0), (-13.77,0,0), 1.29, "black", 14)
    p.tube((-14.7,0,0), (-14.4,0,0), 0.85, "dark")
    p.box((0,0,1.48), (9,3.2,0.81), "panel", 0.17)
    for s in (-1,1):
        p.plate([(4,s,1.38),(-0.9,13*s,1.65),(-3.15,13*s,1.65),(-1,s,1.38)], (0,0,0.29), "panel")
        p.plate([(0,11*s,1.61),(-0.8,13*s,1.65),(-3.12,13*s,1.65),(-2.75,11*s,1.61)],(0,0,0.35),"amber")
        p.plate([(-9.4,s*0.75,0.4),(-12,s*4,4.3),(-14,s*4,4.3),(-13,s,0.4)],(0,0.22*s,0),"black")
        p.plate([(-9.4,s*0.75,-0.4),(-12,s*4,-3.3),(-14,s*4,-3.3),(-13,s,-0.4)],(0,0.22*s,0),"olive")
        p.box((-4.3,1.34*s,-0.1), (6.6,0.53,0.69), "black", 0.1)
        for i in range(6):
            p.box((-6.8+0.74*i,1.61*s,0), (0.36,0.13,0.49), "silver")
        p.tube((5.6,s*1.58,0), (5.6,s*1.83,0), 0.22, "red", 8)


def tire(p, x, y, z, side):
    def hub(a, b, r, key, n=14, edge=0):
        p.tube((x,y+a*side,z),(x,y+b*side,z),r,key,n,bevel=edge)
    p.motor((x,y,z), 1)
    hub(-1.28,1.28,2.77,"rubber",24,0.28)
    hub(1.19,1.33,2.08,"black",22,0.04)
    hub(1.30,1.39,1.72,"sand",18)
    hub(1.34,1.44,1.48,"dark",18)
    hub(1.42,1.57,0.69,"alloy",12)
    hub(1.54,1.72,0.37,"silver",6)
    for i in range(6):
        a = i*tau/6
        p.tube((x,y+1.50*side,z), (x+1.57*cos(a),y+1.39*side,z+1.57*sin(a)),0.24,"sand",6,0.14)
        p.tube((x+0.52*cos(a),y+1.55*side,z+0.52*sin(a)),
               (x+0.52*cos(a),y+1.67*side,z+0.52*sin(a)),0.11,"black",6)
    for i in range(19):
        # Alternating chevrons. Keep the tread above Z=0 at the contact patch.
        for s in (-1, 1):
            a = tau*(i+0.18*s)/19
            def point(r, t, offset):
                return x+r*cos(a)-t*sin(a), y+offset*s, z+r*sin(a)+t*cos(a)
            block = [point(2.58, -0.36, 0.02), point(2.58, 0.07, 0.02),
                     point(2.58, 0.32, 1.21), point(2.58, -0.12, 1.21)]
            p.plate(block, (0.39*cos(a),0,0.39*sin(a)), "black")
    p.fixed()


def rcxd(p):
    # A two-rail buggy with independent half shafts, a roll cage and a sealed nose camera.
    p.box((0,0,2.96), (17.1,6.35,1.8), "black", 0.43)
    p.box((-0.15,0,3.98), (14.2,6.6,1.04), "olive", 0.31)
    for end in (-1, 1):
        p.box((end*9.39,0,2.61), (1.01,8.62,1.44), "rubber", 0.32)
        p.box((end*9.92,0,2.56), (0.24,6.7,0.66), "alloy", 0.11)
        p.box((end*6.16,0,4.35), (3.4,6.7,1.54), "panel", 0.46)
        for side in (-1,1):
            p.tube((end*7.26,side*1.98,3.30), (end*9.36,side*3.47,2.68), 0.27, "silver", 10)
            p.tube((end*6.04,side*2.7,3), (end*6.04,side*5.87,3), 0.41, "alloy", 10)
            p.tube((end*5.87,side*4.48,3.24), (end*5.87,side*2.77,5.19), 0.24, "red", 8)
            tire(p, end*6.04, side*5.28, 3.0, side)
            p.box((end*8.01,side*2.39,4.39), (0.59,1.37,0.78), "rubber", 0.14)
            p.box((end*8.37,side*2.39,4.39), (0.22,1.09,0.54), "light" if end>0 else "red", 0.05)
    for side in (-1, 1):
        y = side*3.31
        p.tube((-6.18,y,4.79), (-3.81,y,7.88),0.18,"black",9)
        p.tube((-3.81,y,7.88),(2.93,y,7.88),0.18,"alloy",9)
        p.tube((2.93,y,7.88),(5.64,y,4.91),0.18,"black",9)
        p.tube((-3.61,y,4.1),(2.85,y,7.86),0.12,"alloy",8)
        p.tube((-3.14,y,4.1),(3.14,y,4.1),0.29,"black",10)
        p.box((-0.42,side*1.45,5.87), (8.4,2.74,2.55), "sand", 0.36)
        p.box((-5.52,side*1.57,5.6),(1.54,2.75,1.54),"olive",0.17)
    for x in (-2.85, 2.03):
        p.box((x,0,5.94),(1.24,5.96,2.87),"tape",0.29)
        p.box((x+0.31,0,5.94),(0.15,6.06,2.96),"black")
        p.tube((x,-3.26,7.82), (x,3.26,7.82),0.14,"black",8)
    p.box((-0.32,0,7.69), (2.92,3.8,1.04), "black",0.18)
    p.box((-0.32,0,8.25), (2.37,3.11,0.15), "panel")
    for i in range(4):
        p.box((-0.58,0.68*i-1,8.35), (0.84,0.32,0.12), ("red","alloy","alloy","amber")[i])
    for s in (-1, 1):
        pts = [(0.8,1.05*s,8.19),(1.66,1.63*s,8.77),(2.85,2.45*s,8.43),(3.48,2.61*s,6.61)]
        for a,b in zip(pts,pts[1:]):
            p.tube(a,b,0.095,"red" if s>0 else "blue",7)
    p.box((5.69,0,5.92),(3.3,4.18,2.73),"black",0.38)
    p.box((6.52,0,6.11),(2.51,3.77,2.48),"olive",0.34)
    p.optic(7.68,0,6.1,1.06)
    p.antenna(-5.71,2.28,5.97,10.14,0.21)
    p.antenna(-5.71,-2.27,5.9,5.72,0.15)


def dragon(p):
    # Four counter-rotating, three-bladed propellers. The motors and axle
    # collars are fixed to the arms while the blades share local rotation tracks.
    for sign in (-1, 1):
        for side in (-1, 1):
            x, y = 11.45*sign, 12.35*side
            p.tube((sign*2,side*1.6,0.3),(x,y,1.35),1.01,"panel",10,0.73)
            p.tube((sign*2,side*1.6,1.07),(x,y,1.64),0.18,"silver",8)
            p.tube((sign*8.46,side*9.15,1.04),(sign*9.44,side*10.15,1.21),
                   0.94,"amber" if sign>0 else "black",10)
            p.tube((x,y,-0.89),(x,y,2.52),1.8,"black",16,1.59,0.23)
            p.tube((x,y,-1.34),(x,y,-0.75),1.34,"panel",12,1.72)
            p.tube((x,y,-1.58),(x,y,-1.26),0.76,"red" if side>0 else "light",12)
            p.tube((x,y,2.38),(x,y,3.54),1.29,"alloy",16,1.12)
            p.tube((x,y,2.62),(x,y,3.13),1.29,"blue",16)
            p.motor((x,y,3.68), 2, sign*side)
            p.tube((x,y,3.48),(x,y,4.27),0.81,"black",14,0.63)
            p.tube((x,y,4.22),(x,y,4.49),0.41,"silver",6)
            for i in range(3):
                a = tau*i/3 + 0.68*sign - 0.36*side
                def blade(u, v, h):
                    v = v*sign*side
                    return (x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), h+3.83)
                p.plate([blade(0.52,-0.27,0.02),blade(4,-0.68,-0.13),blade(9.4,-0.42,-0.16),
                         blade(9.16,0.43,0.04),blade(3,0.99,0.11),blade(0.51,0.39,0.03)],
                        (0,0,0.126),"black")
                p.plate([blade(9.27,-0.415,-0.16),blade(10.36,-0.55,-0.24),blade(10.23,0.18,-0.08),
                         blade(9.12,0.45,0.04)], (0,0,0.135),"amber")
            p.fixed()
    p.box((-1.15,0,-0.65),(15.19,7.8,3.62),"blue",0.86)
    p.box((0.42,0,1.36),(14.6,8.48,2.25),"olive",0.59)
    p.box((-1.78,0,2.49),(8.2,5.83,0.97),"panel",0.35)
    p.box((4.48,0,2.26),(3.8,5.62,1.92),"sand",0.57)
    p.tube((4.33,0,3.17),(4.33,0,3.61),1.39,"ceramic",16,1.24,0.09)
    p.box((-6.88,0,0.51),(3.6,6.17,4.49),"black",0.51)
    for i in range(6):
        p.box((-8.79,0,0.47*i-0.64),(0.37,5.04,0.22),"alloy",0.05)
    for s in (-1,1):
        p.box((0,s*4.11,0.34),(12.2,0.84,1.78),"black",0.14)
        p.box((-1.21,s*4.55,0.43),(4.78,0.15,1.56),"panel")
        for i in range(7):
            p.box((2.02+i*0.52,s*4.57,0.39),(0.24,0.15,1.27),"alloy")
        p.box((-4.88,s*4.58,0.41),(1.72,0.19,0.68),"red" if s>0 else "light")
        p.antenna(-7,1.79*s,2.47,6.88,0.35)
        p.tube((-5.1,3.38*s,-1.27),(-6.48,6.39*s,-6.69),0.29,"alloy",10)
        p.tube((4.33,3.38*s,-1.27),(5.14,6.39*s,-6.69),0.29,"alloy",10)
        p.tube((-8.5,6.39*s,-6.69),(7.7,6.39*s,-6.69),0.37,"black",10)
        p.tube((7.62,6.39*s,-6.69),(9.05,6.39*s,-5.77),0.37,"black",10)
    p.box((6.24,0,-0.83), (4.38,6.03,4.8),"olive",0.68)
    p.tube((6.94,-3.22,-0.95),(6.94,3.22,-0.95),1.63,"black",16,bevel=0.25)
    p.box((7.55,0,-1.21),(3.31,5.1,3.17),"alloy",0.44)
    p.optic(9.13,-0.85,-1.08,1.31)
    p.optic(9.11,1.43,-1.23,0.72)
    p.box((0,0,-3.72),(9,3.38,3.33),"black",0.48)
    p.box((2,0,-4.43),(8.42,2.57,1.49),"panel",0.39)
    p.tube((3.47,0,-4.35),(12.5,0,-4.35),0.53,"alloy",10)
    p.tube((5.48,0,-4.35),(9.8,0,-4.35),0.78,"black",12,0.53)
    p.tube((11.66,0,-4.35),(13.75,0,-4.35),0.68,"black",12,bevel=0.11)
    p.tube((13.74,0,-4.35),(13.81,0,-4.35),0.41,"dark",12)


def devices(dest):
    for name, builder, edge in (("bw_guardian", guardian, 512), ("bw_hunter", hunter, 256),
                                ("bw_rcxd", rcxd, 512), ("bw_dragon", dragon, 512)):
        p = Parts()
        builder(p)
        p.export(dest, name, edge)


if __name__ == "__main__":
    devices(Path(sys.argv[sys.argv.index("--") + 1]))
