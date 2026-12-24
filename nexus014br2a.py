"""NEXUS-014BR2A: offline, conservative linguistic dependency audit.
Standard library only. Never trains, downloads, or modifies the baseline.
"""
import argparse
import hashlib
import json
import re
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

LEVELS = ('A1','A2','B1','B2','C1','C2')
EXPECTED = {'teaching_records.json':'eb2b2693bd91514a8ab7725d5c9536abb3767c392e98396f2c6130ff0116a4ff', 'curriculum.json':'53e51794588f6fa1f213afebf4eb4527b69725c3ed450821107c23230f3e79c6'}
KINDS = {'vocabulary','grammar','verbs','collocations','idioms','phrasal','confused'}
FIELDS = {'meaning':'definition','example':'positive_example','right':'positive_example','wrong':'negative_example','why':'grammar_explanation','tip':'usage_note'}
TOKEN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+(?:[.,]\d+)*", re.UNICODE)
IRREGULAR = {'children':'child','feet':'foot','teeth':'tooth','men':'man','women':'woman','mice':'mouse','geese':'goose','people':'person','oxen':'ox'}
CONTRACTIONS = {"i'm":[('i','am')],"you're":[('you','are')],"we're":[('we','are')],"they're":[('they','are')],"don't":[('do','not')],"doesn't":[('does','not')],"didn't":[('did','not')],"can't":[('can','not')],"won't":[('will','not')],"shan't":[('shall','not')],"let's":[('let','us')],"ain't":[('am','not'),('is','not'),('are','not'),('has','not'),('have','not')]}
META = {'noun','verb','adjective','adverb','pronoun','preposition','conjunction','determiner','article','plural','singular','tense','past','present','participle','auxiliary','subject','object','negative','positive','uncountable','countable','infinitive','gerund','comparative','superlative','possessive','contraction','clause','sentence'}

def norm(s):
    return ' '.join(unicodedata.normalize('NFKC', s).casefold().replace('’',"'").split())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p, data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def pos_family(p):
    p=norm(p)
    if p in {'n','n.','noun','nouns'}: return 'noun'
    if p in {'v','v.','verb','verbs'}: return 'verb'
    if p in {'adj','adj.','adjective'}: return 'adjective'
    if p in {'adv','adv.','adverb'}: return 'adverb'
    return p or 'unspecified'

def row(r): return r['data']

