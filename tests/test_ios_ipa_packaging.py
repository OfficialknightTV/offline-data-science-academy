"""A device IPA must contain real device binaries and retain bundle metadata."""
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import stat
import struct
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ios_package_ipa", ROOT / "mobile/ios/scripts/package_ipa.py")
IPA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IPA)


def macho(platform=2, cpu=IPA.ARM64, file_type=2):
    command = struct.pack("<6I", IPA.LC_BUILD_VERSION, 24, platform, 0x100000, 0x120000, 0)
    return struct.pack("<8I", 0xFEEDFACF, cpu, 0, file_type, 1, len(command), 0, 0) + command


class IOSIPAPackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="mbani-device-ipa-")
        self.root = Path(self.temporary.name)
        self.app = self.root / "MBANIAcademy.app"
        self.app.mkdir()
        self.info = {"CFBundleExecutable": "MBANIAcademy", "CFBundlePackageType": "APPL",
                     "CFBundleIdentifier": "com.mbani.academy", "CFBundleSupportedPlatforms": ["iPhoneOS"],
                     "DTPlatformName": "iphoneos", "CFBundleShortVersionString": "2.4.1",
                     "CFBundleVersion": "1", "MinimumOSVersion": "16.0"}
        self.write_info()
        self.executable = self.write_binary("MBANIAcademy")
        self.output = self.root / "MBANI-Academy-2.4.1-iOS-arm64-unsigned.ipa"

    def tearDown(self):
        self.temporary.cleanup()

    def write_info(self):
        (self.app / "Info.plist").write_bytes(plistlib.dumps(self.info))

    def write_binary(self, relative, **options):
        path = self.app / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(macho(**options))
        path.chmod(0o755)
        if path.parent.suffix == ".framework":
            (path.parent / "Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable": path.name}))
        return path

    @unittest.skipUnless(os.name == "posix", "Native bundle permission preservation requires a POSIX build host.")
    def test_packages_device_payload_with_explicit_unsigned_report(self):
        self.write_binary("Frameworks/Python.framework/Python", file_type=6)
        report = self.root / "validation.json"
        result = IPA.package_ipa(self.app, self.output, report, "a" * 40)
        self.assertEqual(len(result["mach_o_binaries"]), 2)
        self.assertEqual(result["architecture"], "arm64")
        self.assertFalse(result["signing"]["direct_install_supported"])
        self.assertFalse(result["device_install_tested"])
        self.assertEqual(result["source_commit"], "a" * 40)
        self.assertEqual(json.loads(report.read_text())["sha256"], IPA.digest(self.output))
        with zipfile.ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("Payload/MBANIAcademy.app/Info.plist", archive.namelist())
            member = archive.getinfo("Payload/MBANIAcademy.app/MBANIAcademy")
            if os.name == "posix":
                self.assertEqual((member.external_attr >> 16) & 0o777, 0o755)
            self.assertEqual(archive.read(member), self.executable.read_bytes())

    def test_rejects_simulator_plist_even_with_arm64_cpu(self):
        self.info["CFBundleSupportedPlatforms"] = ["iPhoneSimulator"]
        self.info["DTPlatformName"] = "iphonesimulator"
        self.write_info()
        with self.assertRaisesRegex(ValueError, "physical iPhoneOS"):
            IPA.package_ipa(self.app, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_non_macho_embedded_executable(self):
        framework = self.write_binary("Frameworks/Python.framework/Python", file_type=6)
        framework.write_bytes(b"not a compiled framework")
        with self.assertRaisesRegex(ValueError, "Mach-O executable"):
            IPA.package_ipa(self.app, self.output)

    def test_rejects_arm64_simulator_load_command_even_if_plist_claims_device(self):
        self.executable.write_bytes(macho(platform=7))
        with self.assertRaisesRegex(ValueError, "platform 2"):
            IPA.package_ipa(self.app, self.output)

    def test_checks_every_embedded_native_binary(self):
        self.write_binary("Frameworks/_sqlite3.framework/_sqlite3", platform=7, file_type=6)
        with self.assertRaisesRegex(ValueError, "platform 2"):
            IPA.package_ipa(self.app, self.output)

    def test_rejects_x86_and_unverifiable_platform_binaries(self):
        for body in [macho(cpu=0x01000007), struct.pack("<8I", 0xFEEDFACF, IPA.ARM64, 0, 2, 0, 0, 0, 0)]:
            self.executable.write_bytes(body)
            with self.assertRaises(ValueError):
                IPA.package_ipa(self.app, self.output)

    def test_rejects_invalid_command_bounds(self):
        for body in [macho()[:-1], macho()[:32] + struct.pack("<2I", IPA.LC_BUILD_VERSION, 8) + b"\0" * 16]:
            with self.assertRaises(ValueError):
                IPA.inspect_macho(body)

    def test_fat_slices_are_verified_individually(self):
        body = macho()
        fat = struct.pack(">7I", 0xCAFEBABE, 1, IPA.ARM64, 0, 28, len(body), 0) + body
        self.assertEqual(IPA.inspect_macho(fat)[0]["platform"], "iPhoneOS")
        simulator = macho(platform=7)
        with self.assertRaisesRegex(ValueError, "platform 2"):
            IPA.inspect_macho(fat[:28] + simulator)

    def test_refuses_ambiguous_name_or_outputs_inside_app(self):
        for output in [self.root / "MBANI-Academy.ipa", self.app / "nested-unsigned.ipa"]:
            with self.assertRaises(ValueError):
                IPA.package_ipa(self.app, output)
        with self.assertRaises(ValueError):
            IPA.package_ipa(self.app, self.output, self.app / "validation.json")

    def test_refuses_provisioning_profile_or_pathlike_executable(self):
        (self.app / "embedded.mobileprovision").write_bytes(b"not-for-unsigned-packaging")
        with self.assertRaisesRegex(ValueError, "provisioned"):
            IPA.package_ipa(self.app, self.output)
        (self.app / "embedded.mobileprovision").unlink()
        self.info["CFBundleExecutable"] = "../outside"
        self.write_info()
        with self.assertRaisesRegex(ValueError, "CFBundleExecutable"):
            IPA.package_ipa(self.app, self.output)

    def create_symlink(self, path, target):
        try:
            path.symlink_to(target)
        except OSError as error:
            self.skipTest(f"Symlink creation unavailable: {error}")

    def test_preserves_safe_relative_symlink_without_dereferencing(self):
        self.create_symlink(self.app / "entry-link", "MBANIAcademy")
        IPA.package_ipa(self.app, self.output)
        with zipfile.ZipFile(self.output) as archive:
            entry = archive.getinfo("Payload/MBANIAcademy.app/entry-link")
            self.assertTrue(stat.S_ISLNK(entry.external_attr >> 16))
            self.assertEqual(archive.read(entry), b"MBANIAcademy")

    def test_refuses_symlinks_escaping_bundle(self):
        (self.root / "private").write_bytes(b"must not be archived")
        self.create_symlink(self.app / "escape", "../private")
        with self.assertRaisesRegex(ValueError, "escapes"):
            IPA.package_ipa(self.app, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
