import unittest
import torch
import nexus013dar8 as r

class CartographyTests(unittest.TestCase):
    def test_patch(self):
        a=torch.zeros(2,3,4);b=torch.ones_like(a);q=r.patch_channels(a,b,[1,3]);self.assertEqual(float(q.sum()),12);self.assertEqual(float(a.sum()),0)
    def test_patch_shape_guard(self):
        with self.assertRaises(ValueError):r.patch_channels(torch.zeros(2,3),torch.zeros(3,3),[1])
    def test_corruption(self):
        p=torch.tensor([[.8,.1,.1],[.1,.8,.1]]);q=r.corrupt_prior(p,torch.tensor([1,2]));self.assertEqual(q.argmax(-1).tolist(),[1,0]);self.assertTrue(torch.equal(q.sort(-1).values,p.sort(-1).values))
    def test_rank_and_cka(self):
        x=torch.tensor([[0.,0.],[1.,2.],[2.,4.]]);self.assertAlmostEqual(r.effective_rank(x),1.);self.assertAlmostEqual(r.cka(x,x),1.);self.assertEqual(r.effective_rank(torch.ones(4,3)),0.)
    def test_delta(self):
        q=r.delta([0,1,1],[1,1,0],[0,0,1]);self.assertEqual((q['gained'],q['lost'],q['net']),(2,1,1))
    def test_audit(self):r.main(['--device','cpu','--audit-only'])
    def test_error_rank_discovery(self):
        a=torch.tensor([[1.,0.],[1.,0.],[-1.,0.],[-1.,0.]]);self.assertEqual(r.error_rank(a,[0]*4,[0,0,1,1],'head',1),[0]);self.assertEqual(r.error_rank(a,[0]*4,[0]*4,'head',1),[])
    def test_instrument_cleanup(self):
        e=r.m.r1.ConceptEncoder(True);v=r.m.r4.PrefixVerifier();old=torch.backends.mha.get_fastpath_enabled()
        with self.assertRaises(RuntimeError):
            with r.instrument(e,v,lambda n,a:a):raise RuntimeError('test')
        self.assertEqual(torch.backends.mha.get_fastpath_enabled(),old);self.assertFalse(e.context.linear2._forward_pre_hooks);self.assertFalse(v.net[3]._forward_hooks)

    def test_communities(self):
        x=torch.tensor([[0.,0.,3.],[1.,2.,2.],[2.,4.,1.],[3.,6.,0.]])
        q=r.communities(x,[0]*4,[0,0,1,1],'head');self.assertIn([0,1],[g['channels'] for g in q['groups']]);self.assertEqual(sorted(i for g in q['groups'] for i in g['channels']),[0,1,2])
