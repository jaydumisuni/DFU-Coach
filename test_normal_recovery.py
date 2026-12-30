import unittest
from pathlib import Path
from dfu_coach import Endpoint
from mode_transition import request_normal_recovery, RecoveryRequest

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.ep=Endpoint("A","Normal","Apple")
        self.calls=[]
        self.rows=[self.ep]
        self.paired=True
    def run_tool(self,args,timeout):
        name=Path(args[0]).name
        self.calls.append(name)
        if name=="idevice_id.exe": return "abc123"
        if name=="idevicepair.exe":
            self.assertEqual(args[1:],["list"]);return "abc123" if self.paired else ""
        if name=="ideviceinfo.exe": return "iPhone14,4"
        if name=="ideviceenterrecovery.exe":
            self.assertEqual(args[1:],["abc123"]);return ""
        raise AssertionError(name)
    def request(self,approved=True):
        return request_normal_recovery(self.ep,"iPhone14,4",approved,Path("apple"),lambda:self.rows,self.run_tool,lambda p:True)
    def test_only_explicit_request_and_existing_trusted_pair(self):
        self.assertEqual(self.request(False),"manual")
        self.assertEqual(self.calls,[])
        self.paired=False
        self.assertEqual(self.request(),"manual")
        self.assertNotIn("ideviceenterrecovery.exe",self.calls)
        self.paired=True
        self.assertEqual(self.request(),"requested")
        self.assertEqual(self.calls.count("ideviceenterrecovery.exe"),1)
    def test_multiple_or_changed_device_no_request(self):
        self.rows=[self.ep,Endpoint("B","Normal","Apple")]
        self.assertEqual(self.request(),"manual")
        self.assertEqual(self.calls,[])
    def test_vanishing_or_wrong_identity_no_request(self):
        self.rows=[Endpoint("B","Normal","Apple")]
        self.assertEqual(self.request(),"manual")
        self.assertEqual(self.calls,[])
    def test_request_success_is_not_confirmation(self):
        g=RecoveryRequest(self.ep,"iPhone14,4","Face ID / iPhone 8+","side.png","iPhone",1)
        g.result("requested")
        self.assertFalse(g.confirmed)
        g.observe([Endpoint("R","Recovery","Apple")],"iPhone14,4",2,2)
        self.assertFalse(g.confirmed)
        g.observe([Endpoint("R","Recovery","Apple")],"iPhone14,4",3,3)
        self.assertTrue(g.confirmed)
    def test_wrong_model_and_multiple_fail(self):
        for rows,product in (([Endpoint("R","Recovery","Apple")],"iPhone8,4"),([self.ep,Endpoint("R","Recovery","Apple")],None)):
            g=RecoveryRequest(self.ep,"iPhone14,4","Face ID / iPhone 8+","side.png","iPhone",1)
            g.result("requested")
            g.observe(rows,product,2,2)
            self.assertTrue(g.failed)
            self.assertFalse(g.confirmed)
 
    def test_ui_auto_requires_fresh_normal_and_disallows_parallel_guides(self):
        from coach_state import Coach
        from coach_ui import render
        for initial in ("Normal","Recovery","DFU"):
            c=Coach();c.observe([Endpoint("A",initial,"Apple")],"iPhone14,4",1,1)
            g=c.start_auto_recovery(1)
            if initial!="Normal":
                self.assertIsNone(g);continue
            self.assertIsNotNone(g)
            self.assertIsNone(c.start_auto_recovery(1))
            self.assertFalse(c.start(1,"DFU"))
            self.assertEqual(c.view(1).phase,"auto-recovery")
            self.assertNotIn("recovery",render(c.view(1),0)[1])
            g.result("requested")
            c.observe([Endpoint("R","Recovery","Apple")],"iPhone14,4",2,2)
            self.assertEqual(c.view(2).phase,"auto-recovery")
            c.observe([Endpoint("R","Recovery","Apple")],"iPhone14,4",3,3)
            self.assertEqual(c.view(3).phase,"auto-confirmed")
            self.assertIn("reset",render(c.view(3),0)[1])
            c.reset()
            self.assertIsNone(c.recovery_request)
    def test_manual_fallback_has_no_second_automatic_attempt(self):
        from coach_state import Coach
        from coach_ui import render
        c=Coach();c.observe([self.ep],"iPhone14,4",1,1)
        g=c.start_auto_recovery(1);g.result("manual")
        self.assertEqual(c.view(1).phase,"auto-failed")
        self.assertIn("reset",render(c.view(1),0)[1])
        self.assertIsNone(c.start_auto_recovery(1))
        c.reset();c.observe([self.ep],"iPhone14,4",2,2)
        self.assertTrue(c.start(2,"Recovery"))
