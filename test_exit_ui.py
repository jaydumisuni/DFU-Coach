import unittest
import dfu_coach as c
from coach_state import Coach
from coach_ui import render

class ExitUiTests(unittest.TestCase):
    def make(self, mode, product="iPhone14,4"):
        s=Coach()
        s.observe([c.Endpoint("A",mode,"Apple")],product,1,1)
        s.observe([c.Endpoint("A",mode,"Apple")],product,2,2)
        return s
    def test_exit_buttons_and_confirmed_normal_mode(self):
        for mode in ("Recovery","DFU"):
            with self.subTest(mode=mode):
                s=self.make(mode);v=s.view(2)
                self.assertTrue(v.can_exit)
                self.assertIn("exit",render(v,0)[1])
                self.assertTrue(s.start(2,"Exit"))
                v=s.view(2);self.assertEqual(v.goal,"Exit");self.assertTrue(v.active)
                self.assertFalse(v.confirmed)
                s.observe([],None,3,5)
                self.assertTrue(s.view(5).active)
                s.observe([c.Endpoint("N","Normal","Apple")],"iPhone14,4",4,6)
                self.assertFalse(s.view(6).exit_confirmed)
                s.observe([c.Endpoint("N","Normal","Apple")],"iPhone14,4",5,7)
                v=s.view(7);self.assertTrue(v.exit_confirmed);self.assertEqual(v.mode,"Normal")
    def test_unknown_and_unconfirmed_do_not_offer_exit(self):
        s=Coach();s.observe([c.Endpoint("A","DFU","Apple")],"iPhone14,4",1,1)
        self.assertFalse(s.view(1).can_exit);self.assertFalse(s.start(1,"Exit"))
        s=self.make("DFU",None)
        self.assertFalse(s.view(2).can_exit)
    def test_ipad_exit_family(self):
        s=self.make("Recovery","iPad12,1")
        self.assertTrue(s.start(2,"Exit"))
        self.assertEqual(s.view(7).highlight,(("home","hold"),("power_top","hold")))
        self.assertEqual(s.view(7).asset,"ipad-home.png")
