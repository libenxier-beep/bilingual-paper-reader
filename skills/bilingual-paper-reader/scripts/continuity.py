"""Allocate contiguous groups at vetted boundaries. No topic classifier and no model calls."""
from math import isfinite
def require(x,s):
    if not x:raise ValueError(s)
def clean(s):return isinstance(s,str) and bool(s.strip())
def validate(workflow,rows,all_blocks):
    if workflow is None:return {}
    require(isinstance(workflow,dict) and set(workflow)<={'sections','profile','budget'},'workflow fields')
    sections=workflow.get('sections')
    require(isinstance(sections,list) and sections,'empty sections')
    ids={r['id']:i for i,r in enumerate(rows)}
    start=-1;index={}
    for s in sections:
        require(isinstance(s,dict) and set(s)=={'at','goal','test','needs'},'expected at/goal/test/needs')
        at=s['at']
        require(at in ids and ids[at]>start and (start>=0 or ids[at]==0),'unordered or missing first section')
        start=ids[at]
        require(clean(s['goal']) and clean(s['test']) and isinstance(s['needs'],list),'incomplete boundary decision')
        for d in s['needs']:
            require(isinstance(d,dict) and set(d)-{'uses'}=={'id','quote','meaning'},'bad evidence fields')
            uses=d.get('uses',[])
            require(isinstance(uses,list) and all(isinstance(u,str) and u in ids for u in uses),
                    'uses must list text block IDs at '+at)
            ref=d['id'];q=d['quote']
            require(ref in all_blocks and clean(q) and clean(d['meaning']),'missing basis '+at)
            block=all_blocks[ref];raw=block.get('en') or block.get('alt','')
            require(raw.count(q)==1,'ambiguous or missing source quote '+ref)
        index[at]=s
    limits=list(index)[1:]+[None]
    for card,stop in zip(index.values(),limits):
        for d in card['needs']:
            require(all(ids[card['at']]<=ids[u]<ids.get(stop,len(ids)) for u in d.get('uses',[])),
                    'dependency use outside section '+card['at'])
    return index
def compact(weights,k):
    # Minimize the largest lane while preserving reading order.
    def partition(cap):
        spans=[];start=acc=0
        for i,w in enumerate(weights):
            if w+acc>cap:
                spans.append((start,i));start=i;acc=0
            acc+=w
        return spans+[(start,len(weights))]
    lo=max(weights);hi=sum(weights)
    while lo<hi:
        mid=(lo+hi)//2
        if len(partition(mid))<=k:hi=mid
        else:lo=mid+1
    spans=partition(lo)
    while len(spans)<k:
        j=max(range(len(spans)),key=lambda i:spans[i][1]-spans[i][0])
        a,b=spans[j];m=(a+b)//2
        spans[j:j+1]=[(a,m),(m,b)]
    return spans
def options(workflow,packs,starts,lanes):
    c=workflow or {}
    positions=[0]+[i for i,p in enumerate(packs) if i and p['rows'][0]['id'] in starts]+[len(packs)]
    segments=[sum(p['weight'] for p in packs[a:b]) for a,b in zip(positions,positions[1:])]
    costs=c.get('profile',{});budget=c.get('budget',{})
    fields={'seconds_per_weight','start_seconds','join_seconds','tokens_per_weight','tokens_per_worker','tokens_per_batch'}
    require(isinstance(costs,dict) and (not costs or set(costs)==fields),'incomplete cost calibration')
    require(isinstance(budget,dict) and set(budget)<={'seconds','tokens'},'budget fields')
    require(all(type(z) in [float,int] and isfinite(z) and z>=0 for z in [*costs.values(),*budget.values()]),'invalid time/token inputs')
    if costs:require(costs['tokens_per_weight']>0 and costs['seconds_per_weight']>0,'need positive work rates')
    out=[]
    for k in range(1,min(len(segments),lanes)+1):
        groups=compact(segments,k)
        cuts=[positions[a] for a,b in groups]+[len(packs)]
        counts=[sum(segments[a:b]) for a,b in groups]
        times=tokens=None
        if costs:
            import math
            times=math.ceil(max(counts)*costs['seconds_per_weight']+k*costs['start_seconds']+(k-1)*costs['join_seconds'])
            tokens=math.ceil(sum(counts)*costs['tokens_per_weight']+k*costs['tokens_per_worker']+len(packs)*costs['tokens_per_batch'])
        numbers=dict(seconds=times,tokens=tokens)
        fits=all(numbers[key] is not None and numbers[key]<=v for key,v in budget.items()) if budget else None
        out.append(dict(lanes=k,counts=counts,critical_weight=max(counts),workers=[
            [packs[a]['rows'][0]['id'],packs[b-1]['rows'][-1]['id']] for a,b in zip(cuts,cuts[1:])],
            joined_boundaries=k-1,estimate=numbers,within_estimate=fits,cuts=cuts))
    return out
