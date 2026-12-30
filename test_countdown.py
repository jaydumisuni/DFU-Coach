import unittest
from coach_state import Coach
import dfu_coach as c
class CountdownTests(unittest.TestCase):
 def test_se_starts_timed_hold_immediately(self):
  s=Coach();s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",1,1)
  self.assertTrue(s.start(1)); v=s.view(1)
  self.assertEqual((v.remaining,v.step,v.total),(10,1,2))
  self.assertIn("Hold Home and Power",v.instruction)
  self.assertFalse(v.can_next)
  s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",2,8)
  self.assertAlmostEqual(s.view(8).remaining,3)
  s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",3,11)
  v=s.view(11);self.assertEqual(v.remaining,10)
  self.assertIn("Release Power",v.instruction)
 def test_iphone7_first_hold(self):
  s=Coach();s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone9,1",1,1)
  self.assertTrue(s.start(1));self.assertEqual(s.view(1).remaining,8)
if __name__=='__main__':unittest.main()
