import unittest, copy
import torch
import nexus013dar2 as n

class RecursiveTests(unittest.TestCase):
    def setUp(self):
        self.public,self.data,self.teachers=n.fixture();self.lex=n.Lexicon(self.public,self.teachers+self.data['train'],{r['id'] for s in ('dev','exam') for r in self.data[s]})
    def test_public_parser(self):
        text='00000001 05 n 01 dog 0 001 @ 00000002 n 0000 | a domestic animal\n00000002 05 n 01 animal 0 000 | living creature\n'
        d=n.parse_taxonomy(text);self.assertEqual(d['00000001']['parents'],('00000002',));self.assertNotIn('code',d['00000001'])
    def test_missing_pointer_rejected(self):
        with self.assertRaises(ValueError):n.parse_taxonomy('00000001 05 n 01 dog 0 001 @ 00000002 n 0000 | animal')
    def test_private_label_rejected(self):
        p=copy.deepcopy(self.public);p['base-0']['code']=5
        with self.assertRaises(ValueError):n.Lexicon(p,self.teachers,set())
    def test_heldout_label_rejected(self):
        r=self.data['exam'][0]
        with self.assertRaises(ValueError):n.Lexicon(self.public,self.teachers+[r],{r['id']})
    def test_gloss_no_target_id(self):
        with self.assertRaises(ValueError):n.build_graph(self.lex,'a dog','gloss','exam-0-0')
    def test_taxonomy_no_teacher_target(self):
        with self.assertRaises(ValueError):n.build_graph(self.lex,'','taxonomy','base-0')
    def test_recursive_gloss(self):
        for r in self.data['exam']:
            g=n.build_graph(self.lex,r['gloss'],'gloss');self.assertEqual(n.resolve(n.exact_distances(g)),r['label']);self.assertLessEqual(len(g['nodes']),16)
    def test_recursive_linked(self):
        for r in self.data['exam']:
            g=n.build_graph(self.lex,r['gloss'],'linked');self.assertEqual(n.resolve(n.exact_distances(g)),r['label'])
    def test_contradiction(self):
        self.assertIsNone(n.resolve({0:2,1:2}));self.assertIsNone(n.resolve({0:2,1:3},True));self.assertEqual(n.resolve({0:2,1:3}),0)
    def test_cycle_bounded(self):
        p=copy.deepcopy(self.public);p['mid-0']['parents']=('mid-0',);lex=n.Lexicon(p,self.teachers,set());g=n.build_graph(lex,'','taxonomy','mid-0');self.assertLessEqual(len(g['nodes']),16);self.assertIsNone(n.resolve(n.exact_distances(g)))
    def test_unknown_abstains(self):
        g=n.build_graph(self.lex,'zzunrecognizable','gloss');self.assertIsNone(n.resolve(n.exact_distances(g)))
    def test_recovery(self):
        self.assertEqual(n.hybrid(1,0,0),0);self.assertEqual(n.safe(1,.99,0,0,.9,'agreement'),0);self.assertIsNone(n.safe(1,.99,0,2,.9,'supported'))
    def test_permutation(self):
        g1=n.build_graph(self.lex,'a zqmida','linked',seed=1);g2=n.build_graph(self.lex,'a zqmida','linked',seed=2);self.assertNotEqual(g1['mapping'],g2['mapping']);self.assertEqual(n.exact_distances(g1),n.exact_distances(g2))
    def test_counterfactual(self):
        r=self.data['exam'][0];g=n.build_graph(self.lex,self.data['exam'][-1]['gloss'],'gloss');self.assertNotEqual(n.resolve(n.exact_distances(g)),r['label'])
    def test_calibration_no_qualification(self):
        r=[dict(label=0)];q=[dict(direct=1,confidence=1.,gloss_strict=1,linked_strict=1)];c,_=n.calibrate(r,q);self.assertEqual(c['mode'],'abstain');self.assertIsNone(n.safe_apply(q[0],c))
    def test_negative_probe(self):
        g=n.build_graph(self.lex,'a zqmida','linked');d=n.exact_distances(g);self.assertEqual(d[-1],n.r9.r7.UNREACH);self.assertEqual(n.resolve(d),0);d[-1]=1;self.assertIsNone(n.resolve(d))
    def test_oracle_control(self):
        g=n.build_graph(self.lex,'a zqmida','linked');self.assertEqual(n.solve_graphs([g],{},torch.device('cpu'),True),[n.exact_distances(g)])
    def test_teacher_root_uses_gloss_not_label(self):
        p={'x':dict(words=('animal',),gloss='an organism with voluntary movement',parents=())};self.assertEqual(n.teacher_roots(p,set())[0]['label'],0);self.assertEqual(n.teacher_roots(p,{'x'}),[])
if __name__=='__main__':unittest.main()
