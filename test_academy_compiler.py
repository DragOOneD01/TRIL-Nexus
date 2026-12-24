import copy, hashlib, json, tempfile, subprocess, sys, unittest
from pathlib import Path
import nexus_academy_compiler as cc
ROOT=Path(__file__).parent

def row(i,k,**d):return {'id':i,'kind':k,'source':'fixture','row':1,'level':'A1','data':d}
def english():
    p=cc.read(ROOT/'academy_english_a1.json');p.pop('legacy_ids_sha256');p.pop('legacy_required');p.pop('baseline_records_sha256')
    rr=[row('v'+str(i),'vocabulary',topic='Food',word=w,part_of_speech='noun',meaning=m,example=e) for i,(w,m,e) in enumerate([('apple','a fruit','I eat an apple.'),('bread','a baked food','We buy bread.'),('rice','a grain','She cooks rice.'),('milk','a drink','He drinks milk.')])]
    rr += [row('profile1','vocabulary_profile',headword='apple',pos='n'),row('profile2','vocabulary_profile',headword='unknown',pos='n'),row('gp','grammar_profile',ID='abc',**{'Grammatical Item':'a rule'})]
    rr += [row('g'+str(i),'grammar',topic='Agreement',lesson='Present',error_type='agreement',right=a,wrong=b,why='A third person singular subject uses the appropriate verb form.') for i,(a,b) in enumerate([('She walks.','She walk.'),('He reads.','He read.'),('It rains.','It rain.'),('He sleeps.','He sleep.')])]
    rr += [row('b1','verbs',verb='walk',third_person='walks',past_simple='walked',past_participle='walked',ing_form='walking',irregular='no',meaning='to go on foot'),row('b2','verbs',verb='learn',third_person='learns',past_simple='learned/learnt',past_participle='learned/learnt',ing_form='learning',irregular='yes',meaning='to acquire knowledge')]
    return p,rr

def compile_eng():
    p,r=english();return cc.compile_curriculum(r,p,'A1')
def legacy(i,skill,split):
    x={'id':i+':'+skill,'source_id':i,'skill':skill,'split':split};return {'count':1,'ids_sha256':hashlib.sha256(json.dumps([x['id']],ensure_ascii=False).encode()).hexdigest(),'entries':[x]}

def physics():
    # A separate synthetic domain, using the same engine and no English mapping.
    p={'schema_version':1,'subject':'Physics (synthetic fixture)','stages':[{'id':'base','requires':[]},{'id':'derived','requires':['base']}], 'kinds':{'unit':{'mode':'teach','stage':'base','unit_by':['group'],'subject_by':['quantity'],'facts':[{'relation':'has_unit','field':'unit'},{'relation':'has_dimension','field':'dimension'}],'channels':{'definition':['definition']}},'symbol':{'mode':'teach','stage':'derived','unit_by':['group'],'subject_by':['unit'],'facts':[{'relation':'has_symbol','field':'symbol'}],'channels':{}}},'recipes':[{'type':'join','id':'quantity_symbol','left':'has_unit','right':'has_symbol','result':'quantity_symbol','authorization':'explicit_pack_rule'},{'type':'bundle','id':'roles','relations':['has_unit','has_dimension'],'authorization':'explicit_pack_rule'}]}
    r=[row('p1','unit',group='SI',quantity='Force',unit='newton',dimension='M L T^-2',definition='Synthetic fixture: force.'),row('p2','symbol',group='symbols',unit='newton',symbol='N')];return p,r

