import unittest, random, dataclasses
import torch
import nexus012r3 as r
class TestEvidenceGeneralization(unittest.TestCase):
    def setUp(self):self.c=r.make_case(random.Random(42),'hidden_copies','test',True)
    def test_splits(self):
        seen=set();a=r.dataset(1,64,seen);b=r.dataset(2,64,seen,True);self.assertEqual(len(seen),128);self.assertFalse(set(map(r.fingerprint,a))&set(map(r.fingerprint,b)))
    def test_budget(self):
        self.assertEqual(r.decide([.55,.6,.99,.99],.9,1),(r.UNKNOWN,1,.6));self.assertEqual(r.decide([.55,.6,.99,.99],.9,3),(1,2,.99))
    def test_hidden_truth_not_in_tensor(self):
        other=dataclasses.replace(self.c,truth=1-self.c.truth,latent=());x,m=r.encode([self.c.initial,other.initial],torch.device('cpu'));self.assertTrue(torch.equal(x[0],x[1]));self.assertTrue(torch.equal(m[0],m[1]))
    def test_policy_no_claim(self):
        c=dataclasses.replace(self.c,reserve=tuple(dataclasses.replace(x,claim=1-x.claim) for x in self.c.reserve));self.assertEqual([x[-1].card for x in r.prefixes(c)[1:]],[x[-1].card for x in r.prefixes(self.c)[1:]])
    def test_polarity(self):
        m=r.EvidenceNet();rows=self.c.initial;flip=tuple(dataclasses.replace(x,claim=1-x.claim) for x in rows);p=r.neural_prob(m,[rows,flip],torch.device('cpu'));self.assertAlmostEqual(sum(p),1,places=6)
    def test_permutation(self):
        m=r.EvidenceNet();rows=self.c.initial;p=r.neural_prob(m,[rows,rows[::-1]],torch.device('cpu'));self.assertAlmostEqual(*p,places=6)
    def test_oracle_dedup(self):
        p=r.probability(self.c.initial,'oracle',self.c.latent);self.assertAlmostEqual(p,r.probability(self.c.initial+self.c.initial,'oracle',self.c.latent))
    def test_known_dedup(self):
        c=r.make_case(random.Random(1),'duplicates','d');self.assertEqual(len(r.active(c.initial)),len({x.card.group for x in c.initial}));self.assertEqual(r.active(c.initial),r.active(c.initial+c.initial))
    def test_conflict(self):
        rs=self.c.initial;x=dataclasses.replace(rs[0],claim=1-rs[0].claim)
        with self.assertRaises(ValueError):r.active(rs+(x,))
    def test_worlds(self):
        self.assertEqual(r.compatible([r.UNKNOWN,1,0]),[2,3]);self.assertEqual(len(r.compatible([r.UNKNOWN]*3)),8)
    def test_graphs(self):
        c=r.dataset(1,24,set());ban=set();gs=r.graph_cases(c,3,ban,8);self.assertEqual(len(ban),64);self.assertTrue(all(len(g['worlds'])==8 for g in gs))
    def test_abstain_threshold(self):
        self.assertEqual(r.decide([1.,1.,1.,1.],1.01,3)[0],r.UNKNOWN)
if __name__=='__main__':unittest.main()
