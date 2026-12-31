"""Review cues, not translation verdicts. Explicit reference conflicts require a decision."""
import argparse,re,json,unicodedata
from collections import Counter
from pathlib import Path

def nums(s):
    s=unicodedata.normalize('NFKC',s).replace('−','-')
    s=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',s)
    s=re.sub(r'百分之(\d+(?:\.\d+)?)',r'\1%',s)
    s=re.sub(r'(?<=\d)\s*(?:percent\b|%)','%',s,flags=re.I)
    s=re.sub(r'(?<![\d.])0+(?=\d)','',s)
    return Counter(re.findall(r'(?<![0-9])(?:[+-]?\d+(?:\.\d+)?|[+-]?\.\d+)(?:[eE][+-]?\d+)?%?',s))

CUES=[
    ('negation',r'\b(?:not|never|no|neither|without|cannot|unless|except)\b|n[’\']t\b',r'[不未非无没否难]|除|缺乏|无法'),
    # Check phrases: 当前/刚才/人才 and 可靠/可观 can occur without a qualifier.
    ('scope',r'\b(?:only|unless|assuming|provided that|under the assumption|restricted to)\b',
     r'仅|只(?!要)|除非|假[定设]|前提|条件|限于|唯|方可|(?<![刚人天口])才(?:能|可|会|有|是|得以|成立|适用|允许|开始|算)'),
    ('certainty',r'\b(?:might|may|could|suggests?|suggesting|possibly|likely)\b',
     r'可能|可以|可望|可(?:用于|作为|使|降低|减少|提高|改善)|或[许将可能]|也许|推测|提示|似乎|倾向|认为|大概|有望|有助|表明'),
]
# Compare explicit labels, never infer an equation from a bare "(3)".
# Ambiguous lists, abbreviated ranges and missing labels stay advisory.
_REF=re.compile(r'(?P<label>\b(?:fig(?:ure)?s?|tables?|eq(?:uation)?s?)\.?|图|表|公式|方程(?:式)?|(?<![模方式格])式)'
                r'\s*\(?\s*(?P<num>[a-z]?\d+(?:\.\d+)*)(?P<sub>\s*\([a-z]\)|[a-z])?(?![A-Za-z0-9])',re.I)
_LIST=re.compile(r'\)?\s*(?:[,、和及至到–—-]|and|to|through)\s*\(?[a-z]?\d',re.I)

def references(text):
    text=unicodedata.normalize('NFKC',text).lower()
    hits=[];grouped=False
    for m in _REF.finditer(text):
        label=m['label']
        if label.rstrip('.').endswith('s') or _LIST.match(text,m.end()):grouped=True
        kind='fig' if label.startswith(('f','图')) else 'tab' if label.startswith(('t','表')) else 'eq'
        hits.append((kind,m['num'],(m['sub'] or '').strip(' ()')))
    return Counter(hits),grouped

def reference_flag(en,zh):
    a,src_group=references(en)
    if not a:return
    b,dst_group=references(zh)
    if a==b:return
    if src_group or dst_group or re.search(r'(?:图|表|式|方程)\s*[一二三四五六七八九十]',zh):return 'reference-check'
    # Restrict the mandatory check to one-to-one, unambiguous mismatches.
    left=list((a-b).elements());right=list((b-a).elements())
    if left and len(left)==len(right):
        if len(left)==1:
            x,y=left[0],right[0]
            if x[:2]==y[:2] and not (x[2] and y[2]):return 'reference-check'
            return 'reference-conflict'
        if Counter(x[1:] for x in left)==Counter(y[1:] for y in right):return 'reference-conflict'
    return 'reference-check'

def flags(row,terms):
    en,zh=row['en'],row['zh']
    result=[]
    if nums(en)!=nums(zh):result.append('number')
    ref=reference_flag(en,zh)
    if ref:result.append(ref)
    for k,src,dst in CUES:
        if re.search(src,en,re.I) and not re.search(dst,zh):result.append(k)
    if re.search(r'\b(?:associated with|correlat\w*)\b',en,re.I) and re.search('导致|引起|造成',zh):
        result.append('causality')
    if (re.search(r'\b(?:higher|greater|more) than\b',en,re.I) and re.search(r'低于|小于|少于',zh) or
        re.search(r'\b(?:lower|less|fewer) than\b',en,re.I) and re.search(r'高于|大于|多于',zh)):
        result.append('direction')
    symbols=lambda s:Counter(re.findall(r'<=|>=|[<>]',unicodedata.normalize('NFKC',s).replace('≤','<=').replace('≥','>=')))
    if symbols(en)!=symbols(zh):result.append('inequality')
    if re.search(r'\b\d+(?:\.\d+)?\s*(?:ms|kg|mg|GHz|MHz|km|mm|mL|kWh)\b',en):
        units={'ms':'毫秒','kg':'千克|公斤','mg':'毫克','GHz':'吉赫','MHz':'兆赫','km':'公里|千米','mm':'毫米','mL':'毫升','kWh':'千瓦时'}
        for unit,alias in units.items():
            if re.search(r'\d\s*'+unit+r'\b',en) and not re.search(r'(?<![A-Za-z])'+unit+r'(?![A-Za-z])|'+alias,zh):
                result.append('unit');break
    for term,choices in terms.items():
        if isinstance(choices,str):
            # Parentheses in prose glossaries usually contain usage notes.
            choices=[choices.partition('（')[0].strip()]
        if term.casefold() in zh.casefold():continue
        if re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',en,re.I) and not any(v and v in zh for v in choices):
            result.append('term '+term)
    return result

def run(data,terms):
    rows=data['rows'] if 'rows' in data else [u for b in data['blocks'] for u in b.get('units',[])]
    return [{'id':u.get('id',str(i+1)),'flags':f} for i,u in enumerate(rows) if (f:=flags(u,terms))]

if __name__=='__main__':
    from reader import utf8_stdio
    utf8_stdio()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('data');p.add_argument('--terms')
    a=p.parse_args()
    load=lambda f:json.loads(Path(f).read_text(encoding='utf-8-sig'))
    print(json.dumps(run(load(a.data),load(a.terms) if a.terms else {}),indent=2,ensure_ascii=False))
