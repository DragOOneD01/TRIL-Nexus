"""Trace-only error attribution and optional owner-run activation probes."""
from collections import Counter, defaultdict
import json
from pathlib import Path

import torch
from torch.nn import functional as F

from bridge081 import FIELDS, ROOT, stream, words, write
from examiner081 import reverse_interpret

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE/'parent_manifest.json').read_bytes())
BASELINE = ROOT/MANIFEST['exam']
PARENT = ROOT/MANIFEST['checkpoint']
ENTITIES = {'owner', 'source', 'target', 'entity'}
OPEN = {**FIELDS, '@unknown': ()}


def read(path):
    return json.loads(path.read_bytes())


def norm(value):
    return str(value).casefold()


def error_record(graph, proposal, text):
    expected = []
    observed = proposal.get('tokens', [])
    observed_graph = proposal.get('frames', [])
    source = words(text)
    source_clauses = []
    clause = 0
    for word in source:
        source_clauses.append(clause)
        clause += word in ('.', '?', '!')
    for i, frame in enumerate(graph):
        roles = ('frame', *OPEN[frame[0]], *(('polarity',) if frame[0] in ('@stock','@edge','@identity') else ()))
        expected.extend((token, role, i) for token, role in zip(stream([frame]), roles))
    pointers = proposal.get('pointers', [])
    multiple = len(graph) > 1 and len(graph) == len(set(source_clauses))
    slots = []
    first = None
    for i, (gold, role, occurrence) in enumerate(expected):
        value = observed[i] if i < len(observed) else None
        index = pointers[i] if i < len(pointers) else None
        positions = [pos for pos, token in enumerate(source) if norm(token) == norm(gold)]
        occurrence_positions = [pos for pos in positions if source_clauses[pos] == occurrence] if multiple else []
        if value is None:
            code = 'premature_termination' if proposal.get('terminated') else 'unterminated'
        elif norm(value) == norm(gold):
            code = None
            if role in ENTITIES | {'quantity','item','class','relation'} and occurrence_positions and index not in occurrence_positions:
                code = 'occurrence_binding'
        elif role == 'frame':
            code = 'missing_frame' if occurrence and value in FIELDS else 'relation_token'
        elif role == 'polarity':
            code = 'negation'
        elif role in ENTITIES:
            frame = graph[occurrence]
            other = frame[3 if role == 'source' else 1] if frame[0]=='@edge' else None
            code = 'argument_direction' if other is not None and norm(other)==norm(value) else 'entity_pointer'
        else:
            code = {'quantity':'quantity_pointer','relation':'relation_token'}.get(role,'object_pointer')
        if role in ENTITIES | {'quantity','item','class','relation'}:
            slots.append(dict(role=role,gold=gold,output=value,occurrence=occurrence,position=i,pointer=index,
                              matching_source_positions=positions,matching_occurrence_positions=occurrence_positions,
                              correct_value=bool(value is not None and norm(value)==norm(gold)),
                              correct_pointer=index in positions, correct_occurrence=index in occurrence_positions
                              if occurrence_positions else None,ambiguous_source=len(positions)>1))
        if code and first is None:
            first = dict(kind=code,position=i,role=role,expected=gold,observed=value,occurrence=occurrence)
    if first is None and len(observed)>len(expected):
        first = dict(kind='extra_output',position=len(expected))
    if first is None and not proposal.get('terminated'):
        first = dict(kind='unterminated',position=len(expected))
    flags = []
    if not observed_graph and observed:
        flags.append('invalid_frame')
    if len(observed_graph)<len(graph):
        flags.append('missing_frame')
    if not proposal.get('terminated'):
        flags.append('unterminated')
    return first, slots, flags


