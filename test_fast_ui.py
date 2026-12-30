import unittest
from coach_state import Coach
import dfu_coach as c
import coach_ui as u
class FastUITests(unittest.TestCase):
 def test_native_enumeration_parser(self):
  self.assertTrue(callable(getattr(c,'parse_present_usb',None)))
  rows=c.parse_present_usb('USB\\VID_05AC&PID_1281\\A\0USB\\VID_05AC&PID_1227&MI_00\\B\0USB\\VID_1234&PID_1227\\C\0\0')
  self.assertEqual([x.mode for x in rows],['Recovery'])
 def test_popup_is_rendered_and_dismissible(self):
  s=Coach();s.observe([c.Endpoint('a','Recovery','Apple')],'iPhone8,4',1,1);v=s.view(1)
  self.assertTrue(callable(getattr(u,'render_details',None)))
  base,targets=u.render(v,0)
  self.assertIn('more',targets)
  a,modal=u.render_details(base,v,s.product,{'Hardware / board':'n69ap','Build':'Not reported'})
  self.assertEqual(set(modal),{'close_details','done_details'})
  self.assertNotEqual(a.tobytes(),base.tobytes())
 def test_ring_has_visible_moving_arc(self):
  s=Coach();s.observe([c.Endpoint('a','Recovery','Apple')],'iPhone8,4',1,1)
  a,_=u.render(s.view(1),0);b,_=u.render(s.view(1),2)
  a=a.crop((20,300,268,365));b=b.crop((20,300,268,365))
  n=sum(max(abs(x-y) for x,y in zip(p,q))>=70 for p,q in zip(a.getdata(),b.getdata()))
  self.assertGreater(n,150)
if __name__=='__main__':unittest.main()
