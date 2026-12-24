"""Curriculum association audit and held-out diagnostic probes."""
from collections import Counter, defaultdict
from math import log2, sqrt

import torch
from torch.nn import functional as F

from bridge081 import FIELDS, effect, execute, stream, words
from curriculum081 import examples, render
from curriculum081r2 import geometry_cases
from diagnostics081r2 import error_record, probe
from examiner081 import same
from learning081r2 import forced_pointer_metrics, teacher_states, trace_attention


def association(observations):
    total=len(observations)
    joint=Counter(observations)
    a=Counter(x for x,y in observations)
    b=Counter(y for x,y in observations)
    table=defaultdict(dict)
    for (x,y),value in joint.items():
        table[str(x)][str(y)]=value
    mi=sum(n/total*log2(n*total/(a[x]*b[y])) for (x,y),n in joint.items())
    entropy=lambda counts: -sum(n/total*log2(n/total) for n in counts.values())
    denominator=min(entropy(a),entropy(b))
    chi2=sum((joint[x,y]-nx*ny/total)**2/(nx*ny/total)
             for x,nx in a.items() for y,ny in b.items())
    dims=min(len(a)-1,len(b)-1)
    return dict(n=total,table=table,mutual_information_bits=mi,
                normalized_mi=mi/denominator if denominator else None,
                cramers_v=sqrt(chi2/(total*dims)) if dims else None)


