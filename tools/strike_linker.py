"""Prepare a private OpenAssetTools v0.34.1 source checkout for IW4 field assets.

IW4's XModel writer already serializes the surfaces in each LOD. In addition
to avoiding an invalid standalone asset of type 3, support a small optional
array of explicit, model-local collision surfaces generated from our meshes.
The retail game, official converter and installed tools are never modified.
"""

from pathlib import Path
import argparse
import subprocess


REVISION = "4aa783b31f251d1201ede2a261d0bc188e4793c7"
LOADER = "src/ObjLoading/XModel/LoaderXModel.cpp.template"
INLINE = "            registration.AddDependency(context.AddAsset<AssetXModelSurfs>(modelSurfsName, modelSurfs));"
LOAD = "                return CreateXModelFromJson(jXModel, xmodel, context, registration);"
EXTENSION = r'''                if (!CreateXModelFromJson(jXModel, xmodel, context, registration))
                    return false;
#if defined(FEATURE_IW4)
                if (jRoot.contains("fieldCollision"))
                {
                    const auto& bodies = jRoot.at("fieldCollision");
                    if (!bodies.is_array() || bodies.empty() || bodies.size() > 64)
                        return false;
                    const auto& mid = xmodel.bounds.midPoint;
                    const auto& half = xmodel.bounds.halfSize;
                    xmodel.radius = Eigen::Vector3f(std::abs(mid.x) + half.x,
                                                   std::abs(mid.y) + half.y,
                                                   std::abs(mid.z) + half.z).norm();
                    xmodel.contents = 0;
                    xmodel.numCollSurfs = static_cast<int>(bodies.size());
                    xmodel.collSurfs = m_memory.Alloc<XModelCollSurf_s>(bodies.size());
                    for (int i = 0; i < xmodel.numCollSurfs; ++i)
                    {
                        const auto& body = bodies.at(i);
                        const auto& data = body.at("faces");
                        if (!data.is_array() || data.empty() || data.size() > 2048)
                            return false;
                        auto& surf = xmodel.collSurfs[i];
                        surf.boneIdx = body.value("bone", 0);
                        if (surf.boneIdx < 0 || surf.boneIdx >= xmodel.numBones)
                            return false;
                        surf.contents = body.value("contents", 1);
                        surf.surfFlags = body.value("flags", 0);
                        xmodel.contents |= surf.contents;
                        const auto& c = body.at("center");
                        const auto& r = body.at("radius");
                        surf.bounds.midPoint.x = c.at(0).get<float>();
                        surf.bounds.midPoint.y = c.at(1).get<float>();
                        surf.bounds.midPoint.z = c.at(2).get<float>();
                        surf.bounds.halfSize.x = r.at(0).get<float>();
                        surf.bounds.halfSize.y = r.at(1).get<float>();
                        surf.bounds.halfSize.z = r.at(2).get<float>();
                        surf.numCollTris = static_cast<int>(data.size());
                        surf.collTris = m_memory.Alloc<XModelCollTri_s>(data.size());
                        for (int k = 0; k < surf.numCollTris; ++k)
                        {
                            const auto& face = data.at(k);
                            auto& tri = surf.collTris[k];
                            for (int j = 0; j < 4; ++j)
                            {
                                tri.plane[j] = face.at(j).get<float>();
                                tri.svec[j] = face.at(4 + j).get<float>();
                                tri.tvec[j] = face.at(8 + j).get<float>();
                            }
                        }
                    }
                }
#endif
                return true;'''


# A finish reuses the first painted model's skeleton, mesh and collision.
# Only the material array and XModel identity vary between finishes.
FINISH_KEY = "                const auto jXModel = jRoot.get<JsonXModel>();"
FINISH = r'''#if defined(FEATURE_IW4)
                if (jRoot.contains("fieldFinish"))
                {
                    const auto& finish = jRoot.at("fieldFinish");
                    const auto base = finish.at("source").get<std::string>();
                    const auto material = finish.at("material").get<std::string>();
                    if ((!base.starts_with("viewmodel_bw_") && !base.starts_with("weapon_bw_")) ||
                        !base.ends_with("_woodland") || !material.starts_with("mc/bw_paint_") || base == xmodel.name)
                        return false;
                    auto* original = context.LoadDependency<AssetXModel>(base);
                    auto* paint = context.LoadDependency<AssetMaterial>(material);
                    if (!original || !paint || !original->Asset() || !paint->Asset())
                        return false;
                    registration.AddDependency(original);
                    registration.AddDependency(paint);
                    const auto name = xmodel.name;
                    xmodel = *original->Asset();
                    xmodel.name = name;
                    auto** slots = m_memory.Alloc<Material*>(xmodel.numsurfs);
                    bool changed = false;
                    for (unsigned i = 0; i < xmodel.numsurfs; ++i)
                    {
                        auto* src = xmodel.materialHandles[i];
                        if (!src || !src->info.name)
                            return false;
                        const bool masked = std::string_view(src->info.name) == "mc/bw_paint_woodland";
                        slots[i] = masked ? paint->Asset() : src;
                        changed |= masked;
                    }
                    xmodel.materialHandles = slots;
                    return changed;
                }
#endif
'''


