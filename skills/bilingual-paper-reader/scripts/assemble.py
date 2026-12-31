"""Run after all workers have committed. Assemble into book.json, audit.json, review.jsonl.
All paths relative to current job. No external calls, model-generated English or edits to receipts.
"""
import collections, re, sys
from pathlib import Path
from reader import utf8_stdio, check, chinese, fp, frozen, result, read, put, save, split, encode, sha, mark_ranges
from spotcheck import flags
from source_check import inspect as inspect_source

def norm(t):return ' '.join(t.split())
def page_units(b,us):
    s=b['en']; turn=s.index(b['breakAt']) if b.get('breakAt') else len(s)
    pos=0
    for u in us:
        t=u['en'];i=s.index(t,pos);pos=i+len(t)
        u['pg']=b['pg']+int(i>=turn)
        if i<turn<pos:
            u['breakAt']=s[turn:pos]
            check(t.count(u['breakAt'])==1,'ambiguous page break, check cuts')
    check(norm(' '.join(u['en'] for u in us))==norm(s),'paragraph mismatch')
def link(u,dest):
    s=u['en'];used=list(mark_ranges(u))
    for z in re.finditer(r'\b(Fig(?:ure)?s?\.?|Tables?)\s+([A-Z]?\d+)',s):
        k=('fig' if z[1].startswith('F') else 'tab')+z[2]
        if k not in dest or s.count(z[0])!=1 or any(z.start()<j and i<z.end() for i,j in used):continue
        u.setdefault('links',[]).append([z[0],k])
def footnote(us,term,target,k):
    unit=next((u for u in us if term in u['en']),None)
    check(unit is not None,'footnote crosses a translation cut '+k)
    text=unit['en'];start=text.index(term);end=start+len(term)
    check(all(end<=i or start>=j for i,j in mark_ranges(unit)),'footnote overlaps another span '+k)
    used=[v for v,_ in unit.get('links',[])]
    for v in used:
        i=text.index(v)
        check(i+len(v)<=start or end<=i,'footnote overlaps another span '+k)
    unit.setdefault('links',[]).append([term,'note-'+target])

def intro_evidence(front,lay):
    groups=front.pop('intro_sources',None)
    check(isinstance(groups,list) and len(groups)==3,'supply intro_sources for three lines')
    blocks={f'b{i:03d}':b for i,b in enumerate(lay['blocks'],1)}
    for group in groups:
        check(isinstance(group,list) and group,'empty intro source')
        for ref in group:
            key=ref if isinstance(ref,str) else ref['id']
            check(key in blocks,'unknown intro block '+str(key))
            b=blocks[key];s=b.get('en') or b.get('alt','')
            if not isinstance(ref,str):
                q=ref['quote']
                check(isinstance(q,str) and q.strip() and s.count(q)==1,'ambiguous intro quote '+key)
    return groups

def frontmatter(m,lay):
    front=read('front.json')
    sources=intro_evidence(front,lay)
    check(set(front)<={'zh','intro','meta','journal','issue','italic','url'},'unknown front field')
    chinese(front['zh'],'title');check(isinstance(front['intro'],list) and len(front['intro'])==3,'need three intro lines')
    for x in front['intro']:chinese(x,'intro')
    if 'url' in front:check(re.fullmatch(r'https?://[^<>\s"]+',front['url']),'invalid source URL')
    if 'italic' in front:check(front['italic'] in lay['title'],'italic text missing')
    return dict(front,audit={'intro_sources':sources},title=lay['title'],authors=lay.get('authors',''),id=m['source']['source.pdf'],blocks=[])
