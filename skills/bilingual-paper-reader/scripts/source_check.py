"""Local triage before translation. Differences point to pages to inspect, never rewrite them."""
import hashlib,re,unicodedata
from collections import Counter,defaultdict
from pathlib import Path

def pages(inv):
    # Preserve literal [PAGE 02] lines in the paper. Each page has an extraction fingerprint.
    text=Path('primary.txt').read_text(encoding='utf8')
    result=[]; start=0
    for i,row in enumerate(inv['manifest'],1):
        tag=f'[PAGE {i:02d}]\n'
        if not text.startswith(tag,start):raise ValueError('page header mismatch '+str(i))
        start+=len(tag)
        end=text.find(f'\n[PAGE {i+1:02d}]\n',start) if i<inv['pages'] else len(text)-1
        while end>=start:
            raw=text[start:end]
            if hashlib.sha256(raw.encode()).hexdigest()==row['text_hash']:break
            if i==inv['pages']:end=-1;break
            end=text.find(f'\n[PAGE {i+1:02d}]\n',end+1)
        if end<start:raise ValueError('extraction mismatch, inspect page '+str(i))
        result.append(raw);start=end+1
    if start!=len(text) or len(result)!=inv['pages']:raise ValueError('text and page count differ')
    return result

def words(s):
    s=unicodedata.normalize('NFKC',s).casefold().replace('\xad','')
    return re.findall(r'[^\W_]+',re.sub(r'(?<=\w)[-\x02]\s*\n(?=\w)','',s))

def missing(a,b):
    # Match short phrases with multiplicities. No dependence on column/footnote ordering.
    def phrases(t):return zip(t,t[1:],t[2:])
    spare=Counter(phrases(a))-Counter(phrases(b))
    length=0;best=[]
    for i,g in enumerate(phrases(a)):
        if not spare[g]:length=0;continue
        spare[g]-=1;length+=1
        if length+2>len(best):best=a[i-length+1:i+3][:14]
    if len(best)>=9 or (len(best)>=3 and len(a)<12):return ' '.join(best)
    # One missing qualifier can change a claim even in an otherwise matching paragraph.
    lost=Counter(a)-Counter(b)
    for i,w in enumerate(a):
        if lost[w] and w in {'not','never','unless','only','except','neither','without'}:
            return ' '.join(a[max(0,i-3):i+5])
    return ''

def inspect(inv,layout,bib):
    parts=defaultdict(list);prose=defaultdict(list)
    parts[1].extend([layout['title'],layout.get('authors','')])
    for number,b in enumerate(layout['blocks'],1):
        pg=b['pg'];s=b.get('en','')
        if b.get('breakAt'):
            if not isinstance(b['breakAt'],str) or s.count(b['breakAt'])!=1 or pg>=inv['pages']:
                raise ValueError(f'invalid breakAt in b{number:03d} on PDF page {pg}')
            at=s.index(b['breakAt']);parts[pg+1].append(s[at:]);s=s[:at]
        parts[pg].append(s)
        if b.get('kind','p')=='p' and not b.get('h'):
            prose[pg].append((number,s))
        for row in b.get('rows',[]):parts[pg].append(' '.join(row))
    for ref in bib['refs']:parts[ref['pg']].append(ref['text'])
    raw=pages(inv);out={}
    # Recurring running heads/feet are usually absent by design. Keep body repetitions.
    edges=Counter()
    for s in raw:
        lines=s.strip().splitlines()
        edges.update(set(lines[:1]+lines[-1:]))
    for i,s in enumerate(raw,1):
        lines=s.strip().splitlines()
        mapped='\n'.join(parts[i])
        a=words('\n'.join(t for j,t in enumerate(lines) if not (j in (0,len(lines)-1) and edges[t]>=3 and t not in mapped)))
        b=words(mapped)
        # A short omitted sentence can be surrounded by correct text on a long page.
        # Use its own words, not the two matching words on either side.
        x={}
        if not a:x['manual']='scan or non-text'
        elif not b:x['missing']='no mapped text'
        else:
            for key,src,dst in [('missing',a,b),('extra',b,a)]:
                gap=missing(src,dst)
                if not gap:
                    absent=Counter(src)-Counter(dst);run=[]
                    for word in src:
                        if absent[word]:
                            absent[word]-=1;run.append(word)
                            if len(run)>=4:gap=' '.join(run);break
                        else:run=[]
                if gap:x[key]=gap
        # A page can have perfect word coverage and still have reversed paragraphs.
        # Compare only unique anchors in consecutive prose, and never reorder the PDF.
        if len(prose[i])>1:
            text=' '+' '.join(a)+' ';previous=None
            for n,paragraph in prose[i]:
                anchor=words(paragraph)[:8]
                if len(anchor)<8:continue
                phrase=' '+' '.join(anchor)+' '
                if text.count(phrase)!=1:continue
                pos=text.index(phrase)
                if previous and previous[0]+1==n and pos<previous[1]:
                    x['order_hint']=[f'b{n-1:03d}',f'b{n:03d}'];break
                previous=n,pos
        if x:
            crops=[f'b{n:03d}' for n,b in enumerate(layout['blocks'],1) if b.get('crop') and b['pg']==i]
            if crops:x['check_with']=crops
            out[str(i)]=x
    return out
