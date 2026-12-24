"""Academy Curriculum Compiler v1. Generic, offline, data-only domain packs.
No model imports, training, inference, checkpoint writes, or downloads.
Structured source claims are NOT HLR conclusions or demonstrated mastery.
"""
import argparse, collections as C, hashlib, itertools, json, random, re, time, unicodedata, zipfile
from pathlib import Path

VERSION=1

def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'
def write(p,o): Path(p).write_text(dump(o),encoding='utf-8')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ident(o): return hashlib.sha256(dump(o).encode()).hexdigest()
def norm(s,fold=False):
    t=' '.join(unicodedata.normalize('NFC',s).split());return t.casefold().replace('’',"'") if fold else t
def textkey(s): return ' '.join(re.findall(r"\w+(?:'\w+)?|[^\w\s]",norm(s,True),re.UNICODE))
def val(d,field):
    if isinstance(field,dict):
        require(set(field)=={'literal'} and isinstance(field['literal'],str),'invalid literal field');return field['literal']
    if isinstance(field,list): return next((d.get(f,'').strip() for f in field if d.get(f,'').strip()),'')
    return d.get(field,'').strip()
def keyfields(d,fields,aliases=None,fold=False):
    aliases=aliases or {}; out=[]
    for i,f in enumerate(fields):
        x=norm(val(d,f),fold);out.append(aliases.get(str(i),{}).get(x,x))
    return out

def order(stages):
    ids=[s['id'] for s in stages];require(len(ids)==len(set(ids)) and ids,'duplicate/empty stages')
    by={s['id']:s for s in stages};out=[];pending=set(ids)
    for s in stages: require(set(s.get('requires',[])+s.get('after',[]))<=set(ids),'unknown stage prerequisite/order')
    while pending:
        ready=[i for i in ids if i in pending and set(by[i].get('requires',[])+by[i].get('after',[]))<=set(out)]
        require(ready,'prerequisite cycle');out.extend(ready);pending.difference_update(ready)
    return out

def rows_from(raw):
    require(isinstance(raw,(dict,list)),'records must be source map or list')
    if isinstance(raw,dict):
        rows=[]
        for source,rr in raw.items():
            require(isinstance(rr,list),'source must contain a list')
            for r in rr: require(r.get('source')==source,'source identity mismatch');rows.append(r)
    else: rows=raw
    ids=set()
    for r in rows:
        require(all(isinstance(r.get(k),str) and r[k] for k in ('id','source','kind','level')),'invalid record identity')
        require(r['id'] not in ids,'duplicate record id');ids.add(r['id'])
        require(isinstance(r.get('data'),dict) and all(isinstance(k,str) and isinstance(v,str) for k,v in r['data'].items()),'nontext source field')
    return sorted(rows,key=lambda r:r['id'])

def check_pack(pack):
    require(pack.get('schema_version')==VERSION and isinstance(pack.get('subject'),str),'pack schema')
    stages=order(pack['stages']);kinds=pack['kinds'];require(isinstance(kinds,dict) and kinds,'missing kind mappings')
    for k,s in kinds.items():
        require(s.get('mode') in ('scope','teach'),'invalid mode: '+k)
        if s['mode']=='teach':
            require(s['stage'] in stages and s.get('unit_by'),'invalid teaching unit: '+k)
            require(s.get('subject_by'),'missing subject: '+k)
            require(set(s.get('channels',{}))<= {'definition','explanation','positive','negative','note','reference'},'unknown channel')
            require(all(f.get('relation') and f.get('field') for f in s.get('facts',[])),'invalid fact mapping')
        if 'objective' in s:require(s['objective'].get('namespace') and s['objective'].get('fields'),'invalid objective mapping')
    for rec in pack.get('recipes',[]):
        require(rec['type'] in ('context','join','bundle') and rec.get('id'),'unsupported recipe')
        if rec['type']=='context':require(rec.get('relation') and rec.get('contexts') and all(isinstance(x,dict) for x in rec['contexts']),'invalid contexts')
        elif rec['type']=='join': require(all(rec.get(k) for k in ('left','right','result')) and rec.get('authorization')=='explicit_pack_rule','join requires explicit rule')
        else: require(len(set(rec.get('relations',[])))>=2 and rec.get('authorization')=='explicit_pack_rule','bundle requires explicit relations')
    require(len({r['id'] for r in pack.get('recipes',[])})==len(pack.get('recipes',[])),'duplicate recipe id')
    return stages

