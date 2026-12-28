"""An invisible, non-solid mount for remotely operated kit in IW4."""

import json

from strike_geometry import geometry, save

MOUNT = "bw_operator_eye"


def mount(raw, zone):
    # The server computes geteye from tag_player. The IW4x client follows
    # the origin of a hidden script model. Both need the same transform.
    nodes = [
        dict(name="tag_origin", translation=[0, 0, 0], rotation=[-(2**-0.5), 0, 0, 2**-0.5], children=[1]),
        dict(name="tag_player", translation=[0, 0, 0], rotation=[0, 0, 0, 1]),
    ]
    # Retain both joints even on a compiler that prunes unused weights.
    xyz = ((-0.125, -0.125, -0.125), (0.125, -0.125, -0.125), (0, 0.125, -0.125))
    verts = [
        (p, (0, 0, 1), uv, ((int(i > 0), 1), (0, 0), (0, 0), (0, 0)))
        for i, (p, uv) in enumerate(zip(xyz, ((0, 0), (1, 0), (0.5, 1))))
    ]
    path = "model/" + MOUNT + ".glb"
    geometry(raw / path, {"mc/bw_guardian": verts}, nodes)
    desc = dict(
        _type="xmodel", _version=2, _game="iw4", type="animated", flags=0,
        rootBoneName="tag_origin", collLod=0, lods=[dict(file=path, distance=7400)],
    )
    save(raw / "xmodel" / (MOUNT + ".json"), json.dumps(desc, indent=2).encode("ascii"))
    classes = raw / "partclassification.csv"
    if not any(row.startswith(b"tag_player,") for row in classes.read_bytes().splitlines()):
        with classes.open("ab") as stream:
            stream.write(b"tag_player,none\n")
    zone.append("xmodel," + MOUNT)
