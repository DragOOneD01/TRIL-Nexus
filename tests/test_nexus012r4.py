import dataclasses, math, random, unittest
import torch
import nexus012r4 as r

class EpistemicTests(unittest.TestCase):
    def setUp(self):
        self.pred=[4,3,3,2,1,1,1,1]
        self.cases=r.r.dataset(18,3,set());self.cards=[r.r.order_cards([x.card for x in c.reserve])[:3] for c in self.cases]
        self.sc=[dict(neural=[.5,.9,.99,.99],bayes=[.5,.8,.99,.99]) for _ in range(3)]
    def test_world_mass(self):
        for p in ([0,1,.5],[.2,.3,.9]):
            m=r.world_mass(p);self.assertAlmostEqual(sum(m),1);self.assertTrue(all(x>0 for x in m))
        with self.assertRaises(ValueError):r.world_mass([math.nan,.1,.2])
    def test_mass_merges_equal_answers(self):
        self.assertAlmostEqual(r.distribution(self.pred,[.2,.4,.7])[1],.7)
    def test_invariant(self):
        self.assertEqual(r.candidate([2]*8,[.5]*3,[.5]*3,'robust_targeted'),(2,1.,True))
        self.assertEqual(r.candidate([-1]*8,[.5]*3,[.5]*3,'robust_targeted')[0],-1)
    def test_uncertain_mass_not_renormalized(self):
        v,c,_=r.candidate([1,-1]*4,[.4,.5,.5],[.4,.5,.5],'soft_targeted');self.assertEqual(v,1);self.assertAlmostEqual(c,.6)
    def test_relevant_information(self):
        preds=[i>>2 for i in range(8)];self.assertAlmostEqual(r.gain(preds,[.5]*3,0,.9),0);self.assertGreater(r.gain(preds,[.5]*3,2,.9),0)
        t=r.trajectory(preds,self.sc,self.cards,'soft_targeted',3);self.assertEqual(t[0]['next_claim'],2)
    def test_budget_and_future(self):
        t=r.trajectory(self.pred,self.sc,self.cards,'soft_targeted',0);self.assertEqual(len(t),1);self.assertEqual(sum(t[0]['used']),0)
        sc=[dict(neural=[.5,0,0,0],bayes=[.5,1,1,1]) for _ in range(3)];self.assertEqual(t,r.trajectory(self.pred,sc,self.cards,'soft_targeted',0))
        t=r.trajectory(self.pred,self.sc,self.cards,'robust_targeted',9);self.assertEqual(sum(t[-1]['used']),9);self.assertTrue(all(max(x['used'])<=3 for x in t))
        self.assertLessEqual(r.select(t,1.01,3)[1],3)
    def test_reversal(self):
        preds=[i>>2 for i in range(8)];sc=[dict(neural=[.5]*4,bayes=[.5]*4) for _ in range(3)];sc[2]=dict(neural=[.95,.05,.01,.01],bayes=[.95,.05,.01,.01]);t=r.trajectory(preds,sc,self.cards,'soft_targeted',3)
        self.assertEqual(t[0]['prediction'],1);self.assertEqual(t[1]['prediction'],0)
    def test_disagreement(self):
        self.assertEqual(r.candidate([i>>2 for i in range(8)],[.5,.5,.99],[.5,.5,.01],'robust_targeted')[0],-1)
    def test_known_failure(self):
        t={a:{'9':.9999} for a in r.SOFT};k=r.known_failure(t);self.assertEqual(k['hard']['prediction'],2);self.assertEqual(k['expected'],1);self.assertGreater(k['true_world_mass'],0);self.assertEqual(k['full_evidence_soft']['robust_targeted']['prediction'],-1)
    def test_public_scores_no_truth(self):
        m=r.r.EvidenceNet();d=torch.device('cpu');c=self.cases[0];other=dataclasses.replace(c,truth=1-c.truth,latent=());self.assertEqual(r.public_scores(m,[c],d),r.public_scores(m,[other],d))
    def test_calibration(self):
        t=[dict(prediction=1,confidence=.99,invariant=False,used=[0,0,0])];rows=[dict(expected=0,traces={a:t for a in r.SOFT})];out=r.calibrate(rows);self.assertTrue(all(out[a]['9']>.99 for a in r.SOFT))
    def test_hard_budget(self):
        for b in r.BUDGETS:self.assertLessEqual(r.hard(self.pred,self.sc,b)['queries'],b)
if __name__=='__main__':unittest.main()
