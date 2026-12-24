import unittest, random
import torch
import nexus011 as n

class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n.setup(42,torch.device('cpu'));cls.ns=n.names(random.Random(7),'exam')
        cls.rows,_=n.r9.mixed_dataset(7,1,set())
    def test_exact_compile_all_regimes(self):
        for regime in ('seen','combo','novel'):
            for i,q in enumerate(self.rows):
                doc,gold=n.render(q,i,regime);self.assertTrue(n.same_input(n.compile_doc(doc,gold),q));self.assertTrue(all(n.encode(t,doc.roster)[0] is not None for t in doc.sentences))
    def test_holdout_constructions(self):
        for rel in n.PRED:
            sets=[set(n.fact_ids(rel,s,'combo')) for s in ('train','dev','exam')];self.assertEqual(sum(map(len,sets)),len(set.union(*sets)))
        for split in ('train','dev','exam'):
            self.assertTrue(all(n.encode(q.text,q.roster)[0] is not None for q in n.examples(7,split,260)))
    def test_order_minimal_pair(self):
        a,b=self.ns[:2];x,ms=n.tokens(f'the supervision link goes from {a} to {b}.',self.ns);y,ms2=n.tokens(f'the supervision link goes to {a} from {b}.',self.ns)
        self.assertEqual(sorted(x),sorted(y));self.assertNotEqual(x,y);self.assertEqual(ms,ms2)
        for name in ('bag','ordered','factorized'):
            model=n.make_parser(name).eval();xx=torch.tensor([n.encode(t,self.ns)[0] for t in (f'the supervision link goes from {a} to {b}.',f'the supervision link goes to {a} from {b}.')]);z=model(xx);self.assertEqual(z.shape,(2,len(n.LABELS)));self.assertTrue(torch.isfinite(z).all())
            if name=='bag':torch.testing.assert_close(z[0],z[1])
    def test_names_and_oov(self):
        a,b=self.ns[:2];self.assertEqual(n.tokens(f'{a} supervises {b}.',self.ns)[1],('A','B'));self.assertIsNone(n.encode(f'{a} visits {b}.',self.ns)[0]);self.assertIsNone(n.encode(f'{a} supervises outsider.',self.ns)[0]);self.assertIsNone(n.encode(f'{a} supervises @ {b}.',self.ns)[0])
    def test_reject_and_duplicate(self):
        q=self.rows[0];doc,gold=n.render(q,7,'seen');self.assertIsNone(n.compile_doc(doc,('reject',)+gold[1:]));dup=n.Document(doc.id,doc.roster,doc.sentences+(doc.sentences[-1],));self.assertIsNone(n.compile_doc(dup,gold+(gold[-1],)))
    def test_factored_syntax_invariant(self):
        a,b=self.ns[:2];m=n.FactorizedParser().eval();x=torch.tensor([n.encode(f'{a} {v} {b}.',self.ns)[0] for v in ('supervises','supplies','connects')]);f,o,r=m.heads(x);torch.testing.assert_close(f[0],f[1]);torch.testing.assert_close(o[0],o[2]);self.assertFalse(torch.equal(x[0],x[1]));loss=m.loss(x,torch.tensor([1,3,5]));loss.backward();self.assertTrue(torch.isfinite(loss))
    def test_no_gold_at_inference(self):
        m=n.Parser().eval();a,b=self.ns[:2];text=f'{a} supervises {b}.';q=n.Clause(text,self.ns,'R12','seen');q2=n.Clause(text,self.ns,'S21','combo');self.assertEqual(n.predict(m,[q],torch.device('cpu')),n.predict(m,[q2],torch.device('cpu')))
    def test_unsupported(self):
        m=n.FactorizedParser().eval();probes=n.unsupported_probes(7);out=n.predict(m,probes,torch.device('cpu'),0);self.assertTrue(all(label=='reject' for i,(label,_) in enumerate(out) if i%4 in (0,1,2)))

if __name__=='__main__':unittest.main()
