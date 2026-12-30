import unittest
import dfu_coach as core
from coach_state import Coach
try:
 from xray_apple_identity import query_product
except ImportError:query_product=None

class AutoTests(unittest.TestCase):
 def test_product_only_query_no_auto_pairing(self):
  calls=[]
  def run(args,timeout):
   calls.append(args)
   return "test-device" if args[0].endswith("idevice_id.exe") else "iPhone14,4"
  self.assertIsNotNone(query_product)
  self.assertEqual(query_product("Normal","C:/tools",run,lambda p:True),"iPhone14,4")
  self.assertEqual(calls[1][1:],["-s","-u","test-device","-k","ProductType"])
 def test_ambiguous_provider_never_queries(self):
  calls=[]
  def run(args,timeout):calls.append(args);return "A\nB\n"
  self.assertIsNotNone(query_product)
  self.assertIsNone(query_product("Normal","C:/tools",run,lambda p:True))
  self.assertEqual(len(calls),1)
 def test_recovery_mode_mismatch(self):
  self.assertIsNotNone(query_product)
  self.assertIsNone(query_product("DFU","C:/tools",lambda a,t:"MODE: Recovery\nPRODUCT: iPhone14,4",lambda p:True))
 def test_no_manual_button_selection(self):
  s=Coach();s.observe([core.Endpoint("a","Normal","Apple")],None,1,1)
  self.assertFalse(s.view(1).can_start)
  self.assertNotIn("choose",s.view(1).instruction.lower())
 def test_connected_13_mini(self):
  s=Coach();s.observe([core.Endpoint("a","Normal","Apple")],"iPhone14,4",1,1)
  self.assertTrue(s.view(1).can_start)
  self.assertEqual(s.view(1).title,"iPhone 13 mini")

if __name__=='__main__':unittest.main()
