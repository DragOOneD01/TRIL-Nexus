import copy, collections, unittest
import torch
from unittest.mock import patch
import nexus013dar4 as n
class AdaptiveSemanticTests(unittest.TestCase):
    def setUp(self):
        public,data,teachers=n.r2.fixture();self.lex=n.r2.Lexicon(public,teachers,set());self.text=data['exam'][0]['gloss'];self.d=torch.device('cpu')
    def records(self):return [dict(text=self.text,direct=[.1]*10,foundation=[.1]*10,heads=[]) for _ in range(2)]
    def test_limit(self):self.assertLessEqual(len(n.new_heads(self.lex,self.text)),16)
    def test_prefix(self):self.assertEqual(n.new_heads(self.lex,self.text)[:5],n.r3.hypotheses(self.lex,self.text)[:5])
    def test_active_only(self):
        r=self.records();c=[n.new_heads(self.lex,self.text)]*2;s=collections.Counter();n.advance(r,[0],c,self.lex,{},self.d,True,5,1,s);self.assertEqual(r[1]['heads'],[]);self.assertGreater(s['graphs'],0);self.assertEqual(s['total'],s['correct']);before=s['graphs'];n.advance(r,[0],c,self.lex,{},self.d,True,5,1,s);self.assertEqual(s['graphs'],before)
    def test_feature_shape_and_no_exact(self):
        r=self.records();c=[n.new_heads(self.lex,self.text)]*2;s=collections.Counter();n.advance(r,[0],c,self.lex,{},self.d,True,16,1,s);x=n.evidence(r[0]);self.assertEqual(len(x[0]),n.FEATURES);q=copy.deepcopy(r[0]);
        for h in q['heads']:
            for m in h['modes'].values():m['exact']={0:99}
        self.assertEqual(x,n.evidence(q));self.assertTrue(all(not any(v[8:]) for v in n.evidence(q,graph=False)))
    def test_stability(self):
        p=[.91]+[.01]*9;c=dict(threshold=.9,margin=.1,stable=True);self.assertFalse(n.can_stop(p,None,c,0));self.assertTrue(n.can_stop(p,p,c,1));self.assertFalse(n.can_stop(p,p,c,2))
    def test_calibration_no_future_label(self):
        p=[.91]+[.01]*9;q=[.01,.91]+[.01]*8;self.assertEqual(n.simulate([p,q,q],None)[0],2);self.assertIsNone(n.calibrate_safe([dict(label=1)],[[p,p,p]],None))
    def test_model(self):self.assertEqual(tuple(n.PrefixVerifier()(torch.zeros(2,10,n.FEATURES)).shape),(2,10))
    def test_recovery(self):self.assertEqual(n.recovery([dict(label=0),dict(label=1)],[1,1],[0,2]),dict(initial_wrong=1,corrected=1,lost=1,initial_correct=1))
    def test_warm_start(self):
        old=n.r3.Verifier();new=n.warm_start(n.PrefixVerifier(),old);x=torch.randn(4,10,n.FEATURES)
        self.assertTrue(torch.allclose(old(x[...,:24]),new(x),atol=1e-6,rtol=1e-6))
    def test_fresh_rare_split(self):
        rows=[]
        for c,code in enumerate(n.wn.CODES):
            for i in range(24 if c==8 else 36):
                name='zz'+chr(97+c)+chr(97+i//26)+chr(97+i%26)
                rows.append(dict(id=name,words=[name],code=code,gloss='an example definition '+name[::-1]))
        data,counts=n.fresh_curriculum(rows,{k:set() for k in ('id','word','gloss')})
        self.assertEqual(sum(r['label']==8 for r in data['exam']),8);n.wn.validate(data)
    def test_real_budget_advance(self):
        text='dog hammer hand message bread city teacher tree kilogram water dog hammer hand message bread city teacher tree';r=self.records();r[0]['text']=text;r[1]['text']=text
        cand=[n.new_heads(self.lex,text)]*2;self.assertGreater(len(cand[0]),10);stats=collections.Counter();n.advance(r,[0,1],cand,self.lex,{},self.d,True,5,1,stats);self.assertEqual(stats['graphs'],20)
        n.advance(r,[1],cand,self.lex,{},self.d,True,10,1,stats);self.assertEqual(len(r[0]['heads']),5);self.assertEqual(len(r[1]['heads']),10);self.assertEqual(stats['graphs'],30)
        n.advance(r,[1],cand,self.lex,{},self.d,True,16,1,stats);self.assertEqual(len(r[1]['heads']),16);self.assertEqual(stats['graphs'],42)
if __name__=='__main__':unittest.main()