def curriculum_audit(rows):
    measures=defaultdict(list)
    for row in rows:
        form=row['form']
        family=row['family']
        source=words(row['text'])
        measures['family_construction'].append((family,form))
        measures['family_length'].append((family,len(source)))
        measures['output_length_construction'].append((len(stream(row['graph'])),form))
        offset=0
        for frame in row['graph']:
            clause=words(render([frame],form))
            role_positions={}
            for role,value in zip(FIELDS[frame[0]],frame[1:]):
                hits=[i for i,tok in enumerate(clause) if tok==str(value)]
                if hits:
                    role_positions[role]=hits[0]
                    pos=offset+hits[0]
                    measures['role_position'].append((role,pos))
                    if role in ('owner','entity','source','target'):
                        measures['family_entity_position'].append((family,pos))
                if role=='quantity':
                    measures['quantity_construction'].append((int(value),form))
                    measures['quantity_band_construction'].append(((int(value)-1)//10,form))
            if frame[0]=='@edge' and {'source','target'}<=role_positions.keys():
                order='source-first' if role_positions['source']<role_positions['target'] else 'target-first'
                measures['direction_mention_order'].append((frame[2],order))
                lexical_direction='source-before-target-lexical' if str(frame[1])<str(frame[3]) else 'target-before-source-lexical'
                measures['ordered_assignment_mention_order'].append((lexical_direction,order))
            if frame[0] in ('@stock','@edge','@identity'):
                measures['negation_structure'].append(('positive' if frame[-1] else 'negative',form))
                measures['negation_token_position'].append(('positive' if frame[-1] else 'negative',
                    '/'.join(str(i) for i,t in enumerate(clause) if t in ('not','no')) or 'absent'))
            offset+=len(clause)
    return {key:association(obs) for key,obs in measures.items() if obs}


def optional_audit(vocabulary, seed):
    from curriculum081r3 import corpus
    original=examples('train',384)
    return {k:curriculum_audit(rows) for k,rows in (
        ('historical',original),('matched_control',corpus('control',vocabulary,seed)),
        ('decorrelated',corpus('decorrelated',vocabulary,seed)))}


@torch.no_grad()
def decoding_audit(model,rows,free=None):
    records=[]
    totals=defaultdict(Counter)
    for row in rows:
        output=(free or {}).get(row['id'])
        if output is None:
            output=model.forward_proposal(row['text'])
        first,slots,flags=error_record(row['graph'],output,row['text'])
        raw,forced=teacher_states(model,row)
        at={position:matching for position,_,matching,_ in forced}
        truth=stream(row['graph'])
        if raw is not None:
            raw=raw.detach().cpu()
            expected=truth+['@end']
            free_tokens=output.get('tokens',[])+(['@end'] if output.get('terminated') else [])
            for pos, gold in enumerate(expected):
                ids=[model.ids[gold]] if gold in model.ids else [len(model.vocab)+j for j in at[pos]]
                score=raw[pos]
                marker=gold.startswith('@')
                if marker:
                    valid=[model.ids[k] for k in FIELDS.keys()|{'@yes','@no','@end'}]
                else:
                    valid=list(range(len(model.vocab)+1,len(score)))
                # Use production support for the comparison, and record the joint top choice separately.
                i=int(score.argmax())
                ranked=max(valid,key=lambda k:float(score[k]))
                correct=ranked in ids
                kind='marker' if marker else 'pointer'
                matched=pos<len(free_tokens) and free_tokens[pos].casefold()==gold.casefold()
                keys=['all/'+kind,row['family']+'/'+kind]
                if first and pos>first['position']:
                    keys.append('after_first/'+kind)
                for key in keys:
                    totals[key].update(total=1,forced_same_kind=int(correct),forced_joint=int(i in ids),
                                       free_same_value=int(matched),forced_good_free_bad=int(correct and not matched))
        for slot in slots:
            role=totals['role/'+slot['role']]
            role.update(total=1,source_available=int(bool(slot['matching_source_positions'])),
                        pointer_correct=int(slot['correct_pointer']),value_correct=int(slot['correct_value']))
            if slot['correct_occurrence'] is not None:
                role.update(occurrence_total=1,occurrence_correct=int(slot['correct_occurrence']))
        records.append(dict(id=row['id'],family=row['family'],first=first,flags=flags,slots=slots,
                            exact=same(output['frames'],row['graph']),free=output))
    return dict(totals=totals,rows=records)


@torch.no_grad()
def structured(model,cognitive,rows,proposals=None):
    details=[]
    for row in rows:
        fields=[]
        for key in ('text','paraphrase','distractor'):
            saved=(proposals or {}).get(row['id']) if key=='text' else None
            hypothesis=saved if saved is not None else model.forward_proposal(row[key])['frames']
            fields.append(hypothesis)
        x,y,z=fields
        decisive=bool(x and y and z and all(value!=[('@unknown',)] for value in fields))
        equality=decisive and same(x,y) and not same(x,z)
        ref=row.get('negative')
        if ref is None:
            exact=None
        else:
            exact=bool(equality and same(x,row['graph']) and same(z,ref))
        effects=[effect(execute(cognitive,f,row['public'])) for f in fields]
        native_gate=any(a[0] in ('VERIFIED','EXECUTED') for a in effects[0])
        native=native_gate and effects[0]==effects[1] and effects[0]!=effects[2]
        details.append(dict(id=row['id'],axis=row.get('axis',row['family'] if 'family' in row else None),
                            structured=equality,anchored=exact,native_behavior=native,role_hypotheses=fields))
    return dict(rows=details,structured=sum(x['structured'] for x in details),
                anchored=sum(x['anchored'] is True for x in details),
                anchored_total=sum(x['anchored'] is not None for x in details),
                native=sum(x['native_behavior'] for x in details),total=len(details))


@torch.no_grad()
def occurrence_geometry(model,rows):
    results=[]
    for row in rows:
        if not row.get('negative') or len(row['graph'])<2:
            continue
        prepared=[]
        for key,graph in zip(('text','paraphrase','distractor'),(row['graph'],row['graph'],row['negative'])):
            text=row[key]
            source=words(text)
            _,states,_=model.encode(source,'@fwd',model.context(text))
            clause=0
            spans=defaultdict(list)
            for position,token in enumerate(source,1):
                spans[clause,token].append(position)
                clause+=token in ('.','?','!')
            result={}
            for i,frame in enumerate(graph):
                for role,value in zip(FIELDS[frame[0]],frame[1:]):
                    indices=spans.get((i,str(value)))
                    if indices:
                        result[i,role]=states[0,indices].mean(0)
            prepared.append(result)
        a,b,c=prepared
        common=a.keys() & b.keys() & c.keys()
        if common:
            pos=sum(float(F.cosine_similarity(a[key],b[key],dim=0)) for key in common)/len(common)
            neg=sum(float(F.cosine_similarity(a[key],c[key],dim=0)) for key in common)/len(common)
            results.append(dict(id=row['id'],roles=len(common),positive=pos,negative=neg,separated=pos>neg))
    return dict(rows=results,separated=sum(x['separated'] for x in results),total=len(results))


def geometry_report(model,cognitive):
    historical=examples('exam',72)
    all_rows=historical+geometry_cases()
    geometry=probe(model,all_rows)
    decoding=decoding_audit(model,historical)
    geometry.update(forced_prefix_pointers=forced_pointer_metrics(model,historical),
                    focal_cross_attention=trace_attention(model,historical[0]),
                    autoregression=decoding,
                    occurrence_similarity=occurrence_geometry(model,historical),
                    structured=structured(model,cognitive,all_rows,
                        {r['id']:r['free']['frames'] for r in decoding['rows']}))
    return geometry
