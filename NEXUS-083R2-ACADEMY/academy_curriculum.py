"""Reproduce the R13 lesson data and author experiment-only relational lessons."""
import random

from academy_io import ROOT, load_module
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r2_academy_english as ac2
import nexus071r4r8_resume_academy as ac8


recipes = load_module('academy_relational_author',ROOT/'NEXUS-083R2-D/evaluator_private/author_dataset.py')
RECIPES = {
    'study': (
        (('{src} points {pred} to {dst}.','{dst} is {pred} by {src}.'),
         '{spare} is separate.','From {start}, can we reach {goal} in {limit} steps?','straight','fed'),
        (('{src} {pred} a passage toward {dst}.','{dst} {pred} traffic from {src}.'),
         '{spare} stays aside.','Could {goal} be reached from {start} within {limit} links?','opens','receives'),
        (('{src} {pred} to {dst}.','A {pred} into {dst} starts at {src}.'),
         '{spare} remains aside.','Is there a path from {start} to {goal} within {limit} hops?','leads','link'),
        (('{src} {pred} traffic toward {dst}.','{dst} is {pred} downstream of {src}.'),
         '{spare} stands alone.','Within {limit} links, can {start} reach {goal}?','passes','situated'),
    ),
    'dev': (
        (('A {pred} leaves {src} for {dst}.','{dst} takes a {pred} originating at {src}.'),
         '{spare} is nearby.','Where {start} begins, is {goal} accessible in {limit} moves?','lane','path'),
        (('{src} {pred} access into {dst}.','{dst} is the {pred} reached from {src}.'),
         '{spare} lies aside.','Using no more than {limit} moves, does {goal} follow from {start}?','provides','stop'),
    ),
    'exam': (
        (('{src} {pred} onward to {dst}.','{dst} is {pred} via a link out of {src}.'),
         '{spare} lies apart.','Is {goal} within {limit} links of {start}?','continues','served'),
        (('{src} {pred} passage into {dst}.','{dst} can be {pred} directly out of {src}.'),
         '{spare} stands nearby.','Can we reach {goal} from {start} in {limit} moves?','allows','entered'),
    )
}
ROLE_FIELDS=('edge_source','edge_destination','query_source','query_destination','predicate')
NATIVE_CLASSES=('ANSWER','UNREACHABLE','UNRESOLVED')


def historical():
    seed=7141301
    counts={'train':640,'dev':64,'exam':64,'transfer':64}
    data=ac2.build_intensive_curriculum(seed=seed,n_train=640,n_dev=64,n_exam=64,n_transfer=64)
    rng=random.Random(seed+888)
    for lesson in ac2.INTENSIVE_LESSONS[3:]:
        data[lesson]={split:[ac8._sample_consistent_l4_l6(rng,ac1.SPLIT_VOCABS[split],lesson)
                             for _ in range(n)] for split,n in counts.items()}
    return data


def realize(preset, semantic, form, order):
    patterns, spare_pattern, question, verb0,verb1=preset
    edges,spare,(start,goal,hops),partial=semantic
    parts,tokens,spans=[],[],{}
    recipes.append(parts,tokens,spans,'This chart omits connections.' if partial else 'This chart lists every connection.',{}, {})
    indices=range(len(edges)) if not order else reversed(range(len(edges)))
    if order:
        recipes.append(parts,tokens,spans,spare_pattern,{'spare':spare},{'spare':'spare'})
    for i in indices:
        a,b=edges[i]
        recipes.append(parts,tokens,spans,patterns[form],
                       {'src':a,'dst':b,'pred':(verb0,verb1)[form]},
                       {'src':f'source{i}','dst':f'destination{i}','pred':f'predicate{i}'})
    if not order:
        recipes.append(parts,tokens,spans,spare_pattern,{'spare':spare},{'spare':'spare'})
    recipes.append(parts,tokens,spans,question,{'start':start,'goal':goal,'limit':('one','two')[hops-1]},
                   {'start':'query_source','goal':'query_destination'})
    roles=['O']*len(tokens)
    role_ids=[[] for _ in ROLE_FIELDS]
    deps=[]
    for i in range(len(edges)):
        src,dst,pred=(spans[f'{label}{i}'] for label in ('source','destination','predicate'))
        role_ids[0].append(src)
        role_ids[1].append(dst)
        role_ids[4].append(pred)
        roles[src]=roles[dst]='ENTITY'
        roles[pred]='PRED_OBS'
        deps.extend([(src,pred,'ARG_OF'),(dst,pred,'ARG_OF')])
    for i,role in ((2,'query_source'),(3,'query_destination')):
        role_ids[i].append(spans[role])
        roles[spans[role]]='ENTITY'
    roles[spans['spare']]='ENTITY'
    last={}
    for i,token in enumerate(tokens):
        if roles[i]=='ENTITY':
            if token in last:
                deps.append((i,last[token],'COREF_OF'))
            last[token]=i
    sids=[]; current=0
    for token in tokens:
        sids.append(current)
        current+=token in ('.','?','!')
    assert len(tokens)<=48 and max(sids)+1==len(parts)
    return dict(toks=tokens, roles=roles,sids=sids,s_roles=['FACT_INITIAL']*(len(parts)-1)+['OBJECTIVE_REQUEST'],
                edges=deps,positions=role_ids, graph=edges,query=(start,goal,hops),complete=not partial,
                outcome=recipes.reference_behavior(edges,(start,goal,hops),partial))


def relational(partition, groups):
    rng=random.Random({'study':830811,'dev':830812,'exam':830813}[partition])
    stems={'study':('Bar','Fir','Jar','Kor','Pel','Siv','Tav','Zor','Mav','Lin'),
           'dev':('Wen','Gar','Chas','Thal','Oph','Bril','Kesh','Erv','Fen','Vir'),
           'exam':('Oren','Karn','Ilan','Nero','Tess','Vala','Bera','Mika','Sera','Quin')}[partition]
    names=[a+b for a in stems for b in ('wick','mere','ton','lark','tonne','ford','vale','port')]
    result=[]
    for i in range(groups):
        axis=recipes.AXES[i%len(recipes.AXES)]
        lhs,rhs=recipes.scenario(axis,rng.sample(names,6))
        if rng.randrange(2):
            lhs,rhs=rhs,lhs
        form,order=rng.randrange(2),rng.randrange(2)
        preset=rng.choice(RECIPES[partition])
        base=realize(preset,lhs,form,order)
        paraphrase=realize(rng.choice(RECIPES[partition]),lhs,1-form,1-order)
        foil=realize(preset,rhs,form,order)
        result.append(dict(id=f'{partition}-{i:04d}',axis=axis,base=base,paraphrase=paraphrase,foil=foil))
    return result
