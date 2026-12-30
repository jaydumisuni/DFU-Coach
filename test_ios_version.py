import unittest
import dfu_coach as c
from coach_state import Coach
try:
 from xray_apple_identity import query_product_details
except ImportError:query_product_details=None
class VersionTests(unittest.TestCase):
 def test_explicit_product_version_only(self):
  self.assertIsNotNone(query_product_details)
  def run(a,t):
   if a[0].endswith("idevice_id.exe"):return "A"
   return {"ProductType":"iPhone8,4","ProductVersion":"15.8.8","UniqueChipID":"12345"}[a[-1]]
  ev=query_product_details("Normal","C:/tools",run,lambda p:True)
  self.assertEqual((ev.product,ev.version,ev.continuity),("iPhone8,4","15.8.8",12345))
 def test_recovery_never_guesses_version_from_iboot(self):
  self.assertIsNotNone(query_product_details)
  ev=query_product_details("Recovery","C:/tools",lambda a,t:"MODE: Recovery\nPRODUCT: iPhone8,4\nECID: 0x3039\nIBOOT: 7429.62.3",lambda p:True)
  self.assertEqual((ev.product,ev.version,ev.continuity),("iPhone8,4",None,12345))
 def test_same_device_can_display_last_verified_version(self):
  s=Coach();s.observe([c.Endpoint("a","Normal","Apple")],"iPhone8,4",1,1,None,"15.8.8",12345)
  self.assertEqual((s.view(1).ios_version,s.view(1).version_source),("15.8.8","verified"))
  s.observe([c.Endpoint("b","DFU","Apple")],"iPhone8,4",2,3,None,None,12345)
  self.assertEqual((s.view(3).ios_version,s.view(3).version_source),("15.8.8","last verified"))
 def test_different_device_never_inherits(self):
  s=Coach();s.observe([c.Endpoint("a","Normal","Apple")],"iPhone8,4",1,1,None,"15.8.8",12345)
  s.observe([c.Endpoint("b","Recovery","Apple")],"iPhone8,4",2,3,None,None,12346)
  self.assertIsNone(s.view(3).ios_version)
 def test_no_correlation_never_inherits(self):
  s=Coach();s.observe([c.Endpoint("a","Normal","Apple")],"iPhone8,4",1,1,None,"15.8.8",None)
  s.observe([c.Endpoint("b","DFU","Apple")],"iPhone8,4",2,3,None,None,None)
  self.assertIsNone(s.view(3).ios_version)
class VisualPolishTests(unittest.TestCase):
 def test_phone_is_stationary_ring_animated(self):
  from coach_ui import render
  s=Coach();s.observe([c.Endpoint("a","Normal","Apple")],"iPhone8,4",1,1,None,"15.8.8",12345)
  a,_=render(s.view(1),0);b,_=render(s.view(1),2.5)
  self.assertEqual(a.crop((0,75,280,290)).tobytes(),b.crop((0,75,280,290)).tobytes())
  self.assertNotEqual(a.tobytes(),b.tobytes())
 def test_discovery_still_animated(self):
  from coach_ui import render
  s=Coach();s.observe([],None,1,1)
  a,_=render(s.view(1),0);b,_=render(s.view(1),2.5)
  self.assertNotEqual(a.tobytes(),b.tobytes())
if __name__=='__main__':unittest.main()
