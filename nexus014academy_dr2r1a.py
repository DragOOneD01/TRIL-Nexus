"""Academy DR2R1: repair relational access, train contextual lexical compatibility.
Preserves the DR2 checkpoint and original Academy exam. Source-only evidence,
no label-based exam worlds, no new parameters, no core updates.
"""
import argparse, collections as C, copy, hashlib, json, random, time, traceback, zipfile, re, math, difflib
from pathlib import Path
from types import SimpleNamespace
import nexus014academy as base
import nexus014academyr1 as rules
import nexus014dr2 as dr

SEED=141902
# Keep historical question IDs, splits, symbol assignment and exam generation.
STAGE="NEXUS-014-ACADEMY-DR2R1A"
LESSONS=base.LESSONS
require=base.require
norm=base.norm
read=base.read
write=base.write


def study_questions(data):
    """Use published study facts; recall is a separate, explicitly seen-fact test.
    Existing dev/exam/transfer sets are untouched. No answer from those sets
    is imported into the study memory. Reverse-gloss retrieval is intentional.
    """
    out={l:[] for l in LESSONS}
    for l in LESSONS:
        rows=data[l]['train']
        glosses=sorted({norm(q['query']) for q in rows if q['skill']=='definition'})
        for q in rows:
            if q['skill']=='definition' and len(glosses)>1:
                target=norm(q['query']); word=q['options'][q['label']]
                # Other meanings of the same word aren't distractors.
                same={norm(r['query']) for r in rows if r['skill']=='definition' and r['options'][r['label']]==word}
                pool=[g for g in glosses if g not in same]
                if not pool:continue
                opts=[target,*random.Random(SEED+base.key(q['id'])).sample(pool,min(3,len(pool)))]
                out[l].append(base.qmake(dict(id=q['source_id']),l,'recall_gloss',word,opts,target,word,'recall','recall_gloss:'+q['id']))
            elif q['skill']=='verb_form':
                z=dict(q,id=q['id']+':recall',split='recall',skill='recall_form');out[l].append(z)
            elif q['skill']=='grammar_explanation':
                z=dict(q,id=q['id']+':recall',split='recall',skill='recall_rule');out[l].append(z)
    return out


# Authored pedagogical cues, not answer labels. The exam checks application
# of a studied paradigm under a new cue; unknown-verb transfer stays separate.
CONTEXTS={
 'dev':{'third_person':'Every day, she [blank] ...','past_simple':'Yesterday, they [blank] ...','past_participle':'They have already [blank] ...','ing_form':'Right now, they are [blank] ...'},
 'exam':{'third_person':'He usually [blank] ...','past_simple':'Last week, we [blank] ...','past_participle':'We have just [blank] ...','ing_form':'At the moment, we are [blank] ...'}}
CUE_ROLES={norm(t):role for cues in CONTEXTS.values() for role,t in cues.items()}

def application_questions(data):
    out={sp:[] for sp in ('dev','exam')}
    for q in data['verb_forms']['train']:
        if q['skill']!='verb_form':continue
        for sp in out:
            text=CONTEXTS[sp][q['role']]
            out[sp].append(base.qmake(dict(id=q['source_id']),'verb_forms','verb_application',text,q['options'],q['options'][q['label']],q['group'],'application_'+sp,'application_'+sp+':'+q['id']))
    return out


class LegacyStudyMemory:
    """Persistent explicit linguistic facts from study material, separate from
    neural weights. Rule induction reuses the audited R1 rule implementation;
    it does not reuse R1 decision, optimizer, or graph traversal.
    """
    def __init__(self,rows):
        self.rows=list(rows);self.gloss=C.defaultdict(list);self.forms=C.defaultdict(list);self.explain=C.defaultdict(list)
        for q in rows:
            require(q['split']=='train','held-out row in study memory')
            o=q['options'][q['label']];sid=q['source_id'];sk=q['skill']
            if sk=='definition':self.gloss[q['group']].append((norm(q['query']),sid))
            if sk=='verb_form':self.forms[(q['group'],q['role'])].append((o,sid))
            if sk=='grammar_explanation':self.explain[norm(q['query'])].append((o,sid))
        self.induced=rules.StructuredEvidence(rows)
    def build(self,p):
        require('label' not in p and 'source_sentence' not in p,'exam key in decision')
        opts=p['options'];sk=p['skill'];n=len(opts);facts=[[] for _ in opts];refs=opts[:]
        if sk=='verb_application':
            role=CUE_ROLES.get(norm(p['query'])); rr=[]
            for o in opts:
                rr.append({r:sorted({sid for v,sid in self.forms.get((p['group'],r),[]) if v==o}) for r in base.ROLES})
            return dict(refs=opts[:],facts=facts,form_roles=rr,context_role=role)
        if sk.startswith('recall_'):
            if sk=='recall_gloss':rr=self.gloss.get(p['group'],[])
            elif sk=='recall_form':
                role=p['query'][len(p['group']):].strip().replace(' ','_');rr=self.forms.get((p['group'],role),[])
            else:rr=self.explain.get(norm(p['query']),[])
            for i,o in enumerate(opts):
                sources=sorted({sid for value,sid in rr if value==norm(o)})
                if sources:facts[i].append(dict(sign='support',kind=sk,sources=sources,detail='explicit study fact'))
            # No negative claim about unlisted senses/alternative forms.
        else:
            # Independent inference only: prior source examples, not current
            # question labels. Extract typed evidence, not the old score/bias.
            q=self.induced.build(p);refs=q['refs'];g=q['graph']
            if g:
                meanings=g['meaning'];candidates=g['candidates'];links=set(map(tuple,g['edges']))
                for i,c in enumerate(candidates):
                    for u,v in links:
                        if u==c and isinstance(meanings.get(v),list):facts[i].extend(meanings[v])
            # Explicit form memory can be used in a novel query only if the
            # source is independent of the question. Unseen verbs use rules.
            if sk=='verb_form':
                role=p['query'][len(p['group']):].strip().replace(' ','_')
                for i,o in enumerate(opts):
                    ids=sorted({s for v,s in self.forms.get((p['group'],role),[]) if v==o and s!=p['source_id']})
                    if ids:facts[i].append(dict(sign='support',kind='independent_paradigm',sources=ids,detail=role))
        return dict(refs=refs,facts=facts)



# Additional evidence is constructed from observed relationships, rather than
# forcing a correct answer into a graph. No query group (gold cloze headword)
# or held-out sentence is exposed to these functions.
def public(q):
    p=base.public(q)
    if p['skill'] in ('definition','cloze') or p['skill'].startswith('grammar'):
        p.pop('group',None)
    return p


def tokens(text):
    return tuple(re.findall(r"[a-z]+(?:'[a-z]+)?|\[blank\]",norm(text)))


