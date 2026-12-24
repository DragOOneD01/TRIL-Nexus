import unittest, copy
import torch
import nexus013dar8r1 as h

class HomeostasisTests(unittest.TestCase):
    def test_scale_cap_and_floor(self):
        self.assertEqual(h.scale_for(1.,.001),16.)
        self.assertEqual(h.scale_for(1.,1e-10),1.)
        self.assertEqual(h.scale_for(1.,2.),1.)
        self.assertAlmostEqual(h.scale_for(1.,.05),5.)
    def test_static_and_global(self):
        g=torch.tensor([1.,2.]);o=torch.tensor([-.2,.1]);r=torch.tensor([.1,-.2])
        self.assertTrue(torch.allclose(h.combine('static',g,o,r)[0],g+o+r))
        self.assertTrue(torch.allclose(h.combine('global_replay',g,o,r)[0],g+4*o+4*r))
    def test_two_constraints(self):
        g=torch.tensor([-2.,-3.,4.]);a=torch.tensor([1.,0.,0.]);b=torch.tensor([0.,1.,0.])
        q=h.projection(g,a,b);self.assertTrue(torch.allclose(q,torch.tensor([0.,0.,4.])))
    def test_opposing_constraints(self):
        g=torch.tensor([2.,3.]);a=torch.tensor([1.,0.]);q=h.projection(g,a,-a)
        self.assertTrue(torch.allclose(q,torch.tensor([0.,3.])))
    def test_projection_feasible(self):
        gen=torch.Generator().manual_seed(7)
        for _ in range(60):
            g,a,b=torch.randn(3,8,generator=gen)
            q=h.projection(g,a,b)
            self.assertGreaterEqual(float(q@a),-1e-4);self.assertGreaterEqual(float(q@b),-1e-4)
            self.assertLessEqual(float((q-g).norm()),float(g.norm())+1e-5)
    def test_zero_and_feasible(self):
        g=torch.tensor([1.,2.]);z=torch.zeros(2)
        self.assertTrue(torch.equal(h.projection(g,z,z),g))
        self.assertTrue(torch.equal(h.projection(g,g,g),g))
    def test_aggregate_undefined(self):
        out=h.aggregate([dict(x=None,y=-1.),dict(x=2.,y=1.)]);self.assertEqual(out['x']['n'],1);self.assertEqual(out['y']['negative'],1)
    def test_real_architecture_transaction(self):
        m=h.m;d=torch.device('cpu');m.setup(42,d,threads=2)
        e=m.r1.ConceptEncoder(True);v=m.r4.PrefixVerifier();t=m.r1.tensorize([dict(gloss='dog near chair',label=0),dict(gloss='chair near dog',label=1)],d,{});x=torch.randn(2,3,m.K,m.r4.FEATURES)
        edu=h.Education(e,v,(t,x),(t,x),t,copy.deepcopy(e),d,42,4);s=edu.capture();stats=edu.update_arm('homeostasis',2);after=edu.capture();self.assertFalse(m.tx.identical(s,after));self.assertIn('verifier',stats['groups']);self.assertIn('actual_role_cos',stats['groups']['verifier']);self.assertTrue(edu.restore(s));edu.update_arm('homeostasis',2);self.assertTrue(m.tx.identical(after,edu.capture()))
if __name__=='__main__':unittest.main()
