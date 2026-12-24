import unittest, random
import torch
import nexus005r7 as r
from nexus.learning import setup

class AlgorithmicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu'); setup(42,cls.d,2)
        cls.core=r.r6.r3.HLR(r.r6.config(True)).eval().requires_grad_(False)
        cls.rows=r.dataset(41,'dev',2,set())
        cls.pub=list(map(r.public,cls.rows)); cls.cache=r.encode(cls.core,cls.pub,cls.d,4)
    def test_graph_splits_and_long_hops(self):
        rows=[r.dataset(41,s,3,set()) for s in ('train','dev','exam')]
        keys=[{r.r6.r5.gh(q.edges) for q in rr} for rr in rows]
        self.assertFalse(keys[0]&keys[1] or keys[0]&keys[2] or keys[1]&keys[2])
        self.assertTrue(any(q.distance==12 for q in rows[2])); self.assertTrue(all(q.distance<=7 or q.distance==r.UNREACH for q in rows[0]))
        self.assertTrue(any(q.distance==r.UNREACH for q in rows[2]))
    def test_oracle_transition_operator(self):
        # Diagnostic only: true adjacency is used here, never in the experiment model.
        for q in r.dataset(42,'exam',2,set()):
            a=torch.zeros(1,r.N,r.N)
            for i,j in q.edges: a[0,r.SYMBOLS.index(i),r.SYMBOLS.index(j)]=1
            s=torch.tensor([r.SYMBOLS.index(q.start)]); g=torch.tensor([r.SYMBOLS.index(q.goal)])
            states=r.frontiers(a,s,r.H); pred=r.distribution(states,g).argmax(-1).item()
            self.assertEqual(pred,q.distance)
            target=torch.tensor(q.distances)[None,None,:]<=torch.arange(r.H+1)[None,:,None]
            self.assertTrue(torch.equal(states.bool(),target))
    def test_greedy_dead_end(self):
        a=torch.zeros(1,r.N,r.N); a[0,0,1]=.9; a[0,0,2]=.8; a[0,2,3]=.9
        s=torch.tensor([0]); g=torch.tensor([3]); self.assertEqual(r.greedy(a,s,g,r.H).item(),r.UNREACH)
        self.assertEqual(r.distribution(r.frontiers(a,s,r.H),g).argmax(-1).item(),2)
    def test_no_labels(self):
        with self.assertRaises(TypeError): r.encode(self.core,self.rows,self.d,4)
        with self.assertRaises(TypeError): r.features(self.rows,self.cache,self.d)
    def test_distribution_and_permutation(self):
        model=r.Head(64,'frontier_deep').eval(); x,m,s,g=r.features(self.pub[:8],self.cache,self.d)
        p,z,_,_=model(x,m,s,g,r.H); q,_,_,_=model(x.flip(1),m.flip(1),s,g,r.H)
        torch.testing.assert_close(p,q,atol=1e-6,rtol=1e-6); torch.testing.assert_close(p.sum(1),torch.ones(len(p)))
        self.assertTrue((z[:,1:]>=z[:,:-1]).all()); self.assertTrue((p>=0).all())
    def test_gradient_and_frozen_core(self):
        for arm in r.ARMS:
            h=r.Head(64,arm); loss=r.loss_for(h,self.rows[:8],self.cache,self.d,7); loss.backward(); self.assertTrue(torch.isfinite(loss)); self.assertTrue(any(p.grad is not None and torch.isfinite(p.grad).all() for p in h.parameters()))
        self.assertTrue(all(p.grad is None and not p.requires_grad for p in self.core.parameters()))
    def test_padding_is_ignored(self):
        model=r.Head(64,'frontier_deep').eval(); x,m,s,g=r.features(self.pub[:8],self.cache,self.d)
        p,*_=model(x,m,s,g,r.H); xx=torch.cat([x,torch.randn(len(x),3,64)],1); mm=torch.cat([m,torch.zeros(len(x),3,dtype=torch.bool)],1)
        q,*_=model(xx,mm,s,g,r.H); torch.testing.assert_close(p,q,atol=1e-6,rtol=1e-6)
if __name__=='__main__': unittest.main()
