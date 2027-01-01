"""Fill an unchanged local paper reader from JSON. Optional page images require pypdfium2 and pillow.
crop coordinates are points from upper left, page numbers one-based.
"""
import argparse,base64,json,re,sys,html,io
from pathlib import Path
def jpg(img):
    b=io.BytesIO()
    if img.mode!='RGB':img=img.convert('RGB')
    img.save(b,'JPEG',quality=89,optimize=True)
    return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode('ascii')
def scan_image(image):
    # Compare encodings from the same PDF pixels. Keep a JPEG-only Pillow usable.
    rgb=image.convert('RGB')
    jpeg=jpg(rgb)
    from PIL import features
    if not features.check('webp'):
        return jpeg
    buf=io.BytesIO()
    try:
        rgb.save(buf,'WEBP',lossless=True,method=1)
    except (KeyError,OSError,ValueError):
        return jpeg
    webp='data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
    return webp if len(webp)<len(jpeg) else jpeg

def check(x,msg):
    if not x:raise ValueError(msg)
def crop_box(crop,size,scale):
    """Convert top-left PDF points to the same pixel bounds for previews and final images."""
    check(isinstance(crop,list) and len(crop)==4 and all(type(v) in (int,float) for v in crop),
          'expected four numeric crop coordinates')
    x,y,x2,y2=crop
    w,h=size
    check(0<=x<x2<=w+1 and 0<=y<y2<=h+1,'empty crop or bad coordinates')
    return tuple(round(a*scale) for a in crop)

def fill(shell,content,dest,pdf=None,first=1,fix_first=False):
    dest=Path(dest)
    for src in [shell,content,pdf]:
        if src:check(dest.resolve()!=Path(src).resolve(),'do not overwrite inputs')
    t=Path(shell).read_text(encoding='utf8')
    data=json.loads(Path(content).read_text(encoding='utf-8-sig'))
    data.pop('audit',None)
    check(isinstance(data.get('blocks'),list) and data['blocks'] and data.get('title'),'empty input')
    tag='<script id="paper-data" type="application/json">'
    check(t.count(tag+'{}</script>')==1,'check reader version')
    if fix_first:
        start=data['blocks'][0]
        if not (start.get('en','').strip().lower()=='abstract' and start.get('zh','').strip() in ('摘要','') and len(str(start.get('no','')))<=3):
            # Keep the generic two-line layout. The template gives the first section
            # the id 'abstract' even when it is a long non-abstract heading.
            key='html:not(.large) #abstract h2'
            check(t.count(key)==2,'check template short-title rule')
            t=t.replace(key,'html:not(.large) #abstract[data-short-title] h2')
    doc=None
    if pdf:
        import pypdfium2 as pdfium
        doc=pdfium.PdfDocument(str(pdf))
        data['pages']=[dict(label=str(i+first),src=scan_image(page.render(scale=1.90).to_pil())) for i,page in enumerate(doc)]
    def pg(r):
        if doc is not None and 'pg' in r:
            check(isinstance(r['pg'],int) and 1<=r['pg']<=len(doc),'bad page '+str(r.get('pg')))
    for b in data['blocks']:
        pg(b)
        if 'crop' in b:
            check(doc is not None,'missing original PDF')
            p=doc[b['pg']-1];scale=3
            box=crop_box(b.pop('crop'),p.get_size(),scale)
            b['src']=jpg(p.render(scale=scale).to_pil().crop(box))
        for u in b.get('units',[]):
            pg(u)
            check(u['en'].strip() and u['zh'].strip(),'missing text')
            if u.get('breakAt'):check(u['breakAt'] in u['en'],'page break missing')
            for m in u.get('marks',[]):check(m[1] in u['en'],'unmatched highlight')
        for r in b.get('refs',[]):
            if isinstance(r,dict):pg(r)
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    t=re.sub('<template id="prompt">.*?</template>','',t,flags=re.S)
    t=t.replace(tag+'{}</script>',tag+raw+'</script>',1)
    t=re.sub(r'<title>.*?</title>',lambda _:'<title>'+html.escape(data['title'])+' · 原文精读</title>',t,count=1)
    check(json.loads(t.partition(tag)[2].partition('</script>')[0])==data,'JSON roundtrip failure')
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(t,encoding='utf8',newline='\n')
    print(dest.name,len(data.get('pages',[])),'pages',sum(len(b.get('units',[])) for b in data['blocks']),'units',dest.stat().st_size)
if __name__=='__main__':
    from reader import utf8_stdio
    utf8_stdio()
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['template','data','output']:p.add_argument(k)
    p.add_argument('--pdf');p.add_argument('--first',type=int,default=1)
    p.add_argument('--fix-first',action='store_true',help='reserve single-line mobile title exception for short Abstract only')
    a=p.parse_args();fill(a.template,a.data,a.output,a.pdf,a.first,a.fix_first)
