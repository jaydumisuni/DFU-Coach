import unittest
from dfu_coach import Endpoint
from mode_transition import ExitGuide, exit_steps

class ExitGuideTests(unittest.TestCase):
    def test_known_families_use_correct_restart_actions(self):
        for family, buttons in [
            ("Home",(("home","hold"),("power_top","hold"))),
            ("iPhone 7",(("side","hold"),("down","hold"))),
            ("iPad with Home",(("home","hold"),("power_top","hold"))),
            ("Face ID / iPhone 8+",(("up","tap"),)),
            ("iPad without Home",(("up","tap"),)),
        ]:
            self.assertTrue(exit_steps(family,"iPhone8,4"))
            self.assertEqual(exit_steps(family,"iPhone8,4")[0][2],buttons)
        self.assertFalse(exit_steps(None,None))
    def test_exit_success_requires_two_fresh_normal_observations(self):
        g=ExitGuide("DFU","iPhone14,4","Face ID / iPhone 8+","face-id-phone.png","iPhone 13 mini",0)
        g.observe([Endpoint("dfu","DFU","Apple")],"iPhone14,4",1,1)
        self.assertFalse(g.confirmed)
        g.observe([],None,2,2)
        self.assertFalse(g.confirmed)
        g.observe([Endpoint("normal","Normal","Apple")],"iPhone14,4",3,3)
        self.assertFalse(g.confirmed)
        g.observe([Endpoint("normal","Normal","Apple")],"iPhone14,4",3,4)
        self.assertFalse(g.confirmed)
        g.observe([Endpoint("normal","Normal","Apple")],"iPhone14,4",4,4)
        self.assertTrue(g.confirmed)
    def test_exit_rejects_different_model_and_ambiguity(self):
        for rows,product in [([Endpoint("other","Normal","Apple")],"iPhone8,4"),([Endpoint("a","Normal","Apple"),Endpoint("b","Normal","Apple")],"iPhone14,4")]:
            g=ExitGuide("Recovery","iPhone14,4","Face ID / iPhone 8+","face-id-phone.png","iPhone 13 mini",0)
            g.observe(rows,product,1,1)
            self.assertTrue(g.failed)
            self.assertFalse(g.confirmed)
    def test_no_observation_does_not_confirm_after_timeout(self):
        g=ExitGuide("DFU","iPhone8,4","Home","home-button-phone.png","iPhone SE",0)
        g.tick(70)
        self.assertTrue(g.failed)
        self.assertFalse(g.confirmed)
    def test_early_stale_observation_does_not_advance_confirmation(self):
        g=ExitGuide("Recovery","iPhone14,4","Face ID / iPhone 8+","face-id-phone.png","iPhone 13 mini",10)
        g.observe([Endpoint("normal","Normal","Apple")],"iPhone14,4",1,9)
        self.assertFalse(g.confirmed)
        self.assertEqual(g.count,0)
