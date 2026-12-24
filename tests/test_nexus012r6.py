import unittest, random, copy
import torch
import nexus012r6 as m

class PremiseTests(unittest.TestCase):
    def setUp(self):
        self.d=torch.device('cpu'); self.net=m.PremiseVerifier().eval()
        self.row=dict(id='fixture',family='certified',graph={'truth_mask':1},neural=[.005,.5,.5],bayes=[.005,.5,.5],preds=[2 if i%2==0 else 1 for i in range(8)],gold=[2 if i%2==0 else 1 for i in range(8)],expected=1,witness_predictions=[[4 if i%2==0 else 3 for i in range(8)]]+[[7]*8 for _ in range(3)],witnesses=[dict(pair=('A','B'),certified=True,accuracy=1.,observed=3)]+[dict(pair=('A','C'),certified=True,accuracy=1.,observed=7) for _ in range(3)])
    def test_public_boundary(self):
        p=m.public(self.row);self.assertNotIn('graph',p);self.assertNotIn('gold',p);self.assertNotIn('expected',p);self.assertTrue(all('observed' not in c for c in p['cards']))
    def test_injection(self):
        x=m.inject(self.row);self.assertEqual(x['injected_bit'],0);self.assertEqual(x['neural'][0],.005)
    def test_no_observation_no_filter(self):self.assertEqual(m.allowed(m.public(self.row),{}),list(range(8)))
    def test_false_premise_recovery(self):
        for arm in ('logical','hybrid'):
            z=m.trajectory(self.row,arm,self.net,self.d,1,1.01);self.assertEqual(z['prediction'],1);self.assertEqual(z['queries'],1);self.assertTrue(z['trace'][-1]['initial_rejected']);self.assertIn(1,z['trace'][-1]['compatible'])
    def test_no_budget(self):self.assertEqual(m.trajectory(self.row,'hybrid',self.net,self.d,0,1.01)['prediction'],m.ABSTAIN)
    def test_noisy_not_hard_filter(self):
        p=m.public(self.row);p['cards'][0]['certified']=False;self.assertEqual(m.allowed(p,{0:3}),list(range(8)))
    def test_abstained_solver_not_hard_filter(self):
        p=m.public(self.row);p['wp'][0][1]=m.ABSTAIN;self.assertIn(1,m.allowed(p,{0:3}))
    def test_contradiction_abstains(self):
        p=m.public(self.row);self.assertEqual(m.allowed(p,{0:16}),[]);self.assertEqual(m.consensus(p,[]),m.ABSTAIN)
    def test_uninformative(self):
        row=copy.deepcopy(self.row);row['witness_predictions'][0]=[3]*8
        z=m.trajectory(row,'hybrid',self.net,self.d,4,1.01);self.assertEqual(z['prediction'],m.ABSTAIN);self.assertEqual(z['queries'],4)
    def test_query_independent_of_unrevealed_observation(self):
        row=copy.deepcopy(self.row);row['witnesses'][0]['observed']=4
        a=m.trajectory(self.row,'hybrid',self.net,self.d,1,1.01);b=m.trajectory(row,'hybrid',self.net,self.d,1,1.01);self.assertEqual(a['trace'][0]['query'],b['trace'][0]['query']);self.assertEqual(a['trace'][0]['confidence'],b['trace'][0]['confidence'])
    def test_network_shape(self):self.assertEqual(self.net(torch.zeros(2,8,5),torch.zeros(2,8,4,7)).shape,(2,8))
    def test_witness_not_direct_answer(self):
        cs=m.prev.cases_for(99133,3,set(),m.prev.KNOWN,False);g=m.graph_for(cs,99134,set(),0,False);w=m.witnesses(g,'certified',random.Random(42));forbidden=set(g['disputed'])|{(g['start'],g['goal']),(g['goal'],g['start'])};self.assertTrue(all(tuple(x['pair']) not in forbidden for x in w));self.assertEqual(len(set(tuple(x['pair']) for x in w)),4)
    def test_witness_selection_independent_of_truth(self):
        cs=m.prev.cases_for(99135,3,set(),m.prev.KNOWN,False);g=m.graph_for(cs,99136,set(),0,False);a=m.witnesses(g,'certified',random.Random(42));g['truth_mask']^=7;b=m.witnesses(g,'certified',random.Random(42));self.assertEqual([x['pair'] for x in a],[x['pair'] for x in b])

if __name__=='__main__':unittest.main()