class StudyMemory(LegacyStudyMemory):
    """Independent lexical observations, candidate-bound contexts and roles.
    Old exact recall and verb-application pathways are preserved unchanged.
    Source study examples are used only as witnessed relations, not as the
    current exam answer. Historical vocabulary is optional prior knowledge.
    """
    prior_lex=()
    def __init__(self,rows):
        super().__init__(rows)
        self.observed=C.defaultdict(set);self.lex=C.defaultdict(list)
        self.slot=C.defaultdict(list);self.pos=C.defaultdict(set);self.pos_sources=C.defaultdict(set)
        self.categories=C.defaultdict(list);self.cat_frames=C.defaultdict(list)
        self.verb_roles=C.defaultdict(set);self.paradigm=C.defaultdict(list)
        self.grammar_pairs=[];self.df=C.Counter();self.source_count=0
        for q in rows:
            y=q['options'][q['label']];sid=q['source_id'];sk=q['skill']
            if sk in ('definition','cloze'):
                for t in q.get('study_pos',[]):
                    if t!='unspecified':self.pos[y].add(t);self.pos_sources[(y,t)].add(sid)
                self.lex[y].append((sid,q['query'],sk));self.df.update(base.content(q['query']));self.source_count+=1
            if sk=='verb_form':
                self.pos[q['group']].add('verb');self.pos[y].add('verb');self.pos_sources[(q['group'],'verb')].add(sid);self.pos_sources[(y,'verb')].add(sid)
                self.verb_roles[q['group']].add((q['group'],'base',sid));self.verb_roles[y].add((q['group'],q['role'],sid))
                self.paradigm[q['role']].append((sid,q['group'],y,rules.edit_signature(q['group'],y)))
        for row in self.prior_lex:
            # Only historical TRAIN rows, explicitly marked as prior knowledge.
            w=norm(row['word']);sid='prior:'+str(row['id'])
            self.lex[w].append((sid,row['gloss'],'prior_definition'));self.pos[w].add('noun');self.pos_sources[(w,'noun')].add(sid)
            self.categories[w].append((row['label'],sid));self.df.update(base.content(row['gloss']));self.source_count+=1
        # Independently learned classes of definition genus terms. The class
        # is only a possible sense; conflicting senses remain separate.
        for w,rr in self.lex.items():
            for sid,txt,sk in rr:
                if sk!='definition':continue
                ts=tokens(txt)
                # Explicit genus term: first content word after a/an/the.
                if ts and ts[0] in ('a','an','the'):
                    genus=next((t for t in ts[1:] if t not in base.STOP),None)
                    if genus and len({c for c,_ in self.categories.get(genus,[])})==1:
                        for c,ps in self.categories[genus]:self.categories[w].append((c,sid+'|'+ps))
        for q in rows:
            y=q['options'][q['label']];sid=q['source_id'];sk=q['skill']
            if sk=='cloze':
                text=q['query'].replace('[blank]',y)
                for f in self.frames(q['query']):
                    for pos in self.pos[y]:self.slot[f].append((sid,y,pos))
                    for cat,ps in self.categories[y]:self.cat_frames[f].append((sid,y,cat,ps))
            elif sk=='grammar':
                text=y;bad=q['options'][1-q['label']]
                self.grammar_pairs.append((sid,text,bad))
            else:continue
            ts=tokens(text)
            for n in (2,3,4,5):
                for i in range(len(ts)-n+1):self.observed[ts[i:i+n]].add(sid)
        # Learn role constraints from positive source sentences using known
        # verb paradigms; they are not hard-coded correct-answer templates.
        self.role_context=C.defaultdict(list)
        for q in rows:
            if q['skill'] not in ('grammar','cloze'):continue
            y=q['options'][q['label']];sid=q['source_id']
            text=y if q['skill']=='grammar' else q['query'].replace('[blank]',y)
            ts=rules.expanded_tokens(text)
            for i,w in enumerate(ts):
                if i==0:continue
                context=self.role_key(ts,i)
                rr=self.verb_roles.get(w,set());roles={r for _,r,_ in rr}
                if context and len(roles)==1:
                    self.role_context[context].append((sid,w,next(iter(roles))))

    def tag(self,w):return rules.pos_tag(w,self.pos)
    def frames(self,query):
        if query.count('[blank]')!=1:return []
        left,right=query.split('[blank]');l=tokens(left);r=tokens(right)
        a=l[-1] if l else '<BOS>';b=r[0] if r else '<EOS>'
        result=[('both',a,b),('typed_both',self.tag(a),self.tag(b))]
        if l:result.append(('left',a))
        if r:result.append(('right',b))
        if len(l)>1:result.append(('left2',self.tag(l[-2]),a))
        if len(r)>1:result.append(('right2',b,self.tag(r[1])))
        return list(dict.fromkeys(result))

    @staticmethod
    def role_key(ts,i):
        # Distinguish pronoun agreement from auxiliary context. Only immediately
        # adjacent known words are used; unknown structure remains unknown.
        prev=ts[i-1]
        if prev in rules.PRONOUN:return ('subject',rules.PRONOUN[prev])
        if prev in ('can','could','will','would','shall','should','must','may','might','do','does','did'):
            return ('aux',prev)
        if prev in ('am','is','are','was','were','have','has','had'):
            return ('aux',prev)
        return None

    @staticmethod
    def dominant(rows,minimum=2,ratio=.80):
        by=C.defaultdict(set);ids=C.defaultdict(set)
        for sid,word,value in rows:by[value].add(word);ids[value].add(sid)
        if not by:return None
        rank=sorted(by,key=lambda v:(-len(by[v]),str(v)));v=rank[0]
        total=sum(map(len,by.values()))
        if len(by[v])<minimum or len(by[v])/total<ratio or (len(rank)>1 and len(by[v])==len(by[rank[1]])):return None
        return v,sorted(ids[v]),len(by[v]),total

    def build(self,p):
        require('label' not in p and 'source_sentence' not in p,'exam key in decision')
        sk=p['skill'];sid=p['source_id'];opts=p['options'];e=super().build(p);e['relations']=[]
        if sk.startswith('recall_') or sk=='verb_application':return e
        def add(i,sign,kind,ids,detail):
            ids=sorted(set(ids));ids=[x for x in ids if x!=sid]
            if ids:e['facts'][i].append(dict(sign=sign,kind=kind,sources=ids,detail=detail))
        if sk in ('definition','cloze'):
            ctx=base.content(p['query']);query=norm(p['query'])
            for i,o in enumerate(opts):
                entries=[x for x in self.lex[o] if norm(x[1])!=query and (x[0]!=sid or (sk=='cloze' and x[2]=='definition'))]
                # Source-specific context witnesses: exact multi-token phrases
                # which cross the blank. Never derive them from the gold fill.
                if sk=='cloze' and p['query'].count('[blank]')==1:
                    left,right=p['query'].split('[blank]');l=tokens(left);r=tokens(right);ot=tokens(o)
                    hits=[]
                    for nl in range(min(2,len(l))+1):
                        for nr in range(min(2,len(r))+1):
                            if not nl+nr:continue
                            ph=(l[-nl:] if nl else ())+ot+r[:nr]
                            if not 2<=len(ph)<=5:continue
                            src=self.observed.get(ph,set())-{sid}
                            if src and (len(ph)>=3 or (len(src)>=2 and any(w not in base.STOP for w in ph if w not in ot))):hits.append((ph,src))
                    if hits:
                        length=max(len(ph) for ph,_ in hits);chosen=[(ph,src) for ph,src in hits if len(ph)==length]
                        add(i,'support','independent_phrase_witness',set().union(*(src for _,src in chosen)),[list(ph) for ph,_ in chosen])
                # Concept relation: informative shared terms from a studied
                # gloss, rather than literal word identity alone.
                rr=[]
                for source,txt,kind in entries:
                    common=ctx&base.content(txt)
                    score=sum(math.log((self.source_count+1)/(self.df[w]+1)) for w in common)
                    if common:rr.append((score,source,txt,kind,common))
                if rr:
                    rr.sort(key=lambda t:(-t[0],t[1],t[2]));best=rr[0]
                    if best[0]>0:e['refs'][i]=best[2]
                    if len(best[4])>=2 or (len(best[4])==1 and best[0]>=math.log(20) and best[3] in ('definition','prior_definition')):
                        add(i,'support','independent_gloss_concept',[best[1]],sorted(best[4]))
            if sk=='cloze':
                # Category/role observations are shared typed relation paths,
                # not a score offset. Multiple possible senses are retained.
                for f in self.frames(p['query']):
                    for relation,index,values in [('slot_pos',self.slot,lambda o:[(v,src) for v in self.pos[o] for src in sorted(self.pos_sources[(o,v)])]),('slot_concept',self.cat_frames,lambda o:self.categories[o])]:
                        rr=index[f];obs=[(row[0],row[1],row[2]) for row in rr if row[0]!=sid]
                        dom=self.dominant(obs,3 if f[0] in ('left','right') else 2,.85)
                        if not dom:continue
                        value,ids,count,total=dom
                        # Candidate membership is independent of the context
                        # constraint. Keep every observed role, not just the
                        # candidates that already satisfy it. Skip common,
                        # non-discriminating context features.
                        bindings=[[(v,src) for v,src in values(o) if src and src!=sid] for o in opts]
                        matches=[any(v==value for v,_ in rr) for rr in bindings]
                        if not any(matches) or all(matches):continue
                        e['relations'].append(dict(kind=relation,required=value,frame=f,context_sources=ids,bindings=bindings,witnesses=count,population=total))
        elif sk=='verb_form':
            stem=p['group'];role=p['query'][len(stem):].strip().replace(' ','_')
            # Broader *observed* suffix rule if it applies to the actual
            # orthographic class. Never extrapolate opaque irregular edits.
            def compatible(w,edit):
                if edit is None:return False
                drop,add=edit;shape=rules.shape(w)
                if add in ('ies','ied'):return shape=='consonant_y' and drop==1
                if add=='es':return shape=='sibilant_or_o' and drop==0
                if add=='s':return drop==0 and shape not in ('consonant_y','sibilant_or_o')
                if add=='d':return shape=='final_e' and drop==0
                if add=='ing' and drop==1:return shape=='final_e'
                if add in ('ed','ing') and drop==0:return shape not in ('final_e','consonant_y','cvc') if add=='ed' else shape not in ('final_e','cvc')
                if add.startswith('<last>'):return shape=='cvc' and drop==0
                return False
            available=[(src,w,ed) for src,w,_,ed in self.paradigm[role] if src!=sid and w!=stem]
            # Include irregular and competing transformations in the denominator.
            # Never inflate confidence by dropping inconvenient witnesses.
            edits={ed for _,w,ed in available if compatible(w,ed) and compatible(stem,ed)}
            eligible=[]
            for edit in edits:
                obs=[(src,w,ed) for src,w,ed in available if compatible(w,edit)]
                dom=self.dominant(obs,3,.85)
                if dom and dom[0]==edit:eligible.append(dom)
            if len(eligible)==1:
                ed,ids,count,total=eligible[0];pred=rules.apply_edit(stem,ed)
                for i,o in enumerate(opts):
                    if o==pred:add(i,'support','cross_class_attested_suffix',ids,dict(role=role,edit=ed,witnesses=count,population=total))
        elif sk.startswith('grammar'):
            # Compare actual competing sentences, not similarity to the
            # phrase "a correct sentence". Role constraints use independent
            # study paradigms and at least two distinct observed verbs.
            features=[]
            for o in opts:
                ts=rules.expanded_tokens(o);hits={}
                for j,w in enumerate(ts):
                    if j==0:continue
                    k=self.role_key(ts,j)
                    if not k:continue
                    rr=[r for r in self.role_context[k] if r[0]!=sid and r[1]!=w];dom=self.dominant(rr,2,.85)
                    if not dom:continue
                    need,ids,count,total=dom;forms=[(lemma,r,src) for lemma,r,src in self.verb_roles.get(w,set()) if src!=sid]
                    if not forms:continue
                    roles={r for _,r,_ in forms};lemmas={lemma for lemma,_,_ in forms}
                    if len(lemmas)!=1:continue
                    sign='support' if need in roles else 'contradict'
                    key=(k,tuple(lemmas),need)
                    hits[key]=(sign,ids+[src for _,_,src in forms],dict(context=k,required=need,observed=sorted(roles),witnesses=count,population=total))
                features.append(hits)
            for key in set().union(*(set(f) for f in features)):
                # Only a paired contrast with both positive and negative
                # witnesses can adjudicate a role. No negative from absence.
                signs={f[key][0] for f in features if key in f}
                if signs!={'support','contradict'}:continue
                for i,f in enumerate(features):
                    if key in f:
                        sign,ids,detail=f[key];add(i,sign,'attested_role_contrast',ids,detail)
        return e

