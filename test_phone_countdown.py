import unittest
from coach_state import Coach
import coach_ui as u,dfu_coach as c
class PhoneCountdownTests(unittest.TestCase):
 def test_five_to_one_on_phone_only(self):
  for model in ('iPhone8,4','iPhone14,4','iPhone9,1'):
   s=Coach();s.observe([c.Endpoint('A','Recovery','Apple')],model,1,1);s.start(1)
   self.assertTrue(callable(getattr(u,'prep_countdown',None)))
   frames=[]
   for t,n in [(1,5),(2,4),(3,3),(4,2),(5,1)]:
    v=s.view(t);self.assertEqual(u.prep_countdown(v),n)
    a,_=u.render(v,0);frames.append(a)
   for a,b in zip(frames,frames[1:]):
    self.assertNotEqual(a.crop((100,163,196,257)).tobytes(),b.crop((100,163,196,257)).tobytes())
    self.assertEqual(a.crop((300,280,570,315)).tobytes(),b.crop((300,280,570,315)).tobytes())
   self.assertIsNone(u.prep_countdown(s.view(6)))
 def test_taskbar_style_preserves_layered_and_removes_toolwindow(self):
  self.assertTrue(callable(getattr(u,'taskbar_exstyle',None)))
  self.assertEqual(u.taskbar_exstyle(0x80080),0xc0000)
  self.assertEqual(u.taskbar_exstyle(0xc0000),0xc0000)
 def test_details_available_in_recovery_and_dfu(self):
  for mode in ('Recovery','DFU'):
   s=Coach();s.observe([c.Endpoint('A',mode,'Apple')],'iPhone8,4',1,1);s.observe([c.Endpoint('A',mode,'Apple')],'iPhone8,4',2,2)
   v=s.view(2);a,t=u.render(v,0);self.assertIn('more',t)
   details=u.detail_fields(v,s.product,{'Hardware / board':'n69ap','Build':'Not reported'})
   self.assertEqual(details['Mode'],mode);self.assertEqual(details['Hardware / board'],'n69ap')
   self.assertIn('Not reported',details['iOS version'])
if __name__=='__main__':unittest.main()
