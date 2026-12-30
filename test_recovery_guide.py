import unittest
import dfu_coach as c
from coach_state import Coach, KNOWN
from coach_ui import render

class RecoveryGuideTests(unittest.TestCase):
 def coach(self, model="iPhone14,4", mode="Normal"):
  s=Coach();s.observe([c.Endpoint("A",mode,"Apple")],model,1,1)
  return s
 def scan(self,s,t,mode="Normal",identity="A",product=None):
  rows=[] if mode is None else [c.Endpoint(identity,mode,"Apple")]
  s.observe(rows,product,s.seq+1,t)
  return s.view(t)
 def test_two_sibling_actions_replace_start(self):
  v=self.coach().view(1);_,targets=render(v)
  self.assertIn("dfu",targets);self.assertIn("recovery",targets)
  self.assertNotIn("start",targets)
  self.assertLess(targets["dfu"][2],targets["recovery"][0])
 def test_recovery_already_present_does_not_offer_action(self):
  s=self.coach(mode="Recovery");v=s.view(1);_,targets=render(v)
  self.assertIn("dfu",targets);self.assertNotIn("recovery",targets)
  self.assertEqual(v.mode,"Recovery")
  self.assertFalse(s.start(1,"Recovery"))
 def test_no_recovery_action_for_unknown_ambiguous_stale_or_dfu(self):
  for s,t in [(self.coach(None),1),(self.coach(mode="DFU"),1),(self.coach(),12)]:
   with self.subTest(t=t,mode=s.rows[0].mode):
    self.assertNotIn("recovery",render(s.view(t))[1]);self.assertFalse(s.start(t,"Recovery"))
  s=self.coach();s.observe([c.Endpoint("A","Normal","Apple"),c.Endpoint("B","Normal","Apple")],"iPhone14,4",2,2)
  self.assertNotIn("recovery",render(s.view(2))[1]);self.assertFalse(s.start(2,"Recovery"))
 def test_modern_recovery_power_off_reconnect(self):
  s=self.coach();self.assertTrue(s.start(1,"Recovery"))
  self.assertEqual((s.view(1).goal,s.view(1).phase,s.view(1).remaining),("Recovery","preparing",5))
  v=self.scan(s,6);self.assertEqual(v.step,1);self.assertFalse(v.highlight);self.assertIn("unplug",v.instruction.lower())
  self.assertIn("off",v.instruction.lower())
  v=self.scan(s,7,mode=None)
  self.assertEqual((v.phase,v.goal,v.step),("transition","Recovery",2));self.assertEqual(dict(v.highlight),{"side":"hold"})
  self.assertIn("off",v.instruction.lower());self.assertIn("plug",v.instruction.lower())
  self.assertIn("release",v.instruction.lower());self.assertFalse(v.recovery_confirmed)
  for t in (12,18,24,30):
   v=self.scan(s,t,mode=None)
  self.assertTrue(v.active);self.assertEqual(v.asset,"face-id-phone.png")
  v=self.scan(s,31,mode="Recovery",identity="B",product="iPhone14,4")
  self.assertEqual(v.mode,"Recovery");self.assertFalse(v.recovery_confirmed);self.assertFalse(v.active)
  v=self.scan(s,32,mode="Recovery",identity="B")
  self.assertTrue(v.recovery_confirmed);self.assertFalse(v.confirmed);self.assertIn("release",v.instruction.lower())
 def test_older_recovery_holds_single_correct_button_while_reconnecting(self):
  for model,expected in [("iPhone9,1",{"down":"hold"}),
    ("iPhone9,2",{"down":"hold"}),("iPhone8,1",{"home":"hold"}),
    ("iPhone8,4",{"home":"hold"}),("iPhone12,8",{"side":"hold"}),("iPhone14,6",{"side":"hold"})]:
   with self.subTest(model=model):
    s=self.coach(model);self.assertTrue(s.start(1,"Recovery"))
    v=self.scan(s,6);self.assertEqual(v.highlight,())
    v=self.scan(s,7,mode=None);self.assertEqual(dict(v.highlight),expected)
    self.assertIsNone(v.remaining);self.assertEqual(v.total,2)
    self.assertIn("release",v.instruction.lower());self.assertIn("cable",v.instruction.lower())
 def test_recovery_early_detach_retains_countdown_then_reconnect_guide(self):
  s=self.coach();self.assertTrue(s.start(1,"Recovery"))
  v=self.scan(s,2,mode=None);self.assertEqual((v.goal,v.phase,v.step,v.remaining),("Recovery","transition",0,4))
  self.assertEqual(v.asset,"face-id-phone.png")
  v=self.scan(s,6,mode=None);self.assertEqual(v.step,2);self.assertEqual(dict(v.highlight),{"side":"hold"})
 def test_recovery_timeout_never_confirms_or_executes(self):
  s=self.coach("iPhone8,4");self.assertTrue(s.start(1,"Recovery"));self.scan(s,6)
  for t in (10,15,20,25,30,36,40):
   v=self.scan(s,t)
  self.assertFalse(v.active);self.assertFalse(v.recovery_confirmed);self.assertFalse(v.confirmed)
  self.assertEqual(v.mode,"Normal")
 def test_recovery_detach_timeout_never_confirms(self):
  s=self.coach();self.assertTrue(s.start(1,"Recovery"));self.scan(s,6);self.scan(s,7,mode=None)
  for t in range(12,73,5):v=self.scan(s,t,mode=None)
  self.assertFalse(v.active);self.assertFalse(v.recovery_confirmed);self.assertEqual(v.phase,"discovery")
 def test_recovery_discovery_never_misreports_dfu(self):
  s=self.coach();self.assertTrue(s.start(1,"Recovery"))
  self.scan(s,6);self.scan(s,7,mode=None)
  v=self.scan(s,11,mode="DFU",identity="B",product="iPhone14,4")
  self.assertFalse(v.recovery_confirmed);self.assertFalse(v.active);self.assertEqual(v.mode,"DFU")
 def test_recovery_replacement_normal_cancels(self):
  s=self.coach();self.assertTrue(s.start(1,"Recovery"));self.scan(s,6);self.scan(s,7,mode=None)
  v=self.scan(s,8,mode="Normal",identity="B",product="iPhone8,4")
  self.assertFalse(v.active);self.assertFalse(v.recovery_confirmed);self.assertEqual(v.mode,"Normal")
 def test_recovery_confirm_requires_two_matching_fresh_observations(self):
  s=self.coach(mode="Recovery")
  self.assertFalse(s.view(1).recovery_confirmed)
  self.assertFalse(self.scan(s,2,mode="Recovery",identity="B").recovery_confirmed)
  self.assertTrue(self.scan(s,3,mode="Recovery",identity="B").recovery_confirmed)
  self.assertFalse(s.view(14).recovery_confirmed)
 def test_all_supported_known_models_have_recovery_guidance(self):
  for product in KNOWN:
   with self.subTest(product=product):
    s=self.coach(product);self.assertTrue(s.start(1,"Recovery"))
    v=self.scan(s,6);self.assertTrue(v.active);self.assertEqual(v.goal,"Recovery")
    if v.family=="iPad without Home":
     self.assertEqual(v.highlight,(("up","tap"),))
     self.assertEqual(self.scan(s,7.5).highlight,(("down","tap"),))
     self.assertEqual(self.scan(s,9).highlight,(("power_top","hold"),))
    elif v.family=="iPad with Home":
     self.assertEqual(v.highlight,(("home","hold"),("power_top","hold")))
    else:
     v=self.scan(s,7,mode=None);self.assertEqual(v.step,2);self.assertTrue(v.highlight)
    if product.startswith("iPad"):
     self.assertFalse(self.scan(s,10,mode="Recovery",identity="B",product=product).recovery_confirmed)
     self.assertTrue(self.scan(s,11,mode="Recovery",identity="B").recovery_confirmed)
if __name__=="__main__":unittest.main()