def graph(p,e):
    """Compile independent evidence into typed relation paths. Every path has
    source IDs, polarity and candidate binding. No graph from the exam key.
    Distinct candidates cannot inherit one another's evidence. 16-node bound.
    """
    n=len(p['options']);require(2<=n<=5,'candidate bound')
    syms=list('ABCDEFGHIJKLMNOP');random.Random(SEED+base.key(p['id'])).shuffle(syms)
    cs=syms[:n];root,pos,neg=syms[n:n+3];spare=iter(syms[n+3:]);edges={(root,x) for x in [*cs,pos,neg]};meaning={**dict(zip(cs,p['options'])),root:'candidate_set',pos:'supported',neg:'contradicted'};count=0
    if 'form_roles' in e:
        role=e['context_role'];roles={r:next(spare) for r in base.ROLES}
        if role not in roles or not any(any(rr.values()) for rr in e['form_roles']):return None
        for r,node in roles.items():meaning[node]={'grammatical_role':r}
        # Each candidate binds to every independently studied paradigm role.
        # A separate public context cue binds the required role to the goal.
        # The candidate is NOT preclassified as supported by Python.
        for i,rr in enumerate(e['form_roles']):
            for r,ids in rr.items():
                if ids:edges.add((cs[i],roles[r]));meaning[roles[r]].setdefault('facts',[]).append({'candidate':cs[i],'sources':ids})
        edges.add((roles[role],pos));meaning[pos]={'goal':'contextual_role','cue':p['query'],'role':role}
        return dict(edges=tuple(sorted(edges)),candidates=cs,goals=[pos,neg],meaning=meaning)
    # Reserve enough nodes for the existing polarity evidence so no prior
    # evidence is dropped. Use remaining nodes for explicit shared role paths.
    remaining=list(spare)
    groups=[(i,sign,goal,[f for f in rr if f['sign']==sign]) for i,rr in enumerate(e['facts']) for sign,goal in [('support',pos),('contradict',neg)]]
    groups=[x for x in groups if x[3]]
    require(len(groups)<=len(remaining),'polarity evidence exceeds graph capacity')
    added=[];omitted=0
    for rel in e.get('relations',[]):
        values=sorted({v for rr in rel['bindings'] for v,_ in rr},key=str)
        if rel['required'] not in values:continue
        if len(remaining)-len(groups)<len(values):omitted+=1;continue
        require(bool(rel['context_sources']),'unprovenanced context rule')
        mapping={v:remaining.pop(0) for v in values}
        for v,node in mapping.items():
            meaning[node]={'kind':rel['kind'],'value':v,'frame':rel['frame'],'bindings':[],'context_sources':rel['context_sources'] if v==rel['required'] else []}
            if v==rel['required']:edges.add((node,pos))
        for i,rr in enumerate(rel['bindings']):
            for v,src in rr:
                edges.add((cs[i],mapping[v]));meaning[mapping[v]]['bindings'].append(dict(candidate=cs[i],source=src))
        count+=1;added.append(rel)
    for i,sign,goal,ff in groups:
        require(all(f['sources'] for f in ff),'unprovenanced evidence')
        node=remaining.pop(0);meaning[node]=ff;edges.update(((cs[i],node),(node,goal)));count+=1
    if not count:return None
    return dict(edges=tuple(sorted(edges)),candidates=cs,goals=[pos,neg],meaning=meaning,typed_relations=len(added),omitted_typed_relations=omitted)




