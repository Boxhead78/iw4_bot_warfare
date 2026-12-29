"""Client isolation checks use synthetic source fragments and no game files."""

import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import client_isolation as ci


class TestIndependentClient(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory()
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name).resolve()
        self.lab = self.root / "sample"
        self.lab.mkdir()
        (self.lab / "ready.txt").write_text(ci.MARKER)
        self.folder = self.root / ci.MODULES
        self.folder.mkdir(parents=True)
        self.fragments = {
            "RawMouse.cpp": (
                b"  RawMouse::RawMouse ()\n    Utils::Hook (IN_RecenterMouse,HOOK_CALL);\n"
                + b"    Utils::Hook (input,HOOK_CALL);\n" * 4
                + b"    M_RawInput = 1;\n    ClipCursor(&rc);"
            ),
            "Window.cpp": (
                b"  bool Window::IsCursorWithin() { GetCursorPos(); }\n  HWND Window::GetWindow()\n"
                b"  int WINAPI Window::ShowCursorHook() { ShowCursor(); }\n  HWND WINAPI Window::CreateMainWindow(\n"
                b"  void Window::ApplyCursor() { SetCursor(); }\n  LRESULT WINAPI Window::MessageHandler(\n"
                b"    // Draw the cursor if necessary\nSetCursorPos();\n    // Don't let the game interact\n"
                b"    Window::OnWndMessage(WM_SETCURSOR, RegisterRawInputDevices());\n"
                b"    Window::EnableDpiAwareness();\n"
            ),
            "Discord.cpp": b"    Discord_Initialize();\n    Discord_UpdatePresence();\n",
            "Singleton.cpp": b'    Mutex = CreateMutexA(nullptr, FALSE, "iw4x_mutex");\r\n',
            "IPCPipe.hpp": b'"IW4x-Server"\n"IW4x-Client"\n',
            "ConnectProtocol.cpp": b"    InstallProtocol();\n    EvaluateProtocol();\n",
            "FileSystem.cpp": b"FileSystem::GetAppdataPath() {\n    PWSTR path;\n    return global;\n  }\n",
        }
        self.assertEqual(self.fragments.keys(), ci.BASE.keys())
        baseline = {}
        for name, value in self.fragments.items():
            (self.folder / name).write_bytes(value)
            baseline[name] = sha256(value.replace(b"\r\n", b"\n")).hexdigest()
        pins = patch.object(ci, "BASE", baseline)
        pins.start()
        self.addCleanup(pins.stop)

    def verify_restored(self):
        for name, value in self.fragments.items():
            self.assertEqual((self.folder / name).read_bytes(), value)

    def test_isolated_scope_and_rollback(self):
        for slot in ("main", "guest"):
            with self.assertRaisesRegex(RuntimeError, "cancel"), ci.overlay(self.root, self.lab, slot):
                content = {n: (self.folder / n).read_bytes() for n in self.fragments}
                self.assertNotIn(b"InstallProtocol();", content["ConnectProtocol.cpp"])
                self.assertNotIn(b"EvaluateProtocol();", content["ConnectProtocol.cpp"])
                self.assertIn(b"Discord::Discord() = default;", content["Discord.cpp"])
                self.assertNotIn(b"Discord_", content["Discord.cpp"])
                self.assertIn(b"SetProcessWindowStation", content["Singleton.cpp"])
                self.assertIn(b"GetThreadDesktop", content["Singleton.cpp"])
                self.assertIn(b"basic[1] != rights", content["Singleton.cpp"])
                self.assertIn(b"WSF_VISIBLE", content["Singleton.cpp"])
                self.assertIn(b"WINSTA_WRITEATTRIBUTES", content["Singleton.cpp"])
                self.assertEqual(content["RawMouse.cpp"].count(b"HOOK_CALL"), 5)
                for name in ci.DISALLOWED_INPUT:
                    self.assertNotIn(name + b"(", content["RawMouse.cpp"] + content["Window.cpp"])
                self.assertIn(b"ready.txt", content["Singleton.cpp"])
                self.assertIn(b"\r\n", content["Singleton.cpp"])
                self.assertNotIn(b"global", content["FileSystem.cpp"])
                for name, private in ci.symbols(slot).items():
                    self.assertNotIn(name, b"".join(content.values()))
                    self.assertIn(private, b"".join(content.values()))
                raise RuntimeError("cancel")
            self.verify_restored()

    def test_release_or_mixed_client_rejected(self):
        names = ci.symbols("main")
        required = (ci.STATION_ENV, b"NtQueryObject", b"SetProcessWindowStation", b"OpenWindowStationA")
        binary = b"\0".join([*names.values(), b"iw4x-lab-state-main", *required, b""])
        ci.verify(binary, "main")
        for marker in required:
            with self.assertRaisesRegex(ValueError, "cursor"):
                ci.verify(binary.replace(marker, b""), "main")
        for symbol in ci.DISALLOWED_INPUT:
            with self.assertRaisesRegex(ValueError, "cursor"):
                ci.verify(binary + symbol + b"\0", "main")
        for marker in (b"Discord: Connected as", b"Discord: Ignoring join request"):
            with self.assertRaisesRegex(ValueError, "presence"):
                ci.verify(binary + marker, "main")
        for shared, private in names.items():
            for wrong in (binary + shared + b"\0", binary.replace(private, b"")):
                with self.assertRaises(ValueError):
                    ci.verify(wrong, "main")
        with self.assertRaises(ValueError):
            ci.verify(binary, "other")
        self.assertTrue(set(names.values()).isdisjoint(ci.symbols("other").values()))

    def test_pin_marker_slot_and_auth_guards(self):
        for slot in ("", "Main", "..", "foo/bar", "a" * 17):
            with self.assertRaises(ValueError), ci.overlay(self.root, self.lab, slot):
                self.fail("unsafe slot")
        with self.assertRaises(ValueError):
            ci.render("Auth.cpp", b"", "main")
        with self.assertRaises(ValueError):
            ci.render("SteamUser.cpp", b"", "main")
        with self.assertRaises(ValueError):
            ci.render("IPCPipe.hpp", b"other revision", "main")
        (self.lab / "ready.txt").write_text("regular")
        with self.assertRaises(ValueError), ci.overlay(self.root, self.lab, "main"):
            self.fail("unexpected instance")
        self.verify_restored()

    def test_unexpected_binding_or_windows_call_refused(self):
        old = self.fragments["RawMouse.cpp"]
        with self.assertRaisesRegex(ValueError, "bindings"):
            ci.without_pointer("RawMouse.cpp", old.replace(b"HOOK_CALL", b"other", 1))
        with self.assertRaisesRegex(ValueError, "cursor"):
            ci.without_pointer("Window.cpp", self.fragments["Window.cpp"] + b"  ClipCursor  (0);")

    def test_concurrent_edits_survive(self):
        path = self.folder / "Singleton.cpp"
        with self.assertRaisesRegex(ValueError, "external edits"), ci.overlay(self.root, self.lab, "main"):
            path.write_bytes(b"other work")
        self.assertEqual(path.read_bytes(), b"other work")
        self.fragments.pop("Singleton.cpp")
        self.verify_restored()


if __name__ == "__main__":
    unittest.main()
