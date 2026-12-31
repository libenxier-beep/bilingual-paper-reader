"""Inventory the PDF before any translation. A flag is a review request, never a coverage claim."""
from pathlib import Path
import pypdfium2 as pdfium
import re,sys,hashlib,json,argparse
def inventory(p):
    p=Path(p);d=pdfium.PdfDocument(str(p));rows=[]
    for i,page in enumerate(d,1):
        text=page.get_textpage().get_text_bounded().replace('\r','')
        problems={};words=len(text.split())
        for label,rx in [('ambiguous_hyphen','\x02'),('replacement','[�]'),('glyph_check',r'[ěď∆∑√∈]|(?m:^\s*(?:\?|[+−=±×])\s*$)'),('table_or_figure',r'\b(?:Table|Figure|Fig\.)\s+[A-Z]?\d+'),('formal_object',r'\b(?:Theorem|Lemma|Proof|Proposition)\b')]:
            n=len(re.findall(rx,text))
            if n:problems[label]=n
        if words<80:problems['low_text']=words
        rows.append({'pdf':i,'words':words,'flags':problems,'status':'unreviewed','text_hash':hashlib.sha256(text.encode()).hexdigest()})
    return {'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pages':len(rows),'words':sum(x['words'] for x in rows),'manifest':rows}
if __name__=='__main__':
    from reader import utf8_stdio
    utf8_stdio()
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('pdf',nargs='+')
    print(json.dumps([inventory(p) for p in a.parse_args().pdf],indent=2,ensure_ascii=False))