def select(pairs):
    """Live HLR decision: require known, discriminating support. Never turn
    unknown into negation. Contradiction blocks that candidate. No fixed bias.
    """
    if not pairs:return None,'NO_EVIDENCE'
    if any(a not in (2,16) or b not in (2,16) for a,b in pairs):return None,'HLR_UNCERTAIN'
    allowed=[i for i,(a,b) in enumerate(pairs) if a==2 and b==16]
    if len(allowed)==1:return allowed[0],'HLR_VERIFIED'
    if not allowed and any(b==2 for a,b in pairs):return None,'HLR_CONFLICT'
    return None,'HLR_NON_UNIQUE'


def parse_graphs(lang,parser,graphs,d):
    """DR2 parser processes a *controlled serialization* of typed relations.
    It does not pretend to parse free A1 sentences. The decoded graph is
    used if it matches the independently witnessed source graph; otherwise
    an explicit source-graph recovery is recorded before live HLR inference.
    """
    utterances=[];meta=[];out={};count=0
    for qid,g in graphs.items():
        roster=lang.names(random.Random(SEED+base.key(qid)),'exam');names=dict(zip(lang.SYMBOLS,roster));begin=len(utterances)
        for i,(u,v) in enumerate(g['edges']):
            # Both orientations, using supported original controlled syntax.
            t=f'{names[u]} connects {names[v]}.' if i%2==0 else f'{names[v]} is connected by {names[u]}.'
            utterances.append(lang.Utterance(t,roster))
        meta.append((qid,roster,begin,len(utterances),g));count+=len(g['edges'])
    preds=lang.predict(parser,utterances,d,.8) if utterances else []
    require(len(preds)==len(utterances),'parser output count')
    for qid,roster,b,z,g in meta:
        edges=[];ok=True
        for q,(label,confidence) in zip(utterances[b:z],preds[b:z]):
            _,ms=lang.tokens(q.text,roster);edge=dr.cr1.edge_for(ms,label) if len(ms)==2 else None
            if edge is None:ok=False;break
            edges.append(edge)
        ok=ok and tuple(sorted(edges))==g['edges']
        out[qid]=dict(edges=tuple(sorted(edges)) if ok else None,parser_ok=ok,clauses=z-b)
    return out,count


def evidence(lang,parser,m,models,rows,memory,d,bs,solve=None,parse=None):
    """Actual parser then HLR/Frontier/Controller. Graph facts only from study.
    Negative control runs over the same hypotheses without neural predictions.
    """
    solve=solve or dr.cr1.neural_solve;parse=parse or parse_graphs
    out={};graphs={};calls=0
    for q in rows:
        p=public(q);e=memory.build(p);g=graph(p,e)
        out[q['id']]=dict(refs=e['refs'],bias=[0.]*len(p['options']),graph=g,winner=None,state='NO_EVIDENCE',parser_ok=None,pairs=[],disabled_winner=None,route='semantic_only')
        if g:graphs[q['id']]=g
    # Architectural invariant: parser is an optional representation aid,
    # never an HLR veto. Catch only failures at the parser boundary; do not
    # suppress exceptions from the HLR solver or the evidence compiler.
    decoded={};clauses=0;parser_error=None
    if graphs:
        try:
            decoded,clauses=parse(lang,parser,graphs,d)
            if not isinstance(decoded,dict) or not isinstance(clauses,int) or clauses<0:
                raise ValueError('invalid parser batch result')
        except Exception as exc:
            parser_error=f'{type(exc).__name__}: {exc}'
            decoded={};clauses=0
    jobs=[];meta=[]
    for qid,g in graphs.items():
        rec=out[qid];x=decoded.get(qid);err=parser_error
        if err is None:
            if not isinstance(x,dict):err='missing or malformed parser output'
            elif x.get('parser_ok') is not True:err='parser rejected or uncertain'
            elif x.get('edges')!=g['edges']:err='parser graph differs from independent source graph'
        rec['parser_ok']=err is None;rec['parser_error']=err
        if err is not None:
            # Source graph already consists of explicit typed, provenance-backed
            # facts. Recover the transport, not the exam answer. HLR still
            # receives competing candidates and can abstain.
            rec['transport_recovery']='INDEPENDENT_SOURCE_GRAPH';ed=g['edges']
        else:
            rec['transport_recovery']=None;ed=x['edges']
        n=len(g['candidates']);size=len({v for e in ed for v in e});begin=len(jobs)
        for c in g['candidates']:
            for goal in g['goals']:jobs.append(m.r.r7.Input(qid,ed,c,goal,'epistemic',size,'base'))
        meta.append((qid,begin,n))
    # Bound neural graph batches; avoid a giant all-curriculum cache.
    pred=[]
    for i in range(0,len(jobs),64):pred.extend(solve(m,models,jobs[i:i+64],d,bs))
    require(len(pred)==len(jobs),'HLR output count');calls=len(jobs)
    for qid,begin,n in meta:
        pp=[tuple(pred[begin+2*i:begin+2*i+2]) for i in range(n)];winner,state=select(pp);disabled,_=select([(-1,-1)]*n)
        out[qid].update(pairs=pp,winner=winner,state=state,disabled_winner=disabled,route=('source_recovery+HLR+Frontier+Controller' if out[qid].get('transport_recovery') else 'parser+HLR+Frontier+Controller') if winner is not None else 'semantic_after_HLR')
    return out,dict(hlr_queries=calls,parser_clauses=clauses,graphs=len(graphs),parser_failures=sum(x['parser_ok'] is False for x in out.values()),transport_recoveries=sum(bool(x.get('transport_recovery')) for x in out.values()),no_evidence=sum(x['graph'] is None for x in out.values()))


def contextual_tokens(model,r1,texts,d,torch,mem):
    """Access actual token representations before the old global pooling.
    Uses the existing context layer and gradients; no new module or head.
    """
    ts=base.br3.pack(r1,texts,d,mem);out=[]
    h=model.context.register_forward_hook(lambda m,i,o:out.append(o))
    try:model(*ts[:3])
    finally:h.remove()
    require(len(out)==1,'native contextual layer unavailable')
    z=out[0];mask=ts[0][:,:z.shape[1]].ne(0)
    return z,mask


def contextual_slot(model,r1,queries,candidates,d,torch,mem):
    """Contrast the representation of a masked slot with lexical candidates.
    Each query has the same number of candidate choices. No target label in
    the encoder input. Phrases are pooled over their contextual tokens.
    """
    F=torch.nn.functional;marker='zzslotzz';texts=[];indices=[]
    n=len(candidates[0]);require(all(len(o)==n for o in candidates),'candidate width')
    for query,opts in zip(queries,candidates):
        text=query.replace('[blank]',marker)
        tt=r1.tokenize(text);require(tt.count(marker)==1,'slot marker')
        indices.append(tt.index(marker));texts.append(text);texts.extend(opts)
    z,mask=contextual_tokens(model,r1,texts,d,torch,mem)
    z=z.reshape(len(queries),n+1,z.shape[1],z.shape[2]);mask=mask.reshape(len(queries),n+1,mask.shape[1]);idx=torch.arange(len(queries),device=d);ix=torch.tensor(indices,device=d)
    q=F.normalize(z[idx,0,ix],dim=-1)
    v=(z[:,1:]*mask[:,1:,:,None]).sum(2)/mask[:,1:].sum(2,keepdim=True).clamp_min(1);v=F.normalize(v,dim=-1)
    return 8*(q[:,None]*v).sum(-1)


