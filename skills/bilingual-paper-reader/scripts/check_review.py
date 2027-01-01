"""Check local review receipts. Keep the previous pass for narrowly scoped rechecks."""
from pathlib import Path
from collections import Counter
from itertools import groupby
from reader import utf8_stdio,read,dec,fp,check,encode,frozen,result,put,sha
import sys,argparse

PASS=Path('review-pass.json')

def current(m):
    rows=[dec(line) for line in Path('review.jsonl').read_text(encoding='utf-8').splitlines()]
    a=read('audit.json');book=read('book.json')
    check(a['review_digest']==fp(rows) and m['run']==a['run'] and a['book']==fp(book),'review version mismatch')
    index={r['id']:r for r in rows}
    index['front']={k:v for k,v in book.items() if k!='blocks'}
    if a['source_flags']:index['source']=a['source_flags']
    if book.get('blocks') and a['references']:index['refs']=a['reference_digest']
    return a,index

def dependencies(m,index):
    deps={}
    for group in index['front']['audit']['intro_sources']:
        for x in group:
            deps.setdefault(x if isinstance(x,str) else x['id'],set()).add('front')
    # Each brief may span several batches. Stop at the next brief, even if
    # its predecessor contains only headings or uncaptioned figures.
    for at,group in groupby(m['jobs'],key=lambda j:j.get('brief',{}).get('at')):
        if not at:continue
        jobs=list(group)
        first=next((r['id'] for job in jobs for r in job.get('rows',[])
                    if index[r['id']]['kind'] in ('p','info')),None)
        for need in jobs[0]['brief']['needs']:
            targets=deps.setdefault(need['id'],set())
            targets.add(at)
            if first:targets.add(first)
            targets.update(need.get('uses',[]))
    return deps

def pending(m,index,prev):
    dirty={k for k,v in index.items() if fp(v)!=prev.get('items',{}).get(k)}
    ids=[k for k in index if k.startswith('b')]
    # Read the immediate neighbours and declared consumers, not the entire next chapter.
    todo=set(dirty)
    for i,k in enumerate(ids):
        if k in dirty:todo.update(ids[max(0,i-1):i+2])
    for k,refs in dependencies(m,index).items():
        if k in dirty:todo.update(refs)
    return [k for k in index if k in todo]

def report_hashes(files):
    # Canonicalize both paths (Windows may supply an 8.3 TEMP directory).
    root=Path.cwd().resolve()
    out={}
    for f in files:
        p=Path(f).resolve()
        check(p.is_relative_to(root) and p.is_file() and p!=PASS.resolve(),'use a separate report inside the job')
        out[p.relative_to(root).as_posix()]=sha(p)
    return out

def previous(m):
    if not PASS.exists():return {}
    prev=read(PASS)
    check(prev['run']==m['run'] and prev['reports'] and report_hashes(prev['reports'])==prev['reports'],
          'review reports missing or changed; preserve originals and use new names, or recheck with --full')
    return prev

def registered(prev):
    if 'findings' in prev:return dict(prev['findings'])
    # Receipts written before decisions were tracked only stored the report hashes.
    return {f'{path}#{i}':r for path,digest in prev.get('reports',{}).items()
            if Path(path).resolve().is_relative_to(Path.cwd().resolve()) and Path(path).is_file() and sha(path)==digest
            for i,r in enumerate(read(path)['issues'],1)}

def required(findings,audit):
    return {**findings,**{f'ref:{k}:{i}':None for k,i,flags in audit['review_flags']
                         if 'reference-conflict' in flags}}

def verify_pass(m,resolutions):
    prev=previous(m)
    a,index=current(m)
    check(prev and prev['book']==a['book'] and not pending(m,index,prev),
          'missing or stale review; run check_review.py --pending')
    verify_resolutions(required(registered(prev),a),index,resolutions,prev.get('originals',{}))

def strings(v):
    if isinstance(v,str):yield v
    elif isinstance(v,(list,dict)):
        for w in (v.values() if isinstance(v,dict) else v):yield from strings(w)

def issue_values(index,r):
    k=r['id'];part=r['part'];row=index[k]
    if part=='front' and k=='front':values={q:v for q,v in row.items() if q!='audit'}
    elif not k.startswith('b'):raise ValueError('check source and bibliography against PDF')
    elif part=='legend':values=row['legend']
    elif part=='cell':
        rc=r.get('cell')
        check(isinstance(rc,list) and len(rc)==2 and all(type(v) is int and v>0 for v in rc) and
              rc[0]<=len(row.get('rows',[])) and rc[1]<=len(row['rows'][rc[0]-1]),'bad table cell '+k)
        values=row['rows'][rc[0]-1][rc[1]-1]
    elif part=='note':values=[u.get('note',{}) for u in row['units']]
    elif part in ('en','zh'):values=[u[part] for u in row['units']]
    else:raise ValueError('bad field '+part)
    return strings(values)