def objective(r,s):
    o=s.get('objective');return None if not o else [o['namespace'],*keyfields(r['data'],o['fields'],o.get('aliases'),s.get('casefold_keys',False))]
def source_texts(r,s):
    return [val(r['data'],f) for ch in ('positive','negative') for f in s.get('channels',{}).get(ch,[]) if val(r['data'],f)]
def legacy_protection(rows,pack,legacy):
    if not legacy:return set(),set(),set(),{}
    entries=legacy['entries'];ids=[x['id'] for x in entries]
    require(len(ids)==len(set(ids))==legacy['count'],'legacy exam count')
    require(hashlib.sha256(json.dumps(ids,ensure_ascii=False).encode()).hexdigest()==legacy['ids_sha256'],'legacy exam manifest hash')
    if pack.get('legacy_ids_sha256'):require(legacy['ids_sha256']==pack['legacy_ids_sha256'],'unexpected legacy benchmark')
    by={r['id']:r for r in rows};direct={e['source_id'] for e in entries};require(direct<=set(by),'legacy source ids missing')
    iso=set();protected=set();kinds=pack['kinds']
    for e in entries:
        r=by[e['source_id']];s=kinds[r['kind']];protected.update(textkey(t) for t in source_texts(r,s))
        # Preserve transfer identities and exact paradigm retrieval tasks. Scope
        # profiles can still be counted, but cannot become teaching evidence.
        if e['split']=='transfer' or e['skill']=='verb_form':
            o=objective(r,s)
            if o: iso.add(tuple(o[:2]))
    protected.discard('');quarantine=set(direct)
    for r in rows:
        s=kinds.get(r['kind'],{});o=objective(r,s)
        if s.get('mode')=='teach' and o and tuple(o[:2]) in iso:quarantine.add(r['id'])
    return quarantine,protected,iso,{'count':len(ids),'ids_sha256':legacy['ids_sha256'],'direct_source_records':len(direct),'quarantined_records':len(quarantine),'protected_witnesses':len(protected),'protected_objective_identities':len(iso),'status':'LEGACY_FROZEN_NOT_REEVALUATED'}

def leak(t,blocked):
    n=textkey(t)
    if not n:return False
    if n in blocked:return True
    # Entire held-out witness embedded in a longer source field. Do not equate
    # shared vocabulary with leakage. Short witnesses require exact equality.
    return any(len(b.split())>=3 and (' '+b+' ') in (' '+n+' ') for b in blocked)