def semantic(model,r1,rows,ev,d,torch,mem):
    rr=[]
    for q in rows:
        if q['skill']=='recall_gloss':rr.append(dict(q,skill='definition'))
        elif q['skill'] in ('recall_rule','verb_application'):rr.append(dict(q,skill='definition'))
        elif q['skill']=='recall_form':rr.append(dict(q,skill='verb_form'))
        else:rr.append(q)
    orig=base.score(model,r1,rr,ev,d,torch,mem)[0]
    sk=rows[0]['skill']
    if sk=='cloze':
        # Use the actual missing word's position instead of only a global
        # semantic vector. Keep old score as complementary lexical evidence.
        return .5*orig+contextual_slot(model,r1,[q['query'] for q in rows],[q['options'] for q in rows],d,torch,mem)
    if sk in ('verb_form','recall_form'):
        return .5*orig+contextual_slot(model,r1,[q['query']+' [blank]' for q in rows],[q['options'] for q in rows],d,torch,mem)
    if sk=='verb_application':
        return .5*orig+contextual_slot(model,r1,[q['query'] for q in rows],[q['options'] for q in rows],d,torch,mem)
    if sk.startswith('grammar'):
        # Contrast disputed spans using contextual representations. Identical
        # surrounding text has no vote. For insertion/deletion or complex
        # contrasts, retain the native source-pair scorer instead of guessing.
        idx=[];queries=[];opts=[]
        for i,q in enumerate(rows):
            if len(q['options'])!=2:continue
            a,b=map(tokens,q['options']);diff=[x for x in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if x[0]!='equal']
            if len(diff)!=1:continue
            _,l,r,j,k=diff[0]
            if not (0<r-l<=3 and 0<k-j<=3):continue
            query=' '.join((*a[:l],'[blank]',*a[r:]));choices=[' '.join(a[l:r]),' '.join(b[j:k])]
            if not all(choices) or len(r1.tokenize(query.replace('[blank]','zzslotzz')))>r1.TOKENS:continue
            idx.append(i);queries.append(query);opts.append(choices)
        if idx:
            z=contextual_slot(model,r1,queries,opts,d,torch,mem);res=orig.clone();res[idx]=.5*orig[idx]+z;return res
    return orig

def evaluate(model,r1,rows,ev,d,torch,mem):
    model.eval();details=[]
    with torch.no_grad():
        for chunk in base.batches(rows,16):
            ss=semantic(model,r1,chunk,ev,d,torch,mem).cpu().tolist()
            for q,v in zip(chunk,ss):
                e=ev[q['id']];order=sorted(range(len(v)),key=lambda i:-v[i]);proposal=order[0] if v[order[0]]-v[order[1]]>1e-7 else None
                p=e['winner'] if e['winner'] is not None else None if e['state'] in ('HLR_CONFLICT',) else proposal
                constrained=False
                if e['winner'] is None and e['state']=='HLR_NON_UNIQUE':
                    supported=[i for i in order if e['pairs'][i]==(2,16)]
                    allowed=supported or [i for i in order if e['pairs'][i][1]==16]
                    if allowed:
                        constrained=len(allowed)<len(order)
                        p=allowed[0] if len(allowed)==1 or v[allowed[0]]-v[allowed[1]]>1e-7 else None
                details.append(dict(id=q['id'],skill=q['skill'],expected=q['label'],predicted=p,correct=p==q['label'],semantic=proposal,hlr=e['winner'],hlr_constrained=constrained,state=e['state'],route=e['route'],parser_error=e.get('parser_error'),transport_recovery=e.get('transport_recovery')))
    return dict(total=len(details),correct=sum(x['correct'] for x in details),semantic_correct=sum(x['semantic']==x['expected'] for x in details),hlr_decisive=sum(x['hlr'] is not None for x in details),hlr_constrained=sum(x['hlr_constrained'] for x in details),hlr_recovered=sum(x['hlr'] is not None and x['correct'] and x['semantic']!=x['expected'] for x in details),hlr_wrong=sum(x['hlr'] is not None and not x['correct'] for x in details),abstentions=sum(x['predicted'] is None for x in details),states=dict(C.Counter(x['state'] for x in details)),details=details)


def acc(x):return x['correct']/x['total'] if x['total'] else 0.
def compact(x):return {k:v for k,v in x.items() if k!='details'}
def safe_history(basevals,values,sets):return base.br3.safe_history(base.br3.history_compare(sets,basevals,values))


