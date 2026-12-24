import copy,itertools,unittest
import torch
import nexus013c as n

class EducationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.aliases={c:'country'+c.lower() for c in set(itertools.chain.from_iterable(n.a13.SCOPES.values()))}
        cls.rows=n.b.make_rows(cls.aliases);cls.train=[n.b.public(r) for r in cls.rows['train']];cls.voc=n.vocabulary(cls.train)
    def test_numeric_and_order(self):
        for r in self.rows['train']:
            if r['family']!='within':continue
            _,ms,nums=n.encode(n.b.public(r),self.voc)
            self.assertEqual(n.compile_program('within',int(r['label'].endswith('21')),ms,nums),r['program'])
    def test_train_vocabulary(self):
        self.assertIn('#unknown',self.voc)
        self.assertNotIn('boundaries',self.voc)
        self.assertEqual({k:self.voc[k] for k in n.sem.VOC},n.sem.VOC)
    def test_all_rows_encodable(self):
        for split in ('train','dev','exam'):
            for r in self.rows[split]:self.assertIsNotNone(n.encode(n.b.public(r),self.voc)[0])
    def test_reject_invalid(self):
        for nums in ((),(0,),(5,),(1,2)):
            self.assertEqual(n.compile_program('within',0,('AT','RO'),nums),n.REJECT)
        self.assertEqual(n.compile_program('distance',0,('AT','AT'),()),n.REJECT)
        self.assertEqual(n.compile_program('distance',0,('AT',None),()),n.REJECT)
        self.assertEqual(n.compile_program('distance',0,('AT','RO'),(1,)),n.REJECT)
    def test_expansion_preserves_original(self):
        old=n.sem.make_parser('factorized');m=n.Candidate(old,self.voc,True);original={k:v.clone() for k,v in m.old.state_dict().items()}
        _,x=n.tensorize(self.train[:8],self.voc,'cpu');opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad]);a,o=m(x);(a.square().mean()+o.square().mean()).backward();opt.step()
        self.assertTrue(all(torch.equal(v,m.old.state_dict()[k]) for k,v in original.items()));self.assertTrue(all(not p.requires_grad for p in m.old.parameters()))
    def test_shared_has_trainable_encoder(self):
        m=n.Candidate(n.sem.make_parser('factorized'),self.voc);self.assertIsNone(m.branch);self.assertTrue(all(p.requires_grad for p in m.old.parameters()))
    def test_no_answer_leak(self):
        row=next(r for r in self.rows['train'] if r['family']=='within');p=n.b.public(row);self.assertFalse(set(p)&{'label','program','grounding','family'});self.assertEqual(n.encode(p,self.voc),n.encode(dict(p,grounding={'value':999}),self.voc))
    def test_wrong_program_not_lucky_answer(self):
        l={'family':'distance','program':{'op':'distance','start':'AT','goal':'RO'},'grounding':{'status':'supported','value':2}}
        p={'op':'distance','start':'RO','goal':'AT'}
        result,_=n.evaluate([{'id':'x','scope':'central_europe','parts':['x']}],[l],[(p,1.)],[l['grounding']]);self.assertEqual(result['joint_correct'],0);self.assertEqual(result['wrong'],1)
    def test_select_zero_loss(self):
        m={f:{'total':10,'correct':10,'wrong_accept':0} for f in ('all',*n.b.FAMILIES)};w=copy.deepcopy(m);w['all']['correct']=9
        self.assertGreater(n.rank(w,{'lost':0}),n.rank(m,{'lost':1}))
    def test_oracle_integration(self):
        scope='central_europe';cs=n.a13.SCOPES[scope];mp=dict(zip(cs,n.r9.SYMBOLS));edges=((mp['AT'],mp['HU']),(mp['HU'],mp['RO']))
        world={scope:(mp,edges,edges)};row={'scope':scope};p={'op':'distance','start':'AT','goal':'RO'}
        self.assertEqual(n.execute([row],[(p,1.)],world,None,'cpu',8,True),[{'status':'supported','value':2}])
    def test_unknown_not_unreachable(self):
        scope='central_europe';mp=dict(zip(n.a13.SCOPES[scope],n.r9.SYMBOLS));p={'op':'reachability','start':'AT','goal':'RO'}
        world={scope:(mp,(),((mp['AT'],mp['RO']),))};self.assertEqual(n.execute([{'scope':scope}],[(p,1.)],world,None,'cpu',8,True),[{'status':'unknown'}])
    def test_retention_individual(self):
        rows=[n.sem.Clause('x',(),'start','seen'),n.sem.Clause('x',(),'goal','seen')];b=[('start',1.),('reject',1.)];p=[('reject',1.),('goal',1.)];self.assertEqual(n.retention(rows,b,p)['lost'],1)
if __name__=='__main__':unittest.main()
