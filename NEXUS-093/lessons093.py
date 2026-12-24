"""Offline supervised English material and sealed test cases."""

from collections import Counter

from corpus091r3 import load, sha, write
from data092r1 import OLD_PREP, case as former_case, legacy_corpus
from language093 import CAP, flatten, literal, read_frames, tokens


SAID={
    'train':{
        'identity':('Please give me your name.','Tell me your name.','What name should I use for you?'),
        'skills':('Which tasks have you mastered?','Tell me which abilities you have demonstrated.',
                   'What skills have you picked up?','What did you learn to do?'),
        'limits':('What are your limitations?','List the tasks you cannot do reliably.',
                  'Which abilities are still uncertain?'),
        'turn':('Can you recall the fact I just gave you?','Which fact did I mention earlier?',
                'Say back what I said about my situation.'),
        'open':('Hi there.','Good morning to you.','Hey there, friend.','Nice to see you.'),
        'ack':('Thanks for that.','I appreciate it.','Got it, thank you.'),
        'close':('Bye for now.','See you later.','Until next time.'),
    },
    'dev':{
        'identity':('Introduce yourself by name.','What shall I call you?'),
        'skills':('What can you reliably do today?','Describe the skills you have already acquired.'),
        'limits':('Which tasks are beyond your abilities?','Tell me where you still struggle.'),
        'turn':('Recall the detail I shared earlier.','Bring back the fact I told you.'),
        'open':('Good morning, friend.','Greetings to you.'),
        'ack':('Many thanks.','I understand, thanks.'),
        'close':('I will see you again.','Take care until next time.'),
    },
    'exam':{
        'identity':('Under what name do you operate?','By what name should I address the assistant?',
                    'Could you identify yourself by name?','How should I refer to you in a note?'),
        'skills':('Which abilities can you substantiate?','Could you describe the skills you have actually demonstrated?',
                  'Give an account of the tasks you can handle.','What can you show that you know how to do?'),
        'limits':('Where does your demonstrated ability fall short?','Which tasks should I avoid relying on you for?',
                  'Which of your abilities remain unproven?','Could you explain what is outside your established capabilities?'),
        'turn':('What fact was I giving you earlier?','Could you repeat the earlier detail I supplied?',
                'Which piece of information came from me before this question?','Can you bring our previous fact back to mind?'),
        'open':('A pleasant morning to you.','Good to make your acquaintance.','Hey, are you there?','Greetings, my friend.'),
        'ack':('That is duly noted.','Much obliged for the help.','I acknowledge what you said.','That makes sense to me.'),
        'close':('I will leave it there for today.','Farewell for the time being.','We can end here.','That will be all today.'),
    }
}
KEYS={'train':('marker','badge','code','label','color','material','room','route'),
      'dev':('tag','symbol','shade','shape','token','key'),
      'exam':('password','nickname','mascot','alloy','ink','schedule','signal','pattern','handle','logo','emblem','alias')}
VALUES={'train':('cedar','cobalt','silver','blue','satin','north','linen','oak','copper','elm','bronze','amber'),
        'dev':('jade','green','indigo','south','ash','violet','steel','black'),
        'exam':('opal','bamboo','purple','quartz','glass','wool','maple','slate','graphite','coral','flint','ivory',
                'saffron','alder','hemlock','crimson','ivory','russet','onyx','seagreen','moss','walnut','gold','spruce')}


def assertion(part,key,value,i):
    patterns={
        'train':('My {k} is {v}.','Please remember that my {k} is {v}.','I use {v} as my {k}.',
                 'My {k} be {v}.','For this session, my {k} is {v}.'),
        'dev':('I have {v} for my {k}.','I want my {k} remembered as {v}.'),
        'exam':('For the record, {v} is my {k}.','Please put {v} down as my {k}.',
                'Let it be known that my {k} is {v}.','I have adopted {v} as my {k}.'),
    }
    forms=patterns[part]
    return forms[i%len(forms)].format(k=key,v=value)


def ask_fact(part,key,i):
    patterns={
        'train':('What is my {k}?','Could you tell me my {k}?','Which value is my {k}?',
                 'What my {k} is?','Please recall my {k}.'),
        'dev':('How did I specify my {k}?','Please find my {k} in this session.'),
        'exam':('What did I choose for my {k}?','What have you recorded as my {k}?',
                'Could you retrieve the value of my {k}?','Which value was given for my {k}?'),
    }
    forms=patterns[part]
    return forms[i%len(forms)].format(k=key)


