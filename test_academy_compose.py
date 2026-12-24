import copy, unittest
import nexus_academy_compose as m
import nexus_academy_rules as r

def fixture(subject='English'):
    record={'source_id':'s1','source':'fixture','subject':['rule'],'formal_rule_status':'NEEDS_SOURCE_RULE_FORMALIZATION','channels':{'explanation':[{'text':'Synthetic evidence only','field':'why'}]},'facts':[]}
    unit={'id':'u1','group':['rule'],'study':[record]}
    plan={'subject':subject,'level':'A1','units':[unit]}
    ev=r.review_rows(plan)['s1'];rule={'id':'r1','review_status':'REVIEWED','source_refs':[{'source_id':'s1','evidence_sha256':ev['evidence_sha256']}],'domains':{'role':['a','b']},'branches':[{'when':{'role':'a'},'then':'base'},{'when':{'role':'b'},'then':'marked'}],'question_relation':'form','prerequisite_units':['u1']}
    for i in range(10):
        sid='f'+str(i); lemma='item'+str(i)
        facts=[{'kind':'lexeme','subject':[lemma],'relation':'marked_form','object':lemma+'s','status':'SOURCE_CLAIM','source_id':sid,'unit_id':'u2'}]
        if i==0: facts.append({**facts[0],'object':lemma+'z'})
        if i==0: plan['units'].append({'id':'u2','group':['lexemes'],'study':[]})
        plan['units'][1]['study'].append({'source_id':sid,'formal_rule_status':'NOT_REQUIRED_BY_MAPPING','facts':facts})
    cfg={'schema_version':1,'subject':subject,'recipes':[{'id':'c1','rule_id':'r1','selector':{'kind':'lexeme','required_relations':['marked_form']},'outputs':{'base':{'type':'subject_field','index':0},'marked':{'type':'fact_relation','relation':'marked_form'}},'query_relation':'surface'}]}
    return plan,{'schema_version':1,'subject':subject,'rules':[rule]},cfg

class Tests(unittest.TestCase):
    def test_composition(self):
        p,k,c=fixture(); x,_=m.compose(p,k,c);self.assertEqual(sum(map(len,x.values())),20)
    def test_group_disjoint(self):
        p,k,c=fixture();x,_=m.compose(p,k,c);g=[{z['group'] for z in v} for v in x.values()];self.assertEqual([len(s) for s in g],[6,2,2]);self.assertFalse(g[0]&g[1] or g[0]&g[2] or g[1]&g[2])
    def test_expected_and_provenance(self):
        p,k,c=fixture();x,_=m.compose(p,k,c);rows=sum(x.values(),[]);z=next(z for z in rows if z['public']['subject']==['item0'] and z['public']['bindings']['role']=='b');self.assertEqual(z['expected_any_of'],['item0s','item0z']);self.assertEqual(z['rule_source_ids'],['s1']);self.assertEqual(z['fact_source_ids'],['f0']);self.assertNotIn('expected_any_of',z['public']);self.assertFalse(z['mastery_evidence'])
    def test_determinism(self):
        p,k,c=fixture();self.assertEqual(m.compose(p,k,c),m.compose(copy.deepcopy(p),copy.deepcopy(k),copy.deepcopy(c)))
    def test_bad_provenance(self):
        p,k,c=fixture();p['units'][1]['study'][0]['facts'][0]['source_id']='wrong';self.assertRaises(ValueError,m.compose,p,k,c)
    def test_unknown_output(self):
        p,k,c=fixture();c['recipes'][0]['outputs']['marked']['relation']='missing';x,d=m.compose(p,k,c);self.assertEqual(sum(map(len,x.values())),10);self.assertEqual(d['missing_form_fact'],10)
    def test_other_subject(self):
        p,k,c=fixture('Physics');self.assertEqual(sum(map(len,m.compose(p,k,c)[0].values())),20)
    def test_duplicate(self):
        p,k,c=fixture();c['recipes'].append({**c['recipes'][0],'id':'c2'});self.assertRaises(ValueError,m.compose,p,k,c)
    def test_scope(self):
        p,k,c=fixture();ev=r.review_rows(p)['s1'];man={'rows':[{'source_id':'s1','evidence_sha256':ev['evidence_sha256'],'dispositions':[{'status':'FORMALIZED_SCOPED','rule_id':'r1'}]}]};a,g=m.scope_audit(p,[{'source_id':'p1','kind':'profile','objective':['one'],'matching_teaching_source_ids':['f0']},{'source_id':'p2','kind':'profile','objective':['two'],'matching_teaching_source_ids':[]}],k,man);self.assertEqual(a['scope_linked'],1);self.assertEqual(a['scope_unlinked'],1);self.assertEqual(g[0]['source_id'],'p2')
if __name__=='__main__':unittest.main(verbosity=2)
