import unittest
import dfu_coach as c
try:
    from coach_state import Coach
except ImportError:
    Coach = None

class V5Tests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(Coach, "V5 state projection missing")
        self.s=Coach()
    def ep(self, mode='Normal', id='A'):
        return c.Endpoint(id,mode,'Apple mobile device')
    def observe(self, rows, model=None, n=1, ts=1, error=None):
        self.s.observe(rows,model,n,ts,error)
    def test_discovery_hides_phone_and_start(self):
        self.observe([])
        self.assertEqual(self.s.view(1).phase,'discovery')
        self.assertIsNone(self.s.view(1).asset)
        self.assertFalse(self.s.start(1))
    def test_x_known(self):
        self.observe([self.ep()],'iPhone10,3')
        v=self.s.view(1)
        self.assertEqual((v.asset,v.family),('face-id-phone.png','Face ID / iPhone 8+'))
    def test_home_appearance_not_sequence(self):
        for code,family in [('iPhone10,1','Face ID / iPhone 8+'),('iPhone12,8','Face ID / iPhone 8+'),('iPhone14,6','Face ID / iPhone 8+'),('iPhone9,1','iPhone 7'),('iPhone8,4','Home')]:
            s=Coach()
            s.observe([self.ep()],code,1,1)
            self.assertEqual((s.view(1).asset,s.view(1).family),('home-button-phone.png',family))
    def test_unknown_explicit_layout(self):
        self.observe([self.ep()],None)
        self.assertIsNone(self.s.view(1).asset)
        self.assertFalse(self.s.start(1))
        self.assertTrue(self.s.choose('iPhone 8 / SE (2nd/3rd gen)',1))
        self.assertEqual(self.s.view(1).asset,'home-button-phone.png')
        self.assertTrue(self.s.start(1))
    def test_ipad_does_not_render_phone(self):
        self.observe([self.ep()],'iPad13,1')
        self.assertIsNone(self.s.view(1).asset)
        self.assertFalse(self.s.start(1))
    def test_multiple_denies(self):
        self.observe([self.ep(),self.ep(id='B')],'iPhone10,3')
        self.assertEqual(self.s.view(1).phase,'ambiguous')
        self.assertFalse(self.s.start(1))
    def test_dfu_fresh_separate_scans(self):
        d=self.ep('DFU')
        self.observe([d],'iPhone10,3')
        self.assertFalse(self.s.view(1).confirmed)
        self.observe([d],'iPhone10,3',1,1)
        self.assertFalse(self.s.view(1).confirmed)
        self.observe([d],'iPhone10,3',2,3)
        self.assertTrue(self.s.view(3).confirmed)
        self.assertFalse(self.s.view(20).confirmed)
    def test_detach_invalidates(self):
        d=self.ep('DFU')
        self.observe([d],None)
        self.observe([d],None,2,3)
        self.assertTrue(self.s.view(3).confirmed)
        self.observe([],None,3,5)
        self.assertFalse(self.s.view(5).confirmed)
        self.assertIsNone(self.s.view(5).asset)
    def test_replacement_invalidates_manual_selection(self):
        self.observe([self.ep()],None)
        self.s.choose('iPhone 7',1)
        self.assertTrue(self.s.start(1))
        self.observe([self.ep(id='B')],None,2,3)
        self.assertFalse(self.s.view(3).active)
        self.assertIsNone(self.s.view(3).family)
    def test_error_breaks_confirmation(self):
        d=self.ep('DFU')
        self.observe([d],None)
        self.observe([],None,2,3,'USB query failed')
        self.observe([d],None,3,5)
        self.assertFalse(self.s.view(5).confirmed)
    def test_timer_never_confirms(self):
        self.observe([self.ep()],'iPhone9,1')
        self.assertTrue(self.s.start(1))
        self.s.next(1)
        for t in (5,9,19,30):
            self.observe([self.ep()],'iPhone9,1',t,t)
            self.s.tick(t)
        self.assertFalse(self.s.view(30).confirmed)
        self.assertLess(self.s.view(30).progress,100)
    def test_brief_usb_transition_preserves_timed_guidance_without_phone(self):
        self.observe([self.ep()],'iPhone9,1')
        self.s.start(1); self.s.next(1)
        self.observe([],None,2,3)
        v=self.s.view(3)
        self.assertTrue(v.active)
        self.assertEqual(v.phase,'transition')
        self.assertIsNone(v.asset)
        self.assertFalse(v.confirmed)
        self.observe([self.ep('DFU','B')],None,3,5)
        self.assertFalse(self.s.view(5).confirmed)
        self.observe([self.ep('DFU','B')],None,4,7)
        self.assertTrue(self.s.view(7).confirmed)
    def test_reset_is_local(self):
        self.observe([self.ep()],'iPhone10,3')
        self.s.start(1); self.s.reset()
        self.assertFalse(self.s.view(1).active)
        self.assertEqual(self.s.view(1).phase,'detected')

if __name__=='__main__': unittest.main()