class Lexicon:
    def __init__(self,records,target):
        self.target=target; self.entries=defaultdict(list); self.forms=defaultdict(list)
        for rows in records.values():
            for r in rows:
                d=row(r); k=r['kind']
                if k not in {'vocabulary_profile','vocabulary','confused','verbs'}: continue
                head=norm(d.get('headword',d.get('word',d.get('verb',''))))
                pos=pos_family(d.get('pos',d.get('part_of_speech','verb' if k=='verbs' else '')))
                for w in head.split('/'):
                    w=w.strip()
                    if w and TOKEN.fullmatch(w):
                        self.entries[w].append({'id':r['id'],'pos':pos,'level':r['level'],'lemma':w})
                if k=='verbs':
                    for field in ('third_person','past_simple','past_participle','ing_form'):
                        for w in d.get(field,'').split('/'):
                            w=norm(w)
                            if w and TOKEN.fullmatch(w) and head:
                                self.forms[w].append({'lemma':head,'pos':'verb','feature':field,'id':r['id'],'level':r['level']})
    def exact(self,w,pos=None):
        return [e for e in self.entries.get(w,[]) if pos is None or e['pos']==pos]
    def raw(self,w): return self.status(self.exact(w))
    def status(self,entries):
        if not entries: return 'missing'
        levels={e['level'] for e in entries if e['level'] in LEVELS}
        if not levels: return 'unassigned'
        if any(e['level'] not in LEVELS for e in entries): return 'partially_unassigned'
        if len(levels)>1: return 'level_conflict'
        return 'listed_at_target' if LEVELS.index(next(iter(levels)))<=LEVELS.index(self.target) else 'above_target'
    def candidates(self,w):
        candidates={}
        def add(lemma,pos,feature,method,entries):
            if not entries: return
            key=(lemma,pos,feature,method)
            if key not in candidates: candidates[key]={ 'lemma':lemma,'pos':pos,'feature':feature,'method':method,'evidence':{} }
            for e in entries: candidates[key]['evidence'][(e['id'],e['level'])]=e
        for e in self.exact(w): add(w,e['pos'],'surface','source_headword',[e])
        for f in self.forms.get(w,[]):
            add(f['lemma'],'verb',f['feature'],'source_verb_form',[f]+self.exact(f['lemma'],'verb'))
        noun_forms=set()
        if w in IRREGULAR: noun_forms.add((IRREGULAR[w],'irregular_plural'))
        if len(w)>3 and w.endswith('ies'): noun_forms.add((w[:-3]+'y','regular_plural'))
        if len(w)>3 and w.endswith(('ches','shes','sses','xes','zes')): noun_forms.add((w[:-2],'regular_plural'))
        if len(w)>2 and w.endswith('s') and not w.endswith(('ss','us','is')): noun_forms.add((w[:-1],'regular_plural'))
        for lemma,feature in sorted(noun_forms): add(lemma,'noun',feature,'authored_rule_candidate',self.exact(lemma,'noun'))
        # Comparative/superlative proposals are not treated as verified morphology.
        for suffix,feature in [('er','comparative'),('est','superlative')]:
            if len(w)>len(suffix)+2 and w.endswith(suffix):
                stem=w[:-len(suffix)]; bases={stem,stem+'e'}
                if stem.endswith('i'): bases.add(stem[:-1]+'y')
                if len(stem)>2 and stem[-1]==stem[-2]: bases.add(stem[:-1])
                for lemma in sorted(bases): add(lemma,'adjective',feature,'authored_rule_candidate',self.exact(lemma,'adjective'))
        out=[]
        for c in candidates.values():
            ev=list(c['evidence'].values()); c['evidence']=sorted({e['id'] for e in ev}); c['levels']=sorted({e['level'] for e in ev}); c['status']=self.status(ev); out.append(c)
        return sorted(out,key=lambda c:(c['lemma'],c['pos'],c['feature'],c['method']))
    def word(self,w):
        cs=self.candidates(w)
        if not cs: return {'status':'missing','candidates':[]}
        statuses={c['status'] for c in cs}; identities={(c['lemma'],c['pos']) for c in cs}
        if len(identities)>1: state='ambiguous_identity'
        elif len(statuses)>1: state='ambiguous_level'
        elif all(c['method']=='authored_rule_candidate' for c in cs): state='rule_candidate_only'
        else: state=next(iter(statuses))
        return {'status':state,'candidates':cs,'morphology_ambiguous':len({c['feature'] for c in cs})>1,'lexical_candidate_coverage':statuses=={'listed_at_target'}}
    def analyze(self,surface):
        w=norm(surface)
        if re.fullmatch(r'\d+(?:[.,]\d+)*',w): return {'status':'numeric_unassessed','candidates':[]}
        options=CONTRACTIONS.get(w)
        if options is None and "'" in w:
            stem,suffix=w.rsplit("'",1)
            suffixes={'re':['are'],'ve':['have'],'ll':['will','shall'],'d':['had','would'],'s':['is','has'],'m':['am']}
            if suffix in suffixes: options=[(stem,x) for x in suffixes[suffix]]
            elif w.endswith("n't") and len(w)>3: options=[(w[:-3],'not')]
        if options:
            alternatives=[{'kind':'contraction','components':[{'word':x,**self.word(x)} for x in opt]} for opt in options]
            # 's may be possessive; never force an auxiliary.
            if w.endswith("'s") and w not in CONTRACTIONS and w[:-2] not in {"i","you","he","she","it","we","they","who","what","where","when","why","how","there","that"}:
                alternatives.append({'kind':'possessive','components':[{'word':w[:-2],**self.word(w[:-2])}]})
            direct=self.word(w)
            covered=all(all(c['status']=='listed_at_target' for c in a['components']) for a in alternatives)
            return {'status':'contraction_candidate' if len(alternatives)==1 else 'ambiguous_contraction_or_possessive','alternatives':alternatives,'direct':direct,'lexical_candidate_coverage':covered,'transformation_mastery':'unassessed'}
        return self.word(w)

def audit_field(text,lex):
    ts=[]
    for m in TOKEN.finditer(text):
        surface=m.group(); info=lex.analyze(surface); ts.append({'surface':surface,'span':[m.start(),m.end()],'raw_status':lex.raw(norm(surface)),**info})
    applicable=bool(ts)
    return {'applicable':applicable,'raw_covered':applicable and all(t['raw_status']=='listed_at_target' for t in ts),'strict_covered':applicable and all(t['status']=='listed_at_target' for t in ts),'candidate_covered':applicable and all(t['status']=='listed_at_target' or t.get('lexical_candidate_coverage',False) for t in ts),'tokens':ts}