def compile_curriculum(raw,pack,level,legacy=None):
    stages=check_pack(pack);rows=rows_from(raw);kinds=pack['kinds'];target=[r for r in rows if r['level']==level]
    require(target,'no records at requested level')
    require(all(r['kind'] in kinds for r in target),'unmapped source kinds: '+str(sorted({r['kind'] for r in target}-set(kinds))))
    quarantine,protected,iso,legacy_stats=legacy_protection(target,pack,legacy)
    audit={};units={};scope=[];blocked=protected.copy();proposals=[];groups=C.defaultdict(list)
    for r in target:
        s=kinds[r['kind']];o=objective(r,s)
        if s['mode']=='scope':
            scope.append({'source_id':r['id'],'kind':r['kind'],'objective':o,'data':r['data'],'status':'UNASSESSED'});audit[r['id']]='SCOPE_ONLY';continue
        stage=s['stage'];group=keyfields(r['data'],s['unit_by'],fold=s.get('casefold_keys',False));uid=stage+':'+ident(group)[:16]
        if uid not in units:units[uid]={'id':uid,'stage':stage,'group':group,'study':[],'blocked_source_ids':[],'objective_keys':[],'competence':'UNASSESSED'}
        u=units[uid]
        if r['id'] in quarantine:u['blocked_source_ids'].append(r['id']);audit[r['id']]='LEGACY_QUARANTINE';continue
        groups[uid].append((r,s,o))
    # Propose new held-out witnesses only when their objective has a source-backed
    # explanation that can be studied separately. These are review candidates,
    # never a substitute for the legacy exam or an authorized promotion gate.
    # Distinct exact positive/negative texts globally; no hidden rule as target.
    candidate_seen=set(protected)
    for uid,rr in sorted(groups.items()):
        possible=[]
        for r,s,o in rr:
            if not s.get('assessment_candidate'):continue
            ts=source_texts(r,s);p=[val(r['data'],f) for f in s.get('channels',{}).get('positive',[]) if val(r['data'],f)]
            expl=[val(r['data'],f) for ch in ('definition','explanation') for f in s.get('channels',{}).get(ch,[]) if val(r['data'],f)]
            ks={textkey(t) for t in ts};ks.discard('')
            if not p or not expl or not ks or ks&candidate_seen or any(leak(e,ks) for e in expl):continue
            if s['assessment_candidate']=='contextual_usage':
                subject=val(r['data'],s['subject_by'][0]);needle=' '+textkey(subject)+' ';hay=' '+textkey(p[0])+' '
                if not subject or hay.count(needle)!=1:continue
            if s['assessment_candidate']=='contrast':
                n=[val(r['data'],f) for f in s['channels'].get('negative',[]) if val(r['data'],f)]
                if not n or norm(p[0])==norm(n[0]):continue
            possible.append((r,s,o,ts,ks))
        # Leave at least one source witness in the unit for education.
        if len(rr)<3 or len(possible)<2:continue
        for split,entry in zip(('dev_candidate','exam_candidate'),possible):
            r,s,o,ts,ks=entry
            if ks&candidate_seen:continue
            candidate_seen.update(ks);blocked.update(ks)
            proposals.append({'source_id':r['id'],'unit_id':uid,'split':split,'type':s['assessment_candidate'],'objective':o,'witnesses':ts,'status':'REVIEW_REQUIRED','scope':'new_source_witness_not_proven_transfer'})
    proposed_ids={p['source_id'] for p in proposals};facts=[];objective_index=C.defaultdict(list)
    for uid,rr in sorted(groups.items()):
        u=units[uid]
        for r,s,o in rr:
            d=r['data'];sub=keyfields(d,s['subject_by'],s.get('subject_aliases'),s.get('casefold_keys',False));chans={};removed=[];rf=[]
            if any(leak(x,blocked) for x in sub+u['group']):audit[r['id']]='NO_SAFE_TEACHING_CONTENT';u['blocked_source_ids'].append(r['id']);continue
            for ch,fields in s.get('channels',{}).items():
                items=[]
                for field in fields:
                    t=val(d,field)
                    if not t:continue
                    if leak(t,blocked):removed.append({'channel':ch,'field':field,'reason':'protected_witness'});continue
                    items.append({'field':field,'text':t})
                if items:chans[ch]=items
            for spec in s.get('facts',[]):
                t=val(d,spec['field']);rel=spec['relation'];fsub=keyfields(d,spec.get('subject_by',s['subject_by']),spec.get('subject_aliases',s.get('subject_aliases')),s.get('casefold_keys',False))
                if not t or not all(fsub) or leak(t,blocked) or any(leak(x,blocked) for x in fsub):continue
                vals=t.split(spec['split']) if spec.get('split') else [t]
                for v in vals:
                    v=v.strip()
                    if not v:continue
                    f={'subject':fsub,'relation':rel,'object':v,'source_id':r['id'],'field':spec['field'],'unit_id':uid,'kind':r['kind'],'status':'SOURCE_CLAIM'}
                    rf.append(f);facts.append(f)
            if not any(chans.get(ch) for ch in ('definition','explanation','positive','negative','note')) and not rf:
                audit[r['id']]='NO_SAFE_TEACHING_CONTENT';u['blocked_source_ids'].append(r['id']);continue
            u['study'].append({'source_id':r['id'],'source':r['source'],'row':r.get('row'),'level_original':r.get('level_original',r['level']),'kind':r['kind'],'subject':sub,'objective':o,'channels':chans,'facts':rf,'excluded_fields':removed,'formal_rule_status':'NEEDS_SOURCE_RULE_FORMALIZATION' if s.get('requires_formal_rule') else 'NOT_REQUIRED_BY_MAPPING'})
            audit[r['id']]='STUDY_WITH_HELDOUT_WITNESS' if r['id'] in proposed_ids else 'STUDY'
            if o:
                objective_index[tuple(o)].append(r['id'])
                if o not in u['objective_keys']:u['objective_keys'].append(o)
    # Candidate must have its own safe explanation/definition in study, never an
    # unstudied rule. Witnesses remain excluded even if candidate is rejected.
    accepted=[];rejected=[]
    for p in proposals:
        item=next((x for x in units[p['unit_id']]['study'] if x['source_id']==p['source_id']),None)
        if item and any(item['channels'].get(ch) for ch in ('definition','explanation')):accepted.append(p)
        else:rejected.append({**p,'status':'BLOCKED_NO_SAFE_EXPLANATION'})
    for sc in scope:
        sc['matching_teaching_source_ids']=objective_index.get(tuple(sc['objective'] or []),[])
        sc['coverage']='EXACT_OBJECTIVE_KEY_MATCH' if sc['matching_teaching_source_ids'] else 'UNLINKED_SCOPE_OBJECTIVE'
    stage_map={s['id']:s for s in pack['stages']};stage_units={s:sorted(u['id'] for u in units.values() if u['stage']==s) for s in stages}
    for u in units.values():
        u['requires_stages']=stage_map[u['stage']].get('requires',[]);u['requires_units']=[]
        u['assessment_candidates']={s:sum(p['unit_id']==u['id'] and p['split']==s for p in accepted) for s in ('dev_candidate','exam_candidate')}
        u['status']='READY_FOR_REVIEW' if u['study'] else 'BLOCKED_NO_STUDY_CONTENT'
        u['independent_assessment_status']='CANDIDATES_REQUIRE_REVIEW' if all(u['assessment_candidates'].values()) else 'INSUFFICIENT_INDEPENDENT_WITNESSES'
    # Explicit unit prerequisites are data, not inferred from unrelated source rows.
    lookup={(u['stage'],tuple(u['group'])):u['id'] for u in units.values()}
    for link in pack.get('unit_dependencies',[]):
        a=(link['unit']['stage'],tuple(link['unit']['group']));b=(link['requires']['stage'],tuple(link['requires']['group']))
        require(a in lookup and b in lookup,'unresolved explicit unit prerequisite');units[lookup[a]]['requires_units'].append(lookup[b])
    if units:order([{'id':u['id'],'requires':u['requires_units']+[v['id'] for v in units.values() if v['stage'] in u['requires_stages']]} for u in units.values()])
    for u in units.values():
        if not u['study']:u['group']=['WITHHELD_OR_UNAVAILABLE'];u['objective_keys']=[]
    require(len(audit)==len(target),'source record lost');require(all(not leak(x['text'],blocked) for u in units.values() for r in u['study'] for ch in r['channels'].values() for x in ch),'witness leakage')
    require(all(not leak(f['object'],blocked) and not any(leak(x,blocked) for x in f['subject']) for f in facts),'fact leakage')
    plan={'schema_version':VERSION,'subject':pack['subject'],'level':level,'stages':[{'id':s,'title':stage_map[s].get('title',s),'requires':stage_map[s].get('requires',[]),'after':stage_map[s].get('after',[]),'units':stage_units[s],'competence':'UNASSESSED'} for s in stages],'units':[units[i] for s in stages for i in stage_units[s]],'recipes':pack.get('recipes',[]),'scope_count':len(scope),'legacy':legacy_stats,'policy':{'promotion':'INTEGRATED_SYSTEM_ONLY','parser_veto':False,'hlr_execution':'NOT_PERFORMED_BY_COMPILER','retention':'REQUIRED','mastery':'UNASSESSED','exam_candidates':'NOT_AUTHORIZED_FOR_PROMOTION'}}
    summary={'subject':pack['subject'],'level':level,'source_total':len(rows),'target_records':len(target),'by_kind':dict(C.Counter(r['kind'] for r in target)),'record_disposition':dict(C.Counter(audit.values())),'units':len(units),'units_with_study':sum(bool(u['study']) for u in units.values()),'units_with_both_assessment_candidates':sum(all(u['assessment_candidates'].values()) for u in units.values()),'scope_objectives':len(scope),'scope_linked':sum(bool(s['matching_teaching_source_ids']) for s in scope),'facts':len(facts),'unformalized_rule_records':sum(r['formal_rule_status']=='NEEDS_SOURCE_RULE_FORMALIZATION' for u in units.values() for r in u['study']),'assessment_candidates':dict(C.Counter(p['split'] for p in accepted)),'rejected_assessment_candidates':len(rejected),'legacy':legacy_stats,'training_performed':False,'hlr_inference_performed':False,'architecture_changes':0,'promotion_authorized':False}
    return plan,scope,{'candidates':accepted,'rejected':rejected,'authorization':'REVIEW_REQUIRED'},audit,summary

