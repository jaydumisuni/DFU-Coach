import unittest
import dfu_coach as c
from coach_state import Coach, KNOWN
from coach_ui import render

class AutoTimingTests(unittest.TestCase):
 def ready(self,model,mode='Recovery'):
  s=Coach();s.observe([c.Endpoint('A',mode,'Apple')],model,1,1);self.assertTrue(s.start(1));return s
 def scan(self,s,t,rows=None,model=None):
  s.observe([c.Endpoint('A','Recovery','Apple')] if rows is None else rows,model,s.seq+1,t);return s.view(t)
 def test_all_known_families_prepare_five_seconds(self):
  for model in KNOWN:
   with self.subTest(model=model):
    s=self.ready(model);v=s.view(1)
    self.assertEqual((v.phase,v.remaining,v.step,v.highlight),('preparing',5,0,()))
    self.assertFalse(v.can_next);self.assertNotIn('next',render(v,0)[1])
    self.assertEqual(s.view(5).remaining,1)
    v=self.scan(s,6);self.assertEqual(v.step,1);self.assertFalse(v.can_next)
 def test_modern_automatic_later_steps(self):
  s=self.ready('iPhone14,4')
  v=self.scan(s,6);self.assertEqual(dict(v.highlight),{'up':'tap'})
  v=self.scan(s,7.5);self.assertEqual(dict(v.highlight),{'down':'tap'})
  v=self.scan(s,9);self.assertEqual(dict(v.highlight),{'side':'hold'});self.assertFalse(v.can_next)
  v=self.scan(s,10,[]);self.assertEqual(dict(v.highlight),{'side':'hold','down':'hold'});self.assertEqual(v.remaining,5)
  v=self.scan(s,15,[]);self.assertEqual(dict(v.highlight),{'side':'release','down':'hold'});self.assertEqual(v.remaining,10)
  v=self.scan(s,16,[c.Endpoint('B','DFU','Apple')]);self.assertFalse(v.confirmed)
  v=self.scan(s,18,[c.Endpoint('B','DFU','Apple')]);self.assertTrue(v.confirmed)
 def test_home_timers_no_next(self):
  for model,duration,expected in [('iPhone8,4',10,{'home':'hold','power_top':'hold'}),('iPhone9,1',8,{'side':'hold','down':'hold'})]:
   s=self.ready(model);v=self.scan(s,6);self.assertEqual(v.remaining,duration);self.assertEqual(dict(v.highlight),expected)
   v=self.scan(s,6+duration);self.assertEqual(v.step,2);self.assertEqual(v.remaining,10)
   self.assertFalse(v.can_next)
 def test_no_screen_transition_does_not_guess(self):
  s=self.ready('iPhone14,4')
  for t in (6,7.5,9,15,20,29):v=self.scan(s,t)
  self.assertFalse(v.active);self.assertFalse(v.confirmed);self.assertTrue(v.can_start);self.assertIn('not',v.instruction.lower())
 def test_disconnect_during_preparation_cancels(self):
  s=self.ready('iPhone14,4');v=self.scan(s,3,[])
  self.assertFalse(v.active);self.assertEqual(v.phase,'discovery')
 def test_connected_ring_moves_phone_stays(self):
  s=self.ready('iPhone14,4');s.reset();v=s.view(1)
  a,_=render(v,0);b,_=render(v,2.2)
  self.assertNotEqual(a.crop((20,300,268,365)).tobytes(),b.crop((20,300,268,365)).tobytes())
  self.assertEqual(a.crop((0,75,280,290)).tobytes(),b.crop((0,75,280,290)).tobytes())
if __name__=='__main__':unittest.main()
