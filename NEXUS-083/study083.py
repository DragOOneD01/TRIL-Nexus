"""Offline authoring only. Split lexical pools, constructions and combinations."""
PARTITIONS=('study','dev','exam')
AXES=('entity','object','quantity','ownership','property','direction','negation',
      'multiple','relations','sequence','query','insufficient')
NAMES=(
    'Ivera Corvan Arvel Daran Elara Fera Gilen Horen Ilven Jaren Karun Lorin Morna Naren Orel Paven Quill Riven Sira Teren Ulma Varo Wren Xara Yoren Zila'.split(),
    'Auris Belda Ceron Dela Edrin Falen Gavan Herin Ilyra Jarin Kelvo Leora Miven Nira Oria Pelan Qira Ralvo Saren Tiva Uri Varen Wyra Xerin Yara Zerin'.split(),
    'Ader Bruna Calen Denar Erva Firo Gera Halon Inar Joren Keva Liron Mera Navel Ovan Piren Quora Ressa Savin Taron Ulden Viren Wela Xaron Ylna Zaren'.split(),
)
ITEMS=(
    'ledgers flutes pulleys bolts trays apples wheels coins spools tiles cups rings boards'.split(),
    'buckets thimbles chains beads ropes gears maps gauges cleats wicks books stamps brushes'.split(),
    'drums labels straps notebooks cards brushes-holders adzes lids prisms pipes clasps nails plates'.split(),
)
STOCK=(
    ('{a} has {q} {item}.','{q} {item} belong to {a}.'),
    ('{a} holds {q} {item}.','The inventory of {a} lists {q} {item}.'),
    ('{q} {item} are in the stock of {a}.','The count of {item} owned by {a} is {q}.'),
)
QUESTIONS=(
    ('How many {item} does {a} have?','What is the number of {item} held by {a}?'),
    ('Find the current count of {item} for {a}.','Give {a} inventory count for {item}.'),
    ('What number should be recorded against {a} for {item}?','Report how many {item} there are for {a}.'),
)
RELATIONS=(
    ('{a} is {rel} {b}.','Relative to {b}, the position of {a} is {rel}.'),
    ('The diagram puts {a} {rel} {b}.','With {b} as the reference, {a} stands {rel}.'),
    ('The position {rel} {b} is occupied by {a}.','On the diagram you find {a} {rel} {b}.'),
)
NEGATIVE=(
    ('{a} does not have exactly {q} {item}.','{q} is not the count of {item} for {a}.'),
    ('It is false that {a} holds {q} {item}.','The inventory for {a} does not show {q} {item}.'),
    ('The registered count of {item} for {a} differs from {q}.','The figure {q} is inconsistent with {a} stock of {item}.'),
)


def group(name,item,q,property_name='inventory'):
    return dict(entity=name,item=item,quantity=q,attribute=property_name,multiplicity=1)


def plan(groups,events=(),at=0,targets=(0,)):
    return dict(groups=list(groups),events=list(events),query=dict(after=at,targets=list(targets)))


def stock(name,item,q,positive=True):
    return ('@stock',name,item,q,positive)


def event(kind,q,step):
    return dict(op=kind,target=0,quantity=q,after=[step-1] if step else [])


