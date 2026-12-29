"""Install the optional local radio bindings in a private r5562 source tree."""
from pathlib import Path
from hashlib import sha256
import argparse
import radio_bank
from iw4x_inventory import ENTRY_SOURCE, SOURCES

TARGET = Path("src/Components/Modules/AssetHandler.cpp")
ORIGINAL = "04ab17ae170889ef8addde3fe40ebdbec58a6961725121c5badcd273ffb0d2b1"
SPEAKERS = radio_bank.ROLES


def render(data: bytes, rows=None):
    raw = data.replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() not in (ORIGINAL, SOURCES[ENTRY_SOURCE][1]):
        raise ValueError("Unexpected IW4x asset handler")
    code = Path(__file__).with_name("radio_voice.inc").read_text(encoding="ascii")
    code = code.replace("@SPEAKERS@", ", ".join(f'"{k}"' for k in SPEAKERS))
    code = code.replace("@LINES@", ", ".join(f'"{k}"' for k in radio_bank.EVENTS))
    if rows is None:
        rows = radio_bank.index()
    radio_bank.validate(rows)
    body = []
    for name in sorted(rows):
        de, en = rows[name]
        body.append(f'    {{"{name}", {de.frames * 2 + 44}u, 0x{de.checksum:08x}u, '
                    f'{en.frames * 2 + 44}u, 0x{en.checksum:08x}u, "{radio_bank.recording(name)}"}},')
    code = code.replace("@BANK@", "\n".join(body))
    raw = b"#include <zlib.h>\n" + raw
    marker = b"  thread_local int AssetHandler::BypassState"
    raw = raw.replace(marker, code.encode("ascii") + b"\n" + marker)
    raw = raw.replace(b"    AssetHandler::ReallocateEntryPool();",
                      b"    AssetHandler::ReallocateEntryPool();\n    AssetHandler::OnFind(Game::ASSET_TYPE_SOUND, DispatchVoice::find);")
    raw = raw.replace(b"if (type == Game::ASSET_TYPE_STRINGTABLE && !AssetHandler::HasThreadBypass())",
                      b"""if ((type == Game::ASSET_TYPE_STRINGTABLE ||
        (type == Game::ASSET_TYPE_SOUND && name && !_strnicmp(name, "bw_call_", 8))) &&
        !AssetHandler::HasThreadBypass())""")
    return raw.replace(b"\n", b"\r\n") if b"\r\n" in data else raw


def prepare(checkout: Path):
    path = checkout.resolve(strict=True) / TARGET
    if path.resolve() != path or path.stat().st_nlink != 1:
        raise ValueError("The IW4x source must be a private regular file")
    path.write_bytes(render(path.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    prepare(parser.parse_args().checkout)
