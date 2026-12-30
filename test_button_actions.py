import unittest
import dfu_coach as c
from coach_state import Coach
class ButtonActionTests(unittest.TestCase):
 def make(self,model):
  s=Coach();s.observe([c.Endpoint('a','Recovery','Apple')],model,1,1);s.start(1);return s
 def test_se_hold_then_release(self):
  s=self.make('iPhone8,4')
  self.assertEqual(dict(s.view(1).highlight),{'home':'hold','power_top':'hold'})
  s.observe([c.Endpoint('a','Recovery','Apple')],'iPhone8,4',2,11)
  self.assertEqual(dict(s.view(11).highlight),{'power_top':'release','home':'hold'})
 def test_iphone7_release_keeps_volume_down(self):
  s=self.make('iPhone9,1');s.observe([c.Endpoint('a','Recovery','Apple')],'iPhone9,1',2,9)
  self.assertEqual(dict(s.view(9).highlight),{'side':'release','down':'hold'})
 def test_modern_quick_press_then_final_release(self):
  s=self.make('iPhone14,4')
  self.assertEqual(dict(s.view(1).highlight),{'up':'tap'})
  s.next(1);self.assertEqual(dict(s.view(1).highlight),{'down':'tap'})
  s.next(1);self.assertEqual(dict(s.view(1).highlight),{'side':'hold'})
  s.next(1);self.assertEqual(dict(s.view(1).highlight),{'side':'hold','down':'hold'})
  s.observe([c.Endpoint('a','Recovery','Apple')],'iPhone14,4',2,6)
  self.assertEqual(dict(s.view(6).highlight),{'side':'release','down':'hold'})
 def test_6s_power_side(self):
  s=self.make('iPhone8,1')
  self.assertEqual(dict(s.view(1).highlight),{'home':'hold','side':'hold'})
if __name__=='__main__':unittest.main()
