import unittest
import dfu_coach as c
from coach_state import Coach
class TransitionVisualTests(unittest.TestCase):
 def se(self):
  s=Coach();s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",1,1);s.start(1)
  s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",2,11);s.view(11);return s
 def test_release_step_survives_usb_dropout(self):
  s=self.se();s.observe([],None,3,12)
  v=s.view(12);self.assertEqual(v.phase,"transition");self.assertEqual(v.asset,"home-button-phone.png");self.assertEqual(dict(v.highlight),{"power_top":"release","home":"hold"})
  self.assertFalse(v.confirmed);self.assertAlmostEqual(v.remaining,9)
 def test_first_dfu_sample_does_not_erase_guide(self):
  s=self.se();s.observe([],None,3,12);s.view(12)
  s.observe([c.Endpoint("b","DFU","Apple")],None,4,13)
  v=s.view(13);self.assertEqual(v.phase,"verifying");self.assertEqual(v.asset,"home-button-phone.png");self.assertFalse(v.confirmed)
  self.assertEqual(dict(v.highlight),{"power_top":"release","home":"hold"})
  s.observe([c.Endpoint("b","DFU","Apple")],None,5,15);self.assertTrue(s.view(15).confirmed)
 def test_timeout_returns_to_discovery(self):
  s=self.se();s.observe([],None,3,12);s.observe([],None,4,28)
  v=s.view(28);self.assertEqual(v.phase,"discovery");self.assertIsNone(v.asset);self.assertFalse(v.confirmed)
if __name__=='__main__':unittest.main()
