"""Academy: generic declarative rule compiler, offline, independent of TRIL.
Prepare a review bundle from the existing curriculum; compile reviewed finite rules.
No model imports, no training, no checkpoint writes, no automatic rule acceptance.
"""
import argparse, collections, hashlib, itertools, json, re, time, zipfile
from pathlib import Path

VERSION=1
MAX_COMBINATIONS=100000

def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'
def write(p,o): Path(p).write_text(dump(o),encoding='utf-8')
def digest(o): return hashlib.sha256(dump(o).encode('utf-8')).hexdigest()
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def review_rows(plan):
    out={}
    for unit in plan['units']:
        for rec in unit['study']:
            if rec['formal_rule_status']!='NEEDS_SOURCE_RULE_FORMALIZATION': continue
            item={'source_id':rec['source_id'],'source':rec['source'],'unit_id':unit['id'],'group':unit['group'],'subject':rec['subject'],'channels':{k:v for k,v in rec['channels'].items() if k in ('definition','explanation','positive','negative','note')}}
            require(item['source_id'] not in out,'duplicate source id')
            item['evidence_sha256']=digest(item)
            out[item['source_id']]=item
    return out

def load_curriculum(path):
    summary=read(path/'summary.json'); hashes=summary['output_hashes']
    # Read study-only material and attribution, never the private exam file.
    names=('curriculum_local.json','scope_local.json','unit_summary.json','attribution.json')
    inputs={n:sha(path/n) for n in names}
    require(all(inputs[n]==hashes[n] for n in names),'curriculum input hash mismatch')
    plan=read(path/names[0]);require(plan['policy']['parser_veto'] is False,'parser veto policy mismatch')
    require(plan['policy']['promotion']=='INTEGRATED_SYSTEM_ONLY','promotion policy mismatch')
    return plan,read(path/names[1]),read(path/names[2]),read(path/names[3]),inputs

def make_review(plan,scope,units,attribution):
    rows=review_rows(plan); share=[]; withheld=[]
    # Conservative license filter. Full curriculum and private exam stay local.
    for r in rows.values():
        a=attribution.get(r['source'],{}); license=a.get('license','')
        if re.match(r'^CC BY 4\.0(?:\s|$)',license): share.append(r)
        else: withheld.append({'source_id':r['source_id'],'unit_id':r['unit_id'],'source':r['source'],'evidence_sha256':r['evidence_sha256']})
    linked=sum(bool(x['matching_teaching_source_ids']) for x in scope)
    return {'schema_version':VERSION,'subject':plan['subject'],'level':plan['level'],'rule_review_rows':share,'nonshareable_rule_refs':withheld,'attribution':{k:attribution[k] for k in sorted({r['source'] for r in share})},'scope':{'total':len(scope),'linked':linked,'unlinked':len(scope)-linked},'stage_dependencies':[{k:s[k] for k in ('id','requires','after')} for s in plan['stages']],'units':[{k:u[k] for k in ('unit_id','stage','group','study_records','exercise_pool','independent_assessment_status')} for u in units],'status':'REVIEW_REQUIRED','private_exam_loaded':False}

def scalar(v):return v is None or type(v) in (str,int,bool)
def validate_rule(rule, evidence):
    require(isinstance(rule.get('id'),str) and rule['id'],'missing rule id')
    require(rule.get('review_status')=='REVIEWED','rule not reviewed')
    refs=rule.get('source_refs',[]);require(refs,'rule needs source evidence')
    for ref in refs:
        require(ref.get('source_id') in evidence,'source not in eligible study records')
        require(ref.get('evidence_sha256')==evidence[ref['source_id']]['evidence_sha256'],'source review hash mismatch')
    require(len({x['source_id'] for x in refs})==len(refs),'duplicate source ref')
    domains=rule['domains'];require(isinstance(domains,dict) and domains,'missing domains')
    total=1
    for k,vs in domains.items():
        require(isinstance(k,str) and k and isinstance(vs,list) and vs and all(scalar(v) for v in vs),'invalid finite domain')
        require(len({digest(v) for v in vs})==len(vs),'duplicate domain values');total*=len(vs)
        require(total<=MAX_COMBINATIONS,'combination budget exceeded')
    for branch in rule['branches']:
        require(set(branch['when'])<=set(domains),'unknown condition variable')
        for k,v in branch['when'].items():require(any(digest(v)==digest(x) for x in domains[k]),'condition outside domain')
        require(scalar(branch['then']),'invalid conclusion')
    require(rule['branches'],'empty rule branches')
    for p in rule.get('prerequisite_units',[]):require(isinstance(p,str),'invalid prerequisite unit')
    require(isinstance(rule.get('question_relation'),str) and rule['question_relation'],'missing query relation')
    return total

