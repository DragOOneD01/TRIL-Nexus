import itertools, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import nexus013b as n

class CurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.aliases={c:"country"+c.lower() for c in set(itertools.chain.from_iterable(n.a13.SCOPES.values()))}
        cls.rows=n.make_rows(cls.aliases)
        cls.known={s:n.a13.with_index(n.a13.parse(s,n.a13.fixture_source(s)[0],True)) for s in n.a13.CATALOG}
    def test_split_isolation(self):
        self.assertTrue(n.validate_splits(self.rows))
    def test_public_no_labels(self):
        r=self.rows['train'][0];p=n.public(r)
        self.assertEqual(set(p),{'id','scope','parts','roster','entity_codes'})
        self.assertRegex(p['id'],r'^[0-9a-f]{32}$')
    def test_pair_split_shared_scopes(self):
        seen={}
        for split,rows in self.rows.items():
            for r in rows:self.assertEqual(seen.setdefault(r['pair'],split),split)
    def test_template_order(self):
        for rows in self.rows.values():
            for r in rows:
                if r['label']=='reject':continue
                p=r['program'];a,b=self.aliases[p['start']],self.aliases[p['goal']]
                mentions=[w for w in __import__('re').findall('[a-z]+',' '.join(r['parts'])) if w in (a,b)]
                self.assertEqual(mentions,[a,b] if r['label'].endswith('12') else [b,a])
    def test_bounds_distance(self):
        self.assertEqual(n.answer('distance',(3,3)),{'status':'supported','value':3})
        self.assertEqual(n.answer('distance',(3,1)),{'status':'unknown'})
        self.assertEqual(n.answer('distance',(16,16)),{'status':'supported','value':'unreachable'})
    def test_bounds_boolean(self):
        self.assertEqual(n.answer('reachability',(4,1)),{'status':'supported','value':True})
        self.assertEqual(n.answer('reachability',(16,1)),{'status':'unknown'})
        self.assertEqual(n.answer('within',(4,3),2),{'status':'supported','value':False})
        self.assertEqual(n.answer('within',(4,1),2),{'status':'unknown'})
    def test_unsupported(self):
        self.assertEqual(n.answer('reject',(1,1)),{'status':'unsupported'})
    def test_core_abstain_not_negative(self):
        self.assertEqual(n.answer('reachability',(-1,-1)),{'status':'unknown'})
    def test_diagnostic_selects_repair(self):
        rows=[dict(r,prediction={'op':'reject'}) for r in self.rows['diagnostic']]
        p=n.select_curriculum(rows,1.0);self.assertEqual({x['family'] for x in p['lessons'] if x['kind']=='repair'},set(n.FAMILIES)-{'unsupported'})
        self.assertFalse(p['promotion_authorized']);self.assertEqual(p['weight_updates'],0)
        self.assertEqual(n.select_curriculum(rows,.8)['action'],'diagnose_core_before_training')
    def test_existing_parser_adapter(self):
        row=next(r for r in self.rows['diagnostic'] if r['family']=='legacy')
        with patch.object(n.sem,'predict',return_value=[('start',1.),('goal',1.)]):
            out=n.old_parse(None,[n.public(row)],None)[0][0]
        self.assertEqual(out,row['program'])
    def test_old_parser_refuses_new_full_question(self):
        row=next(r for r in self.rows['diagnostic'] if r['family']=='distance')
        with patch.object(n.sem,'predict',return_value=[('reject',0.)]):
            self.assertEqual(n.old_parse(None,[n.public(row)],None)[0][0],{'op':'reject'})
    def test_grounding_unknown_does_not_invent(self):
        worlds=n.teacher_worlds({});r=next(r for r in self.rows['train'] if r['family']=='distance')
        self.assertEqual(n.grounding(r,worlds),{'status':'unknown'})
    def test_reject_bad_memory(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p);(root/'memory.json').write_text(json.dumps({'schema':1,'sources':{}}))
            with self.assertRaises(ValueError):n.restore(root)
    def test_deterministic_data(self):
        self.assertEqual(self.rows,n.make_rows(self.aliases))
if __name__=='__main__':unittest.main()