def evaluate(records,target):
    lex=Lexicon(records,target); metrics=defaultdict(Counter); problems=defaultdict(Counter); output=[]; counts=Counter(); legacy_missing=set(); legacy_above=set(); legacy_n=legacy_ok=0
    # Reproduce BR1's historical min-level logic independently, solely for comparison.
    legacy_levels=defaultdict(set); legacy_forms=defaultdict(set)
    def old_norm(s): return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
    def old_tokens(s): return set(re.findall(r"[a-z]+(?:'[a-z]+)?",old_norm(s).replace('’',"'")))
    for rows in records.values():
        for r in rows:
            d=row(r)
            if r['kind'] not in {'vocabulary_profile','vocabulary','confused','verbs'}: continue
            word=old_norm(d.get('headword',d.get('word',d.get('verb',''))))
            if r['level'] in LEVELS:
                for w in word.split('/'):
                    if len(old_tokens(w))==1 and re.fullmatch(r"[a-z]+(?:'[a-z]+)?",w.strip()): legacy_levels[w.strip()].add(r['level'])
    for r in records.get('cue_verbs',[]):
        d=row(r); base=old_norm(d['verb'])
        for k in ('third_person','past_simple','past_participle','ing_form'):
            for w in d[k].split('/'):
                if re.fullmatch(r"[a-z]+(?:'[a-z]+)?",old_norm(w)): legacy_forms[old_norm(w)].add(base)
    for w,bases in legacy_forms.items():
        for base in bases: legacy_levels[w].update(legacy_levels.get(base,set()))
    legacy_levels={w:min(ls,key=LEVELS.index) for w,ls in legacy_levels.items() if ls}
    for source,rows in records.items():
        for r in rows:
            counts['all_records']+=1
            if r['level'] not in LEVELS or LEVELS.index(r['level'])>LEVELS.index(target) or r['kind'] not in KINDS: continue
            counts['target_records']+=1; d=row(r); item={'id':r['id'],'source':source,'kind':r['kind'],'level':r['level'],'mastery':'unassessed','fields':{}}
            old=old_tokens(' '.join(d.get(k,'') for k in ('meaning','example','right','why')))
            miss=old-set(legacy_levels); above={w for w in old if w in legacy_levels and LEVELS.index(legacy_levels[w])>LEVELS.index(target)}
            legacy_n+=1; legacy_ok+=not miss and not above; legacy_missing.update(miss); legacy_above.update(above)
            applicable_example=False
            for key,channel in FIELDS.items():
                if key not in d: continue
                result=audit_field(d[key],lex); item['fields'][key]={'channel':channel,**result}; m=metrics[channel]; m['fields']+=1
                if not result['applicable']: m['not_applicable']+=1; continue
                m['applicable']+=1
                for stat in ('raw_covered','strict_covered','candidate_covered'): m[stat]+=result[stat]
                for t in result['tokens']:
                    m['tokens']+=1; m['token_'+t['status']]+=1
                    if t['status']!='listed_at_target': problems[channel][norm(t['surface'])+' | '+t['status']]+=1
                    if channel=='grammar_explanation' and norm(t['surface']) in META: m['metalanguage_occurrences']+=1
                if channel=='positive_example': applicable_example=True
            counts['records_with_positive_example' if applicable_example else 'records_without_positive_example']+=1
            output.append(item)
    summary={'target':target,'record_counts':dict(counts),'legacy_recomputed':{'target_examples':legacy_n,'covered_examples':legacy_ok,'unlisted_tokens':len(legacy_missing),'above_target_tokens':len(legacy_above)},'channels':{k:dict(v) for k,v in metrics.items()},'top_unresolved_by_channel':{k:v.most_common(50) for k,v in problems.items()},'training_performed':False,'neural_inference_performed':False,'acquisition_performed':False,'mastery_inferred':False,'contextual_resolution':'not_implemented','limitations':['Rule-derived morphology is candidate evidence only.','No contextual POS or sense resolution; exact headwords can still be polysemous.','Candidate coverage is lexical availability, not sentence comprehension or teaching readiness.','Multiword matching, full prerequisite graph and acquisition controller deferred.','Negative examples are audited separately and never counted as positive examples.']}
    return summary,output