def correction(part,key,value,i):
    patterns={
        'train':('Correction, my {k} is {v}.','I need to correct my {k} to {v}.','Update my {k} to {v}.',
                 'I meant {v} for my {k}.'),
        'dev':('There was an error in my {k}. It should be {v}.','Amend my {k} to read {v}.'),
        'exam':('I retract the earlier {k}. The right value is {v}.','Please replace my previous {k} with {v}.',
                'The {k} I gave was mistaken, use {v}.','Revise the recorded {k} to {v}.'),
    }
    forms=patterns[part]
    return forms[i%len(forms)].format(k=key,v=value)


def goal(topic):
    return ['@contact','@'+topic] if topic in ('open','ack','close') else ['@ask','@self','@'+topic]


def lesson(text,frames,speaker='user',family=''):
    return dict(text=text,frames=frames,speaker=speaker,family=family)


def study():
    rows=[lesson(text,[goal(topic)],family=topic) for topic,texts in SAID['train'].items() for text in texts]
    for i,key in enumerate(KEYS['train']):
        for j,value in enumerate(VALUES['train']):
            rows.extend([lesson(assertion('train',key,value,j),[['@assert','@user',key,value]],family='assertion'),
                         lesson(correction('train',key,value,j),[['@correct','@user',key,value]],family='correction'),
                         lesson(f'You reported {value} as your {key}.',[['@read','@user',key,value]],'tril','response'),
                         lesson(f'For your {key}, you gave {value}.',[['@read','@user',key,value]],'tril','response')])
        rows.extend(lesson(ask_fact('train',key,j),[['@ask','@user',key]],family='fact') for j in range(5))
        rows.append(lesson(f'I have no evidence for your {key}.',[['@missing','@user',key]],'tril','uncertainty'))
        rows.append(lesson(f'Could you clarify your {key}?',[['@clarify','@user',key]],'tril','clarification'))
        rows.append(lesson(f'Hi there. {ask_fact("train",key,i)}',
                           [['@contact','@open'],['@ask','@user',key]],family='composed'))
    for name in ('tril-nexus','ariel','atlas','elara','nadir','vela'):
        rows.append(lesson(f'My name is {name}.',[['@read','@self','@identity',name]],'tril','identity_response'))
    statuses={'@shown':'is demonstrated','@partial':'is partially demonstrated','@failed':'failed its evaluation',
              '@unsupported':'has no documented support','@unknown':'has no evaluation'}
    for status,surface in statuses.items():
        for key in ('binding','planning','recall','revision','analysis','sorting','counting','comparison'):
            rows.append(lesson(f'{key} {surface}.',[['@claim',status,key]],'tril','competency_response'))
            rows.append(lesson(f'For {key}, the evidence {surface}.',[['@claim',status,key]],'tril','competency_response'))
    rows.extend(lesson(f'I have no evidence about my {topic}.',[['@missing','@self','@'+topic]],'tril','uncertainty')
                for topic in ('skills','limits','identity','turn'))
    rows.extend(lesson(text,[['@contact','@'+tag]],'tril','social_response') for tag,text in (
        ('open','Good day to you.'),('open','Greetings.'),('ack','Understood.'),('close','Goodbye for now.')))
    rows.append(lesson('Bring up my code for me.', [['@action','@user','code']],family='action'))
    rows.append(lesson('Please retrieve my label.', [['@action','@user','label']],family='action'))
    for topic in ('identity','skills','limits','turn'):
        for i,text in enumerate(SAID['train'][topic]):
            social='ack' if topic=='turn' else 'open'
            prefix=SAID['train'][social][i%len(SAID['train'][social])]
            rows.append(lesson(prefix+' '+text,[goal(social),goal(topic)],family='composed'))
    # Remove repeated surfaces from the same semantic class.
    return list({(r['speaker'],r['text']):r for r in rows}.values())


