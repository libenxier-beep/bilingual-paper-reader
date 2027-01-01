"""Project a subset for review without copying every figure or the whole book."""
from reader import utf8_stdio,encode,check,frozen,result,fp
from check_review import current,pending,previous,dependencies,registered,translations
import argparse,sys

def select(m,index,mode,ids=None,lane=None,prev=None):
    keys=[k for k in index if k.startswith('b')]
    selected=set();related=set();reasons={}
    if mode=='all':selected.update(index)
    elif mode=='ids':selected.update(ids)
    elif mode=='pending':selected.update(pending(m,index,previous(m) if prev is None else prev))
    elif mode=='lane':
        check(1<=lane<=m['lanes'],'unknown lane')
        firsts=[keys.index(j['rows'][0]['id']) for i,j in enumerate(m['jobs']) if not i or m['jobs'][i-1]['lane']!=j['lane']]
        firsts[0]=0;firsts.append(len(keys))
        selected.update(keys[firsts[lane-1]:firsts[lane]])
        if lane==1:selected.update(set(index)-set(keys))
    elif mode=='seams':
        starts={j['brief']['at'] for j in m['jobs'] if j.get('brief')}
        for a,b in zip(m['jobs'],m['jobs'][1:]):
            if a['lane']==b['lane']:continue
            left=keys.index(a['rows'][-1]['id']);right=keys.index(b['rows'][0]['id'])
            selected.update(keys[left:right+1])
            for k in keys[right:]:
                if k!=keys[right] and k in starts:break
                selected.add(k)
                if index[k]['kind'] in ('p','info'):break
            card=b.get('brief',{})
            if card:
                reasons[card['at']]=card['test']
                for need in card['needs']:selected.update(need.get('uses',[]))
    check(not (selected-set(index)),'unknown IDs')
    for k,consumers in dependencies(m,index).items():
        if consumers&selected:related.add(k)
    return [k for k in index if k in selected],[k for k in index if k in related-selected],reasons

def changes(index,prev):
    """Only changed translations. Legacy receipts may have excerpts but no prior full text."""
    changed={}
    for k,zh in translations(index).items():
        old=prev.get('reviewed_zh',{}).get(k)
        if old is not None:
            if zh!=old:changed[k]={'previous_zh':old}
        elif prev['items'].get(k)!=fp(index[k]):
            changed[k]={}
    for key,r in registered(prev).items():
        if r['part']=='zh' and r['id'] in changed:
            changed[r['id']].setdefault('prior_issues',[]).append(dict(key=key,old=r['old'],why=r['why']))
    return changed

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    for mode in ['all','seams','pending']:g.add_argument('--'+mode,action='store_true')
    g.add_argument('--ids',nargs='+');g.add_argument('--lane',type=int)
    p.add_argument('--zh-only',action='store_true',help='Read the selected translations without source or annotations')
    args=p.parse_args();m=frozen();result(m)
    audit,index=current(m)
    mode=next(k for k,v in vars(args).items() if k!='zh_only' and v is not None and v is not False)
    prev=previous(m) if args.pending else {}
    primary,context,reasons=select(m,index,mode,args.ids,args.lane,prev)
    chosen=set(primary);included=chosen|set(context)
    if args.zh_only:
        for k,zh in translations(index).items():
            if k in chosen:print(encode(dict(id=k,zh=zh)))
        return
    history=changes(index,prev) if prev else {}
    flags={}
    for k,i,entry in audit['review_flags']:
        if k in included:flags.setdefault(k,[]).append([i,entry])
    print(encode({'book':audit['book'],'primary':primary,'context':context,'checks':reasons}))
    for k,row in index.items():
        if k not in included:continue
        if k=='front':out=dict(row,id=k)
        elif k=='source':out=dict(id=k,pages=row)
        elif k=='refs':out=dict(id=k,count=audit['references'],file='bib.json')
        else:
            out={a:v for a,v in row.items() if a not in ['answer','before'] and v is not None}
            if k in flags:out['flags']=flags[k]
            if k in chosen:out.update(history.get(k,{}))
        out['role']='review' if k in chosen else 'context'
        print(encode(out))

if __name__=='__main__':
    utf8_stdio()
    try:main()
    except (OSError,ValueError,KeyError,TypeError) as e:sys.exit('STOP: '+str(e))
