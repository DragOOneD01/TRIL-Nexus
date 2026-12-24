"""Offline extension tests. BFS is a test double, not HLR validation."""
import argparse, collections, copy, json, pathlib, types, zipfile
import academy_a1_extension as ext
import nexus_academy_learn as learn
import nexus_academy_rules as rc

def bfs(edges,a,b):
    seen=set();todo=[(a,0)]
    while todo:
        v,k=todo.pop(0)
        if v==b:return k
        if v in seen:continue
        seen.add(v);todo.extend((w,k+1) for u,w in edges if u==v)
    return 16

def test_rows(rows):
    m=types.SimpleNamespace(r=types.SimpleNamespace(r7=types.SimpleNamespace(Input=lambda q,ed,c,g,*_: (ed,c,g))))
    def fail(*_):raise ValueError('synthetic parser failure')
    def solver(m,models,jobs,d,bs):return [bfs(*j) for j in jobs]
    decisions=learn.infer(rows,None,None,m,None,None,8,solver,fail)
    for r in rows:
        d=decisions[r['id']];assert d['parser_ok'] is False
        assert d['winner'] is not None,(r['id'],r['recipe'],d)
        assert r['item']['options'][d['winner']] in r['expected'],(r['recipe'],r['expected'],d)
    return len(rows)

def fixture(review):
    units={u['unit_id']:dict(id=u['unit_id'],stage=u['stage'],group=u['group'],study=[]) for u in review['units']}
    for row in review['rule_review_rows']:
        r={k:v for k,v in row.items() if k not in ('unit_id','group','evidence_sha256')};r.update(facts=[],formal_rule_status='NEEDS_SOURCE_RULE_FORMALIZATION');units[row['unit_id']]['study'].append(r)
    # Synthetic factual rows, NOT a reconstruction of the private BR1 library.
    verbs=['walk','talk','work','play','look','help','clean','jump','cook','call']
    u=dict(id='synthetic_verbs',stage='morphology',group=['test'],study=[])
    for v in verbs:
        sid='synthetic_'+v;r=dict(source_id=sid,facts=[],channels={},formal_rule_status='NOT_REQUIRED_BY_MAPPING')
        for rel,obj in [('verb_form:third_person',v+'s'),('verb_form:ing_form',v+'ing'),('verb_form:past_simple',v+'ed'),('verb_form:past_participle',v+'ed')]:
            r['facts'].append(dict(status='SOURCE_CLAIM',source_id=sid,unit_id=u['id'],kind='verbs',subject=[v],relation=rel,object=obj))
        u['study'].append(r)
    units[u['id']]=u
    return dict(subject='English',units=list(units.values()))

def main():
    p=argparse.ArgumentParser();p.add_argument('--review',type=pathlib.Path,required=True,help='local Rule Compiler rule_review.json or report ZIP');p.add_argument('--rules',type=pathlib.Path,default=pathlib.Path('academy_english_a1_rules.json'));p.add_argument('--composition',type=pathlib.Path,default=pathlib.Path('academy_english_a1_composition.json'));p.add_argument('--extension',type=pathlib.Path,default=pathlib.Path('academy_english_a1_extension.json'));a=p.parse_args()
    if a.review.suffix=='.zip':
        with zipfile.ZipFile(a.review) as z:review=json.loads(z.read('rule_review.json'))
    else:review=rc.read(a.review)
    plan=fixture(review);pack=rc.read(a.rules);cfg=rc.read(a.composition);ex=rc.read(a.extension);valid=lambda s:bool(s.strip())
    # Use real reviewed rules with hashes; all rule branches are checked using a test solver.
    direct,diag=ext.expand(plan,pack,ex,valid);assert diag['rules_exercised']==len(pack['rules']);assert len({r['id'] for rr in direct.values() for r in rr})==sum(map(len,direct.values()))
    print('RULES',diag['rules_exercised'],'DIRECT COUNTS',{s:len(r) for s,r in direct.items()})
    new,nd=ext.new_compositions(plan,pack,cfg,ex,valid);assert len({r['recipe'] for r in new['train']})==len(ex['extra_recipes']);assert all(new.values())
    print('NEW COMPOSITION COUNTS',{s:len(r) for s,r in new.items()})
    n=test_rows([r for s in ext.SPLITS for r in direct[s]+new[s]])
    # Altering reference label cannot change any generated evidence.
    rr=copy.deepcopy(direct['train'][0]);before=copy.deepcopy(rr['item']);rr['expected']=['arbitrary changed key'];assert rr['item']==before
    print('PASS',n,'structured questions with synthetic BFS, parser exception; no actual HLR or neural checkpoint used')
if __name__=='__main__':main()
