"""Development-only criteria for the authorized matched extension."""

MILESTONES=(512,640,768,896,1024)
ARMS=('control','progressive')
FAMILIES={
    'multiple':('multiple','multiple-3'),
    'directed':('direction','negative-edge'),
    'query':('query-with-observation',),
}


def metrics(curve):
    raw=curve['detail']['metrics']
    totals=raw['all']
    atomic=raw['atomic']
    structure=curve['structure']
    output={key:totals.get(key,[0,0]) for key in
            ('forward','reverse','native_behavior','cycle3','entity_copy','quantity_preserved',
             'equivalence','cycle1','cycle2','unsupported_commitment')}
    output.update(atomic_forward=atomic['forward'],atomic_reverse=atomic['reverse'],
                  structured=[structure['structured'],structure['total']],
                  anchored=[structure['anchored'],structure['anchored_total']])
    communicative=[row['grade'] for row in curve['detail']['rows'] if row['grade']['cycle3'] is not None]
    output['complete_communication']=[
        sum(bool(g['forward'] and g['verified_result'] and g['cycle3']) for g in communicative),
        len(communicative),
    ]
    for name,families in FAMILIES.items():
        for direction in ('forward','reverse'):
            pairs=[raw[fam][direction] for fam in families]
            output[name+'_'+direction]=[sum(p[0] for p in pairs),sum(p[1] for p in pairs)]
    return output


def quality(curve):
    m=metrics(curve)
    return (m['forward'][0]+m['reverse'][0],m['anchored'][0],m['native_behavior'][0],
            m['complete_communication'][0],m['atomic_forward'][0]+m['atomic_reverse'][0])


def regressions(baseline, candidate):
    old,new=metrics(baseline),metrics(candidate)
    watched=('atomic_forward','atomic_reverse','native_behavior','complete_communication',
             'multiple_forward','multiple_reverse','directed_forward','directed_reverse',
             'query_forward','query_reverse')
    return {key:dict(start=old[key],current=new[key]) for key in watched
            if old[key][1]>0 and old[key][0]>=2 and
            (old[key][1]!=new[key][1] or old[key][0]-new[key][0]>=2)}


def qualified(curve,baseline):
    old,new=metrics(baseline),metrics(curve)
    return (not regressions(baseline,curve) and
            new['unsupported_commitment'][0]<=old['unsupported_commitment'][0])