def compile_rule(rule,evidence):
    validate_rule(rule,evidence);keys=sorted(rule['domains']);rows=[];uncovered=0;conflicts=0
    for values in itertools.product(*(rule['domains'][k] for k in keys)):
        a=dict(zip(keys,values)); hits={digest(b['then']):b['then'] for b in rule['branches'] if all(digest(a[k])==digest(v) for k,v in b['when'].items())}
        if not hits:uncovered+=1;continue
        if len(hits)!=1:conflicts+=1;continue
        public={'operation':'apply_reviewed_rule','rule_id':rule['id'],'bindings':a,'query_relation':rule['question_relation']}
        rows.append({'id':digest(public),'public':public,'expected':next(iter(hits.values())),'evidence_source_ids':[r['source_id'] for r in rule['source_refs']],'category':'generated_structured_rule_application','mastery_evidence':False})
    # Deterministic disjoint input combinations. Same rule, not independent
    # external validation or general natural-language transfer. Never reuse IDs.
    rows.sort(key=lambda r:r['id']);n=len(rows);h=max(1,n//5) if n>=5 else 0
    dev=rows[:h];exam=rows[h:2*h];train=rows[2*h:]
    return {'id':rule['id'],'prerequisite_units':rule.get('prerequisite_units',[]),'source_refs':rule['source_refs'],'train':train,'dev_candidate':dev,'exam_candidate':exam,'uncovered':uncovered,'conflicts':conflicts,'status':'REVIEW_REQUIRED' if conflicts or uncovered or not h else 'STRUCTURED_CANDIDATES_ONLY'}

def compile_pack(pack,plan):
    require(pack['schema_version']==VERSION,'rule pack schema mismatch');require(pack['subject']==plan['subject'],'subject mismatch')
    evidence=review_rows(plan);units={u['id'] for u in plan['units']};seen=set();out=[]
    for rule in pack['rules']:
        require(rule['id'] not in seen,'duplicate rule id');seen.add(rule['id'])
        require(set(rule.get('prerequisite_units',[]))<=units,'unknown prerequisite unit')
        out.append(compile_rule(rule,evidence))
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--curriculum',type=Path,required=True);p.add_argument('--run',type=Path,required=True);p.add_argument('--rules',type=Path);a=p.parse_args()
    plan,scope,units,attrib,inputs=load_curriculum(a.curriculum);review=make_review(plan,scope,units,attrib);compiled=None
    if a.rules:compiled=compile_pack(read(a.rules),plan)
    summary={'subject':plan['subject'],'level':plan['level'],'rule_review_total':len(review['rule_review_rows'])+len(review['nonshareable_rule_refs']),'shareable_rule_rows':len(review['rule_review_rows']),'nonshareable_rule_rows':len(review['nonshareable_rule_refs']),'scope':review['scope'],'rules_compiled':len(compiled or []),'training_performed':False,'hlr_inference_performed':False,'architecture_changes':0,'promotion_authorized':False,'inputs_sha256':inputs,'legacy':plan['legacy'],'status':'RULE_REVIEW_REQUIRED' if compiled is None else 'STRUCTURED_RULE_CANDIDATES_ONLY'}
    if compiled is not None:summary['rule_counts']=[{'id':r['id'],**{k:len(r[k]) for k in ('train','dev_candidate','exam_candidate')},'conflicts':r['conflicts'],'uncovered':r['uncovered'],'status':r['status']} for r in compiled]
    require(all(sha(a.curriculum/n)==h for n,h in inputs.items()),'input changed')
    a.run.mkdir(parents=True,exist_ok=False);write(a.run/'summary.json',summary);write(a.run/'rule_review.json',review)
    if compiled is not None:
        write(a.run/'rule_study_local.json',[{k:v for k,v in r.items() if k not in ('dev_candidate','exam_candidate')} for r in compiled]);write(a.run/'rule_assessment_private.json',[{k:r[k] for k in ('id','dev_candidate','exam_candidate')} for r in compiled])
    report=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','rule_review.json'):z.write(a.run/n,n)
        z.write(Path(__file__),'source/nexus_academy_rules.py')
    print(dump(summary));print('REPORT',report.resolve())
if __name__=='__main__':main()