def probes(split,count):
    rows=[]
    variants=SAID[split]
    tags=('initiation','identity','competency','limitations','memory','correction','information')
    for i in range(count):
        key=KEYS[split][i%len(KEYS[split])]
        value=VALUES[split][i%len(VALUES[split])]
        new=VALUES[split][(i+5)%len(VALUES[split])]
        initial=assertion(split,key,value,i)
        changed=correction(split,key,new,i)
        question=ask_fact(split,key,i)
        extra=dict(key=key,value=value,changed=new,initial=initial,correction=changed,question=question,
                   prefix_goal=[['@assert','@user',key,value]],revision_goal=[['@correct','@user',key,new]])
        for family in tags:
            if family in ('initiation','identity','competency','limitations'):
                topic=('open','ack','close')[i%3] if family=='initiation' else {
                    'identity':'identity','competency':'skills','limitations':'limits'}[family]
                bank=variants[topic]
                raw=bank[(i//3 if family=='initiation' else i)%len(bank)]
                if family!='initiation' and i>=len(bank):
                    raw=variants['open'][(i//len(bank)-1)%len(variants['open'])]+' '+raw
                    frames=[goal('open'),goal(topic)]
                else:
                    frames=[goal(topic)]
            elif family=='memory':
                raw=variants['turn'][i%len(variants['turn'])]
                if i>=len(variants['turn']):
                    raw=variants['ack'][(i//len(variants['turn'])-1)%len(variants['ack'])]+' '+raw
                    frames=[goal('ack'),goal('turn')]
                else:
                    frames=[goal('turn')]
            elif family=='correction':
                raw,frames=changed,extra['revision_goal']
            elif i%2:
                raw,frames=question,[['@ask','@user',key]]
            else:
                raw,frames=initial,extra['prefix_goal']
            rows.append(dict(lesson(raw,frames,family=family),id=f'093-{split}-{family}-{i:02}',**extra))
    return rows


def prepare(folder):
    folder.mkdir()
    training=study()
    dev=probes('dev',6)
    exam=probes('exam',12)
    reverse_dev=[
        lesson(f'The {key} you gave me is {value}.',[['@read','@user',key,value]],'tril','response')
        for key,value in zip(KEYS['dev'],VALUES['dev'])
    ]
    reverse_dev.extend(lesson(text,[frame],'tril','grounded_development') for text,frame in (
        ('I am called vela.',['@read','@self','@identity','vela']),
        ('There is evidence for revision.',['@claim','@shown','revision']),
        ('On recall, the evaluation failed.',['@claim','@failed','recall']),
        ('Your shade is unknown to me.',['@missing','@user','shade']),
        ('Good evening.',['@contact','@open'])))
    for row in [*training,*dev,*exam,*reverse_dev]:
        target=flatten(row['frames'])
        if (len(tokens(row['text']))>=CAP-2 or len(target)>=CAP or read_frames(target)!=row['frames']
                or any(literal(x) and x not in tokens(row['text']) for x in target)):
            raise ValueError(f'Untransportable authored target: {row}')
    train_surfaces={tuple(tokens(r['text'])) for r in training}
    dev_surfaces={tuple(tokens(r['text'])) for r in dev}
    exam_surfaces={tuple(tokens(r['text'])) for r in exam}
    reverse_surfaces={tuple(tokens(r['text'])) for r in reverse_dev}
    if train_surfaces&(dev_surfaces|exam_surfaces|reverse_surfaces) or dev_surfaces&exam_surfaces:
        raise ValueError('Communicative split overlaps a supervised surface')
    # The inventory exam uses distinct names and propositions. The former constructor supplies typed targets only.
    old=[*load(OLD_PREP/'development.json'),*load(OLD_PREP/'exam.json')]
    corpus=legacy_corpus()
    excluded={tuple(tokens(r['text'])) for r in [*old,*corpus['original'],*corpus['mechanical']]}
    r1=OLD_PREP.parents[3]/'NEXUS-092R1/runs/pilot-v1/prepared/exam.json'
    excluded.update(tuple(tokens(r['text'])) for r in load(r1))
    owners=('Pentora','Rivander','Sellect','Tovinor','Undarin','Velloren')
    for i in range(12):
        row=former_case('dev',4602+6*i+(0,1,2)[i%3],owners,('chisels','gaskets','wicks','washers'),set())
        key=tuple(tokens(row['text']))
        if key in excluded:
            raise ValueError('Inventory exam surface overlaps historical training or examination')
        excluded.add(key)
        exam.append(dict(row,id=f'093-exam-inventory-{i:02}',family='inventory'))
    paths={}
    for name,rows in [('study',training),('development',dev),('reverse-development',reverse_dev),('exam',exam)]:
        dest=folder/f'{name}.json'
        write(dest,rows)
        paths[name]=dict(sha256=sha(dest),cases=len(rows),families=dict(Counter(r['family'] for r in rows)))
    write(folder/'seal.json',dict(partitions=paths,provenance='Offline authored semantic controls and typed inventory targets',
                               independent_human='UNAVAILABLE'))
