import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import dfu_coach as core
from coach_state import Coach
from xray_apple_identity import ProductEvidence

class PortableIdentityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ep = core.Endpoint("fixture", "Normal", "Apple")
    def test_frozen_bundle_provider_is_discovered(self):
        apple = self.root / "extract" / "apple"
        apple.mkdir(parents=True)
        for name in ("idevice_id.exe", "ideviceinfo.exe"):
            (apple / name).touch()
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "_MEIPASS", str(apple.parent), create=True), patch.object(sys, "executable", str(self.root / "download" / "coach.exe")), patch.dict("os.environ", {}, clear=True), patch("xray_apple_identity.query_product_details", return_value=ProductEvidence("iPhone14,4","18.0")) as query:
            ev = core.model_details_for(self.ep)
        self.assertEqual(ev.product, "iPhone14,4")
        self.assertEqual(query.call_args.args[1], apple)
    def test_missing_provider_distinguished_without_guess(self):
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "_MEIPASS", str(self.root / "extract"), create=True), patch.object(sys, "executable", str(self.root / "download" / "coach.exe")), patch.dict("os.environ", {}, clear=True):
            ev = core.model_details_for(self.ep)
        self.assertIsNone(ev.product)
        self.assertEqual(ev.status, "helpers_missing")
        s = Coach()
        s.observe([self.ep], None, 1, 1, identity_status=ev.status)
        v = s.view(1)
        self.assertIn("identity helper", v.instruction.lower())
        self.assertEqual(v.mode, "Normal")
        self.assertFalse(v.can_start)
    def test_unmapped_reported_identity_is_not_detecting_forever(self):
        s=Coach()
        s.observe([self.ep], "iPhone99,9", 1, 1)
        v=s.view(1)
        self.assertEqual(v.title, "iPhone99,9")
        self.assertIn("not supported", v.instruction.lower())
        self.assertFalse(v.can_start)
    def test_bundle_inventory_checks_all_three_helpers(self):
        apple = self.root / "apple"
        apple.mkdir()
        (apple / "idevice_id.exe").write_bytes(b"fixture")
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "_MEIPASS", str(self.root), create=True):
            with self.assertRaises(FileNotFoundError):
                core.bundled_provider_inventory()
            for name in ("ideviceinfo.exe", "irecovery.exe", "idevicepair.exe", "ideviceenterrecovery.exe"):
                (apple / name).write_bytes(b"fixture")
            self.assertEqual(set(core.bundled_provider_inventory()), {"idevice_id.exe", "ideviceinfo.exe", "irecovery.exe", "idevicepair.exe", "ideviceenterrecovery.exe"})