# IW4 scales the translation channel separately from joint rotation. The
# generic loader leaves the factor at zero on x86. Use the authored units
# on first-person rigs, including the woodland source of each finish.
WEAPON_MOTION = r'''                if (std::string_view(xmodel.name).starts_with("viewmodel_bw_"))
                    xmodel.scale = 1.0f;
'''

# The MP carrier drives the locally mounted suit and the actual weapon.
# Zero scale collapses its translation tracks into the bind pose.
MOTION = WEAPON_MOTION.replace(
    'starts_with("viewmodel_bw_"))',
    'starts_with("viewmodel_bw_") ||\n'
    '                    std::string_view(xmodel.name) == "bw_plate_carrier" ||\n'
    '                    std::string_view(xmodel.name) == "bw_recon_carrier")',
)


def prepare(root):
    root = root.resolve()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)

    if git("rev-parse", "HEAD").decode("ascii").strip() != REVISION:
        raise ValueError("Expected a private checkout of OpenAssetTools v0.34.1")
    path = root / LOADER
    if path.resolve() != path or path.stat().st_nlink != 1:
        raise ValueError("The loader must be a regular file in the build tree")
    current = path.read_bytes()
    original = git("show", "HEAD:" + LOADER).replace(b"\r\n", b"\n").decode("utf-8")
    if original.count(INLINE) != 1 or original.count(LOAD) != 1:
        raise ValueError("Unexpected loader format")
    replacement = "#if !defined(FEATURE_IW4)\n" + INLINE + "\n#endif // IW4 model surfaces are serialized inline by the XModel writer."
    old = original.replace(INLINE, replacement)
    previous = old.replace(LOAD, EXTENSION)
    # This pointer is a cache populated on load. The archive owns modelSurfs.
    # Leaving the address in the serialized object makes every build unique.
    source_pointer = "            lodInfo.surfs = modelSurfs->surfs;"
    if previous.count(source_pointer) != 1:
        raise ValueError("Unexpected surface cache format")
    final = previous.replace(source_pointer, "#if defined(FEATURE_IW4)\n"
                             "            lodInfo.surfs = nullptr;\n#else\n" + source_pointer + "\n#endif")
    unpainted = final
    if final.count(FINISH_KEY) != 1:
        raise ValueError("Unexpected JSON model loader format")
    final = final.replace(FINISH_KEY, FINISH + FINISH_KEY)
    without_motion = final
    collision = '                if (jRoot.contains("fieldCollision"))'
    if final.count(collision) != 1:
        raise ValueError("Unexpected IW4 loader extension")
    weapon_motion = final.replace(collision, WEAPON_MOTION + collision)
    final = final.replace(collision, MOTION + collision)
    text = current.replace(b"\r\n", b"\n").decode("utf-8")
    if text not in (original, old, previous, unpainted, without_motion, weapon_motion, final):
        raise ValueError("Loader has local changes")
    if b"\r\n" in current:
        final = final.replace("\n", "\r\n")
    if current != final.encode("utf-8"):
        path.write_bytes(final.encode("utf-8"))
    obj = "src/ObjLoading/Game/IW4/ObjLoaderIW4.cpp"
    source = root / obj
    if source.resolve() != source or source.stat().st_nlink != 1:
        raise ValueError("The IW4 source must be a regular file in this checkout")
    content = source.read_bytes()
    base = git("show", "HEAD:" + obj).replace(b"\r\n", b"\n").decode("utf-8")
    sound = Path(__file__).with_name("strike_sounds.h").read_text(encoding="ascii")
    include = '#include "Sound/LoaderSoundCurveIW4.h"'
    start = "        // collection.AddAssetCreator(std::make_unique<AssetLoaderSound>(memory));"
    if base.count(include) != 1 or base.count(start) != 1:
        raise ValueError("Unexpected sound loader format")
    insert = ("\n        collection.AddAssetCreator(std::make_unique<field_audio::Sample>(memory, searchPath));"
              "\n        collection.AddAssetCreator(std::make_unique<field_audio::Cue>(memory, searchPath));")
    patched = base.replace(include, include + '\n#include "Sound/FieldSound.h"').replace(start, start+insert)
    if content.replace(b"\r\n", b"\n").decode("utf-8") not in (base, patched):
        raise ValueError("IW4 object loader has local edits")
    header = source.parent / "Sound/FieldSound.h"
    data = sound.encode("ascii")
    if header.resolve() != header or header.exists() and (
            header.stat().st_nlink != 1 or header.read_bytes() != data):
        raise ValueError("The field sound header already exists with different contents")
    if not header.exists():
        with header.open("xb") as f:
            f.write(data)
    updated = (patched.replace("\n", "\r\n") if b"\r\n" in content else patched).encode("utf-8")
    if content != updated:
        source.write_bytes(updated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    prepare(parser.parse_args().checkout)
