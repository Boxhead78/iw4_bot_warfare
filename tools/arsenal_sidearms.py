"""Original animated sidearm art. Coordinates are relative to IW4 hand poses.

Run with Blender in background mode. World and first-person models keep
the same silhouette, worn finish, magazine motion and HUD artwork.
"""
from pathlib import Path
import sys
from math import cos, sin, tau

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strike_loadout import Arm, FINISH  # noqa: E402

FINISH.update({
    "blued": ((0.039, 0.045, 0.051), 0.47, 0.34),
    "machined": ((0.095, 0.105, 0.115), 0.51, 0.36),
    "walnut": ((0.096, 0.045, 0.021), 0.19, 0.52),
    "carved": ((0.043, 0.022, 0.012), 0.17, 0.56),
})


def card(obj, out, name, omit, ratio=2):
    """Render a class card and HUD silhouette from the equipped mesh."""
    scene = bpy.context.scene
    geom = obj.data
    # Keep optional attachments out of the default card. The source rig
    # remains unchanged for animation and UV work.
    working = geom.copy()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(working)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in omit], context="VERTS")
    bm.to_mesh(working)
    bm.free()
    obj.data = working
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    settings = scene.world.node_tree.nodes["Background"].inputs
    settings["Color"].default_value = (0.36, 0.42, 0.48, 1)
    settings["Strength"].default_value = 0.57

    def add(data):
        new = bpy.data.objects.new(data.name, data)
        bpy.context.collection.objects.link(new)
        return new

    camera = add(bpy.data.cameras.new("Equipment view"))
    camera.data.type = "ORTHO"
    scene.camera = camera
    center = sum((Vector(p) for p in obj.bound_box), Vector()) / 8
    extent = max(obj.dimensions)
    for i, (direction, energy, size, tint) in enumerate((
        ((1.2, 1.85, 2.7), 158, 1.85, (1.0, 0.95, 0.83)),
        ((-2.0, 0.4, 1.0), 42, 1.25, (0.77, 0.88, 1.0)),
        ((-0.8, -1.6, 1.8), 144, 0.6, (0.82, 0.89, 1.0)),
        ((0.1, 1.5, -1.1), 18, 1.4, (1.0, 0.91, 0.76)),
    )):
        light = add(bpy.data.lights.new(f"Panel {i}", "AREA"))
        light.location = center + Vector(direction)*extent
        light.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = energy * extent**2
        light.data.size = size * extent
        light.data.color = tint

    def render(prefix, direction, width, height, margin, roll=0):
        view = Vector(direction).normalized()
        rotation = (-view).to_track_quat("-Z", "Y")
        if roll:
            from mathutils import Quaternion
            rotation = rotation @ Quaternion((0, 0, 1), roll)
        camera.rotation_euler = rotation.to_euler()
        coords = [rotation.inverted() @ v.co for v in working.vertices]
        low, high = (Vector([op(c[k] for c in coords) for k in range(3)]) for op in (min, max))
        camera.location = rotation @ ((high + low) * 0.5) + view * (extent * 3)
        camera.data.clip_end = extent * 6
        # The top label and first description line occupy part of the
        # 2:1 frame. Leave room even for tall magazines and compact guns.
        vertical = max(1.275, margin) if prefix == "card_" else margin
        camera.data.ortho_scale = max((high.x-low.x)*margin, (high.y-low.y)*width/height*vertical)
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.filepath = str(out / (prefix + name + ".png"))
        bpy.ops.render.render(write_still=True)

    # Match the inventory's soft shadow beneath the receiver. Composite
    # only the new class portraits. HUD silhouettes and unlock emblems
    # have a different background and keep a clean alpha edge.
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    frame = tree.nodes.new("CompositorNodeRLayers")
    fade = tree.nodes.new("CompositorNodeMath")
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 0.52
    tree.links.new(frame.outputs["Alpha"], fade.inputs[0])
    blur = tree.nodes.new("CompositorNodeBlur")
    blur.filter_type = "FAST_GAUSS"
    blur.size_x, blur.size_y = 16, 16
    tree.links.new(fade.outputs[0], blur.inputs[0])
    shift = tree.nodes.new("CompositorNodeTranslate")
    shift.inputs[1].default_value = 4
    shift.inputs[2].default_value = -10
    tree.links.new(blur.outputs[0], shift.inputs[0])
    shade = tree.nodes.new("CompositorNodeSetAlpha")
    shade.inputs[0].default_value = (0, 0, 0, 1)
    tree.links.new(shift.outputs[0], shade.inputs[1])
    over = tree.nodes.new("CompositorNodeAlphaOver")
    tree.links.new(shade.outputs[0], over.inputs[1])
    tree.links.new(frame.outputs["Image"], over.inputs[2])
    tree.links.new(over.outputs[0], tree.nodes.new("CompositorNodeComposite").inputs[0])
    scene.render.use_compositing = True
    render("card_", (-0.355, 1, 0.105), 512, 256, 1.105)
    scene.render.use_compositing = False
    scene.use_nodes = False
    # The promotion queue displays a square sprite. Keep the receiver's
    # proportions with a separate three-quarter angle for this layout.
    render("unlock_", (-0.5, 1, 0.172), 128, 128, 1.07, 0.27)
    plain = bpy.data.materials.new("Silhouette")
    plain.use_nodes = True
    graph = plain.node_tree
    graph.links.new(graph.nodes.new("ShaderNodeEmission").outputs[0], graph.nodes["Material Output"].inputs[0])
    for i in range(len(working.materials)):
        working.materials[i] = plain
    scene.cycles.samples = 3
    render("hud_", (0, 1, 0), 256, 256 // ratio, 1.06)
    obj.data = geom
    bpy.data.meshes.remove(working)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


class Equipment(Arm):
    optional = {"tag_silencer", "tag_red_dot", "tag_xmags"}
    visible = set()

    def portraits(self, obj, out, name):
        omit = set()
        for i, (start, tag) in enumerate(self.markers):
            if tag in getattr(self, "view_only", ()) or (tag in self.optional and tag not in self.visible):
                end = self.markers[i+1][0] if i+1 < len(self.markers) else len(self.vertices)
                omit.update(range(start, end))
        card(obj, out, name, omit, self.ratio)

    def skin(self, out, name, scale, offset, ratio=2, resolution=1024):
        self.ratio = ratio
        self.emit(out, name, scale, offset, picture=self.portraits, resolution=resolution)

    def side(self, points, width, key, center=0):
        self.plate([(x, center - width/2, z) for x, z in points], (0, width, 0), key)

    def ribbon(self, a, b, span, width, key, center=0):
        x1, z1 = a
        x2, z2 = b
        n = Vector((z1-z2, x2-x1)).normalized()*(span/2)
        self.side([(x1-n.x,z1-n.y), (x2-n.x,z2-n.y), (x2+n.x,z2+n.y), (x1+n.x,z1+n.y)],
                  width, key, center)

    def disc(self, x, y, z, radius, sign, key="machined"):
        self.tube((x,y,z), (x,y+sign*0.042,z), radius, key, 18, bevel=0.012)
        self.ribbon((x-radius*0.54,z-radius*0.39), (x+radius*0.54,z+radius*0.39),
                    0.021, 0.006, "dark", y+sign*0.042)


def service(out):
    p = Equipment()
    p.parents = {"tag_xmags": "tag_clip"}
    for tag, pos in (
        ("tag_flash", (4.72, 0, 1.19)), ("tag_brass", (-0.5, -0.29, 1.45)),
        ("tag_clip", (-1.47, 0.08, -1.36)), ("j_bolt", (-1.23, 0.074, 1.676)),
        ("tag_xmags", (-2.03,0,-3.39)), ("tag_silencer",(4.53,0,1.19)),
    ):
        p.socket(tag, pos)

    # Sloped walnut panels with a broken diamond texture and flush medallions.
    p.side([(-2.51,0.65),(0.06,0.62),(-1.28,-3.32),(-3.11,-3.32),
            (-3.27,-3.1),(-2.31,-0.45)], 0.96, "blued")
    for s in (-1, 1):
        p.side([(-2.025,-0.22),(-0.45,-0.22),(-1.46,-3.13),(-2.96,-3.13)],
               0.25, "walnut", s*0.485)
        for i in range(8):
            x = -1.91 + 0.155*i
            p.ribbon((x,-0.34), (x-0.888,-2.974), 0.031, 0.014, "carved", s*0.612)
        for i in range(16):
            z = -0.45 - i*0.145
            x = -1.175 + z*0.341
            p.ribbon((x-0.581,z-0.182), (x+0.578,z+0.128), 0.026, 0.014, "carved", s*0.613)
        for x,z in [(-1.32,-0.51),(-2.126,-2.834)]:
            p.tube((x,0.605*s,z),(x,0.642*s,z),0.175,"carved",16)
            p.disc(x, 0.641*s, z, 0.102, s)
        p.disc(-1.79, 0.617*s, -1.654, 0.249, s, "brass")
        p.disc(-0.295,0.482*s,-0.234,0.117,s,"panel")
    p.ribbon((-2.20,-0.32), (-3.16,-3.153), 0.255, 0.86, "rubber")
    for i in range(14):
        z = -0.95 - i*0.147
        p.box((-2.226+z*0.337,0,z), (0.153,0.82,0.068), "black", 0.017)

    # The thumbnail includes the same undercut, overhang and bridge as the view.
    rail = [(-3.133,0.59),(-2.8,0.735),(1.85,0.735),(3.1,0.618),(3.1,0.29),
            (2.96,0.185),(1.64,0.159),(1.27,0.038),(-2.135,-0.152),(-2.506,0.29)]
    p.side(rail, 1.052, "blued")
    p.box((0.524,0,0.644),(5.031,1.07,0.160),"black",0.033)
    p.tube((2.19,0,0.668),(4.33,0,0.668),0.312,"panel",20,0.29,0.068)
    p.side([(-3.366,0.625),(-2.28,0.339),(-2.16,-0.006),(-3.013,0.101),(-3.426,0.462)],
           0.51,"panel")
    p.side([(0.02,0.199),(1.46,0.215),(1.58,0.106),(1.592,-0.461),(1.464,-0.674),
            (1.281,-0.737),(-0.374,-0.691),(-0.39,-0.565),(1.17,-0.584),(1.34,-0.492),
            (1.419,-0.319),(1.39,0.085),(0.09,0.039)],0.403,"panel")
    p.side([(0.47,0.121),(0.292,-0.195),(0.357,-0.39),(0.51,-0.54),(-0.082,-0.54),
            (-0.033,0.127)],0.273,"machined")
    for z in (-0.07,-0.235,-0.398):
        for s in (-1,1):
            p.tube((0.132,0.13*s,z),(0.132,0.149*s,z),0.062,"dark",12)
    p.box((-1.95,0.564,0.477),(1.0,0.205,0.202),"panel",0.064)
    p.box((-1.407,0.557,0.286),(0.74,0.173,0.162),"black",0.042)
    p.box((0.02,0.592,0.477),(1.386,0.224,0.193),"blued",0.048)
    for i in range(5):
        p.box((-2.247+i*0.098,0.674,0.501),(0.05,0.049,0.107),"alloy",0.014)
    p.disc(0.58,0.621,0.4,0.143,1,"blued")
    p.disc(-2.057,0.486,0.151,0.123,1)
    p.disc(-2.206,-0.494,0.348,0.11,-1)
    p.ribbon((-2.59,0.84), (-3.13,1.35), 0.286, 0.28, "black")
    p.ribbon((-3.10,1.32), (-3.359,1.279), 0.174, 0.368, "alloy")
    for i in range(5):
        p.box((-3.357+i*0.061,0,1.38+i*0.009),(0.027,0.341,0.042),"panel")
    p.disc(-2.703,0.141,0.902,0.112,1,"panel")

    # The animated slide has a curved crown, a stepped nose and milled flanks.
    p.bind("j_bolt")
    def crown(x, w, low, top):
        return [(x,-w,low),(x,w,low),(x,w,1.525),(x,w*0.88,1.66),
                (x,w*0.67,top-0.031),(x,w*0.38,top),(x,-w*0.38,top),
                (x,-w*0.67,top-0.031),(x,-w*0.88,1.66),(x,-w,1.525)]
    p.solid([crown(x,w,low,top) for x,w,low,top in (
        (-2.625,0.454,0.771,1.726),(-2.54,0.545,0.65,1.785),
        (1.97,0.545,0.65,1.785),(2.103,0.523,0.727,1.769),
        (4.256,0.514,0.73,1.763),(4.36,0.423,0.734,1.667))],"blued")
    p.box((-2.611,0,1.114),(0.081,0.591,0.704),"black",0.061)
    p.tube((-2.631,0,1.205),(-2.706,0,1.205),0.195,"panel",16,bevel=0.023)
    p.tube((-2.706,0,1.205),(-2.714,0,1.205),0.115,"dark",16)
    p.tube((-2.72,0,1.205),(-2.745,0,1.205),0.065,"machined",16)
    for s in (-1,1):
        for group, start, n in [(0,-2.39,11),(1,3.036,7)]:
            y = s*(0.544 if not group else 0.512)
            for i in range(n):
                x = start+i*0.137
                p.ribbon((x,0.778),(x+0.208,1.495),0.069,0.034,"black",y)
                p.ribbon((x+0.037,0.78),(x+0.245,1.491),0.013,0.036,"machined",y)
        p.box((0.142,0.545*s,0.797),(2.459,0.011,0.044),"panel")
    p.box((-0.162,-0.487,1.418),(1.361,0.158,0.479),"dark",0.043)
    p.box((-0.148,-0.504,1.459),(1.151,0.141,0.341),"machined",0.059)
    p.box((-0.145,0,1.768),(1.187,0.53,0.081),"machined",0.032)
    p.tube((4.266,0,1.205),(4.462,0,1.205),0.452,"black",20,bevel=0.031)
    p.breech(4.427,4.562,0,1.205,0.318,0.187,"machined",24)
    p.tube((4.461,0,1.205),(4.467,0,1.205),0.196,"dark",22)
    # The USP's aimed pose puts the axis just above the crown. Match
    # the small notch of the stock sidearm and keep all three dots visible.
    p.box((-2.15,0,1.751),(0.624,0.784,0.105),"black",0.029)
    for s in (-1,1):
        p.side([(-2.469,1.788),(-2.493,1.964),(-2.411,1.996),
                (-2.133,1.996),(-1.949,1.79)],0.146,"black",0.168*s)
        p.tube((-2.48,0.155*s,1.92),(-2.509,0.155*s,1.92),0.026,"light",14)
    p.side([(3.776,1.71),(3.957,1.98),(4.171,1.98),(4.171,1.71)],0.099,"black")
    p.tube((3.946,0,1.913),(3.892,0,1.913),0.034,"light",14)
    p.bind("tag_clip")
    p.ribbon((-1.17,-0.11),(-2.179,-3.292),1.321,0.694,"alloy")
    p.box((-2.132,0,-3.335),(1.831,0.928,0.19),"black",0.05)
    p.bind("tag_xmags")
    p.box((-2.189,0,-3.58),(1.805,0.938,0.476),"rubber",0.093)
    p.bind("tag_silencer")
    for x,end,r,key in [(4.31,4.92,0.427,"machined"),(4.69,5.55,0.647,"panel"),
                        (5.437,9.23,0.631,"black"),(9.14,9.321,0.552,"panel")]:
        p.tube((x,0,1.205),(end,0,1.205),r,key,24,bevel=0.056)
    for i in range(5):
        x = 4.774+0.138*i
        p.tube((x,0,1.205),(x+0.061,0,1.205),0.667,"rubber",22)
    # Lower the receiver without changing the bind points used by the
    # hand animation for the magazine and moving slide.
    p.vertices = [(x, y, z - 0.151) for x,y,z in p.vertices]
    p.slots.update(tag_flash=(4.72,0,1.054), tag_brass=(-0.5,-0.29,1.299))
    p.skin(out, "bw_service", 0.836, (-8.41,0,-0.614))


if __name__ == "__main__":
    service(Path(sys.argv[sys.argv.index("--")+1]))
