"""Build the two original temporary weapons. Run under headless Blender.

The first-person and carried models share a single authored mesh and UV
set. The root and effect sockets are named for the mounted IW4 hand and
player rigs. No source game model or animation is needed by this builder.
"""
from pathlib import Path
import json
from math import cos, sin, tau
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_finishes import COAT, coat_uv  # noqa: E402
from strike_devices import Parts  # noqa: E402
from strike_geometry import bake, geometry, save  # noqa: E402


# Diffuse reflectance, specular intensity and surface roughness. The
# cylindrical receiver, painted trim and fabric should respond differently
# to the same light even when the map has almost no direct illumination.
FINISH = {
    "black": ((0.016,0.017,0.019),0.29,0.47),
    "rubber": ((0.012,0.012,0.013),0.064,0.80),
    "dark": ((0.006,0.006,0.007),0.034,0.83),
    "panel": ((0.032,0.036,0.038),0.38,0.39),
    "olive": ((0.058,0.062,0.043),0.18,0.63),
    "sand": ((0.174,0.139,0.078),0.13,0.72),
    "silver": ((0.239,0.24,0.231),0.59,0.28),
    "brass": ((0.295,0.186,0.073),0.41,0.28),
    "copper": ((0.274, 0.111, 0.043), 0.5, 0.32),
    "blued": ((0.039, 0.045, 0.051), 0.47, 0.34),
    "alloy": ((0.055,0.061,0.066),0.5,0.33),
    "red": ((0.41,0.022,0.011),0.11,0.67),
    "tape": ((0.30,0.276,0.18),0.085,0.79),
    "amber": ((0.9,0.43,0.025),0.21,0.45),
    "ceramic": ((0.51,0.55,0.49),0.085,0.55),
    "light": ((0.53,0.91,0.61),0.21,0.45),
}


