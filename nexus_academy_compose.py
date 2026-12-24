"""Generic, data-driven composition of reviewed finite rules with local study facts.
No neural model, external calls, exam loading, or promotion. Outputs are practice
and candidate assessments of structured composition, not independent exam results.
"""
import argparse, collections, hashlib, json, time, zipfile
from pathlib import Path
import nexus_academy_rules as rules

MAX_ROWS=100000

def compose(plan, pack, config):
    rules.require(config['schema_version']==1 and config['subject']==plan['subject'],'composition config mismatch')
    compiled={x['id']:x for x in rules.compile_pack(pack,plan)}
    definitions={x['id']:x for x in pack['rules']}
    facts=collections.defaultdict(lambda: collections.defaultdict(list))
    for unit in plan['units']:
        for rec in unit['study']:
            for f in rec['facts']:
                if f['status']!='SOURCE_CLAIM': continue
                rules.require(f['source_id']==rec['source_id'] and f['unit_id']==unit['id'],'study provenance mismatch')
                facts[(f['kind'],tuple(f['subject']))][f['relation']].append(f)
    results=[]; rejects=collections.Counter(); seen=set(); recipe_ids=set()
    for recipe in config['recipes']:
        rid=recipe['id']; rules.require(rid not in recipe_ids,'duplicate recipe'); recipe_ids.add(rid)
        rule=definitions[recipe['rule_id']]; c=compiled[rule['id']]
        if c['conflicts']: raise ValueError('conflicting rule: '+rule['id'])
        cases=[z for split in ('train','dev_candidate','exam_candidate') for z in c[split]]
        selector=recipe['selector']; allowed=recipe['outputs']; req=set(selector['required_relations'])
        rules.require(req,'selector requires factual anchors')
        for (kind,subject), relations in sorted(facts.items()):
            if kind!=selector['kind'] or not req<=set(relations): continue
            if not subject or subject[0] in selector.get('exclude_subject_first',[]): continue
            if selector.get('subject_length') is not None and len(subject)!=selector['subject_length']: continue
            if selector.get('single_token_subject_first') and not subject[0].isalpha(): continue
            for case in cases:
                b=case['public']['bindings']; expected_rule=case['expected']; mapping=allowed.get(expected_rule)
                if mapping is None: rejects['unmapped_rule_output']+=1; continue
                if any(b.get(k)!=v for k,v in recipe.get('where',{}).items()): continue
                anchors=[f for rel in sorted(req) for f in relations[rel]]
                if mapping['type']=='subject_field':
                    ix=mapping['index']; rules.require(type(ix) is int and 0<=ix<len(subject),'bad subject index'); values=[subject[ix]]; evidence=anchors
                elif mapping['type']=='fact_relation':
                    ev=relations.get(mapping['relation'],[])
                    if not ev: rejects['missing_form_fact']+=1; continue
                    values=sorted({f['object'] for f in ev}); evidence=anchors+ev
                    # Explicitly retain alternatives, rather than choosing an arbitrary one.
                else: raise ValueError('unknown output mapping')
                if not values or any(not v for v in values): rejects['empty_result']+=1; continue
                public={'operation':'apply_rule_to_studied_concept','rule_id':rule['id'],'query_relation':recipe['query_relation'],'bindings':b,'subject':list(subject),'subject_kind':kind}
                key=rules.digest(public)
                if key in seen: raise ValueError('duplicate composed question: '+rid)
                seen.add(key)
                if len(seen)>MAX_ROWS: raise ValueError('composition budget exceeded')
                results.append({'id':key,'public':public,'expected_any_of':values,'rule_source_ids':case['evidence_source_ids'],'fact_source_ids':sorted({f['source_id'] for f in evidence}),'prerequisite_units':sorted(set(rule.get('prerequisite_units',[]))|{f['unit_id'] for f in evidence}),'recipe_id':rid,'group':rules.digest({'kind':kind,'subject':subject}),'category':'generated_structured_composition','mastery_evidence':False})
    # Hold out complete subject groups across recipes, not just question IDs.
    groups=sorted({r['group'] for r in results}); n=len(groups); h=max(1,n//5) if n>=5 else 0
    dev=set(groups[:h]); exam=set(groups[h:2*h]); outputs={'train':[],'dev_candidate':[],'exam_candidate':[]}
    for row in sorted(results,key=lambda r:r['id']):
        split='dev_candidate' if row['group'] in dev else 'exam_candidate' if row['group'] in exam else 'train'; outputs[split].append(row)
    assert not (dev&exam)
    return outputs,dict(rejects)

def scope_audit(plan,scope,pack,manifest):
    allids={r['source_id'] for u in plan['units'] for r in u['study']}; reviewed=rules.review_rows(plan)
    manifest_rows=manifest['rows']; rules.require(len({r['source_id'] for r in manifest_rows})==len(manifest_rows),'duplicate review disposition')
    rules.require({r['source_id'] for r in manifest_rows}==set(reviewed),'review disposition coverage mismatch')
    formal=collections.defaultdict(set)
    for rule in pack['rules']:
        for ref in rule['source_refs']: formal[ref['source_id']].add(rule['id'])
    counts=collections.Counter(); gaps=[]
    for rec in manifest_rows:
        sid=rec['source_id']; rules.require(rec['evidence_sha256']==reviewed[sid]['evidence_sha256'],'review manifest hash mismatch')
        assigned={d['rule_id'] for d in rec['dispositions'] if d['status']=='FORMALIZED_SCOPED'}
        rules.require(assigned==formal[sid],'review manifest rule mismatch')
        counts['formalized_scoped' if assigned else 'deferred']+=1
    bykind=collections.defaultdict(collections.Counter)
    for s in scope:
        linked=s['matching_teaching_source_ids'];rules.require(set(linked)<=allids,'scope link not in study records')
        state='linked' if linked else 'unlinked';bykind[s['kind']][state]+=1
        if not linked: gaps.append({'source_id':s['source_id'],'kind':s['kind'],'objective':s['objective'],'status':'NEEDS_SOURCE_OR_REVIEWED_MAPPING'})
    return {'review_dispositions':dict(counts),'scope_by_kind':{k:dict(v) for k,v in bykind.items()},'scope_unlinked':len(gaps),'scope_linked':len(scope)-len(gaps),'scope_status':'NOT_COMPLETE' if gaps else 'LINKS_PRESENT_NOT_MASTERY'},gaps

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--curriculum',type=Path,required=True);p.add_argument('--rules',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--run',type=Path,required=True);a=p.parse_args()
    plan,scope,units,attrib,hashes=rules.load_curriculum(a.curriculum)
    input_files={str(a.curriculum/n):h for n,h in hashes.items()}; input_files.update({str(f):rules.sha(f) for f in (a.rules,a.manifest,a.config)})
    pack=rules.read(a.rules); config=rules.read(a.config);manifest=rules.read(a.manifest)
    c=rules.compile_pack(pack,plan); output,rejected=compose(plan,pack,config); audit,gaps=scope_audit(plan,scope,pack,manifest)
    counts={k:len(v) for k,v in output.items()};groups={k:{r['group'] for r in v} for k,v in output.items()}
    rules.require(all(not groups[a]&groups[b] for a,b in [('train','dev_candidate'),('train','exam_candidate'),('dev_candidate','exam_candidate')]),'subject leakage')
    summary={'subject':plan['subject'],'level':plan['level'],'rule_count':len(c),'rule_structured_counts':{k:sum(len(x[k]) for x in c) for k in ('train','dev_candidate','exam_candidate')},'rule_conflicts':sum(x['conflicts'] for x in c),'rule_uncovered_combinations':sum(x['uncovered'] for x in c),'composition_counts':counts,'composition_groups':{k:len(v) for k,v in groups.items()},'composition_by_recipe':{k:dict(collections.Counter(r['recipe_id'] for r in v)) for k,v in output.items()},'composition_rejected':rejected,**audit,'legacy':plan['legacy'],'inputs_sha256':input_files,'assessment_limits':'Composition holds out complete subject groups from generated practice, not from source study. Direct finite-rule candidates are not independent of composed practice. No natural-language exam authorization.','private_exam_loaded':False,'architecture_changes':0,'training_performed':False,'promotion_authorized':False,'status':'REVIEW_REQUIRED_NOT_READY_FOR_TRAINING'}
    rules.require(all(rules.sha(p)==h for p,h in input_files.items()),'input changed')
    a.run.mkdir(parents=True,exist_ok=False)
    rules.write(a.run/'summary.json',summary); rules.write(a.run/'composed_study_local.json',output['train']); rules.write(a.run/'composed_assessment_private.json',{k:v for k,v in output.items() if k!='train'}); rules.write(a.run/'scope_gaps_local.json',gaps)
    rules.write(a.run/'rule_study_local.json',[{k:v for k,v in x.items() if k not in ('dev_candidate','exam_candidate')} for x in c]); rules.write(a.run/'rule_assessment_private.json',[{k:x[k] for k in ('id','dev_candidate','exam_candidate')} for x in c])
    report=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/nexus_academy_compose.py')
    print(rules.dump(summary));print('REPORT',report.resolve())
if __name__=='__main__':main()
