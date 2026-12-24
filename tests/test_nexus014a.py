import json, tempfile, unittest, zipfile
from types import SimpleNamespace
from pathlib import Path
import torch
import nexus014a as m

class AcademyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):torch.set_num_threads(2)
    def test_probes(self):
        rows=m.probes();self.assertEqual(rows,m.probes());self.assertEqual(len({r['id'] for r in rows}),len(rows));self.assertEqual(len({r['gloss'] for r in rows}),len(rows));self.assertTrue(all(0<=r['label']<10 for r in rows))
        for skill in ('relation_focus','negation_scope','composition_focus'):
            groups={}
            for r in rows:
                if r['skill']==skill:groups.setdefault(r['group'],[]).append(r)
            self.assertEqual(len(groups),40)
            for a,b in groups.values():self.assertNotEqual(a['label'],b['label']);self.assertEqual(sorted(m.r1.tokenize(a['gloss'])),sorted(m.r1.tokenize(b['gloss'])))
    def test_pairs_not_hidden_by_average(self):
        rows=[r for r in m.probes() if r['skill']=='relation_focus'];p=[r['label'] for r in rows];p[0]=p[1];s=m.score(rows,p)['relation_focus'];self.assertEqual(s['correct'],79);self.assertEqual(s['groups_all_correct'],39)
    def test_identity_readout(self):
        e=m.r1.ConceptEncoder(True);before=m.r1.snapshot(e);q=m.identity_probe(e,torch.device('cpu'));self.assertEqual(q['n'],50);self.assertTrue(all(1<=x['rank']<=8 and len(x['candidates'])==8 for x in q['rows']));self.assertTrue(all(torch.equal(v,before[k]) for k,v in e.state_dict().items()))
    def test_gate_no_false_promotion(self):
        s=m.score(m.probes(),[r['label'] for r in m.probes()]);ids={'n':50,'top1':50};assoc={'n':22,'correct':22};ret={'all':{'n':4480,'correct':4479}};p=m.class_plan(s,ids,assoc,ret,None,None,False);self.assertEqual(p[0]['status'],'BELOW_TARGET');self.assertEqual(p[1]['status'],'PARTIAL');self.assertEqual(p[10]['status'],'NOT_TESTED');self.assertTrue(all(not q['promotion_authorized'] for q in p))
    def test_recursive_report_discovery_and_hash(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/'a'/'b';folder.mkdir(parents=True);p=folder/'NEXUS-013DAR1_report_test.zip';data=b'{"a":1}'
            with zipfile.ZipFile(p,'w') as z:z.writestr('x.json',data);z.writestr('summary.json',json.dumps({'output_hashes':{'x.json':m.sha(data),'bad.json':'wrong'}}));z.writestr('bad.json',b'{}')
            a=m.Archive(root,'NEXUS-013DAR1');self.assertEqual(a.obj('x.json'),{'a':1});self.assertRaises(ValueError,a.obj,'bad.json')
            q=folder/'NEXUS-013DAR1_report_other.zip'
            with zipfile.ZipFile(q,'w') as z:z.writestr('summary.json','{}')
            self.assertRaises(ValueError,m.Archive,root,'NEXUS-013DAR1');self.assertEqual(m.Archive(root,'NEXUS-013DAR1',p).path,p)
    def test_adaptive_map_smoke(self):
        # Exact solver only to test glue; not a trained-core or accuracy result.
        d=torch.device('cpu');public,data,teacher=m.r2.fixture();lex=m.r2.Lexicon(public,teacher,set());e=m.r1.ConceptEncoder(True);base=m.r1.ConceptEncoder(True);v=m.r4.PrefixVerifier();rows=data['exam'][:12];before=m.cart.model_digest(e,v)
        rec,out,stats=m.r4.adaptive([{'gloss':r['gloss']} for r in rows],lex,{},d,True,e,base,lex.words,v,None,None,5);p,mp=m.activation_map(e,v,base,rows,rec,lex.words,d);self.assertEqual(p,[q['pred'] for q in out]);self.assertEqual(set(mp),set(m.cart.LAYERS));self.assertEqual(before,m.cart.model_digest(e,v));self.assertEqual(stats['correct'],stats['total'])
    def test_reduced_neural_core_glue(self):
        # Random reduced core: execution-only test, not a validated accuracy result.
        d=torch.device('cpu');m.setup(140001,d,threads=2);models,_,_=m.r9.load_models(SimpleNamespace(small=True,audit_only=True),d)
        public,data,teacher=m.r2.fixture();lex=m.r2.Lexicon(public,teacher,set());e=m.r1.ConceptEncoder(True);base=m.r1.ConceptEncoder(True);v=m.r4.PrefixVerifier();rows=data['exam'][:4]
        rec,out,stats=m.r4.adaptive([{'gloss':r['gloss']} for r in rows],lex,models,d,False,e,base,lex.words,v,None,None,9);pred,_=m.activation_map(e,v,base,rows,rec,lex.words,d);self.assertEqual(pred,[q['pred'] for q in out]);self.assertGreater(stats['total'],0)
        rows,_=m.r9.mixed_dataset(140103,1,set());rows=rows[:4];rendered=[m.r11.render(q,140103+i,'seen') for i,q in enumerate(rows)];pubs=[m.r11.compile_doc(doc,gold) for doc,gold in rendered];self.assertTrue(all(m.r11.same_input(p,q) for p,q in zip(pubs,rows)))
        p=m.r11.FactorizedParser().to(d);self.assertEqual(len(m.r11.parse_docs(p,[doc for doc,_ in rendered],d,.8)),4)
        for mode in ('clean','single'):self.assertEqual(len(m.r11.execute(models,pubs,140103,mode,d,16)),4)
if __name__=='__main__':unittest.main()