def run(a,report):
    import torch
    import nexus011 as lang
    import nexus012r6 as m
    import nexus014a as academy
    from nexus.learning import setup,device_for
    from nexus.checkpoint import save
    d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1;F=torch.nn.functional
    prev=read(a.previous/'summary.json');require(prev['stage']=='NEXUS-014DR2' and prev['global_promotion'] and all(prev['gates'].values()) and prev['protected_unchanged'],'DR2 promoted parent required')
    cp=a.previous/'selected.pt';require(dr.sha(cp)==prev['candidate_sha256'],'DR2 selected hash mismatch')
    protected={**prev['protected_after'],str(cp):prev['candidate_sha256'],**{str(a.baseline/n):h for n,h in base.audit.EXPECTED.items()}}
    require(all(Path(p).is_file() and dr.sha(Path(p))==h for p,h in protected.items()),'protected hash mismatch');report['protected_before']=protected
    old_train,old_dev,old_exam=dr.c.old_rows(lang)
    parser=dr.load_candidate(cp,d);parser_digest=dr.c.snapshot(parser)
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    # Exact live DR2 regression before any Academy update, using same suite.
    control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24)
    report['dr2_regression']=dict(lessons=controlled,documents={k:v for k,v in doc.items() if k!='records'})
    require(all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact'],'DR2 live regression not reproduced')
    print('DR2 REGRESSION PASS',sum(v['correct'] for v in controlled.values()),doc['hybrid_exact'],flush=True)
    r1src=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);r2src=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report)
    f=r1src.obj('curriculum.json');natural=r2src.obj('curriculum.json');mem=r2src.obj('anchor_labels.json')['words']
    teacher=academy.cart.encode_model(r2src.checkpoint('direct_candidate.pt')['state'],d);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher);model.requires_grad_(True)
    protected.update(r1src.inputs);protected.update(r2src.inputs)
    report['parent']=dict(parser_sha256=dr.sha(cp),semantic_parent='validated 013DAR2 direct_candidate.pt',new_parameters=0)
    history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
    history['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    hist_protected={norm(r['gloss']) for sp in ('dev','exam') for rows,_ in history[sp].values() for r in rows}
    records=read(a.baseline/'teaching_records.json');data,skip,inv=rules.curriculum(records,lambda t:0<len(r1.tokenize(t))<=r1.TOKENS,hist_protected)
    # Exclude exact held-out text from historical support; previous curriculum
    # train senses remain legitimate prior knowledge, but report overlap.
    held_text={norm(t) for l in LESSONS for sp in base.SPLITS[1:] for q in data[l][sp] for t in ([q['query'],q['source_sentence']] if q['skill']=='cloze' else q['options'] if q['skill'].startswith('grammar') else [q['query']])}
    prior=[]
    for r in f['wordnet']['train']+natural['train']:
        if r.get('word') and r['word']!='unseen name' and r.get('gloss') and norm(r['gloss']) not in held_text|hist_protected and len(r1.tokenize(r['gloss']))<=r1.TOKENS:prior.append(r)
    StudyMemory.prior_lex=tuple(prior)
    prior_words={norm(r['word']) for r in prior}
    report['prior_knowledge']=dict(train_senses=len(prior),transfer_option_overlap=sum(any(o in prior_words for o in q['options']) for l in LESSONS for q in data[l]['transfer']),note='Historical training senses only; transfer is new to Academy, not necessarily new to prior knowledge.')
    # Exact BR1 study/exam separation reused for comparability. Recall is not
    # included in independent exam scores or used for full A1 promotion.
    recall=study_questions(data);application=application_questions(data);report['verb_application_counts']={k:len(v) for k,v in application.items()};report['inventory']=inv;report['exclusions']=skip;report['curriculum']={l:{**{s:len(q) for s,q in ss.items()},'recall':len(recall[l])} for l,ss in data.items()}
    write(a.run/'curriculum_local.json',data);write(a.run/'verb_application_local.json',application);print('CURRICULUM',report['curriculum'],flush=True)
    exam_ids=[q['id'] for l in LESSONS for sp in ('exam','transfer') for q in data[l][sp]]
    report['independent_exam_ids_sha256']=hashlib.sha256(json.dumps(exam_ids,ensure_ascii=False).encode()).hexdigest()
    report['independent_exam_count']=len(exam_ids)
    held={norm(t) for l in LESSONS for sp in base.SPLITS[1:] for q in data[l][sp] for t in ([q['query'],q['source_sentence']] if q['skill']=='cloze' else q['options'] if q['skill'].startswith('grammar') else [])}
    replay={k:([r for r in rows if norm(r['gloss']) not in held|hist_protected],mm) for k,(rows,mm) in history['train'].items()};require(all(rr for rr,mm in replay.values()),'history replay empty')
    devbase=base.br3.history_eval(teacher,r1,history['dev'],d);exbase=base.br3.history_eval(teacher,r1,history['exam'],d)
    rng=random.Random(SEED);study=[];mastered=[];floors={};updates=0;report['lessons']=[];all_ev={};params=list(model.parameters())
    def infer(rows,sm):return evidence(lang,parser,m,models,rows,sm,d,a.eval_batch)
    def assess(rows,ev,model_=None):return evaluate(model if model_ is None else model_,r1,rows,ev,d,torch,mem)
    def save_progress(lesson,rec,selected):
        # The complete study memory is saved locally, not shipped in report.
        require(all(dr.sha(Path(p))==h for p,h in protected.items()),'protected state changed')
        path=a.run/f'lesson_{lesson}.pt';mp=a.run/f'lesson_{lesson}_memory.json';write(mp,study)
        save(path,dict(model=base.br3.snapshot(model),parser_parent_sha256=dr.sha(cp),memory_sha256=dr.sha(mp),completed=list(mastered),lesson=lesson,validation_selected_round=selected,full_exam_pass=False))
        rec['checkpoint']=dict(path=str(path),sha256=dr.sha(path),memory=str(mp),memory_sha256=dr.sha(mp));write(a.run/'progress.json',report['lessons'])
    for li,l in enumerate(LESSONS):
        ss=data[l];rec=dict(lesson=l,rounds=[],status='NOT_MASTERED');report['lessons'].append(rec)
        if not all(ss[s] for s in ('train','dev','exam')):rec['reason']='insufficient source questions';continue
        # First measure without current lessons; then teach (persistent facts).
        before_ev,before_calls=infer(ss['dev']+recall[l],StudyMemory(study));rec['before_study']=compact(assess(ss['dev'],before_ev));rec['before_recall']=compact(assess(recall[l],before_ev));rec['before_calls']=before_calls
        study+=ss['train'];sm=StudyMemory(study);active=[*floors,l];devrows=[q for k in active for q in data[k]['dev']]
        ev,calls=infer(ss['train']+devrows+recall[l],sm);rec['calls']=calls;all_ev.update(ev);print('EVIDENCE',l,calls,flush=True)
        rec['after_study']=compact(assess(ss['dev'],ev));rec['after_recall']=compact(assess(recall[l],ev))
        if l=='verb_forms':
            ae,ac=infer(application['dev'],sm);rec['application_dev']=compact(assess(application['dev'],ae));rec['application_calls']=ac
        start=base.br3.snapshot(model);best=start;best_acc=-1.;best_round=None;lr=a.lr;streak=0;stale=0;opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False)
        for epoch in range(a.rounds+1):
            vals={k:assess(data[k]['dev'],ev) for k in active};ret=base.br3.history_compare(history['dev'],devbase,base.br3.history_eval(model,r1,history['dev'],d));safe=base.br3.safe_history(ret) and all(acc(vals[k])+1e-9>=floors[k] for k in floors)
            val=acc(vals[l]);ok=safe and val>=a.mastery;streak=streak+1 if ok else 0
            improved=safe and val>best_acc+1e-9
            if improved:best=base.br3.snapshot(model);best_acc=val;best_round=epoch;stale=0
            elif epoch:stale+=1
            rec['rounds'].append(dict(round=epoch,lr=lr,updates=updates,system={k:compact(v) for k,v in vals.items()},retention=ret,safe=safe,streak=streak))
            print('LESSON',l,'ROUND',epoch,'SYSTEM',vals[l]['correct'],'/',vals[l]['total'],'HLR',vals[l]['hlr_decisive'],'RETENTION',safe,'LR',lr,flush=True)
            # If memory already supports mastery, no needless brute force.
            if streak>=2 or epoch==a.rounds or stale>=a.patience:break
            if ok and epoch==0:
                # Already mastered with current study memory. The independent
                # live recheck below supplies the second observation.
                break
            if not safe:
                model.load_state_dict(best if best_round is not None else start);lr=max(a.lr/64,lr*.5);opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False)
            tr=assess(ss['train'],ev);bad={x['id'] for x in tr['details'] if not x['correct'] or (x['hlr'] is not None and x['correct'] and x['semantic']!=x['expected'])};wrong=[q for q in ss['train'] if q['id'] in bad]
            good=[q for q in ss['train'] if q['id'] not in bad]
            if not wrong:
                rec['rounds'][-1]['stop']='no remaining study errors';break
            # New study explanations and verified recoveries, replay and bounded
            # trust step. Do not optimize HLR's discrete output as if differentiable.
            pool=wrong+rng.sample(good,min(len(good),max(1,len(wrong)//3)));groups=base.batches(pool,a.batch,rng)
            groups.sort(key=lambda rr:-sum(q['id'] in bad for q in rr)/len(rr))
            # Bounded trust steps, prioritizing independent source examples.
            # The next round evaluates generalization before more updates.
            groups=groups[:a.updates_per_round]
            for chunk in groups:
                model.train();opt.zero_grad(set_to_none=True);logits=semantic(model,r1,chunk,ev,d,torch,mem);y=torch.tensor([q['label'] for q in chunk],device=d)
                # Source teacher labels are legitimate study supervision. HLR
                # verified corrections are emphasized; incorrect HLR proposals
                # never overwrite source labels.
                weight=torch.tensor([1.5 if ev[q['id']]['winner']==q['label'] else 1. for q in chunk],device=d)
                loss=(F.cross_entropy(logits,y,reduction='none')*weight).mean()
                k=list(replay)[updates%len(replay)];rr,mm=replay[k];rt=r1.tensorize(rng.sample(rr,min(3*len(chunk),len(rr))),d,mm)
                with torch.no_grad():tl,tv=base.br3.vectors(teacher,rt)
                ml,mv=base.br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
                prior=[q for q in study[:-len(ss['train'])] if q['id'] in all_ev]
                if prior:
                    sample=rng.sample(prior,min(len(chunk),len(prior)))
                    for sub in base.batches(sample,a.batch):
                        pz=semantic(model,r1,sub,all_ev,d,torch,mem);py=torch.tensor([q['label'] for q in sub],device=d)
                        loss=loss+.5*len(sub)/len(sample)*F.cross_entropy(pz,py)
                require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
            rec['rounds'][-1]['study_examples']=sum(map(len,groups))
        model.load_state_dict(best if best_round is not None else start)
        # Revalidate chosen candidate live, including all prior mastered skills.
        re_ev,re_calls=infer(devrows,sm);final={k:assess(data[k]['dev'],re_ev) for k in active};hist_ok=safe_history(devbase,base.br3.history_eval(model,r1,history['dev'],d),history['dev']);safe=hist_ok and all(acc(final[k])+1e-9>=floors[k] for k in floors)
        if not safe:
            model.load_state_dict(start);final={k:assess(data[k]['dev'],re_ev) for k in active};best_round=None
            safe=safe_history(devbase,base.br3.history_eval(model,r1,history['dev'],d),history['dev']) and all(acc(final[k])+1e-9>=floors[k] for k in floors)
        # Recheck prior mastery even after new memory ingestion. If conflicts
        # from a new lesson hurt prior mastery, roll back that lesson's memory too.
        if not safe:
            study=study[:-len(ss['train'])];model.load_state_dict(start);rec['status']='ROLLED_BACK_NEW_MEMORY_CONFLICT';rec['selected_round']=None;print('ROLLBACK',l,flush=True);continue
        rec['selected_round']=best_round;rec['selected_dev']=compact(final[l]);rec['recheck_calls']=re_calls
        rec['mastered']=acc(final[l])>=a.mastery
        if rec['mastered']:mastered.append(l);rec['status']='MASTERED';floors[l]=a.mastery
        else:
            rec['status']='STUDIED_NOT_MASTERED'
            floors[l]=acc(final[l])
        save_progress(l,rec,best_round);print('LESSON END',l,rec['status'],flush=True)
    # No final global rollback. Independent exam only after selection; no
    # answers enter the graph builder. Recall is reported separately.
    sm=StudyMemory(study);exam=[q for l in LESSONS for sp in ('exam','transfer') for q in data[l][sp]];rc=[q for l in LESSONS for q in recall[l]];ev,ec=infer(exam,sm);rv,rcalls=infer(rc,sm);report['exam_calls']=ec;report['recall_calls']=rcalls
    report['exam']={l:{sp:assess(data[l][sp],ev) for sp in ('exam','transfer') if data[l][sp]} for l in LESSONS};report['recall']={l:assess(recall[l],rv) for l in LESSONS}
    ae,ac=infer(application['exam'],sm);report['verb_application_exam']=assess(application['exam'],ae);report['verb_application_calls']=ac
    empty_ev,empty_calls=infer(exam,StudyMemory([]));report['exam_baseline_without_study']={l:{sp:compact(assess(data[l][sp],empty_ev,teacher)) for sp in ('exam','transfer') if data[l][sp]} for l in LESSONS}
    report['exam_baseline_same_memory']={l:{sp:compact(assess(data[l][sp],ev,teacher)) for sp in ('exam','transfer') if data[l][sp]} for l in LESSONS}
    report['evidence_kinds']=dict(C.Counter(f['kind'] for e in ev.values() if e['graph'] for value in e['graph']['meaning'].values() if isinstance(value,list) for f in value if isinstance(f,dict) and 'kind' in f))
    report['typed_exam_graphs']=sum(bool(e['graph'] and e['graph'].get('typed_relations')) for e in ev.values())
    report['exam_totals']=dict(total=sum(v['total'] for ss in report['exam'].values() for v in ss.values()),correct=sum(v['correct'] for ss in report['exam'].values() for v in ss.values()),decisive=sum(v['hlr_decisive'] for ss in report['exam'].values() for v in ss.values()),hlr_recovered=sum(v['hlr_recovered'] for ss in report['exam'].values() for v in ss.values()),hlr_wrong=sum(v['hlr_wrong'] for ss in report['exam'].values() for v in ss.values()))
    print('INDEPENDENT EXAM TOTAL',report['exam_totals'],'EVIDENCE',ec,flush=True)
    report['exam_evidence']={qid:{k:v for k,v in e.items() if k!='refs'} for qid,e in ev.items()};report['retention']=base.br3.history_compare(history['exam'],exbase,base.br3.history_eval(model,r1,history['exam'],d));report['updates_attempted']=updates;report['semantic_weights_changed']=any(not torch.equal(v,teacher.state_dict()[k]) for k,v in model.state_dict().items());report['completed']=mastered
    report['parser_unchanged']=all(torch.equal(v,parser.state_dict()[k].cpu()) for k,v in parser_digest.items());require(report['parser_unchanged'],'DR2 parser changed')
    report['gates']=dict(all_lessons=set(mastered)==set(LESSONS),independent_exam=all('exam' in report['exam'][l] and acc(report['exam'][l]['exam'])>=a.mastery for l in LESSONS),transfer=all(acc(s['transfer'])>=a.mastery for s in report['exam'].values() if 'transfer' in s) and any('transfer' in s for s in report['exam'].values()),verb_application=acc(report['verb_application_exam'])>=a.mastery,hlr_independent_exam=any(v['hlr_decisive']>0 for ss in report['exam'].values() for v in ss.values()),retention=base.br3.safe_history(report['retention']),dr2_regression=True,integrity=all(dr.sha(Path(p))==h for p,h in protected.items()))
    report['status']='INTERNAL_A1_PASS' if all(report['gates'].values()) else 'STUDIED_PARTIAL'
    if all(report['gates'].values()):
        mp=a.run/'selected_memory.json';write(mp,study);save(a.run/'selected.pt',dict(model=base.br3.snapshot(model),parser_parent_sha256=dr.sha(cp),memory_sha256=dr.sha(mp),completed=mastered,full_exam_pass=True));report['selected_sha256']=dr.sha(a.run/'selected.pt')
    for l,ss in report['exam'].items():
        for sp,v in ss.items():print('EXAM',l,sp,v['correct'],'/',v['total'],'HLR',v['hlr_decisive'],flush=True)
    print('VERB APPLICATION',report['verb_application_exam']['correct'],'/',report['verb_application_exam']['total'],flush=True)
    print('GATES',report['gates'],flush=True)


def self_test():
    checks={}
    def ck(n,x):checks[n]=bool(x);require(x,'self-test '+n)
    def q(id,skill,query,opts,label,group,**extra):return dict(id=id,source_id=id,lesson='verb_forms' if 'form' in skill else 'vocabulary',skill=skill,query=query,options=opts,label=label,group=group,split='train',**extra)
    rows=[q('a','definition','a small animal',['cat','car'],0,'cat',study_pos=['noun']),q('b','definition','a vehicle with wheels',['cat','car'],1,'car',study_pos=['noun']),q('c','verb_form','walk third person',['walk','walks'],1,'walk',role='third_person'),q('d','verb_form','talk third person',['talk','talks'],1,'talk',role='third_person'),q('e','verb_form','help third person',['help','helps'],1,'help',role='third_person')]
    sm=StudyMemory(rows);empty=StudyMemory([])
    rq=q('r','recall_gloss','cat',['a vehicle with wheels','a small animal'],1,'cat');rq['split']='recall'
    ck('no_fact_before_study',graph(public(rq),empty.build(public(rq))) is None)
    g=graph(public(rq),sm.build(public(rq)));ck('explicit_study_fact',g is not None)
    alt=dict(rq,label=0);ck('key_independence',g==graph(public(alt),sm.build(public(alt))))
    ck('unique_support',select([(16,16),(2,16)])[0]==1);ck('unknown_no_vote',select([(16,16),(-1,16)])[0] is None);ck('conflict_no_vote',select([(2,2),(16,16)])[0] is None);ck('multiple_support_no_vote',select([(2,16),(2,16)])[0] is None)
    m=SimpleNamespace(r=SimpleNamespace(r7=SimpleNamespace(Input=lambda id,edges,start,goal,family,size,order:SimpleNamespace(edges=edges,start=start,goal=goal))))
    def fake(*args):return [dr.cr1.distance(j.edges,j.start,j.goal) for j in args[2]]
    def parse(l,p,gs,d):return {k:dict(edges=v['edges'],parser_ok=True,clauses=len(v['edges'])) for k,v in gs.items()},sum(len(g['edges']) for g in gs.values())
    v=q('z','verb_form','jump third person',['jump','jumps'],1,'jump',role='third_person');v['split']='exam'
    ev,n=evidence(None,None,m,{},[rq,v],sm,'cpu',8,solve=fake,parse=parse);ck('recall_through_hlr',ev['r']['winner']==1);ck('unseen_regular_verb',ev['z']['winner']==1);ck('live_path_count',n['hlr_queries']>0 and n['parser_clauses']>0)
    off,_=evidence(None,None,m,{},[rq],sm,'cpu',8,solve=lambda *a:[-1]*len(a[2]),parse=parse);ck('ablation',off['r']['winner'] is None)
    blocked,_=evidence(None,None,m,{},[rq],sm,'cpu',8,solve=fake,parse=lambda l,p,gs,d:({k:dict(edges=None,parser_ok=False) for k in gs},0));ck('parser_failure_recovers',blocked['r']['winner']==1 and blocked['r']['transport_recovery']=='INDEPENDENT_SOURCE_GRAPH')
    def broken_parser(*args):raise RuntimeError('simulated parser exception')
    for tag,fn in [
        ('exception',broken_parser),
        ('missing_output',lambda *a:({},0)),
        ('invalid_batch',lambda *a:(None,0)),
        ('false_success',lambda l,p,gs,d:({k:dict(edges=(),parser_ok=True) for k in gs},0)),
    ]:
        recovered,stats=evidence(None,None,m,{},[rq,v],sm,'cpu',8,solve=fake,parse=fn)
        ck('parser_'+tag+'_cannot_veto',all(recovered[k]['winner']==1 and recovered[k]['parser_error'] and recovered[k]['transport_recovery']=='INDEPENDENT_SOURCE_GRAPH' for k in ('r','z')) and stats['hlr_queries']==8)
    missing,stats=evidence(None,None,m,{},[rq],empty,'cpu',8,solve=fake,parse=broken_parser)
    ck('no_evidence_no_fabrication',missing['r']['winner'] is None and stats['hlr_queries']==0)
    a=q('app','verb_application',CONTEXTS['exam']['third_person'],['walk','walks','walked','walking','walken'],1,'walk');a['split']='application_exam'
    ee,_=evidence(None,None,m,{},[a],sm,'cpu',8,solve=fake,parse=parse);ck('five_option_contextual_role',ee['app']['winner']==1)
    a2=dict(a,query=CONTEXTS['exam']['past_simple']);ee,_=evidence(None,None,m,{},[a2],sm,'cpu',8,solve=fake,parse=parse);ck('context_change_no_fabricated_form',ee['app']['winner'] is None)
    try:StudyMemory([v]);raise AssertionError('exam accepted')
    except ValueError:ck('no_exam_memory',True)
    data={l:{'train':[]} for l in LESSONS};data['vocabulary']['train']=rows[:2];data['verb_forms']['train']=rows[2:];r=study_questions(data);ck('recall_separate',len(r['vocabulary'])==2 and len(r['verb_forms'])==3 and all(q['split']=='recall' for rr in r.values() for q in rr))
    # New repair controls: genuinely independent contextual evidence and
    # shared typed nodes; no gold headword supplied to the compiler.
    lexrows=[q('f1','definition','a place with books',['library','river'],0,'library',study_pos=['noun']),
             q('f2','definition','water flowing through land',['library','river'],1,'river',study_pos=['noun']),
             q('f3','cloze','we read books at the [blank]',['library','river'],0,'library',study_pos=['noun']),
             q('f4','cloze','we borrow books from the [blank]',['library','river'],0,'library',study_pos=['noun'])]
    sm2=StudyMemory(lexrows)
    x=q('x','cloze','they borrow books from the [blank]',['library','river'],0,'library');x['split']='exam';x['source_sentence']='private gold'
    pub=public(x);ck('cloze_gold_group_removed','group' not in pub and 'source_sentence' not in pub and 'label' not in pub)
    e2=sm2.build(pub);gg=graph(pub,e2)
    ck('independent_phrase_evidence',any(f['kind']=='independent_phrase_witness' for f in e2['facts'][0]));ck('contextual_evidence_has_graph',gg is not None)
    flip=dict(x,label=1,group='river',source_sentence='different gold');ck('cloze_private_key_invariance',gg==graph(public(flip),sm2.build(public(flip))))
    r3,n3=evidence(None,None,m,{},[x],sm2,'cpu',8,solve=fake,parse=parse);ck('cloze_neural_path',r3['x']['winner']==0 and n3['hlr_queries']==4)
    r4,_=evidence(None,None,m,{},[x],sm2,'cpu',8,solve=lambda *a:[16 if z==2 else 2 for z in fake(*a)],parse=parse);ck('cloze_hlr_counterfactual',r4['x']['winner']!=r3['x']['winner'])
    t=q('typed','cloze','we saw a [blank]',['library','quickly'],0,'library');t['split']='exam'
    tg=graph(public(t),dict(refs=t['options'],facts=[[],[]],relations=[dict(kind='slot_pos',required='noun',frame=('left','a'),context_sources=['ctx1','ctx2'],bindings=[[('noun','lex1')],[('adverb','lex2')]],witnesses=2,population=2)]))
    ck('typed_relation_independent_bindings',tg['typed_relations']==1 and [dr.cr1.distance(tg['edges'],c,tg['goals'][0]) for c in tg['candidates']]==[2,16])
    ck('typed_relation_capacity',len({v for edge in tg['edges'] for v in edge})<=16)
    # The new suffix-transfer path is not a memorized exam form.
    ck('cross_class_suffix_witness',any(f['kind']=='cross_class_attested_suffix' for f in sm.build(public(v))['facts'][1]))
    return dict(passed=sum(checks.values()),total=len(checks),checks=checks)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014-ACADEMY-DR2R1A'));p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--rounds',type=int,default=8);p.add_argument('--patience',type=int,default=4);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.0001);p.add_argument('--mastery',type=float,default=.9);p.add_argument('--updates-per-round',type=int,default=10);a=p.parse_args()
    tests=self_test();print('SELF TEST',tests,flush=True)
    if a.self_test:return
    require(2<=a.rounds<=24 and 2<=a.patience<=a.rounds and 4<=a.batch<=32 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .85<=a.mastery<=1 and 1<=a.updates_per_round<=64,'invalid budget')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage=STAGE,status='BLOCKED',self_tests=tests,core_updates=0,new_parameters=0,limitations=['DR2 parser handles controlled serialization only. On transport failure, missing or malformed output, or parser exception, independently sourced explicit graph is passed to live HLR; no exam-answer graph. Rule extraction is deterministic. Contextual lexical learning uses existing token representations; no new parameters. Historical lexical training knowledge is available, not held-out labels.','Study recall uses deliberately studied facts, not independent generalization or neural weight mastery.','Independent A1 source-key questions may be ambiguous. No oral, listening, writing or full CEFR certification.','Semantic encoder training uses contextual-slot and source supervision with replay; discrete HLR is frozen and controls verified final decisions, not backpropagation. Promoted DR2 parser is frozen in this repair: the prior run had zero transport failures, and its controlled vocabulary cannot represent arbitrary English. No parser-native A1 learning is claimed.','Profile-only records are inventory, not lessons; transfer rules are conservative.','Verb application uses distinct teacher-authored grammatical cues and studied paradigms. It is not novel-verb transfer; original independent/transfer exams remain mandatory.'])
    try:run(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:dr.sha(Path(p)) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);archive=a.run.parent/f'{STAGE}_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            if (a.run/'progress.json').exists():z.write(a.run/'progress.json','progress.json')
        print(report['status'],'REPORT',archive,flush=True)
if __name__=='__main__':main()
