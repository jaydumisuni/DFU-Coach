import unittest
from xray_apple_identity import query_product_details
class MoreDetailsTests(unittest.TestCase):
 def test_recovery_board_and_build_are_reported_not_inferred(self):
  ev=query_product_details("Recovery","C:/tools",lambda a,t:"MODE: Recovery\nPRODUCT: iPhone8,4\nMODEL: n69ap\nIBFL: 0x1d",lambda p:True)
  self.assertEqual(ev.hardware,"n69ap")
  self.assertIsNone(ev.build)
  self.assertIsNone(ev.version)
 def test_normal_opt_in_detail_keys(self):
  calls=[]
  def run(a,t):
   calls.append(a)
   if a[0].endswith("idevice_id.exe"):return "A"
   return {"ProductType":"iPhone8,4","ProductVersion":"15.8.8","UniqueChipID":"12345","HardwareModel":"N69AP","BuildVersion":"19H999"}[a[-1]]
  ev=query_product_details("Normal","C:/tools",run,lambda p:True,more=True)
  self.assertEqual((ev.hardware,ev.build),("N69AP","19H999"))
  self.assertTrue(all(a[-1] not in ("SerialNumber","IMEI","ActivationState") for a in calls))
if __name__=='__main__':unittest.main()
