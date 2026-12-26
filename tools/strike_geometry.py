"""Build the field assets from licensed or original geometry in headless Blender.

The Shepherd input is by vinish.dev, CC BY 4.0. See assets/strike/Attribution.md.
Only the pinned input is imported. No game models or textures are read.
"""

import hashlib
import json
from pathlib import Path
import struct
import sys

DOG_SHA = "87ae275179dbcb714afbcf04edc8c23c870d2443eaf13a97ec81e1e0dabd3e93"
SCALE = 39.37007874
CLIPS = ("Idle", "Run", "Trot", "Bark")
NAME = "bw_hound"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def source_blob(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DOG_SHA:
        raise ValueError("Unexpected Shepherd source")
    length, = struct.unpack_from("<I", raw, 12)
    model = json.loads(raw[20:20+length])
    if model["asset"]["extras"]["license"] != "CC BY 4.0":
        raise ValueError("Missing license")
    return model, raw[28+length:]


def rig(model):
    """The input uses local translations, identity bind rotations and +Z forward."""
    result = []
    for i, index in enumerate(model["skins"][0]["joints"]):
        src = model["nodes"][index]
        if i != index or any(k in src for k in ("rotation", "matrix", "scale")):
            raise ValueError("Unexpected rig")
        x, y, z = src.get("translation", [0, 0, 0])
        node = dict(name=src["name"].lower() if i else "tag_origin",
                    translation=[k * SCALE for k in (z, y, -x)])
        if src.get("children"):
            node["children"] = src["children"]
        result.append(node)
    # XModel adds the glTF-to-engine X rotation to the root. IW4 script
    # models animate relative to an identity tag_origin. Cancel the basis
    # rotation there and author the remaining offsets in local IW4 axes.
    result[0]["rotation"] = [-2**-0.5, 0, 0, 2**-0.5]
    return result


def animate(path, clip, model, blob, nodes):
    """Compile the local pose tracks to IW4 XAnim v18, with an explicit seam sample."""
    import numpy as np

    def samples(index):
        a = model["accessors"][index]
        v = model["bufferViews"][a["bufferView"]]
        shape = (a["count"], {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]])
        if a["componentType"] != 5126:
            raise ValueError("Expected floating-point keys")
        return np.ndarray(shape, "<f4", blob, v.get("byteOffset", 0) + a.get("byteOffset", 0),
                          strides=(v.get("byteStride", 4 * shape[1]), 4))

    anim = next(a for a in model["animations"] if a["name"] == clip)
    tracks = {}
    fps = 25
    duration = max(samples(s["input"])[-1, 0] for s in anim["samplers"])
    frames = int(round(duration * fps))
    times = np.arange(frames + 1) / fps
    for channel in anim["channels"]:
        target = channel["target"]
        sampler = anim["samplers"][channel["sampler"]]
        knots = samples(sampler["input"])[:, 0]
        values = samples(sampler["output"])
        key = (target["node"], target["path"])
        tracks[key] = np.stack([np.interp(times, knots, col) for col in values.T], axis=1)
    # The stride must not translate the actor twice.
    # GSC movement follows the route. The clip retains vertical weight transfer.
    buf = bytearray(struct.pack("<HHHBBH", 18, frames, len(nodes), 1, 0, fps))
    buf.extend(bytes(2 * ((len(nodes) + 7) // 8)))
    for node in nodes:
        buf.extend(node["name"].encode("ascii") + b"\0")
    for i, node in enumerate(nodes):
        rot = tracks.get((i, "rotation"))
        if rot is None:
            buf.extend(struct.pack("<H", 0))
        else:
            rot = rot / np.linalg.norm(rot, axis=1, keepdims=True)
            xyz = rot[:, [2, 0, 1]] * np.where(rot[:, 3:4] >= 0, 1, -1)
            xyz[-1] = xyz[0]
            buf.extend(struct.pack("<H", frames + 1))
            buf.extend(np.rint(xyz * 32767).astype("<i2").tobytes())
        x, z, my = node["translation"]
        if i == 0:
            pos = np.array(tracks[(0, "translation")][:, [2, 0, 1]]) * SCALE
            pos[-1] = pos[0]
            lo, size = pos.min(axis=0), np.ptp(pos, axis=0)
            q = np.rint((pos - lo) / np.where(size == 0, 1.0, size) * 65535)
            buf.extend(struct.pack("<HB6f", frames + 1, 0, *lo, *size))
            buf.extend(q.astype("<u2").tobytes())
        else:
            buf.extend(struct.pack("<H3f", 1, x, -my, z))
    buf.extend(b"\0")
    save(path, buf)


def geometry(path, groups, nodes=None):
    """A small glTF with baked transforms, reference material names and optional skin."""
    doc = dict(asset=dict(version="2.0"), nodes=[], meshes=[], materials=[], accessors=[],
               scenes=[dict(nodes=[])], scene=0, buffers=[], bufferViews=[])
    blob = bytearray()

    def attr(values, kind, fmt, typ, limits=False):
        while len(blob) % 4:
            blob.append(0)
        index = len(doc["accessors"])
        binary = struct.pack("<" + str(len(values)) + fmt, *values)
        doc["bufferViews"].append(dict(buffer=0, byteLength=len(binary), byteOffset=len(blob)))
        blob.extend(binary)
        count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[kind]
        desc = dict(bufferView=index, count=len(values) // count, type=kind, componentType=typ)
        if limits:
            desc.update(min=[min(values[k::count]) for k in range(count)],
                        max=[max(values[k::count]) for k in range(count)])
        doc["accessors"].append(desc)
        return index

    if nodes:
        doc["nodes"] = [dict(n, translation=[n["translation"][0], -n["translation"][2], n["translation"][1]])
                        if i else n for i, n in enumerate(nodes)]
        transforms = []
        offsets = {}
        # A sideways feed has a single quarter turn at its first joint.
        # Its descendants keep local positions along X. Inverse binds use
        # the absolute rotation, including the root's -90 degree X turn.
        sideways = set()
        for i, node in enumerate(nodes):
            if node.get("cross_feed"):
                del doc["nodes"][i]["cross_feed"]
                doc["nodes"][i]["rotation"] = [0, 0, 2**-0.5, 2**-0.5]
            elif i in sideways:
                x, y, z = doc["nodes"][i]["translation"]
                doc["nodes"][i]["translation"] = [y, -x, z]
            offset = tuple(a + b for a, b in zip(offsets.get(i, (0, 0, 0)), node["translation"]))
            offsets.update({k: offset for k in node.get("children", [])})
            x, y, z = offset
            if node.get("cross_feed") or i in sideways:
                sideways.update(node.get("children", []))
                transforms.extend([0, -1, 0, 0, 0, 0, 1, 0, -1, 0, 0, 0, z, x, -y, 1])
            else:
                transforms.extend([1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, -x, z, -y, 1])
        doc["skins"] = [dict(joints=list(range(len(nodes))), skeleton=0,
                             inverseBindMatrices=attr(transforms, "MAT4", "f", 5126))]
        doc["scenes"][0]["nodes"].append(0)
    primitives = []
    for material, source in groups.items():
        # Several independently hidden surfaces may share one material.
        if isinstance(material, tuple):
            material, _ = material
        positions, normals, coords, joints, weights, faces = [], [], [], [], [], []
        entries = {}
        for xyz, normal, uv, skin in source:
            key = xyz, normal, uv, skin
            if key not in entries:
                entries[key] = len(entries)
                positions.extend(xyz)
                normals.extend(normal)
                coords.extend(uv)
                if nodes:
                    joints.extend(group for group, value in skin)
                    weights.extend(value for group, value in skin)
            faces.append(entries[key])
        if len(entries) >= 65535 or len(faces) % 3 or not faces:
            raise ValueError("Invalid surface size")
        attrs = dict(POSITION=attr(positions, "VEC3", "f", 5126, True),
                     NORMAL=attr(normals, "VEC3", "f", 5126),
                     TEXCOORD_0=attr(coords, "VEC2", "f", 5126))
        if nodes:
            attrs.update(JOINTS_0=attr(joints, "VEC4", "H", 5123), WEIGHTS_0=attr(weights, "VEC4", "f", 5126))
        primitives.append(dict(indices=attr(faces, "SCALAR", "H", 5123),
                               attributes=attrs, material=len(doc["materials"]), mode=4))
        doc["materials"].append(dict(name=material))
        print(path.name, material, len(entries), "vertices", len(faces) // 3, "triangles")
    doc["meshes"].append(dict(primitives=primitives, name=path.stem))
    doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
    doc["nodes"].append(dict(mesh=0, name=path.stem, **({"skin": 0} if nodes else {})))
    blob.extend(bytes(-len(blob) % 4))
    doc["buffers"].append(dict(byteLength=len(blob)))
    payload = json.dumps(doc, separators=(",", ":")).encode("ascii")
    payload += b" " * (-len(payload) % 4)
    header = struct.pack("<4sIII4s", b"glTF", 2, len(payload) + len(blob) + 28, len(payload), b"JSON")
    save(path, header + payload + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def decimate(obj, count):
    import bpy
    modifier = obj.modifiers.new("Reduce field mesh", "DECIMATE")
    modifier.ratio = min(1.0, count / len(obj.data.polygons))
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.ops.object.shade_smooth()


def bake(obj, out, resolution, *, unwrap=None):
    """Render material color including vertex markings to a UV set shared by all LODs."""
    import bpy
    context = bpy.context
    if unwrap:
        unwrap(obj.data)
    else:
        uv = obj.data.uv_layers.new(name="field_bake")
        obj.data.uv_layers.active = uv
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.16, island_margin=0.005, area_weight=0.3)
        bpy.ops.object.mode_set(mode="OBJECT")
    uv = obj.data.uv_layers["field_bake"]
    image = bpy.data.images.new("field_albedo", width=resolution, height=resolution, alpha=False)
    image.colorspace_settings.name = "sRGB"
    for slot in obj.material_slots:
        graph = slot.material.node_tree
        for tex in list(graph.nodes):
            if tex.type == "VERTEX_COLOR":
                tex.layer_name = "Col"
            if tex.type == "TEX_IMAGE" and not tex.inputs["Vector"].is_linked:
                src = graph.nodes.new("ShaderNodeUVMap")
                src.uv_map = obj.data.uv_layers[0].name
                graph.links.new(src.outputs["UV"], tex.inputs["Vector"])
        target = graph.nodes.new("ShaderNodeTexImage")
        target.image = image
        target.select = True
        graph.nodes.active = target
    uv.active_render = True
    context.scene.render.engine = "CYCLES"
    context.scene.cycles.samples = 1
    context.scene.cycles.use_denoising = False
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=5,
                        margin_type="EXTEND", use_clear=True, uv_layer=uv.name)
    image.filepath_raw = str(out)
    image.file_format = "PNG"
    image.save()


def groom(obj):
    """Keep the sculpted coat. The individual fur tufts in the reference
    mesh otherwise consume most of a game LOD and alias at firing range.
    """
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    for vertex in mesh.verts:
        vertex.tag = False
    remove = []
    for seed in mesh.verts:
        if seed.tag:
            continue
        queue = [seed]
        seed.tag = True
        for vertex in queue:
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if not other.tag:
                    other.tag = True
                    queue.append(other)
        if len(queue) <= 23 and all(face.material_index == 0 for v in queue for face in v.link_faces):
            remove.extend(queue)
    if len(remove) < 14000:
        raise ValueError("Unexpected Shepherd coat topology")
    bmesh.ops.delete(mesh, geom=remove, context="VERTS")
    mesh.to_mesh(obj.data)
    mesh.free()


def hound_surface(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    mesh.calc_normals_split()
    uv = mesh.uv_layers["field_bake"]
    source = []
    for tri in mesh.loop_triangles:
        for index in tri.loops:
            loop = mesh.loops[index]
            vertex = mesh.vertices[loop.vertex_index]
            weights = sorted(((g.group, g.weight) for g in vertex.groups if g.weight > 0.0004),
                             key=lambda pair: -pair[1])[:4]
            total = sum(v for _, v in weights)
            if total <= 0:
                raise ValueError("Unbound vertex")
            skin = tuple((k, v / total) for k, v in weights) + ((0, 0),) * (4 - len(weights))
            x, y, z = vertex.co
            nx, ny, nz = loop.normal
            u, v = uv.data[index].uv
            source.append(((-y * SCALE, z * SCALE, -x * SCALE), (-ny, nz, -nx), (u, 1-v), skin))
    return {"mc/" + NAME: source}


def shepherd(dest, source):
    import bpy
    model, binary = source_blob(source)
    nodes = rig(model)
    raw = dest / "raw"
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    bpy.ops.import_scene.gltf(filepath=str(source), import_shading="NORMALS")
    obj = bpy.data.objects["German_Shepherd_Body"]
    if [v.name for v in obj.vertex_groups] != [node["name"] for node in model["nodes"][:len(nodes)]]:
        raise ValueError("Joint order changed")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.modifiers.clear()
    obj.parent = None
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.00004)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    groom(obj)
    if obj.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    lods = []
    for i, (limit, distance) in enumerate(((13900, 700), (5300, 1500), (1850, 5000))):
        decimate(obj, limit)
        if i == 0:
            bake(obj, dest / (NAME + ".png"), 1024)
        rel = f"model/{NAME}_lod{i}.glb"
        geometry(raw / rel, hound_surface(obj), nodes)
        lods.append(dict(file=rel, distance=distance))
    header = dict(_type="xmodel", _version=2, _game="iw4", type="animated", lods=lods, flags=0,
                  rootBoneName="tag_origin", collLod=1)
    save(raw / "xmodel" / (NAME + ".json"), json.dumps(header, indent=2).encode("ascii"))
    for clip in CLIPS:
        animate(raw / "xanim" / (NAME + "_" + clip.lower()), clip, model, binary, nodes)


if __name__ == "__main__":
    output, source = map(Path, sys.argv[sys.argv.index("--") + 1:])
    shepherd(output, source)
