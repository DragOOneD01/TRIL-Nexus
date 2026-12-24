import random, unittest
import torch
import nexus012r2 as n
class TestEvidence(unittest.TestCase):
    def test_duplicates(self):
        a=n.Record(1,1,1,98,100);b=n.Record(2,1,0,10,100)
        self.assertEqual(n.active([b,a,b]),n.active([a,b]));self.assertEqual(n.baseline([a,b,b],'rule'),1);self.assertEqual(n.baseline([a,b,b],'majority'),0)
    def test_revision(self):
        a=n.Record(1,1,0,98,100);b=n.Record(1,2,1,98,100)
        self.assertEqual(n.active([a,b]),(b,))
    def test_equivocation(self):
        with self.assertRaises(ValueError):n.active([n.Record(1,1,0,90,100),n.Record(1,1,1,90,100)])
    def test_bad(self):
        with self.assertRaises(ValueError):n.active([n.Record(1,1,1,101,100)])
    def test_conflict(self):
        a=n.Record(1,1,0,98,100);b=n.Record(2,1,1,96,100)
        self.assertEqual(n.baseline([a,b],'rule'),n.UNKNOWN)
    def test_splits(self):
        s=set();a=n.dataset(1,64,s);b=n.dataset(2,64,s,True)
        self.assertEqual(len(s),128);self.assertFalse({n.fingerprint(x) for x in a}&{n.fingerprint(x) for x in b})
    def test_permutation(self):
        a=n.Record(1,1,1,98,100);b=n.Record(2,1,0,10,100);m=n.EvidenceNet().eval();d=torch.device('cpu')
        with torch.no_grad():torch.testing.assert_close(m(*n.tensorize([[a,b]],d)),m(*n.tensorize([[b,b,a]],d)))
    def test_worlds(self):
        q=n.Query('q',(('A','B'),('B','C')),('A','C'),'A','C','relevant')
        self.assertEqual(len(n.worlds(q,n.UNKNOWN)),2);self.assertEqual(n.consensus([1,2]),n.ABSTAIN);self.assertEqual(n.consensus([2,2]),2);self.assertEqual(n.consensus([n.ABSTAIN,2]),n.ABSTAIN)
    def test_secondary(self):
        c=n.make_case(random.Random(0),'seek_resolve','x');self.assertEqual(c.first,n.UNKNOWN);self.assertEqual(n.baseline(c.initial,'rule'),n.UNKNOWN);self.assertEqual(n.baseline(c.initial+c.reserve,'rule'),c.final)
    def test_no_labels(self):
        with self.assertRaises((TypeError,ValueError)):n.tensorize([n.make_case(random.Random(0),'clear','x')],torch.device('cpu'))
if __name__=='__main__':unittest.main()