def verify_resolutions(items,index,resolutions,originals=None):
    check(isinstance(resolutions,dict),'expected resolutions object')
    check(items.keys()==resolutions.keys(),'missing or stale resolutions: '+', '.join(sorted(items.keys()^resolutions.keys())))
    for key,r in items.items():
        entry=resolutions[key]
        check(isinstance(entry,dict) and entry.get('action') in ('fixed','keep') and
              isinstance(entry.get('why'),str) and entry['why'].strip(),'explain resolution '+key)
        unknown=set(entry)-{'action','why','replaced_with'}
        check(not unknown,'unknown resolution fields for '+key+': '+', '.join(sorted(unknown)))
        if entry['action']=='keep':
            check('replaced_with' not in entry,'keep cannot specify a replacement: '+key)
            continue
        check(r is not None,'reference still conflicts: '+key)
        old,new=r['old'],r.get('new','')
        # A valid expansion such as 显著 → 不显著 still contains the original.
        values=list(issue_values(index,r))
        if 'replaced_with' in entry:
            new=entry['replaced_with']
            check(isinstance(new,str) and new.strip() and new.strip()!=old.strip() and new.count(old)<=1,
                  'invalid replacement: '+key)
            check(sum(v.count(new) for v in values)==1,'replacement missing or ambiguous: '+key)
            check(new not in (originals or {}).get(key,''),'replacement already present in original: '+key)
        if old!=new and old in new:values=(v.replace(new,'') for v in values)
        check(all(old not in v for v in values),'old text still present: '+key)

def translations(index):
    # Keep just the translated units for comparison across review rounds.
    return {k:[u['zh'] for u in row['units']] for k,row in index.items()
            if k.startswith('b') and row.get('units')}

def inspect(files,full=False):
    m=frozen();result(m)
    audit,index=current(m)
    prev={} if full else previous(m)
    need=pending(m,index,prev)
    findings=registered(prev)
    originals=prev.get('originals',{})
    if full and PASS.exists():
        # Rebuilding coverage after losing a report must not discard open issues.
        prior=read(PASS)
        if prior.get('run')==m['run']:
            findings=registered(prior)
            originals=prior.get('originals',{})
    if not files:return dict(book=audit['book'],pending=need,requires_decision=sorted(required(findings,audit)))
    counts=Counter();issues=0;flags=[]
    for path in files:
        d=read(path)
        check(d.get('book')==audit['book'],'missing or different review draft')
        check(isinstance(d.get('checked'),list) and isinstance(d.get('issues'),list),'missing review list')
        check(all(isinstance(d.get(k),str) and d[k].strip() for k in ('evidence','limits')),'describe evidence and scope')
        ids=d['checked'];check(ids and len(set(ids))==len(ids),'empty or duplicate checks in '+str(path))
        for k in ids:
            check(k in index,'unknown block '+k)
            counts[k]+=1
        rel=Path(path).resolve().relative_to(Path.cwd().resolve()).as_posix()
        for i,r in enumerate(d['issues']):
            k=r['id'];part=r['part'];old=r['old']
            check(k in ids,'out-of-scope correction '+k)
            check(all(isinstance(r.get(z),str) and r[z].strip() for z in ('old','new','why')),'incomplete correction')
            values=list(issue_values(index,r))
            hits=sum(v.count(old) for v in values)
            if hits==1 and old in r['new'] and old!=r['new']:
                check(not any(r['new'] in v for v in values),'suggested text already present: '+k)
            if hits!=1:flags.append([Path(path).name,i,k,part,hits])
            key=f'{rel}#{i+1}'
            check(key not in findings or findings[key]==r,'use a new report name for '+key)
            # Keep the first matching text so a longer quote of unchanged wording cannot count as a fix.
            if hits==1 and key not in findings:
                originals[key]=next(v for v in values if old in v)
            findings[key]=r
            issues+=1
    missing=[k for k in need if not counts[k]]
    overlap=[k for k in index if counts[k]>1]
    if not missing and not flags:
        put(PASS,dict(book=audit['book'],run=m['run'],items={k:fp(v) for k,v in index.items()},
                      reviewed_zh=translations(index),originals=originals,
                      findings=findings,reports={**prev.get('reports',{}),**report_hashes(files)}))
    return dict(book=audit['book'],blocks=len(index),reviewed=len(counts),missing=missing,overlap=overlap,issues=issues,
                check_manually=flags,requires_decision=sorted(required(findings,audit)))

if __name__=='__main__':
    utf8_stdio()
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('reports',nargs='*')
    ap.add_argument('--pending',action='store_true');ap.add_argument('--full',action='store_true')
    args=ap.parse_args()
    if args.pending==bool(args.reports):ap.error('use --pending or pass report files')
    try:
        data=inspect(args.reports,args.full);print(encode(data))
        if data.get('missing') or data.get('check_manually'):sys.exit(2)
    except (ValueError,KeyError,TypeError,OSError,IndexError) as e:sys.exit('STOP: '+str(e))