def self_test():
    def r(i,w,p,l='A1',**kw): return {'id':str(i),'kind':'vocabulary','level':l,'data':{'word':w,'part_of_speech':p,**kw}}
    rows=[r(1,'child','noun'),r(2,'foot','noun'),r(3,'country','noun'),r(4,'i','pronoun'),r(5,'am','verb'),r(6,'she','pronoun'),r(7,'is','verb'),r(8,'has','verb'),r(9,'book','noun'),r(10,'book','noun','B1'),r(11,'apple','noun'),r(12,'apple','verb'),r(13,'walk','verb'),r(14,'do','verb'),r(15,'not','adverb'),r(16,'x','noun','UNASSIGNED'),r(17,'thing','noun')]
    rows.append({'id':'18','kind':'verbs','level':'A1','data':{'verb':'walk','third_person':'walks','past_simple':'walked','past_participle':'walked','ing_form':'walking'}})
    lex=Lexicon({'fixture':rows},'A1')
    checks=[('irregular',lex.word('children')['status']=='rule_candidate_only'),('feet',lex.word('feet')['candidates'][0]['lemma']=='foot'),('regular',lex.word('countries')['candidates'][0]['lemma']=='country'),('contraction',lex.analyze("I'm")['status']=='contraction_candidate'),('ambiguous contraction',len(lex.analyze("she's")['alternatives'])==2),('level conflict',lex.word('book')['status']=='level_conflict'),('POS ambiguity',lex.word('apple')['status']=='ambiguous_identity'),('verb form',lex.word('walked')['status']=='listed_at_target'),('verb feature ambiguity',lex.word('walked')['morphology_ambiguous']),('unknown',lex.word('xyz')['status']=='missing'),('unassigned',lex.word('x')['status']=='unassigned'),('no fake suffix',lex.word('thinger')['status']=='missing'),('empty',not audit_field('',lex)['strict_covered']),('numeric',lex.analyze('42')['status']=='numeric_unassessed'),('span',audit_field('I’m',lex)['tokens'][0]['span']==[0,3]),('candidate not strict',not audit_field('children',lex)['strict_covered'] and audit_field('children',lex)['candidate_covered'])]
    gram={'id':'19','kind':'grammar','level':'A1','data':{'right':'thing','wrong':'xyz','why':'plural xyz'}}
    summary,detail=evaluate({'fixture':rows+[gram]},'A1'); channels=summary['channels']
    checks += [('positive isolation',channels['positive_example']['strict_covered']==1),('negative isolation',channels['negative_example']['token_missing']==1),('explanation isolation',channels['grammar_explanation']['token_missing']==2),('no example count',summary['record_counts']['records_without_positive_example']==sum(r['level']=='A1' for r in rows)),('determinism',evaluate({'fixture':rows+[gram]},'A1')==(summary,detail))]
    for name,ok in checks:
        if not ok: raise AssertionError(name)
    return {'passed':len(checks),'total':len(checks),'cases':[n for n,_ in checks]}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1')); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR2A')); p.add_argument('--self-test',action='store_true'); a=p.parse_args()
    tests=self_test(); print('SELF-TEST',tests['passed'],'/',tests['total'],flush=True)
    if a.self_test: return
    actual={n:digest(a.baseline/n) for n in EXPECTED}
    if actual!=EXPECTED: raise SystemExit('Baseline hash mismatch: '+json.dumps(actual)+'; use the exact BR1 run from the uploaded report.')
    records=json.loads((a.baseline/'teaching_records.json').read_text(encoding='utf-8-sig'))
    old=json.loads((a.baseline/'curriculum.json').read_text(encoding='utf-8-sig'))
    if old['target_level']!='A1': raise SystemExit('Expected A1 baseline')
    summary,detail=evaluate(records,'A1'); summary.update(stage='NEXUS-014BR2A',baseline_hashes=actual,self_test=tests,technical_status='AUDIT_COMPLETED',legacy_original={k:old[k] for k in ('target_examples','covered_examples')},legacy_distinct_original={'unlisted_tokens':len(old['unlisted_token_counts']),'above_target_tokens':len(old['above_target_token_counts'])})
    summary['legacy_reproduction_match']=summary['legacy_recomputed']=={**summary['legacy_original'],**summary['legacy_distinct_original']}
    if not summary['legacy_reproduction_match']: summary['technical_status']='LEGACY_REPRODUCTION_MISMATCH'
    if actual!={n:digest(a.baseline/n) for n in EXPECTED}: raise SystemExit('Baseline changed during execution')
    a.run.mkdir(parents=True,exist_ok=False)
    write(a.run/'summary.json',summary); write(a.run/'linguistic_audit_local.json',detail)
    report=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        z.write(a.run/'summary.json','summary.json'); z.write(Path(__file__),'source/nexus014br2a.py')
    print(json.dumps(summary,ensure_ascii=False,indent=2)); print('REPORT',report.resolve())

if __name__=='__main__': main()