def audit():
    traces = read(BASELINE/'translation_and_cycle_traces.json')
    grades = {(r['arm'],r['id']):r for r in read(BASELINE/'grades.json')}
    public = {r['id']:r for r in read(BASELINE/'forward_public.json')}
    output = []
    tables = defaultdict(Counter)
    slot_counts = defaultdict(Counter)
    for row in traces:
        case = public[row['id']]
        grade = grades[row['arm'], row['id']]
        g = grade['grades']
        source_length = len(words(case['text']))
        graph = row['native_input']
        first, slots, flags = error_record(graph,row['proposal']['revised'],case['text'])
        reverse = row['reverse']
        reverse_kind = None
        if not g['reverse']:
            decoded = reverse_interpret(reverse.get('text'))
            reverse_kind = ('unterminated' if not reverse.get('terminated') else
                            'uninterpretable' if decoded is None else 'wrong_meaning')
        reverse_slots=[]
        reverse_tokens=reverse.get('tokens',[])
        reverse_pointers=reverse.get('pointers',[])
        transport=stream(graph)
        offset=0
        for occurrence,frame in enumerate(graph):
            for i,role in enumerate(FIELDS[frame[0]],1):
                position=offset+i
                gold=transport[position]
                matching=[j for j,v in enumerate(reverse_tokens) if norm(v)==norm(gold)]
                reverse_slots.append(dict(role=role,occurrence=occurrence,value=gold,
                                          value_emitted=bool(matching),
                                          emitted_from_native_slot=any(j<len(reverse_pointers) and reverse_pointers[j]==position
                                                                       for j in matching)))
            offset+=len(stream([frame]))
        native_fail = g['native_behavior'] is False
        record = dict(id=row['id'], arm=row['arm'],family=grade['family'],form=grade['form'],
                      length=source_length,expected_frames=len(graph),forward=g['forward'],
                      first=first,first_failed_translation=None if g['forward'] else first,
                      flags=flags,reverse_first=reverse_kind,native_failure=native_fail,
                      native_failure_with_exact_forward=native_fail and g['forward'],
                      similarity=row['equivalence_detail'],slots=slots,reverse_slots=reverse_slots)
        output.append(record)
        if not row['arm'].endswith('/verified'):
            continue
        dimensions = ('all','family/'+grade['family'],'construction/'+str(grade['form']),
                      'length/'+str(source_length),'frames/'+str(len(graph)))
        for key in dimensions:
            count = tables[key]
            count.update(total=1,exact=int(g['forward']),reverse_wrong=int(not g['reverse']),
                         native_failure=int(native_fail),native_failure_with_exact_forward=int(native_fail and g['forward']))
            if not g['forward']:
                count['first/'+(first['kind'] if first else 'unlocalized')] += 1
            if reverse_kind:
                count['reverse/'+reverse_kind]+=1
            count.update('flag/'+x for x in flags)
        for s in slots:
            counts = slot_counts[s['role']]
            counts.update(total=1,source_present=int(bool(s['matching_source_positions'])),
                          selected_span=int(s['correct_pointer']),realized_value=int(s['correct_value']),
                          repeated_source=int(s['ambiguous_source']))
            if s['correct_occurrence'] is not None:
                counts.update(occurrence_evaluable=1,correct_occurrence=int(s['correct_occurrence']))
    return dict(rows=output,groups=tables,slots=slot_counts,
                focal_case=next(r for r in output if r['id']=='exam-0000' and r['arm'].endswith('/verified')))


def comparison(anchor, positive, negative):
    a,b,c=(F.normalize(x,dim=0) for x in (anchor,positive,negative))
    pos,neg=float(a@b),float(a@c)
    return dict(positive=pos,negative=neg,separated=pos>neg)


def spectrum(vectors):
    x=torch.stack([F.normalize(v.detach().float().cpu(),dim=0) for v in vectors])
    centered=x-x.mean(0)
    s=torch.linalg.svdvals(centered).square()
    p=(s/s.sum().clamp_min(1e-12)).clamp_min(1e-12)
    return dict(mean_std=float(x.std(0,unbiased=False).mean()),effective_rank=float(torch.exp(-(p*p.log()).sum())),
                mean_off_diagonal=float((x.sum(0).square().sum()-len(x))/(len(x)*(len(x)-1))))


def probe(model, rows):
    """Gold spans below are analytical probes only and never guide generation."""
    records=[]
    pooled=[]
    for row in rows:
        views=[]
        for key in ('text','paraphrase','distractor'):
            text=row[key]
            lexical=words(text)
            ctx=model.context(text)
            _, states, mask=model.encode(lexical,'@fwd',ctx)
            _, without, _=model.encode(lexical,'@fwd',torch.zeros_like(ctx))
            views.append((lexical,ctx,states[0,~mask[0]],without[0,~mask[0]]))
        pooled.append(views[0][2].mean(0))
        v=lambda f: comparison(*(f(x) for x in views))
        item=dict(id=row['id'],axis=row.get('axis',row.get('family')),academy=v(lambda x:x[1]),
                  global_cosine=v(lambda x:x[2].mean(0)),
                  no_direction_token=v(lambda x:x[2][1:].mean(0)),
                  without_academy=v(lambda x:x[3].mean(0)),roles={})
        contrast=row.get('negative')
        if contrast:
            for role in ('owner','item','quantity','entity','class','source','target','relation'):
                frames=(row['graph'][0],row['graph'][0],contrast[0])
                values=[]
                for frame,view in zip(frames,views):
                    fields=FIELDS[frame[0]]
                    if role not in fields:
                        break
                    value=norm(frame[fields.index(role)+1])
                    matching=[i+1 for i,w in enumerate(view[0]) if norm(w)==value]
                    if not matching:
                        break
                    values.append(view[2][matching].mean(0))
                if len(values)==3:
                    item['roles'][role]=comparison(*values)
        records.append(item)
    by_axis=defaultdict(dict)
    for row in records:
        metrics={k:row[k] for k in ('academy','global_cosine','no_direction_token','without_academy')}
        metrics.update({'role/'+role:data for role,data in row['roles'].items()})
        for key,data in metrics.items():
            bucket=by_axis[row['axis']].setdefault(key,dict(total=0,separated=0,margin_sum=0.))
            bucket['total']+=1
            bucket['separated']+=int(data['separated'])
            bucket['margin_sum']+=data['positive']-data['negative']
    for axis in by_axis.values():
        for metric in axis.values():
            metric['mean_margin']=metric.pop('margin_sum')/metric['total']
    return dict(probes=records,by_axis=by_axis,pooling_spectrum=spectrum(pooled))
