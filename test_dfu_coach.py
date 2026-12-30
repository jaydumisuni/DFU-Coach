import unittest
import dfu_coach as c

class CoachTests(unittest.TestCase):
    def test_usb_classification(self):
        self.assertEqual(c.parse_usb([{"id":r"USB\VID_05AC&PID_1227\a","name":"Apple DFU"}])[0].mode,"DFU")
        self.assertEqual(c.parse_usb([{"id":r"USB\VID_05AC&PID_1281\b","name":"Recovery"}])[0].mode,"Recovery")
        self.assertEqual(c.parse_usb([{"id":r"USB\VID_05AC&PID_12A8\c","name":"iPhone"}])[0].mode,"Normal")
        self.assertEqual(c.parse_usb([{"id":r"USB\VID_1234&PID_1227\z","name":"Apple DFU"}]),[])
        self.assertEqual(c.parse_usb([{"id":r"USB\VID_05AC&PID_FFFF\z","name":"Apple DFU"}]),[])
    def test_interfaces_not_physical_devices(self):
        self.assertEqual(len(c.parse_usb([{"id":r"USB\VID_05AC&PID_1227&MI_00\a","name":"child"}])),0)
    def test_only_hardware_confirms(self):
        a=c.Confirmation()
        d=c.Endpoint("a","DFU","")
        self.assertFalse(a.update([d])); self.assertTrue(a.update([d]))
        self.assertFalse(a.update([]))
        self.assertFalse(a.update([d]))
    def test_ambiguous_devices_never_confirm(self):
        a=c.Confirmation(); d=c.Endpoint("a","DFU",""); e=c.Endpoint("b","Normal","")
        self.assertFalse(a.update([d,e]));self.assertFalse(a.update([d,e]))
    def test_recovery_never_dfu(self):
        a=c.Confirmation(); d=c.Endpoint("a","Recovery","")
        self.assertFalse(a.update([d]));self.assertFalse(a.update([d]))
    def test_model_family(self):
        self.assertEqual(c.family_for("iPhone8,4"),"Home")
        self.assertEqual(c.family_for("iPhone9,3"),"iPhone 7")
        self.assertEqual(c.family_for("iPhone10,3"),"Face ID / iPhone 8+")
        self.assertIsNone(c.family_for("iPad99,99"))
        self.assertIsNone(c.family_for("Unknown"))
    def test_query_only_model(self):
        self.assertEqual(c.extract_product("MODE: DFU\nPRODUCT: iPhone10,3\nECID: 123"),"iPhone10,3")
        self.assertIsNone(c.extract_product("ECID: 123\nMODE: DFU"))
    def test_manual_screen_gate(self):
        rows=c.guide_for("Face ID / iPhone 8+")
        self.assertTrue(any(x[1] is None and "black" in x[0].lower() for x in rows))
        self.assertEqual(rows[-2][1],5)
        self.assertEqual(rows[-1][1],10)

if __name__=="__main__": unittest.main()