def main():
    m=frozen();ans=result(m);lay=read('layout.json');bib=read('bib.json')
    data=frontmatter(m,lay);blocks=data['blocks']
    if Path('byline.json').exists():
        names=read('byline.json')
        check(isinstance(names,list) and ' '.join(names)==data['authors'],'byline differs from source')
        data['byline']=names
    crops={b['id'] for b in lay['blocks'] if b.get('crop')}
    dest=crops|{b['id'] for b in lay['blocks'] if b.get('rows')}
    objects=read('objects.json') if crops or Path('objects.json').exists() else {}
    check(crops<=set(objects)<=dest,'confirm the text inside every crop in objects.json')
    art_changes=read('legend_fixes.json') if Path('legend_fixes.json').exists() else {}
    for k,c in art_changes.items():
        check(k in objects and c['before']==fp(objects[k]) and c['why'].strip(),'stale or unexplained legend '+k)
        objects[k]=c['after']
    for name,lines in objects.items():
        check(isinstance(lines,list),'expected list for '+name)
        for line in lines:chinese(line,name)
    anchors=read('anchors.json') if Path('anchors.json').exists() else {}
    rows={r['id']:r for job in m['jobs'] for r in job['rows']}
    changes=read('corrections.json') if Path('corrections.json').exists() else {}
    for k,c in changes.items():
        check(k in ans and c['before']==fp(ans[k]) and c['why'].strip(),'stale or unexplained patch '+k)
        ans[k]=c['after']
    proof=[];findings=[];score=collections.Counter()
    terms=read('glossary.json')
    check(isinstance(terms,dict) and all(isinstance(v,str) or (isinstance(v,list) and all(isinstance(x,str) for x in v)) for v in terms.values()),'glossary expects a string or list of translations')
    source_flags=inspect_source(read('inventory.json'),lay,bib)
    seen_terms=set()
    for n,b in enumerate(lay['blocks'],1):
        k=f'b{n:03d}';en=b.get('en','');kind='heading' if b.get('h') else b.get('kind','p')
        score[kind]+=1;pg=b['pg'];us=[]
        if en.strip():
            check(rows[k]['en']==en,'source mismatch '+k)
            us=split(rows[k],ans[k])
            page_units(b,us)
            for i,u in enumerate(us):
                f=[z for z in flags(u,terms) if z not in seen_terms]
                seen_terms.update(z for z in f if z.startswith('term '))
                years=lambda t:sorted(re.findall(r'(?<![0-9])(?:18|19|20)\d{2}[a-z]?(?![0-9])',t,re.ASCII))
                if years(u['en'])!=years(u['zh']):f.append('years')
                if u['en'].count('://')!=u['zh'].count('://'):f.append('URL')
                if len(u['en'].split())>115:f.append('long')
                if f:findings.append([k,i+1,f])
        if b.get('h'):
            check(len(us)==1,'split heading '+k)
            out=dict(h=b['h'],no=b.get('no',''),en=en,zh=us[0]['zh'],pg=pg)
        elif b.get('crop') or b.get('rows'):
            check(len(us)<=1,'split caption '+k)
            out=dict(id=b['id'],legend=objects.get(b['id'],[]),alt=b['alt'],pg=pg,en=en,zh=us[0]['zh'] if us else '')
            if b.get('crop'):out['crop']=b['crop']
            if b.get('rows'):out['rows']=b['rows']
        else:
            check(us,'empty block '+k)
            for u in us:link(u,dest)
            for term,target in anchors.get(k,[]):
                check(en.count(term)==1 and target in rows and rows[target]['kind']=='footnote','invalid footnote '+k)
                footnote(us,term,target,k)
            out=dict(units=us,kind=kind,key=k)
        blocks.append(out)
        proof.append(dict(id=k,legend=out.get('legend'),pg=pg,kind=kind,answer=ans.get(k),units=us,alt=b.get('alt',''),crop=b.get('crop'),before=fp(ans.get(k))))
        if 'rows' in out:proof[-1]['rows']=out['rows']
    refs=bib['refs']
    check(set(anchors)<={b.get('key') for b in blocks},'unknown footnote source')
    if refs:
        refblock=dict(en=bib.get('en','References'),zh=bib.get('zh','参考文献'),refs=refs,pg=bib.get('pg',refs[0]['pg']))
        idx=bib.get('insert_after',len(blocks));check(0<=idx<=len(blocks),'wrong references placement')
        blocks.insert(idx,refblock)
    allu=[u for b in blocks for u in b.get('units',[])]
    audit=dict(source_flags=source_flags,review_digest=fp(proof),run=m['run'],source=m['source']['source.pdf'],book=fp(data),pages=read('inventory.json')['pages'],
        batches=len(m['jobs']),answered=len(ans),parts=dict(score),references=len(refs),reference_digest=fp(refs),
        paragraphs=sum('units' in b for b in blocks),units=len(allu),notes=sum('note' in u for u in allu),
        marks=sum(len(u.get('marks',[])) for u in allu),links=sum(len(u.get('links',[])) for u in allu),
        page_turns=sum('breakAt' in b for b in lay['blocks']),review_flags=findings,corrections=list(changes),legend_fixes=list(art_changes))
    save('review.jsonl',''.join(encode(v)+'\n' for v in proof))
    put('book.json',data);put('audit.json',audit)
    print(encode(audit))
if __name__=='__main__':
    utf8_stdio()
    try:main()
    except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:sys.exit('STOP: '+str(exc))
