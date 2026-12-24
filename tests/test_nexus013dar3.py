import copy, unittest
import torch
import nexus013dar3 as n

class EpistemicTests(unittest.TestCase):
    def setUp(self):
        self.public,self.data,self.teachers=n.r2.fixture();self.lex=n.r2.Lexicon(self.public,self.teachers,set());self.text=self.data['exam'][0]['gloss'];self.h=n.hypotheses(self.lex,self.text)[0]
    def test_multiple_positions(self):
        h=n.hypotheses(self.lex,'a dog with a hammer and a plant');self.assertGreaterEqual(len({x['pos'] for x in h}),3);self.assertLessEqual(len(h),n.HEADS)
    def test_alternate_senses_reserved(self):
        public=copy.deepcopy(self.public);public['extra']=dict(words=('dog',),gloss='a tool',parents=())
        lex=n.r2.Lexicon(public,self.teachers,set());hs=n.hypotheses(lex,'dog hammer tree water bread')
        self.assertGreaterEqual(sum(h['pos']==0 for h in hs),2)
    def test_replay_never_exam(self):
        data=n.r1.foundation(smoke=True)
        with self.assertRaises(ValueError):n.replay_rows(data,'exam')
        ids={r['id'] for r in n.replay_rows(data,'train')};self.assertTrue(ids);self.assertTrue(all(':train:' in x for x in ids))
    def test_role_pairs(self):
        rr=n.role_challenge();self.assertEqual(len(rr),60)
        for a,b in zip(rr[::2],rr[1::2]):
            self.assertEqual(a['group'],b['group']);self.assertNotEqual(a['label'],b['label']);self.assertEqual(sorted(n.r1.tokenize(a['gloss'])),sorted(n.r1.tokenize(b['gloss'])))
    def test_negation_cue(self):
        h=n.hypotheses(self.lex,'not a hammer but a dog');self.assertTrue(next(x for x in h if x['phrase']=='hammer')['negated']);self.assertFalse(next(x for x in h if x['phrase']=='dog')['negated'])
    def test_boundary_cue(self):
        h=n.hypotheses(self.lex,'a dog with a hammer');self.assertTrue(next(x for x in h if x['phrase']=='hammer')['after_boundary'])
    def test_branch_distances(self):
        g=n.branch(self.lex,self.h,'linked');p=n.r2.exact_distances(g);self.assertEqual(n.reachable(p),{0:3});self.assertEqual(p[-1],n.r9.r7.UNREACH)
    def test_branch_independence(self):
        hs=n.hypotheses(self.lex,'a dog with a hammer');g=[n.branch(self.lex,h,'linked') for h in hs];self.assertTrue(all(x['relations'][0][1]==h['node'] for x,h in zip(g,hs)));self.assertTrue(all(len(x['nodes'])<=15 for x in g))
    def test_cap_and_absent(self):
        g=n.branch(self.lex,self.h,'linked',cap=3);self.assertTrue(g['truncated']);self.assertNotIn(g['negative_goal'],g['mapping'].values())
    def test_permutation(self):
        a=n.branch(self.lex,self.h,'linked',1);b=n.branch(self.lex,self.h,'linked',2);self.assertNotEqual(a['mapping'],b['mapping']);self.assertEqual(n.r2.exact_distances(a),n.r2.exact_distances(b))
    def test_invalid_negative(self):
        self.assertEqual(n.reachable({-1:1,0:2}),{});self.assertEqual(n.reachable({0:2}),{})
    def test_unknown(self):self.assertEqual(n.hypotheses(self.lex,'zzunrecognizable'),[])
    def record(self):
        rec,core=n.collect([self.text],self.lex,{},torch.device('cpu'),True,[[.1]*10],[[.1]*10],3);self.assertEqual(core['correct'],core['total']);return rec[0]
    def test_features_no_exact_leak(self):
        q=self.record();a=n.features(q);b=copy.deepcopy(q)
        for h in b['heads']:
            for m in h['modes'].values():m['exact']={0:99};m['graph']['mapping']={}
        self.assertEqual(a,n.features(b));self.assertEqual(len(a[0]),n.FEATURES)
    def test_ablation(self):
        q=self.record();self.assertTrue(any(x[11] for x in n.features(q)));self.assertTrue(all(not any(x[8:]) for x in n.features(q,graph=False)))
    def test_forced_prior(self):
        q=self.record();q['direct']=[.91]+[.01]*9;p=n.forced_priors([q],1)[0];self.assertNotEqual(n.top(p),0);self.assertEqual(max(p),.91);self.assertEqual(sorted(p),sorted(q['direct']))
    def test_abstain(self):
        q=self.record();self.assertIsNone(n.safe_apply(q,dict(neural=0,prob=[.1]*10,margin=0),None))
    def test_model_shape(self):self.assertEqual(tuple(n.Verifier()(torch.zeros(2,10,n.FEATURES)).shape),(2,10))
    def test_calibration_no_qualification(self):
        q=self.record();out=dict(neural=1,prob=[.01,.91]+[.01]*8,margin=.9);self.assertIsNone(n.calibrate([dict(label=0)],[q],[out]))
    def test_counterfactual(self):
        q=self.record();other=self.data['exam'][-1]['gloss'];rec,_=n.collect([other],self.lex,{},torch.device('cpu'),True,[q['direct']],[q['foundation']],2);self.assertNotEqual(n.features(q),n.features(rec[0]))
if __name__=='__main__':unittest.main()
