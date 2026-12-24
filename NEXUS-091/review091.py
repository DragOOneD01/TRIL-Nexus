"""Blind English review and a separate custodian for semantic fidelity."""

import json
import random
import re
import unicodedata

from teacher091 import encode, fingerprint, write


PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><title>TRIL-Nexus linguistic review</title>
<style>
body{font:16px system-ui;max-width:860px;margin:2rem auto;padding:0 1rem;color:#172135;background:#f7f8fa}
article{background:white;border:1px solid #d6dbe4;padding:1.5rem;border-radius:.5rem} button,select,input{font:inherit}
pre{white-space:pre-wrap;overflow-wrap:anywhere} label{display:block;padding:.5rem 0} output{display:block;color:#444}
button{margin:.5rem}.surface{white-space:pre-wrap;font-size:1.2rem}
</style>
<h1>Linguistic review</h1>
<p>Choose the one representation that matches the English utterance and its context. Use “Reject” for omissions,
extra assertions, answer leaks, contradictions, or wording that supports multiple choices. Background is input
evidence. Score the final utterance against that evidence. An unknown frame means the request itself leaves
the identity or scope unresolved.</p>
<article><label for="jump">Case <input id="jump" type="number" min="1"></label><output id="progress"></output>
<h2 id="identifier"></h2><h3>Background</h3><pre id="background"></pre><h3>English</h3>
<div id="surface" class="surface"></div><h3>Candidate representations</h3><div id="choices"></div>
<button id="back">Previous</button><button id="next">Next unanswered</button>
<button id="export">Export review JSON</button></article>
<script id="packet" type="application/json">@@PACKET@@</script>
<script>
const packet=JSON.parse(document.getElementById('packet').textContent);
const q=id=>document.getElementById(id);
let index=0, responses={};
try {responses=JSON.parse(localStorage.getItem('tril091:'+packet.packet))||{}} catch(e) {}
function draw(){
  const row=packet.items[index];
  if(!row){q('progress').textContent='No valid examples to review.'; return;}
  q('jump').value=index+1; q('jump').max=packet.items.length;
  q('progress').textContent=Object.keys(responses).length+' reviewed / '+packet.items.length;
  q('identifier').textContent=row.id;
  q('background').textContent=JSON.stringify(row.background,null,2);
  q('surface').textContent=[...row.context,row.utterance].join('\n\n');
  q('choices').replaceChildren();
  for(const entry of [...row.options,{id:'reject',meaning:'Reject or insufficient evidence'}]){
    const label=document.createElement('label'), radio=document.createElement('input');
    radio.type='radio'; radio.name='answer'; radio.checked=responses[row.id]===entry.id;
    radio.onchange=()=>{responses[row.id]=entry.id;
      try{localStorage.setItem('tril091:'+packet.packet,JSON.stringify(responses))}catch(e){}
      draw()};
    label.append(radio,' ',typeof entry.meaning==='string'?entry.meaning:JSON.stringify(entry.meaning));
    q('choices').append(label);
  }
}
q('back').onclick=()=>{index=Math.max(0,index-1);draw()};
q('next').onclick=()=>{const j=packet.items.findIndex((r,i)=>i>index&&!responses[r.id]);
  const first=packet.items.findIndex(r=>!responses[r.id]);index=j>=0?j:first>=0?first:index;draw()};
q('jump').onchange=()=>{index=Math.min(packet.items.length-1,Math.max(0,Number(q('jump').value)-1));draw()};
q('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({packet:packet.packet,responses})],
  {type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='review.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000)};
draw();
</script></html>"""


def decode(world, record):
    if not record['finished'] or record['finish_reason'] == 'length':
        return None, 'incomplete_generation'
    try:
        row = json.loads(record['response'])
    except (ValueError, TypeError):
        return None, 'invalid_json'
    if not isinstance(row, dict) or set(row) != {'context', 'utterance'}:
        return None, 'invalid_shape'
    context, utterance = row['context'], row['utterance']
    if (not isinstance(context, list) or len(context) > 3 or
            any(not isinstance(s, str) or not 1 <= len(s.strip()) <= 320 for s in context) or
            not isinstance(utterance, str) or not 4 <= len(utterance.strip()) <= 420):
        return None, 'invalid_shape'
    if bool(context) != world['context_turns']:
        return None, 'missing_context' if world['context_turns'] else 'unexpected_context'
    segments = [*context, utterance]
    if any(any(unicodedata.category(char).startswith('C') and char not in '\n\t' for char in s)
           for s in segments):
        return None, 'control_characters'
    if len(re.findall(r"\w+(?:['’-]\w+)*|[^\w\s]", utterance)) > 39:
        return None, 'academy_token_budget'
    return dict(context=[s.strip() for s in context], utterance=utterance.strip()), None


def make_review(folder, worlds, generations):
    items, expected, rejected = [], {}, {}
    seen = set()
    for world, record in zip(worlds, generations, strict=True):
        decoded, reason = decode(world, record)
        name = world['id']
        if reason:
            rejected[name] = reason
            continue
        signature = tuple(' '.join(t.casefold().split()) for t in [*decoded['context'], decoded['utterance']])
        if signature in seen:
            rejected[name] = 'duplicate_english'
            continue
        seen.add(signature)
        meanings = [world['target'], *world['contrasts']]
        order = list(range(len(meanings)))
        random.Random(fingerprint([name, record['key']])).shuffle(order)
        options = [dict(id=str(position + 1), meaning=meanings[value]) for position, value in enumerate(order)]
        expected[name] = str(order.index(0) + 1)
        items.append(dict(id=name, **decoded, background=world['background'], options=options))
    packet = dict(items=items, packet=fingerprint(items))
    custodian = dict(packet=packet['packet'], expected=expected, rejected=rejected,
                     graph_digest=fingerprint(worlds), generation_digest=fingerprint(generations))
    write(folder / 'review-packet.json', packet)
    write(folder / 'custodian.json', custodian)
    safe = encode(packet).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    with (folder / 'review.html').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(PAGE.replace('@@PACKET@@', safe))
    return dict(generated=len(worlds), reviewable=len(items), structural_rejections=len(rejected),
                packet=packet['packet'])


def score(folder, submission):
    packet = json.loads((folder / 'review-packet.json').read_bytes())
    custodian = json.loads((folder / 'custodian.json').read_bytes())
    worlds = json.loads((folder / 'worlds.json').read_bytes())
    generations = json.loads((folder / 'generations.json').read_bytes())
    if (packet['packet'] != fingerprint(packet['items']) or packet['packet'] != custodian['packet']
            or fingerprint(worlds) != custodian['graph_digest']
            or fingerprint(generations) != custodian['generation_digest']):
        raise ValueError('The generation and blind review artifacts do not correspond')
    review = json.loads(submission.read_text(encoding='utf-8-sig'))
    answers = review.get('responses')
    if review.get('packet') != packet['packet'] or not isinstance(answers, dict):
        raise ValueError('Review belongs to a different generation run')
    expected = custodian['expected']
    if set(answers) != set(expected):
        raise ValueError(f'Complete the blinded packet before grading ({len(answers)}/{len(expected)} answered)')
    accepted, details = [], []
    keyed = {item['id']: item for item in packet['items']}
    for world in worlds:
        name = world['id']
        grade = custodian['rejected'].get(name)
        if grade is None:
            choice = answers[name]
            row = keyed[name]
            if choice not in {'reject', *(option['id'] for option in row['options'])}:
                raise ValueError(f'Invalid independent review choice for {name}')
            grade = 'accepted' if choice == expected[name] else (
                'review_rejected' if choice == 'reject' else 'semantic_mismatch')
            if grade == 'accepted':
                accepted.append(dict(id=name, domain=world['domain'], background=world['background'],
                                     target=world['target'], context=row['context'], text=row['utterance'],
                                     source='independent_blind_review'))
        details.append(dict(id=name, domain=world['domain'], disposition=grade))
    return accepted, details