# Generic exercise factory. Public tasks and private expected outputs are separate.
# No template executes source text. No random relabeling masquerades as a new task.
def exercise_pool(plan,unit_ids,diagnostics=None):
    selected=set(unit_ids);units=[u for u in plan['units'] if u['id'] in selected];require(selected=={u['id'] for u in units},'unknown unit')
    facts=[f for u in units for r in u['study'] for f in r['facts']];by=C.defaultdict(list);inverse=C.defaultdict(list);out={};conflicts=set()
    for f in facts:
        by[(f['unit_id'],tuple(f['subject']),f['relation'])].append(f)
        inverse[(f['unit_id'],f['relation'],norm(f['object']))].append(f)
    def add(public,expected,refs,category):
        k=ident(public)
        if k in conflicts:return
        if k in out:
            if out[k]['expected']!=expected:conflicts.add(k);del out[k];return
            refs=list(refs)+out[k]['evidence_source_ids']
        out[k]={'id':k,'public':public,'expected':expected,'evidence_source_ids':sorted(set(refs)),'category':category,'mastery_evidence':False}
    for (uid,sub,rel),fs in sorted(by.items()):
        answers=sorted({f['object'] for f in fs});refs=[f['source_id'] for f in fs]
        add({'unit_id':uid,'operation':'relation_forward','subject':list(sub),'relation':rel},answers,refs,'source_recall')
        for recipe in plan.get('recipes',[]):
            if recipe['type']=='context' and recipe['relation']==rel:
                for ctx in recipe['contexts']:
                    add({'unit_id':uid,'operation':'contextual_relation','subject':list(sub),'context':ctx,'recipe_id':recipe['id']},answers,refs,'structured_application_same_fact')
    for (uid,rel,obj),fs in sorted(inverse.items()):
        add({'unit_id':uid,'operation':'relation_inverse','relation':rel,'object':obj},[list(x) for x in sorted({tuple(f['subject']) for f in fs})],[f['source_id'] for f in fs],'source_recall_inverse_within_unit')
    for u in units:
        for r in u['study']:
            pos=[x['text'] for x in r['channels'].get('positive',[])];neg=[x['text'] for x in r['channels'].get('negative',[])]
            for a,b in itertools.product(pos,neg):
                if norm(a)==norm(b):continue
                add({'unit_id':u['id'],'operation':'source_contrast','alternatives':sorted([a,b])},[a],[r['source_id']],'source_contrast_recall')
    # Combine independently sourced roles without inventing linguistic text.
    for recipe in plan.get('recipes',[]):
        if recipe['type']!='bundle':continue
        requested=recipe['relations']
        for uid,sub in sorted({(k[0],k[1]) for k in by}):
            fs=[by.get((uid,sub,rel),[]) for rel in requested]
            if not all(fs):continue
            add({'unit_id':uid,'operation':'bind_multiple_roles','subject':list(sub),'relations':requested,'recipe_id':recipe['id']},{rel:sorted({f['object'] for f in rr}) for rel,rr in zip(requested,fs)},[f['source_id'] for rr in fs for f in rr],'structured_role_composition_same_facts')
    # Optional explicit relational composition; only single-component subject
    # bindings and exact join values, bounded. No inferred rule authorization.
    for recipe in plan.get('recipes',[]):
        if recipe['type']!='join':continue
        left=[f for f in facts if f['relation']==recipe['left'] and len(f['subject'])==1];right=C.defaultdict(list)
        for f in facts:
            if f['relation']==recipe['right'] and len(f['subject'])==1:right[norm(f['subject'][0])].append(f)
        paths=C.defaultdict(list);count=0
        for a in left:
            for b in right[norm(a['object'])]:
                count+=1;require(count<=100000,'join budget exhausted')
                paths[(a['unit_id'],tuple(a['subject']))].append((a,b))
        for (uid,sub),ps in sorted(paths.items()):
            add({'unit_id':uid,'operation':'compose_relations','subject':list(sub),'relation':recipe['result'],'recipe_id':recipe['id']},sorted({b['object'] for a,b in ps}),[f['source_id'] for pair in ps for f in pair],'explicit_rule_composition')
    if diagnostics is not None:diagnostics['conflicting_exercises_excluded']=len(conflicts)
    return [out[k] for k in sorted(out)]

