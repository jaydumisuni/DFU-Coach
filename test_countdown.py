import unittest
from coach_state import Coach
import dfu_coach as c
class CountdownTests(unittest.TestCase):
 def test_se_preparation_then_timed_hold(self):
  s=Coach();s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",1,1)
  self.assertTrue(s.start(1));self.assertEqual(s.view(1).remaining,5)
  v=s.view(6)
  self.assertEqual((v.remaining,v.step,v.total),(10,1,2))
  self.assertIn("Hold Home and Power",v.instruction)
  self.assertFalse(v.can_next)
  s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",2,13)
  self.assertAlmostEqual(s.view(13).remaining,3)
  s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone8,4",3,16)
  v=s.view(16);self.assertEqual(v.remaining,10)
  self.assertIn("Release Power",v.instruction)
 def test_iphone7_first_hold(self):
  s=Coach();s.observe([c.Endpoint("a","Recovery","Apple")],"iPhone9,1",1,1)
  self.assertTrue(s.start(1));self.assertEqual(s.view(6).remaining,8)
if __name__=='__main__':unittest.main()
