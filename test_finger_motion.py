import unittest
from coach_state import Coach
import dfu_coach as c
try:
 from coach_ui import finger_pose, render
except ImportError:
 finger_pose=None
class FingerMotionTests(unittest.TestCase):
 def test_press_hold_release_distinct(self):
  self.assertIsNotNone(finger_pose)
  self.assertEqual(finger_pose('hold',0,5),0)
  self.assertGreater(finger_pose('release',0,9),10)
  self.assertGreater(finger_pose('tap',0,None),finger_pose('tap',3.14159265,None))
 def test_tap_frame_animates(self):
  s=Coach();s.observe([c.Endpoint('A','Normal','Apple')],'iPhone14,4',1,1);s.start(1)
  a,_=render(s.view(1),0);b,_=render(s.view(1),3.14159)
  self.assertNotEqual(a.tobytes(),b.tobytes())
 def test_hold_contact_remains_fixed_with_pulse(self):
  s=Coach();s.observe([c.Endpoint('A','Recovery','Apple')],'iPhone8,4',1,1);s.start(1)
  a,_=render(s.view(1),0);b,_=render(s.view(1),3.14159)
  self.assertEqual(finger_pose("hold",0,10),finger_pose("hold",3.14159,10))
  self.assertNotEqual(a.tobytes(),b.tobytes())
if __name__=='__main__':unittest.main()