def cases():
    cases=[]
    for s,split in enumerate(PARTITIONS):
        names=NAMES[s]
        for ai,axis in enumerate(AXES):
            for rep in range(2):
                a=names[(ai*2+rep)%len(names)]
                b=names[(ai*2+rep+7)%len(names)]
                item=ITEMS[s][(ai+rep)%len(ITEMS[s])]
                other=ITEMS[s][(ai+rep+3)%len(ITEMS[s])]
                q=10+40*s+2*ai+rep
                p=q+4
                rel=('above','behind','before')[(ai+rep+s)%3]
                order=(rep,1-rep)
                st=lambda n=a,it=item,x=q: [STOCK[s][i].format(a=n,item=it,q=x) for i in order]
                ask=lambda n=a,it=item: [QUESTIONS[s][i].format(a=n,item=it) for i in order]
                values=dict(owner=a,item=item,quantity=str(q))
                contrasting=dict(values)
                anchor,paraphrase=st()
                negative=st()[0]
                frames=[stock(a,item,q),('@count',a,item)]
                alt=list(frames)
                typed=plan([group(a,item,q)])
                typed_alt=typed
                expected=q
                expected_alt=q
                kind='inventory'
                if axis=='entity':
                    negative=st(b)[0]
                    alt=[stock(b,item,q),('@count',b,item)]
                    typed_alt=plan([group(b,item,q)])
                    contrasting['owner']=b
                elif axis=='ownership':
                    x,y=st(b,other,p)
                    anchor+=' '+x
                    paraphrase+=' '+y
                    negative=st(b,item,q)[0]+' '+st(a,other,p)[0]
                    frames=[stock(a,item,q),stock(b,other,p),('@count',a,item)]
                    alt=[stock(b,item,q),stock(a,other,p),('@count',a,item)]
                    typed=plan([group(a,item,q),group(b,other,p)])
                    typed_alt=None
                    expected_alt=None
                    values.update(owner_second=b)
                    contrasting.update(owner_second=b)
                elif axis=='object':
                    negative=st(it=other)[0]
                    alt=[stock(a,other,q),('@count',a,other)]
                    typed_alt=plan([group(a,other,q)])
                    contrasting['item']=other
                elif axis=='quantity':
                    negative=st(x=p)[0]
                    alt=[stock(a,item,p),('@count',a,item)]
                    typed_alt=plan([group(a,item,p)])
                    expected_alt=p
                    contrasting['quantity']=str(p)
                elif axis=='property':
                    color_a,color_b=(('red','blue'),('green','brown'),('gold','silver'))[s]
                    anchor,paraphrase=st(it=color_a+' '+item)
                    negative=st(it=color_b+' '+item)[0]
                    values.update(attribute=color_a)
                    contrasting.update(attribute=color_b)
                    typed=plan([group(a,item,q,color_a)])
                    typed_alt=plan([group(a,item,q,color_b)])
                    frames=alt=None
                elif axis in ('direction','relations'):
                    f=lambda x,y:[RELATIONS[s][i].format(a=x,b=y,rel=rel) for i in order]
                    anchor,paraphrase=f(a,b)
                    negative=f(b,a)[0]
                    frames=[('@edge',a,rel,b,True)]
                    alt=[('@edge',b,rel,a,True)]
                    values=dict(source=a,target=b,relation=rel)
                    contrasting=dict(source=b,target=a,relation=rel)
                    kind='relation'
                    typed=typed_alt=None
                    expected=expected_alt=None
                    if axis=='relations':
                        third=names[(ai*2+rep+12)%len(names)]
                        z,w=f(b,third)
                        anchor+=' '+z
                        paraphrase+=' '+w
                        negative=f(a,b)[0]+' '+f(third,b)[0]
                        frames.append(('@edge',b,rel,third,True))
                        alt=[frames[0],('@edge',third,rel,b,True)]
                        values.update(source_second=b,target_second=third)
                        contrasting=dict(source=a,target=b,relation=rel,source_second=third,target_second=b)
                elif axis=='negation':
                    negative=NEGATIVE[s][rep].format(a=a,item=item,q=q)
                    frames=[stock(a,item,q)]
                    alt=[stock(a,item,q,False)]
                    kind='polarity'
                    typed=typed_alt=None
                    expected=expected_alt=None
                elif axis=='multiple':
                    x,y=st(b,item,q)
                    anchor+=' '+x
                    paraphrase+=' '+y
                    negative=st()[0]+' '+st(b,item,p)[0]
                    values.update(owner_second=b,quantity_second=str(q))
                    contrasting.update(owner_second=b,quantity_second=str(p))
                    typed=plan([group(a,item,q),group(b,item,q)],targets=(0,1))
                    typed_alt=plan([group(a,item,q),group(b,item,p)],targets=(0,1))
                    expected,expected_alt=2*q,q+p
                    frames=alt=None
                elif axis=='sequence':
                    messages=(('receives 2', 'triples the resulting inventory'),
                              ('adds 2', 'multiplies the count by 3'),
                              ('gets 2 more', 'makes the new count three times as large'))[s]
                    first,second=messages
                    anchor+=f' Then {a} {first}. Next {a} {second}.'
                    paraphrase+=f' {a} first {first} and then {second}.'
                    negative=st()[0]+f' Then {a} {second}. Next {a} {first}.'
                    typed=plan([group(a,item,q)],[event('add',2,0),event('mul',3,1)],2)
                    typed_alt=plan([group(a,item,q)],[event('mul',3,0),event('add',2,1)],2)
                    expected,expected_alt=(q+2)*3,q*3+2
                    frames=alt=None
                elif axis=='query':
                    x,y=st(b,item,p)
                    anchor+=' '+x
                    paraphrase+=' '+y
                    negative=anchor+' '+ask(b)[0]
                    values.update(owner_second=b,quantity_second=str(p))
                    contrasting.update(owner_second=b,quantity_second=str(p))
                    typed=plan([group(a,item,q),group(b,item,p)],targets=(0,))
                    typed_alt=plan([group(a,item,q),group(b,item,p)],targets=(1,))
                    expected_alt=p
                    frames=[stock(a,item,q),stock(b,item,p),('@count',a,item)]
                    alt=[stock(a,item,q),stock(b,item,p),('@count',b,item)]
                elif axis=='insufficient':
                    negative=(('The ownership of the {item} is known for {a}.',
                               'The stock entry for {a} names {item} without a count.',
                               'The record lists {item} for {a}, without giving the number.')[s]
                              .format(a=a,item=item))
                    alt=[('@count',a,item)]
                    typed_alt=None
                    expected_alt=None
                    contrasting.pop('quantity',None)
                if kind=='inventory':
                    asked_item=(values.get('attribute','')+' '+item).strip()
                    qa,qb=ask(a,asked_item)
                    if axis=='multiple':
                        questions=(('How many {item} do {a} and {b} have altogether?',
                                    'How many {item} are held by {a} and {b} combined?'),
                                   ('What is the joint inventory count for {item} held by {a} and {b}?',
                                    'What total number of {item} belongs to {a} and {b} together?'),
                                   ('Report a single total of {item} across the records for {a} and {b}.',
                                    'Give the sum of the {item} entries for {a} and for {b}.'))[s]
                        qa,qb=[questions[i].format(a=a,b=b,item=item) for i in order]
                    anchor+=' '+qa
                    paraphrase+=' '+qb
                    if axis!='query':
                        who=b if axis in ('entity','ownership') else a
                        what=other if axis=='object' else ((contrasting.get('attribute','')+' '+item).strip())
                        negative+=' '+(qa if axis=='multiple' else ask(who,what)[0])
                # Distinct repeated-mention coordinates retained in each landmark list.
                specs=((anchor,values,frames,typed,expected),(paraphrase,values,frames,typed,expected),
                       (negative,contrasting,alt,typed_alt,expected_alt))
                modes=('scope' if axis=='insufficient' and typed_alt is None else kind)
                for view,(text,roles,graph,program,result) in enumerate(specs):
                    cases.append(dict(id=f'{split}-{axis}-{rep}-{view}',split=split,
                                      triplet=f'{split}-{axis}-{rep}',view=view,axis=axis,
                                      text=text,roles=roles,frames=graph,plan=program,expected=result,
                                      kind=modes,diagnostic_label=int(view==2)))
    return cases
