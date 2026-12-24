import unittest
from dataclasses import replace
import torch
import nexus008 as n

class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=torch.device('cpu');n.setup(8,cls.d,threads=2)
    def fixture(self):
        q=n.r6.Input('g',(('A','B'),('B','C'),('C','D'),('E','F'),('F','G')),'A','forward',3,'base')
        # Artificial scores for unit tests only; actual experiment uses neural scores.
        a=[[-10.]*n.N for _ in range(n.N)];v=[[-10.]*n.N for _ in range(n.N)]
        for x,y in q.edges:a[n.IDX[x]][n.IDX[y]]=10.;v[n.IDX[x]][n.IDX[y]]=10.
        return q,(a,v)
    def test_committed_error_propagates(self):
        q,t=self.fixture();z,inj=n.initial_trace(q,t[0],'single',7)
        self.assertEqual(len(inj),1);i=inj[0]['hop'];self.assertNotEqual(inj[0]['proposed'],inj[0]['committed']);self.assertEqual(z[i],inj[0]['committed'])
        if i+1<len(z):self.assertEqual(z[i+1],n.ranked(t[0][z[i]],1)[0])
        self.assertEqual((z,inj),n.initial_trace(q,t[0],'single',7))
    def test_rollback_localizes_and_repairs(self):
        q,t=self.fixture();r=n.recover(q,t,[1,5,6],'rollback_top4',2,0.)
        self.assertEqual(r['first_reject'],1);self.assertEqual(r['trace'],[1,2,3]);self.assertEqual(r['proposal_steps'],2);self.assertFalse(r['abstained'])
    def test_budget_and_abstention(self):
        q,t=self.fixture();r=n.recover(q,t,[1,5,6],'rollback_top4',1,0.)
        self.assertTrue(r['abstained']);self.assertEqual(r['trace'],[1,2]);self.assertEqual(r['proposal_steps'],1)
        self.assertTrue(n.recover(q,t,[1,5,6],'verify_only',0,0.)['abstained'])
    def test_clean_preserved(self):
        q,t=self.fixture();r=n.recover(q,t,[1,2,3],'rollback_top4',0,0.)
        self.assertEqual(r['trace'],[1,2,3]);self.assertEqual(r['proposal_steps'],0);self.assertIsNone(r['first_reject'])
    def test_topk_when_top1_wrong(self):
        q,t=self.fixture();t[0][1][5]=11.
        z=n.recover(q,t,[1,5,6],'rollback_top1',3,0.);self.assertTrue(z['abstained'])
        r=n.recover(q,t,[1,5,6],'rollback_top4',3,0.);self.assertEqual(r['trace'],[1,2,3]);self.assertFalse(r['abstained'])
    def test_labels_excluded(self):
        q,t=self.fixture();task=n.r6.Task(**n.asdict(q),trace=('B','C','D')); other=replace(task,trace=('E','F','G'))
        for x in (task,other):
            with self.assertRaises(TypeError):n.initial_trace(x,t[0],'single',7)
            with self.assertRaises(TypeError):n.recover(x,t,[1,5,6],'rollback_top4',3,0.)
        self.assertEqual(n.r6.public(task),n.r6.public(other))
    def test_split_and_graph_labels(self):
        a=n.dataset(12,'train',1,set()); seen={n.r5.gh(q.edges) for q in a};b=n.dataset(13,'exam',1,seen);self.assertFalse(seen&{n.r5.gh(q.edges) for q in b})
        self.assertEqual(max(q.hops for q in a),3);self.assertEqual(max(q.hops for q in b),15)
        for q in a+b:
            self.assertEqual(len({x for x,y in q.edges}),len(q.edges));self.assertEqual(len({y for x,y in q.edges}),len(q.edges));es=set(q.edges if q.direction=='forward' else ((y,x) for x,y in q.edges))
            self.assertTrue(all(e in es for e in zip((q.query,)+q.trace,q.trace)))
    def test_calibration(self):
        z=torch.tensor([[-2.,2.,-1.,1.]]); y=torch.tensor([[0.,1.,0.,1.]])
        c=n.calibrate(z,y);self.assertEqual(c['balanced_accuracy'],1.);self.assertEqual(c['fp'],0);self.assertEqual(c['fn'],0)
    def test_neural_cache_parity_and_frozen(self):
        core=n.r3.HLR(n.r6.config(True)).eval().requires_grad_(False);v=n.r5.Verifier().eval();q,_=self.fixture();t,info=n.neural_tables(core,v,[q],self.d,8)
        z=n.r4.logits(core,[q],self.d)[0,[ord(x) for x in n.SYMBOLS]];self.assertTrue(torch.allclose(z,torch.tensor(t[(q.edges,q.direction)][0][n.IDX[q.query]]),atol=2e-4,rtol=2e-4));self.assertEqual(info['core_queries'],16);self.assertTrue(all(p.grad is None for p in core.parameters()))
if __name__=='__main__':unittest.main()
