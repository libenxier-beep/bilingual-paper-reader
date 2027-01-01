#!/usr/bin/env python3
"""Production harness for a single authorized paper. No API, network, or implicit writes outside the job.
Use 'start file.pdf work', prepare layout.json and bib.json, then 'plan'. The remaining commands run in work.
"""
import argparse, hashlib, json, sys, re, os, tempfile, collections
from contextlib import contextmanager
from pathlib import Path

def utf8_stdio():
    # Windows pipes default to the system code page, even with a UTF-8 console.
    if sys.stdin is not None:sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8',newline='\n')
    sys.stderr.reconfigure(encoding='utf-8',errors='backslashreplace')

def encode(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def fp(v):return hashlib.sha256(encode(v).encode()).hexdigest()
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def unique(pairs):
    d={}
    for k,v in pairs:
        check(k not in d,'duplicate key: '+k);d[k]=v
    return d
def dec(s):return json.loads(s.removeprefix('\ufeff'),object_pairs_hook=unique)
def read(f):return dec(Path(f).read_text(encoding='utf8'))
def save(f,txt):
    f=Path(f)
    t=tempfile.NamedTemporaryFile('w',dir=f.parent,encoding='utf8',newline='\n',delete=False)
    try:
        with t:
            t.write(txt);t.flush();os.fsync(t.fileno())
        os.replace(t.name,f)
    except BaseException:
        Path(t.name).unlink(missing_ok=True)
        raise
def put(f,v):save(f,encode(v)+'\n')
def start(source,work):
    import shutil
    import pypdfium2 as pdf
    from preflight import inventory
    source=Path(source).resolve()
    check(source.is_file(),'missing PDF')
    dest=Path(work);dest.mkdir(parents=True,exist_ok=True)
    check(not any(dest.iterdir()),'start in an empty directory; otherwise use status')
    shutil.copyfile(source,dest/'source.pdf')
    p=dest/'source.pdf'
    put(dest/'inventory.json',inventory(p));d=pdf.PdfDocument(str(p))
    save(dest/'primary.txt','\n'.join('[PAGE %02d]\n%s'%(i,page.get_textpage().get_text_bounded().replace('\r','')) for i,page in enumerate(d,1))+'\n')
    save(dest/'identity.txt',sha(p)+'  source.pdf\n')
    return {'pages':len(d),'sha256':sha(p),'stage':'verify layout against original pages'}
def inputs():
    return {k:sha(k) for k in ('source.pdf','inventory.json','primary.txt','layout.json','bib.json','glossary.json')+(('workflow.json',) if Path('workflow.json').is_file() else ())}
def weight(s):return max(len(s.split()),(len(s)+6)//7)
def validate_block(blk,k):
    if 'rows' in blk:
        rows=blk['rows']
        check(blk.get('kind')=='table' and not blk.get('h'),'rows only on a table '+k)
        check(isinstance(rows,list) and len(rows)>=2 and isinstance(rows[0],list) and rows[0],
              'expected a header and data rows '+k)
        check(all(isinstance(row,list) and len(row)==len(rows[0]) and
                  all(isinstance(cell,str) for cell in row) for row in rows),
              'expected a rectangular table of strings '+k)
    if 'h' in blk:
        check(type(blk['h'])==int and blk['h'] in (1,2,3) and not blk.get('crop'),'bad heading '+k)
    check(blk.get('kind','p') in ('p','info','footnote','figure','table','equation'),'bad kind '+k)
    check(isinstance(blk.get('en',''),str),'bad English '+k)
    if blk.get('kind') in ('figure','table','equation'):
        check((blk.get('crop') or blk.get('rows')) and blk.get('alt'),'missing crop/rows or alt '+k)

def plan(budget,limit,lanes,preview=False):
    import continuity
    check(not Path('plan.json').exists(),'frozen plan already exists; use status or a new folder')
    check(not list(Path('.').glob('lane*.jsonl')),'unbound receipts in job')
    check(1<=lanes<=12 and 40<=budget<=5000 and 1<=limit<=100,'invalid sizing')
    inv=read('inventory.json'); lay=read('layout.json'); bib=read('bib.json');source=inputs()
    check(inv['sha256']==source['source.pdf'],'wrong PDF')
    focus=lay.get('translation_focus','')
    if 'translation_focus' in lay:
        check(isinstance(focus,str) and focus.strip(),'expected a short translation_focus in layout.json')
    b=lay['blocks'];groups=[];sec='';sub='';seen=set();figids=set();todo=[]
    check(b,'empty paper')
    for idx,blk in enumerate(b):
        k='b%03d'%(idx+1)
        validate_block(blk,k)
        pg=blk.get('pg')
        check(type(pg)==int and 1<=pg<=inv['pages'],'page mismatch '+k)
        if blk.get('crop') or blk.get('rows'):
            check(blk.get('id') and blk['id'] not in figids,'repeated figure ID')
            figids.add(blk['id'])
        en=blk.get('en','')
        if not en.strip():
            check((blk.get('crop') or blk.get('rows')) and blk.get('alt'),'empty block '+k);continue
        if blk.get('breakAt'):
            check(en.count(blk['breakAt'])==1 and pg<inv['pages'],'invalid page turn '+k)
        if blk.get('h')==1:sec=blk.get('no','')+' '+en;sub=''
        if blk.get('h',1)>1:sub=en
        r={'id':k,'pg':pg,'kind':'heading' if blk.get('h') else blk.get('kind','p'),'en':en,'section':sec,'sub':sub}
        todo.append(r)
        lock=blk.get('lock',k)
        if not groups or lock!=groups[-1][0]:
            check(lock not in seen,'noncontiguous group');seen.add(lock);groups.append((lock,[]))
        groups[-1][1].append(r)
    for item in bib['refs']:
        check(item.get('text','').strip() and 1<=item['pg']<=inv['pages'],'malformed citation')
    check(todo,'no translatable source')
    wf=read('workflow.json') if 'workflow.json' in source else None
    starts=continuity.validate(wf,todo,{'b%03d'%(i+1):b for i,b in enumerate(lay['blocks'])})
    packs=[]
    for lock,g in groups:
        n=sum(weight(r['en']) for r in g)
        check(not any(r['id'] in starts for r in g[1:]),'boundary inside locked group')
        if not packs or g[0]['id'] in starts or packs[-1]['section']!=g[0]['section'] or packs[-1]['weight']+n>budget or len(packs[-1]['rows'])+len(g)>limit:
            packs.append({'section':g[0]['section'],'rows':[],'weight':0})
        packs[-1]['rows']+=g;packs[-1]['weight']+=n
    choices=continuity.options(wf,packs,starts,lanes)
    if preview:
        return {'batches':len(packs),'over':[p['rows'][0]['id'] for p in packs if p['weight']>budget or len(p['rows'])>limit],
                'choices':choices,'warning':'Planning estimates only. Null is unknown. Only approved section starts permit a split.'}
    pick=choices[-1]
    check(lanes==pick['lanes'],'insufficient approved boundaries; use options')
    check(pick['within_estimate'] is not False,'forecast exceeds budget or has no calibration; use options')
    cuts=pick['cuts']
    spec={'version':2,'source':source,'lanes':lanes,'cap':budget,'max':limit,'allocation':pick}
    card=None
    ids=[r['id'] for r in todo]
    for i,p in enumerate(packs):
        p['batch']=str(i+1).zfill(3);p['lane']=1+sum(i>=c for c in cuts[1:-1])
        p['over']=p['weight']>budget or len(p['rows'])>limit
        p['read_only']=[{'id':todo[k]['id'],'en':todo[k]['en']} for k in [ids.index(p['rows'][0]['id'])-1,ids.index(p['rows'][-1]['id'])+1] if 0<=k<len(todo)]
        if focus:p['translation_focus']=focus
        card=starts.get(p['rows'][0]['id'],card)
        if card:p['brief']=card
        p['ticket']=fp([spec,p])[:16]
    spec['jobs']=packs;spec['run']=fp(spec)
    put('plan.json',spec);return status()
def frozen():
    m=read('plan.json');h=m.pop('run')
    check(h==fp(m),'plan tampered');m['run']=h
    check(m['source']==inputs(),'source or glossary changed; do not reuse checkpoints')
    return m
def points(s,sub):
    i=s.find(sub);check(i>=0 and s.count(sub)==1,'not unique in source: '+sub[:45]);return i
def chinese(v,k):
    check(isinstance(v,str) and v.strip() and re.search(r'[\u3400-\u9fff]',v),'missing Chinese '+k)
    check(not re.search(r'未翻译|待翻译|此处省略|^\s*TODO',v),'placeholder '+k)
def select_mark(s,mark):
    check(isinstance(mark,list) and len(mark) in (2,3),'expected [kind,phrase] or [kind,phrase,locator]')
    kind,term=mark[:2]
    check(kind in ('term','risk','condition','thesis'),'unknown mark '+str(kind))
    check(isinstance(term,str) and term.strip(),'expected exact mark text')
    if len(mark)==2:return kind,term,points(s,term)
    loc=mark[2]
    if isinstance(loc,dict):
        check(set(loc)=={'nth'} and type(loc['nth']) is int and loc['nth']>0,'invalid occurrence')
        pos=next((m.start() for n,m in enumerate(re.finditer(re.escape(term),s),1) if n==loc['nth']),-1)
    else:
        pos=loc  # Optional zero-based Python character index in the source block.
    check(type(pos) is int and pos>=0 and s.startswith(term,pos),'mark locator mismatch: '+term[:45])
    return kind,term,pos

def mark_ranges(u):
    # The reader uses UTF-16 offsets. All Python overlap checks use code points.
    s=u['en']
    for mark in u.get('marks',[]):
        term=mark[1]
        i=s.index(term) if len(mark)==2 else len(s.encode('utf-16-le')[:2*mark[2]].decode('utf-16-le'))
        yield i,i+len(term)

def split(r,v):
    key,s=r['id'],r['en']
    if isinstance(v,str):v={'zh':v}
    check(isinstance(v,dict) and 'zh' in v and set(v)<=set(['zh','cuts','marks','note']),'bad object '+key)
    cuts=[0];zh=[v['zh']]
    for a,t in v.get('cuts',[]):cuts.append(points(s,a));zh.append(t)
    cuts.append(len(s))
    check(all(a<b for a,b in zip(cuts,cuts[1:])),'cut order '+key)
    units=[];starts=[]
    for j,t in enumerate(zh):
        chunk=s[cuts[j]:cuts[j+1]]
        starts.append(cuts[j]+len(chunk)-len(chunk.lstrip()))
        chinese(t,key)
        units.append({'en':s[cuts[j]:cuts[j+1]].strip(),'zh':t.strip()})
    norm=lambda t:' '.join(t.split())
    check(norm(' '.join(u['en'] for u in units))==norm(s),'source modified '+key)
    for mark in v.get('marks',[]):
        kind,term,pos=select_mark(s,mark)
        j=next((n for n,start in enumerate(starts) if start<=pos<start+len(units[n]['en'])),None)
        check(j is not None,'mark outside text '+key)
        u=units[j];i=pos-starts[j]
        check(u['en'].startswith(term,i),'cross-unit highlight '+key)
        check(all(i+len(term)<=lo or i>=hi for lo,hi in mark_ranges(u)),'marks overlap '+key)
        out=[kind,term]
        if len(mark)==3:out.append(len(u['en'][:i].encode('utf-16-le'))//2)
        u.setdefault('marks',[]).append(out)
    if 'note' in v:
        a=v['note'];check(isinstance(a,list) and len(a)==3 and type(a[0])==int and 1<=a[0]<=len(units),'note index '+key)
        j,title,text=a;chinese(text,key);check(isinstance(title,str) and title.strip(),'empty note title')
        u=units[j-1];u['note']={'kind':u.get('marks',[['plain']])[0][0],'title':title,'text':text}
    if r['kind'] in ('heading','figure','table','equation'):check(len(v)==1 and 'zh' in v,'caption/head must be a single translation '+key)
    return units
def validate(job,payload):
    check(payload.get('ticket')==job['ticket'],'wrong ticket '+job['batch'])
    if job['over']:check(payload.get('oversize_ok') is True,'review oversize group')
    ans=payload['answers'];ids=[r['id'] for r in job['rows']]
    check(isinstance(ans,dict) and set(ids)==set(ans),'missing or foreign keys '+str(set(ids)^set(ans)))
    for r in job['rows']:split(r,ans[r['id']])
def lane_history(m,lane):
    jobs=[j for j in m['jobs'] if j['lane']==lane]
    check(jobs,'unknown lane')
    path=Path(f'lane{lane}.jsonl')
    history=path.read_text(encoding='utf8').splitlines() if path.exists() else []
    check(len(history)<=len(jobs),'too many receipts')
    data=[];prev=m['run']
    for job,line in zip(jobs,history):
        item=dec(line);h=item.pop('receipt')
        check(h==fp(item) and item['prev']==prev and item['batch']==job['batch'],'broken chain '+job['batch'])
        validate(job,item);data.append(item);prev=h
    return jobs,data,prev,path
def next_packet(m,lane):
    jobs,done,prev,_=lane_history(m,lane)
    if len(jobs)==len(done):return {'complete':True,'lane':lane,'batches':len(done)}
    return jobs[len(done)]
@contextmanager
def submit_lock(lane):
    if os.name=='nt':
        import msvcrt
        # Windows locks block reads too. Keep a stable sidecar even after unlock.
        with open(f'.lane{lane}.lock','a+b') as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
            try:
                yield
            finally:
                msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
    else:
        import fcntl
        with open('plan.json','rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            yield

def submit(m,lane,payload):
    # One writer per lane. Readers always see an old or new complete file.
    with submit_lock(lane):
        jobs,done,prev,path=lane_history(m,lane)
        if done and done[-1]['ticket']==payload.get('ticket'):
            check(done[-1]['answers']==payload.get('answers'),'conflicting replay')
            return {'already_committed':done[-1]['batch']}
        check(len(done)<len(jobs),'all submitted')
        j=jobs[len(done)];validate(j,payload)
        v={'answers':payload['answers'],'ticket':j['ticket'],'batch':j['batch'],'prev':prev}
        if j['over']:v['oversize_ok']=True
        v['receipt']=fp(v)
        history=path.read_bytes().decode('utf8') if path.exists() else ''
        save(path,history+encode(v)+'\n')
        return {'committed':j['batch'],'lane':lane,'remaining':len(jobs)-len(done)-1}
def status():
    m=frozen();result=[]
    for i in range(1,m['lanes']+1):
        jobs,done,prev,_=lane_history(m,i)
        result.append(dict(lane=i,done=len(done),total=len(jobs),weight=sum(j['weight'] for j in jobs),next=jobs[len(done)]['batch'] if len(done)<len(jobs) else None,over=[j['batch'] for j in jobs if j['over']]))
    return {'run':m['run'],'status':result,'blocks':sum(len(j['rows']) for j in m['jobs'])}
def result(m):
    answers={}
    for i in range(1,m['lanes']+1):
        jobs,done,_,_=lane_history(m,i)
        check(len(done)==len(jobs),'unfinished lane '+str(i))
        for receipt in done:answers.update(receipt['answers'])
    check(len(answers)==sum(len(j['rows']) for j in m['jobs']),'coverage mismatch')
    return answers
def main():
    a=argparse.ArgumentParser(description=__doc__)
    sub=a.add_subparsers(dest='op',required=True)
    p=sub.add_parser('start');p.add_argument('pdf');p.add_argument('folder')
    for cmd in ('options','plan'):
        p=sub.add_parser(cmd);p.add_argument('--cap',type=int,default=620);p.add_argument('--max',type=int,default=9);p.add_argument('--lanes',type=int,default=1)
    sub.add_parser('status')
    sub.add_parser('coverage')
    for k in ['next','submit']:
        p=sub.add_parser(k);p.add_argument('lane',type=int)
    sub.add_parser('check')
    args=a.parse_args()
    if args.op=='start':v=start(args.pdf,args.folder)
    elif args.op in ('plan','options'):v=plan(args.cap,args.max,args.lanes,args.op=='options')
    elif args.op=='coverage':
        from source_check import inspect
        v=inspect(read('inventory.json'),read('layout.json'),read('bib.json'))
    elif args.op=='status':v=status()
    elif args.op=='next':v=next_packet(frozen(),args.lane)
    elif args.op=='submit':v=submit(frozen(),args.lane,dec(sys.stdin.read()))
    elif args.op=='check':v={'checked':len(result(frozen()))}
    print(encode(v))
if __name__=='__main__':
    utf8_stdio()
    try:main()
    except ImportError as e:sys.exit('STOP: check dependencies with doctor.py: '+str(e))
    except (OSError,ValueError,KeyError,TypeError,IndexError) as e:sys.exit('STOP: '+str(e))