class CompilerTests(unittest.TestCase):
    def test_01_all_rows_accounted(self):
        p,r=english();plan,scope,assess,audit,s=cc.compile_curriculum(r,p,'A1');self.assertEqual(len(audit),len(r));self.assertEqual(s['target_records'],len(r))
    def test_02_deterministic(self):
        p,r=english();self.assertEqual(cc.compile_curriculum(r,p,'A1'),cc.compile_curriculum(r[::-1],p,'A1'))
    def test_03_profile_link(self):
        _,scope,_,_,_=compile_eng();a={r['source_id']:r for r in scope};self.assertTrue(a['profile1']['matching_teaching_source_ids']);self.assertFalse(a['profile2']['matching_teaching_source_ids']);self.assertFalse(a['gp']['matching_teaching_source_ids'])
    def test_04_rule_study_before_witness(self):
        plan,_,assess,_,_=compile_eng();self.assertTrue(assess['candidates']);study={r['source_id']:r for u in plan['units'] for r in u['study']};self.assertTrue(all(any(study[p['source_id']]['channels'].get(k) for k in ('definition','explanation')) for p in assess['candidates']))
    def test_05_holdout_isolation(self):
        plan,_,assess,_,_=compile_eng();blocked={cc.textkey(t) for p in assess['candidates'] for t in p['witnesses']};self.assertTrue(blocked);self.assertFalse(any(cc.leak(x['text'],blocked) for u in plan['units'] for r in u['study'] for ch in r['channels'].values() for x in ch))
    def test_06_negative_channels(self):
        plan,*_=compile_eng();self.assertTrue(any(r['channels'].get('negative') for u in plan['units'] for r in u['study']));self.assertFalse(any(x['text']=='She walk.' for u in plan['units'] for r in u['study'] for x in r['channels'].get('positive',[])))
    def test_07_legacy_transfer_quarantine(self):
        p,r=english();r.append(row('copy','vocabulary',topic='Other',word='apple',part_of_speech='noun',meaning='a type of fruit',example='An apple fell.'));plan,scope,assess,audit,s=cc.compile_curriculum(r,p,'A1',legacy('v0','cloze','transfer'));self.assertEqual(audit['v0'],'LEGACY_QUARANTINE');self.assertEqual(audit['copy'],'LEGACY_QUARANTINE');self.assertEqual(s['legacy']['count'],1)
    def test_08_legacy_hash(self):
        p,r=english();l=legacy('v0','cloze','transfer');l['ids_sha256']='bad';self.assertRaises(ValueError,cc.compile_curriculum,r,p,'A1',l)
    def test_09_verb_alternatives(self):
        plan,*_=compile_eng();u=next(u for u in plan['units'] if u['group']==['learn']);pool=cc.exercise_pool(plan,[u['id']]);q=next(x for x in pool if x['public'].get('relation')=='verb_form:past_simple' and x['public']['operation']=='relation_forward');self.assertEqual(q['expected'],['learned','learnt'])
    def test_10_context_and_bundle(self):
        plan,*_=compile_eng();u=next(u for u in plan['units'] if u['group']==['learn']);pool=cc.exercise_pool(plan,[u['id']]);self.assertTrue(any(x['category']=='structured_application_same_fact' for x in pool));self.assertTrue(any(x['category']=='structured_role_composition_same_facts' for x in pool));self.assertTrue(all(not x['mastery_evidence'] for x in pool))
    def test_11_fresh_no_repeat_exhaustion(self):
        plan,*_=compile_eng();u=next(u for u in plan['units'] if u['group']==['learn']);seen=set()
        for step in range(100):
            b=cc.training_rows(plan,u['id'],step,3)
            if not b['rows']:break
            ids={x['id'] for x in b['rows']};self.assertFalse(seen&ids);seen|=ids
        self.assertEqual(len(seen),len(cc.exercise_pool(plan,[u['id']])));self.assertEqual(b['status'],'EXHAUSTED_NEEDS_NEW_VERIFIED_MATERIAL')
    def test_12_replay_only_mastered(self):
        plan,*_=compile_eng();u=next(u for u in plan['units'] if u['group']==['learn']);v=next(u for u in plan['units'] if u['group']==['walk']);b=cc.training_rows(plan,u['id'],0,8,mastered_units=[v['id']]);self.assertEqual(b['replay'],2);self.assertTrue(all(x['public']['unit_id']==v['id'] for x in b['rows'] if x.get('replay')))
    def test_13_other_subject_same_engine(self):
        p,r=physics();plan,*_=cc.compile_curriculum(r,p,'A1');ids=[u['id'] for u in plan['units']];pool=cc.exercise_pool(plan,ids);self.assertTrue(any(x['category']=='explicit_rule_composition' and x['expected']==['N'] for x in pool));self.assertTrue(any(x['category']=='structured_role_composition_same_facts' for x in pool))
    def test_14_prerequisites(self):
        p,r=physics();plan,*_=cc.compile_curriculum(r,p,'A1');a,b=[u['id'] for u in plan['units']];self.assertEqual(cc.training_rows(plan,b,0,2)['status'],'BLOCKED_PREREQUISITES');self.assertEqual(cc.training_rows(plan,b,0,2,mastered_units=[a])['status'],'READY')
    def test_15_cycle(self):
        p,r=physics();p['stages'][0]['requires']=['derived'];self.assertRaises(ValueError,cc.compile_curriculum,r,p,'A1')
    def test_16_unknown_kind(self):
        p,r=english();r.append(row('bad','unmapped',x='y'));self.assertRaises(ValueError,cc.compile_curriculum,r,p,'A1')
    def test_17_conflicting_contrast(self):
        p,r=english();r=[row('x','grammar',topic='T',lesson='L',error_type='e',right='A correct.',wrong='B correct.',why='Rule one'),row('y','grammar',topic='T',lesson='L',error_type='e',right='B correct.',wrong='A correct.',why='Rule two')];plan,*_=cc.compile_curriculum(r,p,'A1');diag={};pool=cc.exercise_pool(plan,[plan['units'][0]['id']],diag);self.assertEqual(diag['conflicting_exercises_excluded'],1);self.assertFalse(any(x['category']=='source_contrast_recall' for x in pool))
    def test_18_symbols_not_erased(self):
        self.assertNotEqual(cc.textkey('2+3'),cc.textkey('2-3'));self.assertNotEqual(cc.norm('N'),cc.norm('n'))
    def test_19_no_answers_in_pos_prompt(self):
        plan,*_=compile_eng();pool=cc.exercise_pool(plan,[u['id'] for u in plan['units']]);q=[x for x in pool if x['public'].get('relation')=='has_word_class' and x['public']['operation']=='relation_forward'];self.assertTrue(q);self.assertTrue(all(len(x['public']['subject'])==1 for x in q))
    def test_20_cli_report(self):
        p,r=physics()
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);cc.write(d/'p.json',p);cc.write(d/'r.json',r);h=cc.sha(d/'r.json');cp=subprocess.run([sys.executable,str(ROOT/'nexus_academy_compiler.py'),'--records',str(d/'r.json'),'--pack',str(d/'p.json'),'--run',str(d/'run')],capture_output=True,text=True);self.assertEqual(cp.returncode,0,cp.stderr);self.assertEqual(cc.sha(d/'r.json'),h);self.assertFalse(cc.read(d/'run'/'summary.json')['promotion_authorized']);self.assertTrue(list(d.glob('run_report_*.zip')))
    def test_21_real_legacy_manifest_hash(self):
        p=cc.read(ROOT/'academy_english_a1.json');l=cc.read(ROOT/'academy_english_legacy_exam.json');ids=[x['id'] for x in l['entries']];self.assertEqual(len(ids),231);self.assertEqual(hashlib.sha256(json.dumps(ids,ensure_ascii=False).encode()).hexdigest(),p['legacy_ids_sha256'])
    def test_22_no_architecture_changes(self):
        plan,_,_,_,s=compile_eng();self.assertEqual(s['architecture_changes'],0);self.assertFalse(s['training_performed']);self.assertFalse(plan['policy']['parser_veto']);self.assertEqual(plan['policy']['promotion'],'INTEGRATED_SYSTEM_ONLY')
    def test_23_no_fake_assessment_for_single_source(self):
        p,r=english();r=[r[0]];plan,_,a,_,s=cc.compile_curriculum(r,p,'A1');self.assertFalse(a['candidates']);self.assertEqual(plan['units'][0]['independent_assessment_status'],'INSUFFICIENT_INDEPENDENT_WITNESSES')
    def test_24_explicit_unit_dependency(self):
        p,r=physics();p['stages'][1]['requires']=[];p['unit_dependencies']=[{'unit':{'stage':'derived','group':['symbols']},'requires':{'stage':'base','group':['SI']}}];plan,*_=cc.compile_curriculum(r,p,'A1');a,b=[u['id'] for u in plan['units']];self.assertEqual(cc.training_rows(plan,b,0,2)['status'],'BLOCKED_PREREQUISITES');self.assertEqual(cc.training_rows(plan,b,0,2,mastered_units=[a])['status'],'READY')

if __name__=='__main__':unittest.main(verbosity=2)
