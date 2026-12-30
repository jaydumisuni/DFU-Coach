import unittest
import dfu_coach as core
from coach_state import Coach, step_buttons, KNOWN
import coach_ui

class IpadGuidanceTests(unittest.TestCase):
    def observe(self, product, mode="Normal"):
        s = Coach()
        s.observe([core.Endpoint("fixture",mode,"Apple")], product,1,1)
        return s
    def test_home_and_no_home_devices_select_correct_assets(self):
        for product, asset, family in [
            ("iPad6,11","ipad-home.png","iPad with Home"),
            ("iPad12,1","ipad-home.png","iPad with Home"),
            ("iPad13,18","ipad-modern.png","iPad without Home"),
            ("iPad17,4","ipad-modern.png","iPad without Home"),
            ("iPad14,1","ipad-mini-modern.png","iPad without Home"),
            ("iPad19,2","ipad-mini-modern.png","iPad without Home"),
        ]:
            with self.subTest(product=product):
                s=self.observe(product)
                v=s.view(1)
                self.assertEqual((v.asset,v.family),(asset,family))
                self.assertTrue(v.can_start)
                self.assertTrue(v.can_start_recovery)
                frame,targets=coach_ui.render(v,0)
                self.assertEqual(frame.size,(596,413))
                self.assertTrue({"dfu","recovery"} <= set(targets))
    def test_modern_ipad_recovery_uses_connected_sequence(self):
        s=self.observe("iPad13,18")
        self.assertTrue(s.start(1,"Recovery"))
        self.assertIn("connected",s.view(1).instruction.lower())
        self.assertEqual(s.view(6).highlight,(("up","tap"),))
        self.assertEqual(s.view(7.5).highlight,(("down","tap"),))
        self.assertEqual(s.view(9).highlight,(("power_top","hold"),))
        self.assertIn("Top",s.view(9).instruction)
        s.observe([core.Endpoint("R","Recovery","Apple")],"iPad13,18",2,10)
        s.observe([core.Endpoint("R","Recovery","Apple")],"iPad13,18",3,11)
        self.assertTrue(s.view(11).recovery_confirmed)
    def test_home_ipad_recovery_and_dfu_use_distinct_sequences(self):
        s=self.observe("iPad12,1")
        self.assertTrue(s.start(1,"Recovery"))
        self.assertEqual(s.view(6).highlight,(("home","hold"),("power_top","hold")))
        self.assertIn("Top",s.view(6).instruction)
        s=self.observe("iPad12,1")
        self.assertTrue(s.start(1,"DFU"))
        self.assertEqual(s.view(6).highlight,(("home","hold"),("power_top","hold")))
        self.assertIn("Top",s.view(6).instruction)
    def test_new_iphones_legacy_iphones_and_no_guess(self):
        for product in ("iPhone1,1","iPhone4,1","iPhone18,1","iPhone19,7"):
            self.assertTrue(self.observe(product).view(1).can_start)
        self.assertFalse(self.observe("iPad99,99").view(1).can_start)
    def test_tablet_contact_geometry(self):
        for asset, button, expected in [
            ("ipad-home.png","home",(.48,.84)),
            ("ipad-modern.png","up",(.98,.15)),
            ("ipad-modern.png","power_top",(.82,.01)),
            ("ipad-mini-modern.png","up",(.23,.02)),
            ("ipad-mini-modern.png","down",(.14,.01)),
        ]:
            g=coach_ui.tablet_button_geometry(asset,button)
            self.assertAlmostEqual(g[0],expected[0],delta=.025)
            self.assertAlmostEqual(g[1],expected[1],delta=.025)
    def test_normal_usbmuxd_pid_range_requires_identity(self):
        for pid in range(0x1290,0x12b0):
            ep=core.parse_usb([{"id":f"USB\\VID_05AC&PID_{pid:04X}\\fixture"}])
            self.assertEqual(len(ep),1,hex(pid))
            self.assertEqual(ep[0].mode,"Normal")
            s=Coach();s.observe(ep,None,1,1)
            self.assertFalse(s.view(1).can_start)
        self.assertEqual(core.parse_usb([{"id":"USB\\VID_05AC&PID_12B0\\fixture"}]),[])
    def test_catalog_all_known_ipads_select_one_of_two_families(self):
        from device_catalog import IPAD_MODELS, IPHONE_ADDITIONS
        self.assertEqual(len(IPAD_MODELS),107)
        for product,(name,asset,family) in IPAD_MODELS.items():
            s=self.observe(product);v=s.view(1)
            self.assertEqual((v.title,v.asset,v.family),(name,asset,family))
            self.assertEqual(core.family_for(product),family)
            self.assertTrue(v.can_start and v.can_start_recovery)
        self.assertEqual(len(IPHONE_ADDITIONS),16)
