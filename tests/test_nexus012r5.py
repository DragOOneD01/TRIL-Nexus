import unittest, random, copy
import torch
import nexus012r5 as n

class InvestigationTests(unittest.TestCase):
    def setUp(self):
        self.pred=[4,4,4,4,1,1,1,1]
        cs=n.r.dataset(900,3,set()); self.cards=[n.r.order_cards([x.card for x in c.reserve])[:3] for c in cs]
        self.scores=[dict(neural=[.5,.9,.99,.999],bayes=[.5,.9,.99,.999]) for _ in range(3)]
        self.states={u:n.state_at(self.pred,self.scores,self.cards,u) for u in n.STATES}
        self.row=dict(id='fixture',states=self.states,expected=1)
    def test_shape(self):
        self.assertEqual(len(n.STATES),64);x,g=n.tensor_state(self.states[n.ZERO],9);self.assertEqual(n.Investigator()(torch.tensor([x]),torch.tensor([g])).shape,(1,4))
    def test_future_not_read(self):
        other=copy.deepcopy(self.scores);other[2]['neural'][1:]=[0.,0.,0.];self.assertEqual(n.state_at(self.pred,other,self.cards,n.ZERO),self.states[n.ZERO])
    def test_irrelevant_query(self):
        s=self.states[n.ZERO];self.assertEqual(s['influence'],[0.,0.,1.]);self.assertEqual(n.algo(s,n.ZERO,9),2);self.assertEqual(n.forced_action(self.row),0)
    def test_budget(self):
        tr=n.trajectory(self.row,'algorithmic',3,True);self.assertEqual(sum(tr[0]['used']),1);self.assertEqual(sum(tr[-1]['used']),3);self.assertEqual(tr[0]['used'],[1,0,0]);self.assertEqual(tr[0]['action'],2)
        with self.assertRaises(ValueError):n.advance((3,0,0),0)
    def test_targets(self):
        t=n.targets(self.states,1);self.assertGreater(t[(n.ZERO,3)][0][2],t[(n.ZERO,3)][0][0]);self.assertEqual(t[(n.ZERO,0)][1],[False,False,False,True]);self.assertLess(n.targets(self.states,4)[((0,0,3),0)][0][3],0)
    def test_abstain(self):
        tr=n.trajectory(self.row,'invariant',9);self.assertEqual(n.select(tr,1.01)[:2],(n.ABSTAIN,0))
    def test_permutation_equivariance(self):
        net=n.Investigator().eval();x=torch.rand(2,3,20);g=torch.rand(2,10);perm=[2,0,1];a=net(x,g);b=net(x[:,perm],g);torch.testing.assert_close(a[:,perm],b[:,:3]);torch.testing.assert_close(a[:,3],b[:,3])
    def test_no_gain_ablation(self):
        net=n.Investigator(use_gain=False);x=torch.rand(2,3,20);g=torch.rand(2,10);y=x.clone();y[...,9:13]=99;torch.testing.assert_close(net(x,g),net(y,g))
    def test_graph_remap(self):
        cases=n.cases_for(41,24,set(),n.KNOWN,False);graphs=n.graphs_for(cases,42,set(),8,False);byid={c.id:c.truth for c in cases}
        for g in graphs:
            self.assertEqual(g['truth_mask'],sum(byid[c]<<j for j,c in enumerate(g['cases'])))
            for i,w in enumerate(g['worlds']):self.assertEqual(set(w),set(g['edges'])|{e for j,e in enumerate(g['disputed']) if i>>j&1})
    def test_novel_split(self):
        seen=set();cases=n.cases_for(43,24,seen,n.HELD,True);ban=set();gs=n.graphs_for(cases,44,ban,8,True);self.assertEqual(len(ban),64);self.assertEqual({c.family for c in cases},set(n.HELD));self.assertEqual(len(gs),8)
    def test_empty_forced(self):
        stats,rows=n.evaluate([],[],{},True);self.assertEqual(stats[n.PRIMARY]['9']['wrong'],0);self.assertEqual(rows,[])
    def test_calibration_no_wrong(self):
        rows=[self.row|dict(expected=0)];tr=[dict(used=[0,0,0],prediction=1,confidence=.99,invariant=False)];paths=[{a:{b:tr for b in n.BUDGETS} for a in n.ARMS}];t=n.calibrate(rows,paths);self.assertGreater(t[n.PRIMARY]['9'],.99)
    def test_no_truth_in_policy(self):
        row=dict(self.row,policy={a:{(n.ZERO,3):[0.,1.,2.,-1.]} for a in n.LEARNED});self.assertEqual(n.action(row,n.PRIMARY,n.ZERO,3,random.Random(1)),n.action(dict(row,expected=4),n.PRIMARY,n.ZERO,3,random.Random(1)))
if __name__=='__main__':unittest.main()
