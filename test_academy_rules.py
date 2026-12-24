import copy, unittest
import nexus_academy_rules as r

def fixture(subject='English'):
    record={'source_id':'s1','source':'fixture','subject':['rule'],'formal_rule_status':'NEEDS_SOURCE_RULE_FORMALIZATION','channels':{'explanation':[{'text':'Synthetic evidence only','field':'why'}]}}
    plan={'subject':subject,'level':'A1','units':[{'id':'u1','group':['rule'],'study':[record]}],'stages':[]}
    ev=r.review_rows(plan)['s1'];rule={'id':'r1','review_status':'REVIEWED','source_refs':[{'source_id':'s1','evidence_sha256':ev['evidence_sha256']}],'domains':{'person':[1,2,3],'number':['singular','plural']},'branches':[{'when':{'person':3,'number':'singular'},'then':'marked'},{'when':{'person':1},'then':'base'},{'when':{'person':2},'then':'base'},{'when':{'person':3,'number':'plural'},'then':'base'}],'question_relation':'form','prerequisite_units':['u1']}
    return plan,{'schema_version':1,'subject':subject,'rules':[rule]}
class Tests(unittest.TestCase):
    def test_splits(self):
        p,k=fixture();x=r.compile_pack(k,p)[0];self.assertEqual([len(x[y]) for y in ('train','dev_candidate','exam_candidate')],[4,1,1]);self.assertEqual(len({z['id'] for y in ('train','dev_candidate','exam_candidate') for z in x[y]}),6)
    def test_rule_correct(self):
        p,k=fixture();x=r.compile_pack(k,p)[0];rows=[z for y in ('train','dev_candidate','exam_candidate') for z in x[y]];self.assertTrue(all(z['expected']==('marked' if z['public']['bindings']=={'person':3,'number':'singular'} else 'base') for z in rows))
    def test_no_answer_public(self):
        p,k=fixture();x=r.compile_pack(k,p)[0];self.assertTrue(all('expected' not in z['public'] and not z['mastery_evidence'] for z in x['train']))
    def test_hash(self):
        p,k=fixture();k['rules'][0]['source_refs'][0]['evidence_sha256']='bad';self.assertRaises(ValueError,r.compile_pack,k,p)
    def test_unreviewed(self):
        p,k=fixture();k['rules'][0]['review_status']='DRAFT';self.assertRaises(ValueError,r.compile_pack,k,p)
    def test_missing_source(self):
        p,k=fixture();k['rules'][0]['source_refs'][0]['source_id']='missing';self.assertRaises(ValueError,r.compile_pack,k,p)
    def test_conflict(self):
        p,k=fixture();k['rules'][0]['branches'].append({'when':{'person':3,'number':'singular'},'then':'wrong'});x=r.compile_pack(k,p)[0];self.assertEqual(x['conflicts'],1)
    def test_uncovered(self):
        p,k=fixture();k['rules'][0]['branches'].pop();self.assertEqual(r.compile_pack(k,p)[0]['uncovered'],1)
    def test_budget(self):
        p,k=fixture();k['rules'][0]['domains']['x']=list(range(20000));self.assertRaises(ValueError,r.compile_pack,k,p)
    def test_prerequisite(self):
        p,k=fixture();k['rules'][0]['prerequisite_units']=['missing'];self.assertRaises(ValueError,r.compile_pack,k,p)
    def test_other_subject(self):
        p,k=fixture('Physics');rule=k['rules'][0];rule['domains']={'material':['iron','copper','glass'],'state':['solid','liquid']};rule['branches']=[{'when':{'material':'iron'},'then':'metal'},{'when':{'material':'copper'},'then':'metal'},{'when':{'material':'glass'},'then':'nonmetal'}];rule['question_relation']='material_category';self.assertEqual(sum(len(r.compile_pack(k,p)[0][s]) for s in ('train','dev_candidate','exam_candidate')),6)
    def test_repeat(self):
        p,k=fixture();self.assertEqual(r.compile_pack(k,p),r.compile_pack(copy.deepcopy(k),p))
    def test_license(self):
        p,k=fixture();a=r.make_review(p,[],[],{'fixture':{'license':'unknown'}});self.assertEqual(len(a['rule_review_rows']),0);self.assertEqual(len(a['nonshareable_rule_refs']),1);a=r.make_review(p,[],[],{'fixture':{'license':'CC BY 4.0 https://example.org','credit':'fixture'}});self.assertEqual(len(a['rule_review_rows']),1)
if __name__=='__main__':unittest.main(verbosity=2)
