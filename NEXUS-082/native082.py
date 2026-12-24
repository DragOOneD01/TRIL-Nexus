"""Frozen Phase A researcher. It receives public scenes and paid receipts only."""
from collections import Counter

import torch
from torch.nn import functional as F

import nexus010 as memory
import nexus012r6 as epistemic
from nexus015ir3 import bipolar,ident
import nexus019r1 as cartography
from nexus021r1 import graph
from protocol082 import ATOMS,BUDGET,INITIAL_HYPOTHESES,MAX_HYPOTHESES

ABSTAIN=epistemic.ABSTAIN


class Researcher:
    def __init__(self,cognitive,arm,rng,emit):
        self.engine=cognitive.engine
        self.rt=cognitive.rt
        self.arm=arm
        self.rng=rng
        self.emit=emit
        self.journal=memory.Journal()
        self.receipts=memory.Journal()
        self.availability=Counter()  # Visited composition connections, not semantic grades.
        self.calls=Counter()
        self.cache={}
        self.rank_cache={}
        self.seed=82015

    def lookup(self,journal,scope,name):
        key=bipolar(ident(scope,name))
        records=journal.active()
        self.calls['010_lookup']+=1
        if len(records)>1:
            return memory.Index(records).exact_get(key)
        return next((r for r in records if r.key==key),None)

    def store(self,journal,scope,name,typed):
        identity=ident(scope,name)
        journal.append(memory.Record(identity,1,bipolar(identity),tuple(typed),
                                     (('scope',scope),('kind',name))))

    def _input(self,scene,ops,start):
        r=self.rt.r9
        typed=tuple(tuple(row) for row in scene['edges'])
        edges=tuple((a,b) for _,a,b in typed)
        return r.Input(scene['id'],typed,edges,start,tuple(ATOMS[k] for k in ops),
                       start,'mixed',r.N,'base')

    @torch.no_grad()
    def predict_many(self,scene,programs,start=None):
        """Actual native 007 proposals and 008/009 rollback; no host edge lookup."""
        rt=self.rt
        r=rt.r9
        start=scene['start'] if start is None else start
        keys=[(id(scene),start,p) for p in programs]
        missing={key:p for key,p in zip(keys,programs) if key not in self.cache}
        if missing:
            jobs=[self._input(scene,p,start) for p in missing.values()]
            seeds,_=r.initial(rt.models['core'],jobs,'clean',rt.a.seed,rt.d,rt.a.batch)
            repaired=r.repair(rt.models['core'],rt.models['verifier'],jobs,seeds,'top4',2,
                              rt.vth,rt.d,rt.a.batch)
            for key,job,seed,result in zip(missing,jobs,seeds,repaired):
                path=result['trace']
                current=job.start
                supported=len(path)==len(job.operations)
                for (port,direction),step in zip(job.operations,path):
                    symbol=r.SYMBOLS[step]
                    edge=(port,current,symbol) if direction=='forward' else (port,symbol,current)
                    supported &= edge in job.typed
                    current=symbol
                outcome=current if supported else None
                self.cache[key]=dict(outcome=outcome,initial=[r.SYMBOLS[k] for k in seed],
                                     verified=[r.SYMBOLS[k] for k in path],rollback=result['repair_steps'],
                                     public_edges_supported=bool(supported))
                self.calls['007_proposed_hops']+=len(job.operations)
                self.calls['008_verifications']+=result['verifier_scores']
                self.calls['009_repairs']+=result['repair_steps']
        return [self.cache[key] for key in keys]

    def distance(self,scene,ends,target,case):
        distinct=list(dict.fromkeys(x for x in ends if x is not None and x!=target))
        paths={}
        if distinct:
            # Traverse the public union in both directions. 007 still binds role and direction.
            forward={(a,b) for _,a,b in scene['edges']}
            edges=tuple(sorted(forward|{(b,a) for a,b in forward}))
            out,calls=self.engine.core.composer.paths(edges,distinct,target,self.rt.r9.N,case)
            self.calls['006_calls']+=calls
            self.calls['006_steps']+=sum(p['steps'] for p in out)
            paths.update({end:p['distance'] for end,p in zip(distinct,out)})
        return [0 if end==target else paths.get(end,16) for end in ends]

    @torch.no_grad()
    def rank_atoms(self,scene,start,target,case):
        cache_key=(id(scene),start,target)
        if cache_key in self.rank_cache:
            return self.rank_cache[cache_key]
        atoms=list(ATOMS)
        projected=self.predict_many(scene,[(x,) for x in atoms],start)
        endpoints=[x['outcome'] for x in projected]
        distances=self.distance(scene,endpoints,target,case)
        rt=self.rt
        r=rt.r9
        # A recurrent two-hop read supplies a prior over the verified first-hop address.
        jobs=[r.r6.Input(case,tuple((a,b) for port,a,b in scene['edges'] if port==rel),start,direction,2,'base')
              for rel,direction in ATOMS.values()]
        _,steps=r.r6.rollout(rt.r6,jobs,rt.d,rt.arm)
        priors=steps.softmax(-1)
        self.calls['005R6_rollouts']+=len(jobs)
        pairs=list(dict.fromkeys([(start,target),*[(start,end) for end in endpoints if end is not None]]))
        bank=cartography.encode(rt.r6,pairs,rt.d,rt.a.batch)['last']
        self.calls['019R1_pairs']+=len(pairs)
        candidates=[]
        for i,(atom,end,d) in enumerate(zip(atoms,endpoints,distances)):
            if end is None:
                continue
            similarity=float(F.cosine_similarity(bank[start,end],bank[start,target],dim=0))
            first_mass=float(priors[i,0,ord(end)])
            recurrent_mass=float(priors[i,1,ord(target)])
            candidates.append(dict(atom=atom,end=end,frontier_distance=d,relation_similarity=similarity,
                                   first_hop_mass=first_mass,recurrent_goal_mass=recurrent_mass,
                                   soft_feedback_mass=(first_mass+recurrent_mass)/2,binding=projected[i]))
        ranked=sorted(candidates,key=lambda x:(x['frontier_distance'],-x['relation_similarity'],
                                               -x['soft_feedback_mass'],x['atom']))
        self.rank_cache[cache_key]=ranked
        return ranked

    def propose(self,public,existing,observed):
        anchor=public['calibration']
        target=anchor['target']
        if observed:
            # The most recent purchased receipt guides recomposition. No access to withheld probes.
            idx=max(observed,key=lambda key:observed[key]['paid'])
            anchor=public['probes'][idx]
            target=observed[idx]['outcome']
        start=anchor['start']
        known={tuple(x) for x in existing}
        first=self.rank_atoms(anchor,start,target,public['id'])
        if not first:
            return None
        # Two prefix branches maximum. Rotate the native ranking for diversity only.
        shift=len(known)%len(first)
        prefixes=(first[shift:]+first[:shift])[:2]
        for opener in prefixes:
            second=self.rank_atoms(anchor,opener['end'],target,public['id'])
            eligible=[x for x in second if (opener['atom'],x['atom']) not in known and
                      x['frontier_distance']<16][:3]
            if not eligible:
                continue
            best=eligible[0]['frontier_distance']
            plausible=[x for x in eligible if x['frontier_distance']<=best+1]
            if self.arm=='alien':
                # Availability is exposure of an ordered, native-valid composition.
                # It is a bounded presentation policy, never a commitment criterion.
                rank={x['atom']:i for i,x in enumerate(plausible)}
                closer=min(plausible,key=lambda x:(self.availability[opener['atom'],x['atom']],rank[x['atom']]))
            else:
                closer=plausible[0]
            program=(opener['atom'],closer['atom'])
            past=self.availability[program]
            self.availability[program]+=1
            evidence=[r['source'] for r in observed.values()]
            self.emit('HYPOTHESIS',dict(world=public['id'],problem=public['objective'],
                program=program,provenance='native frontier and relational hypotheses over supplied atoms',
                prior_exposures=past,dependencies=evidence,binding=[opener,closer],
                predicted_consequence=dict(scene=anchor['id'],endpoint=closer['end']),
                refutation='A certified purchased observation excludes the predicted endpoint',
                scope='two typed operations',resource_budget=dict(probes=BUDGET,hypotheses=MAX_HYPOTHESES),
                verification_status='PROPOSED'))
            return program
        return None

    def forecasts(self,public,programs):
        return [self.predict_many(probe,programs) for probe in public['probes']]

    def posterior(self,programs,predicted,observed):
        rt=self.rt
        worlds=[j%len(programs) if programs else 0 for j in range(8)]
        weights=[.5]*3
        payload=dict(n=weights,b=weights,preds=worlds if programs else [ABSTAIN]*8,
                     wp=[[rt.r9.IDX.get(row[j]['outcome'],ABSTAIN) if programs else ABSTAIN
                          for j in worlds] for row in predicted],
                     cards=[dict(certified=True,accuracy=1.) for _ in predicted])
        bought={i:rt.r9.IDX[receipt['outcome']] for i,receipt in observed.items()}
        live=epistemic.allowed(payload,bought)
        posterior=epistemic.neural(self.engine.verifier,payload,bought,rt.d)
        self.calls['012R6_posteriors']+=1
        weights=epistemic.normalized([posterior[i] if i in live else 0. for i in range(8)])
        decisions={worlds[i] for i in live} if programs else set()
        return payload,bought,live,weights,decisions

    def dispatch(self,available,case):
        """Use original 021R1 to choose between applicable research contracts."""
        catalog=(('observe',('credit',),'sample'),
                 ('assess',('sample',),'update'),
                 ('revise',('refutation','room'),'candidate'),
                 ('predict',('candidate',),'update'),
                 ('retain',('certified',),'update'))
        ready,aliases,goal,edges,size=graph(catalog,available,set(),'update',self.seed)
        if not ready:
            return None
        self.seed+=1
        scores,calls=self.engine.core.composer.paths(edges,[aliases[x[0]] for x in ready],
                                                     goal,size,case)
        self.calls['021R1_dispatches']+=1
        self.calls['006_calls']+=calls
        self.calls['006_steps']+=sum(x['steps'] for x in scores)
        candidates=[(row['distance'],i) for i,row in enumerate(scores) if 0<row['distance']<16]
        result=ready[min(candidates)[1]][0] if candidates else None
        self.emit('EXPERIMENT',dict(world=case,event='native_dispatch',ready=[x[0] for x in ready],
                                   scores=scores,selected=result))
        return result

    def choose_probe(self,payload,bought,weights):
        choices=[j for j in range(4) if j not in bought]
        if self.arm=='fixed':
            return choices[0]
        if self.arm=='random':
            return self.rng.choice(choices)
        self.calls['012R6_experiment_choices']+=1
        return epistemic.choose(payload,bought,weights,logical=True)

    def investigate(self,public,observe):
        self.cache={}
        self.rank_cache={}
        programs=[]
        observed={}
        attempts=0
        for _ in range(INITIAL_HYPOTHESES):
            program=self.propose(public,programs,observed)
            attempts+=1
            if program is not None:
                programs.append(program)
        initial=tuple(programs)
        rejected=set()
        records=[]
        selected=None
        preferred=None
        for _ in range(10):
            predicted=self.forecasts(public,programs)
            payload,bought,live,weights,viable=self.posterior(programs,predicted,observed)
            now=set(range(len(programs)))-viable
            if preferred is None and programs and not observed:
                preferred=max(range(len(programs)),key=lambda i:sum(w for j,w in enumerate(weights) if j%len(programs)==i))
            new_reject=sorted(now-rejected)
            rejected.update(now)
            current=dict(world=public['id'],event='hypothesis_comparison',observation_count=len(observed),
                         hypotheses=programs.copy(),predictions=[[p['outcome'] for p in row] for row in predicted],
                         retained=sorted(viable),rejected=new_reject,posterior=weights)
            self.emit('EXPERIMENT',current)
            records.append(current)
            consensus=epistemic.consensus(payload,live)
            consistent=(consensus!=ABSTAIN and len(observed)>=2 and
                        all(predicted[i][consensus]['outcome']==value['outcome'] for i,value in observed.items()))
            status={}
            exhausted_explanations=bool(observed) and not viable and attempts<MAX_HYPOTHESES
            if len(observed)<BUDGET and not exhausted_explanations:
                status['credit']=True
            if observed and (new_reject or not viable or not consistent) and attempts<MAX_HYPOTHESES:
                status.update(refutation=True,room=True)
            if len(observed)==BUDGET and consistent:
                status['certified']=True
                status.pop('refutation',None)
            action=self.dispatch(status,public['id'])
            if action=='observe':
                probe=self.choose_probe(payload,bought,weights)
                if probe is None or probe in observed:
                    break
                key=public['probes'][probe]['id']
                receipt=observe(key)
                scope=public['id']
                self.store(self.receipts,scope,key,(('outcome',receipt['outcome']),
                                                   ('source',receipt['source']),('paid',receipt['paid'])))
                retrieved=self.lookup(self.receipts,scope,key)
                if retrieved is None or dict(retrieved.typed)!={
                    'outcome':receipt['outcome'],'source':receipt['source'],'paid':receipt['paid']
                }:
                    raise RuntimeError('Native receipt lookup failed integrity')
                observed[probe]=dict(retrieved.typed)
                outcomes={predicted[probe][i]['outcome'] for i in viable
                          if predicted[probe][i]['outcome'] is not None}
                self.emit('EXPERIMENT',dict(world=scope,event='purchased_observation',probe=key,
                                           predicted_outcome_partitions=len(outcomes),**observed[probe]))
            elif action=='revise':
                program=self.propose(public,programs,observed)
                attempts+=1
                if program is not None:
                    programs.append(program)
            elif action=='retain':
                selected=programs[consensus]
                self.store(self.journal,public['id'],'supported-program',tuple(enumerate(selected)))
                self.emit('DISCOVERY',dict(world=public['id'],program=selected,status='EVIDENCE_SUPPORTED',
                                           evidence=[r['source'] for r in observed.values()]))
                break
            else:
                break
        warm=[self.predict_many(probe,[selected])[0]['outcome'] if selected else None
              for probe in public['holdouts'][:2]]
        return dict(arm=self.arm,world=public['id'],initial=initial,program=selected,proposals=programs,
                    predictions=warm,records=records,paid=len(observed),
                    refuted=[programs[i] for i in sorted(rejected)],attempts=attempts,
                    preferred_initial=programs[preferred] if preferred is not None else None,
                    recovered=selected is not None and preferred in rejected and selected!=programs[preferred],
                    discovered_after_probe=selected is not None and selected not in initial)