def training_rows(plan,unit_id,local_step,n,seed=141900,mastered_units=()):
    """Finite fresh stream; 25% replay from explicitly mastered units, no exam input.
    Step must increase from zero and caller must keep n, seed, mastery list fixed
    within a lesson. Exhaustion is explicit; never silently wrap the pool.
    """
    require(isinstance(local_step,int) and local_step>=0 and 1<=n<=256,'invalid batch request')
    mastered=list(dict.fromkeys(mastered_units));require(unit_id not in mastered,'current unit in replay')
    lookup={u['id']:u for u in plan['units']};require(unit_id in lookup and set(mastered)<=set(lookup),'unknown unit')
    required=set(lookup[unit_id]['requires_stages']);missing=[u['id'] for u in plan['units'] if u['stage'] in required and u['id'] not in mastered]
    missing=sorted(set(missing)| (set(lookup[unit_id].get('requires_units',[]))-set(mastered)))
    if missing:return {'status':'BLOCKED_PREREQUISITES','missing_units':missing,'rows':[]}
    rng=random.Random(seed);combined=exercise_pool(plan,[unit_id,*mastered]);cur=[x for x in combined if x['public']['unit_id']==unit_id];replay=[x for x in combined if x['public']['unit_id'] in mastered];rng.shuffle(cur);rng.shuffle(replay)
    nr=n//4 if replay else 0;nc=n-nr;out=cur[local_step*nc:(local_step+1)*nc]
    # No wrap-around; replay may intentionally recur and is explicitly marked.
    if nr:out=out+[{**replay[(local_step*nr+i)%len(replay)],'replay':True} for i in range(nr)] if out else out
    return {'status':'READY' if out else 'EXHAUSTED_NEEDS_NEW_VERIFIED_MATERIAL','rows':out,'fresh':sum(not x.get('replay',False) for x in out),'replay':sum(bool(x.get('replay',False)) for x in out)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path);p.add_argument('--records',type=Path);p.add_argument('--pack',type=Path,required=True);p.add_argument('--legacy',type=Path);p.add_argument('--level',default='A1');p.add_argument('--run',type=Path,required=True);a=p.parse_args()
    require(bool(a.baseline)!=bool(a.records),'specify baseline OR records');pack=read(a.pack);src=a.records or a.baseline/'teaching_records.json';inputs={str(src):sha(src),str(a.pack):sha(a.pack)}
    if a.baseline:
        summary=read(a.baseline/'summary.json');expect=summary['local_material_hashes'];require(sha(src)==expect['teaching_records.json'],'BR1 records hash mismatch');cur=a.baseline/'curriculum.json';require(sha(cur)==expect['curriculum.json'],'BR1 curriculum hash mismatch');inputs[str(cur)]=sha(cur)
        if pack.get('baseline_records_sha256'):require(sha(src)==pack['baseline_records_sha256'],'unexpected original snapshot')
        for name in ('summary.json','provenance.json','attribution.json','source_catalog.json'):
            path=a.baseline/name;require(path.is_file(),'missing baseline manifest '+name);inputs[str(path)]=sha(path)
            if name in summary.get('output_hashes',{}):require(inputs[str(path)]==summary['output_hashes'][name],'baseline manifest mismatch '+name)
    legacy=read(a.legacy) if a.legacy else None
    if a.legacy:inputs[str(a.legacy)]=sha(a.legacy)
    if pack.get('legacy_required'):require(legacy is not None,'legacy exam manifest required')
    plan,scope,assess,audit,summary=compile_curriculum(read(src),pack,a.level,legacy)
    unit_counts=[]
    for u in plan['units']:
        diag={};pool=exercise_pool(plan,[u['id']],diag);unit_counts.append({'unit_id':u['id'],'stage':u['stage'],'group':u['group'],'study_records':len(u['study']),'exercise_pool':len(pool),**diag,'exercise_categories':dict(C.Counter(x['category'] for x in pool)),'status':u['status'],'independent_assessment_status':u['independent_assessment_status']})
    summary['exercise_pool_total']=sum(u['exercise_pool'] for u in unit_counts);summary['units_without_exercises']=sum(not u['exercise_pool'] for u in unit_counts);summary['inputs_sha256']=inputs
    require(all(sha(p)==h for p,h in inputs.items()),'input changed during compilation');summary['inputs_unchanged']=True
    a.run.mkdir(parents=True,exist_ok=False)
    for n,obj in [('curriculum_local.json',plan),('scope_local.json',scope),('assessment_candidates_private.json',assess),('record_disposition_local.json',audit),('unit_summary.json',unit_counts)]:write(a.run/n,obj)
    if a.baseline:
        for n in ('provenance.json','attribution.json','source_catalog.json'):write(a.run/n,read(a.baseline/n))
    summary['output_hashes']={p.name:sha(p) for p in sorted(a.run.glob('*.json'))};write(a.run/'summary.json',summary)
    # Source content, assessment witnesses and answer keys remain local.
    report=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','unit_summary.json'):z.write(a.run/n,n)
        z.write(Path(__file__),'source/nexus_academy_compiler.py');z.write(a.pack,'config/'+a.pack.name)
    print(dump(summary));print('REPORT',report.resolve())

if __name__=='__main__':main()