def coating(key):
    """Build a worn finish in object space. Areas rubbing against the
    hand and exposed edge breaks catch light, recesses retain grime."""
    tint, gloss, rough = FINISH[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    wire = m.node_tree.links.new

    def assign(node, inputs):
        for slot, val in inputs.items():
            if isinstance(val,bpy.types.NodeSocket):
                wire(val, node.inputs[slot])
            else:
                node.inputs[slot].default_value = val
        return node

    def mathop(op, a, b, clamp=False):
        n = nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        return assign(n, {0:a,1:b}).outputs[0]

    def mix(kind, factor, a, b):
        n = nodes.new("ShaderNodeMixRGB")
        n.blend_type = kind
        return assign(n,{0:factor,1:a,2:b}).outputs[0]

    vector = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    def noise(scale, detail):
        return assign(nodes.new("ShaderNodeTexNoise"),
                      {"Vector":vector,"Scale":scale,"Detail":detail,"Roughness":0.74}).outputs[0]

    powder = noise(9,3)
    broad = noise(0.85,4)
    wear = mathop("ADD",mathop("MULTIPLY",broad,0.54),mathop("MULTIPLY",powder,0.46))
    base = mix("MIX",mathop("MULTIPLY",mathop("SUBTRACT",wear,0.28),2.18,True),
               tuple(c*0.28 for c in tint)+(1,), tuple(c*1.72 for c in tint)+(1,))

    geo = nodes.new("ShaderNodeNewGeometry")
    border = assign(nodes.new("ShaderNodeBevel"),{"Radius":0.038})
    border.samples = 8
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    assign(dot,{0:geo.outputs["Normal"],1:border.outputs[0]})
    edge = mathop("MULTIPLY",mathop("SUBTRACT",1.0,dot.outputs["Value"]),12.0,True)
    chipping = mathop("MULTIPLY",mathop("SUBTRACT",powder,0.411),3.7,True)
    factor = mathop("MULTIPLY",edge,chipping)
    if key not in ("rubber","dark","tape","red","amber","light","ceramic"):
        base = mix("MIX",factor,base,(0.172,0.167,0.149,1))

    ao = assign(nodes.new("ShaderNodeAmbientOcclusion"), {"Distance":1.34})
    ao.samples, ao.only_local = 16, True
    base = mix("MULTIPLY",0.79,base,ao.outputs["Color"])
    polished = mix("MIX",factor,(gloss,)*3+(1,), (min(gloss*1.78,0.85),)*3+(1,))
    metal = mix("MULTIPLY",0.6,polished,ao.outputs["Color"])
    metal = mix("MULTIPLY",0.62,metal,powder)
    assign(nodes["Principled BSDF"],{"Base Color":base,"Roughness":rough,"Specular":metal})
    return m


def highlights(obj, out, resolution):
    """Pack specular response into linear RGB and gloss into alpha."""
    image = bpy.data.images.new("field_reflection", width=resolution, height=resolution, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    for slot in obj.material_slots:
        graph = slot.material.node_tree
        source = graph.nodes["Principled BSDF"].inputs["Specular"].links[0].from_socket
        lit = graph.nodes.new("ShaderNodeEmission")
        graph.links.new(source, lit.inputs[0])
        graph.links.new(lit.outputs[0], graph.nodes["Material Output"].inputs[0])
        target = graph.nodes.new("ShaderNodeTexImage")
        target.image = image
        target.select = True
        graph.nodes.active = target
    bpy.ops.object.bake(type="EMIT", margin=5, margin_type="EXTEND",
                        use_clear=True, uv_layer="field_bake")
    import numpy as np
    # A wider, softer lobe on fabric, a smaller highlight on metal.
    pixels = np.empty(4*resolution*resolution,dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgba = pixels.reshape((-1,4))
    rgba[:,3] = np.clip(0.22+1.31*rgba[:,0],0.22,0.88)
    result = bpy.data.images.new("field_finish", width=resolution, height=resolution, alpha=True)
    result.colorspace_settings.name = "Non-Color"
    result.alpha_mode = "CHANNEL_PACKED"
    result.pixels.foreach_set(pixels)
    result.filepath_raw = str(out)
    result.file_format = "PNG"
    result.save()


def carried(obj, links):
    """Build the carried and pickup geometry after the foreground export."""
    by_joint = {}
    for vertex, joint in enumerate(links):
        by_joint.setdefault(joint, []).append(vertex)
    if obj.vertex_groups:
        raise ValueError("Expected new view mesh")
    groups = {}
    for joint, indices in by_joint.items():
        group = obj.vertex_groups.new(name="part_" + str(joint))
        groups[group.index] = joint
        group.add(indices, 1, "REPLACE")
    modifier = obj.modifiers.new("Carried details", "DECIMATE")
    # Keep extra support on small sidearms. The front view keeps every
    # edge, including the engraving and the knurling around the optics.
    triangles = len(obj.data.loop_triangles)
    modifier.ratio = max(.22, min(.42, 4600 / max(1, triangles)))
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = obj.data
    mesh.calc_loop_triangles()
    mesh.calc_normals_split()
    reduced = []
    for v in mesh.vertices:
        owners = [groups[slot.group] for slot in v.groups if slot.weight > 0]
        if len(owners) != 1:
            raise ValueError("A simplified detail crossed joints")
        reduced.append(owners[0])
    if set(reduced) != set(links):
        raise ValueError("A hidden or moving component disappeared")
    if any(len({reduced[i] for i in tri.vertices}) != 1 for tri in mesh.loop_triangles):
        raise ValueError("A simplified triangle crossed joints")
    return mesh, reduced


def exchange_joints(part, name):
    """FAL hands hold two magazines at once. The second track starts
    inserted, moves out of the well and leaves the screen. The first
    track starts outside the view and seats the fresh magazine.
    """
    if name not in {"bw_falauto", "bw_g3", "bw_mp44", "bw_hk21", "bw_m14classic"}:
        return {}
    tracks = {"tag_clip": "tag_clip_02", "tag_xmags": "tag_xmags_02"}
    if name == "bw_hk21":
        tracks["tag_box_feed"] = "tag_box_feed_02"
    if set(tracks.values()) & set(part.slots):
        raise ValueError(f"{name} already contains a second magazine")
    for first, second in tracks.items():
        part.socket(second, part.slots[first])
        if first != "tag_clip":
            if part.parents[first] != "tag_clip":
                raise ValueError(f"{name} has a detached magazine option")
            part.parents[second] = "tag_clip_02"
    return {1 + list(part.slots).index(a): 1 + list(part.slots).index(b) for a, b in tracks.items()}


def exchange_surfaces(surfaces, name, tracks):
    """Reuse the first magazine's UVs. Keep each optional feed separate
    so an extended magazine changes both sides of the exchange.
    """
    body = "mc/" + name
    copies = {}
    for (material, _), vertices in tuple(surfaces.items()):
        if material != body:
            continue
        for position, normal, uv, weights in vertices:
            joint = tracks.get(weights[0][0])
            if joint is None:
                continue
            weights = ((joint, 1), *weights[1:])
            copies.setdefault((body, joint), []).append((position, normal, uv, weights))
    if {group for _, group in copies} != set(tracks.values()) or set(copies) & set(surfaces):
        raise ValueError(f"{name} is missing a magazine surface")
    surfaces.update(copies)


class Arm(Parts):
    def __init__(self):
        super().__init__()
        self.slots = {}
        self.parents = {}
        self.density = []
        self.markers = [(0, None)]

    def solid(self, rows, key, smooth=False, close=True):
        base = len(self.vertices)
        super().solid(rows, key, smooth, close)
        # Allocate more of the UV atlas to shapes near the eye and the
        # tiny sight dots. Distances are only changed during unwrapping.
        x = sum(v[0] for v in rows[0])/len(rows[0])
        factor = 12 if key in {"light", "ruby"} else 3.2 if key == "amber" and x > 12 else 1
        factor *= 1.77 if x < 6.5 else 1.18 if x < 10 else 0.79
        self.density.extend([factor]*(len(self.vertices)-base))

    def unwrap(self, mesh):
        for v in mesh.vertices:
            v.co *= self.density[v.index]
        mesh.update()
        uv = mesh.uv_layers.new(name="field_bake")
        mesh.uv_layers.active = uv
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.09, island_margin=0.00155, area_weight=0.28)
        bpy.ops.object.mode_set(mode="OBJECT")
        for v in mesh.vertices:
            v.co = self.vertices[v.index]
        mesh.update()

    def socket(self, name, pos):
        self.slots[name] = pos

    def bind(self, tag=None):
        self.markers.append((len(self.vertices), tag))

    def screw(self, x, y, z, radius=0.105, sign=1):
        self.tube((x, y, z), (x, y+sign*0.058, z), radius, "silver", 10, bevel=0.018)
        self.tube((x, y+sign*0.055, z), (x, y+sign*0.060, z), radius*0.55, "dark", 6)

    def breech(self, x, end, y, z, outer, inner, key, n=20):
        # Annulus with open centre. The inside of a barrel stays dark.
        def rim(xx, r):
            return [(xx, y + r*cos(i*tau/n), z + r*sin(i*tau/n)) for i in range(n)]
        self.solid([rim(x, outer), rim(end, outer), rim(end, inner), rim(x, inner), rim(x, outer)],
                   key, True, False)

    def feed(self, saw):
        # Keep each link pivot aligned with its stock hand animation.
        x, y, z, step, radius = (8.733, 0.691, 2.658, 0.4161, 0.186) if saw else (
            6.409, 0.133, 1.846, 0.281, 0.131)
        self.rest_pose = {}
        # The inventory world model has no XAnim. Lay its links over
        # the edge of the pouch and down into the opening.
        points = ([(0.691, 2.658), (1.107, 2.658), (1.523, 2.658), (1.939, 2.658),
                   (2.315, 2.55), (2.604, 2.26), (2.721, 1.86), (2.715, 1.447),
                   (2.677, 1.034), (2.612, 0.631), (2.514, 0.232), (2.402, -0.162),
                   (2.245, -0.55), (2.219, -0.961)] if saw else
                  [(0.133, 1.846), (0.414, 1.846), (0.696, 1.846), (0.978, 1.846),
                   (1.251, 1.815), (1.496, 1.689), (1.699, 1.497), (1.821, 1.244),
                   (1.86, 0.97), (1.886, 0.691), (1.906, 0.411), (1.922, 0.131),
                   (1.947, -0.15), (1.965, -0.431)])
        for i, (side, height) in enumerate(points):
            label = ("j_ammo_0" if saw else "j_bullet") + str(i+1)
            cy = y + step*i
            self.socket(label, (x, cy, z))
            if i:
                self.parents[label] = previous
            elif not saw:
                self.cross_feeds = {label}
            self.rest_pose[label] = (x, side, height)
            previous = label
            self.bind(label)

            def piece(start, end, size, key, tip=None):
                self.tube((x+start, cy, z), (x+end, cy, z), radius*size, key, 10,
                          None if tip is None else radius*tip)
            piece(-1.095, 0.416, 1, "brass", 0.94)
            piece(-1.177, -1.088, 1.04, "brass")
            piece(-1.194, -1.16, 0.417, "copper")
            piece(0.403, 0.579, 0.961, "brass", 0.662)
            piece(0.561, 0.7, 0.677, "brass")
            piece(0.693, 1.109, 0.61, "copper", 0.216)
            piece(-0.75, -0.5, 1.141, "blued")
            piece(-0.025, 0.231, 1.101, "panel")
            if i < 13:
                self.box((x-0.263, cy+step/2, z), (0.505, step*0.49, radius*0.845), "alloy", 0.036)
        self.bind()

    def ladder(self, x, length, z, width=0.95):
        self.box((x,0,z), (length,width*0.72,0.24), "black", 0.045)
        teeth = max(1, int(length / 0.42))
        for i in range(teeth):
            self.box((x-length*0.5+(i+0.5)*length/teeth,0,z+0.17), (0.25,width,0.165), "panel", 0.033)

    def grip(self, x, z, sign=-1, key="rubber"):
        low = x+sign*1.1
        self.tube((low,0,z-4.1),(x,0,z),0.72,key,12,0.79,0.10)
        for i in range(9):
            zz = z-3.54 + 0.31*i
            xx = x+sign*1.1*(z-zz)/4.1
            self.tube((xx,0,zz),(xx-sign*0.05,0,zz+0.17),0.785,key,10,0.805,0.04)
        self.box((low,0,z-4.12),(1.72,1.51,0.32),"black",0.125)
        self.tube((x+0.48,0,z-1.6),(x+2.25,0,z-1.42),0.1,"black",8)
        self.tube((x+2.25,0,z-1.42),(x+2.49,0,z+0.19),0.11,"black",8)
        self.tube((x+1.58,0,z),(x+1.32,0,z-0.64),0.14,"alloy",10)
        self.tube((x+1.32,0,z-0.64),(x+1.61,0,z-0.97),0.13,"alloy",10)

    def range_sight(self, rear, front, high, base):
        # The launcher is tilted relative to the camera in its aimed
        # pose. A stepped range ladder and a lower post share the sightline.
        self.box((rear,0,base),(1.36,1.67,0.22),"black",0.054)
        self.tube((rear,-0.87,base+0.18),(rear,0.87,base+0.18),0.178,"panel",16,bevel=0.034)
        self.box((front,0,base-0.18),(1.23,1.17,0.48),"black",0.078)
        for side in (-1,1):
            self.tube((front,0.21*side,base),(front,0.39*side,high+0.31),0.058,"black",10)
            self.screw(rear,0.87*side,base+0.18,0.141,side)
            self.box((rear,0.63*side,base+1.23),(0.276,0.17,2.14),"panel",0.028)
            for i in range(7):
                self.box((rear-0.138,(0.606 if i%2 else 0.63)*side,base+0.61+0.191*i),
                         (0.014,0.077 if i%2 else 0.138,0.028),"tape")
            self.box((rear,0.48*side,base+1.89),(0.313,0.418,0.33),"black",0.035)
            self.tube((rear-0.15,0.435*side,base+1.939),(rear-0.178,0.435*side,base+1.939),0.038,"light",12)
            self.box((rear,side*0.855,base+0.08),(0.47,0.13,0.39),"black",0.048)
        self.box((rear,0,base+1.673),(0.281,1.22,0.122),"black",0.028)
        self.tube((front,0,base),(front,0,high),0.091,"black",12,0.042)
        self.tube((front-0.036,0,high-0.06),(front-0.067,0,high-0.06),0.046,"amber",12)

    def sight(self, rear, front, high, base):
        # Two open rear blades, a fine post and a small luminous bead.
        self.box((rear,0,base),(1.95,1.33,0.28),"black",0.068)
        self.box((rear-0.10,0,(high+base)*0.5-0.11),(0.52,1.04,high-base-0.355),"panel",0.089)
        for s in (-1,1):
            self.tube((rear-0.1,0.49*s,base+0.35),(rear-0.1,0.73*s,base+0.35),0.224,"alloy",14,bevel=0.044)
            self.tube((rear-0.1,0.62*s,base+0.35),(rear-0.1,0.69*s,base+0.35),0.232,"black",14)
        self.box((front,0,base-0.04),(0.95,0.83,0.36),"black",0.075)
        for side in (-1,1):
            self.box((rear,0.309*side,high-0.166),(0.36,0.36,0.463),"black",0.042)
            self.tube((rear-0.182,0.275*side,high-0.105),(rear-0.197,0.275*side,high-0.105),
                      0.043,"light",10)
            self.tube((front,0.19*side,base),(front,0.32*side,high+0.37),0.068,"black",9)
            self.screw(rear-0.12,0.56*side,base+0.14,0.185,side)
        self.tube((front,0,base),(front,0,high),0.118,"black",10,0.043)
        self.tube((front-0.045,0,high-0.05),(front-0.072,0,high-0.05),0.037,"amber",10)

    def cable(self, points, radius, key="rubber"):
        for a,b in zip(points,points[1:]):
            self.tube(a,b,radius,key,9)

    def warning(self, x, y, z):
        self.box((x,y,z),(2.34,0.038,0.57),"dark",0.016)
        yy = y + (0.021 if y>0 else -0.021)
        self.plate([(x-1.06,yy,z-0.19),(x-0.68,yy,z-0.19),(x-0.87,yy,z+0.19)],(0,0.014 if y>0 else -0.014,0),"amber")
        for i,w in enumerate((1.36,1.52,0.85)):
            self.box((x-0.52+w/2,yy,z+0.142-i*0.137),(w,0.021,0.054),"tape")

    def emit(self, out, name, scale, offset, *, picture=None, resolution=2048):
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
            mesh.materials.append(coating(key))
        for face, key, smooth in zip(mesh.polygons, self.names, self.smooth):
            face.material_index = keys.index(key)
            face.use_smooth = smooth
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        if picture:
            picture(obj, out, name)
        bake(obj, out / (name + ".png"), resolution, unwrap=self.unwrap)
        highlights(obj, out / (name + "_s.png"), resolution // 2)
        mesh.calc_loop_triangles()
        mesh.calc_normals_split()
        uv = mesh.uv_layers["field_bake"]
        links = [0]*len(self.vertices)
        for i,(start,tag) in enumerate(self.markers):
            if tag:
                end = self.markers[i+1][0] if i+1 < len(self.markers) else len(self.vertices)
                links[start:end] = [1+list(self.slots).index(tag)] * (end-start)
        positions = self.vertices
        exchange = exchange_joints(self, name)
        for world in (False, True):
            if world:
                mesh, links = carried(obj, links)
                uv = mesh.uv_layers["field_bake"]
                positions = [tuple(v.co) for v in mesh.vertices]
            # Presentation-only joints such as linked belts need a resting
            # pose on a dropped weapon, where no first-person clip plays.
            rest = getattr(self, "rest_pose", {}) if world else {}
            shift = {1+list(self.slots).index(tag): tuple(a-b for a, b in zip(point, self.slots[tag]))
                     for tag, point in rest.items()}
            def local(pos, joint=0):
                if joint in shift:
                    pos = tuple(a+b for a, b in zip(pos, shift[joint]))
                x,y,z = pos if not world else tuple(a*scale+b for a,b in zip(pos,offset))
                return (x,z,-y)
            handle = ("weapon_" if world else "viewmodel_") + name
            root = "tag_weapon" if world else "j_gun"
            nodes = [dict(name=root, translation=[0,0,0], rotation=[-2**-0.5,0,0,2**-0.5],
                          children=list(range(1,1+len(self.slots))))]
            for tag,pos in self.slots.items():
                nodes.append(dict(name=tag, translation=local(rest.get(tag, pos))))
            for tag in getattr(self, "cross_feeds", ()):
                nodes[1 + list(self.slots).index(tag)]["cross_feed"] = True
            for child, parent in getattr(self, "parents", {}).items():
                index = 1 + list(self.slots).index(child)
                base = 1 + list(self.slots).index(parent)
                if base >= index:
                    raise ValueError(f"{parent} must precede {child} in the pose")
                nodes[0]["children"].remove(index)
                nodes[base].setdefault("children", []).append(index)
                nodes[index]["translation"] = tuple(
                    a-b for a, b in zip(local(rest.get(child, self.slots[child])),
                                       local(rest.get(parent, self.slots[parent]))))
            # IW4 culls every surface touched by a hidden joint. A single
            # combined surface would hide the entire weapon with its muzzle.
            groups = {}
            painted = {}
            optional = {1+list(self.slots).index(n) for n in getattr(self, "optional", ()) if n in self.slots}
            # Single rounds in the loading hand should not float below a
            # weapon on the ground or hang from another player's gun.
            hand = {1+list(self.slots).index(n) for n in getattr(self, "view_only", ())}
            optional.update(hand)
            for tri in mesh.loop_triangles:
                if tri.area <= 1e-8:
                    continue
                group = links[tri.vertices[0]]
                if world and group in hand:
                    continue
                groups_for_face = group if group in optional else 0
                surface = groups.setdefault(("mc/" + name, groups_for_face), [])
                if name in COAT:
                    # Do not let a coating cover optics, muzzle devices, an
                    # ejection port, sights or moving controls. Keep the same
                    # mesh, normal split and skin weights in both layouts.
                    coat = (group == 0 and keys[tri.material_index] in COAT[name]
                            and (name != "bw_g36c" or max(positions[j][2] for j in tri.vertices) < 3.3)
                            and all(positions[j][0] < self.slots["tag_flash"][0] - 4.5 for j in tri.vertices))
                    paint = "mc/bw_paint_woodland" if coat else "mc/" + name
                    coated = painted.setdefault((paint, groups_for_face), [])
                for index in tri.loops:
                    loop = mesh.loops[index]
                    pos = local(mesh.vertices[loop.vertex_index].co, links[loop.vertex_index])
                    nx,ny,nz = loop.normal
                    u,v = uv.data[index].uv
                    skin = ((links[loop.vertex_index],1),(0,0),(0,0),(0,0))
                    surface.append((pos,(nx,nz,-ny),(u,1-v),skin))
                    if name in COAT:
                        mapped = coat_uv(positions[loop.vertex_index], tri.normal) if coat else (u, 1-v)
                        coated.append((pos, (nx, nz, -ny), mapped, skin))
            if exchange and not world:
                exchange_surfaces(groups, name, exchange)
                if painted:
                    exchange_surfaces(painted, name, exchange)
            if not world and hasattr(self, "dot"):
                # The MP renderer supplies its own illuminated reticle.
                # Place it inside the reflex housing on a separate surface.
                x,h = self.dot
                # Tune the projected glow for the eye relief of the mounted
                # hand sets. FAL has a small opposing pitch in settled ADS.
                tube = name == "bw_chicom"
                half = .68 if tube or name in {"bw_g36c", "bw_m249saw", "bw_w1200"} else .567
                if name in {"bw_g3", "bw_mp44", "bw_falauto", "bw_m14classic"}:
                    h -= .034
                    center = 0
                else:
                    h += .013
                    center = .012
                link = 1+list(self.slots).index("tag_red_dot")
                skin = ((link,1),(0,0),(0,0),(0,0))
                corners = [(1,-1),(-1,-1),(-1,1),(1,1)]
                plate = []
                for i in (0,1,2,0,2,3):
                    y,z = corners[i]
                    pos = local((x,center+half*y,h+half*z),link)
                    plate.append((pos,(-1,0,0),((1-y)*.5,(1-z)*.5),skin))
                ref = ("mc/mtl_weapon_red_dot2",link)
                groups[ref] = plate
                if painted:
                    painted[ref] = plate
            if not world:
                for joint, shader, (x,y,z), width, height in self.__dict__.get("windows", ()):
                    link = 1+list(self.slots).index(joint)
                    skin = ((link,1),(0,0),(0,0),(0,0))
                    pane = []
                    for u,v in ((0,1),(1,1),(1,0),(0,1),(1,0),(0,0)):
                        pos = local((x,y+(.5-u)*width,z+(.5-v)*height),link)
                        pane.append((pos,(-1,0,0),(u,v),skin))
                    ref = ("mc/" + shader,link)
                    if ref in groups:
                        raise ValueError(f"{name} has a duplicate reticle")
                    groups[ref] = pane
                    if painted:
                        painted[ref] = pane
            rel = f"model/{handle}.glb"
            geometry(out / "raw" / rel, groups, nodes)
            header = dict(_type="xmodel", _version=2, _game="iw4", type="animated", flags=0,
                          rootBoneName=root, collLod=0, lods=[dict(file=rel,distance=7400)])
            save(out / "raw" / "xmodel" / (handle+".json"), json.dumps(header,indent=2).encode("ascii"))
            if painted:
                if ("mc/bw_paint_woodland", 0) not in painted or ("mc/" + name, 0) not in painted:
                    raise ValueError(f"{name} must have both coated and protected surfaces")
                rel = "model/" + handle + "_woodland.glb"
                geometry(out / "raw" / rel, painted, nodes)
                header["lods"][0]["file"] = rel
                save(out / "raw/xmodel" / (handle + "_woodland.json"), json.dumps(header, indent=2).encode("ascii"))


def rotary(out):
    p = Arm()
    p.socket("tag_flash",(36.16,0,3.49))
    p.socket("tag_brass",(8.47,-1.47,2.76))
    p.socket("tag_clip",(8.68,0,-0.34))
    p.socket("tag_barrel_rotate",(18.41,0,2.01))
    p.socket("j_reload",(3.803,0,1.01))
    # A short shoulder brace behind the motor. The support hand holds
    # a fixed saddle under the forward bearing throughout the fire cycle.
    p.box((-5.11,0,0.34),(.96,2.13,3.98),"rubber",.267)
    p.box((-4.55,0,.39),(.41,2.07,3.87),"panel",.14)
    for s in (-1,1):
        p.tube((-4.75,.65*s,-.69),(-1.07,.59*s,.82),.238,"blued",12,bevel=.049)
        p.tube((-4.75,.64*s,1.72),(-1.17,.77*s,1.72),.288,"alloy",12,bevel=.06)
        p.screw(-4.52,1.047*s,1.65,.17,s)
        p.box((-3.44,.58*s,1.9),(1.72,.6,.79),"rubber",.16)
    p.grip(0,0.17)
    p.box((4.25,0,.67),(11.23,2.84,1.99),"black",.261)
    p.tube((-2.39,0,1.84),(10.87,0,1.84),1.69,"panel",24,bevel=.184)
    for x,w,r,key in ((-2.57,.54,1.54,"black"),(-2.01,.57,1.81,"alloy"),
                      (-1.42,.28,1.75,"black"),(2.5,.4,1.82,"alloy"),
                      (5.5,.4,1.83,"black"),(10.03,.82,1.88,"blued")):
        p.tube((x,0,1.84),(x+w,0,1.84),r,key,24,bevel=.079)
    p.tube((-2.71,0,1.84),(-2.53,0,1.84),1.04,"panel",24,bevel=.059)
    p.tube((-2.79,0,1.84),(-2.66,0,1.84),.617,"black",8,bevel=.045)
    p.tube((-2.82,0,1.84),(-2.73,0,1.84),.373,"alloy",12,bevel=.039)
    for i in range(12):
        a = i*tau/12
        y,z = cos(a)*1.272,1.84+sin(a)*1.272
        p.tube((-2.672,y,z),(-2.57,y,z),.108,"alloy",6)
    p.box((3.75,1.31,1.33),(6.97,1.19,2.14),"olive",.198)
    p.box((3.37,1.92,1.27),(4.34,.097,1.61),"black",.041)
    p.warning(3.43,1.98,1.52)
    for x in (1.47,5.27):
        for z in (.706,1.84):
            p.screw(x,1.991,z,.093)
    for i in range(6):
        x=.26+i*.367
        p.box((x,1.17,2.825),(.168,.551,.32),"black",.07)
    p.cable([(-2.12,.98,.63),(-2.54,1.8,.409),(-2.36,2.245,.02),
             (-.54,2.365,.04),(.417,1.93,.638),(.69,1.786,.813)],.177)
    p.tube((-.23,2.26,.237),(.07,2.121,.398),.225,"alloy",12)
    p.box((8.72,.93,2.05),(3.029,1.992,1.84),"panel",.215)
    p.box((8.72,1.43,2.905),(3.076,1.04,.245),"black",.089)
    p.box((8.77,1.77,2.016),(3.15,.42,.239),"blued",.055)
    for x in (7.53,9.85):
        p.screw(x,2.024,2.019,.117)
    p.bind("j_reload")
    p.tube((6.3,1.49,1.78),(6.3,2.51,1.78),.18,"alloy",10,bevel=.041)
    p.tube((6.3,2.03,1.78),(6.3,2.62,1.78),.29,"black",14,bevel=.062)
    p.bind()
    # Parallel drive housing with a loom and bronze retaining collar.
    p.tube((.47,-1.62,1.67),(11.48,-1.62,1.67),.83,"panel",16,bevel=.138)
    for x in (.47,1.074,1.424,5.67,6.097,6.472,10.692):
        p.tube((x,-1.62,1.67),(x+.215,-1.62,1.67),.89,"black",16,bevel=.066)
    p.tube((1.37,-1.62,1.67),(1.57,-1.62,1.67),.904,"brass",16)
    p.cable([(-1.45,-1.09,2.65),(-1.6,-1.76,2.36),(-.86,-2.16,1.83),
             (.21,-2.284,1.82),(.61,-1.87,1.75)],.153)
    p.tube((10.42,0,2.01),(18.12,0,2.01),1.787,"panel",28,bevel=.142)
    for x,w,r,key in ((10.8,.68,2.034,"black"),(11.57,3.9,1.913,"alloy"),
                      (15.371,.536,1.983,"black"),(16.08,1.81,1.923,"blued"),
                      (17.938,.48,2.039,"panel")):
        p.tube((x,0,2.01),(x+w,0,2.01),r,key,28,bevel=.088)
    for i in range(18):
        a = i*tau/18
        y,z = cos(a)*1.903,2.01+sin(a)*1.903
        p.tube((11.73,y,z),(14.998,y,z),.123,"black",8,bevel=.031)
        p.tube((16.39,y,z),(17.65,y,z),.092,"panel",8)
        p.tube((18.21,y,z),(18.50,y,z),.114,"alloy",6)
    p.box((15.38,0,-.466),(6.42,2.115,.984),"rubber",.234)
    for x in (13.47,13.96,14.45,14.94,15.43,15.92,16.41,16.9,17.39):
        p.box((x,0,-.614),(.23,2.18,.88),"black",.075)
    # Guard bridge. Leave a channel between the feed and front post.
    p.box((6.207,0,3.722),(6.91,1.134,.69),"panel",.14)
    p.box((5.56,0,4.073),(5.424,.927,.156),"black",.049)
    for side in (-1,1):
        p.box((5.953,.626*side,3.751),(4.36,.281,.432),"black",.062)
        p.screw(4.09,.764*side,3.75,.111,side)
        p.screw(7.87,.764*side,3.75,.111,side)
    for x in (.06,2.102):
        p.box((x,.056,3.464),(.417,1.37,.397),"blued",.048)
    p.box((1.081,0,3.599),(1.749,1.135,.19),"olive",.043)
    p.box((1.137,0,3.702),(1.524,.86,.04),"dark",.018)
    for i in range(5):
        p.box((.622+.159*i,.087,3.731),(.054,.552-.043*i,.019),"tape")
    p.box((1.52,-.03,3.727),(.21,.573,.018),"amber")
    p.box((17.069,0,3.998),(1.014,.992,.363),"black",.093)
    p.sight(5.43,17.04,4.92,4.129)
    # A linked feed into a removable soft box. Cases and caps are
    # individual silhouettes in first person as well as in spectator view.
    p.bind("tag_clip")
    p.box((8.66,0,-2.36),(4.6,4.14,4.58),"olive",0.31)
    p.box((8.66,0,-0.23),(4.87,4.27,0.65),"black",0.16)
    p.box((8.66,0,-4.41),(4.66,4.21,0.62),"panel",0.16)
    for x in (7.07,10.03):
        p.box((x,0,-2.29),(0.42,4.24,4.65),"black",0.1)
    for side in (-1,1):
        p.warning(8.57,2.095*side,-2.19)
        p.box((8.65,2.12*side,-0.36),(1.2,0.26,0.71),"alloy",0.076)
    p.bind()
    p.feed(True)
    # The two collars are open webs. Cut light gaps between the six
    # tubes so the changing silhouettes read in motion and in a replay.
    p.bind("tag_barrel_rotate")
    p.tube((18.11,0,2.01),(34.97,0,2.01),.371,"blued",16)
    p.tube((18.41,0,2.01),(19.269,0,2.01),1.949,"black",30,bevel=.097)
    p.tube((19.06,0,2.01),(19.39,0,2.01),1.874,"alloy",30,bevel=.063)
    for x,w in ((24.71,.721),(33.795,.49)):
        p.breech(x-w/2,x+w/2,0,2.01,2.031,1.71,"black",30)
        p.breech(x-.155,x-.035,0,2.01,2.052,2.004,"alloy",30)
        p.tube((x-w/2,0,2.01),(x+w/2,0,2.01),.662,"black",12,bevel=.064)
    for i in range(6):
        a = i*tau/6 + tau/4
        y,z = cos(a)*1.48,2.01+sin(a)*1.48
        p.tube((19.05,y,z),(35.824,y,z),.381,"alloy",16,bevel=.039)
        p.tube((19.33,y,z),(21.873,y,z),.488,"blued",14,.411,.052)
        for x in (20.325,20.795,21.265):
            p.tube((x,y,z),(x+.143,y,z),.497,"panel",14,bevel=.036)
        for x,w in ((24.71,.784),(33.795,.576)):
            p.tube((x,0,2.01),(x,y,z),w*.376,"panel",8)
            p.tube((x-w/2,y,z),(x+w/2,y,z),.549,"panel",14,bevel=.045)
            cy,cz = cos(a+tau/12),sin(a+tau/12)
            p.tube((x,cy*1.674,2.01+cz*1.674),(x-w*.1,cy*2.114,2.01+cz*2.114),.133,"silver",6)
            p.tube((x,cy*2.11,2.01+cz*2.11),(x-w*.09,cy*2.168,2.01+cz*2.168),.074,"dark",6)
        p.tube((33.782,y,z),(34.66,y,z),.423,"blued",16,bevel=.042)
        p.tube((35.359,y,z),(35.634,y,z),.451,"black",16,bevel=.034)
        p.breech(35.61,36.16,y,z,.439,.235,"panel",16)
        p.tube((35.74,y,z),(35.79,y,z),.241,"dark",12)
    p.emit(out,"bw_rotary",.897,(-10.59,0,-1.62))


def cylinder(out):
    p = Arm()
    p.socket("tag_flash",(15.54,0,1.53))
    p.socket("tag_brass",(2.41,0,1.53))
    p.socket("j_front_end_reload",(6.093,0,0.31))
    p.socket("j_grenade_round",(3.19338,-4.25318,1.533))
    p.socket("j_brass_round",(2.37125,-2.19128,1.533))
    # A single closed six-round packet is seated inside the world
    # cylinder at rest. Only the spent packet is a hand-only prop.
    p.view_only = {"j_brass_round"}
    p.optional = {"j_grenade_round"}
    p.rest_pose = {"j_grenade_round": (3.39938, 0, 1.533)}
    # Telescoping stock with a padded comb and textured shoulder stop.
    p.box((-9.35,0,0.23),(1.04,1.69,4.42),"rubber",0.26)
    p.box((-8.81,0,0.48),(0.45,1.58,3.98),"olive",0.11)
    p.tube((-8.85,0,0.85),(-1.28,0,0.85),0.73,"black",18,bevel=0.11)
    p.tube((-8.72,0,0.85),(-4.59,0,0.85),0.85,"sand",16,bevel=0.15)
    p.tube((-8.8,0,-1.34),(-4.47,0,0.7),0.43,"olive",10)
    p.box((-6.19,0,1.57),(5.5,1.67,0.74),"rubber",0.17)
    for i in range(6):
        p.box((-9.867,0,-1.1+i*0.52),(0.13,1.19,0.195),"black",0.042)
    for side in (-1,1):
        p.screw(-8.74,0.8*side,1.13,0.155,side)
        p.screw(-8.74,0.8*side,-1.02,0.142,side)

    p.grip(-0.15,0.13)
    p.box((0.52,0,1.1),(3.96,2.13,2.34),"olive",0.26)
    p.box((1.67,0,1.35),(1.37,2.42,2.41),"black",0.18)
    p.box((0.04,0,2.1),(2.62,1.81,0.9),"sand",0.15)
    p.tube((1.48,0,-0.32),(2.91,0,-0.32),1.81,"black",24,2.69,0.12)
    p.tube((2.61,0,-0.32),(2.96,0,-0.32),2.81,"alloy",28,bevel=0.065)
    p.tube((2.37,0,-0.32),(2.68,0,-0.32),2.68,"panel",28,bevel=0.06)
    for side in (-1,1):
        p.box((0,side*1.092,1.24),(2.24,0.18,1.23),"panel",0.064)
        p.screw(-0.74,side*1.198,0.92,0.117,side)
        p.screw(0.61,side*1.198,1.47,0.207,side)
        p.tube((0.61,side*1.27,1.47),(-0.17,side*1.29,1.15),0.127,"black",10,bevel=0.03)
        p.tube((-0.41,1.196*side,1.63),(-0.41,1.214*side,1.63),0.084,"red",12)
        p.tube((0.01,1.196*side,1.71),(0.01,1.214*side,1.71),0.071,"ceramic",12)

    # A pivoted six-chamber drum. The rear pivots clear of the chamber
    # face as the supporting hand drops for the reload.
    p.bind("j_front_end_reload")
    p.tube((2.94,0,-0.32),(8.3,0,-0.32),1.69,"black",24,bevel=0.1)
    for i in range(6):
        a = i*tau/6
        y,z = 1.845*sin(a),-0.32+1.845*cos(a)
        p.tube((3.01,y,z),(8.12,y,z),1.02,"panel",16,bevel=0.1)
        p.tube((3.36,y,z),(7.65,y,z),1.065,"olive",16,bevel=0.08)
        p.tube((3.72,y,z),(3.98,y,z),1.101,"black",16)
        p.tube((7.02,y,z),(7.27,y,z),1.101,"black",16)
        p.breech(2.98,3.37,y,z,1.017,0.835,"alloy",16)
        for t in (a-0.14,a+0.14):
            cy,cz = 2.85*sin(t),-0.32+2.85*cos(t)
            p.tube((4.19,cy,cz),(6.86,cy,cz),0.097,"panel",8,bevel=0.035)
        cy,cz = 2.37*sin(a+tau/12),-0.32+2.37*cos(a+tau/12)
        p.tube((3.14,cy,cz),(7.72,cy,cz),0.135,"black",10)
    p.tube((3.07,0,-0.32),(3.4,0,-0.32),2.93,"black",32,bevel=0.07)
    p.tube((7.61,0,-0.32),(8.04,0,-0.32),2.93,"alloy",32,bevel=0.085)
    p.tube((7.71,0,-0.32),(7.83,0,-0.32),2.955,"amber",32)

    # A single carrier brings six rounds to the exposed cylinder.
    # The upper round follows the hand. Keep each of the five other
    # chambers on the same circular pitch as the drum.
    for fresh, joint in ((False, "j_brass_round"), (True, "j_grenade_round")):
        p.bind(joint)
        # Bind both carriers in the original off-centre hand positions.
        # The mounted motion brings their upper chamber onto the bore.
        origin = p.slots[joint][1]
        face = 2.98 if fresh else 2.37
        p.breech(face-.031, face+.082,origin,-.32,2.742,2.584,"black",32)
        p.breech(face-.044, face+.093,origin,-.32,1.228,.673,"panel",24)
        for i in range(6):
            a = i*tau/6
            y,z = origin+1.845*sin(a),-.32+1.845*cos(a)
            mid = a+tau/12
            p.tube((face+.049,origin+1.079*sin(mid),-.32+1.079*cos(mid)),
                   (face+.049,origin+2.645*sin(mid),-.32+2.645*cos(mid)),
                   .099,"black",8)
            p.breech(face-.019,face+.124,y,z,.905,.783,"alloy",16)
            p.tube((face,y,z),(face+1.48,y,z),.811,"brass",16,bevel=.049)
            p.tube((face-.042,y,z),(face+.155,y,z),.253,"dark",12)
            p.tube((face-.055,y,z),(face+.004,y,z),.182,"alloy",12)
            p.tube((face-.061,y,z),(face+.013,y,z),.069,"dark" if not fresh else "brass",10)
            if fresh:
                p.tube((face+1.44,y,z),(face+2.931,y,z),.782,"black",16,.676,.094)
                p.tube((face+2.21,y,z),(face+2.59,y,z),.753,"amber",16,.72)
                p.tube((face+2.83,y,z),(face+3.33,y,z),.68,"sand",16,.31,.092)
            else:
                p.breech(face+1.469,face+1.625,y,z,.81,.736,"brass",16)
    p.bind()

    # The recoil plate and cradle stay with the stock. Let the front
    # assembly pivot clear instead of passing the drum through a fixed rail.
    p.box((1.343,0,2.77),(2.357,1.27,0.435),"black",0.102)
    for side in (-1,1):
        p.box((4.115,side*2.997,0.31),(4.311,0.204,0.924),"olive",0.096)
        p.box((4.204,side*3.108,0.318),(2.738,0.064,0.49),"panel",0.046)
        p.tube((2.347,side*1.873,0.31),(2.347,side*3.097,0.31),0.452,"black",18,bevel=0.052)
        p.tube((6.093,side*2.731,0.31),(6.093,side*3.169,0.31),0.612,"black",22,bevel=0.065)
        p.tube((6.093,side*3.117,0.31),(6.093,side*3.213,0.31),0.431,"alloy",22,bevel=0.035)
        p.screw(6.093,side*3.212,0.31,0.223,side)
    p.box((1.37,0,3.02),(1.72,1.12,0.32),"panel",0.065)
    p.tube((0.36,-0.47,2.99),(0.36,0.47,2.99),0.152,"alloy",12)
    for i in range(4):
        p.box((0.73+0.29*i,0,3.201),(0.12,0.95,0.17),"black",0.034)
    p.bind("j_front_end_reload")
    p.box((7.823,0,2.79),(9.498,1.27,0.435),"black",0.102)
    p.ladder(7.85,9.248,3.05)
    p.range_sight(8.48,12.68,4.2,3.29)
    p.box((8.54,0,0.77),(0.96,2.68,3.82),"olive",0.19)
    p.tube((8.07,0,-0.32),(9.19,0,-0.32),1.49,"black",20,1.26,0.086)
    p.tube((8.78,0,1.53),(13.26,0,1.53),1.27,"alloy",22,bevel=0.146)
    p.breech(12.96,15.54,0,1.53,1.098,0.807,"black",24)
    p.breech(15.31,15.57,0,1.53,1.164,0.862,"alloy",24)
    p.tube((13.26,0,1.53),(13.39,0,1.53),0.847,"dark",24)
    for x in (9.13,9.42,12.74,13.87,14.31):
        p.breech(x,x+0.19,0,1.53,1.34 if x<13 else 1.176,1.06,"black",22)
    p.box((11.31,0,0.28),(4.57,2.23,1.52),"sand",0.215)
    for side in (-1,1):
        p.box((11.15,side*1.072,1.43),(4.27,0.645,2.02),"sand",0.21)
        p.box((11.14,side*1.405,1.65),(3.81,0.085,0.53),"dark",0.027)
        for i in range(6):
            p.box((9.74+i*0.565,1.46*side,1.68),(0.205,0.105,0.632),"olive",0.026)
        p.warning(10.96,1.405*side,0.91)
        p.screw(8.47,1.34*side,1.93,0.174,side)
        p.screw(8.47,1.38*side,-0.22,0.216,side)
        p.screw(12.79,1.38*side,0.83,0.132,side)
    for x in (9.35,9.83,10.31,10.79,11.27,11.75,12.23,12.71):
        p.box((x,0,-0.21),(0.245,2.38,0.754),"rubber",0.077)
    p.emit(out,"bw_cylinder",0.96,(-8.66,0,-1.46))


if __name__ == "__main__":
    dest = Path(sys.argv[sys.argv.index("--")+1])
    rotary(dest)
    cylinder(dest)
